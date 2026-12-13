"""Trusted CPU worker for one host-local GPU authority.

No network listener, automatic launch, or default engine is provided.
Drivers must bound their calls, close inference intake, drain all old work,
and independently verify engine residency. Never accept a driver or a guard
from an untrusted task payload.
"""
from __future__ import annotations

import json
import math
import threading
from dataclasses import dataclass
from typing import Any, Callable, Protocol

from .gpu_scheduler import GPUConflict, GPULeaseStore, GPUMemory, GPURequest, nvidia_memory

MAX_STAGE_BYTES = 256 * 1024
Guard = Callable[[], None]


class GPUStageDriver(Protocol):
    def prepare(self, job: GPURequest, guard: Guard) -> None: ...
    def idle(self, job: GPURequest, guard: Guard) -> bool: ...
    def load(self, job: GPURequest, guard: Guard) -> None: ...
    def ready(self, job: GPURequest, guard: Guard) -> bool: ...
    def run(self, job: GPURequest, payload: dict[str, Any], guard: Guard) -> dict[str, Any]: ...
    def cleanup(self, job: GPURequest, guard: Guard) -> None: ...


@dataclass(frozen=True, slots=True)
class GPUStageStatus:
    request_id: str
    phase: str
    lease_state: str
    result: dict[str, Any] | None
    error: str | None


def _json(value: dict[str, Any]) -> str:
    if not isinstance(value, dict):
        raise ValueError("stage_object_required")
    raw = json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))
    if len(raw.encode("utf-8")) > MAX_STAGE_BYTES:
        raise ValueError("stage_object_too_large")
    return raw


class GPUStageController:
    """Durable stage journal and fail-closed controller.

    A stage is one GPU-exclusive unit of work, not an entire LLM conversation.
    Results are committed atomically with lease release. Interrupted work is
    never replayed automatically. A trusted outer workflow submits later stages
    using durable results, after the previous GPU lease is released.
    """

    def __init__(self, store: GPULeaseStore, *, drivers: dict[str, GPUStageDriver],
                 authority_guard: Guard,
                 probe: Callable[[str], GPUMemory] = nvidia_memory,
                 ttl: float = 60.0):
        self.store = store
        self.drivers = dict(drivers)
        self.authority_guard = authority_guard
        self.probe = probe
        if not math.isfinite(ttl) or not 3 <= ttl <= 3600:
            raise ValueError("invalid_controller_ttl")
        self.ttl = ttl
        with store._transaction() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS gpu_stages (
                    request_id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL,
                    phase TEXT NOT NULL,
                    result_json TEXT,
                    error TEXT,
                    updated_at REAL NOT NULL
                )
            """)

    def submit(self, request_id: str, *, gpu_uuid: str, engine: str,
               model: str, min_free_mib: int,
               payload: dict[str, Any]) -> GPUStageStatus:
        """Atomically create lease request and durable stage input."""
        self.authority_guard()
        if engine not in self.drivers:
            raise GPUConflict("gpu_driver_not_configured")
        raw = _json(payload)
        with self.store._transaction() as conn:
            existing = conn.execute(
                "SELECT payload_json FROM gpu_stages WHERE request_id=?", (request_id,)
            ).fetchone()
            if existing is None and conn.execute(
                "SELECT 1 FROM gpu_requests WHERE request_id=?", (request_id,)
            ).fetchone():
                raise GPUConflict("request_owned_by_other_client")
            self.store._enqueue_in_transaction(
                conn, request_id, gpu_uuid=gpu_uuid, engine=engine,
                model=model, min_free_mib=min_free_mib)
            if existing is not None and existing[0] != raw:
                raise GPUConflict("idempotency_payload_mismatch")
            conn.execute(
                "INSERT OR IGNORE INTO gpu_stages "
                "(request_id,payload_json,phase,updated_at) VALUES (?,?,'queued',?)",
                (request_id, raw, self.store.clock()),
            )
        return self.status(request_id)

    def status(self, request_id: str) -> GPUStageStatus:
        """Return status without payload or lease token."""
        with self.store._transaction() as conn:
            self.store._expire(conn, self.store.clock())
            row = conn.execute(
                "SELECT s.phase,s.result_json,s.error,r.state FROM gpu_stages s "
                "JOIN gpu_requests r USING(request_id) WHERE s.request_id=?",
                (request_id,),
            ).fetchone()
            if row is None:
                raise KeyError(request_id)
            phase, result, error, state = row
            if state == "quarantined" and phase != "blocked":
                phase, error = "blocked", "lease_quarantined"
            elif state == "released" and phase != "succeeded":
                phase, error = "blocked", error or "manual_recovery_required"
            elif state == "canceled":
                phase = "canceled"
            return GPUStageStatus(request_id, phase, state,
                                  json.loads(result) if result else None, error)

    def cancel_queued(self, request_id: str) -> bool:
        """Only managed queued stages can be canceled; never abort active work."""
        with self.store._transaction() as conn:
            self.store._expire(conn, self.store.clock())
            if not conn.execute(
                "SELECT 1 FROM gpu_stages WHERE request_id=?", (request_id,)
            ).fetchone():
                raise KeyError(request_id)
            changed = conn.execute(
                "UPDATE gpu_requests SET state='canceled' WHERE request_id=? "
                "AND state='queued'", (request_id,),
            ).rowcount
            if changed:
                conn.execute("UPDATE gpu_stages SET phase='canceled',updated_at=? "
                             "WHERE request_id=?", (self.store.clock(), request_id))
            return changed == 1

    def _assert_active(self, job: GPURequest) -> None:
        current = self.store.get(job.request_id)
        if current.state != "active" or current.token != job.token:
            raise GPUConflict("lease_not_active")

    def _phase(self, job: GPURequest, phase: str) -> None:
        with self.store._transaction() as conn:
            self.store._expire(conn, self.store.clock())
            current = self.store._get(conn, job.request_id)
            if current.state != "active" or current.token != job.token:
                raise GPUConflict("lease_not_active")
            conn.execute("UPDATE gpu_stages SET phase=?,updated_at=? WHERE request_id=?",
                         (phase, self.store.clock(), job.request_id))

    def _finish(self, job: GPURequest, result: str) -> None:
        # Commit result and release in the same transaction: no replay window.
        with self.store._transaction() as conn:
            self.store._expire(conn, self.store.clock())
            current = self.store._get(conn, job.request_id)
            if current.state != "active" or current.token != job.token:
                raise GPUConflict("lease_not_active")
            conn.execute("UPDATE gpu_stages SET phase='succeeded',result_json=?,"
                         "updated_at=? WHERE request_id=?",
                         (result, self.store.clock(), job.request_id))
            conn.execute("UPDATE gpu_requests SET state='released' WHERE request_id=?",
                         (job.request_id,))

    def _block(self, job: GPURequest, error: str) -> None:
        with self.store._transaction() as conn:
            current = self.store._get(conn, job.request_id)
            if current.token != job.token or current.state not in {"active", "quarantined"}:
                return
            conn.execute("UPDATE gpu_requests SET state='quarantined' WHERE request_id=?",
                         (job.request_id,))
            conn.execute("UPDATE gpu_stages SET phase='blocked',error=?,updated_at=? "
                         "WHERE request_id=?", (error, self.store.clock(), job.request_id))

    def run_once(self, gpu_uuid: str) -> str | None:
        """Execute at most one queued stage; no retry of ambiguous side effects."""
        self.authority_guard()
        with self.store._transaction() as conn:
            self.store._expire(conn, self.store.clock())
            row = conn.execute(
                "SELECT r.request_id,r.engine,s.payload_json FROM gpu_requests r "
                "JOIN gpu_stages s USING(request_id) WHERE r.gpu_uuid=? "
                "AND r.state='queued' AND s.phase='queued' ORDER BY r.seq LIMIT 1",
                (gpu_uuid,),
            ).fetchone()
        if row is None:
            return None
        request_id, engine, raw = row
        driver = self.drivers.get(engine)
        if driver is None:
            raise GPUConflict("gpu_driver_not_configured")
        job = self.store.claim(request_id, ttl=self.ttl)
        if job is None:
            return None
        stop, lost = threading.Event(), threading.Event()

        def heartbeat() -> None:
            while not stop.wait(self.ttl / 3):
                try:
                    if not self.store.heartbeat(request_id, job.token, ttl=self.ttl):
                        lost.set()
                        return
                except Exception:
                    lost.set()
                    return

        def guard() -> None:
            if lost.is_set():
                raise GPUConflict("lease_heartbeat_lost")
            self.authority_guard()
            self._assert_active(job)

        thread = threading.Thread(target=heartbeat, name="onebridge-gpu-heartbeat",
                                  daemon=True)
        phase = "preparing"
        try:
            thread.start()
            guard()
            self._phase(job, phase)
            driver.prepare(job, guard)
            guard()
            if driver.idle(job, guard) is not True:
                raise GPUConflict("engine_not_idle")
            guard()
            self.store.verify_capacity(request_id, job.token, self.probe)
            phase = "loading"
            self._phase(job, phase)
            guard()
            driver.load(job, guard)
            guard()
            if driver.ready(job, guard) is not True:
                raise GPUConflict("engine_not_ready")
            phase = "running"
            self._phase(job, phase)
            guard()
            result = _json(driver.run(job, json.loads(raw), guard))
            phase = "cleaning"
            self._phase(job, phase)
            guard()
            driver.cleanup(job, guard)
            guard()
            if driver.idle(job, guard) is not True:
                raise GPUConflict("engine_not_idle")
            guard()
            self.store.verify_capacity(request_id, job.token, self.probe)
            phase = "committing"
            guard()
            self._finish(job, result)
        except BaseException as exc:
            # No model calls after ambiguous failure. Do not leak engine errors,
            # payloads, paths, tokens or credentials into stage status.
            self._block(job, phase + "_failed:" + type(exc).__name__)
            if not isinstance(exc, Exception):
                raise
        finally:
            stop.set()
            if thread.ident is not None:
                thread.join()
        return request_id

    def serve(self, gpu_uuid: str, *, stop: threading.Event,
              poll_seconds: float = 1.0) -> None:
        """CPU-resident polling loop; stops intake between stages, not mid-run."""
        if not math.isfinite(poll_seconds) or poll_seconds <= 0:
            raise ValueError("invalid_poll_interval")
        while not stop.is_set():
            if self.run_once(gpu_uuid) is None:
                stop.wait(poll_seconds)
