# cmud-study-skills

給 AI Agent（Claude、Antigravity、Codex、Cursor、Gemini CLI 等）使用的讀書網站與考古題庫 **Agent Skills 正本庫**。

> 想用網頁版 Claude 直接「下載模板＋複製提示詞」（不需要安裝 Skill）的同學，請改看通用模板版：[cmudstudy/cld-study-site-templates-OSS](https://github.com/cmudstudy/cld-study-site-templates-OSS)。

## 收錄技能（`skills/`）

| 技能資料夾 | 用途 |
|---|---|
| `skills/exam-quiz-site/` | 考古題刷題網站（逐選項詳解、非選單字卡、觀念卡、錯題本、記憶曲線） |
| `skills/interactive-review-site/` | 互動式複習網站（白話整理、原圖穿插、口訣、遮重點、每節小測驗） |
| `skills/image-id-drill-site/` | 認圖片／跑考網站（玻片與器械圖譜、認圖選擇題與單字卡、A4 列印） |
| `skills/study-hub-site/` | 讀書網站入口站／考前小窩（各科圖卡、期中期末連結、考試倒數、教學面板） |
| `skills/question-bank/` | 考古題與國考題庫 JSON（只轉題目建檔、去重、檢查、篩題給網站或寫詳解、答案與詳解寫回） |
| `skills/question-to-word/` | 考卷照片／PDF 轉固定排版 Word（`.docx`），可直接交給 `question-bank` 建庫 |
| `skills/ui-color-styles/` | 介面配色風格庫（含淺／深色 token、元件規範與收藏流程） |
| `skills/session-wrap-up/` | 跨對話收工／開工交接流程（支援本機記憶與 GitHub 正本交接） |
| `skills/lecture-review-notes/` | 詳細解說講義 SG（逐頁詳解、原圖、★☆ 優先記號、自繪圖、Word／PDF 同步產出） |
| `skills/class-shared-notes/` | 班級共筆：每次先選共筆模板，照模板的層級、文字方塊與標記排成 Word（內建牙醫系通用版，可再收新模板） |
| `skills/past-notes-audit/` | 歷屆共筆可用性比對（依今年大綱與講義掃描教師、殘缺、術語覆蓋率與跨屆相似度，產出避雷比對表） |
| `skills/question-explain/` | 考古題逐題詳解：依今年講義定參考答案、分章節、寫詳解（題號代碼、答案、各選項詳解、出處、本題需知道、考古重複），寫回題庫或出 Word＋PDF |
| `skills/course-notes-diff/` | 往年共筆與今年講義逐章內容比對（講義新增、共筆多出、內容不一致、共筆錯誤） |

## 使用方式

- **AI Agent 工具（Antigravity、Claude Code、Codex、Cursor、Gemini CLI）**：直接將本 repo 掛載或安裝 `skills/<技能名>/`，AI 會自動讀取 `AGENTS.md` 與各技能的 `SKILL.md`。
- **網頁版 Claude 帳號技能**：將單一技能資料夾（如 `skills/exam-quiz-site/`）打包成 `.skill`（zip）上傳，或依各技能 `SKILL.md` 使用。
- **手動組裝網站**：
  ```bash
  # 檢查資料與組裝網站（以刷題網站為例）
  python3 skills/exam-quiz-site/scripts/validate.py data.json
  python3 skills/exam-quiz-site/scripts/build.py \
    skills/exam-quiz-site/assets/template.html data.json \
    skills/exam-quiz-site/assets/themes/clean.css out.html \
    --prompt skills/exam-quiz-site/references/prompt.md
  ```
  - 可選 `--firebase <設定檔.json>`（或設環境變數 `FIREBASE_CONFIG`）啟用 GitHub Pages 版 Google 登入雲端同步；未提供時預設離線／本機儲存。

## 維護與檢查

```bash
# 本機自動檢查（語法、範例驗證與組裝、對齊、公開版產出、防私人資訊洩漏）
python3 tools/ci/check_skills.py .

# 產生一般同學用的公開通用模板（cld-study-site-templates-OSS）
python3 tools/make_dist.py . ../cld-study-site-templates-OSS
```

本 repo 僅包含通用技能、模板與範例資料，不含任何課程講義、考題內容或私人帳號設定。
