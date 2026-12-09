#!/usr/bin/env python3
"""檢查入口站 data.json 是否符合 study-hub-site/1 規範。
usage: validate.py DATA.json [--template TEMPLATE.html]
❌ 錯誤＝網站會壞掉或違反規範，build.py 不會輸出網站；⚠️ 提醒＝照樣輸出，確認是故意的就可以留著。"""
import sys, json, re, os

a = sys.argv[1:]
tpl = None
if '--template' in a:
    i = a.index('--template'); tpl = a[i+1]; del a[i:i+2]
if not a:
    sys.exit(__doc__)
dp = a[0]
here = os.path.dirname(os.path.abspath(__file__))
if not tpl:
    c = os.path.join(here, '..', 'assets', 'template.html')
    tpl = c if os.path.exists(c) else None

ERR, WARN = [], []
def err(m): ERR.append(m)
def warn(m): WARN.append(m)

try:
    D = json.load(open(dp, encoding='utf-8'))
except Exception as e:
    sys.stderr.write('❌ data.json 不是合法 JSON：%s\n' % e); sys.exit(1)

ARTS = ['art-plain','art-capsule','art-mask','art-magnifier','art-microscope',
        'art-shield','art-mirror','art-goggles','art-book','art-tooth-chart']
MASCOTS = ['mascot-graduate','mascot-wave','mascot-santa']
if tpl and os.path.exists(tpl):
    t = open(tpl, encoding='utf-8').read()
    found = re.findall(r'id="(art-[a-z0-9-]+)"', t)
    if found: ARTS = found
    fm = re.findall(r'id="(mascot-[a-z0-9-]+)"', t)
    if fm: MASCOTS = fm
TILES = ['blue','yellow','rose','lilac','mint','peach','sky']

if D.get('schema') != 'study-hub-site/1':
    warn('schema 不是 "study-hub-site/1"（目前：%r）' % D.get('schema'))

S = D.get('site') or {}
if not isinstance(S, dict): err('site 必須是物件')
if not S.get('title'): err('site.title 必填（網頁名稱，要和 Artifact 名稱一字不差相同）')
h = S.get('heading')
if h is not None:
    if not isinstance(h, list) or not h or not all(isinstance(x, str) and x.strip() for x in h):
        err('site.heading 要是 1 個以上的非空字串陣列')
    elif len(h) > 3:
        warn('site.heading 超過 3 行，大標會很高')
    em = S.get('headingEm')
    if em is not None and (not isinstance(em, int) or not (0 <= em < len(h))):
        err('site.headingEm 要是 heading 的索引（0 起算）')
k = S.get('storageKey')
if not k: err('site.storageKey 必填（瀏覽器存檔前綴，發布後永遠不可改）')
elif not re.fullmatch(r'[a-z0-9-]+', k): warn('site.storageKey 建議只用英數小寫與連字號：%r' % k)
if not S.get('dbDoc'): warn('site.dbDoc 沒寫，帳號存檔會用預設名稱 examDates')
m = S.get('mascot')
if isinstance(m, str) and m and m not in ('none',) and not m.startswith('<') and m not in MASCOTS:
    err('site.mascot 不在圖庫裡：%r（可用：%s，或直接寫 SVG 內容）' % (m, '、'.join(MASCOTS)))

dc = S.get('decor')
if dc not in (None, '', 'none', 'christmas'):
    err('site.decor 只能是 "christmas" 或 "none"（或省略）：%r' % (dc,))

subs = D.get('subjects')
if not isinstance(subs, list) or not subs:
    err('subjects 必填，而且至少要有一科')
    subs = []
ids, urls, nlinks = set(), {}, 0
for n, s in enumerate(subs, 1):
    w = '第 %d 張卡' % n
    if not isinstance(s, dict): err('%s 不是物件' % w); continue
    sid = s.get('id'); name = s.get('name')
    w = '%s（%s）' % (w, name or sid or '未命名')
    if not sid: err('%s 少 id' % w)
    elif not re.fullmatch(r'[a-z0-9-]+', str(sid)): err('%s 的 id 只能用英數小寫與連字號：%r' % (w, sid))
    elif sid in ids: err('%s 的 id 重複：%r' % (w, sid))
    else: ids.add(sid)
    if not name: err('%s 少 name（卡片上的科目名）' % w)
    art = s.get('art') or 'art-plain'
    if not str(art).startswith('<') and art not in ARTS:
        err('%s 的 art 不在圖庫裡：%r（可用：%s，或直接寫 SVG 內容）' % (w, art, '、'.join(ARTS)))
    tile = s.get('tile') or 'blue'
    if tile not in TILES:
        err('%s 的 tile 不在配色裡：%r（可用：%s）' % (w, tile, '、'.join(TILES)))
    ex = s.get('exam')
    if ex is not None:
        if not isinstance(ex, dict): err('%s 的 exam 要是物件 {"mid":"","fin":""}' % w)
        else:
            for f in ('mid', 'fin'):
                v = ex.get(f, '')
                if v and not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(v)):
                    err('%s 的 exam.%s 日期要寫成 YYYY-MM-DD：%r' % (w, f, v))
            if not ex.get('mid') and not ex.get('fin'):
                warn('%s 的 exam 兩個日期都空著，卡片會顯示「考試日期未設定」' % w)
    rows = s.get('rows') or []
    if not isinstance(rows, list): err('%s 的 rows 要是陣列' % w); rows = []
    cnt = 0
    for row in rows:
        if not isinstance(row, dict): err('%s 的 rows 裡有不是物件的項目' % w); continue
        st = row.get('style')
        if st not in ('final', 'mid'):
            err('%s 的 rows.style 只能是 "final"（期末，綠色）或 "mid"（期中，深色）：%r' % (w, st))
        for l in (row.get('links') or []):
            if not isinstance(l, dict): err('%s 的 links 裡有不是物件的項目' % w); continue
            cnt += 1; nlinks += 1
            if not l.get('label'): err('%s 有連結少 label（按鈕文字，例「期末刷題」）' % w)
            if not (l.get('claude') or l.get('pages') or l.get('url')):
                err('%s 的「%s」沒有任何網址（claude／pages 至少要有一個）' % (w, l.get('label') or '?'))
            for f in ('claude', 'url'):
                v = l.get(f)
                if v and not str(v).startswith(('http://', 'https://')):
                    err('%s 的「%s」%s 要是完整網址：%r' % (w, l.get('label'), f, v))
            if l.get('pages') and str(l['pages']).startswith(('http://', 'https://')):
                warn('%s 的「%s」pages 寫成完整網址了，鏡像版通常只要本地路徑（例 abc-final-quiz/）' % (w, l.get('label')))
            for f in ('claude', 'pages'):
                v = l.get(f)
                if v:
                    key = (f, v)
                    if key in urls: warn('%s 的「%s」%s 和「%s」重複指到同一個網址' % (w, l.get('label'), f, urls[key]))
                    else: urls[key] = '%s／%s' % (name, l.get('label'))
    if not cnt: warn('%s 一個連結都沒有，卡片上會是空的' % w)

H = D.get('howto')
if H is not None:
    if not isinstance(H, dict): err('howto 要是物件')
    else:
        kits = H.get('kits') or []
        if not isinstance(kits, list): err('howto.kits 要是陣列')
        else:
            for kk in kits:
                if not isinstance(kk, dict) or not kk.get('id'): err('howto.kits 每一項都要有 id（工具組資料夾名）')
        base = H.get('kitBase')
        if base and not str(base).endswith('/'): err('howto.kitBase 要以 / 結尾，例 "kit/"')
        if kits and not H.get('steps'): warn('howto 沒寫 steps，教學面板會只有工具組、沒有步驟說明')

C = D.get('contact')
if C is not None:
    if not isinstance(C, dict): err('contact 要是物件')
    else:
        em = C.get('email')
        if not em: err('contact 要有 email，不需要聯絡信箱就把整個 contact 拿掉')
        elif not re.match(r'^[^@\s<>"]+@[^@\s<>"]+\.[^@\s<>"]+$', str(em)): err('contact.email 不像信箱：%r' % em)

for m in WARN: print('⚠️  ' + m)
if ERR:
    sys.stderr.write('\n'.join('❌ ' + m for m in ERR) + '\n')
    sys.exit(1)
print('✅ data.json 檢查通過：%d 張科目卡、%d 個連結' % (len(subs), nlinks))
