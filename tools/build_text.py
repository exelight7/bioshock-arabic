#!/usr/bin/env python3
"""Build the Arabic Localizedint.lbf from the logical table. Run from the project root.

  build_text.py -o 06_build/t09/Localizedint.lbf     also writes build.csv (key,target) beside it

Per D-013/D-014/D-018: wrap first, then shape + reverse; subtitles get an empty Speaker and the
speaker name moves to the start of the text. Wrap width = the text field's width in the game's swf.
"""
import argparse, csv, glob, json, os, re, struct, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT + '/tools', ROOT + '/tools/vendor/game-arabization']
import lbf_tool, swf_fonts
import ar_shape

TABLE = ROOT + '/03_translation/tables/int_strings.csv'
WORLD = ROOT + '/03_translation/tables/world_strings.csv'  # text the English game keeps in the maps
ORIG = ROOT + '/01_original/steam-27327739/ContentBaked/pc/Localizedint.lbf'
SAFE = (560 / 17) / (667 / 19)  # T08: 560px at size 17 stays unwrapped in subtitleBox (667 wide, size 19)
C = ROOT + '/04_fonts/build/candidates/'
FONTS = {'Anastasia': ROOT + '/04_fonts/src/DroidKufi-Bold.ttf',
         'LHF Bell Boy': C + 'FirjarExpanded-ExtraBold-BSAR.ttf',
         'Century Gothic': C + 'Alexandria-400-BSAR.ttf'}
BODY = 'Century Gothic'
# text shown through a runtime field: (width, size) of the narrowest field that displays it
RUNTIME = {'Subtitles': (667, 19), 'TrainingMessages': (667, 19), 'TrainingTips': (681, 28),
           'Entry': (322, 16.5), 'EntryPC': (322, 16.5), 'Description': (391, 21),
           'FlavorDescription': (391, 21), 'ResearchLevels': (326, 22),
           'HackingSuccessFeedbackText': (429, 40)}
WINDOW = (326, 20)  # Window.int messages: assumed to show in the textbox of WarningPC.swf
# the same for the world text; its keys are lower case
WORLD_RUNTIME = {'subtitle': (667, 19), 'text': (322, 16.5), 'questhints': (322, 16.5),
                 'description': (391, 21), 'objectivedescription': (391, 21),
                 'completeddescription': (391, 21), 'hackingsuccessfeedbacktext': (429, 40)}
NEWLINES = ('\\n', '\\r', '<p>')
PRINTF = re.compile('%[is]')  # filled in memory order: a swap would read an int as a pointer
KEY_EM = 2.5  # room for a key name or button image


def zstr(b, p):
    e = b.index(0, p)
    return b[p:e].decode('latin-1'), e + 1


def edit_fields(path):
    """yield (var, width, size, font id) of every multiline DefineEditText, then the font names."""
    fonts = {}
    for code, d in swf_fonts.tags(swf_fonts.body(path)):
        if code in (48, 75):
            fonts[struct.unpack_from('<H', d)[0]] = d[5:5 + d[4]].rstrip(b'\0').decode('latin-1')
        elif code in (57, 71):
            _, p = zstr(d, 0)
            p += 2 if code == 71 else 0
            n, = struct.unpack_from('<H', d, p); p += 2
            for _ in range(n):
                i, = struct.unpack_from('<H', d, p)
                fonts[i], p = zstr(d, p + 2)
        elif code == 37:
            nb = d[2] >> 3
            bits = int.from_bytes(d[2:2 + (5 + 4 * nb + 7) // 8], 'big')
            total = (5 + 4 * nb + 7) // 8 * 8
            v = [bits >> (total - 5 - nb * (i + 1)) & ((1 << nb) - 1) for i in range(4)]
            v = [x - (1 << nb) if nb and x >> (nb - 1) else x for x in v]
            p = 2 + total // 8
            f1, f2 = d[p], d[p + 1]; p += 2
            if not (f1 & 1 and f1 & 0x40 and f1 & 0x20):  # has font, wordwrap, multiline
                continue
            fid, = struct.unpack_from('<H', d, p); p += 2
            if f2 & 0x80:
                _, p = zstr(d, p)
            size = struct.unpack_from('<H', d, p)[0] / 20; p += 2
            p += (4 if f1 & 4 else 0) + (2 if f1 & 2 else 0) + (9 if f2 & 0x20 else 0)
            yield zstr(d, p)[0].lower(), (v[1] - v[0]) / 20, size, fonts.get(fid, BODY).strip()


def gui_widths(game):
    out = {}
    for path in glob.glob(game + '/ContentBaked/pc/FlashMovies/*.swf'):
        sec = os.path.basename(path)[:-4].lower()
        for var, w, size, font in edit_fields(path):
            if var and size:
                font = font if font in FONTS else BODY
                old = out.get((sec, var))
                if old is None or w / size < old[0]:
                    out[sec, var] = (w / size, font)
    return out


class Measurer(ar_shape.Measurer):
    def width(self, units):
        keys = sum(u.is_tag and bool(re.match(r'<(Mapping|img)\b', u.text)) for u in units)
        return super().width(units) + keys * KEY_EM * 100


def shaper(em, font):
    m = Measurer(px=int(em * SAFE * 100), font=FONTS[font], size=100) if em else None
    return ar_shape.Shaper(mode='visual', newline_tokens=NEWLINES, wrap_sep='\\n', measurer=m,
                           tag_patterns=[r'%[a-z]+%|%1/%2', *ar_shape.DEFAULT_TAG_PATTERNS, r'%[a-z]'])


def speakers():
    """{row index of a Speaker string: row index of its Text}"""
    for name, body in lbf_tool.load(ORIG):
        if name.startswith('ShockGame'):
            line = next(l for l in lbf_tool.decode(body)[0].splitlines() if l.startswith('Subtitles='))
    out, text = {}, None
    for i, m in enumerate(lbf_tool.Q.finditer(line)):
        field = re.search(r'(\w+)=$', line[:m.start()][-40:]).group(1)
        if field == 'Text':
            text = i
        elif field == 'Speaker':
            assert text == i - 1, i
            out[i] = text
        else:
            sys.exit(f'unknown Subtitles field {field!r} at {i}')
    return out


def build(game):
    rows = list(csv.DictReader(open(TABLE, encoding='utf-8-sig', newline='')))
    text = {r['key']: r['target'] for r in rows}
    sub = 'ShockGame.int::SubtitleManager::Subtitles#'
    for s, t in speakers().items():
        name = text[f'{sub}{s}']
        if name and text[f'{sub}{t}']:
            if not text[f'{sub}{t}'].startswith(name + ':'):
                text[f'{sub}{t}'] = f"{name}: {text[f'{sub}{t}']}"
            text[f'{sub}{s}'] = '<<EMPTY>>'
    gui, cache, out = gui_widths(game), {}, []
    for r in rows:
        t = text[r['key']]
        if not t:
            continue
        if t != '<<EMPTY>>' and r['name'] != 'dateformat':  # tokens already in visual order
            if r['file'] == 'Gui.int':
                field = gui.get((r['section'].lower(), r['name'].lower()), (None, BODY))
            else:
                w = WINDOW if r['file'] == 'Window.int' else RUNTIME.get(r['name'])
                field = (w[0] / w[1] if w else None, BODY)
            if field not in cache:
                cache[field] = shaper(*field)
            t = cache[field].process(t)
            if PRINTF.findall(t) != PRINTF.findall(r['source']):
                print('kept English, printf arguments would change order:', r['key'])
                continue
        assert '"' not in re.sub(r'\\.', '', t), r['key']
        out.append((r['key'], t))
    return out


def add_world(path, gui):
    """Add the world text the way the official translations carry it: one file per package, one section
    per object. `template` is the official value with "@" for each string, empty for a plain string."""
    entries = lbf_tool.load(path)
    index = {n.rstrip('\0').upper(): i for i, (n, _) in enumerate(entries)}
    fields, cache, files = {}, {}, {}
    for r in csv.DictReader(open(WORLD, encoding='utf-8-sig', newline='')):
        name, sec, field = r['key'].rsplit('#', 1)[0].split('::')
        if name == 'Gui.int':
            w = gui.get((sec.lower(), field.lower()), (None, BODY))
        else:
            size = WORLD_RUNTIME.get(field.lower())
            w = (size and size[0] / size[1], BODY)
        if w not in cache:
            cache[w] = shaper(*w)
        assert r['target'] and '"' not in r['target'], r['key']
        fields.setdefault((name, sec, field), (r['template'] or '"@"', []))[1].append(cache[w].process(r['target']))
    for (name, sec, field), (template, texts) in fields.items():
        assert template.count('"@"') == len(texts), (name, sec, field)
        for t in texts:
            template = template.replace('"@"', f'"{t}"', 1)
        files.setdefault(name, {}).setdefault(sec, []).append(f'{field}={template}\r\n')
    for name, secs in files.items():
        i = index.get(name.upper())
        body = lbf_tool.decode(entries[i][1])[0].rstrip() + '\r\n\r\n' if i is not None else ''
        for sec, lines in secs.items():
            m = re.search(rf'(?mi)^\[{re.escape(sec)}\][ \t]*\r?\n', body)
            if not m:
                body += f'[{sec}]\r\n' + ''.join(lines) + '\r\n'
                continue
            rest = re.split(r'(?m)^\[', body[m.end():])[0]
            for line in lines:
                assert not re.search(rf'(?mi)^{re.escape(line.split("=", 1)[0])}\s*=', rest), (name, sec, line)
            body = body[:m.end()] + ''.join(lines) + body[m.end():]
        entry = (name + '\0' if i is None else entries[i][0], lbf_tool.encode(body, 'u16'))
        if i is None:
            entries.append(entry)
        else:
            entries[i] = entry
    entries.sort(key=lambda e: e[0].upper())  # every official lbf is in this order
    with open(path, 'wb') as f:
        f.write(lbf_tool.dump(entries))
    print(len(fields), 'world fields in', len(files), 'files')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('-o', '--out', required=True)
    a = ap.parse_args()
    table = os.path.join(os.path.dirname(os.path.abspath(a.out)), 'build.csv')
    os.makedirs(os.path.dirname(table), exist_ok=True)
    game = json.load(open(ROOT + '/project.json', encoding='utf-8'))['paths']['game_dir']
    data = build(game)
    with open(table, 'w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows([('key', 'target'), *data])
    subprocess.run([sys.executable, ROOT + '/tools/lbf_tool.py', 'import', ORIG, table, '-o', a.out], check=True)
    add_world(a.out, gui_widths(game))
