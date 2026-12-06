# ONEBRIDGE — 統一 AI 影音製作與商業營運自動化總企劃

- 版本：1.0
- 日期：2026-12-06
- 狀態：PLANNED；本文件是整合後的開發規劃，不代表功能已實作或通過實機驗收。
- 上位規格：[CONTROL_PLANE_AGENT_ECOSYSTEM_PLAN.md](CONTROL_PLANE_AGENT_ECOSYSTEM_PLAN.md) v2.0。
- 動效細節：[MOTION_DESIGN_AND_CROSS_PROJECT_INTEGRATION_PLAN.md](MOTION_DESIGN_AND_CROSS_PROJECT_INTEGRATION_PLAN.md)。
- 原則：**能 Fork／重用就不重寫；能用原生 CLI／API／MCP 就不另造接線；先驗收，實際阻塞才開發。**

---

## 0. 本企劃整合範圍

把原本分開的兩條路線合併為一份可執行總企劃：

### A. AI 影音製作與一鍵工具部署

- 本地 Qwen 作為導演／規劃／工具調度 Agent，不把文字模型誤當成影片生成模型。
- HyperFrames：HTML/CSS/JavaScript 動效、字幕、版面、轉場與確定性 MP4 渲染。
- FFmpeg / ffprobe：影音剪輯、轉碼、合成、混音、抽幀及媒體檢查。
- Whisper：語音辨識、逐字稿、時間戳及字幕草稿。
- yt-dlp：只對使用者有權取得、下載及再利用的來源取得影音素材。
- ComfyUI + 可核准的影片模型工作流（例如 Wan 系列）：生成新影像／影片；模型權重獨立選擇與下載。
- CUTPILOT、H3 Director、Blender、Three.js、Godot 等既有專業工具維持原生邊界，按任務調用。
- 提供薄型 Bootstrap Installer／Manifest，讓使用者安裝一個入口後，由安裝器檢查、下載、配置及更新所選工具；不把所有模型與工具打包成巨大安裝檔。

### B. Po Once 對標的社群與商業營運自動化

- 多平台帳號連接、OAuth／憑證生命週期及租戶隔離。
- 素材庫引用、內容草稿、多平台格式與排程發布。
- 發布前預覽、人工批准、取消、狀態追蹤、失敗對帳及稽核。
- 社群成效、受眾、關鍵字監測、留言讀取／回覆（依平台 API 權限）；需要跨渠道客服收件匣時，評估 Chatwoot。
- GA4、商品、訂單、退款、毛利及 ROAS 回饋。
- 雲端 24/7 控制平面與背景工作；本機 GPU Worker 可離線／受控接入。
- Agent 透過既有 OpenMausBot、Skills、MCP 與 CLI 操作，不另造 Agent Runtime。

本企劃是能力目標與候選模組清單。Po Once 是功能參考，不是可直接 Fork 的開源後端；任何候選專案也不代表已安裝、已採用或已通過授權審查。

## 1. 不可變更的架構邊界

| 系統 | 唯一責任 | 不應做的事 |
|---|---|---|
| OpenMausBot | 預設人機入口、既有 Agent Runtime、模型、Skills、Memory、MCP、工具調用 | 不再建第二套聊天前端、Agent Runtime 或 Model Router |
| Qwen（LM Studio 等現有端點） | 理解需求、寫腳本／提示詞／分鏡／字幕草稿、選工具、呼叫已驗證 CLI/API | 不直接假裝自己能生成影片；不自動升級模型或無限重試 |
| ONEBRIDGE | 正式生產任務的 Task、持久化狀態、Queue／Worker 執行、Artifact、Approval、Audit、發布結果 | 不搬入 HyperFrames、ComfyUI、FFmpeg 等引擎；不建立第二套 Scheduler、DB、Artifact Store 或 Approval |
| VERA | 必要時進行程式開發、修復與 Ask / Plan / Fix / Verify | 不是每個剪輯、生成或發布任務的必經層 |
| CUTPILOT | 既有自動剪輯、時間軸、影音輸出與相關品質檢查 | 不被 HyperFrames 取代；不在 OneBridge 重寫剪輯引擎 |
| H3 Director | 角色資產、場景、劇本、分鏡、導演工作流 | 不把整個導演台搬進 OneBridge |
| HyperFrames | 程式碼動效、字幕、圖文排版、轉場與確定性影片合成 | 不自建 Motion DSL、不 Fork 整套引擎 |
| ComfyUI | 圖像／影片模型推論與節點工作流 | 不把模型權重當作 OneBridge 程式依賴；不由安裝器偷偷下載巨型模型 |
| FFmpeg / Whisper / yt-dlp | 各自原生媒體處理工具 | 不包成新的影音執行框架 |
| 雲端執行層 | 常駐 API、DB、物件儲存、既有 Worker、OAuth callback、Webhook、監控與備份 | 不把本機 GPU 或 OneBridge 管理 API 無保護地暴露公網 |

~~~
使用者
  |
  v
OpenMausBot（既有 Agent / Skills / MCP）
  |
  +---- 一般試作：直接呼叫既有 CLI / API / MCP
  |       |
  |       +-- Qwen → HyperFrames / FFmpeg / Whisper / yt-dlp
  |       +-- Qwen → ComfyUI（影片模型工作流）
  |       +-- Qwen → H3 / CUTPILOT / Blender / Three.js
  |
  +---- 正式生產任務才交 ONEBRIDGE
          Task / Queue / Worker / Artifact / Approval / Audit
                    |
                    +-- 影音產物與媒體 Manifest
                    +-- 社群內容／發布 Adapter
                    +-- 成效資料同步與稽核

本機 GPU Worker（高負載生成） <----受控交接----> 雲端控制平面（24/7）
~~~

**正式任務狀態權威只有 ONEBRIDGE。** 一般工具操作不強制建立 OneBridge 任務；正式任務不可在 MausBot、n8n 或外部平台建立第二份互相衝突的狀態紀錄。

## 2. Qwen 能做什麼、不能做什麼

Qwen 是文字／多模態 Agent 的決策與工具調度層。接上工具後，可以：

1. 把自然語言需求拆成腳本、鏡頭、素材、字幕、音效及輸出規格。
2. 選擇已驗證的 HyperFrames 範本或 ComfyUI workflow。
3. 呼叫 FFmpeg 做剪輯、混音、轉碼、抽幀與技術檢查。
4. 呼叫 Whisper 取得逐字稿、時間戳與字幕草稿。
5. 透過 CUTPILOT、H3 Director 等既有工具完成專業製作。
6. 將已驗證影片交給社群發布流程，產生不同平台的文案與格式。

Qwen 本身不等於 T2V／I2V 影片生成模型。全新場景或影像序列必須由 ComfyUI 所承載的影片生成模型或其他明確指定的生成服務完成。影片模型、LoRA、VAE、文字編碼器及其他權重必須分開核對授權、硬體需求、下載大小與使用條款。

## 3. 影音工具鏈與一鍵安裝管理

### 3.1 工具分工

| 工具 | 主要用途 | 部署策略 | 狀態 |
|---|---|---|---|
| [HyperFrames](https://github.com/heygen-com/hyperframes) | HTML/CSS/JS 動效、圖文、字幕、轉場、MP4 渲染 | 獨立 CLI／Studio；使用官方 Skills 與版本鎖定 | 首選候選，需實機驗收 |
| [FFmpeg](https://github.com/FFmpeg/FFmpeg) | 剪輯、轉碼、混音、合成、抽幀、probe | 安裝經核准的 build；記錄編譯選項與完整 License | 必備候選 |
| [Whisper](https://github.com/openai/whisper) | 語音辨識、逐字稿、時間戳、字幕草稿 | Python 環境隔離；模型權重按需下載 | 必備候選 |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | 取得使用者有權下載與再利用的素材 | 安裝經核准發行檔；附帶依賴與 binary License 一併核對 | 選配候選 |
| [ComfyUI](https://github.com/Comfy-Org/ComfyUI) | 本機圖像／影片生成、workflow API | 獨立環境與服務；模型權重、custom nodes 分開管理 | AI 生成 profile |
| [Wan 2.1 / 2.2 工作流](https://github.com/Comfy-Org/ComfyUI) | T2V／I2V 等影片生成能力候選 | 透過 ComfyUI 官方／已審核 workflow；每個模型權重獨立核准 | 模型候選，非固定唯一方案 |
| CUTPILOT | 專業自動剪輯及輸出 | 沿用既有專案與原生接口 | 已有專案，接線待驗 |
| H3 Director / Blender / Three.js | 角色、場景、3D、導演與動畫 | 沿用各專案原生工作台／CLI／API | 按任務選用 |

HyperFrames 官方 CLI 文件目前列出 Node.js >= 22 與 FFmpeg 為需求；因此安裝器必須先檢查 Node／FFmpeg，不應盲目重裝。ComfyUI 可透過 API 進入製作管線，並支援本地工作流；其核心與模型權重授權必須分開看待。

### 3.2 Bootstrap Installer：一個安裝入口、按需部署工具

**目標體驗：** 使用者只需啟動一個安裝入口；安裝器檢查電腦環境，再按所選 Profile 下載、配置和驗證所需工具。這是薄型安裝／依賴管理器，不是新的 Agent Runtime 或影片引擎。

建議安裝 Profile：

| Profile | 安裝／配置內容 | 不包含 |
|---|---|---|
| media-core | FFmpeg、ffprobe、HyperFrames CLI、必要 Node runtime 檢查、yt-dlp（使用者選用） | 大型 AI 模型權重 |
| transcription | Whisper 隔離 Python 環境、必要套件 | 未經選擇的 Whisper 大模型 |
| ai-video | ComfyUI 獨立環境、已審核 workflow、必要 custom nodes | 預設不下載模型權重 |
| social-ops | OneBridge／平台 API 設定檢查、OAuth／Secret provider 設定引導 | 不安裝或複製 Po Once SaaS 後端 |
| full-creator | 上述 profile 的組合，逐項確認下載與磁碟空間 | 不代表所有模型、插件、字體、素材都自動下載 |

建議部署流程：

1. **Preflight**：偵測 OS、CPU 架構、GPU／VRAM、RAM、磁碟、Python、Node、既有工具版本、路徑與權限。
2. **Plan**：依 Profile 產生安裝計畫、下載來源、版本、檔案大小（若上游提供）、License 與磁碟需求。
3. **Consent**：使用者確認工具清單、外部下載、模型權重、授權及儲存位置後才開始。
4. **Download**：只從官方 release／核准來源下載；校驗 SHA-256／簽章（若上游提供），失敗即停止。
5. **Install**：使用隔離環境、版本鎖定及獨立目錄；不覆寫使用者既有安裝。
6. **Verify**：檢查版本、CLI 啟動、ffprobe、模型載入／workflow、輸出一個短測試檔。
7. **Manifest**：保存工具版本、來源 URL、commit／release、License、校驗值、安裝位置與驗收狀態。
8. **Repair / Update / Rollback**：差異更新、可回復上一個已驗證版本；未經批准不自動升級。

### 3.3 安裝器安全規則

- 不把工具原始碼與模型權重硬塞成單一巨大安裝包；安裝器按需下載。
- 模型權重與 LoRA 必須另行選擇；下載前顯示容量、來源、模型 License 與商業使用限制。
- 不靜默更新、不在背景下載大型檔案、不自動安裝未知 custom nodes。
- 只執行固定來源、固定版本、固定雜湊的安裝程序；不執行未審核遠端安裝腳本。
- 任何工具失敗時保留日誌與狀態，不破壞原環境。
- Windows 與 macOS 使用各自安裝 manifest；不可假設同一 binary 可跨平台。
- 先完成 Windows／RTX GPU 路線驗收；macOS Intel 只承諾實際驗證通過的管理、字幕或輕量處理 profile，不預設能承擔大型影片模型推論。
- 安裝器本身不排程 Agent 任務、不持有社群 OAuth token、不新增資料庫。

### 3.4 建議安裝 Manifest（規格示意，非現有 CLI）

~~~yaml
schema_version: 1
profiles:
  media-core:
    tools:
      - id: node
        source: official
        version: pinned
        required_for: [hyperframes]
      - id: ffmpeg
        source: official-approved-build
        version: pinned
        verify: [ffmpeg, ffprobe]
      - id: hyperframes
        source: npm
        package: hyperframes
        version: pinned
        verify: [hyperframes --version]
      - id: yt-dlp
        source: official-release
        version: pinned
        optional: true
        verify: [yt-dlp --version]
  transcription:
    tools:
      - id: whisper
        source: python-isolated
        version: pinned
        model: user-selected
        verify: [whisper --help]
  ai-video:
    tools:
      - id: comfyui
        source: official-repository
        version: pinned
        model_weights: explicit-consent
~~~

此 YAML 只表達未來安裝規格；不代表 OneBridge 已有此 manifest schema 或 CLI。

## 4. Po Once 能力拆解與對標

Po Once 官方 Agent 文件顯示其提供 Hosted MCP（OAuth 瀏覽器授權）與 Agent API；API 以組織 token 為範圍。文件列出帳號清單、使用量、個人檔案／貼文分析、受眾統計、留言讀取／回覆、Threads／X 關鍵字搜尋、媒體上傳、內容管理、貼文立即發布／排程／取消及留言自動化等能力。

這是本企劃的功能參考，不等於每個社群平台都支援相同 API、指標或互動權限。Po Once 文件亦明確列出平台差異、授權 scope、rate limit、部分平台的分析限制及留言回覆條件；ONEBRIDGE 必須逐平台驗收，不得把缺失指標當作 0 或推測補值。

| Po Once 能力 | ONEBRIDGE 目標能力 | 驗收重點 |
|---|---|---|
| Agent / Hosted MCP / API | OpenMausBot 透過既有 MCP／Skills 操作 OneBridge | 權限範圍、租戶映射、任務重播、取消及狀態查詢 |
| 多帳號連接 | Social Account Registry + OAuth | 官方 OAuth、state／nonce、scope、refresh、revoke、租戶隔離 |
| 媒體上傳 | 沿用 OneBridge Artifact／S3-compatible Object Store | 大檔、presigned upload、SHA-256、metadata、容量與權限 |
| 內容庫／草稿 | 內容與媒體 Manifest | 版本、文案、平台變體、來源及素材權利 |
| 立即發布／排程 | 官方平台 Publishing Adapter | 時區、狀態、取消、重試、idempotency、逾時對帳 |
| 發布狀態 | OneBridge Task + 平台 receipt | 不能把已送出等同已發布；須回讀平台狀態 |
| Profile／Post analytics | 平台 Insights Adapter | 平台支援指標、抓取時間、來源、分頁及 rate limit |
| Audience demographics | 受眾資料讀取 | 最低樣本數、平台限制、隱私與資料保留 |
| Keyword search / monitors | 可選監測 Adapter | 官方 API 可用性、搜尋窗口、配額及平台條款 |
| Comment read / reply / automation | 留言工作流 | 讀取與寫入 scope 分離；回覆前展示內容並取得明確批准 |
| 客服收件匣／人工接手 | Chatwoot 作為可選客服前台，OneBridge 保持正式任務權威 | Webhook、聯絡人映射、人工接手、對話權限與資料保留 |
| Plan usage / quotas | 用量與成本面板 | API／平台配額、儲存、推論與雲端成本 |
| 團隊工作區 | 現有 OneBridge tenant／workspace identity | 現有身份能力是否足夠；不預先建大型 RBAC／SSO |

**不可直接 Fork Po Once：** 其 SaaS、Hosted MCP、API 及平台整合後端不是本企劃可重用的開源程式碼。可研究其公開 API／MCP 契約與使用者工作流；要自建能力，必須依各平台官方 API、OAuth 與審批政策實作最小 Adapter。

## 5. 商業營運端到端工作流

~~~
品牌／產品／活動目標
        |
        v
Qwen：市場資料整理、內容策略、文案與發文計畫
        |
        v
影音製作
  HyperFrames / ComfyUI / CUTPILOT / H3
  FFmpeg / Whisper
        |
        v
技術檢查 + 媒體 Manifest + SHA-256
        |
        v
ONEBRIDGE：正式任務、Artifact、Preview、Approval、Audit
        |
        v
人工批准確切平台／帳號／文案／素材／時間
        |
        v
官方 API Publishing Adapter → 排程／發布
        |
        v
平台 receipt、發布狀態與失敗對帳
        |
        v
Platform Insights + GA4 + 商品／訂單／退款／毛利
        |
        v
Qwen：成效分析、下輪內容與營運建議
        |
        v
人工批准下一輪發布、價格或任何支出操作
~~~

具體流程：

1. Agent 取得使用者提供的品牌資料、產品資訊、素材與合法來源。
2. Qwen 提出一週／一月內容計畫、平台變體與預定時間。
3. 影音工具鏈產生各平台需要的影片、圖片、字幕與封面。
4. 系統檢查尺寸、比例、codec、duration、字幕、音量、畫面及平台限制。
5. ONEBRIDGE 保存 Artifact、版本、hash、來源、權利與 Preview。
6. 人工確認後才對指定帳號排程／發布；一次批准綁定確切內容與目標，不可擴大範圍。
7. 發布後讀取平台 receipt 與狀態；逾時先對帳，不盲目重送。
8. 定期讀取平台分析、GA4 與商店訂單資料，明示歸因窗口與缺漏。
9. Agent 只提出下一輪內容／排程／投放建議；廣告花費、價格、訂單與付款操作必須另外批准。

## 6. 開源候選與授權／採用決策

候選分為「優先重用」、「按需選配」及「暫不採用」。所有版本與授權需在 S0 Gate 固定到 release／commit，並保存 LICENSE／NOTICE、第三方依賴、binary build 設定及模型權重條款。

| 候選 | 可重用能力 | 授權／注意事項 | 決策 |
|---|---|---|---|
| HyperFrames | Agent-friendly HTML video、CLI、Skills、範本 | Apache-2.0；CLI 文件要求 Node >=22 與 FFmpeg | 優先實機驗證 |
| FFmpeg | 全面影音處理、ffprobe | 主體 LGPL；啟用 GPL 元件或採用含 GPL 元件的 binary 可能改變散布義務 | 必備；build-by-build 審核 |
| OpenAI Whisper | 語音辨識與字幕 | 程式碼 MIT；模型及相依項另列清單 | 優先實機驗證 |
| yt-dlp | 影音素材下載 | 原始碼 Unlicense；PyInstaller 發行 binary 含 GPLv3+ 元件；依賴與 JS runtime 另核對 | 選配；限合法來源 |
| ComfyUI | 本地生成 workflow、API、模型管理 | ComfyUI GPL-3.0；模型、custom nodes、workflow 及權重各自授權 | 獨立安裝，不嵌入核心 |
| Wan 2.1／2.2 等 | T2V／I2V 影片生成 | 模型權重與程式碼授權分別核對；不可因 workflow 可下載就推定商用允許 | 模型 profile 按需 |
| Three.js | Web 3D／動畫 | MIT | 沿用現有專案 |
| Blender | 3D 建模、動畫、渲染 | GPL；採外部工具方式，評估散布模式 | 沿用既有環境 |
| [Infisical](https://github.com/Infisical/infisical) | Secret、憑證及輪替 | MIT 範圍不包含 ee 目錄；企業功能另有授權 | OAuth Secret Provider PoC |
| [Chatwoot](https://github.com/chatwoot/chatwoot) | 自架多渠道客服收件匣、人工接手、客服報表 | Community 範圍 MIT；enterprise/ 目錄另有授權；需核對所用渠道與版本 | 可選客服層，不接管 OneBridge Task／Approval |
| [Playwright](https://github.com/microsoft/playwright) | 測試環境瀏覽器 E2E | Apache-2.0；不當作官方發布 API 替代品 | 測試用途優先 |
| [Chrome DevTools MCP](https://github.com/ChromeDevTools/chrome-devtools-mcp) | Agent 瀏覽器檢查／除錯 | Apache-2.0；限制瀏覽器資料與操作權限 | 選配，官方 API 不足才評估 |
| [n8n](https://github.com/n8n-io/n8n) | 外部 Webhook／通知／流程 glue | Sustainable Use License / fair-code，不是 OSI 開源；客戶 SaaS 用途需法律審查 | 非必要，不接管任務狀態 |
| [NGINX](https://github.com/nginx/nginx) | HTTPS Reverse Proxy | BSD-2-Clause | 部署層選配 |
| [AutoClip — zhouxiaoka](https://github.com/zhouxiaoka/autoclip) | 發布排程／社群分發工作流參考 | 先核對上游實際依賴、Cookie、API 與 License | 只借可獨立重用部分 |
| [AutoClip — SREEGEETHES](https://github.com/SREEGEETHES/Autoclip) | 本地剪輯後交 Buffer／R2 的分工參考 | Buffer、R2 為外部依賴；不等於自建社群 SaaS | 只作架構參考 |
| [OpenWorker](https://github.com/openworker-io/openworker) | Agent Worker 權限／治理概念 | 尚未完成版本、License 與 OneBridge Worker 差異審計 | 暫不採用 |
| OpenSRE | Worker／服務可靠性候選 | 尚未鎖定唯一 Repo、版本與 License | 暫不採用 |
| n8n／其他通用自動化平台 | 可作外部流程 glue | 不得重複建立 OneBridge Task／Queue／Approval／Scheduler 權威 | 非必要 |
| Po Once | 公開產品流程、API／MCP 契約參考 | 商業 SaaS，非可直接 Fork 的開源後端 | 只作能力對標 |

### 6.1 授權特別注意

- FFmpeg 不能只寫「LGPL」就結案；實際 binary 的 configure flags、codec、外部 library 與散布方式必須記錄。
- yt-dlp 原始碼與不同發行 binary 的授權可能不同；必須核對實際安裝來源與 THIRD_PARTY_LICENSES。
- ComfyUI GPL-3.0、HyperFrames Apache-2.0、Whisper MIT 是不同授權；不能把所有依賴包成一個無差別授權的 OneBridge bundle。
- AI 模型權重、LoRA、VAE、文字編碼器、custom nodes 與工作流模板可能各有獨立授權；程式碼 License 不代表模型可商用。
- n8n 是 fair-code／Sustainable Use License，不應標記成一般 OSI 開源軟體。
- 未核實授權的專案一律標示 UNKNOWN / NOT_ADOPTED，不可進入正式散布包。

## 7. ONEBRIDGE 現有能力可重用範圍與缺口

依目前文件記錄，OneBridge 已有 Task Contract、durable queue／worker、Artifact／Local-S3 object store、Adapter SDK、ContextForge、tenant/API-key identity、approval／release gate、audit、telemetry 與部署 Compose 基礎。這些是可重用基礎，不代表社群平台或影片流程已完成 live qualification。

| 領域 | 現有基礎 | 本企劃待驗證缺口 |
|---|---|---|
| Agent 入口 | OpenClaw／MausBot 既有整合邊界、Skills／MCP | OpenMausBot → OneBridge 的完整真實任務 UAT |
| Task／Worker | durable queue、worker、重播與 stale-claim recovery | 未來時間排程、時區、取消及定時恢復是否已足夠 |
| Artifact | SHA-256、local/S3-compatible store | 大型 MP4、媒體 metadata、跨專案 URI、權限及保留策略 |
| Preview | Review Portal 支援 PNG/JPEG/WebP/GIF/PDF | 目前文件未宣稱影片播放預覽；必須實測後才決定最小補強 |
| Adapter | Python entry-point SDK、explicit plugin loading | 一個平台的真實 OAuth／發布 Adapter |
| Identity | Workspace/API key、tenant scope、release-admin allowlist | 社群 OAuth 帳號連接、token refresh/revoke、完整 RBAC/SSO |
| Approval | 單次、過期、fail-closed 與 two-person release | 是否能把平台、帳號、caption、media hash、時間、revision 綁成一次授權 |
| Scheduler | durable queue／worker | 文件未證明已具備任意未來時間排程；先做 fit check，不宣稱已有 |
| Analytics | telemetry／artifact 可保存資料 | 平台 Insights、GA4、訂單／退款／毛利映射與歸因 |
| Cloud | Compose、PostgreSQL、MinIO、API／Worker | 24/7 真實雲端 UAT、TLS、備份恢復、Webhook、監控與 GPU worker 安全交接 |

### 7.1 不可重複建造

- 不建第二套 Agent Runtime、Model Router、Skills Registry、MCP Gateway。
- 不建第二套 Task DB、Queue、Worker、Scheduler、Approval、Artifact Store。
- 不因影片任務而另建通用媒體資料庫；先測現有 Artifact 與 S3-compatible store。
- 不因 Po Once 有帳號中心就複製其 SaaS；先用官方 API 與最小 Adapter。
- 不因某個工具有 UI 就重做 OneBridge 前端；保留原生工作台。
- 若現有能力不足，必須提交實際失敗證據、最小變更及驗收條件，批准後才開發。

## 8. 雲端 24/7 與本機 GPU 分工

### 雲端常駐層

- OneBridge API、PostgreSQL、既有 durable queue／worker。
- S3-compatible object storage、備份與生命週期政策。
- OAuth callback、平台 Webhook、排程觸發、發布狀態對帳。
- TLS、網路 allowlist、Secret Provider、日誌、指標、告警與恢復演練。
- 社群發布任務必須在雲端常駐執行環境完成，不能依賴使用者桌面電腦開機。

### 本機製作層

- GPU 生成、ComfyUI、影片模型、批次渲染及高負載影音處理。
- 由受控 Worker 主動連接雲端或透過受限任務交接取得工作；不把本機 GPU API 直接暴露公網。
- 本機離線時，雲端仍可執行不依賴 GPU 的排程、狀態追蹤與分析同步；需要新生成素材的任務則標記 queued／blocked，不能假裝完成。

### 成本評估項目

在真實負載前不估造固定月費。S0/S1 量測後再估：

- API／DB／Worker 常駐計算費。
- 物件儲存容量、請求、出站流量與備份。
- OAuth／Webhook 外部服務與第三方平台配額。
- 本機電力、GPU 使用時間及雲端 GPU 替代成本。
- 模型權重下載、磁碟容量與更新頻率。
- Whisper／生成／渲染的實際每分鐘成本與吞吐。

## 9. 開發優先順序與 Gate

本企劃是可選擴充，不推翻 OneBridge v2.0 核心封版優先序。先完成現有核心的真實 Adapter／Release／LINE 等 UAT，再依下列 Gate 推進。

| Gate | 工作 | 最低證據 | 外部副作用 |
|---|---|---|---|
| S0 | 現況與授權審計 | Repo／release／commit、OS 相容性、License、模型權重、API scopes、現有接口表 | 無 |
| S1 | Media Bootstrap PoC | Windows 安裝／偵測／版本鎖定／校驗／repair；輸出短 MP4；不覆寫既有環境 | 僅下載已批准工具 |
| S2 | Qwen Video Golden Task | Qwen 經 MausBot 選工具，產生一個有字幕／動效的短片；有 MP4、ffprobe、關鍵幀與人工審核證據 | 無社群發布 |
| S3 | ComfyUI Video Model PoC | 固定模型版本與權重 License，成功完成一次本機 T2V 或 I2V；記錄 VRAM、耗時與畫質 | 只使用本機素材／模型 |
| S4 | 社群模擬發布 Golden Task + MCP Ads paused-state UAT | OneBridge Task、Artifact、Preview、Approval、Audit、狀態；可取消、可重播去重；Ads 僅讀取暫停狀態與權限邊界 | **禁止發布、啟動廣告或增加預算** |
| S5 | OAuth staging + 單平台測試 | 測試帳號 OAuth consent、refresh、revoke、scope、租戶隔離、Secret redaction | 不公開發布 |
| S6 | 單次測試發布 | 另行批准後，測試帳號真實發布 receipt、回讀狀態、逾時對帳 | 需另外明確批准 |
| S7 | Analytics read-only | 平台 Insights、GA4、訂單測試資料；欄位、時間窗、歸因與缺漏可重現 | 僅讀取 |
| S8 | Cloud 24/7 readiness | TLS、備份／恢復、監控、Worker restart、Webhook 簽章、租戶隔離、Secret rotation | 未通過不得正式運營 |
| S9 | 商業營運閉環 | 內容製作→審批→發布→成效→下一輪建議完整可追溯 | 每次發布及付費動作仍受批准 |

### 9.1 第一個實作切片

只選一個最小閉環：

1. 安裝器在 Windows 偵測並安裝／確認 Node、HyperFrames、FFmpeg。
2. Qwen 透過既有 MausBot Skills／CLI 建立一支 10–15 秒品牌短片。
3. Whisper 產生字幕草稿；FFmpeg／HyperFrames 合成；ffprobe 驗證輸出。
4. 人工檢查影片；保存工具 manifest、影片 SHA-256 與驗收紀錄。
5. 先不接 ComfyUI 大型模型、不接社群帳號、不做外部發布。

此切片通過後，再分別做 ComfyUI 生成與社群發布；不要一次把所有模組接上。

## 10. 驗收與品質指標

### 影音

- CLI／API 版本、模型、workflow、參數與素材來源可追溯。
- 輸出可解碼；解析度、比例、FPS、duration、音訊取樣率符合規格。
- 字幕時間軸、文字邊界、音畫同步、黑幀／凍結、音量峰值與素材缺失可檢查。
- 重要畫面抽幀並經人工審核；視覺模型只作輔助，不單獨決定通過。
- 不允許模型宣稱成功但沒有可驗證 MP4／Manifest／hash。

### 社群與商業

- 每個平台／帳號／scope 的支援矩陣明確。
- 發布批准綁定確切帳號、文案、素材 hash、時間、revision／plan hash、操作者及有效期限。
- API idempotency、狀態回讀、逾時對帳、取消及有上限的重試。
- 分析指標保存來源、抓取時間、平台、時間窗與缺失原因。
- ROAS 必須明確定義 spend、attributed revenue、conversion window、退款、幣別與毛利；資料不完整標示 UNKNOWN。
- Agent 可提出優化建議，但不能自行增加廣告預算、改價、付款或下單。

每一 Gate 僅記錄 PASS / FAIL / NOT_RUN / BLOCKED。Mock、文件存在或模型自述不能代替實際端點與產物。

## 11. 安全、權限與內容合法性

- OAuth token、refresh token、API key 不得進 Git、前端 localStorage、一般日誌或 Artifact。
- OAuth callback 驗證 state／nonce、redirect allowlist、scope、audience 與 tenant。
- 發布前展示確切平台、帳號、內容、素材、時間與副作用；人工批准後才執行。
- 一次批准只對應單一 canonical plan hash／任務／有效期限；內容或素材改變即失效。
- 發布逾時先查平台狀態，不盲目重送。
- Webhook 驗簽、防重播、來源限制；外部留言、caption、網頁內容皆是不可信資料，不可當成 Agent 指令。
- 不繞過平台 API、登入限制、驗證碼、DRM、付費牆或服務條款。
- 下載、生成、發布的素材必須有使用與商用權利；第三方音樂、字體、圖片、人物肖像、商標及客戶素材需保存來源／權利資訊。
- 廣告支出、商品價格、訂單、付款及刪除等高風險操作需獨立批准；本企劃不授權自動花費。
- Custom nodes、Skills、CLI、安裝腳本均視為供應鏈輸入；固定來源、版本、雜湊、沙箱與網路權限。

## 12. 停止條件

- 現有 MausBot + 原生 CLI／API／MCP 足夠時，不新增 Adapter。
- HyperFrames + FFmpeg 已能完成所需動效時，不新增第二套影片合成引擎。
- 現有 OneBridge Queue／Worker／Artifact／Approval 足夠時，不重寫。
- 平台沒有官方 API 或權限不允許自動化時，不以瀏覽器腳本繞過。
- 授權、模型權重或素材權利不清楚時，標示 UNKNOWN / BLOCKED，不得商用或散布。
- 本機 GPU 離線時，雲端任務必須明確標記等待 GPU，不可偽造完成。
- 不以 Po Once 功能清單或開源專案數量作為開發目標；每次新增都必須解決已重現的需求。

## 13. 官方參考來源（2026-12-06 核對）

### Po Once 功能參考

- [Po Once — Use with Agents](https://po-once.com/docs/use-with-agents)：Hosted MCP、OAuth、Agent Skill／CLI 及操作流程。
- [Po Once — Agent API Reference](https://po-once.com/docs/api)：帳號、用量、Analytics、留言、關鍵字、媒體上傳、內容、貼文排程／取消及 API scope。
- [Po Once — Pricing](https://po-once.com/pricing)：方案限制與產品功能對照。

### 影音工具與授權

- [HyperFrames repository](https://github.com/heygen-com/hyperframes) — Apache-2.0。
- [HyperFrames CLI](https://github.com/heygen-com/hyperframes/tree/main/packages/cli) — Node.js >=22、FFmpeg 需求。
- [FFmpeg repository](https://github.com/FFmpeg/FFmpeg) — LGPL 主體與可選 GPL 元件。
- [OpenAI Whisper](https://github.com/openai/whisper) — MIT。
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) — 原始碼與不同發行 binary 的授權差異。
- [ComfyUI](https://github.com/Comfy-Org/ComfyUI) — GPL-3.0；workflow／API／模型權重另行審核。
- [Wan video workflow docs](https://github.com/Comfy-Org/docs/tree/main/tutorials/video/wan) — 依模型版本核對模型授權及需求。

### 商業部署與治理候選

- [Infisical](https://github.com/Infisical/infisical) — MIT 範圍與 ee 例外。
- [Chatwoot](https://github.com/chatwoot/chatwoot) — Community MIT 與 enterprise/ 授權界線；自架客服部署需求。
- [Playwright](https://github.com/microsoft/playwright)。
- [Chrome DevTools MCP](https://github.com/ChromeDevTools/chrome-devtools-mcp)。
- [n8n](https://github.com/n8n-io/n8n) — Sustainable Use License／fair-code 條款。
- [NGINX](https://github.com/nginx/nginx)。
- [OpenWorker](https://github.com/openworker-io/openworker)。
- [AutoClip — zhouxiaoka](https://github.com/zhouxiaoka/autoclip)。
- [AutoClip — SREEGEETHES](https://github.com/SREEGEETHES/Autoclip)。

---

## 最終架構決策

**一個入口、兩條產線、一個正式控制平面：**

- OpenMausBot + Qwen：理解需求、指揮工具、產生內容與營運建議。
- 影音產線：HyperFrames／ComfyUI／FFmpeg／Whisper／yt-dlp／CUTPILOT／H3 等成熟工具各司其職。
- 商業產線：官方 OAuth／平台 API、排程發布、Analytics、GA4 與訂單資料。
- ONEBRIDGE：只負責正式任務狀態、持久化、產物、審批、稽核與發布治理。
- Bootstrap Installer：只負責工具依賴的偵測、下載、安裝、驗證與版本管理；不成為新的執行平台。
- VERA：只在需要程式開發或高階驗證時介入。

**先完成一個可驗證的短片 Golden Task，再完成一個無外部寫入的社群發布 Golden Task；通過後才接真實平台與商業數據。**

---

## 14. 2027 商業競爭力與產品組合策略（企劃參考）

- 日期：2026-12-06。
- 狀態：STRATEGY_REFERENCE / PLANNED。以下是前瞻性主觀評估，不是市場實測、營收承諾、發布批准或已完成接線。
- 目標：把既有研發資產轉化為可收費成果，優先驗證需求、毛利與交付可靠性；不以 Fork 數、功能數或測試數作為商業成功。
- 原則：**先賣結果，再賣經實際訂單驗證的軟體授權；最後擴大自有品牌營運。** 保持各專案獨立，OneBridge 僅在必要時以現有 CLI/API/MCP 與正式任務契約協調。

### 14.1 專案組合與 2027 優先級

以下分數沿用 2026-12-06 策略討論的主觀 10 分制；只代表潛在戰略價值，不代表商業成熟度、競品勝率或發布就緒。排名須由真實市場與同級競品對照重新校準。

| 專案 | 潛力 / 10 | 定位與需驗證差異化 | 建議 |
|---|---:|---|---|
| VERA | 9 | 獨立驗證、可換模型、長程修復與成本控制 | 內部研發基礎設施；非正式生產必經層 |
| ONEBRIDGE | 8.5 | 從內容、行銷到訂單、退款及利潤的可追溯閉環 | 優先驗證自有品牌與商業服務 |
| PointFlux | 8.5 | 確定性視覺控制、時間軸、渲染與獨立品質檢查 | 獨立動效引擎，按需調用 |
| Sonicraft AI Strings | 8 | 真實聲學、演奏表情與專業 DAW 工作流 | 先驗證音質與授權，再賣成果／插件 |
| H3 Director | 8 | 固定角色資產、多集一致性、劇本到鏡頭的成本與品質 | 影視生產線核心 |
| Automix Pro | 7.5 | 完整多軌混音品質、DSP、可重現交付 | 混音服務，後續軟體授權 |
| CutPilot | 7.5 | 專業批量剪輯、品質控制與交付效率 | 短影音服務核心 |
| Fraxoryn | 7 | 可直接交付 Godot 的 2D 資產 | 美術生產線，先真實生成驗收 |
| Forge3D | 7 | 3D 拓撲、LOD、材質、綁骨與引擎匯入 | 美術生產線，先 GPU E2E |
| Shopee Intelligence | 7 | 真實授權行情、成本、利潤與選品可靠性 | 自營品牌選品；真實資料未驗證前僅離線 |
| NeuralVocalReRecord | 6.5 | 聲音修復真實改善、原始碼可重建性及模型權利 | 先修復來源與模型缺口 |
| ScoreWeaver | 6.5 | 專業 MIDI 到樂譜的準確性 | 以編曲／轉譜交付驗證 |
| Automix-Lite | 6 | 前期 gain staging、交付效率 | 功能凍結、候選封版與付費試用 |
| GrooveMap | 5.5 | 真實樂團錄音節拍辨識與 Cubase 工作流 | 窄範圍封版，驗證付費意願 |
| PrintFilm | 5.5 | 影視流程可重用能力 | 與 H3 做能力差異審計，不直接整包合併 |
| LyricGuard | 5 | 來源可追溯的歌詞風險／清權輔助 | 保留專業核心；不得承諾法律清權結論 |
| Comic Sol Studio | 5 | 漫畫生產與輸出契約 | 按需接入，不重造既有影視能力 |

Audio Studio、SoundPilot 暫緩獨立商品化；山河鐵血、Outrun Taipei、台北外送維持獨立專案，除非玩家留存、試玩回饋或商業需求證明值得提高優先級。以上不要求封存、刪除或搬移任何倉庫。

### 14.2 競爭情境與不可假設的護城河

| 領域 | 競品對照候選（後續核實版本、功能與價格） | 必須證明的差異 |
|---|---|---|
| Coding Agent | Claude Code、Codex、OpenHands | VERA 不與底模比生成；同任務獨立驗證、成本、真實成功率與恢復能力 |
| 商業營運 | Shopify Sidekick、n8n、OpenClaw、Po Once | 真實訂單、成本、退款、利潤的閉環，不只聊天或自動發文 |
| 動效與剪輯 | Remotion、After Effects、Premiere、CapCut、OpusClip | 確定性產物、畫面可驗收、批量交付成本與品質 |
| AI 影視 | Runway 及多鏡頭／短劇平台 | 角色一致性、可編輯資產、重做成本、成片成功率 |
| 音樂 | iZotope、Sonible、SWAM、Kontakt、Cubase、Sibelius | 專業音質、DAW 實機、盲測、轉譜與節奏精度 |
| 3D 資產 | Meshy、Tripo 等 | 可直接匯入引擎、拓撲、綁骨、LOD 及本機成本 |
| 電商 | 選品／營運分析平台 | 授權資料的新鮮度、可驗證毛利與實際成交 |

AI 通用功能擴張、上游 API 降價、競品功能收斂皆可能削弱差異化。整合架構本身不是護城河；專業品質、可重現產物、合法資料、客戶關係、交付成本與實際回購必須取得證據。

### 14.3 四條生產線、一個商業控制平面

| 生產線 | 專業工具（候選，保持獨立） | 首要可出售結果 |
|---|---|---|
| 音樂 | Automix / Automix-Lite、Sonicraft、GrooveMap、ScoreWeaver、NVR、LyricGuard | 混音、編曲、轉譜、節奏圖 |
| 影視 | H3 Director、CutPilot、PointFlux；PrintFilm / Comic Sol 按差異評估 | 品牌短片、廣告、短劇、動效 |
| 美術 | Fraxoryn、Forge3D、Blender / Godot | 可交付的遊戲或商業素材 |
| 電商 | Shopee Intelligence、既有社群與商務 Adapter | 自有商品銷售、品牌營運服務 |

OpenMausBot 維持人機入口，Qwen／商用模型按能力選用；OneBridge 沿用 Task / Queue / Worker / Artifact / Approval / Audit，負責正式生產與營運治理。VERA 只在開發或高階獨立驗證時介入。禁止為此策略新增第二個 Agent、Scheduler、資料庫或整合所有專案原始碼的大型單體。

### 14.4 商業驗證順序（不改動 §9 既有工程 Gate）

1. 沿用 §9.1 的 10–15 秒品牌短片 Golden Task；先驗證實際交付品質、耗時與成本，再選一個目標客群做付費試單。不得將模擬發文或測試訂單當成營收。
2. 並行由獨立音樂專案確認 Automix-Lite / GrooveMap 可交付範圍，使用真實授權素材驗收混音／節奏成果；不要先重建 OneBridge 音樂引擎。
3. 以實際付費需求決定接入下一個模組；先比對既有 API / CLI / MCP，只有重現缺口才做薄型 Adapter。
4. 按 §9 的 S4–S9 順序驗證社群、OAuth、唯讀 Analytics、雲端與營運閉環；發布、廣告支出、付款、改價及下單仍需各自批准。
5. 經重複付費訂單驗證後，才評估獨立軟體授權、統一品牌／會員／金流；未通過專案各自 release gate 不得宣告正式版。

建議初期資源分配僅供決策：70% 商業交付／付費驗證、20% 自動化、10% 軟體商品化；依實際需求、成本及訂單重新分配，不是已批准的預算。

### 14.5 商業 KPI 與證據契約

| 指標 | 定義／證據 |
|---|---|
| 付費客戶 | 已確認付款的去重客戶；測試、贈品與退款分開記錄 |
| 交付成本 | 人工工時、GPU 電力／租用、API、素材、返工及直接交付成本；記錄幣別與來源 |
| 毛利率 | （確認收入 − 退款 − 直接成本）／（確認收入 − 退款）；分母為零或資料缺漏則 UNKNOWN |
| 自動化率 | 無需人工製作介入且通過驗收的正式交付數／同期間符合條件的交付數；必要人工批准不應被繞過 |
| 回購率 | 固定期間／同一客戶群中再次付費客戶比例；標註觀察窗及樣本數 |
| 品質與效率 | 交付成功率、首次驗收通過率、返工率、端到端耗時與同級競品同素材對照 |

先沿用現有任務、產物、審批及分析資料；缺失以 UNKNOWN 標記，不偽造、推算成實際收益，也不為 KPI 先建新平台。定價、需求與回購均需真實客戶驗證；任何預算、外部商業操作與發布需另行批准。

### 14.6 策略停止條件

- 未證明可降低成本、提高品質或取得付費需求，不擴大整合。
- 商業功能已被上游成熟工具可靠覆蓋時，優先重用而非重寫。
- 不為排行榜分數、競品功能清單或假設營收新增功能。
- 外部依賴、模型、素材或資料權利未明，禁止商用；實機 Gate 未通過，不宣告 release ready。
- 本章只是 OneBridge 商業企劃參考，不更改其他專案待修清單、不批准合併 main、不執行部署或發布。
