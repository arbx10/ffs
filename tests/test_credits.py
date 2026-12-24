"""Credits tests. Standard library only. Run: python3 -m unittest discover -s tests

credits.json is the one source. CREDITS.md and the README block must match it.
Every packed skill zip must carry CREDITS.md and LICENSE.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import credits as C   # noqa: E402

HOLDER = 'Copyright (c) 2026 Aparajit Basu'


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def run_check(root):
    return subprocess.run([sys.executable, os.path.join(root, 'tools', 'credits.py'), '--check'],
                          capture_output=True, text=True).returncode


def copy_min(dst):
    """Copy just what credits.py needs into dst."""
    os.makedirs(os.path.join(dst, 'tools'))
    shutil.copy(os.path.join(ROOT, 'tools', 'credits.py'), os.path.join(dst, 'tools'))
    for name in ('credits.json', 'README.md', 'CREDITS.md'):
        shutil.copy(os.path.join(ROOT, name), dst)


class Credits(unittest.TestCase):
    def test_in_step(self):
        self.assertEqual(run_check(ROOT), 0, 'run python3 tools/credits.py')

    def test_files_show_every_value(self):
        c = C.load()
        credits, readme = read(os.path.join(ROOT, 'CREDITS.md')), read(os.path.join(ROOT, 'README.md'))
        for k in C.FIELDS:
            if c[k]:
                self.assertIn(c[k], credits, k)
                self.assertIn(c[k], readme, k)
        self.assertEqual(readme.count(C.START), 1)
        self.assertEqual(readme.count(C.END), 1)

    def test_says_free_and_mit(self):
        for name in ('CREDITS.md', 'README.md'):
            self.assertIn('free and open source, under the mit licence', read(os.path.join(ROOT, name)).lower())

    def test_json_drift_fails(self):
        with tempfile.TemporaryDirectory() as t:
            copy_min(t)
            p = os.path.join(t, 'credits.json')
            data = json.loads(read(p))
            data['name'] = 'Someone Else'
            with open(p, 'w', encoding='utf-8') as f:
                json.dump(data, f)
            self.assertEqual(run_check(t), 1)

    def test_hand_edit_fails(self):
        for name in ('CREDITS.md', 'README.md'):
            with tempfile.TemporaryDirectory() as t:
                copy_min(t)
                p = os.path.join(t, name)
                text = read(p).replace('## Credits', '## Credit', 1) if name == 'README.md' else read(p) + 'A hand edit.\n'
                with open(p, 'w', encoding='utf-8') as f:
                    f.write(text)
                self.assertEqual(run_check(t), 1, name)

    def test_empty_phone_drops(self):
        c = dict(C.load(), phone='')
        for text in (C.render_credits(c), C.render_block(c)):
            self.assertNotIn('phone', text.lower())

    def test_places_notice(self):
        """The places notice names the six places and never touches the licence text."""
        c = C.load()
        self.assertTrue(c['places'])
        for place in ('India', 'USA', 'UK', 'EU', 'Singapore', 'Canada'):
            self.assertIn(place, c['places'], place)
        self.assertIn('We do not offer it for use in Quebec.', c['places'])
        self.assertIn('This notice does not change the MIT licence.', c['places'])
        self.assertNotIn(c['places'], read(os.path.join(ROOT, 'LICENSE')))
        self.assertIn('Permission is hereby granted, free of charge, to any person', read(os.path.join(ROOT, 'LICENSE')))
        self.assertIn(c['places'], read(os.path.join(ROOT, 'NOTICE.md')))
        # Some copies are typed by hand, such as the one at the top of README.md.
        for rel, n in (('README.md', 2), ('NOTICE.md', 1), ('CREDITS.md', 1), ('skills/fds/README.md', 1), ('skills/hex/README.md', 1),
                       ('skills/hex/base/README.md', 1), ('skills/ttkl/README.md', 1)):
            lines = [x for x in read(os.path.join(ROOT, rel)).splitlines() if 'Made for ' in x]
            self.assertEqual([x.removeprefix('> ') for x in lines], [c['places']] * n, rel)

    def test_empty_places_drops(self):
        c = dict(C.load(), places='')
        for text in (C.render_credits(c), C.render_block(c)):
            self.assertNotIn('Singapore', text)
            self.assertNotIn('Canada', text)

    def test_about_line(self):
        """A filled about line sits once in README.md, right under "Made by". CREDITS.md never carries it."""
        c, readme = C.load(), read(os.path.join(ROOT, 'README.md'))
        about = c['about'] + '\n\n' if c['about'] else ''
        self.assertEqual(readme.count('Made by %s.\n\n%s- ' % (C.who(c), about)), 1)
        if about:
            self.assertEqual(readme.count(c['about']), 1)
            self.assertNotIn(c['about'], read(os.path.join(ROOT, 'CREDITS.md')))

    def test_empty_about_drops(self):
        c = dict(C.load(), about='A test line.')
        self.assertIn('Made by %s.\n\nA test line.\n\n- ' % C.who(c), C.render_block(c))
        self.assertIn('Made by %s.\n\n- ' % C.who(c), C.render_block(dict(c, about='')))

    def test_licence_holder(self):
        self.assertIn(HOLDER, read(os.path.join(ROOT, 'LICENSE')))


class Packs(unittest.TestCase):
    def test_zips_carry_credits(self):
        with tempfile.TemporaryDirectory() as t:
            for name in ('skills', 'tools'):
                shutil.copytree(os.path.join(ROOT, name), os.path.join(t, name),
                                ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            for name in ('LICENSE', 'CREDITS.md'):
                shutil.copy(os.path.join(ROOT, name), t)
            if os.path.isfile(os.path.join(ROOT, 'tools', 'pack.py')):
                cmd = [sys.executable, 'tools/pack.py']
            else:
                if shutil.which('zip') is None:
                    self.skipTest('zip is not installed')
                cmd = ['sh', 'tools/pack.sh']
            subprocess.run(cmd, cwd=t, check=True, capture_output=True)
            skills = sorted(d for d in os.listdir(os.path.join(t, 'skills'))
                            if os.path.isfile(os.path.join(t, 'skills', d, 'SKILL.md')))
            self.assertTrue(skills)
            zips = sorted(f for f in os.listdir(os.path.join(t, 'dist')) if f.endswith(('.zip', '.skill')))
            self.assertTrue(zips)
            for z in zips:
                name = z.rsplit('.', 1)[0]
                with zipfile.ZipFile(os.path.join(t, 'dist', z)) as f:
                    for extra in ('CREDITS.md', 'LICENSE'):
                        member = '%s/%s' % (name, extra)
                        self.assertIn(member, f.namelist(), z)
                        self.assertEqual(f.read(member).decode('utf-8'), read(os.path.join(ROOT, extra)), member)


if __name__ == '__main__':
    unittest.main()
