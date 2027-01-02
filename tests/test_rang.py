"""Tests for the RANG skills. Standard library only. Run: python3 -m unittest discover -s tests"""
import filecmp
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
for s in ('hex',):
    sys.path.insert(0, os.path.join(ROOT, 'skills', s, 'scripts'))
import hex as H   # noqa: E402

BASE = os.path.join(ROOT, 'skills', 'hex', 'base')
SKILLS = sorted(d for d in os.listdir(os.path.join(ROOT, 'skills')) if os.path.isdir(os.path.join(ROOT, 'skills', d)))


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def load(path):
    return json.loads(read(path))


def c(a, b):
    return H.contrast(H.parse_hex(a), H.parse_hex(b))


class Colour(unittest.TestCase):
    def test_black_on_white_is_21(self):
        self.assertAlmostEqual(c('#000000', '#FFFFFF'), 21.0, places=6)

    def test_known_ratios(self):
        for a, b, want in (('#FFFFFF', '#FF914D', 2.2), ('#333333', '#FF914D', 5.7), ('#AD4200', '#FFFFFF', 5.9),
                           ('#AD4200', '#DCE2E6', 4.5), ('#0B1F3A', '#FFFFFF', 16.5), ('#0097DF', '#FFFFFF', 3.2)):
            self.assertEqual(round(c(a, b), 1), want, (a, b))

    def test_ratios_are_cut(self):
        self.assertEqual(H.ratio_text(4.499), '4.49:1')

    def test_short_hex_forms(self):
        self.assertEqual(H.to_hex(H.parse_hex('#FA5')), '#FFAA55')

    def test_shade_darkens_to_pass(self):
        got = H.shade_to_pass(H.parse_hex('#FF914D'), [H.parse_hex('#FFFFFF'), H.parse_hex('#DCE2E6')], 4.5, 'darker')
        self.assertGreaterEqual(c(H.to_hex(got), '#FFFFFF'), 4.5)


class Fork(unittest.TestCase):
    def cast(self, dec, **kw):
        tmp = tempfile.mkdtemp(prefix='rang_')
        self.addCleanup(shutil.rmtree, tmp, True)
        out = os.path.join(tmp, 'fork')
        return H.cast(dec, BASE, out, **kw), out

    def test_empty_equals_base(self):
        res, out = self.cast({'name': 'Same'})
        self.assertEqual(res['changed'], [])
        self.assertEqual(H.colour_map(H.load_tokens(out)), H.colour_map(H.load_tokens(BASE)))

    def test_light_main(self):
        res, out = self.cast({'name': 'Orange', 'code': 'ORNG', 'main': '#FF914D', 'constants': {'orange-fill': '#FF914D'}})
        m = H.colour_map(H.load_tokens(out))
        self.assertEqual((m['hero'], m['rule'], m['link'], m['on-hero'], m['on-rule']), ('#FF914D', '#FF914D', '#AD4200', '#333333', '#333333'))
        self.assertEqual(list(m)[-2:], ['on-hero', 'orange-fill'])
        self.assertEqual({r['text'] for r in res['own_fails']}, {'rule'})
        self.assertTrue(res['link_how'].startswith('derived'))

    def test_dark_main(self):
        res, out = self.cast({'name': 'Navy', 'main': '#0B1F3A'})
        m = H.colour_map(H.load_tokens(out))
        self.assertEqual((m['link'], m['on-hero'], m['on-rule']), ('#0B1F3A', '#FFFFFF', '#FFFFFF'))

    def test_any_main_is_readable(self):
        for main in ('#FFFF00', '#808080', '#E4572E', '#00FF00', '#7F00FF', '#101010', '#F0F0F0'):
            res, out = self.cast({'name': 'Any', 'main': main})
            self.assertEqual([r for r in res['own_fails'] if r['text'] != 'rule'], [], main)

    def test_files_written(self):
        res, out = self.cast({'name': 'Tara', 'code': 'TARA', 'main': '#F2A541'})
        for f in ('tokens.json', 'tokens.css', 'README.md', 'FDS-README.md', 'LICENSE-FDS', 'HEX-SHEET.md', 'hex-sheet.html',
                  'SKILL.md', 'decisions.json', 'sampler.html', 'components/Stat/preview.html', 'assets/star.svg'):
            self.assertTrue(os.path.isfile(os.path.join(out, f)), f)
        self.assertIn('name: tara-design-system', read(os.path.join(out, 'SKILL.md')))
        self.assertIn('--hero: #F2A541;', read(os.path.join(out, 'tokens.css')))
        self.assertIn('>Tara<', read(os.path.join(out, 'components', 'Cover', 'preview.html')))

    def test_never_overwrites(self):
        res, out = self.cast({'name': 'One', 'main': '#0B1F3A'})
        with self.assertRaises(SystemExit):
            H.cast({'name': 'Two'}, BASE, out)
        keep = os.path.join(out, 'mine.txt')
        with open(keep, 'w') as f:
            f.write('keep me')
        H.cast({'name': 'Two', 'main': '#7F00FF'}, BASE, out, force=True)
        self.assertEqual(read(keep), 'keep me')

    def test_bad_decisions(self):
        for dec in ({'name': 'X', 'overrides': {'no-such-token': '#000000'}}, {'name': 'X', 'constants': {'Bad Name': '#000000'}},
                    {'name': 'X', 'constants': {'ink': '#000000'}}):
            with self.assertRaises(SystemExit):
                self.cast(dec)

    def test_example_rebuilds(self):
        ex = os.path.join(ROOT, 'examples', 'tara')
        res, out = self.cast(load(os.path.join(ex, 'decisions.json')))
        for f in ('tokens.json', 'tokens.css', 'README.md', 'HEX-SHEET.md', 'hex-sheet.html', 'sampler.html'):
            self.assertTrue(filecmp.cmp(os.path.join(ex, f), os.path.join(out, f), shallow=False), f)


class Repo(unittest.TestCase):
    def test_skill_headers(self):
        self.assertEqual(SKILLS, ['fds', 'hex', 'ttkl'])
        for s in SKILLS:
            text = read(os.path.join(ROOT, 'skills', s, 'SKILL.md'))
            head = text.split('---')[1]
            self.assertIn('\nname: %s\n' % s, head)
            desc = re.search(r'\ndescription: (.+)\n', head).group(1)
            self.assertTrue(50 <= len(desc) <= 1024, s)
            self.assertNotIn('<', desc)
            self.assertIn('\nlicense: MIT\n', head)

    def test_hex_base_equals_fds(self):
        fds, base = os.path.join(ROOT, 'skills', 'fds'), BASE
        for rel in ('tokens.json', 'tokens.css', 'README.md'):
            self.assertTrue(filecmp.cmp(os.path.join(fds, rel), os.path.join(base, rel), shallow=False), rel)
        for sub in ('components', 'assets'):
            cmp = filecmp.dircmp(os.path.join(fds, sub), os.path.join(base, sub))
            self.assertEqual((cmp.left_only, cmp.right_only, cmp.diff_files), ([], [], []), sub)

    def test_no_accent_text(self):
        """Gold on white is 1.8 to 1, so the accent is a fill and never a text colour."""
        for d in sorted(os.listdir(os.path.join(BASE, 'components'))):
            self.assertNotRegex(read(os.path.join(BASE, 'components', d, 'preview.html')), r'[ {;]color: var\(--accent\)', d)

    def test_pages_set_text_that_can_be_read(self):
        """Each text colour of a shipped page against its ground: 4.5 to 1, or 3 to 1 for large text. People copy these pages."""
        ground_of = {'on-rule': 'rule', 'on-accent': 'accent', 'on-hero': 'hero', 'band-text': 'band', 'band-label': 'band',
                     'paper-ink': 'paper', 'paper-text': 'paper', 'paper-label': 'paper'}
        ex, seen = os.path.join(ROOT, 'examples', 'tara'), 0
        pages = [(os.path.join(BASE, 'components', d, 'preview.html'), BASE) for d in sorted(os.listdir(os.path.join(BASE, 'components')))]
        for page, home in pages + [(os.path.join(BASE, 'sampler.html'), BASE), (os.path.join(ex, 'sampler.html'), ex)]:
            cmap = H.colour_map(H.load_tokens(home))
            text = read(page)
            on_card = 'background: var(--surface)' in (re.search(r'\.stack \{.*', text) or [''])[0]
            for sel, body in re.findall(r'([^{}\n]+?) *\{([^{}]*)\}', text):
                m = re.search(r'(?<![\w-])color: var\(--([a-z-]+)', body)
                if not m:
                    continue
                name = m.group(1)
                own = re.search(r'background: var\(--([a-z-]+)\)', body)
                if name == 'on-hero' and name not in cmap:
                    name = 'surface'
                grounds = [own.group(1)] if own else [ground_of[name]] if name in ground_of else ['surface'] if sel.strip().startswith('.card ') or on_card else ['surface', 'page-bg']
                size = re.search(r'font-size: ([\d.]+)px', body)
                # A type class of the deck starts at 24px. The link in a card is bold at 20px.
                large = (size and float(size.group(1)) >= 24) or 'deck-' in text or 'font-weight: 700' in body or sel.strip() == '.hero'
                for g in grounds:
                    seen += 1
                    self.assertGreaterEqual(H.contrast(H.rgb_of(cmap, name), H.rgb_of(cmap, g)), 3.0 if large else 4.5, (page, sel.strip(), name, g))
        self.assertGreater(seen, 40)

    def test_previews_block_scripts(self):
        m = re.search(r'<meta http-equiv="Content-Security-Policy".*?>\n', H.SAMPLER).group(0)
        self.assertIn("script-src 'none'", m)
        for d in sorted(os.listdir(os.path.join(BASE, 'components'))):
            text = read(os.path.join(BASE, 'components', d, 'preview.html'))
            self.assertIn('<meta charset="utf-8">\n' + m, text, d)
            self.assertNotRegex(text, r'(?i)<script|\son[a-z]+=', d)

    def test_pages_have_one_main(self):
        """Screen readers jump to main. No style may target it, so it can never move the look."""
        ex = os.path.join(ROOT, 'examples', 'tara')
        pages = [os.path.join(BASE, 'components', d, 'preview.html') for d in sorted(os.listdir(os.path.join(BASE, 'components')))]
        pages += [os.path.join(BASE, 'sampler.html'), os.path.join(ex, 'sampler.html'), os.path.join(ex, 'hex-sheet.html')]
        for p in pages:
            text = read(p)
            self.assertRegex(text, r'(?s)<body>\s*<main>(?:(?!</?main).)+</main>\s*</body>', p)
            self.assertNotRegex(''.join(re.findall(r'(?s)<style>.*?</style>', text)), r'(?i)(?<![\w.#-])main\b|body\s*>', p)
        self.assertNotRegex(read(os.path.join(BASE, 'tokens.css')), r'(?m)(?<![\w.#-])main\b')

    def test_marketplace_list(self):
        mk = load(os.path.join(ROOT, '.claude-plugin', 'marketplace.json'))
        listed = {p for plug in mk['plugins'] for p in plug['skills']}
        self.assertEqual(listed, {'./skills/%s' % s for s in SKILLS})

    def test_no_google_fonts(self):
        """Legal check 2, 16 Dec 2026: fonts ship with the skill, never from Google."""
        rx = re.compile(r'fonts\.(googleapis|gstatic)\.com')
        for top in ('skills', 'examples', 'templates'):
            for base, dirs, files in os.walk(os.path.join(ROOT, top)):
                for fn in files:
                    if fn.endswith(('.html', '.css', '.md', '.py', '.json', '.sh')):
                        self.assertNotRegex(read(os.path.join(base, fn)), rx, os.path.join(base, fn))

    def test_fonts_ship_with_fds(self):
        for d in (os.path.join(ROOT, 'skills', 'fds'), BASE):
            for fn in ('Ubuntu-R.ttf', 'Ubuntu-B.ttf'):
                self.assertTrue(os.path.isfile(os.path.join(d, 'assets', 'fonts', fn)), d)
            self.assertTrue(read(os.path.join(d, 'assets', 'fonts', 'ubuntu-font-licence.txt')).startswith('Copyright 2011 Canonical Ltd.\n'), d)
            self.assertIn('@font-face', read(os.path.join(d, 'tokens.css')))

    def test_plain_text_style(self):
        """House style: no long dashes in prose files."""
        for base, dirs, files in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d not in ('.git', 'dist', 'node_modules')]
            for fn in files:
                if fn.endswith('.md'):
                    self.assertNotRegex(read(os.path.join(base, fn)), '[–—]', os.path.join(base, fn))


if __name__ == '__main__':
    unittest.main()
