#!/usr/bin/env python3
"""章節題目對照表（章節題目對照.md）的讀、寫、檢查。題庫不標章節，章節只記在這張表。

一科一學期一張表：依那學期的講義與大綱，把題庫題目分到各章。做網站、寫詳解、篩題都讀這張表，不必重新判斷。
講義換了就另做一張新學期的表，題庫不用動。

usage:
  建表或更新（同一題以這次的為準，表裡其他題目保留）：
    python3 chapter_map.py build <分配.json> <章節題目對照.md> [--key 科目代號] [--name 科目名] [--sem 1151] [--from "1151 上課講義"]
    分配.json：{"chapters": {"L01": "緒論"}, "map": {"1141MD-1": ["L01"], "1141MD-2": ["L03", "L01"]},
               "out": {"1141MD-9": "考點今年沒教"}}
    map 的第一個代號是主要章節，後面是也考到的章節。

  檢查（題目是不是都在題庫裡、哪些題目還沒分章）：
    python3 chapter_map.py check <章節題目對照.md> <科目資料夾>... [--papers 1141MD,1132MD]

表的格式（人看得懂，程式也讀得回來；可以直接手改）：
  # 章節題目對照：藥理學B1（1151）
  - 科目代號：pharm-b1
  - 依據：1151 上課講義
  - 最後更新：2026-12-23

  ## L03 Pharmacokinetics(藥物動力學)
  - 1141MD：5、12、E1
  - 1141MD（也考到）：20

  ## 範圍外
  - 1141MD-9：考點今年沒教

  「考卷代碼：題號」是主要章節在這章的題目；「（也考到）」是主要章節在別章、但也考到這章的題目。
"""
import collections, datetime, glob, json, os, re, sys

OUT = '範圍外'
RE_HEAD = re.compile(r'^##\s+(\S+)\s*(.*)$')
RE_LINE = re.compile(r'^-\s*([A-Za-z0-9]+)(（也考到）)?\s*[：:]\s*(.*)$')
RE_OUT = re.compile(r'^-\s*([A-Za-z0-9]+-E?\d+[a-z]?)\s*[：:]\s*(.*)$')
RE_META = re.compile(r'^-\s*(科目代號|依據|最後更新)\s*[：:]\s*(.*)$')
RE_TITLE = re.compile(r'^#\s+章節題目對照[：:]\s*(.*?)(?:（(\w+)）)?\s*$')
RE_NO = re.compile(r'^E?\d+[a-z]?$')


def new_map(key='', name='', sem='', src=''):
    return {'key': key, 'name': name, 'sem': sem, 'from': src, 'chapters': {}, 'map': {}, 'out': {}}


def load_map(path):
    """讀回 {'chapters': {代號: 名稱}, 'map': {題目 id: [主要, 也考到…]}, 'out': {題目 id: 原因}, …}；格式錯就停下。"""
    m, errs = new_map(), []
    main, also, cur = {}, collections.defaultdict(list), None
    for n, line in enumerate(open(path, encoding='utf-8-sig').read().split('\n'), 1):
        s = line.strip()
        t = RE_TITLE.match(s)
        if t:
            m['name'], m['sem'] = t.group(1), t.group(2) or ''
            continue
        h = RE_HEAD.match(s)
        if h:
            cur = h.group(1)
            if cur != OUT:
                if cur in m['chapters']:
                    errs.append('第 %d 行：章節 %s 重複' % (n, cur))
                m['chapters'][cur] = h.group(2).strip()
            continue
        if cur is None:
            g = RE_META.match(s)
            if g:
                m[{'科目代號': 'key', '依據': 'from', '最後更新': 'updated'}[g.group(1)]] = g.group(2).strip()
            continue
        if not s.startswith('-'):
            continue
        if cur == OUT:
            g = RE_OUT.match(s)
            if not g:
                errs.append('第 %d 行：範圍外要寫「- 題目ID：原因」' % n)
            else:
                m['out'][g.group(1)] = g.group(2).strip()
            continue
        g = RE_LINE.match(s)
        if not g:
            errs.append('第 %d 行：看不懂，要寫「- 考卷代碼：題號、題號」' % n)
            continue
        for no in [x for x in re.split(r'[、,，\s]+', g.group(3)) if x]:
            if not RE_NO.match(no):
                errs.append('第 %d 行：題號 %r 不對' % (n, no))
                continue
            qid = '%s-%s' % (g.group(1), no)
            if g.group(2):
                also[qid].append(cur)
            elif qid in main:
                errs.append('第 %d 行：%s 已經列在 %s 的主要題目' % (n, qid, main[qid]))
            else:
                main[qid] = cur
    for qid in also:
        if qid not in main:
            errs.append('%s 只有「也考到」，沒有主要章節' % qid)
    for qid in m['out']:
        if qid in main:
            errs.append('%s 同時在 %s 和範圍外' % (qid, main[qid]))
    if errs:
        sys.exit('❌ %s 格式有錯：\n  %s' % (path, '\n  '.join(errs)))
    m['map'] = {q: [c] + [x for x in also.get(q, []) if x != c] for q, c in main.items()}
    return m


def id_key(qid):
    code, _, no = qid.partition('-')
    g = re.match(r'(E?)(\d+)([a-z]?)', no)
    return (code.startswith('N'), code, bool(g.group(1)), int(g.group(2)), g.group(3)) if g else (True, code, True, 0, no)


def save_map(path, m):
    order = sorted(m['chapters'])
    main, also = collections.defaultdict(list), collections.defaultdict(list)
    for qid, chs in m['map'].items():
        for i, c in enumerate(chs):
            if c not in m['chapters']:
                sys.exit('❌ %s 的章節 %s 不在章節表裡' % (qid, c))
            (also if i else main)[c].append(qid)

    def lines(ids, tag=''):
        by = collections.OrderedDict()
        for q in sorted(ids, key=id_key):
            code, _, no = q.partition('-')
            by.setdefault(code, []).append(no)
        return ['- %s%s：%s' % (c, tag, '、'.join(v)) for c, v in by.items()]

    t = ['# 章節題目對照：%s%s' % (m.get('name', ''), '（%s）' % m['sem'] if m.get('sem') else ''), '',
         '- 科目代號：%s' % m.get('key', ''), '- 依據：%s' % m.get('from', ''),
         '- 最後更新：%s' % datetime.date.today().isoformat(), '',
         '題庫本身不標章節，章節只記在這裡。「考卷代碼：題號」是主要考這章的題目；「（也考到）」是主要在別章、也考到這章的題目。', '']
    for c in order:
        t += ['## %s %s' % (c, m['chapters'][c])] + (lines(main[c]) + lines(also[c], '（也考到）') or ['（沒有題目）']) + ['']
    if m['out']:
        t += ['## ' + OUT] + ['- %s：%s' % (q, m['out'][q]) for q in sorted(m['out'], key=id_key)] + ['']
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(t).rstrip('\n') + '\n')


def merge(m, chapters, assign, out):
    """把這次的分配併進 m：同一題以這次的為準。"""
    m['chapters'].update({k: v for k, v in (chapters or {}).items() if v or k not in m['chapters']})
    for q, chs in (assign or {}).items():
        m['out'].pop(q, None)
        m['map'].pop(q, None)
        if chs:
            m['map'][q] = list(dict.fromkeys(chs))
    for q, why in (out or {}).items():
        m['map'].pop(q, None)
        m['out'][q] = ' '.join((why or '').split()) or '考點今年沒教'
    return m


def bank_ids(dirs):
    ids = {}
    for d in dirs:
        for f in sorted(glob.glob(os.path.join(d, 'papers', '*.json'))):
            P = json.load(open(f, encoding='utf-8'))
            for q in P['questions']:
                ids[q['id']] = P['paper']['code']
    return ids


def opt(a, k, default=None):
    if k in a:
        i = a.index(k); v = a[i + 1]; del a[i:i + 2]; return v
    return default


def main():
    a = sys.argv[1:]
    if len(a) < 3 or a[0] not in ('build', 'check'):
        print(__doc__)
        sys.exit(2)
    if a[0] == 'build':
        o = {k: opt(a, '--' + k) for k in ('key', 'name', 'sem', 'from')}
        D = json.load(open(a[1], encoding='utf-8'))
        m = load_map(a[2]) if os.path.exists(a[2]) else new_map()
        m.update({k: v for k, v in o.items() if v})
        save_map(a[2], merge(m, D.get('chapters'), D.get('map'), D.get('out')))
        m = load_map(a[2])
        print('✅ %s：%d 章、%d 題、範圍外 %d 題' % (a[2], len(m['chapters']), len(m['map']), len(m['out'])))
        return
    papers = set(x for x in opt(a, '--papers', '').split(',') if x)
    m, ids = load_map(a[1]), bank_ids(a[2:])
    known = set(m['map']) | set(m['out'])
    lost = sorted(known - set(ids), key=id_key)
    seen = {ids[q] for q in known if q in ids}
    todo = collections.Counter(c for q, c in ids.items() if q not in known and (c in papers if papers else c in seen))
    print('%d 章、%d 題、範圍外 %d 題' % (len(m['chapters']), len(m['map']), len(m['out'])))
    if todo:
        print('⚠️ 還沒分章：' + '、'.join('%s %d 題' % x for x in sorted(todo.items())))
    if lost:
        sys.exit('❌ 題庫裡找不到（代碼改過名、或沒給到那個科目資料夾）：' + '、'.join(lost))
    print('✅ 表裡的題目都在題庫裡')


if __name__ == '__main__':
    main()
