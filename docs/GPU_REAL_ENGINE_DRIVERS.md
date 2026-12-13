# Real local engine drivers — phase 4

Added opt-in concrete drivers for two documented local API contracts:

- LM Studio: native v1 model inventory/load/unload plus OpenAI-compatible
  non-streaming chat completions. Each stage requires empty residency, loads
  exactly one instance, validates its identity, runs one request, unloads the
  exact instance, and verifies empty inventory.
- ComfyUI: submits a caller-provided API-format workflow to /prompt, polls
  /history/{prompt_id}, and requests cache eviction through /free only after
  queue completion. A 200 response is not treated as VRAM-release proof;
  controller post-cleanup VRAM admission remains required.

The drivers are not registered as defaults and no local service was contacted.
All transports require literal loopback IP addresses, disable proxy and
redirect behavior, and enforce bounded request timeouts and response sizes.

Strata intentionally has no concrete driver in this phase: its installed
serving API contract/model identity and lifecycle semantics have not been
verified. It must not be inferred from LM Studio's OpenAI compatibility.

ComfyUI workflow JSON is supplied by a trusted caller. This phase does not
provide a workflow editor, asset download, output file materialization, or
cancellation of an in-flight prompt. Timeouts quarantine the GPU lease; no
automatic retry or forced interruption is performed.

Tests use mocked transports only. Before production use, add Windows RTX 5090
UAT against the user's actual LM Studio/ComfyUI versions, verify model keys,
API auth, engine process quiescence, model residency and VRAM delta. Direct
unmanaged clients must be blocked by the host controller for the full lease.
