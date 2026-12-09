---
name: "ui-color-styles"
description: "製作網站、頁面、簡報或其他有介面的成品，要決定配色與風格時使用：列出使用者收藏的風格（如勇士隊黃藍）供選擇並照樣套用；使用者要收藏新風格時也用。"
---

# 介面顏色風格庫

這裡收藏使用者喜歡的介面風格。做網站或其他有介面的成品前，先從這裡讓使用者選，再照選到的風格製作。

## 選擇風格

1. 使用者這次已明確指定風格時，直接照做，不用再問。
2. 其他情況，開始設計前用 AskUserQuestion 問一次要用哪個風格：列出下方「風格清單」的每一個名稱，並加上「試新的風格」選項。每個選項用一句話描述顏色和感覺。只有一個收藏時也要問。
3. 使用者選「試新的風格」時，先問想要的感覺或顏色，再依內容設計。
4. 同一個成品後續修改時沿用已選的風格，不重複問。

其他 skill 有指定配色時：使用者要求的優先，其次依該 skill 的規定。該 skill 寫明要問使用者風格時，就用這裡的清單來問。

## 套用方式

- 每個風格的定義就是下面寫的色彩 token、字體與元件說明，照著做就對。不放參考網站連結：連結會失效，讀一次也要多花不少 token。需要補細節時，把節裡的說明寫清楚，而不是指向某個成品。
- **網站與頁面**：直接使用該風格的色彩 token、字體與元件樣式，淺色與深色模式都要做。
- **其他有介面的成品**（例如簡報、文件、儀表板、圖表）：沿用主色、強調色、文字色與背景色，版面依成品類型調整。有專屬範本或設計系統時，把顏色對應過去，但不破壞範本結構。
- **內容本身的語意色**（例如解剖圖的組織顏色、圖表資料色）可以不受風格限制，但要和整體協調。
- 風格名稱只用來識別配色。成品裡不要放球隊或品牌的名稱、標誌、吉祥物，除非使用者本來就要做相關內容。
- 完成後確認文字對比足夠，特別是金黃色上的文字。

## 收藏新風格

使用者說喜歡某個試出來的風格、要加進來時：

1. 問這個風格要叫什麼名字（使用者已取名就不用問）。
2. 從實際做好的成品取出確切的色碼、字體與元件樣式，不要憑印象寫；成品就在這個對話裡就直接用手邊的原始檔，只有在找不到原始檔時才用 Artifact 的 read 讀已發布的頁面。寫進來的內容要完整到不需要再回頭看那個成品，並且不放該成品的連結。
3. 讀完這份 SKILL.md，依下方同樣的格式新增一節，舊的風格都保留。
4. 用 propose_skills 提出完整新版，提醒使用者要按儲存才生效。

修改或刪除既有風格，也要使用者明確要求，流程相同。只因為使用者這次試了某個風格，不會自動加入。

## 風格清單

### 勇士隊黃藍

**感覺**：皇家藍墨色搭金黃標籤帶，冷灰格線底。清楚、有精神，適合讀書與工具類介面。

**色彩 token**

```css
:root{
  --bg:#eef1f6;--grid:#e1e6ee;--surface:#ffffff;--surface2:#f1f4f9;
  --ink:#1b2433;--muted:#5c6678;--line:#d5dce7;
  --dam:#1d428a;--dam-soft:#e2e9f6;--on-dam:#ffffff;
  --red:#7d5a00;--red-soft:#fff2c7;
  --blue:#2563c9;--blue-soft:#e1ecfb;
  --amber:#7d5a00;--amber-soft:#fdf0cc;
  --mask:#b9c4d6;
  --good:#18794a;--good-soft:#dcf1e5;
  --bad:#bf3329;--bad-soft:#fbe1de;
  --gold:#ffc72c;--on-gold:#1b1606;
  --sans:"PingFang TC","Microsoft JhengHei","Noto Sans TC",system-ui,sans-serif;
  --mono:ui-monospace,SFMono-Regular,Menlo,Consolas,"Courier New",monospace;
}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
  --bg:#10141c;--grid:#171c26;--surface:#1a2030;--surface2:#232b3d;
  --ink:#e8edf5;--muted:#a2acbf;--line:#323c52;
  --dam:#7fa6ee;--dam-soft:#1f2f52;--on-dam:#1a2030;
  --red:#f1c967;--red-soft:#3a3112;
  --blue:#8fb8ff;--blue-soft:#1d3157;
  --amber:#f1c967;--amber-soft:#3b3118;
  --mask:#46536e;
  --good:#6fd39f;--good-soft:#163a28;
  --bad:#f39088;--bad-soft:#46211e;
  --gold:#ffc72c;--on-gold:#1b1606;
  color-scheme:dark;
}}
```

`:root[data-theme="dark"]` 也要放同一組深色值，讓手動切換可用。

**用色**
- 主色 `--dam`（皇家藍 #1d428a）：連結、主要按鈕、小標題、重點字。
- 強調色 `--gold`（金黃 #ffc72c）：標籤帶、徽章、必看標記。上面的文字一律用 `--on-gold`。
- `--blue`：次要標籤與進度條。`--good`、`--bad`：答對答錯或成功失敗。`--amber`：提醒與疑誤。

**字體**：只用系統字體 `--sans`，不另外載入網路字型；數字、代號、頁碼用 `--mono`。內文 16px、行高 1.7。

**元件**
- 背景：`--bg` 加 28px 格線。`background-image:linear-gradient(var(--grid) 1px,transparent 1px),linear-gradient(90deg,var(--grid) 1px,transparent 1px);background-size:28px 28px`
- 標題區：白色卡片，圓角 18px，淡藍陰影 `0 10px 30px -18px rgba(20,40,90,.35)`。頂部金黃標籤帶用等寬粗體小字，左寫學校或類別與作者、右寫範圍，並加斜紋 `repeating-linear-gradient(135deg,rgba(255,255,255,.18) 0 6px,transparent 6px 12px)`。
- 大標：粗體，字距 .02em，重點字用 `--blue`，版本號用小字等寬灰色接在後面。
- 卡片：`--surface` 底、1px `--line` 邊框、圓角 14px、`box-shadow:0 1px 0 var(--line)`。
- 按鈕：膠囊形（圓角 999px），1.5px `--line` 邊框，選中時 `--dam-soft` 底加 `--dam` 邊框與字色；主要按鈕 `--dam` 底。
- 焦點框：3px `--gold`。
- 倒數或重點數字：金黃方塊加斜紋，等寬粗體大字；進度用 `--dam` 圓環。
- 提示框：淡色底加 4px 左邊框，提醒用 `--amber`，重點用 `--gold`。

### 米黃手帳

**感覺**：米黃方格紙底、奶油白卡片，淡藍紙膠帶與螢光筆底線，主要按鈕是咖啡墨色。溫暖、像手寫筆記本，適合讀書複習類介面。

**色彩 token**

```css
:root{
  --paper:#FAF4E4;--grid:#EADFC4;--surface:#FFFDF6;--surface2:#F4ECD8;
  --ink:#332E26;--muted:#7A6F5C;--line:#DED0B2;
  --blue:#2F6FD0;--blue-soft:#DCE8FA;
  --red:#D1543F;--red-soft:#FAE2DB;
  --green:#5F8B57;--green-soft:#E2EEDE;
  --hi:#F7D257;--hi-soft:#FCEFC2;--hi-ink:#8A6A10;
  --tape:#BFD9E6;--mask:#D9CCAE;
  --good:#3F7A46;--bad:#B8422F;
  --main:#6B4F2A;--on-main:#FFFDF6;
  --sans:"PingFang TC","Microsoft JhengHei","Noto Sans TC",system-ui,sans-serif;
  --hand:ui-rounded,"SF Pro Rounded","Arial Rounded MT Bold","PingFang TC","Microsoft JhengHei",system-ui,sans-serif;
  --mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
  --paper:#15130F;--grid:#1E1B15;--surface:#211E17;--surface2:#2B271E;
  --ink:#EFE7D5;--muted:#A99C84;--line:#3D3729;
  --blue:#7FAEF2;--blue-soft:#1E2C44;
  --red:#F0917E;--red-soft:#3C241E;
  --green:#8FBE86;--green-soft:#1F2E1D;
  --hi:#F7D257;--hi-soft:#3B3014;--hi-ink:#F0CB64;
  --tape:#35505C;--mask:#4A4334;
  --good:#7FC08A;--bad:#F08E78;
  --main:#E2C393;--on-main:#2A2116;
  color-scheme:dark;
}}
```

`:root[data-theme="dark"]` 也要放同一組深色值，讓手動切換可用。

**用色**
- 主要按鈕 `--main`（咖啡墨 #6B4F2A）：開始、看答案、下一題這類每個畫面最主要的動作，上面的字用 `--on-main`。主要按鈕不要用藍色。
- `--blue`（#2F6FD0）：連結、選中的分頁、進度數字與進度條、次要標籤、提示框。
- 強調色 `--red`（磚紅 #D1543F）：章號、倒數數字、必考標籤、共筆疑誤提示。
- 螢光黃 `--hi`（#F7D257）：大標重點字的螢光筆底線、選中按鈕、焦點框、口訣框；黃底上的字用 `--hi-ink` 或深色 #2E2A24。
- `--green`：老師補充、答對；`--red`：答錯。`--hi-soft` 加 `--hi-ink`：考過標籤。
- `--tape`：卡片上方的紙膠帶；`--mask`：遮重點的色塊。

**字體**：只用系統字體，不另外載入網路字型。內文 `--sans` 16.5px、行高 1.75；數字、代號、頁碼、版本號用 `--mono`；章號與口訣用 `--hand`（系統圓體）。

**元件**
- 背景：`--paper` 加 26px 方格線。`background-image:linear-gradient(var(--grid) 1px,transparent 1px),linear-gradient(90deg,var(--grid) 1px,transparent 1px);background-size:26px 26px`
- 卡片：`--surface` 底、1.5px `--line` 邊框、圓角 4px（方正像紙片）、硬陰影 `box-shadow:2px 3px 0 var(--line)`。
- 紙膠帶：卡片左上 76×22px 的 `--tape` 長條，`top:-11px;left:22px`，旋轉 -2.5deg、透明度 .85，加斜紋 `repeating-linear-gradient(135deg,rgba(255,255,255,.3) 0 5px,transparent 5px 10px)`。
- 大標：900 粗體，重點字加螢光筆底線 `background:linear-gradient(transparent 62%,var(--hi) 62%,var(--hi) 92%,transparent 92%)`；版本號用小字等寬灰色接在後面。大標方塊內的開闔項目不加外框，只留粗體文字。
- 按鈕：膠囊形（圓角 999px），1.5px `--line` 邊框；選中時 `--hi` 底加 `--hi-ink` 邊框；主要按鈕 `--main` 底加 `--main` 邊框、`--on-main` 字（深色模式是淺駝色底配深褐字）。可勾選的選取方塊（例如選章節）選中時用 `--hi-soft` 底加 `--hi-ink` 邊框，不要用整片藍底。
- 標籤：圓角 4px 小方塊、.7rem 粗體，淡色底配同色系字（例如 `--red-soft` 底 `--red` 字）。
- 焦點框：3px `--hi`。
- 頂列與底部分頁：`--surface` 底，用 2px `--line` 分隔線。
- 提示框：淡色底加 5px 左邊框，右側圓角 4px；疑誤用 `--red`，提示用 `--blue`，補充用 `--green`。
- 口訣框：2px `--hi` 邊框，標頭 `--hi-soft` 底 `--hi-ink` 字，口訣本身用 `--hand` 磚紅大字。
- 選項：`--surface2` 底、1.5px 邊框、圓角 8px；答對 `--green-soft` 底 `--green` 框，答錯 `--red-soft` 底 `--red` 框。