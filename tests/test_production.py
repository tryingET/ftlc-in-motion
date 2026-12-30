"""Readings, decisions, guest experiments and the extra house promise."""

import base64
import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from kit import cards, checks, collect, features, flow, history, journal, lift_records, practice, targets, watch
from kit.common import ROOT, changelog, encode, load, sha, write
from kit.display import release_notes_url


def trial(prior, tag='99.0.2', stamp='2026-12-30T00:15:00Z'):
    snap = copy.deepcopy(prior)
    snap.update(start=stamp, end=stamp)
    snap['releases'].append(dict(snap['releases'][-1], tag=tag, published=stamp,
                                 id=1 + max(x['id'] for x in snap['releases']), commit='ab'*20))
    return snap


class Window(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.site = practice.make(self.root, ROOT, pair=True)
        self.base = self.site.latest['snapshot']

    def test_two_releases_one_edition_three_clocks(self):
        self.assertEqual(list(self.site.editions), ['001', '002'])
        item = self.site.latest
        self.assertEqual(item['delta']['matched'], {'99.0.0': [20001], '99.0.1': []})
        self.assertEqual(flow.tally(self.base)[1][0]['under'], '99.0.0')
        earlier = self.site.intervals['002']['99.0.0']
        self.assertEqual(earlier['issues'][0]['state'], 'OPEN')
        self.assertGreater(self.base['issues'][0]['closed'], self.base['releases'][-1]['published'])
        report = watch.resume(self.site)
        self.assertEqual(report['releases'], ['99.0.0', '99.0.1'])
        row = next(r for r in report['reports'] if r['number'] == 20001)
        self.assertEqual([r['interim'] for r in row['readings']], [None, '99.0.0', None])
        self.assertEqual([r['state'] for r in row['readings']], ['not observed', 'OPEN', 'CLOSED'])
        self.assertEqual(row['readings'][-1]['namedReplies'], [{'id': 1234, 'tag': '99.0.0'}])
        self.assertTrue(report['corrections'][0]['target'].startswith('index.html#'))
        self.assertEqual(report['questions'][-1]['text'], item['questions'])
        self.assertTrue(all(c['edition'] == '002' for c in report['unnumbered']))
        outputs = checks.build(self.root, self.site, sample=True)
        self.assertIn(b'99.0.0.json', outputs['editions/002/index.html'])
        self.assertIn(b'2 releases covered', outputs['archive/index.html'])
        paths = checks.public(self.site, outputs)
        self.assertNotIn('kit/lifts.js', paths)
        self.assertNotIn('kit/media/wrong-floor.mp4', paths)
        self.assertNotIn(b'<video', outputs['editions/002/index.html'])
        with self.assertRaisesRegex(ValueError, 'not a guest'):
            features.delivery(self.site, outputs, '002')

    def test_bad_windows_do_not_start_a_draft(self):
        mid = trial(self.base)
        final = trial(mid, '99.0.3', '2026-12-30T00:20:00Z')
        other = copy.deepcopy(mid)
        other['releases'][-1]['id'] += 2
        for sequence in ([mid, mid], [final], [self.base], [dict(mid, end=final['end'])], [other],
                         [dict(mid, start='2026-12-30T00:05:00Z')]):
            with self.subTest(tags=[s['releases'][-1]['tag'] for s in sequence]):
                with self.assertRaises(ValueError):
                    journal.new(self.root, self.site, final, readings=sequence)
                self.assertFalse((self.root/'journal/003').exists())

    def test_bad_windows_cannot_be_smuggled_in_with_a_new_digest(self):
        path = self.root/'journal/002/readings/99.0.0.json'
        data = load(path)
        data['end'] = self.base['releases'][-1]['published']
        path.write_bytes(encode(data))
        with self.assertRaisesRegex(ValueError, 'reading hash'):
            journal.read(self.root)
        info = self.root/'journal/002/edition.json'
        info.write_bytes(encode(dict(load(info), readings={'99.0.0': sha(path.read_bytes())})))
        with self.assertRaisesRegex(ValueError, 'intervening time'):
            journal.read(self.root)
        info.write_bytes(encode(dict(load(info), readings={'99.0.1': sha(path.read_bytes())})))
        with self.assertRaisesRegex(ValueError, 'before the last'):
            journal.read(self.root)

    def test_offline_cli_pair_and_repeated_source(self):
        def cli(*args):
            return subprocess.check_output([sys.executable, '-B', 'motion.py', *args], cwd=self.root, text=True)

        shutil.copyfile(ROOT/'motion.py', self.root/'motion.py')
        for module in (ROOT/'kit').glob('*.py'):
            shutil.copyfile(module, self.root/'kit'/module.name)
        self.assertIn('Two fictional releases', cli('rehearse', '--pair'))
        earlier = trial(self.base)
        later = trial(earlier, '99.0.3', '2026-12-30T00:20:00Z')
        for name, snap in [('early', earlier), ('late', later)]:
            write(self.root/f'.local/{name}.json', encode(snap))
        self.assertEqual(json.loads(cli('watch', 'late', '--json'))['comparedWith'], '002')
        self.assertIn('bend-dispatch', cli('digest', 'late'))
        self.assertIn('003', cli('new', 'late', '--reading', 'early'))
        mid = self.root/'journal/003/readings/99.0.2.json'
        self.assertEqual(load(mid), earlier)
        item = load(self.root/'journal/003/edition.json')
        self.assertEqual(item['readings']['99.0.2'], sha(mid.read_bytes()))
        source = self.root/'.local/part.c'
        header = source.with_name('defs.h')
        write(source, practice.SOURCE)
        write(header, b'#define COUNT 3\r\n')
        cli('add', 'experiment', '003', 'tiny', '--source', str(source), '--source', str(header))
        draft = load(self.root/'journal/003/cards/tiny.json')
        self.assertEqual(draft['files'], {'part.c': sha(practice.SOURCE), 'defs.h': sha(b'#define COUNT 3\n')})
        self.assertNotIn('sourceSHA256', draft)

    def test_watch_does_not_depend_on_motion_or_on_current_login(self):
        earlier = self.site.latest['snapshot']
        issue = earlier['issues'][0]
        # A previously uncited report and an unrelated login that happens to match the publisher's name.
        for n, user, name in [(19997, watch.PUBLISHER, 'former'), (19998, 77, 'tryingET'), (19999, 78, 'other')]:
            earlier['issues'].append(dict(issue, number=n, id=n, account=user, login=name, count=int(n == 19999)))
        earlier['comments'].append(dict(earlier['comments'][0], id=9999, number=19999, account=watch.PUBLISHER,
                                        login='former', prefix=None))
        following = trial(earlier)
        following['comments'].pop()
        following['issues'].pop()
        report = watch.resume(self.site, following)
        table = {r['number']: r for r in report['reports']}
        self.assertEqual(report['comparedWith'], '002')
        self.assertTrue(table[19997]['readings'][-1]['publisherFiled'])
        self.assertNotIn(19998, table)
        self.assertEqual(table[19999]['readings'][-2]['publisherComments'], [9999])
        self.assertEqual(table[19999]['readings'][-1]['state'], 'not observed')
        self.assertFalse(table[19997]['differences'])
        self.assertEqual(table[408]['readings'][-1]['state'], 'not observed')
        self.assertEqual(table[605]['readings'][0]['publisherFiled'], None)
        self.assertEqual({408, 605}, {n for x in report['decisions'] if x['key'].startswith('bend-') for n in x['issues']})
        self.assertTrue(all(d['reopen'] for d in report['decisions']))
        for n in (246, 681, 259):
            self.assertIn('live.json', [r['source'] for r in table[n]['records']])

    def test_name_does_not_select_a_film(self):
        path = self.root/'journal/002/edition.json'
        data = load(path)
        for key in ('wrong-floor', 'some-module'):
            path.write_bytes(encode(dict(data, feature=key)))
            with self.assertRaises(ValueError):
                journal.read(self.root)
        path.write_bytes(encode(dict(data, title='Right step, wrong floor')))
        self.assertIsNone(features.selected(journal.read(self.root).latest))
        write(self.root/'journal/002/checks.json', b'{}')
        with self.assertRaisesRegex(ValueError, 'unused'):
            journal.read(self.root)


class Notes(unittest.TestCase):
    def test_collection_and_render_agree_even_at_double_digits(self):
        for tag, path in [('0.5.7', 'docs/changes.md'), ('0.5.8', 'docs/changes/v0.5.8.md'),
                          ('0.5.10', 'docs/changes/v0.5.10.md'), ('0.10.0', 'docs/changes/v0.10.0.md')]:
            raw = f'## {tag} (2026-12-30)\n\n- Text\n'.encode()
            routes = []

            def get(endpoint, query):
                routes.append((endpoint, query))
                if endpoint.startswith('commits/'):
                    return {'sha': '12'*20}, None
                return {'encoding': 'base64', 'content': base64.b64encode(raw).decode()}, None

            row = dict(tag=tag)
            self.assertEqual(collect.section(get, row), raw.decode())
            self.assertEqual(routes, [('commits/'+tag, {}), ('contents/'+path, {'ref': '12'*20})])
            self.assertEqual(changelog(tag), path)
            self.assertTrue(release_notes_url(row).endswith('/'+path+'#L1-L3'))
            self.assertEqual(row['notes']['sha256'], sha(raw))
        with self.assertRaises(ValueError):
            changelog('v0.5.8')


class ProgramBundle(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.site = practice.make(self.root, ROOT)
        self.unit = self.root/'part.cpp'
        self.header = self.root/'def.h'
        self.other = self.root/'more.h'
        write(self.unit, b'#include "def.h"\nint main(){return N;}\n')
        write(self.header, b'#define N 3\n')
        write(self.other, b'// example\n')
        self.where = 'journal/002/cards/both/def.h'

    def add(self, sources):
        return cards.add(self.root, self.site.editions, 'experiment', '002', 'both', sources)

    def complete(self):
        path = self.add([self.unit, self.header])
        demo = load(self.root/'journal/002/cards/sample-experiment.json')
        for key in ('id', 'sourceSHA256'):
            demo.pop(key)
        practice.complete(self.root, path, **demo)
        return journal.read(self.root)

    def test_components_and_collisions(self):
        for inputs in ([self.header], [self.header, self.other], [self.unit]*2,
                       [self.unit, self.root/'absent.h'], [self.unit, self.root/'Bad.H'], []):
            with self.assertRaises((ValueError, FileNotFoundError)):
                self.add(inputs)
            self.assertFalse((self.root/self.where).parent.exists())
        site = self.complete()
        self.assertEqual(len(site.sources), len(self.site.sources)+3)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            self.add([self.unit, self.header])
        header = self.root/self.where
        header.write_bytes(b'#define N 4\n')
        with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
            journal.read(self.root)
        header.write_bytes(self.header.read_bytes())
        write(header.parent/'orphan.h', b'// not in bundle\n')
        with self.assertRaisesRegex(ValueError, 'unused'):
            journal.read(self.root)

    def test_header_correction_keeps_original_and_links_to_owning_article(self):
        site = self.complete()
        target = self.where+'#L1'
        self.assertEqual(targets.resolve(self.root, target, site.originals, site.sources), '#define N 3')
        card = load(self.root/'journal/001/cards/sample-correction.json')
        card.update(edition='002', id='clarify', written='2026-12-30T00:15:00Z', target=target,
                    old='#define N 3', replacement='#define N 4')
        write(self.root/'journal/002/cards/clarify.json', encode(card))
        site = journal.read(self.root)
        output = checks.build(self.root, site, sample=True)
        checks.links(self.root, checks.public(site, output))
        doc = output['editions/002/index.html'].decode()
        self.assertIn('href="#card-both">the original card', doc)
        self.assertIn('href="#card-clarify"', doc.split('id="card-both"')[1].split('</article>')[0])
        self.assertIn('Inspect the source: def.h', doc)
        self.assertIn('Inspect the source: part.cpp', doc)
        self.assertEqual((self.root/self.where).read_bytes(), self.header.read_bytes())


class Production(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.site = journal.read(ROOT)
        cls.feature = features.FEATURES['wrong-floor']

    def test_decisions_require_a_reason_and_pointer(self):
        policy = self.feature.decisions
        item = {'cards': [{'id': key} for ids in self.feature.desks.values() for key in ids],
                'releases': {'0.5.7': '', '0.5.8': 'flat_set'}}
        watch.desk_log(item, policy)
        missing = dict(policy)
        del missing['bend-dispatch']
        for bad in [missing, dict(policy, previous=('investigated', 'nonexistent', 'Not tested')),
                    dict(policy, library=('investigated', '/releases/0.5.9', 'Not in this edition')),
                    dict(policy, live=('held', None, '')), dict(policy, live=('fixed', None, 'OK'))]:
            with self.assertRaises(ValueError):
                watch.desk_log(item, bad)

    def test_inactive_assets_and_snapshot_selection(self):
        feature = self.feature
        item = {'number': '003', 'snapshotSHA256': feature.snapshot}
        with self.assertRaisesRegex(ValueError, 'without a feature'):
            features.verify(self.site, item)
        before = journal.Journal({}, {}, {n: i for n, i in self.site.editions.items() if n < '003'})
        self.assertTrue(features.active_paths(before).isdisjoint(feature.paths()))
        self.assertNotIn('kit/media/wrong-floor.mp4', checks.public(before, {}))
        item.update(feature='wrong-floor', snapshotSHA256='ac'*32, previous='002')
        with self.assertRaisesRegex(ValueError, 'original readings'):
            features.verify(before, item)

    def test_guest_after_house_is_not_a_production(self):
        # Includes real 003 once its separate contribution lands. No film guessed for a similar draft.
        site = copy.copy(self.site)
        site.editions = {n: i for n, i in self.site.editions.items() if n <= '003'}
        site.editions['004'] = {'number': '004', 'title': 'Right step, wrong floor'}
        self.assertIsNone(features.selected(site.latest))
        for n in ('003', '004'):
            with self.assertRaisesRegex(ValueError, 'not a guest'):
                features.delivery(site, {}, n)

    def test_feature_evidence_and_reader(self):
        item = self.site.editions.get('003')
        if not item or item.get('feature') != 'wrong-floor':
            self.assertNotIn('journal/003/checks.json', self.site.sources)
            return  # kit-only tree or an unrelated guest
        outputs = checks.render(ROOT, self.site)
        chosen = copy.copy(self.site)
        chosen.editions = {n: i for n, i in chosen.editions.items() if n <= '003'}
        chosen.intervals = {k: v for k, v in chosen.intervals.items() if k <= '003'}
        features.delivery(chosen, outputs, '003')
        view = watch.resume(chosen)
        rows = {r['number']: r for r in view['reports']}
        self.assertEqual(view['releases'], ['0.5.7', '0.5.8'])
        self.assertEqual(view['comparedWith'], '002')
        self.assertEqual([x['interim'] for x in rows[605]['readings']], [None, None, '0.5.7', None])
        self.assertEqual([x['state'] for x in rows[605]['readings']], ['CLOSED']*4)
        self.assertEqual([x['state'] for x in rows[408]['readings']], ['OPEN']*4)
        self.assertEqual(rows[408]['differences'], [])
        self.assertEqual(rows[605]['differences'], [])
        for n, ident in ((410, 8224487555), (1385, 8224612674)):
            self.assertIn(ident, rows[n]['readings'][-1]['publisherComments'])
        pointer = next(x for x in view['decisions'] if x['key'] == 'library')['assessments'][-1]['source']
        self.assertEqual(pointer, 'journal/003/edition.json#/releases/0.5.8')
        self.assertIn('flat_set', targets.resolve(ROOT, pointer, chosen.originals, chosen.sources))
        for n, target in [(32, 'journey-32'), (410, 'card-packet')]:
            previous = outputs['editions/002/index.html'].decode()
            self.assertIn(f'href="../003/#{target}"', previous)
            thread = outputs['experiments/index.html'].decode().split(f'id="issue-{n}"')[1].split('</article>')[0]
            self.assertEqual(thread.count(f'href="../editions/003/#{target}"'), 1)
        self.assertTrue(any(r['source'] == 'journal/003/edition.json#/questions' for r in rows[32]['records']))
        people = outputs['people/index.html'].decode()
        html = outputs['editions/003/index.html'].decode()
        for n in (32, 408, 410, 456, 605):
            record = html.split(f'id="report-{n}"')[1].split('</span>')[0]
            self.assertIn(f'href="#journey-{n}"', record)
            journey = html.split(f'id="journey-{n}"')[1].split('</li>')[0]
            self.assertIn(f'href="#report-{n}"', journey)
            self.assertIn(f'href="../editions/003/#journey-{n}"', people)
        archive = outputs['archive/index.html'].decode().split('id="edition-003"')[1].split('</article>')[0]
        self.assertIn('53.5 s', archive)
        self.assertIn('003/#journeys', archive)
        self.assertIn('packet.cpp', view['questions'][-2]['text'])
        self.assertIn('lambda', view['questions'][-1]['text'])
        for name in ('bend-process', 'bend-dispatch'):
            note = next(x for x in view['decisions'] if x['key'] == name)['assessments'][-1]
            self.assertEqual(note['status'], 'investigated')
            self.assertIn(note['source'], chosen.sources)
        self.assertTrue(self.feature.paths() <= checks.public(chosen, outputs))
        records = {c['id']: c for c in item['cards']}
        self.assertEqual([len(records[k]['cases']) for k in ('steps', 'packet')], [60, 32])
        self.assertEqual(records['packet']['sourceSHA256'], load(ROOT/'journal/002/cards/packet.json')['sourceSHA256'])
        doc = 'editions/003/index.html'
        for marker in (b'href="#journey-456"', b'id="quiet"', b'id="questions"', b'id="episode"', b'kit/lifts.js', b'kit/media/wrong-floor.vtt',
                       b'journal/003/checks.json', b'id="board"', b'id="journeys"', b'id="card-packet"'):
            altered = {**outputs, doc: outputs[doc].replace(marker, b'gone')}
            with self.subTest(marker=marker), self.assertRaises(ValueError):
                features.delivery(chosen, altered, '003')
        with self.assertRaisesRegex(ValueError, 'archive poster'):
            features.delivery(chosen, {**outputs, 'archive/index.html': b''}, '003')
        altered = copy.copy(chosen)
        altered.sources = {k: v for k, v in chosen.sources.items() if k != 'journal/003/checks.json'}
        with self.assertRaisesRegex(ValueError, 'supporting records'):
            features.verify(altered, item)
        for action in ('card', 'cases', 'files', 'readings'):
            changed = copy.deepcopy(item)
            card = next(c for c in changed['cards'] if c['id'] == 'steps')
            if action == 'card':
                changed['cards'].remove(card)
            elif action == 'cases':
                card['cases'][0]['observed'] += ' changed'
            elif action == 'files':
                card['programs'].popitem()
            else:
                changed.pop('readings')
            with self.subTest(action=action), self.assertRaises(ValueError):
                features.verify(chosen, changed)

    def test_supporting_rights_are_explicit(self):
        notice = (ROOT / 'NOTICE.md').read_text()
        self.assertIn('kit/media/wrong-floor.mp4', notice)
        self.assertIn('No separate license grant for the film, captions or still.', notice)
        self.assertIn('Kitten TTS2 Mini', notice)
        self.assertNotIn('Private preview only', notice)

    def test_joined_observations(self):
        item = self.site.editions.get('003')
        if features.selected(item) is not self.feature:
            return  # kit-only tree or an unrelated guest
        data = load(ROOT / 'journal/003/checks.json')
        table = lift_records.observations(self.site, item, data)
        self.assertEqual(table['closing'], (160, 78, 23))
        self.assertEqual(table['tank'], ('0n', '0', '0'))
        self.assertEqual(table['strict'], ('true', 'false', 'false'))
        self.assertEqual(table['falsy'], ('true',) * 3)
        self.assertEqual(table['is_null'], ('accepted', 'TypeError', 'TypeError'))
        self.assertEqual(table['echo'], ('7n',) * 3)
        self.assertEqual(table['direct'], ('direct 42',) * 4)
        self.assertEqual(table['lookup'], ('open failed',) * 2 + ('lookup 42',) * 2)
        self.assertEqual(table['missing'], ('open failed',) * 2 + ('missing symbol',) * 2)
        self.assertEqual(lift_records.wasm(data['wasm32-wasi']['rows'][::-1])['tank'], table['tank'])
        missing = copy.deepcopy(data)
        missing['noteCitations']['0.5.7']['numbers'].pop()
        with self.assertRaisesRegex(ValueError, 'notes'):
            lift_records.observations(self.site, item, missing)
        for slug in ('packet', 'steps'):
            altered = dict(item, cards=copy.deepcopy(item['cards']))
            card = next(c for c in altered['cards'] if c['id'] == slug)
            card['observedAt'] = data['sweeps'][0]['native']['end']
            with self.assertRaisesRegex(ValueError, slug):
                lift_records.observations(self.site, altered, data)
        for tool in ('gcc', '0.5.7'):
            altered = copy.deepcopy(data['native'])
            next(r for r in altered if r['program'] == 'load' and r['tool'] == tool and
                 r['mode'] == 'plain')['runs'][0]['stdout'] = 'another result'
            with self.assertRaisesRegex(ValueError, 'unmerge'):
                lift_records.loader(altered)
        middle = self.site.intervals['003']['0.5.7']
        earlier = self.site.editions['002']['snapshot']
        restored = next(r for r in earlier['comments'] if r['id'] == 8159416951)
        now = item['snapshot']
        with self.assertRaisesRegex(ValueError, 'unobserved'):
            lift_records.sensitivity(earlier, middle, dict(now, comments=now['comments'] + [restored]))
        # Never turn the counterfactual into tracker history.
        self.assertNotIn(8159416951, {c['id'] for c in now['comments']})

    def test_scope_of_counter_and_bend_controls(self):
        if features.selected(self.site.editions.get('003')) is not self.feature:
            return
        data = load(ROOT / 'journal/003/checks.json')
        rows = [r for r in data['native'] if r['program'] == 'counters']
        self.assertEqual(len(rows), 160)
        self.assertEqual(len(data['coldCounterOutputs']['rows']), 120)
        for tool in ('0.5.6', '0.5.7', '0.5.8'):
            for case in (6, 8):
                r, = [r for r in rows if r['tool'] == tool and r['case'] == case and
                      r['opt'] == 0 and r['mode'] == 'plain']
                self.assertEqual(r['runs'][0]['stdout'], '1 1 2 2\n' if (tool, case) == ('0.5.6', 6) else '1 2 2 4\n')
        callback, = [p for p in data['generatedC'] if p['fixture'] == 'io/foreign_runtime_apply']
        self.assertEqual(len(callback['rows']), 16)
        for r in callback['rows']:
            self.assertEqual(r['musttailWarnings'], 18 if r['switch'] == 0 and r['tool'] != 'clang' else 0)
            self.assertEqual((r['exit'], r['stdoutSHA256']), (0, sha(b'42\n')))
