#!/usr/bin/env python3
"""把考卷 JSON 排成 question-to-word 固定格式的 Word（.docx）。

用法：
  python3 build_docx.py <考卷.json> <輸出資料夾> [--images <圖片根目錄>] [--pdf]

- 考卷 JSON 的寫法見 references/paper-json.md（和題庫 JSON 同一種格式，題庫裡的
  papers/<代碼>.json 也能直接拿來排）。
- 圖片：img[].file 是相對於「圖片根目錄」的路徑；沒給 --images 時用
  <考卷.json 所在資料夾>/../images（題庫的位置）與 <考卷.json 所在資料夾>/images。
  圖片原檔直接嵌入、不重新壓縮，只用顯示寬度控制大小（最寬 15 cm）；
  替代文字寫 how=…; at=…; desc=…，question-bank 的 docx_to_bank.py 靠它記錄圖的來源。
- 檔名與文件屬性標題＝paper.title。
- --pdf：另外用 LibreOffice 轉一份 PDF（檢查排版用，不交付）。
- 排完印出「待確認」：Word 放不下、或要人工看的地方。
- 排好後請跑 check_docx.py 檢查格式並做「Word → 題庫 JSON」來回驗證。
"""
import argparse, collections, io, json, os, re, subprocess, sys

try:
    import docx
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt
except ImportError:
    sys.exit('需要 python-docx：pip install python-docx --break-system-packages')
try:
    from PIL import Image
except ImportError:
    Image = None

LETTERS = 'ABCDE'
SRC_LABEL = {'official': '卷末參考答案表', 'notes': '詳解共筆', 'handwritten': '卷面手寫答案',
             'self': '自行判斷', 'national': '考選部公告', 'pending': '待定（尚無參考答案）'}
LACK_WORDS = ('缺', '漏', '裁切', '遺失', '遮', '不清', '模糊', '補')
RE_GROUP_PREFIX = re.compile(r'^\d+\s*[-~～－]\s*\d+\s*[\.．]')
RE_TROW = re.compile(r'^\|.*\|$')
MAX_W_CM = 15.0
LATIN_FONT, CJK_FONT = 'Times New Roman', '新細明體'

pending = []


def todo(msg):
    pending.append(msg)


def num_of(no):
    """題號的數字部分；E 開頭（獨立編號的非選題）回傳 None。"""
    if str(no).startswith('E'):
        return None
    m = re.match(r'^(\d+)', str(no))
    return int(m.group(1)) if m else None


def set_fonts(run, size=12, bold=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = LATIN_FONT
    rpr = run._r.get_or_add_rPr()
    rf = rpr.find(qn('w:rFonts'))
    if rf is None:
        rf = OxmlElement('w:rFonts')
        rpr.append(rf)
    rf.set(qn('w:eastAsia'), CJK_FONT)


def add_text(p, text, bold=False, size=12):
    """多行文字放在同一段，用換行（不是新段落），docx_to_bank 才會讀成同一題。"""
    for i, line in enumerate(str(text).split('\n')):
        r = p.add_run(line)
        set_fonts(r, size, bold)
        if i < len(str(text).split('\n')) - 1:
            r.add_break()



def split_blocks(text):
    """把題幹拆成文字段與表格段。表格：連續的 |a|b|c| 行；儲存格內換行寫 <br>，
    `^` 表示和上一列同欄合併（直向合併）。"""
    blocks, buf, rows = [], [], []
    for line in str(text).split('\n'):
        if RE_TROW.match(line.strip()):
            if buf:
                blocks.append(('text', '\n'.join(buf)))
                buf = []
            rows.append([c.strip() for c in line.strip().strip('|').split('|')])
        else:
            if rows:
                blocks.append(('table', rows))
                rows = []
            buf.append(line)
    if rows:
        blocks.append(('table', rows))
    if buf and '\n'.join(buf).strip():
        blocks.append(('text', '\n'.join(buf)))
    return blocks or [('text', str(text))]


def _cell_raw(rows, i, j):
    r = rows[i]
    return r[j] if j < len(r) else ''


def add_table(doc, rows, keep_next=True):
    ncol = max(len(r) for r in rows)
    t = doc.add_table(rows=len(rows), cols=ncol)
    try:
        t.style = 'Table Grid'
    except KeyError:
        pass
    for i in range(len(rows)):
        trpr = t.rows[i]._tr.get_or_add_trPr()
        trpr.append(OxmlElement('w:cantSplit'))
        for j in range(ncol):
            cell = t.cell(i, j)
            pf = cell.paragraphs[0].paragraph_format
            pf.keep_with_next = keep_next
            pf.keep_together = True
            pf.space_after = Pt(0)
            val = _cell_raw(rows, i, j)
            if val != '^':
                add_text(cell.paragraphs[0], val.replace('<br>', '\n'), bold=(i == 0))
    for j in range(ncol):
        i = 0
        while i < len(rows):
            if _cell_raw(rows, i, j) == '^':
                i += 1
                continue
            k = i + 1
            while k < len(rows) and _cell_raw(rows, k, j) == '^':
                k += 1
            if k > i + 1:
                m = t.cell(i, j).merge(t.cell(k - 1, j))
                for extra in list(m.paragraphs)[1:]:
                    extra._p.getparent().remove(extra._p)
            i = k
    return t


def add_stem(doc, first_para, prefix, text, keep_last):
    """題幹（含表格）寫進 first_para 起的區塊；回傳最後一個段落是否已建立。"""
    blocks = split_blocks(text)
    if len(blocks) > 1:
        first_para.paragraph_format.keep_with_next = True
    for n, (kind, val) in enumerate(blocks):
        keep = keep_last or n < len(blocks) - 1
        if n == 0:
            add_text(first_para, prefix + (val if kind == 'text' else ''), bold=True)
            if kind == 'table':
                add_table(doc, val, keep)
            continue
        if kind == 'table':
            add_table(doc, val, keep)
        else:
            add_text(para(doc, keep), val, bold=True)


def para(doc, keep_next=True, indent_cm=0.0):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.keep_with_next = keep_next
    pf.keep_together = True
    pf.space_after = Pt(2)
    if indent_cm:
        pf.left_indent = Cm(indent_cm)
    return p


def image_width_cm(path):
    if Image is None:
        return MAX_W_CM
    try:
        with Image.open(path) as im:
            w = im.width
            dpi = (im.info.get('dpi') or (150, 150))[0] or 150
    except Exception:
        return MAX_W_CM
    dpi = dpi if 72 <= dpi <= 600 else 150
    return min(MAX_W_CM, w / dpi * 2.54)


def add_image(doc, img, roots, owner_no, keep_next):
    path = None
    for r in roots:
        c = os.path.join(r, img['file'])
        if os.path.exists(c):
            path = c
            break
    if not path:
        todo('第 %s 題的圖 %s 找不到，Word 裡沒有放（用 --images 指定圖片根目錄）' % (owner_no, img['file']))
        return
    p = para(doc, keep_next, 1.0)
    run = p.add_run()
    run.add_picture(path, width=Cm(image_width_cm(path)))
    alt = 'how=%s; at=%s' % (img.get('how') or 'cropped', img.get('at') or 'stem')
    if img.get('desc'):
        alt += '; desc=' + img['desc'].replace(';', '，')
    for dp in run._r.iter(qn('wp:docPr')):
        dp.set('descr', alt)
    if not img.get('how'):
        todo('第 %s 題的圖沒有 how（取法），先寫 cropped' % owner_no)


def _runs(nums):
    out = []
    for n in nums:
        if out and n == out[-1][-1] + 1:
            out[-1].append(n)
        else:
            out.append([n])
    return out


def answer_token(q):
    if q['type'] != 'mc':
        return '–'
    a = q.get('a') or []
    if not a:
        if q.get('ansFrom') == 'pending':
            return '?'
        return 'N' if q.get('ansFrom') == 'missing' else 'X'
    return a[0] if len(a) == 1 else '(%s)' % ''.join(a)


def strip_edit_note(s):
    """拿掉「改字：…。」「補字：…。」：Word 已由 typo、fill 列在「原卷錯字」「原卷缺漏」，不重複列。"""
    s = re.sub(r'(?:改字|補字)：(?:「[^」]*」|[^。「])*(?:。|$)', '', s)
    return re.sub(r'^；+|；+$', '', re.sub(r'；{2,}', '；', s)).strip()


def is_lack_note(s):
    return any(w in s for w in LACK_WORDS)


def default_reason(q):
    a = q.get('a') or []
    if q.get('ansFrom') == 'none' or not a:
        return '此題無解（X）'
    if len(a) > 1:
        return ('原卷標複選，全選對才給分' if q.get('multi')
                else '多個答案（%s），選到任一個就算對' % '、'.join(a))
    return '自行判斷'


def auto_sections(qs):
    """沒給 sections、但有多選或非選題時，自動補分段標題（docx_to_bank 靠它判斷多選與非選）。"""
    def kind(q):
        if q['type'] == 'written':
            return '非選題'
        return '多選題（全對才給分）' if q.get('multi') else '單選題'
    kinds = [kind(q) for q in qs]
    if not qs or set(kinds) == {'單選題'}:
        return []
    out, last, n = [], None, 0
    for q, k in zip(qs, kinds):
        if k != last:
            out.append({'before': q['no'], 'title': '%s、%s' % ('一二三四五六七八九十'[n], k)})
            n, last = n + 1, k
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('paper_json')
    ap.add_argument('out_dir')
    ap.add_argument('--images')
    ap.add_argument('--pdf', action='store_true')
    a = ap.parse_args()

    data = json.load(open(a.paper_json, encoding='utf-8'))
    paper, groups, qs = data['paper'], data.get('groups') or {}, data['questions']
    title = paper.get('title') or ''
    if not title:
        sys.exit('paper.title 是空的：標題格式見 SKILL.md 第 4 條')
    base = os.path.dirname(os.path.abspath(a.paper_json))
    roots = [a.images] if a.images else [os.path.join(base, '..', 'images'), os.path.join(base, 'images')]

    # 整題遺失（paper.missing）也印出題號，答案寫 N
    code = paper.get('code', '')
    miss = {}
    for k, why in (paper.get('missing') or {}).items():
        no = k[len(code) + 1:] if k.startswith(code + '-') else k
        miss[no] = why
    items = [('q', q) for q in qs] + [('m', no) for no in miss]

    def sort_key(it):
        no = it[1]['no'] if it[0] == 'q' else it[1]
        n = num_of(no)
        return (1, int(re.sub(r'\D', '', no) or 0), no) if n is None else (0, n, no)
    order = {id(it): i for i, it in enumerate(items)}
    if miss:
        items.sort(key=lambda it: (sort_key(it), order[id(it)]))

    sections = data.get('sections')
    explicit = sections is not None
    if not explicit:
        sections = auto_sections(qs)
    sec_at = {str(s['before']): s['title'] for s in sections}
    if explicit:
        for s in sections:
            h = s['title']
            if not re.match(r'^[一二三四五六七八九十]+\s*[、.．]', h):
                todo('分段標題「%s」不是「一、…」開頭，docx_to_bank 讀不到它' % h)

    doc = docx.Document()
    st = doc.styles['Normal']
    st.font.size = Pt(12)
    st.font.name = LATIN_FONT
    st.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'), CJK_FONT)
    doc.core_properties.title = title

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    add_text(p, title, bold=True)

    printed_groups = set()
    cur_sec_multi = cur_sec_written = False
    for idx, (kind, it) in enumerate(items):
        no = it['no'] if kind == 'q' else it
        if no in sec_at:
            h = sec_at[no]
            cur_sec_multi = '複選' in h or '多選' in h
            cur_sec_written = any(w in h for w in ('問答', '簡答', '申論', '填充', '名詞解釋', '非選'))
            sp = para(doc, True)
            sp.paragraph_format.space_before = Pt(8)
            add_text(sp, h, bold=True)
        nxt = items[idx + 1] if idx + 1 < len(items) else None
        if kind == 'm':
            mp = para(doc, False)
            add_text(mp, '%s. （原卷題目遺失，見最後一頁「原卷缺漏」）' % no, bold=True)
            continue
        q = it
        gk = q.get('group')
        g = groups.get(gk) if gk else None
        in_group_next = bool(gk and nxt and nxt[0] == 'q' and nxt[1].get('group') == gk)
        if gk and gk not in printed_groups:
            printed_groups.add(gk)
            if not g:
                todo('第 %s 題的 group「%s」在 groups 裡找不到' % (no, gk))
            else:
                gq = g.get('q') or ''
                gp = para(doc, True)
                add_stem(doc, gp, '' if RE_GROUP_PREFIX.match(gq) else '%s. ' % gk, gq, True)
                for i, o in enumerate(g.get('o') or []):
                    add_text(para(doc, True, 1.0), '(%s) %s' % (LETTERS[i], o))
                for im in g.get('img') or []:
                    add_image(doc, im, roots, gk, True)
        if q['type'] == 'written' and not cur_sec_written and not str(no).startswith('E') and q.get('o'):
            todo('第 %s 題是非選題卻有選項' % no)
        if q.get('multi') and not cur_sec_multi:
            todo('第 %s 題 multi=true，但所在分段標題沒寫「複選／多選」，讀回題庫會變成 false' % no)
        opts = q.get('o') or []
        shared = bool(g and g.get('o') and list(g['o']) == list(opts))
        stem_imgs = [im for im in q.get('img') or [] if im.get('at') in (None, 'stem')]
        opt_imgs = [im for im in q.get('img') or [] if im.get('at') == 'options']
        for im in q.get('img') or []:
            if im.get('at') == 'answer':
                todo('第 %s 題有參考答案圖（at=answer），Word 不放' % no)
        tail = [('img', im) for im in stem_imgs]
        if q['type'] == 'mc' and not shared:
            tail += [('opt', (i, o)) for i, o in enumerate(opts)]
            if str(q.get('flag') or '').startswith('缺選項'):
                # 缺選項（只有題幹）：題幹下註明，讀回題庫時這行不算題幹
                tail.append(('txt', '【原卷選項遺失，見最後一頁「原卷缺漏」】'))
            elif not opts:
                todo('第 %s 題是選擇題但沒有選項' % no)
            elif len(opts) > 5:
                todo('第 %s 題有 %d 個選項，Word 只標到 (E)' % (no, len(opts)))
        tail += [('img', im) for im in opt_imgs]
        qp = para(doc, bool(tail) or in_group_next)
        add_stem(doc, qp, '%s. ' % no, q.get('q', ''), bool(tail) or in_group_next)
        for j, (t, v) in enumerate(tail):
            keep = j < len(tail) - 1 or in_group_next
            if t == 'img':
                add_image(doc, v, roots, no, keep)
            elif t == 'txt':
                add_text(para(doc, keep, 1.0), v)
            else:
                add_text(para(doc, keep, 1.0), '(%s) %s' % (LETTERS[v[0]] if v[0] < 5 else '?', v[1]))

    # ── 參考答案頁 ──
    hp = doc.add_paragraph()
    hp.paragraph_format.page_break_before = True
    add_text(hp, '參考答案:')

    toks, nums = {}, []
    by_num = collections.defaultdict(list)
    for q in qs:
        n = num_of(q['no'])
        if n is not None:
            by_num[n].append(q)
    for no in miss:
        n = num_of(no)
        if n is not None and not by_num.get(n):
            toks[n] = 'N'
    for n, lst in by_num.items():
        mcs = [q for q in lst if q['type'] == 'mc']
        if len(mcs) > 1:
            todo('第 %d 題拆成 %s 都是選擇題，答案行只放得下一個，讀回題庫時要手動補' % (
                n, '、'.join(q['no'] for q in mcs)))
        toks[n] = answer_token(mcs[0]) if mcs else '–'
    if toks:
        hi = max(toks)
        width = max(2, len(str(hi)))
        gaps = [n for n in range(1, hi + 1) if n not in toks]
        if gaps:
            todo('答案行第 %s 題沒有題目，先寫「–」（原卷題號不連續、或少轉了題目？）' % '、'.join(
                ('%d–%d' % (r[0], r[-1]) if len(r) > 1 else str(r[0])) for r in _runs(gaps)))
        for lo in range(1, hi + 1, 10):
            end = min(lo + 9, hi)
            seq = [toks.get(n, '–') for n in range(lo, end + 1)]
            s = ''.join(seq[:5]) + (' ' + ''.join(seq[5:]) if len(seq) > 5 else '')
            add_text(doc.add_paragraph(), '%s~%s %s' % (str(lo).zfill(width), str(end).zfill(width), s))

    mc_all = [q.get('ansFrom') for q in qs if q['type'] == 'mc']
    mc_src = [s for s in mc_all if s not in ('none', 'missing', 'self', 'pending')]
    if mc_src:
        default = collections.Counter(mc_src).most_common(1)[0][0]
    elif 'self' in mc_all:
        default = 'self'
    elif 'pending' in mc_all:
        default = 'pending'
    else:
        default = 'official'
    diff, lack, typo = collections.OrderedDict(), collections.OrderedDict(), collections.OrderedDict()
    other = collections.OrderedDict()
    for q in qs:
        no, note = q['no'], (q.get('note') or '').strip()
        if q.get('typo') or q.get('fill'):
            note = strip_edit_note(note)
        if q.get('typo'):
            typo[no] = ['；'.join('%s → %s' % (t['from'], t['to']) for t in q['typo'])]
        lk = []
        fills = collections.OrderedDict()
        for f in q.get('fill') or []:
            fills.setdefault(f.get('by') or '', []).append(f['text'])
        for by, texts in fills.items():
            # 2026-12-22 起補字不加〔 〕，寫成「補上「…」」；舊資料的 text 本身帶〔 〕就照印
            lk.append('補上%s%s' % (''.join(t if t.startswith('〔') else '「%s」' % t for t in texts), '：' + by if by else ''))
        if q.get('ansFrom') == 'missing':
            lk.append(q.get('flag') or '題目不完整')
        elif q.get('flag'):
            lk.append('不能用：' + q['flag'])
        needs_diff = q['type'] == 'mc' and (q.get('ansFrom') in ('self', 'none') or len(q.get('a') or []) > 1)
        if note and is_lack_note(note) and not needs_diff:
            lk.append(note)
        elif needs_diff:
            diff[no] = [note or default_reason(q)]
        elif note:
            other[no] = [note]
        if lk:
            lack[no] = lk
    for no, why in miss.items():
        lack[no] = [why]
    pos = {(it['no'] if k == 'q' else it): i for i, (k, it) in enumerate(items)}
    lack = collections.OrderedDict(sorted(lack.items(), key=lambda kv: pos.get(kv[0], 1e9)))

    # 答案依據：最多數的依據＋例外；列在「和原答案不同」但不是自行判斷的題目要寫出依據，讀回題庫才不會變成 self
    exc = collections.OrderedDict()
    for q in qs:
        if q['type'] != 'mc':
            continue
        s = q.get('ansFrom')
        if s in ('none', 'missing', 'self', 'pending'):
            continue
        if s != default or q['no'] in diff:
            lab = '考選部更正答案' if s == 'national' and q['no'] in diff else SRC_LABEL.get(s, s)
            exc.setdefault(lab, []).append(q['no'])
    line = '答案依據：' + SRC_LABEL.get(default, default)
    if exc:
        line += '（%s）' % '；'.join('第 %s 題依%s' % ('、'.join(v), k) for k, v in exc.items())
    pend = [q['no'] for q in qs if q['type'] == 'mc' and q.get('ansFrom') == 'pending']
    if pend and default != 'pending':
        # 答案行寫 ?；題庫讀回來看 ? 就知道是待定，這裡只是讓人看得懂
        line += '；第 %s 題答案待定（寫 ?，尚無參考答案）' % '、'.join(pend)
    add_text(doc.add_paragraph(), line)

    for name, sec in (('原卷缺漏:', lack), ('原卷錯字:', typo), ('和原答案不同、或自行判斷的題目:', diff),
                      ('其他說明:', other)):
        add_text(doc.add_paragraph(), name)
        if not sec:
            add_text(doc.add_paragraph(), '無')
        for no, lst in sec.items():
            for s in lst:
                add_text(doc.add_paragraph(), '• 第 %s 題：%s' % (no, s.replace('\n', ' ')))

    os.makedirs(a.out_dir, exist_ok=True)
    fn = re.sub(r'[\\/:*?"<>|]', '_', title) + '.docx'
    out = os.path.join(a.out_dir, fn)
    doc.save(out)
    n_img = sum(len(q.get('img') or []) for q in qs) + sum(len(g.get('img') or []) for g in groups.values())
    print('✅ %s：%d 題、題組 %d、圖 %d 張%s' % (
        out, len(qs), len(groups), n_img, '、遺失題 %d' % len(miss) if miss else ''))
    if a.pdf:
        r = subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', '--outdir', a.out_dir, out],
                           capture_output=True, text=True)
        pdf = os.path.splitext(out)[0] + '.pdf'
        print(('📄 ' + pdf) if os.path.exists(pdf) else ('⚠️ 轉 PDF 失敗：' + (r.stderr or r.stdout)[-300:]))
    if pending:
        print('\n待確認：')
        for i, m in enumerate(pending, 1):
            print('%d. %s' % (i, m))


if __name__ == '__main__':
    main()
