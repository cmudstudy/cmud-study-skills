#!/usr/bin/env python3
"""公開通用版（cld-study-site-templates-OSS）的自動檢查。

usage: python3 .github/scripts/check_oss.py [REPO_ROOT]

原稿在 cmudstudy/cmud-study-skills 的 tools/oss_check.py，由 make_dist.py 複製過來，要改請改原稿。
檢查：檔案齊全、腳本語法、範例資料過 validate.py、每個配色都組得出網站、
組好的網站過 align_check.py、模板內嵌的提示詞和 提示詞.md 相同、沒有放進不該公開的檔案。
"""
import glob, json, os, re, subprocess, sys, tempfile

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
SITES = ['exam-quiz-site', 'interactive-review-site', 'image-id-drill-site']
NEED = ['提示詞.md', 'template.html', 'data-json規範.md', 'example-data.json', 'themes', 'scripts/build.py',
        'scripts/validate.py', 'scripts/align_check.py']
SECRET = re.compile(r'gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|AIza[0-9A-Za-z_-]{35}|-----BEGIN [A-Z ]*PRIVATE KEY-----')
errs = []


def bad(msg, detail=''):
    errs.append(msg)
    print('❌ ' + msg + ('\n   ' + detail.strip().replace('\n', '\n   ')[-1500:] if detail else ''))


def run(cwd, *args):
    r = subprocess.run([sys.executable] + list(args), capture_output=True, text=True, cwd=cwd)
    return r.returncode, r.stdout + r.stderr


for f in ('README.md', 'AGENTS.md', 'LICENSE'):
    if not os.path.exists(os.path.join(ROOT, f)):
        bad('根目錄缺 ' + f)
with tempfile.TemporaryDirectory() as tmp:
    for k in SITES:
        d, before = os.path.join(ROOT, k), len(errs)
        miss = [n for n in NEED if not os.path.exists(os.path.join(d, n))]
        if miss:
            bad('%s 缺檔' % k, '、'.join(miss))
            continue
        for f in glob.glob(os.path.join(d, 'scripts', '*.py')):
            try:
                compile(open(f, encoding='utf-8').read(), f, 'exec')
            except SyntaxError as e:
                bad('%s/scripts/%s 語法錯誤' % (k, os.path.basename(f)), str(e))
        m = re.search(r'/\*PROMPT\*/(.*?)/\*/PROMPT\*/', open(os.path.join(d, 'template.html'), encoding='utf-8').read(), re.S)
        if not m or json.loads(m.group(1)) != open(os.path.join(d, '提示詞.md'), encoding='utf-8').read():
            bad('%s：template.html 內嵌的提示詞和 提示詞.md 不同' % k)
        code, out = run(d, 'scripts/validate.py', 'example-data.json')
        if code:
            bad('%s：範例資料沒過 validate.py' % k, out)
        themes = sorted(glob.glob(os.path.join(d, 'themes', '*.css')))
        if not themes:
            bad('%s：themes/ 沒有配色' % k)
        for t in themes:
            page = os.path.join(tmp, '%s-%s.html' % (k, os.path.basename(t)[:-4]))
            code, out = run(d, 'scripts/build.py', 'template.html', 'example-data.json', os.path.relpath(t, d), page)
            if code:
                bad('%s：配色 %s 組不出網站' % (k, os.path.basename(t)), out)
                continue
            code, out = run(d, 'scripts/align_check.py', page, '.')
            if code:
                bad('%s：配色 %s 組好的網站沒過對齊檢查' % (k, os.path.basename(t)), out)
        if len(errs) == before:
            print('✅ %s：檔案齊全、%d 種配色都組得出網站並對齊' % (k, len(themes)))
hits = []
for dp, dirs, files in os.walk(ROOT):
    dirs[:] = [x for x in dirs if x != '.git']
    for fn in files:
        f = os.path.join(dp, fn)
        try:
            s = open(f, encoding='utf-8').read()
        except (UnicodeDecodeError, OSError):
            continue
        if fn in ('firebase-config.json', '.env') or SECRET.search(s):
            hits.append(os.path.relpath(f, ROOT))
if hits:
    bad('有不該公開的檔案或金鑰', '、'.join(hits))
else:
    print('✅ 沒有金鑰或設定檔')
print('結果：%d 項錯誤' % len(errs))
sys.exit(1 if errs else 0)
