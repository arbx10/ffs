#!/usr/bin/env python3
"""Build dist/<name>.zip and dist/<name>.skill for every skill. Standard library only.

Both files hold the same thing: the skill folder at the top level.
tools/ship.txt lists every file that may ship. A file that is not listed stops the pack, and so does a listed one that is missing.
The leak scan must also read each listed file. So nothing ships unread.
Each skill also gets the repo's CREDITS.md, and LICENSE if its folder has none.
Hidden files, such as .env, stay out. The packer names each one.
Entries are sorted and carry a fixed date, so the same source gives the same bytes.
Usage: python3 tools/pack.py          build them (run from the repo root)
       python3 tools/pack.py --check  build nothing, compare dist/ with skills/
The check exits 1 when a zip differs from its source, or holds anything the packer never writes:
a hidden entry, a comment, an odd mode or spare bytes. It also needs one zip for each skill, and no more.
"""
import os
import re
import sys
import zipfile
import zlib

import leakscan

SHIP = os.path.join('tools', 'ship.txt')
DATE = (2026, 1, 1, 0, 0, 0)


def stop(why, paths):
    """End in one block of lines. A path is shown with its odd characters as codes."""
    sys.exit('\n'.join(['pack: ' + why] + ['  ' + ascii(p)[1:-1] for p in paths[:20]] + (['  and %d more' % (len(paths) - 20)] if len(paths) > 20 else [])))


def ship_list():
    """The paths in tools/ship.txt, from skills/. Plain names only, so no line can point outside or at a hidden file."""
    if not os.path.isfile(SHIP):
        sys.exit('pack: %s is missing. It lists what each skill ships.' % SHIP)
    with open(SHIP, encoding='utf-8') as f:
        paths = [x.strip() for x in f if x.strip() and not x.startswith('#')]
    bad = [p for p in paths if not re.fullmatch(r'[A-Za-z0-9][\w.-]*(/[A-Za-z0-9][\w.-]*)+', p, re.A)] + sorted({p for p in paths if paths.count(p) > 1})
    if bad:
        stop('these lines in %s are not plain paths, or are there twice:' % SHIP, bad)
    return paths


def members(name):
    """What the pack of one skill holds, as (name in the zip, path on disk)."""
    root = os.path.join('skills', name)
    want = sorted(p for p in ship_list() if p.startswith(name + '/'))
    there, hidden = [], []
    for base, dirs, files in os.walk(root):
        for n in dirs + files:
            if os.path.islink(os.path.join(base, n)):
                sys.exit('pack: %s is a link. A pack holds real files only.' % os.path.join(base, n))
        hidden += [os.path.join(base, n) for n in dirs + files if n.startswith('.') and n != '.DS_Store']
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        there += [os.path.relpath(os.path.join(base, n), 'skills').replace(os.sep, '/') for n in files
                  if not n.startswith('.') and not (n.endswith('.pyc') and os.path.basename(base) == '__pycache__')]
    for p in sorted(hidden):
        print('pack: left out, hidden: %s' % ascii(p)[1:-1])
    if set(there) - set(want):
        stop('these files are not in %s. Remove them from skills/, or add each one that must ship:' % SHIP, sorted(set(there) - set(want)))
    if set(want) - set(there):
        stop('these files are in %s but not in skills/:' % SHIP, sorted(set(want) - set(there)))
    read = {rel.replace(os.sep, '/') for path, rel in leakscan.walk(root)}
    if {p[len(name) + 1:] for p in want} - read:
        stop('the leak scan does not read these files, so they cannot ship:', sorted(p for p in want if p[len(name) + 1:] not in read))
    entries = [(p, os.path.join('skills', *p.split('/'))) for p in want]
    for extra in ['CREDITS.md'] + ([] if name + '/LICENSE' in want else ['LICENSE']):
        if not os.path.isfile(extra):
            sys.exit('pack: %s is missing at the repo root. Run python3 tools/credits.py' % extra)
        entries.append(('%s/%s' % (name, extra), extra))
    return entries


def entry(arc, path):
    """The header of one entry, the same on every system."""
    info = zipfile.ZipInfo(arc, date_time=DATE)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3   # Unix, so the mode counts
    info.external_attr = (0o755 if path.endswith(('.py', '.sh')) else 0o644) << 16
    return info


FIELDS = ('orig_filename', 'date_time', 'create_system', 'create_version', 'extract_version', 'reserved',
          'external_attr', 'internal_attr', 'compress_type', 'flag_bits', 'volume', 'comment', 'extra')


def odd_parts(raw, z, entries):
    """What a zip holds beyond its files. The parts must follow each other with nothing between them."""
    odd, at = ['a comment on the zip'] if z.comment else [], 0
    for i, (arc, path) in zip(z.infolist(), entries):
        good = entry(arc, path)
        odd += ['%s, odd %s' % (arc, 'mode' if k == 'external_attr' else k) for k in FIELDS if getattr(i, k) != getattr(good, k)]
        good.CRC, good.compress_size, good.file_size = i.CRC, i.compress_size, i.file_size
        head = good.FileHeader()
        start = at + len(head)
        if i.header_offset != at or raw[at:start] != head:
            return odd + ['%s, spare bytes or an odd header before it' % arc]
        at = start + i.compress_size
        unzip = zlib.decompressobj(-15)
        unzip.decompress(raw[start:at])
        if not unzip.eof or unzip.unused_data:
            odd.append('%s, spare bytes after its text' % arc)
    listing = sum(46 + len(i.orig_filename.encode()) + len(i.extra) + len(i.comment) for i in z.infolist())
    if z.start_dir != at or len(raw) != at + listing + 22 + len(z.comment):
        odd.append('spare bytes that no entry owns')
    return odd


def differs(name):
    """What is missing, extra, different or odd in dist/<name>.zip."""
    out = os.path.join('dist', name + '.zip')
    entries = members(name)
    if not os.path.isfile(out):
        return [out]
    try:
        with open(out, 'rb') as f, zipfile.ZipFile(f) as z:
            names, want = z.namelist(), dict(entries)
            bad = set(want) ^ set(names) | {n for n in names if names.count(n) > 1}
            for arc in set(want) & set(names):
                with open(want[arc], 'rb') as src:
                    if src.read() != z.read(arc):
                        bad.add(arc)
            if bad:
                return sorted(bad)
            if names != [arc for arc, p in entries]:
                return ['its entries are in another order']
            f.seek(0)
            return odd_parts(f.read(), z, entries)
    except (zipfile.BadZipFile, zlib.error, NotImplementedError, RuntimeError, EOFError) as e:
        return ['it is not a zip this tool can read: %s' % e]


def pack(name, entries):
    os.makedirs('dist', exist_ok=True)
    for ext in ('zip', 'skill'):
        out = os.path.join('dist', '%s.%s' % (name, ext))
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
            for arc, p in entries:
                with open(p, 'rb') as f:
                    z.writestr(entry(arc, p), f.read())
    return len(entries)


def main():
    args = sys.argv[1:]
    if args not in ([], ['--check']):
        print('usage: python3 tools/pack.py [--check]')
        return 2
    for d in sorted(os.listdir('skills')):
        if os.path.islink(os.path.join('skills', d)):
            sys.exit('pack: %s is a link. A pack holds real files only.' % os.path.join('skills', d))
    names = sorted(d for d in os.listdir('skills') if os.path.isfile(os.path.join('skills', d, 'SKILL.md')))
    lone = sorted(p for p in ship_list() if p.split('/')[0] not in names)
    if lone:
        stop('these files are in %s but their skill is not in skills/:' % SHIP, lone)
    if args:
        bad = ['dist/%s.zip is out of step: %s' % (n, ascii(d)[1:-1]) for n in names for d in differs(n)]
        zips = sorted(f for f in os.listdir('dist') if f.endswith('.zip')) if os.path.isdir('dist') else []
        bad += ['dist/%s has no skill' % f for f in zips if f[:-4] not in names]
        for line in bad:
            print('pack: ' + line)
        print('pack: run python3 tools/pack.py' if bad else 'pack: in step')
        return 1 if bad else 0
    every = [(n, members(n)) for n in names]   # each skill is checked before the first zip is written
    for n, entries in every:
        print('packed %-5s %3d files' % (n, pack(n, entries)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
