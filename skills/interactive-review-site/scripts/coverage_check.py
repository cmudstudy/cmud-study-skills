#!/usr/bin/env python3
"""複習網站涵蓋度檢查：讀新資料清單（csv），列出還沒對到網站的項目，並提醒份量不對的卡。

usage:
  coverage_check.py 網站(index.html 或 data.json) [清單.csv 或含 csv 的資料夾 ...]

清單 csv（UTF-8，Excel 存的 UTF-8 BOM 也可以）一份新資料一張，欄位：
  頁碼,類型,名稱,是否圖片,對到,狀態,備註
  類型：表／圖／Box／分類／流程／定義
  對到：網站的節 id，多節用「、」隔開
  狀態：完整／一句帶過／缺／刻意不放（刻意不放要在備註寫原因）
「缺」「一句帶過」清零、每列都對到存在的節才算完成（結束碼 0）；還有沒完成的列時結束碼 1。
另外對所有卡提醒：超過 800 字、超過 4 張原圖、測驗不在 1～4 題（總覽卡 overview:true 不算）。
"""
import sys, os, re, csv, json, glob, html, collections

COLS = ['頁碼', '類型', '名稱', '是否圖片', '對到', '狀態', '備註']
TYPES = {'表', '圖', 'Box', '分類', '流程', '定義'}
STATUS = {'完整', '一句帶過', '缺', '刻意不放'}
SPLIT = re.compile(r'[、,，;；\s]+')


def load_site(p):
    t = open(p, encoding='utf-8').read()
    if p.lower().endswith(('.html', '.htm')):
        m = re.search(r'<script id="site-data" type="application/json">(.*?)</script>', t, re.S)
        if not m:
            sys.exit('❌ 網頁裡找不到 <script id="site-data">')
        t = m.group(1)
    return json.loads(t)


def chars(s):
    body = html.unescape(re.sub(r'<[^>]+>', ' ', str(s.get('html', ''))))
    return len(re.sub(r'\s', '', body + str(s.get('plain', ''))))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    D = load_site(sys.argv[1])
    SECS = {s['id']: s for c in D.get('chapters', []) for s in c.get('secs', []) if isinstance(s, dict) and 'id' in s}
    figs = D.get('figCaptions', {})
    Q = D.get('quiz') or {}

    files = []
    for a in sys.argv[2:]:
        files += sorted(glob.glob(os.path.join(a, '*.csv'))) if os.path.isdir(a) else [a]

    todo = 0
    for f in files:
        name = os.path.splitext(os.path.basename(f))[0]
        rows = list(csv.DictReader(open(f, encoding='utf-8-sig', newline='')))
        miss = [c for c in COLS if rows and c not in rows[0]]
        if not rows:
            print(f'⚠️ {name}：清單是空的'); continue
        if miss:
            print(f'❌ {name}：缺少欄位 {"、".join(miss)}（欄位要是 {",".join(COLS)}）'); todo += 1; continue
        cnt = collections.Counter(); bad = []; pics = []; srcw = []
        for i, r in enumerate(rows, 2):
            st = (r['狀態'] or '').strip(); ty = (r['類型'] or '').strip()
            tag = f'第 {i} 列 p.{(r["頁碼"] or "").strip()} {(r["名稱"] or "").strip()}'
            cnt[st or '（空白）'] += 1
            ids = [x for x in SPLIT.split((r['對到'] or '').strip()) if x]
            if ty and ty not in TYPES:
                print(f'⚠️ {name} {tag}：類型「{ty}」不是 表／圖／Box／分類／流程／定義')
            if st not in STATUS:
                bad.append(f'{tag}：狀態要填 完整／一句帶過／缺／刻意不放'); continue
            if st in ('缺', '一句帶過'):
                bad.append(f'{tag}：{st}' + (f'（目前對到 {"、".join(ids)}）' if ids else '')); continue
            if st == '刻意不放':
                if not (r['備註'] or '').strip(): bad.append(f'{tag}：刻意不放要在備註寫原因')
                continue
            if not ids:
                bad.append(f'{tag}：完整但「對到」沒填節 id'); continue
            nf = [x for x in ids if x not in SECS]
            if nf:
                bad.append(f'{tag}：對到的節 {"、".join(nf)} 不存在'); continue
            if not any(name.lower() in str(SECS[x].get('src', '')).lower() for x in ids):
                srcw.append(f'{tag}（{"、".join(ids)}）')
            if (r['是否圖片'] or '').strip() == '是' and ty in ('表', '分類', '流程', 'Box'):
                pics.append(f'{tag}（{"、".join(ids)}）')
        summary = '、'.join(f'{k} {v}' for k, v in cnt.items())
        if bad:
            todo += len(bad)
            print(f'❌ {name}：{len(rows)} 項（{summary}），{len(bad)} 項還沒完成')
            for b in bad: print('   - ' + b)
        else:
            print(f'✅ {name}：{len(rows)} 項全部對到（{summary}）')
        if srcw:
            print(f'⚠️ {name}：這些項目對到的節，src 沒寫「{name}」的頁碼（每卡要標講義頁碼範圍）：')
            for x in srcw: print('   - ' + x)
        if pics:
            print(f'ℹ️ {name}：圖片形式的表、分類、流程、Box，確認站上已逐格打成文字表或逐步寫成文字（原圖照放）：')
            for x in pics: print('   - ' + x)

    # 卡的份量
    figcnt = collections.Counter(sid for sid, lst in D.get('place', {}).items() if isinstance(lst, list)
                                 for x in lst if isinstance(x, list) and len(x) == 2 and x[1] in figs)
    lng, many, qn = [], [], []
    for sid, s in SECS.items():
        if s.get('overview'): continue
        c = chars(s); n = len(Q.get(sid) or [])
        if c > 800: lng.append(f'{sid}（{c} 字）')
        if figcnt[sid] > 4: many.append(f'{sid}（{figcnt[sid]} 張）')
        if not 1 <= n <= 4: qn.append(f'{sid}（{n} 題）')
    if lng: print(f'⚠️ {len(lng)} 張卡超過 800 字（整張大表、流程圖放同一卡可以忽略）：' + '、'.join(lng))
    if many: print(f'⚠️ {len(many)} 張卡超過 4 張原圖：' + '、'.join(many))
    if qn: print(f'⚠️ {len(qn)} 張卡測驗不在 1～4 題：' + '、'.join(qn))
    print(f'共 {len(SECS)} 張卡；清單 {len(files)} 份' + ('，全部完成' if files and not todo else (f'，還有 {todo} 項沒完成' if files else '（沒給清單，只檢查卡的份量）')))
    sys.exit(1 if todo else 0)


if __name__ == '__main__':
    main()
