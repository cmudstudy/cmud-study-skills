# AGENTS.md — 題庫（question-bank）

這是考古題與國考題的**題庫 JSON**（私人 repo）。規則不寫在這裡，請到公開技能庫 `cmudstudy/cmud-study-skills` 讀：

- 題庫技能：`skills/question-bank/SKILL.md`
- JSON 規範：`skills/question-bank/references/schema.md`
- 題目怎麼抄、答案怎麼定：`skills/question-bank/references/transcription-rules.md`
- GitHub 操作：若有搭配 `github-sync` 技能，照其「同步清單：題庫」

要點：
1. 一份考卷一個 JSON（`<科目>/papers/<考卷代碼>.json`），考卷代碼含系別字母（例 `1151FD`、`ND11413`），題目 ID＝考卷代碼-題號。改代碼只能用 `rename_codes.py`（會在 index.json 的 `aliases` 記舊代碼）；已發布網站的作答紀錄用舊 ID、網站不改，寫回時靠 `aliases` 與 `網站對照/` 轉換。
2. 推之前跑 `python3 .github/scripts/validate_bank.py . --fix-index`，有 ❌ 先修好。
3. 只放考題、答案、詳解與題目附圖；講義、共筆等教材原檔不放。
4. 不要 `push --force` main、不要刪 main。
