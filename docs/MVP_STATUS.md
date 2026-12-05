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


## Deferred backlog — commercial social operations (ONEBRIDGE-only)

- Added: 2026-12-06
- Scope: **ONEBRIDGE repository and product only. This is not VERA work. Do not modify the VERA repository or treat VERA as a prerequisite for these tasks.**
- Status: **Planned / not implemented / not part of the current MVP release gate.**
- Start condition: **Begin only when the user explicitly instructs Claude to start this ONEBRIDGE backlog.**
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

- This is ONEBRIDGE-only work. Start only after the user explicitly instructs Claude to begin; do not impose VLA/VERA project milestones as prerequisites.
- Execute one backlog ID at a time; do not batch-fork projects.
- Respect dependency order: OB-021/OB-029 security and license gates, OB-022 qualification before OB-023 adapter work, then OB-024/OB-025; execute OB-030–OB-035 only against the selected qualified provider(s), and OB-036 only if multi-customer SaaS is approved.
- Before editing, inspect the current branch, HEAD, worktree status and relevant upstream version; preserve all existing user changes.
- Work on a dedicated feature branch. Never modify `main`, force-push, or merge without explicit authorization.
- Prefer configuration and existing interfaces over code. No new Agent Runtime, Controller, Scheduler, Queue, database or Approval engine.
- Run focused tests for the changed boundary; do not launch a long full-suite run unless explicitly requested.
- Report changed files, exact test commands/results, live-vs-mock evidence, remaining risks and commit SHA. Do not claim live qualification from mock tests.


### OB-030 — P1: Social account, workspace and team access management

**Work for Claude**
1. Reuse the selected social-publishing engine's supported OAuth and account-connection flows; do not implement a second platform OAuth/token vault in OneBridge.
2. Define the OneBridge-side mapping for tenant/workspace, connected provider account, provider account ID, granted scopes, connection status and owning user/team.
3. Ensure platform access/refresh tokens remain in the publishing service's protected credential store and never appear in OneBridge task payloads, logs, artifacts or agent context.
4. Enforce workspace membership and role-based access for viewing, connecting, disconnecting and using social accounts.
5. Support disconnected, expired, revoked and insufficient-scope states with explicit operator-visible diagnostics.

**Acceptance**
- A test workspace can connect, list, authorize and disconnect supported test accounts.
- Cross-tenant account access is rejected.
- Tokens are never returned to agents or written to OneBridge logs/artifacts.
- Required platform scopes and reauthorization behavior are documented per provider.

### OB-031 — P1: Unified content library and media asset lifecycle

**Work for Claude**
1. Reuse OneBridge's existing Artifact and object-storage foundations as the canonical provenance/integrity record; do not add a second general-purpose asset database or object store.
2. Define the minimum content metadata needed for social use: title, brand/workspace, campaign, media type, MIME type, dimensions, duration, aspect ratio, language, tags, source task, SHA-256 and lifecycle status.
3. Use the selected publishing engine's supported media-upload mechanism for platform delivery; store only stable references and evidence in OneBridge.
4. Support image, video, thumbnail, caption/subtitle and platform-specific derivative references.
5. Define retention, deletion and orphan cleanup without deleting assets still referenced by published posts or audit records.

**Acceptance**
- A generated CutPilot/H3 artifact can be traced from source task through content record to the remote post.
- MIME type, size, dimensions, duration and platform constraints are validated before submission.
- Duplicate uploads are avoided where the upstream API supports idempotency or content lookup.
- Asset provenance and integrity can be verified by SHA-256.

### OB-032 — P1: Complete social post lifecycle and platform-specific publishing controls

**Work for Claude**
1. Verify the selected engine's actual support for draft creation, edit, schedule, reschedule, cancel, publish-now and remote status retrieval for each platform.
2. Define a platform capability matrix rather than assuming all providers support identical operations.
3. Support per-platform caption/text variants, hashtags, mentions, thumbnail/cover, alt text, visibility, location and media ordering only where the official platform API permits them.
4. Validate character limits, media formats, aspect ratios, duration, file size, account type and platform-specific requirements before scheduling.
5. Preserve the human approval boundary for all externally visible actions; edits that materially change approved content must invalidate or renew approval.
6. Reconcile remote state after timeouts and webhook duplication; never blindly retry a potentially successful publish.

**Acceptance**
- A provider-by-provider matrix lists supported operations and known restrictions with evidence.
- Targeted tests cover draft, edit, schedule, reschedule, cancel, publish, timeout reconciliation and approval invalidation.
- Unsupported operations fail clearly without pretending they succeeded.

### OB-033 — P1: Full social analytics coverage

**Work for Claude**
1. Start with the selected publishing engine's native analytics and official provider APIs.
2. Define separate metric groups for account/profile, individual post, audience/demographics and historical content; do not claim a metric is available unless the provider exposes it for the connected account type and scopes.
3. Record metric definition, provider, account/post ID, collection timestamp, reporting window, timezone, freshness, aggregation method and source evidence.
4. Support historical content not originally published through the system when the provider API allows it.
5. Normalize cross-platform metrics without treating different provider definitions (views, reach, impressions, engagement) as interchangeable.
6. Keep raw provider results traceable and distinguish measured facts from AI-generated interpretation or recommendations.

**Acceptance**
- A per-platform analytics matrix lists available metrics, account prerequisites, scopes, retention windows and limitations.
- Account-level and post-level reporting are tested with real test accounts.
- Historical-content coverage is explicitly verified or marked unsupported.
- Reports disclose missing, delayed, estimated or non-comparable metrics.

### OB-034 — P1: Unified social inbox and comment/reply workflow

**Work for Claude**
1. Compare the already-forked Chatwoot deployment against BrightBean Studio only for documented gaps in social comments, mentions, DMs and reviews.
2. Select one inbox authority; do not deploy two competing conversation stores or duplicate customer identities.
3. Verify provider-specific read/reply permissions, webhook coverage, message threading, attachments, moderation/deletion limits and retention.
4. Route proposed AI replies through a draft/review step. Require authenticated human approval before sending public replies or sensitive/private messages until a separately approved policy permits narrower automation.
5. Preserve source platform, account, conversation/message IDs, timestamps and delivery receipts.
6. Apply idempotency and reconciliation to inbound webhooks and outbound replies.

**Acceptance**
- A channel matrix records read/reply support and restrictions for each connected platform.
- Duplicate webhooks do not create duplicate messages.
- Unauthorized, cross-tenant or unapproved replies are rejected.
- The selected inbox and system-of-record boundary are documented.

### OB-035 — P2: Social listening and keyword monitoring

**Work for Claude**
1. Evaluate the selected publishing/inbox providers' native monitoring first.
2. Evaluate Open Social Listening only after verifying its SocQ API dependency, pricing, quotas, platform coverage, data rights, freshness and retention.
3. Define monitored keywords, brand names, competitor terms, language, exclusions, polling interval, alert thresholds and workspace ownership.
4. Store source URL/ID, provider, observation time and retrieval time; deduplicate repeated observations.
5. Do not scrape restricted/private content or promise access to data unavailable through authorized APIs.
6. Clearly distinguish raw mentions, sentiment classification and AI inference.

**Acceptance**
- A source/coverage/cost matrix is approved before enabling a paid API.
- Monitoring can be paused and rate-limited per workspace.
- Alerts link to verifiable source records and expose collection freshness.
- Unsupported platforms and unavailable data are explicitly reported.

### OB-036 — P2 / conditional: Usage metering, plans and subscription billing

**Scope condition:** Required only if the user decides to sell ONEBRIDGE as a multi-customer hosted SaaS. It is not a prerequisite for operating the user's own brand.

**Work for Claude**
1. First define billable units: connected accounts, published posts, media storage, worker/GPU minutes, analytics/listening API usage and seats.
2. Implement metering against existing tenant/workspace/task boundaries; do not add a second identity or task ledger.
3. Define quotas, soft warnings, hard limits, grace periods, overage policy and operator overrides.
4. Evaluate a payment provider only after commercial model, supported countries, tax/invoicing and refund requirements are specified.
5. Never allow billing webhooks to grant elevated permissions without signature verification and idempotent event processing.

**Acceptance**
- Usage records are attributable, deduplicated and auditable per tenant and billing period.
- Quota enforcement is tested at boundaries and does not corrupt already-running tasks.
- Billing remains disabled for single-brand/self-hosted operation unless explicitly enabled.
- Payment-provider, tax and legal requirements are documented before launch.
