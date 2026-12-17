#!/usr/bin/env python3
"""brain.py - Obsidian vault helper for game Arabization projects (stdlib only).

  sync-project PROJECT --vault V [--note REL]   refresh the AUTO:PROJECT block of Projects/<project>.md from
                                                project.json / STATUS.md / DECISIONS.md / JOURNAL.md (READ-ONLY on PROJECT)
  lint VAULT [--strict]                         frontmatter, headings, links, placeholders, shaped Arabic, bulk data,
                                                vault location. Exit 1 on ERROR (or on WARN with --strict)

The vault must live OUTSIDE any <Slug>_AR project (L10N-STD 1.0); this tool never writes inside a project.
Terminal output is English on purpose (Arabic flips in terminals); the notes it writes are Arabic."""
import argparse
import datetime as dt
import json
import re
import sys
import unicodedata
from pathlib import Path

SKIP_DIRS = {'.obsidian', '.trash', '.git', '.tools', 'Templates'}
STATUSES = ('in-progress', 'evergreen')
TYPE_TAGS = {'concept', 'problem', 'decision', 'session', 'game', 'tasks', 'home', 'project/active', 'project/paused', 'project/done'}
HEADINGS = {'summary / core idea': 'Summary / Core Idea', 'actionable steps / key details': 'Actionable Steps / Key Details',
            'connected topics': 'Connected Topics'}
SHAPED = re.compile('[%s-%s%s-%s%s-%s]' % tuple(map(chr, (0xFB50, 0xFD3D, 0xFD40, 0xFDCF, 0xFE70, 0xFEFF))))   # presentation forms; FD3E/FD3F and FDF0+ are legit
ILLEGAL = re.compile(r'[#^\[\]|:*?"<>\\]')
EVIDENCE = re.compile(r'دليل|evidence|لقطة|shots?/|sha256|roundtrip|audit|verify', re.I)
PLACEHOLDER = re.compile(r'^(related note \d+|concept name|note name)$', re.I)
AUTO = re.compile(r'<!-- AUTO:PROJECT -->.*?<!-- /AUTO:PROJECT -->', re.S)
FM = re.compile(r'\A(?:%s)?---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)' % chr(0xFEFF), re.S)


def die(msg, code=2):
    print('ERROR: ' + msg, file=sys.stderr)
    sys.exit(code)


def nfc(s):
    return unicodedata.normalize('NFC', s)


def read(p):
    try:
        return Path(p).read_text(encoding='utf-8-sig')
    except OSError:
        return ''


def project_above(path):
    p = Path(path).resolve()
    return next((d for d in [p, *p.parents] if (d / 'project.json').is_file()), None)


def unq(s):
    s = s.strip()
    return s[1:-1] if len(s) > 1 and s[0] == s[-1] and s[0] in '"\'' else s


def parse_fm(text):
    m = FM.match(text)
    if not m:
        return None, text
    fm, key = {}, None
    for line in m.group(1).splitlines():
        kv = re.match(r'^([A-Za-z_][\w-]*)\s*:\s*(.*)$', line)
        if kv:
            key, v = kv.group(1), kv.group(2).strip()
            if v.startswith('[') and v.endswith(']'):
                fm[key] = [unq(x) for x in v[1:-1].split(',') if x.strip()]
            else:
                fm[key] = unq(v) if v else []
        elif key and re.match(r'^\s+-\s+', line):
            fm[key] = (fm[key] if isinstance(fm[key], list) else []) + [unq(re.sub(r'^\s+-\s+', '', line))]
    return fm, text[m.end():]


def strip_code(body):
    """Body without HTML comments, fenced code and inline code (examples/hints never trigger checks)."""
    out, fence = [], None
    for line in re.sub(r'<!--.*?-->', '', body, flags=re.S).splitlines():
        if fence:
            if re.match(r'^\s*%s{%d,}\s*$' % (re.escape(fence[0]), len(fence)), line):
                fence = None
            continue
        m = re.match(r'^\s*(`{3,}|~{3,})', line)
        if m:
            fence = m.group(1)
        else:
            out.append(re.sub(r'`[^`\n]*`', '', line))
    return '\n'.join(out)


# ---------------------------------------------------------------- sync-project
def block(text, start, end):
    m = re.search(re.escape(start) + r'(.*?)' + re.escape(end), text, re.S)
    return m.group(1).strip() if m else ''


def open_items(status):
    m = re.search(r'^##\s+(?:المفتوح|open)\b.*?$(.*?)(?=^##\s|\Z)', status, re.M | re.S | re.I)
    items = [re.sub(r'^\s*-\s*\[[ xX]\]\s*', '', l).strip() for l in (m.group(1).splitlines() if m else [])
             if re.match(r'^\s*-\s*\[[ xX]\]', l)]
    return [t for t in items if t]


def auto_block(proj):
    pj = json.loads(read(proj / 'project.json') or '{}')
    status = read(proj / 'STATUS.md')
    decisions = re.findall(r'^##\s+(D-\d{3,})\s*[—-]\s*(.+)$', read(proj / '00_admin' / 'DECISIONS.md'), re.M)
    journal = [l for l in read(proj / '00_admin' / 'JOURNAL.md').splitlines() if l.startswith('| 20')]
    g, rn = pj.get('game') or {}, pj.get('render') or {}
    hub = re.sub(r'\s+', ' ', re.sub(r'[#^\[\]|:*?"<>\\/]', ' ', g.get('name') or proj.name)).strip()
    tables = [t.get('file', '?') if isinstance(t, dict) else str(t) for t in pj.get('tables', [])]
    rel = (pj.get('releases') or [None])[-1]
    L = ['<!-- AUTO:PROJECT -->',
         '> مولّد بـ`brain.py sync-project` (قراءة فقط من المشروع). لا تعدّل داخل هذه الكتلة: تضيع عند المزامنة القادمة. آخر مزامنة: %s' % dt.date.today(),
         '', '- المسار: `%s`' % proj,
         '- اللعبة: [[%s]] · المحرك: %s · إصدار اللعبة: %s · المعيار: L10N-STD %s' % (
             hub, g.get('engine') or '-', g.get('version') or '-', pj.get('std') or '-'),
         '- وضع العرض: `%s`%s' % (rn.get('mode') or 'undecided', (' (%s)' % rn['decision']) if rn.get('decision') else ''),
         '- الجداول: %s' % ('، '.join('`%s`' % t for t in tables) or '-')]
    if isinstance(rel, dict):
        L.append('- آخر إصدار: v%s (%s) لإصدار اللعبة %s' % (str(rel.get('version', '?')).lstrip('v'), rel.get('date', '-'), rel.get('game_version', '-')))
    nxt = block(status, '<!-- NEXT -->', '<!-- /NEXT -->')
    prog = block(status, '<!-- AUTO:PROGRESS -->', '<!-- /AUTO:PROGRESS -->')
    if nxt:
        L += ['', '**NEXT**', nxt]
    if prog and not prog.startswith('(يحدث'):
        L += ['', '**التقدم (من STATUS.md)**', '', prog]
    if decisions:
        L += ['', '**آخر القرارات**'] + ['- %s — %s' % d for d in decisions[-5:]]
    if open_items(status):
        L += ['', '**المفتوح في STATUS.md**'] + ['- ' + t for t in open_items(status)[:10]]
    if journal:
        L += ['', '**آخر سجل (JOURNAL.md)**'] + ['- ' + ' · '.join(x.strip() for x in r.strip('|').split('|')[:3] if x.strip()) for r in journal[-3:]]
    return '\n'.join(L + ['<!-- /AUTO:PROJECT -->'])


def cmd_sync(a):
    proj, vault = Path(a.project).resolve(), Path(a.vault).resolve()
    if not (proj / 'project.json').is_file():
        die('no project.json in %s (pass the <Slug>_AR folder)' % proj)
    if project_above(vault):
        die('vault %s is inside the project %s - the vault must be a separate folder' % (vault, project_above(vault)))
    note = vault / (a.note or 'Projects/%s.md' % proj.name)
    if not note.is_file():
        die('%s not found: create it from the Project template first (it has the AUTO:PROJECT markers)' % note)
    old, new_block = note.read_text(encoding='utf-8'), auto_block(proj)
    new = AUTO.sub(lambda m: new_block, old, count=1) if AUTO.search(old) else old.rstrip('\n') + '\n\n' + new_block + '\n'
    if new == old:
        print('%s unchanged' % note.name)
    else:
        note.write_text(new, encoding='utf-8', newline='\n')
        print('updated AUTO:PROJECT block in %s%s' % (note.name, '' if AUTO.search(old) else ' (markers were missing: block appended)'))


# ---------------------------------------------------------------- lint
def lint_note(rel, name, raw, add):
    fm, body = parse_fm(raw)
    clean = strip_code(body)
    if fm is None:
        add('ERROR', rel, 'no YAML frontmatter at the top of the note')
        fm = {}
    else:
        for k in ('title', 'date', 'tags', 'status'):
            if fm.get(k) in (None, '', []):
                add('ERROR', rel, 'frontmatter key missing or empty: %s' % k)
    d = fm.get('date')
    if isinstance(d, str) and d:
        try:
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', d):
                raise ValueError
            dt.date.fromisoformat(d)
        except ValueError:
            add('ERROR', rel, 'date must be a real YYYY-MM-DD date (got %r)' % d)
    st = fm.get('status')
    if isinstance(st, list) and len(st) > 1:
        add('ERROR', rel, 'status must be ONE value: in-progress or evergreen (got %s)' % st)
    else:
        st = st[0] if isinstance(st, list) and st else st
        if isinstance(st, str) and st and '|' in st:
            add('ERROR', rel, 'status placeholder not resolved: pick ONE of in-progress / evergreen')
        elif isinstance(st, str) and st and st not in STATUSES:
            add('ERROR', rel, 'status must be in-progress or evergreen (got %r)' % st)
    tags = fm.get('tags') if isinstance(fm.get('tags'), list) else []
    if any(t.startswith('#') for t in tags):
        add('WARN', rel, "tags in frontmatter should not start with '#'")
    if tags and not set(tags) & TYPE_TAGS:
        add('WARN', rel, 'no type tag (concept/problem/decision/session/game/tasks or project/active|paused|done)')
    if isinstance(fm.get('title'), str) and fm['title'] and nfc(fm['title']) != nfc(name):
        add('WARN', rel, 'title differs from the file name (links use the file name)')
    if 'problem' in tags and st == 'evergreen' and not EVIDENCE.search(body):
        add('WARN', rel, 'evergreen problem note without any evidence (screenshot path, command output, sha256)')
    if '{{' in raw:
        add('ERROR', rel, 'unfilled template variable {{...}}')
    if 'home' not in tags:
        heads = [re.sub(r'\s+', ' ', m.group(1)).strip().lower() for m in re.finditer(r'^#{1,6}\s+(.+?)\s*#*\s*$', clean, re.M)]
        for h, shown in HEADINGS.items():
            if h not in heads:
                add('WARN', rel, 'missing heading: ## %s' % shown)
        sec, on = [], False
        for ln in clean.splitlines():
            if re.match(r'^##\s', ln):
                on = bool(re.match(r'^##\s+connected topics', ln, re.I))
            elif on:
                sec.append(ln)
        if 'connected topics' in heads and not any('[[' in x for x in sec):
            add('WARN', rel, 'Connected Topics has no [[links]]')
    if SHAPED.search(clean):
        add('WARN', rel, '%d Arabic presentation-form chars (shaped/visual text) - keep notes in logical Arabic; shaped text breaks search' % len(SHAPED.findall(clean)))
    n = len(raw.splitlines())
    if n > 250:
        add('WARN', rel, 'long note (%d lines) - split into atomic notes' % n)
    rows = [l for l in clean.splitlines() if re.match(r'^\s*\|.*\|\s*$', l) and not re.match(r'^[\s|:\-]+$', l)]
    if len(rows) > 40:
        add('WARN', rel, 'table with %d rows - bulk data belongs in the project, link to it instead' % len(rows))
    return tags, clean


def cmd_lint(a):
    vault = Path(a.vault).resolve()
    if not vault.is_dir():
        die('not a folder: %s' % vault)
    probs = []
    add = lambda lvl, rel, msg: probs.append((lvl, rel, msg))
    if project_above(vault):
        add('ERROR', '.', 'vault is inside/at the project %s - the vault must be a separate folder' % project_above(vault))
    for bad in ('01_original', '02_extracted', '06_build', '07_patch'):
        if (vault / bad).exists():
            add('ERROR', bad, 'project folder inside the vault')
    files = [p for p in sorted(vault.rglob('*')) if p.is_file() and not set(p.relative_to(vault).parts[:-1]) & SKIP_DIRS]
    notes = [p for p in files if p.suffix.lower() == '.md']
    others = {nfc(p.name).lower() for p in files if p.suffix.lower() != '.md'}
    stems = {}
    for p in notes:
        stems.setdefault(nfc(p.stem).lower(), []).append(p.relative_to(vault).as_posix())
    for ps in stems.values():
        if len(ps) > 1:
            add('ERROR', ps[0], 'duplicate note name also at: %s' % ', '.join(ps[1:]))
    inc, out, raw_n = {}, {}, 0
    for p in notes:
        rel = p.relative_to(vault).as_posix()
        if ILLEGAL.search(p.stem):
            add('ERROR', rel, 'illegal character in file name (breaks [[links]] or Windows)')
        if rel.startswith('Inbox/'):
            raw_n += 1
            continue
        tags, clean = lint_note(rel, p.stem, p.read_text(encoding='utf-8-sig', errors='replace'), add)
        out[rel], missing = 0, []
        if 'home' in tags:
            inc.setdefault(rel, set()).add(rel)
        for m in re.finditer(r'(!?)\[\[([^\]\n]+)\]\]', clean):
            t = m.group(2).split('|')[0].split('#')[0].split('^')[0].strip().lstrip('/').replace('\\', '/').split('/')[-1]
            if not t:
                continue
            key = nfc(t[:-3] if t.lower().endswith('.md') else t).lower()
            if PLACEHOLDER.match(key):
                add('ERROR', rel, 'placeholder link [[%s]] - replace with a real note or remove' % t)
            elif m.group(1) and '.' in t and not t.lower().endswith('.md'):
                if nfc(t).lower() not in others:
                    add('WARN', rel, 'embedded file not found: %s' % t)
            else:
                out[rel] += 1
                for tp in stems.get(key, []):
                    inc.setdefault(tp, set()).add(rel)
                if key not in stems:
                    missing.append(t)
        if missing:
            add('WARN', rel, 'unresolved links (stubs?): %s' % ', '.join(sorted(set(missing))[:6]))
    for rel, n in out.items():
        if n == 0 and not inc.get(rel):
            add('WARN', rel, 'orphan: no links in or out')
    errs = [x for x in probs if x[0] == 'ERROR']
    for lvl, rel, msg in sorted(probs, key=lambda x: (x[0] != 'ERROR', x[1])):
        print('%-5s %s: %s' % (lvl, rel, msg))
    print('%d notes checked, %d errors, %d warnings%s' % (len(notes) - raw_n, len(errs), len(probs) - len(errs),
          ('; %d raw note(s) in Inbox/ to process' % raw_n) if raw_n else ''))
    sys.exit(1 if errs or (a.strict and len(probs) > len(errs)) else 0)


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='c', required=True)
    p = sp.add_parser('sync-project')
    p.add_argument('project')
    p.add_argument('--vault', required=True)
    p.add_argument('--note')
    p.set_defaults(f=cmd_sync)
    p = sp.add_parser('lint')
    p.add_argument('vault')
    p.add_argument('--strict', action='store_true')
    p.set_defaults(f=cmd_lint)
    a = ap.parse_args()
    a.f(a)


if __name__ == '__main__':
    main()
