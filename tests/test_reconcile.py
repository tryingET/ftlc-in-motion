"""Purely synthetic inputs, apart from the local published inventory."""

import hashlib
import re
import subprocess
import sys
import unittest

from kit import checks, history, reconcile as r
from kit.common import ROOT, sha

A, B, C = [f'2025-01-0{x}T00:00:00Z' for x in (1, 2, 3)]
TITLE = '## 1.0.1 (2025-01-02)'
TEXT = TITLE + '\n\n- One #7 (#7, #8).\n- No number.\n\n'


def fixture(body=TEXT, raw=None):
    if raw is None:
        raw = body.encode()
    entry = dict(tag='1.0.1', published=B, id=22, commit='a'*40)
    release = dict(entry, notes=dict(first=1, last=body.count('\n'), sha256=sha(body.encode())))
    blob = hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw, usedforsecurity=False).hexdigest()
    return release, dict(entry, observed=C, sha256=sha(raw), blob=blob), raw


def issue(n, state='OPEN', count=0, **extra):
    data = dict(id=n*100, number=n, created=A, updated=B, state=state, closed=None,
                count=count, reason=None, bodySHA256='a'*64, account=12, login='writer')
    if state == 'CLOSED':
        data.update(closed=B, reason='completed')
    return dict(data, **extra)


def reply(n, ident, version='1.0.1'):
    return dict(id=ident, number=n, created=B, updated=B, bodySHA256='f'*64,
                prefix='Fixed in '+version+'.', **history.MAINTAINER)


def sample():
    release, pin, raw = fixture()
    prior = dict(release, tag='1.0.0', id=21, published=A, notes=None)
    before = dict(schema=history.POLICY, maintainer=history.MAINTAINER, releases=[prior],
                  start=A, end=B, comments=[], issues=[issue(7), issue(8), issue(9, 'CLOSED')])
    current = dict(before, start=B, end=C, releases=[prior, release],
                   issues=[issue(7, 'CLOSED', 2, reason='not_planned'), issue(8, count=1),
                           issue(10, 'CLOSED', 1)],
                   comments=[reply(7, 1), reply(7, 2), reply(8, 3), reply(10, 4)])
    return before, current, pin, raw


class Notes(unittest.TestCase):
    def test_bytes(self):
        for raw in (TEXT.encode(), TEXT.replace('\n', '\r\n').encode(), TEXT[:-1].encode()):
            canonical = TEXT[:-1] if raw == TEXT[:-1].encode() else TEXT
            lines = r.verify_source(*fixture(canonical, raw))
            self.assertEqual(lines, [(3, '- One #7 (#7, #8).'), (4, '- No number.')])
        no_lf = TEXT.rstrip('\n')
        self.assertEqual(len(r.verify_source(*fixture(no_lf+'\n', no_lf.encode()))), 2)
        self.assertEqual(len(r.verify_source(*fixture(TEXT, (TEXT+'## 1.0.0 (2025-01-01)\n').encode()))), 2)

    def test_bad_source(self):
        for suffix in ('<!--\n', TITLE+'\n', '## 1.0.1 (2025-01-01)\n', '   ~~~\n',
                       '## title\n', '## 2.0.0 (2025-02-30)\n', '```c\n', '\rX\n', '\ufeff'+TITLE, '\u2028'+TITLE):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                r.verify_source(*fixture(TEXT+suffix))
        release, pin, raw = fixture()
        for field in pin:
            with self.subTest(field=field), self.assertRaises(ValueError):
                r.verify_source(release, dict(pin, **{field: 'wrong'}), raw)
        for bad in (dict(first=2), dict(last=3), dict(sha256='c'*64)):
            with self.assertRaises(ValueError):
                r.verify_source(dict(release, notes=dict(release['notes'], **bad)), pin, raw)
        with self.assertRaises(ValueError):
            r.verify_source(release, dict(pin, observed=A), raw)

    def test_lexical_edges(self):
        for control in ('\x0b', '\x0c', '\x85'):
            with self.assertRaisesRegex(ValueError, 'plain text'):
                r.verify_source(*fixture(TEXT+'## 1.0.0 (2025-01-01)\n'+control+'\n'))
        with self.assertRaisesRegex(ValueError, 'complex list'):
            r.index_notes([(2, r'- \`#7\`')], {7}, 's')
        with self.assertRaisesRegex(ValueError, 'no bullets'):
            r.index_notes([], {}, 's')
        self.assertEqual(list(r.candidates('- #0', {}, {}))[0]['kind'], 'nonlocal-or-unclear')

    def test_typing(self):
        line = '- Text #7 and org/project#7, `#7`, #8, #900 and #1606. Also #007.'
        notes, refs = r.index_notes([(2, line), (3, '- More #7.'), (4, '- Other.')], {7, 8}, 's')
        self.assertEqual(refs, {7: [1, 2], 8: [1]})
        # Neither an absent PR nor an absent issue can be promoted from its number.
        self.assertEqual(notes['dispositions'], {'issue-candidate': 3, 'code': 1,
                                               'nonlocal-or-unclear': 2, 'untyped': 2})
        self.assertEqual(notes['noLiteral'], [3])
        self.assertEqual(notes['bullets'][2]['key'], ['s', 3, sha(b'Other.')])
        self.assertEqual(notes['bullets'][0]['occurrences'][0]['column'], 8)
        for line in ['  continuation', '- `#9', '- ``#3``', '- ', '- \u200b#7']:
            with self.assertRaises(ValueError):
                r.index_notes([(1, line)], {}, 's')


class Comparison(unittest.TestCase):
    def test_partition(self):
        data = r.compare(*sample())
        self.assertEqual(data['intersection'], [7])
        self.assertEqual(data['candidatesWithoutMatch'], [8])
        self.assertEqual(data['matchesWithoutCandidate'], [10])
        self.assertEqual(data['rows'][0]['ordinals'], [1, 1])
        self.assertEqual(data['rows'][0]['reason'], 'not_planned')
        self.assertEqual(data['editionDelta']['openWithReply'], [8])
        self.assertEqual(data['runtime'], 'NOT RUN')
        self.assertEqual(data['population']['groups'], {'OPEN->CLOSED': [7], 'OPEN->OPEN': [8],
                         'CLOSED->missing': [9], 'NOT PREVIOUSLY SEEN->CLOSED': [10]})

    def test_absence_is_not_a_verdict(self):
        prior, current, pin, raw = sample()
        prior['comments'] = [reply(9, 123, '1.0.0')]
        prior['issues'][-1]['count'] = 1
        current['issues'].extend([issue(11, 'CLOSED', created=C, updated=C, closed=C),
                                  issue(12, created=C, updated=C)])
        data = r.compare(prior, current, pin, raw)
        self.assertEqual(data['noLongerObserved'], {'issues': [9], 'comments': [123]})
        groups = data['population']['groups']
        self.assertEqual(groups['FILED->CLOSED'], [11])
        self.assertEqual(groups['FILED->OPEN'], [12])
        self.assertEqual(data['rows'][0]['namedReplies'][0]['created'], B)
        self.assertEqual(data['rows'][0]['namedReplies'][0]['bodySHA256'], 'f'*64)
        self.assertEqual(data['priorTagComparison']['before']['matched']['1.0.0'], [9])
        self.assertEqual(data['priorTagComparison']['after']['matched']['1.0.0'], [])

    def test_equal_totals_different_members(self):
        prior, current, pin, raw = sample()
        # Two cited, two filed under the prior tag and open now. Not the same two.
        for snap in prior, current:
            for i in snap['issues'][:2]:
                i['created'] = '2024-12-31T23:59:59Z'
        current['issues'].extend([issue(11), issue(12), issue(13, created=B), issue(14, 'CLOSED')])
        current['comments'][2] = reply(8, 3, '1.0.0')
        data = r.compare(prior, current, pin, raw)
        self.assertEqual(data['cohorts'], dict(preceding='1.0.0', precedingOpen=[11, 12], both=[],
                         onlyCited=[7, 8], onlyPrecedingOpen=[11, 12], filed=[13],
                         chartByReply=[7, 10], chartByClosingTime=[14],
                         ids={str(i): i*100 for i in [7, 8, 10, 11, 12, 13, 14]}))
        self.assertEqual([(i['tag'], i['id']) for i in data['rows'][1]['namedReplies']], [('1.0.0', 3)])
        self.assertNotIn(8, data['editionDelta']['openWithReply'])
        for snap in prior, current:
            snap['issues'][1]['created'] = A
        changed = r.compare(prior, current, pin, raw)['cohorts']
        self.assertEqual(changed['both'], [8])
        self.assertEqual(changed['onlyCited'], [7])
        self.assertEqual(changed['onlyPrecedingOpen'], [11, 12])

    def test_chart_and_edition_use_different_tag_sets(self):
        prior, current, pin, raw = sample()
        current['comments'][1] = reply(7, 2, '1.0.0')
        data = r.compare(prior, current, pin, raw)
        self.assertEqual(data['editionDelta']['matched']['1.0.1'], [7, 10])
        self.assertEqual(data['cohorts']['chartByReply'], [10])
        self.assertEqual(data['cohorts']['chartByClosingTime'], [7])

    def test_empty_preceding_release(self):
        prior, current, pin, raw = sample()
        middle = dict(current['releases'][-1], tag='1.0.9', id=23,
                      published='2025-01-01T12:00:00Z')
        current['releases'].insert(1, middle)
        earlier = r.compare(prior, current, pin, raw)['cohorts']
        self.assertEqual(earlier['preceding'], '1.0.9')
        self.assertEqual(earlier['precedingOpen'], [])
        self.assertEqual(earlier['onlyCited'], [7, 8])

    def test_previously_known_missing_is_not_a_new_candidate(self):
        prior, current, _, _ = sample()
        rel, pin, raw = fixture(TITLE+'\n- Missing #9; unknown #999.\n')
        current['releases'][-1] = rel
        data = r.compare(prior, current, pin, raw)
        self.assertEqual(data['notes']['dispositions'], {'previous-only': 1, 'untyped': 1})
        self.assertEqual(data['noLongerObserved']['issues'], [9])
        self.assertEqual(data['citedTransitions'], {})
        self.assertNotIn(9, [row['number'] for row in data['rows']])

    def test_unobserved_and_later_filings(self):
        prior, current, pin, raw = sample()
        prior['issues'] = prior['issues'][2:]
        current['issues'][1].update(created=C, updated=C)
        current['comments'][2].update(created=C, updated=C)
        data = r.compare(prior, current, pin, raw)
        self.assertEqual(data['citedTransitions'], {'NOT PREVIOUSLY SEEN->CLOSED': 1, 'FILED->OPEN': 1})
        self.assertEqual([x['before'] for x in data['rows'][:2]], ['NOT PREVIOUSLY SEEN', 'FILED'])
        self.assertFalse(data['rows'][1]['previousReasonRecorded'])
        self.assertIsNone(data['rows'][1]['previousReason'])

    def test_missing_and_recorded_reasons(self):
        prior, current, pin, raw = sample()
        prior['issues'].append(issue(13))
        prior['issues'][0]['reason'] = 'reopened'
        prior['issues'][1]['reason'] = 'reopened'
        current['issues'][1]['reason'] = 'reopened'
        data = r.compare(prior, current, pin, raw)
        self.assertEqual(data['population']['groups']['OPEN->missing'], [13])
        self.assertEqual([(x['previousReasonRecorded'], x['previousReason'], x['reason'])
                          for x in data['rows'][:2]], [(True, 'reopened', 'not_planned'),
                                                       (True, 'reopened', 'reopened')])
        row = r.compare(*sample())['rows'][1]
        self.assertTrue(row['previousReasonRecorded'])
        self.assertIsNone(row['previousReason'])

    def test_uncited_previous_window_reply(self):
        prior, current, pin, raw = sample()
        for snap in prior, current:
            snap['issues'].append(issue(11, count=1))
            snap['comments'].append(reply(11, 42, '1.0.0'))
        data = r.compare(prior, current, pin, raw)
        self.assertEqual(data['cohorts']['onlyPrecedingOpen'], [11])
        row = next(i for i in data['rows'] if i['number'] == 11)
        self.assertEqual(row['ordinals'], [])
        self.assertEqual(row['previousNamedReplies'], row['namedReplies'])
        self.assertEqual([(i['tag'], i['id']) for i in row['namedReplies']], [('1.0.0', 42)])
        self.assertFalse(row['matched'])
        self.assertEqual(sum(data['citedTransitions'].values()), 2)

    def test_different_number_same_id(self):
        prior, current, pin, raw = sample()
        current['issues'].append(issue(11, id=900))
        with self.assertRaisesRegex(ValueError, 'issues: identity drift'):
            r.compare(prior, current, pin, raw)

    def test_multiple_tags(self):
        prior, current, pin, raw = sample()
        current['releases'].append(dict(current['releases'][-1], tag='1.0.2', published=C, id=23))
        current['comments'][1] = reply(7, 2, '1.0.2')
        data = r.compare(prior, current, pin, raw)
        self.assertEqual(data['editionDelta']['ambiguous'], {'7': ['1.0.1', '1.0.2']})
        self.assertFalse(data['intersection'])
        self.assertEqual(data['editionDelta']['matched']['1.0.1'], [10])

    def test_edited_old_reply(self):
        prior, current, pin, raw = sample()
        prior['comments'] = [dict(reply(7, 1, '1.0.0'), bodySHA256='0'*64)]
        prior['issues'][0] = issue(7, 'CLOSED', 1)
        current['comments'][0]['updated'] = C
        current['comments'][1] = dict(reply(7, 2, '1.0.0'), updated=C)
        data = r.compare(prior, current, pin, raw)
        self.assertEqual(data['priorTagComparison']['before']['matched'], {'1.0.0': [7]})
        self.assertEqual(data['priorTagComparison']['after']['matched'], {'1.0.0': [7]})
        self.assertIn('bodySHA256 changed', data['editionDelta']['comments'][0]['changes'])
        self.assertIn('late evidence', str(data['editionDelta']['comments'][1]['changes']))
        self.assertEqual(data['intersection'], [7])

    def test_record_clocks_cannot_move_backwards(self):
        for kind in ('issues', 'comments'):
            with self.subTest(kind=kind):
                prior, current, pin, raw = sample()
                if kind == 'comments':
                    prior['comments'] = [dict(reply(7, 1, '1.0.0'), created=A)]
                    prior['issues'][0]['count'] = 1
                    current['comments'][0].update(created=A, updated=A)
                else:
                    current['issues'][1]['updated'] = A
                with self.assertRaisesRegex(ValueError, 'update time regressed'):
                    r.compare(prior, current, pin, raw)

    def test_identity_conflicts(self):
        for change, error in [(dict(id=900), 'identity drift'), (dict(account=42), 'identity drift'),
                              (dict(created=B), 'identity drift'), (dict(count=1), 'incomplete comments')]:
            prior, current, pin, raw = sample()
            current['issues'][0].update(change)
            with self.assertRaisesRegex(ValueError, error):
                r.compare(prior, current, pin, raw)
        prior, current, pin, raw = sample()
        current['comments'][0]['account'] = 1
        with self.assertRaisesRegex(ValueError, 'recognized maintainer'):
            r.compare(prior, current, pin, raw)
        with self.assertRaisesRegex(ValueError, 'newly covered'):
            r.compare(prior, sample()[1], dict(pin, tag='1.0.0'), raw)

    def test_first_adapter_shape(self):
        prior, current, pin, raw = sample()
        first = r.journal.read(ROOT).editions['001']['snapshot']
        prior['schema'] = first['schema']
        del prior['maintainer']
        prior['comments'] = [reply(7, 1, '1.0.0')]
        prior['issues'][0]['count'] = 1
        for key in ('issues', 'comments', 'releases'):
            fields = first[key][0].keys()
            prior[key] = [{k: row[k] for k in fields} for row in prior[key]]
        self.assertEqual(prior.keys(), first.keys())
        current['issues'][1]['reason'] = 'reopened'
        data = r.compare(prior, current, pin, raw)
        self.assertEqual(data['windows'], [[A, B], [B, C]])
        self.assertTrue(data['priorTagComparison']['partial'])
        self.assertEqual(data['priorTagComparison']['before']['openWithReply'], [7])
        self.assertEqual(data['intersection'], [7])
        self.assertIsNone(data['rows'][0]['previousReason'])
        self.assertFalse(data['rows'][1]['previousReasonRecorded'])
        self.assertEqual(data['rows'][1]['reason'], 'reopened')
        self.assertIsNone(data['rows'][0]['previousNamedReplies'][0]['bodySHA256'])

    def test_002_without_external_notes(self):
        site = r.journal.read(ROOT)
        data = site.editions['002']
        tag = '0.5.6'
        self.assertTrue(data['delta']['priorPartial'])
        self.assertEqual(data['delta']['matched'], {tag: [853]})
        self.assertEqual([x['number'] for x in data['delta']['issues'] if 'closed' in x['changes']],
                         [853, 984])
        before, current = [site.editions[k]['snapshot'] for k in ('001', '002')]
        # A made-up pin cannot replace the original.
        _, pin, raw = fixture()
        pin.update({k: current['releases'][-1][k] for k in ('tag', 'id', 'published', 'commit')})
        pin['observed'] = current['end']
        with self.assertRaisesRegex(ValueError, 'heading missing'):
            r.compare(before, current, pin, raw)

    def test_scope_and_refusal(self):
        prefix = 'skills/ftlc-reconcile-release/'
        self.assertFalse(any(p.startswith(prefix) for p in checks.OTHER))
        self.assertFalse((ROOT / prefix).exists())
        self.assertFalse(re.fullmatch(checks.TOOLS, prefix+'SKILL.md'))
        self.assertFalse(re.fullmatch(checks.TOOLS, prefix+'capture.json'))
        with self.assertRaises(ValueError):
            r.verify_source(*fixture('## other\n'))
        cmd = [sys.executable, '-B', '-m', 'kit.reconcile', '--capture', '../other', '1.0.0']
        result = subprocess.run(cmd, cwd=ROOT, capture_output=True)
        self.assertEqual((result.returncode, result.stdout), (2, b''))
        self.assertNotIn(b'Traceback', result.stderr)
