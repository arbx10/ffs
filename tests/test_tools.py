"""Tests for the shell and Python tools. Standard library only."""
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='rang_')
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def run_tool(self, *cmd, **env):
        r = subprocess.run(cmd, cwd=self.tmp, capture_output=True, text=True, env=dict(os.environ, **env))
        return r.returncode, r.stdout + r.stderr


class ThisRepo(Case):
    def test_leak_scan_is_clean(self):
        r = subprocess.run([sys.executable, 'tools/leakscan.py', '.'], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout), (0, 'leak scan: clean\n'))

    def test_readme_test_count(self):
        n = sum(line.startswith('    def test_') for f in os.listdir(os.path.join(ROOT, 'tests')) if f.endswith('.py')
                for line in read(os.path.join(ROOT, 'tests', f)).splitlines())
        text = read(os.path.join(ROOT, 'README.md'))
        self.assertEqual(text.count('%d tests' % n), 2, 'the README should say %d tests, twice' % n)


    def test_actions_are_pinned(self):
        lines = [x for x in read(os.path.join(ROOT, '.github', 'workflows', 'check.yml')).splitlines() if 'uses:' in x]
        self.assertTrue(lines)
        for x in lines:
            self.assertRegex(x, r'uses: actions/[a-z-]+@[0-9a-f]{40} # v\d+\.\d+\.\d+$')


class LeakScan(Case):
    def scan(self, folder='.', **env):
        return self.run_tool(sys.executable, os.path.join(ROOT, 'tools', 'leakscan.py'), folder, **env)

    def test_phone_shapes(self):
        # Built from parts, so this file itself stays clean.
        for parts in (('+1 415', '555 0100'), ('(415)', '555-0100'), ('415-555', '0100'), ('+44 20', '7946 0958'), ('98765', '43210')):
            write(os.path.join(self.tmp, 'a.md'), 'call ' + ('-' if parts[0] == '415-555' else ' ').join(parts) + '\n')
            self.assertEqual(self.scan()[0], 1, parts)

    def test_more_phone_shapes(self):
        # A tilde splits each sample, so this file itself stays clean.
        for s in ('Call me on 999~99 888~88.', 'Ph.999~99888~88 today', 'https://wa.me/9199~9998~8888', '9199~9998~8888', 'tel:+1415~5552~671',
                  '020~ 79~46 09~58', '1-416~-555-01~42', '1-800~-555-01~99'):
            write(os.path.join(self.tmp, 'a.md'), s.replace('~', '') + '\n')
            self.assertEqual(self.scan()[0], 1, s)

    def test_keys_and_links(self):
        for s in ('AKIA~IOSFODNN7EXAMPLE', '-----BEGIN ~PRIVATE KEY-----', 'ABC~PE1234F', 'https://hooks.slack~.com/services/T0/B0/x',
                  'https://www.figma~.com/design/AbCdEfGhIjKl/x', 'https://www.dropbox~.com/scl/x'):
            write(os.path.join(self.tmp, 'a.md'), s.replace('~', '') + '\n')
            self.assertEqual(self.scan()[0], 1, s)

    def test_names_and_all_text(self):
        mail = 'jane.doe~@example.com'.replace('~', '')
        for rel in (mail + '.md', 'skills/x/leakscan.py', 'dist/notes.txt'):
            folder = os.path.join(self.tmp, rel.replace('/', '_'))
            write(os.path.join(folder, rel), 'x\n' if mail in rel else mail + '\n')
            self.assertEqual(self.scan(folder)[0], 1, rel)
        words = os.path.join(self.tmp, 'words.txt')
        write(words, 'Project Zebra\n')
        write(os.path.join(self.tmp, 'named', 'project zebra.md'), 'x\n')
        self.assertEqual((self.scan('named')[0], self.scan('named', DENYLIST=words)[0]), (0, 1))

    def test_nul_bytes_are_named(self):
        with open(os.path.join(self.tmp, 'a.md'), 'wb') as f:
            f.write('jane.doe~@example.com'.replace('~', '').encode('utf-16-le'))
        code, out = self.scan()
        self.assertEqual((code, 'cannot read' in out), (1, True))

    def test_long_line_stays_quick(self):
        write(os.path.join(self.tmp, 'a.md'), 'a.' * 40000 + '\n')
        start = time.monotonic()
        self.assertEqual(self.scan()[0], 0)
        self.assertLess(time.monotonic() - start, 4)

    def test_plain_numbers_pass(self):
        write(os.path.join(self.tmp, 'a.md'), '2026-12-23, 1920 by 1080, #112233, 12.36:1, 0.7152, +0.05, 1 200 000\n')
        self.assertEqual(self.scan(), (0, 'leak scan: clean\n'))

    def test_missing_denylist_stops(self):
        self.assertEqual(self.scan(DENYLIST=os.path.join(self.tmp, 'none.txt'))[0], 2)

    def test_only_pins_pass(self):
        pin = 'uses: actions/checkout@' + 'abcdef0123' * 4
        for rel, line, want in (('.github/workflows/a.yml', pin + ' # v4.4.0', 0), ('.github/workflows/a.yml', pin, 1),
                                ('.github/workflows/a.yml', 'key: ' + 'abcdef0123' * 4 + ' # v4', 1), ('b.md', pin + ' # v4.4.0', 1)):
            write(os.path.join(self.tmp, 'repo', rel), line + '\n')
            self.assertEqual(self.scan('repo')[0], want, (rel, line))

    def test_pin_rule_is_narrow(self):
        pin = 'uses: actions/checkout@' + 'abcdef0123' * 4 + ' # v4.4.0'
        for rel, line, want in (('.github/workflows/a.yml', '      - ' + pin, 0), ('.github/workflows/a.yaml', '        ' + pin, 0),
                                ('.github/workflows/notes.txt', pin, 1), ('.github/workflows/a.yml', '        run: echo "' + pin + '"', 1),
                                ('.github/workflows/a.yml', 'name: x ' + pin, 1), ('.github/workflows/sub/a.yml', pin, 1),
                                ('.github/a.yml', pin, 1)):
            root = os.path.join(self.tmp, 'repo%d' % len(os.listdir(self.tmp)))
            write(os.path.join(root, rel), line + '\n')
            self.assertEqual(self.scan(os.path.basename(root))[0], want, (rel, line))

    def test_missing_folder_stops(self):
        code, out = self.scan('nosuchdir')
        self.assertEqual((code, out), (2, 'leak scan: not a folder: nosuchdir\n'))

    def test_denylist_with_bom(self):
        words = os.path.join(self.tmp, 'words.txt')
        with open(words, 'w', encoding='utf-8-sig') as f:
            f.write('hello\nother\n')
        write(os.path.join(self.tmp, 'repo', 'a.md'), 'Hello there\n')
        code, out = self.scan('repo', DENYLIST=words)
        self.assertEqual(code, 1)
        self.assertIn('a.md:1', out)

    def test_denylist_in_utf16(self):
        words = os.path.join(self.tmp, 'words.txt')
        write(os.path.join(self.tmp, 'repo', 'a.md'), 'Hello there\n')
        for kind in ('utf-16', 'utf-16-le', 'utf-16-be', 'latin-1'):
            with open(words, 'w', encoding=kind) as f:
                f.write('hello\nother\n' + ('caf\xe9\n' if kind == 'latin-1' else ''))
            self.assertEqual(self.scan('repo', DENYLIST=words), (2, 'leak scan: DENYLIST is not UTF-8 text: %s\n' % words), kind)

    def test_unreadable_is_named(self):
        with open(os.path.join(self.tmp, 'a.txt'), 'wb') as f:
            f.write(b'\xff\xfeh\x00i\x00')
        code, out = self.scan()
        self.assertEqual(code, 1)
        self.assertIn('a.txt', out)


class Pack(Case):
    def setUp(self):
        super().setUp()
        for rel in ('tools/pack.py', 'CREDITS.md', 'LICENSE'):
            os.makedirs(os.path.dirname(os.path.join(self.tmp, rel)), exist_ok=True)
            shutil.copy(os.path.join(ROOT, rel), os.path.join(self.tmp, rel))
        write(os.path.join(self.tmp, 'skills', 'one', 'SKILL.md'), '# one\n')

    def pack(self, *args):
        return self.run_tool(sys.executable, 'tools/pack.py', *args)

    def test_hidden_files_stay_out(self):
        write(os.path.join(self.tmp, 'skills', 'one', '.env'), 'planted\n')
        write(os.path.join(self.tmp, 'skills', 'one', '.cache', 'x'), 'planted\n')
        out = self.pack()[1]
        self.assertIn(os.path.join('skills', 'one', '.env'), out)
        with zipfile.ZipFile(os.path.join(self.tmp, 'dist', 'one.zip')) as z:
            self.assertEqual([n for n in z.namelist() if '/.' in n], [])

    def test_check_finds_drift(self):
        self.assertEqual(self.pack('--check')[0], 1)
        self.assertEqual(self.pack()[0], 0)
        self.assertEqual(self.pack('--check'), (0, 'pack: in step\n'))
        write(os.path.join(self.tmp, 'skills', 'one', 'SKILL.md'), '# two\n')
        code, out = self.pack('--check')
        self.assertEqual(code, 1)
        self.assertIn('one/SKILL.md', out)

    def test_check_finds_a_lone_zip(self):
        self.assertEqual(self.pack()[0], 0)
        shutil.move(os.path.join(self.tmp, 'skills', 'one'), os.path.join(self.tmp, 'skills', 'two'))
        code, out = self.pack('--check')
        self.assertEqual(code, 1)
        self.assertIn('dist/one.zip has no skill', out)
        self.assertIn('dist/two.zip', out)

    def test_linked_skill_stops(self):
        self.assertEqual(self.pack()[0], 0)
        os.rename(os.path.join(self.tmp, 'skills', 'one'), os.path.join(self.tmp, 'real'))
        os.symlink(os.path.join(self.tmp, 'real'), os.path.join(self.tmp, 'skills', 'one'))
        for args in ((), ('--check',)):
            code, out = self.pack(*args)
            self.assertEqual(code, 1, args)
            self.assertIn('is a link', out)

    def test_unknown_flag_stops(self):
        for args in (('--chek',), ('--check', 'one'), ('one',)):
            code, out = self.pack(*args)
            self.assertEqual((code, out.count('\n')), (2, 1), args)
            self.assertTrue(out.startswith('usage: '), args)
            self.assertFalse(os.path.exists(os.path.join(self.tmp, 'dist')), args)

    def test_links_are_refused(self):
        write(os.path.join(self.tmp, 'private.txt'), 'secret\n')
        os.symlink(os.path.join(self.tmp, 'private.txt'), os.path.join(self.tmp, 'skills', 'one', 'notes.md'))
        code, out = self.pack()
        self.assertEqual(code, 1)
        self.assertIn('is a link', out)


class Shell(Case):
    def test_set_home(self):
        shutil.copytree(os.path.join(ROOT, 'tools'), os.path.join(self.tmp, 'tools'))
        readme = os.path.join(self.tmp, 'README.md')
        write(readme, '/plugin install hex --marketplace arbx10/ffs\n')
        for bad in ('', '-x', 'a/b', 'x#g;e id;s#a', 'a b', 'a&b', 'a\nb'):
            self.assertEqual(self.run_tool('sh', 'tools/set-home.sh', bad)[0], 2, bad)
        self.assertIn('arbx10/ffs', read(readme))
        self.assertEqual(self.run_tool('sh', 'tools/set-home.sh', 'my-org')[0], 0)
        self.assertEqual(read(readme), '/plugin install hex --marketplace my-org/ffs\n')

    def test_new_skill(self):
        for d in ('tools', 'templates'):
            shutil.copytree(os.path.join(ROOT, d), os.path.join(self.tmp, d))
        os.makedirs(os.path.join(self.tmp, 'skills'))
        for bad in ('', 'x', 'Font', '1a', '../up', 'ok\n../../up', 'a' * 42, 'a b'):
            self.assertEqual(self.run_tool('sh', 'tools/new-skill.sh', bad)[0], 2, bad)
        self.assertEqual(os.listdir(os.path.join(self.tmp, 'skills')), [])
        self.assertEqual(self.run_tool('sh', 'tools/new-skill.sh', 'font')[0], 0)
        self.assertIn('\nname: font\n', read(os.path.join(self.tmp, 'skills', 'font', 'SKILL.md')))
        self.assertEqual(self.run_tool('sh', 'tools/new-skill.sh', 'font')[0], 1)


if __name__ == '__main__':
    unittest.main()
