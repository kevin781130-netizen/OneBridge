from __future__ import annotations

import json
import re
from typing import Any

from onebridge.adapters.base import (
    AdapterHealth,
    AdapterOutput,
    AdapterRequest,
    AdapterResult,
)
from onebridge.mcp_http import McpHttpClient

from .config import NekoWorkbenchConfig
from .policy import prepare_neko_arguments, resolve_neko_operation


NEKO_AUTH_CAPABILITY = "bearer-v1"


class NekoWorkbenchAdapter:
    """Fail-closed OneBridge adapter for the Neko Workbench MCP endpoint.

    The current upstream Neko release does not advertise or enforce the
    OneBridge bearer-auth contract. Until that server-side patch is deployed,
    health is reported as blocked and no MCP tool can be executed.
    """

    name = "neko_workbench"
    version = "0.1.0"

    def __init__(
        self,
        *,
        client: McpHttpClient,
        config: NekoWorkbenchConfig,
    ) -> None:
        self._client = client
        self._config = config
        self._auth_verified = False

    def capabilities(self) -> list[str]:
        return ["content"]

    def _verify_authentication_contract(self) -> None:
        if self._auth_verified:
            return

        result = self._client.initialize()
        capabilities = (
            result.get("capabilities", {})
            if isinstance(result, dict)
            else {}
        )
        experimental = (
            capabilities.get("experimental", {})
            if isinstance(capabilities, dict)
            else {}
        )
        onebridge = (
            experimental.get("onebridge", {})
            if isinstance(experimental, dict)
            else {}
        )
        authentication = (
            onebridge.get("authentication")
            if isinstance(onebridge, dict)
            else None
        )
        if authentication != NEKO_AUTH_CAPABILITY:
            raise PermissionError("neko_mcp_bearer_auth_not_verified")

        self._auth_verified = True

    def health(self) -> AdapterHealth:
        try:
            self._verify_authentication_contract()
        except PermissionError:
            return AdapterHealth(
                "blocked",
                "neko_mcp_bearer_auth_not_verified",
            )
        except Exception:
            return AdapterHealth(
                "unhealthy",
                "neko_mcp_unreachable_or_invalid_response",
            )
        return AdapterHealth(
            "healthy",
            "neko_mcp_bearer_auth_verified",
        )

    def execute(self, request: AdapterRequest) -> AdapterResult:
        rule = resolve_neko_operation(request.operation)
        supplied = request.inputs.get("neko_arguments", {})
        arguments = prepare_neko_arguments(rule, supplied)

        self._verify_authentication_contract()
        result = self._client.call_tool(rule.tool_name, arguments)
        if not isinstance(result, dict):
            raise ValueError("neko_mcp_tool_result_invalid")

        payload = {
            "adapter": self.name,
            "operation": request.operation,
            "tool": rule.tool_name,
            "result": result,
        }
        content = json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            allow_nan=False,
        ).encode("utf-8")
        safe_task_id = re.sub(r"[^A-Za-z0-9_-]", "_", request.task_id)[:80]
        filename = f"neko-{safe_task_id or 'task'}.json"

        return AdapterResult(
            external_task_id=request.task_id,
            outputs=[
                AdapterOutput(
                    kind=rule.output_kind,
                    media_type="application/json",
                    content=content,
                    filename=filename,
                )
            ],
            metadata={
                "mcp_tool": rule.tool_name,
                "authentication": NEKO_AUTH_CAPABILITY,
            },
        )

    def cancel(self, external_task_id: str) -> None:
        raise PermissionError("neko_cancel_requires_approved_control_path")
