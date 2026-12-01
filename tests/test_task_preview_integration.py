"""Exercise the actual SDK against an in-memory OpenAI-compatible transport."""
import asyncio
import json
import os

import pytest

if os.getenv("ONEBRIDGE_REQUIRE_PREVIEW_EXTRA") == "1":
    import pydantic_ai
else:
    pydantic_ai = pytest.importorskip("pydantic_ai")

import httpx
from pydantic_ai.exceptions import AgentRunError
from onebridge.contracts import TaskContext
from onebridge.task_preview import infer_local, preview_task


@pytest.fixture
def mock_model(monkeypatch):
    real_client = httpx.AsyncClient
    calls = []
    monkeypatch.delenv("ONEBRIDGE_PREVIEW_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "must-not-use-global-key")

    def install(content, *, status=200):
        def handle(request):
            calls.append(request)
            assert str(request.url) == "http://127.0.0.1:1234/v1/chat/completions"
            assert request.headers["authorization"] == "Bearer local-only"
            body = json.loads(request.content)
            assert body["model"] == "local-test-model"
            assert not body.get("tools")
            assert body.get("max_tokens") == 2048 or body.get("max_completion_tokens") == 2048
            if status != 200:
                return httpx.Response(status, json={"error": {"message": "simulated error"}})
            return httpx.Response(200, json={
                "id": "chatcmpl-test",
                "object": "chat.completion",
                "created": 1,
                "model": "local-test-model",
                "choices": [{
                    "index": 0, "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop"
                }],
                "usage": {"prompt_tokens": 40, "completion_tokens": 10, "total_tokens": 50}
            })

        class MockClient(real_client):
            def __init__(self, *args, **kwargs):
                assert kwargs["trust_env"] is False
                assert kwargs["follow_redirects"] is False
                super().__init__(*args, transport=httpx.MockTransport(handle), **kwargs)

        monkeypatch.setattr(httpx, "AsyncClient", MockClient)
        return calls

    return install


async def infer(goal):
    return await infer_local(
        goal, endpoint="http://127.0.0.1:1234/v1", model_name="local-test-model"
    )


def test_actual_sdk_generates_existing_contract(mock_model):
    calls = mock_model('{"required_outputs":["design"]}')
    goal = "建立動畫片頭"
    context = TaskContext(tenant_id="local", user_id="operator")
    task = asyncio.run(preview_task(goal, context, infer))
    assert task.input.goal == goal
    assert task.input.required_outputs == ["design"]
    assert task.context == context
    assert task.policy.network == "disabled"
    assert task.policy.approval == "before_publish"
    assert len(calls) == 1


@pytest.mark.parametrize("content", [
    "not JSON",
    '{"required_outputs":["release"]}',
    '{"required_outputs":["code"],"policy":{"approval":"none"}}',
])
def test_actual_sdk_invalid_output_fails_without_retry(mock_model, content):
    calls = mock_model(content)
    with pytest.raises(AgentRunError):
        asyncio.run(infer("Create a design"))
    assert len(calls) == 1


def test_actual_sdk_http_failure_does_not_retry(mock_model):
    calls = mock_model(None, status=503)
    with pytest.raises(AgentRunError):
        asyncio.run(infer("Create a design"))
    assert len(calls) == 1
