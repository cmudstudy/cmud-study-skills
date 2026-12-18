## 題庫 JSON 規範（question-bank/1）

題庫＝**每份考卷一個 JSON**＋每個科目（或國考類別）一個 `index.json`＋`images/` 圖片資料夾。題目與詳解放在同一個檔：建檔時詳解是 `null`，題目被篩進網站、寫好詳解後才寫回。所有文字用台灣繁體中文；題幹、選項照原卷原文，但明顯錯字改成正字、原字記在 `typo`（見 `transcription-rules.md`）。

`scripts/validate_bank.py` 檢查這份規範：❌ 錯誤要修好才能推；⚠️ 提醒確認是故意的就可以留著。

### 資料夾
```
question-bank/
├─ 校內/<科目代號>/            例 校內/pharm-b1/（科目代號照學期 repo README，去掉 -mid／-final 與學期）
│  ├─ index.json
│  ├─ papers/<考卷代碼>.json    例 papers/1141M.json
│  └─ images/<考卷代碼>/<題號>-<序>.jpg   例 images/1141M/12-1.jpg
└─ 國考/<類別>/                例 國考/牙醫一/、國考/牙醫二/
   ├─ index.json
   ├─ papers/<考卷代碼>.json    例 papers/N11411.json
   └─ images/<考卷代碼>/…
```

### 考卷代碼與題目 ID
- **校內**：學期代號四碼（學年三碼＋學期一碼，和網站、Word 標題用的學期代號相同）＋`M`（期中）／`F`（期末），例 `1141M`＝114 學年第 1 學期期中、`1122F`＝112 學年第 2 學期期末。年度不明的卷用 `UNK`＋`M`／`F`（`UNKF`），`year` 填 `"0000"`，推斷不出年度的依據寫進 `inferred`；同一科有第二份年度不明的同類卷時接序號（`UNKF2`）。同一科同一次考試有不同系的卷時，代碼後面加系別字母（`D` 牙醫、`P` 藥學…），例 `1141MD`，並在 index 的 `deptCodes` 說明。從既有網站抽出的卷**一律保留網站原本的代碼**。
- **國考**：`N`＋民國年三碼＋第幾次一碼＋第幾卷一碼，例 `N11411`＝114 年第 1 次第 1 卷。
- 代碼只能有英數，**不能含 `-`**。
- **題目 ID**＝`<考卷代碼>-<題號>`，例 `1141M-12`。非選題號以 `E` 開頭（`1141M-E1`）；一題拆成兩題時加 a／b（`1141M-5a`）。ID 也是網站作答紀錄的 key，**建好後永遠不改**。

### index.json
```json
{
 "schema": "question-bank-index/1",
 "kind": "school",
 "key": "pharm-b1",
 "name": "藥理學B1",
 "deptCodes": {},
 "chapters": {"L01": "Introduction(緒論)", "L02": "Pharmacokinetics(藥物動力學)"},
 "chaptersFrom": "1151 上課講義",
 "papers": [
  {"code": "1141M", "file": "papers/1141M.json", "year": "1141", "exam": "mid", "dept": "牙醫系",
   "count": 50, "explained": 12, "updated": "2026-12-05"}
 ],
 "topics": {}
}
```
| 欄位 | 說明 |
|---|---|
| kind | `school`（校內）或 `national`（國考） |
| key / name | 科目代號（國考填類別，例 `牙醫一`）與中文名 |
| deptCodes | 代碼加了系別字母時的對照，例 `{"D":"牙醫系"}`；沒有就 `{}` |
| chapters | 章節代號 → 章節名，照**最新一學期的上課講義**；題目的 `chapters` 只能用這裡的代號。國考可以先留 `{}`，要用在哪科時再標 |
| chaptersFrom | 這份章節表依據哪一份講義 |
| papers | 每份考卷一筆，`file` 是相對路徑；`count`、`explained` 由 `validate_bank.py --fix-index` 自動更新，不用手算 |
| topics | 觀念卡（格式同刷題網站的 `topics`），寫回詳解時一併存這裡，供下次重用 |

### 考卷檔 papers/<代碼>.json
```json
{
 "schema": "question-bank/1",
 "paper": {
  "code": "1141M", "kind": "school", "subject": "pharm-b1",
  "title": "CMU藥理學B1期中_1141_牙醫系",
  "year": "1141", "exam": "mid", "dept": "牙醫系",
  "raw": 50,
  "sources": ["1141藥理期中.pdf", "1141藥理期中詳解.docx"],
  "answerFrom": "卷末參考答案表；第 12、30 題依詳解",
  "inferred": ["學期：卷面沒寫，依檔名「1141」判斷"],
  "missing": {},
  "note": "",
  "created": "2026-12-05", "updated": "2026-12-05"
 },
 "groups": {},
 "questions": [ … ]
}
```
| 欄位 | 說明 |
|---|---|
| code | 考卷代碼，要等於檔名 |
| title | 和 question-to-word 的 Word 標題相同（`CMU科目期中或期末_學期_系名`）；國考寫「114年第1次專技高考牙醫師（一）卷一」這種考選部的名稱 |
| year | 校內：學期代號四碼（`1141`）；國考：`年-次`（`114-1`） |
| exam | `mid`／`final`／`national` |
| raw | 原卷題數（含非選題），不知道填 `null` |
| sources | 這份卷是從哪些檔案轉的（檔名就好） |
| answerFrom | 答案的依據，一句話 |
| inferred | 不是卷面直接印出來、推斷出來的考卷資訊，每條寫推斷結果與依據（規則見 `transcription-rules.md`） |
| missing | 原卷有、但這份 JSON 還沒有的題號 → 原因，例 `{"1141M-36":"網站未收錄（題目與選項不符），待用原卷補"}`。補齊後刪掉那一條 |
| groups | 共用題幹，見下 |

### questions（每題一筆，照原卷題號順序）
```json
{
 "id": "1141M-12", "no": "12", "type": "mc",
 "q": "題幹（錯字已改正）", "o": ["選項A", "選項B", "選項C", "選項D"],
 "a": ["C"], "multi": false, "ansFrom": "official",
 "img": [{"file": "1141M/12-1.jpg", "at": "stem", "desc": "肝臟切片 HE 染色", "how": "original"}],
 "group": null, "typo": [], "fill": [],
 "chapters": ["L03"], "mainChapter": "L03",
 "same": ["1132M-8"],
 "flag": null, "note": "",
 "expl": null
}
```
| 欄位 | 說明 |
|---|---|
| id / no | 題目 ID 與原卷題號（字串）；`id` 必須等於 `<code>-<no>` |
| type | `mc` 選擇題（含是非、配對、多選）、`written` 非選題（簡答、問答、填充、名詞解釋）；判斷方法見 `transcription-rules.md` |
| q | 題幹，照原卷原文、明顯錯字改成正字。題幹裡要放表格時，用連續的 `|a|b|c|` 行（第一列是表頭）：儲存格內換行寫 `<br>`，寫 `^` 表示和上一列同欄合併（直向合併）。`build_docx.py` 會排成真正的 Word 表格，`docx_to_bank.py` 讀得回同樣的寫法。 |
| o | 選項陣列（2–5 個），照原卷原文（錯字改正）、不含 (A) 這類標號；選項是圖時寫 `["見圖 A","見圖 B",…]`。`written` 不給 |
| a | 正解字母陣列（`["A"]`、多答案 `["A","B"]`）；沒有答案（X）或題目不完整（N）時給 `[]`。`written` 不給 |
| multi | 原卷標「複選／多選」才是 `true`（全選對才算對）；沒標的多答案題是 `false`（選到任一正解就算對） |
| ansFrom | `official` 參考答案表、`notes` 詳解共筆、`handwritten` 卷面手寫、`self` 自行判斷、`national` 考選部公告（含更正）、`none` 無解（X）、`missing` 題目不完整（N） |
| ans / kw | `written` 用：參考答案要點陣列（一點一句完整句子）與關鍵字；還沒有參考答案時 `ans` 給 `null` |
| img | 附圖清單（從 question-to-word 的 Word 取圖時，`how` 讀圖片的替代文字）：`file` 是 images/ 底下的相對路徑；`at` 放哪裡：`stem` 題幹、`options` 選項合成圖、`answer` 參考答案圖（翻卡後才看）；`desc` 一句描述；`how`：`original` 原始圖檔、`rendered` 連同標註依位置渲染、`cropped` 截圖裁切 |
| group | 共用題幹的題組 key（對到 `groups`），沒有就 `null` |
| typo | 原卷明顯錯字的紀錄：`[{"from":"Acetylchline","to":"Acetylcholine"}]`（`from` 原卷寫法、`to` 正字）。**題幹與選項已經寫正字**（2026-12-05 起），這裡只留紀錄；Word 最後一頁「原卷錯字」照它列，網站要提醒時寫進 `n` |
| fill | 缺漏補上的文字：`[{"text":"〔receptor〕","by":"1132 卷同題"}]`，題幹裡補的字用〔 〕括起來 |
| chapters / mainChapter | 這題屬於哪些章節（代號要在 index 的 `chapters`）；跨章節列多個，`mainChapter` 是主要那章。還沒標就 `[]` 與 `null` |
| same | 判定為**同一題**的其他題目 ID（考點與正解內容相同，判準見 `transcription-rules.md`）；兩邊都要互相列出。`find_dups.py` 只列候選，確認後才寫 |
| flag | 這題不能用的原因（例「題幹缺字無法還原」「題目與選項對不上」），可用就 `null`。有 flag 的題目照樣留在題庫，篩題時預設不收 |
| note | 其他說明（例「卷面手寫答案為 B，與參考答案不同」） |
| expl | 詳解層，見下；還沒寫是 `null` |

**非選題**只差在：`type:"written"`、沒有 `o`／`a`／`multi`，改用 `ans`、`kw`。

### expl（詳解層，篩進網站寫好詳解後寫回）
```json
"expl": {
 "e": ["…為什麼錯", "…", "正確：…（講義 p.12）", "…"],
 "k": {"白": "白話說明", "專": "專業術語版", "錯": "易錯點"},
 "t": ["injury"], "n": "", "as": "official",
 "by": "pharm-b1-final-quiz-1151", "at": "2026-12-05"
}
```
- `e`、`k`、`t`、`n`、`as` 和刷題網站 data.json 的同名欄位寫法完全相同（見 exam-quiz-site 的 `references/schema.md`）；選擇題的 `e` 數量＝選項數。
- `t` 的觀念卡存在 index.json 的 `topics`。
- `by`：寫這份詳解的網站資料夾名＋學期；`at`：寫回日期。
- 同一題被不同網站重寫詳解時，以**較新講義**寫的為準，直接覆蓋，舊版留在 git 歷史。

### groups（共用題幹）
```json
"groups": {"37-40": {"q": "37-40. 下列基因突變的機轉：", "o": ["Missense", "Nonsense", "Frameshift", "Silent"], "img": []}}
```
題組內每題的 `group` 寫 `"37-40"`，`q` 寫該小題自己的敘述，`o` 照抄共用選項（讓每題單獨拿出來也完整）。

### 圖片
- 能取原卷原始圖檔就取原圖（docx 的 `word/media`、PDF 內嵌圖），圖上疊了標號或箭頭才連同標註渲染，最後才截圖裁切（取法同 exam-quiz-site 題庫規則第 12 條，可用它的 `scripts/pdf_figs.py`）。
- 存檔前壓縮：寬度最多 1200px；照片類存 JPEG（品質 85），線條圖可存 PNG。**一張超過 500 KB 會 ⚠️，超過 2 MB 會 ❌**。
- 檔名 `images/<考卷代碼>/<題號>-<序>.<副檔名>`，序從 1 開始。
