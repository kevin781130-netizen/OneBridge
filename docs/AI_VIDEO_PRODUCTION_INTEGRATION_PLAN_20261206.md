# ONEBRIDGE — AI 影片製作整合計畫

- 日期：2026-12-06
- 狀態：PLANNED / 文件與待辦登記；尚未實作影音 Adapter
- 基線：main 2ed7fafefbf350eb1881ad97c22a565a52ed5be5
- 相關既有規格：[Motion Design & Cross-Project Integration](MOTION_DESIGN_AND_CROSS_PROJECT_INTEGRATION_PLAN.md)、[MVP Status](MVP_STATUS.md)

## 1. 產品邊界（不可擴張）

ONEBRIDGE 是正式生產任務的 Control Plane，不是新的 Agent Runtime、影片編輯器或生成引擎。

- 對話與自然語言 Agent：沿用現有 OpenMausBot / 已授權的 Claude Code 等客戶端。
- ONEBRIDGE：只負責正式任務、持久化 Queue、Adapter、Artifact、Approval、Audit、Review 與 Release。
- H3 Director：角色、劇本、鏡頭、分鏡、視覺生成及 Take。
- CUTPILOT：素材、ASR、Canonical Timeline、剪輯操作、字幕、混音、FFmpeg Render 與剪輯版本。
- VERA：可選的獨立證據驗證；不是影片製作的必經中介。
- HyperFrames：沿用既有 Motion Design 企劃中的官方 CLI / Skills；不在 ONEBRIDGE 重寫動畫引擎。
- yt-dlp：僅作可選參考素材取得工具，必須有使用者授權及來源網站允許；不得繞過 DRM、登入限制或存取控制。

一般聊天、手動剪輯及不需要正式生產治理的任務，不強制建立 ONEBRIDGE Task。

## 2. 目前程式碼審計

### 已有底座

- TaskContract v1.0、持久化 Task / Project / Artifact / Approval。
- Adapter Protocol、Registry、Capability、Qualification。
- Local / S3 相容的 content-addressed Artifact Store。
- Durable Worker Queue、Checkpoint、Revision、Rollback。
- Approval、Audit、Release Gate、Review Portal。

### 已確認的缺口

1. TaskContract 的 ArtifactKind 目前為 content / design / code / test_report / release / other；不得把 design 誤當 video。
2. ArtifactManifest 有 media_type、sha256、size、uri，但沒有完整影音技術中繼資料。
3. LocalObjectStore / S3ObjectStore 目前主要提供 put_bytes；大型 MP4 不應先整個讀入記憶體再傳送。
4. preview.py 與 Review Portal 目前只允許 PNG / JPEG / WebP / GIF / PDF；沒有 MP4 播放器或 Range Streaming。
5. Adapter Registry 尚無 CutPilot 或 H3 Director Adapter。
6. CutPilot 的多工具工作流程需要由 OneBridge 做明確的 Task Contract → Tool Sequence 翻譯；不可假設一個通用 MCP Tool 就能自動完成所有多步工作。
7. OneBridge Approval 與 CutPilot 的剪輯確認目前是不同權限邊界，尚無可信授權收據對接。

## 3. 統一交接資料契約

不得讓專案間傳遞任意本機路徑。以 Project ID、Asset ID、Revision、SHA-256 與版本化 JSON sidecar 傳遞。

### 3.1 media_artifact.v1

至少包含：

- schema、artifact_id、producer_project、producer_revision。
- asset_id、filename、media_type、sha256、size_bytes。
- duration、width、height、frame_rate numerator / denominator。
- video_codec、audio_codec、sample_rate、channels。
- source_artifact_ids、shot_ids、take_id（適用時）。
- qc_report_artifact_id（有完成 QC 才填）。

影音檔仍使用現有 ArtifactManifest 儲存與稽核。第一版可沿用 kind=other + 正確 media_type，另存 media_artifact.v1 sidecar；不得為了影片急著破壞 TaskContract v1.0 相容性。未來若確實需要新增 media kind，再另立向後相容的契約版本。

### 3.2 style_profile.v1

由 CUTPILOT 產生可核對的畫面、音訊、字幕與時間碼證據；由既有 Agent 整理成風格表；ONEBRIDGE 保存其版本與審批紀錄。

欄位至少區分：

- visual_style：構圖、鏡頭、光線、色彩，供 H3 選用。
- editorial_style：節奏、切點、轉場、字幕，供 CUTPILOT 選用。
- audio_style：旁白、音效、配樂與 Ducking，供 CUTPILOT 選用。
- recurring_patterns 與 one_off_traits。
- references：來源 Asset ID、SHA-256、時間範圍、證據畫格／文字片段。
- confidence、適用性與使用者確認狀態。

不得把模型推測寫成已驗證觀察；每個觀察都必須能回到來源與時間碼。

### 3.3 edit_plan.v1 / qc_report.v1

- edit_plan.v1 必須綁定 CutPilot project_id、base_revision、EditOperation[]、normalized_plan_sha256。
- qc_report.v1 必須保留每項 PASS / WARN / FAIL / SKIP、測量值、門檻、證據及工具版本。SKIP 不得轉成 PASS。

## 4. 開發工作項目

### OB-021 — 影音 Artifact 與大檔串流

- 為 media_artifact.v1 建立 schema / contract tests。
- Artifact Store 增加 file/stream 型 put 與 hash 計算；避免將大型 MP4 一次載入記憶體。
- 保持 content-addressed、immutable、SHA-256 驗證。
- 對外只提供受授權的短效下載或串流 URL；不暴露本機路徑、S3 Key 或 Secret。
- 不複製整批原始素材；只傳必要的成品與 sidecar。

驗收：大檔分段上傳、雜湊一致、傳輸中斷、重試、重複上傳、路徑穿越、跨 Tenant 讀取均有測試。

### OB-022 — MP4 Review / Range Preview

- 保留現有圖片與 PDF 預覽路徑。
- 新增獨立的影音 Range Streaming，不把 MP4 加進目前 10 MiB 的整檔 preview loader。
- Review Portal 增加 video controls、metadata、SHA、大小、時長及來源 Artifact 顯示。
- Range request 必須維持 Artifact 權限、租戶隔離及內容雜湊驗證。

驗收：大檔 seek、Range 206、無 Range client、錯誤 MIME、錯誤 SHA、逾期權限、跨 Tenant 全部安全處理。

### OB-023 — CutPilot Adapter

- 沿用現有 Adapter Protocol / Registry / Queue / Artifact，不建第二套 Runtime。
- 先支援 health、capabilities、project context、media import、selection、plan、preview、apply receipt、render status、artifact export。
- OneBridge 只負責將 TaskContract.operation 翻譯成固定且可審計的 CutPilot 工具序列。
- CUTPILOT 的 preview 必須零寫入；apply 必須綁定 base_revision、plan hash、授權收據與 idempotency key。
- CutPilot 的唯讀 MCP 保持唯讀；不可把唯讀工具 scope 放寬。

### OB-024 — H3 Director Adapter

- 只接 H3 已有的本機 HTTP / 專案 API；不把 ComfyUI Node Graph 搬入 ONEBRIDGE。
- 讀取 Project、Shot、Take、media receipt、QC 狀態及受控 Preview。
- 支援的能力由 Adapter capabilities 真實回報；未支援的 cancel / resume 不可假裝可用。
- H3 的模型政策 manual_only 保持不變；ONEBRIDGE 不自動下載模型或改動 ComfyUI 安裝。

### OB-025 — Approval / Receipt 對接

- 剪輯操作批准與正式發布批准是不同動作，不可混為一談。
- 第一階段由 CUTPILOT Review Page 保留剪輯 Apply 的權威確認；ONEBRIDGE 記錄確認收據與 revision。
- ONEBRIDGE Release Gate 負責正式發布批准。
- 不提供模型可呼叫的 confirm / approve shortcut；不接受模型自述 approved=true。
- 逾時、重播、revision 過期或 receipt 不一致時 fail closed。

### OB-026 — Style Profile 與跨專案 Artifact

- 以 style_profile.v1 作為共用 Artifact。
- CUTPILOT 負責客觀素材證據；既有 Agent 負責解讀與整理。
- H3 只消費 visual_style；CUTPILOT 消費 editorial_style / audio_style。
- 每次使用都記錄 style profile revision 與 SHA；使用者可選擇不套用。

### OB-027 — End-to-End Qualification

- 先完成短片 golden task，再擴大到 60 秒以上。
- 流程：素材登記 → 參考分析 → style_profile → H3 分鏡 → CutPilot 匯入 → Preview → 人工 Apply → Render → QC → Artifact Review → Release。
- Windows / macOS 分開驗收；本地模型與 API 模型分開記錄。
- 文件、Mock、工具註冊或單一 API 200 不算端到端 PASS。

## 5. 開發順序

1. OB-021：影音 Artifact 與串流。
2. OB-023：先完成 CutPilot 唯讀 Context / Preview 接線。
3. OB-025：確認剪輯 Apply 與發布 Approval 的單一責任邊界。
4. OB-024：接 H3 Take / Shot / media receipt。
5. OB-026：Style Profile。
6. OB-022：Review Portal 影音預覽。
7. OB-027：完整 golden task。

## 6. 非目標

- 不自建 Agent Runtime、Model Router、MCP Framework、Queue、Database、Sandbox 或 Approval System。
- 不在 ONEBRIDGE 重寫剪輯、轉碼、字幕、混音、ComfyUI 或 HyperFrames。
- 不要求所有對話都經過 ONEBRIDGE。
- 不將 H3、CUTPILOT、VERA 合併成單一巨型專案。
- 不在沒有授權的情況下下載參考影片或自動發布社群內容。

## 7. 完成定義

每個 Adapter 都必須有真實端點、版本、能力、錯誤語意、授權邊界與可重現測試。正式完成必須有真實 MP4、SHA-256、sidecar、QC 報告及人類審批收據。任何 NOT_RUN / BLOCKED / SKIP 都要明確保留，不得包裝成 PASS。

本文件只定義開發範圍與待辦，不代表以上功能已實作。
