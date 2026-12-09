# 題庫（question-bank）

考古題與國考題的題庫 JSON，不分學期，可以一直往上加。做刷題網站時從這裡依章節篩題，網站寫好的詳解再寫回來。

| 資料夾 | 放什麼 |
|---|---|
| `校內/<科目代號>/` | 校內期中、期末考古題，例 `校內/pharm-b1/` |
| `國考/<類別>/` | 國考題，例 `國考/牙醫一/` |

每個科目資料夾：`index.json`（考卷清單、章節表、觀念卡）、`papers/<考卷代碼>.json`（一份考卷一個檔）、`images/<考卷代碼>/`（題目附圖）。

規範與做法在 `cmudstudy/cmud-study-skills` 的 `skills/question-bank/`。

## 收錄情形

（由 `validate_bank.py --fix-index` 自動產生，不要手改）

還沒有任何科目。
