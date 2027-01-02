"""Tests for the shell and Python tools. Standard library only."""
import copy
import io
import os
import random
import shutil
import string
import struct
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

    def test_scan_reads_what_ships(self):
        """The packer and the scan look at the same files."""
        sys.path.insert(0, os.path.join(ROOT, 'tools'))
        self.addCleanup(sys.path.remove, os.path.join(ROOT, 'tools'))
        import leakscan
        listed = [x for x in read(os.path.join(ROOT, 'tools', 'ship.txt')).splitlines() if x and x[0] != '#']
        there = {rel.replace(os.sep, '/') for p, rel in leakscan.walk(os.path.join(ROOT, 'skills')) if not os.path.basename(rel).startswith('.')}
        self.assertEqual(sorted(listed), sorted(there))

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
        for parts in (('+1 415', '555 0100'), ('(415)', '555-0100'), ('415-555', '0100'), ('+44', '20 7946 0958'), ('98765', '43210')):
            write(os.path.join(self.tmp, 'a.md'), 'call ' + ('-' if parts[0] == '415-555' else ' ').join(parts) + '\n')
            self.assertEqual(self.scan()[0], 1, parts)

    def test_more_phone_shapes(self):
        # A tilde splits each sample, so this file itself stays clean.
        for s in ('Call me on 999~99 888~88.', 'Ph.999~99888~88 today', 'https://wa.me/9199~9998~8888', '9199~9998~8888', 'tel:+1415~5552~671',
                  '020~ 79~46 09~58', '1-416~-555-01~42', '1-800~-555-01~99'):
            write(os.path.join(self.tmp, 'a.md'), s.replace('~', '') + '\n')
            self.assertEqual(self.scan()[0], 1, s)

    def hits(self, samples, want):
        # A tilde splits each sample, so this file itself stays clean.
        for s in samples:
            write(os.path.join(self.tmp, 'a.md'), 'x ' + s.replace('~', '') + ' y\n')
            self.assertEqual(self.scan()[0], want, ascii(s))

    def test_cards_and_id_numbers(self):
        self.hits(('41~11 1111 1111 1111', '4111-~1111-~1111-1111', '411~1111~1111~11111', '3782 82~2463 10005', '1234 ~5678 ~9012~ 3456', '5555\u00a0~5555\u00a05555\u00a0~4444', '2345 ~6789 ~0123', '234567~890123', '123-~45-6789',
                   'SSN 1234~56789', 'AB123~456C', 'ab 12 34 ~56 c', 'S1234~567D', 's1234~567d', 'abcpe~1234f', 'Abcpe~1234F', 'abcpe ~1234 f'), 1)

    def test_spaced_uk_id(self):
        self.hits(('AB 1234~56 C', 'AB-1234~56-C', 'ab 1234~56 c', 'AB 12 34 ~56 C', 'AB1234~56C'), 1)

    def test_local_numbers(self):
        self.hits(('1415~5552671', '0794~6095800', '912~3 4567', '912~34567', 'call 912~3-4567', 'tel 20~00 2010', '9876~5.43210'), 1)

    def test_keys_and_passwords(self):
        self.hits(('s~k-abc123def456', 's~k-proj-abcDEF12', 's~k-abcdefghijklmnop', 'g~hp_abc123DEF456', 'g~ho_abcdef', 'git~hub_pat_11ABC', 'xo~xb-123456-abc', 'ey~JhbGciOi.ey~JzdWIi.abc-_1', 'Bear~er abc123def456',
                   'pass~word = "hunter2"', "pass~word: 'correct horse'", 'PASS~WORD=swordfish', 'DB_PASS~WORD=hunter2', 'pass~word: hunter2', 'my pass~word is hunter2', 'the pass~word "hunter2" works', '{"pass~word": "abc"}', '"api_~key": "abcd"',
                   '--pass~word hunter2', 'a1b2c3d4e5f6g7~h8i9j0k1l2m3n'), 1)
        write(os.path.join(self.tmp, 'a.md'), 'Pass~word: swordfish\n'.replace('~', ''))
        self.assertEqual(self.scan()[0], 1)

        self.hits(('**Pass~word:** hunter2', '- **Pass~word:** `hunter2`', '__Pass~word:__ hunter2', '*Pass~word:* hunter2', '<b>Pass~word:</b> hunter2', '<b>Pass~word:</b> <code>hunter2</code>', 'Server=x;Pass~word=hunter2;', 'pass~word == "hunter2"'), 1)

    def test_stand_ins_are_narrow(self):
        self.hits(('pass~word="$ecret99"', 'pass~word="p@$$w0rd"', 'pass~word=$ecret99', '--pass~word $ecret99', 'pass~word: (hunter2)', 'pass~word: [hunter2]', 'pass~word={hunter2}', 'pass~word=%hunter2', 'pass~word=$PASSWORDhunter2'), 1)
        self.hits(('password=$PASSWORD', '--password "$PASSWORD"', 'password="${X}"', 'password: <password>', '**Password:** `<password>`', 'password: {{ x }}', 'password=%PASSWORD%', 'f"password={password}"', 'password=$(cat x)', 'password = $password;',
                   'password = getpass()', 'password: (optional)', 'password: (see below)', 'password: {type: String}', '<label>Password:</label> <input type="password">', 'API_KEY=<key> here', '`PASSWORD=` values', '**Password:** keep it safe'), 0)

    def test_random_ids_are_found(self):
        self.hits(('AbCdEfGhIjKl~MnOpQrStUvWxYz1', 'aKdXmQwZrTbN~cVsLpJhG4fYe7Ru'), 1)
        sys.path.insert(0, os.path.join(ROOT, 'tools'))
        self.addCleanup(sys.path.remove, os.path.join(ROOT, 'tools'))
        from leakscan import is_short_id
        r = random.Random(1)
        for size in range(20, 28):
            missed = sum(not is_short_id(''.join(r.choices(string.ascii_letters + string.digits, k=size))) for _ in range(2000))
            self.assertLess(missed, 60, size)   # under 3 in 100
        self.hits(('getElementsByTagNameNS2', 'XMLHttpRequestUpload2'), 0)

    def test_code_and_prose_pass(self):
        self.hits(('The 2 Google Drive folders', '1 Hard Drive', '5 Easy Steps Close', 'if password == confirm:', 'if (password === confirmPassword) {', 'let password = userPassword;', 'const redactPassword = (value, other) => {',
                   'see /home/index.html', '"/home/about"', 'href="/home/about/"', 'look at example dot com', 'Ticket 48291736', 'up to 250000 a year'), 0)
        # Close to those, yet private.
        self.hits(('12 Pa~rk Drive', '5 Oa~k Close', '"/ho~me/asha"', '/ho~me/asha.html/x', 'jane ~at example dot com', 'Call ticket line 9123~4567', 'pass~word = swordfish;'), 1)

    def test_homes_and_networks(self):
        self.hits(('/ho~me/asha/notes', 'see /ho~me/asha.', 'file:///ho~me/asha/x', '/Us~ers/asha/x', 'C:\\Us~ers\\Asha', 'C:\\\\Us~ers\\\\Asha\\\\x', 'c:/us~ers/asha', '/mnt/c/Us~ers/asha', '192.168~.1.20', 'http://10.1~.2.3:80/x', '172.16~.5.4',
                   '100.101~.102.103', 'fd12:3456~:789a::1', 'fe80~::1', '221B Ba~ker Street', '12, Par~k Lane', '12 M~G Road'), 1)

    def test_mail_with_a_gap(self):
        self.hits(('jane.doe ~@ example.com', 'jane.doe~@ example.com', 'jane.doe ~@example.com', 'jane.doe\u00a0~@\u2009example.com', 'jane.doe\t~@\texample.com', 'jane.doe~@example .com', 'jane.doe~@example. com',
                   'jane.doe<b>~@</b>example.com', 'jane.doe~@<br>example.com', 'jane<i>.doe</i>~@example<!-- x -->.com', 'jane.doe**~@**example.com', 'jane.doe~@\nexample.com', 'jane.doe\n~@example.com',
                   'jane.doe~@example\n.com', 'jane.doe~@example.\n> com', 'jane dot doe ~at example dot com', 'jane [~at] example [dot] com', 'jane(~at)example.com', 'JANE ~AT EXAMPLE DOT COM', 'jane~@example dot com'), 1)

    def test_more_private_links(self):
        self.hits(('https://www.notion~.so/acme/Roadmap', 'https://acme.notion~.site/Plan', 'https://app.box~.com/s/abc', 'https://acme.box~.com/folder/12', 'https://1drv~.ms/w/s!Ab', 'https://onedrive.live~.com/?id=1',
                   'https://acme-my.sharepoint~.com/:w:/g/x', 'https://claude~.ai/project/abc'), 1)

    def test_lookalikes_pass(self):
        for s in ('2026-12-23 20261223 202612231530', '1920 1080, 2560 1440', 'pages 2345-2360', '2019-2024 2021 2022 2023 2024', '1024 2048 4096', 'M1234 5678 L2345 6789 C3000 4000 2345 6789', '\u20b91,20,000 and 25000000',
                  'Password: keep it safe', 'Never share a password.', 'password: <your password>', 'password=$PASSWORD', 'password = os.environ["PW"]', 'password: ${{ secrets.PW }}', '"password": null', 'password: string', 'PASSWORD=', 'The password is never stored.',
                  'sk-circle sk-fading-circle', 'risk-assessment-2024 desk-lamp12', '/home/user/project', '/home/<name>/x', 'https://example.com/home/about', 'https://example.com/users/42', '/Users/Shared/x', 'version 10.15.7 and 1.2.3.4',
                  '10.0.0.0/8 and 192.168.0.0/16', '127.0.0.1 and 255.255.255.0', '@media (max-width: 700px)', '  foo()\n@' + 'unittest.skipUnless(x)', '  foo\n@' + 'app.route("/")', 'npm i @scope/pkg.js', 'uses: actions/checkout@v4.4.0', 'see Foo @ Bar. In the end',
                  'look at example.com', 'Look at the dot on the map', 'image1234 abcde12345', '#AB123456 #a1b2c3d4', 'test_x_2026_12_23_foo_bar', 'https://www.notion.so/product', 'notion.so and box.com', 'https://www.dropbox.com/business',
                  '10 Downloads', '3 Main Points about the Road', '0.12345678 and 12.34567890', '12:34:56:78:9a:bc', 'width="12345678"'):
            write(os.path.join(self.tmp, 'a.md'), s + '\n')
            self.assertEqual(self.scan(), (0, 'leak scan: clean\n'), s)

    def test_fresh_fork_is_clean(self):
        sys.path.insert(0, os.path.join(ROOT, 'skills', 'hex', 'scripts'))
        self.addCleanup(sys.path.remove, os.path.join(ROOT, 'skills', 'hex', 'scripts'))
        import hex as H
        H.cast({'name': 'Tara', 'code': 'TARA', 'main': '#F2A541', 'accent': '#0B1F3A', 'fonts': {'sans': 'Inter'}}, H.DEFAULT_BASE, os.path.join(self.tmp, 'fork'))
        self.assertEqual(self.scan('fork'), (0, 'leak scan: clean\n'))

    def test_odd_spaces_and_hyphens(self):
        gaps = ('\u00a0', '\u2009', '\u202f', '\u3000', '\u200b', '\u00ad', '\u2060', '\u2028', ' \u00a0 ', '&nbsp;', '&#160;', '&#xA0;', '&thinsp;', '&amp;nbsp;', '&shy;', '<wbr>')
        self.hits(['999~99%s888~88' % g for g in gaps], 1)
        self.hits(['+1%s415~%s555%s26~71' % (g, g, g) for g in gaps[:4]], 1)
        self.hits(['415~%s555~%s2671' % (h, h) for h in ('\u2010', '\u2011', '\u2013', '\u2212', '\uff0d', '&#8209;', '&#45;', '&ndash;')], 1)
        self.hits(('\uff19\uff18\uff17\uff16\uff15~\uff14\uff13\uff12\uff11\uff10', '\u096f\u096e\u096d\u096c\u096b \u096a\u0969\u0968\u0967\u0966'), 1)
        self.hits(('jane.doe&#64;~example.com', 'jane.doe&commat;~example.com', 'jane.doe\u200b~@example.com', 'jane.doe\uff20~example.com', 'jane.doe\\~@example.com'), 1)

    def test_link_targets_are_read(self):
        self.hits(('[a](tel:%2B1415~5552671)', '[a](tel:9123-~4567)', '[a](sms:+65 9123 ~4567)', '<a href="mailto:jane.doe%40~example.com">', '[a]: mailto:jane%2Edoe%40~example.com',
                   '[a](https://api.whatsapp.com/send?phone=%2B9199~9998~8888)', '[a](https://docs.google.com%2Fdocument%2Fd%2F1abc~defghijk)'), 1)

    def test_private_word_odd_space(self):
        words = os.path.join(self.tmp, 'words.txt')
        write(words, 'Project Zebra\n')
        write(os.path.join(self.tmp, 'repo', 'a.md'), 'the Project\u00a0Zebra deal\n')
        self.assertEqual(self.scan('repo', DENYLIST=words)[0], 1)

    def test_typeset_text_passes(self):
        self.hits(('2019\u20132024, 10\u201315 px, 1080\u00a0by\u00a01920', '50&nbsp;000 to 75&nbsp;000', '\u20b91,20,000 \u2013 \u20b92,55,000', '2026\u201112\u201123', '12.36:1 \u2013 4.50:1 \u2022 #112233',
                   'width: 50%25; url(%23grad)', '"%-14s %02d %5d%%"', 'https://example.org/a%20b?x=1%2C2', '12345\t67890'), 0)

    def test_text_named_as_picture(self):
        write(os.path.join(self.tmp, 'a.png'), 'jane.doe~@example.com\n'.replace('~', ''))
        self.assertEqual(self.scan()[0], 1)

    def test_python_cache(self):
        write(os.path.join(self.tmp, '__pycache__', 'a.md'), 'jane.doe~@example.com\n'.replace('~', ''))
        self.assertEqual(self.scan()[0], 1)
        os.remove(os.path.join(self.tmp, '__pycache__', 'a.md'))
        with open(os.path.join(self.tmp, '__pycache__', 'a.pyc'), 'wb') as f:
            f.write(b'\0')
        self.assertEqual(self.scan()[0], 0)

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
        write(os.path.join(self.tmp, 'a.md'), 'a.' * 40000 + '\n' + ' ' * 200000 + '\u00a0\n')
        start = time.monotonic()
        self.assertEqual(self.scan()[0], 0)
        self.assertLess(time.monotonic() - start, 4)
        write(os.path.join(self.tmp, 'a.md'), ''.join(x * 20000 + '\n' for x in ('a ', '1 ', '12', 'a_', 'a@', '<', 'pass' + 'word', 'a at ', '/home', 'fd00:', '1 A ')))
        start = time.monotonic()
        self.scan()
        self.assertLess(time.monotonic() - start, 15)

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
        for rel in ('tools/pack.py', 'tools/leakscan.py', 'CREDITS.md', 'LICENSE'):
            os.makedirs(os.path.dirname(os.path.join(self.tmp, rel)), exist_ok=True)
            shutil.copy(os.path.join(ROOT, rel), os.path.join(self.tmp, rel))
        write(os.path.join(self.tmp, 'skills', 'one', 'SKILL.md'), '# one\n')
        self.ship('one/SKILL.md')

    def ship(self, *paths):
        write(os.path.join(self.tmp, 'tools', 'ship.txt'), '# a note\n' + ''.join(p + '\n' for p in paths))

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
        self.ship('two/SKILL.md')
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

    def test_only_listed_files_ship(self):
        for rel in ('node_modules/x/a.md', 'PRIVATE.md', 'SKILL.md~', 'SKILL.md.bak', '#SKILL.md#', 'notes.txt', '__pycache__/a.md', 'a\nb'):
            p = os.path.join(self.tmp, 'skills', 'one', rel)
            write(p, 'x\n')
            for args in ((), ('--check',)):
                code, out = self.pack(*args)
                self.assertEqual((code, 'not in ' + os.path.join('tools', 'ship.txt') in out), (1, True), rel)
                self.assertIn('  one/' + rel.replace('\n', '\\n') + '\n', out)
            self.assertFalse(os.path.exists(os.path.join(self.tmp, 'dist')), rel)
            os.remove(p)
        write(os.path.join(self.tmp, 'skills', 'one', '__pycache__', 'a.pyc'), 'x')
        self.assertEqual(self.pack()[0], 0)

    def test_bad_list_stops(self):
        write(os.path.join(self.tmp, 'skills', 'one', 'node_modules', 'a.md'), 'x\n')
        for paths, why in ((('one/SKILL.md', '../LICENSE'), 'not plain paths'), (('one/SKILL.md', 'one/../../x'), 'not plain paths'), (('one/SKILL.md', '/etc/x'), 'not plain paths'),
                           (('one/SKILL.md', 'one/.env'), 'not plain paths'), (('one/SKILL.md', 'one/SKILL.md'), 'twice'), (('one/SKILL.md', 'one/node_modules/a.md', 'one/gone.md'), 'but not in skills/'),
                           (('one/SKILL.md', 'one/node_modules/a.md'), 'scan does not read'), (('one/SKILL.md', 'one/node_modules/a.md', 'two/SKILL.md'), 'their skill is not')):
            self.ship(*paths)
            code, out = self.pack()
            self.assertEqual((code, why in out), (1, True), (paths, out))
        os.remove(os.path.join(self.tmp, 'tools', 'ship.txt'))
        self.assertIn('ship.txt is missing', self.pack()[1])

    def test_check_finds_an_odd_zip(self):
        """Each zip here unpacks to the right files, and still holds something the packer never writes."""
        self.assertEqual(self.pack()[0], 0)
        path = os.path.join(self.tmp, 'dist', 'one.zip')
        with open(path, 'rb') as f:
            good = f.read()
        with zipfile.ZipFile(path) as z:
            items = [(i, z.read(i)) for i in z.infolist()]

        def build(note=b'', **odd):
            with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
                for i, data in items:
                    j = copy.copy(i)
                    for k, v in odd.items():
                        setattr(j, k, v)
                    z.writestr(j, data)
                z.comment = note
            with open(path, 'rb') as f:
                return f.read()
        self.assertEqual(self.pack('--check')[0], (build() and 0))
        extra = io.BytesIO()
        with zipfile.ZipFile(extra, 'w') as z:
            z.writestr('one/hidden.md', 'secret')
        hidden = extra.getvalue()[:extra.getvalue().index(b'PK\x01\x02')]
        at, end = good.index(b'PK\x01\x02'), good.index(b'PK\x05\x06')
        middle = good[:at] + hidden + good[at:end + 16] + struct.pack('<L', at + len(hidden)) + good[end + 20:]
        for what, raw in (('zip comment', build(b'jane')), ('entry comment', build(comment=b'jane')), ('setuid', build(external_attr=0o104755 << 16)),
                          ('link', build(external_attr=0o120777 << 16)), ('no mode', build(external_attr=0)), ('extra field', build(extra=b'\x99\x99\x04\x00jane')),
                          ('date', build(date_time=(2020, 1, 1, 0, 0, 0))), ('entry in front', hidden + good), ('unlisted entry', middle), ('tail', good + b'jane'), ('no zip', b'jane')):
            with open(path, 'wb') as f:
                f.write(raw)
            code, out = self.pack('--check')
            self.assertEqual((code, 'one.zip is out of step' in out, 'Traceback' in out), (1, True, False), (what, out))

    def test_links_are_refused(self):
        write(os.path.join(self.tmp, 'private.txt'), 'secret\n')
        os.symlink(os.path.join(self.tmp, 'private.txt'), os.path.join(self.tmp, 'skills', 'one', 'notes.md'))
        code, out = self.pack()
        self.assertEqual(code, 1)
        self.assertIn('is a link', out)


class Shell(Case):
    def test_skip_stops_workflow(self):
        self.assertIn('NO_SKIPS: "1"\n        run: sh tools/release.sh', read(os.path.join(ROOT, '.github', 'workflows', 'check.yml')))
        repo = os.path.join(self.tmp, 'repo')
        shutil.copytree(ROOT, repo, ignore=shutil.ignore_patterns('.git', 'dist', 'tests', '__pycache__'))
        write(os.path.join(repo, 'tests', 'test_one.py'), 'import unittest\n\n\nclass One(unittest.TestCase):\n    @unittest.skip("x")\n    def test_one(self):\n        pass\n')
        for strict, want in (('1', 1), ('', 0)):
            r = subprocess.run(['sh', 'tools/release.sh'], cwd=repo, capture_output=True, text=True, env=dict(os.environ, NO_SKIPS=strict))
            self.assertEqual((r.returncode, 'A TEST WAS SKIPPED' in r.stdout), (want, bool(want)), r.stdout + r.stderr)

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
