#!/usr/bin/env python3
"""把 question-to-word 做出來的 Word（.docx）轉成題庫 JSON（一份考卷一個檔）。

用法：
  python3 docx_to_bank.py <考卷.docx> <科目資料夾> --subject <科目代號> [--name <中文名>]
                          [--code <考卷代碼>] [--kind school|national] [--dry-run]

- 只讀 question-to-word 的固定格式（標題、題號、(A)～(E)、題組、分段標題、
  參考答案頁的「答案依據／原卷缺漏／原卷錯字／和原答案不同…／其他說明」）。別的 Word 格式請走流程 A 人工轉錄。
- 考卷代碼從標題推（校內「CMU科目期中_1121_牙醫系」→ 1121MD；國考「114年第1次專技高考牙醫師…卷一」→ ND11411），
  系別字母：牙醫 D、中醫乙（含學士後中醫）C、醫學 M、中醫甲單獨一份 J、寫「系別不明」「它系」「他系」的 U；國考牙醫師 D、中醫師 C、醫師 M、看不出 U；推不出來或幾系同卷要改字母時用 --code 指定。
- 圖片從 Word 取出存進 <科目資料夾>/images/<代碼>/，取法（how）讀圖片的替代文字 how=…；讀不到記 cropped 並提醒。
- 科目資料夾還沒有 index.json 時自動建一個空的（要給 --name）。
- 最後印出「待確認」清單；寫完請接著跑 validate_bank.py <科目資料夾> --fix-index 與 find_dups.py。
"""
import argparse, collections, datetime, io, json, os, re, sys

try:
    import docx
    from docx.oxml.ns import qn
    from docx.table import Table
    from docx.text.paragraph import Paragraph
except ImportError:
    sys.exit('需要 python-docx：pip install python-docx --break-system-packages')
try:
    from PIL import Image
except ImportError:
    Image = None

RE_GROUP = re.compile(r'^(\d+)\s*[-~～－]\s*(\d+)\s*[\.．]\s*(.*)$', re.S)
RE_Q = re.compile(r'^(E?\d+[ab]?)\s*[\.．]\s*(.*)$', re.S)
RE_OPT = re.compile(r'^\(([A-E])\)\s*(.*)$', re.S)
RE_SEC = re.compile(r'^[一二三四五六七八九十]+\s*[、.．]\s*(.+)$')
RE_ANSLINE = re.compile(r'^(\d+)\s*[~～\-－]\s*(\d+)\s+(.+)$')
RE_ITEM = re.compile(r'^[•・\-]\s*第\s*(E?\d+[ab]?)\s*題\s*[：:]\s*(.*)$')
WRITTEN_WORDS = ('問答', '簡答', '申論', '填充', '名詞解釋', '非選')
# 和 question-to-word build_docx.py 的 LACK_WORDS 相同：含這些字的說明會被排進「原卷缺漏」
LACK_WORDS = ('缺', '漏', '裁切', '遺失', '遮', '不清', '模糊', '補')
SRC_WORDS = [('考選部', 'national'), ('參考答案', 'official'), ('答案表', 'official'),
             ('詳解', 'notes'), ('共筆', 'notes'), ('手寫', 'handwritten'), ('自行', 'self'),
             ('待定', 'pending')]

pending = []


def todo(msg):
    pending.append(msg)


def para_images(p, doc):
    """回傳段落裡的圖：[(bytes, 副檔名, 替代文字)]"""
    out = []
    for dr in p._p.iter(qn('w:drawing')):
        descr = ''
        for dp in dr.iter(qn('wp:docPr')):
            descr = (dp.get('descr') or '') + ' ' + (dp.get('title') or '')
        for blip in dr.iter(qn('a:blip')):
            rid = blip.get(qn('r:embed'))
            if rid and rid in doc.part.related_parts:
                part = doc.part.related_parts[rid]
                ext = os.path.splitext(part.partname)[1].lstrip('.').lower() or 'png'
                out.append((part.blob, ext, descr.strip()))
    return out


def save_image(blob, ext, path_noext):
    """寬最多 1200px；照片存 JPEG 85、線條圖（png/gif）存 PNG。回傳實際副檔名。"""
    if Image is None:
        ext = 'jpg' if ext in ('jpeg', 'jpg') else ext
        open(path_noext + '.' + ext, 'wb').write(blob)
        return ext
    im = Image.open(io.BytesIO(blob))
    if im.width > 1200:
        im = im.resize((1200, round(im.height * 1200 / im.width)))
    if ext in ('png', 'gif', 'bmp'):
        im.save(path_noext + '.png', optimize=True)
        return 'png'
    im.convert('RGB').save(path_noext + '.jpg', quality=85, optimize=True)
    return 'jpg'


DEPT_ORDER = [('D', ('牙醫',)), ('C', ('後中', '中乙', '中醫乙')), ('M', ('醫學',)), ('J', ('中醫甲', '中甲'))]


def dept_letter(dept):
    """系別字母，幾系同時出現時照 牙醫 > 中醫乙 > 醫學 > 中醫甲 取一個；只寫中醫系看不出甲乙當中醫乙。"""
    t = dept or ''
    for v, keys in DEPT_ORDER:
        if any(k in t for k in keys):
            return v
    if '中醫' in t:
        return 'C'
    return 'U' if any(k in t for k in ('系別不明', '它系', '他系')) else ''


def nat_letter(title):
    if '牙醫師' in title:
        return 'D'
    if '中醫師' in title:
        return 'C'
    if '醫師' in title:
        return 'M'
    return 'U'


def code_from_title(title):
    m = re.search(r'CMU(.+?)(期中|期末)_(\d{3})(\d)_(.+)$', title)
    if m:
        return ('%s%s%s%s' % (m.group(3), m.group(4), 'M' if m.group(2) == '期中' else 'F', dept_letter(m.group(5))),
                {'kind': 'school', 'year': m.group(3) + m.group(4),
                 'exam': 'mid' if m.group(2) == '期中' else 'final', 'dept': m.group(5).strip()})
    m = re.search(r'(\d{3})\s*年\s*第\s*(\d)\s*次.*?卷\s*([一二三四五六1-6])', title)
    if m:
        vol = '一二三四五六'.find(m.group(3)) + 1 if not m.group(3).isdigit() else int(m.group(3))
        return ('N%s%s%s%d' % (nat_letter(title), m.group(1), m.group(2), vol),
                {'kind': 'national', 'year': '%s-%s' % (m.group(1), m.group(2)),
                 'exam': 'national', 'dept': ''})
    # 考選部卷名沒有「卷N」時，用最後一個（一）～（九）當卷序，例「115年第2次專技高考牙醫師（一）牙醫學（二）」
    m = re.search(r'(\d{3})\s*年\s*第\s*(\d)\s*次.*[（(]([一二三四五六七八九])[）)]\s*$', title)
    if m:
        return ('N%s%s%s%d' % (nat_letter(title), m.group(1), m.group(2), '一二三四五六七八九'.find(m.group(3)) + 1),
                {'kind': 'national', 'year': '%s-%s' % (m.group(1), m.group(2)),
                 'exam': 'national', 'dept': ''})
    return None, {}


def src_of(text):
    for w, v in SRC_WORDS:
        if w in text:
            return v
    return None



def iter_blocks(doc):
    """照文件順序走段落與表格（build_docx 會把題幹裡的表格排成真正的 Word 表格）。"""
    for child in doc.element.body.iterchildren():
        if child.tag == qn('w:p'):
            yield Paragraph(child, doc)
        elif child.tag == qn('w:tbl'):
            yield Table(child, doc)


def table_to_lines(tbl):
    """Word 表格 → 考卷 JSON 的 |a|b|c| 寫法；直向合併的儲存格寫 ^，格內換行寫 <br>。"""
    from docx.table import _Cell
    lines = []
    for tr in tbl._tbl.tr_lst:
        cells = []
        for tc in tr.tc_lst:
            tcpr = tc.find(qn('w:tcPr'))
            vm = tcpr.find(qn('w:vMerge')) if tcpr is not None else None
            span = 1
            if tcpr is not None:
                gs = tcpr.find(qn('w:gridSpan'))
                if gs is not None:
                    span = int(gs.get(qn('w:val')) or 1)
            if vm is not None and (vm.get(qn('w:val')) or 'continue') != 'restart':
                cells.append('^')
            else:
                txt = '\n'.join(p.text for p in _Cell(tc, tbl).paragraphs).strip()
                cells.append(txt.replace('\n', '<br>'))
            cells.extend([''] * (span - 1))
        lines.append('|' + '|'.join(cells) + '|')
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('docx')
    ap.add_argument('subject_dir')
    ap.add_argument('--subject', required=True)
    ap.add_argument('--name')
    ap.add_argument('--code')
    ap.add_argument('--kind', choices=['school', 'national'])
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    doc = docx.Document(a.docx)
    paras = doc.paragraphs
    title = next((p.text.strip() for p in paras if p.text.strip()), '')
    code, info = code_from_title(title)
    if a.code:
        code = a.code
    if not code:
        sys.exit('從標題「%s」推不出考卷代碼，請用 --code 指定' % title)
    if '-' in code:
        sys.exit('考卷代碼不能含 -')
    kind = a.kind or info.get('kind') or 'school'

    qs, groups = [], {}
    cur, cur_group, sec_multi, sec_written = None, None, False, False
    in_ans, ans_lines, ans_from_line, sec_items, sec_name = False, [], '', {}, None
    img_dir = os.path.join(a.subject_dir, 'images', code)
    img_count = {}

    def add_imgs(target_no, imgs, owner):
        for blob, ext, descr in imgs:
            m = re.search(r'how\s*=\s*(original|rendered|cropped)', descr)
            how = m.group(1) if m else 'cropped'
            if not m:
                todo('第 %s 題的圖沒有替代文字 how=…，先記 cropped；確定是原圖就改 original' % target_no)
            k = img_count.get(target_no, 0) + 1
            img_count[target_no] = k
            fn = '%s-%d' % (target_no, k)
            if not a.dry_run:
                os.makedirs(img_dir, exist_ok=True)
                ext = save_image(blob, ext, os.path.join(img_dir, fn))
            else:
                ext = 'jpg'
            m_at = re.search(r'at\s*=\s*(stem|options|answer)', descr)
            m_desc = re.search(r'desc\s*=\s*(.+)$', descr)
            at = m_at.group(1) if m_at else 'stem'
            if not m_at and owner.get('o') and all(str(x).startswith('見圖') for x in owner['o']):
                at = 'options'
            owner.setdefault('img', []).append(
                {'file': '%s/%s.%s' % (code, fn, ext), 'at': at,
                 'desc': m_desc.group(1).strip() if m_desc else '', 'how': how})

    first_p = paras[0]._p if paras else None
    for p in iter_blocks(doc):
        if isinstance(p, Table):
            if not in_ans and cur is not None:
                cur['q'] += '\n' + '\n'.join(table_to_lines(p))
            continue
        if first_p is not None and p._p is first_p:
            continue
        t = p.text.strip()
        imgs = para_images(p, doc)
        if not in_ans and t.replace(' ', '').startswith('參考答案'):
            in_ans = True
            continue
        if in_ans:
            if not t:
                continue
            if t.startswith('答案依據'):
                ans_from_line = re.sub(r'^答案依據\s*[：:]\s*', '', t)
                continue
            m = RE_ANSLINE.match(t)
            if m and sec_name is None:
                ans_lines.append((int(m.group(1)), int(m.group(2)), m.group(3)))
                continue
            for nm in ('原卷缺漏', '原卷錯字', '和原答案不同', '其他說明'):
                if t.startswith(nm):
                    sec_name = nm
                    sec_items.setdefault(nm, {})
                    break
            else:
                m = RE_ITEM.match(t)
                if m and sec_name:
                    sec_items[sec_name].setdefault(m.group(1), []).append(m.group(2).strip())
            continue
        # 題目區
        if not t and not imgs:
            continue
        m = RE_SEC.match(t) if t else None
        if m and not RE_Q.match(t):
            h = m.group(1)
            sec_multi = ('複選' in h or '多選' in h)
            sec_written = any(w in h for w in WRITTEN_WORDS)
            cur, cur_group = None, None
            continue
        mg = RE_GROUP.match(t) if t else None
        mq = RE_Q.match(t) if t else None
        mo = RE_OPT.match(t) if t else None
        if mg:
            key = '%s-%s' % (mg.group(1), mg.group(2))
            cur_group = {'key': key, 'lo': int(mg.group(1)), 'hi': int(mg.group(2)),
                         'q': t, 'o': [], 'img': []}
            groups[key] = cur_group
            cur = cur_group
        elif mq:
            no = mq.group(1)
            n_int = int(re.sub(r'\D', '', no)) if not no.startswith('E') else None
            if cur_group and not (n_int and cur_group['lo'] <= n_int <= cur_group['hi']):
                cur_group = None
            cur = {'no': no, 'q': mq.group(2), 'o': [], 'img': [],
                   'group': cur_group['key'] if cur_group else None,
                   'multi': sec_multi, 'written': sec_written or no.startswith('E')}
            qs.append(cur)
        elif mo and cur is not None:
            cur['o'].append(mo.group(2))
        elif t and cur is not None:
            if cur['o']:
                cur['o'][-1] += '\n' + t
                todo('第 %s 題選項後面有多出來的文字「%s」，先接在最後一個選項，請核對' % (cur.get('no', cur.get('key')), t[:20]))
            else:
                cur['q'] += '\n' + t
        if imgs and cur is not None:
            add_imgs(cur.get('no') or cur['key'], imgs, cur)
        elif imgs:
            todo('有圖片出現在第一題之前，沒有收')

    if not in_ans:
        todo('找不到「參考答案:」頁，所有選擇題答案都是空的')

    # 答案
    ans = {}
    for lo, hi, s in ans_lines:
        toks = re.findall(r'\([A-E]+\)|[A-E]|X|N|[?？]|[–—-]', s.replace(' ', ''))
        if len(toks) != hi - lo + 1:
            todo('參考答案 %d~%d 讀到 %d 個答案，數量不對，請核對' % (lo, hi, len(toks)))
        for i, tk in enumerate(toks):
            ans[lo + i] = tk
    default_src = src_of(ans_from_line.split('（')[0].split('(')[0]) or 'official'
    if not ans_from_line:
        todo('Word 沒有「答案依據：」一行，答案依據先記 official（參考答案表），請核對')
    per_src = {}
    for m in re.finditer(r'第\s*([\dE、,，\s]+?)\s*題\s*依\s*([^，,；;）)]+)', ans_from_line):
        s = src_of(m.group(2))
        for n in re.split(r'[、,，\s]+', m.group(1)):
            if n and s:
                per_src[n] = s

    lack = sec_items.get('原卷缺漏', {})
    typos = sec_items.get('原卷錯字', {})
    diff = sec_items.get('和原答案不同', {})
    other = sec_items.get('其他說明', {})  # 2026-12-11 起才有的第四段；舊 Word 沒有

    out_qs, missing = [], {}
    for c in qs:
        no = c['no']
        g = groups.get(c['group']) if c['group'] else None
        opts = c['o'] or (list(g['o']) if g else [])
        n0 = int(no) if re.fullmatch(r'\d+', no) else None
        no_opts = False
        if not opts and not c['written'] and n0 and ans.get(n0) == 'N':
            # 題幹只是「【原檔題目遺失】」「（原卷題目遺失，見最後一頁…）」這類說明＝整題遺失
            if not c['q'].strip() or re.fullmatch(r'\s*(【[^】]*】|[（(][^）)]*(遺失|缺頁|缺漏)[^）)]*[）)])\s*', c['q']):
                # 整題遺失（沒有題幹也沒有選項、答案 N）：不放進 questions，記在 paper.missing
                missing['%s-%s' % (code, no)] = '；'.join(lack.get(no, [])) or '原卷題目遺失（Word 答案 N）'
                continue
            # 只有題幹、選項遺失：照收成選擇題，o 是 []，flag 以「缺選項」開頭（2026-12-22）
            no_opts = True
            c['q'] = re.sub(r'(\s*\n\s*【[^】]*】\s*)+$', '', c['q'])  # Word 在題幹下的「【原卷選項遺失】」這類說明行不算題幹
        written = c['written'] or (not opts and not no_opts)
        q = {'id': '%s-%s' % (code, no), 'no': no, 'type': 'written' if written else 'mc', 'q': c['q']}
        if not written:
            n_int = int(re.sub(r'\D', '', no)) if re.fullmatch(r'\d+[ab]?', no) else None
            tk = ans.get(n_int) if n_int else None
            if re.fullmatch(r'\d+[ab]', no):
                # 拆題（一半選擇、一半非選）：答案行的那一格就是選擇題那一半的答案
                mates = [c2 for c2 in qs if c2 is not c and re.sub(r'[ab]$', '', c2['no']) == str(n_int)]
                if any(not (c2['written'] or not (c2['o'] or (groups.get(c2['group']) or {}).get('o'))) for c2 in mates):
                    todo('第 %s 題是拆題、兩半都是選擇題，答案行對不到，請手動填 a' % no)
                    tk = None
            if tk is None or tk in ('–', '—', '-'):
                letters, src = [], default_src
                todo('第 %s 題在參考答案裡沒有答案' % no)
            elif tk == 'X':
                letters, src = [], 'none'
            elif tk == 'N':
                letters, src = [], 'missing'
            elif tk in ('?', '？'):
                # 答案待定（轉題時沒有答案來源），等各科配合講義定答案
                letters, src = [], 'pending'
            else:
                letters = list(tk.strip('()'))
                src = per_src.get(no, default_src)
                if src == 'pending':
                    src = 'self'
                    todo('第 %s 題有答案 %s，但答案依據寫「待定」，先記自行判斷（self），請核對' % (no, tk))
            if no in diff and src not in ('none', 'missing', 'pending') and no not in per_src:
                src = 'self'
            q.update({'o': opts, 'a': letters, 'multi': bool(c['multi'] and len(letters) > 1),
                      'ansFrom': src})
            if len(letters) > 1 and not c['multi']:
                todo('第 %s 題有多個答案（%s），原卷分段標題沒寫複選／多選，先當「選到任一個就算對」' % (no, ''.join(letters)))
        else:
            # Word 不印非選題的參考答案，讀回來一律是待定（pending），等各科補
            q.update({'ans': None, 'kw': [], 'ansFrom': 'pending'})
            if not c['written']:
                todo('第 %s 題沒有選項，先當非選題，請核對' % no)
        q['img'] = c['img']
        q['group'] = c['group']
        # 錯字：Word 已印正字，這裡只留紀錄
        tl = []
        for item in typos.get(no, []):
            for part in re.split(r'[；;]', item):
                m = re.match(r'\s*(.+?)\s*(?:→|->|⇒)\s*(.+?)\s*$', part)
                if m:
                    tl.append({'from': m.group(1).strip('「」"'), 'to': m.group(2).strip('「」"')})
                elif part.strip():
                    todo('第 %s 題的原卷錯字「%s」看不出原字與正字' % (no, part.strip()[:20]))
        q['typo'] = tl
        # 補字（2026-12-22 起）：題幹直接放補上的字、不加括號，「原卷缺漏」寫「補上「…」：依據」；
        # 舊 Word 的「補上〔…〕」照舊讀（題幹裡也還有〔 〕）
        body = q['q'] + ''.join(q.get('o', []))
        fill_by = collections.OrderedDict()
        for x in lack.get(no, []):
            m = re.match(r'^補上((?:「[^」]*」|〔[^〕]*〕)+)(?:[：:]\s*(.*))?$', x)
            if m:
                for f1, f2 in re.findall(r'「([^」]*)」|(〔[^〕]*〕)', m.group(1)):
                    fill_by.setdefault(f1 or f2, (m.group(2) or '').strip())
        by = '；'.join(x for x in lack.get(no, []) if not x.startswith(('補上〔', '補上「'))) or '見 Word「原卷缺漏」'
        q['fill'] = [{'text': f, 'by': b or by} for f, b in fill_by.items() if f in body]
        for f in fill_by:
            if f not in body:
                todo('第 %s 題「原卷缺漏」寫補上「%s」，但題幹與選項找不到這段字，請核對' % (no, f))
        # 題幹裡的〔 〕若「原卷缺漏」沒提到，是原卷本來的括號、照原文
        lack_txt = ''.join(lack.get(no, []))
        if any(f not in lack_txt for f in re.findall(r'〔[^〕]*〕', body)):
            todo('第 %s 題有〔 〕但「原卷缺漏」沒提到，當成原卷本來的括號、不算補字；若是補字請拿掉括號、在原卷缺漏寫「補上「…」：依據」' % no)
        q.update({'chapters': [], 'mainChapter': None, 'same': [], 'flag': None, 'note': ''})
        lk = [x for x in lack.get(no, []) if not x.startswith(('補上〔', '補上「'))]
        unusable = [x[4:] for x in lk if x.startswith('不能用：')]
        lk = [x for x in lk if not x.startswith('不能用：')]
        if no_opts:
            why = re.sub(r'^缺選項[：:]\s*', '', '；'.join(lk))
            q['flag'] = '缺選項：' + (why or '原卷選項遺失，只有題幹（答案 N）')
        elif q.get('ansFrom') == 'missing':
            q['flag'] = '；'.join(lk) or '題目不完整（答案 N）'
        elif unusable:
            q['flag'] = '；'.join(unusable)
        # 改字、補字的題目，說明也要寫到（轉錄規則第 5、8 條）
        notes = ['改字：原卷印「%s」，改為「%s」。' % (t['from'], t['to']) for t in q.get('typo') or []]
        notes += ['補字：補上「%s」%s。' % (f['text'], '，依據：' + f['by'].rstrip('。') if f.get('by') else '') for f in q.get('fill') or []]
        if no in diff:
            notes += diff[no]
        if lk and q.get('ansFrom') != 'missing':
            # 本身已是缺漏說明（含缺、漏、補…）就原樣存回，重排 Word 仍會放回「原卷缺漏」，不再多加前綴
            notes += [x if any(w in x for w in LACK_WORDS) else '原卷缺漏：' + x for x in lk]
        notes += other.get(no, [])
        q['note'] = '；'.join(notes)
        q['expl'] = None
        out_qs.append(q)

    g_out = {k: {'q': v['q'], 'o': v['o'], 'img': v['img']} for k, v in groups.items()}
    today = datetime.date.today().isoformat()
    paper = {'code': code, 'kind': kind, 'subject': a.subject, 'title': title,
             'year': info.get('year', ''), 'exam': info.get('exam', 'national' if kind == 'national' else ''),
             'dept': info.get('dept', ''), 'raw': len(out_qs) + len(missing),
             'sources': [os.path.basename(a.docx)],
             'answerFrom': ans_from_line or '卷末參考答案表（Word 沒寫答案依據）',
             'inferred': [], 'missing': missing, 'note': '從 question-to-word 的 Word 轉入',
             'created': today, 'updated': today}
    if not info:
        todo('標題格式不是固定格式，year／exam／dept 沒填，請補')
    data = {'schema': 'question-bank/1', 'paper': paper, 'groups': g_out, 'questions': out_qs}

    dst = os.path.join(a.subject_dir, 'papers', code + '.json')
    if a.dry_run:
        print(json.dumps(data, ensure_ascii=False, indent=1)[:3000])
    else:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.exists(dst):
            sys.exit('%s 已經存在：要重建請先確認後手動刪掉（題目 ID 不能變）' % dst)
        json.dump(data, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        idx = os.path.join(a.subject_dir, 'index.json')
        if not os.path.exists(idx):
            if not a.name:
                todo('科目還沒有 index.json，也沒給 --name，請補建')
            else:
                json.dump({'schema': 'question-bank-index/1', 'kind': kind, 'key': a.subject,
                           'name': a.name, 'deptCodes': {}, 'chapters': {}, 'chaptersFrom': '',
                           'papers': [], 'topics': {}},
                          open(idx, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    n_mc = sum(1 for q in out_qs if q['type'] == 'mc')
    print('✅ %s：%d 題（選擇 %d、非選 %d）、題組 %d、圖 %d 張 → %s' % (
        code, len(out_qs), n_mc, len(out_qs) - n_mc, len(g_out), sum(img_count.values()), dst))
    print('（question-bank 原則：raw 先填轉到的題數，原卷題數不同請改；inferred 請依標題推斷補上）')
    if pending:
        print('\n待確認：')
        for i, m in enumerate(pending, 1):
            print('%d. %s' % (i, m))


if __name__ == '__main__':
    main()
