#!/usr/bin/env python3
"""HEX: cast a full fork of the Forever Design System (FDS) from your decisions.

Python 3 standard library only. MIT licence.

  hex.py init                      print a blank decisions file
  hex.py cast FILE --out DIR       build the fork: tokens, css, guides, hex sheet
  hex.py check DIR_OR_TOKENS       print the contrast table for any fork
  hex.py diff A B                  list the colour tokens that differ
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
        return json.load(f)


def colour_map(tok):
    return {t['name']: t['value'] for t in tok['color']['tokens']}


def resolve(cmap, name, depth=0):
    v = cmap.get(name)
    if v is None:
        return None
    m = ALIAS.fullmatch(v.strip())
    if m and depth < 8:
        return resolve(cmap, m.group(1), depth + 1)
    return v


def rgb_of(cmap, name):
    try:
        return parse_hex(resolve(cmap, name))
    except (ValueError, TypeError):
        return None


# (text token, ground token, ratio needed, what the pair is for)
PAIRS = [
    ('link', 'surface', 4.5, 'links and eyebrows on cards'),
    ('link', 'page-bg', 4.5, 'links on the page ground'),
    ('on-hero', 'hero', 4.5, 'text on the cover ground'),
    ('on-rule', 'rule', 4.5, 'text on chips'),
    ('ink', 'surface', 4.5, 'body text on cards'),
    ('ink', 'page-bg', 4.5, 'body text on the page ground'),
    ('heading', 'surface', 4.5, 'page headings'),
    ('on-accent', 'accent', 4.5, 'text on the accent'),
    ('band-text', 'band', 4.5, 'callout band text'),
    ('band-label', 'band', 4.5, 'callout band label'),
    ('button-text', 'button-bottom', 4.5, 'button labels'),
    ('paper-ink', 'paper', 4.5, 'clipping headline'),
    ('paper-text', 'paper', 4.5, 'clipping byline'),
    ('paper-label', 'paper', 4.5, 'clipping label'),
    ('rule', 'surface', 3.0, 'rules and chart bars, not text'),
    ('muted', 'surface', 4.5, 'captions, decoration only in the base'),
]
OWN = {('link', 'surface'), ('link', 'page-bg'), ('on-hero', 'hero'), ('on-rule', 'rule'), ('on-accent', 'accent')}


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
                     'ratio': round(r, 2), 'shown': ratio_text(r), 'need': need, 'ok': r >= need, 'use': use})
    return rows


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
        out.append('  --%s: %s;' % (t['name'], 'var(--%s)' % m.group(1) if m else t['value']))
    for k, v in tok.get('type', {}).get('families', {}).items():
        out.append('  --font-%s: %s;' % (k, v))
    for sec in ('spacing', 'radius'):
        for t in tok.get(sec, {}).get('tokens', []):
            out.append('  --%s: %s;' % (t['name'], t['value']))
    out.append('}')
    keys = (('fontSize', 'font-size'), ('fontWeight', 'font-weight'), ('lineHeight', 'line-height'),
            ('letterSpacing', 'letter-spacing'), ('textTransform', 'text-transform'))
    for g in tok.get('type', {}).get('groups', []):
        for s in g.get('styles', []):
            fam = s.get('family') or g.get('family')
            decl = ['font-family: var(--font-%s)' % fam] if fam else []
            decl += ['%s: %s' % (css, s[k]) for k, css in keys if k in s]
            out.append('.%s { %s; }' % (s['name'], '; '.join(decl)))
    return '\n'.join(out) + '\n'


SAMPLER = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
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
</style>
</head>
<body>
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


# ---------- the cast
def cast(dec, base_dir, out_dir, force=False, dec_dir='.'):
    base = load_tokens(base_dir)
    tok = copy.deepcopy(base)
    toks = tok['color']['tokens']
    idx = {t['name']: t for t in toks}
    name = (dec.get('name') or '').strip() or 'My Brand'
    code = re.sub(r'[^A-Za-z]', '', dec.get('code') or '').upper()
    warns, changed = [], []
    if code and len(code) != 4:
        warns.append('code is %d letters; the rule is four' % len(code))

    def cmap():
        return {t['name']: t['value'] for t in toks}

    def setv(n, v, usage):
        if n in idx:
            if idx[n]['value'].lower() != v.lower():
                changed.append((n, idx[n]['value'], v))
            idx[n]['value'] = v
            idx[n]['usage'] = usage
        else:
            t = {'name': n, 'value': v, 'usage': usage}
            toks.append(t)
            idx[n] = t
            changed.append((n, None, v))

    ink = norm(resolve(cmap(), 'ink')) or '#333333'
    main = norm(dec.get('main'))
    link_how = None
    if main:
        m = parse_hex(main)
        c0 = cmap()
        grounds = [g for g in (rgb_of(c0, 'surface'), rgb_of(c0, 'page-bg')) if g]
        on = WHITE if contrast(parse_hex(WHITE), m) >= 4.5 else ink
        if contrast(parse_hex(on), m) < 4.5:
            on = max((WHITE, ink, BLACK), key=lambda c: contrast(parse_hex(c), m))
        pin = norm(dec.get('link'))
        if pin:
            link, link_how = pin, 'pinned in your decisions'
            if not all(contrast(parse_hex(pin), g) >= 4.5 for g in grounds):
                warns.append('your pinned link fails 4.5:1 on surface or page-bg')
        elif all(contrast(m, g) >= 4.5 for g in grounds):
            link, link_how = main, 'the main colour, which passes as text'
        else:
            link = to_hex(shade_to_pass(m, grounds, 4.5, 'darker') or parse_hex(BLACK))
            link_how = 'derived: the main colour, darkened until it passes 4.5:1'
        rs, rp = (contrast(parse_hex(link), g) for g in grounds)
        ro = contrast(parse_hex(on), m)
        setv('link', link, '%s text colour: links, eyebrows, step numbers. %s on surface, %s on page-bg.'
             % (name, ratio_text(rs), ratio_text(rp)))
        setv('hero', main, '%s main colour. Cover and closing grounds. Text on it is on-hero.' % name)
        setv('rule', main, '%s main colour. Rules, chart bars, chips, focus rings.' % name)
        setv('on-rule', on, 'Text on a chip, %s.' % ratio_text(ro))
        setv('on-hero', on, 'Text on hero, %s.' % ratio_text(ro))

    acc = norm(dec.get('accent'))
    if acc:
        a = parse_hex(acc)
        c1 = cmap()
        choices = [c for c in (norm(resolve(c1, 'on-accent')), WHITE, ink, BLACK) if c]
        on_acc = next((c for c in choices if contrast(parse_hex(c), a) >= 4.5), BLACK)
        setv('accent', acc, '%s accent. One job per slide: the top stat or rank one.' % name)
        setv('on-accent', on_acc, 'Text on the accent, %s.' % ratio_text(contrast(parse_hex(on_acc), a)))
        band = rgb_of(c1, 'band')
        if band and contrast(a, band) >= 4.5:
            setv('band-label', acc, 'Callout band label, in the accent.')
        else:
            warns.append('accent fails 4.5:1 on band, so band-label keeps the base value')

    for n, v in (dec.get('overrides') or {}).items():
        if n not in idx:
            raise SystemExit('override names a token the base does not have: %s' % n)
        v2 = norm(v) if re.fullmatch(r'#?[0-9a-fA-F]{3,8}', str(v).strip()) else str(v)
        setv(n, v2, idx[n]['usage'])

    for n, v in (dec.get('constants') or {}).items():
        if not re.fullmatch(r'[a-z][a-z0-9-]{1,40}', n):
            raise SystemExit('constant names are lower case with hyphens: %r' % n)
        if n in idx:
            raise SystemExit('constant name is already a token: %s' % n)
        setv(n, norm(v), 'Brand constant.')

    fonts_set = []
    for k, v in (dec.get('fonts') or {}).items():
        if v:
            if k not in tok['type']['families']:
                raise SystemExit('unknown font slot: %s' % k)
            tok['type']['families'][k] = v
            fonts_set.append(k)

    base_name = base.get('name', 'Forever Design System')
    tok['name'] = '%s Design System' % name
    for g in tok.get('type', {}).get('groups', []):
        for s in g.get('styles', []):
            if s.get('sample') == 'Your Brand':
                s['sample'] = name
    table = contrast_table(tok)

    if os.path.isdir(out_dir) and os.listdir(out_dir) and not force:
        raise SystemExit('output folder is not empty: %s\nuse --force to write over files. Nothing is ever deleted.' % out_dir)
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

    write('tokens.json', json.dumps(tok, indent=2, ensure_ascii=False) + '\n')
    write('tokens.css', tokens_css(tok))
    write('decisions.json', json.dumps(dec, indent=2, ensure_ascii=False) + '\n')

    logo_note = 'Replace the two placeholder marks in `assets/` with your own.'
    for tone, fname in (('dark', 'logo-dark.svg'), ('light', 'logo-light.svg')):
        p = (dec.get('logo') or {}).get(tone)
        if p:
            p = p if os.path.isabs(p) else os.path.join(dec_dir, p)
            if os.path.isfile(p):
                shutil.copyfile(p, os.path.join(out_dir, 'assets', fname))
                fp = os.path.join(out_dir, 'components', 'Footer', 'preview.html')
                if os.path.isfile(fp):
                    write_text(fp, read_text(fp).replace('logo-placeholder-%s.svg' % tone, fname))
                logo_note = 'Your marks sit in `assets/` as `logo-dark.svg` and `logo-light.svg`.'
            else:
                warns.append('logo file not found: %s' % p)

    cp = os.path.join(out_dir, 'components', 'Cover', 'preview.html')
    if os.path.isfile(cp):
        t = read_text(cp)
        t = re.sub(r'<title>.*?</title>', '<title>%s Design System</title>' % html.escape(name), t, count=1)
        t = re.sub(r'(<h1 class="name">).*?(</h1>)', lambda mm: mm.group(1) + html.escape(name) + mm.group(2), t, count=1, flags=re.S)
        tag = 'Design System.%s Forked from FDS with HEX.' % (' %s.' % code if code else '')
        t = re.sub(r'(<p class="tag">).*?(</p>)', lambda mm: mm.group(1) + html.escape(tag) + mm.group(2), t, count=1, flags=re.S)
        write_text(cp, t)
    write('sampler.html', sampler(name, 'Design System.%s Forked from FDS with HEX.' % (' %s.' % code if code else '')))

    cm = colour_map(tok)
    hexof = lambda n: (to_hex(rgb_of(cm, n)) if rgb_of(cm, n) else resolve(cm, n))

    # README
    L = ['# %s Design System' % name, '',
         '%s uses the %s (FDS). Only the items below differ.' % (name, base_name),
         'Read `FDS-README.md` for every other rule.']
    if code:
        L.append('Short code: %s.' % code)
    L += ['', '## What differs from the base', '']
    if changed:
        L += ['| Token | Base | %s |' % name, '| --- | --- | --- |']
        L += ['| `%s` | %s | %s |' % (n, old if old else 'new', new) for n, old, new in changed]
    else:
        L.append('Nothing. This fork equals the base.')
    L += ['', 'Everything else is identical: grounds, type sizes, spacing, radii and components.', '', '## Colour', '']
    if main:
        L += ['- `hero` and `rule` carry the main colour, %s. They are fills.' % main,
              '- Set text on them in `on-hero` and `on-rule`, %s.' % hexof('on-hero'),
              '- Set links, eyebrows and small coloured text in `link`, %s.' % hexof('link'),
              '- How `link` was chosen: %s.' % link_how]
    if acc:
        L.append('- Spend `accent`, %s, once per slide. Text on it is `on-accent`.' % acc)
    for n in (dec.get('constants') or {}):
        L.append('- `%s` (%s) is a brand constant.' % (n, hexof(n)))
    if not (main or acc or dec.get('constants')):
        L.append('- The base colours stand.')
    L += ['', '### Contrast', '', '| Pair | Ratio | Needs | Result | Use |', '| --- | --- | --- | --- | --- |']
    for r in table:
        L.append('| `%s` %s on `%s` %s | %s | %s:1 | %s | %s |' % (
            r['text'], r['text_hex'], r['ground'], r['ground_hex'], r['shown'], r['need'], 'pass' if r['ok'] else 'FAIL', r['use']))
    fails = [r for r in table if not r['ok']]
    if fails:
        L += ['', 'Rows marked FAIL need care. Use them for decoration or large text only.']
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
    S = ['# The %s hex' % (code or name), '', 'Brand: %s.' % name]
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
            '<title>The %s hex</title><style>body{margin:0;padding:32px;font:16px/1.4 system-ui,sans-serif;background:%s;color:%s}'
            'h1{margin:0 0 4px;font-size:40px}p{margin:0 0 24px}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:12px}'
            '.sw{border-radius:6px;padding:16px;min-height:96px;display:flex;flex-direction:column;justify-content:space-between;border:1px solid rgba(0,0,0,.15)}'
            '.sw span{font:700 20px/1 ui-monospace,monospace}.sw i{font-style:normal;opacity:.8;font-size:13px}'
            'table{border-collapse:collapse;margin-top:28px;background:%s}td{padding:6px 14px;border:1px solid rgba(0,0,0,.15)}'
            '.ok{font-weight:700}.no{font-weight:700;text-decoration:underline}</style></head><body>'
            '<h1>The %s hex</h1><p>%s. Cast with HEX from the Forever Design System.</p><div class="grid">%s</div><table>%s</table></body></html>\n') % (
        html.escape(code or name), hexof('page-bg'), hexof('ink'), hexof('surface'), html.escape(code or name), html.escape(name), ''.join(sw), tr)
    write('hex-sheet.html', page)

    sk = slug(name) + '-design-system'
    write('SKILL.md', '\n'.join([
        '---', 'name: %s' % sk[:64],
        'description: Use before any visual output for %s, such as slides, pages, documents and social posts. Holds the colour tokens, type, components and contrast rules. Forked from the Forever Design System (FDS).' % name,
        'license: MIT', '---', '', '# %s Design System' % name, '',
        'Read `tokens.json` before you build. Never type a colour, font or size from memory.', '',
        '1. Read `README.md` for what differs from the base.', '2. Read `FDS-README.md` for every other rule.',
        '3. Use `tokens.css` in HTML. It defines every token as a CSS variable.',
        '4. Copy a component from `components/`. Each has a guide and a preview.',
        '5. Check new colour pairs with `hex.py check` before you ship.', '',
        'Rows marked FAIL in the contrast table are for decoration or large text only.', '']))

    return {'name': tok['name'], 'out': out_dir, 'changed': changed, 'table': table, 'warnings': warns,
            'link_how': link_how, 'own_fails': [r for r in table if not r['ok'] and (r['text'], r['ground']) in OWN and (main or acc)]}


def print_table(table):
    for r in table:
        print('  %-4s %-11s %s on %-13s %s  %7s  needs %s  %s' % (
            'ok' if r['ok'] else 'FAIL', r['text'], r['text_hex'], r['ground'], r['ground_hex'], r['shown'], r['need'], r['use']))


def main(argv=None):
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
            if res['link_how']:
                print('  link: %s' % res['link_how'])
            print_table(res['table'])
            for w in res['warnings']:
                print('  warning: %s' % w)
        return 1 if (a.strict and (res['own_fails'] or res['warnings'])) else 0
    if a.cmd == 'check':
        table = contrast_table(load_tokens(a.path))
        if a.json:
            print(json.dumps(table, indent=2))
        else:
            print_table(table)
        return 1 if (a.strict and any(not r['ok'] for r in table)) else 0
    if a.cmd == 'diff':
        ma, mb = colour_map(load_tokens(a.a)), colour_map(load_tokens(a.b))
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
