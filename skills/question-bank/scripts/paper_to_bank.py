#!/usr/bin/env python3
"""把 question-to-word 的考卷 JSON（排 Word 用的那份）直接放進題庫，不經過 Word。

用法：
  python3 paper_to_bank.py <考卷.json> <科目資料夾> --subject <科目代號> [--name <中文名>]
                           [--images <圖片根目錄>] [--update] [--dry-run]

- 考卷 JSON 和題庫考卷檔同一種格式（question-bank/1），這裡只做三件事：
  1. 拿掉只給 Word 用的 `sections`，補上 `paper.subject`、`created`／`updated`。
  2. 圖照題庫規範壓縮：寬最多 1200px；照片類存 JPEG（品質 85），線條圖（顏色少或有透明）存 PNG；
     存成 <科目資料夾>/images/<代碼>/<題號>-<序>.<副檔名>，JSON 的 file 跟著改。`how` 不變（取法沒變，只是壓縮）。
  3. 寫成 <科目資料夾>/papers/<代碼>.json；科目還沒有 index.json 時建一個空的（要給 --name）。
- 題庫裡已經有這份考卷時要加 --update（修正錯字、答案後重放）：題庫才有的欄位
  （chapters、mainChapter、same、expl，與 paper.created）沿用題庫裡的，其他照新的 JSON。
- 寫完請接著跑 validate_bank.py <科目資料夾> --fix-index 與 find_dups.py。
"""
import argparse, copy, datetime, io, json, os, sys

try:
    from PIL import Image
except ImportError:
    sys.exit('需要 Pillow：pip install pillow --break-system-packages')

BANK_ONLY = ('chapters', 'mainChapter', 'same', 'expl')
pending = []


def todo(m):
    pending.append(m)


def is_line_art(im):
    if im.mode in ('RGBA', 'LA') or 'transparency' in im.info:
        return True
    small = im.convert('RGB').resize((min(200, im.width), min(200, im.height)))
    return len(small.getcolors(200 * 200) or []) <= 64


def compress(src, dst_noext):
    im = Image.open(src)
    try:
        from PIL import ImageOps
        im = ImageOps.exif_transpose(im)
    except Exception:
        pass
    if im.width > 1200:
        im = im.resize((1200, round(im.height * 1200 / im.width)), Image.LANCZOS)
    if is_line_art(im):
        dst = dst_noext + '.png'
        im.save(dst, 'PNG', optimize=True)
    else:
        dst = dst_noext + '.jpg'
        im.convert('RGB').save(dst, 'JPEG', quality=85, optimize=True)
    if os.path.getsize(dst) > 500 * 1024:
        todo('%s 壓縮後還有 %d KB（題庫超過 500 KB 會 ⚠️）' % (os.path.basename(dst), os.path.getsize(dst) // 1024))
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('paper')
    ap.add_argument('subject_dir')
    ap.add_argument('--subject', required=True)
    ap.add_argument('--name')
    ap.add_argument('--images', help='圖片根目錄（考卷 JSON 的 img.file 相對於它）；預設是考卷 JSON 旁的 images/')
    ap.add_argument('--update', action='store_true', help='題庫已有這份考卷時覆蓋（保留章節、same、詳解）')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    data = json.load(open(a.paper, encoding='utf-8'))
    if data.get('schema') != 'question-bank/1':
        sys.exit('不是 question-bank/1 格式的考卷 JSON')
    data = copy.deepcopy(data)
    data.pop('sections', None)
    paper = data['paper']
    code = paper['code']
    paper['subject'] = a.subject
    today = datetime.date.today().isoformat()
    img_root = a.images or os.path.join(os.path.dirname(os.path.abspath(a.paper)), 'images')

    dst = os.path.join(a.subject_dir, 'papers', code + '.json')
    old = None
    if os.path.exists(dst):
        if not a.update:
            sys.exit('%s 已經存在：要用新的 JSON 覆蓋（保留章節、same、詳解）請加 --update' % dst)
        old = json.load(open(dst, encoding='utf-8'))
    paper['created'] = (old or {}).get('paper', {}).get('created') or paper.get('created') or today
    paper['updated'] = today

    if old:
        old_q = {q['id']: q for q in old.get('questions', [])}
        new_ids = {q['id'] for q in data['questions']}
        for q in data['questions']:
            o = old_q.get(q['id'])
            if o:
                for k in BANK_ONLY:
                    if k in o:
                        q[k] = o[k]
        gone = [i for i in old_q if i not in new_ids]
        if gone:
            todo('新的 JSON 少了題庫原有的 %s（題目 ID 不能變；若真的要刪，記得也清掉別題 same 指向它的）' % '、'.join(gone))

    # 圖：壓縮後放進題庫
    out_img = os.path.join(a.subject_dir, 'images', code)
    holders = [q for q in data['questions']] + list(data.get('groups', {}).values())
    n_img = 0
    for h in holders:
        for im in h.get('img') or []:
            src = os.path.join(img_root, im['file'])
            if not os.path.exists(src):
                todo('找不到圖 %s，沒有放進題庫' % src)
                continue
            stem = os.path.splitext(os.path.basename(im['file']))[0]
            if a.dry_run:
                n_img += 1
                continue
            os.makedirs(out_img, exist_ok=True)
            for ext in ('.jpg', '.png', '.jpeg'):  # 重放時清掉舊副檔名的同名圖
                p = os.path.join(out_img, stem + ext)
                if os.path.exists(p):
                    os.remove(p)
            f = compress(src, os.path.join(out_img, stem))
            im['file'] = '%s/%s' % (code, os.path.basename(f))
            n_img += 1

    if a.dry_run:
        print(json.dumps(data, ensure_ascii=False, indent=1)[:3000])
    else:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        json.dump(data, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        idx = os.path.join(a.subject_dir, 'index.json')
        if not os.path.exists(idx):
            if not a.name:
                todo('科目還沒有 index.json，也沒給 --name，請補建')
            else:
                json.dump({'schema': 'question-bank-index/1', 'kind': paper.get('kind', 'school'),
                           'key': a.subject, 'name': a.name, 'deptCodes': {}, 'chapters': {},
                           'chaptersFrom': '', 'papers': [], 'topics': {}},
                          open(idx, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('✅ %s：%d 題、題組 %d、圖 %d 張 → %s%s' % (
        code, len(data['questions']), len(data.get('groups', {})), n_img, dst, '（更新）' if old else ''))
    if pending:
        print('\n待確認：')
        for i, m in enumerate(pending, 1):
            print('%d. %s' % (i, m))


if __name__ == '__main__':
    main()
