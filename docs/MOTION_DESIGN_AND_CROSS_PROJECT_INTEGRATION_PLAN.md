# ONEBRIDGE — 統一文字入口、動效設計與跨專案協作企劃

- 版本：1.0
- 日期：2026-12-01
- 狀態：待實機驗收的延伸企劃，非已實作功能。
- 上位規格：[CONTROL_PLANE_AGENT_ECOSYSTEM_PLAN.md](CONTROL_PLANE_AGENT_ECOSYSTEM_PLAN.md) v2.0。本文件不得擴大現行封版範圍，亦不得推翻零新增程式碼優先、先驗收再接線的原則。
- 統一總企劃：[ONEBRIDGE_UNIFIED_CREATIVE_COMMERCE_AUTOMATION_MASTER_PLAN.md](ONEBRIDGE_UNIFIED_CREATIVE_COMMERCE_AUTOMATION_MASTER_PLAN.md)。本文件保留動效製作細節；影音工具安裝與社群商業營運的共同優先序以統一總企劃為準。

## 1. 目標與不可變更原則

以一個自然語言入口操作所有專業製作工具，優先用本地 Qwen 重用成熟動畫、設計及影音能力；必要時才使用 VERA 編寫或修復程式，必要時由使用者切換 Claude/Codex。目標是接近高品質 AI Coding Agent 的動畫成品，而非宣稱較弱模型具有相同創意或推理能力。

1. 一個預設前端：OpenMausBot（vera-ai-platform）；不新增聊天前端，不融合各專案 UI。
2. ONEBRIDGE 是正式生產任務的控制平面，不重建 Agent Runtime、模型路由器、Skills 平台或資料庫。
3. VERA 保持獨立 Ask / Plan / Fix / Verify；不是每條製作路徑的必經節點。
4. HyperFrames 等開源工具獨立安裝，先使用其既有 CLI、Skills、範本及元件；不 Fork 整套引擎、不自行開發 Motion DSL。
5. 已有能力直接重用，只有實機阻塞才能觸發最小開發；保留各原生專業工作台供手動精修。
6. 本地模型優先；雲端推理須由使用者明確選擇並知悉資料、成本。不得在失敗時無限重試或自動轉傳素材至外部服務。

## 2. 最終架構：統一入口、雙執行路線

```text
使用者（文字 / 素材 / 任務 / 預覽）
                 |
        OpenMausBot 既有前端與 Agent
                 |
      模型選擇 + 既有 SKILL.md + 工具
                 |
        +--------+------------------+
        |                           |
   一般互動/試作                正式生產任務
        |                           |
        |                     ONEBRIDGE
        |               Task / Queue / Worker
        |               Artifact / Approval / Audit
        |                           |
        +-----------+---------------+
                    |
         既有能力與需求匹配（先讀 Skills）
              /                 \
        直接執行路線             程式開發路線
        Qwen + 已驗證元件         VERA + Qwen
        不必經過 VERA             必要時 Claude/Codex
              \                 /
             HyperFrames CLI + Three.js
             或其他專案原生 API/CLI/MCP
                      |
            渲染、截幀、測試、人工預覽
                      |
      正式任務：產物入庫、審批、狀態回傳
      一般任務：直接回傳可驗證成果至入口
```

Skills/元件庫是共用知識與資產，不是獨立執行服務。直接路線可由 Agent 選擇已驗證範本、設定參數、呼叫渲染命令；VERA 路線才授權受限程式修改與測試。兩者使用同一前端，並各自回傳可檢查的結果。

正式治理的接線以既有 HTTP 或 Process Adapter / plugin entry point 擇一；不得同時建立雙向代理迴圈。若現有介面不足，遵守上位 Gate C，先取得阻塞證據、提出一條薄接線並獲確認。

## 3. 動效引擎選型與授權

| 優先級 | 能力 | 選型 | 授權及策略 |
|---|---|---|---|
| P0 | 程式碼動畫與渲染 | [HyperFrames](https://github.com/heygen-com/hyperframes) | Apache-2.0；使用既有 CLI，無需移植引擎 |
| P0 | 動畫設計知識 | [官方 Skills](https://github.com/heygen-com/hyperframes/tree/main/skills) | 依固定版本及各檔案授權；沿用 SKILL.md |
| P0 | 已有商業動畫案例 | [HyperFrames Launches](https://github.com/heygen-com/hyperframes-launches) | 倉庫 Apache-2.0；素材與字體個別核對 |
| P1 | 3D 動效 | [Three.js](https://github.com/mrdoob/three.js) | MIT；透過 HyperFrames 支援方式使用 |
| P2 | 高階 3D 資產及真實感渲染 | Blender | GPL；外部工具方式接入，依散布方式審查 |
| 選配 | 時間軸及補間 | HyperFrames 支援的 GSAP 等 | 非預設 MIT；按實際版本、條款及部署模式審查 |

HyperFrames 與 Launches 並非 MIT。此處選擇是基於既有 Agent Skills、範例、程式動畫生態及低接線成本的候選方案，尚未證明實機畫質最強。若商業發布要求所有依賴皆 MIT，必須另外完成授權替代評估，不得把 Apache-2.0、GPL 或自訂條款當作 MIT。

固定上游 release / commit / lockfile，記錄 LICENSE、NOTICE、來源、改動及素材授權；不使用未核對的付費字體、音樂、商標或第三方素材。依賴及瀏覽器安全掃描、資源限制、網路政策與隔離驗收通過後才允許正式發布。

## 4. Motion Design Skills 與元件重用

優先驗證官方 hyperframes、hyperframes-cli、hyperframes-registry、style-sampling、reverse-any-video 五項 Skills（均已確認上游 skills 目錄存在；具體使用方式以固定版本文件為準）。

不另建 Skills Registry。以現有工作區、SKILL.md、既有範本格式保存可重用資產及操作方式。首輪只做一個 golden template，不預先建立 50–100 個元件。

候選能力按實際需求擴充：

- 動態字體排版、片頭 Logo、文字與幾何轉場。
- 產品展示、3D 相機運鏡、粒子與光效。
- 音樂節拍同步、字幕、資料視覺化。

每個已驗證範本須附：參數及型別、預覽成品、相容版本、執行方法、預期時長/尺寸、授權、測試證據、失敗條件。新元件經程式檢查、實際渲染及人工審核才能加入可重用清單；不得自動覆寫穩定元件、不得讓本地模型修改已核准資產。

## 5. 各專案協作契約

| 專案 | 角色 | 首選接法 | 產物 |
|---|---|---|---|
| OpenMausBot | 統一人機入口與 Agent 操作 | 原生 Skills、工具、headless CLI / MCP | 對話、操作結果、預覽連結 |
| ONEBRIDGE | 正式任務及發布治理 | 既有 TaskContract、Adapter SDK、Queue | 任務狀態、Artifact、審批及稽核 |
| VERA | 新能力編寫、錯誤修復、驗證 | 既有 CLI / API / MCP（以實測為準） | Diff、測試證據、新動效程式 |
| H3 Director | 角色、場景、分鏡、運鏡 | 原生介面及既有 Manifest | 角色參考圖、鏡頭描述及影片 |
| HyperFrames | 程式碼動效、產品動畫 | 原生 CLI / Skills | 動畫專案、MP4、截幀及檢查報告 |
| ComfyUI / H3 | 視覺素材生成 | 既有 API / workflow | 圖片、影片、生成參數 |
| CutPilot | 剪輯、切鏡、字幕、影音合成 | 原生介面 | 時間軸、成品影片 |
| KG Studio | 音樂、編曲 | 原生介面 | 音訊、MIDI、節拍資料 |
| PointFlux / Blender | 3D 資產與預演 | 原生介面 | 模型、動畫、預演結果 |
| REA Studio | 授權範圍內的技術分析 | 原生介面 | 分析與驗證報告 |

表內為目標分工，不是宣稱已完成 Adapter、MCP、格式互通或前端預覽。現有專業前端不刪除；統一入口可先返回原生工作台連結、本地輸出路徑或可存取的檔案引用，避免自建大型影片/3D 編輯 UI。路徑或連結須遵守既有身份、工作區隔離與檔案存取限制。

跨專案交換以現有 Manifest / Artifact 為優先，不複製各自資料庫。任務 ID、輸入產物 ID、SHA-256、相對檔案位置、時長、FPS（保留有理數）、尺寸、音訊取樣率、時間基準及來源資訊按實際素材需要提供。禁止假造已有的欄位或 schema；若現有契約不足，先以 sidecar manifest 驗證，經批准後才擴充契約。

ONEBRIDGE 目前 TaskContract v1 僅有既定 artifact kinds（content、design、code、test_report、release、other）；不得把 design 自動等同 video，也不得宣稱 Review Portal 已支援影片預覽。先驗證既有 artifact/media 路徑可否安全傳遞影片或 sidecar，再決定是否有最小格式補強需求。

## 6. Golden workflow：一個動畫片頭至完整 MV

首輪指令：「製作 8 秒 1080p、30fps 電影感品牌片頭，包含文字、平滑轉場與結尾 Logo。」

A. MausBot 使用本地 Qwen 讀取官方 Skills，優先選已驗證範本；輸出最小參數並呼叫固定版本 HyperFrames CLI。

B. 只有缺少元件或必須修改程式時，才交 VERA 在隔離工作區開發；ASK/PLAN 明確定義驗收，FIX 產出最小 diff，VERIFY 執行客觀測試。需要商用模型時由使用者批准切換，修復結果不得被低階模型自動覆寫。

C. 實際渲染 MP4，檢查檔案可解碼、尺寸、FPS、時長（容許 1 frame 誤差）、黑幀/凍結是否符合設計、文字邊界、資產缺失及非預期 console errors；選擇關鍵幀，對照人工批准的參考樣式。ffprobe 或等價工具提供機器證據；視覺模型只輔助評估，不單獨決定品質。

D. 若是正式生產任務，使用 ONEBRIDGE 既有任務、產物、審批與稽核；任何發布仍須通過原有 release gate。若一般試作，直接回傳成果，不建立第二套狀態。

E. 跨專案延伸（另行驗收，非首期必做）：KG Studio 音樂與節拍 → H3 Director 固定角色資產、場景及鏡頭 → ComfyUI/H3 影片生成 → HyperFrames 片頭/動效 → CutPilot 剪輯、混音、字幕與輸出。各產物經 manifest 傳遞；不得以 Agent 聲稱完成取代檔案驗證。

## 7. 最短開發與驗收路線（封版後按需推進）

| Gate | 行動 | 允許改動 | 通過條件 |
|---|---|---|---|
| M0 | 固定 MausBot、ONEBRIDGE、HyperFrames 版本，核對 CLI/Skills/授權與本地模型環境 | 設定與文件 | 真實工具可啟動、能力清單與授權可追溯 |
| M1 | 本地 Qwen 經 MausBot 執行 8 秒 golden task | Skill、範本及設定 | 真實 MP4 + 視覺/程式證據；無 VERA 必經 |
| M2 | 同一 golden task 使用 VERA 編寫一個必要的新動效，再由 Qwen 重用 | 最小專案工作區改動 | 新動效通過測試及人工審核；既有範本未被覆寫 |
| M3 | 依上位 Gate B/C 驗證正式 ONEBRIDGE 任務接線 | 優先零程式碼；如阻塞只許一條薄接線 | 真實任務提交、狀態回傳、產物、取消/重播/審批均有證據 |
| M4 | 先與 CutPilot 做一次真實素材交接，再按需加入 H3/KG Studio 等 | 既有介面優先 | 可重現的影音輸出及資產/時間基準完整 |
| M5 | 針對未達標的畫質、成本、效能進行最小收斂 | 只修已重現問題 | 達人工品質門檻及客觀技術門檻，回歸通過 |

本路線不強制加入現行封版必做清單。每個 Gate 在前一項確認後才進行；若原有 MausBot + HyperFrames 已滿足需求且不需生產治理，M1 通過即停止額外接線。Windows 先驗，macOS 支援依實機證據確認。

## 8. 模型能力與品質對照

以同一指令、同一素材、同一輸出規格，分別記錄 Qwen 直接從零編寫、Qwen + Skills/範本、Claude/Codex 參考方案（僅在可用及獲批准時）。記錄模型版本、執行時間、重試、token（供應商可提供時）、實際成本、渲染成功率及人工評分。人工評分至少涵蓋構圖、字體/色彩、動效節奏、轉場流暢度與需求符合度。先收集基準後再設定量化門檻，不假定相同模型品質。

Qwen 無法處理的任務應回傳 blocked/failed 或交由使用者選擇下一步；不允許無限自我修復、跨 Agent 互相派單、靜默升級模型、未授權外網操作。所有成功新元件經核准後重用，減少重複推理。

## 9. 現況與凍結邊界

- main 審閱基準：971a3e60ea859f49d340f3462d49c37b70abcd6b。
- Pydantic AI 可選文字任務預覽候選分支：feat/pydantic-ai-task-preview，基準 fdf1f0e578afd0149580455ada1ebbd1b928008c；[四組 CI PASS](https://github.com/kevin781130-netizen/OneBridge/actions/runs/46609208593)。
- 該候選僅能將文字分類為現有 TaskContract 輸出預覽；不是通用工具選擇、正式派發、模型路由器或已完成的跨專案調度。真實 Qwen 驗收尚待完成，不要求它成為必經路徑，不因本文件合併候選分支。
- HyperFrames、VERA 與其他專案的實機互通、視覺品質及影片預覽未驗證；不能宣告已具備 Claude 等級品質或已完成動畫製作系統。
- 文件提交只代表設計方向紀錄，不授權修改核心、不增加現行封版範圍。

**最終決策：OpenMausBot 統一操作，ONEBRIDGE 治理正式任務，VERA 按需開發，HyperFrames 執行程式碼動畫。先用成熟工具完成一個真實成品，證明必要性才接線。**
