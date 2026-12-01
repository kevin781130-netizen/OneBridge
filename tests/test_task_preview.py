import asyncio

import pytest
from pydantic import ValidationError

from onebridge.contracts import TaskContext
from onebridge.task_preview import TaskIntent, local_model_url, preview_task


@pytest.mark.parametrize("url", [
    "http://127.0.0.1:1234/v1",
    "http://127.0.0.1:11434/v1/",
    "http://[::1]:1234/v1",
])
def test_loopback_only_accepts_explicit_model_endpoint(url):
    assert local_model_url(url).endswith("/v1/")


@pytest.mark.parametrize("url", [
    "https://api.openai.com/v1",
    "http://localhost:1234/v1",
    "http://127.0.0.1/v1",
    "http://127.0.0.1:1234/v1?x=1",
    "http://name@127.0.0.1:1234/v1",
    "http://127.0.0.1:1234/other",
    "file:///v1",
])
def test_disallows_other_endpoints(url):
    with pytest.raises(ValueError):
        local_model_url(url)


@pytest.mark.parametrize("payload", [
    {"required_outputs": ["release"]},
    {"required_outputs": ["code", "code"]},
    {"required_outputs": ["code"], "policy": {"approval": "none"}},
    {"required_outputs": ["design"], "tenant_id": "other"},
])
def test_rejects_invalid_or_privileged_model_fields(payload):
    with pytest.raises(ValidationError):
        TaskIntent.model_validate(payload)


def test_preview_preserves_goal_identity_and_policy():
    goal = "建立動畫片頭"
    context = TaskContext(tenant_id="local", user_id="operator")

    async def infer(text):
        assert text == goal
        return TaskIntent(required_outputs=["design"])

    task = asyncio.run(preview_task(goal, context, infer))
    assert task.input.goal == goal
    assert task.input.required_outputs == ["design"]
    assert task.context == context
    assert task.context is not context
    assert task.operation == "project.create"
    assert task.policy.approval == "before_publish"
    assert task.policy.network == "disabled"


@pytest.mark.parametrize("goal", ["", "   ", "x" * 20_001])
def test_invalid_input_never_calls_inference(goal):
    async def infer(text):
        pytest.fail("invalid goal reached inference")
    with pytest.raises(ValueError):
        asyncio.run(preview_task(goal, TaskContext(tenant_id="t", user_id="u"), infer))


def test_unsupported_intent_fails_closed():
    async def infer(text):
        return TaskIntent(required_outputs=[])
    with pytest.raises(ValueError, match="unsupported"):
        asyncio.run(preview_task("render video", TaskContext(tenant_id="t", user_id="u"), infer))
