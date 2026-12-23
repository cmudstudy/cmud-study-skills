#!/usr/bin/env python3
"""把共筆原稿（notes.md，寫法見 references/notes-format.md）套進選好的模板，排成 Word。

usage:
  python3 build_notes.py --list                              列出現有模板
  python3 build_notes.py notes.md 成品.docx --template cmu-dent [--pdf 預覽.pdf] [--no-pages]
  --template 可給模板代號，或一個含 template.docx 與 profile.json 的資料夾

目錄頁碼：有 LibreOffice 時自動算（用替代字型並把行高調成接近微軟正黑體，可能差一頁）；
沒有就填 1，請在 Word 按右鍵更新目錄。需要 python-docx、Pillow。"""
import argparse, copy, glob, json, math, os, re, subprocess, sys, tempfile, unicodedata
import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH as AL
from docx.oxml import OxmlElement as OE, parse_xml
from docx.oxml.ns import qn, nsdecls
from docx.shared import Pt
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, '..', 'assets', 'templates')
WPS = 'http://schemas.microsoft.com/office/word/2010/wordprocessingShape'
MC = 'http://schemas.openxmlformats.org/markup-compatibility/2006'
TOK = re.compile(r'(\{\{.*?\}\}|\[\[.*?\]\]|\*\*.*?\*\*)')
CN = '一二三四五六七八九十'
JH_LINE = 1.33      # 微軟正黑體單行行高約為字級的 1.33 倍
NOTO_LINE = 1.448   # 預覽用的 Noto Sans CJK


def die(m):
    sys.exit('❌ ' + m)


def cn(n):
    return CN[n - 1] if n <= 10 else ('十' + CN[n - 11] if n < 20 else CN[n // 10 - 1] + '十' + (CN[n % 10 - 1] if n % 10 else ''))


def plain(s):
    return re.sub(r'\{\{|\}\}|\[\[|\]\]|\*\*|(?<!:)//|[\^_]\{([^}]*)\}', lambda m: m[1] or '', s)


def width(s, size):
    """估一段字的寬度（pt）"""
    return sum(size if unicodedata.east_asian_width(c) in 'WFA' else size * 0.56 for c in plain(s))


# ---------- 讀原稿 ----------
def args_of(s):
    pos, kw = [], {}
    for x in s.split():
        if '=' in x: k, v = x.split('=', 1); kw[k] = v
        else: pos.append(x)
    return pos, kw


def parse(path):
    meta, blocks, L = {}, [], open(path, encoding='utf-8').read().splitlines()
    i = 0
    while i < len(L):
        s = L[i].rstrip(); i += 1
        if not s.strip() or s.startswith('%%'):   # %% 開頭是註解
            continue
        m = re.match(r'@@(\w+)\s*(.*?)@@$', s)
        if m:
            k, a = m[1], m[2]
            if k in ('META', 'BOX', 'SIDE', 'TABLE'):
                buf = []
                while i < len(L) and L[i].strip() != '@@END@@':
                    if L[i].strip(): buf.append(L[i].rstrip())
                    i += 1
                if i >= len(L): die(f'第 {i} 行附近：@@{k}@@ 沒有 @@END@@')
                i += 1
                if k == 'META':
                    for b in buf:
                        q, v = re.split(r'[:：]', b, maxsplit=1); meta[q.strip()] = v.strip()
                    continue
                blocks.append((k, a, buf)); continue
            if k not in ('IMG', 'FLOAT', 'PAGE', 'GAP', 'FRONT', 'ENDFRONT'): die(f'第 {i} 行：不認得 @@{k}@@')
            blocks.append((k, a, None)); continue
        m = re.match(r'\[(\d|\+|=\d?)\]\s*(.*)$', s)
        if not m: die(f'第 {i} 行沒有層級記號：{s[:40]}')
        if m[1] == '+':
            if not blocks or blocks[-1][0] != 'P': die(f'第 {i} 行：[+] 前面要是一個條目')
            blocks[-1][2].append(m[2])
        else:
            blocks.append(('P', m[1], [m[2]]))
    return meta, blocks


# ---------- 排版 ----------
class Builder:
    def __init__(self, tdir, base):
        self.p = json.load(open(os.path.join(tdir, 'profile.json'), encoding='utf-8'))
        self.d = docx.Document(os.path.join(tdir, 'template.docx'))
        self.base, self.sz, self.font = base, self.p['size'], self.p['font']
        s = self.d.sections[0]
        self.tw = (s.page_width - s.left_margin - s.right_margin) / 12700
        self.ph = (s.page_height - s.top_margin - s.bottom_margin) / 12700
        self.toc, self.sid, self.after, self.nbox = [], 0, False, 0
        self.ind = {}
        num = self.d.part.numbering_part.element
        ab = next(n for n in num.findall(qn('w:num')) if n.get(qn('w:numId')) == str(self.p['num_id'])).find(qn('w:abstractNumId')).get(qn('w:val'))
        for l in next(a for a in num.findall(qn('w:abstractNum')) if a.get(qn('w:abstractNumId')) == ab).findall(qn('w:lvl')):
            e = l.find('.//' + qn('w:ind'))
            self.ind[int(l.get(qn('w:ilvl')))] = int(e.get(qn('w:left')) or 0) / 20

    def rfont(self, rpr):
        f = OE('w:rFonts')
        for a in ('ascii', 'eastAsia', 'hAnsi', 'cs'): f.set(qn('w:' + a), self.font)
        old = rpr.find(qn('w:rFonts'))
        if old is not None: rpr.remove(old)
        rpr.insert(0, f)

    def fmt(self, p, align=None, size=None, bold=False, line=True):
        pr = p._p.get_or_add_pPr()
        if not self.p.get('snap_to_grid', False): 
            e = OE('w:snapToGrid'); e.set(qn('w:val'), '0'); pr._insert_snapToGrid(e) if hasattr(pr, '_insert_snapToGrid') else self.put(pr, e)
        if line:
            l = self.p['line']
            p.paragraph_format.line_spacing = l if not isinstance(l, dict) else Pt(l['pt'])
        if align is not None: p.alignment = align
        r = OE('w:rPr'); self.rfont(r)
        if bold: r.append(OE('w:b'))
        for t in ('w:sz', 'w:szCs'):
            e = OE(t); e.set(qn('w:val'), str(int((size or self.sz['body']) * 2))); r.append(e)
        self.put(pr, r)
        return p

    ORDER = 'pStyle keepNext keepLines pageBreakBefore framePr widowControl numPr suppressLineNumbers pBdr shd tabs suppressAutoHyphens kinsoku wordWrap overflowPunct topLinePunct autoSpaceDE autoSpaceDN bidi adjustRightInd snapToGrid spacing ind contextualSpacing mirrorIndents suppressOverlap jc textDirection textAlignment textboxTightWrap outlineLvl divId cnfStyle rPr sectPr pPrChange'.split()

    def put(self, pr, e):
        old = pr.find(e.tag)
        if old is not None: pr.remove(old)
        k = self.ORDER.index(e.tag.split('}')[1])
        for i, c in enumerate(pr):
            if self.ORDER.index(c.tag.split('}')[1]) > k: pr.insert(i, e); return
        pr.append(e)

    def flag(self, p, name, val=None):
        e = OE('w:' + name)
        if val is not None: e.set(qn('w:val'), str(val))
        self.put(p._p.get_or_add_pPr(), e)

    def run(self, p, t, b=False, u=False, sz=None):
        for k, part in enumerate(re.split(r'(?<!:)//', t)):
            for m in re.split(r'(\^\{.*?\}|_\{.*?\})', part):
                if not m: continue
                sub = m[:2] in ('^{', '_{')
                r = p.add_run(m[2:-1] if sub else m)
                self.rfont(r._r.get_or_add_rPr())
                r.bold = b or None; r.underline = u or None; r.italic = bool(k % 2) or None
                r.font.size = Pt(sz or self.sz['body'])
                if sub: setattr(r.font, 'superscript' if m[0] == '^' else 'subscript', True)

    def rich(self, p, t, b=False, sz=None):
        for s in TOK.split(t):
            if not s: continue
            if s[:2] == '{{': self.run(p, s[2:-2], sz=8)
            elif s[:2] == '[[': self.run(p, s[2:-2], True, True, sz)
            elif s[:2] == '**': self.run(p, s[2:-2], True, False, sz)
            else: self.run(p, s, b, False, sz)
        return p

    def para(self, **k):
        return self.fmt(self.d.add_paragraph(), **k)

    def gap(self):
        p = self.para(); self.after = False; return p

    def item(self, lv, lines):
        """條目；[+] 的行用 Shift+Enter 接在同一段，文字才會和標題的頭對齊"""
        h = lv == 1
        if self.after: self.gap()
        p = self.para(size=self.sz['h1'] if h else None, bold=h and self.p.get('h1_bold', True))
        self.put(p._p.pPr, parse_xml(f'<w:numPr {nsdecls("w")}><w:ilvl w:val="{lv-1}"/><w:numId w:val="{self.p["num_id"]}"/></w:numPr>'))
        for i, t in enumerate(lines):
            if i: p.add_run().add_break()
            self.rich(p, t, h and self.p.get('h1_bold', True), self.sz['h1'] if h else None)
        if h:
            self.flag(p, 'outlineLvl', 0); self.sid += 1; n = f'_Toc9{self.sid:05d}'
            a, z = OE('w:bookmarkStart'), OE('w:bookmarkEnd')
            a.set(qn('w:id'), str(900 + self.sid)); a.set(qn('w:name'), n); z.set(qn('w:id'), str(900 + self.sid))
            p._p.insert(1, a); p._p.append(z); self.toc.append((n, lines[0]))
        if h or lv == 2 or plain(lines[-1]).rstrip().endswith(('：', ':')): self.flag(p, 'keepNext')
        return p

    def loose(self, lv, t):
        """沒有編號、縮排對齊第 lv 層文字的一行"""
        if self.after: self.gap()
        p = self.rich(self.para(), t)
        if lv: p.paragraph_format.left_indent = Pt(self.ind[lv - 1])
        if plain(t).rstrip().endswith('：'): self.flag(p, 'keepNext')

    def pic(self, p, path, kw):
        f = os.path.join(self.base, path)
        if not os.path.exists(f): die('找不到圖片：' + path)
        w, h = Image.open(f).size
        W = float(kw['w']) if 'w' in kw else float(kw['h']) * w / h if 'h' in kw else 200
        s = p.add_run().add_picture(f, width=Pt(min(W, self.tw)))
        for k in 'TBLR': s._inline.set('dist' + k, '0')
        return s

    def imgs(self, a, center=True):
        p = self.para(align=AL.CENTER)
        for i, x in enumerate(a.split('|')):
            pos, kw = args_of(x)
            if i: p.add_run('  ')
            self.pic(p, pos[0], kw)
        p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(4)
        self.after = False

    def floating(self, p, a):
        pos, kw = args_of(a); s = self.pic(p, pos[0], kw); inl = s._inline
        x = parse_xml(f'<wp:anchor {nsdecls("wp", "a", "r", "pic")} distT="0" distB="0" distL="114300" distR="0" simplePos="0" relativeHeight="251658240" behindDoc="0" locked="0" layoutInCell="1" allowOverlap="1"><wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="margin"><wp:align>right</wp:align></wp:positionH><wp:positionV relativeFrom="paragraph"><wp:posOffset>25400</wp:posOffset></wp:positionV><wp:extent cx="{int(s.width)}" cy="{int(s.height)}"/><wp:effectExtent l="0" t="0" r="0" b="0"/><wp:wrapSquare wrapText="bothSides"/></wp:anchor>')
        for c in list(inl):
            if c.tag in (qn('wp:docPr'), qn('wp:cNvGraphicFramePr'), qn('a:graphic')): x.append(c)
        inl.getparent().replace(inl, x)

    def textbox(self, p, lines, w, x, line='dash', top=True):
        """浮動文字方塊（和模板一樣可以任意拖動）：solid 實線、dash 虛線（圖解用）、none 無外框。回傳估計高度"""
        sz = self.sz['box']; lh = sz * JH_LINE * (self.p['line'] if not isinstance(self.p['line'], dict) else 1.1)
        n = sum(max(1, math.ceil(width(t, sz) * 1.04 / (w - 15))) for t in lines)
        h = n * lh * 1.03 + 10
        E = lambda v: int(v * 12700)
        ln = '<a:ln><a:noFill/></a:ln>' if line == 'none' else f'<a:ln w="{E(self.p["box"][line + "_pt"])}"><a:solidFill><a:srgbClr val="000000"/></a:solidFill><a:prstDash val="{"lgDash" if line == "dash" else "solid"}"/></a:ln>'
        wrap = '<wp:wrapTopAndBottom/>' if top else '<wp:wrapNone/>'
        d = parse_xml(f'<mc:AlternateContent xmlns:mc="{MC}" xmlns:wps="{WPS}" {nsdecls("w", "wp", "a")}><mc:Choice Requires="wps"><w:drawing><wp:anchor distT="25400" distB="25400" distL="0" distR="0" simplePos="0" relativeHeight="{251660000 + self.nbox}" behindDoc="0" locked="0" layoutInCell="1" allowOverlap="1"><wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="margin"><wp:posOffset>{E(x)}</wp:posOffset></wp:positionH><wp:positionV relativeFrom="paragraph"><wp:posOffset>{E(3)}</wp:posOffset></wp:positionV><wp:extent cx="{E(w)}" cy="{E(h)}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>{wrap}<wp:docPr id="1" name="x"/><wp:cNvGraphicFramePr/><a:graphic><a:graphicData uri="{WPS}"><wps:wsp><wps:cNvSpPr txBox="1"/><wps:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/>{ln}</wps:spPr><wps:txbx><w:txbxContent/></wps:txbx><wps:bodyPr wrap="square" lIns="72000" tIns="36000" rIns="72000" bIns="36000" anchor="t"><a:spAutoFit/></wps:bodyPr></wps:wsp></a:graphicData></a:graphic></wp:anchor></w:drawing></mc:Choice></mc:AlternateContent>')
        self.nbox += 1024
        c = d.find('.//' + qn('w:txbxContent'))
        for t in lines:
            q = self.rich(self.para(size=sz), t, sz=sz)
            q._p.getparent().remove(q._p); c.append(q._p)
        p.add_run()._r.append(d)
        return h

    def box(self, a, lines):
        if self.after: self.gap()
        kw = args_of(a)[1]; w = min(float(kw.get('w', 420)), self.tw)
        self.textbox(self.para(), lines, w, (self.tw - w) / 2, kw.get('line', 'solid')); self.after = False

    def side(self, a, lines):
        """圖在左、【圖解】虛線框在右"""
        pos, kw = args_of(a); p = self.para(); s = self.pic(p, pos[0], kw); iw = s.width.pt
        w = min(float(kw.get('box', 140)), self.tw - iw - 6); x = max(0, (self.tw - iw - w - 6) / 2)
        p.paragraph_format.left_indent = Pt(x)
        h = self.textbox(p, lines, w, x + iw + 6, kw.get('line', 'dash'), top=False)
        p.paragraph_format.space_before = Pt(3); p.paragraph_format.space_after = Pt(6 + max(0, h - s.height.pt)); self.after = False

    def table(self, a, buf):
        kw = args_of(a)[1]; rows = [[c.strip().replace('\\|', '|') for c in re.split(r'(?<!\\)\|', r.strip().strip('|'))] for r in buf]
        n = len(rows[0])
        for r in rows:
            if len(r) != n: die('表格欄數不一致：' + '|'.join(r)[:60])
        ti = self.p.get('table_indent', 0); room = self.tw - ti
        ws = [float(x) for x in kw['w'].split(',')] if 'w' in kw else [1] * n
        if len(ws) != n: die('表格 w= 的欄數不對：' + kw['w'])
        ws = [x * room / sum(ws) for x in ws]
        cen = {int(x) for x in kw.get('center', '0').split(',') if x != ''}
        bold = {int(x) for x in kw.get('bold', '0').split(',') if x != ''}
        t = self.d.add_table(rows=len(rows), cols=n); t.autofit = False; pr = t._tbl.tblPr
        for e in list(pr): pr.remove(e)
        for s in (f'<w:tblW {nsdecls("w")} w:w="{int(room*20)}" w:type="dxa"/>', f'<w:tblInd {nsdecls("w")} w:w="{int(ti*20)}" w:type="dxa"/>',
                  f'<w:tblBorders {nsdecls("w")}>' + ''.join(f'<w:{k} w:val="single" w:sz="4" w:space="0" w:color="000000"/>' for k in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV')) + '</w:tblBorders>',
                  f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>', f'<w:tblCellMar {nsdecls("w")}><w:left w:w="90" w:type="dxa"/><w:right w:w="90" w:type="dxa"/></w:tblCellMar>'):
            pr.append(parse_xml(s))
        for g, w in zip(t._tbl.tblGrid.findall(qn('w:gridCol')), ws): g.set(qn('w:w'), str(int(w * 20)))
        own = {}
        for i, r in enumerate(rows):
            for j, x in enumerate(r):
                own[i, j] = own[i - 1, j] if x == '^' else own[i, j - 1] if x == '<' else (i, j)
        for k in {v for v in own.values()}:
            cells = [c for c, v in own.items() if v == k]
            if len(cells) > 1: t.cell(*k).merge(t.cell(*max(cells)))
        for i, r in enumerate(t.rows):
            q = r._tr.get_or_add_trPr(); q.append(OE('w:cantSplit'))
            if i == 0: q.append(OE('w:tblHeader'))
        est = sum(max(sum(max(1, math.ceil(width(x, self.sz['table']) / (w - 10))) for x in c.split('<br>')) for c, w in zip(r, ws)) for r in rows)
        keep = kw.get('keep', '1' if est <= 14 else '0') == '1'   # 14 行內的小表整張不跨頁
        stick = set()   # 直向合併不超過 3 列的，不拆到兩頁
        for k in set(own.values()):
            r = sorted({i for (i, _), v in own.items() if v == k})
            if 1 < len(r) <= 3: stick |= set(r[:-1])
        for (i, j), k in own.items():
            if (i, j) != k: continue
            c = t.cell(i, j); c.vertical_alignment = 1
            for x in c._tc.findall(qn('w:p'))[1:]: c._tc.remove(x)
            for m, s in enumerate(rows[i][j].split('<br>')):
                p = c.paragraphs[0] if m == 0 else c.add_paragraph()
                mid = i == 0 or j in cen or s.startswith('>c ')
                s = s[3:] if s.startswith('>c ') else s
                self.fmt(p, size=self.sz['table'], align=AL.CENTER if mid else None)
                e = re.match(r'(\d+\.|\(\d+\)) ', s)
                if e:
                    o = 14 if e[1][0] != '(' else 18; b0 = 0 if e[1][0] != '(' else 14
                    p.paragraph_format.left_indent = Pt(b0 + o); p.paragraph_format.first_line_indent = Pt(-o)
                    p.paragraph_format.tab_stops.add_tab_stop(Pt(b0 + o)); s = e[1] + '\t' + s[e.end():]
                self.rich(p, s, i == 0 or j in bold, self.sz['table'])
                if (keep or i in stick) and i < len(rows) - 1: self.flag(p, 'keepNext')
            if i == 0 and 'shade' in kw:
                c._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{kw["shade"]}"/>'))
        o = 'cnfStyle tcW gridSpan hMerge vMerge tcBorders shd noWrap tcMar textDirection tcFitText vAlign hideMark'.split()
        for q in t._tbl.iter(qn('w:tcPr')):
            for e in sorted(list(q), key=lambda e: o.index(e.tag.split('}')[1])): q.remove(e); q.append(e)
        self.after = True

    def newpage(self, p):
        self.flag(p, 'pageBreakBefore'); return p

    # ---- 前面的頁 ----
    def cover(self, m):
        def c(t, z, b=0, it=False):
            p = self.para(align=AL.CENTER, size=z); p.paragraph_format.space_before = Pt(b); self.run(p, f'//{t}//' if it else t, True, sz=z)
        c(m.get('科目', '科目'), 36, 34)
        p = self.para(align=AL.CENTER); p.paragraph_format.space_before = Pt(30); p.paragraph_format.space_after = Pt(40)
        f = m.get('封面圖')
        if not f:
            f = os.path.join(tempfile.mkdtemp(), 'cover.png'); im = Image.new('RGB', (680, 654), '#EDEDED')
            from PIL import ImageDraw
            ImageDraw.Draw(im).rectangle((4, 4, 675, 649), outline='#888888', width=3); im.save(f)
        self.pic(p, os.path.abspath(f) if os.path.isabs(f) else f, {'w': '340'})
        c('　'.join(x for x in (m.get('週次'), m['章節']) if x), 18)
        for x in m.get('英文', '').split('|'):
            if x.strip(): c(x.strip(), 18, it=True)
        c('組頭：' + (m.get('組頭') or '＿＿＿'), 18)

    def tocpage(self, pages):
        z = 16; p = self.newpage(self.para(align=AL.CENTER, size=z)); self.run(p, '目錄', True, sz=z)
        L = [self.para(size=z) for _ in self.toc]
        for i, (p, (bm, t)) in enumerate(zip(L, self.toc)):
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.tab_stops.add_tab_stop(Pt(36)); p.paragraph_format.tab_stops.add_tab_stop(Pt(self.tw - 4), 2, 1)
            def fc(ty):
                r = p.add_run(); e = OE('w:fldChar'); e.set(qn('w:fldCharType'), ty); r._r.append(e)
            if i == 0:
                fc('begin'); r = p.add_run(); e = OE('w:instrText'); e.set(qn('xml:space'), 'preserve'); e.text = ' TOC \\o "1-1" \\h \\z \\u '; r._r.append(e); fc('separate')
            k = len(p.runs); self.run(p, f'{cn(i+1)}、\t{t}\t{pages.get(i, 1)}', True, sz=z)
            hl = OE('w:hyperlink'); hl.set(qn('w:anchor'), bm)
            for r in p.runs[k:]: hl.append(r._r)
            p._p.append(hl)
            if i == len(L) - 1: fc('end')

    def build(self, meta, blocks, pages):
        body = self.d.element.body; front, main = [], []
        cur = main
        for b in blocks:
            if b[0] == 'FRONT': cur = front; front.append(b)
            elif b[0] == 'ENDFRONT': cur = main
            else: cur.append(b)
        has_cover = self.p.get('cover') and meta.get('封面', '要') != '不要'
        if has_cover: self.cover(meta)
        mark = len(body)

        def go(bs):
            i, fl, br = 0, None, False
            for k, a, buf in bs:
                n0 = len(body)
                if k == 'P':
                    if a[0] == '=': self.loose(int(a[1:] or 0), buf[0])
                    else:
                        lv = int(a)
                        if lv > max(self.ind) + 1: die(f'模板沒有第 {lv} 層')
                        p = self.item(lv, buf)
                        if fl: self.floating(p, fl); fl = None
                elif k == 'IMG': self.imgs(a)
                elif k == 'FLOAT': fl = a; continue
                elif k == 'BOX': self.box(a, buf)
                elif k == 'SIDE': self.side(a, buf)
                elif k == 'TABLE': self.table(a, buf)
                elif k == 'GAP': self.gap()
                elif k == 'PAGE': br = True; continue
                elif k == 'FRONT':
                    p = self.newpage(self.para(align=AL.CENTER, size=self.sz['title'])); self.run(p, a or self.p.get('front_page', '重要考點與考試'), True, sz=self.sz['title'])
                if br:
                    e = next((x for x in list(body)[n0-1:] if x.tag == qn('w:p')), None)
                    if e is not None: self.newpage(docx.text.paragraph.Paragraph(e, None))
                    br = False
        go(front)
        p = self.para(align=AL.CENTER, size=self.sz['title'])
        if has_cover or front: self.newpage(p)
        self.run(p, meta['章節'], True, sz=self.sz['title'])
        for x in meta.get('英文', '').split('|'):
            if x.strip(): q = self.para(align=AL.CENTER, size=self.sz['title']); self.run(q, x.strip(), True, sz=self.sz['title'])
        for t in (f"授課日期：{meta.get('授課日期', '')}　授課教師：{meta.get('授課教師', '')}", '編輯：' + (meta.get('編輯') or '＿＿＿')):
            self.run(self.para(align=AL.RIGHT, size=self.sz['info']), t, sz=self.sz['info'])
        go(main)
        if self.p.get('toc') and meta.get('目錄', '要') != '不要':
            n0 = len(body); self.tocpage(pages); new = list(body)[n0 - 1:-1]
            for j, e in enumerate(new): body.remove(e); body.insert(mark - 1 + j, e)
        # 圖前一段接圖
        E = list(body)
        for x, y in zip(E, E[1:]):
            if x.tag != qn('w:p'): continue
            txt = ''.join(t.text or '' for t in x.iter(qn('w:t'))).strip()
            box = y.find('.//' + qn('w:txbxContent')) is not None
            fig = y.tag == qn('w:p') and y.find('.//' + qn('wp:inline')) is not None
            if box or (txt and (y.tag == qn('w:tbl') or fig)): self.flag(docx.text.paragraph.Paragraph(x, None), 'keepNext')
        for i, e in enumerate(body.iter(qn('wp:docPr'))): e.set('id', str(i + 1)); e.set('name', f'圖 {i+1}')
        self.d.core_properties.title = meta['章節']


def soffice(src, out):
    exe = next((x for x in ('soffice', 'libreoffice') if subprocess.run(['which', x], capture_output=True).returncode == 0), None)
    if not exe: return None
    with tempfile.TemporaryDirectory() as prof:
        subprocess.run([exe, f'-env:UserInstallation=file://{prof}', '--headless', '--convert-to', 'pdf', '--outdir', out, src], capture_output=True, timeout=300)
    f = os.path.join(out, os.path.splitext(os.path.basename(src))[0] + '.pdf')
    return f if os.path.exists(f) else None


def preview(b, out):
    """把 1.1 倍行高縮成 Noto 等高的倍數再轉 PDF，分頁才接近 Word＋微軟正黑體"""
    f = os.path.join(out, 'preview.docx'); b.d.save(f); d = docx.Document(f)
    for s in d.element.body.iter(qn('w:spacing')):
        if s.get(qn('w:line')) and s.get(qn('w:lineRule'), 'auto') == 'auto':
            s.set(qn('w:line'), str(int(int(s.get(qn('w:line'))) * JH_LINE / NOTO_LINE)))
    d.save(f); return soffice(f, out)


def find_pages(pdf, toc):
    n = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout)[1])
    P = [re.sub(r'\s', '', subprocess.run(['pdftotext', '-layout', '-f', str(i), '-l', str(i), pdf, '-'], capture_output=True, text=True).stdout) for i in range(1, n + 1)]
    r, at = {}, 0
    for i, (_, t) in enumerate(toc):
        k = cn(i + 1) + '、' + re.sub(r'\s', '', plain(t))
        for j in range(at, n):
            if k in P[j] and '......' not in P[j]: r[i] = j + 1; at = j; break
    return r, n


def main():
    a = argparse.ArgumentParser(); a.add_argument('notes', nargs='?'); a.add_argument('out', nargs='?')
    a.add_argument('--template'); a.add_argument('--pdf'); a.add_argument('--no-pages', action='store_true'); a.add_argument('--list', action='store_true')
    o = a.parse_args()
    if o.list or not o.notes:
        for f in sorted(glob.glob(os.path.join(TPL, '*', 'profile.json'))):
            p = json.load(open(f, encoding='utf-8')); print(p['id'], '—', p['name'])
        return
    if not o.template: die('沒指定模板：先用 --list 看有哪些，問使用者要用哪一個')
    t = o.template if os.path.isdir(o.template) else os.path.join(TPL, o.template)
    if not os.path.exists(os.path.join(t, 'profile.json')): die('找不到模板：' + o.template)
    meta, blocks = parse(o.notes); base = os.path.dirname(os.path.abspath(o.notes))
    if not meta.get('章節'): die('@@META@@ 要有「章節」')
    pages, n = {}, None
    for step in range(1 if o.no_pages else 2):
        b = Builder(t, base); b.build(meta, blocks, pages)
        if o.no_pages: break
        with tempfile.TemporaryDirectory() as tmp:
            pdf = preview(b, tmp)
            if not pdf: print('⚠️ 沒有 LibreOffice，目錄頁碼先填 1'); break
            pages, n = find_pages(pdf, b.toc)
            if step and o.pdf: open(o.pdf, 'wb').write(open(pdf, 'rb').read())
    b.d.save(o.out)
    lost = [t for i, (_, t) in enumerate(b.toc) if n and i not in pages]
    print(f'✅ {o.out}：{len(b.toc)} 大節' + (f'，約 {n} 頁' if n else '') + (f'；⚠️ 找不到頁碼：{lost}' if lost else ''))


if __name__ == '__main__':
    main()
