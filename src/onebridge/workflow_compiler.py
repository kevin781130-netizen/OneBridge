from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from copy import deepcopy
from dataclasses import asdict, dataclass
from typing import Any


MAX_WORKFLOW_BYTES = 8 * 1024 * 1024
MAX_NODES = 10_000
MAX_LINKS = 50_000
MAX_SUBGRAPHS = 1_000
MAX_SUBGRAPH_DEPTH = 8

LINK_ONLY_TYPES = frozenset(
    {
        "MODEL", "CLIP", "VAE", "CONDITIONING", "LATENT", "IMAGE", "MASK",
        "CONTROL_NET", "SIGMAS", "GUIDER", "NOISE", "SAMPLER", "SCHEDULER",
        "UPSCALE_MODEL", "CLIP_VISION", "CLIP_VISION_OUTPUT", "STYLE_MODEL",
        "AUDIO", "*",
    }
)
CONTROL_AFTER_GENERATE_VALUES = frozenset(
    {"fixed", "increment", "decrement", "randomize"}
)
MODEL_FILE_EXTENSIONS = (
    ".safetensors", ".ckpt", ".pt", ".pth", ".bin", ".gguf", ".onnx", ".sft"
)

DIFFUSION_LOADER_FIELDS = {
    "UNETLoader": "unet_name",
    "UnetLoaderGGUF": "unet_name",
    "UNETLoaderGGUF": "unet_name",
    "DiffusionModelLoader": "model_name",
    "DiffusionModelLoaderKJ": "model_name",
    "WanVideoModelLoader": "model",
    "HunyuanVideoModelLoader": "model",
    "HyVideoModelLoader": "model",
    "LTXVLoader": "model_name",
    "NunchakuFluxDiTLoader": "model_path",
    "NunchakuQwenImageDiTLoader": "model_name",
}
CHECKPOINT_LOADER_FIELDS = {
    "CheckpointLoaderSimple": "ckpt_name",
    "CheckpointLoader": "ckpt_name",
    "CheckpointLoaderNF4": "ckpt_name",
    "ImageOnlyCheckpointLoader": "ckpt_name",
    "unCLIPCheckpointLoader": "ckpt_name",
    "CheckpointLoaderSimpleShared": "ckpt_name",
}
FALLBACK_WIDGET_SPECS: dict[str, tuple[tuple[str, str], ...]] = {
    "UNETLoader": (("unet_name", "COMBO"), ("weight_dtype", "COMBO")),
    "CheckpointLoaderSimple": (("ckpt_name", "COMBO"),),
    "CLIPLoader": (("clip_name", "COMBO"), ("type", "COMBO"), ("device", "COMBO")),
    "VAELoader": (("vae_name", "COMBO"),),
    "LoraLoaderModelOnly": (("lora_name", "COMBO"), ("strength_model", "FLOAT")),
    "LoraLoader": (
        ("lora_name", "COMBO"), ("strength_model", "FLOAT"), ("strength_clip", "FLOAT")
    ),
    "EmptyLatentImage": (
        ("width", "INT"), ("height", "INT"), ("batch_size", "INT")
    ),
    "CLIPTextEncode": (("text", "STRING"),),
    "KSampler": (
        ("seed", "INT"), ("steps", "INT"), ("cfg", "FLOAT"),
        ("sampler_name", "COMBO"), ("scheduler", "COMBO"), ("denoise", "FLOAT")
    ),
    "RandomNoise": (("noise_seed", "INT"),),
    "SaveImage": (("filename_prefix", "STRING"),),
    "LoadImage": (("image", "COMBO"),),
    "ControlNetLoader": (("control_net_name", "COMBO"),),
    "UpscaleModelLoader": (("model_name", "COMBO"),),
}


@dataclass(frozen=True, slots=True)
class WidgetSpec:
    name: str
    value_type: str
    options: tuple[str, ...] = ()
    minimum: float | None = None
    maximum: float | None = None
    step: float | None = None
    multiline: bool = False
    control_after_generate: bool = False


@dataclass(frozen=True, slots=True)
class ModelDependency:
    node_id: str
    node_title: str
    node_type: str
    category: str
    filename: str
    active: bool


@dataclass(frozen=True, slots=True)
class ModelMatch:
    dependency: ModelDependency
    found: bool
    matched_path: str | None = None
    suggested_match: str | None = None


def _json_bytes(value: Any) -> bytes:
    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("workflow_json_not_serializable") from exc


def parse_workflow_json(raw_workflow: str | bytes | Mapping[str, Any]) -> dict[str, Any]:
    """Parse and validate a ComfyUI LiteGraph workflow without mutating its input."""

    if isinstance(raw_workflow, bytes):
        if len(raw_workflow) > MAX_WORKFLOW_BYTES:
            raise ValueError("workflow_json_too_large")
        try:
            text = raw_workflow.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("workflow_json_invalid_encoding") from exc
        try:
            value = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ValueError("workflow_json_invalid") from exc
    elif isinstance(raw_workflow, str):
        if len(raw_workflow.encode("utf-8")) > MAX_WORKFLOW_BYTES:
            raise ValueError("workflow_json_too_large")
        try:
            value = json.loads(raw_workflow)
        except json.JSONDecodeError as exc:
            raise ValueError("workflow_json_invalid") from exc
    elif isinstance(raw_workflow, Mapping):
        encoded = _json_bytes(raw_workflow)
        if len(encoded) > MAX_WORKFLOW_BYTES:
            raise ValueError("workflow_json_too_large")
        value = json.loads(encoded)
    else:
        raise ValueError("workflow_json_must_be_object_or_json_text")

    if not isinstance(value, dict):
        raise ValueError("workflow_root_must_be_object")
    nodes = value.get("nodes", [])
    links = value.get("links", [])
    if not isinstance(nodes, list) or not isinstance(links, list):
        raise ValueError("workflow_nodes_and_links_must_be_arrays")
    if len(nodes) > MAX_NODES:
        raise ValueError("workflow_node_limit_exceeded")
    if len(links) > MAX_LINKS:
        raise ValueError("workflow_link_limit_exceeded")

    seen_node_ids: set[int] = set()
    for node in nodes:
        if not isinstance(node, dict):
            raise ValueError("workflow_node_must_be_object")
        node_id = node.get("id")
        if isinstance(node_id, bool) or not isinstance(node_id, int):
            raise ValueError("workflow_node_id_invalid")
        if node_id in seen_node_ids:
            raise ValueError("workflow_node_id_duplicate")
        seen_node_ids.add(node_id)
        if not isinstance(node.get("type"), str) or not node["type"].strip():
            raise ValueError("workflow_node_type_invalid")
        for field_name in ("inputs", "outputs"):
            field_value = node.get(field_name, [])
            if not isinstance(field_value, list):
                raise ValueError(f"workflow_{field_name}_must_be_array")

    definitions = value.get("definitions", {})
    if definitions is not None and not isinstance(definitions, dict):
        raise ValueError("workflow_definitions_must_be_object")
    subgraphs = (definitions or {}).get("subgraphs", [])
    if not isinstance(subgraphs, list):
        raise ValueError("workflow_subgraphs_must_be_array")
    if len(subgraphs) > MAX_SUBGRAPHS:
        raise ValueError("workflow_subgraph_limit_exceeded")
    return deepcopy(value)


def _node_id(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("workflow_link_node_id_invalid")
    return value


def _slot_index(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("workflow_link_slot_invalid")
    return value


def _normalize_link(raw: Any) -> tuple[int, int, int, int, int, str] | None:
    if isinstance(raw, Mapping):
        values = (
            raw.get("id"),
            raw.get("origin_id"),
            raw.get("origin_slot"),
            raw.get("target_id"),
            raw.get("target_slot"),
            raw.get("type", "*"),
        )
    elif isinstance(raw, Sequence) and not isinstance(raw, (str, bytes)):
        if len(raw) < 5:
            return None
        values = (*raw[:5], raw[5] if len(raw) > 5 else "*")
    else:
        return None

    link_id, origin_id, origin_slot, target_id, target_slot, link_type = values
    if isinstance(link_id, bool) or not isinstance(link_id, int):
        raise ValueError("workflow_link_id_invalid")
    if link_id < 0:
        raise ValueError("workflow_link_id_invalid")
    return (
        link_id,
        _node_id(origin_id),
        _slot_index(origin_slot),
        _node_id(target_id),
        _slot_index(target_slot),
        str(link_type or "*"),
    )


def _subgraph_endpoint_id(value: Any, default: int) -> int:
    if isinstance(value, Mapping):
        value = value.get("id", default)
    if value is None:
        return default
    return _node_id(value)


def _is_widget_input(item: Mapping[str, Any]) -> bool:
    widget = item.get("widget")
    if isinstance(widget, Mapping) and isinstance(widget.get("name"), str):
        return True
    input_type = item.get("type")
    return isinstance(input_type, str) and input_type not in LINK_ONLY_TYPES


def _outer_widget_values(node: Mapping[str, Any]) -> dict[int, Any]:
    inputs = node.get("inputs", [])
    values = node.get("widgets_values", [])
    result: dict[int, Any] = {}
    if isinstance(values, Mapping):
        for index, item in enumerate(inputs):
            if not isinstance(item, Mapping):
                continue
            widget = item.get("widget")
            name = widget.get("name") if isinstance(widget, Mapping) else None
            key = name if isinstance(name, str) else item.get("name")
            if isinstance(key, str) and key in values:
                result[index] = values[key]
        return result

    if not isinstance(values, list):
        return result
    value_index = 0
    for input_index, item in enumerate(inputs):
        if not isinstance(item, Mapping) or not _is_widget_input(item):
            continue
        if value_index < len(values):
            result[input_index] = values[value_index]
            value_index += 1
            if (
                value_index < len(values)
                and isinstance(values[value_index], str)
                and values[value_index] in CONTROL_AFTER_GENERATE_VALUES
            ):
                value_index += 1
    return result


def _set_widget_value(
    node: dict[str, Any],
    target_slot: int,
    value: Any,
) -> None:
    inputs = node.get("inputs", [])
    if target_slot >= len(inputs) or not isinstance(inputs[target_slot], Mapping):
        raise ValueError("workflow_subgraph_target_input_missing")
    target_input = inputs[target_slot]
    widget = target_input.get("widget")
    widget_name = widget.get("name") if isinstance(widget, Mapping) else None
    if not isinstance(widget_name, str):
        widget_name = target_input.get("name")

    values = node.get("widgets_values")
    if isinstance(values, dict):
        if isinstance(widget_name, str):
            values[widget_name] = value
        return
    if not isinstance(values, list):
        values = []
        node["widgets_values"] = values

    value_index = 0
    for input_index, item in enumerate(inputs):
        if not isinstance(item, Mapping) or not _is_widget_input(item):
            continue
        if input_index == target_slot:
            while len(values) <= value_index:
                values.append(None)
            values[value_index] = value
            return
        value_index += 1
        if (
            value_index < len(values)
            and isinstance(values[value_index], str)
            and values[value_index] in CONTROL_AFTER_GENERATE_VALUES
        ):
            value_index += 1


def _rebuild_link_indexes(
    nodes: list[dict[str, Any]],
    links: list[tuple[int, int, int, int, int, str]],
) -> None:
    by_id = {node["id"]: node for node in nodes}
    input_links: dict[tuple[int, int], int] = {}
    output_links: dict[tuple[int, int], list[int]] = {}
    for link_id, origin_id, origin_slot, target_id, target_slot, _ in links:
        if target_id not in by_id or origin_id not in by_id:
            raise ValueError("workflow_link_node_missing")
        input_links[(target_id, target_slot)] = link_id
        output_links.setdefault((origin_id, origin_slot), []).append(link_id)

    for node in nodes:
        for index, item in enumerate(node.get("inputs", [])):
            if isinstance(item, dict):
                item["link"] = input_links.get((node["id"], index))
        for index, item in enumerate(node.get("outputs", [])):
            if isinstance(item, dict):
                item["links"] = output_links.get((node["id"], index), [])


def flatten_subgraphs(
    raw_workflow: str | bytes | Mapping[str, Any],
    *,
    max_depth: int = MAX_SUBGRAPH_DEPTH,
) -> dict[str, Any]:
    """Flatten ComfyUI subgraph instances and preserve their external connections."""

    if isinstance(max_depth, bool) or not isinstance(max_depth, int) or not 1 <= max_depth <= 32:
        raise ValueError("workflow_subgraph_depth_invalid")
    workflow = parse_workflow_json(raw_workflow)
    definitions = workflow.get("definitions") or {}
    subgraphs = definitions.get("subgraphs", [])
    subgraph_map = {
        item["id"]: item
        for item in subgraphs
        if isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"]
    }
    if not subgraph_map:
        return workflow

    for _depth in range(max_depth):
        current_nodes = workflow.get("nodes", [])
        current_links = [
            link for raw in workflow.get("links", [])
            if (link := _normalize_link(raw)) is not None
        ]
        if not any(node.get("type") in subgraph_map for node in current_nodes):
            break

        used_node_ids = {node["id"] for node in current_nodes}
        max_node_id = max(used_node_ids, default=0)
        max_link_id = max((link[0] for link in current_links), default=0)
        outer_nodes = {node["id"]: node for node in current_nodes}
        outer_links = {link[0]: link for link in current_links}

        next_nodes: list[dict[str, Any]] = []
        added_links: list[tuple[int, int, int, int, int, str]] = []
        removed_outer_ids: set[int] = set()
        flattened_outputs: dict[int, dict[int, tuple[int, int]]] = {}

        for outer_node in current_nodes:
            subgraph = subgraph_map.get(outer_node["type"])
            if subgraph is None:
                next_nodes.append(outer_node)
                continue

            removed_outer_ids.add(outer_node["id"])
            input_node_id = _subgraph_endpoint_id(subgraph.get("inputNode"), -10)
            output_node_id = _subgraph_endpoint_id(subgraph.get("outputNode"), -20)
            inner_nodes = subgraph.get("nodes", [])
            if not isinstance(inner_nodes, list):
                raise ValueError("workflow_subgraph_nodes_invalid")

            inner_id_map: dict[int, int] = {}
            cloned_inner: dict[int, dict[str, Any]] = {}
            for inner_node in inner_nodes:
                if not isinstance(inner_node, dict):
                    raise ValueError("workflow_subgraph_node_invalid")
                original_id = _node_id(inner_node.get("id"))
                if original_id in inner_id_map:
                    raise ValueError("workflow_subgraph_node_id_duplicate")
                assigned_id = original_id
                if assigned_id in used_node_ids:
                    max_node_id += 1
                    assigned_id = max_node_id
                used_node_ids.add(assigned_id)
                inner_id_map[original_id] = assigned_id
                clone = deepcopy(inner_node)
                clone["id"] = assigned_id
                if outer_node.get("mode") in (2, 4):
                    clone["mode"] = outer_node["mode"]
                cloned_inner[assigned_id] = clone

            outer_values = _outer_widget_values(outer_node)
            output_map: dict[int, tuple[int, int]] = {}
            raw_inner_links = subgraph.get("links", [])
            if not isinstance(raw_inner_links, list):
                raise ValueError("workflow_subgraph_links_invalid")

            for raw_link in raw_inner_links:
                link = _normalize_link(raw_link)
                if link is None:
                    raise ValueError("workflow_subgraph_link_invalid")
                _, origin_id, origin_slot, target_id, target_slot, link_type = link

                if origin_id == input_node_id:
                    mapped_target = inner_id_map.get(target_id)
                    target_node = cloned_inner.get(mapped_target) if mapped_target is not None else None
                    if target_node is None:
                        raise ValueError("workflow_subgraph_input_target_missing")
                    outer_inputs = outer_node.get("inputs", [])
                    if origin_slot >= len(outer_inputs):
                        raise ValueError("workflow_subgraph_input_slot_missing")
                    outer_input = outer_inputs[origin_slot]
                    if not isinstance(outer_input, Mapping):
                        raise ValueError("workflow_subgraph_input_invalid")
                    external_link_id = outer_input.get("link")
                    if external_link_id is not None:
                        external_link = outer_links.get(external_link_id)
                        if external_link is None:
                            raise ValueError("workflow_subgraph_outer_link_missing")
                        max_link_id += 1
                        new_link = (
                            max_link_id,
                            external_link[1],
                            external_link[2],
                            mapped_target,
                            target_slot,
                            link_type if link_type != "*" else external_link[5],
                        )
                        added_links.append(new_link)
                        target_node.setdefault("inputs", [])[target_slot]["link"] = max_link_id
                    elif origin_slot in outer_values:
                        target_node.setdefault("inputs", [])[target_slot]["link"] = None
                        _set_widget_value(target_node, target_slot, outer_values[origin_slot])
                    else:
                        target_node.setdefault("inputs", [])[target_slot]["link"] = None
                    continue

                if target_id == output_node_id:
                    mapped_origin = inner_id_map.get(origin_id)
                    if mapped_origin is None:
                        raise ValueError("workflow_subgraph_output_source_missing")
                    output_map[target_slot] = (mapped_origin, origin_slot)
                    continue

                mapped_origin = inner_id_map.get(origin_id)
                mapped_target = inner_id_map.get(target_id)
                if mapped_origin is None or mapped_target is None:
                    raise ValueError("workflow_subgraph_internal_link_node_missing")
                max_link_id += 1
                added_links.append(
                    (max_link_id, mapped_origin, origin_slot, mapped_target, target_slot, link_type)
                )
                cloned_inner[mapped_target].setdefault("inputs", [])[target_slot]["link"] = max_link_id

            flattened_outputs[outer_node["id"]] = output_map
            next_nodes.extend(cloned_inner.values())

        next_links: list[tuple[int, int, int, int, int, str]] = []
        for link in current_links:
            link_id, origin_id, origin_slot, target_id, target_slot, link_type = link
            if target_id in removed_outer_ids:
                continue
            output_map = flattened_outputs.get(origin_id)
            if output_map is not None:
                mapped_output = output_map.get(origin_slot)
                if mapped_output is None:
                    continue
                origin_id, origin_slot = mapped_output
            next_links.append(
                (link_id, origin_id, origin_slot, target_id, target_slot, link_type)
            )

        workflow["nodes"] = next_nodes
        workflow["links"] = [
            [link_id, origin_id, origin_slot, target_id, target_slot, link_type]
            for link_id, origin_id, origin_slot, target_id, target_slot, link_type
            in (*next_links, *added_links)
        ]
    else:
        if any(node.get("type") in subgraph_map for node in workflow.get("nodes", [])):
            raise ValueError("workflow_subgraph_depth_exceeded")

    if any(node.get("type") in subgraph_map for node in workflow.get("nodes", [])):
        raise ValueError("workflow_subgraph_not_fully_flattened")

    normalized_links = [
        link for raw in workflow.get("links", [])
        if (link := _normalize_link(raw)) is not None
    ]
    _rebuild_link_indexes(workflow.get("nodes", []), normalized_links)
    workflow["links"] = [
        [link_id, origin_id, origin_slot, target_id, target_slot, link_type]
        for link_id, origin_id, origin_slot, target_id, target_slot, link_type
        in normalized_links
    ]
    return workflow


def _coerce_widget_value(value: Any, value_type: str) -> Any:
    if value_type == "BOOLEAN":
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes", "on"}
        return bool(value)
    if value_type == "INT":
        if isinstance(value, bool):
            return int(value)
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        return int(number) if number.is_integer() else int(number)
    if value_type == "FLOAT":
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        return number if number == number and abs(number) != float("inf") else None
    if value_type in {"STRING", "COMBO"}:
        return "" if value is None else str(value)
    return value


def _widget_specs_from_object_info(
    node_type: str,
    object_info: Mapping[str, Any] | None,
) -> list[WidgetSpec]:
    if not isinstance(object_info, Mapping):
        return []
    definition = object_info.get(node_type)
    if not isinstance(definition, Mapping):
        return []
    input_info = definition.get("input")
    if not isinstance(input_info, Mapping):
        return []

    specs: list[WidgetSpec] = []
    for section_name in ("required", "optional"):
        section = input_info.get(section_name)
        if not isinstance(section, Mapping):
            continue
        for name, raw_spec in section.items():
            if not isinstance(name, str) or not isinstance(raw_spec, list) or not raw_spec:
                continue
            kind = raw_spec[0]
            metadata = raw_spec[1] if len(raw_spec) > 1 and isinstance(raw_spec[1], Mapping) else {}
            if isinstance(kind, list):
                specs.append(WidgetSpec(name, "COMBO", tuple(str(item) for item in kind)))
                continue
            if not isinstance(kind, str) or kind in LINK_ONLY_TYPES:
                continue
            if kind not in {"INT", "FLOAT", "STRING", "BOOLEAN", "COMBO"}:
                continue
            specs.append(
                WidgetSpec(
                    name=name,
                    value_type=kind,
                    options=tuple(str(item) for item in metadata.get("options", []))
                    if isinstance(metadata.get("options"), list) else (),
                    minimum=metadata.get("min") if isinstance(metadata.get("min"), (int, float)) else None,
                    maximum=metadata.get("max") if isinstance(metadata.get("max"), (int, float)) else None,
                    step=metadata.get("step") if isinstance(metadata.get("step"), (int, float)) else None,
                    multiline=bool(metadata.get("multiline")),
                    control_after_generate=bool(metadata.get("control_after_generate"))
                    or (kind == "INT" and name in {"seed", "noise_seed", "随机种子"}),
                )
            )
    return specs


def _widget_input_order(node: Mapping[str, Any]) -> list[str]:
    order: list[str] = []
    for item in node.get("inputs", []):
        if not isinstance(item, Mapping) or not _is_widget_input(item):
            continue
        widget = item.get("widget")
        name = widget.get("name") if isinstance(widget, Mapping) else item.get("name")
        if isinstance(name, str):
            order.append(name)
    return order


def _node_widget_value(
    node: Mapping[str, Any],
    field_name: str,
    fallback_index: int = 0,
) -> Any:
    values = node.get("widgets_values", [])
    if isinstance(values, Mapping):
        return values.get(field_name)
    if not isinstance(values, list):
        return None

    order = _widget_input_order(node)
    if field_name in order:
        index = order.index(field_name)
        if index < len(values):
            return values[index]
    if 0 <= fallback_index < len(values):
        return values[fallback_index]
    return None


def _infer_stage(node_type: str, title: str) -> str:
    text = f"{node_type} {title}".lower()
    patterns = (
        ("control", r"controlnet|ipadapter|pose|depth|canny|openpose|dwpose|detailer"),
        ("sampling", r"sampler|scheduler|karras|sigmas|noise|guider|cfg"),
        ("model", r"loader|unet|ckpt|checkpoint|vae|clip|lora|gguf"),
        ("prompt", r"prompt|text|encode|tagger|caption|wildcard|translate"),
        ("post", r"upscale|scale|save|preview|compress|sharpen|color|lut|video"),
        ("input", r"loadimage|loadvideo|mask|image"),
    )
    for stage, pattern in patterns:
        if re.search(pattern, text):
            return stage
    return "other"


def extract_dynamic_fields(
    raw_workflow: str | bytes | Mapping[str, Any],
    object_info: Mapping[str, Any] | None = None,
) -> list[dict[str, Any]]:
    workflow = flatten_subgraphs(raw_workflow)
    fields: list[dict[str, Any]] = []

    for node in workflow.get("nodes", []):
        if node.get("mode") in (2, 4):
            continue
        node_type = str(node.get("type", ""))
        title = str(node.get("title") or node_type)
        linked = {
            item.get("name")
            for item in node.get("inputs", [])
            if isinstance(item, Mapping) and item.get("link") is not None
        }
        specs = _widget_specs_from_object_info(node_type, object_info)
        if not specs:
            specs = [
                WidgetSpec(name, value_type, control_after_generate=name in {"seed", "noise_seed"})
                for name, value_type in FALLBACK_WIDGET_SPECS.get(node_type, ())
            ]

        values = node.get("widgets_values", [])
        if isinstance(values, Mapping):
            for spec in specs:
                if spec.name in linked or spec.name not in values:
                    continue
                raw_value = values[spec.name]
                if isinstance(raw_value, (dict, list)) or raw_value is None:
                    continue
                coerced = _coerce_widget_value(raw_value, spec.value_type)
                if coerced is None:
                    continue
                fields.append(
                    {
                        "node_id": str(node["id"]),
                        "node_type": node_type,
                        "node_title": title,
                        "stage": _infer_stage(node_type, title),
                        "name": spec.name,
                        "label": spec.name,
                        "value_type": spec.value_type,
                        "value": coerced,
                        "options": list(spec.options),
                        "minimum": spec.minimum,
                        "maximum": spec.maximum,
                        "step": spec.step,
                        "multiline": spec.multiline,
                    }
                )
            continue

        if not isinstance(values, list):
            values = []
        widget_order = _widget_input_order(node)
        ordered_specs = [
            spec for spec in specs
            if not widget_order or spec.name in widget_order
        ]
        value_index = 0
        for spec in ordered_specs:
            if value_index >= len(values):
                break
            raw_value = values[value_index]
            current_index = value_index
            value_index += 1
            if (
                spec.control_after_generate
                and value_index < len(values)
                and isinstance(values[value_index], str)
                and values[value_index] in CONTROL_AFTER_GENERATE_VALUES
            ):
                value_index += 1
            if spec.name in linked or raw_value is None or isinstance(raw_value, (dict, list)):
                continue
            coerced = _coerce_widget_value(raw_value, spec.value_type)
            if coerced is None:
                continue
            fields.append(
                {
                    "node_id": str(node["id"]),
                    "node_type": node_type,
                    "node_title": title,
                    "stage": _infer_stage(node_type, title),
                    "name": spec.name,
                    "label": spec.name,
                    "value_type": spec.value_type,
                    "value": coerced,
                    "widget_index": current_index,
                    "options": list(spec.options),
                    "minimum": spec.minimum,
                    "maximum": spec.maximum,
                    "step": spec.step,
                    "multiline": spec.multiline,
                }
            )

        if not specs and not widget_order and values:
            for index, raw_value in enumerate(values):
                if not isinstance(raw_value, (str, int, float, bool)):
                    continue
                value_type = (
                    "BOOLEAN" if isinstance(raw_value, bool)
                    else "INT" if isinstance(raw_value, int)
                    else "FLOAT" if isinstance(raw_value, float)
                    else "STRING"
                )
                fields.append(
                    {
                        "node_id": str(node["id"]),
                        "node_type": node_type,
                        "node_title": title,
                        "stage": _infer_stage(node_type, title),
                        "name": f"widget_{index}",
                        "label": f"widget_{index}",
                        "value_type": value_type,
                        "value": raw_value,
                        "widget_index": index,
                        "options": [],
                        "minimum": None,
                        "maximum": None,
                        "step": None,
                        "multiline": isinstance(raw_value, str) and len(raw_value) > 80,
                    }
                )
    return fields


def _parse_power_lora_slots(node: Mapping[str, Any]) -> list[tuple[str, float, bool]]:
    values = node.get("widgets_values", [])
    candidates: list[Any] = []
    if isinstance(values, list):
        candidates.extend(values)
    if isinstance(values, Mapping):
        candidates.extend(values.values())

    slots: list[tuple[str, float, bool]] = []
    for candidate in candidates:
        entries = candidate if isinstance(candidate, list) else [candidate]
        for entry in entries:
            if not isinstance(entry, Mapping):
                continue
            name = entry.get("lora", entry.get("name"))
            if not isinstance(name, str) or not name.strip():
                continue
            try:
                strength = float(entry.get("strength", 1.0))
            except (TypeError, ValueError):
                strength = 1.0
            enabled = entry.get("on", entry.get("active", True)) is not False
            slots.append((name.strip(), strength, enabled))
        if slots:
            break
    return slots


def extract_model_dependencies(
    raw_workflow: str | bytes | Mapping[str, Any],
    overrides: Mapping[str, Any] | None = None,
) -> list[ModelDependency]:
    workflow = flatten_subgraphs(raw_workflow)
    override_map = overrides if isinstance(overrides, Mapping) else {}
    dependencies: dict[tuple[str, str], ModelDependency] = {}

    def add(node: Mapping[str, Any], category: str, filename: Any, active: bool) -> None:
        clean = str(filename or "").strip()
        if not clean:
            return
        key = (category, clean.casefold())
        dependency = ModelDependency(
            node_id=str(node["id"]),
            node_title=str(node.get("title") or node.get("type") or ""),
            node_type=str(node.get("type") or ""),
            category=category,
            filename=clean,
            active=active,
        )
        existing = dependencies.get(key)
        if existing is None or (active and not existing.active):
            dependencies[key] = dependency

    for node in workflow.get("nodes", []):
        node_type = str(node.get("type", ""))
        node_id = str(node["id"])
        muted = node.get("mode") in (2, 4)
        node_override = override_map.get(node_id, {})
        if not isinstance(node_override, Mapping):
            node_override = {}

        if node_type in DIFFUSION_LOADER_FIELDS:
            field_name = DIFFUSION_LOADER_FIELDS[node_type]
            chosen = node_override.get(
                field_name,
                node_override.get("unet_name", node_override.get("model_name", _node_widget_value(node, field_name))),
            )
            add(node, "diffusion", chosen, not muted)
            continue

        if node_type in CHECKPOINT_LOADER_FIELDS:
            field_name = CHECKPOINT_LOADER_FIELDS[node_type]
            chosen = node_override.get(
                field_name,
                node_override.get("ckpt_name", node_override.get("model_name", _node_widget_value(node, field_name))),
            )
            add(node, "checkpoints", chosen, not muted)
            continue

        if node_type in {"CLIPLoader", "CLIPLoaderGGUF"}:
            add(node, "text_encoders", node_override.get("clip_name", _node_widget_value(node, "clip_name")), not muted)
        elif node_type in {"DualCLIPLoader", "DualCLIPLoaderGGUF", "TripleCLIPLoader", "QuadrupleCLIPLoader"}:
            for index in range(1, 5):
                field_name = f"clip_name{index}"
                chosen = node_override.get(field_name, _node_widget_value(node, field_name, index - 1))
                if chosen and _has_model_extension(str(chosen)):
                    add(node, "text_encoders", chosen, not muted)
        elif node_type == "VAELoader":
            add(node, "vae", node_override.get("vae_name", _node_widget_value(node, "vae_name")), not muted)
        elif node_type in {"LoraLoader", "LoraLoaderModelOnly"}:
            chosen = node_override.get("lora_name", _node_widget_value(node, "lora_name"))
            strength_model = node_override.get("strength_model", _node_widget_value(node, "strength_model", 1))
            strength_clip = (
                node_override.get("strength_clip", _node_widget_value(node, "strength_clip", 2))
                if node_type == "LoraLoader" else 0
            )
            try:
                active_weight = float(strength_model or 0) > 0 or float(strength_clip or 0) > 0
            except (TypeError, ValueError):
                active_weight = True
            add(node, "loras", chosen, not muted and active_weight)
        elif node_type in {"ControlNetLoader", "Krea2ControlLoRALoader"}:
            chosen = node_override.get(
                "control_net_name",
                node_override.get("control_lora_name", _node_widget_value(node, "control_net_name")),
            )
            add(node, "controlnet", chosen, not muted)
        elif node_type in {"FrameInterpolationModelLoader", "UpscaleModelLoader"}:
            add(node, "upscale", node_override.get("model_name", _node_widget_value(node, "model_name")), not muted)
        elif node_type in {"Power Lora Loader (rgthree)", "Lora Loader (LoraManager)"}:
            panel_overrides = override_map.get("loraPanels", {})
            slots = panel_overrides.get(node_id) if isinstance(panel_overrides, Mapping) else None
            if isinstance(slots, list):
                parsed_slots = []
                for slot in slots:
                    if isinstance(slot, Mapping) and slot.get("on") and slot.get("lora"):
                        parsed_slots.append((str(slot["lora"]), float(slot.get("strength", 1.0)), True))
            else:
                parsed_slots = _parse_power_lora_slots(node)
            for filename, strength, enabled in parsed_slots:
                add(node, "loras", filename, not muted and enabled and strength > 0)

    return list(dependencies.values())


def _has_model_extension(value: str) -> bool:
    return value.casefold().endswith(MODEL_FILE_EXTENSIONS)


def _normalize_model_key(value: str) -> str:
    return re.sub(r"/+", "/", value.strip().replace("\\", "/")).strip("/").casefold()


def _strip_model_extension(value: str) -> str:
    lowered = value.casefold()
    for extension in MODEL_FILE_EXTENSIONS:
        if lowered.endswith(extension):
            return value[: -len(extension)]
    return value


def _basename(value: str) -> str:
    return value.rsplit("/", 1)[-1]


def match_model_filename(
    target: str,
    candidates: Sequence[str | Mapping[str, Any]],
    *,
    category: str | None = None,
) -> tuple[str | None, str | None]:
    clean_target = str(target or "").strip()
    if not clean_target:
        return None, None

    normalized = _normalize_model_key(clean_target)
    target_base = _basename(normalized)
    target_stem = _strip_model_extension(target_base)
    target_canonical = re.sub(r"[\s_-]+", "_", target_stem)
    candidate_rows: list[tuple[str, str, str | None]] = []

    for item in candidates:
        if isinstance(item, str):
            candidate_path = item
            candidate_category = None
        elif isinstance(item, Mapping):
            candidate_path = str(
                item.get("relative_path") or item.get("relativePath")
                or item.get("path") or item.get("name") or ""
            )
            candidate_category = str(item.get("category")) if item.get("category") else None
        else:
            continue
        if not candidate_path.strip():
            continue
        if category and candidate_category and candidate_category not in {category, "other"}:
            continue
        candidate_rows.append((candidate_path, _normalize_model_key(candidate_path), candidate_category))

    exact = next((path for path, key, _ in candidate_rows if key == normalized), None)
    if exact:
        return exact, None
    extensionless = next(
        (path for path, key, _ in candidate_rows if _strip_model_extension(key) == _strip_model_extension(normalized)),
        None,
    )
    if extensionless:
        return extensionless, None
    basename_hit = next(
        (path for path, key, _ in candidate_rows if _basename(key) == target_base),
        None,
    )
    if basename_hit:
        return basename_hit, None
    basename_stem_hit = next(
        (path for path, key, _ in candidate_rows if _strip_model_extension(_basename(key)) == target_stem),
        None,
    )
    if basename_stem_hit:
        return basename_stem_hit, None

    target_tokens = {
        token for token in re.split(r"[^a-z0-9\u4e00-\u9fff]+", target_canonical)
        if len(token) >= 3 and not token.isdigit()
    }
    best_path: str | None = None
    best_score = 0
    for path, key, _ in candidate_rows:
        candidate_stem = _strip_model_extension(_basename(key))
        candidate_tokens = {
            token for token in re.split(r"[^a-z0-9\u4e00-\u9fff]+", candidate_stem)
            if len(token) >= 3 and not token.isdigit()
        }
        score = len(target_tokens & candidate_tokens) * 3
        if target_stem and (target_stem in candidate_stem or candidate_stem in target_stem):
            score += 10
        if target_canonical and candidate_stem.replace("-", "_").replace(" ", "_").startswith(target_canonical[:5]):
            score += 2
        if score > best_score:
            best_score = score
            best_path = path
    return (None, best_path) if best_path and best_score >= 3 else (None, None)


def match_model_dependencies(
    dependencies: Sequence[ModelDependency],
    candidates: Sequence[str | Mapping[str, Any]],
) -> list[ModelMatch]:
    matches: list[ModelMatch] = []
    for dependency in dependencies:
        matched, suggested = match_model_filename(
            dependency.filename,
            candidates,
            category=dependency.category,
        )
        matches.append(
            ModelMatch(
                dependency=dependency,
                found=matched is not None,
                matched_path=matched,
                suggested_match=suggested,
            )
        )
    return matches


def analyze_workflow(
    raw_workflow: str | bytes | Mapping[str, Any],
    *,
    object_info: Mapping[str, Any] | None = None,
    model_candidates: Sequence[str | Mapping[str, Any]] = (),
    overrides: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Return deterministic static analysis; this function never executes a workflow."""

    flattened = flatten_subgraphs(raw_workflow)
    nodes = flattened.get("nodes", [])
    active_nodes = [node for node in nodes if node.get("mode") not in (2, 4)]
    counts = Counter(str(node.get("type", "")) for node in active_nodes)
    dependencies = extract_model_dependencies(flattened, overrides)
    matches = match_model_dependencies(dependencies, model_candidates)
    return {
        "format": "comfyui-litegraph",
        "node_count": len(nodes),
        "active_node_count": len(active_nodes),
        "node_types": [
            {"node_type": node_type, "count": count}
            for node_type, count in sorted(counts.items())
        ],
        "dynamic_fields": extract_dynamic_fields(flattened, object_info),
        "model_dependencies": [asdict(item) for item in dependencies],
        "model_matches": [
            {
                **asdict(item.dependency),
                "found": item.found,
                "matched_path": item.matched_path,
                "suggested_match": item.suggested_match,
            }
            for item in matches
        ],
        "missing_models": [
            {
                **asdict(item.dependency),
                "suggested_match": item.suggested_match,
            }
            for item in matches
            if item.dependency.active and not item.found
        ],
    }
