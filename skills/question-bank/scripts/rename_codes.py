#!/usr/bin/env python3
"""把題庫裡的考卷代碼改名（例 1151F → 1151FD、N11013 → ND11013），所有引用一起改。

usage:
  python3 rename_codes.py <科目資料夾> 舊代碼=新代碼 [舊代碼=新代碼 ...] [--dry-run]
  python3 rename_codes.py <題庫根目錄> --plan 改名表.json [--dry-run]

改名表.json 的格式：{"校內/od": {"1151F": "1151FD", "UNKF": "UNKFD"}, "國考/牙醫一": {"N11411": "ND11411"}}
（key 是相對題庫根目錄的科目資料夾）。

會改的地方：
  - papers/<舊>.json 改名成 papers/<新>.json，paper.code、每題 id、paper.missing 的 key 跟著改；
  - images/<舊>/ 改名成 images/<新>/，題目與題組 img 的 file 跟著改；
  - index.json 的 papers 清單，並在 index.json 的 aliases 記 {"舊代碼": "新代碼"}
    （已發布網站的作答紀錄用的是舊代碼，query_bank.py 寫回、--keep-ids 時靠它轉換）；
  - 整個題庫所有題目的 same（同一題互標）；
  - 同一科裡的文字欄位（note、flag、fill.by、expl.n、answerFrom…）提到的舊代碼。
改完請跑 validate_bank.py <題庫根目錄> --fix-index。
"""
import glob, json, os, re, shutil, sys


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def save(p, d):
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write('\n')


def sub_text(o, rx, mp, skip=()):
    """把字串裡的舊代碼換成新代碼（前後不能接英數）。"""
    if isinstance(o, dict):
        return {k: (v if k in skip else sub_text(v, rx, mp, skip)) for k, v in o.items()}
    if isinstance(o, list):
        return [sub_text(v, rx, mp, skip) for v in o]
    if isinstance(o, str) and rx is not None:
        return rx.sub(lambda m: mp[m.group(1)], o)
    return o


def code_rx(mp):
    if not mp:
        return None
    keys = sorted(mp, key=len, reverse=True)
    return re.compile(r'(?<![A-Za-z0-9])(%s)(?![A-Za-z0-9])' % '|'.join(map(re.escape, keys)))


def main():
    a = sys.argv[1:]
    dry = '--dry-run' in a
    a = [x for x in a if x != '--dry-run']
    plan = {}
    if '--plan' in a:
        i = a.index('--plan')
        pf = a[i + 1]
        del a[i:i + 2]
        if len(a) != 1:
            sys.exit(__doc__)
        root = os.path.abspath(a[0])
        for rel, mp in load(pf).items():
            plan[os.path.join(root, rel)] = mp
    else:
        if len(a) < 2:
            sys.exit(__doc__)
        subj = os.path.abspath(a[0])
        root = os.path.dirname(os.path.dirname(subj))
        plan[subj] = dict(x.split('=', 1) for x in a[1:])

    # 先檢查
    for subj, mp in plan.items():
        if not os.path.exists(os.path.join(subj, 'index.json')):
            sys.exit('%s 不是科目資料夾（找不到 index.json）' % subj)
        for old, new in mp.items():
            if not re.match(r'^[A-Za-z0-9]+$', new):
                sys.exit('新代碼 %s 只能有英數' % new)
            if not os.path.exists(os.path.join(subj, 'papers', old + '.json')):
                sys.exit('%s 沒有 papers/%s.json' % (os.path.relpath(subj, root), old))
            if old != new and os.path.exists(os.path.join(subj, 'papers', new + '.json')) and new not in mp:
                sys.exit('%s 已經有 papers/%s.json' % (os.path.relpath(subj, root), new))

    # 題目 id 對照：同一科用自己的；跨科只在沒有歧義時用
    local_ids = {}   # subj -> {old_id: new_id}
    global_ids = {}  # old_id -> new_id，有歧義時是 None
    for subj, mp in plan.items():
        loc = {}
        for old, new in mp.items():
            for q in load(os.path.join(subj, 'papers', old + '.json')).get('questions', []):
                if isinstance(q, dict) and q.get('id', '').startswith(old + '-'):
                    nid = new + q['id'][len(old):]
                    loc[q['id']] = nid
                    if q['id'] in global_ids and global_ids[q['id']] != nid:
                        global_ids[q['id']] = None
                    else:
                        global_ids.setdefault(q['id'], nid)
        local_ids[subj] = loc

    n_files = n_same = 0
    warns = []
    all_subjs = sorted({os.path.dirname(p) for p in glob.glob(os.path.join(root, '*', '*', 'index.json'))})
    for subj in all_subjs:
        mp = plan.get(subj, {})
        rx = code_rx(mp)
        loc = local_ids.get(subj, {})
        idx = load(os.path.join(subj, 'index.json'))
        for pf in sorted(glob.glob(os.path.join(subj, 'papers', '*.json'))):
            d = load(pf)
            p = d.get('paper', {})
            old = p.get('code')
            new = mp.get(old, old)
            changed = False
            for q in d.get('questions', []):
                if not isinstance(q, dict):
                    continue
                ss = q.get('same') or []
                ns = []
                for s in ss:
                    t = loc.get(s) or global_ids.get(s) or s
                    if s in global_ids and global_ids[s] is None and s not in loc:
                        warns.append('%s 的 same %s 在不同科目改成不同代碼，沒改，請手動確認' % (q.get('id'), s))
                        t = s
                    ns.append(t)
                if ns != ss:
                    q['same'] = ns
                    n_same += 1
                    changed = True
            if mp:
                before = json.dumps(d, ensure_ascii=False)
                d = sub_text(d, rx, mp, skip=('same',))
                if old in mp:
                    d['paper']['code'] = new
                    for q in d.get('questions', []):
                        if isinstance(q, dict):
                            q['id'] = new + q['id'][len(old):] if q['id'].startswith(old + '-') else q['id']
                            for im in q.get('img') or []:
                                if im.get('file', '').startswith(old + '/'):
                                    im['file'] = new + im['file'][len(old):]
                    for g in (d.get('groups') or {}).values():
                        for im in (g.get('img') or []) if isinstance(g, dict) else []:
                            if im.get('file', '').startswith(old + '/'):
                                im['file'] = new + im['file'][len(old):]
                    miss = d['paper'].get('missing') or {}
                    d['paper']['missing'] = {(new + k[len(old):] if k.startswith(old + '-') else k): v
                                             for k, v in miss.items()}
                if json.dumps(d, ensure_ascii=False) != before:
                    changed = True
            if changed or old in mp:
                n_files += 1
                if not dry:
                    dst = os.path.join(subj, 'papers', new + '.json')
                    save(dst, d)
                    if dst != pf:
                        os.remove(pf)
                        src_img, dst_img = os.path.join(subj, 'images', old), os.path.join(subj, 'images', new)
                        if os.path.isdir(src_img):
                            shutil.move(src_img, dst_img)
        if mp:
            aliases = idx.get('aliases') or {}
            aliases = {k: mp.get(v, v) for k, v in aliases.items()}
            for old, new in mp.items():
                if old != new:
                    aliases[old] = new
            idx = sub_text(idx, rx, mp, skip=('aliases',))
            for e in idx.get('papers', []):
                if isinstance(e, dict) and e.get('code') in mp:
                    e['code'] = mp[e['code']]
                    e['file'] = 'papers/%s.json' % e['code']
            idx['aliases'] = dict(sorted(aliases.items()))
            if not dry:
                save(os.path.join(subj, 'index.json'), idx)
            print('%s：%s' % (os.path.relpath(subj, root), '、'.join('%s→%s' % kv for kv in mp.items())))
    print('改了 %d 份考卷檔、%d 題的 same%s' % (n_files, n_same, '（試跑，沒寫檔）' if dry else ''))
    for w in warns:
        print('⚠️ ' + w)
    print('接著跑：python3 validate_bank.py %s --fix-index' % root)


if __name__ == '__main__':
    main()
