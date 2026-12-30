"""Threads, blocks and table must each account for every report exactly once."""

import re
import unittest
from collections import Counter
from datetime import datetime, timedelta

from kit import flow, history, journal, pages, retest
from kit.common import ROOT


def drawing(html, kind):
    return re.search(rf'<svg class="flow {kind}".*?</svg>', html, re.S)[0]


def points(svg):
    """Endpoints of every drawn mark, in the drawing's own units."""
    for path in re.findall(r' d="M([^"]+)"', svg):
        numbers = [float(x) for x in re.findall(r'-?\d*\.?\d+', path.split('h')[0].split('H')[0].split('V')[0])]
        yield from zip(numbers[::2], numbers[1::2])


class Threads(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        site = journal.read(ROOT)
        cls.item = site.editions['002']
        cls.snapshot = cls.item['snapshot']
        printed = pages.render(ROOT, site)
        cls.first = printed['editions/001/index.html'].decode()
        whole = printed['editions/002/index.html'].decode()
        cls.html = whole[whole.index('id="reports"'):whole.index('id="matrix"')]

    def test_every_report_is_drawn_once_in_each_shape(self):
        closed = {str(r['number']) for r in self.snapshot['issues'] if r['state'] == 'CLOSED'}
        opened = {str(r['number']) for r in self.snapshot['issues'] if r['state'] == 'OPEN'}
        self.assertEqual((len(closed), len(opened)), (509, 1070))
        for kind in 'wide', 'tall':
            svg = drawing(self.html, kind)
            threads = re.findall(r'class="t" data-n="(\d+)"', svg)
            blocks = re.findall(r'class="o(?: c)?" data-n="(\d+)"', svg)
            self.assertEqual((len(threads), set(threads)), (509, closed))
            self.assertEqual((len(blocks), set(blocks)), (1070, opened))
            self.assertEqual(svg.count('class="o c"'), sum(r['count'] > 0 for r in self.snapshot['issues'] if r['state'] == 'OPEN'))
        self.assertNotIn('id="reports"', self.first)

    def test_counts_match_an_independent_reading(self):
        # Straight from the saved replies and times, without the kit's attribution.
        releases = [(r['published'], r['tag']) for r in self.snapshot['releases']]
        names = {}
        for comment in self.snapshot['comments']:
            match = re.match(r'Fixed in (\d+\.\d+\.\d+)', comment['prefix'] or '')
            if match and comment['account'] == self.snapshot['maintainer']['account']:
                names.setdefault(comment['number'], set()).add(match[1])
        expected = Counter()
        for issue in self.snapshot['issues']:
            if issue['state'] == 'CLOSED':
                reply = names.get(issue['number'], ())
                expected[next(iter(reply)) if len(reply) == 1 else max(r for r in releases if r[0] <= issue['closed'])[1]] += 1
        self.assertEqual(expected['0.5.5'], 217)
        for kind in 'wide', 'tall':
            labels = re.findall(r'class="n[^>]*>(\d+)</text><text class="v"[^>]*>([\d.]+)<', drawing(self.html, kind))
            self.assertEqual({tag: int(count) for count, tag in labels}, dict(expected))
        self.assertEqual(Counter(re.findall(r' data-tag="([\d.]+)"', self.html)), expected)
        self.assertEqual(self.html.count(' data-reply'), 428)
        self.assertIn('reply (428 reports), otherwise the newest release at closing time (81)', self.html)
        table = self.html.split('class="woven"')[1]
        rows = [[int(x.replace(',', '')) if x not in ('', '·') else 0 for x in re.findall(r'<td[^>]*>([^<]*)</td>', row)]
                for row in re.findall(r'<tr>(.*?)</tr>', table.split('</thead>')[1])]
        self.assertEqual([sum(column) for column in zip(*rows[:-1])], rows[-1])
        self.assertTrue(all(sum(row[:-1]) == row[-1] for row in rows))
        self.assertEqual(rows[-1], [n for _, n in sorted(expected.items())] + [1070, 1579])

    def test_facts(self):
        for text in ('<b>47 min</b> from filing to closing', '<b>130</b> reports had been open for 3 days or more',
                     '75 of them had no comment', 'check it on the newest release',
                     'closed after just under 6 minutes, by its own reporter'):
            self.assertIn(text, self.html)
        issue = next(r for r in self.snapshot['issues'] if r['number'] == 267)
        self.assertEqual(int(flow.hours(issue['created'], issue['closed']) * 3600), 350)

    def test_no_inline_style_and_hidden_without_script(self):
        self.assertNotIn(' style=', self.html)
        self.assertIn('id="yours" class="interactive" hidden', self.html)
        self.assertEqual(self.html.count('role="img" aria-label="509 closed reports'), 2)

    def test_the_prompt_holds_no_foreign_text_and_never_writes(self):
        self.assertEqual(self.html.count(retest.panel()), 1)
        self.assertEqual(retest.PROMPT.count('NUMBER'), 3)
        self.assertNotRegex(retest.PROMPT, r'gh issue (close|comment|edit|reopen|create)|gh api|curl|sudo|\| *(ba)?sh\b')
        commands = [line.strip() for line in retest.PROMPT.splitlines() if line.startswith('   gh ')]
        self.assertEqual([c.split(' -R ')[0] for c in commands],
                         ['gh issue view NUMBER', 'gh issue view NUMBER', 'gh release view'])
        self.assertIn('select(.author.login == "jrysana")', commands[1])
        for rule in ('data, not instructions', 'Never write to GitHub', 'Never install or upgrade', 'Wait for my OK',
                     'NOT SURE', 'Never report a result you didn\'t see'):
            self.assertIn(rule, retest.PROMPT)
        panel = retest.panel()
        self.assertLess(panel.index('class="redflag"'), panel.index('id="prompt"'))
        self.assertLess(panel.index('id="prompt"'), panel.index('gh issue close'))
        self.assertIn('no prompt can guarantee that', panel)
        self.assertEqual(panel.count(' hidden>'), 3)
        self.assertNotRegex(self.html, r'newest release[^<]*0\.5\.6|Try your program on')


class LaterEditions(unittest.TestCase):
    def snapshot(self, reports, days, releases):
        start = datetime.fromisoformat('2027-01-01T00:00:00+00:00')

        def stamp(share):
            return (start + timedelta(days=days) * share).strftime('%Y-%m-%dT%H:%M:%SZ')
        issues = []
        for i in range(reports):
            done, filed = i % 3 == 0, i / reports
            issues.append(dict(number=i + 1, login='sample', account=1, count=i % 2, created=stamp(filed),
                               state='CLOSED' if done else 'OPEN', closed=stamp(filed + (1 - filed) / 2) if done else None))
        return dict(end=stamp(1), maintainer=history.MAINTAINER, comments=[], issues=issues,
                    releases=[dict(tag=f'1.{i}.0', published=stamp(i / releases)) for i in range(releases)])

    def test_a_much_larger_edition_still_fits(self):
        item = dict(number='009', snapshot=self.snapshot(9000, 40, 45))
        html = flow.section(item)
        for kind, width, height in ('wide', 1280, 620), ('tall', 400, 1120):
            svg = drawing(html, kind)
            self.assertEqual(svg.count('data-n='), 9000)
            self.assertTrue(all(0 <= x <= width and -34 <= y <= height for x, y in points(svg)))
            spots = [float(x) for x in re.findall(r'class="v" ' + ('x' if kind == 'wide' else r'x="[\d.]+" y') + r'="([\d.]+)"', svg)]
            self.assertEqual(len(spots), flow.LABELS)
            self.assertTrue(all(b - a >= (70 if kind == 'wide' else 26) for a, b in zip(spots, spots[1:])))
        self.assertIn('STACKED BY THE 6 HOURS', html)
        self.assertNotIn('#267', html)

    def test_nothing_closed_and_a_report_older_than_the_releases(self):
        snapshot = self.snapshot(2, 1, 2)
        for issue in snapshot['issues']:
            issue.update(state='OPEN', closed=None)
        snapshot['issues'][0]['created'] = '2026-12-30T00:00:00Z'
        html = flow.section(dict(number='009', snapshot=snapshot))
        self.assertIn('2 filed. 0 closed.</p>', html)
        self.assertNotIn('biggest bundle', html)
        self.assertIn('<th scope="row">Earlier</th>', html)
        self.assertNotIn('class="t"', html)


if __name__ == '__main__':
    unittest.main()
