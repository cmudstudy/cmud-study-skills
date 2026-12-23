#!/usr/bin/env python3
"""考古題逐題詳解（question-explain）的工具：做工作檔、檢查、寫回題庫、排 Word／PDF。

用法：
  1. 做工作檔（把題目抄進一個 JSON，之後逐題填答案、章節、詳解）：
     python3 explain_tool.py sheet <題庫科目資料夾 或 考卷 JSON>... [--papers 1141MD,1132MD]
                                   [--mode full|answer] [--lecture-sem 1151] [--author 名字]
                                   [--subject-name 藥理B1] [--map 章節題目對照.md] --out sheet.json
     - 給題庫科目資料夾（有 index.json、papers/）：從題庫取題。題庫不標章節：給 --map 時，
       章節表與每題的章節從章節題目對照表帶進來。
       沒給 --papers 時收這個資料夾全部考卷。
     - 給考卷 JSON 檔（question-to-word 做的、或題庫的 papers/<代碼>.json）：沒有題庫時用。
     - 題目已有的答案、章節、詳解會帶進工作檔，改寫或沿用都可以。

  2. 檢查工作檔（寫完一定要跑；有 ❌ 不能輸出）：
     python3 explain_tool.py check sheet.json

  3. 寫回題庫（只有題目來自題庫時）：
     python3 explain_tool.py writeback sheet.json <題庫科目資料夾> [--by question-explain-1151]
                                       [--map 章節題目對照.md] [--dry-run]
     - 答案：題庫答案待定（ansFrom pending）的題目寫入工作檔的答案；題庫已有答案、而工作檔不同的
       不改，改在 expl.n 寫「⚠️ 依講義判斷答案為 …」並列出來。
     - 章節：不寫進題庫。給 --map 時更新那張章節題目對照表（沒有就新建）：同一題以工作檔為準，
       x.inRange 是 false 的列進「範圍外」。
     - 詳解（mode full）：寫進 expl（e、k、t、n、as、by、at），同一題舊的詳解直接覆蓋。
     - 寫進題庫的文字裡，講義代號（L03）一律換成講義名稱（照 lectures）；Word 照舊用代號。
     - 寫完自動跑同資料夾的 validate_bank.py --fix-index。

  4. 排 Word 並轉 PDF：
     python3 explain_tool.py doc sheet.json <輸出資料夾> [--images <圖片根目錄>] [--no-pdf]
     - 檔名＝工作檔 title（CMU<科目><期中或期末>_詳解_<學年學期>_<系所>）。
     - PDF 用 LibreOffice（soffice）由 Word 轉出；轉不了時只給 Word 並印出原因。
     - 圖片：img[].file 相對於圖片根目錄；沒給 --images 時用工作檔 sources 記的位置。

工作檔格式見 references/worksheet.md。
"""
import argparse, copy, datetime, glob, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chapter_map import load_map, merge, new_map, save_map

TODAY = datetime.date.today().isoformat()
LETTERS = 'ABCDE'
FORMAT = 'question-explain/1'
DEPT_SHORT = {'D': '牙醫', 'C': '中乙', 'M': '醫學', 'J': '中甲', 'U': '系別不明'}
EXAM_SHORT = {'M': '中', 'F': '末'}
SRC_LABEL = {'official': '卷末參考答案表', 'notes': '詳解共筆', 'handwritten': '卷面手寫答案',
             'self': '自行判斷（依講義）', 'national': '考選部公告', 'none': '此題無解（X）',
             'missing': '題目不完整（N）', 'pending': '待定（尚無參考答案）'}
ANS_DONE = {'official', 'notes', 'handwritten', 'self', 'national', 'none', 'missing'}
RE_PREFIX = re.compile(r'^\s*(對|錯|正確|錯誤)\s*[。．.：:，,]\s*')
RE_ID = re.compile(r'^[A-Za-z0-9]+-E?\d+[a-z]?$')


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def save(p, d):
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write('\n')


# ---------- 代號 ----------

def disp_code(code, names=None):
    """考卷代碼 → 共筆用的代號：1141MD → 牙醫11401中；國考與看不懂的照原代碼。"""
    if names and code in names:
        return names[code]
    m = re.match(r'^(\d{3})(\d)([MF])([DCMJU])', code)
    if m:
        return '%s%s0%s%s' % (DEPT_SHORT[m.group(4)], m.group(1), m.group(2), EXAM_SHORT[m.group(3)])
    m = re.match(r'^UNK([MF])([DCMJU])', code)
    if m:
        return '%s年度不明%s' % (DEPT_SHORT[m.group(2)], EXAM_SHORT[m.group(1)])
    return code


def disp_no(no):
    m = re.match(r'^(\d+)(.*)$', str(no))
    return ('%02d%s' % (int(m.group(1)), m.group(2))) if m else str(no)


def disp_id(qid, names=None):
    code, _, no = qid.rpartition('-')
    return '%s-%s' % (disp_code(code, names), disp_no(no))


# ---------- sheet ----------

def read_source(path, papers_filter):
    """回傳 (來源描述, 科目資料夾或 None, index 或 None, [考卷 dict])。"""
    if os.path.isdir(path):
        idx_p = os.path.join(path, 'index.json')
        idx = load(idx_p) if os.path.exists(idx_p) else None
        out = []
        for f in sorted(glob.glob(os.path.join(path, 'papers', '*.json'))):
            d = load(f)
            code = d.get('paper', {}).get('code')
            if papers_filter and code not in papers_filter:
                continue
            out.append(d)
        return {'kind': 'bank', 'path': os.path.abspath(path), 'images': os.path.join(os.path.abspath(path), 'images')}, idx, out
    d = load(path)
    if papers_filter and d.get('paper', {}).get('code') not in papers_filter:
        return None, None, []
    base = os.path.dirname(os.path.abspath(path))
    img = os.path.join(base, 'images')
    if not os.path.isdir(img) and os.path.isdir(os.path.join(base, '..', 'images')):
        img = os.path.abspath(os.path.join(base, '..', 'images'))
    return {'kind': 'paper', 'path': os.path.abspath(path), 'images': img}, None, [d]


def blank_x(q):
    x = {'ansWas': q.get('ansFrom'), 'inRange': True, 'point': '', 'src': '', 'need': '', 'confuse': '', 'why': '', 'n': '',
         'dup': {'same': list(q.get('same') or []), 'concept': []}}
    ex = q.get('expl')
    if q['type'] == 'mc':
        x['opts'] = ['' for _ in q.get('o') or []]
        if ex and len(ex.get('e') or []) == len(x['opts']):
            x['opts'] = [RE_PREFIX.sub('', s) for s in ex['e']]
    else:
        x['body'] = list((ex or {}).get('e') or [])
    if ex:
        k = ex.get('k') or {}
        x['need'] = k.get('白', '') or k.get('專', '')
        x['confuse'] = k.get('錯', '')
        x['n'] = ex.get('n', '')
        x['topics'] = list(ex.get('t') or [])
        x['from'] = '題庫已有詳解（%s %s）' % (ex.get('by', ''), ex.get('at', ''))
    return x


def cmd_sheet(a):
    pf = set(p for p in (a.papers or '').split(',') if p)
    sources, papers, questions = [], [], []
    cmap = load_map(a.map) if a.map and os.path.exists(a.map) else new_map()
    lectures, lecture_from = dict(cmap['chapters']), cmap['from']
    for p in a.inputs:
        src, idx, lst = read_source(p, pf)
        if src is None:
            continue
        sources.append(src)
        for d in lst:
            pp = copy.deepcopy(d.get('paper') or {})
            code = pp.get('code')
            pp.pop('sections', None)
            pp['groups'] = d.get('groups') or {}
            pp['source'] = len(sources) - 1
            papers.append(pp)
            for q in d.get('questions') or []:
                qq = copy.deepcopy(q)
                qq['paper'] = code
                qq['x'] = blank_x(q)
                qq['chapters'] = list(cmap['map'].get(q['id'], []))
                qq['mainChapter'] = qq['chapters'][0] if qq['chapters'] else None
                if q['id'] in cmap['out']:
                    qq['x']['inRange'] = False
                qq.pop('expl', None)
                questions.append(qq)
    if not papers:
        sys.exit('❌ 沒有讀到任何考卷（看一下路徑與 --papers）')
    first = papers[0]
    sem = re.sub(r'(\d{3})(\d)', r'\g<1>0\2', first.get('year', ''))
    exam = {'mid': '期中', 'final': '期末'}.get(first.get('exam'), '')
    subj = a.subject_name or re.sub(r'^CMU|(期中|期末).*$', '', first.get('title', '')) or first.get('subject', '')
    title = 'CMU%s%s_詳解_%s_%s' % (subj, exam, sem, first.get('dept', '')) if exam else '%s_詳解' % first.get('title', first.get('code'))
    sheet = {
        'format': FORMAT, 'mode': a.mode, 'title': title, 'author': a.author or '', 'date': TODAY,
        'subjectName': subj, 'lectureSem': a.lecture_sem or '', 'lectures': lectures,
        'lecturesFrom': lecture_from, 'codeNames': {}, 'pastPapers': {}, 'notes': [],
        'sources': sources, 'papers': papers, 'questions': questions}
    save(a.out, sheet)
    print('✅ %s：%d 份考卷、%d 題（mode %s）' % (a.out, len(papers), len(questions), a.mode))
    pend = [q['id'] for q in questions if q.get('ansFrom') == 'pending']
    if pend:
        print('   答案待定 %d 題：%s' % (len(pend), '、'.join(pend[:20]) + ('…' if len(pend) > 20 else '')))
    had = sum(1 for q in questions if q['x'].get('from'))
    if had:
        print('   已有詳解帶進來 %d 題（x.from 有寫），沿用或改寫都可以' % had)
    if not lectures:
        print('   ⚠️ 沒有章節表：請把今年講義的 代號→講義名 填進 lectures')


# ---------- check ----------

def check_sheet(s):
    err, warn = [], []
    if s.get('format') != FORMAT:
        err.append('format 要是 %s' % FORMAT)
    mode = s.get('mode')
    if mode not in ('full', 'answer'):
        err.append('mode 只能是 full（參考答案＋詳解）或 answer（只寫參考答案）')
    if not s.get('title'):
        err.append('title 不能是空的')
    lec = s.get('lectures') or {}
    if not lec:
        warn.append('lectures（講義代號表）是空的，章節標不了')
    seen = set()
    for q in s.get('questions') or []:
        w = q.get('id', '(沒有 id)')
        if w in seen:
            err.append('%s：id 重複' % w)
        seen.add(w)
        x = q.get('x') or {}
        af = q.get('ansFrom')
        if q.get('type') == 'mc':
            n = len(q.get('o') or [])
            a = q.get('a') or []
            if af == 'pending' or (not a and af not in ('none', 'missing')):
                err.append('%s：還沒有答案（a 是空的）；依講義定好後 ansFrom 寫 self' % w)
            for l in a:
                if l not in LETTERS[:n]:
                    err.append('%s：答案 %r 不在選項範圍' % (w, l))
            if a and af in ('none', 'missing', 'pending'):
                err.append('%s：有答案但 ansFrom 是 %s' % (w, af))
        else:
            if af == 'pending' or (q.get('ans') is None and af not in ('none', 'missing')):
                err.append('%s：非選題還沒有參考答案（ans）；寫好要點後 ansFrom 寫 self' % w)
        if af not in ANS_DONE and af != 'pending':
            err.append('%s：ansFrom %r 不認得' % (w, af))
        if af == 'self' and not (x.get('why') or '').strip():
            (err if x.get('ansWas') in ('pending', None) else warn).append(
                '%s：自行判斷的答案要在 x.why 寫一句依據（講義哪裡）' % w)
        ch = q.get('chapters') or []
        mc = q.get('mainChapter')
        if x.get('inRange', True) and not ch:
            warn.append('%s：沒標章節' % w)
        for c in ch:
            if c not in lec:
                err.append('%s：章節 %r 不在 lectures 裡' % (w, c))
        if mc is not None and mc not in ch:
            err.append('%s：mainChapter 要在 chapters 裡' % w)
        if ch and mc is None:
            err.append('%s：有 chapters 但沒有 mainChapter' % w)
        dup = x.get('dup') or {}
        for i in (dup.get('same') or []):
            if not RE_ID.match(str(i)):
                err.append('%s：dup.same 的 %r 不是題目 ID（例 1132MD-4）' % (w, i))
        for c in (dup.get('concept') or []):
            if not isinstance(c, dict) or not RE_ID.match(str(c.get('id', ''))):
                err.append('%s：dup.concept 每筆要是 {"id":"1132MD-4","diff":"差在哪"}' % w)
        if mode == 'full':
            if q.get('type') == 'mc':
                opts = x.get('opts') or []
                if len(opts) != len(q.get('o') or []):
                    err.append('%s：x.opts 數量（%d）要等於選項數（%d）' % (w, len(opts), len(q.get('o') or [])))
                elif not all(isinstance(t, str) and t.strip() for t in opts):
                    err.append('%s：每個選項都要有詳解（x.opts 有空的）' % w)
            elif not [t for t in (x.get('body') or []) if str(t).strip()]:
                err.append('%s：非選題詳解 x.body 是空的' % w)
            if not (x.get('src') or '').strip():
                warn.append('%s：沒寫出處 x.src' % w)
            if not (x.get('need') or '').strip():
                err.append('%s：沒寫本題需知道 x.need' % w)
    return err, warn


def cmd_check(a):
    s = load(a.sheet)
    err, warn = check_sheet(s)
    for m in err:
        print('❌ ' + m)
    for m in warn:
        print('⚠️ ' + m)
    qs = s.get('questions') or []
    print('%s %d 題：❌ %d、⚠️ %d' % ('✅' if not err else '—', len(qs), len(err), len(warn)))
    sys.exit(1 if err else 0)


# ---------- writeback ----------

RE_LCODE = re.compile(r'(?<![A-Za-z0-9\-])(L\d{2})(?:-(\d))?(?!\d)')


def plain_src(o, lec):
    """講義代號（L03）換成講義名稱：代號明年可能換，題庫只留名稱與頁碼。字串、陣列、物件都可以。"""
    if isinstance(o, list):
        return [plain_src(x, lec) for x in o]
    if isinstance(o, dict):
        return {k: plain_src(v, lec) for k, v in o.items()}
    if not isinstance(o, str):
        return o

    def rep(m):
        name = (lec.get(m.group(1)) or '').strip()
        if not name:
            return m.group(0)
        return '「%s」%s' % (name, '第 %s 份' % m.group(2) if m.group(2) else '')
    for c, name in lec.items():  # 「L03 Pharmacokinetics p.12」本來就寫了名稱：只拿掉代號
        if name:
            o = re.sub(r'(?<![A-Za-z0-9\-])%s\s+(?=%s)' % (re.escape(c), re.escape(name)), '', o)
    o = re.sub(r'(?<=[\u3000-\u9fff\uff00-\uffef]) (?=L\d{2}(?!\d))', '', o)
    return re.sub(r'(」) (?=p\.)', r'\1', RE_LCODE.sub(rep, o))


def expl_of(q, sheet, by):
    x = q.get('x') or {}
    if q['type'] == 'mc':
        e = []
        src = (x.get('src') or '').strip()
        for i, t in enumerate(x.get('opts') or []):
            t = RE_PREFIX.sub('', t.strip())
            if LETTERS[i] in (q.get('a') or []):
                e.append('正確：' + t + ('（%s）' % src if src and src not in t else ''))
            else:
                e.append(t)
    else:
        e = [str(t) for t in x.get('body') or [] if str(t).strip()]
        if x.get('src'):
            e.append('出處：' + x['src'])
    k = {}
    if (x.get('need') or '').strip():
        k['白'] = x['need'].strip()
    if (x.get('confuse') or '').strip():
        k['錯'] = x['confuse'].strip()
    n = (x.get('n') or '').strip()
    concept = [c for c in ((x.get('dup') or {}).get('concept') or []) if isinstance(c, dict)]
    if concept:
        cn = '同觀念：' + '；'.join('%s%s' % (disp_id(c['id'], sheet.get('codeNames')),
                                            ('（%s）' % c['diff']) if c.get('diff') else '') for c in concept)
        n = (n + ' ' + cn).strip()
    lec = sheet.get('lectures') or {}
    e, k, n = plain_src(e, lec), plain_src(k, lec), plain_src(n, lec)
    ex = {'e': e, 't': list(x.get('topics') or []), 'n': n, 'as': q.get('ansFrom'), 'by': by, 'at': TODAY}
    if k:
        ex['k'] = k
    return ex


def same_answer(bq, q):
    if q['type'] == 'mc':
        return sorted(bq.get('a') or []) == sorted(q.get('a') or [])
    return (bq.get('ans') or []) == (q.get('ans') or [])


def cmd_writeback(a):
    s = load(a.sheet)
    err, warn = check_sheet(s)
    if err:
        for m in err:
            print('❌ ' + m)
        sys.exit('❌ 工作檔還有錯，先跑 check 修好再寫回')
    subj = a.subject_dir
    idx_p = os.path.join(subj, 'index.json')
    if not os.path.exists(idx_p):
        sys.exit('❌ %s 不是題庫科目資料夾（沒有 index.json）' % subj)
    idx = load(idx_p)
    by = a.by or ('question-explain-%s' % (s.get('lectureSem') or TODAY[:4]))
    mode = s.get('mode')
    lec = s.get('lectures') or {}
    files, changed = {}, set()
    stat = {'答案補上': 0, '答案不同未改': 0, '詳解': 0, '詳解覆蓋': 0}
    notes, missing = [], []
    # 章節：只進對照表，不進題庫
    assign, outs = {}, {}
    for q in s['questions']:
        code = q.get('paper') or q['id'].rpartition('-')[0]
        fp = os.path.join(subj, 'papers', code + '.json')
        if fp not in files:
            if not os.path.exists(fp):
                missing.append(q['id'])
                continue
            files[fp] = load(fp)
        bq = next((t for t in files[fp]['questions'] if t.get('id') == q['id']), None)
        if bq is None:
            missing.append(q['id'])
            continue
        dirty = False
        diff_note = ''
        why = plain_src((q.get('x') or {}).get('why', '') or '', lec).strip()
        if bq.get('ansFrom') == 'pending' or (not same_answer(bq, q) and bq.get('ansFrom') in (None, '')):
            if q['type'] == 'mc':
                bq['a'] = list(q.get('a') or [])
            else:
                bq['ans'] = plain_src(q.get('ans'), lec)
                bq['kw'] = list(q.get('kw') or [])
            bq['ansFrom'] = q.get('ansFrom')
            if q.get('ansFrom') == 'self':
                add = '答案依講義判斷（%s）：%s' % (by, why)
                bq['note'] = (bq.get('note', '') + ' ' + add).strip()
            stat['答案補上'] += 1
            dirty = True
        elif not same_answer(bq, q):
            shown = '、'.join(q.get('a') or []) if q['type'] == 'mc' else '；'.join(q.get('ans') or [])
            old = '、'.join(bq.get('a') or []) if q['type'] == 'mc' else '；'.join(bq.get('ans') or [])
            diff_note = '⚠️ 依講義判斷答案為 %s（題庫答案 %s，來源 %s）：%s' % (
                shown, old or '無', bq.get('ansFrom'), why)
            notes.append('%s 答案不同，沒改題庫答案：工作檔 %s、題庫 %s' % (q['id'], shown, old))
            stat['答案不同未改'] += 1
        ch = q.get('chapters') or []
        if (q.get('x') or {}).get('inRange', True) is False:
            outs[q['id']] = '考點今年沒教' + ('（最接近 %s）' % q['mainChapter'] if q.get('mainChapter') else '')
        elif ch:
            assign[q['id']] = [q['mainChapter']] + [c for c in ch if c != q['mainChapter']]
        if mode == 'full':
            ex = expl_of(q, s, by)
            if bq.get('ansFrom') != q.get('ansFrom') and diff_note:
                ex['as'] = bq.get('ansFrom')
            if diff_note:
                ex['n'] = (diff_note + ' ' + ex['n']).strip()
            tps = idx.get('topics') or {}
            bad = [t for t in ex['t'] if t not in tps]
            if bad:
                notes.append('%s 的觀念卡 %s 不在 index.json 的 topics，沒寫進去' % (q['id'], '、'.join(bad)))
                ex['t'] = [t for t in ex['t'] if t in tps]
            if bq.get('expl'):
                stat['詳解覆蓋'] += 1
            bq['expl'] = ex
            stat['詳解'] += 1
            dirty = True
        for i in (q.get('x') or {}).get('dup', {}).get('same') or []:
            if i not in (bq.get('same') or []):
                notes.append('%s 和 %s 判定為相同題，題庫 same 還沒寫（照題庫找重複的規則確認後再互相寫上）' % (q['id'], i))
        if dirty:
            files[fp]['paper']['updated'] = TODAY
            changed.add(fp)
    print('寫回 %s（by %s，mode %s）' % (subj, by, mode))
    print('  ' + '、'.join('%s %d 題' % (k, v) for k, v in stat.items()))
    if missing:
        print('  ⚠️ 題庫找不到：%s' % '、'.join(missing))
    for m in notes:
        print('  • ' + m)
    if a.map:
        m = load_map(a.map) if os.path.exists(a.map) else new_map(idx.get('key', ''), idx.get('name', ''))
        m['sem'] = m['sem'] or s.get('lectureSem') or ''
        m['from'] = m['from'] or s.get('lecturesFrom') or ''
        for c in sorted(set(lec) & set(m['chapters'])):
            if lec[c] and lec[c] != m['chapters'][c]:
                print('  • 章節 %s 名稱不同：對照表「%s」改成工作檔「%s」' % (c, m['chapters'][c], lec[c]))
        merge(m, lec, assign, outs)
        print('章節題目對照表 %s：分章 %d 題、範圍外 %d 題' % (a.map, len(assign), len(outs)))
    elif assign or outs:
        print('  ⚠️ 工作檔有標章節，但沒給 --map，章節沒有存（題庫不標章節）')
    if a.dry_run:
        print('（--dry-run：沒有寫檔）')
        return
    if a.map:
        save_map(a.map, m)
    for fp in changed:
        save(fp, files[fp])
    save(idx_p, idx)
    v = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'validate_bank.py')
    r = subprocess.run([sys.executable, v, subj, '--fix-index'], capture_output=True, text=True)
    print(r.stdout.strip()[-2000:])
    if r.returncode:
        sys.exit('❌ validate_bank.py 有錯，請修好再推')


# ---------- doc ----------

def cmd_doc(a):
    try:
        import docx
        from docx.enum.text import WD_BREAK
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        from docx.shared import Cm, Pt
    except ImportError:
        sys.exit('需要 python-docx：pip install python-docx --break-system-packages')
    s = load(a.sheet)
    err, warn = check_sheet(s)
    if err:
        for m in err:
            print('❌ ' + m)
        sys.exit('❌ 工作檔還有錯，先跑 check 修好再排')
    names = s.get('codeNames') or {}
    mode = s['mode']
    qs = s['questions']
    papers = {p['code']: p for p in s['papers']}
    lec = s.get('lectures') or {}
    roots = [a.images] if a.images else [src.get('images') for src in s.get('sources') or []]

    doc = docx.Document()
    st = doc.styles['Normal']
    st.font.name, st.font.size = 'Times New Roman', Pt(11)
    st.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'), 'Microsoft JhengHei')
    for nm in ('Title', 'Heading 1', 'Heading 2', 'Heading 3'):
        try:
            doc.styles[nm].element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'), 'Microsoft JhengHei')
        except KeyError:
            pass
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = Cm(2)
    sec.top_margin = sec.bottom_margin = Cm(2)
    doc.core_properties.title = s['title']
    doc.core_properties.author = s.get('author', '')

    def para(text='', bold_lead=None, style=None):
        p = doc.add_paragraph(style=style)
        if bold_lead:
            p.add_run(bold_lead).bold = True
        lines = str(text).split('\n')
        for i, ln in enumerate(lines):
            if i:
                p.add_run().add_break(WD_BREAK.LINE)
            p.add_run(ln)
        p.paragraph_format.space_after = Pt(4)
        return p

    def table(head, rows, widths=None):
        t = doc.add_table(rows=1, cols=len(head))
        t.style = 'Table Grid'
        for i, h in enumerate(head):
            c = t.rows[0].cells[i]
            c.text = ''
            c.paragraphs[0].add_run(h).bold = True
        for r in rows:
            cells = t.add_row().cells
            for i, v in enumerate(r):
                cells[i].text = str(v)
        if widths:
            t.autofit = False
            for i, w in enumerate(widths):
                t.columns[i].width = Cm(w)
            for row in t.rows:
                for i, w in enumerate(widths):
                    row.cells[i].width = Cm(w)
        doc.add_paragraph()
        return t

    def find_img(f):
        for r in roots:
            if r and os.path.exists(os.path.join(r, f)):
                return os.path.join(r, f)
        return None

    def add_imgs(imgs, where):
        for im in imgs or []:
            if im.get('at') != where:
                continue
            p = find_img(im.get('file', ''))
            if p:
                try:
                    doc.add_picture(p, width=Cm(12))
                except Exception:  # noqa
                    para('〔圖：%s（放不進 Word）〕' % im.get('desc', im.get('file')))
            else:
                para('〔圖：%s（找不到圖檔 %s）〕' % (im.get('desc', ''), im.get('file')))

    def ans_text(q):
        if q['type'] == 'mc':
            if q.get('ansFrom') == 'none':
                return 'X（此題無解）'
            if q.get('ansFrom') == 'missing':
                return 'N（題目不完整）'
            a_ = q.get('a') or []
            return ''.join(a_) if len(a_) <= 1 else '(%s)' % ''.join(a_)
        return '\n'.join('・' + t for t in (q.get('ans') or [])) or '—'

    def short_ans(q):
        if q['type'] != 'mc':
            return '問答'
        t = ans_text(q)
        return t[0] if t[:1] in 'XN' else t

    in_r = [q for q in qs if (q.get('x') or {}).get('inRange', True)]
    out_r = [q for q in qs if not (q.get('x') or {}).get('inRange', True)]

    doc.add_heading(s['title'], 0)
    para('%s · %s' % (s.get('date', TODAY), s.get('author', '')))

    # 全部答案與使用說明
    doc.add_heading('全部答案與使用說明', 1)
    srcs = {}
    for q in qs:
        srcs.setdefault(SRC_LABEL.get(q.get('ansFrom'), q.get('ansFrom')), []).append(disp_no(q['no']))
    same_n = [disp_no(q['no']) for q in qs if (q.get('x') or {}).get('dup', {}).get('same')]
    intro = '本卷共 %d 題。' % len(qs)
    if same_n:
        intro += '和歷屆考古相同的題目：第 %s 題。' % '、'.join(same_n)
    if out_r:
        intro += '範圍外：第 %s 題（放在最後一區，仍附詳解）。' % '、'.join(disp_no(q['no']) for q in out_r)
    intro += '答案來源：' + '；'.join('%s（第 %s 題）' % (k, '、'.join(v)) if len(srcs) > 1 else k
                                 for k, v in srcs.items()) + '。'
    if any(q.get('ansFrom') == 'self' for q in qs):
        intro += '標「自行判斷」的答案是依講義判斷，如與老師公布答案不同，以老師為準。'
    para(intro)
    if mode == 'answer':
        para('這份只寫參考答案與章節，還沒有逐選項詳解。')
    multi_p = len(papers) > 1
    rows = []
    for c in papers:
        mcs = [q for q in qs if q['type'] == 'mc' and q['paper'] == c]
        for i in range(0, len(mcs), 10):
            chunk = mcs[i:i + 10]
            rows.append([(disp_code(c, names) + ' ' if multi_p else '') +
                         '%s–%s' % (disp_no(chunk[0]['no']), disp_no(chunk[-1]['no']))] +
                        [short_ans(q) for q in chunk] + [''] * (10 - len(chunk)))
    if rows:
        table(['題號'] + [str(i) for i in range(1, 11)], rows, [4.0 if multi_p else 2.2] + [1.2] * 10)
    eg = qs[0]['id']
    para('題號規則：系級＋學年學期＋中／末（期中／期末）＋「-」＋兩位數題號。例：%s＝%s 第 %s 題。' % (
        disp_id(eg, names), papers.get(qs[0]['paper'], {}).get('title', ''), qs[0]['no']))
    if mode == 'full':
        para('每題格式：題幹與選項 → 【答案】 → 【各選項詳解】 → 【出處】 → 【本題需知道】 → 【考古重複】。')
    else:
        para('每題格式：題幹與選項 → 【答案】 → 【答案依據】 → 【章節】。')
    if lec:
        para('講義代號表（出處的 p. 為講義投影片頁碼）：')
        table(['代號', '講義'], sorted(lec.items()), [2.5, 14])
    past = dict(s.get('pastPapers') or {})
    for c, p in papers.items():
        past.setdefault(c, p.get('title', ''))
    refs = set()
    for q in qs:
        d = (q.get('x') or {}).get('dup') or {}
        refs.update(i.rpartition('-')[0] for i in d.get('same') or [])
        refs.update(c.get('id', '').rpartition('-')[0] for c in d.get('concept') or [] if isinstance(c, dict))
    for c in sorted(refs):
        past.setdefault(c, '')
    if past:
        para('考古代號表：')
        table(['代號', '考卷'], [(disp_code(c, names), (v or c) + ('（本卷）' if c in papers else ''))
                              for c, v in sorted(past.items())], [4, 12.5])
    para('「相同題」：考點與正解內容相同（選項順序可以不同）。「同觀念」：考同一個觀念，但問法或正解不同。')
    for n in s.get('notes') or []:
        para('特別注意：' + n)

    # 考卷說明
    doc.add_heading('考卷說明', 1)
    for c, p in papers.items():
        if len(papers) > 1:
            doc.add_heading(disp_code(c, names), 2)
        pq = [q for q in qs if q['paper'] == c]
        para(p.get('answerFrom') or '、'.join(sorted({SRC_LABEL.get(q.get('ansFrom'), '') for q in pq})), '答案依據：')
        items = [('推斷的考卷資訊', p.get('inferred') or []), ('資料來源', p.get('sources') or [])]
        for lead, lst in items:
            para('；'.join(lst) if lst else '無', lead + '：')
        typo = ['第 %s 題：%s → %s' % (q['no'], t.get('from'), t.get('to')) for q in pq for t in q.get('typo') or []]
        lack = ['第 %s 題：補上%s（%s）' % (q['no'], f.get('text'), f.get('by')) for q in pq for f in q.get('fill') or []]
        lack += ['第 %s 題：不能用（%s）' % (q['no'], q['flag']) for q in pq if q.get('flag')]
        lack += ['%s：%s' % (k, v) for k, v in (p.get('missing') or {}).items()]
        other = ['第 %s 題：%s' % (q['no'], q['note']) for q in pq if q.get('note')]
        if p.get('note'):
            other.insert(0, p['note'])
        for lead, lst in (('原卷錯字', typo), ('原卷缺漏', lack), ('其他說明', other)):
            para('\n'.join('• ' + t for t in lst) if lst else '無', lead + '：\n' if lst else lead + '：')

    # 逐題
    def one(q):
        x = q.get('x') or {}
        doc.add_heading(disp_id(q['id'], names), 3)
        p = papers.get(q['paper'], {})
        g = (p.get('groups') or {}).get(q.get('group')) if q.get('group') else None
        if g:
            para(g.get('q', ''))
            add_imgs(g.get('img'), 'stem')
        lines = [q.get('q', '')]
        if q['type'] == 'mc':
            lines += ['(%s) %s' % (LETTERS[i], o) for i, o in enumerate(q.get('o') or [])]
        para(lines[0])
        add_imgs(q.get('img'), 'stem')
        if len(lines) > 1:
            para('\n'.join(lines[1:]))
            add_imgs(q.get('img'), 'options')
        para(ans_text(q), '【答案】 ')
        if mode == 'answer':
            para(SRC_LABEL.get(q.get('ansFrom'), '') + ('：' + x['why'] if x.get('why') else ''), '【答案依據】 ')
            if q.get('chapters'):
                para('、'.join('%s %s' % (c, lec.get(c, '')) for c in q['chapters']), '【章節】 ')
            return
        if q.get('ansFrom') == 'self' and x.get('why'):
            para(x['why'], '【答案依據】 自行判斷：')
        para('', '【各選項詳解】' if q['type'] == 'mc' else '【詳解】')
        if q['type'] == 'mc':
            for i, t in enumerate(x.get('opts') or []):
                ok = LETTERS[i] in (q.get('a') or [])
                para('(%s) %s。%s' % (LETTERS[i], '對' if ok else '錯', RE_PREFIX.sub('', t.strip())), style='List Bullet')
        else:
            for t in x.get('body') or []:
                para(t, style='List Bullet')
        add_imgs(q.get('img'), 'answer')
        para(x.get('src') or '—', '【出處】 ')
        need = x.get('need', '')
        if x.get('confuse'):
            need += ('\n易混淆：' + x['confuse'])
        para(need, '【本題需知道】 ')
        d = x.get('dup') or {}
        parts = []
        if d.get('same'):
            parts.append('相同題：' + '、'.join(disp_id(i, names) for i in d['same']))
        if d.get('concept'):
            parts.append('同觀念：' + '；'.join('%s%s' % (disp_id(c['id'], names), '（%s）' % c['diff'] if c.get('diff') else '')
                                             for c in d['concept']))
        para('；'.join(parts) if parts else '新題型，歷屆考古未出現', '【考古重複】 ')
        if x.get('n'):
            para(x['n'], '附註：')

    for c in papers:
        pre = (disp_code(c, names) + ' ') if multi_p else ''
        pin = [q for q in in_r if q['paper'] == c]
        for i in range(0, len(pin), 10):
            chunk = pin[i:i + 10]
            doc.add_heading('%s第 %s–%s 題' % (pre, disp_no(chunk[0]['no']), disp_no(chunk[-1]['no'])), 1)
            for q in chunk:
                one(q)
    for c in papers:
        pre = (disp_code(c, names) + ' ') if multi_p else ''
        pout = [q for q in out_r if q['paper'] == c]
        if pout:
            doc.add_heading('%s第 %s–%s 題（範圍外）' % (pre, disp_no(pout[0]['no']), disp_no(pout[-1]['no'])), 1)
            for q in pout:
                one(q)

    if mode == 'full':
        doc.add_heading('附錄：考古重複對照表', 1)
        rows = []
        for q in qs:
            x = q.get('x') or {}
            d = x.get('dup') or {}
            rows.append([disp_id(q['id'], names), q.get('mainChapter') or '—', x.get('point') or '—',
                         '、'.join(disp_id(i, names) for i in d.get('same') or []) or '—',
                         '、'.join(disp_id(c['id'], names) for c in d.get('concept') or []) or '—'])
        table(['題號', '單元', '考點', '相同題', '同觀念'], rows, [3.5, 1.5, 4, 4, 4])

    os.makedirs(a.out_dir, exist_ok=True)
    fn = re.sub(r'[\\/:*?"<>|]', '_', s['title'])
    out = os.path.join(a.out_dir, fn + '.docx')
    doc.save(out)
    print('✅ Word：%s（%d 題）' % (out, len(qs)))
    for m in warn:
        print('⚠️ ' + m)
    if a.no_pdf:
        return
    try:
        r = subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', '--outdir', a.out_dir, out],
                           capture_output=True, text=True, timeout=300)
        msg = r.stderr or r.stdout
    except (OSError, subprocess.TimeoutExpired) as e:
        msg = str(e)
    pdf = os.path.join(a.out_dir, fn + '.pdf')
    print(('✅ PDF：' + pdf) if os.path.exists(pdf) else ('⚠️ 轉 PDF 失敗（只給 Word）：' + msg[-300:]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('sheet')
    p.add_argument('inputs', nargs='+')
    p.add_argument('--papers')
    p.add_argument('--mode', choices=['full', 'answer'], default='full')
    p.add_argument('--lecture-sem')
    p.add_argument('--author')
    p.add_argument('--subject-name')
    p.add_argument('--map')
    p.add_argument('--out', required=True)
    p = sub.add_parser('check')
    p.add_argument('sheet')
    p = sub.add_parser('writeback')
    p.add_argument('sheet')
    p.add_argument('subject_dir')
    p.add_argument('--by')
    p.add_argument('--map')
    p.add_argument('--dry-run', action='store_true')
    p = sub.add_parser('doc')
    p.add_argument('sheet')
    p.add_argument('out_dir')
    p.add_argument('--images')
    p.add_argument('--no-pdf', action='store_true')
    a = ap.parse_args()
    {'sheet': cmd_sheet, 'check': cmd_check, 'writeback': cmd_writeback, 'doc': cmd_doc}[a.cmd](a)


if __name__ == '__main__':
    main()
