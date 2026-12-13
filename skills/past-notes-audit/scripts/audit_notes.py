#!/usr/bin/env python3
"""歷屆共筆可用性比對輔助腳本：批次掃描今年講義與歷屆共筆 PDF。

功能：
  1. 抽取每份 PDF 的頁數、文字字數（自動標記疑似純掃描無文字層檔案）。
  2. 從前 3 頁偵測授課教師姓名、抓取主要章節標題與最後一頁結尾摘要（揪出缺尾殘缺檔）。
  3. 計算每份歷屆共筆對各份今年講義的英文專業術語覆蓋率。
  4. 可選（--similarity）：計算跨屆共筆兩兩文字相似度，抓出直接沿用或併接舊版。

用法：
  python3 audit_notes.py --lectures <講義資料夾> --notes <共筆資料夾1> [共筆資料夾2 ...]
                         [--similarity] [--json-out report.json]

需要 PyMuPDF：pip install pymupdf --break-system-packages
"""
import argparse
import glob
import json
import os
import re
import sys
from difflib import SequenceMatcher

try:
    import pymupdf
except ImportError:
    sys.stderr.write("缺少 PyMuPDF，請先執行：pip install pymupdf --break-system-packages\n")
    sys.exit(1)

STOP_WORDS = {
    "with", "from", "that", "this", "have", "were", "been", "they", "their", "there",
    "which", "into", "more", "most", "than", "also", "such", "other", "some", "only",
    "when", "what", "where", "about", "after", "before", "between", "under", "over",
    "very", "many", "much", "each", "both", "does", "will", "would", "could", "should",
    "because", "through", "during", "without", "within", "often", "usually", "common",
    "commonly", "cause", "causes", "caused", "disease", "diseases", "syndrome", "system",
    "cells", "cell", "tissue", "normal", "acute", "chronic", "primary", "secondary",
    "clinical", "pathology", "robbins", "basic", "figure", "table", "page", "lecture",
    "slide", "type", "types", "form", "forms", "case", "cases", "patients", "patient",
    "years", "year", "high", "risk", "associated", "increase", "increased", "decrease",
    "decreased", "result", "results", "leads", "lead", "leading", "including", "include",
    "includes", "related", "change", "changes", "lesion", "lesions", "present", "presents",
    "feature", "features", "mechanism", "diagnosis", "treatment", "prognosis", "chapter",
}

TEACHER_RE = re.compile(r"(?:授課(?:教師|老師)|老師|教師|講師|主講)[：:\s]*([^\n\r]{2,20})")
HEADING_RE = re.compile(r"^(?:[一二三四五六七八九十\u2f00-\u2fd5]+、|Chapter\s*\d+|Part\s*\d+|\d+、)")


def extract_terms(text):
    words = set(re.findall(r"\b[A-Za-z][A-Za-z\-]{3,}\b", text.lower()))
    return words - STOP_WORDS


def analyze_pdf(path, is_note=True):
    doc = pymupdf.open(path)
    num_pages = len(doc)
    pages_text = [page.get_text("text") for page in doc]
    doc.close()

    full_text = "\n".join(pages_text)
    total_chars = len(full_text)
    avg_chars = total_chars / max(1, num_pages)
    likely_scan = num_pages > 0 and avg_chars < 30

    head_text = "\n".join(pages_text[:3])
    teachers = [t.strip() for t in TEACHER_RE.findall(head_text) if t.strip()]

    headings = []
    for idx, txt in enumerate(pages_text, 1):
        lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
        if not is_note:
            if lines and len(lines[0]) <= 80 and not lines[0].isdigit():
                headings.append(f"p.{idx}: {lines[0]}")
        else:
            for ln in lines:
                if HEADING_RE.match(ln) and len(ln) <= 65:
                    headings.append(f"p.{idx}: {ln}")

    first_preview = pages_text[0][:220].replace("\n", " | ") if pages_text else ""
    last_preview = pages_text[-1][:220].replace("\n", " | ") if pages_text else ""
    terms = extract_terms(full_text)

    return {
        "file": os.path.basename(path),
        "path": os.path.abspath(path),
        "pages": num_pages,
        "chars": total_chars,
        "likely_scan": likely_scan,
        "teachers": teachers[:3],
        "headings_count": len(headings),
        "headings_sample": headings[:20],
        "first_page_preview": first_preview,
        "last_page_preview": last_preview,
        "term_count": len(terms),
        "_terms": terms,
        "_head_sample": full_text[:8000],
    }


def collect_pdfs(target):
    if os.path.isfile(target) and target.lower().endswith(".pdf"):
        return [target]
    if os.path.isdir(target):
        return sorted(glob.glob(os.path.join(target, "*.pdf")))
    return []


def main():
    ap = argparse.ArgumentParser(description="比對今年講義與歷屆共筆 PDF 的教師、覆蓋率與殘缺情形")
    ap.add_argument("--lectures", nargs="+", required=True, help="今年講義 PDF 檔案或資料夾")
    ap.add_argument("--notes", nargs="+", required=True, help="歷屆共筆 PDF 檔案或資料夾（可多個）")
    ap.add_argument("--similarity", action="store_true", help="計算歷屆共筆彼此文字相似度（抓沿用／併接）")
    ap.add_argument("--sim-threshold", type=float, default=0.65, help="相似度回報門檻（預設 0.65）")
    ap.add_argument("--json-out", help="將完整分析結果輸出成 JSON 檔")
    args = ap.parse_args()

    lec_paths = []
    for src in args.lectures:
        lec_paths.extend(collect_pdfs(src))
    note_groups = []
    for src in args.notes:
        label = os.path.basename(os.path.normpath(src))
        for p in collect_pdfs(src):
            note_groups.append((label, p))

    if not lec_paths:
        sys.stderr.write("找不到今年講義 PDF。\n")
        sys.exit(1)
    if not note_groups:
        sys.stderr.write("找不到歷屆共筆 PDF。\n")
        sys.exit(1)

    lectures = [analyze_pdf(p, is_note=False) for p in lec_paths]
    all_lec_terms = set().union(*(item["_terms"] for item in lectures))

    print(f"=== 今年講義 ({len(lectures)} 份，合計 {len(all_lec_terms)} 個英文專業術語) ===")
    for item in lectures:
        scan_flag = " [⚠️疑似純掃描]" if item["likely_scan"] else ""
        print(f"  - {item['file']} | {item['pages']}p | {item['chars']} chars | {item['term_count']} terms{scan_flag}")

    notes = []
    print(f"\n=== 歷屆共筆 ({len(note_groups)} 份) ===")
    for group_label, path in note_groups:
        info = analyze_pdf(path, is_note=True)
        info["group"] = group_label
        nterms = info["_terms"]
        overall_cov = len(all_lec_terms & nterms) / max(1, len(all_lec_terms)) * 100
        per_lec = {}
        for lec in lectures:
            lt = lec["_terms"]
            per_lec[lec["file"]] = round(len(lt & nterms) / max(1, len(lt)) * 100, 1)
        info["overall_term_coverage_pct"] = round(overall_cov, 1)
        info["per_lecture_coverage_pct"] = per_lec
        notes.append(info)

        scan_flag = " [⚠️疑似純掃描]" if info["likely_scan"] else ""
        top_matches = sorted(per_lec.items(), key=lambda kv: kv[1], reverse=True)[:3]
        match_str = ", ".join(f"{k[:14]}:{v:.0f}%" for k, v in top_matches)
        t_str = "/".join(info["teachers"]) if info["teachers"] else "未偵測"
        print(
            f"  [{group_label}] {info['file']} | {info['pages']}p | 教師:{t_str} | "
            f"總覆蓋:{overall_cov:.1f}% | 最高對應: {match_str}{scan_flag}"
        )
        print(f"     結尾預覽: {info['last_page_preview'][:130]}")

    sim_pairs = []
    if args.similarity and len(notes) >= 2:
        print(f"\n=== 跨屆高度相似共筆（相似度 >= {args.sim_threshold * 100:.0f}%） ===")
        for i in range(len(notes)):
            for j in range(i + 1, len(notes)):
                a, b = notes[i], notes[j]
                if not a["_head_sample"].strip() or not b["_head_sample"].strip():
                    continue
                ratio = SequenceMatcher(None, a["_head_sample"], b["_head_sample"]).ratio()
                if ratio >= args.sim_threshold:
                    pair = {
                        "a": f"{a['group']}/{a['file']}",
                        "b": f"{b['group']}/{b['file']}",
                        "similarity_pct": round(ratio * 100, 1),
                    }
                    sim_pairs.append(pair)
                    print(f"  - {pair['a']}  <->  {pair['b']} : {pair['similarity_pct']}%")
        if not sim_pairs:
            print("  （無超過門檻之高度相似配對）")

    if args.json_out:
        def strip_private(d):
            return {k: v for k, v in d.items() if not k.startswith("_")}
        payload = {
            "lectures": [strip_private(x) for x in lectures],
            "notes": [strip_private(x) for x in notes],
            "similar_pairs": sim_pairs,
        }
        with open(args.json_out, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
        print(f"\n已輸出 JSON：{args.json_out}")


if __name__ == "__main__":
    main()
