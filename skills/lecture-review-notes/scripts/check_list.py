#!/usr/bin/env python3
"""SG 清單檢查：讀新資料清單（csv），列出還沒寫進 notes.md 的項目。

usage:
  check_list.py notes.md 清單.csv [清單2.csv 或含 csv 的資料夾 ...]

清單 csv（UTF-8，Excel 存的 UTF-8 BOM 也可以）一份新資料一張，欄位：
  頁碼,類型,名稱,是否圖片,對到,狀態,備註
  類型：表／圖／Box／分類／流程／定義
  對到：SG 的小節標題（可只寫其中一段文字），多個用「、」隔開
  狀態：完整／一句帶過／缺／刻意不放（刻意不放要在備註寫原因）
「缺」「一句帶過」清零、每列都對到 notes.md 裡存在的標題才算完成（結束碼 0）；還有沒完成的列時結束碼 1。
"""
import sys, os, re, csv, glob, collections

COLS = ['頁碼', '類型', '名稱', '是否圖片', '對到', '狀態', '備註']
TYPES = {'表', '圖', 'Box', '分類', '流程', '定義'}
STATUS = {'完整', '一句帶過', '缺', '刻意不放'}
SPLIT = re.compile(r'[、;；]+')


def norm(s):
    return re.sub(r'[\s★☆*`]', '', s).lower()


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    heads = [norm(re.sub(r'^#+', '', l)) for l in open(sys.argv[1], encoding='utf-8') if re.match(r'^#{2,4}\s', l)]
    files = []
    for a in sys.argv[2:]:
        files += sorted(glob.glob(os.path.join(a, '*.csv'))) if os.path.isdir(a) else [a]

    todo = 0
    for f in files:
        name = os.path.splitext(os.path.basename(f))[0]
        rows = list(csv.DictReader(open(f, encoding='utf-8-sig', newline='')))
        if not rows:
            print(f'⚠️ {name}：清單是空的'); continue
        miss = [c for c in COLS if c not in rows[0]]
        if miss:
            print(f'❌ {name}：缺少欄位 {"、".join(miss)}（欄位要是 {",".join(COLS)}）'); todo += 1; continue
        cnt = collections.Counter(); bad = []; pics = []
        for i, r in enumerate(rows, 2):
            st = (r['狀態'] or '').strip(); ty = (r['類型'] or '').strip()
            tag = f'第 {i} 列 p.{(r["頁碼"] or "").strip()} {(r["名稱"] or "").strip()}'
            cnt[st or '（空白）'] += 1
            to = [x.strip() for x in SPLIT.split((r['對到'] or '').strip()) if x.strip()]
            if ty and ty not in TYPES:
                print(f'⚠️ {name} {tag}：類型「{ty}」不是 表／圖／Box／分類／流程／定義')
            if st not in STATUS:
                bad.append(f'{tag}：狀態要填 完整／一句帶過／缺／刻意不放'); continue
            if st in ('缺', '一句帶過'):
                bad.append(f'{tag}：{st}' + (f'（目前對到 {"、".join(to)}）' if to else '')); continue
            if st == '刻意不放':
                if not (r['備註'] or '').strip(): bad.append(f'{tag}：刻意不放要在備註寫原因')
                continue
            if not to:
                bad.append(f'{tag}：完整但「對到」沒填小節標題'); continue
            nf = [x for x in to if not any(norm(x) in h for h in heads)]
            if nf:
                bad.append(f'{tag}：notes.md 找不到標題「{"、".join(nf)}」'); continue
            if (r['是否圖片'] or '').strip() == '是' and ty in ('表', '分類', '流程', 'Box'):
                pics.append(f'{tag}（{"、".join(to)}）')
        summary = '、'.join(f'{k} {v}' for k, v in cnt.items())
        if bad:
            todo += len(bad)
            print(f'❌ {name}：{len(rows)} 項（{summary}），{len(bad)} 項還沒完成')
            for b in bad: print('   - ' + b)
        else:
            print(f'✅ {name}：{len(rows)} 項全部對到（{summary}）')
        if pics:
            print(f'ℹ️ {name}：圖片形式的表、分類、流程、Box，確認已逐格打成文字表或逐步寫成文字（原圖照放）：')
            for x in pics: print('   - ' + x)
    print(f'清單 {len(files)} 份' + ('，全部完成' if not todo else f'，還有 {todo} 項沒完成'))
    sys.exit(1 if todo else 0)


if __name__ == '__main__':
    main()
