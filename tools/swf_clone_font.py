#!/usr/bin/env python3
"""Add a bold/regular twin of a font to the gameswf font library (fonts.swf).

gameswf swaps each embedded font for the fonts.swf font with the same name AND bold flag.
A style missing from fonts.swf keeps the embedded font, which has no Arabic -> boxes (B001).

  swf_clone_font.py in.swf out.swf --src-id 1 --bold 1 [--name 'Other Name']
Clones DefineFont2 + DefineFontName + DefineEditText + PlaceObject2 of --src-id with new
character ids and depth, flipping the bold flag.
"""
import argparse, struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from swf_font_inject import SWF


def clone(data, src_id, bold, name=None):
    s = SWF(data)
    ids = [struct.unpack_from('<H', d)[0] for c, d, _ in s.tags if c in (48, 75, 37)]
    depths = [struct.unpack_from('<H', d, 1)[0] for c, d, _ in s.tags if c == 26]
    fid, tid, depth = max(ids) + 1, max(ids) + 2, max(depths) + 1
    font = [d for c, d, _ in s.tags if c == 48 and struct.unpack_from('<H', d)[0] == src_id][0]
    fname = [d for c, d, _ in s.tags if c == 88 and struct.unpack_from('<H', d)[0] == src_id][0]
    # the EditText that uses src_id: fontID sits right after RECT + 2 flag bytes
    def et_font(d):
        nb = d[2] >> 3; q = 2 + (5 + nb * 4 + 7) // 8
        return q + 2 if d[q] & 1 else None
    et = [d for c, d, _ in s.tags if c == 37 and et_font(d) and struct.unpack_from('<H', d, et_font(d))[0] == src_id][0]
    po = [d for c, d, _ in s.tags if c == 26 and struct.unpack_from('<H', d, 3)[0] == struct.unpack_from('<H', et)[0]][0]
    flags = (font[2] | 1) if bold else (font[2] & ~1)
    new_font = struct.pack('<HB', fid, flags) + font[3:]
    new_name = struct.pack('<H', fid) + fname[2:]
    if name:  # DefineFont2: lang(1) nameLen(1) name; DefineFontName: name\0 copyright\0
        nb = name.encode('latin-1') + b'\0'
        new_font = new_font[:4] + bytes([len(nb)]) + nb + new_font[5 + new_font[4]:]
        new_name = new_name[:2] + nb + new_name[new_name.index(0, 2) + 1:]
    q = et_font(et)
    new_et = struct.pack('<H', tid) + et[2:q] + struct.pack('<H', fid) + et[q + 2:]
    new_po = po[:1] + struct.pack('<HH', depth, tid) + po[5:]
    end = next(i for i, t in enumerate(s.tags) if t[0] == 1)  # before ShowFrame
    s.tags[end:end] = [[48, new_font, None], [88, new_name, None], [37, new_et, None], [26, new_po, None]]
    return s.dump(), fid


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('inp'); ap.add_argument('out')
    ap.add_argument('--src-id', type=int, required=True)
    ap.add_argument('--bold', type=int, choices=(0, 1), required=True)
    ap.add_argument('--name', help='name of the clone (default: same as source)')
    a = ap.parse_args()
    out, fid = clone(open(a.inp, 'rb').read(), a.src_id, a.bold, a.name)
    # self-check: the new font parses back with the same glyphs and the flipped flag
    s2 = SWF(out)
    f = [d for c, d, _ in s2.tags if c == 48 and struct.unpack_from('<H', d)[0] == fid][0]
    src = [d for c, d, _ in s2.tags if c == 48 and struct.unpack_from('<H', d)[0] == a.src_id][0]
    assert f[5 + f[4]:] == src[5 + src[4]:] and (f[2] & 1) == a.bold
    assert f[5:5 + f[4]].rstrip(b'\0').decode('latin-1') == (a.name or src[5:5 + src[4]].rstrip(b'\0').decode('latin-1'))
    open(a.out, 'wb').write(out)
    print('ok: font id', fid, 'bold' if a.bold else 'regular', '->', a.out)
