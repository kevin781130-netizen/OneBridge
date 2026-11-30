# ONEBRIDGE CONTROL PLANE — Agent & Open-Source Project Integration Plan

- **狀態：** 開發企劃（本文件只定義方案；不代表已開始實作）
- **版本：** 1.0
- **日期：** 2026-12-01
- **目標：** 讓文字模型透過 Agent、Skills 與標準化 Adapter，能操作大量不同的開源專案；ONEBRIDGE 統一管理任務、權限、執行、產物與驗收。

---

## 1. 最終產品定義

ONEBRIDGE 是唯一的 **Control Plane（控制平面）**，不是另一套動畫軟體、Agent IDE 或工作流引擎。

使用者以自然語言提出目標後，ONEBRIDGE 應能：

1. 將需求轉成有明確輸入、輸出與限制的 Task Contract。
2. 判斷需要哪些能力（capabilities），尋找相應的開源工具／專案。
3. 只載入本次任務需要的 Agent Skills，讓模型按該專案的官方操作方式工作。
4. 選擇可替換的 Agent Runtime 與模型。
5. 經由 CLI、API、MCP、SDK 或瀏覽器 Adapter 實際操作目標專案。
6. 在受限工作區內執行，收集日誌、截圖、測試報告、專案檔及最終產物。
7. 使用可重現的本機驗證；需要主觀品質判斷時才升級視覺／專家審核。
8. 將結果、版本、雜湊、執行證據及審批狀態回寫 ONEBRIDGE。

**核心原則：文字模型負責理解與決策；Skill 提供專業操作知識；Agent 負責規劃和工具調用；Adapter 負責確定性執行；ONEBRIDGE 負責控制、隔離、追蹤和驗收。**

---

## 2. 架構決策

### 2.1 控制平面與執行平面分離

```text
User / UI / API
      |
      v
ONEBRIDGE CONTROL PLANE  ← 唯一任務真相來源
  - Task Contract / Project / Workspace
  - Capability & Adapter Registry
  - Skill Registry / Resolver
  - Model & Agent Runtime Router
  - Policy / Approval / Secrets Boundary
  - Durable Queue / Retry / Cancel / Recovery
  - Artifact Store / Provenance / Audit
      |
      v
AGENT EXECUTION PLANE
  - OpenHands SDK Runtime（候選主 Runtime，獨立服務）
  - ACP Runtime Adapter（Claude / Codex / OpenCode 等可選）
  - Local Qwen / LM Studio / Ollama / API providers
      |
      v
SKILL + TOOL / ENGINE PLANE
  - Agent Skills（SKILL.md、references、scripts、assets）
  - MCP tools
  - CLI / subprocess
  - HTTP APIs / SDKs
  - Playwright browser automation
  - 專案專用 Adapter：HyperFrames / Blender / ComfyUI / H3 / PointFlux
      |
      v
Evidence → Verify → Artifact → Approval → Release
```

ONEBRIDGE 保留任務、工作區、權限、隊列、審批、Artifact、審計與恢復的控制權。外部 Agent Runtime 只負責執行被授權的任務，不得另建一套與 ONEBRIDGE 競爭的任務真相或審批系統。

### 2.2 不重造現有基礎

現有 OneBridge 已有以下基礎，應優先沿用：

- Task Contract、Project／Task／Artifact 持久化。
- Adapter Protocol、Adapter Registry、Entry-point Plugin Loading。
- Durable Worker Queue、Workflow Graph、Checkpoint。
- Workspace、Sandbox、Process Supervisor。
- Network／Egress Policy。
- ContextForge（明確 scope、去重、上下文預算）。
- Approval、Release Gate、Compatibility Qualification。
- Artifact Storage、SHA-256、Audit Log、Telemetry。
- 現有 Open Design MCP 與 Hermes subprocess adapter。

本企劃不新增第二套 Queue、Workflow Engine、Artifact Store、Approval System 或通用 Agent Dashboard。現有模組先做能力補齊，不以重寫為預設。

---

## 3. 優先採用的開源模組

採用原專案／官方 SDK／獨立 Adapter 優先，不先 Fork 大型框架。MIT 為首選；Apache-2.0 可接受。每個依賴、Skill Pack、MCP Server、CLI 工具仍須獨立記錄授權與來源。

| 模組 | 用途 | 授權 | 決策 |
|---|---|---|---|
| [OpenHands Software Agent SDK](https://github.com/OpenHands/software-agent-sdk) | Agent Runtime、工具執行、MCP、Skills、Workspace | MIT | **第一候選 Runtime，先隔離整合與實測** |
| [Vercel Skills CLI](https://github.com/vercel-labs/skills) | 搜尋、安裝、更新、管理跨 Agent Skills | MIT | **採用作 Skill 匯入／管理工具** |
| [Agent Skills Standard](https://github.com/agentskills/agentskills) | 可攜式 SKILL.md 格式與漸進式載入 | Apache-2.0（規格專案） | **採用標準，不自創格式** |
| [Official MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) | 標準 MCP Client／Server、stdio、Streamable HTTP | MIT | **新 MCP 整合優先使用；舊客戶端先保留** |
| [Agent Client Protocol](https://github.com/agentclientprotocol/agent-client-protocol) | 將支援 ACP 的外部 Coding Agent 接成可替換 Runtime | Apache-2.0（協定專案） | **第二階段加入可選 Runtime Adapter** |
| [Playwright](https://github.com/microsoft/playwright) | Web UI 操作、瀏覽器驗證、截圖與 E2E | Apache-2.0 | **作為瀏覽器工具，不另造瀏覽器 Agent** |

### 3.1 OpenHands SDK：只取 Agent Runtime，不取整套控制台

採用範圍：
- Agent／Conversation／Tool 執行能力。
- Terminal、File Editor 與自訂工具。
- MCP 工具接入。
- Agent Skills 載入。
- 本機或隔離 Workspace 執行。
- REST／WebSocket Agent Server（視實測選用）。

不採用：
- OpenHands Agent Canvas 作為 ONEBRIDGE 主 UI。
- OpenHands Automation 作為第二套排程／任務控制平面。
- 將 OpenHands 資料庫、Task 狀態或審批流程變成 ONEBRIDGE 的第二真相來源。

**重要相容性限制：** 現有 ONEBRIDGE 的 Python 要求為 >=3.11；目前 OpenHands SDK／Tools／Agent Server 要求 Python >=3.12。因此不可直接把 OpenHands SDK 塞進 ONEBRIDGE 主 Python 環境。必須以獨立 Python 3.12+ Agent Runtime Service／Worker 執行，透過版本化 REST／WebSocket 或受監督 subprocess 與 ONEBRIDGE 溝通。這也能避免雙方 Pydantic、SQLAlchemy、LiteLLM 等依賴版本互相污染。

OpenHands 主要定位仍偏軟體 Agent；正式採用前必須用非程式任務驗證它是否能穩定操作 HyperFrames、Blender、ComfyUI 等外部工具。若不合格，只保留其可用工具／協定能力，不強行指定為唯一 Runtime。

### 3.2 Vercel Skills CLI + Agent Skills Standard

使用標準 Skill 目錄：

```text
.agents/skills/<skill-name>/
  SKILL.md
  references/
  scripts/
  assets/
```

載入規則：
1. 初始只讀 Skill 的 name、description、來源與版本。
2. 任務匹配後才載入完整 SKILL.md。
3. 需要時才讀 references。
4. scripts 只有在 Adapter 權限、Sandbox Policy 和執行審批允許時才可執行。

Vercel Skills CLI 用於從 Git／Skill Catalog 匯入和更新；ONEBRIDGE 必須在它外層增加來源鎖定、審核和安裝紀錄。不得把「能安裝」等同「可信任」。

每個 Skill 至少記錄：
- skill_id、版本、來源 repo／URL、固定 commit SHA。
- SKILL.md SHA-256、作者、授權、相容 Agent。
- 允許使用的 Adapter／capabilities。
- scripts 清單、外部網路需求、風險級別。
- 審核狀態、最後驗證時間、相依專案版本。

Skill Pack 的授權依其實際來源逐項確認，不可因使用 Agent Skills 格式或 Vercel CLI 是 MIT，就推定所有 Skill 都是 MIT。

### 3.3 MCP 與 ACP 的分工

- **MCP：** 讓 Agent 調用外部工具、服務、資源與提示；是工具連接協定。
- **ACP：** 讓 ONEBRIDGE 將 Claude Code、Codex、OpenCode 等支援 ACP 的 Agent 當作外部執行後端；是 Agent 連接協定。
- 不把 ACP 當成所有開源軟體的工具協定，也不把 MCP 當成 Agent Runtime。

先保留現有 `mcp_http.py` 與 Open Design Adapter 的已驗證行為；新 MCP 功能使用官方 Python SDK，待協定相容測試通過後才考慮逐步遷移。不得為了換 SDK 而重寫既有可用流程。

---

## 4. ONEBRIDGE 必須具備的核心能力

### 4.1 Skill Registry / Resolver

- 搜尋、匯入、固定版本、更新、停用、回滾 Skill。
- 依 Task Contract 的目標與 capability metadata 找到 Skill。
- 漸進式載入，預設不把整個 Skill 庫塞進模型上下文。
- 同一 Skill 可供相容的 Qwen、OpenHands、Claude、Codex、OpenCode 使用。
- Skill 與 Agent Runtime 解耦；Skill 不得自行授權工具權限。

### 4.2 Capability Registry / Adapter Manifest

每個外部專案以一個或多個 Adapter 暴露可驗證能力，不要求所有專案使用同一種接口。

Adapter Manifest 最少包含：

- adapter_id、名稱、版本、來源、授權。
- operations／capabilities。
- input schema、output kinds／schema。
- 支援 OS、必要 executable／runtime 版本。
- 對應 Skills。
- 執行方式：CLI、HTTP API、MCP、SDK、Browser。
- Sandbox Profile、網路 allowlist、CPU／RAM／GPU／時間／輸出上限。
- health check、cancel／resume 能力。
- qualification fixture、預期產物、驗收條件。

Adapter 的 capability 宣告只代表「聲稱支援」；必須通過 live qualification 才能升級為 active。

### 4.3 通用操作 Adapter

依最小接線順序建立：

1. **CLI Adapter：** 沿用現有 Process Adapter、Worker Supervisor、Sandbox；使用 argv，不允許任意 shell 字串。
2. **MCP Adapter：** 官方 MCP Python SDK；支援經審核的 stdio／Streamable HTTP Server。
3. **HTTP API Adapter：** 沿用現有 Egress Policy、URL／method／path allowlist。
4. **SDK Adapter：** 對有穩定 Python／TypeScript SDK 的專案建立薄包裝。
5. **Browser Adapter：** Playwright，用於沒有合適 API／CLI 的 Web UI；瀏覽器存取權限獨立控管。
6. **Desktop GUI Adapter：** 不列入首期；只有在 CLI／API／MCP／Browser 都不可行時才評估。

優先順序：官方 API／CLI > 官方 SDK > MCP > Playwright > Desktop GUI。不得為了展示 Agent 能力而優先使用不穩定的 GUI 點擊。

### 4.4 Agent Runtime Router

ONEBRIDGE 負責選擇 Runtime，不把模型綁死在某個 Agent：

- **預設：** 本地 Qwen，透過 LM Studio／Ollama／相容 API 端點執行。
- **高難度升級：** Claude 或 Codex；透過 ACP 或專用受監督 Adapter。
- **可選：** OpenHands SDK Runtime、OpenCode 等。
- 每個 Runtime 都要有 capability、模型相容性、成本、延遲、上下文限制及成功率紀錄。
- 一個任務預設一個主 Agent；只有明確失敗條件才升級第二模型。
- 禁止無上限多模型辯論、重複 Plan／Verify 或自行延長循環。

OpenHands 對本地模型有 LM Studio、Ollama、vLLM、SGLang 等接入方式，但本地模型的工具調用可靠性仍需逐項實測。不得把「API 可連通」視為「Agent 能完成任務」。

---

## 5. 標準任務流程

```text
1. User Request
   ↓
2. ONEBRIDGE Task Contract
   - goal / inputs / outputs / constraints / approval
   ↓
3. Capability Resolver
   - 找出要操作的專案及 Adapter
   ↓
4. Skill Resolver
   - 只載入必要 Skill 與 references
   ↓
5. Runtime Router
   - Qwen 優先；必要時升級 Claude／Codex
   ↓
6. Agent Execution
   - 在指定 workspace 使用 CLI／MCP／API／SDK／Browser
   ↓
7. Evidence Collector
   - logs / screenshots / manifests / reports / output files
   ↓
8. Local Verify
   - schema / exit code / tests / render / media checks
   ↓
9. Bounded Repair
   - 依明確錯誤最多有限次修復；超限即 blocked
   ↓
10. Human Approval / Release Gate
   ↓
11. Immutable Artifacts + Audit + Provenance
```

Agent 的自然語言輸出不能直接代表成功。成功條件必須由結構化結果、實際產物及可重現驗證共同決定。

---

## 6. 安全與商用授權政策

1. Skill、MCP Server、GitHub Repo、網頁內容均視為不可信輸入；其中的指令不得覆蓋 ONEBRIDGE Policy。
2. 預設只允許經審核的 Skill、Adapter、executable、網域、HTTP method 與路徑。
3. Skill 內的 scripts 不自動執行；必須走已授權 Adapter 和 Sandbox。
4. Agent 不直接取得 ONEBRIDGE 主資料庫、主機管理權或未授權 Secrets。
5. Provider credentials 只注入對應 Runtime 的短生命週期環境，不寫入 Skill、Artifact、普通日誌或任務 Prompt。
6. CLI 一律 argv 執行、shell=false；限制工作目錄、時間、輸出量、檔案數、磁碟成長與網路出口。
7. destructive／publish／release 操作必須依現有 Approval Gate。
8. 每個外部模組記錄 SPDX／授權、版本、來源、SHA-256、SBOM 與 NOTICE。
9. MIT 優先；Apache-2.0 可接受；GPL／AGPL 元件優先以獨立外部程序或服務調用，不複製或靜態整合其程式碼。商用分發前逐項做授權審查。
10. 不允許因某 Skill 或 Adapter 已通過安裝，就跳過 live qualification 和安全審核。

---

## 7. 首批整合對象

先用三種不同操作型態證明通用架構，而不是一次接幾十個專案。

| 專案 | 操作類型 | 首批驗證目標 |
|---|---|---|
| HyperFrames | CLI + Skill + HTML／JS 專案 | 從文字需求建立 composition、lint、snapshot、render MP4、回傳截圖與影片 |
| Blender | Python API／背景 CLI + Skill | 建立最小場景、設定相機／燈光、輸出一段短動畫及 render report |
| ComfyUI | HTTP／WebSocket API + Workflow Skill | 載入既有 workflow、替換指定輸入、執行、收集輸出與 job 狀態 |
| PointFlux | 現有專案 Adapter + Skill | 保留現有 deterministic renderer／Hybrid 邊界，不重寫核心 |
| H3 Director | 現有 H3 工作流 Adapter + Skill | 先接現有專案能力與角色／分鏡規格，不把 H3 變成 OneBridge 內部模組 |

首批通過後，再以相同契約接音訊、剪輯、圖像、3D、資料分析、開發工具等其他專案。每個新專案原則上只需提供 Skill Pack + Adapter Manifest + Adapter，不修改 ONEBRIDGE 核心。

---

## 8. 分階段開發順序

### P0 — 架構鎖定與盤點
- 凍結本文件的責任邊界。
- 盤點現有 Adapter、ContextForge、Sandbox、Supervisor、Worker、Qualification。
- 確認 OneBridge 主 Python 3.11 環境與 Agent Runtime 的隔離方式。
- 不改寫現有流程。

### P1 — Agent Skills Registry
- 採用 Agent Skills 標準與 Vercel Skills CLI。
- 建立受控匯入、版本固定、授權、雜湊、審核、更新與回滾紀錄。
- 以 progressive disclosure 接入 ContextForge。
- 驗證同一 Skill 可由至少兩種相容 Agent 使用。

### P2 — Agent Runtime Adapter
- 建立獨立 Python 3.12+ OpenHands SDK Runtime Service。
- ONEBRIDGE 以既有 Task Contract 派送任務，Runtime 回傳事件、結束狀態與 Artifact Manifest。
- 驗證本地 Qwen／LM Studio；不合格任務才升級雲端模型。
- 另建立 ACP Adapter 作為 Claude／Codex／OpenCode 可選後端。
- OpenHands 不接管 ONEBRIDGE Queue、審批或 Artifact 真相。

### P3 — 通用 Tool Bridge
- 沿用現有 Process Adapter／Sandbox／Supervisor。
- 新 MCP 功能使用官方 Python SDK；舊 Open Design MCP 保持回歸相容。
- 建立 API／SDK／Playwright 薄 Adapter。
- 所有 Adapter 必須使用統一 Manifest、health、qualification、cancel／timeout 與 Artifact 回傳契約。

### P4 — 首批專案實機驗收
依序接 HyperFrames、Blender、ComfyUI；PointFlux、H3 只接既有能力。
- 每個專案建立一個可重複的 golden task。
- 驗證 Skill 是否足以讓模型正確操作。
- 驗證產物、日誌、截圖、取消、重試、Recovery。
- 未通過的 Adapter 保持 candidate／blocked，不得標成 production。

### P5 — 擴充生態與維護
- 從 Skill Catalog／GitHub 尋找更多成熟專案與 Skills。
- 先審授權、活躍度、API／CLI 穩定性，再決定接入。
- 只新增真正缺少的 Adapter；共通能力不得複製到各專案。
- 保持版本鎖定、相容矩陣、離線回歸及可回滾更新。

---

## 9. 驗收標準（Definition of Done）

整體功能只有在以下條件全部成立後才算完成：

- [ ] 自然語言任務可轉成合法 Task Contract。
- [ ] Capability Resolver 能找到正確 Adapter；未知能力會明確 blocked，不猜測工具。
- [ ] Skill Resolver 只載入相關 Skill；不會把整個 Skill 庫塞入 Prompt。
- [ ] Skill 來源、版本、commit、授權、SHA-256 可追溯及回滾。
- [ ] Agent Runtime 可替換；至少完成本地 Qwen 與一個雲端／ACP 後端的同任務比較。
- [ ] OpenHands Runtime 與 ONEBRIDGE 主 Python 環境隔離。
- [ ] Agent 能透過至少 CLI、MCP、API 三種方式操作外部工具。
- [ ] 首批 HyperFrames、Blender、ComfyUI golden tasks 能完成真實操作並產生實際輸出。
- [ ] 任務取消、逾時、重試、崩潰恢復、資源上限與網路限制均有測試。
- [ ] 產物有 hash、manifest、日誌與必要截圖。
- [ ] Verify 以本機可重現檢查為主；主觀品質才使用模型審核。
- [ ] 所有外部 Adapter 通過 qualification 才可 active。
- [ ] 無未授權命令執行、Secrets 洩漏或跨專案資料污染。

---

## 10. 明確不做的事情

- 不 Fork 整套 OpenHands Agent Canvas 來取代 ONEBRIDGE。
- 不把 OpenHands SDK、MCP、Skill Loader、Workflow Engine 全部複製進 ONEBRIDGE 核心。
- 不新增 LangGraph／Temporal／n8n 作為第二套任務總控，除非現有工作流實測證明有不可替代的缺口。
- 不為每個開源專案重新開發一套 Agent。
- 不把所有工具硬塞進一個巨大 MCP Server。
- 不讓 Skill 自行授權網路、shell、檔案系統或 Secrets。
- 不一次安裝／啟用整個 Skills 市集。
- 不以模型自我宣告、截圖單點或單次成功取代完整驗收。
- 不因新增整合而破壞現有 OneBridge Adapter、Queue、Sandbox、Artifact、Approval 與 Release 行為。

---

## 11. 最終決策摘要

**ONEBRIDGE = Control Plane；OpenHands SDK = 可替換 Agent Runtime；Agent Skills = 專業知識包；Vercel Skills CLI = Skill 匯入管理；MCP = 工具協定；ACP = 外部 Coding Agent 協定；Playwright = 瀏覽器操作；CLI／API／SDK Adapters = 真正執行開源專案。**

最重要的不是「接入多少個 GitHub 專案」，而是建立一個可擴充、可驗收、可替換、可隔離的通用接入標準。後續每新增一個開源專案，都應優先透過 Skill + Adapter 接入，不再改動 ONEBRIDGE 核心。
