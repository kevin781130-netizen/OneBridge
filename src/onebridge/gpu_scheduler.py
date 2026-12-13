"""Host-local, durable GPU admission control. No engine side effects.

All GPU clients on one host must use the same database and GPU UUID.
A lease grants the right to prepare a GPU, not proof that a model can fit.
Only trusted host workers may acknowledge stopped work or reconcile a device.
"""
from __future__ import annotations

import math
import sqlite3
import subprocess
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator


class GPUConflict(RuntimeError):
    """Lease or request is no longer valid."""


@dataclass(frozen=True, slots=True)
class GPURequest:
    request_id: str
    gpu_uuid: str
    engine: str
    model: str
    min_free_mib: int
    state: str
    token: str | None
    expires_at: float | None


@dataclass(frozen=True, slots=True)
class GPUMemory:
    gpu_uuid: str
    total_mib: int
    free_mib: int


def nvidia_memory(gpu_uuid: str, *, timeout: float = 5.0) -> GPUMemory:
    """Read physical GPU memory; fail closed on missing/malformed telemetry."""
    if not gpu_uuid.startswith("GPU-"):
        raise ValueError("physical_gpu_uuid_required")
    result = subprocess.run(
        ["nvidia-smi", "--query-gpu=uuid,memory.total,memory.free",
         "--format=csv,noheader,nounits"],
        capture_output=True, text=True, timeout=timeout, check=True, shell=False,
    )
    matches = []
    for line in result.stdout.splitlines():
        fields = [part.strip() for part in line.split(",")]
        if len(fields) != 3 or fields[0] != gpu_uuid:
            continue
        total, free = int(fields[1]), int(fields[2])
        if not 0 <= free <= total or total <= 0:
            raise GPUConflict("invalid_gpu_memory")
        matches.append(GPUMemory(gpu_uuid, total, free))
    if len(matches) != 1:
        raise GPUConflict("gpu_telemetry_unavailable")
    return matches[0]


class GPULeaseStore:
    """FIFO, one exclusive GPU lease per device, durable across processes.

    Expiry NEVER frees the device automatically. An expired lease becomes
    quarantined; a trusted operator must verify prior GPU work actually stopped.
    All mutations are serialized by SQLite BEGIN IMMEDIATE.
    """

    def __init__(self, path: str | Path, *, clock: Callable[[], float] = time.time):
        self.path = Path(path).expanduser().resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.clock = clock
        with self._transaction() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS gpu_requests (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    request_id TEXT NOT NULL UNIQUE,
                    gpu_uuid TEXT NOT NULL,
                    engine TEXT NOT NULL,
                    model TEXT NOT NULL,
                    min_free_mib INTEGER NOT NULL CHECK(min_free_mib >= 0),
                    state TEXT NOT NULL CHECK(state IN
                        ('queued','active','quarantined','released','canceled')),
                    token TEXT UNIQUE,
                    expires_at REAL
                )
            """)
            conn.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS gpu_exclusive_owner
                ON gpu_requests(gpu_uuid)
                WHERE state IN ('active','quarantined')
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS gpu_fifo
                ON gpu_requests(gpu_uuid,state,seq)
            """)

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.execute("COMMIT")
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

    @staticmethod
    def _get(conn: sqlite3.Connection, request_id: str) -> GPURequest:
        row = conn.execute(
            "SELECT request_id,gpu_uuid,engine,model,min_free_mib,state,token,expires_at "
            "FROM gpu_requests WHERE request_id=?", (request_id,),
        ).fetchone()
        if row is None:
            raise KeyError(request_id)
        return GPURequest(**dict(row))

    @staticmethod
    def _expire(conn: sqlite3.Connection, now: float) -> None:
        conn.execute(
            "UPDATE gpu_requests SET state='quarantined' "
            "WHERE state='active' AND expires_at<=?", (now,),
        )

    @staticmethod
    def _ttl(ttl: float) -> float:
        if not math.isfinite(ttl) or not 0 < ttl <= 3600:
            raise ValueError("invalid_lease_ttl")
        return ttl

    def enqueue(self, request_id: str, *, gpu_uuid: str, engine: str,
                model: str, min_free_mib: int) -> GPURequest:
        with self._transaction() as conn:
            return self._enqueue_in_transaction(
                conn, request_id, gpu_uuid=gpu_uuid, engine=engine,
                model=model, min_free_mib=min_free_mib)

    def _enqueue_in_transaction(self, conn: sqlite3.Connection, request_id: str,
                                *, gpu_uuid: str, engine: str, model: str,
                                min_free_mib: int) -> GPURequest:
        values = (gpu_uuid, engine, model, min_free_mib)
        if not all(isinstance(v, str) and 0 < len(v) <= 512 and v.strip()
                   for v in (request_id, gpu_uuid, engine, model)):
            raise ValueError("invalid_gpu_request")
        if not gpu_uuid.startswith("GPU-"):
            raise ValueError("physical_gpu_uuid_required")
        if type(min_free_mib) is not int or min_free_mib < 0:
            raise ValueError("invalid_min_free_mib")
        self._expire(conn, self.clock())
        conn.execute(
            "INSERT OR IGNORE INTO gpu_requests "
            "(request_id,gpu_uuid,engine,model,min_free_mib,state) "
            "VALUES (?,?,?,?,?,'queued')", (request_id, *values),
        )
        job = self._get(conn, request_id)
        if (job.gpu_uuid, job.engine, job.model, job.min_free_mib) != values:
            raise GPUConflict("idempotency_payload_mismatch")
        return job

    def get(self, request_id: str) -> GPURequest:
        with self._transaction() as conn:
            self._expire(conn, self.clock())
            return self._get(conn, request_id)

    def claim(self, request_id: str, *, ttl: float = 60) -> GPURequest | None:
        """Return a new lease once; duplicate claims cannot disclose its token."""
        ttl = self._ttl(ttl)
        with self._transaction() as conn:
            now = self.clock()
            self._expire(conn, now)
            job = self._get(conn, request_id)
            if job.state != "queued":
                return None
            owner = conn.execute(
                "SELECT 1 FROM gpu_requests WHERE gpu_uuid=? "
                "AND state IN ('active','quarantined')", (job.gpu_uuid,),
            ).fetchone()
            first = conn.execute(
                "SELECT request_id FROM gpu_requests WHERE gpu_uuid=? "
                "AND state='queued' ORDER BY seq LIMIT 1", (job.gpu_uuid,),
            ).fetchone()
            if owner or first is None or first[0] != request_id:
                return None
            conn.execute(
                "UPDATE gpu_requests SET state='active',token=?,expires_at=? "
                "WHERE request_id=?", (uuid.uuid4().hex, now + ttl, request_id),
            )
            return self._get(conn, request_id)

    def heartbeat(self, request_id: str, token: str, *, ttl: float = 60) -> bool:
        ttl = self._ttl(ttl)
        if not token:
            return False
        with self._transaction() as conn:
            now = self.clock()
            self._expire(conn, now)
            return conn.execute(
                "UPDATE gpu_requests SET expires_at=? WHERE request_id=? "
                "AND token=? AND state='active'", (now + ttl, request_id, token),
            ).rowcount == 1

    def verify_capacity(self, request_id: str, token: str,
                        probe: Callable[[str], GPUMemory] = nvidia_memory) -> GPUMemory:
        """Check pre-load capacity, after trusted engine cleanup.

        This is a snapshot, not a GPU reservation against unmanaged processes.
        A worker must keep its lease alive through load, execution and unload.
        """
        job = self.get(request_id)
        if not token or job.token != token or job.state != "active":
            raise GPUConflict("lease_not_active")
        memory = probe(job.gpu_uuid)
        if (memory.gpu_uuid != job.gpu_uuid
                or not 0 <= memory.free_mib <= memory.total_mib
                or memory.total_mib <= 0):
            raise GPUConflict("invalid_gpu_memory")
        current = self.get(request_id)
        if current.token != token or current.state != "active":
            raise GPUConflict("lease_not_active")
        if memory.free_mib < job.min_free_mib:
            raise GPUConflict("insufficient_vram")
        return memory

    def release(self, request_id: str, token: str, *, work_stopped: bool) -> bool:
        """Trusted worker acknowledges all owned GPU work is stopped."""
        if work_stopped is not True or not token:
            return False
        with self._transaction() as conn:
            self._expire(conn, self.clock())
            return conn.execute(
                "UPDATE gpu_requests SET state='released' WHERE request_id=? "
                "AND token=? AND state='active'", (request_id, token),
            ).rowcount == 1

    def cancel(self, request_id: str) -> bool:
        """Cancel queued work only; active work needs explicit stop/cleanup."""
        with self._transaction() as conn:
            self._expire(conn, self.clock())
            return conn.execute(
                "UPDATE gpu_requests SET state='canceled' WHERE request_id=? "
                "AND state='queued'", (request_id,),
            ).rowcount == 1

    def reconcile(self, request_id: str, token: str, *, confirmed_idle: bool) -> bool:
        """Trusted host operator recovery; never expose as an agent assertion.

        Check process/engine state independently before calling. Free VRAM
        alone does not prove a stale engine cannot resume or allocate memory.
        """
        if confirmed_idle is not True or not token:
            return False
        with self._transaction() as conn:
            self._expire(conn, self.clock())
            return conn.execute(
                "UPDATE gpu_requests SET state='released' WHERE request_id=? "
                "AND token=? AND state='quarantined'", (request_id, token),
            ).rowcount == 1
