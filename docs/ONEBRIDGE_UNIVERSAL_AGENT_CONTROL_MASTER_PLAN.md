# OneBridge Universal Agent Control — Master Plan v1.0

> PROPOSED / 文件企劃，尚未實作或實機驗收。
> OneBridge 基線：main @ 5546ed7a08ab059e4b12b7229b189938ad9dfdb7。
> 本文件為共用控制層的規範；各專案維持其領域操作契約與資料權威。

## 1. 目標與架構邊界

一次安裝、一個模型設定中心、一個人工 Agent 控制台，透過薄 Adapter 操作不同的獨立專案。保留每個專案原有手動操作及確定性運算，不把其引擎或素材搬入 OneBridge。

```text
使用者 / 原專案 UI / 外部 MCP Host (optional)
                  |
OneBridge Universal Control Center
  ├─ Provider Gateway: Ollama / LM Studio / API
  ├─ Agent: intent → structured proposal
  ├─ Project registry / capability discovery
  ├─ Approval / audit / task orchestration
  └─ Thin project adapter (HTTP or MCP)
                  |
專案自己的 API → validate/preview → approved apply
             → canonical state/history → domain engine
```

- OneBridge 擁有共用 Provider profile、憑證、Agent 調度、工作單與稽核。領域專案擁有其文件、素材、revision、操作驗證、執行、undo/redo 及 render/export。
- 不重建通用剪輯、建模、音樂或程式開發引擎；不合併專案、不要求所有專案共享 Python 環境。
- VERA 或其他高階 Agent 可作為可選規劃端，不是 OneBridge 或領域專案的啟動依賴。
- 模型僅提出方案，不取得專案寫入 key、不直接執行 shell、不自行批准。
- OneBridge 不可用時，各專案原本手動與確定性 pipeline 應可獨立使用；AI 模式顯示 unavailable，不靜默改用其他模型。
- 本文件取代各接入專案各自開發通用 Provider Gateway 與 Agent 控制台的方案，不取代領域規格。

## 2. 已有底座與最小缺口

| OneBridge 基線 | 重用策略 |
|---|---|
| Settings / endpoint_policy / network_policy | 擴充受信任 provider profile 與出站限制 |
| AdapterRegistry / OneBridgeAdapter / SDK | 重用註冊、健康、能力、相容性機制；不強迫互動式剪輯塞進批次 artifact workflow |
| FastAPI / CLI / identity / auth | 同服務增量接線，預設 loopback、啟用認證 |
| task / worker / checkpoint / audit | 耗時工作、取消、重試及證據；短互動不強制排隊 |
| approval / revisions / review portal | 重用審批與 UI 模式；release approval 不等於領域 edit approval |
| MCP HTTP client / plugin SDK | 可選外部協定入口；核心不依賴 MCP Host |

實際缺口：通用模型 adapter、互動式專案控制契約、共用操作面板、共享安裝及註冊生命週期。現有 release/approval 機制尚未證明可以安全授權跨專案即時寫入，必須另行驗證綁定與單次使用。現有 httpx 僅 dev dependency；若選 httpx 作 runtime transport，須明確加入 runtime dependency，或重用既有合格 HTTP transport。禁止新增大框架。

## 3. 共用 Provider Gateway（唯一維護點）

| Provider | 預設 endpoint | 憑證 |
|---|---|---|
| Ollama | http://127.0.0.1:11434/v1 | 本地預設無 key |
| LM Studio | http://127.0.0.1:1234/v1 | 視 server 設定 |
| API | https://api.openai.com/v1 或管理者允許的相容 endpoint | 依 provider |

第一版採 OpenAI-compatible Chat Completions；GET /models 可選（失敗時可手填實際 model ID）。原生 Anthropic/Gemini 協定留待有明確需求及驗收再加 adapter。模型 profile 可選 Qwen 或任意實測相容模型；不假設所有模型有 vision/tool calling/JSON schema。共用 provider list、health、infer 三項能力；不建立三套 Agent。

- server-side profile：profile_id、kind、base_url、model、secret_ref、capabilities、timeout、max_output_tokens、local/remote policy；UI 只看 masked metadata。金鑰與專案/OneBridge token 分離。
- 使用既有 Settings/secret 方式；如需 UI 寫入憑證，採作業系統安全儲存或具權限的本地設定，禁止寫入 git、log、browser localStorage。第一版允許由管理者配置 profile、UI 選擇及測試。
- Loopback 指 OneBridge 所在主機，不一定是瀏覽器主機；LAN/遠端必須明確設定，禁止任意 URL、redirect、SSRF/DNS rebinding、代理環境意外出站。遠端預設 HTTPS；使用 endpoint/network policy 並測試。
- 不自動下載模型、不自動 cloud fallback；遠端傳輸與付費呼叫須使用者明確啟用。Ollama loopback 不等於模型一定離線，local-only 需要限制模型種類與出站。
- 統一 timeout、取消、輸出/context 限額、錯誤分類、usage（如有）；429/timeout 不得無限重試。最多一次受限 JSON 格式修復；仍失敗則不執行。
- 第一版模型只輸出領域 adapter 宣告的 structured operation schema，原生 function calling 非必要。模型能力必須探測或以實測紀錄標記，不得把文字模型當作已看過影像。
- 送模型前只傳選取範圍、必要狀態、能力及經批准的素材摘要；預設不傳原始素材或秘密。遠端圖像/音訊另需明確資料傳輸授權。

## 4. 薄 Project Adapter 契約

這是 proposed contract；名稱是邏輯能力，不宣稱現有 API 路由已存在。用現有 adapter/SDK 擴充最小互動介面，獨立於 batch artifact execute，避免更改既有 adapter 行為。

| 能力 | 輸入/輸出 |
|---|---|
| describe/health | adapter_id、project type、contract version、支持操作與 availability |
| context | project_id、selection → revision、safe domain context、registered asset IDs |
| preview | base_revision + structured operations → normalized plan、diff、warnings、plan hash；零領域狀態寫入 |
| apply | approved plan reference + base_revision + trusted grant → result、new revision |
| undo/redo | expected revision + explicit operator action → new revision |
| open_project | 由已登記入口啟動/開啟原專案（選配） |
| render/export/status | 僅在專案支援且受控時使用；耗時任務走既有 queue/worker（後續） |

- 專案 adapter 自行定義合法 operation schema、時間單位、素材 ID、能力白名單；OneBridge 不把各領域強制轉成通用 timeline。
- 以 HTTP 為本機首選；已有 MCP 服務可作為替代。只登記受信任端點與固定 capability，不允許模型指定 URL 或任意路徑、HTTP method、執行檔。
- Preview/Apply 應使用同一領域驗證器；服務端重驗 revision/hash、鎖、權限及 renderability（適用時）。禁止 mock 成功冒充真實 adapter。
- 領域 API 若沒有持久化復原、可信 preview 或授權檢查，先保持 READ_ONLY；GET 若會 lazy migration，需使用已初始化專案或不持久化的 snapshot loader。
- 對一次 Apply 設計 idempotency key 與查詢/對帳；超時不能判定失敗後直接重送。若領域已提交而 OneBridge 尚未記錄，應以實際領域 revision/receipt reconciliation，不假設跨服務原子交易。
- 跨專案 ID 與 workspace 以 registry namespace 隔離。相容性、health、capability 探測失敗則禁用寫入，不自動升級。

## 5. 共用手動控制台（MVP）

沿用 FastAPI 同源頁面/Review Portal 的簡單 UI 做法，不先導入新前端框架。建議入口 /control（待實作確認）。

界面：專案選擇｜連線狀態｜Ollama/LM Studio/API profile｜model｜選取上下文｜自然語言指令｜Generate｜Preview Diff｜Apply/Reject｜Undo/Redo（支援時）｜原專案入口。

流程：
1. 使用者選擇已註冊專案、模型、素材/片段或該專案支援的選取範圍。
2. Adapter 提供最小 context 和 revision；OneBridge 產生結構化 plan。
3. 專案執行無持久化 preview，顯示標準化差異及不支援操作。
4. 使用者親自批准該版本的 plan 或拒絕。只有批准後執行。
5. 專案驗證、執行、回傳新 revision；OneBridge 記錄操作與 receipt。
6. 使用者可 Undo/Redo 或開啟原專案繼續人工操作/正式輸出。

不做全自動 long loop、無人監督連續渲染或自動發布。原專案 UI 可提供「開啟 OneBridge」與必要 project/selection context handoff，避免重做完整面板。原 UI 更新可先以 refresh/revision polling 實現，不強制 WebSocket。第一版可直接在 OneBridge 指揮操作，不要求另開外部 Agent。

## 6. Approval / 安全

- OneBridge loopback server 仍須啟用身份驗證、session 與 CSRF/origin 防護；不可依賴 loopback 就信任任意網頁。
- read-only model/host 和 trusted operator 權限分離。人類批准由可信 UI/session 簽發或持久化短效、單次 grant，綁定 workspace、project、adapter、operation scope、base_revision、canonical plan hash、actor、expiry/nonce。專案服務驗證 grant 或由受信任 adapter 使用受限憑證執行；寫入入口不可由模型直接呼叫。
- approved=true、plan hash、模型自然語言均不是授權。確認內容與執行內容必須一致，stale revision 返回 conflict，重新 preview、重新批准。
- 不提供任意 shell、檔案、HTTP proxy；素材名稱、文字、metadata 是不可信資料，不得改寫系統權限。
- Audit 記錄 provider/profile/model、project、plan hash、approval、revision、status、耗時/usage；預設不記錄完整 prompt、素材路徑、憑證或內部 reasoning。
- 限制並行、預算、task/plan size。失敗、取消、拒絕、未批准不得改變領域狀態；已執行的取消不冒充回滾。

## 7. 自動共用安裝（Windows/macOS）

目的：任一支援專案的 installer 安裝時可一併確保 OneBridge，但同主機只使用一份共享安裝、設定與資料庫。

- 提供 OneBridge 官方 bootstrap/ensure 命令與 Windows .bat、macOS .command 薄入口；專案 installer 呼叫該固定版本 bootstrap，而非各自複製完整安裝器。
- OneBridge 使用獨立 venv/runtime；不污染專案的 Python、Node、GPU/ML 依賴；不強制 Docker/Homebrew。預設以現有 Python 版本範圍與 SQLite/local storage 運作，正式資料目錄獨立於任何專案。
- 初裝：查找已存在的安裝/service → 驗證 release manifest、checksum、版本 → 必要時安裝固定可信版本 → 初始化/遷移資料 → 啟動或重用 loopback 服務 → register project manifest → health/capability/version handshake。
- 已安裝：不重裝、不覆蓋 profile/secret/db；相容版本直接使用。版本不相容回報並要求明確批准升級；不得 downgrade 或擅自 kill 其他程序。
- 每個專案附小型 manifest：adapter_id、contract_version、OneBridge version range、endpoint 或已批准的啟動描述、health、capability、uninstall registration。只讀資料宣告，禁止下載執行任意指令。
- 使用共享安裝 lock，處理並發安裝、port collision、重複註冊；啟動失敗保留診斷，避免多份 service。實際路徑/port 由 bootstrap discovery，預設 OneBridge 127.0.0.1:8000，不能假設該 port 空閒。
- 更新採固定版本、可恢復安裝、資料備份/相容遷移，必要時回滾；不得自動追 main。卸載任一專案只解除該 adapter 註冊，不刪共用 OneBridge、設定或模型；共用服務移除由使用者另行選擇。
- 不強制安裝 Ollama/LM Studio 或重複下載模型，僅偵測並給出設定/離線提示。可選擇不啟動/不安裝共用 AI 功能，專案仍正常運作。

## 8. 實作順序（逐階段 Gate）

| Gate | 工作 | 最小驗收 |
|---|---|---|
| G0 | 基線審核與契約鎖定 | 現有 tests、auth/approval、registry、安裝環境；baseline FAIL 與新增 FAIL 分開 |
| G1 | 共用 Provider Gateway | 三 profile mock contract；真實三端點分別記錄 PASS/FAIL/NOT_RUN；timeout/SSRF/secret 無洩漏 |
| G2 | Project registry + read/preview | 一個領域 pilot；context、capabilities、revision、dry-run；無狀態寫入 |
| G3 | 共用控制台 + approved apply | 真實人工批准、stale/replay/拒絕測試、同專案 undo/redo、重啟、receipt reconciliation；無模型仍可手動 |
| G4 | Shared installer + bootstrap | Windows/macOS 清潔安裝、既有安裝、重複/並發、port collision、升級/卸載、離線、無 Docker |
| G5 | 第二個異質專案接線 | 不修改 Gateway 或複製 UI；只需 domain adapter/manifest；跨專案隔離 |
| G6 | 可選素材搜尋、vision QC、外部 MCP、有限循環 | 依實際需求獨立驗收，不作第一版前置 |

首個領域 pilot 必須先完成其自己的 canonical history、preview、安全 apply；可平行規劃但不得繞過 G2/G3 的前置條件。只做一個 pilot，確定接線成本，再驗證第二個不同類型專案。不能宣稱所有專案已支援。第一版不強制再造通用 Agent runtime；直接 structured plan 呼叫即可。每階段一次小型 diff，保留原功能 regression，未驗收一律 NOT_RUN/BLOCKED。Windows/macOS 真實 UAT 與實際模型測試必須另列；不自動支出 API 費用。

## 9. 參考

- OneBridge 本倉 docs/ARCHITECTURE.md、docs/REAL_ADAPTERS.md、docs/CHANNELS_AND_SDK.md、docs/DEPLOYMENT_AND_WORKERS.md。
- Ollama: https://docs.ollama.com/api/openai-compatibility
- LM Studio: https://lmstudio.ai/docs/developer/openai-compat
- 本文件是設計目標，非既有功能聲明。禁止將未實作的 routes、installer 或 UI 當成已可使用。
