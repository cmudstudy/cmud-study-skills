#!/usr/bin/env python3
"""從公開技能正本（cmud-study-skills）產生公開通用版（cld-study-site-templates-OSS）的三個 skill 資料夾。

usage: python3 tools/make_dist.py SKILLS_ROOT PUBLIC_ROOT

每個 skill 產生（整個資料夾重建，舊檔不留）：
  提示詞.md         references/prompt.md 把 {{SCHEMA}} 換成 references/schema.md 全文，整段複製就能用
  template.html     assets/template.html 的提示詞欄位內嵌上面的完整提示詞
                    （和考前小窩「下載網站模板」的檔案逐字相同）
  data-json規範.md  references/schema.md
  example-data.json references/example-data.json
  themes/*.css      assets/themes/*.css
  scripts/*.py      scripts/*.py（只有 align_check.py 的路徑改成公開版的資料夾結構，見 ALIGN_PATHS）
另外複製：tools/oss-AGENTS.md → AGENTS.md（給 AI 工具看的使用說明）、LICENSE → LICENSE、
tools/oss-check.yml → .github/workflows/check.yml、tools/oss_check.py → .github/scripts/check_oss.py（自動檢查）。
PUBLIC_ROOT 的 README.md 等其他檔案不動。正本根目錄的 AGENTS.md 等檔案不會直接覆蓋。
"""
import io, json, os, shutil, sys

SKILLS = ['exam-quiz-site', 'interactive-review-site', 'image-id-drill-site']
SLOT = '/*PROMPT*/""/*/PROMPT*/'
ROOT_FILES = [('tools/oss-AGENTS.md', 'AGENTS.md'), ('LICENSE', 'LICENSE'),
              ('tools/oss-check.yml', '.github/workflows/check.yml'), ('tools/oss_check.py', '.github/scripts/check_oss.py')]
# 公開版沒有 assets/、references/，模板在資料夾第一層，提示詞已經把規範換進去
ALIGN_PATHS = [
    ('用法：align_check.py <index.html> <kit 資料夾>', '用法：python3 scripts/align_check.py <index.html> .（在網站資料夾裡執行）'),
    ("kit + '/assets/template.html'", "kit + '/template.html'"),
    ("pr = io.open(kit + '/references/prompt.md', encoding='utf-8').read()\n"
     "sc = io.open(kit + '/references/schema.md', encoding='utf-8').read().strip()\n"
     "want = pr.replace('{{SCHEMA}}', sc)", "want = io.open(kit + '/提示詞.md', encoding='utf-8').read()"),
]

def lit(s):
    # 與考前小窩 index.html 的 lit() 相同：JSON 字串，再擋 </、<!--、<script
    j = json.dumps(s, ensure_ascii=False)
    return j.replace('</', '<\\/').replace('<!--', '\\u003c!--').replace('<script', '\\u003cscript')

def rd(p):
    return io.open(p, encoding='utf-8').read()

def wr(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with io.open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(s)

def build_skill(src, dst):
    prompt = rd(os.path.join(src, 'references', 'prompt.md'))
    schema = rd(os.path.join(src, 'references', 'schema.md'))
    tpl = rd(os.path.join(src, 'assets', 'template.html'))
    if prompt.count('{{SCHEMA}}') != 1:
        sys.exit('%s: prompt.md 的 {{SCHEMA}} 應該剛好一個' % src)
    if tpl.count(SLOT) != 1:
        sys.exit('%s: template.html 找不到空的提示詞欄位' % src)
    full = schema.strip().join(prompt.split('{{SCHEMA}}'))

    if os.path.isdir(dst):
        shutil.rmtree(dst)
    wr(os.path.join(dst, '提示詞.md'), full)
    wr(os.path.join(dst, 'template.html'), tpl.replace(SLOT, '/*PROMPT*/' + lit(full) + '/*/PROMPT*/'))
    shutil.copyfile(os.path.join(src, 'references', 'schema.md'), os.path.join(dst, 'data-json規範.md'))
    shutil.copyfile(os.path.join(src, 'references', 'example-data.json'), os.path.join(dst, 'example-data.json'))
    for sub, srcsub, ext in [('themes', os.path.join('assets', 'themes'), '.css'), ('scripts', 'scripts', '.py')]:
        os.makedirs(os.path.join(dst, sub), exist_ok=True)
        for fn in sorted(os.listdir(os.path.join(src, srcsub))):
            if fn.endswith(ext):
                shutil.copyfile(os.path.join(src, srcsub, fn), os.path.join(dst, sub, fn))
    ac = os.path.join(dst, 'scripts', 'align_check.py')
    code = rd(ac)
    for a, b in ALIGN_PATHS:
        if code.count(a) != 1:
            sys.exit('%s: align_check.py 找不到要改的路徑「%s」，請更新 make_dist.py 的 ALIGN_PATHS' % (src, a.split('\n')[0]))
        code = code.replace(a, b)
    wr(ac, code)
    return len(full)

def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    master, public = sys.argv[1], sys.argv[2]
    for k in SKILLS:
        n = build_skill(os.path.join(master, 'skills', k), os.path.join(public, k))
        print('%-24s 完整提示詞 %d 字 → %s' % (k, n, os.path.join(public, k)))
    for a, b in ROOT_FILES:
        wr(os.path.join(public, b), rd(os.path.join(master, a)))
        print('%-24s → %s' % (os.path.basename(b), os.path.join(public, b)))

if __name__ == '__main__':
    main()
