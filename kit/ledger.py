"""One observation per issue and cutoff. When filed, still open and named as fixed are separate axes."""

from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import datetime
from html import escape as h

from . import doors, flow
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


def movement(rows, missing, previous, current):
    transitions = Counter((r['before'], r['after']) for r in rows)
    first, last = previous['number'], current['number']
    absent = ''
    if missing:
        absent = (f'<details><summary>{len(missing):,} no longer observed. Not counted as closures.</summary><p>' +
                  ' '.join(map(report, sorted(missing))) + '</p></details>')
    changes = []
    for state, label in [('open', 'Open'), ('closed', 'Closed'), ('new', 'Filed since'), ('unseen', 'Earlier, not captured')]:
        opened, closed = transitions[state, 'open'], transitions[state, 'closed']
        if opened or closed:
            changes.append(f'<tr><th scope="row">{label}</th><td>{opened:,}</td><td>{closed:,}</td></tr>')
    return f'''<div class="tablebox transitions" tabindex="0" role="region" aria-label="Earlier and later status"><table>
<caption>Where the reports went</caption><thead><tr><th scope="col">At {first}</th><th scope="col">Open at {last}</th>
<th scope="col">Closed at {last}</th></tr></thead><tbody>{''.join(changes)}</tbody></table></div>{absent}'''


def reporter_matrix(people, tags, noun):
    head = ''.join(f'<th scope="col">{tag}</th>' for tag in tags)
    body = []
    for account, entries in people:
        counts = Counter(row['tag'] for row in entries if row['after'] == 'open')
        if counts:
            cells = ''.join(f'<td>{counts[tag]}</td>' if counts[tag] else '<td class="zero">·</td>' for tag in tags)
            name = link(f'#account-{account}', entries[0]['login'])
            body.append(f'<tr><th scope="row">{name}</th>{cells}<td>{sum(counts.values())}</td></tr>')
    return f'''<details id="people-matrix" open><summary>Reporter × release matrix / {len(body)} {noun} with open reports</summary>
<div class="tablebox heat" tabindex="0" role="region" aria-label="Open reports by filing release and account"><table>
<caption>All open reports by filing window. A dot means zero. Choose a reporter to see their reports below.</caption>
<thead><tr><th scope="col">Reporter</th>{head}<th scope="col">Total</th></tr></thead><tbody>{''.join(body)}</tbody></table></div></details>'''


def ledger_row(account, entries, index, maxima, links, matched, readings):
    name = h(entries[0]['login'])
    groups = defaultdict(list)
    for row in entries:
        groups[row['tag'], row['before'], row['after']].append(row['number'])
    items = []
    for (tag, before, after), numbers in groups.items():
        start = {'new': 'filed since', 'unseen': 'not seen'}.get(before, before)
        journey = after if before == 'first' else f'{start} → {after}'

        def jump(number):
            follow = ' '+link('#'+links[number], 'story') if number in links else ''
            mark = ' <strong>match</strong>' if number in matched else ''
            other = ''.join(' '+link(f'../{serial}/#report-{number}', label)
                            for serial, label, seen in readings if number in seen)
            return f'<span id="report-{number}">{report(number)}{mark}{follow}{other}</span>'

        items.append(f'<li data-tag="{tag}" data-from="{before}" data-to="{after}"><b>{tag} / {journey}</b> '
                     + ' '.join(jump(n) for n in sorted(numbers)) + '</li>')
    open_tags = [r['tag'] for r in entries if r['after'] == 'open']
    count = sum(r['number'] in matched for r in entries)
    return f'''<details class="reporter" id="account-{account}" data-open="{len(open_tags)}" data-matches="{count}">
<summary><span class="rank">{index}</span><b class="who">{name}</b>
<span class="score good">{bar(count, maxima[0])}<strong>{count}</strong><span>matched</span></span>
<span class="score">{bar(len(open_tags), maxima[1])}<strong>{len(open_tags)}</strong><span>open</span></span>
<span class="since"><span class="sr-only">Earliest open window: </span>{open_tags[0] if open_tags else 'None'}</span>
<span class="switch" aria-hidden="true"></span></summary>
<div class="entry"><ul class="ids">{''.join(items)}</ul></div></details>'''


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


def ledger(item, rows, tags, readings):
    first = item['number'] == '001'

    accounts, links = defaultdict(list), {}
    for card in item['cards']:
        if card['issue'] and card['kind'] not in ('profile', 'correction'):
            links.setdefault(card['issue'], 'card-'+card['id'])
    if doors.active(item):
        links.update({n: 'journey-'+str(n) for n in doors.THREADS})
    keys = {}
    for row in sorted(rows, key=lambda x: (x['created'], x['number'])):
        uid = keys.setdefault(row['login'], 'name-'+str(row['number'])) if first else row['account']
        accounts[uid].append(row)
    replies = attribution(item['snapshot'], [r['tag'] for r in item['releases']]) if first else item['delta']
    matched = {n for matches in replies['matched'].values() for n in matches}

    def key(pair):
        _, entries = pair
        return (-sum(r['number'] in matched for r in entries), -sum(r['after'] == 'open' for r in entries),
                entries[0]['login'].casefold())
    people = sorted(accounts.items(), key=key)
    maxima = tuple(max(-key(p)[i] for p in people) for i in (0, 1))
    panels = ''.join(ledger_row(uid, group, i, maxima, links, matched, readings) for i, (uid, group) in enumerate(people, 1))
    choices = ''.join(f'<option>{tag}</option>' for tag in tags)
    noun = 'names' if first else 'accounts'
    guide = ('Edition 001 recorded public names, not account IDs. We group exact spellings in this reading only.' if first else
             f'Each line shows the filing window and the state at Editions {item["previous"]} → {item["number"]}. “Filed since” means after the earlier cutoff.')
    states = [('first-open', 'Open'), ('first-closed', 'Closed')] if first else [
        ('open-open', 'Open both times'), ('open-closed', 'Open → closed'), ('closed-open', 'Closed → open'),
        ('closed-closed', 'Closed both times'), ('new-open', 'Filed since → open'), ('new-closed', 'Filed since → closed'),
        ('unseen-open', 'Not seen → open'), ('unseen-closed', 'Not seen → closed')]
    routes = ''.join(f'<option value="{code}">{label}</option>' for code, label in states)
    arrows = 'Use the arrows beside a report to follow its number into another edition.' if readings else ''
    return f'''<section class="wrap section" id="board"><div class="duo"><div><p class="kicker">People / The ledger</p>
<h2>{len(people)} {noun}.<br>Find a report.</h2></div><div><p>{guide} {arrows}</p>
<p class="note">Matched counts closed reports with a qualifying reply for one new release. Open covers all windows. Bars use their column maximum. These are not ratings. We follow reports by number, not by name.</p></div></div>
{reporter_matrix(people, tags, noun)}
<div id="filters" class="interactive" hidden>
<label>Reporter or issue<input type="search" id="find" autocomplete="off" placeholder="Name or #number"></label>
<label>Filed under<select id="when"><option value="">All windows</option>{choices}</select></label>
<label>Journey<select id="route"><option value="">Any status</option>{routes}</select></label>
<label>Order by<select id="sort"><option value="matches">Fix replies</option><option value="open">Open reports</option><option value="name">Account name</option></select></label>
<button type="button" id="clear">Clear</button></div><p id="visible" class="note" aria-live="polite"></p>
<div class="guide" aria-hidden="true"><span>No.</span><span>Reporter</span><span>Matched / {maxima[0]} max</span><span>Open / {maxima[1]} max</span><span>Earliest</span></div>
<div id="ledger" data-noun="{noun}">{panels}</div></section>'''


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
<p><a href="#board">Find a reporter ↓</a> &nbsp; <a href="#filters" class="filter-link" hidden>Search by issue ↓</a> &nbsp; {matrix_nav(readings)}</p>
{windows(item, rows, tags)}<div class="endlinks"><a href="../../observatory.html#tide">Original chart and method →</a>
<a class="button" href="../../observatory.html#board">Meet the reporters →</a></div></div></section>{ledger(item, rows, tags, readings)}'''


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
<p>{matrix_nav(readings)} / <a href="#board">Find a reporter ↓</a> <a href="#filters" class="filter-link" hidden>Search by issue ↓</a></p></div>
<div>{movement(rows, missing, previous, item)}</div></div>
<p class="reading">One square per open report. Choose a release to see who filed what. The release was current when the report arrived, not necessarily when a problem began. Narrow screens show bars instead.</p>
{windows(item, rows, tags, previous['number'])}</div></section>{ledger(item, rows, tags, readings)}'''
