#!/usr/bin/env python3
"""★ 小節標題檢查：小節（###）裡有 ★ 條目，標題就要加 ★；沒有就不加。

用法:
  python3 check_stars.py notes.md            # 只檢查，有錯回傳 1
  python3 check_stars.py notes.md --fix      # 自動補上／拿掉小節標題的 ★，寫回原檔
  python3 check_stars.py notes.md --pdf X.pdf  # 另外檢查 PDF 目錄與書籤看得到 ★

規則（見 SKILL.md「優先記號」）：
- 小節標題 `### ★ 2. …` 的 ★ 代表「這節裡有 ★ 必讀條目」，讓 Word／PDF 目錄找得到；
  條目、段落、表格列仍逐條標 ★☆。
- 小節標題不加 ☆。
- 不檢查「本節相關考古題」與最後一個大節（與往年共筆不同處及其他說明）。

★ 條目的認法：條目、段落、引文、表格儲存格開頭的 ★，或任何地方寫「★（根據）」。
"""
import argparse, re, sys

H2 = re.compile(r'^##\s+(?!#)')
H3 = re.compile(r'^###\s+(?!#)(.*)$')
STAR_ITEM = re.compile(r'(?:^\s*(?:[-*+]|\d+[.)])\s+|^\s*>\s*|^\s*|\|\s*)(?:\*\*)?★|★\s*[（(]')
SKIP_H3 = ('本節相關考古題',)


def scan(lines):
    """回傳 [(標題行號, 標題文字, 有★條目)]，不含考古題表與最後一個大節。"""
    h2_idx = [i for i, l in enumerate(lines) if H2.match(l)]
    last_h2 = h2_idx[-1] if len(h2_idx) > 1 else len(lines)
    out, cur, fence = [], None, False
    for i, l in enumerate(lines):
        if l.lstrip().startswith('```'):
            fence = not fence
            continue
        if fence:
            continue
        if i >= last_h2:
            break
        if H2.match(l):
            cur = None
            continue
        m = H3.match(l)
        if m:
            title = m.group(1).strip()
            bare = title.lstrip('★☆ ').strip()
            cur = None if bare.startswith(SKIP_H3) else [i, title, False]
            if cur:
                out.append(cur)
            continue
        if cur and STAR_ITEM.search(l):
            cur[2] = True
    return out


def check_pdf(pdf, want):
    try:
        from pypdf import PdfReader
    except ImportError:
        print('（沒有 pypdf，略過 PDF 檢查）')
        return True
    r = PdfReader(pdf)
    marks = []

    def walk(o):
        for x in o:
            if isinstance(x, list):
                walk(x)
            else:
                marks.append((x.title, r.get_destination_page_number(x)))
    walk(r.outline)
    ok = True
    bm = sum(1 for t, _ in marks if t.lstrip().startswith('★'))
    if bm != want:
        ok = False
        print(f'❌ PDF 書籤：標 ★ 的小節 {bm} 個，notes.md 應有 {want} 個')
    else:
        print(f'✅ PDF 書籤：標 ★ 的小節 {bm} 個')
    pages = [p for _, p in marks if p is not None and p > 0]
    first = min(pages) if pages else 4
    toc = ''.join((r.pages[i].extract_text() or '') for i in range(1, max(first, 2)))
    n = toc.count('★')
    if want and n < want:
        ok = False
        print(f'❌ 目錄（第 2～{first} 頁）只看到 {n} 個 ★，應有 {want} 個：重跑 build_docx.py 更新目錄')
    else:
        print(f'✅ 目錄（第 2～{first} 頁）看得到 {n} 個 ★')
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('md')
    ap.add_argument('--fix', action='store_true')
    ap.add_argument('--pdf')
    a = ap.parse_args()
    lines = open(a.md, encoding='utf-8').read().split('\n')
    secs = scan(lines)
    errs = []
    for i, title, has in secs:
        bare = title.lstrip('★☆ ').strip()
        want = ('★ ' + bare) if has else bare
        if title != want:
            why = '有 ★ 條目，標題要加 ★' if has else ('標題不加 ☆' if title.startswith('☆') else '沒有 ★ 條目，標題不加 ★')
            errs.append((i, title, want, why))
    for i, title, want, why in errs:
        print(f'{"已修正" if a.fix else "❌"} 第 {i + 1} 行「### {title}」：{why}')
        if a.fix:
            lines[i] = '### ' + want
    if a.fix and errs:
        open(a.md, 'w', encoding='utf-8').write('\n'.join(lines))
    want_n = sum(1 for s in secs if s[2])
    print(f'小節 {len(secs)} 個，有 ★ 條目的 {want_n} 個')
    ok = a.fix or not errs
    print('✅ 小節標題的 ★ 都正確' if not errs else ('已寫回 ' + a.md if a.fix else '有錯：加 --fix 自動修正'))
    if a.pdf:
        ok = check_pdf(a.pdf, want_n) and ok
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
