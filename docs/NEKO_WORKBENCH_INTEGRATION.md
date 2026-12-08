# Neko Workbench Integration Contract

Status: adapter scaffold implemented; live connection intentionally blocked pending upstream server hardening.

## Scope

This integration adds a native OneBridge adapter around the Neko Workbench MCP endpoint. It reuses OneBridge's existing AdapterRegistry and MCP HTTP client. It does not embed the Neko Electron application.

No Neko source files, Prompt Forge datasets, model indexes, or K2-Editorial code are copied by this change.

## Required server authentication contract

The client sends an Authorization header using the Bearer scheme. The server must validate the token before processing every MCP request, including initialize, notifications, health, and tool calls.

After successful authentication, the server must advertise:

capabilities.experimental.onebridge.authentication = "bearer-v1"

The current upstream Neko Workbench v1.1.0 server does not advertise this capability and does not validate Authorization. The adapter therefore reports status "blocked" and refuses all tool execution. A token configured only on the client is not treated as proof of server-side authentication.

## Configuration

Set both environment variables:

- ONEBRIDGE_NEKO_WORKBENCH_MCP_URL=http://127.0.0.1:18188/mcp
- ONEBRIDGE_NEKO_WORKBENCH_MCP_TOKEN=<strong random token, at least 32 characters>

Optional:

- ONEBRIDGE_NEKO_WORKBENCH_TIMEOUT_SECONDS=120

The endpoint must use HTTP loopback, an explicit port, and the exact /mcp path. Remote hosts, embedded credentials, query strings, fragments, and weak tokens are rejected.

## Initial allowlist

Read-only operations:

- neko.workbench.status
- neko.presets.list
- neko.workflow.inspect (preset ID only; arbitrary workflow paths are rejected)
- neko.prompt.search (NSFW results forced off)
- neko.models.list
- neko.loras.list (local file scanning forced off)
- neko.generation.status

Mutating operations are denied pending a first-class pre-execution approval contract:

- neko.comfy.control
- neko.image.generate
- neko.recipe.save
- neko.ui.push

Unknown operations are denied. Adapter cancellation is also denied until it can use the approved control path.

## Next required engineering work

1. Patch the Neko MCP server to enforce Bearer authentication and advertise the capability above.
2. Add server-side tests for unauthenticated requests, invalid tokens, CORS, Host/Origin validation, request size, and rate limits.
3. Add OneBridge's durable pre-execution approval contract before enabling generation, engine control, or writes.
4. Add bounded artifact transfer for generated media; do not expose arbitrary local file paths through MCP results.
5. Qualify the adapter against the pinned Neko source revision before enabling it in production.


## Local workflow analysis

See [NEKO_WORKFLOW_COMPILER.md](NEKO_WORKFLOW_COMPILER.md) for the independent, local-only ComfyUI LiteGraph parser and static dependency analyzer.
