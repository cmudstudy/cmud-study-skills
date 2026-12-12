#!/usr/bin/env python3
"""照片與掃描檔考卷的輔助工具：整理頁面、加座標格線預覽、從原檔裁圖、合成選項圖。

用法：
  python3 scan_tools.py pages <照片或PDF…> <輸出資料夾> [--dpi 300]
      每頁存一張原解析度的頁面圖（p001.png…）並寫 pages.json。
      照片：依 EXIF 轉正；不用轉時直接複製原檔（不重新壓縮）。
      PDF：整頁只有一張掃描圖時取出原始圖檔（how=original）；否則以 --dpi 渲染（how=rendered）。
  python3 scan_tools.py grid <頁面圖> <預覽.jpg> [--step 100] [--max 1600]
      產生縮小的預覽圖，疊上以「原圖像素」標示的座標格線，看圖時直接讀出要裁的範圍。
  python3 scan_tools.py crop <頁面圖> <輸出圖> --box x0,y0,x1,y1 [--pad 8] [--rotate 0|90|180|270]
      從原解析度頁面裁出一塊（座標用 grid 預覽上標的原圖像素；0～1 的小數則當比例）。
      輸出 .png 無損；.jpg 用品質 95。這種圖的取法記 how=cropped。
  python3 scan_tools.py combine <輸出圖> <圖A> <圖B> [<圖C> <圖D> <圖E>] [--cols 4]
      選項本身是圖時，照順序合成一張、每張左上角標大字 A、B、C…（轉錄規則第 13 條），
      選項文字寫「見圖 A」…，圖的 at 記 options。
需要 Pillow；處理 PDF 另需 PyMuPDF（pip install pymupdf --break-system-packages）。
"""
import argparse, json, os, shutil, sys

try:
    from PIL import Image, ImageDraw, ImageFont, ImageOps
except ImportError:
    sys.exit('需要 Pillow：pip install pillow --break-system-packages')

PHOTO_EXT = ('.jpg', '.jpeg', '.png', '.tif', '.tiff', '.bmp', '.webp', '.heic')


def font(sz):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
              '/System/Library/Fonts/Supplemental/Arial Bold.ttf', 'C:/Windows/Fonts/arialbd.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, sz)
    try:
        return ImageFont.load_default(size=sz)
    except TypeError:
        return ImageFont.load_default()


def cmd_pages(a):
    os.makedirs(a.out, exist_ok=True)
    pages, n = [], 0
    for src in a.inputs:
        ext = os.path.splitext(src)[1].lower()
        if ext == '.pdf':
            try:
                import pymupdf
            except ImportError:
                sys.exit('處理 PDF 需要 PyMuPDF：pip install pymupdf --break-system-packages')
            doc = pymupdf.open(src)
            for i, pg in enumerate(doc):
                n += 1
                infos = [x for x in pg.get_image_info(xrefs=True) if x.get('xref')]
                area = pg.rect.width * pg.rect.height
                full = [x for x in infos if (pymupdf.Rect(x['bbox']) & pg.rect).get_area() > 0.85 * area]
                if len(infos) == 1 and full and not pg.get_text().strip():
                    img = doc.extract_image(full[0]['xref'])
                    fn = 'p%03d.%s' % (n, img['ext'])
                    open(os.path.join(a.out, fn), 'wb').write(img['image'])
                    how = 'original'
                    if pg.rotation:
                        im = Image.open(os.path.join(a.out, fn)).rotate(-pg.rotation, expand=True)
                        fn = 'p%03d.png' % n
                        im.save(os.path.join(a.out, fn))
                else:
                    fn = 'p%03d.png' % n
                    pg.get_pixmap(dpi=a.dpi).save(os.path.join(a.out, fn))
                    how = 'rendered'
                with Image.open(os.path.join(a.out, fn)) as im:
                    w, h = im.size
                pages.append({'file': fn, 'source': os.path.basename(src), 'page': i + 1,
                              'width': w, 'height': h, 'how': how})
        elif ext in PHOTO_EXT:
            n += 1
            try:
                im = Image.open(src)
            except Exception as e:
                print('⚠️ 開不了 %s：%s（HEIC 請先轉成 JPG）' % (src, e))
                continue
            t = ImageOps.exif_transpose(im)
            if t.size == im.size and im.getexif().get(0x0112, 1) in (1, None):
                fn = 'p%03d%s' % (n, '.jpg' if ext == '.jpeg' else ext)
                shutil.copyfile(src, os.path.join(a.out, fn))
            else:
                fn = 'p%03d.png' % n
                t.save(os.path.join(a.out, fn))
            pages.append({'file': fn, 'source': os.path.basename(src), 'page': 1,
                          'width': t.width, 'height': t.height, 'how': 'original'})
        else:
            print('⚠️ 略過不支援的檔案：%s' % src)
    json.dump(pages, open(os.path.join(a.out, 'pages.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for p in pages:
        print('%s ← %s 第 %d 頁（%d×%d，%s）' % (p['file'], p['source'], p['page'], p['width'], p['height'], p['how']))
        if min(p['width'], p['height']) < 1200:
            print('   ⚠️ 解析度偏低，裁出來的圖可能不清楚：請使用者給原始照片（不要截圖或通訊軟體壓縮過的）')


def cmd_grid(a):
    im = Image.open(a.image).convert('RGB')
    W, H = im.size
    k = min(1.0, a.max / max(W, H))
    pv = im.resize((round(W * k), round(H * k))) if k < 1 else im.copy()
    d = ImageDraw.Draw(pv)
    step = a.step or max(50, round(max(W, H) / 12 / 50) * 50)
    f = font(max(12, round(14 * max(1, pv.width / 1000))))
    for x in range(0, W, step):
        X = round(x * k)
        d.line((X, 0, X, pv.height), fill=(255, 0, 0) if x % (step * 5) == 0 else (255, 150, 150), width=1)
        d.text((X + 2, 2), str(x), fill=(200, 0, 0), font=f)
    for y in range(0, H, step):
        Y = round(y * k)
        d.line((0, Y, pv.width, Y), fill=(0, 0, 255) if y % (step * 5) == 0 else (150, 150, 255), width=1)
        d.text((2, Y + 2), str(y), fill=(0, 0, 200), font=f)
    pv.save(a.out, quality=85)
    print('預覽 %s：原圖 %d×%d，格線每 %d px（標的是原圖像素）' % (a.out, W, H, step))


def cmd_crop(a):
    im = Image.open(a.image)
    W, H = im.size
    v = [float(x) for x in a.box.split(',')]
    if len(v) != 4:
        sys.exit('--box 要四個數：x0,y0,x1,y1')
    if all(0 <= x <= 1 for x in v):
        v = [v[0] * W, v[1] * H, v[2] * W, v[3] * H]
    x0, y0, x1, y1 = v
    box = (max(0, round(min(x0, x1) - a.pad)), max(0, round(min(y0, y1) - a.pad)),
           min(W, round(max(x0, x1) + a.pad)), min(H, round(max(y0, y1) + a.pad)))
    c = im.crop(box)
    if a.rotate:
        c = c.rotate(-a.rotate, expand=True)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    if a.out.lower().endswith(('.jpg', '.jpeg')):
        c.convert('RGB').save(a.out, quality=95)
    else:
        c.save(a.out)
    print('%s：從 %s 裁 %s，%d×%d（how=cropped）' % (a.out, os.path.basename(a.image), box, c.width, c.height))


def cmd_combine(a):
    ims = [Image.open(p).convert('RGB') for p in a.images]
    if len(ims) > 5:
        sys.exit('最多 5 個選項（A～E）')
    cols = min(a.cols, len(ims))
    rows = (len(ims) + cols - 1) // cols
    cw, ch = max(i.width for i in ims), max(i.height for i in ims)
    lab = max(40, ch // 6)
    gap = 20
    out = Image.new('RGB', (cols * cw + (cols - 1) * gap, rows * (ch + lab) + (rows - 1) * gap), 'white')
    d = ImageDraw.Draw(out)
    f = font(lab - 6)
    for k, im in enumerate(ims):
        r, c = divmod(k, cols)
        x, y = c * (cw + gap), r * (ch + lab + gap)
        d.text((x + 4, y), 'ABCDE'[k], fill='black', font=f)
        out.paste(im, (x + (cw - im.width) // 2, y + lab))
    if a.out.lower().endswith(('.jpg', '.jpeg')):
        out.save(a.out, quality=95)
    else:
        out.save(a.out)
    print('%s：%d 個選項合成一張（%d×%d），選項寫「見圖 A」…，img 的 at 記 options' % (
        a.out, len(ims), out.width, out.height))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('pages')
    p.add_argument('inputs', nargs='+')
    p.add_argument('out')
    p.add_argument('--dpi', type=int, default=300)
    p = sub.add_parser('grid')
    p.add_argument('image')
    p.add_argument('out')
    p.add_argument('--step', type=int, default=0)
    p.add_argument('--max', type=int, default=1600)
    p = sub.add_parser('crop')
    p.add_argument('image')
    p.add_argument('out')
    p.add_argument('--box', required=True)
    p.add_argument('--pad', type=int, default=8)
    p.add_argument('--rotate', type=int, default=0, choices=[0, 90, 180, 270])
    p = sub.add_parser('combine')
    p.add_argument('out')
    p.add_argument('images', nargs='+')
    p.add_argument('--cols', type=int, default=4)
    a = ap.parse_args()
    {'pages': cmd_pages, 'grid': cmd_grid, 'crop': cmd_crop, 'combine': cmd_combine}[a.cmd](a)


if __name__ == '__main__':
    main()
