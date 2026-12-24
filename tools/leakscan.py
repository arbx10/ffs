#!/usr/bin/env python3
"""Leak scan for a public skills repo. Python 3 standard library only.

It flags mail addresses, phone numbers, uuids, private links, keys and long ids.
It reads file names too. It cannot read pictures, fonts, PDFs or zips.
It cannot know a short password or a street address. Read your own text too.
Four things are let through on purpose, and only these four:
  1. page addresses made of lower case words and hyphens, with few digits
  2. digits glued to a decimal point, a hash or a letter
  3. the email and phone in credits.json at the scanned root, the author's own public credits
  4. the commit that pins a workflow action, with its version beside it

Usage:    python3 tools/leakscan.py [dir]
Optional: DENYLIST=/private/words.txt   one word or phrase per line, case ignored
Exit 0 when clean, 1 when anything is found. Exit 2 when the folder is missing, or the list cannot be used.
"""
import json
import os
import re
import sys

SKIP_DIRS = {'.git', 'node_modules', '__pycache__'}
BINARY = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.ico', '.zip', '.skill', '.woff', '.woff2', '.ttf', '.otf', '.pdf'}
CHECKS = [
    # The first part starts at the start of a word, so one very long line stays quick.
    ('mail address', re.compile(r'(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')),
    # Ten digits in a row, with an optional country code. Digits glued to a decimal point,
    # a hash or a letter are skipped: those are numbers in code and colour codes, not phones.
    # A full stop may end the number, or a short word before it, as in "Ph.".
    ('phone number', re.compile(r'(?<![\d#A-Za-z])(?<![^A-Za-z]\.)(?<!^\.)(?:\+\d{1,3}[ -]?)?\d{5}[ -]?\d{5}(?!\d|\.\d)')),
    # An Indian mobile with its country code and no plus.
    ('phone number', re.compile(r'(?<![\w.#+-])91[6-9]\d{9}(?!\d|\.\d)')),
    # An area code that starts with a zero, then two groups.
    ('phone number', re.compile(r'(?<![\w.#+-])(?<!\d )\(?0\d{2,4}\)?[ -]\d{3,4}[ -]?\d{3,4}(?!\d|[.-]\d)')),
    # A call link or a chat link.
    ('phone number', re.compile(r'(?:wa\.me/|[?&]phone=|\btel:)\+?\d{8,15}')),
    # Numbers written with a plus and a country code, or in the US shape with a separator.
    ('phone number', re.compile(r'(?<![\w+])\+\d{1,3}[ .-]?(?:\(\d{1,4}\)|\d)[\d .-]{5,14}\d(?!\d)')),
    ('phone number', re.compile(r'(?<![\w.#(-])(?:1[-. ])?(?:\(\d{3}\) ?|\d{3}[-. ])\d{3}[-. ]\d{4}(?![\w.-])')),
    ('uuid', re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')),
    ('private link', re.compile(r'(docs|drive|sheets)\.google\.com/[^ )]*/d/[A-Za-z0-9_-]{10,}|/folders/[A-Za-z0-9_-]{10,}'
                                r'|claude\.ai/(artifact|chat)/|trig_[A-Za-z0-9]+|/_blo[b]/'
                                r'|hooks\.slack\.com/services/|dropbox\.com/(s|sh|scl)/'
                                r'|figma\.com/(file|design|board|proto|slides|make)/[A-Za-z0-9]{10,}')),
    ('key', re.compile(r'\b(AKIA|ASIA)[A-Z0-9]{16}\b|-----BEGIN [A-Z ]*PRIVATE KEY')),
    # An Indian PAN. Its fourth letter names the kind of holder.
    ('tax number', re.compile(r'(?<![A-Za-z])[A-Z]{3}[ABCFGHJLPT][A-Z]\d{4}[A-Z](?![A-Za-z])')),
]
LONG = re.compile(r'[A-Za-z0-9_-]{28,}')
PIN = re.compile(r'^(\s*(?:- )?uses: [\w.-]+/[\w./-]+@)[0-9a-f]{40}(?= # v\d)')


def is_article_slug(s):
    """Lower case words joined by hyphens, with few digits: a page address, not an id."""
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)+', s):
        return False
    return sum(ch.isdigit() for ch in s) <= len(s) // 10


def credits_allow(root):
    """The author's public email and phone, from credits.json. These are meant to be public."""
    path = os.path.join(root, 'credits.json')
    if not os.path.isfile(path):
        return []
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    return [data[k] for k in ('email', 'phone') if isinstance(data.get(k), str) and data[k]]


def scan(root, deny):
    """Every check runs on the whole line, links included, and on each file name."""
    hits = []
    allow = credits_allow(root)

    def look(where, line, ids):
        """ids is the text to search for long ids. It is empty for a file name."""
        clean = line
        for v in allow:
            clean = clean.replace(v, '')
        for label, rx in CHECKS:
            if rx.search(clean):
                hits.append((label, where, line.strip()[:120]))
        for m in LONG.findall(ids):
            # A rule of dashes or underscores, as in a licence header, is not an id.
            if set(m) <= set('-_'):
                continue
            if not is_article_slug(m):
                hits.append(('long id or token', where, m[:60]))
        low = line.lower()
        for w in deny:
            if w in low:
                hits.append(('word from your private list', where, line.strip()[:120]))

    for base, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for fn in sorted(files):
            path = os.path.join(base, fn)
            rel = os.path.relpath(path, root)
            look(rel, rel, '')
            if os.path.splitext(fn)[1].lower() in BINARY:
                continue
            try:
                with open(path, encoding='utf-8') as f:
                    text = f.read()
            except (UnicodeDecodeError, OSError):
                text = '\0'
            # UTF-16 text may decode here with a NUL beside each letter. No check would then match.
            if '\0' in text:
                hits.append(('file the scan cannot read', rel, 'not UTF-8 text, or not readable'))
                continue
            # Only a step line in a workflow file may carry a pinned action id.
            in_workflows = (os.path.dirname(rel) == os.path.join('.github', 'workflows')
                            and os.path.splitext(fn)[1].lower() in ('.yml', '.yaml'))
            for n, line in enumerate(text.splitlines(), 1):
                look('%s:%d' % (rel, n), line, PIN.sub(r'\1', line) if in_workflows else line)
    return hits


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else '.'
    # A mistyped folder holds no files, so the scan would call it clean.
    if not os.path.isdir(root):
        print('leak scan: not a folder: %s' % root)
        return 2
    deny = []
    dl = os.environ.get('DENYLIST')
    if dl:
        # A mistyped path must stop the scan. A silent pass would hide a leak.
        if not os.path.isfile(dl):
            print('leak scan: DENYLIST is not a file: %s' % dl)
            return 2
        try:
            with open(dl, encoding='utf-8-sig') as f:   # some editors add a byte order mark
                text = f.read()
        except UnicodeDecodeError:
            text = '\0'
        # UTF-16 text may decode here with a NUL beside each letter. No word would then match.
        if '\0' in text:
            print('leak scan: DENYLIST is not UTF-8 text: %s' % dl)
            return 2
        deny = [w.strip().lower() for w in text.split('\n') if w.strip()]
    hits = scan(root, deny)
    for label, where, what in hits:
        print('FOUND %s  %s  %s' % (label, where, what))
    if not hits:
        print('leak scan: clean')
    return 1 if hits else 0


if __name__ == '__main__':
    sys.exit(main())
