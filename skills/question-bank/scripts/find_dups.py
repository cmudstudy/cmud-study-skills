#!/usr/bin/env python3
"""找可能是同一題的候選（只列候選，不改任何檔案）。

usage:
  python3 find_dups.py <科目資料夾> [<更多科目資料夾>] [--new papers/新卷.json ...] [--min 0.55] [--json 輸出.json]

- 不給 --new：科目裡所有題目兩兩比對。
- 給 --new：只拿新卷的題目去比其他卷（加新考卷時用）。
- 相似度＝題幹與選項的字元 2-gram 重疊（不分大小寫、忽略標點與空白），0–1。
- 「正解內容」欄：兩題正解選項的文字是否相同（判定同一題的關鍵，見 transcription-rules.md 第七節）。
  選項換了順序、正解字母不同但文字相同，仍會顯示「相同」。

輸出依相似度由高到低。判定是同一題後，兩題的 same 互相寫上對方的 id。
已經互列在 same 的配對不再列出。
"""
import glob, json, os, re, sys

PUNCT = re.compile(r'[\s\W_]+', re.UNICODE)


def norm(s):
    return PUNCT.sub('', (s or '').lower())


def grams(s):
    s = norm(s)
    return {s[i:i + 2] for i in range(len(s) - 1)} if len(s) > 1 else {s}


def sim(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def correct_text(q):
    if q.get('type') != 'mc':
        return None
    o = q.get('o', [])
    return frozenset(norm(o['ABCDE'.index(x)]) for x in q.get('a', []) if 'ABCDE'.index(x) < len(o))


def load_subject(d):
    out = []
    for f in sorted(glob.glob(os.path.join(d, 'papers', '*.json'))):
        data = json.load(open(f, encoding='utf-8'))
        for q in data.get('questions', []):
            q = dict(q)
            q['_file'] = os.path.relpath(f)
            out.append(q)
    return out


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        sys.exit(2)
    mn, out_json, new = 0.55, None, []
    if '--min' in a:
        i = a.index('--min'); mn = float(a[i + 1]); del a[i:i + 2]
    if '--json' in a:
        i = a.index('--json'); out_json = a[i + 1]; del a[i:i + 2]
    if '--new' in a:
        i = a.index('--new'); new = a[i + 1:]; a = a[:i]
    qs = []
    for d in a:
        qs += load_subject(d)
    newids = set()
    for f in new:
        data = json.load(open(f, encoding='utf-8'))
        for q in data.get('questions', []):
            newids.add(q['id'])
            if not any(x['id'] == q['id'] for x in qs):
                q = dict(q); q['_file'] = os.path.relpath(f); qs.append(q)
    feats = []
    for q in qs:
        text = q.get('q', '') + ' ' + ' '.join(sorted(q.get('o', []) or []))
        feats.append((grams(q.get('q', '')), grams(text)))
    pairs = []
    for i in range(len(qs)):
        for j in range(i + 1, len(qs)):
            x, y = qs[i], qs[j]
            if newids and not ((x['id'] in newids) ^ (y['id'] in newids)):
                continue
            if x['id'].split('-')[0] == y['id'].split('-')[0]:
                continue  # 同一份卷
            if y['id'] in (x.get('same') or []):
                continue
            if x.get('type') != y.get('type'):
                continue
            s = max(sim(feats[i][0], feats[j][0]), sim(feats[i][1], feats[j][1]))
            if s < mn:
                continue
            cx, cy = correct_text(x), correct_text(y)
            if cx is None:
                same_ans = '非選題'
            elif not cx or not cy:
                same_ans = '有一題沒答案'
            else:
                same_ans = '相同' if cx == cy else '不同'
            pairs.append((round(s, 3), x['id'], y['id'], same_ans, x.get('q', '')[:60], y.get('q', '')[:60]))
    pairs.sort(key=lambda p: -p[0])
    if out_json:
        json.dump([dict(zip(['score', 'a', 'b', 'answer', 'qa', 'qb'], p)) for p in pairs],
                  open(out_json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('| 相似度 | 題目 A | 題目 B | 正解內容 | A 題幹 | B 題幹 |')
    print('|---|---|---|---|---|---|')
    for p in pairs:
        print('| %.2f | %s | %s | %s | %s | %s |' % (p[0], p[1], p[2], p[3],
                                                    p[4].replace('|', '/'), p[5].replace('|', '/')))
    print('\n共 %d 組候選（門檻 %.2f）。正解內容「相同」的優先確認；「不同」多半是新題（轉錄規則 第 21 條）。' % (len(pairs), mn))


if __name__ == '__main__':
    main()
