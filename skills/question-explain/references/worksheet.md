# 詳解工作檔（question-explain/1）

`explain_tool.py sheet` 產生、逐題填好後給 `check`、`writeback`、`doc` 用。一份工作檔可以放一份或多份考卷（通常一份卷做一份共筆）。範例：`references/example-sheet.json`。

## 最外層
| 欄位 | 說明 |
|---|---|
| format | 固定 `question-explain/1` |
| mode | `full` 參考答案＋詳解、`answer` 只寫參考答案（開工時問的） |
| title | 共筆標題＝Word／PDF 檔名：`CMU<科目><期中或期末>_詳解_<學年學期>_<系所>`，例 `CMU藥理B1期中_詳解_11401_牙醫系`。sheet 會先推一個，不對就改 |
| author / date | 作者、日期（Word 第二行 `日期 · 作者`） |
| subjectName | 科目名（課程全名，例 藥理B1） |
| lectureSem | 依據的講義是哪一學期（四碼，例 1151）；寫回題庫時 `expl.by` 預設 `question-explain-<lectureSem>` |
| lectures | 講義代號表 `{"L01":"Introduction(緒論)", …}`，**照今年講義**；題目的 `chapters` 只能用這裡的代號。`sheet --map` 會從章節題目對照表帶進來；還沒有表就自己填 |
| lecturesFrom | 章節表依據哪份講義（例「1151 上課講義」） |
| codeNames | 考卷代碼 → 共筆代號的特例（通常不用填，見下面「代號」） |
| pastPapers | 考古代號表要多列的考卷：`{"1131MD":"CMU藥理期中_1131_牙醫系"}`；本卷與詳解裡引用到的考卷會自動列 |
| notes | 「特別注意」，一條一句，例「和舊考古同題但選項順序不同，背藥名不要背字母」 |
| sources | sheet 自動填：題目從哪來（`kind` 是 `bank` 題庫科目資料夾或 `paper` 考卷 JSON）、圖片在哪 |
| papers | sheet 自動填：每份考卷的資訊（題庫考卷 JSON 的 `paper`，加上 `groups` 題組）。`answerFrom`、`inferred`、`sources`、`missing`、`note` 會印進 Word 的「考卷說明」 |
| questions | 每題一筆，見下 |

## 每一題
題目欄位照題庫考卷 JSON 抄過來（`id`、`no`、`type`、`q`、`o`、`a`、`multi`、`ansFrom`、`ans`、`kw`、`img`、`group`、`typo`、`fill`、`flag`、`note`、`same`、`chapters`、`mainChapter`），多一個 `paper`（考卷代碼）與 `x`（這次寫的東西）。

**要改的題目欄位只有三組**，其他照原樣不要動（題目文字的錯要回題庫改）：
- **答案**：選擇題 `a`（字母陣列，多答案 `["A","C"]`）、非選題 `ans`（要點陣列，一點一句完整句子）與 `kw`（關鍵字）。`ansFrom` 照實寫：原本就有答案的不動；這次依講義定的寫 `self`，並在 `x.why` 寫依據。此題無解寫 `a: []`、`ansFrom: "none"`。
- **章節**：`chapters`（跨章節列多個）與 `mainChapter`（主要那章），代號要在 `lectures`。範圍外的題目也標最接近的章節，標不出來就留 `[]`／`null`。章節**不寫進題庫**，`writeback --map` 寫進章節題目對照表（範圍外的列進表的「範圍外」）。
- 除此之外不改題目。

### x（這次寫的）
| 欄位 | 說明 |
|---|---|
| ansWas | sheet 自動填，題目原本的 `ansFrom`；`pending`（原本沒答案）的題目，定答案時一定要寫 `why` |
| inRange | 這題考點今年有沒有教；`false` 的放在 Word 最後的「（範圍外）」區塊，仍附詳解 |
| why | 答案依據：自行判斷（`self`）的題目必寫，一句話寫講義哪裡、為什麼選它；和原答案不同時寫清楚差在哪 |
| opts | **選擇題詳解**，一個選項一條、數量＝選項數，只寫原因（不用寫「對。」「錯。」，Word 會依答案自動加；寫了也會被去掉）。專有名詞寫「英文(中文)」 |
| body | **非選題詳解**，一段一個字串 |
| src | 出處：`L03 Pharmacokinetics p.12–14`（p. 是講義投影片頁碼） |
| need | 本題需知道：2–4 句，這題背後要記的觀念、口訣 |
| confuse | 易混淆點（可省）；Word 接在「本題需知道」後面，寫回題庫進 `expl.k.錯` |
| point | 考點，幾個字（附錄表用） |
| dup | 考古重複：`{"same":["1132MD-4"],"concept":[{"id":"1131MD-7","diff":"差在哪"}]}`。`same` 相同題（考點與正解內容相同，選項順序可不同），`concept` 同觀念（考同一觀念但問法或正解不同）。ID 用題庫的題目 ID，Word 會換成共筆代號 |
| n | 附註（可省），Word 印在題目最後，寫回進 `expl.n` |
| topics | 觀念卡 key（可省，題庫 index.json 的 `topics` 有的才會寫回） |

`mode: "answer"` 只要填答案、`why`（自行判斷時）與章節；`opts`、`body`、`src`、`need`、`dup` 可以空著。

## 代號（Word 裡的題號與考古代號）
系級＋學年學期＋中／末＋「-」＋兩位數題號，從考卷代碼自動換：
- `1141MD-5` → `牙醫11401中-05`；`1132FC-23` → `中乙11302末-23`；醫學系 `M` → `醫學`，中醫甲 `J` → `中甲`。
- 國考與換不出來的照原代碼（例 `ND11413-05`）。要換成別的寫法時在 `codeNames` 寫 `{"ND11413":"牙醫國考114-1(三)"}`。

## 寫回題庫的對應（mode full）
寫回時 `L03` 這類代號會照 `lectures` 換成講義名稱（「Pharmacokinetics」p.12），所以 `lectures` 每個代號都要有名稱。

| 工作檔 | 題庫 `expl` |
|---|---|
| `x.opts` | `e`：逐選項，正解那條前面加「正確：」，後面接（出處） |
| `x.body`＋`x.src` | `e`（非選題）：每段一條，最後一條「出處：…」 |
| `x.need` / `x.confuse` | `k.白` / `k.錯` |
| `x.topics` | `t` |
| `x.n`＋`x.dup.concept` | `n`（同觀念寫成「同觀念：代號（差在哪）」） |
| `ansFrom` | `as` |
| — | `by`＝`question-explain-<lectureSem>`、`at`＝今天 |

題庫答案已經有、但工作檔判斷不同時：題庫答案不改，`expl.n` 開頭寫「⚠️ 依講義判斷答案為 …（題庫答案 …）」，回報列進待確認。
