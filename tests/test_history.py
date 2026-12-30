"""Mock the transport, not the digest. No external traffic or credentials."""

import base64
import copy
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

from kit import collect, display, frozen, history, practice, serve
from kit.common import ROOT, encode, load, sha

LATER = '2026-12-30T00:02:00Z'
NOTES = '## 0.5.6 (2026-12-30)\n\n- Sample only.\n\n'


def fixture(prior):
    published = [dict(id=i, tag_name=row['tag'], published_at=row['published'], draft=False,
                      prerelease=False) for i, row in enumerate(prior['releases'], 1)]
    published.extend([dict(published[-1], tag_name='0.5.6', published_at=practice.STAMP, id=44),
                      dict(published[-1], tag_name='dev', draft=True, id=45),
                      dict(published[-1], tag_name='preview', prerelease=True, id=46)])
    entry = dict(created_at=practice.STAMP, updated_at=LATER, body='public example',
                 user=dict(id=51100181, login='jrysana'))
    issues = [dict(entry, number=i, id=i+100, comments=0, state='closed', closed_at=LATER,
                   state_reason='completed') for i in range(5001, 5005)]
    issues[0]['comments'] = 25
    issues[1]['pull_request'] = {}
    comments = [dict(entry, id=n, issue_url=collect.API+'issues/5001') for n in range(1, 26)]
    comments[23]['body'] = 'Fixed in 0.5.6.\nLonger explanation.'
    comments.append(dict(entry, id=99, issue_url=collect.API+'issues/5002'))
    return {'releases': list(reversed(published)), 'issues': issues, 'issues/comments': comments}


class Service(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        url = urlsplit(self.path)
        endpoint = url.path[1:]
        query = parse_qs(url.query)
        cursor = int(query.get('after', ['0'])[0])
        more = None
        self.server.calls.append((endpoint, cursor, self.headers.get('Authorization')))
        if endpoint in ('301', '302'):
            self.send_response(int(endpoint))
            self.send_header('Location', collect.API+'issues')
            self.end_headers()
            return
        if endpoint == 'issues' and cursor == 1 and self.server.throttle:

            self.send_error(403)
            return
        if endpoint == 'contents/docs/changes.md':
            if query['ref'] != ['ab'*20]:
                self.send_error(404)
                return
            data = '# Changes\n\n' + NOTES + '## 0.5.5 (2026-12-29)\n- Older\n'
            result = dict(encoding='base64', content=base64.encodebytes(data.encode()).decode())
        elif endpoint.startswith('commits/'):
            result = {'sha': 'ab'*20 if endpoint.endswith('0.5.6') else self.server.previous}
        else:
            source = self.server.data[endpoint]
            width = max(1, len(source)//3)
            result = source[cursor:cursor+width]
            if cursor+width < len(source):
                more = cursor + width
        self.send_response(200)
        if more:
            self.send_header('Link', f'<{collect.API}{endpoint}?after={more}>; rel="next"')
        self.end_headers()
        self.wfile.write(encode(result))


class Transport(unittest.TestCase):
    def setUp(self):
        self.previous = frozen.baseline(ROOT)
        server = ThreadingHTTPServer(('127.0.0.1', 0), Service)
        self.addCleanup(server.server_close)
        self.enterContext(patch.object(collect, 'API', f'http://127.0.0.1:{server.server_port}/'))
        self.enterContext(patch.object(collect.time, 'sleep'))
        server.calls = []
        server.throttle = False
        server.data = fixture(self.previous)
        server.previous = self.previous['releases'][-1]['commit']
        thread = threading.Thread(target=server.serve_forever, args=(.02,))
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        self.httpd = server
        self.file = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'trial.json'

    def capture(self):
        return collect.collect(self.previous, self.file, collect.public_get, lambda: LATER)

    def test_collection(self):
        result, notes = self.capture()
        snap = load(self.file)
        self.assertEqual(len(snap['issues']), 3)
        self.assertEqual(len(snap['comments']), 25)
        self.assertEqual(result['matched'], {'0.5.6': [5001]})
        self.assertEqual(notes, [NOTES])
        self.assertEqual(result['releases'][0]['notes'], dict(first=3, last=6, sha256=sha(NOTES.encode())))
        self.assertNotIn(b'Longer explanation', self.file.read_bytes())
        self.assertNotIn(b'public example', self.file.read_bytes())
        self.assertEqual(result, history.digest(self.previous, snap))
        self.assertTrue(all(auth is None for _, _, auth in self.httpd.calls))
        for path in ('releases', 'issues', 'issues/comments'):
            self.assertGreaterEqual(sum(endpoint == path for endpoint, *_ in self.httpd.calls), 3)

    def test_clock_behind_upstream(self):
        for field in ('issues', 'issues/comments', 'releases'):
            self.httpd.data = fixture(self.previous)
            row = (next(x for x in self.httpd.data[field] if x['tag_name'] == '0.5.6')
                   if field == 'releases' else self.httpd.data[field][0])
            row['published_at' if field == 'releases' else 'updated_at'] = '2026-12-30T00:02:02Z'
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'UTC clock'):
                self.capture()
            self.assertFalse(self.file.exists())

    def test_live_redirects(self):
        for code in ('301', '302'):
            (self.file.parent/code).write_bytes(b'')
            self.httpd.calls.clear()
            with self.assertRaises(HTTPError) as failure:
                serve.verify(self.file.parent, {code}, collect.API)
            failure.exception.close()
            self.assertEqual(failure.exception.code, int(code))
            self.assertEqual(self.httpd.calls, [(code, 0, None)])

    def test_pinned_fences(self):
        part = NOTES + '````python\n## Example\n```\n## Still an example\n````\n  ~~~\n' + NOTES + '~~~\nEnd\n'
        data = (part+'## Older\nLater lines\n').encode()
        fixture = {'sha': 'ab'*20, 'encoding': 'base64', 'content': base64.b64encode(data).decode()}
        release = {'tag': '0.5.6'}
        self.assertEqual(collect.section(lambda *args: (fixture, None), release), part)
        self.assertEqual(release['notes']['sha256'], sha(part.encode()))
        # Inline code and non-LF separators must not shift anchors or swallow an older tag.
        excerpt = NOTES + '```x``` inline\nOne\fpage\u2028next\n'
        older = '## 0.5.5 (2026-12-01)\nOlder\n```c\nint x;\n```\n'
        for ending in ('\n', '\r\n'):
            raw = ('# Log\n' + excerpt + older).replace('\n', ending).encode()
            fixture['content'] = base64.b64encode(raw).decode()
            self.assertEqual(collect.section(lambda *args: (fixture, None), release), excerpt)
            self.assertEqual(release['notes'], dict(first=2, last=7, sha256=sha(excerpt.encode())))
        fixture['content'] = base64.b64encode(NOTES.replace('\n', '\r').encode()).decode()
        with self.assertRaisesRegex(ValueError, 'line ending'):
            collect.section(lambda *args: (fixture, None), release)
        with self.assertRaisesRegex(ValueError, 'unterminated'):
            list(collect.headings(['~~~', '## Not a heading']))

    def test_interruption_and_inconsistent_pages(self):
        self.httpd.throttle = True
        with self.assertRaisesRegex(ValueError, 'HTTP 403'):
            self.capture()
        self.assertFalse(self.file.exists())
        self.httpd.throttle = False
        self.httpd.data['issues/comments'].pop(23)
        with self.assertRaisesRegex(ValueError, 'incomplete comments'):
            self.capture()
        self.assertEqual(list(self.file.parent.iterdir()), [])

    def test_tag_changes(self):
        self.httpd.previous = '00'*20
        with self.assertRaisesRegex(ValueError, 'tag moved'):
            self.capture()
        self.assertFalse(self.file.exists())

    def test_opt_in_and_redirects(self):
        with patch.dict(os.environ, {'GITHUB_TOKEN': ''}):
            with self.assertRaisesRegex(ValueError, 'set GITHUB_TOKEN'):
                collect.public_get('issues', {}, authenticated=True)
        self.assertEqual(self.httpd.calls, [])
        with patch.dict(os.environ, {'GITHUB_TOKEN': 'local-fixture'}):
            collect.public_get('issues', {})
            collect.public_get('issues', {}, authenticated=True)
            self.assertEqual([row[2] for row in self.httpd.calls], [None, 'Bearer local-fixture'])
            for code in ('301', '302'):
                with self.assertRaisesRegex(ValueError, 'HTTP '+code):
                    collect.public_get(code, {}, authenticated=True)
            self.assertEqual(len(self.httpd.calls), 4)

    def test_missing_account(self):
        self.httpd.data['issues'][0]['user'] = None
        with self.assertRaisesRegex(ValueError, 'missing account'):
            self.capture()
        self.assertFalse(self.file.exists())

    def test_pagination_guards(self):
        self.assertIsNone(collect.next_params('<https://example.org/?before=abcnextdef>; rel="prev"'))
        with self.assertRaisesRegex(ValueError, 'pagination link'):
            collect.next_params('rel=next')
        with self.assertRaisesRegex(ValueError, 'exceeded 200'):
            collect.pages(lambda _, p: ([{'id': p['page']}], {'page': p['page']+1}), 'issues')
        self.assertEqual(collect.next_params('<https://example.org/?page=2>; rel="next"'), {'page': 2})
        with self.assertRaisesRegex(ValueError, 'repeated pagination'):
            collect.pages(lambda *_: ([{'id': 42}], {'page': 1}), 'issues')
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            collect.pages(lambda *_: ([{'id': 1}, {'id': 1}], None), 'releases')
        for data in (NOTES*2, NOTES.replace('0.5.6', '0.5.60'), NOTES.splitlines()[0]):
            response = dict(encoding='base64', content=base64.b64encode(data.encode()).decode(), sha='ab'*20)
            with self.assertRaises(ValueError):
                collect.section(lambda *_: (response, None), {'tag': '0.5.6'})


class Changes(unittest.TestCase):
    def setUp(self):
        self.prior = frozen.baseline(ROOT)
        self.new = practice.snapshot(self.prior)
        self.new['end'] = LATER

    def test_original_counts(self):
        self.assertEqual(len(self.prior['comments']), 449)
        self.assertEqual(history.named_version(self.prior['comments'][0]), '0.4.23')
        tags = [r['tag'] for r in self.prior['releases']]
        self.assertEqual([len(x) for x in history.attribution(self.prior, tags[-4:])['matched'].values()],
                         [16, 60, 2, 207])
        all_replies = history.attribution(self.prior, tags)
        self.assertEqual(sorted(all_replies['ambiguous']), ['51', '706'])
        self.assertEqual(len(all_replies['openWithReply']), 12)
        self.assertEqual(sum(r['commit'] is not None for r in self.prior['releases']), 2)

    def test_edited_reopened_late_and_uncaptured(self):
        snap = self.new
        old = {i['number']: i for i in self.prior['issues']}
        for number, count in [(246, 2), (51, 0), (1, 1)]:
            snap['issues'].append(dict(old[number], id=1000+number, account=3, bodySHA256=sha(b'hello'),
                                       updated=LATER, count=count, reason=None))
        snap['issues'][1].update(state='OPEN', closed=None)
        snap['issues'][2].update(closed=LATER)
        edited = next(c for c in self.prior['comments'] if c['id'] == 8188330958)
        record = dict(edited, account=51100181, bodySHA256=sha(b'edit'), updated=LATER)
        snap['comments'].extend([record, dict(record, created=practice.STAMP, id=10),
                                 dict(record, id=11, number=1, prefix=None)])
        result = history.digest(self.prior, snap)
        changes = {r['number']: r['changes'] for r in result['issues']}
        self.assertIn('reopened', changes[246])
        self.assertIn('possible reopen', changes[51][0])
        comments = {r['comment']: r['changes'] for r in result['comments']}
        self.assertEqual(comments[edited['id']], ['updated changed'])
        self.assertIn('late evidence for 0.5.5', comments[10][1])
        self.assertEqual(comments[11], ['not previously captured'])
        self.assertEqual(result['matched'], {'99.0.0': []})
        self.assertIn('#issuecomment-10', display.movement(dict(delta=result)))
        self.assertTrue(result['priorPartial'])
        later = copy.deepcopy(snap)
        later['start'] = LATER
        later['comments'][0]['bodySHA256'] = sha(b'changed again')
        self.assertEqual(history.digest(snap, later)['comments'][0]['changes'], ['bodySHA256 changed'])
        later['issues'][1]['id'] += 2
        with self.assertRaisesRegex(ValueError, 'identity drift'):
            history.digest(snap, later)

    def test_verbatim_data_and_account_changes(self):
        issue = self.new['issues'][0]
        issue.update(login='TODO-dev', count=1)
        comment = dict(history.MAINTAINER, id=22, created=practice.STAMP, updated=LATER,
                       number=issue['number'], bodySHA256=sha(b'fixture'), prefix='Fixed in 99.0.0')
        self.new['comments'].append(comment)
        history.digest(self.prior, self.new)
        current = copy.deepcopy(self.new)
        current['start'] = LATER
        current['issues'][0]['account'] += 1
        current['comments'][0].update(login='TODOlist', account=99, prefix=None)
        result = history.digest(self.new, current)
        self.assertIn('account changed', result['issues'][0]['changes'])
        self.assertIn('attribution changed', result['comments'][0]['changes'])
        self.assertIn('99.0.0 → no match', display.movement(dict(delta=result)))
        current['comments'].clear()
        current['issues'][0]['count'] = 0
        result = history.digest(self.new, current)
        self.assertIn('99.0.0 → not observed', display.movement(dict(delta=result)))
        current['end'] = '9999-12-30T00:00:00Z'
        with self.assertRaisesRegex(ValueError, 'capture end in the future'):
            history.digest(self.new, current)

    def test_multi_match_and_attribution(self):
        data = self.new
        data['releases'].append(dict(data['releases'][-1], tag='99.0.1', id=1000, published=LATER))
        data['issues'][0].update(state='CLOSED', closed=practice.STAMP, count=3)
        reply = dict(history.MAINTAINER, created=practice.STAMP, updated=LATER,
                     bodySHA256=sha(b'words'), number=20001)
        for i, tag in enumerate(['99.0.0', '99.0.0', '99.0.1'], 1):
            data['comments'].append(dict(reply, id=i, prefix='Fixed in '+tag+'.'))
        result = history.digest(self.prior, data)
        self.assertEqual(result['ambiguous'], {'20001': ['99.0.0', '99.0.1']})
        self.assertFalse(any(result['matched'].values()))
        self.assertIn('issues/20001', display.excluded(result))
        self.assertIn('99.0.0, 99.0.1', display.excluded(result))
        other = copy.deepcopy(data)
        other['issues'][0].update(state='OPEN', closed=None)
        pending = history.digest(self.prior, other)
        self.assertIn('Still open', display.excluded(pending))
        self.assertIn('issues/20001', display.excluded(pending))
        self.assertEqual(history.attribution(data, ['99.0.0'])['matched']['99.0.0'], [20001])
        for key, value in [('login', 'someone'), ('account', 99), ('prefix', 'Fixed in v99.0.1')]:
            with self.assertRaisesRegex(ValueError, 'maintainer'):
                bad = copy.deepcopy(data)
                bad['comments'][0][key] = value
                history.digest(self.prior, bad)

    def test_chronology_and_identity(self):
        for key, value in [('id', 1), ('tag', '0.5.5'), ('published', self.prior['end'][:10]+'T00:00:00Z'),
                           ('published', '2099-01-01T00:00:00Z'), ('commit', None)]:
            with self.subTest(field=key), self.assertRaises(ValueError):
                data = copy.deepcopy(self.new)
                data['releases'][-1][key] = value
                history.digest(self.prior, data)
        self.new['releases'][1]['tag'] = '1.0.0'
        with self.assertRaisesRegex(ValueError, 'changed predecessor'):
            history.digest(self.prior, self.new)
