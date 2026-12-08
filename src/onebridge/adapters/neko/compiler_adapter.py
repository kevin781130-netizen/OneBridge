from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from typing import Any

from onebridge.adapters.base import (
    AdapterHealth,
    AdapterOutput,
    AdapterRequest,
    AdapterResult,
)
from onebridge.workflow_compiler import analyze_workflow


class NekoWorkflowCompilerAdapter:
    """Local, deterministic ComfyUI workflow analysis; no MCP or GPU access."""

    name = "neko_workflow_compiler"
    version = "0.1.0"

    def capabilities(self) -> list[str]:
        return ["workflow_analysis"]

    def health(self) -> AdapterHealth:
        return AdapterHealth("healthy", "local_workflow_compiler_ready")

    def execute(self, request: AdapterRequest) -> AdapterResult:
        if request.operation != "neko.workflow.analyze":
            raise ValueError("neko_workflow_operation_not_allowlisted")

        supplied = request.inputs.get("neko_arguments", {})
        if not isinstance(supplied, Mapping):
            raise ValueError("neko_workflow_arguments_must_be_object")
        allowed = {"workflow_json", "object_info", "model_candidates", "overrides"}
        if set(supplied) - allowed:
            raise ValueError("neko_workflow_argument_not_allowlisted")
        if "workflow_json" not in supplied:
            raise ValueError("neko_workflow_json_required")

        object_info = supplied.get("object_info")
        if object_info is not None and not isinstance(object_info, Mapping):
            raise ValueError("neko_object_info_must_be_object")
        candidates = supplied.get("model_candidates", [])
        if (
            not isinstance(candidates, Sequence)
            or isinstance(candidates, (str, bytes))
            or len(candidates) > 10_000
            or any(
                not isinstance(item, str) and not isinstance(item, Mapping)
                for item in candidates
            )
        ):
            raise ValueError("neko_model_candidates_invalid")
        overrides = supplied.get("overrides")
        if overrides is not None and not isinstance(overrides, Mapping):
            raise ValueError("neko_workflow_overrides_must_be_object")

        report = analyze_workflow(
            supplied["workflow_json"],
            object_info=object_info,
            model_candidates=candidates,
            overrides=overrides,
        )
        content = json.dumps(
            report,
            ensure_ascii=False,
            sort_keys=True,
            allow_nan=False,
        ).encode("utf-8")
        safe_task_id = re.sub(r"[^A-Za-z0-9_-]", "_", request.task_id)[:80]
        return AdapterResult(
            external_task_id=request.task_id,
            outputs=[
                AdapterOutput(
                    kind="workflow_analysis",
                    media_type="application/json",
                    content=content,
                    filename=f"neko-workflow-{safe_task_id or 'task'}.json",
                )
            ],
            metadata={
                "compiler": "neko_workflow_compiler",
                "node_count": report["node_count"],
                "missing_model_count": len(report["missing_models"]),
                "execution_performed": False,
            },
        )

    def cancel(self, external_task_id: str) -> None:
        raise PermissionError("neko_workflow_analysis_is_synchronous")
