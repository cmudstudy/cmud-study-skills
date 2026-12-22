#!/usr/bin/env python3
"""檢查 question-to-word 的 Word，並做「Word → 題庫 JSON」來回驗證。

用法：
  python3 check_docx.py <考卷.docx> [--source <當初排 Word 用的考卷.json>] [--docx-to-bank <路徑>]

一、格式檢查（只要 python-docx）：
  標題（第一段、粗體、12 號）＝檔名＝文件屬性標題；題號與題幹粗體、選項 (A)～(E) 非粗體且縮排；
  題目與選項設了「與下段同頁／段落中不分頁」；圖寬 ≤ 15 cm、替代文字有 how=；
  參考答案頁從新的一頁開始，答案行每行 10 題，四段（原卷缺漏／原卷錯字／和原答案不同…／其他說明）都在。
二、來回驗證（找得到 question-bank 的 docx_to_bank.py 時）：
  用 docx_to_bank.py 把 Word 讀回題庫 JSON，印出待確認；有 --source 時逐題比對
  題號、題型、題幹、選項、答案、多選、答案依據、題組、錯字、補字、圖（位置與取法），
  不一樣就是 ❌；note、flag、圖的描述只提醒（⚠️），因為 Word 只放得下其中一部分。
  docx_to_bank.py 預設找同層的 question-bank 技能（../../question-bank/scripts/），
  找不到就只做格式檢查。
有 ❌ 時以錯誤結束。
"""
import argparse, json, os, re, subprocess, sys, tempfile

try:
    import docx
    from docx.oxml.ns import qn
except ImportError:
    sys.exit('需要 python-docx：pip install python-docx --break-system-packages')

RE_Q = re.compile(r'^(E?\d+[ab]?)\s*[\.．]', re.S)
RE_GROUP = re.compile(r'^\d+\s*[-~～－]\s*\d+\s*[\.．]', re.S)
RE_OPT = re.compile(r'^\([A-E]\)', re.S)
RE_ANSLINE = re.compile(r'^(\d+)\s*~\s*(\d+)\s+(.+)$')
EMU_PER_CM = 360000
ERR, WARN = [], []


def bad(m):
    ERR.append(m)


def warn(m):
    WARN.append(m)


def is_bold(p):
    runs = [r for r in p.runs if r.text.strip()]
    return bool(runs) and all(r.bold for r in runs)


def fmt_check(path):
    d = docx.Document(path)
    ps = d.paragraphs
    title = ps[0].text.strip() if ps else ''
    if not title:
        bad('第一段沒有標題')
        return d
    if not is_bold(ps[0]):
        bad('標題不是粗體')
    sz = [r.font.size.pt for r in ps[0].runs if r.font.size]
    if sz and any(s != 12 for s in sz):
        bad('標題不是 12 號字')
    stem = os.path.splitext(os.path.basename(path))[0]
    if stem != re.sub(r'[\\/:*?"<>|]', '_', title):
        bad('檔名「%s」和標題「%s」不同' % (stem, title))
    if (d.core_properties.title or '') != title:
        bad('文件屬性標題「%s」和第一行標題不同' % (d.core_properties.title or ''))
    in_ans, seen_secs, n_q, ans_lines = False, set(), 0, []
    for i, p in enumerate(ps[1:], 1):
        t = p.text.strip()
        if t.replace(' ', '').startswith('參考答案'):
            in_ans = True
            page_br = any(br.get(qn('w:type')) == 'page'
                          for q in (ps[i - 1], p) for br in q._p.iter(qn('w:br')))
            if not (p.paragraph_format.page_break_before or page_br):
                bad('「參考答案:」沒有從新的一頁開始')
            if t != '參考答案:':
                bad('參考答案標題要寫成「參考答案:」（半形冒號）')
            continue
        if in_ans:
            m = RE_ANSLINE.match(t)
            if m:
                lo, hi = int(m.group(1)), int(m.group(2))
                n = len(re.findall(r'\([A-E]+\)|[A-E]|X|N|[?？]|[–—-]', m.group(3).replace(' ', '')))
                if n != hi - lo + 1:
                    bad('答案行「%s」有 %d 個答案，應該是 %d 個' % (t, n, hi - lo + 1))
                ans_lines.append((lo, hi))
            for nm in ('原卷缺漏:', '原卷錯字:', '和原答案不同、或自行判斷的題目:', '其他說明:'):
                if t == nm:
                    seen_secs.add(nm)
            if t.startswith('答案依據'):
                seen_secs.add('答案依據')
            continue
        if not t:
            continue
        if RE_GROUP.match(t) or RE_Q.match(t):
            n_q += 1 if RE_Q.match(t) else 0
            if not is_bold(p):
                bad('「%s」題號與題幹要粗體' % t[:15])
            pf = p.paragraph_format
            if not pf.keep_together:
                bad('「%s」沒設「段落中不分頁」' % t[:15])
        elif RE_OPT.match(t):
            if is_bold(p):
                warn('選項「%s」是粗體（選項用一般字體）' % t[:15])
            if not p.paragraph_format.left_indent:
                bad('選項「%s」沒有縮排' % t[:15])
    for k, (lo, hi) in enumerate(ans_lines):
        if lo % 10 != 1 or (hi - lo + 1 != 10 and k != len(ans_lines) - 1):
            bad('答案行 %d~%d 沒有照每行 10 題排' % (lo, hi))
    if not in_ans:
        bad('找不到「參考答案:」頁')
    for nm in ('答案依據', '原卷缺漏:', '原卷錯字:', '和原答案不同、或自行判斷的題目:'):
        if in_ans and nm not in seen_secs:
            bad('參考答案頁缺「%s」' % nm)
    if in_ans and '其他說明:' not in seen_secs:
        warn('參考答案頁沒有「其他說明:」（2026-12-11 前的舊格式；用 build_docx.py 重排就會有）')
    n_img = 0
    for dr in d.element.body.iter(qn('w:drawing')):
        n_img += 1
        ext = next(dr.iter(qn('wp:extent')), None)
        if ext is not None and int(ext.get('cx')) > 15.05 * EMU_PER_CM:
            bad('有一張圖寬 %.1f cm，超過 15 cm' % (int(ext.get('cx')) / EMU_PER_CM))
        dp = next(dr.iter(qn('wp:docPr')), None)
        if dp is None or 'how=' not in (dp.get('descr') or ''):
            bad('有一張圖的替代文字沒有 how=（original／rendered／cropped）')
    print('格式：%d 題、%d 張圖、答案行 %d 行' % (n_q, n_img, len(ans_lines)))
    return d


def norm_group_q(s):
    return re.sub(r'^\d+\s*[-~～－]\s*\d+\s*[\.．]\s*', '', s or '').strip()


def compare(src, got):
    sq = {q['id']: q for q in src['questions']}
    gq = {q['id']: q for q in got['questions']}
    if list(sq) != list(gq):
        miss = [i for i in sq if i not in gq]
        extra = [i for i in gq if i not in sq]
        bad('題目不一致：少了 %s；多了 %s' % (miss[:10], extra[:10]))
    sm, gm = set((src['paper'].get('missing') or {})), set((got['paper'].get('missing') or {}))
    if sm != gm:
        bad('paper.missing 不一致：原本 %s，讀回 %s' % (sorted(sm), sorted(gm)))
    if (src['paper'].get('title') or '') != got['paper'].get('title'):
        bad('標題讀回來不同')
    for gk, g in (src.get('groups') or {}).items():
        h = (got.get('groups') or {}).get(gk)
        if not h:
            bad('題組 %s 讀回來不見了' % gk)
            continue
        if norm_group_q(g.get('q')) != norm_group_q(h.get('q')):
            bad('題組 %s 的共用題幹不同' % gk)
        if list(g.get('o') or []) != list(h.get('o') or []):
            bad('題組 %s 的共用選項不同' % gk)
        if len(g.get('img') or []) != len(h.get('img') or []):
            bad('題組 %s 的圖數量不同（%d → %d）' % (gk, len(g.get('img') or []), len(h.get('img') or [])))
    for qid, s in sq.items():
        g = gq.get(qid)
        if not g:
            continue
        def ne(field, a, b):
            if a != b:
                bad('%s 的 %s 不同：%s → %s' % (qid, field, json.dumps(a, ensure_ascii=False)[:80],
                                                json.dumps(b, ensure_ascii=False)[:80]))
        ne('type', s['type'], g['type'])
        ne('題幹 q', (s.get('q') or '').strip(), (g.get('q') or '').strip())
        ne('group', s.get('group'), g.get('group'))
        if s['type'] == 'mc' and g['type'] == 'mc':
            ne('選項 o', [x.strip() for x in s.get('o') or []], [x.strip() for x in g.get('o') or []])
            ne('答案 a', s.get('a'), g.get('a'))
            ne('multi', bool(s.get('multi')), bool(g.get('multi')))
            ne('ansFrom', s.get('ansFrom'), g.get('ansFrom'))
        ne('typo', [(t['from'], t['to']) for t in s.get('typo') or []],
           [(t['from'], t['to']) for t in g.get('typo') or []])
        ne('fill', [f['text'] for f in s.get('fill') or []], [f['text'] for f in g.get('fill') or []])
        ne('圖（位置, 取法）', [(i.get('at') or 'stem', i.get('how')) for i in s.get('img') or []],
           [(i.get('at'), i.get('how')) for i in g.get('img') or []])
        if [i.get('desc') or '' for i in s.get('img') or []] != [i.get('desc') or '' for i in g.get('img') or []]:
            warn('%s 圖的 desc 讀回來不同' % qid)
        if (s.get('flag') or None) != (g.get('flag') or None):
            warn('%s 的 flag：%s → %s' % (qid, s.get('flag'), g.get('flag')))
        if (s.get('note') or '') != (g.get('note') or '') and s.get('note'):
            warn('%s 的 note：「%s」→「%s」' % (qid, (s.get('note') or '')[:30], (g.get('note') or '')[:30]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('docx')
    ap.add_argument('--source')
    ap.add_argument('--docx-to-bank')
    ap.add_argument('--quiet', action='store_true', help='⚠️ 只印數量')
    a = ap.parse_args()

    fmt_check(a.docx)
    d2b = a.docx_to_bank or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                         '..', '..', 'question-bank', 'scripts', 'docx_to_bank.py')
    if not os.path.exists(d2b):
        print('（找不到 question-bank 的 docx_to_bank.py，只做格式檢查）')
    else:
        src = json.load(open(a.source, encoding='utf-8')) if a.source else None
        with tempfile.TemporaryDirectory() as tmp:
            cmd = [sys.executable, d2b, a.docx, tmp, '--subject', 'check', '--name', 'check']
            if src:
                cmd += ['--code', src['paper']['code'], '--kind', src['paper'].get('kind') or 'school']
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode:
                bad('docx_to_bank.py 讀不了這份 Word：' + (r.stderr or r.stdout)[-500:])
            else:
                out = r.stdout.strip()
                pend = out.split('待確認：', 1)[1].strip() if '待確認：' in out else ''
                print('來回驗證：' + out.splitlines()[0].replace(tmp, '<暫存>'))
                if pend:
                    print('docx_to_bank 的待確認：\n' + pend)
                if src:
                    code = src['paper']['code']
                    got = json.load(open(os.path.join(tmp, 'papers', code + '.json'), encoding='utf-8'))
                    compare(src, got)
    for m in ERR:
        print('❌ ' + m)
    if a.quiet and WARN:
        print('⚠️ %d 條提醒（note、flag、圖描述，Word 只放得下一部分）' % len(WARN))
    else:
        for m in WARN:
            print('⚠️ ' + m)
    print('結果：%s（%d 錯誤、%d 提醒）' % ('❌ 沒過' if ERR else '✅ 通過', len(ERR), len(WARN)))
    sys.exit(1 if ERR else 0)


if __name__ == '__main__':
    main()
