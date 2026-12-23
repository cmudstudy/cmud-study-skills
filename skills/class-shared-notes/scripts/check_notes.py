#!/usr/bin/env python3
"""檢查共筆原稿（notes.md）的寫法。usage: python3 check_notes.py notes.md [--template cmu-dent]
❌ 要修（結束碼 1）；⚠️ 看一下是不是刻意的。"""
import argparse, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_notes import TPL, args_of, parse, plain

CJK = r'[\u3400-\u9fff]'


def texts(blocks):
    for k, a, buf in blocks:
        for t in buf or []:
            for c in (re.split(r'\||<br>', t) if k == 'TABLE' else [t]): yield c


def main():
    a = argparse.ArgumentParser(); a.add_argument('notes'); a.add_argument('--template', default='cmu-dent'); o = a.parse_args()
    d = o.template if os.path.isdir(o.template) else os.path.join(TPL, o.template)
    prof = json.load(open(os.path.join(d, 'profile.json'), encoding='utf-8'))
    meta, blocks = parse(o.notes); base = os.path.dirname(os.path.abspath(o.notes)); err, warn = [], []
    for k in ('科目', '章節', '授課日期', '授課教師'):
        if not meta.get(k): err.append(f'@@META@@ 缺「{k}」')
    for k in ('編輯', '組頭', '封面圖'):
        if not meta.get(k): warn.append(f'「{k}」還空著，Word 裡會留空位')
    if prof.get('front_page') and not any(b[0] == 'FRONT' for b in blocks): warn.append(f'沒有「{prof["front_page"]}」頁（@@FRONT@@）')
    last = 0
    for k, s, buf in blocks:
        if k == 'P' and s.isdigit():
            lv = int(s)
            if lv > last + 1: err.append(f'層級跳號：第 {last} 層後面直接到第 {lv} 層：{plain(buf[0])[:30]}')
            if lv > prof.get('max_level', 9): warn.append(f'用到第 {lv} 層，這個模板建議最多 {prof["max_level"]} 層：{plain(buf[0])[:30]}')
            last = lv
        if k in ('IMG', 'FLOAT', 'SIDE'):
            for x in s.split('|'):
                f = args_of(x)[0]
                if not f or not os.path.exists(os.path.join(base, f[0])): err.append('找不到圖片：' + (f[0] if f else s))
    for t in texts(blocks):
        p = plain(t)
        for x, y in (('[[', ']]'), ('{{', '}}')):
            if t.count(x) != t.count(y): err.append(f'{x}{y} 沒有成對：{t[:40]}')
        if t.count('**') % 2: err.append(f'** 沒有成對：{t[:40]}')
        if len(re.findall(r'(?<!:)//', t)) % 2: err.append(f'// 沒有成對：{t[:40]}')
        for m in re.findall(r'\(([^()]*)\)', p):
            if re.search(CJK, m): warn.append(f'補充中文的括號要用全形：({m[:24]})')
        for m in re.findall(r'（([^（）]*)）', p):
            if re.search('[A-Za-z]', m) and not re.search(CJK, m): warn.append(f'括英文字的括號要用半形：（{m[:24]}）')
        for m in re.findall(CJK + r'[,;:?!]', p): warn.append(f'中文後面的標點要用全形：{m}')
    for e in dict.fromkeys(err): print('❌', e)
    for w in dict.fromkeys(warn): print('⚠️', w)
    n = sum('【補充】' in t for t in texts(blocks))
    print(f'結果：{len(set(err))} 個錯誤、{len(set(warn))} 個提醒；大節 {sum(b[0] == "P" and b[1] == "1" for b in blocks)}、圖 {sum(len(b[1].split("|")) for b in blocks if b[0] in ("IMG", "FLOAT", "SIDE"))}、表 {sum(b[0] == "TABLE" for b in blocks)}、【補充】{n}')
    sys.exit(1 if err else 0)


if __name__ == '__main__':
    main()
