#!/usr/bin/env python3
"""Install / restore an in-game test set. Run from the project root.

  testinst.py install MANIFEST.json     every game file must equal its 01_original snapshot first
  testinst.py restore MANIFEST.json     copy the snapshots back, verify SHA256
  testinst.py status  MANIFEST.json     original / test / other, per file

MANIFEST: {"game_dir": "...", "original": "01_original/<ver>", "files": {"<game rel path>": "<build file>"}}
"""
import hashlib, json, shutil, subprocess, sys


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main():
    cmd, man = sys.argv[1], json.load(open(sys.argv[2], encoding='utf-8'))
    game, orig = man['game_dir'], man['original']
    files = {rel: (f'{game}/{rel}', f'{orig}/{rel}', build) for rel, build in man['files'].items()}
    if cmd in ('install', 'restore') and subprocess.run(['pgrep', '-f', 'BioshockHD'], capture_output=True).returncode == 0:
        sys.exit('the game is running: close it first')
    if cmd == 'status':
        for rel, (g, o, b) in files.items():
            s = sha(g)
            print(f"{'original' if s == sha(o) else 'TEST' if s == sha(b) else 'OTHER':9} {rel}")
    elif cmd == 'install':
        bad = [rel for rel, (g, o, b) in files.items() if sha(g) != sha(o)]
        if bad:
            sys.exit(f'not original (restore first): {bad}')
        for rel, (g, o, b) in files.items():
            shutil.copyfile(b, g)
            assert sha(g) == sha(b), rel
            print('installed', rel)
    elif cmd == 'restore':
        for rel, (g, o, b) in files.items():
            shutil.copyfile(o, g)
            assert sha(g) == sha(o), rel
            print('restored ', rel)
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
