#!/usr/bin/env python3
"""從題庫篩題、組成刷題網站要的題目，以及（使用者要求時）把網站寫好的詳解收回題庫。

usage:
  篩題（列出符合的題目）：
    python3 query_bank.py select <科目資料夾>... [篩選條件] [--json 輸出.json]

  篩題並轉成刷題網站 data.json 的片段：
    python3 query_bank.py to-site <科目資料夾>... [篩選條件] --units L01=1,L02=2 [--year-key 規則] [--keep-ids 舊網站] [--alias 對照表.json] --out bank-part.json

  把網站的詳解收回題庫（做網站時不自動跑，使用者說要收才跑）：
    python3 query_bank.py writeback <網站 data.json 或 index.html> <科目資料夾>... [--site 網站資料夾名-學期] [--alias 對照表.json] [--dry-run]

網站出處和題庫代碼不同時（考卷改過名，例網站 1151F-3、題庫 1151FD-3；網站 N1101-37、題庫 ND11013-37）：
  - 各科 index.json 的 aliases（舊代碼 → 新代碼，rename_codes.py 自動寫）一律自動套用；
  - 光看代碼對不出來的（例舊網站國考代碼沒有卷別），用題庫根目錄 網站對照/<網站資料夾名-學期>.json
    逐題對照（{"map": {"網站出處": "題庫題目 id"}}）。沒給 --alias 時依網站的 storageKey（或 --site）自動找這個檔。

篩選條件（可以疊加，同一個條件給多個值用逗號）：
  --map 章節題目對照.md  章節從這張表讀（題庫本身不標章節；格式見 chapter_map.py）。用下面兩個章節條件
                         或 to-site 的 --units 時一定要給
  --chapters L01,L02     章節任一個符合就收（跨章節的題目也會收進來）
  --papers 1141M,1132M 只收這些考卷
  --years 1141,1132      只收這些學期（paper.year）；國考寫 114-1
  --exam mid,final,national
  --type mc|written
  --need-expl            只列還沒有詳解的題目
  --with-flag            連 flag（不能用）的題目也收；預設不收
  --no-chapter           只列對照表還沒收的題目（做對照表用；不含已列範圍外的）

to-site 做的事（輸出 JSON 給 exam-quiz-site 合併進 data.json，不會直接改網站）：
  - 依 same 把同一題合併成一題：src 由舊到新，id＝src[0]，題幹選項正解照 src[0]；
    各卷正解文字不同時寫進 n 提醒。
  - u：照 --units 把對照表的主要章節對到網站單元 id；對不到的列在 noUnit。
  - --keep-ids <既有網站 data.json 或 index.html>：更新已發布的網站時一定要給。網站已有的題目沿用
    網站的 id 與 src 順序（作答紀錄才接得上），新出處接在後面。
  - ys：年份 key 預設＝paper.year（國考 114-1 → N1141）。--year-key 可改，例
    --year-key "M=M{year}"：考卷代碼含 M 的年份 key 寫成 M1141（期末網站收期中卷時用）。
    比對時用去掉系別字母的代碼（1141MD 看成 1141M、1141FM 看成 1141F、ND11413 看成 N11413），
    醫學系的 M 不會被當成期中。
  - 網站已有的出處照網站原本的寫法輸出（舊代碼也照舊），papers 也用網站的代碼；新出處用題庫的新代碼。
  - 題庫已有詳解（expl）的題目直接帶 e、k、t、n、as；沒有的列在 needExpl，e 留空陣列等著寫。
  - 題庫還沒有答案的題目（ansFrom pending：選擇題 a 是 []、非選題 ans 是 null）列在 needAnswer，
    要先依講義定答案（as 用自行判斷那一類）再寫詳解，不然網站 build 不過。
  - img（at stem／options）轉成 data URI 放 img，at answer 放 ansImg；一律縮到寬 600px 的 JPEG。
  - 一併輸出 papers（含 raw）、yearLabels 草稿、用到的 topics。
  - 被篩掉的題目不會出現在 excluded：excluded 要照網站範圍自己判斷後寫。
  - 缺選項的題目（flag 以「缺選項」開頭：只有題幹、選項遺失）不放進 qs，另外列在 noOptions
    （出處 → 「原卷缺選項，只有題幹：題幹」），網站把它寫進 excluded，同學在收錄情形看得到題幹。

writeback 做的事：
  - 網站每題有 e 的，寫進題庫 src[0] 那題的 expl（by＝--site 或網站 storageKey，at＝今天）。
  - 其他出處（src[1:]）：選項文字和 src[0] 完全相同（順序也同）才一起寫；不同的列出來，不寫。
  - 不寫章節：網站的單元不會寫進題庫，章節只記在章節題目對照表。
  - 題庫答案還是待定（ansFrom pending）的題目：把網站定的答案寫回（選擇題 a、非選題 ans／kw），
    ansFrom 記 self（自行判斷），note 補一句「答案由網站 <by> 依講義判斷」。已經有答案的不動。
  - 網站用到的 topics 存進 index.json 的 topics（同 key 以網站的新版覆蓋）。
  - 網站裡有、題庫找不到的題目列出來（先建題庫再寫回）。
  寫完請跑 validate_bank.py <科目資料夾> --fix-index。
"""
import base64, datetime, glob, io, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chapter_map import load_map

TODAY = datetime.date.today().isoformat()


def load_subjects(dirs):
    subj = {}
    for d in dirs:
        idx = json.load(open(os.path.join(d, 'index.json'), encoding='utf-8'))
        papers = {}
        for f in sorted(glob.glob(os.path.join(d, 'papers', '*.json'))):
            papers[f] = json.load(open(f, encoding='utf-8'))
        subj[d] = (idx, papers)
    return subj


def apply_map(subj, path, flt, units=None):
    """把對照表的章節套到讀進來的題目上（只在記憶體裡，不寫回題庫）。"""
    if not path:
        if '--chapters' in flt or flt.get('--no-chapter') or units:
            sys.exit('題庫不標章節：用 --chapters、--no-chapter、--units 時要給 --map <章節題目對照.md>；還沒有表就先做一張，或改用 --papers 依考卷篩')
        return
    m = load_map(path)
    unknown = (flt.get('--chapters') or set()) - set(m['chapters'])
    if unknown:
        sys.exit('對照表沒有這些章節：' + '、'.join(sorted(unknown)))
    for d, f, P, q in all_questions(subj):
        q['chapters'] = m['map'].get(q['id'], [])
        q['mainChapter'] = q['chapters'][0] if q['chapters'] else None
        q['_out'] = q['id'] in m['out']


def all_questions(subj):
    for d, (idx, papers) in subj.items():
        for f, P in papers.items():
            for q in P['questions']:
                yield d, f, P, q


def parse_filters(a):
    flt = {}
    for k in ('--chapters', '--papers', '--years', '--exam', '--type'):
        if k in a:
            i = a.index(k); flt[k] = set(a[i + 1].split(',')); del a[i:i + 2]
    for k in ('--need-expl', '--with-flag', '--no-chapter'):
        if k in a:
            a.remove(k); flt[k] = True
    return flt


def match(P, q, flt):
    p = P['paper']
    if q.get('flag') and not flt.get('--with-flag'):
        return False
    if '--chapters' in flt and not (set(q.get('chapters') or []) & flt['--chapters']):
        return False
    if '--papers' in flt and p['code'] not in flt['--papers']:
        return False
    if '--years' in flt and p.get('year') not in flt['--years']:
        return False
    if '--exam' in flt and p.get('exam') not in flt['--exam']:
        return False
    if '--type' in flt and q.get('type') not in flt['--type']:
        return False
    if flt.get('--need-expl') and q.get('expl'):
        return False
    if flt.get('--no-chapter') and (q.get('chapters') or q.get('_out')):
        return False
    return True


def opt(a, k, default=None):
    if k in a:
        i = a.index(k); v = a[i + 1]; del a[i:i + 2]; return v
    return default


def cmd_select(a):
    flt = parse_filters(a)
    out = opt(a, '--json')
    mp = opt(a, '--map')
    subj = load_subjects(a)
    apply_map(subj, mp, flt)
    rows = [(P['paper']['code'], q) for d, f, P, q in all_questions(subj) if match(P, q, flt)]
    for code, q in rows:
        print('%-14s %-7s %-10s %s%s' % (q['id'], q['type'], ','.join(q.get('chapters') or []) or '-',
                                       '✓詳解 ' if q.get('expl') else '', q['q'][:50].replace('\n', ' ')))
    print('共 %d 題' % len(rows))
    if out:
        json.dump([{k: v for k, v in q.items() if k != '_out'} for _, q in rows], open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def core_code(code):
    """去掉系別字母：1141MD → 1141M、UNKFD2 → UNKF2、ND11413 → N11413。"""
    m = re.match(r'^(\d{4}|UNK)([MF])[DCMJU](\d*)$', code)
    if m:
        return m.group(1) + m.group(2) + m.group(3)
    m = re.match(r'^N[DCMU](\d{5})$', code)
    if m:
        return 'N' + m.group(1)
    return code


def year_key(P, rules):
    p = P['paper']
    y = p.get('year', '')
    if p.get('kind') == 'national' or p['code'].startswith('N'):
        y = 'N' + y.replace('-', '')
    for frag, fmt in rules:
        if frag in core_code(p['code']):
            return fmt.replace('{year}', y)
    return y


def site_alias(dirs, site_name=None, alias_file=None):
    """回傳 to_bank(網站出處) → 題庫題目 id，以及用到的對照表檔。"""
    code_map, table, files = {}, {}, []
    for d in dirs:
        idx = json.load(open(os.path.join(d, 'index.json'), encoding='utf-8'))
        code_map.update(idx.get('aliases') or {})
    if alias_file:
        files.append(alias_file)
    elif site_name and dirs:
        cand = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(dirs[0]))), '網站對照', site_name + '.json')
        if os.path.exists(cand):
            files.append(cand)
    for f in files:
        table.update(json.load(open(f, encoding='utf-8')).get('map', {}))

    def to_bank(sid):
        if sid in table:
            return table[sid]
        c, _, n = sid.partition('-')
        return code_map[c] + '-' + n if c in code_map else sid
    return to_bank, files


def to_data_uri(path, width=600):
    try:
        from PIL import Image
    except ImportError:
        sys.exit('需要 Pillow：pip install pillow --break-system-packages')
    im = Image.open(path)
    if im.mode in ('RGBA', 'LA', 'P'):
        bg = Image.new('RGB', im.size, 'white')
        im = im.convert('RGBA')
        bg.paste(im, mask=im.split()[-1])
        im = bg
    else:
        im = im.convert('RGB')
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=82, optimize=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()


def norm(s):
    return re.sub(r'[\s\W_]+', '', (s or '').lower())


def cmd_to_site(a):
    flt = parse_filters(a)
    out = opt(a, '--out', 'bank-part.json')
    umap = dict(x.split('=') for x in opt(a, '--units', '').split(',') if '=' in x)
    umap = {k: int(v) for k, v in umap.items()}
    rules = []
    yk = opt(a, '--year-key')
    if yk:
        for part in yk.split(';'):
            frag, fmt = part.split('=', 1)
            rules.append((frag, fmt))
    keep = opt(a, '--keep-ids')
    alias_file = opt(a, '--alias')
    mp = opt(a, '--map')
    subj = load_subjects(a)
    apply_map(subj, mp, flt, umap)
    byid = {}
    for d, f, P, q in all_questions(subj):
        byid[q['id']] = (d, P, q)
    site_src = {}  # 既有網站：每個出處（題庫 id）→ 那題的 src（題庫 id，保留網站原本的出處順序）
    rev = {}       # 題庫 id → 網站原本寫的出處（考卷改名前的舊代碼照舊）
    if keep:
        K = read_site(keep)
        to_bank, used = site_alias(list(subj), K.get('site', {}).get('storageKey'), alias_file)
        if used:
            print('網站出處對照表：' + '、'.join(used))
        for s in K.get('qs', []):
            src = [to_bank(x) for x in (s.get('src') or [s['id']])]
            for x, orig in zip(src, s.get('src') or [s['id']]):
                site_src[x] = src
                rev[x] = orig
    out_id = lambda b: rev.get(b, b)
    picked = [q['id'] for d, f, P, q in all_questions(subj) if match(P, q, flt)]
    pickset = set(picked)
    flt_all = dict(flt, **{'--with-flag': True})
    noopt = {out_id(q['id']): '原卷缺選項，只有題幹：' + q['q'] for d, f, P, q in all_questions(subj)
             if str(q.get('flag') or '').startswith('缺選項') and match(P, q, flt_all)}
    # 依 same 分群（只在篩到的題目之間合併）
    seen, groups = set(), []
    for qid in picked:
        if qid in seen:
            continue
        grp, stack = [], [qid]
        while stack:
            x = stack.pop()
            if x in seen or x not in pickset:
                continue
            seen.add(x); grp.append(x)
            stack += byid[x][2].get('same') or []
        groups.append(grp)

    def order(qid):
        d, P, q = byid[qid]
        return (P['paper'].get('year', ''), P['paper']['code'], q['no'])

    qs, papers, ylabels, topics, need, nounit, noans = [], {}, {}, {}, [], [], []
    for grp in groups:
        grp.sort(key=order)
        pre = next((site_src[x] for x in grp if x in site_src), None)
        if pre:
            head = [x for x in pre if x in grp]
            grp[:] = head + [x for x in grp if x not in head]
        d, P0, q0 = byid[grp[0]]
        idx = subj[d][0]
        ys = []
        for qid in grp:
            _, P, _ = byid[qid]
            y = year_key(P, rules)
            if y not in ys:
                ys.append(y)
            p = P['paper']
            papers[out_id(qid).split('-')[0]] = {'year': y, 'raw': p.get('raw'), 'suffix': ''}
            ylabels.setdefault(y, '%s %s' % (p.get('year', ''), {'mid': '期中', 'final': '期末', 'national': '國考'}.get(p.get('exam'), '')))
        item = {'id': out_id(grp[0]), 'u': umap.get(q0.get('mainChapter')), 'ys': ys,
                'src': [out_id(x) for x in grp], 'q': q0['q']}
        if item['u'] is None:
            nounit.append(item['id'])
        if q0['type'] == 'written':
            item['w'] = 1
            item['ans'] = q0.get('ans') or []
            if q0.get('kw'):
                item['kw'] = q0['kw']
        else:
            item['o'] = q0['o']
            item['a'] = q0['a']
            item['m'] = 1 if q0.get('multi') else 0
        if q0.get('ansFrom') == 'pending' or (q0['type'] == 'mc' and not q0.get('a')
                                               and q0.get('ansFrom') not in ('none', 'missing')) \
                or (q0['type'] == 'written' and not q0.get('ans')):
            noans.append(item['id'])
        notes = []
        if q0['type'] == 'mc':
            base = {norm(q0['o']['ABCDE'.index(x)]) for x in q0['a']}
            for qid in grp[1:]:
                q = byid[qid][2]
                other = {norm(q['o']['ABCDE'.index(x)]) for x in q.get('a', []) if 'ABCDE'.index(x) < len(q['o'])}
                if other != base:
                    notes.append('⚠️ %s 的正解內容和 %s 不同，請確認是不是同一題' % (qid, grp[0]))
                elif q.get('o') != q0.get('o'):
                    notes.append('%s 的選項%s' % (qid, '順序不同' if sorted(map(norm, q['o'])) == sorted(map(norm, q0['o'])) else '文字或數量不同'))
        ex = q0.get('expl') or next((byid[x][2].get('expl') for x in grp[1:]
                                     if byid[x][2].get('expl') and byid[x][2].get('o') == q0.get('o')), None)
        if ex:
            item['e'] = ex.get('e', [])
            if ex.get('k'):
                item['k'] = ex['k']
            item['t'] = ex.get('t', [])
            item['as'] = ex.get('as', '')
            notes.insert(0, ex.get('n', ''))
            for tk in item['t']:
                if tk in idx.get('topics', {}):
                    topics[tk] = idx['topics'][tk]
        else:
            item['e'] = []
            need.append(item['id'])
        item['n'] = '；'.join(x for x in notes if x)
        imgs = [im for q in [q0] for im in q0.get('img', [])]
        if q0.get('group'):
            g = P0.get('groups', {}).get(q0['group'], {})
            imgs = g.get('img', []) + imgs
        for im in imgs:
            uri = to_data_uri(os.path.join(d, 'images', im['file']))
            item.setdefault('ansImg' if im['at'] == 'answer' else 'img', []).append(uri)
        qs.append(item)
    res = {'qs': qs, 'papers': papers, 'yearLabels': ylabels, 'topics': topics,
           'needExpl': need, 'noUnit': nounit, 'needAnswer': noans, 'noOptions': noopt}
    json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('篩到 %d 題，合併成 %d 題 → %s' % (len(picked), len(qs), out))
    print('還沒有詳解：%d 題；對不到單元：%d 題%s' % (len(need), len(nounit), ('（' + '、'.join(nounit[:20]) + '）') if nounit else ''))
    if noans:
        print('題庫還沒有答案（要先依講義定答案）：%d 題（%s）' % (len(noans), '、'.join(noans[:20])))
    if noopt:
        print('缺選項、只列題幹（寫進網站 excluded）：%d 題（%s）' % (len(noopt), '、'.join(list(noopt)[:20])))


def read_site(path):
    s = open(path, encoding='utf-8').read()
    if path.endswith('.json'):
        return json.loads(s)
    m = re.search(r'<script id="site-data" type="application/json">(.*?)</script>', s, re.S)
    if not m:
        sys.exit('找不到 <script id="site-data">；舊模板網站請先用 extract_from_site.py 建題庫')
    return json.loads(m.group(1))


def cmd_writeback(a):
    site = opt(a, '--site')
    alias_file = opt(a, '--alias')
    dry = '--dry-run' in a
    if dry:
        a.remove('--dry-run')
    D = read_site(a[0])
    by = site or D.get('site', {}).get('storageKey', '')
    subj = load_subjects(a[1:])
    to_bank, used = site_alias(a[1:], by, alias_file)
    if used:
        print('網站出處對照表：' + '、'.join(used))
    byid = {}
    for d, f, P, q in all_questions(subj):
        byid[q['id']] = (d, f, P, q)
    changed, written, skipped, notfound = set(), 0, [], []
    answered = 0
    used_topics = set()
    for s in D.get('qs', []):
        srcs = [to_bank(x) for x in (s.get('src') or [s['id']])]
        if s.get('e') or s.get('k'):
            expl = {'e': s.get('e', []), 't': s.get('t', []), 'n': s.get('n', ''), 'as': s.get('as', ''),
                    'by': by, 'at': TODAY}
            if s.get('k'):
                expl['k'] = s['k']
        else:
            expl = None
        used_topics.update(s.get('t', []) or [])
        first = byid.get(srcs[0])
        for i, sid in enumerate(srcs):
            hit = byid.get(sid)
            if not hit:
                notfound.append(sid)
                continue
            d, f, P, q = hit
            same_o = i == 0 or (first and q.get('o') == first[3].get('o'))
            if q.get('ansFrom') == 'pending' and same_o:
                got = False
                if q['type'] == 'mc' and s.get('a') and not s.get('w'):
                    q['a'] = list(s['a'])
                    got = True
                elif q['type'] == 'written' and s.get('ans'):
                    q['ans'] = list(s['ans'])
                    if s.get('kw'):
                        q['kw'] = list(s['kw'])
                    got = True
                if got:
                    q['ansFrom'] = 'self'
                    q['note'] = '；'.join(x for x in [q.get('note') or '', '答案由網站 %s 依講義判斷' % by] if x)
                    answered += 1
                    changed.add(f)
            if expl:
                if i == 0 or (first and q.get('o') == first[3].get('o')):
                    q['expl'] = expl
                    written += 1
                    changed.add(f)
                else:
                    skipped.append(sid)
    for d, (idx, papers) in subj.items():
        for tk in used_topics:
            if tk in (D.get('topics') or {}):
                idx.setdefault('topics', {})[tk] = D['topics'][tk]
        if not dry:
            json.dump(idx, open(os.path.join(d, 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if not dry:
        for d, (idx, papers) in subj.items():
            for f, P in papers.items():
                if f in changed:
                    P['paper']['updated'] = TODAY
                    with open(f, 'w', encoding='utf-8') as fh:
                        json.dump(P, fh, ensure_ascii=False, indent=1)
                        fh.write('\n')
    print('寫回詳解 %d 題、補上待定答案 %d 題，更新 %d 份考卷%s' % (written, answered, len(changed), '（試跑，沒寫檔）' if dry else ''))
    if skipped:
        print('選項和最舊那卷不同、沒寫詳解：' + '、'.join(skipped))
    if notfound:
        print('題庫找不到（先建題庫再寫回）：' + '、'.join(notfound))
    print('接著跑：python3 validate_bank.py %s --fix-index' % ' '.join(a[1:]))


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ('select', 'to-site', 'writeback'):
        print(__doc__)
        sys.exit(2)
    {'select': cmd_select, 'to-site': cmd_to_site, 'writeback': cmd_writeback}[a[0]](a[1:])


if __name__ == '__main__':
    main()
