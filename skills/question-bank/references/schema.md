## 題庫 JSON 規範（question-bank/1）

題庫＝**每份考卷一個 JSON**＋每個科目（或國考類別）一個 `index.json`＋`images/` 圖片資料夾。題目與詳解放在同一個檔：建檔時詳解是 `null`，之後由 `question-explain` 寫好寫回。**題庫不標章節**（2026-12-23 起），章節記在另外的章節題目對照表（見 SKILL.md）。所有文字用台灣繁體中文；題幹、選項照原卷原文，但明顯錯字改成正字、原字記在 `typo`（見 `transcription-rules.md`）。

`scripts/validate_bank.py` 檢查這份規範：❌ 錯誤要修好才能推；⚠️ 提醒確認是故意的就可以留著。

### 資料夾
```
question-bank/
├─ 校內/<科目代號>/            例 校內/pharm-b1/（科目代號照學期 repo README，去掉 -mid／-final 與學期）
│  ├─ index.json
│  ├─ papers/<考卷代碼>.json    例 papers/1141MD.json
│  └─ images/<考卷代碼>/<題號>-<序>.jpg   例 images/1141MD/12-1.jpg
└─ 國考/<類別>/                例 國考/牙醫一/、國考/牙醫二/
   ├─ index.json
   ├─ papers/<考卷代碼>.json    例 papers/ND11411.json
   └─ images/<考卷代碼>/…
網站對照/<網站資料夾名-學期>.json   已發布網站的出處 → 題庫題目 ID（光看代碼對不出來時才要，見最後一節）
```

### 考卷代碼與題目 ID
- **系別字母**（2026-12-20 定案）：牙醫 `D`、中醫乙（含學士後中醫）`C`、醫學 `M`；中醫甲通常和醫學系同卷，同卷時也用 `M`，**中醫甲單獨一份卷用 `J`**；**看不出是哪一系的卷用 `U`**（2026-12-23，和國考 `NU` 同一做法：`dept` 寫「系別不明」、線索寫進 `inferred`，查清楚再用 `rename_codes.py` 改成正確字母；怎麼判見 SKILL.md「系別不明的校內卷怎麼判」：先和同科中醫系考古比對，同一份卷判中醫甲，不是就暫判牙醫 `D`，代碼撞到另一份卷時維持 `U` 問使用者）。只寫「中醫系」看不出甲乙時當中醫乙（`C`）。
- **校內**：學期代號四碼（學年三碼＋學期一碼，和網站、Word 標題用的學期代號相同）＋`M`（期中）／`F`（期末）＋系別字母，例 `1141MD`＝114 學年第 1 學期牙醫系期中、`1142FC`＝114 學年第 2 學期中醫乙期末、`1122FM`＝112 學年第 2 學期醫學系期末。年度不明的卷用 `UNK`＋`M`／`F`＋系別字母（`UNKFD`），`year` 填 `"0000"`，推斷不出年度的依據寫進 `inferred`；同一科有第二份年度不明的同類卷時接序號（`UNKFD2`）。
- **幾系同一份卷**：照 **牙醫 > 中醫乙 > 醫學** 的順序取一個系命名（有牙醫系就用 `D`，沒有牙醫但有中醫乙就用 `C`，有醫學系就用 `M`）；`paper.dept` 寫命名的那系，同卷的其他系寫 `paper.deptAlso`（例中醫甲和醫學系同卷 → 代碼 `M`、`dept` 醫學系、`deptAlso` `["中醫甲"]`；中醫乙和學士後中醫同卷 → `C`、`deptAlso` `["後中"]`）。只有中醫甲單獨一份卷時代碼用 `J`、`dept` 寫中醫甲。
- **國考**：`N`＋系別字母＋民國年三碼＋第幾次一碼＋第幾卷一碼，例 `ND11411`＝牙醫師 114 年第 1 次第 1 卷；醫學系國考用 `NM`、中醫用 `NC`；**看不出是哪一系的國考用 `NU`**（方便以後追蹤，查清楚再用 `rename_codes.py` 改成正確字母）。牙醫國考的卷別碼就是牙醫學（一）～（六）。
- 代碼只能有英數，**不能含 `-`**。
- **改代碼**：用 `scripts/rename_codes.py`，檔名、圖片資料夾、題目 ID、`same`、文字裡提到的代碼一起改，並在 index.json 的 `aliases` 記 `{"舊代碼": "新代碼"}`（已發布網站的作答紀錄還是舊 ID，寫回時靠它轉換）。從既有網站抽出的卷先照網站代碼抽，再用它改成現行代碼。
- **題目 ID**＝`<考卷代碼>-<題號>`，例 `1141MD-12`。非選題號以 `E` 開頭（`1141MD-E1`）；一題拆成兩題時加 a／b（`1141MD-5a`）。網站發布時把題目 ID 當作答紀錄的 key，**網站上的 ID 發布後永遠不改**；題庫改代碼只能用 `rename_codes.py`（會留 `aliases`），不要手改。

### index.json
```json
{
 "schema": "question-bank-index/1",
 "kind": "school",
 "key": "pharm-b1",
 "name": "藥理學B1",
 "deptCodes": {"D": "牙醫系"},
 "aliases": {},
 "chapters": {},
 "chaptersFrom": "",
 "papers": [
  {"code": "1141MD", "file": "papers/1141MD.json", "year": "1141", "exam": "mid", "dept": "牙醫系",
   "count": 50, "explained": 12, "updated": "2026-12-05"}
 ],
 "topics": {}
}
```
| 欄位 | 說明 |
|---|---|
| kind | `school`（校內）或 `national`（國考） |
| key / name | 科目代號（國考填類別，例 `牙醫一`）與中文名 |
| deptCodes | 這科用到的系別字母對照，例 `{"D":"牙醫系","C":"中醫乙（含後中）"}`；`papers/` 用到的字母都要有（少了會 ⚠️） |
| aliases | 改過名的考卷：`{"舊代碼": "新代碼"}`，由 `rename_codes.py` 自動寫，不要手改；`query_bank.py` 寫回、`--keep-ids` 時用它把網站的舊出處轉成題庫 ID。沒改過名就 `{}` |
| chapters / chaptersFrom | 舊欄位，固定 `{}` 與 `""`（有值會 ❌）；章節表寫在章節題目對照表 |
| papers | 每份考卷一筆，`file` 是相對路徑；`count`、`explained` 由 `validate_bank.py --fix-index` 自動更新，不用手算 |
| topics | 觀念卡（格式同刷題網站的 `topics`），寫回詳解時一併存這裡，供下次重用 |

### 考卷檔 papers/<代碼>.json
```json
{
 "schema": "question-bank/1",
 "paper": {
  "code": "1141MD", "kind": "school", "subject": "pharm-b1",
  "title": "CMU藥理學B1期中_1141_牙醫系",
  "year": "1141", "exam": "mid", "dept": "牙醫系", "deptAlso": [],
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
| dept | 系名（卷面寫的，例牙醫系、中醫乙、中醫甲、醫學系）；幾系同卷時寫命名的那系 |
| deptAlso | 同卷一起考的其他系，例 `["中醫甲"]`；只有一系時 `[]` 或省略 |
| raw | 原卷題數（含非選題），不知道填 `null` |
| sources | 這份卷是從哪些檔案轉的（檔名就好） |
| answerFrom | 答案的依據，一句話 |
| inferred | 不是卷面直接印出來、推斷出來的考卷資訊，每條寫推斷結果與依據（規則見 `transcription-rules.md`） |
| missing | 原卷有、但這份 JSON 還沒有的題號（題幹也遺失；只有題幹、選項遺失的照收成題目，見 `flag` 缺選項）→ 原因，例 `{"1141MD-36":"網站未收錄（題目與選項不符），待用原卷補"}`。補齊後刪掉那一條 |
| groups | 共用題幹，見下 |

### questions（每題一筆，照原卷題號順序）
```json
{
 "id": "1141MD-12", "no": "12", "type": "mc",
 "q": "題幹（錯字已改正）", "o": ["選項A", "選項B", "選項C", "選項D"],
 "a": ["C"], "multi": false, "ansFrom": "official",
 "img": [{"file": "1141MD/12-1.jpg", "at": "stem", "desc": "肝臟切片 HE 染色", "how": "original"}],
 "group": null, "typo": [], "fill": [],
 "chapters": [], "mainChapter": null,
 "same": ["1132MD-8"],
 "flag": null, "note": "",
 "expl": null
}
```
| 欄位 | 說明 |
|---|---|
| id / no | 題目 ID 與原卷題號（字串）；`id` 必須等於 `<code>-<no>` |
| type | `mc` 選擇題（含是非、配對、多選）、`written` 非選題（簡答、問答、填充、名詞解釋）；判斷方法見 `transcription-rules.md` |
| q | 題幹，照原卷原文、明顯錯字改成正字。題幹裡要放表格時，用連續的 `|a|b|c|` 行（第一列是表頭）：儲存格內換行寫 `<br>`，寫 `^` 表示和上一列同欄合併（直向合併）。`build_docx.py` 會排成真正的 Word 表格，`docx_to_bank.py` 讀得回同樣的寫法。 |
| o | 選項陣列（2–5 個），照原卷原文（錯字改正）、不含 (A) 這類標號；選項是圖時寫 `["見圖 A","見圖 B",…]`。缺選項的題目（見 `flag`）選項全遺失給 `[]`，只剩部分照收剩下的。`written` 不給 |
| a | 正解字母陣列（`["A"]`、多答案 `["A","B"]`）；沒有答案（X）、題目不完整（N）或還沒有答案來源（`pending`）時給 `[]`。`written` 不給 |
| multi | 原卷標「複選／多選」才是 `true`（全選對才算對）；沒標的多答案題是 `false`（選到任一正解就算對） |
| ansFrom | `official` 參考答案表、`notes` 詳解共筆、`handwritten` 卷面手寫、`self` 自行判斷（依講義定的答案，轉題時不用）、`national` 考選部公告（含更正）、`none` 無解（X）、`missing` 題目不完整（N）、`pending` 待定：轉題時沒有任何答案來源，答案留空等各科依講義定（選擇題 `a: []`、非選題 `ans: null`；Word 答案寫 `?`） |
| ans / kw | `written` 用：參考答案要點陣列（一點一句完整句子）與關鍵字；還沒有參考答案時 `ans` 給 `null` |
| img | 附圖清單（從 question-to-word 的 Word 取圖時，`how` 讀圖片的替代文字）：`file` 是 images/ 底下的相對路徑；`at` 放哪裡：`stem` 題幹、`options` 選項合成圖、`answer` 參考答案圖（翻卡後才看）；`desc` 一句描述；`how`：`original` 原始圖檔、`rendered` 連同標註依位置渲染、`cropped` 截圖裁切 |
| group | 共用題幹的題組 key（對到 `groups`），沒有就 `null` |
| typo | 原卷明顯錯字的紀錄：`[{"from":"Acetylchline","to":"Acetylcholine"}]`（`from` 原卷寫法、`to` 正字）。**題幹與選項已經寫正字**（2026-12-05 起），這裡只留紀錄；Word 最後一頁「原卷錯字」照它列，網站要提醒時寫進 `n` |
| fill | 缺漏補上的文字（補字的說明）：`[{"text":"receptor","by":"1132 卷同題"}]`。題幹與選項直接放補上的字、**不加〔 〕**（2026-12-22 起），`text` 要找得到；網站要提醒時寫進 `n`。舊資料的 `text` 與題幹還帶〔 〕，照舊能讀 |
| chapters / mainChapter | 舊欄位，**固定 `[]` 與 `null`**（有值會 ❌）。這題屬於哪些章節寫在章節題目對照表，代號跟著當年講義走 |
| same | 判定為**同一題**的其他題目 ID（考點與正解內容相同，判準見 `transcription-rules.md`）；兩邊都要互相列出。`find_dups.py` 只列候選，確認後才寫 |
| flag | 這題不能用的原因（例「題幹缺字無法還原」「題目與選項對不上」），可用就 `null`。有 flag 的題目照樣留在題庫，篩題時預設不收。**缺選項標記**（2026-12-22）：原卷有題幹、但選項遺失（缺頁、原檔沒有選項），題目照收、不放 `paper.missing`，`flag` 以「缺選項：」開頭寫原因（例「缺選項：原卷第 2 頁缺頁，只有題幹」），`a: []`、`ansFrom: "missing"`。網站建置時依這個開頭判斷：不放進作答，只把題幹寫進網站的 `excluded` 當參考（`query_bank.py to-site` 列在 `noOptions`） |
| note | 說明（例「卷面手寫答案為 B，與參考答案不同」）。和別份卷題幹、選項都相同但答案不同，而且確認過本來就不同時，寫「同題不同答案：原因」（檢查就不再提醒）。**有 `typo` 或 `fill` 的題目一定要寫**（2026-12-23 起）：「改字：C 選項原卷印「Muscarnic」，改為「Muscarinic」。」「補字：D 選項補上「…」，依據 1142FC-11 同題。」以「改字：」「補字：」開頭、句號結尾，排 Word 時才不會和「原卷錯字」「原卷缺漏」重複列 |
| expl | 詳解層，見下；還沒寫是 `null` |

**非選題**只差在：`type:"written"`、沒有 `o`／`a`／`multi`，改用 `ans`、`kw`。

### expl（詳解層，`question-explain` 寫好後寫回）
```json
"expl": {
 "e": ["…為什麼錯", "…", "正確：…（講義 p.12）", "…"],
 "k": {"白": "白話說明", "專": "專業術語版", "錯": "易錯點"},
 "t": ["injury"], "n": "", "as": "official",
 "by": "pharm-b1-final-quiz-1151", "at": "2026-12-05"
}
```
- `e`、`k`、`t`、`n`、`as` 和刷題網站 data.json 的同名欄位寫法相同：
  - `e`：選擇題是逐選項詳解，數量＝選項數，正解那一條以「正確：」開頭；非選題是整體詳解，一段一個字串、數量不限。專有名詞寫成「英文(中文)」。
  - `k`：可省，核心觀念，只認三個 key：`白`（白話）、`專`（專業術語）、`錯`（易錯）。
  - `t`：可省，相關觀念卡 key 陣列。
  - `n`：可省，附註；以「⚠️」開頭表示依講義改了答案。
  - `as`：答案來源，寫成 `ansFrom` 的值（`official`、`notes`、`self`…）。
- 文字裡提到講義時寫講義名稱與頁碼（「抗細菌藥物」p.12），**不寫 L12 這種代號**（2026-12-23 起，有寫會 ⚠️）；`note`、`ans`、觀念卡也一樣。
- `t` 的觀念卡存在 index.json 的 `topics`。
- `by`：寫這份詳解的人是誰——`question-explain` 寫的寫 `question-explain-<講義學期>`（例 `question-explain-1151`）；使用者要求從網站收回來的寫網站資料夾名＋學期（例 `pharm-b1-final-quiz-1151`）。`at`：寫回日期。
- 同一題重寫詳解時，以**較新講義**寫的為準，直接覆蓋，舊版留在 git 歷史。

### groups（共用題幹）
```json
"groups": {"37-40": {"q": "37-40. 下列基因突變的機轉：", "o": ["Missense", "Nonsense", "Frameshift", "Silent"], "img": []}}
```
題組內每題的 `group` 寫 `"37-40"`，`q` 寫該小題自己的敘述，`o` 照抄共用選項（讓每題單獨拿出來也完整）。

### 圖片
- 能取原卷原始圖檔就取原圖（docx 的 `word/media`、PDF 內嵌圖），圖上疊了標號或箭頭才連同標註渲染，最後才截圖裁切（取法同 exam-quiz-site 題庫規則第 12 條，可用它的 `scripts/pdf_figs.py`）。
- 存檔前壓縮：寬度最多 1200px；照片類存 JPEG（品質 85），線條圖可存 PNG。**一張超過 500 KB 會 ⚠️，超過 2 MB 會 ❌**。
- 檔名 `images/<考卷代碼>/<題號>-<序>.<副檔名>`，序從 1 開始。

### 網站出處對照（網站對照/）
已發布網站的出處是發布當時的題目 ID，網站不改；題庫改過名之後：
- 代碼看得出來的（`1151F-3` → `1151FD-3`、`N11013-5` → `ND11013-5`）：各科 index.json 的 `aliases` 自動轉，不用另外寫。
- 代碼看不出來的（例舊網站國考 `N1101-37` 沒有卷別）：題庫根目錄 `網站對照/<網站資料夾名-學期>.json`（＝網站的 storageKey），一個網站一個檔：
```json
{"schema": "question-bank-site-alias/1", "site": "od-final-quiz-1151", "note": "說明", "made": "2026-12-20",
 "map": {"N1101-37": "ND11013-37", "1121M-10": "1121MD-10"}}
```
`query_bank.py writeback`、`to-site --keep-ids` 依網站 storageKey 自動讀（也可用 `--alias` 指定）；`map` 的右邊必須是題庫裡有的題目 ID。
