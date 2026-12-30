"""Every report from filing to closing. Threads are closed reports, blocks are open ones."""

from bisect import bisect_right
from collections import Counter
from datetime import datetime
from math import ceil

from . import doors
from .display import report
from .history import attribution
from .press import date

MINT, SUN = (0xa2, 0xe3, 0xd4), (0xff, 0xbf, 0x68)
LONG = 72  # hours
LABELS = 15


def hours(start, end):
    return (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds() / 3600


def tally(snapshot):
    """Count a closed report once: under the release its fix reply names, otherwise by closing time."""
    releases = snapshot['releases']
    tags, times = [r['tag'] for r in releases], [r['published'] for r in releases]

    def newest(stamp):
        index = bisect_right(times, stamp) - 1
        return tags[index] if index >= 0 else 'Earlier'

    replies = {n: tag for tag, numbers in attribution(snapshot, tags)['matched'].items() for n in numbers}
    rows = []
    for issue in sorted(snapshot['issues'], key=lambda r: (r['created'], r['number'])):
        done = issue['state'] == 'CLOSED'
        rows.append(dict(issue, filed=newest(issue['created']), replied=issue['number'] in replies,
                         under=replies.get(issue['number'], newest(issue['closed'])) if done else None))
    return ['Earlier'] + tags, rows


def tints(order, per):
    """Mint for the first sizeable bundle, sun for the last."""
    floor = max(per.values(), default=0) / 40
    ranks = [i for i, tag in enumerate(order) if per[tag] > floor] or [0]
    low, width = ranks[0], max(1, ranks[-1] - ranks[0])
    share = {tag: min(1, max(0, (i - low) / width)) for i, tag in enumerate(order)}
    return {tag: '#' + ''.join(f'{round(a + (b - a) * t):02x}' for a, b in zip(MINT, SUN)) for tag, t in share.items()}


def spread(places, need, low, high):
    """Move labels apart without changing their order."""
    need = min(need, (high - low) / max(1, len(places) - 1))
    places = [min(max(x, low), high) for x in places]
    for _ in range(600):
        for i, (a, b) in enumerate(zip(places, places[1:])):
            if b - a < need:
                middle = (a + b) / 2
                places[i], places[i + 1] = middle - need / 2, middle + need / 2
        places = [min(max(x, low), high) for x in places]
    return places


class Picture:
    """Time runs across on a desk and down on a phone. `top` and `foot` are the two rails."""

    def __init__(self, snapshot, order, rows, tall):
        self.snapshot, self.rows, self.tall = snapshot, rows, tall
        self.length, self.top, self.foot, self.lead = (1080, 128, 272, 22) if tall else (1280, 232, 520, 30)
        self.zero = min([snapshot['releases'][0]['published']] + [r['created'] for r in rows])
        self.span = max(1, hours(self.zero, snapshot['end']))
        self.per = Counter(r['under'] for r in rows if r['under'])
        self.order, self.tint = order, tints(order, self.per)

    def along(self, stamp):
        return self.place(hours(self.zero, stamp))

    def place(self, hour):
        return 14 + hour / self.span * (self.length - 28)

    def at(self, x, y):
        return f'{y:.1f} {x:.1f}' if self.tall else f'{x:.1f} {y:.1f}'

    def line(self, kind, *points):
        return f'<path class="{kind}" d="M' + 'L'.join(self.at(*p) for p in points) + '"/>'

    def text(self, kind, x, y, value, anchor='start'):
        return f'<text class="{kind}" x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}">{value}</text>'

    def threads(self):
        middle = (self.top + self.foot) / 2
        for r in self.rows:
            if r['under']:
                a, b = self.along(r['created']), self.along(r['closed'])
                # The wide drawing is the only copy of the times. The tall one points to it by number.
                facts = '' if self.tall else (f' data-from="{r["created"]}" data-to="{r["closed"]}" data-tag="{r["under"]}"'
                                             + (' data-reply' if r['replied'] else ''))
                yield (f'<path class="t" data-n="{r["number"]}"{facts} stroke="{self.tint[r["under"]]}" '
                       f'd="M{self.at(a, self.top)}C{self.at(a, middle)} {self.at(b, middle)} {self.at(b, self.foot)}"/>')

    def blocks(self):
        waiting = [r for r in self.rows if not r['under']]
        size, room = (2.45, 118) if self.tall else (3.62, 180)
        pixel = self.place(1) - self.place(0)
        self.bin = next((b for b in (1, 2, 3, 4, 6, 12) if b * pixel >= 2 * size), 24)
        slots = [int(hours(self.zero, r['created']) // self.bin) for r in waiting]
        most = max(Counter(slots).values(), default=0)
        while ceil(most / max(1, self.bin * pixel // size)) * size > room:
            size *= .95
        columns, pile = max(1, int(self.bin * pixel // size)), Counter()
        for r, slot in zip(waiting, slots):
            n = pile[slot]
            pile[slot] += 1
            x, y = self.place(slot * self.bin) + n % columns * size + .3, self.top - 5 - (n // columns + 1) * size
            if self.tall:
                x, y = y, x
            side = f'{size * .78:.2f}'.strip('0')
            facts = '' if self.tall else f' data-from="{r["created"]}" data-comments="{r["count"]}"'
            yield (f'<path class="o{" c" if r["count"] else ""}" data-n="{r["number"]}"{facts} '
                   f'd="M{x:.1f} {y:.1f}h{side}v{side}h-{side}z"/>')

    def labels(self):
        times = {r['tag']: r['published'] for r in self.snapshot['releases']}
        shown = sorted(sorted(self.per, key=lambda tag: -self.per[tag])[:LABELS], key=self.order.index)
        spots = [self.along(times.get(tag, self.zero)) for tag in shown]
        need, near, low, high = (27, 4, 14, self.length - 14) if self.tall else (74, 10, 38, self.length - 40)
        edge = self.foot + self.lead
        for tag, start, x in zip(shown, spots, spread([s + near for s in spots], need, low, high)):
            count, big = self.per[tag], ' big' if self.per[tag] >= 40 else ''
            yield self.line('lead', (start + 1, self.foot), (x, edge))
            if self.tall:
                yield self.text('n'+big, edge + 5, x + 5, count) + self.text('v', edge + 104, x + 4, tag, 'end')
            else:
                yield self.text('n'+big, x, edge + 34, count, 'middle') + self.text('v', x, edge + 55, tag, 'middle')

    def notes(self, old):
        edge = self.foot + self.lead
        x = self.place(self.span - LONG) if self.span > LONG else 0
        if self.tall:
            yield self.text('head', self.top - 4, -14, 'STILL OPEN', 'end') + self.text('head', edge + 104, -14, 'CLOSED', 'end')
            if old:
                yield (f'<path class="mark" d="M2 {x:.1f}H{self.top - 4}"/>' + self.text('say', 2, x - 27, f'{old:,} open for')
                       + self.text('say', 2, x - 11, '3 days or more ↑'))
            return
        unit = 'HOUR' if self.bin == 1 else f'{self.bin} HOURS'
        yield self.text('head', 14, 42, f'STILL OPEN / ONE BLOCK IS ONE REPORT, STACKED BY THE {unit} IT WAS FILED / BRIGHT BLOCKS HAVE A COMMENT')
        yield self.text('head', 14, edge + 88, 'CLOSED / ONE THREAD IS ONE REPORT, FROM THE HOUR IT WAS FILED TO THE HOUR IT WAS CLOSED')
        if old:
            yield (f'<path class="mark" d="M{x:.1f} 92V{self.top - 4}"/>'
                   + self.text('say', x - 10, 106, f'← {old:,} open for 3 days or more', 'end'))

    def svg(self, old):
        posts = [self.line('post', (self.along(r['published']), self.top), (self.along(r['published']), self.foot))
                 for r in self.snapshot['releases']]
        rails = [self.line('rail', (0, y), (self.length, y)) for y in (self.top, self.foot)]
        marks = posts + [*self.threads(), *self.blocks()] + rails + [*self.labels(), *self.notes(old)]
        kind, box = ('tall', f'0 -34 400 {self.length + 40}') if self.tall else ('wide', f'0 26 1280 {self.foot + 100}')
        closed = sum(self.per.values())
        return f'''<svg class="flow {kind}" viewBox="{box}" role="img" aria-label="{closed:,} closed reports as threads from filing to closing, {len(self.rows) - closed:,} open ones stacked by filing time. The table below has the counts.">{''.join(marks)}</svg>'''


def table(order, rows, per):
    columns = [tag for tag in order if per[tag]]
    pairs = Counter((r['filed'], r['under']) for r in rows)
    peak = max((n for (_, under), n in pairs.items() if under), default=1)
    body = []
    for tag in order:
        filed = sum(n for (window, _), n in pairs.items() if window == tag)
        if not filed and tag == 'Earlier':
            continue
        cells = ''.join(f'<td class="w{ceil((pairs[tag, c] / peak) ** .5 * 9)}">{pairs[tag, c]}</td>' if pairs[tag, c] else
                        f'<td class="z">{"" if order.index(c) < order.index(tag) else "·"}</td>' for c in columns)
        body.append(f'<tr><th scope="row">{tag}</th>{cells}<td class="left">{pairs[tag, None]}</td><td>{filed}</td></tr>')
    closed = sum(per.values())
    return f'''<div class="tablebox" tabindex="0" role="region" aria-label="Filed and closed by release"><table class="woven">
<caption>Rows: the newest release when a report was filed. Columns: the release its closing counts under.</caption>
<thead><tr><th scope="col">Filed under</th>{''.join(f'<th scope="col">{c}</th>' for c in columns)}<th scope="col">Still open</th><th scope="col">Filed</th></tr></thead>
<tbody>{''.join(body)}</tbody>
<tfoot><tr><th scope="row">Closed</th>{''.join(f'<td>{per[c]}</td>' for c in columns)}<td class="left">{len(rows) - closed:,}</td><td>{len(rows):,}</td></tr></tfoot></table></div>'''


def facts(item, rows, old, quiet):
    latest = item['snapshot']['releases'][-1]['tag']
    output = []
    minutes = {r['number']: int(hours(r['created'], r['closed']) * 60) for r in rows if r['replied']}
    if minutes:
        best = min(minutes.values())
        quick = [r for r in rows if minutes.get(r['number']) == best]
        names = ' and '.join(f'“Fixed in {tag}”' for tag in dict.fromkeys(r['under'] for r in quick))
        length = f'{best} min' if best < 120 else f'{best // 60} hours'
        output.append(f'''<b>{length}</b> from filing to closing for {' and '.join(report(r['number']) for r in quick)}. The maintainer’s {'reply says' if len(quick) == 1 else 'replies say'} {names}. No other report with such a reply closed faster.''')
    if old:
        output.append(f'''<b>{old:,}</b> reports had been open for 3 days or more at the capture. {quiet:,} of them had no comment. Is one yours? Try your program on {latest}. If the result has changed, say so in the thread.''')
    example = doors.CLOSED if doors.active(item) else ''
    output.append(f'''<b>Closed is not always fixed.</b> {example}And a row shows when a report was filed, not which version had the bug.''')
    return '<div class="facts">' + ''.join(f'<p>{text}</p>' for text in output) + '</div>'


def section(item):
    snapshot = item['snapshot']
    order, rows = tally(snapshot)
    waiting = [r for r in rows if not r['under'] and hours(r['created'], snapshot['end']) >= LONG]
    old, quiet = len(waiting), sum(not r['count'] for r in waiting)
    wide, tall = (Picture(snapshot, order, rows, shape) for shape in (False, True))
    closed, replied = sum(wide.per.values()), sum(r['replied'] for r in rows)
    lead = ''
    if closed:
        tag, most = max(wide.per.items(), key=lambda pair: pair[1])
        lead = f' Follow a thread from filing to closing. The biggest bundle so far belongs to {tag}: {most:,} {"report" if most == 1 else "reports"}.'
    return f'''<section class="on-dark section" id="reports" data-end="{snapshot['end']}"><div class="wrap">
<p class="kicker">Every report &nbsp; / &nbsp; {date(wide.zero)} to {date(snapshot['end'])}</p><h2>Where did all the reports go?</h2>
<p class="intro">{len(rows):,} filed. {closed:,} closed.{lead}</p>
<div id="yours" class="interactive" hidden><label for="who">Find your reports</label><input type="search" id="who" list="names" placeholder="GitHub name or #number" autocomplete="off"><datalist id="names"></datalist>
<p id="told" role="status"></p></div>
{wide.svg(old)}{tall.svg(old)}
<p class="note">Each block is an open report. Bright ones have a comment. Each thread is a closed report and ends when it was closed. The count uses the release named in the maintainer’s “Fixed in” reply ({replied:,} reports), otherwise the newest release at closing time ({closed - replied:,}).</p>
{facts(item, rows, old, quiet)}{table(order, rows, wide.per)}</div></section>'''
