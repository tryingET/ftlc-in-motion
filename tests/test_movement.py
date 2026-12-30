"""Check what a reader can add up, including when a capture misses reports."""

import re
import unittest

from kit import journal, ledger
from kit.common import ROOT


EARLY = '2026-01-01T00:00:00Z'
CUTOFF = '2026-01-02T00:00:00Z'
LATER = '2026-01-02T00:00:01Z'


def issue(number, state='OPEN', created=EARLY):
    return dict(number=number, state=state, created=created, count=0)


def statement(prior, current):
    a = dict(end=CUTOFF, issues=prior)
    b = dict(end='2026-01-02T00:01:00Z', issues=current, comments=[],
             releases=[dict(tag='1.0.0', published=EARLY)])
    return ledger.movement(*ledger.compare(a, b), dict(number='008', snapshot=a), dict(number='009', snapshot=b))


class ReadingChanges(unittest.TestCase):
    def check_table(self, html, expected):
        self.assertEqual(re.findall(r'<th scope="col"[^>]*>([^<]+)</th>', html), ['Reports', 'Open', 'Closed'])
        rows = re.findall(r'<tr[^>]*><th scope="row"[^>]*>(.*?)</th>(.*?)</tr>', html, re.S)
        self.assertEqual(len(rows), len(expected))
        names = re.findall(r'<th scope="row"[^>]+abbr="([^"<>]+)"', html)
        self.assertEqual(len(set(names)), len(rows))
        values = []
        for (heading, cells), (description, opened, closed) in zip(rows, expected):
            self.assertIn(description, re.sub('<[^>]+>', '', heading))
            self.assertEqual(re.findall(r'<td[^>]*data-label="([^"]+)"', cells), ['Open', 'Closed'])
            pair = re.findall(r'<td[^>]*>([^<]+)</td>', cells)
            self.assertEqual(pair, [opened, closed], description)
            values.append([int(n.replace(',', '').replace('−', '-')) for n in pair])
        self.assertEqual(list(map(sum, zip(*values[:-1]))), values[-1])
        for i in [0, -1]:
            self.assertIn(f'{sum(values[i]):,} in total', rows[i][0])
        return [heading for heading, _ in rows]

    def test_existing_reports_closed_in_second_reading(self):
        site = journal.read(ROOT)
        html = ledger.census(site, site.editions['001'], site.editions['002'])
        panel = html.split('<table class="balance"')[1].split('</table>')[0]
        headings = self.check_table(panel, [
            ('Edition 001', '570', '507'), ('502 filed after the 001 reading ended', '+502', '0'),
            ('Open in 001, closed in 002', '−2', '+2'), ('Closed in 001, open in 002', '0', '0'),
            ('Edition 002', '1,070', '509')])
        for index, (stamp, visible) in enumerate([('2026-12-29T15:57:28Z', '29 Dec 2026, 15:57:28 UTC'),
                                                  ('2026-12-30T10:16:23Z', '30 Dec 2026, 10:16:23 UTC')]):
            heading = headings[0 if index == 0 else -1]
            self.assertIn(f'datetime="{stamp}"', heading)
            self.assertIn("Reading ended " + visible, re.sub('<[^>]+>', '', heading))
        self.assertNotIn('#report-', headings[1])
        for number in [853, 984]:
            self.assertIn(f'href="#report-{number}"', headings[2])
            self.assertEqual(html.count(f'id="report-{number}"'), 1)
        self.assertIn('Open both times: 568. Closed both times: 507.', html)

    def test_new_reports_already_closed_do_not_transfer_out_of_previous_open(self):
        old = [issue(1), issue(2, 'CLOSED')]
        html = statement(old, old + [issue(3, created=LATER), issue(4, 'CLOSED', LATER)])
        headings = self.check_table(html, [
            ('Edition 008', '1', '1'), ('2 filed after the 008 reading ended', '+1', '+1'),
            ('Open in 008, closed in 009', '0', '0'), ('Closed in 008, open in 009', '0', '0'),
            ('Edition 009', '2', '2')])
        self.assertIn('Already closed:', headings[1])
        self.assertIn('href="#report-4"', headings[1])
        self.assertNotIn('#report-3', html)
        self.assertIn('Open both times: 1. Closed both times: 1.', html)

    def test_unobserved_at_either_end_and_reopened(self):
        old = [issue(1), issue(2), issue(3), issue(4, 'CLOSED'), issue(5, 'CLOSED')]
        now = [issue(1, 'CLOSED'), issue(4), issue(6, created=CUTOFF), issue(7, 'CLOSED')]
        html = statement(old, now)
        headings = self.check_table(html, [
            ('Edition 008', '3', '2'), ('0 filed after the 008 reading ended', '0', '0'),
            ('Open in 008, closed in 009', '−1', '+1'), ('Closed in 008, open in 009', '+1', '−1'),
            ('2 filed by the end of the 008 reading, but not in it', '+1', '+1'), ('3 in 008, not seen in 009', '−2', '−1'),
            ('Edition 009', '2', '2')])
        self.assertIn('href="#report-4"', headings[3])
        self.assertIn('href="#report-6"', headings[4])
        self.assertIn('Not counted as closures', html)
        groups = re.findall(r'<p>(Open|Closed) in the 008 reading: (.*?)</p>', html)
        self.assertEqual({label: re.findall(r'/issues/(\d+)', links) for label, links in groups},
                         {'Open': ['2', '3'], 'Closed': ['5']})
        for number in (2, 3, 5):
            self.assertIn(f'/issues/{number}"', html)
            self.assertNotIn(f'#report-{number}', html)

    def test_no_longer_observed_only_previously_closed(self):
        html = statement([issue(1, 'CLOSED')], [])
        self.check_table(html, [
            ('Edition 008', '0', '1'), ('0 filed after the 008 reading ended', '0', '0'),
            ('Open in 008, closed in 009', '0', '0'), ('Closed in 008, open in 009', '0', '0'),
            ('1 in 008, not seen in 009', '0', '−1'), ('Edition 009', '0', '0')])
        self.assertIn('href="https://github.com/rysana-os/ftlc/issues/1"', html)
        self.assertNotIn('#report-1', html)
        self.assertIn('Closed in the 008 reading:', html)
        self.assertNotIn('Open in the 008 reading:', html)

    def test_no_activity_and_long_lists(self):
        html = statement([], [])
        self.assertEqual(html.count('>0</td>'), 10)
        self.assertNotIn('<a ', html)
        many = statement([], [issue(n, 'CLOSED', LATER) for n in range(8, 0, -1)])
        self.assertEqual(re.findall(r'href="#report-(\d+)"', many), list('123456'))
        self.assertIn('2 more under <a href="#board">', many)
