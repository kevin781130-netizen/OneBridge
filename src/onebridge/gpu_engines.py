"""Opt-in host-local lifecycle primitives, not an inference proxy or GPU owner.

Call only from a trusted CPU controller that holds the exclusive GPU lease,
has blocked new inference requests, and has independently drained old work.
Never expose these primitives as agent-facing tools.
"""
from __future__ import annotations

import ipaddress
import json
import math
import urllib.error
import urllib.request
from typing import Any, Callable, Protocol
from urllib.parse import urlsplit


class EngineLifecycleError(RuntimeError):
    pass


class Transport(Protocol):
    def __call__(self, method: str, path: str,
                 payload: dict[str, Any] | None = None) -> Any: ...


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class LocalJSON:
    """Bounded HTTP transport; literal loopback IP only, no proxy/redirect."""
    def __init__(self, base_url: str, *, token: str | None = None,
                 timeout: float = 30):
        try:
            url = urlsplit(base_url)
            ip = ipaddress.ip_address(url.hostname or "")
            if (url.scheme not in {"http", "https"} or not ip.is_loopback
                    or url.username is not None or url.password is not None
                    or url.path not in {"", "/"} or url.query or url.fragment
                    or url.port is None):
                raise ValueError
        except ValueError as exc:
            raise ValueError("literal_loopback_origin_required") from exc
        if not math.isfinite(timeout) or not 0 < timeout <= 300:
            raise ValueError("invalid_timeout")
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout
        self.opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), _NoRedirect())

    def __call__(self, method: str, path: str,
                 payload: dict[str, Any] | None = None) -> Any:
        allowed = (method, path) in {
            ("GET", "/api/v1/models"), ("POST", "/api/v1/models/load"),
            ("POST", "/api/v1/models/unload"), ("POST", "/v1/chat/completions"), ("GET", "/v1/status"),
            ("POST", "/v1/load"), ("POST", "/v1/unload"),
            ("GET", "/queue"), ("POST", "/free"), ("POST", "/prompt"),
        } or (method == "GET" and path.startswith("/history/") and len(path) <= 128 and path[9:].replace("-", "").isalnum())
        if not allowed:
            raise EngineLifecycleError("endpoint_not_allowed")
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        body = None
        if payload is not None:
            body = json.dumps(payload, allow_nan=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base_url + path, data=body,
                                     headers=headers, method=method)
        try:
            with self.opener.open(req, timeout=self.timeout) as response:
                if not 200 <= response.status < 300:
                    raise EngineLifecycleError("engine_http_failure")
                raw = response.read(2 * 1024 * 1024 + 1)
        except urllib.error.HTTPError as exc:
            raise EngineLifecycleError(f"engine_http_{exc.code}") from None
        except (OSError, urllib.error.URLError) as exc:
            raise EngineLifecycleError("engine_transport_failure") from None
        if len(raw) > 2 * 1024 * 1024:
            raise EngineLifecycleError("engine_response_too_large")
        if not raw:
            return None
        try:
            return json.loads(raw)
        except (ValueError, UnicodeError):
            raise EngineLifecycleError("engine_invalid_json") from None


# A trusted host controller must independently verify exclusive lease ownership,
# intake closure and drain. This callback is NOT a user/Bot-supplied boolean.
Guard = Callable[[], None]


def _object(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise EngineLifecycleError("engine_invalid_response")
    return value


class LMStudioLifecycle:
    def __init__(self, transport: Transport, *, guard: Guard):
        self.http = transport
        self.guard = guard

    def loaded_instances(self) -> dict[str, str]:
        rows = _object(self.http("GET", "/api/v1/models")).get("models")
        if not isinstance(rows, list):
            raise EngineLifecycleError("lmstudio_invalid_models")
        found = {}
        for row in rows:
            row = _object(row)
            key, instances = row.get("key"), row.get("loaded_instances")
            if not isinstance(key, str) or not key or not isinstance(instances, list):
                raise EngineLifecycleError("lmstudio_invalid_models")
            for instance in instances:
                ident = _object(instance).get("id")
                if not isinstance(ident, str) or not ident or ident in found:
                    raise EngineLifecycleError("lmstudio_invalid_instance")
                found[ident] = key
        return found

    def load(self, model: str, *, context_length: int | None = None) -> str:
        self.guard()
        if not isinstance(model, str) or not model.strip():
            raise ValueError("invalid_model")
        payload: dict[str, Any] = {"model": model}
        if context_length is not None:
            if type(context_length) is not int or context_length <= 0:
                raise ValueError("invalid_context_length")
            payload["context_length"] = context_length
        before = self.loaded_instances()
        if before:
            raise EngineLifecycleError("lmstudio_residency_not_empty")
        self.guard()
        result = _object(self.http("POST", "/api/v1/models/load", payload))
        ident = result.get("instance_id")
        if result.get("status") != "loaded" or not isinstance(ident, str) or not ident:
            raise EngineLifecycleError("lmstudio_load_unverified")
        self.guard()
        if self.loaded_instances() != {ident: model}:
            raise EngineLifecycleError("lmstudio_load_unverified")
        self.guard()
        return ident

    def unload(self, instance_id: str) -> None:
        self.guard()
        if not isinstance(instance_id, str) or not instance_id:
            raise ValueError("invalid_instance_id")
        before = self.loaded_instances()
        if set(before) - {instance_id}:
            raise EngineLifecycleError("lmstudio_unmanaged_instances")
        if instance_id in before:
            self.guard()
            self.http("POST", "/api/v1/models/unload", {"instance_id": instance_id})
        self.guard()
        if self.loaded_instances():
            raise EngineLifecycleError("lmstudio_unload_unverified")
        self.guard()


class StrataLifecycle:
    """Dedicated serving API only; not the desktop management endpoint."""
    def __init__(self, transport: Transport, *, guard: Guard):
        self.http = transport
        self.guard = guard

    def is_loaded(self) -> bool:
        loaded = _object(self.http("GET", "/v1/status")).get("loaded")
        if type(loaded) is not bool:
            raise EngineLifecycleError("strata_invalid_status")
        return loaded

    def unload(self, model: str) -> None:
        self.guard()
        if not isinstance(model, str) or not model.strip():
            raise ValueError("invalid_model")
        if self.is_loaded():
            self.guard()
            self.http("POST", "/v1/unload", {"model": model})
        self.guard()
        if self.is_loaded():
            raise EngineLifecycleError("strata_unload_unverified")
        self.guard()

    def load(self, model: str) -> None:
        self.guard()
        if not isinstance(model, str) or not model.strip():
            raise ValueError("invalid_model")
        if self.is_loaded():
            raise EngineLifecycleError("strata_residency_not_empty")
        self.guard()
        self.http("POST", "/v1/load", {"model": model})
        self.guard()
        if not self.is_loaded():
            raise EngineLifecycleError("strata_load_unverified")
        self.guard()
        # Boolean residency is not independent proof of requested model identity.
        # A controller must verify the configured model before inference.


class ComfyUILifecycle:
    def __init__(self, transport: Transport, *, guard: Guard):
        self.http = transport
        self.guard = guard

    def assert_queue_empty(self) -> None:
        result = _object(self.http("GET", "/queue"))
        for field in ("queue_running", "queue_pending"):
            value = result.get(field)
            if not isinstance(value, list):
                raise EngineLifecycleError("comfyui_invalid_queue")
            if value:
                raise EngineLifecycleError("comfyui_busy")

    def request_unload(self) -> None:
        """Request cache eviction only; a 200 is NOT completion evidence."""
        self.guard()
        self.assert_queue_empty()
        self.guard()
        self.http("POST", "/free", {"unload_models": True, "free_memory": True})
        self.guard()
        self.assert_queue_empty()
        self.guard()
        # The controller must independently verify actual VRAM release and
        # continued intake closure before releasing the lease.


def require_onebridge_authority(*, authority: str,
                                filmprint_uses_external_authority: bool) -> None:
    """Deployment preflight only; does not discover or disable other owners."""
    if authority != "onebridge" or filmprint_uses_external_authority is not True:
        raise EngineLifecycleError("gpu_authority_unverified")
