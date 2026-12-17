#!/usr/bin/env python3
# Installs the patch next to this script into GAME_DIR. Usage: python install.py "GAME_DIR" [--force]
import hashlib, json, os, shutil, sys
here = os.path.dirname(os.path.abspath(__file__))
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()
if len(sys.argv) < 2:
    sys.exit('usage: python install.py "GAME_DIR" [--force]')
game, force = sys.argv[1], '--force' in sys.argv
m = json.load(open(os.path.join(here, 'manifest.json'), encoding='utf-8'))
bad = []
for rel, e in m['files'].items():
    p = os.path.join(game, rel)
    if e['original'] and os.path.isfile(p) and sha(p) not in (e['original'], e['patched']):
        bad.append(rel)
    if e['original'] and not os.path.isfile(p):
        bad.append(rel + ' (missing)')
if bad and not force:
    sys.exit('game version differs from the one this patch was made for:\n  ' + '\n  '.join(bad[:20]) +
             '\nupdate the patch or use --force at your own risk')
bk = os.path.join(game, '_arabic_patch_backup')
for rel, e in m['files'].items():
    dst = os.path.join(game, rel)
    if os.path.isfile(dst) and not os.path.isfile(os.path.join(bk, rel)) and e['original'] and sha(dst) != e['patched']:
        os.makedirs(os.path.dirname(os.path.join(bk, rel)), exist_ok=True)
        shutil.copy2(dst, os.path.join(bk, rel))
    os.makedirs(os.path.dirname(dst) or '.', exist_ok=True)
    shutil.copy2(os.path.join(here, 'files', rel), dst)
    if sha(dst) != e['patched']:
        sys.exit('verify failed: ' + rel)
print('installed %d files, backup in %s' % (len(m['files']), bk))
