# AGENTS.md — cmud-study-skills（公開技能正本）

本 repo 是讀書網站與考古題庫相關 **Agent Skills 的公開正本**。全站預設使用台灣繁體中文，專有名詞可在後方以括號附英文。

## 做什麼工作，讀哪個技能

| 工作 | 技能入口 |
|---|---|
| 做或更新刷題網站 | `skills/exam-quiz-site/SKILL.md` |
| 做或更新複習網站 | `skills/interactive-review-site/SKILL.md` |
| 做或更新認圖片（跑考、玻片圖譜）網站 | `skills/image-id-drill-site/SKILL.md` |
| 做或更新入口站（考前小窩） | `skills/study-hub-site/SKILL.md` |
| 考古題、國考題建成題庫 JSON、篩題、寫回詳解 | `skills/question-bank/SKILL.md`（轉錄規則 `skills/question-bank/references/transcription-rules.md`） |
| 考卷轉成固定格式 Word | `skills/question-to-word/SKILL.md` |
| 決定網站或介面配色風格 | `skills/ui-color-styles/SKILL.md` |
| 收工、開工與交接紀錄 | `skills/session-wrap-up/SKILL.md` |
| 製作共筆／詳細解說講義 SG（Word／PDF） | `skills/lecture-review-notes/SKILL.md` |
| 依今年大綱與講義比對歷屆共筆可用性（產出避雷比對表） | `skills/past-notes-audit/SKILL.md` |
| 把考古題做成逐題詳解共筆 | `skills/exam-explanation-notes/SKILL.md` |
| 逐章比對往年共筆與今年講義的內容差異 | `skills/course-notes-diff/SKILL.md` |

## 開發與維護規則

1. **公開 repo 不放私人內容**：不可放入講義、考古題原文、交接紀錄、`firebase-config.json`、任何密碼／token，或特定私人 repo 名稱。
2. **三個網站技能共用腳本**：`skills/exam-quiz-site/`、`skills/interactive-review-site/`、`skills/image-id-drill-site/` 的 `scripts/align_check.py` 與 `scripts/pdf_figs.py` 內容一致，改其中一份時三份同步改；`skills/question-to-word/scripts/pdf_figs.py` 也要和它們逐字相同（`check_skills.py` 會比對）。
3. **共用轉錄規則**：`skills/question-bank/references/transcription-rules.md` 與 `skills/question-to-word/references/transcription-rules.md` 必須逐字相同。
4. **模板、提示詞、規範同代**：改了網站模板影響 `data.json` 寫法時，同一次更新 `references/schema.md` 與 `references/prompt.md`。
5. **產生通用模板版**：改了三個網站技能的模板、提示詞、規範、配色或腳本後，用 `tools/make_dist.py` 更新 `cld-study-site-templates-OSS`（其根目錄 `AGENTS.md` 原稿在 `tools/oss-AGENTS.md`）。
6. **推送前先檢查**：在本機執行 `python3 tools/ci/check_skills.py .`，全數通過再推送。不要 `push --force` main、不要刪 main。
7. **PR 與合併流程**：一般修改（微調規則、修 bug、更新單一技能）一律走「開分支 → 本機通過 `check_skills.py` → 開 PR → 待 GitHub Actions 全數通過後，直接以 squash 合併進 `main` 並刪除分支」；僅在大型架構重寫或同時影響多個共用模板時，先保留 PR 待使用者審核後再合併。
8. **搭配私人總部使用時**：若專案另有 `github-sync` 或專屬總部 `AGENTS.md`，同步清單、學期 repo、題庫 repo 與 Firebase 設定路徑以該處為準。
9. **共享技能雙向同步**：`skills/session-wrap-up/` 與 `skills/ui-color-styles/` 與 `mayshowgunsmore/ai-skills` 採 3-way hash 雙向同步（清單在 `tools/shared-skills.json`，腳本在 `tools/sync_shared_skills.py`）。修改這兩支技能前先確認沒有未合併的 Sync PR，且內容保持通用、不寫死特定組織路徑；合併進 `main` 後由另一邊排程或手動執行 workflow 開 Sync PR 同步。
