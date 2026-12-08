from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class NekoOperationRule:
    tool_name: str
    allowed_arguments: frozenset[str]
    forced_arguments: tuple[tuple[str, Any], ...] = ()
    output_kind: str = "content"


_READ_ONLY_OPERATIONS: dict[str, NekoOperationRule] = {
    "neko.workbench.status": NekoOperationRule(
        "workbench_status",
        frozenset(),
    ),
    "neko.presets.list": NekoOperationRule(
        "list_presets",
        frozenset({"category", "query"}),
    ),
    "neko.workflow.inspect": NekoOperationRule(
        "inspect_workflow",
        frozenset({"presetId"}),
    ),
    "neko.prompt.search": NekoOperationRule(
        "search_prompt_forge",
        frozenset(
            {"kind", "query", "category", "tags", "positivePrompt", "limit"}
        ),
        forced_arguments=(("includeNsfw", False),),
    ),
    "neko.models.list": NekoOperationRule(
        "list_models",
        frozenset({"category", "query", "limit"}),
    ),
    "neko.loras.list": NekoOperationRule(
        "list_loras_and_recipes",
        frozenset({"family", "category", "query", "limit"}),
        forced_arguments=(("includeLocalFiles", False),),
    ),
    "neko.generation.status": NekoOperationRule(
        "get_generation_status",
        frozenset({"promptId"}),
    ),
}

_MUTATING_OPERATIONS = frozenset(
    {
        "neko.comfy.control",
        "neko.image.generate",
        "neko.recipe.save",
        "neko.ui.push",
    }
)

_STRING_ARGUMENTS = frozenset(
    {
        "category",
        "query",
        "presetId",
        "kind",
        "positivePrompt",
        "family",
        "promptId",
    }
)
_PROMPT_FORGE_KINDS = frozenset(
    {"tags", "characters", "presets", "templates", "smart_negative", "moss_caption"}
)


def resolve_neko_operation(operation: str) -> NekoOperationRule:
    name = str(operation or "").strip()
    if name in _MUTATING_OPERATIONS:
        raise PermissionError("neko_operation_requires_pre_execution_approval")
    rule = _READ_ONLY_OPERATIONS.get(name)
    if rule is None:
        raise ValueError("neko_operation_not_allowlisted")
    return rule


def prepare_neko_arguments(
    rule: NekoOperationRule,
    supplied: Mapping[str, Any] | None,
) -> dict[str, Any]:
    if supplied is None:
        supplied = {}
    if not isinstance(supplied, Mapping):
        raise ValueError("neko_arguments_must_be_an_object")

    arguments = dict(supplied)
    unexpected = set(arguments) - rule.allowed_arguments
    if unexpected:
        raise ValueError("neko_argument_not_allowlisted")

    for key, value in arguments.items():
        if key in _STRING_ARGUMENTS:
            if not isinstance(value, str) or len(value) > 12000:
                raise ValueError(f"neko_argument_invalid:{key}")
        elif key == "limit":
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError("neko_argument_invalid:limit")
            if not 1 <= value <= 100:
                raise ValueError("neko_argument_out_of_range:limit")
        elif key == "tags":
            if (
                not isinstance(value, list)
                or len(value) > 64
                or any(not isinstance(item, str) or len(item) > 100 for item in value)
            ):
                raise ValueError("neko_argument_invalid:tags")

    kind = arguments.get("kind")
    if kind is not None and kind not in _PROMPT_FORGE_KINDS:
        raise ValueError("neko_argument_invalid:kind")

    for key, value in rule.forced_arguments:
        arguments[key] = value

    return arguments
