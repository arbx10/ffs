#!/usr/bin/env python3
"""HEX: cast a full fork of the Forever Design System (FDS) from your decisions.

Python 3 standard library only. MIT licence.

  hex.py init                      print a blank decisions file
  hex.py cast FILE --out DIR       build the fork: tokens, css, guides, hex sheet
  hex.py check DIR_OR_TOKENS       print the contrast table for any fork
  hex.py diff A B                  list the colour tokens that differ
                                   the word base means the FDS copy in this skill
  hex.py css TOKENS                print tokens.css for a tokens.json
  hex.py sampler TOKENS            print a one page sampler for a tokens.json
"""
import argparse
import colorsys
import copy
import html
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_BASE = os.path.normpath(os.path.join(HERE, '..', 'base'))
WHITE, BLACK = '#FFFFFF', '#000000'
ALIAS = re.compile(r'\{([a-z0-9-]+)\}')

BLANK = {
    'name': 'Your Brand',
    'code': 'ABCD',
    'main': '#0097DF',
    'link': None,
    'accent': None,
    'constants': {},
    'overrides': {},
    'fonts': {'sans': None, 'tweet': None, 'display': None},
    'logo': {'dark': None, 'light': None},
    'notes': '',
}


# ---------- colour maths (WCAG 2.x).
def parse_hex(s):
    s = str(s).strip().lstrip('#')
    if len(s) in (3, 4):
        s = ''.join(c * 2 for c in s)
    if len(s) == 8:
        s = s[:6]
    if not re.fullmatch(r'[0-9a-fA-F]{6}', s):
        raise ValueError('not a hex colour: %r' % s)
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def to_hex(rgb):
    return '#%02X%02X%02X' % tuple(max(0, min(255, int(round(c)))) for c in rgb)


def norm(s):
    return to_hex(parse_hex(s)) if s else None


def _lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminance(rgb):
    r, g, b = (_lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def ratio_text(r):
    """Two decimals, cut not rounded, so 4.499 never reads as 4.50."""
    return '%.2f:1' % (int(r * 100 + 1e-9) / 100.0)


def shade_to_pass(rgb, grounds, target=4.5, direction='darker'):
    """Walk HSL lightness until the colour passes on every ground. Hue and saturation stay."""
    h, l, s = colorsys.rgb_to_hls(*(c / 255.0 for c in rgb))
    start = int(l * 1000)
    steps = range(start, -1, -1) if direction == 'darker' else range(start, 1001)
    for i in steps:
        cand = tuple(int(round(c * 255)) for c in colorsys.hls_to_rgb(h, i / 1000.0, s))
        if all(contrast(cand, g) >= target for g in grounds):
            return cand
    return None


# ---------- tokens
def load_tokens(path):
    if os.path.isdir(path):
        path = os.path.join(path, 'tokens.json')
    with open(path, encoding='utf-8') as f:
        tok = json.load(f)
    try:
        for t in tok['color']['tokens']:
            css_name(t['name'])
            if not (isinstance(t['value'], str) and t['value'].isprintable()):
                raise ValueError('token value is not plain text: %s' % t['name'])
    except (KeyError, TypeError):
        raise ValueError('not a tokens.json file: %s' % path) from None
    return tok


def check_decisions(dec):
    """The shape of a decisions file. The values are checked where they are used."""
    if not isinstance(dec, dict):
        raise SystemExit('the decisions file must hold one JSON object')
    for k in ('code', 'main', 'link', 'accent', 'notes'):
        if dec.get(k) is not None and not isinstance(dec[k], str):
            raise SystemExit('%s must be text or null' % k)
    for k in ('constants', 'overrides', 'fonts', 'logo'):
        if dec.get(k) is not None and not isinstance(dec[k], dict):
            raise SystemExit('%s must be a JSON object' % k)
    # Text that cannot be written must stop the cast before the first file.
    try:
        json.dumps(dec, indent=2, ensure_ascii=False).encode('utf-8')
    except UnicodeEncodeError:
        raise SystemExit('the decisions file holds broken text: half of a character pair') from None


def solid(v, what):
    """A solid colour as #RRGGBB, or None when nothing was given. A see-through one has no fixed contrast."""
    if v is None or v == '':
        return None
    s = str(v).strip().lstrip('#')
    if not re.fullmatch(r'[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8}', s):
        raise SystemExit('%s is not a hex colour: %r' % (what, str(v)[:80]))
    if see_through(s):
        raise SystemExit('%s must be a solid colour. Leave out the alpha digits: %s' % (what, v))
    return norm(s)


def see_through(s):
    s = s.strip().lstrip('#')
    return (len(s) == 4 and s[3:].lower() != 'f') or (len(s) == 8 and s[6:].lower() != 'ff')


def as_alias(v):
    """Write var(--name) as {name}, so both forms get the same checks."""
    m = re.fullmatch(r'\s*var\(--([a-z0-9-]+)\)\s*', v)
    return '{%s}' % m.group(1) if m else v


def colour_map(tok):
    return {t['name']: as_alias(t['value']) for t in tok['color']['tokens']}


def resolve(cmap, name, depth=0):
    v = cmap.get(name)
    if v is None:
        return None
    m = ALIAS.fullmatch(v.strip())
    if m and depth < 8:
        return resolve(cmap, m.group(1), depth + 1)
    return v


# A colour value HEX will write into CSS and HTML: a hex code, a token alias or a named colour.
# A colour function may hold plain numbers only. The Lab family may also take a minus sign.
COLOUR = re.compile(r'#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})|\{[a-z0-9-]+\}'
                    r'|rgba?\([0-9., %/]+\)|hsla?\((?:[0-9., %/]|deg)+\)'
                    r'|(?:oklch|oklab|lab|lch)\((?:[0-9. %/]|(?<=[ (])-(?=[0-9.])|deg|none)+\)|[a-zA-Z]{3,24}')


def css_value(v):
    """Text that is safe inside one CSS declaration. Anything that could close it, or load a file, is refused.
    An open quote or bracket is refused too. It would swallow the lines after it."""
    s = str(v)
    bare = re.sub(r'"[^"]*"|\'[^\']*\'', ' ', s)   # closed strings are safe
    depth = 0
    for c in bare:
        depth += (c == '(') - (c == ')')
        if depth < 0:
            break
    if (re.search(r'[;{}<>\\]|/\*|(?:url|src|image|image-set)\(', s, re.I) or not s.isprintable()
            or depth or re.search(r'["\'\[\]]', bare)):
        raise ValueError('value is not safe in CSS: %r' % s[:80])
    return s


def css_name(v):
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9-]*', str(v)):
        raise ValueError('name is not safe in CSS: %r' % str(v)[:80])
    return v


def rgb_of(cmap, name):
    try:
        v = resolve(cmap, name)
        return None if see_through(v) else parse_hex(v)
    except (ValueError, TypeError, AttributeError):
        return None


PINNED = 'pinned in your decisions'
RULE = 3.0   # WCAG 1.4.11, parts that are not text
# (text token, ground token, ratio needed, what the pair is for)
PAIRS = [
    ('link', 'surface', 4.5, 'links and eyebrows on cards'),
    ('link', 'page-bg', 4.5, 'links on the page ground'),
    ('on-hero', 'hero', 4.5, 'text on the cover ground'),
    ('on-rule', 'rule', 4.5, 'text on chips'),
    ('ink', 'surface', 4.5, 'body text on cards'),
    ('ink', 'page-bg', 4.5, 'body text on the page ground'),
    ('heading', 'surface', 4.5, 'page headings on cards'),
    ('heading', 'page-bg', 4.5, 'page headings on the page ground'),
    ('on-accent', 'accent', 4.5, 'text on the accent'),
    ('band-text', 'band', 4.5, 'callout band text'),
    ('band-label', 'band', 4.5, 'callout band label'),
    ('button-text', 'button-bottom', 4.5, 'button labels'),
    ('paper-ink', 'paper', 4.5, 'clipping headline'),
    ('paper-text', 'paper', 4.5, 'clipping byline'),
    ('paper-label', 'paper', 4.5, 'clipping label'),
    ('rule', 'surface', RULE, 'rules and chart bars on cards, not text'),
    ('rule', 'page-bg', RULE, 'rules on the page ground, not text'),
    ('muted', 'surface', 4.5, 'captions on cards'),
    ('muted', 'page-bg', 4.5, 'footers and captions on the page ground'),
]


# A note makes a contrast claim when it holds a ratio, pass or fail.
CLAIM = re.compile(r'\d:1\b|\bpass|\bfail', re.I)

# The tokens a cast may choose a value for. Each has the grounds it is measured on.
PICKED = {'link': ('surface', 'page-bg'), 'on-hero': ('hero',), 'on-rule': ('rule',), 'on-accent': ('accent',), 'band-label': ('band',)}


def chosen_lines(chosen, changed):
    """The list of values a machine chose, one line each. The guide and the screen both show it."""
    lines = []
    if not any(c['set_by'] == 'cast' for c in chosen):
        lines.append('Nothing. %s stand.' % ('Your own values and the base colours' if changed else 'The base colours'))
        lines += [''] if chosen else []
    return lines + ['- `%s` %s: %s.' % (c['token'], c['value'], c['why']) for c in chosen]


def advice(ratio, need):
    """What a failing pair may still do. WCAG asks 3 to 1 of large text, so under that no text size passes."""
    if ratio >= need:
        return ''
    if need == RULE:
        return 'decoration only, it must not carry meaning alone'
    return 'large text only, 24px or more' if ratio >= 3.0 else 'decoration only, never text'


def contrast_table(tok):
    cmap = colour_map(tok)
    rows = []
    for text, ground, need, use in PAIRS:
        if text == 'on-hero' and 'on-hero' not in cmap:
            text = 'surface'
        a, b = rgb_of(cmap, text), rgb_of(cmap, ground)
        if a is None or b is None:
            continue
        r = contrast(a, b)
        rows.append({'text': text, 'ground': ground, 'text_hex': to_hex(a), 'ground_hex': to_hex(b),
                     'ratio': round(r, 2), 'shown': ratio_text(r), 'need': need, 'ok': r >= need, 'use': use, 'advice': advice(r, need)})
    return rows


def unchecked(tok):
    """Pairs the table leaves out because a colour is missing or is not a solid hex code."""
    cmap = colour_map(tok)
    out = []
    for text, ground, need, use in PAIRS:
        bad = [n for n in (text, ground) if rgb_of(cmap, n) is None and not (n == 'on-hero' and n not in cmap)]
        if bad:
            out.append('not checked: %s on %s. No solid hex code for %s.' % (text, ground, ' or '.join(bad)))
    return out


# Ubuntu ships in assets/fonts. No page calls Google Fonts (legal check 2, 16 Dec 2026).
FONT_FACES = (
    '@font-face { font-family: "Ubuntu"; font-style: normal; font-weight: 400; font-display: swap; '
    'src: url("assets/fonts/Ubuntu-R.ttf") format("truetype"); }',
    '@font-face { font-family: "Ubuntu"; font-style: normal; font-weight: 700; font-display: swap; '
    'src: url("assets/fonts/Ubuntu-B.ttf") format("truetype"); }',
)


def tokens_css(tok):
    out = ['/* Generated by HEX from tokens.json. Do not edit by hand. */', *FONT_FACES, ':root {']
    for t in tok['color']['tokens']:
        m = ALIAS.fullmatch(t['value'].strip())
        out.append('  --%s: %s;' % (css_name(t['name']), 'var(--%s)' % m.group(1) if m else css_value(t['value'])))
    for k, v in tok.get('type', {}).get('families', {}).items():
        out.append('  --font-%s: %s;' % (css_name(k), css_value(v)))
    for sec in ('spacing', 'radius'):
        for t in tok.get(sec, {}).get('tokens', []):
            out.append('  --%s: %s;' % (css_name(t['name']), css_value(t['value'])))
    out.append('}')
    keys = (('fontSize', 'font-size'), ('fontWeight', 'font-weight'), ('lineHeight', 'line-height'),
            ('letterSpacing', 'letter-spacing'), ('textTransform', 'text-transform'))
    for g in tok.get('type', {}).get('groups', []):
        for s in g.get('styles', []):
            fam = s.get('family') or g.get('family')
            decl = ['font-family: var(--font-%s)' % css_name(fam)] if fam else []
            decl += ['%s: %s' % (css, css_value(s[k])) for k, css in keys if k in s]
            out.append('.%s { %s; }' % (css_name(s['name']), '; '.join(decl)))
    return '\n'.join(out) + '\n'


SAMPLER = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="script-src 'none'; connect-src 'none'; object-src 'none'; frame-src 'none'; base-uri 'none'; form-action 'none'">
<link rel="stylesheet" href="tokens.css">
<title>__NAME__ sampler</title>
<style>
  html, body { margin: 0; }
  body { background: var(--page-bg); color: var(--ink); font-family: var(--font-sans); }
  .slide { max-width: 1200px; margin: 0 auto; padding-bottom: 40px; }
  .hero { background: var(--hero); color: var(--on-hero, var(--surface)); padding: 56px 64px 48px; }
  .hero h1 { margin: 0; font-size: 84px; line-height: .95; letter-spacing: -.02em; }
  .hero p { margin: 14px 0 0; font-size: 24px; }
  .body { padding: 40px 64px 0; }
  .eyebrow { color: var(--link); font-size: 18px; letter-spacing: 4px; text-transform: uppercase; margin: 0 0 10px; }
  h2 { margin: 0 0 8px; font-size: 44px; line-height: 1.1; }
  .lead { margin: 0 0 28px; font-size: 24px; color: var(--text); }
  .row { display: grid; grid-template-columns: repeat(3, 1fr); gap: 40px; margin-bottom: 32px; }
  .stat { border-top: 6px solid var(--rule); padding-top: 12px; }
  .stat.first { border-top-color: var(--accent); }
  .stat b { display: block; font-size: 56px; line-height: 1.05; font-variant-numeric: tabular-nums; }
  .stat span { font-size: 20px; }
  .cards { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin-bottom: 28px; }
  .card { background: var(--surface); border: 2px solid var(--line); border-radius: var(--radius-slide); padding: 22px 26px; font-size: 20px; }
  .card p { margin: 12px 0 0; }
  .card a { color: var(--link); font-weight: 700; }
  .chip { display: inline-block; background: var(--rule); color: var(--on-rule); border-radius: var(--radius-pill); padding: 6px 18px; font-weight: 700; font-size: 18px; }
  .quiet { color: var(--muted); }
  .band { background: var(--band); border-radius: var(--radius-slide); padding: 20px 32px; display: flex; gap: 24px; align-items: center; font-size: 22px; }
  .band b { color: var(--band-label); white-space: nowrap; }
  .band span { color: var(--band-text); }
  @media (max-width: 700px) {
    .hero { padding: 32px 16px 28px; }
    .hero h1 { font-size: 48px; overflow-wrap: anywhere; }
    .body { padding: 28px 16px 0; }
    .row, .cards { grid-template-columns: 1fr; }
    .band { flex-direction: column; align-items: flex-start; gap: 8px; }
  }
</style>
</head>
<body>
<main>
<div class="slide">
<div class="hero"><h1>__NAME__</h1><p>__TAG__</p></div>
<div class="body">
<p class="eyebrow">The plan</p>
<h2>One clear point per slide.</h2>
<p class="lead">A lead line says why the point matters.</p>
<div class="row">
<div class="stat first"><b>50M+</b><span>sample measure one</span></div>
<div class="stat"><b>2.5M</b><span>sample measure two</span></div>
<div class="stat"><b>About 43,000</b><span>sample measure three</span></div>
</div>
<div class="cards">
<div class="card"><span class="chip">Sample</span><p>Cards lift by colour, never by shadow. <a href="#">A link looks like this.</a></p></div>
<div class="card"><p>Body text sits in ink on the card ground.</p><p class="quiet">A caption names the source and the date.</p></div>
</div>
<div class="band"><b>Day 100: 10 Apr 2030</b><span>One line the slide must land.</span></div>
</div>
</div>
</main>
</body>
</html>
"""


def sampler(name, tag):
    return SAMPLER.replace('__NAME__', html.escape(name)).replace('__TAG__', html.escape(tag))


def read_text(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def write_text(path, text):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def slug(s):
    return re.sub(r'-+', '-', re.sub(r'[^a-z0-9]+', '-', s.lower())).strip('-') or 'brand'


def clean_name(v):
    """The brand name on one line, with no control characters. The two joiners stay: Indic names need them."""
    if v is None:
        v = ''
    if not isinstance(v, str):
        raise SystemExit('name must be text')
    s = ' '.join(''.join(c if c.isprintable() or c in '\u200c\u200d' else ' ' for c in v).split())
    if len(s) > 80:
        raise SystemExit('name is longer than 80 characters')
    return s or 'My Brand'


def md(s):
    """Text that Markdown shows as typed, in a line or in a table cell."""
    return re.sub(r'([\\`*\[\]<>|])', r'\\\1', s)


def yaml_text(s):
    """A one line YAML value. Quoted only when a plain one could be misread."""
    return json.dumps(s, ensure_ascii=False) if re.search(r'[:#"\\]', s) else s


# ---------- the cast
WRITES = ('components', 'assets', 'tokens.json', 'tokens.css', 'decisions.json', 'sampler.html', 'README.md',
          'FDS-README.md', 'LICENSE-FDS', 'HEX-SHEET.md', 'hex-sheet.html', 'SKILL.md')


def check_out(out_dir, base_dir, force):
    """Stop before writing where a write could land on the base, or outside the output folder."""
    out, base = os.path.realpath(out_dir), os.path.realpath(base_dir)
    if (out + os.sep).startswith(base + os.sep) or (base + os.sep).startswith(out.rstrip(os.sep) + os.sep):
        raise SystemExit('output folder overlaps the base system: %s\npick a folder of its own.' % out_dir)
    if os.path.exists(out_dir) and not os.path.isdir(out_dir):
        raise SystemExit('output path is a file, not a folder: %s' % out_dir)
    if os.path.isdir(out_dir) and os.listdir(out_dir) and not force:
        raise SystemExit('output folder is not empty: %s\nuse --force to write over files. Nothing is ever deleted.' % out_dir)
    for top in WRITES:
        p = os.path.join(out_dir, top)
        found = [p] + [os.path.join(b, n) for b, ds, fs in os.walk(p) for n in ds + fs]
        for q in found:
            if os.path.islink(q):
                raise SystemExit('output folder holds a link, and HEX will not write through it: %s' % q)


def cast(dec, base_dir, out_dir, force=False, dec_dir='.'):
    check_decisions(dec)
    base = load_tokens(base_dir)
    tok = copy.deepcopy(base)
    toks = tok['color']['tokens']
    idx = {t['name']: t for t in toks}
    name = clean_name(dec.get('name'))
    code = re.sub(r'[^A-Za-z]', '', dec.get('code') or '').upper()
    warns, touched = [], []
    if code and len(code) != 4:
        warns.append('code is %d letters; the rule is four' % len(code))

    main = solid(dec.get('main'), 'main')
    over = {}
    for n, v in (dec.get('overrides') or {}).items():
        if n not in idx and not (n == 'on-hero' and main):
            raise SystemExit('override names a token the base does not have: %s' % n)
        s = v.strip() if isinstance(v, str) else ''
        s = '#' + s if re.fullmatch(r'[0-9a-fA-F]{3,8}', s) else s
        s = as_alias(s)
        if not COLOUR.fullmatch(s) or (ALIAS.fullmatch(s) and s[1:-1] not in idx):
            raise SystemExit('override is not a colour: %s = %r\nuse a hex code, {token}, var(--token), a colour name or a function like rgb().' % (n, str(v)[:80]))
        over[n] = norm(s) if s.startswith('#') and not see_through(s) else s

    def cmap():
        """Colours as they will ship. An override wins at once, so nothing is derived from a value it replaces."""
        return dict(colour_map(tok), **over)

    def setv(n, v, usage):
        if n not in touched:
            touched.append(n)
        if n in idx:
            idx[n]['value'], idx[n]['usage'] = v, usage
        else:
            idx[n] = {'name': n, 'value': v, 'usage': usage}
            toks.append(idx[n])

    for n in cmap():
        if ALIAS.fullmatch(resolve(cmap(), n) or ''):
            raise SystemExit('override makes a loop of aliases: %s' % n)

    def passes(rgb, grounds, need):
        return all(contrast(rgb, g) >= need for g in grounds)

    def text_on(g):
        """White if it passes on this ground. If not, ink. If not, black. With it, the reason in words."""
        ink = rgb_of(cmap(), 'ink')
        word = 'ink' if ink else 'dark grey'
        for c, why in ((WHITE, 'white passes on %s'), (to_hex(ink or parse_hex('#333333')), 'white fails on %%s. %s passes' % word.capitalize()),
                       (BLACK, 'white and %s fail on %%s. Black passes' % word)):
            if passes(parse_hex(c), [g], 4.5):
                return c, why
        return BLACK, why   # white or black always passes, so this line is never reached

    def reason(why, value, g, ground, stand_in):
        """The reason with its ratio. When the ground cannot be read, it says what was measured instead."""
        seen = rgb_of(cmap(), g)
        text = '%s, %s' % (why % ('`%s`' % g if seen else stand_in), ratio_text(contrast(parse_hex(value), ground)))
        return text if seen else '%s. `%s` could not be read' % (text, g)

    def on_grounds(value, gs):
        """The ratio of one colour on each ground, or that it was not measured."""
        c = cmap()
        return ', '.join('%s on `%s`' % (ratio_text(contrast(value, rgb_of(c, g))) if value and rgb_of(c, g) else 'not measured', g) for g in gs)

    picks = {}   # the values this cast chose, each with its reason
    c0 = cmap()
    if main:
        c0.update((n, over.get(n, main)) for n in ('hero', 'rule'))
    grounds = [g for g in (rgb_of(c0, 'surface'), rgb_of(c0, 'page-bg')) if g]
    link_how = None
    if main or dec.get('link'):
        m = parse_hex(main) if main else None   # with no main colour there is always a pin
        pin = to_hex(rgb_of(c0, 'link')) if 'link' in over and rgb_of(c0, 'link') else solid(dec.get('link'), 'link')
        if pin:
            link, link_how = pin, PINNED
            shipped = 'link' not in over or rgb_of(c0, 'link')   # an override HEX cannot read ships in its place
            if shipped and not passes(parse_hex(pin), grounds, 4.5):
                warns.append('your pinned link fails 4.5:1 on surface or page-bg')
        elif not grounds:
            link, link_how = main, 'the main colour. Neither ground could be read'
        elif passes(m, grounds, 4.5):
            link, link_how = main, 'the main colour, which passes as text'
        else:
            for way, word in (('darker', 'darkened'), ('lighter', 'lightened')):
                got = shade_to_pass(m, grounds, 4.5, way)
                if got:
                    link, link_how = to_hex(got), 'derived: the main colour, %s until it passes 4.5:1' % word
                    break
            else:
                link = max((WHITE, BLACK), key=lambda c: min(contrast(parse_hex(c), g) for g in grounds))
                link_how = 'derived: no shade of the main colour passes on both grounds'
                warns.append('no link colour passes 4.5:1 on both surface and page-bg')
        if 'link' in over:
            link_how = PINNED   # also when the override is not a hex code
        setv('link', link, '%s text colour: links, eyebrows, step numbers. %s.' % (name, ', '.join(
            '%s on %s' % (ratio_text(contrast(parse_hex(link), rgb_of(c0, g))), g) for g in ('surface', 'page-bg') if rgb_of(c0, g))))
    if main:
        setv('hero', main, '%s main colour. Cover and closing grounds. Text on it is on-hero.' % name)
        setv('rule', main, '%s main colour. Rules, chart bars, chips, focus rings.' % name)
        if link_how != PINNED:
            picks['link'] = '%s. %s' % (link_how.replace('derived: ', ''), on_grounds(parse_hex(link), ('surface', 'page-bg')))
        for n, g, what in (('on-rule', 'rule', 'a chip'), ('on-hero', 'hero', 'hero')):
            ground = rgb_of(cmap(), g) or m
            on, why = text_on(ground)
            picks[n] = reason(why, on, g, ground, 'your main colour')
            setv(n, on, 'Text on %s, %s.' % (what, ratio_text(contrast(parse_hex(on), ground))))

    acc = solid(dec.get('accent'), 'accent')
    if acc:
        setv('accent', acc, '%s accent. One job per slide: the top stat or rank one.' % name)
        a = rgb_of(cmap(), 'accent') or parse_hex(acc)
        had, why = rgb_of(cmap(), 'on-accent'), 'the base value passes on %s'
        on_acc = to_hex(had) if had and passes(had, [a], 4.5) else None
        if not on_acc:
            on_acc, why = text_on(a)
        setv('on-accent', on_acc, 'Text on the accent, %s.' % ratio_text(contrast(parse_hex(on_acc), a)))
        picks['on-accent'] = reason(why, on_acc, 'accent', a, 'your accent')
        band, label = rgb_of(cmap(), 'band'), rgb_of(cmap(), 'band-label')
        if band and passes(a, [band], 4.5):
            setv('band-label', to_hex(a), 'Callout band label, in the accent.')
            picks['band-label'] = 'your accent passes on `band`, %s' % ratio_text(contrast(a, band))
        else:
            picks['band-label'] = 'the base value, ' + on_grounds(label, ['band'])
            if band:
                picks['band-label'] += '. Your accent fails there, %s' % ratio_text(contrast(a, band))
            if 'band-label' not in over:
                warns.append('accent %s, so band-label keeps the base value' % ('fails 4.5:1 on band' if band else 'could not be checked on band'))

    for n, v in over.items():
        setv(n, v, '%s value, set in your decisions.%s' % (name, '' if n in touched else ' The base note was: ' + idx[n].get('usage', '')))

    taken = {t['name'] for sec in ('spacing', 'radius') for t in tok.get(sec, {}).get('tokens', [])}
    taken |= {'font-%s' % k for k in tok['type']['families']}
    for n, v in (dec.get('constants') or {}).items():
        if not re.fullmatch(r'[a-z][a-z0-9-]{1,40}', n):
            raise SystemExit('constant names are lower case with hyphens: %r' % n)
        if n in idx:
            raise SystemExit('constant name is already a token: %s' % n)
        if n in taken:
            raise SystemExit('constant name is already a spacing, radius or font token: %s' % n)
        if not v:
            raise SystemExit('constant has no colour: %s' % n)
        setv(n, solid(v, n), 'Brand constant.')

    # A kept note may give a ratio on a ground that has moved. Then say whose note it is.
    was, now = colour_map(base), colour_map(tok)
    moved = {n for n in now if (resolve(was, n) or '').lower() != (resolve(now, n) or '').lower()}
    for t in toks:
        note = t.get('usage', '')
        if t['name'] not in touched and CLAIM.search(note) and any(a == t['name'] and g in moved for a, g, _, _ in PAIRS):
            t['usage'] = 'Kept from the base. Its ground changed. The base note was: ' + note

    chosen = []
    for n, gs in PICKED.items():
        yours = n in over or (n == 'link' and link_how == PINNED)
        if yours or n in picks:
            v = rgb_of(cmap(), n)
            chosen.append({'token': n, 'value': to_hex(v) if v else resolve(cmap(), n), 'set_by': 'you' if yours else 'cast',
                           'why': 'set by you, ' + on_grounds(v, gs) if yours else picks[n]})

    fonts_set = []
    for k, v in (dec.get('fonts') or {}).items():
        if v:
            if k not in tok['type']['families']:
                raise SystemExit('unknown font slot: %s' % k)
            try:
                if not isinstance(v, str):
                    raise ValueError('not text')
                tok['type']['families'][k] = css_value(v)
            except ValueError:
                raise SystemExit('font is not a plain CSS family list: %s = %r' % (k, str(v)[:80]))
            fonts_set.append(k)

    changed = [(n, was.get(n), now[n]) for n in touched if (was.get(n) or '').lower() != now[n].lower()]
    base_name = base.get('name', 'Forever Design System')
    tok['name'] = '%s Design System' % name
    for g in tok.get('type', {}).get('groups', []):
        for s in g.get('styles', []):
            if s.get('sample') == 'Your Brand':
                s['sample'] = name
    table = contrast_table(tok)
    warns += unchecked(tok)
    low = [r['ground'] for r in table if r['text'] == 'rule' and not r['ok']]
    if low and ('rule' in touched or set(low) & set(touched)):
        r0 = rgb_of(colour_map(tok), 'rule')
        fix = shade_to_pass(r0, grounds, RULE, 'darker') or shade_to_pass(r0, grounds, RULE, 'lighter')
        warns.append('rule %s fails 3:1 on %s, so rules, chart bars and focus rings are hard to see.%s' % (
            to_hex(r0), ' and '.join(low), ' An override of rule to %s passes.' % to_hex(fix) if fix else ''))
    css = tokens_css(tok)   # refuses unsafe values before anything is written
    tokens = json.dumps(tok, indent=2, ensure_ascii=False) + '\n'
    (tokens + str(base_name)).encode('utf-8')   # broken text in the base stops here too
    kept = copy.deepcopy(dec)   # a very deep file fails here, not half way

    check_out(out_dir, base_dir, force)
    os.makedirs(out_dir, exist_ok=True)
    for sub in ('components', 'assets'):
        src = os.path.join(base_dir, sub)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(out_dir, sub), dirs_exist_ok=True)
    for src, dst in (('README.md', 'FDS-README.md'), ('LICENSE', 'LICENSE-FDS')):
        p = os.path.join(base_dir, src)
        if os.path.isfile(p):
            shutil.copyfile(p, os.path.join(out_dir, dst))

    def write(rel, text):
        p = os.path.join(out_dir, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)

    write('tokens.json', tokens)
    write('tokens.css', css)

    # The fork may be shared, so its decisions file names the copied logo, never a path on this computer.
    marks = []
    for tone in ('dark', 'light'):
        p = (dec.get('logo') or {}).get(tone)
        if not p:
            continue
        kept['logo'][tone] = None
        p = os.path.join(dec_dir, str(p))
        ext = os.path.splitext(p)[1].lower()
        fname = 'logo-%s%s' % (tone, ext)
        if ext not in ('.svg', '.png', '.jpg', '.jpeg', '.webp'):
            warns.append('logo is not an svg, png, jpg or webp file: %s' % p)
        elif not os.path.isfile(p):
            warns.append('logo file not found: %s' % p)
        else:
            dst = os.path.join(out_dir, 'assets', fname)
            if os.path.realpath(p) != os.path.realpath(dst):
                shutil.copyfile(p, dst)
            fp = os.path.join(out_dir, 'components', 'Footer', 'preview.html')
            if os.path.isfile(fp):
                write_text(fp, read_text(fp).replace('logo-placeholder-%s.svg' % tone, fname))
            kept['logo'][tone] = 'assets/' + fname
            marks.append((tone, fname))
    write('decisions.json', json.dumps(kept, indent=2, ensure_ascii=False) + '\n')
    logo_note = 'Replace the two placeholder marks in `assets/` with your own.'
    if marks:
        logo_note = ' '.join('Your %s mark is `assets/%s`.' % m for m in marks)
        if len(marks) == 1:
            logo_note += ' The other mark is still a placeholder. Replace it.'

    cp = os.path.join(out_dir, 'components', 'Cover', 'preview.html')
    if os.path.isfile(cp):
        t = read_text(cp)
        t = re.sub(r'<title>.*?</title>', lambda mm: '<title>%s Design System</title>' % html.escape(name), t, count=1)
        t = re.sub(r'(<h1 class="name">).*?(</h1>)', lambda mm: mm.group(1) + html.escape(name) + mm.group(2), t, count=1, flags=re.S)
        tag = 'Design System.%s Forked from FDS with HEX.' % (' %s.' % code if code else '')
        t = re.sub(r'(<p class="tag">).*?(</p>)', lambda mm: mm.group(1) + html.escape(tag) + mm.group(2), t, count=1, flags=re.S)
        write_text(cp, t)
    write('sampler.html', sampler(name, 'Design System.%s Forked from FDS with HEX.' % (' %s.' % code if code else '')))

    cm = colour_map(tok)
    hexof = lambda n: (to_hex(rgb_of(cm, n)) if rgb_of(cm, n) else resolve(cm, n))

    # README
    L = ['# %s Design System' % md(name), '',
         '%s uses the %s (FDS). Only the items below differ.' % (md(name), base_name),
         'Read `FDS-README.md` for every other rule.']
    if code:
        L.append('Short code: %s.' % code)
    L += ['', '## What differs from the base', '']
    if changed:
        L += ['| Token | Base | %s |' % md(name), '| --- | --- | --- |']
        L += ['| `%s` | %s | %s |' % (n, old if old else 'new', new) for n, old, new in changed]
    else:
        L.append('Nothing. This fork equals the base.')
    L += ['', 'Everything else is identical: grounds, type sizes, spacing, radii and components.']
    if changed:
        L.append('The component guides and `FDS-README.md` quote base ratios. For this fork, trust the contrast table below.')
    L += ['', '## Colour', '']
    if main:
        if hexof('hero') == hexof('rule') == main and hexof('on-hero') == hexof('on-rule'):
            L += ['- `hero` and `rule` carry the main colour, %s. They are fills.' % main,
                  '- Set text on them in `on-hero` and `on-rule`, %s.' % hexof('on-hero')]
        else:
            L += ['- The main colour is %s. `hero` is %s and `rule` is %s. They are fills.' % (main, hexof('hero'), hexof('rule')),
                  '- Set text on `hero` in `on-hero`, %s. Set text on `rule` in `on-rule`, %s.' % (hexof('on-hero'), hexof('on-rule'))]
    weak = ['`%s`' % r['ground'] for r in table if r['text'] == 'link' and not r['ok']]
    if (main or link_how) and weak:
        L.append('- `link`, %s, fails as text on %s. Check the table before you set text in it.' % (hexof('link'), ' and '.join(weak)))
    elif main or link_how:
        L.append('- Set links, eyebrows and small coloured text in `link`, %s.' % hexof('link'))
    if link_how and cm.get('hero') == '{link}':
        L.append('- `hero` is an alias of `link`, so it follows.')
    if acc:
        L.append('- Spend `accent`, %s, once per slide. Text on it is `on-accent`.' % acc)
    for n in (dec.get('constants') or {}):
        L.append('- `%s` (%s) is a brand constant.' % (n, hexof(n)))
    if main or link_how or acc or dec.get('constants'):
        L.append('')
    L += ['### Chosen by the cast', '', *chosen_lines(chosen, changed), '', '### Contrast', '', '| Pair | Ratio | Needs | Result | Use |', '| --- | --- | --- | --- | --- |']
    for r in table:
        L.append('| `%s` %s on `%s` %s | %s | %s:1 | %s | %s |' % (
            r['text'], r['text_hex'], r['ground'], r['ground_hex'], r['shown'], r['need'], 'pass' if r['ok'] else 'FAIL', r['use']))
    fails = [r for r in table if not r['ok']]
    if fails:
        L += ['', 'Rows marked FAIL need care:', '']
        L += ['- `%s` on `%s`, %s: %s.' % (r['text'], r['ground'], r['shown'], r['advice']) for r in fails]
    L += ['', '## Logo', '', '- ' + logo_note, '- Use the dark mark on light grounds and the light mark on dark grounds.',
          '', '## Components', '', 'Ten components carry over from the base.',
          'Open `components/*/preview.html` to see them in your colours.', '', '## Not verified', '']
    if not fonts_set:
        L.append('- Fonts are the base fonts until you choose your own.')
    L.append('- Self-host every font in assets/fonts. Never link Google Fonts.')
    if link_how and link_how.startswith('derived'):
        L.append('- `link` is computed. It does not come from your source art.')
    L += ['- Country rules are not checked here. Check them before launch.', '- This file is not legal advice.']
    if dec.get('notes'):
        L += ['', '## Notes', '', str(dec['notes'])]
    L += ['', '## Credits', '', 'Forked from the %s (FDS) with HEX. FDS is MIT licensed.' % base_name,
          'See `LICENSE-FDS`.', '']
    write('README.md', '\n'.join(L))

    # hex sheet
    roles = [('main', 'hero'), ('text on main', 'on-hero'), ('link', 'link'), ('accent', 'accent'),
             ('text on accent', 'on-accent'), ('band', 'band'), ('page ground', 'page-bg'),
             ('card ground', 'surface'), ('ink', 'ink')] + [(n, n) for n in (dec.get('constants') or {})]
    S = ['# The %s hex' % (code or md(name)), '', 'Brand: %s.' % md(name)]
    if code:
        S.append('Four letters: %s.' % code)
    S += ['', '| Role | Token | Hex |', '| --- | --- | --- |']
    S += ['| %s | `%s` | %s |' % (role, t, hexof(t)) for role, t in roles if resolve(cm, t)]
    S += ['', '| Pair | Ratio | Result |', '| --- | --- | --- |']
    S += ['| %s on %s | %s | %s |' % (r['text'], r['ground'], r['shown'], 'pass' if r['ok'] else 'FAIL') for r in table]
    S += ['', 'Cast with HEX from the Forever Design System (FDS).', '']
    write('HEX-SHEET.md', '\n'.join(S))

    sw = []
    for role, t in roles:
        v = rgb_of(cm, t)
        if not v:
            continue
        fg = WHITE if contrast(parse_hex(WHITE), v) >= contrast(parse_hex(BLACK), v) else BLACK
        sw.append('<div class="sw" style="background:%s;color:%s"><b>%s</b><span>%s</span><i>%s</i></div>' % (
            to_hex(v), fg, html.escape(role), to_hex(v), html.escape(t)))
    tr = ''.join('<tr><td>%s on %s</td><td>%s</td><td class="%s">%s</td></tr>' % (
        r['text'], r['ground'], r['shown'], 'ok' if r['ok'] else 'no', 'pass' if r['ok'] else 'FAIL') for r in table)
    page = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">'
            '<title>The %s hex</title><style>body{margin:0;padding:32px;font:16px/1.4 system-ui,sans-serif;background:%s;color:%s}'
            'h1{margin:0 0 4px;font-size:40px}p{margin:0 0 24px}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:12px}'
            '.sw{border-radius:6px;padding:16px;min-height:96px;display:flex;flex-direction:column;justify-content:space-between;border:1px solid rgba(0,0,0,.15)}'
            '.sw span{font:700 20px/1 ui-monospace,monospace}.sw i{font-style:normal;font-size:13px}h1{overflow-wrap:anywhere}'
            '@media(max-width:480px){body{padding:16px}}table{border-collapse:collapse;margin-top:28px;background:%s}th,td{padding:6px 14px;border:1px solid rgba(0,0,0,.15);text-align:left}'
            '.ok{font-weight:700}.no{font-weight:700;text-decoration:underline}</style></head><body><main>'
            '<h1>The %s hex</h1><p>%s. Cast with HEX from the Forever Design System.</p><div class="grid">%s</div><table><tr><th scope="col">Pair</th><th scope="col">Ratio</th><th scope="col">Result</th></tr>%s</table></main></body></html>\n') % (
        html.escape(code or name), hexof('page-bg'), hexof('ink'), hexof('surface'), html.escape(code or name), html.escape(name), ''.join(sw), tr)
    write('hex-sheet.html', page)

    sk = slug(name)[:50].strip('-') + '-design-system'
    write('SKILL.md', '\n'.join([
        '---', 'name: %s' % sk,
        'description: %s' % yaml_text('Use before any visual output for %s, such as slides, pages, documents and social posts. Holds the colour tokens, type, components and contrast rules. Forked from the Forever Design System (FDS).' % re.sub('[<>]', '', name)),
        'license: MIT', '---', '', '# %s Design System' % md(name), '',
        'Read `tokens.json` before you build. Never type a colour, font or size from memory.', '',
        '1. Read `README.md` for what differs from the base.', '2. Read `FDS-README.md` for every other rule.',
        '3. Use `tokens.css` in HTML. It defines every token as a CSS variable.',
        '4. Copy a component from `components/`. Each has a guide and a preview.',
        '5. After a colour change, run the `check` command of the HEX skill on this folder. HEX is not included here.', '',
        '## Rows marked FAIL', '', 'The contrast table in `README.md` marks them. The ratio decides what each may do.', '',
        '- 3 to 1 or more: large text only, 24px or more.',
        '- Under 3 to 1: decoration only, never text.',
        '- A rule or chart bar under 3 to 1: decoration only. Put the number or a label beside it.', '']))

    return {'name': tok['name'], 'out': out_dir, 'changed': changed, 'table': table, 'warnings': warns,
            'link_how': link_how, 'chosen': chosen, 'own_fails': [r for r in table if not r['ok'] and (r['text'] in touched or r['ground'] in touched)]}


def find(path):
    """The word base means the copy of FDS inside this skill, from any folder. Write ./base for a folder of your own."""
    return DEFAULT_BASE if path == 'base' else path


def print_table(table):
    for r in table:
        print('  %-4s %-11s %s on %-13s %s  %7s  needs %s  %s%s' % (
            'ok' if r['ok'] else 'FAIL', r['text'], r['text_hex'], r['ground'], r['ground_hex'], r['shown'], r['need'], r['use'],
            '' if r['ok'] else ': ' + r['advice']))


def main(argv=None):
    """Bad input ends in one plain line, not a traceback."""
    try:
        return run(argv)
    except (OSError, ValueError) as e:
        print('hex.py: %s' % e, file=sys.stderr)
    except RecursionError:
        print('hex.py: the file is nested too deeply', file=sys.stderr)
    except (KeyError, TypeError, AttributeError) as e:
        print('hex.py: a file does not have the shape HEX expects: %s %s' % (type(e).__name__, e), file=sys.stderr)
    return 2


def run(argv=None):
    ap = argparse.ArgumentParser(prog='hex.py', description='Cast a fork of the Forever Design System.')
    sub = ap.add_subparsers(dest='cmd')
    sub.add_parser('init')
    c = sub.add_parser('cast')
    c.add_argument('file')
    c.add_argument('--out', required=True)
    c.add_argument('--base', default=DEFAULT_BASE)
    c.add_argument('--force', action='store_true')
    c.add_argument('--strict', action='store_true')
    c.add_argument('--json', action='store_true')
    k = sub.add_parser('check')
    k.add_argument('path')
    k.add_argument('--strict', action='store_true')
    k.add_argument('--json', action='store_true')
    d = sub.add_parser('diff')
    d.add_argument('a')
    d.add_argument('b')
    d.add_argument('--json', action='store_true')
    s = sub.add_parser('css')
    s.add_argument('path')
    m = sub.add_parser('sampler')
    m.add_argument('path')
    a = ap.parse_args(argv)
    if a.cmd == 'init':
        print(json.dumps(BLANK, indent=2))
        return 0
    if a.cmd == 'cast':
        with open(a.file, encoding='utf-8') as f:
            dec = json.load(f)
        res = cast(dec, a.base, a.out, force=a.force, dec_dir=os.path.dirname(os.path.abspath(a.file)))
        if a.json:
            print(json.dumps(res, indent=2))
        else:
            print('cast: %s -> %s' % (res['name'], res['out']))
            for n, old, new in res['changed']:
                print('  %-14s %s -> %s' % (n, old if old else 'new', new))
            print('  chosen by the cast:')
            for line in filter(None, chosen_lines(res['chosen'], res['changed'])):
                print('    ' + re.sub('^- |`', '', line))
            print_table(res['table'])
            for w in res['warnings']:
                print('  warning: %s' % w)
        return 1 if (a.strict and (res['own_fails'] or res['warnings'])) else 0
    if a.cmd == 'check':
        tok = load_tokens(find(a.path))
        table, missed = contrast_table(tok), unchecked(tok)
        for w in missed:
            print('  warning: %s' % w, file=sys.stderr)
        if a.json:
            print(json.dumps(table, indent=2))
        else:
            print_table(table)
        return 1 if (a.strict and (missed or any(not r['ok'] for r in table))) else 0
    if a.cmd == 'diff':
        ma, mb = colour_map(load_tokens(find(a.a))), colour_map(load_tokens(find(a.b)))
        rows = [(n, ma.get(n), mb.get(n)) for n in list(ma) + [x for x in mb if x not in ma]
                if (ma.get(n) or '').lower() != (mb.get(n) or '').lower()]
        if a.json:
            print(json.dumps(rows, indent=2))
        else:
            for n, x, y in rows:
                print('  %-14s %s -> %s' % (n, x if x else 'absent', y if y else 'absent'))
            print('%d colour tokens differ' % len(rows))
        return 0
    if a.cmd == 'css':
        sys.stdout.write(tokens_css(load_tokens(a.path)))
        return 0
    if a.cmd == 'sampler':
        sys.stdout.write(sampler(load_tokens(a.path).get('name', 'Design System').replace(' Design System', ''), 'Design System. The base system.'))
        return 0
    ap.print_help()
    return 2


if __name__ == '__main__':
    sys.exit(main())
