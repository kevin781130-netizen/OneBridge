# Optional Pydantic AI task preview (experimental)

Status: candidate proof of concept, not a production integration or a change to the
existing control-plane freeze. The current ecosystem plan keeps MausBot as the
default natural-language entry point. This experiment is not a replacement for it.

## Scope

Text -> local model -> constrained output classification -> existing TaskContract
v1 JSON. The model cannot select arbitrary adapters, assign identities, change
network/approval policy or call tools. The original goal is preserved verbatim.
The preview never persists or dispatches tasks, invokes workers or approves
artifacts. Review the generated contract before using the existing authenticated
task submission API.

The existing artifact kinds are the only choices; new media capabilities,
cross-project workflow planning, commercial providers, API/UI ingress and real
adapter execution are deliberately outside this experiment.

## Install and run locally

```sh
pip install -e '.[task-preview]'
```

LM Studio (replace MODEL with the exact loaded model ID):
```sh
echo "Create a launch page design" | onebridge-task-preview --tenant local --user operator --endpoint http://127.0.0.1:1234/v1 --model MODEL
```

Ollama: use http://127.0.0.1:11434/v1 and the exact installed model name.
The endpoint must be an explicit loopback address; remote inference is disabled.
If local authentication is required, set ONEBRIDGE_PREVIEW_API_KEY. No existing
global provider key is read. The preview has one model request, no model or SDK
retry, a timeout, no tools, no persistent Agent state and no automatic fallback.

## Dependency and license

Uses pydantic-ai-slim[openai] 1.107.11 (MIT) as an optional pinned dependency
rather than copying upstream source; see upstream
https://github.com/pydantic/pydantic-ai/blob/v1.107.11/pydantic_ai_slim/LICENSE.
The base install does not include this extra. Transitive dependency resolution,
SBOM/security checks and platform acceptance remain mandatory before promotion.

## Acceptance gate (not yet qualified)

Run pytest tests/test_task_preview.py; run full existing regression;
install the optional extra and test actual Qwen with both LM Studio and Ollama;
record model ID, endpoint version, request counts, invalid JSON/unsupported
requests and timeout evidence. Compare against existing MausBot -> OneBridge
API path and stop if that path already meets the requirement.
No claims of production readiness until this gate passes.
