# ONEBRIDGE — 最小整合與封版規格

- 版本：2.0（取代 1.0 擴張企劃）
- 日期：2026-12-01
- 狀態：規格收斂，尚未完成實機驗收。
- 唯一原則：**先使用現成能力，能設定就不寫程式；能直接操作就不接線；有實際阻塞才開發。**

## 1. 產品邊界

- OpenMausBot（`vera-ai-platform`）：唯一預設人機／Agent 入口。沿用既有模型選擇、Agent Runtime、Skills、Memory、MCP、工具調用與電腦操作。
- OneBridge：保留現有生產任務契約、持久化、Adapter、Artifact、稽核、權限、驗收與發布控制；不要求每次聊天或工具操作經過 OneBridge。
- VERA：保留獨立軟體開發與 Ask / Plan / Fix / Verify 能力；不是所有任務的必要中介。
- H3 Director、CutPilot、ComfyUI、Blender、HyperFrames、PointFlux 等：保持獨立，以既有 CLI／API／MCP／SDK 操作；不搬入 OneBridge。
- 對納入 OneBridge 的正式生產任務，OneBridge 是任務與發布狀態權威；MausBot 只保留對話、Agent 執行與自身工具審批狀態。未納入 OneBridge 的一般任務不強制建立第二份紀錄。

```text
User → MausBot → Skills + existing CLI / API / MCP → Target project
           │
           └─ 需要正式生產治理時才使用 OneBridge
              Task / Queue / Artifact / Verify / Release
```

## 2. 不再開發

以下全部從必做範圍移除，不建立新模組或新依賴：

- 自建 Agent Runtime、OpenHands SDK 整合、ACP Runtime、Model Router。
- 自建 Skills Registry／Resolver／Marketplace、Vercel Skills CLI 強制整合。
- 自建聊天介面、Bot 管理、Memory、瀏覽器 Agent、桌面 GUI Agent、第二套排程。
- 通用 MCP／API／SDK／Browser Adapter 大框架，以及批量 Fork 開源專案。
- 新資料庫、新隊列、新 Sandbox、新 Approval／Artifact 系統。
- 為未證實需求預先開發 RBAC／SSO、LangGraph 或其他大型功能。

已有功能保留，不因本規格刪除程式碼；未啟用功能不列為首期封版必備。不得為了整合重寫核心或建立重複權威。

## 3. 零開發優先的執行路線

### Gate A — 先驗 MausBot，不改產品程式碼

使用固定版本的既有 MausBot，沿用其模型設定、SKILL.md、原生工具與 CLI／MCP。由本地 Qwen（透過已支援且實測合格的模型端點）完成一個真實目標專案 golden task，收集實際輸出、日誌與本機驗證。必要時才由使用者切換 Claude／Codex 等既有後端；不新建自動升級路由。

MausBot 已有 headless CLI（doctor、send、wait、export、interrupt 等）與 stdio MCP Server。先使用官方已提供的介面，不新增 MCP Server。實際專案以已安裝且可用者擇一；不要求同時驗收全部專案。

### Gate B — OneBridge 現有核心封版

固定 main SHA，在實際使用的平台上驗證既有安裝／啟動、pytest、任務契約、持久化、Artifact、取消／恢復和審批。先驗 Windows，再驗 macOS（若該版本宣稱支援）；只修 P0/P1。

Mock PASS 不得宣告真實 Adapter PASS。若宣稱正式生產發布或真實 Flowise／Open Design／Hermes／OpenClaw／LINE 支援，仍須對所宣稱範圍完成 live qualification、readiness 與相關 UAT；不需要的部署功能明示未啟用，不擴大本地封版承諾。

### Gate C — 只有需要才串接

先驗證能否由 MausBot 的現有工具調用 OneBridge 已有 HTTP API，或用現有 OneBridge Process Adapter／plugin entry point 配合 MausBot headless CLI；不假定任何一條路線已能端到端運作。二者擇一，不做雙向代理循環。

若既有介面足夠：只保存設定／Skill／操作說明，**新增產品程式碼為零**。

若有經實機重現的阻塞且正式生產治理確有必要：只允許一個薄 OpenMausBotAdapter 或等價橋接腳本，優先使用現有擴充點；不得新建服務、資料庫、Agent Runtime 或修改 MausBot 核心。需要新開發時先列出失敗證據、最小改動與驗收條件，經使用者確認再實作。

橋接須沿用原生身分驗證、最小權限與人類審批；正式任務綁定 OneBridge task_id 與 MausBot thread/send ID，重播不重複派送，能查詢／取消／辨認仍在執行的逾時任務，產物以現有 Artifact 契約和實際驗證為準。CLI 超時或退出不等於遠端已停止；不得自動批准或以模型自述當作成功。

## 4. 封版判定與停止條件

- 本地核心封版：固定 SHA、實際平台驗收 PASS、無未解決 P0/P1、保留可重現證據；未驗平台及功能清楚標記。
- Agent 整合封版：僅在需要整合時驗 Gate C；真實 golden task、結果可驗證、權限／取消／重播邊界通過。
- 正式生產發布：只依既有 production readiness、qualification 和 release gate；不得用本地驗收替代。
- 任一任務可直接由 MausBot 完成而無生產治理需求：停止 OneBridge 整合，不增加功能。
- 新專案先接既有介面或 Skill；不需要新增 Adapter 就不新增。
- 本文件僅收斂開發範圍，未授權刪除既有功能或宣布已封版。

## 5. 現有證據與參考

- OneBridge 基準：`ac1e07ae181dfe1c53c62fa274f136dadbb393d7`；CI Python 3.11／3.12 和安全工作流通過，實機 UAT 尚未取得證據。
- MausBot 參考基準：`ab0e191c40c3fd377f3b9486b769b6587e0f6008`。
- [MausBot headless CLI](https://github.com/kevin781130-netizen/vera-ai-platform/blob/ab0e191c40c3fd377f3b9486b769b6587e0f6008/docs/headless-cli.md)
- [MausBot MCP Server](https://github.com/kevin781130-netizen/vera-ai-platform/blob/ab0e191c40c3fd377f3b9486b769b6587e0f6008/docs/mcp-server.md)
- [MausBot Skills](https://github.com/kevin781130-netizen/vera-ai-platform/blob/ab0e191c40c3fd377f3b9486b769b6587e0f6008/apps/docs/content/docs/features/skills.mdx)
- OneBridge 現有規格：MVP_STATUS.md、REAL_ADAPTERS.md、RELEASE_OPERATOR.md。

**最終決策：預設零新增程式碼；先實機、再決定是否需要一條薄接線。**
