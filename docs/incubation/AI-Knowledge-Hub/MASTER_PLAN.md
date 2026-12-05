# AI Knowledge Hub — 研發知識中樞
> v0.1 | 2026-12-05 | Incubation / Proposal
>
> 暫存於 OneBridge 獨立文件分支，未批准產品實作。未來遷移至獨立 Private Repository `AI-Knowledge-Hub`。

## 1. 產品目標
建立以 Markdown、Git 與 AI Agent 為基礎的本地優先研發筆記本，統一管理跨專案企劃、架構決策、技術研究、待辦、驗收證據與交接紀錄。讓不同 Agent 可查詢同一份可追溯的知識，而不必每次重新理解專案。

## 2. 核心需求
| 模組 | 功能 |
|---|---|
| Markdown Notebook | 編輯、搜尋、標籤、雙向連結、附件引用、版本歷史 |
| Project Registry | 專案識別、倉庫連結、狀態、文件索引 |
| Decision Log | ADR、批准/否決紀錄、理由與替代方案 |
| Research Library | 論文、開源候選、來源、授權及驗證日期 |
| Handoff | 任務、分支、commit、測試結果、阻塞與下一步 |
| Git Sync | 顯示 diff、commit、pull/push、衝突處理；禁止靜默覆蓋 |
| AI Retrieval | 關鍵字/語意檢索、帶來源問答、跨專案知識關聯 |
| Agent API | 可選唯讀 MCP/API；寫入須明確授權 |
| Knowledge Graph | 專案、概念、決策與文件之間的可追溯關聯 |

## 3. 架構原則
- Markdown + Git 是可信資料來源；索引、快取與向量庫可重建。
- 本地優先，離線可讀寫；雲端同步與模型呼叫為可選。
- 筆記、索引、Agent 權限及 UI 解耦。
- 保留文件版本與引用位置；AI 產生的摘要不替代原始證據。
- 支援本地模型相容 API 與商用模型 Adapter，避免供應商鎖定。
- 不將產品 runtime 與 OneBridge 耦合；此倉只暫存企劃。

## 4. 預計獨立倉庫結構
```text
AI-Knowledge-Hub/
  README.md
  docs/
    architecture/
    decisions/
    roadmap/
  vault/
    inbox/
    projects/
    research/
    templates/
  schemas/
  adapters/
  tests/
```
私人筆記及實際研發紀錄須保存在私人儲存空間，不使用公開倉庫作為個人資料庫。上列為規劃結構，尚未建立。

## 5. 文件規格
每份筆記使用穩定 ID 與可驗證 metadata：title、project_id、type、status、created_at、updated_at、tags、source_refs。
決策須附 context、alternatives、decision、approval_status；交接須附 repo、branch、commit、verified_checks、blockers、next_action。
不得以推測替代已驗證的測試或 Git 狀態。索引需保留來源路徑與版本。

## 6. 開源候選（尚待審計）
| 候選 | 可能用途 |
|---|---|
| SiYuan / Joplin | 筆記資料模型與編輯工作流參考 |
| AFFiNE | 工作台與白板互動參考 |
| Khoj | AI 檢索與問答參考 |
| Qdrant | 可選向量索引 |
| Markmap | Markdown 心智圖 |
優先最小模組整合；實作前審查 LICENSE、商用條款、依賴、維護狀態、跨平台與資料可移植性。此表不構成已完成授權審計或 Fork 決策。

## 7. 分階段路線
| Phase | 交付 | Gate |
|---|---|---|
| 0 | 獨立私有倉、資料規格、開源審計 | 使用者批准架構與授權 |
| 1 | Markdown CRUD、專案索引、模板 | 離線讀寫、匯出、重啟後資料一致 |
| 2 | Git 同步與版本差異 | 衝突不丟資料、可回滾、禁止自動 force push |
| 3 | AI 檢索及來源引用 | 引用可定位、找不到答案則明示 |
| 4 | Agent API 與權限 | 唯讀預設、寫入須授權、操作可追蹤 |
| 5 | 知識圖譜及跨專案交接 | 可重建索引、跨專案權限隔離 |
| 6 | 桌面/Web 產品化 | 備份恢復、跨平台及安全驗收 |

## 8. MVP 驗收
建立、修改及匯出 Markdown；建立專案紀錄與 ADR；追蹤筆記變更及歷史；本地搜尋；備份恢復後內容一致；Agent 不得擅自寫入；Git 衝突不得造成資料遺失。
第一版不需要向量資料庫、複雜圖譜、自動發布或自主寫入。

## 9. 安全與商業方向
私人筆記、客戶資料、API keys、帳密、未公開 IP 禁止提交公開倉庫。索引須遵守原始文件權限，外部模型傳輸須經授權。商業化可評估個人本地版、團隊授權、企業私有部署；價格及市場需求尚未驗證。

## 10. 遷移與保護條件
- 目前只提交本企劃至 `docs/ai-knowledge-hub`。
- 不修改 OneBridge MAIN、不改產品程式、不新增 runtime 依賴、不自動合併。
- 待獨立私有倉建立及使用者批准後，複製本文件並核對內容，再決定是否移除暫存版本。
- 公開倉的分支及歷史也可能公開；刪除文件不能保證消除既有公開副本。

**目前狀態：企劃暫存；尚未開發、測試、選定開源基底或建立獨立倉庫。**
