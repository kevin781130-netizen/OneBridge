# MVP implementation status

This file maps the original OneBridge backlog to the current repository.

| Item | Current state | Notes |
|---|---|---|
| OB-001 Monorepo baseline | Implemented | Python package, tests, CI, deployment compose |
| OB-002 Task Contract v1 | Implemented foundation | Pydantic contract + task/project/artifact models |
| OB-003 Mock adapters | Implemented | Flowise, Open Design, Hermes mocks |
| OB-004 Durable workflow/checkpoint | Partial | dependency graph + digest checkpoints + durable async task dispatch/worker execution; LangGraph integration not yet added |
| OB-005 Object store | Implemented foundation | content-addressed local store + S3/MinIO client |
| OB-006 Flowise adapter | Implemented foundation | real Prediction API adapter with local/HTTPS policy boundary; mock fallback when unconfigured |
| OB-007 Flowise structured output | Implemented foundation | deterministic JSON/media/filename/size validation before artifact acceptance |
| OB-008 Open Design adapter | Implemented foundation | real MCP Streamable HTTP client + tool call + artifact collection; upstream tool contract qualification pending |
| OB-009 Hermes sandbox worker | Implemented foundation | real argv-only command bridge + materialized inputs + strong sandbox + bounded supervisor + multi-output code/test collection; pinned Hermes qualification pending |
| OB-010 OpenClaw shim | Implemented foundation | stateless HTTP shim + native OpenClaw TypeScript tool plugin package + Python dispatcher for submit/status/artifacts/approve/retry/cancel |
| OB-011 LINE progress mapping | Implemented foundation | verified LINE webhook ingress + reply/push transport + channel-safe progress/status mapping |
| OB-012 Design revision loop | Implemented foundation | human revisions, compare, approve/reject, release controls, text editor and bounded image/PDF preview in Review Portal |
| OB-013 Approval/release gate | Implemented foundation | artifact approvals + production release requests + requester/approver separation + single-use expiring approvals + fail-closed release evaluation |
| OB-014 Compatibility Matrix | Implemented foundation | persistent candidate/active/blocked registry + stored qualification evidence + atomic multi-adapter release promotion |
| OB-015 OpenTelemetry | Implemented foundation | optional OTLP/HTTP traces + metrics for task lifecycle and adapter execution |
| OB-016 Notices/SBOM | Implemented foundation | notices/provenance docs + security workflow + CycloneDX SBOM artifact + secret scan |
| OB-017 Blue/Green OpenClaw | Implemented foundation | blue/green registry + signed external switching + guarded two-person release controller + readiness gate + single-flight lease + smoke rollback/reconcile |
| OB-018 Tenant / identity | Implemented foundation | workspace/API-key store + bearer auth + tenant-scoped tasks + release-admin allowlist + two-person release identity separation; full RBAC/SSO pending |
| OB-019 ContextForge | Implemented foundation | explicit knowledge scopes + bounded SHA-256 de-duplicated context selection + provider plugin entry points |
| OB-020 Adapter marketplace/SDK | Implemented foundation | explicit Python entry-point discovery/loading + plugin contexts + configurable output routing; marketplace UI/distribution pending |
| OB-021 Social commerce automation | Planned | Optional Po Once-inspired downstream backlog; first acceptance is simulated publishing with no external writes. See [SOCIAL_COMMERCE_AUTOMATION_BACKLOG.md](SOCIAL_COMMERCE_AUTOMATION_BACKLOG.md). |

## Current priority

The next high-value work is to replace mocks with real adapters while preserving the already-built control-plane boundaries:

1. Run the implemented `onebridge qualify` harness against pinned Flowise, Open Design, and Hermes deployments.
2. Run live qualification and promote pinned real adapter versions to active.
3. Exercise the two-person production release path against real blue/green OpenClaw slots, including readiness, stable-path smoke, rollback and reconcile.
4. Exercise the verified LINE webhook/push path against a real LINE Official Account.
5. Qualify ContextForge providers and adapter SDK packages, then add marketplace/distribution metadata.


## Planned expansion (not a current release blocker)

- OB-021 records the optional social-commerce and publishing capability backlog inspired by Po Once.
- It does not supersede the current core qualification priorities or authorize production publishing.
- The first acceptance gate is simulated publishing with no external writes; real test publishing requires separate explicit approval.
