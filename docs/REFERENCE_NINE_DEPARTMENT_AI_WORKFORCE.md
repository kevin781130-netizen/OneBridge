# 九宮格 AI 員工與企業營運系統 — 架構參考

- 文件類型：**Reference Only／架構概念參考**
- 狀態：供產品定位與未來架構討論使用；**不是開發待辦、實作承諾或發布規格**
- 日期：2026-12-06
- 上位規格：[CONTROL_PLANE_AGENT_ECOSYSTEM_PLAN.md](./CONTROL_PLANE_AGENT_ECOSYSTEM_PLAN.md) v2.0
- 適用原則：Reuse-first、先使用既有能力、只有實機證實的阻塞才考慮最小接線。

> 本文件將「借力九宮格」轉譯為 AI 企業營運的產品構想。它描述可能的部門能力與現有專案對應關係，不代表九個部門已完成整合，也不授權擴大 OneBridge 現行開發範圍。

## 1. 概念定位

**AI Business Operating System（AI 企業營運作業系統）**：讓企業主透過自然語言入口，呼叫不同部門角色與既有專業工具，協助處理管理、行銷、產銷、研發、財務、人資、總務、資訊及創新工作。

產品價值不在於建立九套新的 AI 系統，而在於：

1. 以既有 BOT／Agent 作為部門角色與人機入口。
2. 重用現有開源專案作為專業執行引擎。
3. 需要正式任務治理時，才使用 OneBridge 現有控制平面。
4. 讓企業原有 ERP、HRIS、電商、會計及其他業務系統繼續保存各自的正式資料。
5. 透過權限、審批、紀錄與可驗證產物，降低跨部門自動化風險。

「九大部門」是業務職能分類，不是九個必須獨立部署的 Agent Runtime。部門角色可先以既有 OpenMausBot bot profile、playbook、skills 及工具組合表達。

## 2. 系統角色與邊界

| 系統 | 概念角色 | 應負責的事 | 不應承擔的事 |
|---|---|---|---|
| OpenMausBot（vera-ai-platform） | 人機入口／部門 AI 員工 | 對話、角色、模型、Skills、既有工具及電腦操作 | 不取代企業 ERP、HRIS 或會計資料庫 |
| OneBridge | 正式生產任務控制平面 | Task Contract、持久化任務、Queue／Worker、Adapter、Artifact、審批、稽核、發布控制 | 不重建 Agent Runtime、聊天前端、Memory、通用排程器或所有部門業務系統 |
| VERA | 軟體工程與技術驗證工具 | Ask／Plan／Fix／Verify、受控程式修改、測試與修復 | 不成為所有部門任務的必經中介，也不取代財務或人資專業審核 |
| 專業開源專案 | 部門執行引擎 | 電商、社群、廣告、影片、設計、研發等專業工作 | 不為了整合而搬進 OneBridge 或重寫原生工作台 |
| ERP／HRIS／會計／其他業務系統 | 業務資料權威來源 | 保存交易、帳務、員工、薪資、採購等正式紀錄 | 不由聊天內容或模型輸出取代正式資料 |

### 概念資料流

```text
企業主／員工
    |
    v
OpenMausBot：總經理助理與部門角色
    |
    +---- 一般查詢、草稿、試作
    |          |
    |          +---- 直接使用既有 CLI／API／MCP／Skills
    |
    +---- 需要正式任務治理
               |
               v
          OneBridge
          Task / Queue / Artifact
          Approval / Audit / Release
               |
               v
       專業 Adapter／既有業務系統
               |
               v
       可驗證產物與正式業務紀錄
```

以上是概念關係，不表示所有路徑或 Adapter 已完成實機接通。依上位 v2.0 規格，一般互動不強制經過 OneBridge；只有需要正式生產治理的任務才使用 OneBridge。

## 3. 九大職能與現有專案對照

以下「可重用基礎」指專案文件已描述的能力；「需另行確認」指尚不能據此宣稱已完成 OneBridge 整合或正式商用驗收。

| 職能 | 可重用的現有專案／系統 | 可構想的 BOT 工作 | 已知缺口與限制 |
|---|---|---|---|
| 1. 借管理 | OpenMausBot、OneBridge | 管理助理、任務整理、會議摘要、進度追蹤、跨部門協調 | 企業 KPI／OKR、預算與管理報表仍須接正式資料來源；不應由 BOT 自行創造管理事實 |
| 2. 借行銷 | OpenPost、MCP Ads、CutPilot、MiniMax-H3、PointFlux | 社群草稿與排程、廣告分析、影片素材、創意與動態視覺製作 | 各平台帳號、API 權限、廣告額度及素材授權需個別設定；正式發文與廣告支出需依企業政策審批 |
| 3. 借產銷 | OpenLinker；其他商品研究工具可視實際可用性評估 | 商品與庫存查詢、訂單同步、上架、物流、銷售營運資訊整理 | OpenLinker 文件明確列出會計總帳／估值、報表分析及通用工作流自動化不在目前範圍；多倉庫、動態定價等能力仍有缺口 |
| 4. 借研發 | VERA、MiniMax-H3、PointFlux、CutPilot | 技術研究、程式開發與測試、影音／視覺原型、內容生產工具研發 | 專業工作台維持獨立；研發成果仍須依各專案自己的測試、審核與發布規則 |
| 5. 借財務 | OneBridge 審批／稽核；OpenLinker 的部分發票及訂單財務資料介接 | 費用單據整理、付款申請資料準備、發票資訊彙整、預算差異提示 | **目前不能視為完整財務系統**：總帳、銀行對帳、現金流、應收應付、成本估值及台灣稅務流程須由合適的會計／ERP 系統提供 |
| 6. 借人資 | OpenMausBot 可承載人資問答角色；OneBridge 可治理正式任務 | 招募文案、面試安排、入職流程提醒、制度文件問答 | 尚未確認有完整 HRIS／薪資／考勤模組；員工主檔、出勤、薪資、績效等必須以正式 HR 系統為準 |
| 7. 借總務 | OneBridge 現有任務、審批與稽核能力 | 行政申請、採購需求整理、設備報修與到期提醒 | 尚未確認完整採購、供應商、固定資產、設施維護系統；BOT 不能自行核准採購或付款 |
| 8. 借資訊 | VERA、OneBridge、OpenMausBot | IT 服務台、問題分類、程式開發、系統測試、技術文件與維運協助 | 權限、憑證、正式環境操作及變更發布仍須依既有安全邊界；不能將 Agent 權限等同管理員權限 |
| 9. 借創新 | OpenMausBot、VERA、MiniMax-H3、PointFlux，以及其他專業專案 | 市場與技術研究、創意發想、概念驗證、原型製作、實驗結果整理 | 尚未形成完整創新投資組合／產品生命週期管理；創意評分不能取代市場驗證與投資決策 |

### 專案參考連結

- [OpenMausBot／vera-ai-platform](https://github.com/kevin781130-netizen/vera-ai-platform)
- [OneBridge](https://github.com/kevin781130-netizen/OneBridge)
- [VERA](https://github.com/kevin781130-netizen/vera)
- [OpenPost](https://github.com/kevin781130-netizen/openpost)
- [MCP Ads](https://github.com/kevin781130-netizen/mcp-ads)
- [OpenLinker](https://github.com/kevin781130-netizen/openlinker)
- [CutPilot](https://github.com/kevin781130-netizen/CutPilot)
- [MiniMax-H3／H3 Director](https://github.com/kevin781130-netizen/minimax-H3)
- [PointFlux](https://github.com/kevin781130-netizen/PointFlux)

## 4. 重要缺口：不要把「有 BOT」誤認為「已有完整部門系統」

目前可辨識的主要缺口是：

- **財務**：需要合適的會計／ERP 核心，並確認台灣稅務、銀行及發票介接。
- **人資**：需要正式 HRIS，涵蓋員工主檔、考勤、薪資與權限。
- **總務**：需要採購、供應商、資產及設施維護等業務資料來源。
- **管理**：需要企業實際 KPI、預算、銷售及財務資料，才能產出可靠管理報告。
- **跨系統接線**：現有專案的功能描述不等於 Adapter 已接入 OneBridge；每個連線仍需獨立確認版本、認證、資料範圍、錯誤處理及驗收證據。

OpenLinker 現有文件列出的 Subiekt、KSeF、Infakt 等發票介接主要面向其目前支援的市場與服務，不能直接推定已符合台灣企業會計與稅務要求。

## 5. 跨部門治理原則

1. **正式資料以業務系統為準**：財務數字來自會計／ERP；員工資料來自 HRIS；訂單與庫存來自商務系統。模型摘要不是資料權威。
2. **最小權限**：每個部門角色只取得完成任務所需的資料與工具；財務、人資及個資應有獨立存取邊界。
3. **高風險操作需人工批准**：包含正式發文、廣告支出、改價、取消訂單、採購、付款、薪資、聘僱、解僱及正式發布。
4. **可稽核**：正式任務使用 OneBridge 現有 Task／Artifact／Approval／Audit 能力；不得以模型自述作為成功證據。
5. **可回復與可追溯**：外部副作用需有冪等、重試、取消及結果確認策略；不確定是否成功時不得盲目重送。
6. **敏感資料隔離**：不同企業租戶、部門及角色之間不得因共用 Agent 或上下文而互相暴露資料。
7. **保留原生系統**：專業專案與業務系統繼續作為各自的執行或資料權威；OneBridge 只治理需要正式流程控制的任務。

## 6. Reuse-first 原則與禁止推論

本概念應遵守 OneBridge 上位規格：

- 先使用現有 CLI／API／MCP／Skills／Adapter，不先寫新程式。
- 只有取得可重現的實機阻塞證據，且正式治理確有必要，才評估一條最薄的接線。
- 不新增第二套 Agent Runtime、Model Router、Skills Registry、聊天前端、資料庫、排程器、Queue、Sandbox 或 Approval 系統。
- 不為了「九宮格」而強迫九個獨立 Agent、九個服務或九條新工作流。
- 不批量 Fork ERP／HRIS；先比較既有系統的成熟度、授權、在地化、API 與維護成本。
- 不宣稱所有既有專案已串接、所有 Adapter 已通過 live qualification，或整套系統已可直接商用。
- 不以本參考文件改變 OneBridge 的既有封版、發布、安全或實機驗收要求。

## 7. 產品構想與商業定位

可將此方向視為未來面向中小企業的模組化 AI 營運產品構想：

- 企業可先啟用有明確價值的部門角色，不必一次導入全部九項。
- 依企業既有系統選擇連接器與專業工具，不要求更換原有 ERP、HRIS 或電商平台。
- 依使用量、部署方式、專業模組及維運服務形成不同商業方案；成本、API 供應商費用、雲端主機與平台授權須另行核算。
- 產品承諾應聚焦「協助執行、整合及治理工作」，不宣稱 BOT 可以無條件取代專業人員或完整企業部門。

## 8. 文件效力與變更規則

**本文件僅供參考與產品構想討論。**

- 不屬於待修清單、開發 Backlog、Sprint、Milestone 或發布 Gate。
- 不建立 GitHub Issue，不自動指派任務，也不授權 Agent 開始實作。
- 不代表九大部門、財務／HR／總務模組或跨專案 Adapter 已完成。
- 若未來決定實作，必須另行提出範圍、來源專案、授權與版本、資料權威、權限模型、最小整合方案及驗收條件，並取得明確批准。
- 若本文件與 [CONTROL_PLANE_AGENT_ECOSYSTEM_PLAN.md](./CONTROL_PLANE_AGENT_ECOSYSTEM_PLAN.md) v2.0 或 OneBridge 現行安全／發布規格衝突，**以上位規格及現行安全邊界為準**。

**結論：九宮格是未來 AI 企業營運產品的業務能力地圖，不是 OneBridge 現階段的九項開發任務。**
