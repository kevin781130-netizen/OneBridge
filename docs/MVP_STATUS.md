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
| OB-021 Video Artifact Contract / Streaming Store | Planned | media_artifact.v1 sidecar、file/stream upload、SHA-256；保留 TaskContract v1.0 相容性 |
| OB-022 MP4 Review / Range Preview | Planned | Review Portal 尚無 video preview；新增受權限保護的 Range Streaming，不讀完整 MP4 到記憶體 |
| OB-023 CutPilot Adapter | Planned | Task Contract → CutPilot 固定工具序列；先唯讀 Context / Preview，再受控 Apply |
| OB-024 H3 Director Adapter | Planned | 對接現有 H3 Project / Shot / Take / Receipt / QC / Preview API；不搬入 ComfyUI Graph |
| OB-025 Approval / Receipt Bridge | Planned | CUTPILOT 剪輯確認與 ONEBRIDGE Release Approval 分工；不允許模型直接確認 |
| OB-026 Style Profile Artifact | Planned | 保存 style_profile.v1；分離 visual / editorial / audio style 與來源時間碼證據 |
| OB-027 Video Golden Path Qualification | Planned | 真實素材由參考分析、H3、CUTPILOT、QC 到 Release 的 Windows / macOS 分平台驗收 |

## Current priority

The next high-value work is to replace mocks with real adapters while preserving the already-built control-plane boundaries:

1. Run the implemented `onebridge qualify` harness against pinned Flowise, Open Design, and Hermes deployments.
2. Run live qualification and promote pinned real adapter versions to active.
3. Exercise the two-person production release path against real blue/green OpenClaw slots, including readiness, stable-path smoke, rollback and reconcile.
4. Exercise the verified LINE webhook/push path against a real LINE Official Account.
5. Qualify ContextForge providers and adapter SDK packages, then add marketplace/distribution metadata.


## Planned video production integration (not implemented)

詳細規格：[AI Video Production Integration Plan](AI_VIDEO_PRODUCTION_INTEGRATION_PLAN_20261206.md)。本項只治理正式影片任務；不建立第二套 Agent Runtime、剪輯器、Queue、Artifact Store 或 Approval 系統。先沿用既有 HyperFrames Motion Design 企劃與 CUTPILOT / H3 專案能力。所有 OB-021 至 OB-027 均為 Planned，尚未通過實機驗收。
