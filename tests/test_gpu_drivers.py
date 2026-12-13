import pytest

from onebridge.gpu_drivers import ComfyUIWorkflowDriver, LMStudioTextDriver
from onebridge.gpu_engines import EngineLifecycleError
from onebridge.gpu_scheduler import GPURequest


def job(engine, model):
    return GPURequest("r", "GPU-test", engine, model, 1000, "active", "secret", 9999999999)


class Fake:
    def __init__(self, values):
        self.values = iter(values)
        self.calls = []
    def __call__(self, method, path, payload=None):
        self.calls.append((method, path, payload))
        value = next(self.values)
        if isinstance(value, Exception):
            raise value
        return value


def models(*instances):
    return {"models": [{"key": "qwen", "loaded_instances": [{"id": x} for x in instances]}]}


def test_lmstudio_end_to_end_driver():
    api = Fake([models(), {"status": "loaded", "instance_id": "i1"},
                models("i1"), models("i1"),
                {"choices": [{"message": {"content": "hello"}, "finish_reason": "stop"}]},
                models("i1"), {}, models()])
    driver = LMStudioTextDriver()
    driver.http = api
    from onebridge.gpu_engines import LMStudioLifecycle
    driver.lifecycle = LMStudioLifecycle(api, guard=lambda: None)
    j = job("lmstudio", "qwen")
    driver.prepare(j, lambda: None)
    driver.load(j, lambda: None)
    assert driver.ready(j, lambda: None)
    assert driver.run(j, {"messages": [{"role": "user", "content": "hi"}]},
                      lambda: None)["content"] == "hello"
    driver.cleanup(j, lambda: None)
    assert driver.idle(j, lambda: None)
    assert any(call[1] == "/v1/chat/completions" for call in api.calls)


def test_lmstudio_rejects_unmanaged_loaded_model():
    api = Fake([models("someone-else")])
    driver = LMStudioTextDriver()
    from onebridge.gpu_engines import LMStudioLifecycle
    driver.http = api
    driver.lifecycle = LMStudioLifecycle(api, guard=lambda: None)
    with pytest.raises(EngineLifecycleError, match="unmanaged_residency"):
        driver.prepare(job("lmstudio", "qwen"), lambda: None)


def test_comfyui_submits_and_waits_for_history(monkeypatch):
    api = Fake([
        {"queue_running": [], "queue_pending": []},
        {"prompt_id": "1234-abcd"},
        {},
        {"1234-abcd": {"outputs": {"9": {"images": [{"filename": "out.png"}]}}}},
        {"queue_running": [], "queue_pending": []},
        None,
        {"queue_running": [], "queue_pending": []},
    ])
    driver = ComfyUIWorkflowDriver(timeout=2, poll_seconds=0.1)
    driver.http = api
    from onebridge.gpu_engines import ComfyUILifecycle
    driver.lifecycle = ComfyUILifecycle(api, guard=lambda: None)
    j = job("comfyui", "workflow")
    driver.prepare(j, lambda: None)
    result = driver.run(j, {"workflow": {"1": {"class_type": "EmptyLatentImage"}}},
                        lambda: None)
    assert result["prompt_id"] == "1234-abcd"
    driver.cleanup(j, lambda: None)
    assert api.calls[1][1] == "/prompt"
    assert api.calls[3][1] == "/history/1234-abcd"
    assert api.calls[5][1] == "/free"


def test_comfyui_requires_api_workflow():
    driver = ComfyUIWorkflowDriver()
    with pytest.raises(ValueError, match="workflow_required"):
        driver.run(job("comfyui", "workflow"), {}, lambda: None)


def test_comfyui_timeout_fails_closed(monkeypatch):
    api = Fake([{"prompt_id": "1234"}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}])
    driver = ComfyUIWorkflowDriver(timeout=1, poll_seconds=0.1)
    driver.http = api
    with pytest.raises(EngineLifecycleError, match="timeout"):
        driver.run(job("comfyui", "workflow"), {"workflow": {"1": {}}},
                   lambda: None)


def test_guard_is_checked_before_inference():
    api = Fake([])
    driver = LMStudioTextDriver()
    from onebridge.gpu_engines import LMStudioLifecycle
    driver.http = api
    driver.lifecycle = LMStudioLifecycle(api, guard=lambda: None)
    def deny():
        raise EngineLifecycleError("lease_lost")
    with pytest.raises(EngineLifecycleError, match="lease_lost"):
        driver.run(job("lmstudio", "qwen"),
                   {"messages": [{"role": "user", "content": "hi"}]}, deny)
    assert api.calls == []
