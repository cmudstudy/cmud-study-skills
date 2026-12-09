#!/usr/bin/env python3
"""Assemble an image-drill site: template + data.json + theme.css (+ prompt.md) -> single HTML.
usage: build.py TEMPLATE DATA.json THEME.css OUT.html [--prompt PROMPT.md] [--schema SCHEMA.md] [--firebase CONFIG.json | --no-firebase]
--firebase 指定 Firebase 網頁設定（GitHub Pages 版用 Google 登入同步作答紀錄）；沒指定時，
  依序檢查環境變數 FIREBASE_CONFIG、目前工作目錄的 tools/firebase-config.json，以及上層目錄的 tools/firebase-config.json（找不到就不加）。
  --no-firebase 強制不加。
--schema 只在提示詞含 {{SCHEMA}}、而規範檔不在預設位置時才需要指定。
TEMPLATE can be assets/template.html or a template.html exported from any site ("下載網站模板")."""
import sys,re,json,subprocess,os
a=sys.argv[1:]; pr=None; sch=None
if '--prompt' in a: i=a.index('--prompt'); pr=a[i+1]; del a[i:i+2]
if '--schema' in a: i=a.index('--schema'); sch=a[i+1]; del a[i:i+2]
fb=None; nofb=False
if '--firebase' in a: i=a.index('--firebase'); fb=a[i+1]; del a[i:i+2]
if '--no-firebase' in a: a.remove('--no-firebase'); nofb=True
tpl,dp,tp,out=a
t=open(tpl,encoding='utf-8').read(); D=json.load(open(dp,encoding='utf-8')); theme=open(tp,encoding='utf-8').read()
here=os.path.dirname(os.path.abspath(__file__))
r=subprocess.run([sys.executable,os.path.join(here,'validate.py'),dp],capture_output=True,text=True)
print(r.stdout.strip())
if r.returncode: print(r.stderr); sys.exit('validate.py 有錯誤，未輸出網站')
js=json.dumps(D,ensure_ascii=False,separators=(',',':')).replace('</','<\\/').replace('<!--','\\u003c!--').replace('<script','\\u003cscript')
def sub(pat,new,s):
    s2,n=re.subn(pat,lambda m:new,s,count=1,flags=re.S); assert n==1,'模板缺少：'+pat; return s2
t=sub(r'(?<=<script id="site-data" type="application/json">).*?(?=</script>)',js,t)
t=sub(r'(?<=<style id="theme">).*?(?=</style>)','\n'+theme.replace('</','<\\/')+'\n',t)
title=D['site']['pageTitle'].replace('&','&amp;').replace('<','&lt;')
t=sub(r'(?<=<title>).*?(?=</title>)',title,t)
if pr:
    txt=open(pr,encoding='utf-8').read()
    if '{{SCHEMA}}' in txt:
        # 規範檔的位置依發布處而異：技能／正本 repo 用 references/schema.md，
        # 公開通用版用上一層的 data-json規範.md；都找不到時可用 --schema 明指。
        cands=[sch] if sch else [os.path.join(here,'..','references','schema.md'),
                                 os.path.join(here,'..','data-json規範.md'),
                                 os.path.join(here,'..','schema.md')]
        sp=next((c for c in cands if c and os.path.exists(c)),None)
        if not sp: sys.exit('找不到規範檔（references/schema.md 或 data-json規範.md），請用 --schema 指定路徑')
        txt=txt.replace('{{SCHEMA}}',open(sp,encoding='utf-8').read().strip())
    p=json.dumps(txt,ensure_ascii=False).replace('</','<\\/').replace('<!--','\\u003c!--').replace('<script','\\u003cscript')
    t=sub(r'(?<=/\*PROMPT\*/).*?(?=/\*/PROMPT\*/)',p,t)
if not nofb:
    if not fb:
        fb=next((c for c in (os.environ.get('FIREBASE_CONFIG'),
                             os.path.join(os.getcwd(),'tools','firebase-config.json'),
                             os.path.join(here,'..','..','..','tools','firebase-config.json'),
                             os.path.join(here,'..','..','tools','firebase-config.json')) if c and os.path.exists(c)),None)
    if fb:
        slot='<script id="fb-config" type="application/json">null</script>'
        if slot in t:
            cfg=json.load(open(fb,encoding='utf-8'))
            cfg={k:cfg[k] for k in ('apiKey','authDomain','projectId','storageBucket','messagingSenderId','appId') if k in cfg}
            t=t.replace(slot,'<script id="fb-config" type="application/json">'+json.dumps(cfg,separators=(',',':'))+'</script>',1)
            print('已加入 Firebase 設定（GitHub Pages 版可用 Google 登入同步）：'+cfg.get('projectId',''))
        else:
            print('注意：模板沒有 fb-config 欄位（舊模板），這次不加 Firebase')
open(out,'w',encoding='utf-8').write(t)
print(f'輸出 {out}：{len(t.encode())/1024:.0f} KB，項目 {len(D["items"])} 個')
