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

### Decision update (2026-12-09) — Reuse existing projects

- **Organic publishing and public engagement:** prefer the existing [SocialFactory](https://github.com/kevin781130-netizen/SocialFactory) fork of pendpost over Postiz. This is a candidate-selection change, not proof of live platform qualification.
- **Private customer conversations and human handoff:** reuse the existing [Chatwoot](https://github.com/kevin781130-netizen/chatwoot) fork; connect its webhook-based AgentBot to OpenMausBot/Qwen.
- **Video production:** CutPilot remains the primary long-video/shorts engine; HyperFrames handles motion graphics and deterministic composition; FormCut handles finished-master ad cutdowns. AI Edit Studio remains an alternative agent-editing candidate, not a parallel production engine.
- **Image/text assets:** use OpenMausBot with the local Qwen route for copy, and the existing H3 Director/ComfyUI path for local image/video generation. MCP Ads image generation is an optional OpenAI-image API path, not the local default.
- **Paid campaigns and ad reporting:** retain MCP Ads. Do not use its organic publishing tools as a second publisher while SocialFactory is primary.
- **Safety:** OB-021 remains a P0 blocker. No live publishing, public reply, campaign launch or spend-affecting action until authenticated approval identity and fail-closed authorization pass.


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

### OB-022 — P1: Qualify existing SocialFactory (pendpost fork) as the primary organic social publishing and engagement engine

**Decision:** Replace Postiz as the first publishing candidate with the existing [kevin781130-netizen/SocialFactory](https://github.com/kevin781130-netizen/SocialFactory) repository. The audited repository is a fork of `pendpost/pendpost` (the package/runtime is named `pendpost`), not a separately implemented SocialFactory engine. The user's `develop` branch is at `c2e3589ab90a10f4315adcb43dc5b0fe50c29280`; upstream `pendpost/pendpost/develop` is at `992cbd1b402e7a2d9cef216b707bd64a169f9104`, four commits ahead. The comparison shows no fork-only commits ahead of upstream. Review those four upstream commits, then fast-forward the fork and pin the exact accepted SHA. Keep the service independently deployed; do not copy its scheduler, OAuth implementation or provider code into the Apache-2.0 OneBridge core.

**Audited code/documentation capabilities (not live-account qualification):**
- MCP-native social planner with 138 advertised tools, 14 publishing lanes, human approval, brand/content checks and scheduling.
- 11 documented stable publishing platforms: Instagram, Facebook, LinkedIn, YouTube, X, Telegram, Discord, Mastodon, Nostr, WordPress and Ghost. Four lanes are marked beta: Reddit, Pinterest, TikTok and Google Business Profile. TikTok must remain explicitly **BETA / NOT LIVE-QUALIFIED** until the user's own account and app permissions pass.
- Public-comment support includes a comment inbox and platform-specific read/reply/moderation/reaction paths. The audited capability table identifies 10 comment-capable lanes; LinkedIn comment reading is currently unavailable in this build, and Reddit replies remain human-gated.
- Radar and the owner-controlled “Respond for me” workflow can triage public signals, queue paced actions and draft replies. Sensitive actions become confirmation requests; automatic public replies are allowed only within an owner-defined trust policy.
- The built-in autonomous engagement runner has a verified Claude Code provider. Gemini CLI and Codex are present but unverified. Do not rely on this built-in runner for local Qwen. Use OpenMausBot/Qwen as an external MCP client instead.
- The platform matrix and README describe implementation scope; they do not prove OAuth, publish, reply, analytics or webhook behavior on the user's real accounts.

**Work for Claude**
1. Review the MIT license, dependency/supply-chain posture, upstream changes and exact fork diff. Fast-forward from the current fork commit only after review; pin the accepted upstream commit.
2. Inspect the current self-hosted deployment, MCP/HTTP surfaces, storage, scheduler, webhooks, credential vault and backup/restore requirements.
3. Build a platform-by-platform matrix for account type, OAuth scopes, media formats, post types, comments, replies, moderation, analytics, rate limits and known API restrictions.
4. Verify test-account connection, media upload, draft, approval, scheduling, publish receipt, remote status, cancellation where supported, comments read/reply and failure reconciliation.
5. Keep public publishing and reply writes disabled until OB-021 passes. Do not grant agents direct platform tokens or unrestricted approval/publish tools.
6. Do not install Postiz or TryPost in parallel. Reconsider them only if SocialFactory fails a documented must-have platform or capability.

**Acceptance**
- A version-pinned qualification report records the upstream sync, deployment, license, platform matrix, OAuth prerequisites, test evidence and unresolved limitations.
- Each capability is marked `LIVE_QUALIFIED`, `BETA`, `BLOCKED`, `NOT_SUPPORTED` or `NOT_RUN`; beta/documented support is never reported as live-verified.
- No production public post or reply is made during qualification unless separately authorized.
- The approved service and exact commit are recorded before OB-023 begins.

### OB-023 — P1: Add a thin OneBridge-to-SocialFactory adapter (conditional on OB-022 PASS)

**Work for Claude**
1. Use the existing Adapter Registry, Task Contract, Queue/Worker, Artifact, Audit and compatibility qualification mechanisms.
2. Call SocialFactory through its supported API/MCP interface and keep it as an independently deployed publishing service. Do not import its internal scheduler, OAuth implementation or platform code into OneBridge.
3. Keep SocialFactory credentials inside the adapter/service boundary. OpenMausBot and its model must not receive platform tokens or a direct production publish/approve path.
4. Keep OneBridge as the authoritative external-action approval system. After validating a scoped, unexpired, authenticated OneBridge approval, the adapter may satisfy SocialFactory's downstream approval latch and submit/schedule the approved revision. Do not enable broad SocialFactory auto-approval or expose unrestricted `approve_post` / `publish_due_run` actions to the agent.
5. Persist an idempotent mapping between OneBridge task ID, artifact SHA-256/revision, SocialFactory workspace/account/campaign/post IDs and the final platform post ID.
6. On timeout or uncertain response, query/reconcile the SocialFactory and platform state before retrying; never blindly create a duplicate post.
7. Store publish receipts, remote IDs, timestamps and evidence as OneBridge artifacts/audit events without copying platform credentials into task payloads, artifacts or logs.
8. Map remote states/errors and only claim cancellation where the provider actually supports it.

**Acceptance**
- Contract tests cover draft creation, media upload, approval handoff, scheduling, status, remote failure, timeout reconciliation, retry, duplicate prevention and supported cancellation.
- A controlled test-account Golden Path passes before the adapter is promoted to active.
- The adapter cannot publish without a verified OneBridge approval; agents cannot self-approve or bypass it.
- No new OneBridge controller, Agent Runtime, database, queue or parallel approval authority is introduced.

### OB-024 — P1: Verify the OpenMausBot → OneBridge → SocialFactory production Golden Path

**Work for Claude**
1. First test whether existing OpenMausBot MCP/Skills and OneBridge HTTP APIs are sufficient; add only the smallest bridge if a reproducible blocker exists.
2. Keep OpenMausBot as the user/agent interface, OneBridge as the authority for governed production task and approval state, and SocialFactory as the organic social publishing/engagement executor.
3. Qwen may draft content and proposed replies through the external MCP interface, but it must not hold SocialFactory platform credentials or directly approve/publish production content.
4. Verify content artifact → platform-specific preview → authenticated human approval → adapter handoff → SocialFactory schedule/publish → remote receipt → status/analytics retrieval.
5. Verify task replay, agent retry, service restart, scheduler restart and webhook duplication do not create duplicate posts or bypass approval.
6. Keep SocialFactory's built-in Claude Code engagement runner disabled unless separately qualified; use OpenMausBot/Qwen for the chosen local-model route.

**Acceptance**
- A real test-account Golden Path completes with traceable OneBridge task ID, authenticated approval identity, artifact SHA-256, SocialFactory post ID, platform post ID, publish result and audit evidence.
- No public post or reply occurs before the required approval.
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

### OB-026 — P2: Qualify the existing Chatwoot fork as the customer-support inbox

**Decision:** Prefer the existing [kevin781130-netizen/chatwoot](https://github.com/kevin781130-netizen/chatwoot) fork. Do not deploy BrightBean Studio or another inbox in parallel unless a documented channel/workflow gap remains after qualification.

**Audited code evidence (not live-channel qualification):**
- Chatwoot has an AgentBot model and account-scoped AgentBot API. The AgentBot is webhook-based; it is not itself an LLM or a Qwen runtime.
- The audited fork contains Instagram and TikTok webhook controllers and the account conversation/message API. Actual channel availability, permissions and supported message types still require test-account verification.

**Work for Claude**
1. Use Chatwoot as the canonical private customer-conversation inbox for supported DMs, customer support, assignment and human handoff.
2. Connect Chatwoot AgentBot webhooks to OpenMausBot/Qwen through authenticated, signed, idempotent event delivery. Do not expose Chatwoot credentials or platform tokens to the model.
3. Verify account/workspace isolation, contact mapping, conversation threading, attachments, webhook retries, outbound reply receipts, retention and human takeover.
4. Use SocialFactory for public post comments/Radar engagement; route private DMs and support conversations to Chatwoot. Do not ingest the same event into both systems.
5. If Chatwoot later passes the complete public-comment matrix, consolidate that channel there rather than maintaining duplicate inboxes.

**Acceptance**
- One canonical customer-support conversation store, a verified channel/feature matrix and a minimal webhook boundary.
- Test evidence proves inbound event → Qwen draft → review/approval → outbound reply → receipt and human takeover.
- Duplicate webhook deliveries do not create duplicate replies; cross-tenant access is rejected.

### OB-027 — P2: Add organic and paid social analytics only where justified

**Work for Claude**
1. Use SocialFactory's qualified native organic-post/account insights first; map only required metrics into OneBridge artifacts or reporting.
2. Use the existing MCP Ads project for paid-campaign reporting and cross-platform ad performance. Keep paid and organic metrics separate.
3. Evaluate [Open Social Listening](https://github.com/SocQAPI/open-social-listening) only if SocialFactory Radar and the selected inbox have a documented monitoring gap; verify its SocQ API dependency, pricing, quotas, data rights, freshness and platform coverage first.
4. Do not build scrapers or promise access to private/non-public platform data.
5. Separate observed metrics from inferred sentiment or AI-generated recommendations.

**Acceptance**
- Metric definitions, source, collection time, freshness, timezone and limitations are recorded.
- Organic-post analytics and paid-campaign analytics are tested separately with authorized test accounts.
- Any paid API dependency and operating cost are explicit before activation.

### OB-028 — P2: Govern MCP Ads and paid campaign operations

**Decision:** Keep the existing [MCP Ads](https://github.com/kevin781130-netizen/mcp-ads) project as the paid-advertising and ad-reporting engine. It already contains Meta/Google Ads management and reporting, Meta Page comment/message operations, a limited organic-social action set and creative-generation tools. Do not create another advertising engine or use MCP Ads as a second general-purpose organic publisher while SocialFactory is primary.

**Work for Claude**
1. Reuse the already-forked MCP Ads capability after a fresh code, API, OAuth, permission and license review.
2. Default to read-only inspection and reporting. Keep all write operations disabled until OB-021 passes.
3. Require explicit human approval before campaign launch, material campaign changes, budget changes or any spend-increasing action.
4. Enforce account scope, currency, daily/lifetime budget caps, idempotency, audit records and an operator kill switch.
5. Keep MCP Ads' creative image generation optional: the audited implementation defaults to OpenAI image models (for example `gpt-image-2`), so it is a cloud/API route, not the local RTX 5090 route. Prefer the existing H3 Director/ComfyUI path for local image/video generation when local execution is required.
6. Never let an agent autonomously increase spend or bypass the approval path.

**Acceptance**
- Read-only reporting is verified separately from write operations and creative generation.
- All spend-affecting operations fail closed without an authenticated, scoped approval.
- Budget caps and kill-switch behavior have targeted tests and controlled test-account evidence.
- Organic publishing remains owned by SocialFactory; any exception requires a documented missing-platform case.

### OB-029 — P0 before commercial distribution: License and supply-chain review

- SocialFactory/pendpost and MCP Ads are MIT-licensed in the audited repositories. Keep their notices, attribution, dependency licenses and exact upstream commit provenance.
- Chatwoot's Community code is MIT in the reviewed scope; enterprise directories/features may have separate terms. Review the exact files and build used.
- CutPilot's core is described as MIT-first; HyperFrames is Apache-2.0; ComfyUI is GPL-3.0. Review each project, model weight, custom node, font, media asset and runtime dependency separately.
- Keep independently deployable services separate from the Apache-2.0 OneBridge core unless a deliberate license review approves another distribution model. Do not copy source merely to integrate an API/MCP service.
- Postiz/TryPost/BrightBean are not selected in the current stack. If any AGPL service is reconsidered later, review network-use/source-offer obligations, notices, dependency licenses, container images and SBOM for the exact pinned version before deployment.
- Record modifications, upstream commit/tag, license texts, container digests and generated SBOM.
- Obtain focused legal review before commercial distribution of modified third-party services.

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

**Existing production-engine selection**
- **CutPilot:** primary candidate for long-form video → Shorts/Reels/TikTok clips, transcript/highlight selection, reframing, filler/dead-air removal, B-roll, karaoke captions, audio mastering, thumbnails and marketing variants. The active branch `fix/cutpilot-macos-final-convergence-20261208` is at `b0180c09bf1616bdd55118193a9175b058a29e06`; its release/device acceptance is not yet complete, so do not mark it Release Ready. CutPilot has direct YouTube/TikTok/Instagram Reels publisher code, but SocialFactory remains the single scheduled organic-publishing authority to avoid duplicate schedulers and OAuth paths.
- **AI Edit Studio:** local-first editor with 59 agent tools and a documented long-to-shorts workflow. Keep as a qualified alternative for agent-driven editing; do not run it in parallel with CutPilot for the same production job until a same-source quality/latency/cost comparison selects one.
- **FormCut:** retain for precise short advertising cutdowns from a finished master; its cutdown workflow still requires human editorial judgment and is not the default long-video social clipper.
- **HyperFrames:** use for HTML/CSS/JavaScript motion graphics, animated captions, layouts, transitions and deterministic MP4 composition.
- **H3 Director/ComfyUI:** use the existing image/video generation path for local creative assets, subject to model/workflow/license and visual acceptance.
- **MCP Ads:** optional cloud ad-image generation through OpenAI image models; not the default local asset generator.

**Work for Claude**
1. Reuse OneBridge's existing Artifact and object-storage foundations as the canonical provenance/integrity record; do not add a second general-purpose asset database or object store.
2. Define the minimum content metadata needed for social use: title, brand/workspace, campaign, media type, MIME type, dimensions, duration, aspect ratio, language, tags, source task, SHA-256 and lifecycle status.
3. Use SocialFactory's supported media-upload mechanism for platform delivery; store only stable references and evidence in OneBridge.
4. Support image, video, thumbnail, caption/subtitle and platform-specific derivative references.
5. Define retention, deletion and orphan cleanup without deleting assets still referenced by published posts or audit records.
6. Compare CutPilot and AI Edit Studio on the same source sample only when the user authorizes a targeted acceptance; do not introduce AutoClip as another overlapping engine.

**Acceptance**
- A generated CutPilot/H3/HyperFrames artifact can be traced from source task through content record to the SocialFactory post and remote platform receipt.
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

### OB-034 — P1: Connect public comment/reply and private customer-support workflows

**System boundary**
- SocialFactory owns public post comments, public engagement signals and Radar-driven actions.
- Chatwoot owns private customer conversations/DMs, support assignment and human handoff.
- OpenMausBot/Qwen is the AI interface and reply drafter; OneBridge owns governed production tasks and external-action approval.
- Do not route the same inbound event to both inboxes or create a second customer-conversation database in OneBridge.

**Work for Claude**
1. Verify SocialFactory's per-platform comment read/reply/moderation permissions, thread handling, webhook/polling behavior and platform restrictions.
2. Verify Chatwoot's supported private-message channels, Instagram/TikTok webhook event types, AgentBot webhook authentication and outbound message API.
3. Route inbound public comments/mentions to SocialFactory's comment workflow and private DMs/support messages to Chatwoot.
4. Use OpenMausBot/Qwen to draft responses from approved product, price, size, stock, shipping and policy data. Do not invent inventory, delivery dates, discounts or order status.
5. Default public replies and private messages to draft/review plus authenticated human approval. Only enable narrow FAQ auto-replies after a separately approved allowlist, confidence threshold, source-data check, rate limit and audit policy. Complaints, refunds, payment disputes, order exceptions, personal data and low-confidence cases must go to a human.
6. Preserve source platform, account, contact, conversation/comment IDs, timestamps, approval identity and delivery receipts.
7. Apply idempotency and reconciliation to inbound webhooks and outbound replies. Never send a second reply after an uncertain timeout without checking remote state.

**Acceptance**
- A channel matrix records read/reply support and restrictions for every connected platform.
- Test evidence proves public-comment and private-DM routes separately.
- Duplicate webhooks do not create duplicate replies.
- Unauthorized, cross-tenant or unapproved replies are rejected.
- Human takeover is immediate and prevents the agent from continuing to reply in that conversation.

### OB-035 — P2: Social listening and keyword monitoring

**Work for Claude**
1. Evaluate SocialFactory Radar for public keyword, brand, competitor and community-signal monitoring before adding another listening product.
2. Use Chatwoot for customer-originated private conversations, not as a substitute for public web/social listening.
3. Evaluate Open Social Listening only if a documented Radar coverage gap remains; verify its SocQ API dependency, pricing, quotas, platform coverage, data rights, freshness and retention.
4. Define monitored keywords, brand names, competitor terms, language, exclusions, polling interval, alert thresholds and workspace ownership.
5. Store source URL/ID, provider, observation time and retrieval time; deduplicate repeated observations.
6. Do not scrape restricted/private content or promise access to data unavailable through authorized APIs.
7. Clearly distinguish raw mentions, sentiment classification and AI inference.

**Acceptance**
- A source/coverage/cost matrix is approved before enabling a paid API.
- Monitoring can be paused and rate-limited per workspace.
- Alerts link to verifiable source records and expose collection freshness.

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
