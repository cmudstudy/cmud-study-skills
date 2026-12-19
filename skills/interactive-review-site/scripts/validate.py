#!/usr/bin/env python3
"""Check data.json against references/schema.md. usage: validate.py DATA.json
❌ 錯誤：網站會壞掉或違反規範，build.py 不輸出網站；⚠️ 提醒：建議修正，仍可輸出。"""
import sys,json,re,collections,shutil,subprocess,tempfile,os
D=json.load(open(sys.argv[1],encoding='utf-8')); E=[]; W=[]
def done():
    for w in W[:40]: print('⚠️',w)
    if len(W)>40: print(f'⚠️ 另有 {len(W)-40} 則')
    if E: print('\n'.join('❌ '+e for e in E)); sys.exit(1)
    print('✅ 驗證通過')
if not isinstance(D,dict): E.append('data.json 最上層要是物件'); done()
if D.get('schema')!='interactive-review-site/1': W.append(f'schema 應為 interactive-review-site/1（目前 {D.get("schema")}）')
for k in ('site','chapters'):
    if k not in D: E.append('缺少欄位 '+k)
if E: done()
for k,t in (('site',dict),('chapters',list),('labels',dict),('tagDefs',dict),('resources',list),('info',list),('howto',list),('sprint',dict),('figCaptions',dict),('figSize',dict),('mnemonics',dict),('diagrams',dict),('widgets',dict),('place',dict),('key',list),('fix',list),('extra',list),('hot',list),('doubt',list),('cmp',list),('num',list),('gloss',dict),('quiz',dict),('features',dict),('verdictPatterns',list),('addons',list)):
    if k in D and not isinstance(D[k],t): E.append(f'{k} 要是{"物件" if t is dict else "陣列"}')
if E: done()
for x in D.get('resources',[]):
    if not isinstance(x,dict) or not isinstance(x.get('label'),str) or not x['label'].strip() or not isinstance(x.get('url'),str) or not re.match(r'^https?://',x['url'].strip(),re.I): E.append('resources 每一筆要有非空 label 與 http(s):// 開頭的 url')
    elif 'desc' in x and x['desc'] is not None and not isinstance(x['desc'],str): E.append('resources 的 desc 要是文字')
S=D['site']
for k in ('pageTitle','name','version','title','sub','h1','examName','examDefault','storageKey','dbDoc'):
    if k not in S: E.append('site 缺少 '+k)
if not re.match(r'^\d{4}-\d{2}-\d{2}$',str(S.get('examDefault',''))): E.append('site.examDefault 要寫成 YYYY-MM-DD')
if 'storageKey' in S and not re.match(r'^[a-z0-9-]+$',str(S['storageKey'])): W.append('site.storageKey 建議只用英數小寫與連字號（已發布的網站不要改）')
for _k in ('storageKey','dbDoc'):  # 學期代號：GitHub Pages 版所有學期共用同一個網域與雲端，存檔名稱不帶學期會和別學期同名網站的紀錄混在一起
    if _k in S and not re.search(r'\d{4}$',str(S[_k])): W.append(f'site.{_k} 結尾要加學期代號（例 …-1152、…1161）；已發布的網站不要改')
_sem=sorted({m for v in S.values() if isinstance(v,str) for m in re.findall(r'_(\d{4})_',v)})
if len(_sem)==1:
    for _k in ('storageKey','dbDoc'):
        if _k in S and re.search(r'\d{4}$',str(S[_k])) and not str(S[_k]).endswith(_sem[0]): W.append(f'site.{_k} 結尾的學期代號和網站名稱的 {_sem[0]} 不一樣')
TABS=('home','key','sprint','cmp','num','mn','wrong','fav')+tuple('x-'+str(a.get('id')) for a in D.get('addons',[]) if isinstance(a,dict))
if 'tabs' in S:
    if not isinstance(S['tabs'],list): E.append('site.tabs 要是陣列')
    else:
        for t in S['tabs']:
            if t not in TABS: E.append(f'site.tabs 的 {t} 不是可用的分頁（{"、".join(TABS)}）')
TAGDEF=D.get('tagDefs') or {}
for k,v in TAGDEF.items():
    if not re.match(r'^[a-z0-9]+$',k): W.append(f'tagDefs 代號 {k} 建議只用英數小寫')
    if k in ('must','freq','past','nat','imp','teach','skip'): E.append(f'tagDefs 代號 {k} 和內建標籤重複')
    if not isinstance(v,dict) or not v.get('name'): E.append(f'tagDefs {k} 缺少 name'); continue
    if v.get('tone') not in (None,'blue','green','red','gold','gray'): W.append(f'tagDefs {k} 的 tone 只能是 blue、green、red、gold、gray')
LBLK={'must','keySub','sprintSub','mnSub','freq','freqTip'}
for k in (D.get('labels') or {}):
    if k not in LBLK: W.append(f'labels 的 {k} 模板不會用到')
for k in (D.get('features') or {}):
    if k not in ('wrong','fav','quizSource'): W.append(f'features 的 {k} 模板不會用到')
if (D.get('features') or {}).get('quizSource') not in (None,'section','question'): W.append('features.quizSource 只能是 section 或 question')
for x in D.get('verdictPatterns',[]):
    if not isinstance(x,list) or len(x)!=2: E.append('verdictPatterns 每一筆要是 ["正規表示式","標籤或 null"]'); continue
    try: re.compile(x[0])
    except re.error: W.append(f'verdictPatterns 的 {x[0]} 可能不是有效的正規表示式（請在瀏覽器確認）')
SECS={}; cids=set()
for c in D['chapters']:
    if not isinstance(c,dict): E.append('chapters 每一章要是物件'); continue
    for f in ('id','no','t','secs'):
        if f not in c: E.append(f'章節 {c.get("id")} 缺少 {f}')
    if c.get('id') in cids: E.append('章節 id 重複 '+str(c.get('id')))
    cids.add(c.get('id'))
    if not isinstance(c.get('secs',[]),list): E.append(f'章節 {c.get("id")} 的 secs 要是陣列'); continue
    for s in c.get('secs',[]):
        if s.get('id') in SECS: E.append('節 id 重複 '+str(s.get('id')))
        for f in ('id','t','src','html'):
            if f not in s: E.append(f'節 {s.get("id")} 缺少 {f}')
        SECS[s.get('id')]=s
        if '{{' in s.get('html',''): E.append(f'節 {s.get("id")} 內文殘留 {{{{')
        if not isinstance(s.get('tags',[]),list): E.append(f'節 {s.get("id")} 的 tags 要是陣列'); continue
        for t in s.get('tags',[]):
            if t not in ('must','freq','past','nat','imp') and t not in TAGDEF: W.append(f'節 {s.get("id")} 標籤 {t} 不是 must/freq/past/nat/imp 或 tagDefs 定義的標籤')
# 節 id：測驗作答存成「節id#題號」，所以節 id 不能有 #、空白
SUBRE=re.compile(r'^(.+-\d+)[a-z]$')
for c in D['chapters']:
    if not isinstance(c,dict) or not isinstance(c.get('secs',[]),list): continue
    order=[s.get('id') for s in c.get('secs',[]) if isinstance(s,dict)]
    for i,s in enumerate(c.get('secs',[])):
        sid=str(s.get('id'))
        if '#' in sid or re.search(r'\s',sid): E.append(f'節 id {sid} 不能有 # 或空白（測驗作答存成「節id#題號」）')
        elif not re.match(r'^[A-Za-z0-9][A-Za-z0-9_-]*$',sid): W.append(f'節 id {sid} 建議只用英數字、連字號與底線')
        if 'overview' in s and not isinstance(s['overview'],bool): E.append(f'節 {sid} 的 overview 只能是 true／false')
        if s.get('overview') and i!=0: W.append(f'總覽卡 {sid} 要放在該章第一張')
        m=SUBRE.match(sid)
        if m and m.group(1) in SECS:
            par=m.group(1)
            if par not in order: E.append(f'子卡 {sid} 要和原節 {par} 在同一章'); continue
            between=order[order.index(par)+1:i]
            if order.index(par)>i or any(not (isinstance(x,str) and x.startswith(par) and SUBRE.match(x) and SUBRE.match(x).group(1)==par) for x in between):
                W.append(f'子卡 {sid} 要緊接在原節 {par}（與它前面的子卡）後面')
_noov=[c.get('id') for c in D['chapters'] if isinstance(c,dict) and isinstance(c.get('secs'),list) and len(c['secs'])>=3 and not (isinstance(c['secs'][0],dict) and c['secs'][0].get('overview'))]
if _noov: W.append('這些章沒有總覽卡（該章第一節設 overview:true，列出本章各卡與彼此關係）：'+'、'.join(map(str,_noov)))
if 'secMap' in S:
    if not isinstance(S['secMap'],dict): E.append('site.secMap 要是物件')
    else:
        if not S.get('contentVersion'): W.append('site.secMap 要搭配 site.contentVersion 才會生效')
        for o,n in S['secMap'].items():
            if n not in SECS: E.append(f'site.secMap {o} → {n}：新節 id 不存在')
figs=D.get('figCaptions',{}); fsz=D.get('figSize',{}); mn=D.get('mnemonics',{}); dg=D.get('diagrams',{}); wg=D.get('widgets',{})
for k,v in figs.items():
    if not isinstance(v,list) or len(v)!=2: E.append(f'原圖 {k} 的 figCaptions 要是 ["圖說","出處"]')
    if k not in fsz: E.append(f'原圖 {k} 沒有 figSize')
for k,v in fsz.items():
    if not isinstance(v,list) or len(v)!=3 or not all(isinstance(x,(int,float)) for x in v[1:]): E.append(f'figSize {k} 要是 ["檔名",寬,高]')
ids=list(figs)+list(mn)+list(dg)+list(wg)
dup=[k for k,n in collections.Counter(ids).items() if n>1]
if dup: E.append('原圖／口訣／示意圖／互動圖代號重複：'+'、'.join(dup))
for nm,obj in (('口訣',mn),('示意圖',dg),('互動圖',wg)):
    for k,v in obj.items():
        if not isinstance(v,dict): E.append(f'{nm} {k} 要是物件'); continue
        if v.get('sec') not in SECS: E.append(f'{nm} {k} 的節 {v.get("sec")} 不存在')
for k,v in mn.items():
    for f in ('p','m','e'):
        if f not in v: E.append(f'口訣 {k} 缺少 {f}')
for k,v in dg.items():
    if 'svg' not in v or 'cap' not in v: E.append(f'示意圖 {k} 缺少 svg 或 cap')
for k,v in wg.items():
    if not v.get('t'): E.append(f'互動圖 {k} 缺少 t')
    if not v.get('opts'): E.append(f'互動圖 {k} 沒有 opts'); continue
    for o in v['opts']:
        if not isinstance(o,list) or len(o)!=3: E.append(f'互動圖 {k} 的 opts 每一項要是 ["代號","按鈕文字","說明"]'); continue
        if f'data-k="{o[0]}"' not in v.get('svg',''): W.append(f'互動圖 {k} 的選項 {o[0]} 在圖上沒有對應的 data-k（只能用按鈕切換）')
used=collections.Counter()
for sid,lst in D.get('place',{}).items():
    if sid not in SECS: E.append(f'place 的節 {sid} 不存在'); continue
    html=SECS[sid].get('html','')
    for x in lst:
        if not isinstance(x,list) or len(x)!=2: E.append(f'place {sid} 每一項要是 ["錨點文字","代號"]'); continue
        a,i=x
        used[i]+=1
        if i not in figs and i not in mn and i not in dg and i not in wg and i!='@skip': E.append(f'place {sid} 的項目 {i} 不存在')
        if a!='@end' and i!='@skip':
            n=html.count(a)
            if n!=1: E.append(f'place {sid} 的錨點出現 {n} 次（要剛好 1 次）：{a[:30]}')
for _sid,_qs in (D.get('quiz') or {}).items():  # 題目附圖（q.img）也算放進網站
    for _q in (_qs if isinstance(_qs,list) else []):
        if isinstance(_q,dict) and 'img' in _q:
            for _x in (_q['img'] if isinstance(_q['img'],list) else [_q['img']]): used[_x]+=1
for k in figs:
    if used[k]==0: E.append(f'原圖 {k} 沒有放進任何一節')
    elif used[k]>1: E.append(f'原圖 {k} 放了 {used[k]} 次')
for nm,obj in (('口訣',mn),('示意圖',dg),('互動圖',wg)):
    for k in obj:
        if used[k]==0: W.append(f'{nm} {k} 沒有放進內文（只出現在總表）' if nm=='口訣' else f'{nm} {k} 沒有放進內文')
# 列表：sec 必填的（網頁靠它找章節編號）
REQ={'key':('t','sec','q','p'),'fix':('sec','t','n','h','r'),'extra':('sec','t','s','d'),'hot':('sec','t','n'),'num':('g','v','d')}
for nm,fs in REQ.items():
    for j,x in enumerate(D.get(nm,[])):
        if not isinstance(x,dict): E.append(f'{nm} 第 {j+1} 筆要是物件'); continue
        for f in fs:
            if f not in x: E.append(f'{nm} 第 {j+1} 筆缺少 {f}')
        if x.get('sec') and x['sec'] not in SECS: E.append(f'{nm} 的節 {x["sec"]} 不存在')
for x in D.get('key',[]):
    if isinstance(x,dict) and x.get('t') not in ('must','freq','imp','nat','teach','skip') and x.get('t') not in TAGDEF: E.append(f'必考標記類型 {x.get("t")} 不對')
for j,c in enumerate(D.get('cmp',[])):
    if not isinstance(c,dict) or any(f not in c for f in ('g','t','h','rows')): E.append(f'cmp 第 {j+1} 張缺少 g、t、h 或 rows'); continue
    for r in c['rows']:
        if not isinstance(r,list) or len(r)!=len(c['h']): W.append(f'對照表「{c["t"]}」有一列格數 ≠ 表頭數 {len(c["h"])}')
if 'sprint' in D and 'fixHead' in D['sprint'] and (not isinstance(D['sprint']['fixHead'],list) or len(D['sprint']['fixHead'])!=3): E.append('sprint.fixHead 要是三格表頭')
for x in D.get('doubt',[]):
    if not isinstance(x,str): E.append('doubt 每一筆要是文字'); break
for k,v in D.get('gloss',{}).items():
    if not isinstance(v,str): E.append(f'gloss {k} 的中文要是文字')
nq=0;ns=0
for sid,qs in D.get('quiz',{}).items():
    if sid not in SECS: E.append(f'測驗的節 {sid} 不存在'); continue
    if not isinstance(qs,list): E.append(f'{sid} 的測驗要是陣列'); continue
    for i,q in enumerate(qs):
        nq+=1; ns+=bool(q.get('self'))
        tag=f'{sid} 第 {i+1} 題'
        for f in ('s','q','o','a','e','k'):
            if f not in q: E.append(f'{tag} 缺少 {f}')
        if 'o' not in q or 'a' not in q or 'e' not in q: continue
        if not isinstance(q['o'],list) or len(q['o'])<2: E.append(f'{tag} 至少要有 2 個選項'); continue
        okidx=lambda v: isinstance(v,int) and not isinstance(v,bool) and 0<=v<len(q['o'])
        A=q['a'] if isinstance(q['a'],list) else [q['a']]
        if isinstance(q['a'],list) and (len(A)<2 or len(set(A))!=len(A)): E.append(f'{tag} 複選題的 a 要列 2 個以上、不重複的索引'); continue
        if 'any' in q and (not isinstance(q['a'],list) or not isinstance(q['any'],bool)): E.append(f'{tag} any 只能用在複選題，值為 true／false')
        if not all(okidx(v) for v in A): E.append(f'{tag} 答案索引 {q["a"]} 超出選項'); continue
        if not isinstance(q['e'],list) or len(q['e'])!=len(q['o']): E.append(f'{tag} 詳解數 ≠ 選項數'); continue
        if not D.get('verdictPatterns') and not all(str(q['e'][v]).startswith('正確') for v in A): W.append(f'{tag} 正解的詳解沒有以「正確」開頭')
        if 'img' in q:
            im=q['img'] if isinstance(q['img'],list) else [q['img']]
            for x in im:
                if x not in figs: E.append(f'{tag} img「{x}」不在 figCaptions')
        if len(set(map(str,q['o'])))!=len(q['o']): W.append(f'{tag} 有相同的選項文字')
# 每張卡（節）的份量：一卡一個完整觀念，300～700 字為參考，超過 800 字、超過 4 張原圖、測驗不在 1～4 題時提醒
import html as _h
def _chars(s): return len(re.sub(r'\s','',_h.unescape(re.sub(r'<[^>]+>',' ',str(s.get('html',''))))+str(s.get('plain',''))))
_Q=D.get('quiz') or {}
_figcnt=collections.Counter(sid for sid,lst in D.get('place',{}).items() if isinstance(lst,list) for x in lst if isinstance(x,list) and len(x)==2 and x[1] in figs)
_long=[];_many=[];_qn=[];_ovq=[];_nosrc=[]
for sid,s in SECS.items():
    if not isinstance(s,dict): continue
    n=len(_Q.get(sid) or [])
    if not re.search(r'p\.?\s*\d',str(s.get('src',''))): _nosrc.append(sid)
    if s.get('overview'):
        if n: _ovq.append(sid)
        continue
    c=_chars(s)
    if c>800: _long.append(f'{sid}（{c} 字）')
    if _figcnt[sid]>4: _many.append(f'{sid}（{_figcnt[sid]} 張）')
    if not 1<=n<=4: _qn.append(f'{sid}（{n} 題）')
if _long: W.append(f'{len(_long)} 張卡超過 800 字（照講義小標切成一卡一觀念；整張大表、流程圖放同一卡可以忽略）：'+'、'.join(_long))
if _many: W.append(f'{len(_many)} 張卡放了超過 4 張原圖：'+'、'.join(_many))
if _qn: W.append(f'{len(_qn)} 張卡測驗不在 1～4 題：'+'、'.join(_qn))
if _ovq: W.append('總覽卡不放測驗：'+'、'.join(_ovq))
if _nosrc: W.append('這些卡的 src 沒有講義頁碼範圍（例 L08-1 p.2–9）：'+'、'.join(_nosrc))
# 外掛（addons）：網站自己帶的程式，模板負責入口卡、目錄、換頁與進度存檔（規則見 references/schema.md「外掛」）
_aid=set()
for j,a in enumerate(D.get('addons',[])):
    if not isinstance(a,dict): E.append(f'addons 第 {j+1} 個要是物件'); continue
    i=a.get('id'); tag=f'外掛 {i or "第 %d 個"%(j+1)}'
    if not isinstance(i,str) or not re.match(r'^[a-z][a-z0-9-]{1,19}$',i): E.append(f'{tag} 的 id 只能用小寫英文、數字、連字號，2～20 字，英文開頭'); continue
    if i in _aid: E.append(f'外掛 id {i} 重複（同一站的外掛 id 不可重複）')
    _aid.add(i)
    for f in ('title','no','js'):
        if not isinstance(a.get(f),str) or not a[f].strip(): E.append(f'{tag} 缺少 {f}')
    for f in ('desc','author','icon','tab','css'):
        if f in a and not isinstance(a[f],str): E.append(f'{tag} 的 {f} 要是文字')
    if 'data' in a and not isinstance(a['data'],(dict,list)): E.append(f'{tag} 的 data 要是物件或陣列')
    pl=a.get('place',{})
    if not isinstance(pl,dict): E.append(f'{tag} 的 place 要是物件'); pl={}
    if 'asChapter' in pl and not isinstance(pl['asChapter'],bool): E.append(f'{tag} 的 place.asChapter 只能是 true／false')
    for x in (pl.get('sec') or []):
        if x not in SECS: E.append(f'{tag} 的 place.sec {x} 不存在')
    js=a.get('js') if isinstance(a.get('js'),str) else ''
    css=a.get('css') if isinstance(a.get('css'),str) else ''
    if js and not re.search(r'registerAddon\(\s*[\'"]'+re.escape(i)+r'[\'"]',js): E.append(f'{tag} 的 js 要呼叫 registerAddon("{i}",{{render(el,api){{…}}}})，代號和 id 一樣')
    for nm,txt in (('js',js),('css',css)):
        if re.search(r'</script|<!--|<script',txt,re.I): E.append(f'{tag} 的 {nm} 不能有 </script、<script 或 <!--（會讓網頁斷掉）')
        if re.search(r'https?://|//[a-z0-9-]+\.[a-z]',re.sub(r'/\*.*?\*/','',txt,flags=re.S),re.I) and re.search(r'\b(import|fetch|src|url\(|XMLHttpRequest)',txt): W.append(f'{tag} 的 {nm} 看起來會連外部網址（Claude 版會被擋）；圖用程式畫或放 data')
    if re.search(r'localStorage|sessionStorage|indexedDB',js): E.append(f'{tag} 的 js 不能直接用 localStorage，進度請用 api.store.get()／set()')
    if re.search(r'document\.body\.(innerHTML|appendChild|prepend)|document\.addEventListener',js): W.append(f'{tag} 的 js 動到 document.body 或整頁事件；只在 render 拿到的 el 裡面畫、綁事件')
    if js and shutil.which('node'):  # 有 node 就檢查語法（沒有就略過，網站上語法錯的外掛只會顯示「載入失敗」，不影響其他部分）
        with tempfile.NamedTemporaryFile('w',suffix='.js',delete=False,encoding='utf-8') as _f: _f.write('(function(registerAddon){\n'+js+'\n})(function(){});')
        _r=subprocess.run(['node','--check',_f.name],capture_output=True,text=True); os.unlink(_f.name)
        if _r.returncode: E.append(f'{tag} 的 js 有語法錯誤：'+next((l for l in _r.stderr.splitlines() if 'Error' in l),'node --check 沒通過')[:160])
    if css:
        _bad=[x.strip() for x in re.findall(r'(?:^|})\s*([^{}@\s][^{}]*)\{',re.sub(r'/\*.*?\*/','',css,flags=re.S)) for x in x.split(',') if x.strip() and not x.strip().startswith('.x-'+i) and not re.match(r'^(from|to|\d+%)$',x.strip())]
        if _bad: E.append(f'{tag} 的 css 每條規則要以 .x-{i} 開頭（避免改到網站其他地方）：'+'、'.join(_bad[:5]))
print(f'章節 {len(D["chapters"])}・節 {len(SECS)}・原圖 {len(figs)}・口訣 {len(mn)}・示意圖 {len(dg)}・互動圖 {len(wg)}・測驗 {nq} 題（自編 {ns}）・註解 {len(D.get("gloss",{}))}'+(f'・外掛 {len(_aid)}' if _aid else ''))
done()
