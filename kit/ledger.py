"""One observation per issue and cutoff. When filed, still open and named as fixed are separate axes."""

from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import datetime
from html import escape as h

from . import doors, features, flow, people
from .display import link, report
from .history import attribution
from .press import date


def compare(previous, current):
    old = {r['number']: r for r in previous['issues']}
    releases = current['releases']
    times = [r['published'] for r in releases]
    tags = [r['tag'] for r in releases]
    named = set(attribution(current, tags)['openWithReply'])
    rows = []
    for issue in current['issues']:
        number = issue['number']
        start = old.pop(number, None)
        before = start['state'].lower() if start else ('new' if issue['created'] > previous['end'] else 'unseen')
        after = issue['state'].lower()
        index = bisect_right(times, issue['created']) - 1
        tag = tags[index] if index >= 0 else 'Earlier'
        rows.append(dict(issue, tag=tag, before=before, after=after, named=number in named,
                         comments=start is not None and issue['count'] != start['count']))
    return rows, old


def bar(value, total):
    return (f'<svg class="bar" aria-hidden="true" viewBox="0 0 {max(1, total)} 8" preserveAspectRatio="none">'
            f'<rect width="{value}" height="8" rx="1"/></svg>')


def lasted(start, end):
    minutes = int((datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds()) // 60
    days, hours = divmod(minutes // 60, 24)
    return f'{days} d {hours} h' if days else f'{hours} h {minutes % 60:02} min'


def tower(index, tag, count, peak, first):
    # Lights in 001, parcels in 002. A mark is one report, not a percent.
    columns = max(8, int((peak / 4) ** .5) + 1)
    height = max(12, (peak + columns - 1) // columns + 1)
    if first:
        marks = ''.join(f'<circle cx="{i % columns + .5}" cy="{height - .5 - i // columns}" r=".37"/>' for i in range(count))
    else:
        path = ''.join(f'M{i % columns} {height - 1 - i // columns}h.78v.78h-.78z' for i in range(count))
        marks = f'<path d="{path}"/>'
    return f'''<a href="#cohort-{index}" class="tower" aria-label="{tag}, {count} open reports">
<b>{count}</b><svg class="lamps" aria-hidden="true" viewBox="0 0 {columns} {height}">{marks}</svg>
{bar(count, peak)}<span>{tag}</span></a>'''


def figures(length, entries, peak):
    """One line of numbers. The bar is as long as the reports filed, split into closed and open."""
    opened = [r for r in entries if r['after'] == 'open']
    closed, replied = len(entries) - len(opened), sum(r['named'] for r in opened)
    split = '' if peak is None else (f'<svg class="split" aria-hidden="true" viewBox="0 0 {max(1, peak)} 8" preserveAspectRatio="none">'
                                     f'<rect class="done" width="{closed}" height="8"/><rect class="left" x="{closed}" width="{len(opened)}" height="8"/></svg>')
    return f'''<span class="span">{length}</span><span class="load">{split}</span><span class="reply">{f'{replied} with a fix reply' if replied else ''}</span>
<span class="sum"><b>{len(entries):,}</b> <small>filed</small></span><span class="sum done"><b>{closed:,}</b> <small>closed</small></span>
<span class="sum left"><b>{len(opened):,}</b> <small>open</small></span>'''


def berth(index, tag, length, entries, peak, previous):
    """A release and, inside, the people whose reports from that time are still open."""
    opened = [r for r in entries if r['after'] == 'open']
    line = f'<b class="name">{tag}</b>' + figures(length, entries, peak)
    if not opened:
        return f'<div class="berth" id="cohort-{index}"><div class="line">{line}<span></span></div></div>'
    groups = defaultdict(list)
    for issue in opened:
        groups[issue['login']].append(issue['number'])
    links = ''.join(f'<li><b>{h(name)}</b> ' + ' '.join(map(report, sorted(group))) + '</li>'
                    for name, group in sorted(groups.items(), key=lambda pair: pair[0].casefold()))
    carried = '' if not previous else f' {sum(r["before"] == "open" for r in opened):,} were already open in Edition {previous}.'
    accounts = '1 account' if len(groups) == 1 else f'{len(groups)} accounts'
    return f'''<details class="berth" id="cohort-{index}"><summary class="line">{line}<span class="switch" aria-hidden="true"></span></summary>
<p>{len(opened):,} open from {accounts}.{carried}</p><ul class="ids">{links}</ul></details>'''


def windows(item, rows, tags, previous=None):
    releases = item['snapshot']['releases']
    starts = [r['published'] for r in releases]
    end = item['snapshot']['end']
    lengths = [lasted(a, b) for a, b in zip(starts, starts[1:]+[end])]
    elapsed = lasted(starts[0], end)
    if tags[0] == 'Earlier':
        lengths.insert(0, 'Unknown')
        elapsed = 'Unknown'
    groups = defaultdict(list)
    for row in rows:
        groups[row['tag']].append(row)
    counts = {tag: sum(r['after'] == 'open' for r in groups[tag]) for tag in tags}
    peak = max(counts.values(), default=0)
    most = max(map(len, groups.values()), default=0)
    first = previous is None
    towers, berths = [], []
    for i, (tag, length) in enumerate(zip(tags, lengths, strict=True)):
        towers.append(tower(i, tag, counts[tag], peak, first))
        berths.append(berth(i, tag, length, groups[tag], most, previous))
    caveat = ' Edition 001 saved only some of the comments, so it may miss replies.' if first else ''
    return f'''<div class="quay freight">{''.join(towers)}</div>
<div class="underplot"><span>Earliest filings</span><span>Open at {h(end)} / latest filings →</span></div>
<div class="berths" id="windows"><h3>What happened to the reports from each release?</h3>
<p>Each bar shows the reports filed while that release was the newest: <b class="done">closed</b> and <b class="left">still open</b> on {date(end)}. Open a row to see whose they are.</p>
<div class="line head" aria-hidden="true"><span>Release</span><span>Newest for</span><span></span><span></span><span>Filed</span><span>Closed</span><span>Open</span><span></span></div>
{''.join(berths)}<div class="line total"><b class="name">Total</b>{figures(elapsed, rows, None)}<span></span></div>
<p class="note">{tags[-1]} was still the newest release at the capture. A fix reply is a maintainer’s comment that starts with “Fixed in” and names a release. A report can have one and still be open.{caveat}</p></div>'''


def signed(value):
    return f'+{value:,}' if value > 0 else f'−{-value:,}' if value else '0'


def pointers(rows, shown=6):
    """Straight to the reports in this edition's ledger. A long list ends in the people section."""
    numbers = sorted(r['number'] for r in rows)
    more = f' and {len(numbers) - shown:,} more under <a href="#board">People</a>' if len(numbers) > shown else ''
    return ' '.join(f'<a href="#report-{n}">#{n}</a>' for n in numbers[:shown]) + more


def movement(rows, missing, previous, current):
    """An account of two readings. Earlier balance, differences, later balance: each column adds up."""
    groups = defaultdict(list)
    for row in rows:
        groups[row['before'], row['after']].append(row)
    count = Counter({key: len(group) for key, group in groups.items()})
    gone = Counter(issue['state'].lower() for issue in missing.values())
    first, last = previous['number'], current['number']

    def balance(kind, edition, opened, closed):
        end = edition['snapshot']['end']
        return f'''<tr class="{kind}" role="row"><th scope="row" role="rowheader" abbr="Edition {edition['number']}"><b>Edition {edition['number']}</b>
<small>Reading ended <time datetime="{end}">{date(end)}, <span>{end[11:19]} UTC</span></time></small>
<small>{opened + closed:,} in total</small></th>
<td class="left" role="cell" data-label="Open">{opened:,}</td><td class="done" role="cell" data-label="Closed">{closed:,}</td></tr>'''

    def change(short, label, opened, closed, detail=''):
        # The short name keeps a list of links out of the header a screen reader repeats.
        detail = f'\n<small>{detail}</small>' if detail else ''
        return (f'<tr role="row"><th scope="row" role="rowheader" abbr="{short}">{label}{detail}</th>\n'
                f'<td class="left" role="cell" data-label="Open">{signed(opened)}</td>'
                f'<td class="done" role="cell" data-label="Closed">{signed(closed)}</td></tr>')

    fresh, early = (count[state, 'open'] + count[state, 'closed'] for state in ('new', 'unseen'))
    quick, shut, back = groups['new', 'closed'], groups['open', 'closed'], groups['closed', 'open']
    changes = [change(f'Filed after {first}', f'<b>{fresh:,}</b> filed after the {first} reading ended', count['new', 'open'], count['new', 'closed'],
                      'Already closed: ' + pointers(quick) if quick else ''),
               change('Open, then closed', f'Open in {first}, closed in {last}', -len(shut), len(shut), pointers(shut)),
               change('Closed, then open', f'Closed in {first}, open in {last}', len(back), -len(back), pointers(back))]
    if early:
        changes.append(change(f'Not in {first}', f'<b>{early:,}</b> filed by the end of the {first} reading, but not in it',
                              count['unseen', 'open'], count['unseen', 'closed'],
                              pointers(groups['unseen', 'open'] + groups['unseen', 'closed'])))
    if missing:
        changes.append(change(f'Not seen in {last}', f'<b>{len(missing):,}</b> in {first}, not seen in {last}', -gone['open'], -gone['closed']))
    before = [sum(count[state, after] for after in ('open', 'closed')) + gone[state] for state in ('open', 'closed')]
    after = [sum(r['after'] == state for r in rows) for state in ('open', 'closed')]
    absent = ''
    if missing:
        # The state is the earlier one. We don't know the later one.
        lists = ''.join(f'<p>{state.capitalize()} in the {first} reading: ' +
                        ' '.join(report(n) for n in sorted(missing) if missing[n]['state'].lower() == state) + '</p>'
                        for state in ('open', 'closed') if gone[state])
        absent = f'<details><summary>{len(missing):,} no longer observed. Not counted as closures.</summary>{lists}</details>'
    # Large text turns the rows into blocks. The roles keep it a table for screen readers.
    return f'''<div class="reckoning"><table class="balance" role="table"><caption>What changed from {first} to {last}</caption>
<thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader">Reports</th><th scope="col" role="columnheader" class="left">Open</th><th scope="col" role="columnheader" class="done">Closed</th></tr></thead>
<tbody role="rowgroup">{balance('then', previous, *before)}{''.join(changes)}{balance('now', current, *after)}</tbody></table></div>
<p class="note">Open both times: {count['open', 'open']:,}. Closed both times: {count['closed', 'closed']:,}. A reading goes through the tracker page by page, so it isn’t a single moment. Closed doesn’t mean fixed, and the tracker may have moved on since.</p>{absent}'''


def neighbours(site, item):
    """Only offer an issue link where the other capture actually contains it."""
    readings = []
    for number, edition in site.editions.items():
        if item['previous'] == number or edition['previous'] == item['number']:
            label = '← '+number if number < item['number'] else number+' →'
            readings.append((number, label, {row['number'] for row in edition['snapshot']['issues']}))
    return readings


def matrix_nav(readings):
    return ' / '.join(link('../'+number+'/#matrix', 'Matrix '+label) for number, label, _ in readings)


def board(site, item, rows, tags, readings):
    links = {}
    for card in item['cards']:
        if card['issue'] and card['kind'] not in ('profile', 'correction'):
            links.setdefault(card['issue'], 'card-'+card['id'])
    if doors.active(item):
        links.update({n: 'journey-'+str(n) for n in doors.THREADS})
    if feature := features.selected(item):
        links.update({n: f'journey-{n}' for n in feature.journeys})
    stories = {p['name'] for p in site.editions['001']['people']}
    return people.section(item, rows, tags, readings, links, stories)


def original(site, item):
    current = item['snapshot']
    readings = neighbours(site, item)
    rows, _ = compare({'issues': [], 'end': current['end']}, current)
    for row in rows:
        row['before'] = 'first'

    tags = [r['tag'] for r in current['releases']]
    return f'''<section class="on-dark section" id="matrix"><div class="wrap">
<p class="kicker">The filing tide / Edition 001</p><h2>570 lights still on.</h2>
<p class="reading">Each light is an open report in the 29 December capture. A window is the release current when it was filed, not necessarily the version tested. Narrow screens show bars.</p>
<p><a href="#board">Find a person or report ↓</a> &nbsp; {matrix_nav(readings)}</p>
{windows(item, rows, tags)}<div class="endlinks"><a href="../../observatory.html#tide">Original chart and method →</a>
<a class="button" href="../../observatory.html#board">Meet the reporters →</a></div></div></section>{board(site, item, rows, tags, readings)}'''


def census(site, previous, item):
    readings = neighbours(site, item)
    current = item['snapshot']
    rows, missing = compare(previous['snapshot'], current)
    tags = [r['tag'] for r in current['releases']]
    if any(r['tag'] == 'Earlier' for r in rows):
        tags.insert(0, 'Earlier')
    opened = [r for r in rows if r['after'] == 'open']
    carried = [r for r in opened if r['before'] == 'open']
    return f'''{flow.section(item)}<section class="on-dark section" id="matrix"><div class="wrap" id="tide">
<div class="duo"><div><p class="kicker">The filing tide / {previous['number']} → {item['number']}</p><h2>{len(opened):,} open.<br>{len(carried):,} carried over.</h2>
<p>Of the reports open at both readings, {sum(r['comments'] for r in carried):,} had a different number of comments. The two captures can’t tell us every event in between.</p>
<p>{matrix_nav(readings)} / <a href="#board">Find a person or report ↓</a></p></div>
<div>{movement(rows, missing, previous, item)}</div></div>
<p class="reading">One square per open report. Choose a release to see who filed what. The release was current when the report arrived, not necessarily when a problem began. Narrow screens show bars instead.</p>
{windows(item, rows, tags, previous['number'])}</div></section>{board(site, item, rows, tags, readings)}'''
