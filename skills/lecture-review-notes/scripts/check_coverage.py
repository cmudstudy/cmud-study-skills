#!/usr/bin/env python3
"""逐頁覆蓋檢查：notes.md 的「出處」有沒有涵蓋講義每一頁。
用法: python3 check_coverage.py notes.md L06-1=in/L06-1.pdf L06-2=in/L06-2.pdf ... [--skip L06-1:1,2,83]
出處寫法：*出處：L06-1 p5–8、p12；L06-2 p3*（同一講義可連寫多段頁碼）
"""
import argparse, re, subprocess

ap = argparse.ArgumentParser()
ap.add_argument("md")
ap.add_argument("pdfs", nargs="+")
ap.add_argument("--skip", action="append", default=[])
a = ap.parse_args()
md = open(a.md, encoding="utf-8").read()
covered = {}
for line in re.findall(r"出處[:：]([^\n*]*)", md):
    cur = None
    for tok in re.finditer(r"(L\d+(?:-\d+)?)|p\.?\s*(\d+)(?:\s*[–\-~～]\s*(\d+))?", line):
        if tok.group(1):
            cur = tok.group(1)
        elif cur:
            lo = int(tok.group(2))
            hi = int(tok.group(3) or lo)
            covered.setdefault(cur, set()).update(range(lo, hi + 1))
skip = {}
for s in a.skip:
    k, v = s.split(":")
    skip.setdefault(k, set()).update(int(x) for x in v.split(","))
bad = False
for spec in a.pdfs:
    key, pdf = spec.split("=", 1)
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True, check=True).stdout).group(1))
    miss = sorted(set(range(1, n + 1)) - covered.get(key, set()) - skip.get(key, set()))
    bad |= bool(miss)
    print(f"{key}: {n} 頁，漏 {len(miss)} 頁 {miss}")
print("全部頁面都有對應內容" if not bad else "有漏頁：補內容，或確認是封面／大綱頁／空白頁後加進 --skip")
