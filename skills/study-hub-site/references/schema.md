## data.json 規範（study-hub-site/1）

入口站＝**固定模板**（版面與程式）＋ **data.json**（標題、科目卡、連結、教學面板）＋ **theme.css**（風格）。改風格只改 theme.css，新增或改連結只改 data.json，**不要改模板**。所有文字用台灣繁體中文；`howto.steps`、`howto.note` 可含簡單 HTML，其餘一律純文字。

用 build 時 `build.py` 會先跑 `scripts/validate.py` 檢查這份規範：❌ 錯誤（網站會壞掉或違反規範）就不輸出網站；⚠️ 提醒照樣輸出，確認是故意的就可以留著。

### 最上層
```json
{
 "schema": "study-hub-site/1",
 "site": {...}, "subjects": [...], "contact": {...}, "howto": {...}
}
```
**必填**：`site`、`subjects`。`contact` 省略時不出現聯絡信箱方塊；`howto` 省略時整個教學面板不出現。

### site（網站設定）
| 欄位 | 說明 |
|---|---|
| title | **必填**。網頁名稱（瀏覽器分頁與 Artifact 標題），兩邊要一字不差相同 |
| heading | 大標，一個元素一行，例 `["CMUD45","考前小窩"]`；省略時用 title。最多 3 行 |
| headingEm | 可省（＝最後一行）。哪一行加螢光底，0 起算 |
| lede | 可省。大標下的一句說明 |
| mascot | 可省（＝`mascot-graduate`）。標題旁吉祥物，用圖庫 id（見下）、直接寫 SVG 內容，或 `"none"` 不顯示 |
| mascotAlt | 可省。吉祥物的替代文字（給螢幕朗讀） |
| bubble | 可省。吉祥物旁的對話泡泡，例 `考試加油！`；空著就不顯示 |
| panelTitle | 可省。連結面板左上的標題，例學期代號 `1151`；省略時標題與小圓點都不顯示 |
| storageKey | **必填**。瀏覽器存檔前綴（自訂考試日期存這裡），英數小寫加連字號。**發布後永遠不可改**，否則使用者改過的日期會不見 |
| dbDoc | 可省（＝`examDates`）。帳號存檔名稱。**發布後永遠不可改** |
| newTab | 可省（＝true）。連結是否開新分頁 |
| decor | 可省（＝不裝飾）。節慶裝飾：`"christmas"`＝頂端閃爍燈串、飄雪（減少動態時關閉）、連結面板左上角冬青；`"none"` 或省略＝不裝飾。只加裝飾，不改配色（配色另外換 theme.css） |
| pagesBase | 可省。`--target pages` 時加在每個 `pages` 路徑前面的前綴，例 `"/"`；小窩放 repo 根目錄時留空 |

`site.target` 由 build.py 自己寫入（`claude`／`pages`），不要手寫。

### subjects（科目卡，依陣列順序排）
```json
{"id":"pharm","name":"藥理學 B1","tile":"blue","art":"art-capsule",
 "exam":{"mid":"2026-10-28","fin":"2026-12-23"},
 "rows":[{"style":"final","links":[{"label":"期末刷題","claude":"https://claude.ai/artifact/XXXX","pages":"pharm-b1-final-quiz/"}]},
         {"style":"mid","links":[{"label":"期中刷題","claude":"https://claude.ai/artifact/YYYY","pages":"pharm-b1-mid-quiz/"}]}]}
```
| 欄位 | 說明 |
|---|---|
| id | **必填**，英數小寫加連字號，不可重複；考試日期的存檔用它當鍵，**發布後不要改** |
| name | **必填**。卡片上的科目名，也會組成連結的替代文字（開啟{name}{label}網站） |
| note | 可省。科目名下的小字說明 |
| tile | 可省（＝blue）。圖卡底色：`blue`／`yellow`／`rose`／`lilac`／`mint`／`peach`／`sky` |
| art | 可省（＝`art-plain`）。圖卡插圖，用圖庫 id（見下）或直接寫 SVG 內容（`<` 開頭，viewBox 0 0 140 112） |
| exam | 可省。`{"mid":"","fin":""}`，`YYYY-MM-DD`。有任何一科寫了 exam，面板右上才會出現「改考試日期」按鈕。兩個都空著會顯示「考試日期未設定」 |
| rows | 連結列，依陣列順序由上到下。`style`：`final`＝綠色按鈕（期末那一排）、`mid`＝深色按鈕（期中那一排） |

### links（每一顆連結按鈕）
| 欄位 | 說明 |
|---|---|
| label | **必填**。按鈕文字，例 `期末刷題`；網站上會自動加上 ↗ |
| claude | Claude 版要用的完整網址（`https://claude.ai/artifact/...`） |
| pages | GitHub Pages 鏡像版要用的本地路徑，結尾加 `/`，例 `micro-b1-final-quiz/`（＝該網站在發布 repo 裡的資料夾名） |
| url | 可省。直接指定網址，兩個版本都用它（外部連結用這個） |

**同一筆連結兩個網址**：`--target claude` 取 `claude`、`--target pages` 取 `pages`，所以新增一個網站只要在這裡加一筆、兩個欄位一起填，兩個版本的入口站都會有。該版本沒填網址的連結，build 會停下來列出清單（加 `--allow-missing` 才會略過不顯示）。

### contact（聯絡信箱，可省）
```json
{"title":"聯絡信箱","email":"someone@example.com","text":"想增加的考古題或有改善建議可以來信"}
```
在連結面板下、教學面板上方顯示一個開闔方塊（預設收合），打開後是可點的信箱（`mailto:`）和一句說明。
| 欄位 | 說明 |
|---|---|
| email | **必填**。信箱，純文字 |
| title | 可省（＝`聯絡信箱`）。方塊標題 |
| text | 可省。信箱下的一句說明，純文字 |

### howto（網頁製作教學面板，可省）
```json
{"title":"網頁製作教學","kitBase":"kit/",
 "steps":["選下面要做的網站種類，按<b>「複製提示詞」</b>。", "..."],
 "note":"需要能執行程式、上傳檔案的 Claude 環境…",
 "kits":[{"id":"exam-quiz-site","title":"刷題網站","blurb":"考古題逐選項詳解、錯題本、記憶曲線複習"}]}
```
- `kits[].id` 是工具組資料夾名，面板會去 `kitBase + id + /` 底下讀 `references/prompt.md`、`references/schema.md`、`assets/template.html`，組出提示詞與內嵌提示詞的模板給人複製、下載；`kitBase` 要以 `/` 結尾。
- `kitBase + manifest.json` 的 `kits[id].updatedAt`、`changes` 會顯示在每個種類旁邊。
- 這些檔案要和入口站一起放上去（Artifact 的 `kit/`、Pages 的同名資料夾），沒放的話面板會顯示「提示詞讀取失敗」。

### 插圖圖庫
科目卡（viewBox 0 0 140 112）：`art-plain`（笑臉牙齒＋星星）、`art-capsule`（抱膠囊）、`art-mask`（戴口罩＋愛心）、`art-magnifier`（拿放大鏡）、`art-microscope`（顯微鏡）、`art-shield`（舉盾牌擋細菌）、`art-mirror`（補好的牙＋口鏡）、`art-goggles`（護目鏡＋碼錶）、`art-book`（翻書）、`art-tooth-chart`（看圖表）。
吉祥物（viewBox 0 0 150 140）：`mascot-graduate`（戴學士帽拿鉛筆）、`mascot-wave`（揮手）、`mascot-santa`（戴聖誕帽）。
圖庫不夠時在模板的 `<defs>` 裡加一個 `<g id="art-名字">`（**要回寫正本**），或直接把 SVG 內容寫進 `art`。插圖用的 class：`ln`（線條）、`nf`（不填色）、`tooth`、`eye`、`shine`、`blush`、`coral`、`blue`、`yellow`、`green`、`purple`、`grey`、`white`；共用零件 `#tooth-body`、`#tooth-eyes`、`#tooth-smile`、`#tooth-happy` 用 `<use href="#...">` 疊。

### theme.css（風格）
只寫 CSS 變數，不寫版面。照 `assets/themes/xiaowo.css` 的結構給三段：`:root`（淺色）、`@media (prefers-color-scheme: dark) :root:not([data-theme="light"])`、`:root[data-theme="dark"]`（後兩段內容相同）。

| 變數 | 用在哪 |
|---|---|
| `--bg` `--wash` | 頁面底色、四角的暈染 |
| `--panel` `--border` `--card` | 面板、框線、卡片底 |
| `--ink` `--ink-soft` | 主要文字、次要文字 |
| `--green` | 主色：小圓點、期末按鈕、focus 外框 |
| `--highlight` | 大標的螢光底 |
| `--bubble` `--bubble-ink` | 期中按鈕與對話泡泡的底色／文字色 |
| `--btn-final-ink` `--green-ink` | 期末按鈕文字色、倒數天數的字色 |
| `--warn` | 快考試了的倒數顏色（7 天內） |
| `--shadow` | 面板陰影 |
| `--tile-blue` … `--tile-sky` | 七種圖卡底色 |
| `--art-line` `--art-tooth` `--art-blush` `--art-coral` `--art-blue` `--art-yellow` `--art-green` `--art-purple` `--art-grey` | 插圖用色；牙齒本體（`--art-tooth`）在兩種模式都保持白色 |
| `--sans` | 字體 |

深色模式至少要覆蓋 `--bg` `--wash` `--panel` `--border` `--card` `--ink` `--ink-soft` `--green` `--highlight` `--bubble` `--bubble-ink` `--btn-final-ink` `--green-ink` `--warn` `--shadow` 與七個 `--tile-*`，並加 `color-scheme: dark`。
