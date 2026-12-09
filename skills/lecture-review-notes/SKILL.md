---
name: "lecture-review-notes"
description: "依今年課程大綱一次做一章共筆／詳細解說講義 SG（sg 開頭）：逐頁詳解、放講義原圖、★☆ 標優先當精簡版、可加自繪示意圖與心智圖；以今年講義為主，併入逐字稿、往年共筆與考古題；Word 為主、PDF 由 Word 轉出；任何科目通用。"
---

# 詳細解說講義 SG（任何科目通用）

依今年的課程大綱，**一次做一章**，做成詳細解說講義 SG（檔名 sg 開頭）。以今年上課講義為主，再把上課逐字稿、往年共筆、考古題併進來。

- **只做 SG，不另外出精簡共筆**（檔案太多不好管理）。精簡版靠 SG 裡的**優先記號**（見「優先記號」）：只讀有記號的部分＝考前短時間要讀的份量。
- 講義每頁都詳細寫，不省；句子盡量寫短。
- 放講義原圖（整頁投影片）附判讀句；原圖不加中文標籤，可另外補自繪示意圖、心智圖（見「自繪示意圖與心智圖」）。
- 每段下方印出處行；每大節最後「本節相關考古題」表。
- 專案裡有範本共筆說明時（例：OD 專案 `claude/共筆製作/範本_共筆模式_大體解剖學05.md`），開工讀一次，抓標記與篇幅的做法。

成品以 **Word（.docx）為主**，**A4 PDF 由同一份 Word 用 LibreOffice 轉出**，排版、頁碼完全一樣。版面：
- 第 1 頁封面（科目、標題、主題、授課日期、教師、講義、撰稿人、審稿人；有給的話再加製作團隊、勘誤回報）。
- 第 2 頁起 Word 自動目錄：列大節（`##`）＋全部小節（`###`），「本節相關考古題」不進目錄，排緊約 2 頁；頁碼已填好（不用開檔再更新）。
- PDF 目錄每一列可點；PDF 書籤＝大節／小節。
- 每個大節從新的一頁開始；頁尾「章名　頁碼 / 總頁數」。
- 不跨頁：標題接下一段；圖＋圖說＋判讀句＋出處同頁；表格列不斷開、一頁放得下的表格整塊不跨頁；估計放得進一頁的小節整節不跨頁。
- **跟往年共筆、考古題的落差，以及講義本身前後不一致、資料說明，一律放在最後一節**，內文只留「（見最後一節）」短指引。最後一節該幾頁就幾頁，不為了壓頁數刪內容。

回覆一律用台灣繁體中文。專有名詞第一次出現時寫「中文（English）」，之後可只寫其中一個。

## 開工：所有問題一次問完，然後一路做到完

使用者不會守在電腦前。開工時用 AskUserQuestion **一次問完**下面還不知道的事，之後就不要中途停下來等回答；遇到不確定的地方，自己選最合理的做法，記到最後的「確認事項」。

先自己找答案，找不到才問：
- 專案裡的大綱、講義、共筆、共筆篩選 md、題庫 JSON、交接紀錄、記憶檔。
- 檔名（例如 `L06-1_amalgam_20261113.pdf` 就是 L06 第 1 份、11/13 上課）。

要問的事（已知的就跳過；**第 2、3、4 項每次都要問**，就算交接紀錄或上一章已經有答案，也拿來當預設選項再問一次）：
1. **哪一章**：依大綱列出考試範圍內的各堂課（日期＋主題＋老師）當選項。一堂課的講義常分成好幾個 PDF（L06-1、L06-2、L06-3），一起算同一章。講義很多（例如超過 250 頁）時，**問使用者要怎麼拆**：列出各份講義的頁數與主題，給兩三種拆法當選項（例如 L07-1～3／L07-4～5），讓使用者選或自己寫；拆開的每一份各在一個對話做。
2. **撰稿人、審稿人、授課老師、上課日期**：封面要填的內容。老師與日期先從大綱查好當預設選項，仍要問。
3. **製作團隊、勘誤回報**：封面要列的製作團隊名單，以及勘誤用的 email 或表單連結。使用者說沒有就不放。
4. **檔名**：照下方「檔名與標題」組出預設檔名，讓使用者確認或改。
5. **逐字稿**：這章有沒有上課錄音逐字稿？檔名是什麼？（txt、docx、srt 都可以）
6. **往年共筆**：有沒有像「期末共筆篩選.md」這種「今年講義頁碼 → 往年共筆哪份哪幾頁」的對照檔？沒有的話，要用哪幾份共筆？
7. **考古題**：要對照哪些？例如國考題庫 JSON、校內期中期末考古題。
8. **科目設定**：只有在專案裡找不到時才問。見「科目設定」。

**授課日期以使用者回答為準**（預設照當年大綱）；同一章在大綱上有一天以上（例如分兩週上），封面把每一天都寫上（`授課日期：2026/11/13、2026/11/20`）。

## 檔名與標題

檔名不寫死，每次開工照下面的規則組出預設值問使用者。前綴 `sg`。

- **檔名**：`<前綴><章號>_<英文主題>_<科目簡稱>_<學年>_<AI 名>`，例如 `sg06_amalgam1_OD_115_Claude`（.docx／.pdf）。章號只寫數字（L06 → 06）；拆成多份時加 `-1`、`-2`（`sg07-1_amalgam2_OD_115_Claude`）。英文主題小寫、不加空白。學年寫三位數（115）。
- **內部大標題**（封面大標與頁尾）：`<前綴><章號> <英文主題> (<中文主題>)`，括號一律用**半形**，例如 `sg06 Amalgam I (汞齊一)`、`sg07-1 Amalgam II (汞齊二)`。
- 資料說明自稱「本講義」。

## 科目設定（換科目只改這裡）

開工時先把這張表填好，寫在 `notes.md` 的封面區塊。換科目時，**只有這張表和「各科注意事項」要換**，流程與腳本不用動。

| 項目 | 例子（OD 牙體復形） | 用在哪 |
|---|---|---|
| 科目全名 | 牙體復形學 Operative Dentistry | 封面 |
| 科目簡稱 | OD | 檔名 |
| 學年 | 115 | 檔名 |
| AI 名 | Claude | 檔名 |
| 章號與主題 | L06 Amalgam I（汞齊一）；檔名用 amalgam1 | 標題、檔名、頁尾 |
| 講義代號 | L06-1、L06-2、L06-3 | 出處頁碼的前綴 |
| 授課日期、老師 | 2026/11/13 林志杰 | 封面 |
| 往年共筆代號 | D42 n05、D43 n05 | 【補充】標記 |
| 主題色 | 1d4f8c（深藍） | `build_docx.py --color` |
| 專有名詞規則 | 器械、材料保留英文 | 寫作時 |

### 各科注意事項（範例，依科目增減）
- **牙醫臨床科（OD、Prostho…）**：器械編號（245、330、169L）、角度、深度（mm）、比例一律照講義原數字；步驟類內容用編號清單，順序不能錯。
- **藥理**：藥名保留英文；字尾規則（-tidine、-prazole、-mab…）可整理成速記表。
- **病理、組織**：玻片圖、病灶照片一定放原圖，圖下寫「看圖重點」。
- **生化、生理**：機轉、路徑放原圖；講義沒有圖時可用 Graphviz 自畫流程圖（`dot -Tpng`），圖說註明「自繪示意圖」。

## 優先記號（精簡版靠這個）

使用者常沒去上課，所以記號分兩種，都代表「考前短時間要讀」：

| 記號 | 意思 | 什麼時候標 |
|---|---|---|
| ★ | 有根據的重點 | 逐字稿老師說／老師強調、往年共筆標的重點、國考或校內考古題出過。後面括號寫根據，例 `★（國考 113-1）`、`★（老師強調）` |
| ☆ | 依講義判斷的重點 | 講義紅字、粗體、框線、重複出現的內容；數值、分類、比較、步驟順序、適應症／禁忌症這類容易考的 |

- 標在小節標題前（`### ★ 2. …`，整節都要讀），或條目、段落、表格列的開頭（只讀這一條）。
- 同一處有根據就只標 ★，不要 ★☆ 疊用。
- **份量**：只讀有記號的部分，大略等於範本共筆的份量（OD 用的大體解剖範本：145 頁講義、上課 8 小時 → 61 頁，約每上課 1 小時 7～8 頁）。寫完估一次有記號的部分約幾頁；太多就收緊 ☆，太少就補標。
- 原本的詳細內容不刪，只加記號、把句子改短。

## 自繪示意圖與心智圖

- 講義原圖不加中文標籤，判讀句寫說明就好。
- 講義只有文字、但畫成圖比較好懂的內容（流程、位置關係、比較），可以補自繪示意圖。
- 有分支關係的內容（分類、步驟、適應症／禁忌症、優缺點比較）畫心智圖，放在該小節開頭或結尾。
- 用 Graphviz 畫（`dot -Tpng -Gdpi=200`，字型 Noto Sans CJK TC），存成 `fig/draw_<章號>_<名稱>.png`，用 `@@FIG:…@@` 放進來；圖說結尾註「（自繪示意圖）」或「（自繪心智圖）」。畫完用 Read 看一次，字要清楚、不重疊。
- 圖下方照樣放出處行，寫它整理自講義哪幾頁。

## SG 寫法

- **範圍與章節照今年大綱和講義。** 講義怎麼分段，共筆就怎麼分（見「章節怎麼切」）。
- **逐頁整理，不只抓重點。** 講義每一頁的內容都要寫進共筆。連續幾頁講同一件事可以併成一段，但每頁的重點、數字、名詞都要在。只有封面、大綱頁、目錄、參考文獻、致謝、空白頁、純章節分隔頁可以跳過，並寫進最後一節的「資料說明」。
- **放講義原圖。** 有資訊的圖都放原圖，例如表格、流程圖、器械照、臨床照、X 光、示意圖。只有文字的投影片改寫成文字，不放圖。圖上的標示數字（mm、角度）要看圖讀出來寫進判讀句。原圖多半出自教科書，成品**只供個人或班上複習，不公開上網**，最後回覆時提醒一次。
- **四種來源要標清楚**：

| 來源 | 寫法 |
|---|---|
| 今年講義 | 主文，不另外標 |
| 上課逐字稿 | 獨立段落：`> **老師說**：……（逐字稿 23:40）`。老師說「會考」「重要」「國考愛考」的，改用 `> **老師強調**：……` |
| 往年共筆 | 講義沒有的內容，獨立一段以 `【補充，D43 n11 p12】` 開頭，不要混進主文 |
| 考古題 | 每個大節最後放「本節相關考古題」表格（見下方） |

- **衝突與落差一律放最後一節。** 逐字稿、往年共筆、考古題跟講義不一樣，或講義本身前後不一致（例如圖例和圖內數字不同）時：主文照講義寫，內文最多留「（見最後一節）」，把比較表寫在最後一節。逐字稿是語音轉文字，常有錯字：專有名詞照講義改正；真的聽不出來的，標〔逐字稿不清〕，不要猜。
- **出處行**：每段內容、每個表格、每張圖的正下方，都要有一行出處。這行要是獨立段落、整行斜體、以「出處：」開頭：
  - `*出處：L06-1 p5–9*`、`*出處：L06-1 p31–33、p35；L06-2 p1*`
  - 頁碼一律用講義 **PDF 檔的第幾頁**（第 1 頁＝封面），不要用投影片上印的編號。
  - `check_coverage.py` 靠這些出處行檢查講義每一頁是否都寫到了。
- **本節相關考古題**（放在每個大節最後；沒有相關題就省略）：

```
### 本節相關考古題
| 考卷 | 題號 | 答案 | 考點 |
|---|---|---|---|
| 113-1 國考 | 12 | C | gamma-2 相是低銅汞齊腐蝕的主因 |

*出處：題庫 final_scope_bank.json*
```

  「考點」一句話寫這題在考講義哪個觀念。答案沒有公布的，寫「依講義推得，請以官方為準」。
- 講義只用圖呈現、文字讀不到的內容，要看圖（流程第 2 步）後再寫，不要猜。

## 章節怎麼切：由講義決定

不要套用固定的節數。看完講義每頁內容後再決定：
- **大節（`## 一、…`）**：照講義的分部切，例如主題分隔頁、Part I–VIII、不同 PDF。一個部分只有一兩頁時可併入相鄰大節；內容太多時可拆開。大節用「一、二、三…」連號。
- **小節（`### 1. …`）**：照講義裡的標題切。
- 最後兩節固定是「重點總整理」（表格：項目｜數值或重點｜講義頁）和「與往年共筆不同處及其他說明」。

`notes.md` 骨架（**不用手寫目錄**，Word 會自動產生）：

```
# sg<章號> <英文主題> (<中文主題>)
@@COVER@@
科目：<科目全名>
主題：<英文主題（中文）>
授課日期：YYYY/MM/DD
授課教師：XXX
講義：<代號>
撰稿人：XXX
審稿人：XXX
製作團隊：XXX、XXX（沒有就刪這行）
勘誤回報：<email 或表單連結>（沒有就刪這行）
@@END@@

## 一、<大節名>
<第一句寫這節的重點>

### 1. <小節名>
<內容>

*出處：L06-1 p5–9*

@@FIG:fig/L06-1_p21.jpg|圖 3　Table 13.4 各廠牌汞齊抗壓強度（講義原圖）@@

<判讀句：緊接在圖後面的一般段落，會變成灰色小字並跟圖綁在同一頁（可省略）>

*出處：L06-1 p21*

### 本節相關考古題
...

## 十、重點總整理
| 項目 | 數值或重點 | 講義頁 |
...

## 十一、與往年共筆不同處及其他說明
### 與往年共筆、考古題不同處
| 項目 | 往年共筆（代號）或考古題 | 今年講義 |
...
### 講義本身前後不一致
- ...
### 資料說明
- 本講義依今年講義 <代號> 逐頁整理，圖為講義原圖。
- 【補充，Dxx nxx pN】表示往年共筆有、今年講義沒寫的內容；「老師說」來自上課逐字稿（沒有逐字稿時註明「老師說」等標記出自往年共筆）。
- 頁碼一律是講義 PDF 檔的第幾頁（第 1 頁＝封面）。
- 每節最後附國考相關題。
- ★＝有根據的重點（老師說、往年共筆標記、考古題出過）；☆＝依講義判斷的重點。只讀有記號的部分＝考前精簡版。
- 標「自繪」的圖是本講義另外畫的，不是講義原圖。
- 沒寫進共筆的講義頁：<代號 p1–4（大綱頁）…>。
- 本講義只供複習使用，請勿公開上網。
```

## 流程

1. **讀大綱，定這章的範圍。** 找出這堂課的日期、主題、老師、講義檔。在專案裡的講義用 `project_read`（`original: true`）取得本機檔，再複製到工作資料夾的 `in/`，例如 `in/L06-1.pdf`。
2. **逐頁看講義。**
   - 抽出每頁全文（不要只抽開頭，會漏字）：
     ```bash
     f="in/L06-1.pdf"; n=$(pdfinfo "$f" | awk '/Pages/{print $2}')
     for i in $(seq 1 $n); do echo "## p$i"; pdftotext -f $i -l $i "$f" - | grep -v '^\s*$' | tr '\n' ' '; echo; done > t1.txt
     ```
   - 做縮圖總覽看圖：`pdftoppm -r 22 -png in/L06-1.pdf th/L1`，每 30 頁拼成一張（6×5，左上角標頁碼）用 Read 看；只有圖、文字讀不到、或圖上有數字標示的頁，再用 `-r 60`～`-r 80` 單獨看。
   - 同時記下要放原圖的頁，以及講義上的紅線、框線、粗體等重點標記。
3. **讀其他來源。**
   - **逐字稿**：通讀一次，依內容對到講義頁碼。標出老師強調的地方與口頭補充，保留時間戳記。
   - **往年共筆**：有共筆篩選 md 時，照表只讀這章對到的頁（`pdftotext -layout`）；只拿講義沒有的內容（標【補充】）與跟講義不一樣的地方（放最後一節）。
   - **考古題**：有題庫 JSON 時篩出屬於這章的題；沒有就讀考古題 PDF 自己判斷。
4. **寫 `notes.md`。** 照講義順序寫，邊寫邊放出處行；每寫完一節就標優先記號，有分支關係的內容畫心智圖。全部寫完估一次有記號部分的份量，對照範本調整。
5. **放講義原圖。** 整頁轉成 JPG，放在 `notes.md` 同資料夾的 `fig/`：
   ```bash
   grep -o 'fig/L06-[0-9]_p[0-9]*\.jpg' notes.md | sort -u | while read f; do b=$(basename $f .jpg); doc=${b%_p*}; p=${b#*_p}; \
     pdftoppm -r 110 -jpeg -jpegopt quality=85 -singlefile -f $p -l $p in/$doc.pdf fig/$b; done
   ```
   投影片只有一部分是圖、需要裁切時，用 PIL 依 0–1 比例裁（左上角是 0,0），裁完用 Read 看一次。
6. **逐頁覆蓋檢查。** 把下方的 `check_coverage.py` 存下來：
   ```bash
   python3 check_coverage.py notes.md L06-1=in/L06-1.pdf L06-2=in/L06-2.pdf --skip L06-1:1,2,3,4
   ```
   `--skip` 只放封面、大綱頁這類可以跳過的頁。有漏頁就回去補內容，直到顯示「全部頁面都有對應內容」。
7. **產出 Word 和 PDF（一個指令）。** 把下方的 `build_docx.py` 存下來：
   ```bash
   python3 build_docx.py notes.md "<檔名>.docx" --pdf "<檔名>.pdf" --footer "<內部大標題>" --color <主題色>
   ```
   - 交付後的小修改（標題、錯字、一兩段文字）直接用 python-docx 改 .docx，再用 LibreOffice 轉 PDF（`soffice --headless --convert-to pdf`；SG 改到標題時要重跑目錄更新），不重跑整條流程；內容大改才從 notes.md 重出。
   - 流程：pandoc 轉 docx（套樣式）→ python-docx 後處理（表格、不跨頁、頁尾）→ LibreOffice 更新目錄頁碼、存回 docx、轉 PDF（含書籤與目錄連結）。
   - 需要的工具（都已預裝）：pandoc、python-docx、PIL、LibreOffice（`soffice`、`uno`）、poppler、pypdf、Noto Sans CJK TC 字型。
   - 檔名只能用中英文、數字、空白和 `. _ -`。
8. **檢查。**
   - `pdftotext <PDF> - | grep -c @@` 要是 0（沒有殘留標記）。
   - 用 pypdf 列書籤數（`reader.outline`）；用 `pdftotext -f 2 -l 4` 看目錄頁碼都有填。
   - 轉縮圖總覽看一次（`pdftoppm -r 30`，每 24 頁拼一張 8×3）：圖都有出現、沒有整頁只剩標題、表格沒被切開、最後一節在最後；★☆ 正常顯示、自繪圖字清楚。
9. **交付。** 用 SendUserFile 送出 .docx 和 .pdf；把 `notes.md` 存回專案文件，檔名用成品檔名（例如 `claude/共筆製作/sg06_amalgam1_OD_115_Claude_notes.md`）。
10. **回覆。** 一兩句說明成品，然後用**編號條列**列出確認事項，一條一項，每條寫：遇到什麼、怎麼處理、要改的話會變成怎樣（使用者會直接回「第 N 項要改」）。一定要列的有：
    - 跳過的講義頁。
    - 逐字稿聽不清楚、自己判斷的地方。
    - 跟往年共筆最大的兩三個差異、講義本身不一致的地方。
    - 推出來的考古題答案。
    - 有記號部分約幾頁（對照範本份量），以及 ☆ 標得比較多或比較少的節。
    - 因為不跨頁而留白比較多的頁。
    - 原圖只供複習、不要公開上網的提醒。

## check_coverage.py

```python
#!/usr/bin/env python3
"""逐頁覆蓋檢查：notes.md 的「出處」有沒有涵蓋講義每一頁。
用法: python3 check_coverage.py notes.md L06-1=in/L06-1.pdf L06-2=in/L06-2.pdf ... [--skip L06-1:1,2,83]
出處寫法：*出處：L06-1 p5–8、p12；L06-2 p3*（同一講義可連寫多段頁碼）
"""
import argparse, re, subprocess

ap = argparse.ArgumentParser()
ap.add_argument("md"); ap.add_argument("pdfs", nargs="+"); ap.add_argument("--skip", action="append", default=[])
a = ap.parse_args()
md = open(a.md, encoding="utf-8").read()
covered = {}
for line in re.findall(r"出處[:：]([^\n*]*)", md):
    cur = None
    for tok in re.finditer(r"(L\d+(?:-\d+)?)|p\.?\s*(\d+)(?:\s*[–\-~～]\s*(\d+))?", line):
        if tok.group(1):
            cur = tok.group(1)
        elif cur:
            lo = int(tok.group(2)); hi = int(tok.group(3) or lo)
            covered.setdefault(cur, set()).update(range(lo, hi + 1))
skip = {}
for s in a.skip:
    k, v = s.split(":")
    skip.setdefault(k, set()).update(int(x) for x in v.split(","))
bad = False
for spec in a.pdfs:
    key, pdf = spec.split("=", 1)
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout).group(1))
    miss = sorted(set(range(1, n + 1)) - covered.get(key, set()) - skip.get(key, set()))
    bad |= bool(miss)
    print(f"{key}: {n} 頁，漏 {len(miss)} 頁 {miss}")
print("全部頁面都有對應內容" if not bad else "有漏頁：補內容，或確認是封面／大綱頁／空白頁後加進 --skip")
```

## build_docx.py

```python
#!/usr/bin/env python3
"""notes.md → Word（.docx，主要成品）→ LibreOffice 轉 A4 PDF。Word 與 PDF 是同一份排版。
兩種版型（--mode）：
- sg（詳細解說講義，預設）：封面＋自動目錄、每大節換頁、出處行、老師說框、頁尾「標題 頁碼/總頁數」。
- note（共筆）：沒有封面和目錄；第一頁頂端是標題＋「授課日期　授課教師　撰稿人　審稿人」一行；
  每個 # 部分換頁並重複標題行；## 不換頁；【補充…】段落放成外框方塊；出處寫成 <!-- 出處：… --> 不印出；
  圖較小（最寬 10 cm、最高 6 cm）；頁尾只有頁碼。小節一樣整節不跨頁、圖說跟圖綁在一起（留白、頁數變多沒關係）。
  講義和往年共筆的落差可放在最後一個 # 部分（與往年共筆不同處及其他說明）。
以下說明 sg 版型：
- 第 1 頁封面（@@COVER@@ 區塊）；第 2 頁起 Word 自動目錄（## 大節＋### 小節；「本節相關考古題」不進目錄）。
- LibreOffice 先填好目錄頁碼再存 .docx，再轉 PDF：目錄每列可點、PDF 書籤＝大節／小節。
- 每個 ## 大節換頁；標題接下一段；圖＋圖說＋判讀句＋出處同頁；表格列不斷開、表格整塊不跨頁；
  估計放得進一頁的小節整節不跨頁。
- @@FIG:<檔名>|<圖說>@@；圖後面緊接的一般段落視為「判讀句」（灰色小字，跟圖綁在一起）。
- 整行斜體「*出處：...*」＝出處（小字靠右）。「> **老師說**／**老師強調**」＝老師說（淺底色、左邊線）。
用法: python3 build_docx.py notes.md "sg06_amalgam1_OD_115_Claude.docx" --pdf "sg06_amalgam1_OD_115_Claude.pdf" \
        --footer "sg06 Amalgam I (汞齊一)" [--mode sg|note] [--color 1d4f8c] [--font "Noto Sans CJK TC"]
"""
import argparse, os, re, subprocess, tempfile, time
from pathlib import Path
from PIL import Image
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

FIG_W, FIG_H = 16.0, 12.0            # 圖最寬 16 cm、最高 12 cm
PAGE_H_CM = 29.7 - 1.8 * 2           # 可用版面高度
KEEP_LIMIT_CM = PAGE_H_CM * 0.85     # 小節估計高度低於這個就整節不跨頁


# ---------- 樣式 ----------
def set_font(style, font, size=None, color=None, bold=None, italic=None):
    style.font.name = font
    rpr = style.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.append(rf)
    for k in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(k), font)
    for k in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rf.get(qn(k)) is not None:
            del rf.attrib[qn(k)]
    if size: style.font.size = Pt(size)
    if color: style.font.color.rgb = RGBColor.from_string(color)
    if bold is not None: style.font.bold = bold
    if italic is not None: style.font.italic = italic


def ppr_border(style, side, color, sz=12, space=4):
    ppr = style.element.get_or_add_pPr()
    bdr = ppr.find(qn("w:pBdr"))
    if bdr is None:
        bdr = OxmlElement("w:pBdr"); ppr.append(bdr)
    e = OxmlElement(f"w:{side}")
    for k, v in (("w:val", "single"), ("w:sz", str(sz)), ("w:space", str(space)), ("w:color", color)):
        e.set(qn(k), v)
    bdr.append(e)


def ppr_shade(style, fill):
    ppr = style.element.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    ppr.append(shd)


def outline_none(style):
    ppr = style.element.get_or_add_pPr()
    o = OxmlElement("w:outlineLvl"); o.set(qn("w:val"), "9"); ppr.append(o)


def make_reference(path, font, color, mode="sg"):
    subprocess.run(["pandoc", "-o", str(path), "--print-default-data-file", "reference.docx"], check=True)
    d = Document(str(path))
    st = {s.name: s for s in d.styles}
    for name in ("Normal", "Body Text", "First Paragraph", "Compact", "Block Text", "Table",
                 "Image Caption", "Caption", "TOC Heading"):
        if name in st:
            set_font(st[name], font, size=10.5, color="1f1e1d")
    for name, size in (("Title", 26), ("Heading 1", 20), ("Heading 2", 15), ("Heading 3", 12)):
        if name in st:
            set_font(st[name], font, size=size, color=color, bold=True, italic=False)
            pf = st[name].paragraph_format
            pf.keep_with_next = True
            pf.space_before = Pt(0 if name == "Heading 2" else 12)
            pf.space_after = Pt(6 if name == "Heading 2" else 4)
    st["Heading 2"].paragraph_format.page_break_before = (mode == "sg")
    if mode == "note":
        for name, size in (("Title", 17), ("Heading 2", 13), ("Heading 3", 11.5)):
            st[name].font.size = Pt(size)
        st["Heading 2"].paragraph_format.space_before = Pt(10)
    ppr_border(st["Heading 2"], "bottom", "2F7BD6", sz=12, space=3)
    for name in ("Body Text", "First Paragraph", "Compact"):
        st[name].paragraph_format.space_after = Pt(4)
        st[name].paragraph_format.line_spacing = 1.3
    set_font(st["TOC Heading"], font, size=15, color=color, bold=True)

    def add(name, base="Body Text", **kw):
        s = d.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        s.base_style = st[base]; st[name] = s
        set_font(s, font, **kw)
        return s.paragraph_format

    pf = add("封面科目", size=14, color=color); pf.alignment = WD_ALIGN_PARAGRAPH.CENTER; pf.space_before = Pt(170)
    pf = add("封面資訊", size=12); pf.alignment = WD_ALIGN_PARAGRAPH.CENTER; pf.space_after = Pt(6)
    pf = add("圖"); pf.alignment = WD_ALIGN_PARAGRAPH.CENTER; pf.keep_with_next = True
    pf.space_before = Pt(6); pf.space_after = Pt(0); pf.line_spacing = 1.0
    pf = add("圖說", size=9, color="6b6862"); pf.alignment = WD_ALIGN_PARAGRAPH.CENTER; pf.keep_with_next = True
    pf.space_after = Pt(2)
    pf = add("判讀", size=9.5, color="6b6862"); pf.keep_with_next = True; pf.space_after = Pt(2)
    pf = add("出處", size=8.5, color="6b6862", italic=True); pf.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    pf.space_before = Pt(2); pf.space_after = Pt(8)
    pf = add("老師說", size=10); pf.left_indent = Cm(0.4); pf.right_indent = Cm(0.2)
    ppr_shade(st["老師說"], "F4F6F9"); ppr_border(st["老師說"], "left", "2F7BD6", sz=18, space=6)
    pf = add("考古題標題", size=12, color=color, bold=True); pf.keep_with_next = True
    pf.space_before = Pt(12); pf.space_after = Pt(4); outline_none(st["考古題標題"])
    pf = add("標頭資訊", size=9.5, color="6b6862"); pf.alignment = WD_ALIGN_PARAGRAPH.RIGHT; pf.space_after = Pt(10)
    pf = add("補充框", size=9.5); pf.left_indent = Cm(0.3); pf.right_indent = Cm(0.3)
    for side in ("top", "left", "bottom", "right"):
        ppr_border(st["補充框"], side, "8A8579", sz=6, space=4)
    if "Title" in st:
        st["Title"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        st["Title"].paragraph_format.space_after = Pt(30 if mode == "sg" else 4)
        pf = add("換頁標題", base="Title"); pf.page_break_before = True
    for lvl, size, bold, ind in ((2, 10.5, True, 0), (3, 9.5, False, 0.8)):   # 目錄樣式：排緊
        try:
            s = d.styles[f"TOC {lvl}"]
        except KeyError:
            s = d.styles.add_style(f"TOC {lvl}", WD_STYLE_TYPE.PARAGRAPH); s.base_style = st["Normal"]
        set_font(s, font, size=size, bold=bold)
        s.paragraph_format.space_before = Pt(3 if lvl == 2 else 0)
        s.paragraph_format.space_after = Pt(0)
        s.paragraph_format.line_spacing = 1.15
        s.paragraph_format.left_indent = Cm(ind)
    sec = d.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    sec.top_margin = sec.bottom_margin = Cm(1.8)
    sec.left_margin = sec.right_margin = Cm(1.6)
    d.save(str(path))


# ---------- Markdown 前處理 ----------
def normalize(md):
    md = re.sub(r"^(@@FIG:.*@@|\*出處[:：].*\*)[ \t]*$", r"\n\1\n", md, flags=re.M)
    return re.sub(r"\n{3,}", "\n\n", md)


def fig_size(path):
    w, h = Image.open(path).size
    if FIG_W * h / w > FIG_H:
        return f"height={FIG_H}cm"
    return f"width={FIG_W}cm"


PLAIN = re.compile(r"^(?![#\-\*\|>@【\d]|\s)")   # 一般文字段落（圖後的判讀句）


def preprocess(md, base, mode="sg"):
    md = normalize(md)
    if mode == "note":
        md = re.sub(r"^[ \t]*<!--.*?-->[ \t]*\n", "", md, flags=re.M | re.S)   # 出處註解不印出
        md = re.sub(r"^((?:※)?【補充[^\n]*(?:\n(?!\n)[^\n]*)*)", r'::: {custom-style="補充框"}\n\1\n:::', md, flags=re.M)
    md = re.sub(r"^## 目錄[ \t]*\n(?:[ \t]*\n|[ \t]*\d+\.[^\n]*\n)*", "", md, count=1, flags=re.M)
    md = re.sub(r"^### (本節相關考古題.*)$", r'::: {custom-style="考古題標題"}\n\1\n:::', md, flags=re.M)
    blocks = md.split("\n\n")
    out, i = [], 0
    while i < len(blocks):
        b = blocks[i]
        m = re.match(r"^@@FIG:(.*?)\|(.*?)@@\s*$", b.strip())
        if m:
            f = base / m.group(1)
            out.append(f'::: {{custom-style="圖"}}\n![]({f.as_posix()}){{{fig_size(f)}}}\n:::')
            out.append(f'::: {{custom-style="圖說"}}\n{m.group(2)}\n:::')
            if i + 1 < len(blocks) and PLAIN.match(blocks[i + 1]) and not blocks[i + 1].startswith("*出處"):
                out.append(f'::: {{custom-style="判讀"}}\n{blocks[i + 1]}\n:::')
                i += 1
        else:
            out.append(b)
        i += 1
    md = "\n\n".join(out)
    md = re.sub(r"^\*(出處[:：].*?)\*[ \t]*$", r'::: {custom-style="出處"}\n\1\n:::', md, flags=re.M)

    def teacher(m):
        body = re.sub(r"^> ?", "", m.group(0), flags=re.M)
        return f'::: {{custom-style="老師說"}}\n{body}\n:::\n'
    md = re.sub(r"(?:^> \*\*老師(?:說|強調)\*\*.*\n(?:^>.*\n)*)", teacher, md, flags=re.M)
    return md


PAGEBREAK = '```{=openxml}\n<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n```\n\n'
TOC_FIELD = ('```{=openxml}\n<w:p><w:pPr><w:pStyle w:val="TOCHeading"/></w:pPr><w:r><w:t>目錄</w:t></w:r></w:p>'
             '<w:p><w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r>'
             '<w:r><w:instrText xml:space="preserve"> TOC \\o "2-3" \\h \\z \\u </w:instrText></w:r>'
             '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>（開檔後按「更新目錄」）</w:t></w:r>'
             '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>\n```\n\n')


def note_body(md_text, base):
    """共筆版型：每個 # 部分＝標題＋標頭資訊行，第二個起換頁；不做封面與目錄。"""
    cov = re.search(r"^@@COVER@@[ \t]*\n(.*?)\n@@END@@[ \t]*\n", md_text, flags=re.M | re.S)
    info = []
    if cov:
        for line in cov.group(1).splitlines():
            kv = re.split(r"[:：]", line.strip(), maxsplit=1)
            if len(kv) == 2 and kv[0].strip() in ("授課日期", "授課教師", "撰稿人", "審稿人") and kv[1].strip():
                info.append(f"{kv[0].strip()}：{kv[1].strip()}")
        md_text = md_text.replace(cov.group(0), "")
    line = "　".join(info)
    n = [0]

    def part(m):
        n[0] += 1
        st = "Title" if n[0] == 1 else "換頁標題"
        out = f'::: {{custom-style="{st}"}}\n{m.group(1).strip()}\n:::\n\n'
        return out + (f'::: {{custom-style="標頭資訊"}}\n{line}\n:::\n' if line else "")
    md_text = re.sub(r"^# (.+)$", part, md_text, flags=re.M)
    return preprocess(md_text, base, "note")


def cover_and_body(md_text, base):
    m = re.match(r"\A# (.+)\n", md_text)
    title = m.group(1).strip() if m else ""
    md = md_text[m.end():] if m else md_text
    cov = re.search(r"^@@COVER@@[ \t]*\n(.*?)\n@@END@@[ \t]*\n", md, flags=re.M | re.S)
    rows = []
    if cov:
        for line in cov.group(1).splitlines():
            kv = re.split(r"[:：]", line.strip(), maxsplit=1)
            if len(kv) == 2:
                rows.append((kv[0].strip(), kv[1].strip()))
        md = md.replace(cov.group(0), "")
    head = [f'::: {{custom-style="封面科目"}}\n{v}\n:::\n' for k, v in rows if k == "科目"]
    head.append(f'::: {{custom-style="Title"}}\n{title}\n:::\n')
    head += [f'::: {{custom-style="封面資訊"}}\n{k}：{v}\n:::\n' for k, v in rows if k != "科目"]
    head.append(PAGEBREAK + TOC_FIELD)
    return "\n".join(head) + "\n" + preprocess(md, base)


# ---------- 產出後處理 ----------
def add_footer(d, text, mode="sg"):
    for sec in d.sections:
        p = sec.footer.paragraphs[0] if sec.footer.paragraphs else sec.footer.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        def run(t=None, field=None):
            r = p.add_run(t or ""); r.font.size = Pt(8); r.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
            if field:
                for kind, val in (("begin", None), (None, f" {field} "), ("end", None)):
                    rr = p.add_run(); rr.font.size = Pt(8)
                    if kind:
                        e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), kind)
                    else:
                        e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = val
                    rr._r.append(e)
        if mode == "note":
            run(field="PAGE"); continue
        run(f"{text}　" if text else "")
        run(field="PAGE"); run(" / "); run(field="NUMPAGES")


def est_height(el, d):
    """粗估一個區塊的高度（cm）。"""
    tag = el.tag.split("}")[1]
    if tag == "tbl":
        rows = el.findall(qn("w:tr"))
        h = 0
        for tr in rows:
            cells = tr.findall(qn("w:tc"))
            longest = max((len("".join(t.text or "" for t in c.iter(qn("w:t")))) / max(1, 60 / max(1, len(cells)))
                           for c in cells), default=1)
            h += 0.75 * max(1, int(longest) + 1)
        return h + 0.4
    if el.findall(".//" + qn("w:drawing")):
        ext = el.find(".//" + qn("wp:extent"))
        return (int(ext.get("cy")) / 360000 if ext is not None else 10) + 0.4
    text = "".join(t.text or "" for t in el.iter(qn("w:t")))
    return 0.62 * max(1, -(-len(text) // 48)) + 0.15


def set_keep(el, on=True):
    tag = el.tag.split("}")[1]
    paras = el.iter(qn("w:p")) if tag == "tbl" else [el]
    for p in paras:
        ppr = p.find(qn("w:pPr"))
        if ppr is None:
            ppr = OxmlElement("w:pPr"); p.insert(0, ppr)
        if ppr.find(qn("w:keepNext")) is None:
            k = OxmlElement("w:keepNext"); ppr.insert(0, k)


def style_of(el, d, ids):
    ps = el.find(qn("w:pPr") + "/" + qn("w:pStyle")) if el.tag.endswith("}p") else None
    return ids.get(ps.get(qn("w:val")), "") if ps is not None else ""


def postprocess(path, footer="", mode="sg"):
    d = Document(str(path))
    add_footer(d, footer, mode)
    for t in d.tables:
        tblPr = t._tbl.tblPr
        borders = OxmlElement("w:tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            e = OxmlElement(f"w:{side}")
            e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:color"), "C9C5BD")
            borders.append(e)
        tblPr.append(borders)
        for i, row in enumerate(t.rows):
            trPr = row._tr.get_or_add_trPr()
            trPr.append(OxmlElement("w:cantSplit"))
            if i == 0:
                trPr.append(OxmlElement("w:tblHeader"))
            for c in row.cells:
                for p in c.paragraphs:
                    p.paragraph_format.keep_with_next = True
                    p.paragraph_format.space_after = Pt(1)
                    for r in p.runs:
                        r.font.size = Pt(9.5)
    ids = {s.style_id: s.name for s in d.styles}
    for el in list(d.element.body.iterchildren()):      # pandoc 留下的空段落（只有 pPr）會撐出空白、打斷同頁串接
        if el.tag == qn("w:p") and not any(c.tag != qn("w:pPr") for c in el):
            d.element.body.remove(el)
    body = [el for el in d.element.body.iterchildren() if el.tag in (qn("w:p"), qn("w:tbl"))]
    groups, cur = [], []                                # 小節整節不跨頁：以 Heading 3／考古題標題為界
    for el in body:
        name = style_of(el, d, ids)
        if name in ("Heading 2", "Heading 3", "考古題標題"):
            if cur: groups.append(cur)
            cur = [el]
        else:
            cur.append(el)
    if cur: groups.append(cur)
    for t in d.tables:                                  # 一頁放不下的表格：只保留列不斷開，不硬串成一整塊
        if est_height(t._tbl, d) > KEEP_LIMIT_CM:
            for row in t.rows[1:]:
                for c in row.cells:
                    for p in c.paragraphs:
                        p.paragraph_format.keep_with_next = None
    kept = 0
    for g in groups:
        if style_of(g[0], d, ids) not in ("Heading 3", "考古題標題"):
            continue
        if sum(est_height(e, d) for e in g) < KEEP_LIMIT_CM:
            for e in g[:-1]:
                set_keep(e)
            kept += 1
    s = d.settings.element
    uf = OxmlElement("w:updateFields"); uf.set(qn("w:val"), "true"); s.append(uf)
    d.save(str(path))
    return kept


# ---------- LibreOffice：更新目錄、存回 docx、轉 PDF ----------
def finalize(docx, pdf, font):
    import uno
    from com.sun.star.beans import PropertyValue

    def prop(n, v):
        p = PropertyValue(); p.Name, p.Value = n, v; return p
    port = 2002 + os.getpid() % 1000
    prof = tempfile.mkdtemp()
    proc = subprocess.Popen(["soffice", f"-env:UserInstallation=file://{prof}", "--headless", "--norestore",
                             "--nologo", f"--accept=socket,host=127.0.0.1,port={port};urp;"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        local = uno.getComponentContext()
        resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
        ctx = None
        for _ in range(120):
            try:
                ctx = resolver.resolve(f"uno:socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext")
                break
            except Exception:
                time.sleep(0.5)
        desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
        url = uno.systemPathToFileUrl(os.path.abspath(docx))
        doc = desktop.loadComponentFromURL(url, "_blank", 0, (prop("Hidden", True),))
        idx = doc.getDocumentIndexes()
        for _ in range(2):   # 跑兩次：第一次目錄長度改變會影響後面頁碼
            for i in range(idx.getCount()):
                idx.getByIndex(i).update()
            doc.refresh()
        doc.storeToURL(url, (prop("FilterName", "MS Word 2007 XML"),))
        if pdf:
            fd = uno.Any("[]com.sun.star.beans.PropertyValue", tuple([
                prop("ExportBookmarks", True), prop("ExportNotes", False),
                prop("UseTaggedPDF", True), prop("Quality", 90), prop("ReduceImageResolution", True),
                prop("MaxImageResolution", 220)]))
            doc.storeToURL(uno.systemPathToFileUrl(os.path.abspath(pdf)),
                           (prop("FilterName", "writer_pdf_Export"), prop("FilterData", fd)))
        n = idx.getCount()
        doc.close(True)
        return n
    finally:
        proc.terminate()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("md"); ap.add_argument("out")
    ap.add_argument("--pdf", default="")
    ap.add_argument("--font", default="Noto Sans CJK TC")
    ap.add_argument("--color", default="1d4f8c")
    ap.add_argument("--footer", default="")
    ap.add_argument("--mode", choices=("sg", "note"), default="sg")
    a = ap.parse_args()
    global FIG_W, FIG_H
    if a.mode == "note":
        FIG_W, FIG_H = 10.0, 6.0
    md_path, out = Path(a.md).resolve(), Path(a.out)
    with tempfile.TemporaryDirectory() as td:
        ref = Path(td) / "ref.docx"
        make_reference(ref, a.font, a.color, a.mode)
        src = Path(td) / "in.md"
        text = md_path.read_text(encoding="utf-8")
        body = note_body(text, md_path.parent) if a.mode == "note" else cover_and_body(text, md_path.parent)
        src.write_text(body, encoding="utf-8")
        subprocess.run(["pandoc", str(src), "-f", "markdown+pipe_tables+raw_attribute", "-o", str(out),
                        "--reference-doc", str(ref), "--resource-path", str(md_path.parent)], check=True)
    kept = postprocess(out, a.footer, a.mode)
    n = finalize(out, a.pdf, a.font)
    print(f"ok {out}（目錄 {n} 個，整節不跨頁的小節 {kept} 個）" + (f" → {a.pdf}" if a.pdf else ""))


if __name__ == "__main__":
    main()
```

## 已知注意事項

- 大節超過一頁時沒辦法整節放同一頁，只能在小節之間換頁；整頁投影片圖（最高 12 cm）也常讓下方留白。要跟使用者說明。
- 自訂標記不要用 `<<...>>`，markdown 會把它當成 HTML 標籤吃掉。請用 `@@...@@`。
- 出處行必須是獨立段落、整行斜體、以「出處：」開頭，否則不會套用出處樣式，覆蓋檢查也抓不到。
- 判讀句要**緊接在 @@FIG 後面**、是一般文字段落（不是清單、表格、【補充】），才會綁在圖下。
- `【老師說】` 引文要以 `> **老師說**` 或 `> **老師強調**` 開頭，才會套用「老師說」樣式。
- build_docx.py 裡的 `--mode note`（舊的精簡共筆版型）已不使用，一律用預設的 sg 版型。
- 「本節相關考古題」標題用 `### 本節相關考古題`，腳本會自動排除在目錄與書籤之外。
- pandoc 會在自訂樣式區塊之間留下空段落，腳本會刪掉（不刪的話會撐出空白、打斷不跨頁）。
- 工作環境不能用 `rm` 清縮圖資料夾時，每次檢查換一個新的輸出資料夾名稱即可。
- pip 和 npm 可能連不上網路。只用預裝的套件。