# GPU CPU controller — phase 3

Implemented an opt-in Python CPU worker loop and durable stage journal.
No production daemon, service installer, real engine driver, or API is
enabled by default. No machine or model is operated by this change.

## Stage contract

Submit one GPU-exclusive stage at a time, with an immutable request ID,
physical GPU UUID, trusted registered engine, model key, minimum free
MiB, and bounded JSON input. Submit and lease registration are atomic.
Results and release are atomic. Store artifact references, not large
binary output, credentials, or the LLM KV cache, in the journal.

The trusted controller claims FIFO ownership and runs:
prepare (close intake and drain) -> independent idle check -> VRAM check
-> load -> independent ready check -> execute -> cleanup -> independent
idle check -> VRAM check -> atomic result and release.

The CPU loop can run without a loaded LLM. Heartbeat runs in a separate
thread through all stages. Drivers must check the guard before actual
side effects and use their own bounded timeouts and verified process/engine
state. The authority guard must enforce the real single-owner deployment,
not trust an agent or a configuration assertion. Direct inference clients
must not bypass the intake gate.

Any ambiguous failure immediately quarantines the lease; no subsequent
model operations or automatic replay. An interrupted process leaves an
active lease that becomes quarantined at expiry. Status exposes no lease
token. Only queued work can be canceled. Active cancellation and verified
operator recovery remain follow-on work. An operator must independently
verify no old process can resume before using existing lease reconciliation.

A workflow submits later stages from durable results after previous release:
text -> image -> video -> text. This module does not yet implement automatic
stage graph orchestration or LLM context reconstruction. Actual inference
drivers must integrate lifecycle primitives from gpu_engines.py and control
intake, model identity, upstream job tracking and cleanup. ComfyUI /free is
not sufficient evidence; verify memory and residency. No Strata API variant
or LM Studio runtime is qualified by mock tests.

## Next gates

- Implement real engine drivers and authenticated controlled inference intake.
- Enforce FILMPRINT single-authority migration; do not nest independent leases.
- Wire durable stage workflow / recovery into OneBridge task contracts.
- Add authenticated task REST/MCP tools for DS Bot, no raw lease operations.
- Add host service startup, shutdown, observability and independent RTX 5090 UAT.

Run pytest tests/test_gpu_controller.py for deterministic mocked tests.
