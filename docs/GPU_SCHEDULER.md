# GPU resource scheduler — phase 1

Status: implementation foundation, not production qualification.

## Authority and boundaries

OneBridge owns task orchestration. A CPU-resident host GPU controller will own
the GPU resource lifecycle. The first implementation adds a host-local SQLite
lease store and NVIDIA VRAM telemetry, with no changes to existing worker
behavior, API routes, release gates or default configuration. One host must use
one database (local disk), one stable physical NVIDIA GPU UUID per GPU, and
one trusted controller boundary. Never expose lease tokens or operator recovery
as untrusted Bot/MCP tools; the Python interface is internal and trusted.

- FIFO, one active or quarantined lease per physical GPU, atomic claims.
- Idempotent request submission; changed payload under same ID rejected.
- Heartbeat with expiry; expired work is quarantined, never auto-reclaimed.
- Normal release requires worker confirmation that GPU work is stopped.
- Reconcile only after independent process/engine verification; a free-memory
  reading alone is not evidence that a previous job cannot resume.
- NVIDIA memory checks fail closed. A capacity snapshot is not protection
  against processes that bypass the controller.
- No forced process termination or model load/unload in this phase.

## Target handoff

1. Persist task and prompt outside the LLM's inference session.
2. Finish text inference; controller owns the lease through cleanup.
3. Stop/unload the previous managed engine and verify it is quiescent.
4. Check free VRAM, then start the next engine.
5. Poll generation asynchronously; persist outputs and failure evidence.
6. Stop/unload as required, verify quiescence, release the lease.
7. Requeue the next text inference stage from durable task state.

The LLM must never hold a lease while synchronously waiting for GPU work that
needs the same lease. LM Studio, Strata, ComfyUI and FILMPRINT adapters must all
participate in the same ownership boundary; direct unmanaged access cannot be
guaranteed safe. Context reconstruction and model/KV cache reload are distinct.

## Follow-on gates (not implemented)

- Inspect FILMPRINT's existing GPU lease contract and choose one host authority.
- Engine lifecycle adapters with bounded calls, independently verified
  quiescence, load/unload, cancellation and real device evidence.
- Host CPU controller + durable job/stage integration, recovery and
  watchdog; avoid parallel authority with FILMPRINT.
- Authenticated REST/MCP task submission and read-only status for DS Bot;
  never permit the agent to forge cleanup/reconcile evidence.
- Windows RTX 5090 UAT: text -> image -> video -> text, failure/restart,
  VRAM pressure, stale worker, concurrent submit and unmanaged process block.
- Separate multi-host and PostgreSQL coordination design if needed.

Tests: `pytest tests/test_gpu_scheduler.py`. Mocked telemetry and lease
concurrency are not evidence of real GPU handoff.
