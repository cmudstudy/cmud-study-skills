#!/usr/bin/env python3
"""notes.md → Word（.docx，主要成品）→ LibreOffice 轉 A4 PDF。Word 與 PDF 是同一份排版。
SG（詳細解說講義）版型：
- 第 1 頁封面（@@COVER@@ 區塊）；第 2 頁起 Word 自動目錄（## 大節＋### 小節；「本節相關考古題」不進目錄）。
- LibreOffice 先填好目錄頁碼再存 .docx，再轉 PDF：目錄每列可點、PDF 書籤＝大節／小節。
- 每個 ## 大節換頁；標題接下一段；圖＋圖說＋判讀句＋出處同頁；表格列不斷開、表格整塊不跨頁；
  估計放得進一頁的小節整節不跨頁；頁尾「標題　頁碼 / 總頁數」。
- @@FIG:<檔名>|<圖說>@@；圖後面緊接的一般段落視為「判讀句」（灰色小字，跟圖綁在一起）。
- 整行斜體「*出處：...*」＝出處（小字靠右）。「> **老師說**／**老師強調**」＝老師說（淺底色、左邊線）。
用法: python3 build_docx.py notes.md "sg06_amalgam1_OD_1151_AI.docx" --pdf "sg06_amalgam1_OD_1151_AI.pdf" \
        --footer "sg06 Amalgam I (汞齊一)" [--color 1d4f8c] [--font "Noto Sans CJK TC"]
"""
import argparse, os, re, subprocess, tempfile, time
from pathlib import Path
from PIL import Image
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

FIG_W, FIG_H = 16.0, 12.0            # 圖最寬 16 cm、最高 12 cm
PAGE_H_CM = 29.7 - 1.8 * 2           # 可用版面高度
KEEP_LIMIT_CM = PAGE_H_CM * 0.85     # 小節估計高度低於這個就整節不跨頁


# ---------- 樣式 ----------
def set_font(style, font, size=None, color=None, bold=None, italic=None):
    style.font.name = font
    rpr = style.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.append(rf)
    for k in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(k), font)
    for k in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rf.get(qn(k)) is not None:
            del rf.attrib[qn(k)]
    if size:
        style.font.size = Pt(size)
    if color:
        style.font.color.rgb = RGBColor.from_string(color)
    if bold is not None:
        style.font.bold = bold
    if italic is not None:
        style.font.italic = italic


def ppr_border(style, side, color, sz=12, space=4):
    ppr = style.element.get_or_add_pPr()
    bdr = ppr.find(qn("w:pBdr"))
    if bdr is None:
        bdr = OxmlElement("w:pBdr")
        ppr.append(bdr)
    e = OxmlElement(f"w:{side}")
    for k, v in (("w:val", "single"), ("w:sz", str(sz)), ("w:space", str(space)), ("w:color", color)):
        e.set(qn(k), v)
    bdr.append(e)


def ppr_shade(style, fill):
    ppr = style.element.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    ppr.append(shd)


def outline_none(style):
    ppr = style.element.get_or_add_pPr()
    o = OxmlElement("w:outlineLvl")
    o.set(qn("w:val"), "9")
    ppr.append(o)


def make_reference(path, font, color):
    subprocess.run(["pandoc", "-o", str(path), "--print-default-data-file", "reference.docx"], check=True)
    d = Document(str(path))
    st = {s.name: s for s in d.styles}
    for name in ("Normal", "Body Text", "First Paragraph", "Compact", "Block Text", "Table",
                 "Image Caption", "Caption", "TOC Heading"):
        if name in st:
            set_font(st[name], font, size=10.5, color="1f1e1d")
    for name, size in (("Title", 26), ("Heading 1", 20), ("Heading 2", 15), ("Heading 3", 12)):
        if name in st:
            set_font(st[name], font, size=size, color=color, bold=True, italic=False)
            pf = st[name].paragraph_format
            pf.keep_with_next = True
            pf.space_before = Pt(0 if name == "Heading 2" else 12)
            pf.space_after = Pt(6 if name == "Heading 2" else 4)
    st["Heading 2"].paragraph_format.page_break_before = True
    ppr_border(st["Heading 2"], "bottom", "2F7BD6", sz=12, space=3)
    for name in ("Body Text", "First Paragraph", "Compact"):
        st[name].paragraph_format.space_after = Pt(4)
        st[name].paragraph_format.line_spacing = 1.3
    set_font(st["TOC Heading"], font, size=15, color=color, bold=True)

    def add(name, base="Body Text", **kw):
        s = d.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        s.base_style = st[base]
        st[name] = s
        set_font(s, font, **kw)
        return s.paragraph_format

    pf = add("封面科目", size=14, color=color)
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.space_before = Pt(170)
    pf = add("封面資訊", size=12)
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.space_after = Pt(6)
    pf = add("圖")
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.keep_with_next = True
    pf.space_before = Pt(6)
    pf.space_after = Pt(0)
    pf.line_spacing = 1.0
    pf = add("圖說", size=9, color="6b6862")
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.keep_with_next = True
    pf.space_after = Pt(2)
    pf = add("判讀", size=9.5, color="6b6862")
    pf.keep_with_next = True
    pf.space_after = Pt(2)
    pf = add("出處", size=8.5, color="6b6862", italic=True)
    pf.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    pf.space_before = Pt(2)
    pf.space_after = Pt(8)
    pf = add("老師說", size=10)
    pf.left_indent = Cm(0.4)
    pf.right_indent = Cm(0.2)
    ppr_shade(st["老師說"], "F4F6F9")
    ppr_border(st["老師說"], "left", "2F7BD6", sz=18, space=6)
    pf = add("考古題標題", size=12, color=color, bold=True)
    pf.keep_with_next = True
    pf.space_before = Pt(12)
    pf.space_after = Pt(4)
    outline_none(st["考古題標題"])
    if "Title" in st:
        st["Title"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        st["Title"].paragraph_format.space_after = Pt(30)
    for lvl, size, bold, ind in ((2, 10.5, True, 0), (3, 9.5, False, 0.8)):   # 目錄樣式：排緊
        try:
            s = d.styles[f"TOC {lvl}"]
        except KeyError:
            s = d.styles.add_style(f"TOC {lvl}", WD_STYLE_TYPE.PARAGRAPH)
            s.base_style = st["Normal"]
        set_font(s, font, size=size, bold=bold)
        s.paragraph_format.space_before = Pt(3 if lvl == 2 else 0)
        s.paragraph_format.space_after = Pt(0)
        s.paragraph_format.line_spacing = 1.15
        s.paragraph_format.left_indent = Cm(ind)
    sec = d.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    sec.top_margin = sec.bottom_margin = Cm(1.8)
    sec.left_margin = sec.right_margin = Cm(1.6)
    d.save(str(path))


# ---------- Markdown 前處理 ----------
def normalize(md):
    md = re.sub(r"^(@@FIG:.*@@|\*出處[:：].*\*)[ \t]*$", r"\n\1\n", md, flags=re.M)
    return re.sub(r"\n{3,}", "\n\n", md)


def fig_size(path):
    w, h = Image.open(path).size
    if FIG_W * h / w > FIG_H:
        return f"height={FIG_H}cm"
    return f"width={FIG_W}cm"


PLAIN = re.compile(r"^(?![#\-\*\|>@【\d]|\s)")   # 一般文字段落（圖後的判讀句）


def preprocess(md, base):
    md = normalize(md)
    md = re.sub(r"^## 目錄[ \t]*\n(?:[ \t]*\n|[ \t]*\d+\.[^\n]*\n)*", "", md, count=1, flags=re.M)
    md = re.sub(r"^### (本節相關考古題.*)$", r'::: {custom-style="考古題標題"}\n\1\n:::', md, flags=re.M)
    blocks = md.split("\n\n")
    out, i = [], 0
    while i < len(blocks):
        b = blocks[i]
        m = re.match(r"^@@FIG:(.*?)\|(.*?)@@\s*$", b.strip())
        if m:
            f = base / m.group(1)
            out.append(f'::: {{custom-style="圖"}}\n![]({f.as_posix()}){{{fig_size(f)}}}\n:::')
            out.append(f'::: {{custom-style="圖說"}}\n{m.group(2)}\n:::')
            if i + 1 < len(blocks) and PLAIN.match(blocks[i + 1]) and not blocks[i + 1].startswith("*出處"):
                out.append(f'::: {{custom-style="判讀"}}\n{blocks[i + 1]}\n:::')
                i += 1
        else:
            out.append(b)
        i += 1
    md = "\n\n".join(out)
    md = re.sub(r"^\*(出處[:：].*?)\*[ \t]*$", r'::: {custom-style="出處"}\n\1\n:::', md, flags=re.M)

    def teacher(m):
        body = re.sub(r"^> ?", "", m.group(0), flags=re.M)
        return f'::: {{custom-style="老師說"}}\n{body}\n:::\n'

    md = re.sub(r"(?:^> \*\*老師(?:說|強調)\*\*.*\n(?:^>.*\n)*)", teacher, md, flags=re.M)
    return md


PAGEBREAK = '```{=openxml}\n<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n```\n\n'
TOC_FIELD = ('```{=openxml}\n<w:p><w:pPr><w:pStyle w:val="TOCHeading"/></w:pPr><w:r><w:t>目錄</w:t></w:r></w:p>'
             '<w:p><w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r>'
             '<w:r><w:instrText xml:space="preserve"> TOC \\o "2-3" \\h \\z \\u </w:instrText></w:r>'
             '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>（開檔後按「更新目錄」）</w:t></w:r>'
             '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>\n```\n\n')


def cover_and_body(md_text, base):
    m = re.match(r"\A# (.+)\n", md_text)
    title = m.group(1).strip() if m else ""
    md = md_text[m.end():] if m else md_text
    cov = re.search(r"^@@COVER@@[ \t]*\n(.*?)\n@@END@@[ \t]*\n", md, flags=re.M | re.S)
    rows = []
    if cov:
        for line in cov.group(1).splitlines():
            kv = re.split(r"[:：]", line.strip(), maxsplit=1)
            if len(kv) == 2:
                rows.append((kv[0].strip(), kv[1].strip()))
        md = md.replace(cov.group(0), "")
    head = [f'::: {{custom-style="封面科目"}}\n{v}\n:::\n' for k, v in rows if k == "科目"]
    head.append(f'::: {{custom-style="Title"}}\n{title}\n:::\n')
    head += [f'::: {{custom-style="封面資訊"}}\n{k}：{v}\n:::\n' for k, v in rows if k != "科目"]
    head.append(PAGEBREAK + TOC_FIELD)
    return "\n".join(head) + "\n" + preprocess(md, base)


# ---------- 產出後處理 ----------
def add_footer(d, text):
    for sec in d.sections:
        p = sec.footer.paragraphs[0] if sec.footer.paragraphs else sec.footer.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        def run(t=None, field=None):
            r = p.add_run(t or "")
            r.font.size = Pt(8)
            r.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
            if field:
                for kind, val in (("begin", None), (None, f" {field} "), ("end", None)):
                    rr = p.add_run()
                    rr.font.size = Pt(8)
                    if kind:
                        e = OxmlElement("w:fldChar")
                        e.set(qn("w:fldCharType"), kind)
                    else:
                        e = OxmlElement("w:instrText")
                        e.set(qn("xml:space"), "preserve")
                        e.text = val
                    rr._r.append(e)

        run(f"{text}　" if text else "")
        run(field="PAGE")
        run(" / ")
        run(field="NUMPAGES")


def est_height(el, d):
    """粗估一個區塊的高度（cm）。"""
    tag = el.tag.split("}")[1]
    if tag == "tbl":
        rows = el.findall(qn("w:tr"))
        h = 0
        for tr in rows:
            cells = tr.findall(qn("w:tc"))
            longest = max((len("".join(t.text or "" for t in c.iter(qn("w:t")))) / max(1, 60 / max(1, len(cells)))
                           for c in cells), default=1)
            h += 0.75 * max(1, int(longest) + 1)
        return h + 0.4
    if el.findall(".//" + qn("w:drawing")):
        ext = el.find(".//" + qn("wp:extent"))
        return (int(ext.get("cy")) / 360000 if ext is not None else 10) + 0.4
    text = "".join(t.text or "" for t in el.iter(qn("w:t")))
    return 0.62 * max(1, -(-len(text) // 48)) + 0.15


def set_keep(el):
    tag = el.tag.split("}")[1]
    paras = el.iter(qn("w:p")) if tag == "tbl" else [el]
    for p in paras:
        ppr = p.find(qn("w:pPr"))
        if ppr is None:
            ppr = OxmlElement("w:pPr")
            p.insert(0, ppr)
        if ppr.find(qn("w:keepNext")) is None:
            k = OxmlElement("w:keepNext")
            ppr.insert(0, k)


def style_of(el, ids):
    ps = el.find(qn("w:pPr") + "/" + qn("w:pStyle")) if el.tag.endswith("}p") else None
    return ids.get(ps.get(qn("w:val")), "") if ps is not None else ""


def postprocess(path, footer=""):
    d = Document(str(path))
    add_footer(d, footer)
    for t in d.tables:
        tblPr = t._tbl.tblPr
        borders = OxmlElement("w:tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            e = OxmlElement(f"w:{side}")
            e.set(qn("w:val"), "single")
            e.set(qn("w:sz"), "4")
            e.set(qn("w:color"), "C9C5BD")
            borders.append(e)
        tblPr.append(borders)
        for i, row in enumerate(t.rows):
            trPr = row._tr.get_or_add_trPr()
            trPr.append(OxmlElement("w:cantSplit"))
            if i == 0:
                trPr.append(OxmlElement("w:tblHeader"))
            for c in row.cells:
                for p in c.paragraphs:
                    p.paragraph_format.keep_with_next = True
                    p.paragraph_format.space_after = Pt(1)
                    for r in p.runs:
                        r.font.size = Pt(9.5)
    ids = {s.style_id: s.name for s in d.styles}
    for el in list(d.element.body.iterchildren()):      # pandoc 留下的空段落（只有 pPr）會撐出空白、打斷同頁串接
        if el.tag == qn("w:p") and not any(c.tag != qn("w:pPr") for c in el):
            d.element.body.remove(el)
    body = [el for el in d.element.body.iterchildren() if el.tag in (qn("w:p"), qn("w:tbl"))]
    groups, cur = [], []                                # 小節整節不跨頁：以 Heading 3／考古題標題為界
    for el in body:
        name = style_of(el, ids)
        if name in ("Heading 2", "Heading 3", "考古題標題"):
            if cur:
                groups.append(cur)
            cur = [el]
        else:
            cur.append(el)
    if cur:
        groups.append(cur)
    for t in d.tables:                                  # 一頁放不下的表格：只保留列不斷開，不硬串成一整塊
        if est_height(t._tbl, d) > KEEP_LIMIT_CM:
            for row in t.rows[1:]:
                for c in row.cells:
                    for p in c.paragraphs:
                        p.paragraph_format.keep_with_next = None
    kept = 0
    for g in groups:
        if style_of(g[0], ids) not in ("Heading 3", "考古題標題"):
            continue
        if sum(est_height(e, d) for e in g) < KEEP_LIMIT_CM:
            for e in g[:-1]:
                set_keep(e)
            kept += 1
    s = d.settings.element
    uf = OxmlElement("w:updateFields")
    uf.set(qn("w:val"), "true")
    s.append(uf)
    d.save(str(path))
    return kept


# ---------- LibreOffice：更新目錄、存回 docx、轉 PDF ----------
def finalize(docx, pdf):
    import uno
    from com.sun.star.beans import PropertyValue

    def prop(n, v):
        p = PropertyValue()
        p.Name, p.Value = n, v
        return p

    port = 2002 + os.getpid() % 1000
    prof = tempfile.mkdtemp()
    proc = subprocess.Popen(["soffice", f"-env:UserInstallation=file://{prof}", "--headless", "--norestore",
                             "--nologo", f"--accept=socket,host=127.0.0.1,port={port};urp;"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        local = uno.getComponentContext()
        resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
        ctx = None
        for _ in range(120):
            try:
                ctx = resolver.resolve(f"uno:socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext")
                break
            except Exception:
                time.sleep(0.5)
        desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
        url = uno.systemPathToFileUrl(os.path.abspath(docx))
        doc = desktop.loadComponentFromURL(url, "_blank", 0, (prop("Hidden", True),))
        idx = doc.getDocumentIndexes()
        for _ in range(2):   # 跑兩次：第一次目錄長度改變會影響後面頁碼
            for i in range(idx.getCount()):
                idx.getByIndex(i).update()
            doc.refresh()
        doc.storeToURL(url, (prop("FilterName", "MS Word 2007 XML"),))
        if pdf:
            fd = uno.Any("[]com.sun.star.beans.PropertyValue", tuple([
                prop("ExportBookmarks", True), prop("ExportNotes", False),
                prop("UseTaggedPDF", True), prop("Quality", 90), prop("ReduceImageResolution", True),
                prop("MaxImageResolution", 220)]))
            doc.storeToURL(uno.systemPathToFileUrl(os.path.abspath(pdf)),
                           (prop("FilterName", "writer_pdf_Export"), prop("FilterData", fd)))
        n = idx.getCount()
        doc.close(True)
        return n
    finally:
        proc.terminate()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("md")
    ap.add_argument("out")
    ap.add_argument("--pdf", default="")
    ap.add_argument("--font", default="Noto Sans CJK TC")
    ap.add_argument("--color", default="1d4f8c")
    ap.add_argument("--footer", default="")
    a = ap.parse_args()
    md_path, out = Path(a.md).resolve(), Path(a.out)
    with tempfile.TemporaryDirectory() as td:
        ref = Path(td) / "ref.docx"
        make_reference(ref, a.font, a.color)
        src = Path(td) / "in.md"
        text = md_path.read_text(encoding="utf-8")
        src.write_text(cover_and_body(text, md_path.parent), encoding="utf-8")
        subprocess.run(["pandoc", str(src), "-f", "markdown+pipe_tables+raw_attribute", "-o", str(out),
                        "--reference-doc", str(ref), "--resource-path", str(md_path.parent)], check=True)
    kept = postprocess(out, a.footer)
    n = finalize(out, a.pdf)
    print(f"ok {out}（目錄 {n} 個，整節不跨頁的小節 {kept} 個）" + (f" → {a.pdf}" if a.pdf else ""))


if __name__ == "__main__":
    main()
