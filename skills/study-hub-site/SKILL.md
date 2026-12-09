---
name: "study-hub-site"
description: "把各科讀書網站的連結做成一頁入口站（考前小窩）：科目圖卡與手繪插圖、期中期末連結分兩排、每科考試倒數可自己改、底下附網頁製作教學面板；要新增或修改連結、換風格，或產生 GitHub Pages 鏡像版的入口站時也用。"
---

# 讀書網站入口站（模板＋data.json）

入口站＝**固定模板**（版面與程式）＋ **data.json**（標題、科目卡、連結、教學面板）＋ **theme.css**（風格），再用 build 腳本組裝成單一 HTML。**新增或改連結只改 data.json，換風格只改 theme.css，不重寫模板程式。**

同一份 data.json 可以組出兩個版本：`--target claude`（連結指向 Claude artifact）與 `--target pages`（連結指向 GitHub Pages 的本地資料夾），每筆連結兩個網址寫在一起，所以加一個網站只要加一筆。

這份技能要能直接給別人用：技能與模板裡不寫特定學校、作者或既有網站的名字，所有內容都從 data.json 來。

## 工具組（`<kit>` 的來源見「正本與同步」：有 `github-sync` 時是 GitHub 正本，沒有時是技能內同樣結構的檔案）
- `assets/template.html`：模板（版面 CSS、插圖圖庫、渲染與倒數程式）。
- `assets/themes/*.css`：風格範例（xiaowo 淺綠小窩原色、slate 冷灰藍、pastel 粉彩、warriors 勇士隊黃藍、christmas 聖誕節日用）。
- `references/schema.md`：data.json 與 theme.css 規範，寫資料前必讀。
- `references/example-data.json`：三科的範例資料（通用、不含課程內容）。
- `scripts/build.py`：`python3 <kit>/scripts/build.py <kit>/assets/template.html data.json theme.css out/index.html [--target claude|pages] [--allow-missing]`；會先跑 validate.py，有錯就不輸出。
- `scripts/validate.py`：檢查 data.json（`--template` 可指定模板，用來核對插圖 id）。

## 正本與同步（重要）
**GitHub 的事都照 `github-sync` 技能**：工具組正本與這學期小窩 data.json 的位置、取正本、小窩專用的同步清單、開新學期 repo，以及開工問答裡 GitHub 那題，都寫在那份。**寫開工問題清單之前就先載入它**。小窩的 Pages 版本來就放在 GitHub，所以這份技能幾乎每次都會用到 `github-sync`。沒有 `github-sync` 時只能做 Claude 版：`<kit>` 用技能內同樣結構的檔案（回報時說明可能比正本舊），data.json 從線上小窩（Artifact `read_file`）讀回，拿不到就讀 `index.html` 裡 `<script id="site-data">` 的內容，**不要憑印象重打**。

**改工具組：先改正本，再鋪出去。** 改模板、規範、腳本或配色範例時，先改正本，再照 `github-sync` 的小窩同步清單鋪到各處。**模板與規範同代**：模板的改動若影響 data.json 的寫法，同一次就把 `references/schema.md` 對應的段落改好一起更新。

**兩個版本一起更新**：改了 data.json（新增連結、改考試日期、改風格）之後，Claude 版與 Pages 版**同一次都要重新 build 並鋪上去**，只更新一邊會讓兩個入口站內容不一致。Pages 版缺 `pages` 路徑的連結會讓 build 停下來；該網站還沒上架 Pages 時，照使用者的決定選一種：先把它上架、或這次用 `--allow-missing` 讓它暫時不出現在 Pages 版（要寫進「待你確認」）。

**新學期開新小窩**：新學期的網站要放進新的學期 repo（命名規則照 `github-sync`），小窩也跟著開新的 `study-hub-site-<新學期>/`：以上學期的 data.json 為底（科目、連結、考試日期換成新學期的，`panelTitle` 改新學期代號，`contact.email` 換成開工時回答的聯絡信箱），**`storageKey` 與 `dbDoc` 加上學期代號換新**（例 `exam-dates-1152`），舊學期改過的考試日期才不會帶到新學期；Claude 版發布成**新的 artifact**（不覆蓋上學期的），網址寫進新 repo 的 README；Pages 版、`kit/`、根目錄跳轉照同步清單放進新 repo。上學期的小窩留在原 repo 不動。新學期 repo 照 `github-sync` 的「開新學期 repo」開。

**模板只能有一份**：為某一次需求加的版面調整一律回寫正本，不開分支模板；只有某個站要的差異做成 data.json 裡的欄位或開關。

## 開始前一次問完
1. **這次要做什麼**（預設改這學期的小窩；要開新學期的小窩就問新學期代號、科目與**聯絡信箱要用哪個**（列出上學期的信箱當預設選項；不要聯絡信箱就拿掉 `contact`），照「新學期開新小窩」做；第一次做小窩也要問聯絡信箱）：新增連結（哪一科、按鈕文字、期中還是期末那一排、網址）／改連結或刪連結／改考試日期／換風格／新增一科／只是重新 build 兩個版本。
2. **連結的兩個網址**：Claude artifact 網址，以及它在學期 repo 裡的資料夾名（例 `micro-b1-final-quiz/`，查該 repo 的 README 表格）；還沒上架 Pages 就問要先上架還是這次先不放進 Pages 版。
3. **新增一科時**：科目名、圖卡底色（blue／yellow／rose／lilac／mint／peach／sky）、插圖（列出圖庫讓使用者挑，或請他描述要畫什麼）、期中與期末考試日期。
4. **風格**：要換才問。有 ui-color-styles 技能時用它列出收藏的風格讓使用者選；沒有時提供 `assets/themes` 的四種讓他挑，或請他描述、給顏色碼，整理成配色摘要（底色、主色、期中按鈕色、螢光底、深色模式）確認後才開工。**依節日換樣式**（使用者說「換成〈節日〉」「換回原樣」）：照學期 repo README 的「小窩樣式（依節日更換）」表換 theme.css 與 `site` 的 `mascot`／`mascotAlt`／`decor`，新節日做好後在表上加一列（配色存進正本 `assets/themes/`），原樣那一列不要刪。
5. **網站名稱與版本**：要改 `site.title` 才問。**Artifact 的網站名稱與 `site.title` 要一字不差相同**，改名時兩邊一起改；入口站本體不加版本號（使用者 2026-11-28 決定）。
6. **要發布到哪**：Claude 版小窩、Pages 版、兩個都要（預設兩個都要）。
7. **GitHub**：**一律問**，問法（把這次會動到的 repo 全部列出來）照 `github-sync` 的「開工問答」；沒有 `github-sync` 就不問，只做 Claude 版。

## 問答規則（問完才開工，開工後不中斷）
使用者多半不會守在電腦前等著回答，所以問題全部集中在最前面，之後一路做到完。**第一則回覆就是那份問題清單**（含 GitHub 那題），收到回答後才拿正本、改資料、build、發布、同步，中間不再停下來問。

- **所有要問的事情都在開工前一次問完**，用一則訊息列完（有選項工具就讓使用者點）。開工前沒想到、開工後才發現要問的，就是沒問到——不要事後補問。
- 開工後才出現的不確定（網址對不起來、某科還沒上架 Pages、插圖圖庫沒有合適的圖…）**不要停下來問**：規則裡有指定的照規則做，沒指定的用最合理的做法，繼續做到完。
- 這些決定全部收進回報最後的**「待你確認」編號清單**，`1.` `2.` `3.` 依序編號，一條一個決定，每條寫三件事：①遇到什麼（指明哪一科、哪一顆按鈕）②我怎麼處理 ③要改的話會變成怎樣。清單放在回報最後、獨立一段；真的沒有就寫「無」。
- **唯一可以停下來的情況**是不問就會做出無法復原的動作：要覆蓋另一個網址、要關閉或開啟分享、要刪掉網站。這時把其他能做的都做完，只留那一步等回答。
- 問過但使用者沒回答就離開時，不要卡在那裡：取最合理的預設值做完，在回報第一行寫清楚用了哪些預設值。

## 模板已內建的功能（不要改，改了要走「改工具組」的流程回寫正本）
- 標題（每行一個 span、指定那一行加螢光底）、吉祥物與對話泡泡、四角暈染背景。
- 科目卡：圖卡插圖＋底色、科目名與小字、期末（綠色）與期中（深色）兩排連結按鈕、自動產生的替代文字。
- 每科考試倒數：自動選最近一次還沒到的考試，7 天內轉警示色，考完顯示「已考完」；「改考試日期」視窗可改每科期中期末、恢復預設，存 localStorage（載入時用 `navigator.storage.persist()` 申請瀏覽器持久保存，減少本機的考試日期被自動清掉（被拒也照常運作）），在 Claude 裡登入還會存進帳號、換裝置接得上。
- 聯絡信箱（data.json 的 `contact`，可省）：連結面板下、教學面板上方的開闔方塊，打開是可點的信箱與一句說明。
- 「網頁製作教學」面板：讀 `kitBase` 底下各工具組的提示詞與模板，提供複製提示詞、下載模板（Claude 外改用瀏覽器下載）、複製模板，並顯示每組的更新時間與變更。
- 深色模式（跟系統或 `data-theme`）、手機兩欄／單欄版面、safe-area、reduced-motion。
- 連結全部 `target="_blank" rel="noopener"`（`site.newTab: false` 可改成同一頁開啟）。
- 節慶裝飾（data.json 的 `site.decor`，可省）：`"christmas"`＝頂端閃爍燈串、飄雪（減少動態時關閉）、連結面板左上角冬青；吉祥物另有 `mascot-santa`（戴聖誕帽）。只加裝飾、不改配色，節日過後把 `decor` 拿掉、吉祥物換回即可。

## 流程
1. 問完上面那份清單，等回答。
2. 照 `github-sync` 的「取正本」拿 `<kit>`（＝`skills/study-hub-site/`）與這學期的 data.json，讀 `references/schema.md`。
3. 改 `study-hub-site-<學期>/data.json`：新增或修改 `subjects` 裡那一筆 `links`（`claude` 與 `pages` 一起填）／新增一張科目卡／改 `exam` 日期；**`id`、`storageKey`、`dbDoc` 不要動**，動了使用者改過的考試日期會不見。
4. `python3 <kit>/scripts/validate.py study-hub-site-<學期>/data.json --template <kit>/assets/template.html` 先過一次。
5. build 兩個版本：`--target claude` 給小窩、`--target pages` 給發布站（Pages 版缺網址時依第 2 題的回答處理）。
6. 自我檢查：兩個版本的科目卡數、連結數與 data.json 一致；倒數顯示正常；教學面板三組都在。
7. 發布 Claude 版回原網址、推 Pages 版，再照 `github-sync` 的小窩同步清單把正本、小窩備份、Pages、帳號技能一一對齊。
8. 回報：各處更新了什麼、兩個版本的網址、最後一段「待你確認」編號清單。
