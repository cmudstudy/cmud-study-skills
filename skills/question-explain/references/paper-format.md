# 考卷 JSON（沒有題庫時自己做）

`explain_tool.py sheet` 吃兩種輸入：題庫科目資料夾（`index.json`＋`papers/<代碼>.json`＋`images/`），或一份考卷 JSON。作者沒有建題庫、只給考卷檔（Word、PDF、照片）時，先照這份把考卷抄成考卷 JSON 再做工作檔。已經有人照「question-bank/1」格式轉好的考卷 JSON（題庫的 `papers/<代碼>.json`、轉 Word 時產生的工作 JSON）直接用，不用重抄。

## 檔案
```json
{
 "schema": "question-bank/1",
 "paper": {
  "code": "1141MD", "title": "CMU藥理B1期中_1141_牙醫系",
  "year": "1141", "exam": "mid", "dept": "牙醫系", "raw": 50,
  "sources": ["作者提供的考卷 PDF"], "answerFrom": "卷末參考答案表",
  "inferred": [], "missing": {}, "note": ""
 },
 "groups": {},
 "questions": [
  {"id": "1141MD-1", "no": "1", "type": "mc",
   "q": "題幹", "o": ["選項A", "選項B", "選項C", "選項D"],
   "a": ["C"], "multi": false, "ansFrom": "official",
   "img": [], "group": null, "typo": [], "fill": [],
   "chapters": [], "mainChapter": null, "same": [], "flag": null, "note": ""}
 ]
}
```
圖片放在考卷 JSON 旁邊的 `images/<代碼>/<題號>-<序>.jpg`，`img` 寫 `{"file":"1141MD/3-1.jpg","at":"stem","desc":"一句描述","how":"original"}`（`at`：`stem` 題幹、`options` 選項合成圖、`answer` 詳解圖）。

## 代碼
- 校內：學期四碼＋`M`（期中）／`F`（期末）＋系別字母：牙醫 `D`、中醫乙（含學士後中醫）`C`、醫學 `M`、中醫甲單獨一份 `J`、看不出系別 `U`。例 `1141MD`、`1132FC`。年度不明 `UNKMD`。
- 國考：`N`＋系別字母＋年三碼＋次一碼＋卷一碼，例 `ND11413`。
- 題目 `id`＝`<代碼>-<題號>`，題號是字串：`"12"`、非選題獨立編號 `"E1"`、一題拆兩小題 `"5a"`。

## 題目怎麼抄
- `type`：`mc` 選擇題（含是非、配對、多選）、`written` 非選題（簡答、問答、填充、名詞解釋）。非選題沒有 `o`、`a`、`multi`，改用 `"ans": null, "kw": []`。
- 題幹、選項照原卷原文抄，選項不含 (A) 標號；明顯錯字改成正字，原字記在 `typo`：`[{"from":"原字","to":"正字"}]`。
- 缺字補上的字直接放進題幹、不加〔 〕，記在 `fill` 註明是補字：`[{"text":"receptor","by":"依據"}]`（舊資料可能還帶〔 〕）；這題不能用寫 `flag`（原因），其他說明寫 `note`。
- 共用題幹的題組寫進 `groups`（`{"37-40":{"q":"共用題幹","o":[],"img":[]}}`），每題 `group` 寫 `"37-40"`。
- 原卷有、但抄不到的題號寫進 `paper.missing`：`{"1141MD-50":"原卷缺頁"}`。
- 推斷的考卷資訊（學期、系別看不出來時）寫進 `paper.inferred`。

## 答案
- 照考卷有的來源填，`ansFrom`：`official` 卷末參考答案表、`notes` 詳解共筆、`handwritten` 卷面手寫、`national` 考選部公告。
- 原卷沒有答案的：先寫 `a: []`（非選題 `ans: null`）、`ansFrom: "pending"`，到工作檔再依講義定（定好寫 `self`）。
- 此題無解 `a: []`＋`ansFrom: "none"`；題目不完整 `a: []`＋`ansFrom: "missing"`。
