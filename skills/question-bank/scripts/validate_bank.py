#!/usr/bin/env python3
"""檢查題庫 JSON（規範 question-bank/1：考卷檔 papers/<代碼>.json、科目 index.json、images/）。

usage:
  python3 validate_bank.py <路徑> [<路徑> ...] [--fix-index]

<路徑> 可以是題庫 repo 根目錄、一個科目資料夾（含 index.json），或單一考卷檔 papers/<代碼>.json。
--fix-index：順便把 index.json 裡每份考卷的 count、explained、updated 更新成實際數字，
             （路徑是題庫根目錄時）把 README.md「## 收錄情形」段落改寫成各科統計，
             並把 papers/ 裡有、index 沒列到的考卷補進去。

題庫根目錄會跨科目比對「題幹與選項都相同」的題目（單一科目只比那一科）：
  同題不同答案 → ⚠️，要找出哪一份錯；確認兩份答案本來就不同的，在其中一題的 note 寫「同題不同答案：原因」就不再提醒。
  答案待定、但同一題在別份卷已有答案 → ⚠️ 每科一行，列出題號當參考（不自動填）。

❌ 錯誤：要修好才能推（GitHub Actions 會擋）。⚠️ 提醒：確認是故意的就可以留著。
結束碼：有 ❌ 時為 1。
"""
import collections, datetime, glob, json, os, re, sys, unicodedata

ERR, WARN = [], []
MC = []  # (科目資料夾, 題目, 共用題幹)：全部讀完再比對同題的答案
CODE_RE = re.compile(r'^[A-Za-z0-9]+$')
SCHOOL_CODE_RE = re.compile(r'^(\d{4}|UNK)([MF])([DCMJU]?)\d*$')
NAT_CODE_RE = re.compile(r'^N([DCMU]?)\d{3}[12]\d$')
# 系別字母（2026-12-20 定案）：校內 牙醫 D、中醫乙（含學士後中醫）C、醫學 M（和醫學系同卷的中醫甲也用 M）、中醫甲單獨一份 J、看不出系別 U（2026-12-23）；
# 國考 ND／NC／NM，看不出系別 NU
DEPT_ORDER = [('D', ('牙醫',)), ('C', ('後中', '中乙', '中醫乙')), ('M', ('醫學',)), ('J', ('中醫甲', '中甲'))]


def dept_letter(dept):
    """系別字母，幾系同時出現時照 牙醫 > 中醫乙 > 醫學 > 中醫甲 取一個；只寫中醫系看不出甲乙當中醫乙。"""
    t = dept or ''
    for v, keys in DEPT_ORDER:
        if any(k in t for k in keys):
            return v
    return 'C' if '中醫' in t else None
NO_RE = re.compile(r'^E?\d+[a-z]?$')
LETTERS = 'ABCDE'
ANS_FROM = {'official', 'notes', 'handwritten', 'self', 'national', 'none', 'missing', 'pending'}
# pending：轉題時沒有任何答案來源，答案先留空，等各科配合講義定答案（2026-12-22 決定）
IMG_AT = {'stem', 'options', 'answer'}
IMG_HOW = {'original', 'rendered', 'cropped'}
EXPL_KEYS = {'e', 'k', 't', 'n', 'as', 'by', 'at'}
WARN_IMG, MAX_IMG = 500 * 1024, 2 * 1024 * 1024
REPO_WARN = 800 * 1024 * 1024


def err(where, msg):
    ERR.append('%s：%s' % (where, msg))


def warn(where, msg):
    WARN.append('%s：%s' % (where, msg))


TAG_RE = re.compile(r'</?(?:b|i|u|em|strong|sub|sup|br|span)\b[^>]*>', re.I)
PUNCT_RE = re.compile(r'[\s，。、；？！「」『』（）()\[\]【】〔〕《》〈〉"\'“”‘’;?!…~～·_]+|(?<!\d)[.,:]|[.,:](?!\d)')


def same_text(s):
    """比對用：統一全半形與大小寫，去掉標點與空白；↑↓＋－％＜＞和數字裡的小數點有意義，要留著。"""
    return PUNCT_RE.sub('', TAG_RE.sub('', unicodedata.normalize('NFKC', str(s or '')).lower()))


def load(path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:  # noqa
        err(path, 'JSON 讀不進來（%s）' % e)
        return None


LCODE = re.compile(r'(?<![A-Za-z0-9\-])L\d{2}(?:-\d)?(?!\d)')


def check_question(qq, paper, subj_dir, topics, where, seen):
    qid = qq.get('id')
    w = '%s %s' % (where, qid or '(沒有 id)')
    code = paper.get('code', '')
    no = qq.get('no')
    if not isinstance(no, str) or not NO_RE.match(no):
        err(w, 'no（題號）要是字串，例 "12"、"E1"、"5a"')
    if qid != '%s-%s' % (code, no):
        err(w, 'id 要等於「考卷代碼-題號」＝%s-%s' % (code, no))
    if qid in seen:
        err(w, 'id 重複')
    seen.add(qid)
    t = qq.get('type')
    if t not in ('mc', 'written'):
        err(w, 'type 只能是 mc 或 written')
        return
    if not isinstance(qq.get('q'), str) or not qq['q'].strip():
        err(w, 'q（題幹）不能是空的')
    af = qq.get('ansFrom')
    if af not in ANS_FROM:
        err(w, 'ansFrom 要是 %s 其中之一' % '、'.join(sorted(ANS_FROM)))
    if t == 'mc':
        for k in ('ans', 'kw'):
            if k in qq:
                err(w, '選擇題不能有 %s' % k)
        o = qq.get('o')
        no_opts = isinstance(qq.get('flag'), str) and qq['flag'].startswith('缺選項')
        if no_opts:
            # 只有題幹、選項遺失（或只剩部分選項）：o 可以是 0–5 個，答案留空、ansFrom 是 missing
            if not isinstance(o, list) or len(o) > 5 or not all(isinstance(x, str) and x.strip() for x in o):
                err(w, '缺選項的題目 o 要是 0–5 個非空字串（選項全遺失給 []）')
                o = o if isinstance(o, list) else []
            if qq.get('a') or qq.get('ansFrom') != 'missing':
                err(w, '缺選項的題目 a 要是 []、ansFrom 要是 missing')
        elif not isinstance(o, list) or not 2 <= len(o) <= 5 or not all(isinstance(x, str) and x.strip() for x in o):
            err(w, 'o（選項）要是 2–5 個非空字串')
            o = o if isinstance(o, list) else []
        if len(set(o)) != len(o):
            warn(w, '有相同的選項文字')
        if any(re.match(r'^\s*\(?[A-E][).．、]\s', x or '') for x in o):
            warn(w, '選項開頭像是還留著 (A) 這類標號，選項不含標號')
        a = qq.get('a')
        if not isinstance(a, list):
            err(w, 'a（正解）要是陣列，沒有答案給 []')
            a = []
        for x in a:
            if x not in LETTERS[:len(o)]:
                err(w, '正解 %r 不在選項範圍內' % x)
        if len(set(a)) != len(a):
            err(w, '正解重複')
        if not isinstance(qq.get('multi'), bool):
            err(w, 'multi 要是 true 或 false')
        elif qq['multi'] and len(a) < 2 and af not in ('none', 'missing'):
            warn(w, 'multi 是 true 但正解少於兩個')
        if not a and af not in ('none', 'missing', 'pending'):
            err(w, '沒有正解時 ansFrom 要是 none（X）、missing（N）或 pending（待定答案）')
        if a and af in ('none', 'missing', 'pending'):
            err(w, 'ansFrom 是 %s 但有正解' % af)
    else:
        for k in ('o', 'a', 'multi'):
            if k in qq:
                err(w, '非選題不能有 %s' % k)
        ans = qq.get('ans')
        if ans is not None and (not isinstance(ans, list) or not all(isinstance(x, str) and x.strip() for x in ans)):
            err(w, 'ans 要是要點字串陣列，還沒有就給 null')
        if ans is not None and af == 'pending':
            err(w, '有參考答案（ans）時 ansFrom 不能是 pending')
        if 'kw' in qq and not isinstance(qq['kw'], list):
            err(w, 'kw 要是陣列')
    # 圖
    imgs = qq.get('img', [])
    if not isinstance(imgs, list):
        err(w, 'img 要是陣列')
        imgs = []
    for im in imgs:
        check_img(im, subj_dir, w)
    if t == 'mc' and any(isinstance(x, str) and x.startswith('見圖') for x in qq.get('o', [])):
        if not any(isinstance(im, dict) and im.get('at') == 'options' for im in imgs):
            warn(w, '選項寫「見圖」但沒有 at:"options" 的合成圖')
    # 其他欄位
    g = qq.get('group')
    if g is not None and g not in (paper_groups(paper)):
        err(w, 'group %r 不在這份卷的 groups 裡' % g)
    for k in ('typo', 'fill'):
        v = qq.get(k, [])
        if not isinstance(v, list):
            err(w, '%s 要是陣列' % k)
    for ty in qq.get('typo', []) or []:
        if not isinstance(ty, dict) or not ty.get('from') or not ty.get('to'):
            err(w, 'typo 每筆要有 from、to')
        else:
            txt = qq.get('q', '') + ''.join(qq.get('o', []) or [])
            if ty['to'] not in txt:
                warn(w, 'typo 的正字 %r 在題幹與選項裡找不到（2026-12-05 起題幹要寫正字）' % ty['to'])
            elif ty['from'] in txt and ty['from'] not in ty['to']:
                warn(w, '題幹或選項還留著原卷錯字 %r，要改成 %r' % (ty['from'], ty['to']))
    for fl in qq.get('fill', []) or []:
        if not isinstance(fl, dict) or not fl.get('text') or not fl.get('by'):
            err(w, 'fill 每筆要有 text、by')
        elif fl['text'] not in qq.get('q', '') + ''.join(qq.get('o', []) or []):
            warn(w, 'fill 寫的 %r 在題幹與選項裡找不到' % fl['text'])
    if qq.get('chapters') or qq.get('mainChapter'):
        err(w, '題庫不標章節：chapters 要是 []、mainChapter 要是 null，章節寫進章節題目對照表')
    if LCODE.search(json.dumps([qq.get('note'), qq.get('ans'), qq.get('expl')], ensure_ascii=False)):
        warn(w, '詳解或註記寫了講義代號（L03 這種），代號明年可能換，請改成講義名稱')
    same = qq.get('same', [])
    if not isinstance(same, list) or qid in same:
        err(w, 'same 要是陣列，而且不能列自己')
    if qq.get('flag') is not None and not (isinstance(qq['flag'], str) and qq['flag'].strip()):
        err(w, 'flag 可用時給 null，不能用時寫原因')
    ex = qq.get('expl')
    if ex is not None:
        if not isinstance(ex, dict):
            err(w, 'expl 要是物件或 null')
        else:
            extra = set(ex) - EXPL_KEYS
            if extra:
                err(w, 'expl 有不認得的欄位：%s' % '、'.join(sorted(extra)))
            e = ex.get('e', [])
            if not isinstance(e, list):
                err(w, 'expl.e 要是陣列')
            elif t == 'mc' and len(e) != len(qq.get('o', [])):
                err(w, 'expl.e 數量（%d）要等於選項數（%d）' % (len(e), len(qq.get('o', []))))
            k = ex.get('k')
            if k is not None and (not isinstance(k, dict) or set(k) - {'白', '專', '錯'}):
                err(w, 'expl.k 只認 白、專、錯 三個 key')
            for tk in ex.get('t', []) or []:
                if topics is not None and tk not in topics:
                    err(w, '觀念卡 %r 不在 index.json 的 topics 裡' % tk)
            if not ex.get('by') or not ex.get('at'):
                warn(w, 'expl 沒寫 by（哪個網站）或 at（日期）')
    return qq


_groups_cache = {}


def paper_groups(paper):
    return _groups_cache.get(id(paper), {})


def check_img(im, subj_dir, w):
    if not isinstance(im, dict):
        err(w, 'img 每筆要是物件 {file, at, desc, how}')
        return
    f = im.get('file')
    if not isinstance(f, str) or not f:
        err(w, 'img 缺 file')
        return
    if im.get('at') not in IMG_AT:
        err(w, 'img.at 要是 stem／options／answer')
    if im.get('how') not in IMG_HOW:
        err(w, 'img.how 要是 original／rendered／cropped')
    if not im.get('desc'):
        warn(w, 'img %s 沒有 desc（一句描述）' % f)
    if subj_dir is None:
        return
    path = os.path.join(subj_dir, 'images', f)
    if not os.path.exists(path):
        err(w, '圖檔不存在：images/%s' % f)
        return
    size = os.path.getsize(path)
    if size > MAX_IMG:
        err(w, '圖檔 %s 有 %.1f MB，超過 2 MB，請壓縮（寬 1200px 以內、JPEG 品質 85）' % (f, size / 1048576))
    elif size > WARN_IMG:
        warn(w, '圖檔 %s 有 %d KB，建議壓到 500 KB 以內' % (f, size // 1024))


def check_paper(path, subj_dir=None, index=None):
    d = load(path)
    if d is None:
        return None
    where = os.path.relpath(path)
    if d.get('schema') != 'question-bank/1':
        err(where, 'schema 要是 "question-bank/1"')
    p = d.get('paper')
    if not isinstance(p, dict):
        err(where, '缺 paper')
        return d
    code = p.get('code', '')
    if not CODE_RE.match(code or ''):
        err(where, 'paper.code 只能有英數、不能有 -')
    if os.path.splitext(os.path.basename(path))[0] != code:
        err(where, '檔名要等於考卷代碼 %s.json' % code)
    if p.get('kind') not in ('school', 'national'):
        err(where, 'paper.kind 要是 school 或 national')
    want = dept_letter(p.get('dept'))
    if p.get('kind') == 'national' and not code.startswith('N'):
        err(where, '國考考卷代碼要以 N 開頭')
    elif p.get('kind') == 'national':
        m = NAT_CODE_RE.match(code)
        if not m:
            warn(where, '國考考卷代碼建議是「N＋系別字母＋年三碼＋次一碼＋卷一碼」（例 ND11411），目前是 %s' % code)
        elif not m.group(1):
            warn(where, '國考考卷代碼 N 後面要加系別字母（牙醫 ND、醫學 NM、中醫 NC，看不出系別 NU），目前是 %s；'
                        '用 rename_codes.py 改名' % code)
    if p.get('kind') == 'school':
        m = SCHOOL_CODE_RE.match(code)
        if not m:
            warn(where, '校內考卷代碼建議是「學期代號四碼＋M／F＋系別字母」（例 1141MD、年度不明 UNKFD），目前是 %s' % code)
        else:
            if m.group(1) != 'UNK' and str(p.get('year', '')) != m.group(1):
                warn(where, 'paper.year（%s）和考卷代碼的學期（%s）不同' % (p.get('year'), m.group(1)))
            if not m.group(3):
                warn(where, '校內考卷代碼 M／F 後面要加系別字母（牙醫 D、中醫乙 C、醫學 M、中醫甲單獨一份 J、看不出系別 U），'
                            '目前是 %s；用 rename_codes.py 改名' % code)
            elif want and m.group(3) != want:
                warn(where, '考卷代碼的系別字母 %s 和 paper.dept（%s → %s）不同；幾系同卷時照 牙醫 > 中醫乙 > 醫學 '
                            '取字母，dept 寫命名的那系、其他系寫 deptAlso' % (m.group(3), p.get('dept'), want))
    da = p.get('deptAlso', [])
    if not isinstance(da, list) or not all(isinstance(x, str) and x.strip() for x in da):
        err(where, 'paper.deptAlso（同卷一起考的其他系）要是字串陣列')
    if p.get('exam') not in ('mid', 'final', 'national'):
        err(where, 'paper.exam 要是 mid／final／national')
    for k in ('title', 'year', 'subject'):
        if not p.get(k):
            err(where, 'paper.%s 不能是空的' % k)
    if index is not None and p.get('subject') != index.get('key'):
        err(where, 'paper.subject（%s）要等於 index.json 的 key（%s）' % (p.get('subject'), index.get('key')))
    raw = p.get('raw')
    if raw is not None and not isinstance(raw, int):
        err(where, 'paper.raw 要是整數或 null')
    miss = p.get('missing', {})
    if not isinstance(miss, dict):
        err(where, 'paper.missing 要是物件')
        miss = {}
    groups = d.get('groups', {})
    if not isinstance(groups, dict):
        err(where, 'groups 要是物件')
        groups = {}
    _groups_cache[id(p)] = groups
    for gk, g in groups.items():
        if not isinstance(g, dict) or not g.get('q'):
            err(where, 'groups[%s] 要有 q' % gk)
    qs = d.get('questions')
    if not isinstance(qs, list):
        err(where, 'questions 要是陣列')
        return d
    topics = index.get('topics') if index else None
    seen = set()
    groups = d.get('groups') if isinstance(d.get('groups'), dict) else {}
    for qq in qs:
        if not isinstance(qq, dict):
            err(where, 'questions 裡每題要是物件')
            continue
        check_question(qq, p, subj_dir, topics, where, seen)
        if qq.get('type') == 'mc':
            MC.append((subj_dir, qq, groups.get(qq.get('group')) or {}))
    for mid in miss:
        if mid in seen:
            err(where, '%s 已經在 questions 裡，要從 paper.missing 刪掉' % mid)
        elif not mid.startswith(code + '-'):
            err(where, 'paper.missing 的 %s 不是這份卷的題號' % mid)
    if isinstance(raw, int):
        mc_written = len([x for x in qs if isinstance(x, dict) and not re.search(r'\d+b$', x.get('no', ''))])
        if mc_written + len(miss) != raw:
            warn(where, '原卷 %d 題，JSON 有 %d 題（拆成 a／b 的算一題）＋ missing %d 題，對不起來' % (raw, mc_written, len(miss)))
    return d


def check_subject(subj_dir, fix=False):
    ip = os.path.join(subj_dir, 'index.json')
    where = os.path.relpath(ip)
    idx = load(ip)
    if idx is None:
        return {}
    if idx.get('schema') != 'question-bank-index/1':
        err(where, 'schema 要是 "question-bank-index/1"')
    if idx.get('kind') not in ('school', 'national'):
        err(where, 'kind 要是 school 或 national')
    if idx.get('key') != os.path.basename(os.path.normpath(subj_dir)):
        err(where, 'key（%s）要等於資料夾名（%s）' % (idx.get('key'), os.path.basename(os.path.normpath(subj_dir))))
    for k in ('chapters', 'topics', 'deptCodes', 'aliases'):
        if not isinstance(idx.get(k, {}), dict):
            err(where, '%s 要是物件' % k)
    if idx.get('chapters'):
        err(where, '題庫不標章節：index.json 的 chapters 要是 {}，章節表寫進章節題目對照表')
    codes_here = {os.path.splitext(os.path.basename(f))[0] for f in glob.glob(os.path.join(subj_dir, 'papers', '*.json'))}
    letters = collections.defaultdict(list)
    for c in sorted(codes_here):
        m, n = SCHOOL_CODE_RE.match(c), NAT_CODE_RE.match(c)
        v = m.group(3) if m else (n.group(1) if n else '')
        if v:
            letters[v].append(c)
    for v, cs in sorted(letters.items()):
        if isinstance(idx.get('deptCodes', {}), dict) and v not in (idx.get('deptCodes') or {}):
            warn(where, 'deptCodes 少了系別字母 %s（%s 等 %d 份卷在用），請補上對照' % (v, cs[0], len(cs)))
    for old, new in (idx.get('aliases') or {}).items():
        if new not in codes_here:
            err(where, 'aliases 的 %s → %s：papers/ 裡沒有 %s.json' % (old, new, new))
        if old in codes_here:
            err(where, 'aliases 的舊代碼 %s 還有 papers/%s.json，舊代碼不能再當考卷檔名' % (old, old))
    listed = idx.get('papers', [])
    if not isinstance(listed, list):
        err(where, 'papers 要是陣列')
        listed = []
    files = sorted(glob.glob(os.path.join(subj_dir, 'papers', '*.json')))
    by_file = {e.get('file'): e for e in listed if isinstance(e, dict)}
    all_ids = {}
    papers = {}
    for f in files:
        rel = os.path.relpath(f, subj_dir).replace(os.sep, '/')
        d = check_paper(f, subj_dir, idx)
        if d is None or not isinstance(d.get('paper'), dict):
            continue
        papers[rel] = d
        for qq in d.get('questions', []):
            if isinstance(qq, dict) and qq.get('id'):
                if qq['id'] in all_ids:
                    err(where, '題目 id %s 在 %s 與 %s 都出現' % (qq['id'], all_ids[qq['id']], rel))
                all_ids[qq['id']] = rel
        if rel not in by_file:
            if fix:
                listed.append({'file': rel})
                by_file[rel] = listed[-1]
            else:
                err(where, 'papers/ 裡有 %s，但 index.json 沒列（加 --fix-index 自動補）' % rel)
    for e in listed:
        if isinstance(e, dict) and e.get('file') not in papers and not os.path.exists(os.path.join(subj_dir, e.get('file', ''))):
            err(where, 'index.json 列了 %s，但檔案不存在' % e.get('file'))
    # same 要互相列出，且指到存在的題目（可以跨科目，跨科目的只提醒）
    same_of = {}
    for rel, d in papers.items():
        for qq in d.get('questions', []):
            if isinstance(qq, dict):
                same_of[qq.get('id')] = set(qq.get('same', []) or [])
    for qid, ss in same_of.items():
        for s in ss:
            if s not in same_of:
                warn(where, '%s 的 same 列了 %s，這個科目找不到（跨科目或還沒建檔就忽略）' % (qid, s))
            elif qid not in same_of[s]:
                err(where, '%s 列 %s 為同一題，但 %s 沒有列回 %s' % (qid, s, s, qid))
    # 圖片沒被任何題目用到
    used = set()
    for d in papers.values():
        for qq in d.get('questions', []):
            for im in (qq.get('img', []) if isinstance(qq, dict) else []) or []:
                if isinstance(im, dict):
                    used.add(im.get('file'))
        for g in (d.get('groups') or {}).values():
            for im in (g.get('img', []) if isinstance(g, dict) else []) or []:
                if isinstance(im, dict):
                    used.add(im.get('file'))
    for f in glob.glob(os.path.join(subj_dir, 'images', '**', '*'), recursive=True):
        if os.path.isfile(f):
            rel = os.path.relpath(f, os.path.join(subj_dir, 'images')).replace(os.sep, '/')
            if rel not in used:
                warn(where, '圖檔 images/%s 沒有任何題目用到' % rel)
    if fix:
        today = datetime.date.today().isoformat()
        for e in listed:
            d = papers.get(e.get('file'))
            if not d:
                continue
            p, qs = d['paper'], [x for x in d['questions'] if isinstance(x, dict)]
            new = {'code': p.get('code'), 'file': e['file'], 'year': p.get('year'), 'exam': p.get('exam'),
                   'dept': p.get('dept', ''), 'count': len(qs),
                   'explained': len([x for x in qs if x.get('expl')]), 'updated': p.get('updated') or today}
            if p.get('deptAlso'):
                new['deptAlso'] = p['deptAlso']
            e.clear()
            e.update(new)
        listed.sort(key=lambda e: e.get('code') or '')
        idx['papers'] = listed
        with open(ip, 'w', encoding='utf-8') as f:
            json.dump(idx, f, ensure_ascii=False, indent=1)
            f.write('\n')
        print('已更新 %s' % where)
    else:
        for e in listed:
            d = papers.get(e.get('file'))
            if d and e.get('count') != len(d.get('questions', [])):
                warn(where, '%s 的 count 不是實際題數（加 --fix-index 自動更新）' % e.get('file'))
    return all_ids


SUMMARY_HEAD = '## 收錄情形'
SUMMARY_NOTE = '（由 `validate_bank.py --fix-index` 自動產生，不要手改）'


def summary_table(root):
    """依各科 index.json 算出 README「收錄情形」的內容。"""
    rows = []
    for ip in sorted(glob.glob(os.path.join(root, '*', '*', 'index.json'))):
        idx = load(ip)
        if not isinstance(idx, dict):
            continue
        subj = os.path.dirname(ip)
        cat = os.path.basename(os.path.dirname(subj))
        listed = [e for e in idx.get('papers', []) if isinstance(e, dict)]
        cnt = sum(e.get('count') or 0 for e in listed)
        exp = sum(e.get('explained') or 0 for e in listed)
        upd = max([e.get('updated') or '' for e in listed] or [''])
        rows.append('| %s | %s | `%s` | %d | %d | %d | %s |' % (
            cat, idx.get('name', ''), idx.get('key', os.path.basename(subj)), len(listed), cnt, exp, upd or '—'))
    if not rows:
        return SUMMARY_NOTE + '\n\n還沒有任何科目。\n'
    head = ['| 類別 | 科目 | 代號 | 考卷數 | 題數 | 有詳解 | 最後更新 |', '|---|---|---|---:|---:|---:|---|']
    return SUMMARY_NOTE + '\n\n' + '\n'.join(head + rows) + '\n'


def readme_summary(root, fix):
    """題庫根目錄的 README.md：--fix-index 時改寫「## 收錄情形」到下一個 ## 之前；沒加時只比對。"""
    rp = os.path.join(root, 'README.md')
    if not os.path.exists(rp):
        return
    with open(rp, encoding='utf-8') as f:
        text = f.read()
    m = re.search(r'^## 收錄情形[ \t]*\n(.*?)(?=^## |\Z)', text, re.S | re.M)
    if not m:
        warn('README.md', '找不到「## 收錄情形」段落，收錄情形不會自動更新')
        return
    body = summary_table(root)
    if m.group(1).strip() == body.strip():
        return
    if fix:
        tail = text[m.end():]
        new = text[:m.start()] + SUMMARY_HEAD + '\n\n' + body + ('\n' + tail if tail else '')
        with open(rp, 'w', encoding='utf-8') as f:
            f.write(new)
        print('已更新 README.md 的收錄情形')
    else:
        warn('README.md', '「收錄情形」和各科 index.json 對不上（加 --fix-index 自動更新）')


def check_twins():
    """題幹與選項都相同的題目，答案要一致；有圖的題目光看文字分不出來，不比。"""
    same = collections.defaultdict(list)
    for sd, qq, g in MC:
        o = qq.get('o') if isinstance(qq.get('o'), list) else []
        if len(o) < 2 or qq.get('img') or g.get('img') or any(str(x).startswith('見圖') for x in o):
            continue
        q = same_text(qq.get('q'))
        if len(q) < 6 or str(qq.get('flag') or '').startswith('缺選項'):
            continue
        same[(q, same_text(g.get('q')), tuple(sorted(same_text(x) for x in o)))].append((sd, qq))
    hints = collections.defaultdict(list)

    def label(sd, qq):
        sub = '/'.join(os.path.normpath(sd).split(os.sep)[-2:]) if sd else ''
        return ('%s %s' % (sub, qq.get('id'))).strip()

    def picked(qq):
        return [qq['o'][LETTERS.index(a)] for a in qq.get('a') or [] if a in LETTERS[:len(qq['o'])]]

    for rows in same.values():
        if len({qq.get('id') for _, qq in rows}) < 2:
            continue
        done = [(sd, qq, {same_text(x) for x in picked(qq)}) for sd, qq in rows if qq.get('a')]
        clash = any((x & y) == set() or ((qa.get('multi') or qb.get('multi')) and x != y)
                    for i, (_, qa, x) in enumerate(done) for _, qb, y in done[i + 1:])
        if clash and not any('同題不同答案' in str(qq.get('note') or '') for _, qq in rows):
            warn('同題不同答案', '「%s…」%s' % (rows[0][1]['q'].replace('\n', ' ')[:24], '；'.join(
                '%s 答 %s「%s」（%s）' % (label(sd, qq), ''.join(qq['a']), '、'.join(picked(qq))[:20], qq.get('ansFrom'))
                for sd, qq, _ in done)))
        for sd, qq in rows:
            if done and not qq.get('a') and qq.get('ansFrom') == 'pending':
                hints[sd].append('%s←%s（%s）' % (qq['id'], label(done[0][0], done[0][1]), ''.join(done[0][1]['a'])))
    for sd, hs in sorted(hints.items(), key=lambda kv: str(kv[0])):
        warn(os.path.relpath(sd) if sd else '考卷', '%d 題答案待定，但同一題在別份卷已有答案（選項順序可能不同，只當參考）：%s%s' % (
            len(hs), '、'.join(hs[:8]), '…' if len(hs) > 8 else ''))


def walk(path, fix):
    path = os.path.abspath(path)
    if os.path.isfile(path):
        subj = os.path.dirname(os.path.dirname(path))
        idxp = os.path.join(subj, 'index.json')
        idx = load(idxp) if os.path.exists(idxp) else None
        check_paper(path, subj if idx is not None else None, idx)
        return 1
    if os.path.exists(os.path.join(path, 'index.json')):
        check_subject(path, fix)
        return 1
    n = 0
    for ip in sorted(glob.glob(os.path.join(path, '*', '*', 'index.json'))):
        check_subject(os.path.dirname(ip), fix)
        n += 1
    readme_summary(path, fix)
    total = 0
    for dp, dirs, files in os.walk(path):
        dirs[:] = [x for x in dirs if x != '.git']
        total += sum(os.path.getsize(os.path.join(dp, f)) for f in files)
    if total > REPO_WARN:
        warn(path, '題庫總共 %.0f MB，接近 GitHub 建議的 1 GB：考慮把「國考」搬成獨立 repo' % (total / 1048576))
    return n


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    fix = '--fix-index' in sys.argv
    if not args:
        print(__doc__)
        sys.exit(2)
    n = sum(walk(a, fix) for a in args)
    check_twins()
    for w in WARN:
        print('⚠️ ' + w)
    for e in ERR:
        print('❌ ' + e)
    print('檢查了 %d 個科目／考卷：%d 個錯誤、%d 個提醒' % (n, len(ERR), len(WARN)))
    sys.exit(1 if ERR else 0)


if __name__ == '__main__':
    main()
