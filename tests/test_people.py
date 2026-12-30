"""Every report belongs to one stack and one card. The page must add up without JavaScript."""

import re
import unittest
from collections import Counter, defaultdict
from datetime import datetime

from kit import journal, pages, people
from kit.common import ROOT


def board(html):
    return html[html.index('id="board"'):html.index('id="sources"') if 'id="sources"' in html else len(html)]


def stacks(part):
    return re.findall(r'<a class="stack" href="#([\w-]+)" data-filed="(\d+)" data-open="(\d+)".*?</svg><span>([^<]+)</span></a>', part, re.S)


def cards(part):
    return {uid: body for uid, body in re.findall(r'<details class="reporter" id="([\w-]+)">(.*?)</details>', part, re.S)}


class Quay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.site = journal.read(ROOT)
        printed = pages.render(ROOT, cls.site)
        cls.parts = {n: board(printed[f'editions/{n}/index.html'].decode()) for n in ('001', '002')}

    def test_stacks_cards_and_capture_agree(self):
        for number, part in self.parts.items():
            issues = self.site.editions[number]['snapshot']['issues']
            state = {str(r['number']): r['state'] for r in issues}
            expected = Counter(r['login'] for r in issues)
            piles, bodies = stacks(part), cards(part)
            self.assertEqual({name: int(filed) for _, filed, _, name in piles}, dict(expected))
            self.assertEqual({uid for uid, *_ in piles}, set(bodies))
            seen = []
            for uid, filed, opened, name in piles:
                lists = dict(re.findall(r'<div class="(left|done)"><h4>(.*?)</ul></div>', bodies[uid], re.S))
                left, done = (re.findall(r'id="report-(\d+)"', lists.get(kind, '')) for kind in ('left', 'done'))
                self.assertTrue(all(state[n] == 'OPEN' for n in left) and all(state[n] == 'CLOSED' for n in done))
                self.assertEqual((len(left) + len(done), len(left)), (int(filed), int(opened)))
                picture = re.search(r'<svg class="mine".*?</svg>', bodies[uid], re.S)[0]
                self.assertEqual(picture.count('class="t"'), len(done))
                self.assertEqual(sum(d.count('M') for d in re.findall(r'class="o" d="([^"]+)"', picture)), len(left))
                seen += left + done
            self.assertEqual(sorted(seen), sorted(state))
            crates = Counter()
            for kind, tag, path in re.findall(r'<path class="(left|done)" data-tag="([\d.]+)" d="([^"]+)"', part):
                crates[kind] += path.count('M')
                crates[tag] += path.count('M')
            self.assertEqual((crates['left'], crates['done']), tuple(Counter(state.values())[s] for s in ('OPEN', 'CLOSED')))
            self.assertNotIn(' style=', part)
        self.assertEqual(crates['0.4.28'], 389)
        closed = Counter()
        for lists in re.findall(r'<div class="done"><h4>(.*?)</ul></div>', part, re.S):
            for tag, group in re.findall(r'<li><b>([\d.]+)</b><div>(.*?)</div>', lists):
                closed[tag] += group.count('id="report-')
        self.assertEqual((closed['0.5.5'], closed['0.5.6'], sum(closed.values())), (217, 1, 509))

    def test_the_tale_against_the_raw_record(self):
        rows = defaultdict(list)
        for r in self.site.editions['002']['snapshot']['issues']:
            rows[r['login']].append(r)
        mine = rows['tomholz']
        quick = min((r for r in mine if r['closed']), key=lambda r: datetime.fromisoformat(r['closed']) - datetime.fromisoformat(r['created']))
        old = min((r for r in mine if r['state'] == 'OPEN'), key=lambda r: r['created'])
        body = next(b for b in cards(self.parts['002']).values() if '<b class="who">tomholz</b>' in b)
        story = re.sub('<[^>]+>', '', re.search(r'<p class="tale">(.*?)</p>', body)[1])
        self.assertEqual((quick['number'], old['number']), (187, 48))
        self.assertEqual(story, '88 reports. The first came on 26 Dec at 04:38 UTC. 53 closed, 35 open. Quickest to close: #187, after 6 h 55 min. '
                                'Longest open: #48, for 4 d 5 h. 5 arrived after Edition 001.')
        self.assertNotIn('arrived after', self.parts['001'])
        self.assertNotIn('data-show', self.parts['001'])

    def test_the_biggest_stack_fits_a_phone(self):
        rows = [dict(number=i, tag='1.0.0', after='open', before='new', created='2027-01-01T00:00:00Z') for i in range(5000)]
        person = dict(uid=1, name='a<b', rows=rows, open=rows, closed=[], new=rows)
        html = people.stack(person)
        self.assertLessEqual(int(re.search(r'svg aria-hidden="true" width="(\d+)"', html)[1]), 310)
        self.assertEqual(html.count('M'), 5000)
        self.assertNotIn('a<b', html)
        picture = people.threads(person, '2026-12-31T00:00:00Z', '2027-01-02T00:00:00Z', ['2026-12-31T00:00:00Z'])
        self.assertGreaterEqual(min(float(y) for y in re.findall(r'M[\d.]+ (-?[\d.]+)h', picture)), 0)


if __name__ == '__main__':
    unittest.main()
