# AGENTS.md — cmud-study-skills（公開技能正本）

本 repo 是讀書網站與考古題庫相關 **Agent Skills 的公開正本**。全站預設使用台灣繁體中文，專有名詞可在後方以括號附英文。

## 做什麼工作，讀哪個技能

| 工作 | 技能入口 |
|---|---|
| 做或更新刷題網站 | `skills/exam-quiz-site/SKILL.md` |
| 做或更新複習網站 | `skills/interactive-review-site/SKILL.md` |
| 做或更新認圖片（跑考、玻片圖譜）網站 | `skills/image-id-drill-site/SKILL.md` |
| 做或更新入口站（考前小窩） | `skills/study-hub-site/SKILL.md` |
| 考古題、國考題轉成題庫 JSON（只轉題目）、找重複、篩題、寫回答案與詳解 | `skills/question-bank/SKILL.md`（轉錄規則 `skills/question-bank/references/transcription-rules.md`） |
| 考卷轉成固定格式 Word | `skills/question-to-word/SKILL.md` |
| 決定網站或介面配色風格 | `skills/ui-color-styles/SKILL.md` |
| 收工、開工與交接紀錄 | `skills/session-wrap-up/SKILL.md` |
| 製作詳細解說講義 SG（Word／PDF） | `skills/lecture-review-notes/SKILL.md` |
| 照共筆模板做班級共筆（Word，每次先問用哪個模板） | `skills/class-shared-notes/SKILL.md` |
| 依今年大綱與講義比對歷屆共筆可用性（產出避雷比對表） | `skills/past-notes-audit/SKILL.md` |
| 依講義替考古題定參考答案、分章節、寫逐題詳解（寫回題庫或出 Word＋PDF） | `skills/question-explain/SKILL.md` |
| 逐章比對往年共筆與今年講義的內容差異 | `skills/course-notes-diff/SKILL.md` |

## 開發與維護規則

1. **公開 repo 不放私人內容**：不可放入講義、考古題原文、交接紀錄、`firebase-config.json`、任何密碼／token，或特定私人 repo 名稱。
2. **三個網站技能共用腳本**：`skills/exam-quiz-site/`、`skills/interactive-review-site/`、`skills/image-id-drill-site/` 與 `skills/question-to-word/`、`skills/question-bank/` 的 `scripts/pdf_figs.py` 五份逐字相同，改一份就複製到其他四份（`check_skills.py` 會比對）。`scripts/align_check.py` **不是**三份相同：刷題與認圖片的相同，複習網站那份多了外掛（addons）檢查，共通的部分三份一起改，不要整份互相覆蓋。
3. **共用轉錄規則與腳本**：`skills/question-bank/references/transcription-rules.md` 與 `skills/question-to-word/references/transcription-rules.md` 必須逐字相同；`skills/question-bank/scripts/validate_bank.py` 與 `skills/question-explain/scripts/validate_bank.py` 也要逐字相同。每個技能自帶需要的規則與腳本，不寫成要先讀另一個技能才能做。
4. **模板、提示詞、規範同代**：改了網站模板影響 `data.json` 寫法時，同一次更新 `references/schema.md` 與 `references/prompt.md`。
5. **產生通用模板版**：改了三個網站技能的模板、提示詞、規範、配色或腳本後，用 `tools/make_dist.py` 更新 `cld-study-site-templates-OSS`（其根目錄 `AGENTS.md`、自動檢查的原稿在 `tools/oss-AGENTS.md`、`tools/oss-check.yml`、`tools/oss_check.py`，授權檔用本 repo 的 `LICENSE`；`README.md` 直接在那邊改）。
6. **推送前先檢查**：在本機執行 `python3 tools/ci/check_skills.py .`，全數通過再推送。不要 `push --force` main、不要刪 main。
7. **PR 與合併流程**：一般修改（微調規則、修 bug、更新單一技能）一律走「開分支 → 本機通過 `check_skills.py` → 開 PR → 待 GitHub Actions 全數通過後，直接以 squash 合併進 `main` 並刪除分支」；僅在大型架構重寫或同時影響多個共用模板時，先保留 PR 待使用者審核後再合併。
8. **搭配私人總部使用時**：若專案另有 `github-sync` 或專屬總部 `AGENTS.md`，同步清單、學期 repo、題庫 repo 與 Firebase 設定路徑以該處為準。
9. **共享技能雙向同步（最新者勝）**：`skills/session-wrap-up/` 與 `skills/ui-color-styles/` 與 `mayshowgunsmore/ai-skills` 自動雙向同步（清單在 `tools/shared-skills.json`，腳本在 `tools/sync_shared_skills.py`）。兩邊每天各跑一次「同步共享技能」workflow，對方有較新版本就直接 commit 推上 `main`，不開 PR；兩邊都改過同一支技能時，比最後一次修改該技能的 commit 時間，較新的蓋過較舊的，commit 訊息寫出被蓋掉的 commit（`git show <commit>:skills/<名稱>/SKILL.md` 可找回）。同一支技能盡量只在一邊改，等同步過去再改下一次；內容保持通用、不寫死特定組織路徑。
