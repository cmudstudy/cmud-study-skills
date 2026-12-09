# AGENTS.md — 題庫（question-bank）

這是考古題與國考題的**題庫 JSON**（私人 repo）。規則不寫在這裡，請到公開技能庫 `cmudstudy/cmud-study-skills` 讀：

- 題庫技能：`skills/question-bank/SKILL.md`
- JSON 規範：`skills/question-bank/references/schema.md`
- 題目怎麼抄、答案怎麼定：`skills/question-bank/references/transcription-rules.md`
- GitHub 操作：若有搭配 `github-sync` 技能，照其「同步清單：題庫」

要點：
1. 一份考卷一個 JSON（`<科目>/papers/<考卷代碼>.json`），題目 ID＝考卷代碼-題號，建好後永遠不改（網站作答紀錄靠它）。
2. 推之前跑 `python3 .github/scripts/validate_bank.py . --fix-index`，有 ❌ 先修好。
3. 只放考題、答案、詳解與題目附圖；講義、共筆等教材原檔不放。
4. 不要 `push --force` main、不要刪 main。
