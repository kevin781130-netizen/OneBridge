# GPU engine integration — phase 2

Implementation: opt-in lifecycle primitives only. No automatic invocation,
no API route, no daemon, no real model mutation performed by this change.

## FILMPRINT read-only audit (2026-12-13)

Repository: kevin781130-netizen/printfilm, branch
feat/model-library-bootstrap-20261207.

- backend/app/services/gpu_lease.py (blob c177a38c1f29ab378714f6c4543ea4a55aa6b23b):
  GpuLeaseManager already owns durable leases, process locks, upstream task
  tracking, startup recovery and verified termination.
- backend/app/services/engine_hooks.py (blob 506e7adc01837e6b42b337be22999cab6841ad61):
  configured load/unload hooks, strict controller response validation.
- backend/app/services/engine_controller.py (blob 9ec1d5faa7da77b786b2e23e037379371b800a4e):
  manages engine process lifecycle and external release endpoints.

Do not nest OneBridge GPU ownership around an autonomous FILMPRINT GPU lease
manager. Keep the existing FILMPRINT path unchanged. Before shared-host
activation, choose and enforce one authority: proposed OneBridge external
authority with FILMPRINT as a delegated worker; alternatively retain FILMPRINT
as the host authority and delegate admission to it. The proposed migration is
not implemented. A configuration preflight is not proof of migration.

## Engine contracts

- LM Studio native v1: list model keys and loaded instance IDs; load a model
  and verify inventory; unload the exact owned instance and recheck empty
  inventory. Reject other resident instances. Model keys/variants require UAT.
  https://lmstudio.ai/docs/developer/rest/list
  https://lmstudio.ai/docs/developer/rest/load
  https://lmstudio.ai/docs/developer/rest/unload
- Strata dedicated serving API: /v1/status, /v1/load, /v1/unload.
  409 means busy: propagate failure, never force interruption. A loaded boolean
  alone does not establish the requested model identity; verify dedicated
  configured model separately. Desktop management API is not assumed compatible.
  https://github.com/Niko1221/Strata/blob/main/docs/DETAILS.md
- ComfyUI: inspect /queue and request /free only while idle. This endpoint sets
  asynchronous flags; HTTP 200 is not actual VRAM release. A controller must
  independently verify quiescence, intake closure and memory before handoff.
  https://github.com/Comfy-Org/ComfyUI/blob/master/server.py

Every lifecycle mutation requires a trusted guard callback. A future CPU
controller must implement that guard using its active lease, blocked request
intake and independently drained in-flight work. The adapter cannot guarantee
these conditions by itself. Use literal loopback origins, no redirects/proxy,
bounded responses/timeouts and optional bearer credentials. Do not expose
the lifecycle methods or lease tokens directly to an agent.

## Next gates

1. Implement CPU controller and controlled inference/submit intake.
2. Integrate authority delegation with FILMPRINT; refuse ambiguous ownership.
3. Persist per-stage checkpoints and use heartbeat through load/run/unload.
4. Verify actual GPU memory and process/model state; quarantine ambiguous
   cleanup, timeouts, or controller crashes. Never auto-release on HTTP 200.
5. Integrate REST/MCP submission, status, cancellation and result retrieval.
6. Run full text -> image -> video -> text on RTX 5090, including failure paths.

Tests: pytest tests/test_gpu_engines.py. All mocked; no GPU UAT claimed.
