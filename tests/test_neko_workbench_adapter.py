from __future__ import annotations

import json
from pathlib import Path

import pytest

from onebridge.adapters.base import AdapterRequest
from onebridge.adapters.factory import build_adapter_registry
from onebridge.adapters.neko import (
    NEKO_AUTH_CAPABILITY,
    NekoWorkbenchAdapter,
    NekoWorkbenchConfig,
)
from onebridge.adapters.neko.policy import (
    prepare_neko_arguments,
    resolve_neko_operation,
)
from onebridge.adapters.neko.policy import NekoOperationRule
from onebridge.adapters.neko import NekoWorkbenchConfig as Config
from onebridge.config import Settings


class FakeMcpClient:
    def __init__(self, *, authenticated: bool = True) -> None:
        self.authenticated = authenticated
        self.initialize_calls = 0
        self.calls: list[tuple[str, dict]] = []

    def initialize(self) -> dict:
        self.initialize_calls += 1
        capabilities = {"tools": {}}
        if self.authenticated:
            capabilities["experimental"] = {
                "onebridge": {"authentication": NEKO_AUTH_CAPABILITY}
            }
        return {
            "capabilities": capabilities,
            "protocolVersion": "2025-06-18",
        }

    def call_tool(self, name: str, arguments: dict) -> dict:
        self.calls.append((name, arguments))
        return {
            "content": [
                {"type": "text", "text": json.dumps({"ok": True})}
            ]
        }


def make_config() -> NekoWorkbenchConfig:
    return NekoWorkbenchConfig(
        mcp_url="http://127.0.0.1:18188/mcp",
        bearer_token="t" * 40,
    )


def make_request(
    operation: str = "neko.presets.list",
    arguments: dict | None = None,
) -> AdapterRequest:
    return AdapterRequest(
        task_id="task_test_01",
        project_id="project_test_01",
        goal="Inspect local Neko workbench metadata",
        operation=operation,
        inputs={"neko_arguments": arguments or {}},
    )


def test_config_rejects_non_loopback_endpoint() -> None:
    with pytest.raises(ValueError, match="neko_mcp_endpoint_blocked"):
        NekoWorkbenchConfig(
            mcp_url="http://192.168.1.20:18188/mcp",
            bearer_token="t" * 40,
        )


def test_config_requires_strong_bearer_token() -> None:
    with pytest.raises(ValueError, match="neko_mcp_bearer_token_invalid"):
        NekoWorkbenchConfig(
            mcp_url="http://127.0.0.1:18188/mcp",
            bearer_token="short",
        )


def test_policy_allows_only_explicit_read_operations() -> None:
    rule = resolve_neko_operation("neko.presets.list")
    assert rule.tool_name == "list_presets"

    with pytest.raises(PermissionError, match="pre_execution_approval"):
        resolve_neko_operation("neko.image.generate")

    with pytest.raises(ValueError, match="not_allowlisted"):
        resolve_neko_operation("neko.unknown")


def test_argument_policy_blocks_path_and_privileged_flags() -> None:
    rule = resolve_neko_operation("neko.workflow.inspect")
    with pytest.raises(ValueError, match="not_allowlisted"):
        prepare_neko_arguments(rule, {"workflowPath": "/etc/passwd"})

    lora_rule = resolve_neko_operation("neko.loras.list")
    with pytest.raises(ValueError, match="not_allowlisted"):
        prepare_neko_arguments(lora_rule, {"includeLocalFiles": True})


def test_argument_policy_forces_safe_prompt_and_lora_defaults() -> None:
    prompt_rule = resolve_neko_operation("neko.prompt.search")
    prompt_args = prepare_neko_arguments(
        prompt_rule,
        {"kind": "templates", "query": "portrait"},
    )
    assert prompt_args["includeNsfw"] is False

    lora_rule = resolve_neko_operation("neko.loras.list")
    lora_args = prepare_neko_arguments(lora_rule, {"limit": 20})
    assert lora_args["includeLocalFiles"] is False


def test_adapter_fails_closed_without_server_auth_capability() -> None:
    client = FakeMcpClient(authenticated=False)
    adapter = NekoWorkbenchAdapter(client=client, config=make_config())

    assert adapter.health().status == "blocked"
    with pytest.raises(PermissionError, match="bearer_auth_not_verified"):
        adapter.execute(make_request())

    assert client.calls == []


def test_adapter_executes_allowlisted_read_only_operation() -> None:
    client = FakeMcpClient(authenticated=True)
    adapter = NekoWorkbenchAdapter(client=client, config=make_config())

    result = adapter.execute(
        make_request("neko.presets.list", {"query": "portrait"})
    )

    assert result.outputs[0].kind == "content"
    assert result.outputs[0].media_type == "application/json"
    payload = json.loads(result.outputs[0].content)
    assert payload["tool"] == "list_presets"
    assert client.calls == [("list_presets", {"query": "portrait"})]


def test_mutating_operation_is_denied_before_network_call() -> None:
    client = FakeMcpClient(authenticated=True)
    adapter = NekoWorkbenchAdapter(client=client, config=make_config())

    with pytest.raises(PermissionError, match="pre_execution_approval"):
        adapter.execute(make_request("neko.comfy.control", {"action": "stop"}))

    assert client.initialize_calls == 0
    assert client.calls == []


def test_factory_registers_neko_only_with_complete_configuration(
    tmp_path: Path,
) -> None:
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'db.sqlite'}",
        state_root=tmp_path,
        storage_root=tmp_path / "objects",
        checkpoint_root=tmp_path / "checkpoints",
        audit_log=tmp_path / "audit.jsonl",
        identity_db=tmp_path / "identity.db",
    )
    settings.neko_workbench_mcp_url = "http://127.0.0.1:18188/mcp"
    settings.neko_workbench_mcp_token = "t" * 40

    registry = build_adapter_registry(settings)

    assert isinstance(registry.get("neko_workbench"), NekoWorkbenchAdapter)
    assert registry.get("neko_workbench").health().status == "blocked"


def test_factory_rejects_partial_neko_configuration(tmp_path: Path) -> None:
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'db.sqlite'}",
        state_root=tmp_path,
        storage_root=tmp_path / "objects",
        checkpoint_root=tmp_path / "checkpoints",
        audit_log=tmp_path / "audit.jsonl",
        identity_db=tmp_path / "identity.db",
    )
    settings.neko_workbench_mcp_url = "http://127.0.0.1:18188/mcp"

    with pytest.raises(ValueError, match="requires both"):
        build_adapter_registry(settings)
