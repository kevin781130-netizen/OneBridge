# Neko Workflow Compiler

Status: local static analysis adapter implemented; no workflow execution is performed.

## Capability

The compiler is a deterministic Python module that analyzes ComfyUI LiteGraph workflow JSON. It is registered independently of the Neko MCP server and requires no Electron runtime, ComfyUI process, GPU, network connection, or model files.

Operation: \`neko.workflow.analyze\`

Accepted inputs:

- \`workflow_json\`: a LiteGraph workflow object, JSON string, or UTF-8 bytes
- \`object_info\`: optional ComfyUI \`/object_info\` response for dynamic widget schemas
- \`model_candidates\`: optional local model names/paths, optionally with categories
- \`overrides\`: optional node-ID keyed model overrides

## Implemented

- Strict JSON and LiteGraph structure validation with bounded payload, node, link, and subgraph counts
- Recursive subgraph flattening, including external input/output rewiring, widget-value propagation, and collision-safe node IDs
- Dynamic widget extraction using ComfyUI object-info metadata, linked-input filtering, control-after-generate handling, and offline fallback specs
- Model dependency extraction for common diffusion, checkpoint, text encoder, VAE, LoRA, ControlNet, and upscaler loaders
- Case-insensitive model matching, extension-insensitive matching, and conservative suggestions
- Static report with node counts, active node counts, editable fields, dependencies, and missing models

## Safety boundary

This operation only parses and analyzes JSON. It does not submit prompts, run ComfyUI, read local paths, scan model directories, download files, or modify workflow files. Mutating Neko MCP operations remain blocked behind the separate approval and server-authentication work.

## Compatibility reference

The workflow format and behavior were checked against Neko Workbench's MIT-licensed upstream workflow compiler:

- Repository: https://github.com/Tears357/neko-workbench
- Source: \`src/core/workflowCompiler.ts\`
- License: MIT, copyright Neko Workbench Contributors

This OneBridge module is a Python implementation of the documented LiteGraph data model and analysis contract; it does not import or execute the upstream TypeScript/Electron code.
