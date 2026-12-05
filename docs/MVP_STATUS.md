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

## Current priority

The next high-value work is to replace mocks with real adapters while preserving the already-built control-plane boundaries:

1. Run the implemented `onebridge qualify` harness against pinned Flowise, Open Design, and Hermes deployments.
2. Run live qualification and promote pinned real adapter versions to active.
3. Exercise the two-person production release path against real blue/green OpenClaw slots, including readiness, stable-path smoke, rollback and reconcile.
4. Exercise the verified LINE webhook/push path against a real LINE Official Account.
5. Qualify ContextForge providers and adapter SDK packages, then add marketplace/distribution metadata.


## Deferred backlog — commercial social operations (after VLA)

- Added: 2026-12-06
- Status: **Planned / not implemented / not part of the current MVP release gate.**
- Start condition: **Do not begin this work until the user's VLA mainline is complete and the user explicitly asks Claude to start.**
- Source: Po Once capability-gap audit. The objective is to reuse mature, independently deployable open-source services rather than rebuild social-platform integrations inside OneBridge.

### OB-021 — P0: Bind external-action approvals to authenticated identities

**Problem found in the 2026-12-06 read-only audit:** `TaskPolicy.approval` currently permits `none`; `ApprovalRequest.actor` is caller-supplied; and the task approval endpoint checks task/tenant scope but does not derive the approver identity from the authenticated request context. Do not treat the current generic artifact approval path as a sufficient production authorization boundary for social publishing or ad spend.

**Work for Claude**
1. Trace the complete task-approval and production-release authorization paths before changing code.
2. For externally visible or financially consequential operations (publish, delete/modify a live post, launch/modify/pause an ad, spend or change a budget), enforce approval server-side and fail closed. A caller must not be able to downgrade such an operation to `approval=none`.
3. Derive the approver from the authenticated identity context; do not trust a request-body `actor` field as proof of identity.
4. Enforce tenant/workspace membership and explicit permission for the operation. Keep read-only operations separate from side-effecting operations.
5. Ensure requester/approver separation uses distinct authenticated user identities where two-person approval is required, not merely different workspace labels.
6. Preserve expiry, single-use semantics, audit evidence and existing release controls. Do not create a second approval service.

**Acceptance**
- Unauthenticated, wrong-tenant, unauthorized-role, self-approval and caller-forged-actor attempts are rejected.
- Publish/spend operations cannot execute without a valid, scoped, unexpired approval.
- Read-only operations remain usable without unnecessary approval.
- Targeted tests cover bypass attempts, replay, expiry, rejection and audit attribution.

### OB-022 — P1: Qualify Postiz as the primary social-publishing engine candidate

**Decision:** Evaluate [Postiz](https://github.com/gitroomhq/postiz-app) first as an independent service. Do not copy its source into the Apache-2.0 OneBridge core. Do not install or fork several competing publishing engines in parallel.

**Work for Claude**
1. Pin a specific Postiz release/commit and inspect its current Docker deployment, API, MCP surface, webhooks and database/storage requirements.
2. Verify the actual self-hosted feature set and platform-by-platform support for Instagram, TikTok, YouTube, Facebook, LinkedIn, Threads and X. Record publish formats, media constraints, analytics coverage and known limitations separately.
3. Verify OAuth setup, required platform developer-app reviews/scopes, token refresh and credential storage using test accounts.
4. Test draft creation, media upload, scheduling, publish result retrieval, webhook delivery, rate limits, retries and failure recovery.
5. Review AGPL-3.0 obligations and all bundled dependency licenses before any commercial deployment.
6. Compare TryPost only if Postiz fails a documented requirement; do not operate two publishing engines to provide the same capability.

**Acceptance**
- A version-pinned qualification report records deployment steps, platform matrix, API/MCP operations, OAuth prerequisites, license findings, test evidence and unresolved limitations.
- No real public post is made during qualification unless separately authorized by the user.
- If a critical platform or licensing requirement fails, stop and present evidence before selecting an alternative.

### OB-023 — P1: Add a thin OneBridge-to-Postiz adapter (conditional on OB-022 PASS)

**Work for Claude**
1. Use the existing Adapter Registry, Task Contract, Queue/Worker, Artifact, Audit and compatibility qualification mechanisms.
2. Call Postiz through its supported API; keep Postiz as an independently deployed publishing service. Do not import its internal scheduler, OAuth implementation or provider code into OneBridge.
3. Persist the mapping between OneBridge task/artifact IDs and Postiz account/post IDs.
4. Make submission idempotent. On timeout or uncertain response, query/reconcile the remote post before retrying; never blindly create a duplicate post.
5. Map remote states and errors into explicit OneBridge task results. Support cancellation only where the upstream API actually supports it; otherwise report the real limitation.
6. Store publish receipts, remote IDs, timestamps and relevant evidence as OneBridge artifacts/audit events without copying platform credentials into task artifacts or logs.

**Acceptance**
- Contract tests cover submit, status, remote failure, timeout reconciliation, retry, duplicate prevention and supported cancellation behavior.
- A controlled live qualification with a test account passes before the adapter can be promoted to active.
- No new controller, scheduler, queue, database or parallel approval engine is introduced.

### OB-024 — P1: Verify the OpenMausBot → OneBridge → Postiz production Golden Path

**Work for Claude**
1. First test whether existing OpenMausBot tools/Skills and OneBridge HTTP APIs are sufficient; add only the smallest bridge if a reproducible blocker exists.
2. Keep OpenMausBot as the agent/user interface, OneBridge as the authority for governed production task and approval state, and Postiz as the social publishing executor.
3. Do not give the agent a credential or direct write path that bypasses OneBridge's approval gate.
4. Verify draft → review → human approval → scheduled publish → remote receipt → analytics/status retrieval.
5. Verify task replay, agent retry, service restart and webhook duplication do not create duplicate posts or bypass approval.

**Acceptance**
- A real test-account Golden Path completes with traceable task ID, approval identity, Postiz post ID, publish result and audit evidence.
- No publish occurs before explicit human approval.
- Existing OneBridge/OpenMausBot boundaries remain intact; no second Agent Runtime or bidirectional proxy loop is added.

### OB-025 — P1: Qualify 24/7 cloud control plane and optional local GPU workers

**Work for Claude**
1. Validate a cloud-hosted OneBridge control plane and independently deployed social-publishing service.
2. Validate the existing worker contract for optional local RTX 5090 execution; do not assume a laptop/desktop is always online.
3. Qualify durable object storage (S3-compatible), database backups, secret handling, TLS, monitoring, worker reconnect/lease recovery and service restart behavior.
4. Exercise network interruption between cloud and local worker, expired leases, duplicate delivery, object-store outage and database restore.
5. Keep the existing OneBridge queue/worker architecture; do not add a second scheduler or queue.

**Acceptance**
- A documented deployment can remain online independently of the local PC.
- Interrupted local work is recoverable or clearly marked failed/blocked without duplicate side effects.
- Backup restore and artifact integrity are demonstrated, not merely configured.

### OB-026 — P2: Select one unified social inbox (conditional)

**Candidates:** Evaluate BrightBean Studio's social inbox capabilities against the user's already-forked Chatwoot deployment. Do not deploy both as duplicate inbox authorities.

**Work for Claude**
- Compare actual platform coverage for comments, mentions, DMs and reviews; API/webhook support; multi-workspace permissions; operational maturity; data retention; and AGPL-3.0 obligations.
- Prefer reusing the existing Chatwoot deployment if it satisfies the required channels and workflow.
- Fork or integrate BrightBean only if a documented capability gap justifies it.

**Acceptance**
- One selected inbox system, a verified channel/feature matrix and a minimal integration boundary; no duplicate customer-conversation database in OneBridge.

### OB-027 — P2: Add social analytics and listening only where justified

**Work for Claude**
1. Use Postiz's qualified native analytics first; map only required metrics into OneBridge artifacts or reporting.
2. Evaluate [Open Social Listening](https://github.com/SocQAPI/open-social-listening) only after checking its SocQ API dependency, pricing, quotas, data rights, freshness and platform coverage.
3. Do not build scrapers or promise access to private/non-public platform data.
4. Separate observed metrics from inferred sentiment or AI-generated recommendations.

**Acceptance**
- Metric definitions, source, collection time, freshness and limitations are recorded.
- Any paid API dependency and operating cost are explicit before activation.

### OB-028 — P2: Govern MCP Ads and paid campaign operations

**Work for Claude**
1. Reuse the already-forked MCP Ads capability if it passes a fresh code, API and license review; do not create another advertising engine.
2. Default to read-only inspection and reporting.
3. Require explicit human approval before campaign launch, material campaign changes, budget changes or any spend-increasing action.
4. Enforce account scope, currency, daily/lifetime budget caps, idempotency, audit records and an operator kill switch.
5. Never let an agent autonomously increase spend or bypass the approval path.

**Acceptance**
- Read-only reporting is verified separately from write operations.
- All spend-affecting operations fail closed without an authenticated, scoped approval.
- Budget caps and kill-switch behavior have targeted tests and controlled test-account evidence.

### OB-029 — P0 before commercial distribution: License and supply-chain review

- Keep AGPL services such as Postiz/TryPost/BrightBean independently deployed; do not copy their code into the Apache-2.0 OneBridge core.
- Review network-use/source-offer obligations, notices, dependency licenses, container images and generated SBOM for the exact pinned versions.
- Record modifications, upstream commit/tag, license texts and deployment boundaries.
- Obtain a focused legal review before offering a modified AGPL service commercially.

**Acceptance**
- A version-specific license/provenance report and updated notices/SBOM are attached to the release evidence.

### Claude execution contract

- Start only after VLA completion and explicit user instruction.
- Execute one backlog ID at a time; do not batch-fork projects.
- Before editing, inspect the current branch, HEAD, worktree status and relevant upstream version; preserve all existing user changes.
- Work on a dedicated feature branch. Never modify `main`, force-push, or merge without explicit authorization.
- Prefer configuration and existing interfaces over code. No new Agent Runtime, Controller, Scheduler, Queue, database or Approval engine.
- Run focused tests for the changed boundary; do not launch a long full-suite run unless explicitly requested.
- Report changed files, exact test commands/results, live-vs-mock evidence, remaining risks and commit SHA. Do not claim live qualification from mock tests.
