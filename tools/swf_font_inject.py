#!/usr/bin/env python3
"""Append Arabic glyphs from a TTF/OTF to DefineFont2/3 fonts inside a SWF (gameswf / Flash).

  roundtrip in.swf                     parse + rebuild every font tag unchanged -> must be byte-identical
  inspect   in.swf                     fonts, cap height, fill side and outer-contour orientation
  inject    in.swf out.swf --ttf F --codes 0621-064A,FE70-FEFC [--ttf-bold F] [--font NAME]...
            [--scale auto|X] [--merge-overlaps]   (codes already in a font are skipped)

New glyphs are APPENDED: existing glyph indices never move, so per-glyph caches (gameswf .gsc
texture glyphs) still point at the same glyphs; new indices have no cached texture and are drawn
from their outlines. Glyph coordinates: SWF space (y down), DefineFont2 EM 1024, DefineFont3 20480.
"""
import argparse, math, struct, sys, zlib

# ---------------------------------------------------------------- SWF container

class SWF:
    def __init__(self, data):
        self.sig, self.ver = data[:3], data[3]
        if self.sig == b'FWS':
            body = data[8:]
        elif self.sig == b'CWS':
            body = zlib.decompress(data[8:])
        else:
            sys.exit('unsupported SWF signature %r' % self.sig)
        nb = body[0] >> 3
        hl = (5 + nb * 4 + 7) // 8 + 4
        self.head, self.tags, p = body[:hl], [], hl
        while p < len(body):
            s = p
            tc = struct.unpack_from('<H', body, p)[0]; p += 2
            c, l = tc >> 6, tc & 63
            if l == 63:
                l = struct.unpack_from('<I', body, p)[0]; p += 4
            self.tags.append([c, body[p:p + l], body[s:p + l]])  # code, data, raw (None = rebuilt)
            p += l
            if c == 0:
                break
        self.trailer = body[p:]

    def body(self):
        out = [self.head]
        for c, d, raw in self.tags:
            out.append(raw if raw is not None else struct.pack('<HI', (c << 6) | 63, len(d)) + d)
        return b''.join(out) + self.trailer

    def dump(self):
        body = self.body()
        hdr = self.sig + bytes([self.ver]) + struct.pack('<I', 8 + len(body))
        return hdr + (zlib.compress(body, 9) if self.sig == b'CWS' else body)


# ---------------------------------------------------------------- bits

class BR:
    def __init__(self, d): self.d, self.p = d, 0
    def u(self, n):
        v = 0
        for _ in range(n):
            v = (v << 1) | ((self.d[self.p >> 3] >> (7 - (self.p & 7))) & 1); self.p += 1
        return v
    def s(self, n):
        v = self.u(n)
        return v - (1 << n) if n and v & (1 << (n - 1)) else v


class BW:
    def __init__(self): self.acc, self.n, self.out = 0, 0, bytearray()
    def u(self, v, n):
        for i in range(n - 1, -1, -1):
            self.acc = (self.acc << 1) | ((v >> i) & 1); self.n += 1
            if self.n == 8:
                self.out.append(self.acc); self.acc = self.n = 0
    def s(self, v, n): self.u(v & ((1 << n) - 1), n)
    def flush(self):
        if self.n:
            self.out.append(self.acc << (8 - self.n)); self.acc = self.n = 0
        return bytes(self.out)


def sbits(*vals):
    n = 1
    for v in vals:
        while not -(1 << (n - 1)) <= v < (1 << (n - 1)):
            n += 1
    return n


def rect_bytes(xmin, xmax, ymin, ymax):
    n = sbits(xmin, xmax, ymin, ymax)
    w = BW(); w.u(n, 5)
    for v in (xmin, xmax, ymin, ymax):
        w.s(v, n)
    return w.flush()


# ---------------------------------------------------------------- shapes
# contour = [start(x, y), [(ctrl or None, end), ...]]

def decode_shape(b):
    r = BR(b); nf, nl = r.u(4), r.u(4)
    contours, cur, fill = [], (0, 0), {}
    while True:
        if r.u(1) == 0:
            fl = r.u(5)
            if fl == 0:
                break
            ns, ls, f1, f0, mv = [(fl >> i) & 1 for i in (4, 3, 2, 1, 0)]
            if mv:
                mb = r.u(5); cur = (r.s(mb), r.s(mb)); contours.append([cur, []])
            if f0: fill.setdefault('f0', r.u(nf))
            if f1: fill.setdefault('f1', r.u(nf))
            if ls: r.u(nl)
            if ns: raise ValueError('glyph with new styles')
        else:
            if not contours:
                contours.append([cur, []])
            if r.u(1):
                n = r.u(4) + 2
                if r.u(1): dx, dy = r.s(n), r.s(n)
                elif r.u(1): dx, dy = 0, r.s(n)
                else: dx, dy = r.s(n), 0
                cur = (cur[0] + dx, cur[1] + dy); contours[-1][1].append((None, cur))
            else:
                n = r.u(4) + 2
                cx, cy, ax, ay = r.s(n), r.s(n), r.s(n), r.s(n)
                c = (cur[0] + cx, cur[1] + cy); cur = (c[0] + ax, c[1] + ay)
                contours[-1][1].append((c, cur))
    return contours, fill


def encode_shape(contours, fill_key):
    w = BW(); w.u(1, 4); w.u(0, 4)  # NumFillBits=1, NumLineBits=0
    first = True
    for start, segs in contours:
        f0, f1 = first and fill_key == 'f0', first and fill_key == 'f1'
        w.u(0, 1); w.u(0, 1); w.u(0, 1); w.u(int(f1), 1); w.u(int(f0), 1); w.u(1, 1)
        mb = sbits(*start); w.u(mb, 5); w.s(start[0], mb); w.s(start[1], mb)
        if f0: w.u(1, 1)
        if f1: w.u(1, 1)
        first, cur = False, start
        for ctrl, end in segs:
            if ctrl is None:
                dx, dy = end[0] - cur[0], end[1] - cur[1]
                if dx == dy == 0:
                    continue
                w.u(1, 1); w.u(1, 1)
                if dx and dy:
                    n = max(2, sbits(dx, dy)); w.u(n - 2, 4); w.u(1, 1); w.s(dx, n); w.s(dy, n)
                else:
                    v = dy if dx == 0 else dx
                    n = max(2, sbits(v)); w.u(n - 2, 4); w.u(0, 1); w.u(int(dx == 0), 1); w.s(v, n)
            else:
                d = (ctrl[0] - cur[0], ctrl[1] - cur[1], end[0] - ctrl[0], end[1] - ctrl[1])
                if not any(d):
                    continue
                n = max(2, sbits(*d)); w.u(1, 1); w.u(0, 1); w.u(n - 2, 4)
                for v in d:
                    w.s(v, n)
            cur = end
    w.u(0, 6)
    return w.flush()


def area(contour):
    start, segs = contour
    pts = [start] + [p for c, e in segs for p in ((c, e) if c else (e,))]
    return sum(pts[i][0] * pts[i - 1][1] - pts[i - 1][0] * pts[i][1] for i in range(len(pts))) / 2


def reverse(contour):
    start, segs = contour
    nodes = [start] + [e for _, e in segs]
    ctrls = [c for c, _ in segs]
    return [nodes[-1], [(ctrls[i], nodes[i]) for i in range(len(segs) - 1, -1, -1)]]


def merge_overlaps(contours, tol):
    """Union of overlapping contours (nonzero rule) -> non-overlapping line contours, or None if
    nothing overlaps. gameswf fills glyphs even-odd, so the overlaps that variable/modern fonts
    keep (strokes drawn as separate overlapping contours) would render as holes.
    shortcut: curves are flattened to lines (error <= tol) only in glyphs that overlap;
    collinear overlapping edges are split but not otherwise special-cased."""
    import numpy as np
    pts = []  # flattened polygon segments (x0, y0, x1, y1)
    for start, segs in contours:
        cur = start
        for c, e in segs:
            if c:
                dev = math.hypot(cur[0] - 2 * c[0] + e[0], cur[1] - 2 * c[1] + e[1]) / 4
                n = max(1, math.ceil(math.sqrt(dev / tol)))
                for i in range(1, n + 1):
                    t = i / n
                    q = ((1 - t) ** 2 * cur[0] + 2 * (1 - t) * t * c[0] + t * t * e[0],
                         (1 - t) ** 2 * cur[1] + 2 * (1 - t) * t * c[1] + t * t * e[1])
                    pts.append((*pts[-1][2:], *q) if i > 1 else (*cur, *q))
            else:
                pts.append((*cur, *e))
            cur = e
    S = np.array([p for p in pts if p[:2] != p[2:]], float)
    if len(S) < 2:
        return None
    P, D = S[:, :2], S[:, 2:] - S[:, :2]
    # pairwise intersections: P_i + t D_i = P_j + u D_j
    den = D[:, None, 0] * D[None, :, 1] - D[:, None, 1] * D[None, :, 0]
    W = P[None, :, :] - P[:, None, :]
    with np.errstate(divide='ignore', invalid='ignore'):
        t = (W[..., 0] * D[None, :, 1] - W[..., 1] * D[None, :, 0]) / den
        u = (W[..., 0] * D[:, None, 1] - W[..., 1] * D[:, None, 0]) / den
    e = 1e-9
    hit = (np.abs(den) > e) & (t > e) & (t < 1 - e) & (u > -e) & (u < 1 + e)
    splits = [[0.0, 1.0] for _ in S]
    for i, j in zip(*np.nonzero(hit)):
        splits[i].append(float(t[i, j]))
    # collinear overlaps: split each at the other's endpoints
    L2 = (D ** 2).sum(1)
    col = (np.abs(den) <= e) & (np.abs(W[..., 0] * D[:, None, 1] - W[..., 1] * D[:, None, 0]) <= e * 1e3)
    for i, j in zip(*np.nonzero(col)):
        for q in (P[j], P[j] + D[j]):
            tq = float(((q - P[i]) * D[i]).sum() / L2[i])
            if e < tq < 1 - e:
                splits[i].append(tq)
    sub, mid, nrm = [], [], []
    for i, ts in enumerate(splits):
        ts = sorted(set(ts))
        n = np.array([-D[i, 1], D[i, 0]]) / math.sqrt(L2[i])
        for a, b in zip(ts, ts[1:]):
            pa, pb = P[i] + a * D[i], P[i] + b * D[i]
            ra, rb = (round(pa[0]), round(pa[1])), (round(pb[0]), round(pb[1]))
            if ra != rb:
                sub.append((ra, rb)); mid.append(P[i] + (a + b) / 2 * D[i]); nrm.append(n)
    if not sub:
        return None
    M, N = np.array(mid), np.array(nrm)
    eps = tol * 1e-3

    def winding(Q):  # nonzero winding of points Q against all segments
        x0, y0, x1, y1 = (S[:, k][None, :] for k in range(4))
        qx, qy = Q[:, :1], Q[:, 1:]
        side = (x1 - x0) * (qy - y0) - (qx - x0) * (y1 - y0)
        up = (y0 <= qy) & (y1 > qy) & (side > 0)
        dn = (y1 <= qy) & (y0 > qy) & (side < 0)
        return up.sum(1) - dn.sum(1)
    wa, wb = winding(M + N * eps), winding(M - N * eps)
    keep = set()
    for (ra, rb), a, b in zip(sub, wa != 0, wb != 0):
        if a != b:
            keep.add((ra, rb) if a else (rb, ra))  # filled side always on the +normal side
    if len(keep) == len(sub) and not any(len(ts) > 2 for ts in splits):
        return None  # no overlap: keep the original curves
    out = {}
    for a, b in keep:
        out.setdefault(a, []).append(b)
    res = []
    while out:
        start = next(iter(out)); cur, segs = start, []
        while cur in out:
            nxt = out[cur].pop()
            if not out[cur]:
                del out[cur]
            segs.append((None, nxt)); cur = nxt
            if cur == start:
                break
        assert cur == start, 'merge_overlaps: open contour'
        res.append([start, segs])
    return res


def bbox(contours):
    pts = [p for s, segs in contours for p in [s] + [q for c, e in segs for q in ((c, e) if c else (e,))]]
    if not pts:
        return 0, 0, 0, 0
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), max(xs), min(ys), max(ys)


# ---------------------------------------------------------------- DefineFont2/3

class Font:
    def __init__(self, tag, d):
        self.tag = tag
        self.id, self.flags, self.lang = struct.unpack_from('<HBB', d, 0)
        n = d[4]; self.rawname = d[4:5 + n]; q = 5 + n
        self.name = d[5:5 + n].rstrip(b'\0').decode('latin-1')
        ng = struct.unpack_from('<H', d, q)[0]; q += 2
        self.empty = ng == 0
        if self.empty:  # placeholder font: no tables at all
            self.tail = d[q:]; return
        osz, fmt = (4, '<I') if self.flags & 8 else (2, '<H')
        t0 = q
        offs = [struct.unpack_from(fmt, d, t0 + i * osz)[0] for i in range(ng)]
        cto = struct.unpack_from(fmt, d, t0 + ng * osz)[0]
        self.shapes = [d[t0 + a:t0 + b] for a, b in zip(offs, offs[1:] + [cto])]
        q = t0 + cto
        if self.flags & 4:
            self.codes = list(struct.unpack_from('<%dH' % ng, d, q)); q += 2 * ng
        else:
            self.codes = list(d[q:q + ng]); q += ng
        self.adv = self.bounds = None
        if self.flags & 0x80:
            self.metrics = struct.unpack_from('<hhh', d, q); q += 6
            self.adv = list(struct.unpack_from('<%dh' % ng, d, q)); q += 2 * ng
            self.bounds = []
            for _ in range(ng):
                L = (5 + 4 * (d[q] >> 3) + 7) // 8
                self.bounds.append(d[q:q + L]); q += L
        self.tail = d[q:]  # kerning (layout fonts) or nothing

    def build(self):
        if self.empty:
            return struct.pack('<HBB', self.id, self.flags, self.lang) + self.rawname + b'\0\0' + self.tail
        ng = len(self.shapes)
        if not self.flags & 8 and (ng + 1) * 2 + sum(map(len, self.shapes)) > 0xFFFF:
            self.flags |= 8  # switch to 32-bit offsets
        osz, fmt = (4, '<I') if self.flags & 8 else (2, '<H')
        offs, o = [], (ng + 1) * osz
        for s in self.shapes:
            offs.append(o); o += len(s)
        out = [struct.pack('<HBB', self.id, self.flags, self.lang), self.rawname, struct.pack('<H', ng),
               b''.join(struct.pack(fmt, x) for x in offs), struct.pack(fmt, o), b''.join(self.shapes),
               struct.pack('<%d%s' % (ng, 'H' if self.flags & 4 else 'B'), *self.codes)]
        if self.flags & 0x80:
            out += [struct.pack('<hhh', *self.metrics), struct.pack('<%dh' % ng, *self.adv), b''.join(self.bounds)]
        out.append(self.tail)
        return b''.join(out)

    def glyph(self, code):
        return decode_shape(self.shapes[self.codes.index(code)]) if code in self.codes else None

    def reference(self):
        """cap height (from H/E/O/I) + fill side + sign of the outer contour area, from existing glyphs."""
        cap = None
        for ch in 'HEIO':
            g = self.glyph(ord(ch))
            if g and g[0]:
                cap = -bbox(g[0])[2]; break
        for ch in 'OoDBQ0abdegHE':
            g = self.glyph(ord(ch))
            if g and g[0] and g[1]:
                outer = max(g[0], key=lambda c: abs(area(c)))
                return cap, next(k for k, v in g[1].items() if v), area(outer) > 0
        sys.exit('font %r: no reference glyph' % self.name)


def fonts_of(swf):
    for t in swf.tags:
        if t[0] in (48, 75):
            yield t, Font(t[0], t[1])


# ---------------------------------------------------------------- TTF outlines

def ttf_loader(path):
    from fontTools.ttLib import TTFont
    from fontTools.pens.basePen import BasePen
    from fontTools.cu2qu import curve_to_quadratic

    class Collect(BasePen):
        def __init__(self, gs):
            super().__init__(gs); self.c = []
        def _moveTo(self, p): self.c.append([p, []])
        def _lineTo(self, p): self.c[-1][1].append((None, p))
        def _qCurveToOne(self, c, p): self.c[-1][1].append((c, p))
        def _curveToOne(self, c1, c2, p):
            q = curve_to_quadratic([self._getCurrentPoint(), c1, c2, p], 1.0)
            offs = q[1:-1]
            for i, off in enumerate(offs):
                on = p if i == len(offs) - 1 else ((off[0] + offs[i + 1][0]) / 2, (off[1] + offs[i + 1][1]) / 2)
                self.c[-1][1].append((off, on))
        def _closePath(self):
            s, segs = self.c[-1]
            if segs and segs[-1][1] != s:
                segs.append((None, s))
        _endPath = _closePath

    f = TTFont(path)
    cmap, gs = f.getBestCmap(), f.getGlyphSet()

    def get(code):
        g = cmap.get(code)
        if g is None:
            return None
        pen = Collect(gs); gs[g].draw(pen)
        return pen.c, gs[g].width
    get.cmap, get.upm = cmap, f['head'].unitsPerEm
    return get


def to_swf(contours, s, flip):
    out = []
    for start, segs in contours:
        T = lambda p: (round(p[0] * s), round(-p[1] * s))
        c = [T(start), [(T(c) if c else None, T(e)) for c, e in segs]]
        if c[1]:
            out.append(reverse(c) if flip else c)
    return out


# ---------------------------------------------------------------- commands

def parse_codes(spec):
    out = []
    for part in spec.split(','):
        a, _, b = part.strip().partition('-')
        out += range(int(a, 16), int(b or a, 16) + 1)
    return out


def cmd_roundtrip(a):
    raw = open(a.swf, 'rb').read(); swf = SWF(raw)
    bad = [f.name for t, f in fonts_of(swf) if f.build() != t[1]]
    body_ok = swf.body() == (raw[8:] if swf.sig == b'FWS' else zlib.decompress(raw[8:]))
    print('fonts rebuilt identical:', not bad, bad or '', '| swf body identical:', body_ok)
    sys.exit(0 if body_ok and not bad else 1)


def cmd_inspect(a):
    swf = SWF(open(a.swf, 'rb').read())
    for t, f in fonts_of(swf):
        if f.empty:
            print(f'  id={f.id:<5} {f.name!r:28} empty'); continue
        cap, side, pos = f.reference()
        ar = sum(1 for c in f.codes if 0x600 <= c <= 0x6ff or 0xfb50 <= c <= 0xfeff)
        m = f.metrics if f.flags & 0x80 else '-'
        print(f'  id={f.id:<5} {f.name!r:28} glyphs={len(f.codes):<5} flags={f.flags:#04x} '
              f'metrics={m} cap={cap} fill={side} outer_area_positive={pos} arabic={ar}')


def cmd_inject(a):
    swf = SWF(open(a.swf, 'rb').read())
    reg, bold = ttf_loader(a.ttf), ttf_loader(a.ttf_bold) if a.ttf_bold else None
    codes = parse_codes(a.codes)
    total = 0
    for t, f in fonts_of(swf):
        if f.empty or (a.font and f.name.strip() not in a.font):
            continue
        src = bold if (bold and f.flags & 1) else reg
        cap, side, pos = f.reference()
        alef = src(0x627) or src(0xFE8D)
        if a.scale == 'auto':
            if not (cap and alef):
                sys.exit(f'font {f.name!r}: cannot auto-scale (cap={cap})')
            s = cap / max(p[1] for c in alef[0] for p in [c[0]] + [e for _, e in c[1]])
        else:
            s = float(a.scale) * (20480 if f.tag == 75 else 1024) / src.upm
        added, missing, merged = [], [], 0
        for code in codes:
            if code in f.codes:
                continue
            g = src(code)
            if g is None:
                missing.append(code); continue
            cont = to_swf(g[0], s, False)
            if cont and a.merge_overlaps:
                m = merge_overlaps(cont, (20480 if f.tag == 75 else 1024) / 2048)
                if m:
                    cont = m; merged += 1
            if cont:  # orient like the font's own glyphs: outer contour sign must match
                if (area(max(cont, key=lambda c: abs(area(c)))) > 0) != pos:
                    cont = [reverse(c) for c in cont]
            f.shapes.append(encode_shape(cont, side))
            f.codes.append(code)
            if f.adv is not None:
                f.adv.append(round(g[1] * s)); f.bounds.append(rect_bytes(*bbox(cont)))
            added.append(code)
        t[1], t[2] = f.build(), None
        total += len(added)
        print(f'  {f.name!r:28} +{len(added)} glyphs (scale {s:.4f}, now {len(f.codes)})'
              + (f'; not in TTF: {len(missing)}' if missing else '')
              + (f'; overlaps merged in {merged}' if merged else ''))
    open(a.out, 'wb').write(swf.dump())
    # verify: reparse, every untouched tag identical, new codes present
    chk = SWF(open(a.out, 'rb').read())
    assert len(chk.tags) == len(swf.tags)
    for (c1, d1, _), (c2, d2, _) in zip(swf.tags, chk.tags):
        assert c1 == c2 and d1 == d2
    for t, f in fonts_of(chk):
        if not f.empty:
            for sh in f.shapes:
                decode_shape(sh)  # every glyph must decode
    print(f'wrote {a.out}: +{total} glyphs, reparse OK')


def cmd_preview(a):
    """Rasterise lines with a font's own SWF glyphs, laid out left-to-right like gameswf (no shaping)."""
    from PIL import Image, ImageDraw, ImageChops
    swf = SWF(open(a.swf, 'rb').read())
    cands = [f for t, f in fonts_of(swf) if not f.empty and f.name.strip() == a.font]
    if not cands:
        sys.exit('font %r not found' % a.font)
    f = cands[0]
    px = a.size * a.ss / (20480 if f.tag == 75 else 1024)  # ss: supersample, box-filtered down below
    asc, desc = (f.metrics[0], f.metrics[1]) if f.flags & 0x80 else (1024, 256)
    lh = int((asc + desc) * px) + 8
    rows = []
    for line in a.text:
        x, items = 0, []
        for ch in line:
            if ord(ch) in f.codes:
                i = f.codes.index(ord(ch))
                cont, _ = decode_shape(f.shapes[i])
                adv = f.adv[i] if f.adv else bbox(cont)[1] + 60
                items.append((x, cont)); x += adv
            else:
                items.append((x, None)); x += 512
        rows.append((x, items))
    W = int(max(r[0] for r in rows) * px) + 20
    img = Image.new('L', (W, lh * len(rows) + 8), 255)
    for r, (_, items) in enumerate(rows):
        base = 4 + r * lh + asc * px
        mask = Image.new('1', img.size, 0)
        for x0, cont in items:
            if cont is None:  # missing glyph: hollow box, like gameswf
                ImageDraw.Draw(img).rectangle([10 + x0 * px, base - 400 * px, 10 + (x0 + 400) * px, base], outline=0)
                continue
            for start, segs in cont:
                pts, cur = [start], start
                for c, e in segs:
                    if c:
                        pts += [((1 - t) ** 2 * cur[0] + 2 * (1 - t) * t * c[0] + t * t * e[0],
                                 (1 - t) ** 2 * cur[1] + 2 * (1 - t) * t * c[1] + t * t * e[1])
                                for t in (i / 8 for i in range(1, 9))]
                    else:
                        pts.append(e)
                    cur = e
                m = Image.new('1', img.size, 0)
                ImageDraw.Draw(m).polygon([(10 + (x0 + p[0]) * px, base + p[1] * px) for p in pts], fill=1)
                mask = ImageChops.logical_xor(mask, m)  # even-odd, holes come out right
        img.paste(0, mask=mask)
        ImageDraw.Draw(img).line([(0, base), (W, base)], fill=200)
    if a.ss > 1:  # anti-aliased like a real text renderer; ss=1 keeps the raw 1-bit raster
        img = img.resize((img.width // a.ss, img.height // a.ss), Image.BOX)
    img.save(a.out)
    print('wrote', a.out, img.size)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(required=True)
    p = sp.add_parser('preview'); p.add_argument('swf'); p.add_argument('--font', required=True)
    p.add_argument('--text', action='append', required=True); p.add_argument('--size', type=float, default=48)
    p.add_argument('--ss', type=int, default=1, help='supersampling factor (e.g. 4) for anti-aliased small sizes')
    p.add_argument('-o', '--out', required=True); p.set_defaults(f=cmd_preview)
    p = sp.add_parser('roundtrip'); p.add_argument('swf'); p.set_defaults(f=cmd_roundtrip)
    p = sp.add_parser('inspect'); p.add_argument('swf'); p.set_defaults(f=cmd_inspect)
    p = sp.add_parser('inject'); p.add_argument('swf'); p.add_argument('out')
    p.add_argument('--ttf', required=True); p.add_argument('--ttf-bold')
    p.add_argument('--codes', required=True, help='hex ranges, e.g. 0621-064A,FE70-FEFC')
    p.add_argument('--font', action='append', help='only fonts with this name (repeatable)')
    p.add_argument('--merge-overlaps', action='store_true',
                   help='union overlapping contours (needed for variable-font instances; gameswf fills even-odd)')
    p.add_argument('--scale', default='auto', help="'auto' (match Latin cap height to alef) or EM multiplier")
    p.set_defaults(f=cmd_inject)
    a = ap.parse_args(); a.f(a)
