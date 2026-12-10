#!/usr/bin/env python3
"""雙向同步共享技能（3-way hash 比對，防止雙邊衝突誤覆蓋）。

usage:
  python3 tools/sync_shared_skills.py --check [--peer-dir DIR]
  python3 tools/sync_shared_skills.py --apply [--peer-dir DIR]
  python3 tools/sync_shared_skills.py --init-base

Exit codes:
  0: 已同步、僅本機較新，或 --apply 成功完成（含無需更新）
  1: 偵測到雙邊衝突或發生錯誤
  2: （僅 --check）對方有較新版本可安全拉取
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
CONFIG_PATH = os.path.join(ROOT, 'tools', 'shared-skills.json')
IGNORE_NAMES = {'.DS_Store', '__pycache__', '.git'}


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
        ['git', 'clone', '--depth', '1', '--branch', peer_branch, url, tmp],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        shutil.rmtree(tmp, ignore_errors=True)
        print(f'❌ 無法 clone 對方 repo ({peer_repo}@{peer_branch})：\n{r.stderr.strip()}', file=sys.stderr)
        sys.exit(1)
    return tmp


def copy_skill_dir(src: str, dst: str) -> None:
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns(*IGNORE_NAMES, '*.pyc'))


def main() -> int:
    parser = argparse.ArgumentParser(description='雙向同步共享技能（3-way hash 比對）')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true', help='只比對三方 hash，不修改檔案')
    mode.add_argument('--apply', action='store_true', help='若對方較新且無衝突，覆蓋本機並更新 base_hash')
    mode.add_argument('--init-base', action='store_true', help='以目前本機內容重新計算並寫入 base_hash')
    parser.add_argument('--peer-dir', help='已在本機 clone 好的對方 repo 路徑（省略則自動 clone）')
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

        conflicts = []
        updates = []
        cfg_changed = False

        for name in sorted(skills):
            base = skills[name].get('base_hash', '')
            local_dir = os.path.join(ROOT, 'skills', name)
            peer_dir = os.path.join(peer_root, 'skills', name)
            lh = hash_dir(local_dir)
            rh = hash_dir(peer_dir)

            if not lh or not rh:
                conflicts.append(f'{name}：缺少技能資料夾（local={bool(lh)}, peer={bool(rh)}）')
                continue

            if lh == rh:
                print(f'✅ {name}：兩邊已同步 ({lh[:12]})')
                if base != lh and args.apply:
                    skills[name]['base_hash'] = lh
                    cfg_changed = True
            elif lh == base and rh != base:
                print(f'⬇️  {name}：對方 ({peer_repo}) 有新版 ({rh[:12]})，本機未改動，可安全同步')
                updates.append((name, peer_dir, local_dir, rh))
            elif rh == base and lh != base:
                print(f'⬆️  {name}：本機有新版 ({lh[:12]})，對方尚未同步（不覆蓋）')
            else:
                print(f'❌ {name}：偵測到雙邊衝突！local={lh[:12]} peer={rh[:12]} base={base[:12]}')
                conflicts.append(name)

        if conflicts:
            print('\n❌ 發現雙邊衝突，已中止同步。請人工合併後在兩邊執行 --init-base。', file=sys.stderr)
            return 1

        if args.check:
            return 2 if updates else 0

        if args.apply:
            for name, peer_dir, local_dir, rh in updates:
                copy_skill_dir(peer_dir, local_dir)
                skills[name]['base_hash'] = rh
                cfg_changed = True
                print(f'✅ 已將 {name} 同步至 {peer_repo} 最新版 ({rh[:12]})')
            if cfg_changed:
                save_config(cfg)
            return 0

        return 0
    finally:
        if tmp_dir:
            shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())
