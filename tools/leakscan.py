#!/usr/bin/env python3
"""Leak scan for a public skills repo. Python 3 standard library only.

It flags mail addresses, phone numbers, card numbers and ID numbers.
It flags uuids, private links, keys, passwords and long ids.
It flags home folder paths and private network addresses.
It flags street addresses in the usual English shape.
It reads file names too. It cannot read pictures, fonts, PDFs or zips.
It reads each line twice: as typed, and as a reader sees it.
So an odd space, an odd hyphen or an HTML entity hides nothing. Nor does a coded link target.
It cannot know a name, or a password with no label.
It misses an address in another shape. It misses a few short ids that read like words.
Read your own text too.
These are let through on purpose:
  1. page addresses made of lower case words and hyphens, with few digits
  2. digits glued to a decimal point, a hash or a letter
  3. the author's public email and phone, from credits.json at the scanned root
  4. the commit that pins a workflow action, with its version beside it
  5. years, dates, round sizes and page ranges in the shape of a phone number
  6. stand-ins such as <password>, $PASSWORD, /home/user and the well known network ranges
  7. a number of 8 digits after a word such as ticket, build or invoice
  8. a code name given to a password, as in password = userPassword;

Usage:    python3 tools/leakscan.py [dir]
Optional: DENYLIST=/private/words.txt   one word or phrase per line, case ignored
Exit 0 when clean, 1 when anything is found. Exit 2 when the folder is missing, or the list cannot be used.
"""
import html
import json
import os
import re
import sys
import unicodedata
from urllib.parse import unquote

# tools/pack.py asks walk() which files the scan reads, and packs no other.
SKIP_DIRS = {'.git', 'node_modules'}
BINARY = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.ico', '.zip', '.skill', '.woff', '.woff2', '.ttf', '.otf', '.pdf'}
START, END = r'(?<![\w.#+/-])', r'(?![\w-]|\.\d)'
BYTE = r'(?:25[0-5]|2[0-4]\d|1?\d?\d)'
PERSON = r'(?!(?:user|username|you|yourname|your-name|your_name|name|me|runner)(?![\w.-]))[^\s/\\<>$%{}"\'`*|:;,()\[\]]+'   # a stand-in is no person
LOCAL = r'[A-Za-z0-9_%+](?:[A-Za-z0-9._%+-]{0,62}[A-Za-z0-9_%+-])?'
# A web path such as /home/index.html or /home/about is no person.
WEB = (r'(?![\w.-]+\.(?:html?|php|aspx?|jsp)\b(?!/))(?!(?:about|index|contact|login|settings|dashboard|profile|help|faq|news|products|services|search|blog)/?(?![\w./-]))')
ENDS = r'(?:com|org|net|edu|gov|info|biz|io|ai|in|uk|us|eu|sg|ca|de|fr|dev|xyz|me)\b(?![\w(/-])'   # common last parts, for an address with a gap
DRIVE = ''.join('(?<!%s )' % w for w in 'Google Hard USB Flash Shared Disk Thumb Pen External Network Cloud Team'.split()) + 'Drive'   # not a store of files
AT, BARE_AT = r'[\s_]{0,9}[\[({<][\s_]?at[\s_]?[\])}>][\s_]{0,9}', r'[\s_]{1,9}at[\s_]{1,9}'
DOT = r'(?:[\s_]{0,9}[\[({<][\s_]?(?:dot|\.)[\s_]?[\])}>][\s_]{0,9}|[\s_]{1,9}dot[\s_]{1,9})'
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
    # A call link, a text link or a chat link.
    ('phone number', re.compile(r'(?:wa\.me/|[?&]phone=|\b(?:tel|sms):)\+?\d(?:[ .()-]{0,2}\d){7,14}')),
    # Numbers written with a plus and a country code, or in the US shape with a separator.
    ('phone number', re.compile(r'(?<![\w+])\+\d{1,3}[ .-]?(?:\(\d{1,4}\)|\d)[\d .-]{5,14}\d(?!\d)')),
    ('phone number', re.compile(r'(?<![\w.#(-])(?:1[-. ])?(?:\(\d{3}\) ?|\d{3}[-. ])\d{3}[-. ]\d{4}(?![\w.-])')),
    # 11 digits with no gap. A US number starts with 1, a UK number with 0.
    ('phone number', re.compile(START + r'(?:1[2-9]\d{9}|0[1-9]\d{9})' + END)),
    # An Indian mobile split by a full stop.
    ('phone number', re.compile(r'(?<![\w.,#+-])[6-9]\d{4}\.\d{5}(?![\w-]|[.,]\d)')),
    ('uuid', re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')),
    ('private link', re.compile(r'(docs|drive|sheets)\.google\.com/[^ )]*/d/[A-Za-z0-9_-]{10,}|/folders/[A-Za-z0-9_-]{10,}'
                                r'|claude\.ai/(artifact|chat|project|share|code)/|trig_[A-Za-z0-9]+|/_blo[b]/'
                                r'|hooks\.slack\.com/services/|dropbox\.com/(s|sh|scl)/'
                                r'|figma\.com/(file|design|board|proto|slides|make)/[A-Za-z0-9]{10,}'
                                # Notion, Box and OneDrive. Their links need not hold a long id.
                                r'|\.notion\.site\b|(?i:\bnotion\.(?:so|site|com)/(?!(?:product|pricing|help|templates|blog|about|desktop|integrations|enterprise)\b)[\w-])'
                                r'|(?i:\bbox\.com/(?:s|v|file|files|folder|folders|notes|shared|integrations)/\w)'
                                r'|(?i:\b1drv\.(?:ms|com)/\w|\bonedrive\.live\.com/\S|\bsharepoint\.com/(?:\:|sites/|teams/|personal/|_layouts/))')),
    ('key', re.compile(r'\b(AKIA|ASIA)[A-Z0-9]{16}\b|-----BEGIN [A-Z ]*PRIVATE KEY'
                       # Keys that name their maker. A style class such as sk-circle has no digit or capital.
                       r'|(?<![A-Za-z0-9])(?:sk-(?=[\w-]*[0-9A-Z]|[a-z]{12})[\w-]{6,}|[srp]k_(?:live|test)_\w{6,}|gh[pousr]_\w{6,}|github_pat_\w{4,}|glpat-[\w-]{6,}'
                       r'|xox[a-z]-[\w-]{6,}|npm_(?=\w*[0-9A-Z])[A-Za-z0-9]{10,}|hf_(?=\w*[0-9A-Z])[A-Za-z0-9]{10,}|AIza[\w-]{10,})'
                       # A web token, in two or three parts.
                       r'|(?<![A-Za-z0-9])eyJ[\w-]{4,}\.[\w-]{4,}|\b[Bb]earer (?=[\w.~+/-]*\d)[\w.~+/-]{10,}')),
    # An Indian PAN. Its fourth letter names the kind of holder.
    ('tax number', re.compile(r'(?<![A-Za-z])[A-Z]{3}[ABCFGHJLPT][A-Z]\d{4}[A-Z](?![A-Za-z])')),
    ('tax number', re.compile(r'(?i)(?<![\w#-])[a-z]{3}[abcfghjlpt][a-z][ -]?\d{4}[ -]?[a-z](?![\w-])')),
    # Three shapes: UK national insurance number, Singapore ID and US social security number.
    ('ID number', re.compile(r'(?i)(?<![\w#-])(?!(?:am|an|as|at|be|by|he|in|is|me|my|of|on|or|to|up|us|we) [\d ]+(?-i:a)\b)'   # "at 250000 a year" is a sum
                             r'[a-z]{2}[ -]?(?:\d{2}[ -]?\d{2}[ -]?\d{2}|\d{3}[ -]\d{3})[ -]?[a-d](?![\w-])')),
    ('ID number', re.compile(r'(?i)(?<![\w#-])[stfgm][ -]?\d{7}[ -]?[a-z](?![\w-])')),
    ('ID number', re.compile(r'(?<![\w.#+-])(?!000)\d{3}-(?!00)\d{2}-(?!0000)\d{4}(?![\w-]|\.\d)')),
    ('ID number', re.compile(r'(?i)\b(?:ssn|social security)\b\D{0,20}\d{3}[ .-]?\d{2}[ .-]?\d{4}(?!\d)')),
    # A folder of one person. A web address such as example.com/home/about is not one.
    ('home folder path', re.compile(r'(?:(?<![\w.~/-])/(?:usr/|var/|export/)?|(?<=/)/)home/' + WEB + PERSON)),
    ('home folder path', re.compile(r'(?:(?<![\w.~/-])|(?<=/)|/mnt/[a-z]|\b[A-Za-z]:)[/\\]{1,4}(?:Users|Documents and Settings)[/\\]{1,4}(?!Shared\b|Public\b|Default\b)' + PERSON)),
    ('home folder path', re.compile(r'(?i)\b[a-z]:[/\\]{1,4}users[/\\]{1,4}(?!shared\b|public\b|default\b)' + PERSON)),
    # Three ranges for home and office networks. One for carriers and private tunnels. The ranges themselves pass.
    ('private network address', re.compile(r'(?<![\w.-])(?!(?:10\.0\.0\.0/8|172\.16\.0\.0/12|192\.168\.0\.0/16|100\.64\.0\.0/10)(?!\d))'
                                           r'(?:10\.%s|172\.(?:1[6-9]|2\d|3[01])|192\.168|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7]))\.%s\.%s(?!\d|\.\d)' % (BYTE, BYTE, BYTE))),
    ('private network address', re.compile(r'(?i)(?<![\w:])(?:f[cd][0-9a-f]{2}|fe80):(?=[0-9a-f:]*[0-9])(?:[0-9a-f]{0,4}:){1,7}[0-9a-f]{1,4}(?![\w:])')),
    ('street address', re.compile(r"(?<![\w.#-])\d{1,5}[A-Za-z]?(?:[/-]\d{1,4})?,? (?:[A-Z][\w.'-]* ){1,4}(?:Street|St|Road|Rd|Avenue|Ave|Lane|Ln|" + DRIVE + r"|Dr|Boulevard|Blvd|Court|Crescent|(?<!Steps )(?<!Deals )Close|Terrace|Marg|Nagar|Salai)\b(?!')")),
    ('mail address', re.compile(r'(?<![\w.%+-])' + LOCAL + r'\s{0,9}@\s{0,9}[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}(?![\w(/-])')),
    ('mail address', re.compile(r'(?<![\w.%+-])' + LOCAL + r'\s{0,9}@\s{0,9}[A-Za-z0-9-]+(?:\s{0,9}\.\s{0,9}[A-Za-z0-9-]+)*\s{0,9}\.\s{0,9}' + ENDS)),
    # Spelt out in words. With a plain "at", the dot must be spelt out too.
    ('mail address', re.compile(r'(?i)(?<![\w.%+-])(?!(?:look|looks|looking|see|find|found|us|page|site|website|hosted|available|online|is|are)\s+at\s)' + LOCAL + '(?:' + AT + '|' + BARE_AT + '|\\s?@\\s?)[a-z0-9-]+(?:' + DOT + '[a-z0-9-]+)*' + DOT + ENDS)),
    ('mail address', re.compile(r'(?i)(?<![\w.%+-])' + LOCAL + AT + r'[a-z0-9-]+(?:\s?\.\s?[a-z0-9-]+)*\.[a-z]{2,}\b')),
]
# An address cut by a line end. The cut is beside the @ or the last full stop. The next line may start with a comment or quote mark.
NEXT = r'[^\S\n]{0,40}\n[\s>*#/]{0,40}'
CUT_MAIL = re.compile(r'(?<![\w.%+-])' + LOCAL + '(?:' + NEXT + '@|@' + NEXT + r')(?:[A-Za-z0-9-]+\.)+' + ENDS
                      + '|(?<![\\w.%+-])' + LOCAL + '@[A-Za-z0-9-]+(?:\\.[A-Za-z0-9-]+)*(?:' + NEXT + r'\.|\.' + NEXT + ')' + ENDS)
LONG = re.compile(r'[A-Za-z0-9_-]{28,}')
SHORTER = re.compile(r'(?<![A-Za-z0-9_-])[A-Za-z0-9_-]{20,27}(?![A-Za-z0-9_-])')


# ---------- numbers that need more than a shape
SPAN = re.compile(r'(?<![\d#A-Za-z_/-])(?<![^A-Za-z]\.)(?<!^\.)(?<!\d[,:])\d(?:[ -]?\d){7,18}(?![\w-]|[.,:]\d)')
TALK = re.compile(r'(?i)\b(?:tele)?phones?\b|\bcall|\btel\b|\bph\b|mobile|\bcell\b|whats ?app|contact|hotline|\bfax\b|\bsms\b|\btext me\b|\bring\b')

NUMBERED = re.compile(r'(?i)\b(?:ticket|order|invoice|issue|bug|build|job|revision|changeset)(?: (?:no\.?|number|id))?[ :#]*$')


def luhn(d):
    """The check digit rule of payment cards."""
    return sum(sum(divmod(int(c) * (1 + i % 2), 10)) for i, c in enumerate(reversed(d))) % 10 == 0


def is_date(d):
    return bool(re.match(r'(?:19|20)\d\d(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])', d))


def harmless(groups):
    """Groups of four digits that read as years, round sizes or powers of two."""
    return (all(re.match(r'19|20|21', g) for g in groups) or all(g[-1] == '0' for g in groups)
            or all(int(g) & (int(g) - 1) == 0 for g in groups))


def number_kind(text):
    """The kind of private number in this text, or an empty string. A run that only looks odd is flagged."""
    talk = TALK.search(text)
    for m in SPAN.finditer(text):
        s = m.group()
        groups = re.split('[ -]', s)
        d, shape = ''.join(groups), [len(g) for g in groups]
        alone = not (re.search(r'\d[ ,]+$', text[:m.start()]) or re.match(r'[ ,]+\d', text[m.end():]))   # not one of a row, as in a drawing
        if 13 <= len(d) <= 19 and d[0] in '23456' and luhn(d) and (len(groups) == 1 or max(shape) <= 7 and min(shape) >= 2):
            if not (shape == [4] * len(shape) and harmless(groups)):
                return 'card number'
        if alone and shape in ([4] * 4, [4, 6, 5]) and d[0] != '0' and not harmless(groups):
            return 'card number'
        if shape == [16] and d[0] in '23456' and not d.endswith('0000'):
            return 'card number'
        if alone and shape == [4] * 3 and d[0] != '0' and not harmless(groups) or shape == [12] and not is_date(d) and not d.endswith('0000'):
            return 'ID number'
        if d[0] not in '01' and shape in ([8], [4, 4]):
            if talk:
                return 'phone number'
            if shape == [8] and not (NUMBERED.search(text[:m.start()]) or is_date(d) or d.endswith('0000') or int(d) & (int(d) - 1) == 0):
                return 'phone number'
            near = shape == [4, 4] and '-' in s and 0 <= int(groups[1]) - int(groups[0]) < 1000   # a range of pages or lines
            if alone and shape == [4, 4] and not (near or harmless(groups)):
                return 'phone number'
    return ''


# ---------- passwords
LABEL = r'(?:pass(?:word|wd|phrase|code)|\bpwd|\bpin code|(?:api|access|auth|secret|private|client)[ _-]?(?:key|token|secret))'
SECRET = re.compile(r'(?i)' + LABEL + r"""s?["'`*]{0,3}\s{0,9}(?P<sign>=>|:=|={1,3}|:)(?P<space>\s{0,9})[*`]{0,2}(?:(?P<mark>["'])(?P<quoted>[^"'\n]{3,200})(?P=mark)|(?P<bare>[^\s"'`,;]{3,200}))(?P<rest>.{0,3})""")
# A value filled in later, such as $PASSWORD, ${X}, <password> or {{ x }}. Lower case names must name a secret.
FILLED = (r'(?:\$(?:env:)?[A-Z_][A-Z0-9_]*(?!\w)|\$(?:env:)?[a-z_]*(?:pass|pwd|secret|token|key|cred)[a-z_]*(?!\w)|\$\{[^{}]*\}|\$?\{\{.*?\}\}|\$\(.*\)|<[^<>]+>'
          r'|\{[A-Za-z_]+(?:\.[A-Za-z_]+)*(?:![rsa])?\}|%\w+%|%\(\w+\)s|%s)')
FILLED_IN = re.compile(FILLED + r'(?:&\S*|[^\w\s]*(?!\w))')
SPOKEN = re.compile(r'(?i)' + LABEL + r"""["'`]?\s+(?:is|was)\s+["'`]?(?=[^\s"'`]*\d)(?=[^\s"'`]*[a-z])[^\s"'`]{4,}|"""
                    + LABEL + r"""s? {1,3}["'`](?=[^\s"'`]*\d)[^\s"'`]{4,}["'`]|--pass(?:word|wd)?[ =](?!["'-]|(?-i:""" + FILLED + r"""))\S{3,}""")
STAND_IN = re.compile(r"""(?ix) [*x._-]+ | \.\.\..* | your[ _-].* | \{\w+:.*
    | (?:process|os|self|this|args|opts|options|config|env|settings|request|req)\..*
    | [(\[]?(?:none|null|nil|undefined|true|false|string|str|text|bytes|optional|required|hidden|redacted|password|secret|input)(?:[.)}\]|]*|[ ]\(.*)""")
CALL = re.compile(r'[A-Za-z_$][\w.$:]*[(\[].*')   # os.environ["PW"] or getpass()
CODE_NAME = re.compile(r'(?!\w*\d)(?:[a-z]+[A-Z]\w*|\w+_\w+)')   # userPassword or user_password
DECLARED = re.compile(r'(?i)\b(?:let|const|var|val|auto|final|string) (?:\w+ )?\w*$')


def holds_secret(text):
    """A password or key with its label. A stand-in such as <password> or $PASSWORD passes."""
    for m in SECRET.finditer(text):
        sign, quoted, bare = m.group('sign', 'quoted', 'bare')
        v = quoted or bare
        filled = FILLED_IN.match(text, m.start('quoted' if quoted else 'bare'))   # <your password> holds a space, so look past v
        if STAND_IN.fullmatch(v.strip()) or filled and filled.end() >= m.end('quoted' if quoted else 'bare'):
            continue
        if bare and (sign in ('==', '===') or CALL.fullmatch(v)):   # code that compares two names, or calls something
            continue
        # A statement such as "let password = userPassword;" holds a name, not a value.
        if bare and sign == '=' and m.group('space') and m.group('rest').startswith(';'):
            if CODE_NAME.fullmatch(v) or v.isalpha() and DECLARED.search(text[:m.start()]):
                continue
        if bare and '=' in sign and m.group('space') and re.fullmatch(r'[(\[][A-Za-z_]+[)\]]?', v):   # the start of a function or a list
            continue
        # In a sentence, "Password: keep it safe" goes on after one plain word.
        plain_word = '=' not in sign and re.fullmatch(r"[(\[]?[A-Za-z]?[a-z'-]+", v)
        if quoted or not (plain_word and re.match(r' [a-z]', m.group('rest'))):
            return True
    return bool(SPOKEN.search(text))


PIN = re.compile(r'^(\s*(?:- )?uses: [\w.-]+/[\w./-]+@)[0-9a-f]{40}(?= # v\d)')


SPACES = '\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\x0b\x0c\x85'   # no tab: it parts columns of numbers
GAP = re.compile('[ %s]+' % SPACES)


def fold(line):
    """The line as a reader sees it: entities and link codes read, odd spaces, hyphens and digits made plain,
    and characters that show nothing taken out."""
    if line.isascii() and not re.search(r'[&%\\<\x0b\x0c]', line):
        return line
    s = html.unescape(html.unescape(line))
    s = re.sub(r'(?i)<wbr */?>|\\(?=[-+@_()])', '', s)   # Markdown may put a backslash before a sign
    s = unquote(unquote(s))
    s = GAP.sub(lambda m: ' ' if m.group().strip(' ') else m.group(), s)   # plain spaces stay as typed
    out = []
    for c in unicodedata.normalize('NFKC', s):
        kind = unicodedata.category(c)
        if kind == 'Cf' or '\ufe00' <= c <= '\ufe0f' or c == '\u034f':
            continue
        out.append('-' if kind == 'Pd' or c == '\u2212' else str(unicodedata.digit(c)) if kind == 'Nd' else c)
    return ''.join(out)


def is_article_slug(s):
    """Lower case words joined by hyphens, with few digits: a page address, not an id."""
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)+', s):
        return False
    return sum(ch.isdigit() for ch in s) <= len(s) // 10


def is_short_id(s):
    """20 to 27 letters and digits mixed, as in many share links. Names made of words and short numbers pass."""
    # A random id changes between capitals, small letters and digits every letter or two. A camel case name does so far less.
    if re.search('[a-z]', s) and re.search('[A-Z]', s):
        runs = len(re.findall(r'[A-Z]?[a-z]+|[A-Z]+(?![a-z])|[A-Z]+|\d+', s))
        if sum(c.isalnum() for c in s) < runs * (2.5 if re.search('[-_]', s) else 3):
            return True
    if sum(c.isdigit() for c in s) < 3 or not re.search('[A-Za-z]', s):
        return False
    return not all(re.fullmatch(r'(?:[A-Z]?[a-z]+|[A-Z]+)\d{0,2}|\d{1,4}[a-z]{0,2}|[0-9A-F]{6}|', w) for w in re.split('[-_]', s))


def untag(s):
    """The line with its tags and its Markdown stars taken out. They may sit inside a mail address."""
    return re.sub(r'<[^<>]{0,300}>|[*`]', '', s)


def unmark(s):
    """The line with its text styles taken out, as in **Password:** or <b>Password:</b>. Other tags stay: <password> is a stand-in."""
    s = re.sub(r'(?i)<(/?)(?:code|kbd|samp|tt)(?:\s[^<>]{0,300})?>', lambda m: '`' if m.group(1) else '', s)
    s = re.sub(r'(?i)</?(?:b|strong|i|em|u|span|mark|small|font|label|td|th|dt|dd|br)(?:\s[^<>]{0,300}|/)?>', '', s)
    return re.sub(r'(?<![*_\w])[*_]{1,3}(?=[\w"\'`])|(?<=[\w:="\'`.])[*_]{1,3}(?![*_\w])', '', s)


def credits_allow(root):
    """The author's public email and phone, from credits.json. These are meant to be public."""
    path = os.path.join(root, 'credits.json')
    if not os.path.isfile(path):
        return []
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    return [data[k] for k in ('email', 'phone') if isinstance(data.get(k), str) and data[k]]


def walk(root):
    """Every file the scan reads or names, as (path, path from root). Only .git, node_modules and Python's own cache are left out."""
    for base, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for fn in sorted(files):
            if not (fn.endswith('.pyc') and os.path.basename(base) == '__pycache__'):
                yield os.path.join(base, fn), os.path.relpath(os.path.join(base, fn), root)


def scan(root, deny):
    """Every check runs on the whole line, links included, and on each file name."""
    hits = []
    allow = credits_allow(root)

    def look(where, line, ids):
        """ids is the text to search for long ids. It is empty for a file name."""
        plain = fold(line)
        texts = [line] if plain == line else [line, plain]
        clean = list(texts)
        for v in allow:
            clean = [t.replace(v, '') for t in clean]
        for label, rx in CHECKS:
            if any(rx.search(t) for t in clean):
                hits.append((label, where, line.strip()[:120]))
        if any(holds_secret(t) for t in dict.fromkeys(clean + [unmark(t) for t in clean])):
            hits.append(('password or key', where, line.strip()[:120]))
        kind = next(filter(None, map(number_kind, clean)), '')
        if kind:
            hits.append((kind, where, line.strip()[:120]))
        bare = [t for t in map(untag, clean) if t not in clean]
        if any(rx.search(t) for t in bare for label, rx in CHECKS if label == 'mail address'):
            hits.append(('mail address', where, line.strip()[:120]))
        for m in SHORTER.findall(ids):
            if is_short_id(m):
                hits.append(('long id or token', where, m))
        for m in LONG.findall(ids):
            # A rule of dashes or underscores, as in a licence header, is not an id.
            if set(m) <= set('-_'):
                continue
            if not is_article_slug(m):
                hits.append(('long id or token', where, m[:60]))
        for w in deny:
            if any(w in t.lower() for t in texts):
                hits.append(('word from your private list', where, line.strip()[:120]))

    for path, rel in walk(root):
        fn = os.path.basename(rel)
        look(rel, rel, '')
        try:
            with open(path, encoding='utf-8') as f:
                text = f.read()
        except (UnicodeDecodeError, OSError):
            text = '\0'
        # UTF-16 text may decode here with a NUL beside each letter. No check would then match.
        if '\0' in text:
            # A picture or a font is expected here. Plain text with such a name is read like any other.
            if os.path.splitext(fn)[1].lower() not in BINARY:
                hits.append(('file the scan cannot read', rel, 'not UTF-8 text, or not readable'))
            continue
        # Only a step line in a workflow file may carry a pinned action id.
        in_workflows = (os.path.dirname(rel) == os.path.join('.github', 'workflows')
                        and os.path.splitext(fn)[1].lower() in ('.yml', '.yaml'))
        # Split on line ends only. Other breaks, such as U+2028, would cut a number in two.
        for n, line in enumerate(text.split('\n'), 1):
            look('%s:%d' % (rel, n), line, PIN.sub(r'\1', line) if in_workflows else line)
        whole = '\n'.join(untag(fold(line)) for line in text.split('\n'))
        for v in allow:
            whole = whole.replace(v, '')
        for m in CUT_MAIL.finditer(whole):
            hits.append(('mail address', '%s:%d' % (rel, whole.count('\n', 0, m.start()) + 1), ' '.join(m.group().split())[:120]))
    return list(dict.fromkeys(hits))   # two patterns may find the same thing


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
