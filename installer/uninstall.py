#!/usr/bin/env python3
# Restores the original files from the backup. Usage: python uninstall.py "GAME_DIR"
import json, os, shutil, sys
here = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) < 2:
    sys.exit('usage: python uninstall.py "GAME_DIR"')
game = sys.argv[1]
m = json.load(open(os.path.join(here, 'manifest.json'), encoding='utf-8'))
bk = os.path.join(game, '_arabic_patch_backup')
n = 0
for rel, e in m['files'].items():
    dst, src = os.path.join(game, rel), os.path.join(bk, rel)
    if e['original'] and os.path.isfile(src):
        shutil.copy2(src, dst); n += 1
    elif not e['original'] and os.path.isfile(dst):
        os.remove(dst); n += 1
print('restored/removed %d files. You can delete %s' % (n, bk))
