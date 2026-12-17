#!/usr/bin/env python3
"""List DefineFont2/3 fonts in a SWF with correct code-table parsing.
DefineFont2: id(2) flags(1) lang(1) nameLen(1) name numGlyphs(2) OffsetTable[n] CodeTableOffset
(offsets are relative to the START of OffsetTable) GlyphShapes CodeTable[n]. flags: 0x80 layout,
0x08 wide offsets, 0x04 wide codes."""
import struct, sys, zlib


def body(path):
    d = open(path, 'rb').read()
    if d[:3] == b'FWS': return d[8:]
    if d[:3] == b'CWS': return zlib.decompress(d[8:])
    sys.exit('unsupported swf signature %r' % d[:3])


def tags(b):
    nb = b[0] >> 3; p = (5 + nb * 4 + 7) // 8 + 4
    while p + 2 <= len(b):
        tc = struct.unpack_from('<H', b, p)[0]; p += 2; c = tc >> 6; l = tc & 63
        if l == 63: l = struct.unpack_from('<I', b, p)[0]; p += 4
        yield c, b[p:p + l]
        p += l
        if c == 0: return


def fonts(path):
    for c, d in tags(body(path)):
        if c not in (48, 75): continue
        fid = struct.unpack_from('<H', d, 0)[0]; fl = d[2]; q = 4
        n = d[q]; q += 1
        name = d[q:q + n].rstrip(b'\0').decode('latin-1'); q += n
        ng = struct.unpack_from('<H', d, q)[0]; q += 2
        osz = 4 if fl & 8 else 2
        if ng == 0:  # placeholder font with no glyphs
            yield fid, name, 0, fl, [0]; continue
        cto = struct.unpack_from('<I' if osz == 4 else '<H', d, q + ng * osz)[0]
        t = q + cto
        cs = [struct.unpack_from('<H', d, t + 2 * i)[0] for i in range(ng)] if fl & 4 else list(d[t:t + ng])
        yield fid, name, ng, fl, cs


if __name__ == '__main__':
    for path in sys.argv[1:]:
        print('==', path)
        for fid, name, ng, fl, cs in fonts(path):
            s = set(cs)
            lat = sum(1 for x in s if 0x41 <= x <= 0x7a)
            ar = sum(1 for x in s if 0x600 <= x <= 0x6ff or 0xfb50 <= x <= 0xfdff or 0xfe70 <= x <= 0xfeff)
            print(f'  id={fid:<5} {name!r:30} glyphs={ng:<6} flags={fl:#04x} latin={lat:<3} arabic={ar:<3} range={min(s):#x}-{max(s):#x}')
