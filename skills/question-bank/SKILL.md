---
name: "question-bank"
description: 把考古題、國考題（照片、PDF，或 question-to-word 的考卷 JSON／Word）轉成題庫 JSON 並管理題庫 repo：只轉題目建檔（沒有答案來源的答案留空、不標章節）、找重複題、檢查、依考卷或章節題目對照表篩題給網站或寫詳解用、把寫好的答案與詳解寫回；從已發布的刷題網站抽出題庫也用。
---

# 題庫 JSON（question-bank）

題庫是所有考古題的**原始資料**：每份考卷完整轉成一個 JSON，不先篩範圍、**不標章節**；要做網站時再依考卷或章節題目對照表篩出來，`question-explain` 寫好的詳解存回題庫，下次直接重用。

- **一份考卷一個 JSON**，題目與詳解放同一檔（詳解先是 `null`）。
- 每個科目（或國考類別）一個 `index.json`：考卷清單、觀念卡。
- 圖片另外存在 `images/`，JSON 只記檔名。

**分工（使用者 2026-12-22 決定）**：這個技能**只管題目**——轉題目、建檔、找重複、檢查、提供篩題、把別人寫好的東西寫回。
- 答案照考卷本身有的來源填（卷末答案、詳解共筆、卷面手寫、考選部公告）；**沒有答案來源的答案留空**（`ansFrom: "pending"`），不自行作答。
- **題庫永遠不標章節**（使用者 2026-12-23 決定，校內、國考都一樣）：`chapters` 固定 `[]`、`mainChapter` 固定 `null`，`validate_bank.py` 看到有值會 ❌。章節代號跟著當年講義走，明年可能換，所以另外記在**章節題目對照表**（`章節題目對照.md`，一科一學期一張），見「章節題目對照表」。詳解、註記、觀念卡提到講義時寫**講義名稱與頁碼**（「抗細菌藥物」p.12），不寫 L12 這種代號；查不到名稱就寫學期與第幾講（1151 第 5 講 p.21）。
- **誰可以寫題庫**：轉題目（這個技能）與 `question-explain`（答案、詳解）。**網站技能只讀題庫**，網站自己補寫的詳解留在網站；使用者說要收進題庫時，才用 `query_bank.py writeback` 收。

## 工具組（`<qb>`：有 `github-sync` 時是技能正本 `cmud-study-skills/skills/question-bank/`，沒有時是這份技能資料夾）
- `references/schema.md`：題庫 JSON 規範，寫 JSON 前必讀。
- `references/transcription-rules.md`：題目怎麼抄、答案怎麼定、同一題怎麼判定。**和 `question-to-word` 共用同一份**，轉錄前必讀。
- `scripts/validate_bank.py`：`python3 <qb>/scripts/validate_bank.py <題庫根目錄或科目資料夾或考卷檔> [--fix-index]`，檢查規範；`--fix-index` 順便更新 index.json 的考卷清單與題數；路徑是題庫根目錄時，也把 README「收錄情形」表格（各科考卷數、題數、有詳解、最後更新）改成最新，沒加時只提醒對不上。有 ❌ 不能推。
- `scripts/find_dups.py`：`python3 <qb>/scripts/find_dups.py <科目資料夾> [--new papers/新卷.json]`，列出可能是同一題的候選（只列、不改檔）。
- `scripts/query_bank.py`：
  - `select`：依考卷、學期、題型篩題；給 `--map <章節題目對照.md>` 才能依章節篩。
  - `to-site`：篩題並轉成刷題網站 data.json 的 `qs` 片段（依 `same` 合併重複題、圖片轉 data URI）。
  - `writeback`：**使用者說要收才跑**。把網站寫好的詳解、觀念卡收回題庫，題庫答案待定（`pending`）的題目一併收網站定的答案；不寫章節。
  - 網站出處和題庫代碼不同時（考卷改過名）自動轉換：照各科 index.json 的 `aliases`，光看代碼對不出來的照題庫根目錄 `網站對照/<網站資料夾名-學期>.json`。
  - 用法寫在腳本開頭。
- `scripts/chapter_map.py`：章節題目對照表的建立（`build`）與檢查（`check`），用法寫在腳本開頭。**和 `question-explain` 的同名檔逐字相同**。
- `scripts/rename_codes.py`：`python3 <qb>/scripts/rename_codes.py <科目資料夾> 舊代碼=新代碼 …`（多科一次改用 `<題庫根目錄> --plan 改名表.json`），考卷改代碼時用：檔名、圖片資料夾、題目 ID、整個題庫的 `same`、同科文字裡提到的代碼一起改，並在 index.json 的 `aliases` 記舊代碼。先加 `--dry-run` 看會改什麼。改完各學期章節題目對照表裡的舊代碼也要改（`chapter_map.py check` 會列出題庫找不到的）。
- `scripts/paper_to_bank.py`：`python3 <qb>/scripts/paper_to_bank.py <考卷.json> <科目資料夾> --subject <代號> [--name <中文名>] [--images <圖片根目錄>] [--update]`，把 `question-to-word` 的考卷 JSON 直接放進題庫：拿掉 `sections`、補 `subject` 與日期、圖照規範壓縮後放進 `images/<代碼>/`；題庫已有這份卷時加 `--update`，`same`、詳解沿用題庫的。
- `scripts/docx_to_bank.py`：`python3 <qb>/scripts/docx_to_bank.py <考卷.docx> <科目資料夾> --subject <代號> [--name <中文名>] [--code <代碼>]`，把 `question-to-word` 做的 Word 直接轉成考卷 JSON（題目、答案、題組、錯字、缺漏、圖片都照 Word 讀；圖的位置與描述讀替代文字的 `at=`、`desc=`；〔 〕只有寫在「原卷缺漏」的才算補字），最後印出待確認。
- `scripts/national_pdf_to_bank.py`：`python3 <qb>/scripts/national_pdf_to_bank.py <試題.pdf> <題庫>/國考/<類別> --subject <類別> --paper <卷序> [--dept <系名>]`，**只給考選部有文字層的國考試題 PDF 用**（卷首有「代號」「類科名稱」、卷末附標準答案）：題目、選項、題組、附圖、圖片選項、標準答案與更正答案一次轉好，最後印出待確認。不是考選部格式或是掃描檔會直接停下、不寫檔。需要 `pip install pymupdf`。
- `scripts/extract_from_site.py`：從已發布的刷題網站（index.html 或 data.json）抽出題庫，**只讀網站、不改網站**；加 `--map <章節題目對照.md>` 時把網站單元寫進對照表。
- `references/example-chapter-map.md`：範例題庫的章節題目對照表，格式照它。
- `references/example-bank/`：範例題庫（一個科目、三份卷），看不懂規範時照它寫；技能庫自動檢查也拿它測 `validate_bank.py`。
- `assets/repo-template/`：題庫 repo 的初始檔（README、AGENTS.md、`dot-github/workflows/check.yml`；資料夾名不用點開頭，帳號技能才上傳得了），見「題庫 repo 還沒初始化時」。
- `scripts/pdf_figs.py`：`python3 <qb>/scripts/pdf_figs.py <考卷.pdf> <輸出資料夾> [--pages 3-5]`，從有文字層的 PDF 取內嵌原始圖檔；圖上疊了標號、箭頭時連同標註依位置渲染。輸出 `figs.json` 記每張圖的頁碼、取法與上方最近一行字，方便對題號。**和 `question-to-word`、三個網站技能的同名檔逐字相同**，改了一份就複製到其他四份（技能庫自動檢查會比對）。
- `scripts/scan_tools.py`：照片與掃描檔用。`pages` 每頁存成原解析度頁面圖（照片依 EXIF 轉正，掃描 PDF 取原始掃描圖）、`grid` 縮小預覽圖疊上原圖像素座標格線、`crop` 從原解析度頁面裁圖、`combine` 選項本身是圖時合成一張並標大字 A～E。**和 `question-to-word` 的同名檔逐字相同**，改了一份就複製到另一份（技能庫自動檢查會比對）。
- 其他取圖來源：docx 用 `pandoc --extract-media`。

## 考卷代碼（命名規則，細節見 `references/schema.md`）
- **校內**：學期代號四碼＋`M`（期中）／`F`（期末）＋**系別字母**：牙醫 `D`、中醫乙（含學士後中醫）`C`、醫學 `M`（和醫學系同卷的中醫甲也用 `M`）；中醫甲單獨一份卷用 `J`；看不出是哪一系的用 `U`（例 `1111FU`，`dept` 寫「系別不明」，查清楚再用 `rename_codes.py` 改）。例 `1151FD`、`1142FC`、年度不明 `UNKFD`。
- **系別不明的校內卷怎麼判**（2026-12-24 使用者定，因為通常拿到的是中醫系的詳解）：先拿去和題庫裡同科**中醫系**的考古逐卷比對，是同一份卷（題目與順序大致相同，零星幾題重複不算）就判中醫甲（單獨一份 `J`，和醫學系同卷 `M`）；都不是同一份卷就先當牙醫系改 `D`，`inferred` 寫「暫判」與比對結果（相同題最多幾題、和哪一卷）。要改成的代碼已經被另一份不同的卷用掉時，維持 `U`，把比對結果告訴使用者再決定。改代碼照樣用 `rename_codes.py`。
- **幾系同一份卷**：照 牙醫 > 中醫乙 > 醫學 取一個字母命名；`paper.dept` 寫命名的那系，其他同卷的系寫 `paper.deptAlso`（例中醫甲和醫學系同卷 → `M`，`deptAlso` 寫中醫甲）。
- **國考**：`N`＋系別字母＋年三碼＋次一碼＋卷一碼：牙醫 `ND11413`（114 年第 1 次牙醫學（三）），醫學 `NM…`、中醫 `NC…`；看不出是哪一系的國考用 `NU…`（方便以後追蹤，查清楚再用 `rename_codes.py` 改）。
- 已建好的卷要改代碼一律用 `rename_codes.py`，不要手改；已發布網站不改，寫回時靠 `aliases` 與 `網站對照/` 轉換。

## 題庫放哪裡
獨立的私人題庫 repo（repo 名稱依 `github-sync` 或使用者指定，不分學期）：
- 校內：`校內/<科目代號>/`，科目代號照學期網站 repo 的 README，去掉 `-mid`／`-final` 與學期，例 `校內/pharm-b1/`。
- 國考：`國考/<類別>/`，例 `國考/牙醫一/`。

結構見 `references/schema.md`。GitHub 的事（開工問答、clone、推送、被擋時怎麼辦）照 `github-sync` 技能；沒有 `github-sync` 時不碰 GitHub，題庫用檔案交付：把科目資料夾壓成 zip 傳給使用者。

**題庫 repo 還沒初始化時**（clone 下來是空的）：
1. 把 `<qb>/assets/repo-template/` 整個複製進去，再把 `dot-github/` 改名為 `.github/`。
2. 把 `<qb>/scripts/validate_bank.py` 複製成 `.github/scripts/validate_bank.py`。
3. 建空的 `校內/.gitkeep`、`國考/.gitkeep`。
4. commit「初始化題庫」推 main。

建 repo 本身預設由使用者手動做（Private、不勾 README），除非使用者明確授權代建。

## 開始前一次問完
使用者多半不守在電腦前：問題在第一則回覆一次問完，收到回答後一路做到完，中間不再問。開工後才遇到的不確定照最合理的做法處理，收進回報最後的「待你確認」。

1. **做什麼**：
   - 新考卷建檔
   - 從網站抽題庫
   - 篩題給刷題網站
   - 寫回答案與詳解
   - 國考建檔

   從使用者的話與附檔判斷得出來就不問。
2. **科目**：哪一科（對到科目代號），學期代號、系別（考卷代碼的系別字母，幾系同卷時還有哪些系）判斷不出來就問。國考問類別（牙醫一、牙醫二…）與這次要建哪幾年、哪幾次。
3. **考卷來源**：使用者提供的檔案就是來源。國考題由使用者提供考選部的試題與答案 PDF（含更正答案）；沒附就請使用者附上，不要自己上網找了就建。
4. **也要 Word 嗎**：同一批考卷要不要一併用 `question-to-word` 轉成 Word（內容照題庫 JSON，排版照 question-to-word）。
5. **只收題目，還是連詳解一起收**（2026-12-23 起，建檔時**每收到一份新考卷都先問**，做到一半才傳來的檔案也一樣；使用者針對這份卷已經講明才不問）：先查有沒有現成的詳解，把來源和大約題數寫進選項再問；沒有現成詳解也要說明「目前沒有，詳解先留空」。
   - 現成詳解的來源：附檔裡的逐題詳解或詳解共筆、已發布的刷題網站（學期網站 repo，只讀）。
   - 選「只收題目」：答案照來源填，`expl` 留 `null`，之後由 `question-explain` 補。
   - 選「連詳解一起收」：建檔後把現成詳解寫進 `expl`（格式見 schema；網站的用 `query_bank.py writeback`）。網站上幾卷合併的同一題選項順序可能不同，要逐題核對選項與詳解對得上才寫入；沒有現成詳解的題目留空，不自己補寫。
6. **GitHub**：照 `github-sync` 的「開工問答」問，會動到的 repo 全部列出來：
   - 題庫 repo（main）
   - 抽網站時再列上學期網站 repo（只讀）
   - 改技能時再列上技能正本 `cmud-study-skills`（main）

## 輸入是哪一種
使用者可能給**照片／PDF**，也可能給**用 `question-to-word` 做好的考卷 JSON 或 Word**。看附檔判斷，不用問：
- **照片、PDF，而且也要 Word**：交給 `question-to-word` 做（原卷只轉一次成考卷 JSON → 排 Word → 同一份 JSON 走**流程 A-J** 進題庫）。
- **question-to-word 的考卷 JSON**（這次對話剛做的，或使用者給的）：走**流程 A-J**。
- **question-to-word 的 Word、沒有考卷 JSON**（第一行是「CMU科目期中_學期_系名」或國考卷名、最後一頁有「參考答案:」；或使用者自己改過 Word）：走**流程 A-W**，不重新轉錄。
- **照片、PDF、其他格式的 Word**：走流程 A（國考走 B），直接轉錄。不用先轉成 Word；使用者另外要 Word 再用 `question-to-word` 照 JSON 做。
- 同時給了 Word 和原卷照片／PDF：以 Word 為準走 A-W，原卷只拿來換更清楚的原圖、核對待確認的題目。

**修正錯字或答案**：改考卷 JSON（題庫裡的就改題庫檔，題庫是正本），要 Word 時用 `question-to-word` 的 `build_docx.py` 重排；同一份工作 JSON 改完用 `paper_to_bank.py --update` 重放。使用者自己改了 Word 才走 A-W 讀回來比對。

## 流程 A-J：從 question-to-word 的考卷 JSON 建檔
1. **讀規則**：讀 `references/schema.md`（轉錄時已照轉錄規則做過）。
2. **放進題庫**：`python3 <qb>/scripts/paper_to_bank.py <代碼>.json <題庫>/校內/<科目代號> --subject <科目代號> --name <中文名> --images <工作資料夾>/images`（國考放 `國考/<類別>`）。印出的待確認逐條處理。
3. 接著做流程 A 的第 5～8 步（章節留空、找重複、檢查、推上去）。

## 流程 A-W：從 question-to-word 的 Word 建檔（沒有考卷 JSON、或使用者自己改過 Word）
1. **讀規則**：讀 `references/schema.md`（轉錄已經在做 Word 時照轉錄規則做過了）。
2. **轉檔**：`python3 <qb>/scripts/docx_to_bank.py <考卷.docx> <題庫>/校內/<科目代號> --subject <科目代號> --name <中文名>`。
   - 考卷代碼從標題推（1121 期中牙醫系 → `1121MD`、國考牙醫師 → `ND…`）；幾系同卷要改字母、或卷名推不出來時加 `--code`。
   - 題幹與選項就是 Word 的文字（錯字已改正），「原卷錯字」寫進 `typo`、「原卷缺漏」寫進 `fill`／`flag`／`note`、「其他說明」寫進 `note`、「和原答案不同」的題目 `ansFrom` 記 `self`、答案寫 `?` 的題目答案留空記 `pending`、整題遺失（答案 N、沒有選項）記進 `paper.missing`。
   - 圖從 Word 取出，`how` 讀圖的替代文字；沒寫的先記 `cropped`。使用者也給了原卷時，用原卷的原圖換掉（`how` 改 `original`）。
3. **補資料**：腳本印出的待確認逐條處理；每張圖補一句 `desc`；`paper.inferred` 照 Word 交付時說的推斷補上（不知道就問進待確認）；`raw` 和原卷題數不同時改正。
4. 接著做流程 A 的第 5～8 步（章節留空、找重複、檢查、推上去）。

## 流程 A：考卷建檔（校內，照片／PDF）
1. **讀規則**：讀 `references/transcription-rules.md` 與 `references/schema.md`。
2. **抽文字與圖**：docx 用 `pandoc --extract-media=<資料夾> -t markdown`；PDF 用 `pdftotext -layout`，掃描檔看頁面轉錄。圖照轉錄規則第 13 條取，存進 `images/<代碼>/<題號>-<序>.jpg`：寬 1200px 以內、JPEG 品質 85，線條圖可存 PNG。
3. **定考卷代碼與資訊**：照 schema 的「考卷代碼與題目 ID」；`title` 照 question-to-word 的標題格式；推斷的資訊寫進 `paper.inferred`。
4. **逐題轉錄**：照原卷題號順序，**每一題都要有**：
   - 判題型（`mc`／`written`）。
   - 照答案來源填答案與 `ansFrom`；**沒有答案來源的答案留空**（選擇題 `a: []`、非選題 `ans: null`，`ansFrom: "pending"`），不自行作答；錯字改成正字、原字寫 `typo`，補字寫 `fill`，兩種都要在 `note` 寫說明；題組寫 `groups`。
   - 不能用的題目照收，`flag` 寫原因。只有題幹、選項遺失的題目也照收：`o` 給 `[]`（或只剩的選項）、`a: []`、`ansFrom: "missing"`，`flag` 以「缺選項：」開頭（網站依這個開頭不放進作答、只列題幹當參考）。
   - 題幹也遺失、還沒轉的題號寫進 `paper.missing`。
5. **章節留空**：`chapters`／`mainChapter` 固定 `[]`、`null`，之後也不補；章節記在章節題目對照表。
6. **找重複**：跑 `find_dups.py <科目資料夾> --new papers/<新卷>.json`。逐組看：
   - 照轉錄規則第七節判定；「正解內容」欄是「不同」的多半是新題。
   - 確認是同一題的，兩題的 `same` 互相寫上對方。
   - 判斷不確定的列進待確認。
7. **檢查**：跑 `validate_bank.py <科目資料夾> --fix-index`，❌ 全部修好。⚠️ 逐條看：題數對不起來的，要麼補題，要麼寫進 `missing`。
8. **推上去**：照 `github-sync` 推題庫 repo 的 main，commit 寫「題庫：<科目> 新增 <代碼>」。
9. **也要 Word 時**：用 `question-to-word` 的 `scripts/build_docx.py` 直接拿這份考卷 JSON 排 Word（題幹已是正字，`typo` 列在最後一頁「原卷錯字」，`note`、`fill`、`flag` 寫進其他三段），再用它的 `check_docx.py --source` 驗證讀回來一致。

## 流程 B：國考建檔
- **考選部有文字層的試題 PDF**（一般從考選部網站下載的都是）：先用 `national_pdf_to_bank.py` 一卷跑一次，再接流程 A 的第 5～8 步（章節留空、找重複、檢查、推上去）。跑完要做：
  - 逐條看程式印的待確認：題幹提到圖卻沒取到圖、選項少於 4 個（原卷缺選項時照轉錄規則標「缺選項」）、答案標＃卻讀不到更正。
  - 隨機開幾張圖確認沒截錯；圖的 `desc` 是依題幹關鍵字自動給的，要精確再改。
  - 程式不改錯字、不還原上標（Ca2+ 會變 Ca 2+）、不標章節，看到明顯錯字照轉錄規則補 `typo`。
  - 原卷的特殊記號是小圖時（例如 Palmer 牙位記號），題幹會缺那一段，要手動補文字並保留截圖。
  - 第一次用在新的類科時，先挑一卷人工對照原卷，確認版面解析正確再整批跑。
- **掃描檔、校內考卷、不是考選部格式的 PDF**：程式會停下來，照下面的規則人工轉錄。
- 其餘跟流程 A 一樣，差在：
  - 放 `國考/<類別>/`，考卷代碼 `N<系別字母><年三碼><次一碼><卷一碼>`（牙醫 `ND`）。
  - `paper.year` 寫 `年-次`，`exam` 寫 `national`。
- **答案以考選部公告為準**，有更正答案就照更正：`ansFrom` 都是 `national`，更正過的題目在 `note` 寫原答案與更正後答案。
- **完整建置、不先篩**：
  - 國考一樣不標章節。
  - 某一科要用時：先用關鍵字從題幹、選項篩出候選題（一個類別上千題，不要整份讀），再對那科今年的講義，選中的題號寫進那科的章節題目對照表（同一題可以出現在不同科的表裡）。
- **分批建**：一次一個年度或一個類別，每批推一次，回報建了哪些、還剩哪些。

## 流程 C：從已發布的刷題網站抽題庫
1. **讀網站**：照 `github-sync` 從學期 repo（只讀）取網站的 `index.html`；拿不到就用 Artifact 讀回來存成檔案。
2. **抽題**：跑 `extract_from_site.py <index.html> 校內/<科目代號> --subject <代號> --name <中文名> --site <網站資料夾名-學期> --dept <系名>`。
   - 先照網站原本的 ID 與考卷代碼抽出來；代碼不符合現行命名（沒有系別字母、舊五碼、國考沒有卷別）時，再用 `rename_codes.py` 改成現行代碼（會留 `aliases`）。網站不改，作答紀錄照舊接得上。
   - 國考這種光看代碼對不出卷別的，比對題幹做 `網站對照/<網站資料夾名-學期>.json`（格式見 schema 最後一節）。
   - 網站合併過的重複題會拆回各卷。非最舊那卷的文字是抄來的，`note` 標「待用原卷核對」。
   - 2026-12-05 以前的網站題幹留著原卷錯字（錯字寫在 `n`）：抽出後把題幹改成正字、原字寫進 `typo`。
   - 網站沒收的題目列進 `paper.missing`。
   - 網站裡的圖是壓縮過的，`how` 記 `cropped`。
3. **補考卷資訊**：補上 `extract_from_site.py` 推不出來的考卷資訊（`title`、`exam`、`dept`），推斷的寫進 `inferred`。
4. **檢查**：跑 `validate_bank.py --fix-index`。
5. **推上去**：推題庫 repo；回報列出待核對的題號。
6. **之後拿到原卷**：用原卷補 `missing`、核對抄來的文字、把圖換成原圖（`how` 改 `original`）。

**抽 JSON 只是複製**：不改網站、不重新發布網站。

## 章節題目對照表（題庫題目 → 今年各章）
依某一學期的講義與大綱，把題庫題目分到各章的一張表。做網站、寫詳解、篩題都讀它，只要分一次。
- **一科一學期一張**，檔名 `章節題目對照.md`，**不放題庫**：有 GitHub 同步規則就照它放的位置（各科該學期的文件資料夾）；沒有就放使用者的專案文件，或和成品一起交付。講義換了就做新學期的表，舊表留著當參考。
- **怎麼做**：
  1. 讀今年講義與大綱，定章節表（代號 → 名稱，照講義編號）。有上一學期的表時先拿來對：章節只是換代號的整批改，內容有變的章節才重看題目。
  2. 列出這次要看的題目：`query_bank.py select <科目資料夾> --papers <考卷> [--map <現有的表> --no-chapter]`。國考先用關鍵字篩。
  3. 逐題判斷主要章節、也考到的章節；考點今年沒教的列「範圍外」並寫原因。題庫已有詳解的，看詳解判斷最快。
  4. 寫成分配 JSON，跑 `chapter_map.py build <分配.json> <章節題目對照.md> --key <科目代號> --name <科目> --sem <學期> --from "<依據>"`；表已存在時會合併，同一題以這次的為準。
  5. 跑 `chapter_map.py check <章節題目對照.md> <科目資料夾> [國考資料夾]`，❌ 要修好，「還沒分章」的看是不是漏掉。
- **格式**：每章一個 `## 代號 名稱`，底下一份考卷一行「- 1141MD：5、12」；主要章節在別章的寫「- 1141MD（也考到）：20」；最後「## 範圍外」一題一行寫原因。可以直接手改。

## 流程 D：篩題給網站或寫詳解、收回答案與詳解
這裡只管題庫那一端：把題目交出去、把寫好的東西收回來。怎麼做網站、怎麼寫詳解，照要用題目的那一方自己的規則。
1. **看缺什麼**：`query_bank.py select <科目資料夾> --need-expl` 列出還沒有詳解的題目，`--map <表> --no-chapter` 列出對照表還沒收的題目。要依章節篩時先有這學期的章節題目對照表，沒有就照上一節先做一張；不做時改用 `--papers` 依考卷篩。
2. **篩題**：`query_bank.py select <科目資料夾> --papers <考卷> --json 題目.json` 給寫詳解用；給刷題網站用 `query_bank.py to-site <科目資料夾> [國考資料夾] --map <章節題目對照.md> --chapters <這次範圍> --units <章節代號=單元id,…> [--keep-ids 既有網站] --out bank-part.json`。
   - 更新已發布的網站**一定要給 `--keep-ids`**，網站原有題目的 id 才不會變。
   - 期末網站收期中卷時用 `--year-key "M=M{year}"`。
   - 輸出的 `needExpl` 是還沒有詳解的題目，`needAnswer` 是還沒有答案的題目，`noUnit` 是對不到單元的題目，由做網站的一方補。
3. **範圍判斷在用題目的那一方**：篩到的題目還要看考點今年有沒有教，沒教的寫進對照表「範圍外」與網站的 `excluded`，不是從題庫刪掉。
4. **寫回**：`question-explain` 照 schema 的 `expl` 格式寫回（`expl.by` 寫 `question-explain-<講義學期>`），只寫答案與詳解、不寫章節。**網站發布後不自動寫回**；使用者說要把網站寫的詳解收進題庫時，才跑 `query_bank.py writeback <網站 data.json> <科目資料夾>... --site <網站資料夾名-學期>`，再跑 `validate_bank.py --fix-index`，推題庫 repo。網站用的是舊代碼時自動轉換；印出「題庫找不到」的出處，要補 `網站對照/` 的對照表再寫回。
   - 同一題重寫時，以較新講義的為準，直接覆蓋，舊的留在 git 歷史。

## 回報
用台灣繁體中文，簡短：
- **做了什麼**：每份考卷幾題、新增或更新了哪些考卷、寫回幾題詳解。
- **推上 GitHub 沒有**：附 commit。
- **待你確認**：最後一段，編號條列，一條一項。每條寫三件事：遇到什麼（哪份卷第幾題）、我怎麼處理、要改會變成怎樣。這些都要列進來：
  - 推斷的考卷資訊
  - 答案待定（`pending`）的題號
  - 和原答案不同的答案
  - 補字、缺圖、`flag` 的題目
  - 不確定是不是同一題的配對
  - 待核對的題號

  沒有就寫「無」。
