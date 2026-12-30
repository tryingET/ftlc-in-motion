"""The reader must work on paper, not only after JavaScript runs."""

import copy
import re
import tempfile
import unittest
from collections import Counter
from datetime import datetime
from pathlib import Path

from kit import checks, journal, ledger, pages, practice
from kit.common import ROOT, encode, load, sha


class ArchiveAssertions(unittest.TestCase):
    def assert_archive(self, site, front, films):
        """Use publication records, not the renderer or a fixed latest number, as oracle."""
        numbers = sorted(site.editions, reverse=True)
        articles = re.findall(r'<article class="front" id="edition-([0-9]+)".*?</article>', front, re.S)
        self.assertEqual(articles, numbers)
        self.assertEqual(front.count('Latest / Edition '), 1)
        rows = dict(re.findall(r'<article class="front" id="edition-([0-9]+)"(.*?)</article>', front, re.S))
        for number in numbers:
            entry = rows[number]
            item = site.editions[number]
            snap = item['snapshot']
            prev = site.editions[item['previous']]['snapshot'] if item['previous'] else None
            cutoff = snap['end']
            first = len(prev['releases']) if prev else len(snap['releases']) - len(item['releases'])
            start = snap['releases'][first-1]
            new = snap['releases'][first:]
            period = datetime.fromisoformat(new[-1]['published']) - datetime.fromisoformat(start['published'])
            m, s = divmod(int(period.total_seconds()), 60)
            path = f'../editions/{number}/'
            reader = path if prev else '../index.html'
            latest = 'Latest / ' if number == numbers[0] else ''
            self.assertIn(f'<p class="kicker">{latest}Edition {number} / <time datetime="{item["written"]}">', entry)
            self.assertIn(f'FTLC {start["tag"]} → {new[-1]["tag"]}</p>', entry)
            self.assertIn(f'{len(new)} release{"s" if len(new) > 1 else ""} covered</dt>', entry)
            self.assertIn(f'Release span / {m//60} h {m%60:02} min {s:02} s</dt>', entry)
            self.assertIn(f'Issue count / UTC</dt><dd><time datetime="{cutoff}">', entry)
            self.assertIn(f', {cutoff[11:16]}</time>', entry)
            opened = {r['number'] for r in snap['issues'] if r['state'] == 'OPEN'}
            if prev:
                opened &= {r['number'] for r in prev['issues'] if r['state'] == 'OPEN'}
            label = 'open at both counts' if prev else 'open reports'
            self.assertIn(f'href="{path}#matrix">{len(opened):,} {label} →</a>', entry)
            self.assertIn(f'href="{reader}">Read {number} →', entry)
            for fragment in ('corrections', 'contributions'):
                self.assertIn(f'href="{path}#{fragment}"', entry)
            if prev:
                self.assertEqual(re.findall(r'href="[^"]*#v([0-9.]+)"', entry), [r['tag'] for r in new])
                for r in new:
                    self.assertIn(f'href="{path}#v{r["tag"]}">{r["tag"]}</a>', entry)
            self.assertNotIn('<video', entry)
            if number in films:
                self.assertEqual(re.findall(r'<img [^>]*src="(.*?)"', entry), ['../kit/media/'+films[number]+'.webp'])
                self.assertIn(f'href="{reader}#film"><img ', entry)
                self.assertNotIn('class="front-note"', entry)
            else:
                self.assertIn(f'href="{path}#asking"', entry)
                self.assertNotIn('#film', entry)
                self.assertNotIn('<img ', entry)
        return rows


class PublishedReader(ArchiveAssertions):
    @classmethod
    def setUpClass(cls):
        cls.site = journal.read(ROOT)
        cls.printed = pages.render(ROOT, cls.site)
        cls.first = cls.printed['editions/001/index.html'].decode()
        cls.second = cls.printed['editions/002/index.html'].decode()

    def test_front_keeps_release_and_capture_clocks_distinct(self):
        front = self.printed['archive/index.html'].decode()
        self.assertIn('All editions, newest first', front)
        films = {'001': 'third-light', '002': 'two-doors'}
        films.update({n: i['feature'] for n, i in self.site.editions.items() if 'feature' in i})
        rows = self.assert_archive(self.site, front, films)
        one, two = rows['001'], rows['002']
        for entry, name, reader, span, timing, cutoff, total in [
                (one, 'third-light', '../index.html', '0.5.1 → 0.5.5', '20 h 27 min 38 s',
                 '2026-12-29T15:57:28Z', '570 open reports'),
                (two, 'two-doors', '../editions/002/', '0.5.5 → 0.5.6', '17 h 45 min 49 s',
                 '2026-12-30T10:16:23Z', '568 open at both counts')]:
            img = f'kit/media/{name}.webp'
            self.assertEqual(sha((ROOT/img).read_bytes()), checks.MEDIA[img])
            for evidence in (f'src="../{img}"', f'href="{reader}#film"', 'FTLC '+span, timing, cutoff, total):
                self.assertIn(evidence, entry)
            self.assertNotIn('<video', entry)
        self.assertIn('1 release covered', two)
        self.assertIn('4 releases covered', one)
        self.assertIn('href="../editions/002/#v0.5.6"', two)
        self.assertIn('href="../editions/002/#journeys"', two)
        for tag in [52, 53, 54, 55]:
            self.assertIn(f'href="../index.html#v0{tag}"', one)
        for number in ['001', '002']:
            for anchor in ['matrix', 'corrections', 'contributions']:
                self.assertIn(f'href="../editions/{number}/#{anchor}"', front)

    def test_house_and_departments(self):
        for html in self.first, self.second:
            for sheet in 'cover', 'type', 'people':
                self.assertIn(f'href="../../{sheet}.css"', html)
            for anchor in 'matrix', 'stacks', 'ledger', 'windows', 'contributions', 'corrections':
                self.assertEqual(html.count(f'id="{anchor}"'), 1)
        for label in 'From the release desk', 'From the community', 'Still asking':
            self.assertEqual(self.second.count(f'<h2>{label}</h2>'), 1)
        for card in self.site.editions['002']['cards']:
            self.assertEqual(self.second.count(f'id="card-{card["id"]}"'), 1)
        self.assertIn('0.5.5 → 0.5.6', self.second)
        self.assertIn('href="../../observatory.html#tide"', self.first)
        self.assertIn('href="../002/#journeys"', self.first)

    def test_film_and_fallback(self):
        video = self.second.split('<video ', 1)[1].split('</video>')[0]
        self.assertIn(' controls ', video)
        self.assertNotIn('autoplay', video)
        for file in ('two-doors.mp4', 'two-doors.vtt', 'quay.webp'):
            name = 'kit/media/' + file
            self.assertIn('../../'+name, video)
            self.assertEqual(sha((ROOT/name).read_bytes()), checks.MEDIA[name])
        self.assertEqual(checks.MEDIA['kit/media/two-doors.mp4'],
                         '1a166360ba335a8ad6273bada610127925fb2e9953c995359c448c0c45bfe56f')
        self.assertIn('Watch parcel number seven.', self.second)
        self.assertIn('Is this the switch you wanted?', self.second)
        self.assertIn('id="transcript"', self.second)
        self.assertNotIn('two-doors.mp4', self.first)

    def test_thumb_line_sits_beside_its_outputs(self):
        story = self.second.split('id="card-a-different-door"')[1].split('</article>')[0]
        left, right = story.split('</div>\n<div>', 1)
        self.assertIn('with your thumb.</p><p class="calls"><b>pointer</b> 7<br><b>cursor</b> 7</p>', left)
        self.assertNotIn('class="calls"', right)
        self.assertTrue(self.second.index('id="film"') < self.second.index('id="card-a-different-door"'))
        self.assertIn('The film is now at the top of this page: <a href="#film">watch it ↑</a>', right)

    def test_observations_not_cross_products(self):
        for slug, count in [('dispatch', 24), ('packet', 27)]:
            rows = load(ROOT/f'journal/002/cards/{slug}.json')['cases']
            self.assertEqual(len(rows), count)
            for row in rows:
                self.assertEqual(self.second.count(f'data-case="{row["control"]}"'), 1)
        self.assertIn('data-case="Vec begin 0.5.5 -O0">pointer 7</td>', self.second)
        self.assertIn('data-case="Vec begin 0.5.6 -O0">cursor 7</td>', self.second)
        self.assertNotIn('data-case="Vec data GCC -O0"', self.second)
        self.assertIn('data-case="Nested int 0.5.6 flag">Silent</td>', self.second)
        self.assertIn('data-case="Atomic load 0.5.6 flag">Stop</td>', self.second)
        self.assertEqual(self.second.count('<td>—</td>'), (6*6-24)+(5*7-27))
        self.assertIn('id="bench" hidden', self.second)
        self.assertIn('class="wirebench interactive" hidden', self.second)

    def test_two_cutoffs(self):
        a, b = [self.site.editions[n]['snapshot'] for n in ('001', '002')]
        rows, missing = ledger.compare(a, b)
        self.assertFalse(missing)
        self.assertEqual(Counter((r['before'], r['after']) for r in rows), {
            ('open', 'open'): 568, ('open', 'closed'): 2, ('closed', 'closed'): 507, ('new', 'open'): 502})
        self.assertEqual(Counter(r['tag'] for r in rows if r['before'] == 'new'), {'0.5.5': 322, '0.5.6': 180})
        self.assertEqual(sum(r['comments'] for r in rows if r['before'] == r['after'] == 'open'), 48)
        self.assertEqual(self.site.editions['002']['delta']['matched'], {'0.5.6': [853]})
        for html, total, opened, people, active, tags in (
                (self.first, 1077, 570, 122, 95, 13), (self.second, 1579, 1070, 130, 105, 14)):
            self.assertEqual(html.count('id="report-'), total)
            self.assertEqual(html.count('class="reporter"'), people)
            self.assertEqual(html.count('class="tower"'), tags)
            piles = re.findall(r'class="stack" href="#[^"]+" data-filed="\d+" data-open="(\d+)"', html)
            self.assertEqual((len(piles), sum(n != '0' for n in piles)), (people, active))
            self.assertEqual(sum(map(int, re.findall(r'data-open="(\d+)"', html))), opened)
            self.assertEqual(sum(map(int, re.findall(r'(\d+) open reports"', html))), opened)
        self.assertEqual(self.first.count('<circle '), 570)
        self.assertEqual(self.second.count('h.78v.78h-.78z'), 1070)

    def test_release_rows_share_one_scale_and_add_up(self):
        for html, number in (self.first, '001'), (self.second, '002'):
            issues = self.site.editions[number]['snapshot']['issues']
            part = html.split('id="windows"')[1].split('id="board"')[0]
            bars = re.findall(r'class="split"[^>]*viewBox="0 0 (\d+) 8"[^>]*><rect class="done" width="(\d+)"[^>]*>'
                              r'<rect class="left" x="(\d+)" width="(\d+)"', part)
            sums = [tuple(int(x.replace(',', '')) for x in row) for row in re.findall(
                r'<b>([\d,]+)</b> <small>filed</small>.*?<b>([\d,]+)</b> <small>closed</small>.*?<b>([\d,]+)</b> <small>open</small>', part, re.S)]
            rows, total = sums[:-1], sums[-1]
            self.assertEqual(len(bars), len(rows))
            self.assertEqual({int(scale) for scale, *_ in bars}, {max(r[0] for r in rows)})
            for (_, closed, start, opened), row in zip(bars, rows):
                self.assertEqual((int(closed) + int(opened), int(closed), int(opened)), row)
                self.assertEqual(start, closed)
            self.assertEqual(tuple(map(sum, zip(*rows))), total)
            self.assertEqual(total, (len(issues), sum(r['state'] == 'CLOSED' for r in issues), sum(r['state'] == 'OPEN' for r in issues)))
            for i in range(len(rows)):
                self.assertEqual(html.count(f'id="cohort-{i}"'), 1)
        self.assertIn('41 were already open in Edition 001.', self.second)
        self.assertNotIn('were already open in Edition', self.first)

    def test_links_follow_numbers_not_people(self):
        for origin, target in [(self.first, '002'), (self.second, '001')]:
            other = {str(r['number']) for r in self.site.editions[target]['snapshot']['issues']}
            for card in re.findall(r'<details class="reporter".*?</details>', origin, re.S):
                shared = [n for n in re.findall(r'id="report-(\d+)"', card) if n in other]
                jumps = re.findall(rf'href="../{target}/#report-(\d+)"', card)
                self.assertEqual(len(jumps), bool(shared))
                self.assertTrue(set(jumps) <= set(shared))
        self.assertNotIn('../001/#report-1385', self.second)
        for number in [32, 408, 410, 853, 984]:
            for where in ('journey', 'report'):
                self.assertIn(f'id="{where}-{number}"', self.second)
            self.assertIn(f'id="issue-{number}"'.encode(), self.printed['experiments/index.html'])
        self.assertIn(b'../editions/002/#journey-408', self.printed['people/index.html'])

    def test_missing_is_not_new_or_closed(self):
        prior = {'issues': [{'number': 11}], 'end': '2026-01-03T00:00:00Z'}
        new = {'releases': [{'tag': '1.0.0', 'published': '2026-01-02T00:00:00Z'}], 'comments': [],
               'issues': [dict(number=i, created=f'2026-01-0{i}T00:00:00Z', state='OPEN') for i in [1, 2, 4]]}
        rows, missing = ledger.compare(prior, new)
        self.assertEqual(set(missing), {11})
        self.assertEqual([(r['tag'], r['before']) for r in rows],
                         [('Earlier', 'unseen'), ('1.0.0', 'unseen'), ('1.0.0', 'new')])


class GuestReader(ArchiveAssertions):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.site = practice.make(self.root, ROOT)

    def test_optional_desk_and_film_free_rehearsal(self):
        path = self.root/'journal/002/cards/sample-experiment.json'
        data = load(path)
        path.write_bytes(encode(dict(data, desk='release')))
        output = pages.render(self.root, journal.read(self.root), sample=True)
        doc = output['editions/002/index.html'].decode()
        self.assertNotIn('<video', doc)
        self.assertNotIn('id="journeys"', doc)
        self.assertNotIn('two-doors', doc)
        for start, slug, end in [('release-desk', 'experiment', 'community'), ('community', 'story', 'asking'),
                                 ('asking', 'follow-up', 'matrix')]:
            part = doc.split(f'id="{start}"')[1].split(f'id="{end}"')[0]
            self.assertIn(f'id="card-sample-{slug}"', part)
        path.write_bytes(encode(dict(data, desk='advertorial')))
        with self.assertRaisesRegex(ValueError, 'editorial desk'):
            journal.read(self.root)

    def test_third_edition_before_contributions(self):
        prior = self.site.latest['snapshot']
        new = copy.deepcopy(prior)
        stamp = '2026-12-30T00:20:00Z'
        new.update(start=stamp, end=stamp)
        earlier = '2026-12-30T00:12:07Z'
        new['releases'].append(dict(new['releases'][-1], tag='99.0.1', id=1000, published=earlier, commit='dc'*20))
        new['releases'].append(dict(new['releases'][-1], tag='99.0.2', id=1001,
                                     published='2026-12-30T00:18:30Z', commit='ed'*20))
        folder = journal.new(self.root, self.site, new, lambda: stamp)
        practice.complete(self.root, folder/'edition.json', title='Third', introduction='Another case',
                          questions='What changed?', releases={'99.0.1': 'Trial', '99.0.2': 'Second'}, written=stamp)
        site = journal.read(self.root)
        output = checks.build(self.root, site, sample=True)
        checks.links(self.root, checks.public(site, output))
        front = output['archive/index.html'].decode()
        self.assertEqual(re.findall(r'id="edition-(\d+)"', front), ['003', '002', '001'])
        self.assertEqual(front.count('Latest / Edition'), 1)
        films = {'001': 'third-light'}
        lead = self.assert_archive(site, front, films)['003']
        for good, bad in [
            ('Latest / Edition 003', 'Edition 003'), ('Latest / Edition 003', 'Latest / Edition 002'),
            ('Edition 002 / <time', 'Latest / Edition 002 / <time'), ('id="edition-003"', 'id="edition-002"'),
            ('99.0.0 → 99.0.2', '99.0.1 → 99.0.2'), ('2 releases covered', '1 release covered'),
            ('0 h 18 min 30 s', '0 h 20 min 00 s'), ('00:20:00Z">30 Dec 2026,', '00:18:30Z">30 Dec 2026,'),
            ('1 open at both counts', '0 open at both counts'), ('#v99.0.1', '#v99.0.2'),
            ('003/#asking', '003/#film'), ('third-light.webp', 'two-doors.webp')]:
            self.assertIn(good, front)
            with self.subTest(change=good), self.assertRaises(AssertionError):
                self.assert_archive(site, front.replace(good, bad, 1), films)
        articles = re.findall(r'<article class="front".*?</article>', front, re.S)
        with self.assertRaises(AssertionError):
            self.assert_archive(site, ''.join(reversed(articles)), films)
        for expected in ('Latest / Edition 003', '99.0.1', 'What changed?', 'href="../editions/003/#asking"'):
            self.assertIn(expected, lead)
        self.assertNotIn('two-doors', front)
        self.assertNotIn('kit/media', lead)
        doc = output['editions/003/index.html']

        self.assertEqual(doc.count(b'id="contributions"'), 1)
        self.assertIn(b'No recorded experiment', doc)
        self.assertIn(b'../002/#report-20001', doc)
        self.assertIn(b'../003/#report-20001', output['editions/002/index.html'])
        self.assertNotIn(b'../001/#report-20001', output['editions/002/index.html'])
        self.assertNotIn(b'<video', doc)

    def test_media_replacement_is_rejected(self):
        checks.build(self.root, self.site, sample=True)
        (self.root/'kit/media/two-doors.mp4').write_bytes(b'wrong film')
        with self.assertRaisesRegex(ValueError, 'film asset differs'):
            checks.check(self.root, self.site, sample=True)
