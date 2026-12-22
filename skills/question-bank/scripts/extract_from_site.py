#!/usr/bin/env python3
"""從已發布的刷題網站（exam-quiz-site）抽出題庫 JSON。只讀網站、不改網站。

usage:
  python3 extract_from_site.py <網站 index.html 或 data.json> <科目資料夾> --subject <科目代號> --name <中文科目名>
          [--site <網站資料夾名-學期>] [--dept 牙醫系] [--map 章節題目對照.md] [--dry-run]

例：python3 extract_from_site.py ../sites-1151/pharm-b1-final-quiz/index.html 校內/pharm-b1 \
      --subject pharm-b1 --name 藥理學B1 --site pharm-b1-final-quiz-1151 --dept 牙醫系

做的事：
1. 讀網站內嵌的資料（`<script id="site-data">`；舊模板的 `const data=` 也讀得懂）。
2. 網站把重複題合併成一題（src 列出所有出處），這裡拆回每份考卷各一題：
   - src[0]（最舊那卷）：題幹、選項、正解照網站。
   - 其他出處：網站只留最舊那卷的原文，所以先照抄，note 寫「文字抄自 <src[0]>，待用原卷核對」，
     並在考卷 paper.note 列出要核對的題號。各卷差異若網站的 n 有寫，一併放進 note。
   - 互相寫進 same。
3. 題目 ID 與考卷代碼先照網站原本的抽出來。網站代碼不符合現行命名（例沒有系別字母的 1141M、舊五碼 11401M、
   沒有卷別的國考 N1101）時，抽完用 rename_codes.py 改成現行代碼（例 1141MD），它會在 index.json 的 aliases
   記下舊代碼；網站本身不改，寫回時 query_bank.py 自動轉換。國考這種光看代碼對不出卷別的，另做
   題庫根目錄的 網站對照/<網站資料夾名-學期>.json 逐題對照。
4. 網站的 img／ansImg（data URI）存成 images/<考卷代碼>/<題號>-<序>.jpg（或 .png），how 記 "cropped"
   （網站的圖已經壓過，不是原圖；之後拿到原卷可換成原圖）。
5. 詳解 e、k、t、n、as 寫進 expl（by＝--site、at＝今天）；觀念卡 topics 存進 index.json。
6. 題庫不標章節（chapters 一律留空）。給 --map 時，把網站單元（units[].code）寫進那張章節題目對照表。
7. 網站 excluded 的題目（網站沒收、題庫還沒有原文）列進 paper.missing，原因保留，之後用原卷補齊。
   原卷題數 raw 照網站 papers。
8. 科目資料夾裡已經有的考卷檔：只補新的題目與缺的欄位，已有的題目不覆蓋（題庫的文字以原卷轉錄為準）。

結束後印出：新增幾份卷、幾題、待核對的題號，以及要人工補的考卷資訊（title、exam、dept 推斷不出來時）。
跑完請再跑 validate_bank.py <科目資料夾> --fix-index。
"""
import base64, datetime, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chapter_map import load_map, merge, new_map, save_map

TODAY = datetime.date.today().isoformat()


def read_site(path):
    s = open(path, encoding='utf-8').read()
    if path.endswith('.json'):
        return json.loads(s)
    m = re.search(r'<script id="site-data" type="application/json">(.*?)</script>', s, re.S)
    if m:
        return json.loads(m.group(1))
    m = re.search(r'const\s+data\s*=\s*', s)
    if not m:
        sys.exit('找不到網站資料（<script id="site-data"> 或 const data=）')
    try:
        obj, _ = json.JSONDecoder().raw_decode(s[m.end():])
        return obj
    except json.JSONDecodeError:
        pass
    # 舊模板的 JS 物件寫法（key 沒加引號等）：交給 node 解析
    js = s[m.end():]
    depth, i, q, esc = 0, 0, None, False
    for i, ch in enumerate(js):
        if q:
            if esc:
                esc = False
            elif ch == '\\':
                esc = True
            elif ch == q:
                q = None
        elif ch in '"\'`':
            q = ch
        elif ch in '{[':
            depth += 1
        elif ch in '}]':
            depth -= 1
            if depth == 0:
                break
    lit = js[:i + 1]
    r = subprocess.run(['node', '-e', 'process.stdout.write(JSON.stringify(' + lit + '))'],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit('const data= 解析失敗：' + r.stderr[:500])
    return json.loads(r.stdout)


def save_img(uri, subj, code, no, seq):
    m = re.match(r'data:image/(\w+);base64,(.*)', uri, re.S)
    if not m:
        return None
    ext = {'jpeg': 'jpg', 'jpg': 'jpg', 'png': 'png', 'webp': 'webp', 'gif': 'gif'}.get(m.group(1).lower(), 'jpg')
    rel = '%s/%s-%d.%s' % (code, no, seq, ext)
    path = os.path.join(subj, 'images', rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(base64.b64decode(m.group(2)))
    return rel


def guess_exam(code):
    if code.startswith('N'):
        return 'national'
    # 學期四碼（1141M，現行規則）；五碼（11401M）是舊網站代碼，抽網站時照原碼保留
    m = re.match(r'^(?:\d{4,5}|UNK)([MF])', code)
    return {'M': 'mid', 'F': 'final'}[m.group(1)] if m else None


def main():
    a = sys.argv[1:]
    opts = {}
    for k in ('--subject', '--name', '--site', '--dept', '--map'):
        if k in a:
            i = a.index(k); opts[k] = a[i + 1]; del a[i:i + 2]
    dry = '--dry-run' in a
    if dry:
        a.remove('--dry-run')
    if len(a) != 2 or '--subject' not in opts:
        print(__doc__)
        sys.exit(2)
    src_path, subj = a
    D = read_site(src_path)
    site_by = opts.get('--site') or D.get('site', {}).get('storageKey', '')
    units = {u['id']: u for u in D.get('units', [])}
    papers_meta = D.get('papers', {})
    ylabels = D.get('yearLabels', {})

    os.makedirs(os.path.join(subj, 'papers'), exist_ok=True)
    ip = os.path.join(subj, 'index.json')
    if os.path.exists(ip):
        idx = json.load(open(ip, encoding='utf-8'))
    else:
        kind = 'national' if os.path.basename(os.path.dirname(os.path.abspath(subj))) == '國考' else 'school'
        idx = {'schema': 'question-bank-index/1', 'kind': kind, 'key': opts['--subject'],
               'name': opts.get('--name', ''), 'deptCodes': {}, 'chapters': {}, 'chaptersFrom': '',
               'papers': [], 'topics': {}}
    ch_names, ch_map = {}, {}  # 給 --map 用：章節只寫進對照表，不寫進題庫

    papers = {}  # code -> paper dict

    def paper(code):
        if code in papers:
            return papers[code]
        pp = os.path.join(subj, 'papers', code + '.json')
        if os.path.exists(pp):
            papers[code] = json.load(open(pp, encoding='utf-8'))
            papers[code]['_existing'] = {q['id'] for q in papers[code]['questions']}
            return papers[code]
        meta = papers_meta.get(code, {})
        year = meta.get('year', '')
        yl = ylabels.get(year, year)
        exam = guess_exam(code)
        national = code.startswith('N')
        if national:
            m = re.match(r'^\D*(\d{3})(\d)$', year)
            if m:
                year = '%s-%s' % m.groups()
        papers[code] = {
            'schema': 'question-bank/1',
            'paper': {'code': code, 'kind': 'national' if national else 'school',
                      'subject': opts['--subject'],
                      'title': ('%s %s' % (yl, meta.get('suffix', ''))).strip() if national else
                               'CMU%s%s_%s_%s' % (opts.get('--name', ''), {'mid': '期中', 'final': '期末'}.get(exam, ''),
                                                  re.sub(r'\D', '', year)[:4], opts.get('--dept', '')),
                      'year': year, 'exam': exam or 'mid', 'dept': opts.get('--dept', ''),
                      'raw': meta.get('raw'), 'sources': ['網站 %s' % site_by],
                      'answerFrom': '', 'inferred': ['考卷資訊由網站 %s 的 papers／yearLabels 推出' % site_by],
                      'missing': {}, 'note': '', 'created': TODAY, 'updated': TODAY},
            'groups': {}, 'questions': [], '_existing': set(), '_verify': []}
        if exam is None:
            papers[code]['_todo'] = '代碼看不出期中或期末，exam 先填 mid'
        return papers[code]

    srcs_label = {k: v.get('label', k) for k, v in D.get('answerSources', {}).items()}
    added = 0
    for q in D.get('qs', []):
        srcs = q.get('src') or [q['id']]
        u = units.get(q.get('u'))
        if u:
            ch_names.setdefault(u['code'], u.get('name', ''))
            ch_map.update({sid: [u['code']] for sid in srcs})
        written = q.get('w') == 1
        expl = None
        if q.get('e') or q.get('k') or q.get('n'):
            expl = {'e': q.get('e', []), 'k': q.get('k'), 't': q.get('t', []), 'n': q.get('n', ''),
                    'as': q.get('as', ''), 'by': site_by, 'at': TODAY}
            if expl['k'] is None:
                del expl['k']
        for n_i, sid in enumerate(srcs):
            code, no = sid.split('-', 1)
            P = paper(code)
            if sid in P['_existing']:
                continue
            item = {'id': sid, 'no': no, 'type': 'written' if written else 'mc', 'q': q.get('q', '')}
            if written:
                item['ans'] = q.get('ans')
                if q.get('kw'):
                    item['kw'] = q['kw']
            else:
                item['o'] = q.get('o', [])
                item['a'] = q.get('a', [])
                item['multi'] = bool(q.get('m'))
            asrc = q.get('as', '')
            lab = srcs_label.get(asrc, '')
            if asrc == 'official' or '參考答案' in lab:
                item['ansFrom'] = 'national' if code.startswith('N') else 'official'
            elif '共筆' in lab or '詳解' in lab:
                item['ansFrom'] = 'notes'
            else:
                item['ansFrom'] = 'self'
            if not written and not item['a']:
                item['ansFrom'] = 'none'
            imgs = []
            for k, at in (('img', 'stem'), ('ansImg', 'answer')):
                for j, uri in enumerate(q.get(k, []) or []):
                    rel = save_img(uri, subj, code, no, len(imgs) + 1) if not dry else '%s/%s-%d.jpg' % (code, no, len(imgs) + 1)
                    if rel:
                        if at == 'stem' and not written and any(x.startswith('見圖') for x in item.get('o', [])):
                            at2 = 'options'
                        else:
                            at2 = at
                        imgs.append({'file': rel, 'at': at2, 'desc': '從網站 %s 取出（已壓縮），待換原圖' % site_by,
                                     'how': 'cropped'})
            item.update({'img': imgs, 'group': None, 'typo': [], 'fill': [],
                         'chapters': [], 'mainChapter': None,
                         'same': [s for s in srcs if s != sid], 'flag': None, 'note': ''})
            if n_i == 0:
                item['expl'] = expl
            else:
                item['note'] = '文字抄自 %s（網站合併題），待用原卷核對%s' % (srcs[0], ('；網站附註：' + q['n']) if q.get('n') else '')
                item['expl'] = None  # 選項順序可能不同，詳解不直接套用
                P['_verify'].append(sid)
            P['questions'].append(item)
            added += 1
    for tk, tv in (D.get('topics') or {}).items():
        idx.setdefault('topics', {}).setdefault(tk, tv)
    for sid, why in (D.get('excluded') or {}).items():
        if '-' not in sid:
            continue
        code = sid.split('-', 1)[0]
        P = paper(code)
        if sid not in P['_existing'] and not any(x['id'] == sid for x in P['questions']):
            P['paper']['missing'][sid] = '網站未收錄（%s），待用原卷補' % why

    def keyno(qq):
        m = re.match(r'(E?)(\d+)([a-z]?)', qq['no'])
        return (1 if m.group(1) else 0, int(m.group(2)), m.group(3)) if m else (2, 0, qq['no'])

    report = []
    for code, P in sorted(papers.items()):
        P['questions'].sort(key=keyno)
        ver = P.pop('_verify', [])
        if ver:
            P['paper']['note'] = ((P['paper'].get('note') or '') + ' 待用原卷核對文字：%s' % '、'.join(ver)).strip()
        todo = P.pop('_todo', None)
        existed = P.pop('_existing', set())
        P['paper']['updated'] = TODAY
        report.append('%s：%d 題%s%s%s' % (code, len(P['questions']), '（已存在，只補新題）' if existed else '',
                                         '；待核對 %d 題' % len(ver) if ver else '', '；' + todo if todo else ''))
        if not dry:
            with open(os.path.join(subj, 'papers', code + '.json'), 'w', encoding='utf-8') as f:
                json.dump(P, f, ensure_ascii=False, indent=1)
                f.write('\n')
    if not dry:
        with open(ip, 'w', encoding='utf-8') as f:
            json.dump(idx, f, ensure_ascii=False, indent=1)
            f.write('\n')
    if opts.get('--map') and ch_map:
        mp = opts['--map']
        if not dry:
            m = load_map(mp) if os.path.exists(mp) else new_map(opts['--subject'], opts.get('--name', ''), '', '網站 %s 的單元表' % site_by)
            save_map(mp, merge(m, ch_names, ch_map, {}))
        print('章節題目對照表：%d 題 → %s%s' % (len(ch_map), mp, '（試跑，沒寫檔）' if dry else ''))
    print('\n'.join(report))
    print('新增 %d 題（%s）。接著跑：python3 validate_bank.py %s --fix-index' % (added, '試跑，沒寫檔' if dry else '已寫入', subj))


if __name__ == '__main__':
    main()
