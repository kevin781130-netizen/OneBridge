# ONEBRIDGE — Po Once 能力對照與社群商業自動化開發清單

- 版本：1.0
- 日期：2026-12-06
- 狀態：PLANNED；尚未實作、尚未完成實機驗收。
- 上位規格：CONTROL_PLANE_AGENT_ECOSYSTEM_PLAN.md v2.0。
- 定位：ONEBRIDGE 的可選商業運營下游，不是 Living Core 或 OneBridge 核心封版的阻塞項。

## 1. 目標與範圍

以 Po Once 作為能力參考，逐步補齊自有品牌商業運營所需的：

1. 多平台帳號連接與 OAuth 憑證生命週期。
2. 媒體素材引用、管理與跨平台格式交付。
3. 社群內容排程、發布、取消、狀態追蹤及失敗對帳。
4. 發布前人工審批與完整稽核。
5. 平台成效、GA4、產品／訂單與 ROAS 回饋。
6. 可 24/7 運作的雲端控制平面與背景工作。
7. 由既有 Agent / MCP 工具操作，不另造 Agent Runtime。

Po Once 是功能參考，不代表其閉源 SaaS 後端可直接 Fork。只重用經核實授權的開源模組、Skills、CLI 或協定；不複製其未公開後端，也不因功能清單而預先新增大型框架。

## 2. 不可破壞的架構邊界

- OpenMausBot：唯一預設 Agent／對話入口，沿用現有模型、Skills、Memory、MCP 與工具調用。
- ONEBRIDGE：只治理正式商業任務的 Task、持久化狀態、Queue／Worker、Artifact、Approval、Audit 與發布結果；它是正式任務狀態權威。
- VERA：需要程式修改或高階驗證時才使用，不是每次發布的必經層。
- CUTPILOT、H3 Director、ComfyUI 等：維持專業工具的原生執行引擎；以既有 CLI／API／MCP／Manifest／Artifact 交接。
- 本地 RTX 5090：優先處理影片／圖片生成、剪輯及高 GPU 負載工作。
- 雲端常駐層：承載 OneBridge API、持久化資料庫、物件儲存、背景 Worker、OAuth callback、平台 Webhook 與分析同步。若要求定時任務在本機關機時仍執行，排程與發布執行端必須位於持續運作的雲端或託管平台。
- 本機 GPU Worker 與雲端控制平面分離；使用已驗證的受控 Adapter／工作交接，不把本機服務直接暴露到公網。

**禁止重複建造：** 第二套 Agent Runtime、Model Router、Skills Registry、MCP Gateway、Queue、Worker、Scheduler、Approval、Artifact Store、資料庫或通用控制台。先驗證現有能力；只有實機證明存在阻塞，才提出單一薄 Adapter 或最小擴充。

## 3. Po Once 能力對照與 ONEBRIDGE 缺口

| 能力 | ONEBRIDGE 可重用基礎 | 尚需驗證／補足 |
|---|---|---|
| Agent 操作入口 | OpenMausBot 現有 Agent、Skills、MCP | OpenMausBot → OneBridge 真實任務 UAT、重播與取消 |
| 任務與背景執行 | OneBridge Task、持久化 Queue、Worker、Checkpoint | 定時派發、時區、取消、逾時對帳是否已滿足社群發布 |
| 帳號與 OAuth | 現有 Identity／Secret 邊界 | OAuth consent、callback、refresh、revoke、tenant 隔離與最小 scopes |
| 媒體素材 | Content-addressed Artifact、Local/S3-compatible Object Store | 大型 MP4 上傳／下載、容量限制、metadata、預覽與跨專案 URI |
| 多平台發布 | Adapter SDK／Registry | 真實平台 API、帳號連接、上傳、排程、發布狀態、失敗重試與去重 |
| 人工審批 | 現有 Approval／Release Gate／Audit | 驗證其是否能綁定確切平台、帳號、文案、媒體雜湊、發布時間及單次授權 |
| 成效分析 | Task／Artifact／Audit 可保存結果 | 平台 Insights、GA4、訂單、歸因及 ROAS 的來源與欄位映射 |
| 24/7 雲端運行 | 現有部署、DB、Queue／Worker、S3 相容儲存 | 真實雲端 UAT、TLS、備份、監控、重啟恢復、Webhook 與 Secret 管理 |

目前不能宣稱已有 Po Once 等級的 OAuth 帳號中心、社群排程發布或 GA4／ROAS 分析。上述均列為待驗收缺口，不得以 Mock PASS 代替真實平台證據。

## 4. 開源模組候選與採用界線

以下是候選，不代表已安裝、已整合或已通過商業授權審查。先固定上游 Repo、release／commit、License 與依賴，再做隔離 PoC；不直接把整套專案搬入 OneBridge。

| 候選 | 可借用能力 | 建議採用方式 | 限制／驗收 |
|---|---|---|---|
| [Infisical](https://github.com/Infisical/infisical) | Secret、憑證、版本與輪替管理 | 先做 staging Secret Provider PoC，評估保存 OAuth access／refresh token | 它是 Secret Manager，不等於 OAuth 帳號連接服務；上游 MIT 授權有 ee 目錄例外，須核對實際採用路徑 |
| [AutoClip — zhouxiaoka](https://github.com/zhouxiaoka/autoclip) | 影片剪輯後的多平台發布、排程、日曆及取消流程參考 | 只審查發布 Adapter／工作流程可否獨立重用 | 先核對實際平台依賴、Cookie／第三方 Upload API、版本與 License；不取代 CUTPILOT |
| [AutoClip — SREEGEETHES](https://github.com/SREEGEETHES/Autoclip) | 本機剪輯後交由 Buffer 排程，使用自有 R2 暫存媒體 | 作為「本機生成＋外部發布服務」分工參考 | 不是完整社群 SaaS；Buffer 與 R2 仍是外部依賴，不能視為 OneBridge 原生發布能力 |
| [vLLM](https://github.com/vllm-project/vllm) | 本地模型推論與服務 | 僅在現有 Ollama／LM Studio 端點有吞吐或部署阻塞時做基準比較 | 非社群發布模組；Apache-2.0；不新增 Model Router |
| [Chrome DevTools MCP](https://github.com/ChromeDevTools/chrome-devtools-mcp) | Agent 的瀏覽器檢查、除錯與受控操作 | 官方 API 不可用時才評估，先唯讀、再限定操作 | Apache-2.0；瀏覽器內容可能暴露給 MCP Client；不可存取不必要的帳號或個資，不得繞過平台限制 |
| [Playwright](https://github.com/microsoft/playwright) | 瀏覽器自動化與端到端測試 | 優先用於測試環境、登入流程驗收及 UI smoke test | 不把瀏覽器腳本當成官方發布 API 的替代品 |
| [n8n](https://github.com/n8n-io/n8n) | 外部 Webhook、通知及確定性流程觸發 | 僅作外部觸發／通知的可選 glue；OneBridge 仍是正式任務狀態權威 | 採 Sustainable Use License／Enterprise License，不是一般 OSI 開源授權；若讓客戶建立／編輯流程或以 SaaS 方式提供，必須先取得商業授權判定 |
| [NGINX](https://github.com/nginx/nginx) | 雲端 HTTPS Reverse Proxy、TLS 終止與流量入口 | 作為部署層設定，不嵌入 OneBridge 核心 | BSD-2-Clause；仍需搭配 OneBridge 身分驗證、網路限制與 Webhook 簽章 |
| OpenSRE | Worker／服務可靠性候選 | 只在現有 Worker 監控與恢復有可重現缺口時評估 | 本清單尚未鎖定唯一上游 Repo、版本及 License；目前 NOT_ADOPTED |
| [OpenWorker](https://github.com/openworker-io/openworker) | AI Worker 的角色、權限與治理概念參考 | 僅比較治理模型，不接管 OneBridge Queue／Worker | 不視為現成的社群排程服務；上游版本與 License 仍須逐項核對 |
| OpenUI | 前端介面候選 | 暫不採用 | 已有 OpenMausBot 作為統一入口；避免新增第二套聊天／控制台 |

### 4.1 不應誤用的模組

- Infisical 管理秘密，不負責替各社群平台完成 OAuth 合約、帳號授權與發布權限設計。
- n8n 不得成為第二份 Task DB、Approval DB 或正式任務狀態來源；其授權限制必須先核實。
- Chrome DevTools MCP／Playwright 是受限瀏覽器工具，不是繞過平台 API、驗證碼、權限或服務條款的手段。
- vLLM 是模型服務選項，不是 Agent Runtime，也不需要因社群自動化而強制導入。
- OpenSRE／OpenWorker 尚未通過與 OneBridge 現有 Queue／Worker 的差異審計，不可先安裝再找用途。
- 本輪沒有確認可直接提供完整 GA4／ROAS 商業分析閉環的開源模組；先以官方資料 API 與明確事件契約驗證，不湊數引入另一套分析平台。

## 5. 開發優先序

### P0 — 先驗既有閉環，不擴張核心

1. **Approval Hardening**：驗證發布批准能否綁定平台、帳號、文案、媒體 SHA-256、發布時間、revision／plan hash、操作者及單次 nonce；逾時與重播必須 fail closed。
2. **OpenMausBot → OneBridge UAT**：驗證 submit、status、artifacts、approve、cancel、retry；確認 thread/send ID 與 task_id 對應、重播不重複派送、逾時後可查詢真實執行狀態。
3. **Pendpost Publishing UAT**：先做模擬發布，驗證內容、媒體、目標帳號、時間、狀態與審批紀錄；第一個驗收 Gate 不得對外部社群帳號寫入或實際發布。
4. **MCP Ads paused-state UAT**：只驗證暫停狀態、讀取與權限邊界，不啟動廣告、不增加預算、不產生付費操作。

### P1 — 補齊商業發布的最小真實能力

1. **OAuth／Secret PoC**：以 Infisical staging 驗證憑證寫入、讀取、輪替、撤銷、租戶隔離與 log redaction；先用測試帳號，不存正式客戶 Token。
2. **Social Publishing Adapter**：先選一個已取得測試授權的平台，驗證 media upload、draft、schedule、cancel、publish status、bounded retry、idempotency 與 timeout reconciliation。優先重用現有 Adapter SDK。
3. **Scheduler Fit Check**：先測 OneBridge 現有 Queue／Worker 是否能安全支援未來時間的任務、時區、取消及重啟恢復。若不足，先提出最小 schedule-at 擴充或外部觸發方案；不得建立第二套通用 Scheduler。
4. **H3 → CUTPILOT Handoff**：驗證影片／素材 Manifest、URI、SHA-256、FPS、duration、尺寸及版本交接，不搬移兩邊的領域引擎。
5. **Large Video Artifact**：用真實大檔驗證上傳、下載、物件儲存、雜湊、容量上限、逾時與權限；只有現有 Artifact 路徑不合格才擴充，不另建 Media Library。
6. **Chatwoot**：列為客戶訊息／客服通道候選；先驗 webhook、身分映射、對話回覆與人工接手，不建立第二套 Agent Runtime。
7. **Cloud Always-on UAT**：驗證 API、DB、Object Store、Worker、Webhook、TLS、備份、監控、重啟及本機 GPU Worker 的安全連線；先在隔離環境完成。

### P2 — 成效與營收回饋閉環

1. **Platform Insights**：取得各平台可授權的曝光、觸及、觀看、互動、點擊與轉換資料，保存來源、抓取時間、帳號及內容 ID。
2. **GA4**：建立 campaign／content ID 對應與 GA4 Data API 讀取驗收；不得把平台曝光直接等同網站轉換。
3. **Product／Order Integration**：接入商品、訂單、退款及毛利資料，先唯讀；明確定義資料來源、時間窗、幣別及去重鍵。
4. **ROAS Feedback Loop**：建立 spend、attributed revenue、conversion window、退款與毛利口徑；資料未對齊時標記 UNKNOWN，不讓 Agent 自動加廣告預算。
5. **Optimization Proposal**：Agent 只提出內容／排程／投放優化建議；發布、廣告支出、價格與訂單操作仍須對應權限及人工批准。

## 6. 分階段 Gate 與驗收

| Gate | 工作 | 最低驗收證據 | 外部副作用 |
|---|---|---|---|
| S0 | Read-only 現況、Repo、License、平台 API 審計 | 固定 Repo／commit／License／API 能力表；列出 UNKNOWN | 無 |
| S1 | 模擬發布 Golden Task | 真實 OneBridge Task、Artifact、Preview、Approval、Audit、Status；可取消及重播去重 | **禁止外部寫入** |
| S2 | OAuth staging | 測試帳號 consent、callback、refresh、revoke、scope、租戶隔離、Secret redaction | 不發布 |
| S3 | 排程與媒體交接 | 未來時間任務、時區、取消、重啟、重試、媒體 SHA／URI、狀態對帳 | 仍以 dry-run 為主 |
| S4 | 單次測試發布 | 僅在另行批准後，以測試帳號驗證單次 grant、實際發布 receipt、重播不重複 | 需另行明確批准；不屬 S1 授權 |
| S5 | Analytics read-only | 平台 Insights／GA4 原始資料、來源時間、欄位映射及可重現計算 | 僅讀取 |
| S6 | Cloud production readiness | 24/7 健康、備份／恢復、TLS、監控、租戶隔離、Secret rotation、Worker restart | 未通過不得正式運營 |

每一 Gate 獨立記錄 PASS／FAIL／NOT_RUN／BLOCKED。Mock、文件存在或 Agent 自述不能代替真實端點與實際產物證據。

## 7. 安全與資料治理

- OAuth token、refresh token、API key 不得寫入 Git、前端 localStorage、一般日誌或 Artifact；按租戶隔離並使用 Secret Provider。
- OAuth callback 驗證 state／nonce、redirect allowlist、scope 與 token audience；撤銷及輪替必須可驗證。
- 每次發布 Preview 必須顯示目標平台／帳號、文案、素材版本與 SHA-256、排程時間及副作用；批准後才可執行。
- 一次批准只對應一份 canonical plan hash、單一任務與明確期限；stale revision 必須重新 Preview／批准。
- 發布 API 使用 idempotency key；逾時先查詢平台狀態與 receipt，再決定是否重試，禁止盲目重送。
- Webhook 驗簽、限制來源、檢查時間戳與重播；外部資料一律視為不可信輸入。
- Ads、價格、訂單、付款等高風險操作維持唯讀或人工批准；本企劃不授權自動花費。
- 雲端與本機 Worker 採最小權限、TLS、出站 allowlist、可撤銷憑證及完整稽核；不公開 OneBridge 管理 API。

## 8. 停止條件

- 若現有 OpenMausBot + 原生 API／MCP／CLI 已能完成一般互動任務，且不需要持久化生產治理，停止 OneBridge 接線。
- 若現有 OneBridge Queue、Worker、Artifact、Approval 已足夠，不得因 Po Once 有相同功能就重寫。
- 若平台沒有官方 API 或授權不允許自動化，不以瀏覽器腳本繞過限制。
- 若 OAuth、發布、分析或授權證據不足，標記 BLOCKED／UNKNOWN，不宣稱已支援。
- 本企劃是可選商業下游，不改變 Living Core 優先序；第一個正式驗收先模擬發布，沒有外部寫入。

## 9. 參考來源

- Po Once 能力參考：https://po-once.com/
- Infisical：https://github.com/Infisical/infisical
- AutoClip（zhouxiaoka）：https://github.com/zhouxiaoka/autoclip
- AutoClip（SREEGEETHES）：https://github.com/SREEGEETHES/Autoclip
- vLLM：https://github.com/vllm-project/vllm
- Chrome DevTools MCP：https://github.com/ChromeDevTools/chrome-devtools-mcp
- Playwright：https://github.com/microsoft/playwright
- n8n：https://github.com/n8n-io/n8n
- NGINX：https://github.com/nginx/nginx
- OpenWorker：https://github.com/openworker-io/openworker

**最終原則：本機負責生成與專業製作，雲端負責常駐商業任務；OpenMausBot 負責 Agent 操作，ONEBRIDGE 負責正式任務、審批、產物與稽核。先證明既有模組能完成一個無外部寫入的 Golden Task，再決定是否新增最小接線。**
