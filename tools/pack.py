#!/usr/bin/env python3
"""Build dist/<name>.zip and dist/<name>.skill for every skill. Standard library only.

Both files hold the same thing: the skill folder at the top level.
Each skill also gets the repo's CREDITS.md, and LICENSE if its folder has none.
Hidden files, such as .env, stay out. The packer names each one.
Entries are sorted and carry a fixed date, so the same source gives the same bytes.
Usage: python3 tools/pack.py          build them (run from the repo root)
       python3 tools/pack.py --check  build nothing, compare dist/ with skills/
The check exits 1 when a zip differs from its source. It also needs one zip for each skill, and no more.
"""
import os
import sys
import zipfile


def members(name):
    """What the pack of one skill holds, as (name in the zip, path on disk)."""
    root = os.path.join('skills', name)
    entries = []
    for base, dirs, files in os.walk(root):
        for n in dirs + files:
            if os.path.islink(os.path.join(base, n)):
                sys.exit('pack: %s is a link. A pack holds real files only.' % os.path.join(base, n))
        hidden = sorted(n for n in dirs + files if n.startswith('.') and n != '.DS_Store')
        for n in hidden:
            print('pack: left out, hidden: %s' % os.path.join(base, n))
        dirs[:] = sorted(d for d in dirs if d != '__pycache__' and not d.startswith('.'))
        entries += [os.path.join(base, fn) for fn in sorted(files) if not fn.startswith('.') and not fn.endswith('.pyc')]
    extras = ['CREDITS.md']
    if not os.path.isfile(os.path.join(root, 'LICENSE')):
        extras.append('LICENSE')
    for extra in extras:
        if not os.path.isfile(extra):
            sys.exit('pack: %s is missing at the repo root. Run python3 tools/credits.py' % extra)
        entries.append(extra)
    return [('%s/%s' % (name, p) if p in extras else os.path.relpath(p, 'skills').replace(os.sep, '/'), p) for p in entries]


def differs(name):
    """The names that are missing, extra or different in dist/<name>.zip."""
    out = os.path.join('dist', name + '.zip')
    if not os.path.isfile(out):
        return [out]
    want = dict(members(name))
    with zipfile.ZipFile(out) as z:
        names = z.namelist()
        bad = set(want) ^ set(names) | {n for n in names if names.count(n) > 1}
        for arc in set(want) & set(names):
            with open(want[arc], 'rb') as f:
                if f.read() != z.read(arc):
                    bad.add(arc)
    return sorted(bad)


def pack(name):
    entries = members(name)
    os.makedirs('dist', exist_ok=True)
    for ext in ('zip', 'skill'):
        out = os.path.join('dist', '%s.%s' % (name, ext))
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
            for arc, p in entries:
                info = zipfile.ZipInfo(arc, date_time=(2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = (0o755 if p.endswith(('.py', '.sh')) else 0o644) << 16
                with open(p, 'rb') as f:
                    z.writestr(info, f.read())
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
    if args:
        bad = ['dist/%s.zip is out of step: %s' % (n, d) for n in names for d in differs(n)]
        zips = sorted(f for f in os.listdir('dist') if f.endswith('.zip')) if os.path.isdir('dist') else []
        bad += ['dist/%s has no skill' % f for f in zips if f[:-4] not in names]
        for line in bad:
            print('pack: ' + line)
        print('pack: run python3 tools/pack.py' if bad else 'pack: in step')
        return 1 if bad else 0
    for n in names:
        print('packed %-5s %3d files' % (n, pack(n)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
