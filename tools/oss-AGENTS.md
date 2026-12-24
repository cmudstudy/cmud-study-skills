# AGENTS.md

給 AI 工具（Codex、Gemini CLI、Cursor、Claude Code 等）的說明：使用者把這個 repo 打開，是想用自己的講義、考古題做讀書網站。照下面做，不要改模板程式。

## 這個 repo 有什麼

三種網站，一個資料夾一種，結構相同：

| 資料夾 | 網站 |
|---|---|
| `exam-quiz-site/` | 刷題網站：考古題逐選項詳解、非選題單字卡、錯題本、記憶曲線 |
| `interactive-review-site/` | 複習網站：白話說明、原圖穿插、口訣、遮重點、每節測驗 |
| `image-id-drill-site/` | 認圖片網站：玻片／器械圖譜、認圖選擇題與單字卡、A4 列印 |

每個資料夾裡：

- `提示詞.md`：完整的工作說明與資料格式規範。**開工前先讀完這份，照它的問題清單一次問完使用者再動手。**
- `template.html`：網站模板，已含全部功能與版面。**不要修改。**
- `data-json規範.md`：資料格式（已包含在提示詞裡，方便單獨查）。
- `example-data.json`：範例資料，可先拿來組一次看看。
- `themes/`：現成配色（theme.css）。使用者想要的風格跟其中一個接近時可以直接用，也可以照提示詞「theme.css（風格）」一段自己寫一份。
- `scripts/`：`build.py` 組裝、`validate.py` 檢查、`align_check.py` 發布前對齊檢查、`pdf_figs.py` 從 PDF 取圖；複習網站另有 `coverage_check.py`（新資料清單涵蓋度檢查）。

## 做網站的流程

1. 問使用者要做哪一種網站，進到那個資料夾，讀 `提示詞.md`。
2. 照提示詞把該問的一次問完（科目、考試、風格、標題等），風格先整理成配色摘要給使用者確認。
3. 依使用者的講義、考古題寫 `data.json`（照 `data-json規範.md`）與 `theme.css`（或選 `themes/` 裡的一個）。不要自己編造教材沒有的內容；有自編的要標示並告訴使用者。
4. 組裝與檢查：

   ```bash
   cd exam-quiz-site            # 或另外兩個資料夾
   python3 scripts/build.py template.html data.json theme.css index.html
   ```

   `build.py` 會先跑 `validate.py`：❌ 錯誤就不輸出，要修 data.json；⚠️ 提醒照樣輸出，請使用者確認是不是故意的。要先試流程，把 `data.json` 換成 `example-data.json`、`theme.css` 換成 `themes/clean.css`。
   發布前跑對齊檢查（有 ❌ 表示模板被改過，要重新組裝）：

   ```bash
   python3 scripts/align_check.py index.html .
   ```
5. 網站有圖片時，圖片放在 `index.html` 旁的 `fig/` 資料夾（檔名規則見提示詞）。
6. 照提示詞「完成前檢查」實際打開網站點過一遍，回報題數、沒收的內容與原因、自編了哪些、測過與沒測到的部分。

## 注意

- 只寫 `data.json`、`theme.css` 與圖片；模板與腳本都不改。之後要修改網站，也是改 data.json 或 theme.css 再重新組裝。
- 這個 repo 只有模板，不含任何課程內容；講義、考古題請用使用者自己的，不要把它們加進這個 repo。
- 全站預設台灣繁體中文。
- 授權是 MIT（見 `LICENSE`）：可以自由使用、修改、散布，保留授權聲明即可。
- 這個 repo 的檔案由 `cmudstudy/cmud-study-skills` 的 `tools/make_dist.py` 自動產生，修改請自己複製一份再改。
