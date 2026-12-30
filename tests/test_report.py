"""Synthetic cases exercise formatting only. No compiler, GitHub or user files."""

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills' / 'ftlc-report-issue'
CASE = dict(v=1, route='new', title='Synthetic example only', checked='2025-01-01T00:00:00Z',
            template='1495d6a363393d159da940d934971a53925521d8', latest='0.0.0',
            asset='a' * 64, driver='a' * 64, docs='private notes', search='private queries',
            rights='private permission record', kind='wrong', banner='ftlc 0.0.0 (x64-linux)',
            host='Linux x64', commands='ftlc a.c -o a && ./a\necho $?',
            files={'a.c': 'int main(void) {return 1;}\n'}, expected='exit 1',
            build='exit 0', run='exit 2', control='Synthetic fixture, not an actual observation')


def invoke(case):
    data = case if isinstance(case, bytes) else json.dumps(case).encode()
    with tempfile.TemporaryDirectory() as work:
        result = subprocess.run([sys.executable, '-I', '-B', SKILL / 'scripts/draft.py'], cwd=work,
                                input=data, capture_output=True, timeout=10)
        if list(Path(work).iterdir()):
            raise AssertionError('formatter wrote to working directory')
        return result


class Report(unittest.TestCase):
    def body(self, case):
        result = invoke(case)
        self.assertEqual((result.returncode, result.stderr), (0, b''))
        prefix, body = result.stdout.decode().split('--- DRAFT BODY ---')
        self.assertIn('PRIVATE REVIEW ONLY', prefix)
        self.assertNotIn('private', body)
        self.assertEqual(re.findall(r'^\*\*.*$', body, re.M), [
            '**Version** (`ftlc --version`):', '**Command:**',
            '**Source** (as small as you can make it):', '**Expected:**', '**Got:**'])
        return body

    def test_cross_banner(self):
        banner = 'ftlc 0.5.5 (wasm32-wasi, experimental)'
        self.assertIn(f'`{banner}`', self.body(dict(CASE, latest='0.5.5', banner=banner)))
        for bad in [banner[:-1], banner.replace(', ', ','), banner.replace('experimental', 'other'),
                    banner.replace('0.5.5', '0.5.1'), banner + '\n']:
            with self.subTest(bad=bad):
                result = invoke(dict(CASE, latest='0.5.5', banner=bad))
                self.assertEqual((result.returncode, result.stdout), (2, b''))
                self.assertIn(b'banner', result.stderr)
                self.assertNotIn(b'wasm32-wasi', result.stderr)

    def test_time_and_template(self):
        for patch, reason in [(dict(checked='9999-12-31T23:59:59Z'), b'future'),
                              (dict(template='0' * 40), b'template')]:
            result = invoke(dict(CASE, **patch))
            self.assertEqual((result.returncode, result.stdout), (2, b''))
            self.assertIn(reason, result.stderr)

    def test_reconstruction_limits(self):
        bad = [dict(CASE, files={name: 'x\n'}) for name in ('com1.c', '.c', 'a+.c', 'a.' + 'c' * 260)]
        bad += [dict(CASE, files={'a.c': source}) for source in ('\ud800\n', 'x\r\n', '\n')]
        bad += [dict(v=1, route=route, reason=text, evidence=text)
                for route in ('stop', 'incomplete') for text in ('--- DRAFT BODY ---', '`' * 16000)]
        bad += [dict(CASE, route='requested', issue=1, delta='new',
                     request='https://github.com/rysana-os/ftlc/issues/2#issuecomment-3'),
                json.dumps(CASE).replace('"files": {', '"files": {"a.c": "other", ').encode()]
        for i, case in enumerate(bad):
            with self.subTest(i=i):
                result = invoke(case)
                self.assertEqual((result.returncode, result.stdout == b''), (2, True))

    def test_new(self):
        self.assertIn('Run\n\n```text\nexit 2', self.body(CASE))

    def test_reconstruct_thread(self):
        case = dict(CASE, route='thread', issue=1, delta='order matters', files={
            'a.cpp': '// `````\n```\n\t// café\n\n', 'b.cpp': 'int b;\n'})
        del case['title']
        body = self.body(case)
        self.assertIn('Retest of #1', body)
        self.assertIn('order matters', body)
        found = re.findall(r'^`(\w+\.cpp)`\n\n(`{3,})cpp\n(.*?)^\2$', body, re.M | re.S)
        self.assertEqual({name: data for name, _, data in found}, case['files'])

    def test_requested(self):
        link = 'https://github.com/rysana-os/ftlc/issues/1#issuecomment-2'
        for kind in ('crash', 'reject'):
            body = self.body(dict(CASE, route='requested', issue=1, request=link, delta='reduced',
                                  kind=kind, build='exit 1', run=None))
            self.assertIn(link, body)
            self.assertIn('Related to #1', body)
            self.assertNotIn('Retest of', body)
            self.assertNotIn('\nRun\n', body)

    def test_hold(self):
        for route in ('stop', 'incomplete'):
            result = invoke(dict(v=1, route=route, reason='hold', evidence='example'))
            self.assertEqual((result.returncode, result.stderr), (1, b''))
            self.assertIn(b'NO DRAFT:', result.stdout)
            self.assertNotIn(b'**Command:**', result.stdout)

    def test_invalid(self):
        bad = [b'{"v":1,"v":1,"route":"stop","reason":"r","evidence":"e"}',
               b'\xff', b'[' * 5000, b' ' * 128001, {}, None, {'v': True, 'route': 'stop'},
               dict(CASE, route='requested', issue=1, request='https://example.org/', delta='new')]
        for patch in [dict(route='send'), dict(route='stop'), dict(template='0' * 40),
                      dict(title='split\nline'), dict(kind='crash'), dict(v=True), dict(secret='no'),
                      dict(rights=' '), dict(checked='2026-02-31T12:00:00Z'), dict(latest='0.0.1'),
                      dict(driver='x'), dict(run=None), dict(search='\u202e'), dict(host='\x1b'),
                      dict(build='--- DRAFT BODY ---'), dict(commands='z' * 16001),
                      dict(files={f'{i}.c': 'x' * 15000 + '\n' for i in range(4)}),
                      dict(files={f'{i}.c': 'x\n' for i in range(13)}),
                      dict(files={'x.c': '1\n', 'X.c': '2\n'}), dict(files={'x.c': 'no LF'}),
                      dict(files={}), dict(files={'../a.c': 'x\n'}), dict(files={'con.c': 'x\n'})]:
            bad.append(dict(CASE, **patch))
        for i, case in enumerate(bad):
            with self.subTest(i=i):
                result = invoke(case)
                self.assertEqual((result.returncode, result.stdout), (2, b''))
                self.assertIn(b'Invalid case', result.stderr)
                self.assertNotIn(b'Traceback', result.stderr)

    @unittest.skipUnless((ROOT / 'kit/checks.py').is_file(), 'standalone copy')
    def test_journal_boundary(self):
        from kit import checks

        prefix = 'skills/ftlc-report-issue/'
        names = {prefix + name for name in ('SKILL.md', 'NOTICE.md', 'LICENSE', 'scripts/draft.py')}
        self.assertEqual({name for name in checks.OTHER if name.startswith(prefix)}, names)
        for name in ('case.json', 'scripts/other.py', 'draft.md'):
            self.assertIsNone(re.fullmatch(checks.TOOLS, prefix + name))
        notice = (ROOT / 'NOTICE.md').read_text('utf-8')
        self.assertIn(f'| `{prefix}` | [MIT License]({prefix}LICENSE)', notice)
        self.assertIn('`skills/motion-*/`', notice)
        rider = ROOT / 'LICENSES/Frontier-Labs-Rider.txt'
        self.assertEqual(hashlib.sha256(rider.read_bytes()).hexdigest(),
                         '5c9e77a8adf38808d3f3e99878f56ea672a0a46352d290d1301f0a85e8fa8f26')
        self.assertIn(f']({prefix}SKILL.md)', (ROOT / 'README.md').read_text('utf-8'))

    def test_standalone(self):
        guide = (SKILL / 'SKILL.md').read_text('utf-8')
        for name in ('LICENSE', 'NOTICE.md', 'scripts/draft.py'):
            self.assertIn(f']({name})', guide)
            self.assertTrue((SKILL / name).is_file())
        self.assertIn(CASE['template'], guide)
        self.assertNotRegex(guide, r'\bmotion-[a-z]+|/(?:home|Users|scratch)/|file://|\.\./')

    def test_mit_only(self):
        # GitHub's MIT template with the original copyright line and LF endings.
        expected = 'ee5474fbf192c4bf231dfda879d4e8ecd5cad5021dc860fd8bff94011a679260'
        self.assertEqual(hashlib.sha256((SKILL / 'LICENSE').read_bytes()).hexdigest(), expected)
        guide = (SKILL / 'SKILL.md').read_text('utf-8')
        self.assertEqual(re.findall(r'^license: (.*)$', guide, re.M), ['MIT'])
        for path in (SKILL / 'NOTICE.md', SKILL / 'SKILL.md', SKILL / 'scripts/draft.py'):
            self.assertNotRegex(path.read_text('utf-8'), r'(?i)LicenseRef-|Frontier Labs|\b(?:rider|train(?:ing)?|distill(?:ation)?)\b')
