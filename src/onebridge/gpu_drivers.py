"""Concrete local inference drivers for LM Studio and ComfyUI.

Only loopback endpoints are used. The host controller must close all other
inference intake before these drivers are invoked under its exclusive lease.
"""
from __future__ import annotations

import math
import time
from typing import Any, Callable

from .gpu_controller import GPUStageDriver, Guard
from .gpu_engines import (
    ComfyUILifecycle, EngineLifecycleError, LMStudioLifecycle, LocalJSON,
)
from .gpu_scheduler import GPURequest


class LMStudioTextDriver:
    """Load one model, run one chat completion, then unload and verify empty."""
    def __init__(self, *, base_url: str = "http://127.0.0.1:1234",
                 token: str | None = None, context_length: int | None = None,
                 timeout: float = 600):
        self.http = LocalJSON(base_url, token=token, timeout=timeout)
        self.lifecycle = LMStudioLifecycle(self.http, guard=lambda: None)
        self.context_length = context_length
        self.timeout = timeout
        self._instance_id: str | None = None

    def prepare(self, job: GPURequest, guard: Guard) -> None:
        guard()
        if self.lifecycle.loaded_instances():
            raise EngineLifecycleError("lmstudio_has_unmanaged_residency")

    def idle(self, job: GPURequest, guard: Guard) -> bool:
        guard()
        return not self.lifecycle.loaded_instances()

    def load(self, job: GPURequest, guard: Guard) -> None:
        guard()
        self._instance_id = self.lifecycle.load(
            job.model, context_length=self.context_length)

    def ready(self, job: GPURequest, guard: Guard) -> bool:
        guard()
        return (self._instance_id is not None
                and self.lifecycle.loaded_instances() == {self._instance_id: job.model})

    def run(self, job: GPURequest, payload: dict[str, Any],
            guard: Guard) -> dict[str, Any]:
        guard()
        messages = payload.get("messages")
        if not isinstance(messages, list) or not messages:
            raise ValueError("messages_required")
        if any(not isinstance(m, dict) or m.get("role") not in
               {"system", "user", "assistant"} or not isinstance(m.get("content"), str)
               for m in messages):
            raise ValueError("invalid_messages")
        body: dict[str, Any] = {"model": job.model, "messages": messages,
                                "stream": False}
        for key in ("temperature", "top_p", "max_tokens"):
            if key in payload:
                body[key] = payload[key]
        guard()
        result = self.http("POST", "/v1/chat/completions", body)
        guard()
        if not isinstance(result, dict):
            raise EngineLifecycleError("lmstudio_invalid_completion")
        choices = result.get("choices")
        if not isinstance(choices, list) or not choices:
            raise EngineLifecycleError("lmstudio_empty_completion")
        message = choices[0].get("message") if isinstance(choices[0], dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise EngineLifecycleError("lmstudio_invalid_completion")
        return {"model": job.model, "content": content,
                "finish_reason": choices[0].get("finish_reason")}

    def cleanup(self, job: GPURequest, guard: Guard) -> None:
        guard()
        if self._instance_id is None:
            raise EngineLifecycleError("lmstudio_instance_missing")
        self.lifecycle.unload(self._instance_id)
        self._instance_id = None
        guard()


class ComfyUIWorkflowDriver:
    """Submit a supplied ComfyUI API workflow and wait for its history record."""
    def __init__(self, *, base_url: str = "http://127.0.0.1:8188",
                 timeout: float = 3600, poll_seconds: float = 2):
        if not math.isfinite(timeout) or not 1 <= timeout <= 24 * 3600:
            raise ValueError("invalid_generation_timeout")
        if not math.isfinite(poll_seconds) or not 0.1 <= poll_seconds <= 60:
            raise ValueError("invalid_poll_interval")
        self.http = LocalJSON(base_url, timeout=min(timeout, 300))
        self.lifecycle = ComfyUILifecycle(self.http, guard=lambda: None)
        self.timeout = timeout
        self.poll_seconds = poll_seconds

    def prepare(self, job: GPURequest, guard: Guard) -> None:
        guard()
        self.lifecycle.assert_queue_empty()

    def idle(self, job: GPURequest, guard: Guard) -> bool:
        guard()
        self.lifecycle.assert_queue_empty()
        return True

    def load(self, job: GPURequest, guard: Guard) -> None:
        # ComfyUI loads checkpoint/LoRA/etc. from the submitted workflow.
        guard()

    def ready(self, job: GPURequest, guard: Guard) -> bool:
        guard()
        self.lifecycle.assert_queue_empty()
        return True

    def run(self, job: GPURequest, payload: dict[str, Any],
            guard: Guard) -> dict[str, Any]:
        workflow = payload.get("workflow")
        if not isinstance(workflow, dict) or not workflow:
            raise ValueError("comfyui_api_workflow_required")
        guard()
        accepted = self.http("POST", "/prompt", {"prompt": workflow})
        if not isinstance(accepted, dict) or not isinstance(accepted.get("prompt_id"), str):
            raise EngineLifecycleError("comfyui_prompt_not_accepted")
        prompt_id = accepted["prompt_id"]
        deadline = time.monotonic() + self.timeout
        while time.monotonic() < deadline:
            guard()
            history = self.http("GET", "/history/" + prompt_id)
            if not isinstance(history, dict):
                raise EngineLifecycleError("comfyui_invalid_history")
            record = history.get(prompt_id)
            if isinstance(record, dict) and isinstance(record.get("outputs"), dict):
                return {"prompt_id": prompt_id, "outputs": record["outputs"]}
            time.sleep(self.poll_seconds)
        raise EngineLifecycleError("comfyui_generation_timeout")

    def cleanup(self, job: GPURequest, guard: Guard) -> None:
        guard()
        self.lifecycle.request_unload()
        guard()
