#!/usr/bin/env python3
"""Build dist/<name>.zip and dist/<name>.skill for every skill. Standard library only.

Both files hold the same thing: the skill folder at the top level.
Each skill also gets the repo's CREDITS.md, and LICENSE if its folder has none.
Entries are sorted and carry a fixed date, so the same source gives the same bytes.
Usage: python3 tools/pack.py        (run from the repo root)
"""
import os
import sys
import zipfile

SKIP = {'__pycache__', '.DS_Store'}


def pack(name):
    root = os.path.join('skills', name)
    entries = []
    for base, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP)
        for fn in sorted(files):
            if fn in SKIP or fn.endswith('.pyc'):
                continue
            entries.append(os.path.join(base, fn))
    extras = ['CREDITS.md']
    if not os.path.isfile(os.path.join(root, 'LICENSE')):
        extras.append('LICENSE')
    for extra in extras:
        if not os.path.isfile(extra):
            sys.exit('pack: %s is missing at the repo root. Run python3 tools/credits.py' % extra)
        entries.append(extra)
    os.makedirs('dist', exist_ok=True)
    for ext in ('zip', 'skill'):
        out = os.path.join('dist', '%s.%s' % (name, ext))
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
            for p in entries:
                arc = '%s/%s' % (name, p) if p in extras else os.path.relpath(p, 'skills').replace(os.sep, '/')
                info = zipfile.ZipInfo(arc, date_time=(2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = (0o755 if p.endswith(('.py', '.sh')) else 0o644) << 16
                with open(p, 'rb') as f:
                    z.writestr(info, f.read())
    return len(entries)


def main():
    names = sorted(d for d in os.listdir('skills') if os.path.isfile(os.path.join('skills', d, 'SKILL.md')))
    for n in names:
        print('packed %-5s %3d files' % (n, pack(n)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
