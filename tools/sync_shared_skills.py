#!/usr/bin/env python3
"""雙向同步共享技能：最新者勝（3-way hash 比對 + 最後修改時間）。

兩個 repo（清單見 tools/shared-skills.json 的 peer_repo）各放一份同樣的腳本，
各自每天跑一次，把對方較新的版本搬進本機。規則：

  1. 兩邊一樣                 → 不動（只把 base_hash 對齊）
  2. 只有對方改過（本機=base）→ 用對方版本蓋過本機
  3. 只有本機改過（對方=base）→ 不動，等對方那邊的排程來拉
  4. 兩邊都改過（衝突）       → 比「最後一次修改該 skill 的 commit 時間」，
                                 較新的那版勝；對方較新就蓋過本機，
                                 本機較新就不動（對方那邊會用本機版本蓋過去）

「最後修改時間」＝ `git log -1 --format=%ct -- skills/<名稱>` 的 committer 時間，
也就是那次修改真正進到 main 的時間（合併 PR 時就是合併時間）。
時間完全相同時，比 hash 字串，較大的勝（兩邊算出來一定一樣，不會互相蓋來蓋去）。

被蓋過的版本不會消失：它還在被蓋那邊的 git 歷史裡，commit 訊息會寫出被蓋版本的
commit，要找回時 `git show <commit>:skills/<名稱>/SKILL.md` 即可。

usage:
  python3 tools/sync_shared_skills.py --check [--peer-dir DIR]
  python3 tools/sync_shared_skills.py --apply [--peer-dir DIR] [--commit-msg FILE]
  python3 tools/sync_shared_skills.py --init-base

--peer-dir 必須是對方 repo 的完整 git clone（要能查歷史）。
--commit-msg 會寫入這次同步的 commit 訊息（沒有變更就不寫檔）。

Exit codes:
  0: 已同步、僅本機較新，或 --apply 成功完成（含無需更新）
  1: 發生錯誤（例如缺少技能資料夾、無法 clone 對方）
  2: （僅 --check）對方有要搬進來的版本
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
CONFIG_PATH = os.path.join(ROOT, 'tools', 'shared-skills.json')
IGNORE_NAMES = {'.DS_Store', '__pycache__', '.git'}
TW = timezone(timedelta(hours=8))


def hash_dir(path: str) -> str:
    if not os.path.isdir(path):
        return ''
    h = hashlib.sha256()
    files = []
    for dirpath, dirs, filenames in os.walk(path):
        dirs[:] = sorted(d for d in dirs if d not in IGNORE_NAMES)
        for fn in sorted(filenames):
            if fn in IGNORE_NAMES or fn.endswith('.pyc'):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, path).replace(os.sep, '/')
            files.append((rel, full))
    files.sort(key=lambda x: x[0])
    for rel, full in files:
        h.update(rel.encode('utf-8'))
        h.update(b'\x00')
        with open(full, 'rb') as f:
            h.update(f.read())
        h.update(b'\x00')
    return h.hexdigest()


def load_config() -> dict:
    with open(CONFIG_PATH, encoding='utf-8') as f:
        return json.load(f)


def save_config(cfg: dict) -> None:
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.write('\n')


def clone_peer(peer_repo: str, peer_branch: str) -> str:
    tmp = tempfile.mkdtemp(prefix='peer-skills-')
    url = f'https://github.com/{peer_repo}.git'
    r = subprocess.run(
        ['git', 'clone', '--filter=blob:none', '--branch', peer_branch, url, tmp],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        shutil.rmtree(tmp, ignore_errors=True)
        print(f'❌ 無法 clone 對方 repo ({peer_repo}@{peer_branch})：\n{r.stderr.strip()}', file=sys.stderr)
        sys.exit(1)
    return tmp


def last_change(repo_dir: str, name: str):
    """回傳 (committer 時間戳, commit sha)：最後一次修改 skills/<name> 的 commit。"""
    r = subprocess.run(
        ['git', '-C', repo_dir, 'log', '-1', '--format=%ct %H', '--', f'skills/{name}'],
        capture_output=True,
        text=True,
    )
    out = r.stdout.strip()
    if r.returncode != 0 or not out:
        return 0, ''
    ts, sha = out.split()
    return int(ts), sha


def fmt_ts(ts: int) -> str:
    if not ts:
        return '（查不到）'
    return datetime.fromtimestamp(ts, TW).strftime('%Y-%m-%d %H:%M（台灣時間）')


def copy_skill_dir(src: str, dst: str) -> None:
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns(*IGNORE_NAMES, '*.pyc'))


def main() -> int:
    parser = argparse.ArgumentParser(description='雙向同步共享技能（最新者勝）')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true', help='只比對，不修改檔案')
    mode.add_argument('--apply', action='store_true', help='把對方較新的版本搬進本機並更新 base_hash')
    mode.add_argument('--init-base', action='store_true', help='以目前本機內容重新計算並寫入 base_hash')
    parser.add_argument('--peer-dir', help='已在本機完整 clone 好的對方 repo 路徑（省略則自動 clone）')
    parser.add_argument('--commit-msg', help='把這次同步的 commit 訊息寫到這個檔案')
    args = parser.parse_args()

    cfg = load_config()
    skills = cfg.get('skills', {})

    if args.init_base:
        for name in sorted(skills):
            local_dir = os.path.join(ROOT, 'skills', name)
            h = hash_dir(local_dir)
            if not h:
                print(f'❌ 找不到本機技能資料夾：skills/{name}', file=sys.stderr)
                return 1
            skills[name]['base_hash'] = h
            print(f'✅ {name}: base_hash = {h[:12]}...')
        save_config(cfg)
        return 0

    peer_repo = cfg['peer_repo']
    peer_branch = cfg.get('peer_branch', 'main')
    tmp_dir = None
    try:
        peer_root = os.path.abspath(args.peer_dir) if args.peer_dir else clone_peer(peer_repo, peer_branch)
        if not args.peer_dir:
            tmp_dir = peer_root
        peer_head = subprocess.run(
            ['git', '-C', peer_root, 'rev-parse', '--short=7', 'HEAD'], capture_output=True, text=True
        ).stdout.strip()

        errors = []
        updates = []  # (name, peer_dir, local_dir, rh, note)
        cfg_changed = False

        for name in sorted(skills):
            base = skills[name].get('base_hash', '')
            local_dir = os.path.join(ROOT, 'skills', name)
            peer_dir = os.path.join(peer_root, 'skills', name)
            lh = hash_dir(local_dir)
            rh = hash_dir(peer_dir)

            if not lh or not rh:
                errors.append(f'{name}：缺少技能資料夾（本機={bool(lh)}, 對方={bool(rh)}）')
                continue

            if lh == rh:
                print(f'✅ {name}：兩邊一樣 ({lh[:12]})')
                if base != lh and args.apply:
                    skills[name]['base_hash'] = lh
                    cfg_changed = True
                continue

            if lh == base:
                print(f'⬇️  {name}：只有對方 ({peer_repo}) 改過 ({rh[:12]})，搬進本機')
                _, psha = last_change(peer_root, name)
                updates.append((name, peer_dir, local_dir, rh,
                                f'{name}：搬入 {peer_repo} 的新版（來源 commit {psha[:7]}）。'))
                continue

            if rh == base:
                print(f'⬆️  {name}：只有本機改過 ({lh[:12]})，不動，等對方來拉')
                continue

            # 兩邊都改過：最新者勝
            lts, lsha = last_change(ROOT, name)
            pts, psha = last_change(peer_root, name)
            if (pts, rh) > (lts, lh):
                print(f'🔀 {name}：兩邊都改過，對方較新（對方 {fmt_ts(pts)} > 本機 {fmt_ts(lts)}），用對方版本蓋過本機')
                note = (
                    f'{name}：兩邊都改過，依「最新者勝」用 {peer_repo} 的版本'
                    f'（commit {psha[:7]}，{fmt_ts(pts)}）蓋過本機版本'
                    f'（被蓋掉的是本機 commit {lsha[:7]}，{fmt_ts(lts)}；'
                    f'要找回：git show {lsha[:7]}:skills/{name}/SKILL.md）。'
                )
                updates.append((name, peer_dir, local_dir, rh, note))
            else:
                print(f'🔀 {name}：兩邊都改過，本機較新（本機 {fmt_ts(lts)} ≥ 對方 {fmt_ts(pts)}），'
                      f'不動，對方那邊會用本機版本蓋過去')

        if errors:
            for e in errors:
                print(f'❌ {e}', file=sys.stderr)
            return 1

        if args.check:
            return 2 if updates else 0

        notes = []
        for name, peer_dir, local_dir, rh, note in updates:
            copy_skill_dir(peer_dir, local_dir)
            skills[name]['base_hash'] = rh
            cfg_changed = True
            notes.append(note)
            print(f'✅ 已將 {name} 換成 {peer_repo} 的版本 ({rh[:12]})')
        if cfg_changed:
            save_config(cfg)
            if args.commit_msg:
                if notes:
                    title = 'sync: 同步共享技能（' + '、'.join(u[0] for u in updates) + '）'
                    body = '\n'.join(f'- {n}' for n in notes)
                else:
                    title = 'sync: 共享技能兩邊已一致，更新比對基準'
                    body = '- 只更新 tools/shared-skills.json 的 base_hash，技能內容沒變。'
                with open(args.commit_msg, 'w', encoding='utf-8') as f:
                    f.write(f'{title}\n\n{body}\n\n對方 repo：{peer_repo}@{peer_head}\n')
        return 0
    finally:
        if tmp_dir:
            shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())
