"""Exercise the writers' route through public commands, including rejections."""

import contextlib
import copy
import errno
import os
import io
import shutil
import subprocess
import sys
import tempfile
import textwrap
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import urlopen

from kit import cards, checks, frozen, history, journal, pages, practice, serve, targets
from kit.common import ROOT, decode, encode, load, sha, write


def copy_kit(root):
    shutil.copytree(ROOT/'kit', root/'kit', ignore=shutil.ignore_patterns('__pycache__'))
    for name in [*frozen.inventory(ROOT), 'motion.py', '.gitignore', '.gitattributes']:
        (root/name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/name, root/name)


class Published(unittest.TestCase):
    def setUp(self):
        self.inventory = frozen.inventory(ROOT)

    def quote(self, where):
        return targets.resolve(ROOT, where, self.inventory, {})

    def test_inventory(self):
        self.assertEqual(len(self.inventory), 49)
        info = load(ROOT/'edition.json')
        self.assertEqual(info['journal'], 'journal.json')
        self.assertEqual(len(info['comparisons']), 7)
        self.assertEqual(len(info['browser']['programs']), 3)
        self.assertEqual(len(load(ROOT/'observatory.json')['people']), 23)
        self.assertEqual(sha(checks.git(ROOT, 'show', frozen.ORIGINAL+':checksums.txt')), frozen.MANIFEST)
        for name in frozen.PAGES + ('edition.json',):
            self.assertEqual(frozen.original(name, (ROOT/name).read_bytes()),
                             checks.git(ROOT, 'show', frozen.ORIGINAL+':'+name))

    def test_quotes(self):
        self.assertIn('qualify for musttail. Our six-argument test worked', self.quote('index.html#v054'))
        self.assertIn('include <print> for std::print', self.quote('index.html#v055'))
        self.assertIn('Six passengers. Room for seven?', self.quote('lab.html#tail'))
        self.assertIn('Which files can a child process inherit?', self.quote('observatory.html#p-tryingET'))
        self.assertIn('a block-scope extern', self.quote('edition.json#/releases/0/summary').lower())
        self.assertTrue(self.quote('issues.tsv#706').startswith('706\t'))
        self.assertTrue(self.quote('evidence.tsv#8078616698').endswith('0.4.23,'))
        self.assertTrue(self.quote('releases.tsv#L1').startswith('0.4.22\t'))
        self.assertNotIn('"schema":', self.quote('observatory.html#archive'))
        self.assertTrue(self.quote('beacons.cpp#L1').startswith('// THREE LIGHTS'))
        self.assertEqual(self.quote('third-light.vtt#L1'), 'WEBVTT')

        for target in ['edition.json#/releases/01/tag', 'lab.html#missing', 'issues.tsv#0', 'README.md#title']:
            with self.assertRaises(ValueError):
                self.quote(target)

    def test_original_base(self):
        site = journal.read(ROOT)
        # The initial kit PR alone may compare against 001. Future editorial PRs use their own base.
        if not site.sources:
            checks.scope(ROOT, site, pages.render(ROOT, site), frozen.ORIGINAL)

    def test_preview(self):
        site = journal.read(ROOT)
        names = checks.public(site, pages.render(ROOT, site))
        with serve.server(ROOT, names, 0) as server:
            thread = threading.Thread(target=server.serve_forever, args=(.03,))
            thread.start()
            try:
                base = f'http://127.0.0.1:{server.server_port}'
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    serve.verify(ROOT, names, base+serve.PREFIX)
                self.assertIn('matching URLs and video seeking', output.getvalue())
                for path in ('/', '/archive/', serve.PREFIX+'motion.py', serve.PREFIX+'.local/input.json'):
                    with self.assertRaises(HTTPError) as error:
                        urlopen(base+path, timeout=5)
                    error.exception.close()
                    self.assertEqual(error.exception.code, 404)
            finally:
                server.shutdown()
                thread.join()


class Workshop(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.site = practice.make(self.root, ROOT)
        self.folder = self.root/'journal/002/cards'
        self.card = self.folder/'sample-experiment.json'

    def test_deterministic_outputs(self):
        output = checks.build(self.root, self.site, sample=True)
        again = checks.build(self.root, journal.read(self.root), sample=True)
        self.assertEqual(output, again)
        self.assertIn(b'Rehearsal only', output['archive/index.html'])
        self.assertIn(b'Guest', output['editions/002/index.html'])
        self.assertNotIn(b'By tryingET', output['editions/002/index.html'])
        self.assertIn(b'not built', output['editions/002/index.html'])
        self.assertIn(b'issue-408', output['experiments/index.html'])
        self.assertIn(b'#card-sample-follow-up', output['experiments/index.html'])
        self.assertIn(b'As printed', output['editions/001/index.html'])
        self.assertIn(b'../002/#card-sample-follow-up', output['editions/001/index.html'])
        self.assertIn(b'All cases: Look up a case (sample-experiment)', output['editions/002/index.html'])
        self.assertIn(b'001 / Browser, no native version', output['experiments/index.html'])
        self.assertEqual(decode(output['journal.json'])['latest'], '002')
        with self.assertRaisesRegex(ValueError, 'practice'):
            checks.scope(self.root, self.site, output, None)
        (self.root/'editions/002/index.html').write_bytes(b'old')
        with self.assertRaisesRegex(ValueError, 'stale'):
            checks.compare(self.root, output)

    def test_plain_text_and_links(self):
        title = 'A <tag> & a "quote"'
        practice.complete(self.root, self.card, title=title, text='</template><script>plain text</script>')
        output = pages.render(self.root, journal.read(self.root))['editions/002/index.html'].decode()
        self.assertNotIn('<tag>', output)
        self.assertIn('&lt;/template&gt;&lt;script&gt;plain text&lt;/script&gt;', output)
        self.assertIn('<table>', output)
        for url in ('javascript:example', 'data:text/plain,x', '/outside.html', 'http://example.org/'):
            practice.complete(self.root, self.card, sources=[dict(label='Source', url=url)])
            with self.assertRaisesRegex(ValueError, 'https'):
                journal.read(self.root)

    def test_public_dns_and_local_targets(self):
        for host in ('127.0.0.1', '192.168.1.1', '10.0.0.1', 'printer.local', 'one.internal',
                     '..', '.', '-.-', '.invalid', 'example.net.', 'bad-.host', 'a..host'):
            with self.subTest(host=host), self.assertRaisesRegex(ValueError, 'https'):
                checks.local('index.html', 'https://'+host+'/')
        bad = 'https://TRYINGET.GITHUB.IO/ftlc-in-motion/missing.html'
        self.assertEqual(checks.local('index.html', bad), ('missing.html', ''))
        practice.complete(self.root, self.card, sources=[dict(label='Source', url=bad)])
        site = journal.read(self.root)
        output = checks.build(self.root, site, sample=True)
        with self.assertRaisesRegex(ValueError, 'broken path'):
            checks.links(self.root, checks.public(site, output))

    def test_portable_records(self):
        raw = self.card.read_bytes()
        self.card.write_bytes(raw.replace(b'\n', b'\r\n'))
        with self.assertRaisesRegex(ValueError, 'sample-experiment.json: save with LF'):
            journal.read(self.root)
        self.card.write_bytes(raw)
        for mark in ('\u202e', '\u200b'):
            practice.complete(self.root, self.card, title='invisible'+mark)
            with self.assertRaisesRegex(ValueError, 'invisible or directional'):
                journal.read(self.root)
        self.card.write_bytes(raw)
        practice.complete(self.root, self.folder.parent/'edition.json', title='TODO headline')
        with self.assertRaisesRegex(ValueError, 'journal/002/edition.json: expected finished'):
            journal.read(self.root)

    def test_verbatim_and_unfinished(self):
        item = load(self.card)
        item['cases'][0]['observed'] = 'TODO: unsupported'
        item['title'] = 'TODO markers in headers'
        code = b'TODO_name();\n'
        self.card.with_suffix('.c').write_bytes(code)
        item['sourceSHA256'] = sha(code)
        self.card.write_bytes(encode(item))
        self.assertIn(b'TODO: unsupported', pages.render(self.root, journal.read(self.root))['editions/002/index.html'])
        item['cases'][0]['observed'] = 'TODO observed'
        self.card.write_bytes(encode(item))
        with self.assertRaisesRegex(ValueError, 'complete case field'):
            journal.read(self.root)
        self.card.write_bytes(b'{')
        with self.assertRaisesRegex(ValueError, 'sample-experiment.json'):
            journal.read(self.root)

    def test_future_dates(self):
        for path in (self.card, self.folder.parent/'edition.json'):
            raw = load(path)
            path.write_bytes(encode(dict(raw, written='9999-12-30T00:00:00Z')))
            with self.assertRaisesRegex(ValueError, 'writing time in the future'):
                journal.read(self.root)
            path.write_bytes(encode(raw))

    def test_three_editions(self):
        prior = self.site.latest['snapshot']
        new = copy.deepcopy(prior)
        when = '2026-12-30T00:20:00Z'
        new.update(start=when, end=when)
        new['releases'].append(dict(new['releases'][-1], tag='99.0.1', id=1000, published=when, commit='bc'*20))
        for key, value in [('id', 333), ('notes', None)]:
            edited = copy.deepcopy(new)
            edited['releases'][-2][key] = value
            with self.assertRaisesRegex(ValueError, 'changed predecessor'):
                journal.new(self.root, self.site, edited, lambda: when)
        folder = journal.new(self.root, self.site, new, lambda: when)
        practice.complete(self.root, folder/'edition.json', title='Third', introduction='Another case',
                          questions='What changed?', releases={'99.0.1': 'Trial'}, written=when)
        site = journal.read(self.root)
        follow = cards.add(self.root, site.editions, 'follow-up', '003', 'return')
        practice.complete(self.root, follow, issue=20001, previous='002', outcome='No new information',
                          title='Still open', sources=[dict(label='Test', url='https://example.org/')],
                          text='No change observed', written=when)
        latest = journal.read(self.root)
        output = checks.build(self.root, latest, sample=True)
        self.assertEqual(decode(output['editions/003/changes.json'])['after'], '99.0.0')
        self.assertIn(b'../002/', output['editions/003/index.html'])
        self.assertIn(b'003/#card-return', output['experiments/index.html'])
        self.assertIn(b'../003/#card-return', output['editions/002/index.html'])
        self.assertNotIn(b'#card-return', output['editions/001/index.html'])
        checks.links(self.root, checks.public(latest, output))

    def test_credit_and_trails(self):
        card = load(self.folder/'sample-profile.json')
        later = '2026-12-30T00:12:00Z'
        (self.folder/'a-second.json').write_bytes(encode(dict(card, login='SamPlE', written=later, id='a-second')))
        practice.complete(self.root, self.folder/'sample-story.json', issue=408, written=later)
        output = pages.render(self.root, journal.read(self.root), sample=True)
        people = output['people/index.html']
        self.assertEqual(people.lower().count(b'<h2>sample</h2>'), 1)
        self.assertLess(people.index(b'card-sample-profile'), people.index(b'card-a-second'))
        labs = output['experiments/index.html']
        self.assertIn(b'Independent experiments', labs)
        self.assertLess(labs.index(b'card-sample-follow-up'), labs.index(b'card-sample-story'))
        self.assertIn(b'The cargo crane', labs)
        self.assertIn(b'The extra passenger', labs)

    def test_incomplete_or_duplicate_cases(self):
        base = load(self.card)
        for update in (dict(observer=''), dict(sourceSHA256='0'*64), dict(cases=base['cases'][:1]),
                       dict(assistance=None), dict(cases=base['cases']*2), dict(extra=1),
                       dict(observedAt='2030-12-30T00:00:00Z'), dict(issue=True)):
            with self.subTest(field=next(iter(update))), self.assertRaises(ValueError):
                self.card.write_bytes(encode(dict(base, **update)))
                journal.read(self.root)
        self.card.write_bytes(encode(base))
        self.card.with_suffix('.c').write_text('not the same', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            journal.read(self.root)

    def test_correction_specificity(self):
        path = self.root/'journal/001/cards/sample-correction.json'
        sample = load(path)
        target = 'live.json#/programs/0/resultsAtBothViewports/0/observed'
        practice.complete(self.root, path, target=target, old='1')
        second = dict(sample, id='question', edition='002', target='journal/002/edition.json#/questions',
                      old='What variation', written='2026-12-30T00:15:00Z')
        (self.folder/'question.json').write_bytes(encode(second))
        output = pages.render(self.root, journal.read(self.root), sample=True)
        labs = output['experiments/index.html']
        self.assertIn(b'See correction', labs.split(b'id="issue-246"')[1].split(b'</article>')[0])
        self.assertEqual(labs.count(b'See correction'), 1)
        self.assertIn(b'#card-question', output['editions/002/index.html'].split(b'Still asking')[1].split(b'What variation')[0])
        practice.complete(self.root, path, target='live.json#/scope', old='One mirrored')
        output = pages.render(self.root, journal.read(self.root), sample=True)
        self.assertEqual(output['experiments/index.html'].count(b'See correction'), 3)

    def test_correction_contract(self):
        erratum = self.root/'journal/001/cards/sample-correction.json'
        record = load(erratum)
        for update in (dict(old='absent original'), dict(old='a'), dict(replacement=record['old']),
                       dict(target='journal/002/edition.json#/title'), dict(reason='TODO')):
            erratum.write_bytes(encode(dict(record, **update)))
            with self.assertRaises(ValueError):
                journal.read(self.root)
        erratum.write_bytes(encode(record))
        card = self.folder/'another.json'
        card.write_bytes(encode(dict(record, id='another', edition='002', written='2026-12-30T00:11:00Z',
                                     old='Look up a case', target='journal/002/cards/sample-experiment.json#/title')))
        journal.read(self.root)
        practice.complete(self.root, card, target='journal/002/cards/another.json#/old')
        with self.assertRaisesRegex(ValueError, 'earlier card'):
            journal.read(self.root)

    def test_chain_of_corrections(self):
        sample = load(self.root/'journal/001/cards/sample-correction.json')
        cards_to_fix = [('first', 'journal/002/cards/sample-experiment.c#L1', 'return 3', 'return 4'),
                        ('second', 'journal/002/cards/first.json#/replacement', 'return 4', 'return 5')]
        for i, (slug, target, old, replacement) in enumerate(cards_to_fix):
            fix = dict(sample, id=slug, edition='002', old=old, replacement=replacement, target=target,
                       issue=20001, written=f'2026-12-30T00:1{i+1}:00Z')
            (self.folder/(slug+'.json')).write_bytes(encode(fix))
        record = dict(sample, id='earlier', old='C11', target='edition.json#/comparisons/0/observation')
        (self.root/'journal/001/cards/earlier.json').write_bytes(encode(record))
        site = journal.read(self.root)
        output = checks.build(self.root, site, sample=True)
        data = output['editions/002/index.html']
        for start, destination in [(b'sample-experiment', b'first'), (b'first', b'second'),
                                   (b'first', b'sample-experiment'), (b'second', b'first')]:
            article = data.split(b'id="card-'+start+b'"')[1].split(b'</article>')[0]
            self.assertIn(b'href="#card-'+destination+b'"', article)
        labs = output['experiments/index.html']
        self.assertIn(b'001/#card-earlier', labs)
        self.assertIn(b'002/#card-first', labs)
        catalogue = decode(output['journal.json'])
        self.assertTrue(catalogue['notice'].endswith('/NOTICE.md'))
        self.assertIn(target, [r['target'] for r in catalogue['editions'][1]['cards']])
        checks.links(self.root, checks.public(site, output))

    def test_chain_and_followup(self):
        follow = self.folder/'sample-follow-up.json'
        practice.complete(self.root, follow, issue=90000)
        with self.assertRaisesRegex(ValueError, 'absent'):
            journal.read(self.root)
        practice.complete(self.root, follow, issue=408, previous='002')
        with self.assertRaisesRegex(ValueError, 'earlier edition'):
            journal.read(self.root)
        edition = self.folder.parent/'edition.json'
        practice.complete(self.root, edition, previous='000')
        with self.assertRaisesRegex(ValueError, 'chain'):
            journal.read(self.root)
        practice.complete(self.root, edition, previous='001', releases={'0.5.5': 'Duplicate'})
        with self.assertRaisesRegex(ValueError, 'stable releases'):
            journal.read(self.root)
        (self.folder.parent/'snapshot.json').write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            journal.read(self.root)

    def test_public_inputs(self):
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            decode(b'{"x":0,"x":1}')
        path = self.folder/'extra.html'
        path.write_text('untracked', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'unknown journal file'):
            journal.read(self.root)
        path.unlink()
        try:
            path.symlink_to(self.card)
        except OSError as error:
            if os.name == 'nt' and getattr(error, 'winerror', None) == 1314:
                self.skipTest('Windows requires permission to create symbolic links')
            raise
        with self.assertRaisesRegex(ValueError, 'symlink'):
            journal.read(self.root)

    def test_exclusive_create_without_hardlinks(self):
        file = self.root/'note'
        with patch.object(os, 'link', side_effect=OSError(errno.ENOTSUP, 'not supported')):
            write(file, b'first')
            with self.assertRaises(FileExistsError):
                write(file, b'second')
        self.assertEqual(file.read_bytes(), b'first')
        with patch.object(os, 'link', side_effect=OSError(errno.EACCES, 'unsupported')):
            write(self.root/'mounted', b'new file')
        self.assertEqual((self.root/'mounted').read_bytes(), b'new file')

    def test_edition_one_is_locked(self):
        path = self.root/'index.html'
        manifest = self.root/'checksums.txt'
        old = sha(path.read_bytes())
        path.write_bytes(path.read_bytes()+b' ')
        manifest.write_text(manifest.read_text('utf-8').replace(old, sha(path.read_bytes())), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, '001 overlay'):
            journal.read(self.root)


class Standalone(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        copy_kit(self.root)
        self.git('init', '-q')
        self.run_cli('build')
        self.publish_fixture()

    def git(self, *args):
        return checks.git(self.root, '-c', 'user.name=Local test', '-c', 'user.email=test@example.org',
                          '-c', 'commit.gpgsign=false', '-c', 'core.hooksPath=/dev/null', *args)

    def publish_fixture(self):
        names = checks.entries(self.git('ls-files', '-z', '--cached', '--others', '--exclude-standard'))
        self.git('add', '--', *names)
        self.git('commit', '-qm', 'Temporary test snapshot', '--', *names)

    def run_cli(self, *args, error=None):
        result = subprocess.run([sys.executable, '-B', 'motion.py', *args], cwd=self.root, text=True,
                                capture_output=True, timeout=30)
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_scope_and_modes(self):
        if os.name != 'nt' and self.git('config', '--bool', 'core.fileMode').strip() == b'true':
            (self.root/'motion.py').chmod(0o755)
            self.run_cli('check', '--base', 'HEAD', error='executable file')
            self.git('config', 'core.fileMode', 'false')
            self.run_cli('check', '--base', 'HEAD')
            (self.root/'motion.py').chmod(0o644)
            self.git('config', 'core.fileMode', 'true')
        self.git('update-index', '--chmod=+x', '--', 'motion.py')
        self.run_cli('check', '--base', 'HEAD', error='non-executable Git file')
        self.git('update-index', '--chmod=-x', '--', 'motion.py')
        story = 'journal/001/cards/tip.json'
        self.run_cli('add', 'story', '001', 'tip')
        for host in ('example.com', 'www.example.org', 'NOT.REAL.TEST', 'example.net'):
            practice.complete(self.root, story, title='Tip', text='Check the primary report',
                              sources=[dict(label='Replace me', url='https://'+host+'/')])
            self.run_cli('build')
            self.run_cli('check', '--base', 'HEAD', error='reserved citation')
        with (self.root/'big').open('wb') as handle:
            handle.truncate(24_000_001)
        with self.assertRaisesRegex(ValueError, 'over 24 MB'):
            checks.contribution_size(self.root, ['big'])
        names = ['journal/002/edition.json', 'journal/003/edition.json']
        for filename in names:
            write(self.root/filename, b'{}')
        with self.assertRaisesRegex(ValueError, 'only one edition'):
            checks.contribution_size(self.root, names)

    def test_workflow_history(self):
        # Execute the workflow's Python body with isolated Git fixtures, not a second implementation.
        workflow = (ROOT/'.github/workflows/journal.yml').read_text('utf-8')
        script = workflow.split("python3 -I - <<'PY'\n", 1)[1].split('\n          PY\n', 1)[0]
        code = textwrap.dedent(script)
        self.git('fetch', '-q', '--no-tags', '--no-recurse-submodules', str(ROOT), frozen.ORIGINAL)
        self.run_cli('check', '--base', frozen.ORIGINAL, error='Fetch and integrate')  # unrelated test history

        def revision():
            return self.git('rev-parse', 'HEAD').decode().strip()

        # Keep a stale event SHA throughout. Only the merge's first parent contains interim records.
        original_base = revision()
        self.assertIn('motion.py check --base HEAD^1', workflow)
        self.assertNotIn('pull_request.base.sha', workflow)

        def run(base, success, message):
            tip = revision()
            merge = self.git('commit-tree', 'HEAD^{tree}', '-p', base, '-p', tip, '-m', 'Test merge')
            self.git('checkout', '-q', '--detach', merge.decode().strip())
            result = subprocess.run([sys.executable, '-I', '-'], input=code, cwd=self.root, timeout=30,
                                    env=dict(os.environ, BASE=original_base), capture_output=True, text=True)
            self.git('checkout', '-q', '--detach', tip)
            self.assertEqual(result.returncode == 0, success, result.stderr)
            self.assertIn(message, result.stdout + result.stderr)

        base = original_base
        card = self.root/'journal/001/cards/tip.json'
        write(card, b'{}')
        self.publish_fixture()
        run(base, True, 'Published paths checked')
        published = revision()
        write(self.root/'journal/001/cards/second.json', b'{}')
        self.publish_fixture()
        run(published, True, 'Published paths checked')
        published = revision()
        write(self.root/'README.md', b'other')
        self.publish_fixture()
        run(base, False, 'Keep contributions separate')
        card.write_bytes(b'changed')
        self.publish_fixture()
        run(published, False, '--diff-filter=a')
        card.unlink()
        self.publish_fixture()
        run(published, False, '--diff-filter=a')
        published = revision()
        (self.root/'lab.html').write_bytes(b'changed')
        self.publish_fixture()
        run(published, False, 'Published edition changed')

    def test_edition_by_public_commands(self):
        self.assertIn('No checkout changes', self.run_cli('rehearse'))
        self.assertFalse(self.git('status', '--porcelain'))
        self.run_cli('investigate', '408', 'six-or-seven')
        self.assertIn('issues/408', (self.root/'.local/six-or-seven.md').read_text('utf-8'))
        snap = practice.snapshot(frozen.baseline(self.root))
        current = snap['releases'].pop()
        write(self.root/'.local/no.json', encode(snap))
        self.run_cli('new', 'no', error='no new stable release')
        self.assertFalse((self.root/'journal').exists())
        snap['releases'].append(dict(current, tag='123.0.0', commit='ab'*20))
        write(self.root/'.local/demo.json', encode(snap))
        self.assertIn('123.0.0', self.run_cli('digest', 'demo', '--json'))
        self.run_cli('new', 'demo')
        self.run_cli('check', error='expected finished text')
        practice.complete(self.root, 'journal/002/edition.json', title='A rehearsal', introduction='Invented',
                          questions='What changed?', releases={'123.0.0': 'Example'})
        source = self.root/'.local/return.c'
        write(source, practice.SOURCE)
        self.run_cli('add', 'experiment', '002', 'a-return', '--source', str(source))
        self.run_cli('add', 'experiment', '002', 'a-return', '--source', str(source), error='already exists')
        cases = [dict(control=flag, tool='Fictional', toolSHA256='ac'*32, command='Example '+flag,
                      expected='3', observed=value) for flag, value in [('A', '3'), ('B', 'failure')]]
        common = dict(sources=[dict(label='Original', url='https://tryinget.github.io/ftlc-in-motion/lab.html#tail')], text='An example.')
        practice.complete(self.root, 'journal/002/cards/a-return.json', title='Test', observer='Guest',
                          observedAt=practice.STAMP, target='Sample', method='Two runs', limits='Practice',
                          cases=cases, **common)
        target = 'edition.json#/releases/0/summary'
        old = self.run_cli('quote', target).strip()
        self.run_cli('add', 'correction', '001', 'an-edit')
        practice.complete(self.root, 'journal/001/cards/an-edit.json', title='Example', target=target, old=old,
                          reason='Example reason', replacement='Example replacement', **common)
        self.run_cli('build')
        self.run_cli('check', '--base', 'HEAD')
        self.publish_fixture()
        self.run_cli('check', '--base', 'HEAD')
        practice.complete(self.root, 'journal/002/cards/a-return.json', title='Rewritten')
        self.run_cli('build')
        self.run_cli('check', '--base', 'HEAD', error='published sources changed')

    def test_simultaneous_contributions(self):
        common = dict(sources=[dict(label='Original', url='https://tryinget.github.io/ftlc-in-motion/lab.html#tail')], text='An example.')
        for name in ('first', 'second'):
            self.run_cli('add', 'story', '001', name)
            practice.complete(self.root, f'journal/001/cards/{name}.json', title='Story', **common)
            if name == 'second':
                self.run_cli('check', '--base', 'HEAD', error='stale')
            self.run_cli('build')
            self.run_cli('check', '--base', 'HEAD')
            if name == 'first':
                self.publish_fixture()
        (self.root/'motion.py').write_bytes((self.root/'motion.py').read_bytes()+b'\n')
        self.run_cli('check', '--base', 'HEAD', error='separate contributions')
