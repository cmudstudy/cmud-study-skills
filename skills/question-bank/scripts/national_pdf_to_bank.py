#!/usr/bin/env python3
"""考選部國考試題 PDF（有文字層、卷末附標準答案）→ 題庫考卷 JSON（question-bank/1）。

usage:
  python3 national_pdf_to_bank.py <試題.pdf> <題庫>/國考/<類別> --subject <類別代號> --paper <卷序一碼>
      [--code <考卷代碼>] [--title <標題>] [--dept <系名>] [--date YYYY-MM-DD] [--dry]

例：python3 national_pdf_to_bank.py 115-1_牙醫學(一)_國考.pdf 題庫/國考/牙醫一 --subject 牙醫一 --paper 1 --dept 牙醫系

只適用考選部的選擇題試題 PDF：卷首有「代號」「類科名稱」，卷末有「標準答案」表與「備註」更正。
校內考卷、掃描檔（沒有文字層）、申論題不適用：程式會停下來，請改走 SKILL.md 的一般轉錄流程。

讀什麼、寫什麼：
- 年度與次別、標題從卷首「考試名稱」「類科名稱」「科目名稱」推（推不出來時用 --code、--title 指定）。
  考卷代碼預設 N<系別字母><年三碼><次一碼><--paper>，系別字母依類科名稱：牙醫師 D、中醫師 C、醫師 M（推不出來用 D）。
- 題號、題幹、選項 A～E、題組（「依序回答下列 N 題」）、附圖（連同標註渲染成 JPEG，切條圖拼回一張）、
  圖片選項（合成一張「選項圖」，選項寫「見圖 A」）、「承上題」沿用上一題附圖。
- 答案照卷末標準答案；「備註」的更正（一律給分、答 X 或 Y 均給分）寫進 a，原文寫進 note。
- 字型問題：圈號被編成西里爾字母（ћќѝў…→①②③④…）、相容漢字（NFC）、康熙部首字形（⽤⼀⼝…→用一口…）、
  PDF 重疊輸出的重複字都會修正；題組小題前的「1.」「2.」小題號會去掉。
- 不會做的事：改錯字（typo）、還原上標（Ca2+ 會變 Ca 2+）、標章節。這些照 SKILL.md 處理。
最後印出「待確認」，逐條看過再推。

需要：pip install pymupdf pillow；系統要有 pdftotext（poppler-utils）。
"""
import sys, re, json, os, unicodedata, subprocess, io, argparse, datetime, shutil
try:
    import pymupdf
except ImportError:
    sys.exit("缺少 pymupdf：pip install pymupdf")
from PIL import Image

FIX = {"ћ": "①", "ќ": "②", "ѝ": "③", "ў": "④", "џ": "⑤", "Ѡ": "⑥", "ѡ": "⑦",
       "\x88": "‡", "\xad": "-", "\xa0": " ", "　": " "}
RADICAL = {"⻑": "長", "⺠": "民", "⻝": "食", "⻘": "青", "⻤": "鬼", "⻄": "西", "⻆": "角", "⻩": "黃"}
CN = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8}


def clean(t):
    t = unicodedata.normalize("NFC", t)
    t = "".join(FIX.get(c, c) for c in t)
    # 康熙部首／部首補充字形（⽤⼀⼝⻑⺠…）換成一般漢字，搜尋與比對重複題才找得到
    t = "".join(RADICAL.get(c) or (unicodedata.normalize("NFKC", c) if 0x2F00 <= ord(c) <= 0x2FDF else c) for c in t)
    t = t.replace("ö ", "ö")
    return t


def is_wide(c):
    return unicodedata.east_asian_width(c) in ("W", "F") or c in "①②③④⑤⑥⑦⑧→"


def join(a, b):
    a = a.rstrip(); b = b.strip()
    if not a: return b
    if not b: return a
    if is_wide(a[-1]) or is_wide(b[0]) or a[-1] in "-/（(":
        return a + b
    return a + " " + b


def norm_space(t):
    return re.sub(r"[ \t]{2,}", " ", t).strip()


def rows_of(page, imgrects):
    """回傳這頁的文字列：[(y0,y1,x0,text)]，排除圖上標註文字。"""
    lines = []
    for b in page.get_text("dict")["blocks"]:
        if b["type"] != 0: continue
        for l in b["lines"]:
            t = "".join(s["text"] for s in l["spans"])
            if not t.strip(): continue
            r = pymupdf.Rect(l["bbox"])
            if any(ir.contains(r) or (ir & r).get_area() > 0.6 * r.get_area() for ir in imgrects):
                continue
            lines.append([r.y0, r.y1, r.x0, clean(t), r.x0, r.x1])
    lines.sort(key=lambda x: (x[0], x[2]))
    rows = []
    for l in lines:
        for row in rows:
            ov = min(row[1], l[1]) - max(row[0], l[0])
            if ov > 0.5 * min(row[1] - row[0], l[1] - l[0]):
                row[3].append(l); row[0] = min(row[0], l[0]); row[1] = max(row[1], l[1]); break
        else:
            rows.append([l[0], l[1], None, [l]])
    out = []
    for row in rows:
        ls = sorted(row[3], key=lambda x: x[2])
        txt = ""; prev_x1 = None
        for l in ls:
            seg = l[3].strip()
            if not txt: txt = seg
            elif l[4] < prev_x1 - 3:
                # 重疊的文字（PDF 重複輸出）：去掉重疊的字
                cw = (l[5] - l[4]) / max(1, len(l[3]))
                est = int(round((prev_x1 - l[4]) / cw)) if cw > 0 else 0
                base = txt.rstrip(); k = 0
                for kk in range(min(len(seg), est + 3), 0, -1):
                    if base.endswith(seg[:kk]): k = kk; break
                txt = base + seg[k:]
            elif l[4] - prev_x1 < 2.5: txt = txt.rstrip() + seg
            else: txt = txt + "  " + seg
            prev_x1 = l[5] if l[3].rstrip() == l[3] else l[5] - 3
        out.append((row[0], row[1], ls[0][2], txt))
    out.sort(key=lambda x: x[0])
    return out


def img_rects(page):
    rs = []
    for b in page.get_text("dict")["blocks"]:
        if b["type"] == 1:
            r = pymupdf.Rect(b["bbox"])
            if r.width > 8 and r.height > 0.2: rs.append(r)
    return [c for c in cluster(rs, gap=3) if c.width > 18 and c.height > 18]


def cluster(rects, gap=8):
    """相鄰的圖塊（切條的圖）合成一張。"""
    cl = [pymupdf.Rect(r) for r in rects]
    changed = True
    while changed:
        changed = False
        for i in range(len(cl)):
            for j in range(i + 1, len(cl)):
                g = pymupdf.Rect(cl[i].x0 - gap, cl[i].y0 - gap, cl[i].x1 + gap, cl[i].y1 + gap)
                if g.intersects(cl[j]):
                    cl[i] = pymupdf.Rect(min(cl[i].x0, cl[j].x0), min(cl[i].y0, cl[j].y0), max(cl[i].x1, cl[j].x1), max(cl[i].y1, cl[j].y1))
                    del cl[j]; changed = True; break
            if changed: break
    cl.sort(key=lambda r: (r.y0, r.x0))
    return cl


def parse_answers(pdf):
    t = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
    i0 = t.rfind("考試名稱")
    t2 = t[i0:] if i0 >= 0 else ""
    corrected = "更正" in t2
    ans = []
    for line in t2.splitlines():
        s = line.strip()
        if s.startswith("答案"):
            ans += re.findall(r"[ＡＢＣＤＥ＃#]", s)
    ans = [{"Ａ": "A", "Ｂ": "B", "Ｃ": "C", "Ｄ": "D", "Ｅ": "E"}.get(a, "#") for a in ans]
    m = re.search(r"備\s*註[：:](.*)", t2, re.S)
    remark = ""
    if m:
        remark = " ".join(x.strip() for x in m.group(1).splitlines() if x.strip() and not re.match(r"^(題號|答案|題序)", x.strip()))
        remark = re.sub(r"\s+", "", remark)
        # 只取「第…題…」的句子
        remark = "，".join(re.findall(r"第\d+題，?[^，。]*?給分", remark))
    fw = str.maketrans("ＡＢＣＤＥ", "ABCDE")
    corr = {}
    for s in re.findall(r"第\d+題，?[^，。]*?給分", remark):
        n = int(re.match(r"第(\d+)題", s).group(1))
        s2 = s.translate(fw).replace("，答", "答").replace("，一律", "一律")
        if "一律給分" in s2:
            corr[n] = ("ALL", s2)
        else:
            body = re.search(r"答(.*?)(?:者均)?給分", s2).group(1)
            letters = sorted(set(re.findall(r"[A-E]", body)))
            corr[n] = (letters, s2)
    return ans, corr, corrected, remark


GROUP_RE = re.compile(r"^(.*?(?:回答下列|回答以下|作答下列)\s*([0-9一二三四五六七八])\s*題\s*[。．.]?\s*[）)]?)(.*)$", re.S)


CNUM = {"一": "1", "二": "2", "三": "3", "四": "4"}


def fw_paren(t):
    return t.replace("(", "（").replace(")", "）")


def _dedup(v):
    """PDF 重疊輸出會讓字重複（牙醫師牙醫師牙醫師），收成一次。"""
    return re.sub(r"(.{2,}?)\1+", r"\1", v)


def read_header(doc):
    raw = re.sub(r"\s+", "", clean(doc[0].get_text()))
    rows = re.sub(r"\s+", "", "".join(r[3] for r in rows_of(doc[0], img_rects(doc[0]))))
    info = {}
    for h1 in (raw, rows):
        m = re.match(r"(\d{3})年第([一二三四1-4])次", h1)
        if m and "yr" not in info: info["yr"], info["times"] = m.group(1), CNUM.get(m.group(2), m.group(2))
        m = re.search(r"類科名稱[：:](.+?)科目名稱", h1)
        if m and "leik" not in info:
            v = _dedup(m.group(1))
            if "名稱" not in v and len(v) <= 20: info["leik"] = fw_paren(v)
        m = re.search(r"科目名稱[：:](.+?)(?:（包括|\(包括|考試時間)", h1)
        if m and "subj" not in info:
            v = _dedup(m.group(1))
            if "名稱" not in v and len(v) <= 30: info["subj"] = fw_paren(v)
    top = (raw + rows)[:200]
    if "專門職業及技" in top or "專技" in top:
        info["exam"] = "專技普考" if ("普通考試" in top or "專技普考" in top) else "專技高考"
    else:
        info["exam"] = "國考"
    return raw + rows, info


def nat_letter(text):
    """國考代碼的系別字母：牙醫師 D、中醫師 C、醫師 M；看不出系別用 U（NU，方便以後追蹤）。"""
    text = text or ""
    if "牙醫" in text:
        return "D"
    if "中醫" in text:
        return "C"
    if "醫師" in text:
        return "M"
    return "U"


def convert(pdf, folder, subject, paper=None, code=None, title=None, dept="", today=None, dry=False):
    fn = os.path.basename(pdf)
    today = today or datetime.date.today().isoformat()
    doc = pymupdf.open(pdf)
    warn = []
    h1, info = read_header(doc)
    if not ("代號" in h1 and "類科名稱" in h1) or not any("標準答案" in p.get_text() for p in doc):
        raise SystemExit(f"{fn}：不像考選部的國考試題 PDF（卷首要有「代號」「類科名稱」、卷末要有「標準答案」），"
                         "或沒有文字層（掃描檔）。請改走 SKILL.md 的一般轉錄流程。")
    m = re.match(r"(\d{3})-(\d)", fn)
    yr = info.get("yr") or (m.group(1) if m else None)
    times = info.get("times") or (m.group(2) if m else None)
    if not code:
        if not (yr and times and paper):
            raise SystemExit(f"{fn}：推不出考卷代碼（需要卷首年度次別與 --paper），請用 --code 指定")
        code = f"N{nat_letter(info.get('leik') or title or fn)}{yr}{times}{paper}"
    if not title:
        if not (yr and times and info.get("leik") and info.get("subj")):
            raise SystemExit(f"{fn}：卷首讀不到類科或科目名稱（字型問題），請用 --title 指定")
        title = f"{yr}年第{times}次{info['exam']}{info['leik']}{info['subj']}"
    subj = subject
    # 頁面
    pages = []
    for pi, p in enumerate(doc):
        if "標準答案" in p.get_text():
            continue
        irs = img_rects(p)
        pages.append((pi, p, irs, rows_of(p, irs)))
    # 串成一條列表
    stream = []
    for pi, p, irs, rows in pages:
        for r in rows:
            stream.append((pi, r[0], r[1], r[2], r[3]))
    # 找題號
    ax = sorted(r[3] for r in stream if re.match(r"^\s*[A-D][\.．]", r[4]))
    ax = ax[len(ax) // 2] if ax else 999
    starts = []
    exp = 1
    for i, (pi, y0, y1, x0, t) in enumerate(stream):
        mm = re.match(r"^\s*(\d{1,2})[\.．]", t)
        if mm and int(mm.group(1)) == exp and x0 <= ax - 3:
            starts.append(i); exp += 1
    nq = len(starts)
    qs = []; groups = {}
    imgdir = os.path.join(folder, "images", code)
    group_pending = None
    for qi, si in enumerate(starts):
        ei = starts[qi + 1] if qi + 1 < nq else len(stream)
        rows = stream[si:ei]
        no = qi + 1
        first = re.sub(r"^\s*" + str(no) + r"[\.．]\s*", "", rows[0][4])
        rr = [first] + [r[4] for r in rows[1:]]
        # 找選項
        letters = "ABCDE"
        opt_start = None
        for j, t in enumerate(rr):
            if j == 0 and False: continue
            if re.match(r"^\s*A[\.．]", t) and j >= 0:
                if j == 0:
                    continue
                opt_start = j; break
        if opt_start is None:
            # 選項可能和題幹在同一列
            for j, t in enumerate(rr):
                mm = re.search(r"\s{2,}A[\.．]", t)
                if mm:
                    rr = rr[:j] + [t[:mm.start()], t[mm.start():].strip()] + rr[j + 1:]
                    opt_start = j + 1; break
        stem_rows = rr[:opt_start] if opt_start is not None else rr
        opt_text = "\n".join(rr[opt_start:]) if opt_start is not None else ""
        stem = ""
        for t in stem_rows: stem = join(stem, t)
        stem = norm_space(stem)
        # 切選項
        opts = []
        def split_opts(strict):
            pos = []; cur = 0
            ng = r"(?! [a-z])" if strict else ""
            for L in letters:
                pat = re.compile(r"^A[\.．]" + ng) if L == "A" else (re.compile(r"(?:\n|\s{2,})E[\.．](?=\S)" + ng) if L == "E" else re.compile(r"(?:\n|\s)" + L + r"[\.．]" + ng))
                mm = pat.search(opt_text, cur)
                if not mm: break
                pos.append((L, mm.start(), mm.end())); cur = mm.end()
            return pos
        pos = split_opts(True)
        if len(pos) < 4: pos = split_opts(False)
        for j, (L, s0, p0) in enumerate(pos):
            p1 = len(opt_text) if j + 1 == len(pos) else pos[j + 1][1]
            seg = opt_text[p0:p1]
            o = ""
            for t in seg.split("\n"): o = join(o, t)
            opts.append(norm_space(o))
        # 去掉尾端多出的群組前導（不應發生）
        q = {"id": f"{code}-{no}", "no": str(no), "type": "mc", "q": stem, "o": opts, "a": [], "multi": False,
             "ansFrom": "national", "img": [], "group": None, "typo": [], "fill": [], "chapters": [],
             "mainChapter": None, "same": [], "flag": None, "note": "", "expl": None}
        if len(opts) < 4:
            warn.append(f"第{no}題只讀到 {len(opts)} 個選項")
        if any(not o for o in opts):
            warn.append(f"第{no}題有空白選項（可能是圖片選項）")
        # 題組
        gm = GROUP_RE.match(stem)
        if gm:
            cnt = gm.group(2); cnt = int(cnt) if cnt.isdigit() else CN[cnt]
            key = f"{no}-{no + cnt - 1}"
            gstem = norm_space(gm.group(1))
            sub = norm_space(gm.group(3))
            groups[key] = {"q": gstem, "o": [], "img": []}
            q["q"] = sub
            group_pending = (key, no + cnt - 1)
            if not sub: warn.append(f"第{no}題題組題幹後沒有小題敘述")
        if group_pending and no <= group_pending[1]:
            q["group"] = group_pending[0]
            # 題組小題前的「1.」「2.」小題號不留
            q["q"] = re.sub(r"^\d{1,2}\s*[.．]\s*", "", q["q"])
        # 圖：這題範圍內的圖塊
        spans = {}
        for (pi, y0, y1, x0, t) in rows:
            spans.setdefault(pi, [y0, y1]); spans[pi][0] = min(spans[pi][0], y0); spans[pi][1] = max(spans[pi][1], y1)
        # 範圍：本題第一列到下一題第一列（跨頁時整頁）
        sp_pi, sp_y = rows[0][0], rows[0][1] - 2
        if ei < len(stream): ep_pi, ep_y = stream[ei][0], stream[ei][1] - 2
        else: ep_pi, ep_y = 10 ** 6, 10 ** 6
        found = []
        for pi, p, irs, _ in pages:
            if pi < sp_pi or pi > ep_pi: continue
            sel = []
            for r in irs:
                cy = (r.y0 + r.y1) / 2
                if pi == sp_pi and cy < sp_y: continue
                if pi == ep_pi and cy >= ep_y: continue
                sel.append(r)
            for c in cluster(sel):
                found.append((pi, p, c, "stem"))
        # 圖片選項：選項文字全空 → 把選項區（標號＋圖）合成一張
        if opts and all(not o for o in opts) and opt_start is not None:
            q["o"] = [f"見圖 {L}" for L, _, _ in pos]
            orow = rows[opt_start]
            stemf, optf = [], {}
            for (pi, p, c, at) in found:
                if (pi, (c.y0 + c.y1) / 2) < (orow[0], orow[1]): stemf.append((pi, p, c, "stem"))
                else: optf.setdefault(pi, [p, pymupdf.Rect(c)]); optf[pi][1] |= c
            for (pi, y0, y1, x0, t) in rows[opt_start:]:
                pg = [pp for (ppi, pp, _, _) in pages if ppi == pi][0]
                optf.setdefault(pi, [pg, pymupdf.Rect(x0, y0, x0 + 20, y1)]); optf[pi][1] |= pymupdf.Rect(x0, y0, x0 + 20, y1)
            found = stemf + [(pi, v[0], v[1], "options") for pi, v in sorted(optf.items())]
        # 選項圖跨頁時合成一張
        parts = [f for f in found if f[3] == "stem"]
        oparts = [f for f in found if f[3] == "options"]
        items = [[x] for x in parts] + ([oparts] if oparts else [])
        for n_, grp in enumerate(items, 1):
            at = grp[0][3]
            fname = f"{no}-{n_}.jpg"
            if not dry:
                os.makedirs(imgdir, exist_ok=True)
                ims = []
                for (pi, p, c, _) in grp:
                    clip = pymupdf.Rect(c.x0 - 3, c.y0 - 3, c.x1 + 3, c.y1 + 3) & p.rect
                    zoom = min(1200 / clip.width, 3.0)
                    pix = p.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=clip)
                    ims.append(Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB"))
                W = min(1200, max(i.width for i in ims))
                ims = [i.resize((W, int(i.height * W / i.width))) if i.width > W else i for i in ims]
                im = Image.new("RGB", (W, sum(i.height for i in ims)), "white"); y = 0
                for i in ims: im.paste(i, (0, y)); y += i.height
                if im.height > 2400: im = im.resize((int(im.width * 2400 / im.height), 2400))
                im.save(os.path.join(imgdir, fname), "JPEG", quality=85)
            d_ = "選項圖（A～%s）" % "ABCDE"[len(q["o"]) - 1] if at == "options" else desc_for(stem if not gm else groups[q['group']]['q'] + q['q'])
            entry = {"file": f"{code}/{fname}", "at": at, "desc": d_, "how": "rendered"}
            if gm and q["group"] and at == "stem":
                groups[q["group"]]["img"].append(entry)
            else:
                q["img"].append(entry)
        if stem.startswith("承上題") and not q["img"] and qs and not q["group"]:
            prev = qs[-1]
            pimgs = prev["img"] or (groups[prev["group"]]["img"] if prev["group"] else [])
            if pimgs:
                q["img"] = [dict(i) for i in pimgs if i["at"] == "stem"]
                q["note"] = f"承上題，附圖同第{prev['no']}題"
        if re.search(r"(下圖|附圖|如圖|圖中|圖示|下列圖|右圖|左圖|上圖|圖片中|承上題)", stem + (groups[q['group']]['q'] if q['group'] else "")) and not q["img"] and not (q["group"] and groups[q["group"]]["img"]):
            warn.append(f"第{no}題題幹提到圖，但沒取到圖")
        qs.append(q)
    # 答案
    ans, corr, corrected, remark = parse_answers(pdf)
    if len(ans) != nq: warn.append(f"答案數 {len(ans)} 和題數 {nq} 不同")
    for q in qs:
        n = int(q["no"])
        a = ans[n - 1] if n - 1 < len(ans) else "#"
        if n in corr:
            L, s = corr[n]
            if L == "ALL":
                L = list("ABCDE"[:len(q["o"])])
            q["a"] = L
            q["note"] = f"考選部更正答案：{s}"
        elif a == "#":
            warn.append(f"第{n}題答案標＃但備註讀不到更正內容")
        else:
            q["a"] = [a]
    raw = max(len(ans), nq)
    paper_ = {"code": code, "kind": "national", "subject": subj, "title": title, "year": f"{yr}-{times}",
              "exam": "national", "dept": dept, "raw": raw, "sources": [fn],
              "answerFrom": ("考選部更正標準答案（附於試題 PDF 末頁）" if corrected else "考選部測驗式試題標準答案（附於試題 PDF 末頁）"),
              "inferred": [], "missing": {}, "note": "", "created": today, "updated": today}
    if nq < raw:
        warn.append(f"只讀到 {nq} 題（答案表有 {raw} 題），缺的題號記進 paper.missing")
        for n in range(nq + 1, raw + 1): paper_["missing"][f"{code}-{n}"] = "PDF 文字解析失敗，待補"
    out = {"schema": "question-bank/1", "paper": paper_, "groups": groups, "questions": qs}
    if not dry:
        pdir = os.path.join(folder, "papers"); os.makedirs(pdir, exist_ok=True)
        with open(os.path.join(pdir, code + ".json"), "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
    return code, out, warn


def desc_for(text):
    """依題幹關鍵字給圖一句粗略說明；要精確請再逐張改。"""
    t = text
    if re.search(r"環口|全景|panoramic", t): return "環口放射線影像"
    if re.search(r"CBCT|電腦斷層|computed tomography|CT", t): return "電腦斷層影像"
    if re.search(r"根尖片|咬翼|X ?光|放射線|radiograph", t): return "X光影像"
    if re.search(r"頭顱|測顱|cephalo", t): return "頭顱側位測量影像"
    if re.search(r"切片|組織學|顯微|HE染色|病理", t): return "組織病理切片影像"
    if re.search(r"口內|臨床照片|照片|口腔內|黏膜|病灶", t): return "臨床照片"
    if re.search(r"曲線|圖表|橫軸|縱軸|圖形", t): return "數據圖表"
    if re.search(r"器械|器具|儀器", t): return "器械圖"
    if re.search(r"結構式|分子|化學", t): return "化學結構圖"
    if re.search(r"標示|箭頭|編號|①|A、B", t): return "有標示的示意圖"
    return "題目附圖"


def main():
    ap = argparse.ArgumentParser(description="考選部國考試題 PDF → 題庫考卷 JSON")
    ap.add_argument("pdf")
    ap.add_argument("folder", help="題庫的類別資料夾，例 題庫/國考/牙醫一")
    ap.add_argument("--subject", required=True, help="類別代號（資料夾名），例 牙醫一")
    ap.add_argument("--paper", help="卷序一碼（考卷代碼最後一碼），例 1")
    ap.add_argument("--code", help="直接指定考卷代碼，例 ND11511")
    ap.add_argument("--title", help="直接指定考卷標題")
    ap.add_argument("--dept", default="", help="系名，例 牙醫系")
    ap.add_argument("--date", help="created／updated 日期，預設今天")
    ap.add_argument("--dry", action="store_true", help="只解析、不寫檔")
    a = ap.parse_args()
    if not shutil.which("pdftotext"):
        sys.exit("缺少 pdftotext：apt-get install poppler-utils")
    code, out, warn = convert(a.pdf, a.folder, a.subject, a.paper, a.code, a.title, a.dept, a.date, a.dry)
    nimg = sum(len(q["img"]) for q in out["questions"]) + sum(len(g["img"]) for g in out["groups"].values())
    ncorr = sum(1 for q in out["questions"] if q["note"].startswith("考選部更正"))
    print(f"{code}｜{out['paper']['title']}｜{len(out['questions'])} 題｜題組 {len(out['groups'])}｜圖 {nimg}｜更正答案 {ncorr} 題")
    if warn:
        print("待確認：")
        for i, w in enumerate(warn, 1): print(f"  {i}. {w}")


if __name__ == "__main__":
    main()
