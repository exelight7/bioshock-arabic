#!/usr/bin/env python3
"""BioShock Remastered Localized*.lbf: info / export / import / roundtrip.

lbf = repeated [u8 name_len (chars, incl NUL)][UTF-16LE name][u32 size][INI body].
Body is UTF-16LE with BOM (ff fe) or cp1252. Translatable text = every "..." string
inside a key=value line. Table key: file::section::name#idx (+ ~N if duplicated).
import: unchanged entries keep their original bytes; changed entries are written as
UTF-16LE+BOM (Arabic does not fit cp1252). --utf16-all rewrites every entry that way.
"""
import argparse, csv, re, struct, sys
from collections import Counter

Q = re.compile(r'"((?:[^"\\]|\\.)*)"')
BOM = b'\xff\xfe'


def load(path):
    d = open(path, 'rb').read()
    p, out = 0, []
    while p < len(d):
        n = d[p]; p += 1
        name = d[p:p + n * 2].decode('utf-16le'); p += n * 2
        (sz,) = struct.unpack_from('<I', d, p); p += 4
        body = d[p:p + sz]
        if len(body) != sz:
            sys.exit(f'truncated entry {name!r}')
        p += sz
        out.append((name, body))
    return out


def dump(entries):
    return b''.join(bytes([len(n)]) + n.encode('utf-16le') + struct.pack('<I', len(b)) + b
                    for n, b in entries)


def decode(body):
    if body[:2] == BOM:
        return body[2:].decode('utf-16le'), 'u16'
    return body.decode('cp1252'), 'cp1252'


def encode(text, enc):
    return BOM + text.encode('utf-16le') if enc == 'u16' else text.encode('cp1252')


SKIP_VALUES = {'True', 'False', 'None', 'true', 'false'}


def is_text(v):
    """Unquoted value that is display text (e.g. MainScreenOptions=OPTIONS), not a code ref."""
    v = v.strip()
    if not v or v in SKIP_VALUES or '"' in v:
        return False
    if re.fullmatch(r'[-+]?[\d.]+', v):
        return False
    esc = bool(re.search(r'\\[rn]', v))  # \r \n escapes mark display text
    plain = re.sub(r'\\[rnt]', '', v)
    if ' ' not in plain and ('\\' in plain or ('/' in plain and not plain.isupper())) and not esc:
        return False  # path-like single token
    if re.match(r'[A-Za-z_]\w*\.[A-Za-z_]', v):  # Package.Class reference
        return False
    letters = sum(c.isalpha() for c in v)
    if letters < 2:
        return False
    if ' ' in v or esc or (v.isupper() and letters >= 3):
        return True
    # one capitalised word (Loading, Preview, Objective:) but not CamelCase identifiers (ConfigFile)
    return bool(re.fullmatch(r"[A-Z][a-z']{2,}[.!?…:]*", v))


def rows(entries):
    """yield (key, file, section, name, line_no, span, raw, kind) per string.
    kind = quoted (inside "...") | unquoted (whole value, reviewed by translator)."""
    seen = Counter()
    for fname, body in entries:
        text, _ = decode(body)
        sec = ''
        for ln, line in enumerate(text.splitlines(keepends=True)):
            s = line.rstrip('\r\n')
            if s.startswith('[') and s.endswith(']'):
                sec = s[1:-1]; continue
            if '=' not in s:
                continue
            name, val = s.split('=', 1)
            off = len(name) + 1
            ms = list(Q.finditer(val))
            if ms:
                hits = [(m.start(1), m.end(1), m.group(1), 'quoted') for m in ms]
            elif is_text(val):
                hits = [(0, len(val), val, 'unquoted')]
            else:
                hits = []
            for i, (a0, a1, raw, kind) in enumerate(hits):
                k = f'{fname.rstrip(chr(0))}::{sec}::{name}#{i}'
                seen[k] += 1
                if seen[k] > 1:
                    k += f'~{seen[k]}'
                yield k, fname.rstrip('\0'), sec, name, ln, (off + a0, off + a1), raw, kind


def cmd_info(a):
    for n, b in load(a.lbf):
        t, e = decode(b)
        print(f'{n.rstrip(chr(0)):28} {e:6} {len(b):8} bytes {len(t.splitlines()):5} lines')


def cmd_export(a):
    E = load(a.lbf)
    with open(a.out, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['key', 'file', 'section', 'name', 'source', 'target', 'status', 'max_len', 'kind'])
        n = 0
        for k, fn, sec, name, ln, span, raw, kind in rows(E):
            w.writerow([k, fn, sec, name, raw, '', 'draft', '', kind])
            n += 1
    print(f'exported {n} strings from {len(E)} files -> {a.out}')


def cmd_import(a):
    E = load(a.lbf)
    tgt = {}
    with open(a.csv, newline='', encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if r[a.column]:  # '<<EMPTY>>' blanks the field (e.g. Speaker=""); plain empty = untranslated
                tgt[r['key']] = '' if r[a.column] == '<<EMPTY>>' else r[a.column]
    # collect replacements per (file, line)
    rep, used = {}, set()
    for k, fn, sec, name, ln, span, raw, kind in rows(E):
        if k in tgt and tgt[k] != raw:
            rep.setdefault((fn, ln), []).append((span, tgt[k])); used.add(k)
    missing = set(tgt) - {k for k, *_ in rows(E)}
    if missing:
        sys.exit(f'{len(missing)} keys not in lbf, e.g. {sorted(missing)[:3]}')
    out = []
    for fname, body in E:
        fn = fname.rstrip('\0')
        text, enc = decode(body)
        lines = text.splitlines(keepends=True)
        changed = False
        for (f2, ln), edits in rep.items():
            if f2 != fn:
                continue
            line = lines[ln]
            for (s, e), new in sorted(edits, reverse=True):
                line = line[:s] + new + line[e:]
            lines[ln] = line; changed = True
        if changed or a.utf16_all:
            body = encode(''.join(lines), 'u16')
        out.append((fname, body))
    open(a.out, 'wb').write(dump(out))
    print(f'imported {len(used)} strings -> {a.out}')


def cmd_roundtrip(a):
    raw = open(a.lbf, 'rb').read()
    E = load(a.lbf)
    ok1 = dump(E) == raw
    # decode->encode per entry must also be identical
    ok2 = all(encode(decode(b)[0], decode(b)[1]) == b for _, b in E)
    print('container roundtrip:', ok1, '| text decode/encode roundtrip:', ok2)
    sys.exit(0 if ok1 and ok2 else 1)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(required=True)
    p = sp.add_parser('info'); p.add_argument('lbf'); p.set_defaults(f=cmd_info)
    p = sp.add_parser('roundtrip'); p.add_argument('lbf'); p.set_defaults(f=cmd_roundtrip)
    p = sp.add_parser('export'); p.add_argument('lbf'); p.add_argument('-o', '--out', required=True); p.set_defaults(f=cmd_export)
    p = sp.add_parser('import'); p.add_argument('lbf'); p.add_argument('csv'); p.add_argument('-o', '--out', required=True)
    p.add_argument('--column', default='target'); p.add_argument('--utf16-all', action='store_true'); p.set_defaults(f=cmd_import)
    a = ap.parse_args(); a.f(a)
