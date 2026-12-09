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
  scripts/*.py      scripts/*.py
另外把 tools/oss-AGENTS.md 複製成 PUBLIC_ROOT/AGENTS.md（給 AI 工具看的使用說明）。
PUBLIC_ROOT 的 README.md 等其他檔案不動。正本根目錄的 AGENTS.md 等檔案不會直接覆蓋。
"""
import io, json, os, shutil, sys

SKILLS = ['exam-quiz-site', 'interactive-review-site', 'image-id-drill-site']
SLOT = '/*PROMPT*/""/*/PROMPT*/'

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
    return len(full)

def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    master, public = sys.argv[1], sys.argv[2]
    for k in SKILLS:
        n = build_skill(os.path.join(master, 'skills', k), os.path.join(public, k))
        print('%-24s 完整提示詞 %d 字 → %s' % (k, n, os.path.join(public, k)))
    shutil.copyfile(os.path.join(master, 'tools', 'oss-AGENTS.md'), os.path.join(public, 'AGENTS.md'))
    print('%-24s → %s' % ('AGENTS.md', os.path.join(public, 'AGENTS.md')))

if __name__ == '__main__':
    main()
