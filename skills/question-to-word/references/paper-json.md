# 考卷 JSON（`build_docx.py` 的輸入）

轉錄時先把考卷寫成這份 JSON，再用 `scripts/build_docx.py` 排成 Word。格式和 question-bank 的題庫考卷檔（`papers/<代碼>.json`，規範 `question-bank/1`）**相同**，所以：
- 題庫裡已經有的考卷，直接拿題庫的 JSON 排 Word，不用重新轉錄。
- 這份 JSON 直接放進題庫（question-bank 的 `paper_to_bank.py`，拿掉 `sections`、圖照題庫規範壓縮），不用再從 Word 轉回來。

範例：`references/example-paper/1142MD.json`（涵蓋分段標題、題組、多選、非選、拆題、補字、錯字、遺失題、選項圖、不能用的題目、其他說明），圖放在同資料夾的 `images/`。

## 整份
```json
{
 "schema": "question-bank/1",
 "paper": {"code": "1142MD", "kind": "school", "title": "CMU病理學C期中_1142_牙醫系",
           "year": "1142", "exam": "mid", "dept": "牙醫系", "raw": 50,
           "sources": ["1142病理期中.pdf"], "answerFrom": "卷末參考答案表；第 3 題依詳解",
           "inferred": ["學期：卷面沒寫，依檔名「1142」判斷"], "missing": {}, "note": ""},
 "sections": [{"before": "1", "title": "一、單選題"}, {"before": "E1", "title": "二、問答題"}],
 "groups": {},
 "questions": [ … ]
}
```

| 欄位 | Word 怎麼用 |
|---|---|
| `paper.title` | 第一行標題、檔名、文件屬性標題（格式見 SKILL.md 第 4 條） |
| `paper.code` | 考卷代碼：校內 `學期代號四碼（學年三碼＋學期一碼）＋M／F＋系別字母`，系別字母牙醫 `D`、中醫乙（含學士後中醫）`C`、醫學 `M`、中醫甲單獨一份 `J`、看不出系別 `U`（1142 期中牙醫系 → `1142MD`；年度不明 → `UNKMD`／`UNKFD`；幾系同卷時照 牙醫 > 中醫乙 > 醫學 取一個字母，其他系寫 `paper.deptAlso`）；國考 `N＋系別字母＋年三碼＋次一碼＋卷一碼`（牙醫 `ND11411`、醫學 `NM…`、中醫 `NC…`，看不出系別 `NU…`）；只能英數 |
| `paper.deptAlso` | 同卷一起考的其他系（例 `["後中"]`、`["中醫甲"]`）；只有一系時省略 |
| `paper.missing` | 整題遺失的題號 → 原因，例 `{"1142MD-9": "原卷第 2 頁缺頁"}`。Word 在該處印「9. （原卷題目遺失…）」、答案 N、原因列進「原卷缺漏」 |
| `paper.inferred` | 推斷的考卷資訊，不印在 Word，交付訊息要寫 |
| `sections` | **只給 Word 用**（題庫不存）：原卷的分段標題，`before` 是這段第一題的題號，`title` 照原卷印、必須是「一、…」開頭。沒給時，有多選或非選題才自動補「一、單選題／二、多選題（全對才給分）／三、非選題」；多選題所在的分段標題要有「複選」或「多選」，題庫讀回來 `multi` 才會對 |
| `groups` | 題組：`{"37-40": {"q": "37-40. 下列基因突變的機轉：", "o": [共用選項], "img": []}}`。`o` 沒有共用選項就給 `[]`（每題各自印選項） |

## questions（照原卷題號順序，每題一筆）
| 欄位 | 寫法 |
|---|---|
| `id` / `no` | `<代碼>-<題號>`／題號字串。非選題獨立編號用 `E1`…；一題拆成選擇＋問答時 `5a`、`5b` |
| `type` | `mc` 選擇題（含是非、配對、多選）、`written` 非選題 |
| `q` | 題幹：照原卷，錯字已改正字；要換行就寫 `\n`（同一段裡換行）。題幹裡要放表格時，用連續的 `|a|b|c|` 行（第一列是表頭）：儲存格內換行寫 `<br>`，寫 `^` 表示和上一列同欄合併（直向合併）。`build_docx.py` 會排成真正的 Word 表格，`docx_to_bank.py` 讀得回同樣的寫法。 |
| `o` | 選項（不含 (A) 標號），2～5 個；選項是圖時寫 `["見圖 A","見圖 B",…]`。`written` 不給 |
| `a` | 正解字母，多答案 `["A","C"]`；X（無解）、N（題目不完整）與 ?（待定，沒有答案來源）給 `[]`。`written` 不給 |
| `multi` | 原卷標複選／多選才是 `true` |
| `ansFrom` | `official` 卷末參考答案表、`notes` 詳解共筆、`handwritten` 卷面手寫、`self` 自行判斷、`national` 考選部公告、`none` 無解（X）、`missing` 題目不完整（N）、`pending` 待定（沒有任何答案來源，答案留空不自行作答，Word 答案寫 ?）；`written` 有參考答案寫來源，沒有寫 `pending` |
| `img` | `[{"file": "1142MD/3-1.png", "at": "stem", "desc": "一句描述", "how": "original"}]`：`file` 相對於圖片根目錄；`at`：`stem` 放題幹後、`options` 放選項後（選項合成圖）；`how`：`original`／`rendered`／`cropped` |
| `group` | 題組 key，沒有就 `null` |
| `typo` | 原卷錯字 `[{"from": "原字", "to": "正字"}]` → 最後一頁「原卷錯字」 |
| `fill` | 補上的字 `[{"text": "receptor", "by": "1132 卷同題"}]`，題幹直接放補上的字、不加〔 〕（2026-12-22 起）→ 「原卷缺漏」寫「補上「receptor」：1132 卷同題」 |
| `flag` | 這題不能用的原因 → 「原卷缺漏」寫「不能用：…」；答案 N 的題目直接寫原因 |
| `note` | 一句說明。自行判斷、X、多答案的題目寫在這裡的理由會印進「和原答案不同、或自行判斷的題目」；講缺漏的會印進「原卷缺漏」；其他的印進「其他說明」 |

題庫用的欄位（`chapters`、`mainChapter`、`same`、`expl`、`ans`、`kw`）Word 不印，轉錄時給空值即可：`[]`、`null`、`[]`、`null`；非選題 `"ans": null, "kw": []`。
