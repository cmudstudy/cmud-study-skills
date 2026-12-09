#!/usr/bin/env python3
"""Assemble a study-hub site: template + data.json + theme.css -> single HTML.
usage: build.py TEMPLATE DATA.json THEME.css OUT.html [--target claude|pages] [--allow-missing]
--target claude（預設）用每個連結的 claude 網址；--target pages 用 pages 本地路徑，做 GitHub Pages 鏡像版。
--allow-missing：該版本缺網址的連結直接略過不顯示（預設是停下來，列出缺哪些）。"""
import sys, re, json, subprocess, os

a = sys.argv[1:]
target = 'claude'
allow = False
if '--target' in a:
    i = a.index('--target'); target = a[i+1]; del a[i:i+2]
if '--allow-missing' in a:
    a.remove('--allow-missing'); allow = True
if target not in ('claude', 'pages'):
    sys.exit('--target 只能是 claude 或 pages')
if len(a) != 4:
    sys.exit(__doc__)
tpl, dp, tp, out = a

t = open(tpl, encoding='utf-8').read()
D = json.load(open(dp, encoding='utf-8'))
theme = open(tp, encoding='utf-8').read()
here = os.path.dirname(os.path.abspath(__file__))

r = subprocess.run([sys.executable, os.path.join(here, 'validate.py'), dp, '--template', tpl],
                   capture_output=True, text=True)
print(r.stdout.strip())
if r.returncode:
    print(r.stderr)
    sys.exit('validate.py 有錯誤，未輸出網站')

# 選這個版本要用的網址：claude 版用 claude 欄位，pages 版用 pages 本地路徑
base = (D.get('site') or {}).get('pagesBase', '') if target == 'pages' else ''
missing, kept = [], 0
for s in D.get('subjects') or []:
    for row in s.get('rows') or []:
        links = []
        for l in row.get('links') or []:
            u = l.get('url') or l.get(target) or ''
            if target == 'pages' and u and not u.startswith(('http://', 'https://')):
                u = base + u
            if not u:
                missing.append('%s／%s' % (s.get('name'), l.get('label')))
                continue
            l['url'] = u
            links.append(l)
            kept += 1
        row['links'] = links
if missing:
    msg = '這個版本（--target %s）缺網址的連結共 %d 個：\n  ' % (target, len(missing)) + '\n  '.join(missing)
    if not allow:
        sys.exit('❌ ' + msg + '\n把網址補進 data.json，或加 --allow-missing 讓它們不要出現在網站上。')
    print('⚠️  ' + msg + '\n（--allow-missing：這些連結不會出現在網站上）')
D.setdefault('site', {})['target'] = target

js = json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')

def sub(pat, new, s):
    s2, n = re.subn(pat, lambda m: new, s, count=1, flags=re.S)
    assert n == 1, '模板缺少：' + pat
    return s2

t = sub(r'(?<=<script id="site-data" type="application/json">).*?(?=</script>)', js, t)
t = sub(r'(?<=<style id="theme">).*?(?=</style>)', '\n' + theme.replace('</', '<\\/') + '\n', t)
title = D['site']['title'].replace('&', '&amp;').replace('<', '&lt;')
t = sub(r'(?<=<title>).*?(?=</title>)', title, t)
open(out, 'w', encoding='utf-8').write(t)
print('輸出 %s（%s 版）：%.0f KB，%d 張科目卡、%d 個連結' %
      (out, target, len(t.encode()) / 1024, len(D.get('subjects') or []), kept))
