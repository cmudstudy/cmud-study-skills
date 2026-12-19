#!/usr/bin/env python3
"""發布前的對齊檢查：網站的模板程式與內嵌提示詞，是否和工具組 <kit> 完全一致。
用法：align_check.py <index.html> <kit 資料夾>
"""
import io, json, re, sys

page, kit = sys.argv[1], sys.argv[2]
SLOT = re.compile(r'/\*PROMPT\*/(.*?)/\*/PROMPT\*/', re.S)


def parts(html):
    b = re.search(r'<style id="base">(.*?)</style>', html, re.S)
    c = re.search(r'<script id="app-code">(.*?)</script>', html, re.S)
    if not (b and c):
        return None
    code = c.group(1)
    m = SLOT.search(code)
    prompt = json.loads(m.group(1)) if m else None
    return b.group(1), SLOT.sub('/*PROMPT*//*/PROMPT*/', code), prompt


s = io.open(page, encoding='utf-8').read()
t = io.open(kit + '/assets/template.html', encoding='utf-8').read()
got = parts(s)
if got is None:
    print('  這一頁不是用這套模板組裝的（舊模板或舊版網站，找不到 <style id="base"> 或 <script id="app-code">）')
    print('❌ 舊模板，未對齊：要用工具組重新 build（舊版網站先照 SKILL.md 轉成 data.json）')
    sys.exit(1)
pb, pc, pp = got
tb, tc, _ = parts(t)
pr = io.open(kit + '/references/prompt.md', encoding='utf-8').read()
sc = io.open(kit + '/references/schema.md', encoding='utf-8').read().strip()
want = pr.replace('{{SCHEMA}}', sc)

ok = True
# 外掛（addons）：程式放在網站自己的 data.json，不算模板，但頁面上的 <script data-addon> 要和 data.json 一致
AW = ('(function(registerAddon){\n', '\n})(function(i,o){(window.__ADDONS=window.__ADDONS||{})[i]=o});')
dm = re.search(r'<script id="site-data" type="application/json">(.*?)</script>', s, re.S)
try:
    adds = [a for a in (json.loads(dm.group(1)).get('addons') or []) if isinstance(a, dict) and a.get('id')] if dm else []
except ValueError:
    adds = []
blk = dict(re.findall(r'<script data-addon="([^"]*)">(.*?)</script>', s, re.S))
if adds or blk:
    print('  此站有外掛：' + '、'.join('%s（%s）' % (a['id'], a.get('title', '')) for a in adds))
    good = sorted(blk) == sorted(a['id'] for a in adds) and all(blk.get(a['id']) == AW[0] + a.get('js', '') + AW[1] for a in adds)
    print('  %-16s %s' % ('外掛程式區塊', '一致' if good else '不一致（要用 build.py 重新組裝）'))
    ok &= good
for name, good in (('模板樣式 base', pb == tb), ('模板程式 app-code', pc == tc), ('內嵌提示詞', pp == want)):
    print('  %-16s %s' % (name, '一致' if good else '不一致'))
    ok &= good
print('✅ 對齊' if ok else '❌ 沒對齊，不要發布')
sys.exit(0 if ok else 1)
