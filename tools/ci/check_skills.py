#!/usr/bin/env python3
"""公開技能正本 repo（cmud-study-skills）的自動檢查。GitHub Actions 每次推送都會跑；本機也能跑。

usage: python3 tools/ci/check_skills.py [REPO_ROOT]

檢查項目（任何一項 ❌ 就以錯誤結束）：
  1. 所有腳本（skills/*/scripts/*.py、tools/**/*.py）語法正確
  2. 三種網站技能：範例資料過 validate.py；用 template＋範例資料＋第一個配色 build 一頁，
     再用 align_check.py 對自己的技能資料夾檢查，必須「對齊」
  3. 考前小窩技能：範例資料過 validate.py，claude 版與 pages 版都 build 得出來
  4. make_dist.py 產生公開通用版不出錯，產生的內容過公開版自己的檢查（tools/oss_check.py）
  5. AGENTS.md 與 README.md 裡用 `…` 寫到的 repo 內路徑都存在
  6. 題庫技能：skills/question-bank 的範例題庫過 validate_bank.py；放一題「同題不同答案」抓得到、
     note 寫明原因後不再提醒；它和 skills/question-to-word 的 references/transcription-rules.md 逐字相同
  7. 公開 repo 安全檢查：不放 firebase-config.json、交接檔、私人 repo 名稱、token 或私鑰
  8. question-to-word：範例考卷用 build_docx.py 排成 Word，check_docx.py 格式檢查並用
     question-bank 的 docx_to_bank.py 讀回逐題比對（需要 python-docx、Pillow）；同一份考卷 JSON
     用 paper_to_bank.py 放進題庫並過 validate_bank.py；五個技能（三個網站技能、question-to-word、question-bank）的 scripts/pdf_figs.py 逐字相同
     question-to-word 與 question-bank 的 scripts/scan_tools.py 逐字相同
  9. question-explain：範例工作檔過 check、排得出 Word；拿題庫範例試寫回（答案待定的題目補上答案、
     詳解寫進 expl 且不帶講義代號、章節只進對照表不進題庫）並過 validate_bank.py；它的 scripts/validate_bank.py、
     scripts/chapter_map.py 和 question-bank 的逐字相同
 11. class-shared-notes：每個模板都有 template.docx、profile.json、guide.md，且空白模板沒有作者名與內文；
     範例原稿過 check_notes.py，並套每個模板排得出 Word、沒有殘留標記
 10. 章節題目對照表：範例表過 chapter_map.py check；query_bank.py 依表篩章節、to-site 對到單元；
     writeback 不把網站單元寫進題庫
"""
import glob, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', '..'))
SITE_SKILLS = ['exam-quiz-site', 'interactive-review-site', 'image-id-drill-site']
ERR, OK = [], []


def run(args):
    r = subprocess.run([sys.executable] + args, capture_output=True, text=True, cwd=ROOT)
    return r.returncode, (r.stdout + r.stderr).strip()


def bad(msg, detail=''):
    ERR.append(msg)
    print('❌ ' + msg)
    if detail:
        print('   ' + detail.replace('\n', '\n   ')[-2000:])


def good(msg):
    OK.append(msg)
    print('✅ ' + msg)


def p(*a):
    return os.path.join(ROOT, *a)


def sp(skill, *a):
    return os.path.join(ROOT, 'skills', skill, *a)


# 1. 語法
scripts = sorted(glob.glob(p('skills', '*', 'scripts', '*.py')) + glob.glob(p('tools', '**', '*.py'), recursive=True))
broken = []
for f in scripts:
    try:
        compile(open(f, encoding='utf-8').read(), f, 'exec')
    except SyntaxError as e:
        broken.append('%s 第 %s 行：%s' % (os.path.relpath(f, ROOT), e.lineno, e.msg))
if broken:
    bad('腳本語法錯誤', '\n'.join(broken))
else:
    good('腳本語法：%d 支都正確' % len(scripts))

tmp = tempfile.mkdtemp()
try:
    # 2. 三種網站技能
    for k in SITE_SKILLS:
        ex = sp(k, 'references', 'example-data.json')
        code, out = run([sp(k, 'scripts', 'validate.py'), ex])
        if code:
            bad('%s：範例資料沒過 validate.py' % k, out)
            continue
        themes = sorted(glob.glob(sp(k, 'assets', 'themes', '*.css')))
        if not themes:
            bad('%s：assets/themes/ 沒有配色範例' % k)
            continue
        page = os.path.join(tmp, k + '.html')
        code, out = run([sp(k, 'scripts', 'build.py'), sp(k, 'assets', 'template.html'), ex, themes[0], page,
                         '--prompt', sp(k, 'references', 'prompt.md'), '--no-firebase'])
        if code:
            bad('%s：範例網站 build 失敗' % k, out)
            continue
        code, out = run([sp(k, 'scripts', 'align_check.py'), page, sp(k)])
        if code:
            bad('%s：模板、提示詞、規範沒對齊' % k, out)
        else:
            good('%s：範例資料通過、build 成功、align_check 對齊' % k)

    # 3. 考前小窩
    k = 'study-hub-site'
    ex = sp(k, 'references', 'example-data.json')
    code, out = run([sp(k, 'scripts', 'validate.py'), ex])
    if code:
        bad('%s：範例資料沒過 validate.py' % k, out)
    else:
        theme = sorted(glob.glob(sp(k, 'assets', 'themes', '*.css')))[0]
        fails = []
        for target in ('claude', 'pages'):
            code, out = run([sp(k, 'scripts', 'build.py'), sp(k, 'assets', 'template.html'), ex, theme,
                             os.path.join(tmp, 'hub-%s.html' % target), '--target', target, '--allow-missing'])
            if code:
                fails.append('%s 版：%s' % (target, out))
        if fails:
            bad('%s：範例網站 build 失敗' % k, '\n'.join(fails))
        else:
            good('%s：範例資料通過、claude 版與 pages 版都 build 成功' % k)

    # 4. 公開通用版（make_dist.py）
    pub = os.path.join(tmp, 'oss')
    code, out = run([p('tools', 'make_dist.py'), ROOT, pub])
    if code:
        bad('make_dist.py 產生公開通用版失敗', out)
    else:
        open(os.path.join(pub, 'README.md'), 'w', encoding='utf-8').write('# 測試用\n')  # README 不由 make_dist 產生
        code, out = run([os.path.join(pub, '.github', 'scripts', 'check_oss.py'), pub])
        if code:
            bad('make_dist.py 產生的公開通用版沒過 check_oss.py', out)
        else:
            good('make_dist.py：公開通用版產生成功，範例網站、配色與對齊檢查都通過')
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# 5. 文件裡寫到的路徑
missing = []
TOP = ('skills/', 'tools/')
for doc in ('AGENTS.md', 'README.md'):
    if not os.path.exists(p(doc)):
        missing.append('%s（檔案本身）' % doc)
        continue
    for ref in re.findall(r'`([^`\s]+)`', open(p(doc), encoding='utf-8').read()):
        if not ref.startswith(TOP) or '<' in ref or '*' in ref:
            continue
        if not os.path.exists(p(ref.rstrip('/'))):
            missing.append('%s 寫到 %s' % (doc, ref))
if missing:
    bad('文件寫到的路徑不存在', '\n'.join(sorted(set(missing))))
else:
    good('AGENTS.md、README.md 寫到的路徑都存在')

# 6. 題庫技能：範例題庫過 validate_bank.py；question-bank 與 question-to-word 的轉錄規則逐字相同
code, out = run([sp('question-bank', 'scripts', 'validate_bank.py'), sp('question-bank', 'references', 'example-bank')])
if code:
    bad('question-bank：範例題庫沒過 validate_bank.py', out)
else:
    good('question-bank：範例題庫通過 validate_bank.py')
_t = tempfile.mkdtemp()
try:
    import json as _json
    _b = os.path.join(_t, 'bank')
    shutil.copytree(sp('question-bank', 'references', 'example-bank'), _b)
    _pf = os.path.join(_b, 'school', 'patho-c', 'papers', '1142FD.json')
    _d = _json.load(open(_pf, encoding='utf-8'))
    _q = next(x for x in _d['questions'] if x['type'] == 'mc' and x['a'] and not x.get('img') and not x.get('multi'))
    _c = dict(_q, no='99', id=_d['paper']['code'] + '-99', same=[], a=['A' if _q['a'] != ['A'] else 'B'], expl=None)
    _d['questions'].append(_c)
    _out = []
    for _note in ('', '同題不同答案：兩位老師給的答案不同'):
        _c['note'] = _note
        _json.dump(_d, open(_pf, 'w', encoding='utf-8'), ensure_ascii=False)
        _out.append(run([sp('question-bank', 'scripts', 'validate_bank.py'), _b])[1])
    if '⚠️ 同題不同答案' not in _out[0] or '⚠️ 同題不同答案' in _out[1]:
        bad('question-bank：validate_bank.py 的「同題不同答案」檢查不對', '\n---\n'.join(_out))
    else:
        good('question-bank：同題不同答案抓得到，note 寫明原因後不再提醒')
finally:
    shutil.rmtree(_t, ignore_errors=True)
r1 = sp('question-bank', 'references', 'transcription-rules.md')
r2 = sp('question-to-word', 'references', 'transcription-rules.md')
if not (os.path.exists(r1) and os.path.exists(r2)):
    bad('transcription-rules.md 缺檔（skills/question-bank 與 skills/question-to-word 的 references/ 都要有）')
elif open(r1, 'rb').read() != open(r2, 'rb').read():
    bad('skills/question-bank 與 skills/question-to-word 的 references/transcription-rules.md 不一樣：改了一份就複製到另一份')
else:
    good('question-bank 與 question-to-word 的轉錄規則逐字相同')

# 6b. lecture-review-notes：check_stars.py 認得「有 ★ 條目的小節標題要加 ★、沒有的不加」
_t = tempfile.mkdtemp()
try:
    _md = os.path.join(_t, 'notes.md')
    _src = ('## 一、甲\n### 1. 有星\n- ★（國考 113-1）重點\n### ★ 2. 沒星\n- ☆ 次要\n'
            '### 3. 表格\n| 項目 | 值 |\n|---|---|\n| ★ 深度 | 2 mm |\n### 本節相關考古題\n| ★（國考）x |\n'
            '## 二、說明\n### 資料說明\n- ★＝有根據的重點\n')
    open(_md, 'w', encoding='utf-8').write(_src)
    _k = sp('lecture-review-notes', 'scripts', 'check_stars.py')
    c1, o1 = run([_k, _md])
    c2, o2 = run([_k, _md, '--fix'])
    c3, o3 = run([_k, _md])
    _heads = [l for l in open(_md, encoding='utf-8').read().split('\n') if l.startswith('### ')]
    _want = ['### ★ 1. 有星', '### 2. 沒星', '### ★ 3. 表格', '### 本節相關考古題', '### 資料說明']
    if c1 == 0 or c3 != 0 or _heads != _want:
        bad('lecture-review-notes：check_stars.py 範例沒有照規則抓錯與修正', '\n'.join([o1, o2, o3, str(_heads)]))
    else:
        good('lecture-review-notes：check_stars.py 範例抓錯、--fix 修正都正確')
finally:
    shutil.rmtree(_t, ignore_errors=True)

# 7. 公開 repo 安全與防洩漏檢查
SECRET = re.compile(r'gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|-----BEGIN [A-Z ]*PRIVATE KEY-----')
PRIVATE_REF = re.compile(r'claude\.ai/artifact/(?!(.)\1{9,})[A-Za-z0-9]{10,}|[A-Za-z0-9._%+-]+@gmail\.com')
FORBIDDEN_FILES = {'firebase-config.json', '.env', '交接.md', '工作紀錄.md'}
secret_hits, file_hits, ref_hits = [], [], []
self_rel = os.path.relpath(os.path.abspath(__file__), ROOT)
for dirpath, dirs, files in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d != '.git']
    for d in list(dirs):
        if d in ('handoff', 'docs', 'private-skills'):
            file_hits.append(os.path.relpath(os.path.join(dirpath, d), ROOT) + '/')
    for fn in files:
        f = os.path.join(dirpath, fn)
        rel = os.path.relpath(f, ROOT)
        if fn in FORBIDDEN_FILES:
            file_hits.append(rel)
        if os.path.getsize(f) > 20 * 1024 * 1024:
            continue
        try:
            s = open(f, encoding='utf-8').read()
        except (UnicodeDecodeError, OSError):
            continue
        if SECRET.search(s):
            secret_hits.append(rel)
        if rel != self_rel and PRIVATE_REF.search(s):
            ref_hits.append(rel)
if secret_hits:
    bad('檔案裡有像 token 或私鑰的字串，請移除並到 GitHub 撤銷那組 token', '\n'.join(secret_hits))
elif file_hits:
    bad('公開 repo 出現不該放的私人檔案或資料夾', '\n'.join(sorted(set(file_hits))))
elif ref_hits:
    bad('公開 repo 出現疑似私人聯絡信箱或 Artifact 網址', '\n'.join(sorted(set(ref_hits))))
else:
    good('公開 repo 安全檢查通過（無 token、私人檔案或私人連結）')

# 8. question-to-word：範例考卷排 Word、來回驗證；pdf_figs.py 五份一致
figs = [sp(k, 'scripts', 'pdf_figs.py') for k in SITE_SKILLS + ['question-to-word', 'question-bank']]
if any(not os.path.exists(f) for f in figs):
    bad('pdf_figs.py 缺檔', '\n'.join(os.path.relpath(f, ROOT) for f in figs if not os.path.exists(f)))
elif len({open(f, 'rb').read() for f in figs}) != 1:
    bad('三個網站技能、question-to-word 與 question-bank 的 scripts/pdf_figs.py 不一樣：改了一份就複製到其他四份')
else:
    good('五個技能的 pdf_figs.py 逐字相同')
scans = [sp(k, 'scripts', 'scan_tools.py') for k in ('question-to-word', 'question-bank')]
if any(not os.path.exists(f) for f in scans):
    bad('scan_tools.py 缺檔', '\n'.join(os.path.relpath(f, ROOT) for f in scans if not os.path.exists(f)))
elif len({open(f, 'rb').read() for f in scans}) != 1:
    bad('question-to-word 與 question-bank 的 scripts/scan_tools.py 不一樣：改了一份就複製到另一份')
else:
    good('question-to-word 與 question-bank 的 scan_tools.py 逐字相同')
try:
    import docx  # noqa: F401
    import PIL  # noqa: F401
    has_docx = True
except ImportError:
    has_docx = False
    bad('question-to-word：缺 python-docx 或 Pillow，測不了 build_docx.py（pip install python-docx pillow）')
if has_docx:
    qw = sp('question-to-word')
    ex = os.path.join(qw, 'references', 'example-paper', '1142MD.json')
    tmp = tempfile.mkdtemp()
    try:
        code, out = run([os.path.join(qw, 'scripts', 'build_docx.py'), ex, tmp])
        docs = glob.glob(os.path.join(tmp, '*.docx'))
        if code or not docs:
            bad('question-to-word：範例考卷 build_docx.py 失敗', out)
        else:
            code, out = run([os.path.join(qw, 'scripts', 'check_docx.py'), docs[0], '--source', ex])
            if code:
                bad('question-to-word：範例 Word 沒過 check_docx.py（格式或讀回題庫不一致）', out)
            else:
                good('question-to-word：範例考卷排成 Word、格式檢查與讀回題庫逐題比對都通過')
        # 同一份考卷 JSON 直接放進題庫（paper_to_bank.py），要過 validate_bank.py
        sub = os.path.join(tmp, 'bank', '校內', 'demo')
        code, out = run([sp('question-bank', 'scripts', 'paper_to_bank.py'), ex, sub,
                         '--subject', 'demo', '--name', '示範'])
        if code:
            bad('question-bank：範例考卷 JSON 用 paper_to_bank.py 放進題庫失敗', out)
        else:
            code, out = run([sp('question-bank', 'scripts', 'validate_bank.py'), sub, '--fix-index'])
            if code:
                bad('question-bank：paper_to_bank.py 放進題庫的範例沒過 validate_bank.py', out)
            else:
                good('question-bank：範例考卷 JSON 直接放進題庫（paper_to_bank.py）並通過 validate_bank.py')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

# 9. question-explain：工作檔檢查、排 Word、寫回題庫
qe = sp('question-explain')
vb = [sp('question-bank', 'scripts', 'validate_bank.py'), os.path.join(qe, 'scripts', 'validate_bank.py')]
if any(not os.path.exists(f) for f in vb):
    bad('validate_bank.py 缺檔', '\n'.join(os.path.relpath(f, ROOT) for f in vb if not os.path.exists(f)))
elif len({open(f, 'rb').read() for f in vb}) != 1:
    bad('question-bank 與 question-explain 的 scripts/validate_bank.py 不一樣：改了一份就複製到另一份')
else:
    good('question-bank 與 question-explain 的 validate_bank.py 逐字相同')
cmaps = [sp(k, 'scripts', 'chapter_map.py') for k in ('question-bank', 'question-explain')]
if any(not os.path.exists(f) for f in cmaps) or len({open(f, 'rb').read() for f in cmaps}) != 1:
    bad('question-bank 與 question-explain 的 scripts/chapter_map.py 缺檔或不一樣：改了一份就複製到另一份')
else:
    good('question-bank 與 question-explain 的 chapter_map.py 逐字相同')
et = os.path.join(qe, 'scripts', 'explain_tool.py')
es = os.path.join(qe, 'references', 'example-sheet.json')
code, out = run([et, 'check', es])
if code:
    bad('question-explain：範例工作檔沒過 check', out)
else:
    tmp = tempfile.mkdtemp()
    try:
        msgs = []
        if has_docx:
            code, out = run([et, 'doc', es, os.path.join(tmp, 'out'), '--no-pdf'])
            if code or not glob.glob(os.path.join(tmp, 'out', '*.docx')):
                msgs.append('排 Word 失敗：' + out)
        bank = os.path.join(tmp, 'example-bank')
        shutil.copytree(sp('question-bank', 'references', 'example-bank'), bank)
        subj = os.path.join(bank, 'school', 'patho-c')
        import json as _json
        pf = os.path.join(subj, 'papers', '1142FD.json')
        d = _json.load(open(pf, encoding='utf-8'))
        d['questions'][0].update({'a': [], 'ansFrom': 'pending', 'chapters': [], 'mainChapter': None})
        _json.dump(d, open(pf, 'w', encoding='utf-8'), ensure_ascii=False)
        cm = os.path.join(tmp, '章節題目對照.md')
        code, out = run([et, 'writeback', es, subj, '--map', cm])
        d = _json.load(open(pf, encoding='utf-8'))
        q = d['questions'][0]
        if code or q.get('a') != ['B'] or q.get('ansFrom') != 'self' or not q.get('expl') \
                or q.get('chapters') or q.get('mainChapter') or q['expl'].get('by') != 'question-explain-1151':
            msgs.append('寫回題庫結果不對：' + out)
        if re.search(r'L\d\d', _json.dumps([x.get('expl') for x in d['questions']] + [q.get('note')], ensure_ascii=False)):
            msgs.append('寫回題庫的詳解還有講義代號')
        if not os.path.exists(cm) or '## L01' not in open(cm, encoding='utf-8').read():
            msgs.append('章節沒有寫進對照表：' + out)
        if msgs:
            bad('question-explain：範例沒通過', '\n'.join(msgs))
        else:
            good('question-explain：範例工作檔過 check、排得出 Word、寫回題庫並通過 validate_bank.py')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

# 10. 章節題目對照表
tmp = tempfile.mkdtemp()
try:
    import json as _json
    qb = sp('question-bank', 'scripts', 'query_bank.py')
    em = sp('question-bank', 'references', 'example-chapter-map.md')
    subj = os.path.join(tmp, 'bank', 'school', 'patho-c')
    shutil.copytree(sp('question-bank', 'references', 'example-bank', 'school', 'patho-c'), subj)
    msgs = []
    code, out = run([sp('question-bank', 'scripts', 'chapter_map.py'), 'check', em, subj])
    if code:
        msgs.append('範例對照表沒過 check：' + out)
    code, out = run([qb, 'select', subj, '--chapters', 'L01'])
    if code == 0:
        msgs.append('沒給 --map 就依章節篩題，應該要停下來')
    part = os.path.join(tmp, 'part.json')
    code, out = run([qb, 'to-site', subj, '--map', em, '--chapters', 'L01', '--units', 'L01=1,L02=2', '--out', part])
    d = _json.load(open(part, encoding='utf-8')) if os.path.exists(part) else {}
    if code or not d.get('qs') or d.get('noUnit') or any(x['u'] not in (1, 2) for x in d['qs']):
        msgs.append('to-site 依對照表篩題、對單元不對：' + out)
    else:
        site = os.path.join(tmp, 'data.json')
        _json.dump({'site': {'storageKey': 'demo-1151'}, 'units': [{'id': 1, 'code': 'L01', 'name': 'x'}],
                    'qs': [dict(x, e=['a'] * len(x.get('o') or ['a'])) for x in d['qs']], 'topics': {}},
                   open(site, 'w', encoding='utf-8'), ensure_ascii=False)
        code, out = run([qb, 'writeback', site, subj])
        left = [q['id'] for f in glob.glob(os.path.join(subj, 'papers', '*.json'))
                for q in _json.load(open(f, encoding='utf-8'))['questions'] if q.get('chapters') or q.get('mainChapter')]
        if code or left:
            msgs.append('writeback 又把章節寫進題庫：%s %s' % ('、'.join(left), out))
    if msgs:
        bad('章節題目對照表沒通過', '\n'.join(msgs))
    else:
        good('章節題目對照表：範例表通過、依表篩題與對單元正確、收回詳解時題庫不帶章節')
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# 11. 班級共筆
tmp = tempfile.mkdtemp()
try:
    import json as _json, docx as _docx
    cs, msgs = 'class-shared-notes', []
    ex = sp(cs, 'references', 'example-notes.md')
    tpls = sorted(d for d in glob.glob(sp(cs, 'assets', 'templates', '*')) if os.path.isdir(d))
    for d in tpls:
        n = os.path.basename(d)
        lack = [f for f in ('template.docx', 'profile.json', 'guide.md') if not os.path.exists(os.path.join(d, f))]
        if lack:
            msgs.append('%s 缺 %s' % (n, '、'.join(lack)))
            continue
        t = _docx.Document(os.path.join(d, 'template.docx'))
        if t.core_properties.author or t.core_properties.last_modified_by or any(p.text.strip() for p in t.paragraphs):
            msgs.append(n + ' 的空白模板還有作者名或內文')
        if _json.load(open(os.path.join(d, 'profile.json'), encoding='utf-8')).get('id') != n:
            msgs.append(n + ' 的 profile.json id 和資料夾名不同')
        out = os.path.join(tmp, n + '.docx')
        for a in ([sp(cs, 'scripts', 'check_notes.py'), ex, '--template', n],
                  [sp(cs, 'scripts', 'build_notes.py'), ex, out, '--template', n, '--no-pages']):
            code, o = run(a)
            if code:
                msgs.append('%s：%s' % (n, o))
        if os.path.exists(out):
            x = _docx.Document(out)
            txt = '\n'.join([p.text for p in x.paragraphs] + [c.text for b in x.tables for r in b.rows for c in r.cells])
            if re.search(r'@@|\[\[|\]\]|\*\*|\{\{', txt) or '固態(solid)' not in txt or len(x.tables) != 2:
                msgs.append(n + ' 排出來的 Word 有殘留標記或少內容')
    if not tpls or msgs:
        bad('class-shared-notes 沒通過', '\n'.join(msgs) or '沒有任何模板')
    else:
        good('class-shared-notes：%d 個模板檔案齊全，範例原稿都排得出 Word' % len(tpls))
except ImportError:
    bad('class-shared-notes 檢查需要 python-docx、Pillow')
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print('\n結果：%d 通過，%d 錯誤' % (len(OK), len(ERR)))
sys.exit(1 if ERR else 0)
