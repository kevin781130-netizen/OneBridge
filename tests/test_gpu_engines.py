import pytest

from onebridge.gpu_engines import (
    ComfyUILifecycle, EngineLifecycleError, LMStudioLifecycle, LocalJSON,
    StrataLifecycle, require_onebridge_authority,
)


def guard():
    return None


class Fake:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = []

    def __call__(self, method, path, payload=None):
        self.calls.append((method, path, payload))
        value = next(self.responses)
        if isinstance(value, Exception):
            raise value
        return value


def lm(*ids):
    return {"models": [{"key": "qwen", "loaded_instances": [{"id": i} for i in ids]}]}


def test_lmstudio_verified_load_and_unload():
    api = Fake([lm(), {"status": "loaded", "instance_id": "actual-instance"},
                lm("actual-instance"), lm("actual-instance"), {}, lm()])
    engine = LMStudioLifecycle(api, guard=guard)
    assert engine.load("qwen", context_length=65536) == "actual-instance"
    engine.unload("actual-instance")
    assert api.calls[1] == ("POST", "/api/v1/models/load",
                            {"model": "qwen", "context_length": 65536})
    assert api.calls[4] == ("POST", "/api/v1/models/unload",
                            {"instance_id": "actual-instance"})


def test_lmstudio_refuses_unmanaged_instances():
    api = Fake([lm("owned", "other")])
    with pytest.raises(EngineLifecycleError, match="unmanaged"):
        LMStudioLifecycle(api, guard=guard).unload("owned")
    assert len(api.calls) == 1


def test_lmstudio_rejects_incomplete_unload():
    api = Fake([lm("owned"), {}, lm("owned")])
    with pytest.raises(EngineLifecycleError, match="unload_unverified"):
        LMStudioLifecycle(api, guard=guard).unload("owned")


def test_lmstudio_schema_fails_closed():
    api = Fake([{"data": []}])
    with pytest.raises(EngineLifecycleError, match="invalid_models"):
        LMStudioLifecycle(api, guard=guard).loaded_instances()


def test_strata_load_and_unload():
    api = Fake([{"loaded": False}, {}, {"loaded": True},
                {"loaded": True}, {}, {"loaded": False}])
    engine = StrataLifecycle(api, guard=guard)
    engine.load("qwen")
    engine.unload("qwen")
    assert api.calls[1] == ("POST", "/v1/load", {"model": "qwen"})
    assert api.calls[4] == ("POST", "/v1/unload", {"model": "qwen"})


def test_strata_busy_propagates_without_retry():
    api = Fake([{"loaded": True}, EngineLifecycleError("engine_http_409")])
    with pytest.raises(EngineLifecycleError, match="409"):
        StrataLifecycle(api, guard=guard).unload("qwen")
    assert len(api.calls) == 2


def test_comfy_busy_not_interrupted():
    api = Fake([{"queue_running": [["existing"]], "queue_pending": []}])
    with pytest.raises(EngineLifecycleError, match="comfyui_busy"):
        ComfyUILifecycle(api, guard=guard).request_unload()
    assert len(api.calls) == 1


def test_comfy_free_only_requests_release():
    empty = {"queue_running": [], "queue_pending": []}
    api = Fake([empty, None, empty])
    assert ComfyUILifecycle(api, guard=guard).request_unload() is None
    assert api.calls[1] == ("POST", "/free",
                            {"unload_models": True, "free_memory": True})


def test_guard_blocks_side_effects():
    def blocked():
        raise EngineLifecycleError("intake_not_closed")
    api = Fake([])
    with pytest.raises(EngineLifecycleError, match="intake_not_closed"):
        LMStudioLifecycle(api, guard=blocked).load("qwen")
    assert not api.calls


@pytest.mark.parametrize("url", ["http://localhost:1234", "http://192.168.0.2:1234",
                                "http://127.0.0.1:1234/api", "http://user@127.0.0.1:1234",
                                "http://127.0.0.1:1234?x=1"])
def test_transport_refuses_nonlocal_or_ambiguous_origins(url):
    with pytest.raises(ValueError):
        LocalJSON(url)


def test_transport_allows_loopback_only_fixed_endpoints():
    api = LocalJSON("http://127.0.0.1:1234")
    with pytest.raises(EngineLifecycleError, match="endpoint_not_allowed"):
        api("POST", "/interrupt", {})


def test_authority_requires_explicit_migration():
    with pytest.raises(EngineLifecycleError, match="authority"):
        require_onebridge_authority(authority="filmprint",
                                    filmprint_uses_external_authority=False)
    with pytest.raises(EngineLifecycleError, match="authority"):
        require_onebridge_authority(authority="onebridge",
                                    filmprint_uses_external_authority=False)
    require_onebridge_authority(authority="onebridge",
                                filmprint_uses_external_authority=True)
