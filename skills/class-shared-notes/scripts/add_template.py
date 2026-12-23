#!/usr/bin/env python3
"""把一份共筆模板（.docx）收進模板資料夾：清空內文、去掉個人資料與示範圖，並量出版面寫成 profile.json 草稿。

usage: python3 add_template.py 模板.docx --id cmu-dent --name "牙醫系通用版" [--out assets/templates]

產出 <out>/<id>/template.docx（空白，保留頁面設定、編號、頁尾與樣式）與 profile.json。
同時把模板裡的文字印出來：照它人工確認 profile.json，並把寫法規定整理成同資料夾的 guide.md。
只需要 python-docx。"""
import argparse, collections, json, os, re, shutil, sys, tempfile, zipfile
import docx
from docx.oxml.ns import qn


def pt(v, d=0.0):
    return round(int(v) / 20, 2) if v is not None else d


def measure(d):
    body = d.element.body
    sizes, fonts, lines, snap, ids = [collections.Counter() for _ in range(5)]
    h1, title = None, None
    for p in d.paragraphs:
        pr = p._p.pPr
        r = next((x for x in p.runs if x.text.strip()), None)
        if r is None:
            continue
        sz = r.font.size.pt if r.font.size else None
        rf = r._r.rPr.find(qn('w:rFonts')) if r._r.rPr is not None else None
        if rf is not None and rf.get(qn('w:eastAsia')):
            fonts[rf.get(qn('w:eastAsia'))] += len(p.text)
        sp = pr.find(qn('w:spacing')) if pr is not None else None
        if sp is not None and sp.get(qn('w:line')):
            lines[(sp.get(qn('w:lineRule')) or 'auto', int(sp.get(qn('w:line'))))] += 1
        sg = pr.find(qn('w:snapToGrid')) if pr is not None else None
        snap[sg is not None and sg.get(qn('w:val')) in ('0', 'false')] += 1
        np = pr.numPr if pr is not None else None
        if np is not None and np.numId is not None:
            ids[np.numId.val] += 1
            if np.ilvl is not None and np.ilvl.val == 0 and h1 is None:
                h1 = (sz, bool(r.font.bold))
            elif np.ilvl is not None and np.ilvl.val > 0:
                sizes[sz] += len(p.text)
        elif title is None:
            title = (sz, bool(r.font.bold))
    st = d.styles['Normal'].font.size
    base = st.pt if st else 12
    body_sz = next((s for s, _ in sizes.most_common() if s), None) if sizes and sizes.most_common(1)[0][0] else base
    rule, val = lines.most_common(1)[0][0] if lines else ('auto', 264)
    cell = collections.Counter(r.font.size.pt for t in d.tables for row in t.rows for c in row.cells
                               for p in c.paragraphs for r in p.runs if r.font.size)
    tind = body.find('.//' + qn('w:tblInd'))
    box = collections.Counter(int(s.get(qn('w:val'))) / 2 for x in body.iter(qn('w:txbxContent')) for s in x.iter(qn('w:sz')))
    return dict(font=fonts.most_common(1)[0][0] if fonts else '微軟正黑體',
                size=dict(title=(title or (18, 1))[0] or base, info=10, h1=(h1 or (14, 1))[0] or base, body=body_sz or base,
                          table=cell.most_common(1)[0][0] if cell else 10, box=box.most_common(1)[0][0] if box else 11),
                line=round(val / 240, 3) if rule == 'auto' else {'rule': rule, 'pt': val / 20},
                snap_to_grid=not snap.most_common(1)[0][0] if snap else True,
                num_id=ids.most_common(1)[0][0] if ids else None, table_indent=pt(tind.get(qn('w:w'))) if tind is not None else 0)


def blank(src, dst):
    d = docx.Document(src)
    body = d.element.body
    for e in list(body):
        if e.tag != qn('w:sectPr'):
            body.remove(e)
    c = d.core_properties
    for k in ('author', 'last_modified_by', 'comments', 'title', 'subject', 'keywords', 'category'):
        setattr(c, k, '')
    for rid, rel in list(d.part.rels.items()):
        if rel.reltype.endswith(('/image', '/customXml', '/hyperlink')):
            del d.part.rels[rid]
    s = d.settings.element
    for t in ('w:rsids', 'w:attachedTemplate'):
        for e in s.findall(qn(t)):
            s.remove(e)
    d.save(dst)
    # docProps/app.xml 可能有公司名稱：清掉
    tmp = dst + '.tmp'
    with zipfile.ZipFile(dst) as a, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as b:
        for i in a.infolist():
            x = a.read(i.filename)
            if i.filename == 'docProps/app.xml':
                x = re.sub(rb'<(Company|Manager)>.*?</\1>', rb'', x)
            b.writestr(i.filename, x)
    os.replace(tmp, dst)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('src'); a.add_argument('--id', required=True); a.add_argument('--name', required=True)
    a.add_argument('--out', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'templates'))
    o = a.parse_args()
    if not re.fullmatch(r'[a-z0-9-]+', o.id):
        sys.exit('--id 只用小寫英文、數字與 -')
    to = os.path.join(o.out, o.id); os.makedirs(to, exist_ok=True)
    d = docx.Document(o.src)
    prof = dict(id=o.id, name=o.name, **measure(d))
    prof.update(h1_bold=True, max_level=7, cover=True, toc=True, front_page='重要考點與考試',
                box={'solid_pt': 1, 'dash_pt': 0.75}, marks={'supp': '【補充】', 'must': '【必考!】', 'skip': '（不會考）'})
    blank(o.src, os.path.join(to, 'template.docx'))
    f = os.path.join(to, 'profile.json')
    if os.path.exists(f):
        f = os.path.join(to, 'profile.new.json'); print('已有 profile.json，不覆蓋，新的寫到 profile.new.json')
    json.dump(prof, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print(json.dumps(prof, ensure_ascii=False, indent=2)); print('\n--- 模板內文（整理成 guide.md）---')
    for p in d.paragraphs:
        if p.text.strip(): print(p.text)
    seen = set()
    for x in d.element.body.iter(qn('w:txbxContent')):
        s = ''.join(t.text or '' for t in x.iter(qn('w:t')))
        if s and s not in seen: seen.add(s); print('〔文字方塊〕' + s)


if __name__ == '__main__':
    main()
