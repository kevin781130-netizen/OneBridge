from __future__ import annotations

import json

import pytest

from onebridge.adapters.base import AdapterRequest
from onebridge.adapters.neko import NekoWorkflowCompilerAdapter
from onebridge.workflow_compiler import (
    analyze_workflow,
    extract_dynamic_fields,
    extract_model_dependencies,
    flatten_subgraphs,
    match_model_filename,
    parse_workflow_json,
)


def _node(node_id: int, node_type: str, **kwargs):
    return {"id": node_id, "type": node_type, **kwargs}


def _simple_subgraph_workflow():
    return {
        "nodes": [
            _node(1, "PrimitiveFloat", outputs=[{"name": "value", "type": "FLOAT", "links": [1]}]),
            _node(
                10,
                "subgraph-1",
                inputs=[{"name": "value", "type": "FLOAT", "link": 1}],
                outputs=[{"name": "value", "type": "FLOAT", "links": [2]}],
            ),
            _node(20, "Sink", inputs=[{"name": "value", "type": "FLOAT", "link": 2}]),
        ],
        "links": [
            [1, 1, 0, 10, 0, "FLOAT"],
            [2, 10, 0, 20, 0, "FLOAT"],
        ],
        "definitions": {
            "subgraphs": [
                {
                    "id": "subgraph-1",
                    "inputNode": {"id": -10},
                    "outputNode": {"id": -20},
                    "nodes": [
                        _node(
                            1,
                            "PrimitiveFloat",
                            inputs=[{"name": "value", "type": "FLOAT"}],
                            outputs=[{"name": "value", "type": "FLOAT"}],
                            widgets_values=[0.25],
                        ),
                        _node(
                            2,
                            "MathAdd",
                            inputs=[
                                {"name": "a", "type": "FLOAT", "link": 10},
                                {"name": "b", "type": "FLOAT", "link": None},
                            ],
                            outputs=[{"name": "value", "type": "FLOAT"}],
                            widgets_values=[1.0],
                        ),
                    ],
                    "links": [
                        [10, -10, 0, 1, 0, "FLOAT"],
                        [11, 1, 0, 2, 0, "FLOAT"],
                        [12, 2, 0, -20, 0, "FLOAT"],
                    ],
                }
            ]
        },
    }


def test_parser_accepts_mapping_and_json_text_without_mutating_input():
    source = {"nodes": [_node(1, "KSampler")], "links": []}
    parsed = parse_workflow_json(json.dumps(source))
    parsed["nodes"][0]["title"] = "changed"
    assert "title" not in source["nodes"][0]


@pytest.mark.parametrize(
    ("raw", "error"),
    [
        ("{", "workflow_json_invalid"),
        ("[]", "workflow_root_must_be_object"),
        ({"nodes": "bad", "links": []}, "workflow_nodes_and_links_must_be_arrays"),
        ({"nodes": [_node(1, "")], "links": []}, "workflow_node_type_invalid"),
        ({"nodes": [_node(1, "A"), _node(1, "B")], "links": []}, "workflow_node_id_duplicate"),
    ],
)
def test_parser_rejects_invalid_workflow_shapes(raw, error):
    with pytest.raises(ValueError, match=error):
        parse_workflow_json(raw)


def test_parser_rejects_oversized_payload():
    with pytest.raises(ValueError, match="workflow_json_too_large"):
        parse_workflow_json(" " * (8 * 1024 * 1024 + 1))


def test_flatten_subgraph_remaps_colliding_ids_and_external_links():
    flattened = flatten_subgraphs(_simple_subgraph_workflow())
    ids = [node["id"] for node in flattened["nodes"]]
    assert len(ids) == len(set(ids))
    assert 10 not in ids
    assert len(flattened["links"]) == 3

    links = flattened["links"]
    assert any(link[1] == 1 and link[3] not in {10, 20} for link in links)
    assert any(link[1] not in {1, 10, 20} and link[3] == 20 for link in links)

    node_map = {node["id"]: node for node in flattened["nodes"]}
    assert node_map[20]["inputs"][0]["link"] == 2
    assert all(
        link[1] in node_map and link[3] in node_map
        for link in flattened["links"]
    )


def test_flatten_subgraph_injects_unlinked_outer_widget_value():
    workflow = {
        "nodes": [
            _node(
                10,
                "subgraph-widget",
                inputs=[{"name": "steps", "type": "INT", "widget": {"name": "steps"}, "link": None}],
                widgets_values=[37],
            )
        ],
        "links": [],
        "definitions": {
            "subgraphs": [
                {
                    "id": "subgraph-widget",
                    "inputNode": {"id": -10},
                    "outputNode": {"id": -20},
                    "nodes": [
                        _node(
                            1,
                            "KSampler",
                            inputs=[{"name": "steps", "type": "INT", "widget": {"name": "steps"}}],
                            widgets_values=[8],
                        )
                    ],
                    "links": [[1, -10, 0, 1, 0, "INT"]],
                }
            ]
        },
    }
    flattened = flatten_subgraphs(workflow)
    assert flattened["nodes"][0]["widgets_values"] == [37]


def test_flatten_nested_subgraphs_recursively():
    workflow = {
        "nodes": [_node(10, "subgraph-a")],
        "links": [],
        "definitions": {
            "subgraphs": [
                {
                    "id": "subgraph-a",
                    "inputNode": {"id": -10},
                    "outputNode": {"id": -20},
                    "nodes": [_node(1, "subgraph-b")],
                    "links": [],
                },
                {
                    "id": "subgraph-b",
                    "inputNode": {"id": -10},
                    "outputNode": {"id": -20},
                    "nodes": [_node(2, "KSampler")],
                    "links": [],
                },
            ]
        },
    }
    flattened = flatten_subgraphs(workflow)
    assert [node["type"] for node in flattened["nodes"]] == ["KSampler"]


def test_flatten_rejects_recursive_or_too_deep_subgraph_chains():
    workflow = {
        "nodes": [_node(10, "subgraph-a")],
        "links": [],
        "definitions": {
            "subgraphs": [
                {
                    "id": "subgraph-a",
                    "inputNode": {"id": -10},
                    "outputNode": {"id": -20},
                    "nodes": [_node(1, "subgraph-a")],
                    "links": [],
                }
            ]
        },
    }
    with pytest.raises(ValueError, match="workflow_subgraph_depth_exceeded"):
        flatten_subgraphs(workflow, max_depth=2)


def test_dynamic_fields_use_comfy_object_info_and_skip_linked_inputs():
    workflow = {
        "nodes": [
            _node(
                7,
                "KSampler",
                title="Main Sampler",
                inputs=[
                    {"name": "seed", "type": "INT", "widget": {"name": "seed"}},
                    {"name": "steps", "type": "INT", "widget": {"name": "steps"}},
                    {"name": "cfg", "type": "FLOAT", "widget": {"name": "cfg"}},
                    {"name": "sampler_name", "type": "COMBO", "widget": {"name": "sampler_name"}},
                    {"name": "positive", "type": "CONDITIONING", "link": 3},
                ],
                widgets_values=[123, "randomize", 24, 6.5, "euler"],
            )
        ],
        "links": [],
    }
    object_info = {
        "KSampler": {
            "input": {
                "required": {
                    "seed": ["INT", {"control_after_generate": True, "min": 0}],
                    "steps": ["INT", {"min": 1, "max": 100}],
                    "cfg": ["FLOAT", {"step": 0.5}],
                    "sampler_name": [["euler", "dpmpp"], {}],
                    "positive": ["CONDITIONING", {}],
                }
            }
        }
    }
    fields = extract_dynamic_fields(workflow, object_info)
    assert [field["name"] for field in fields] == ["seed", "steps", "cfg", "sampler_name"]
    assert fields[0]["value"] == 123
    assert fields[1]["value"] == 24
    assert fields[2]["value"] == 6.5
    assert fields[3]["options"] == ["euler", "dpmpp"]
    assert fields[0]["stage"] == "sampling"


def test_dynamic_fields_support_offline_fallback_specs():
    workflow = {
        "nodes": [
            _node(
                3,
                "KSampler",
                inputs=[
                    {"name": "seed", "type": "INT", "widget": {"name": "seed"}},
                    {"name": "steps", "type": "INT", "widget": {"name": "steps"}},
                    {"name": "cfg", "type": "FLOAT", "widget": {"name": "cfg"}},
                ],
                widgets_values=[999, "randomize", 18, 4.0],
            )
        ],
        "links": [],
    }
    fields = extract_dynamic_fields(workflow)
    assert fields[0]["name"] == "seed"
    assert fields[0]["value"] == 999
    assert fields[1]["name"] == "steps"
    assert fields[1]["value"] == 18


def test_model_dependencies_classify_loader_nodes_and_inactive_loras():
    workflow = {
        "nodes": [
            _node(1, "UNETLoader", inputs=[{"name": "unet_name", "type": "COMBO", "widget": {"name": "unet_name"}}], widgets_values=["flux-dev.safetensors"]),
            _node(2, "VAELoader", inputs=[{"name": "vae_name", "type": "COMBO", "widget": {"name": "vae_name"}}], widgets_values=["ae.safetensors"]),
            _node(3, "LoraLoader", inputs=[
                {"name": "lora_name", "type": "COMBO", "widget": {"name": "lora_name"}},
                {"name": "strength_model", "type": "FLOAT", "widget": {"name": "strength_model"}},
                {"name": "strength_clip", "type": "FLOAT", "widget": {"name": "strength_clip"}},
            ], widgets_values=["style.safetensors", 0.0, 0.0]),
            _node(4, "CheckpointLoaderSimple", mode=2, widgets_values=["unused.safetensors"]),
        ],
        "links": [],
    }
    deps = extract_model_dependencies(workflow)
    by_name = {dep.filename: dep for dep in deps}
    assert by_name["flux-dev.safetensors"].category == "diffusion"
    assert by_name["ae.safetensors"].category == "vae"
    assert by_name["style.safetensors"].active is False
    assert by_name["unused.safetensors"].active is False


def test_model_matching_is_case_and_extension_insensitive():
    matched, suggested = match_model_filename(
        "models/Flux-Dev.SAFETENSORS",
        ["diffusion/flux-dev.safetensors", "other/model.safetensors"],
        category="diffusion",
    )
    assert matched == "diffusion/flux-dev.safetensors"
    assert suggested is None


def test_analysis_reports_missing_models_and_node_counts():
    workflow = {
        "nodes": [
            _node(1, "UNETLoader", widgets_values=["missing-model.safetensors"]),
            _node(2, "KSampler", mode=2),
        ],
        "links": [],
    }
    report = analyze_workflow(
        workflow,
        model_candidates=["diffusion/known-model.safetensors"],
    )
    assert report["format"] == "comfyui-litegraph"
    assert report["node_count"] == 2
    assert report["active_node_count"] == 1
    assert len(report["missing_models"]) == 1
    assert report["missing_models"][0]["filename"] == "missing-model.safetensors"


def test_compiler_adapter_runs_locally_without_mcp_or_gpu():
    adapter = NekoWorkflowCompilerAdapter()
    request = AdapterRequest(
        task_id="workflow_task_01",
        project_id="project_01",
        goal="Inspect a workflow",
        operation="neko.workflow.analyze",
        inputs={
            "neko_arguments": {
                "workflow_json": {"nodes": [_node(1, "KSampler")], "links": []}
            }
        },
    )
    result = adapter.execute(request)
    payload = json.loads(result.outputs[0].content)
    assert payload["node_count"] == 1
    assert result.metadata["execution_performed"] is False
    assert adapter.health().status == "healthy"


def test_compiler_adapter_rejects_unapproved_arguments():
    adapter = NekoWorkflowCompilerAdapter()
    request = AdapterRequest(
        task_id="workflow_task_02",
        project_id="project_01",
        goal="Inspect a workflow",
        operation="neko.workflow.analyze",
        inputs={
            "neko_arguments": {
                "workflow_json": {"nodes": [], "links": []},
                "workflow_path": "/etc/passwd",
            }
        },
    )
    with pytest.raises(ValueError, match="argument_not_allowlisted"):
        adapter.execute(request)
