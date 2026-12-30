"""Everyone who filed a report. A stack per person on the quay, and a card with that person's reports."""

from collections import Counter, defaultdict
from html import escape as h
from math import ceil, sqrt

from .display import link, report
from .flow import hours, tally
from .press import MONTHS

CRATE = 11
WIDEST = 28  # crates, so the biggest stack still fits a phone


def stamp(text):
    return f'{int(text[8:10])} {MONTHS[int(text[5:7]) - 1]} at {text[11:16]} UTC'


def waited(start, end):
    minutes = int(hours(start, end) * 60)
    if minutes < 60:
        return f'{minutes} min' if minutes else 'less than a minute'
    return f'{minutes // 60} h {minutes % 60} min' if minutes < 1440 else f'{minutes // 1440} d {minutes % 1440 // 60} h'


def gather(rows, first):
    """By account. Edition 001 saved public names only, so there we group exact spellings."""
    accounts, keys = defaultdict(list), {}
    for row in sorted(rows, key=lambda r: (r['created'], r['number'])):
        accounts[keys.setdefault(row['login'], 'name-'+str(row['number'])) if first else row['account']].append(row)
    people = [dict(uid=uid, name=group[0]['login'], rows=group, open=[r for r in group if r['after'] == 'open'],
                   closed=[r for r in group if r['after'] == 'closed'], new=[r for r in group if r['before'] == 'new'])
              for uid, group in accounts.items()]
    return sorted(people, key=lambda p: (-len(p['rows']), p['name'].casefold()))


def tale(person, end, previous):
    """Only times and counts from the capture. No judgement."""
    group, opened, closed, new = (person[key] for key in ('rows', 'open', 'closed', 'new'))
    start = stamp(group[0]['created'])
    if len(group) == 1:
        row = group[0]
        fate = f'It had been open for {waited(row["created"], end)} at the capture.' if opened else f'It was closed after {waited(row["created"], row["closed"])}.'
        return f'One report, filed on {start}. {fate}'
    text = [f'{len(group):,} reports. The first came on {start}.']
    text.append('All are closed.' if not opened else 'All are still open.' if not closed else f'{len(closed):,} closed, {len(opened):,} open.')
    if closed:
        quick = min(closed, key=lambda r: (hours(r['created'], r['closed']), r['number']))
        text.append(f'Quickest to close: {report(quick["number"])}, after {waited(quick["created"], quick["closed"])}.')
    if opened:
        text.append(f'Longest open: {report(opened[0]["number"])}, for {waited(opened[0]["created"], end)}.')
    if new:
        text.append(f'{"All" if len(new) == len(group) else format(len(new), ",")} arrived after Edition {previous}.')
    return ' '.join(text)


def threads(person, zero, end, times):
    """The big picture again, for one person."""
    wide, top, foot, size = 900, 74, 168, 8
    span = max(1, hours(zero, end))

    def x(moment):
        return 6 + hours(zero, moment) / span * (wide - 12)
    while person['open'] and ceil(max(Counter(int(x(r['created']) // (size * 3)) for r in person['open']).values()) / 3) * size > 68:
        size *= .9
    pile = max(Counter(int(x(r['created']) // (size * 3)) for r in person['open']).values(), default=0)
    roof = top - 8 - ceil(pile / 3) * size
    posts = ''.join(f'M{x(t):.0f} {top}V{foot}' for t in times)
    lines = ''.join(f'<path class="t" d="M{x(r["created"]):.0f} {top}C{x(r["created"]):.0f} {(top + foot) / 2:.0f} '
                    f'{x(r["closed"]):.0f} {(top + foot) / 2:.0f} {x(r["closed"]):.0f} {foot}"/>' for r in person['closed'])
    slots, crates, side = Counter(), '', f'{size * .8:.1f}'
    for r in person['open']:
        slot = int(x(r['created']) // (size * 3))
        n = slots[slot]
        slots[slot] += 1
        crates += f'M{slot * size * 3 + n % 3 * size:.1f} {top - 3 - (n // 3 + 1) * size:.1f}h{side}v{side}h-{side}z'
    label = f'{len(person["open"]):,} open as blocks at their filing time, {len(person["closed"]):,} closed as threads from filing to closing'
    return f'''<svg class="mine" role="img" aria-label="{label}" viewBox="0 {roof:.0f} {wide} {foot + 32 - roof:.0f}"><path class="post" d="{posts}"/>{lines}{f'<path class="o" d="{crates}"/>' if crates else ''}
<path class="rail" d="M0 {top}H{wide}M0 {foot}H{wide}"/><text x="0" y="{foot + 26}">{stamp(zero)[:6].strip()}</text><text x="{wide}" y="{foot + 26}" text-anchor="end">{stamp(end)[:6].strip()}</text></svg>'''


def lists(person, order, under, links):
    """Open reports by the release they were filed under, closed ones by the rule of the big picture."""
    output = []
    for label, kind, group in ('Still open', 'left', person['open']), ('Closed', 'done', person['closed']):
        tags = defaultdict(list)
        for row in group:
            number = row['number']
            story = ' '+link('#'+links[number], 'story') if number in links else ''
            tags[under[number] or row['tag']].append(f'<span id="report-{number}">{report(number)}{story}</span>')
        rule = 'by the release they were filed under' if kind == 'left' else 'by the release in the fix reply, or else by closing date'
        if group:
            lines = ''.join(f'<li><b>{tag}</b><div>{" ".join(tags[tag])}</div></li>' for tag in order if tag in tags)
            output.append(f'<div class="{kind}"><h4>{label} <small>{len(group):,}, {rule}</small></h4><ul class="ids">{lines}</ul></div>')
    return f'<div class="lots">{"".join(output)}</div>'


def card(person, picture, reports, story, readings, whole):
    name = h(person['name'])
    onward = ''
    if whole:
        label = 'See them in the big picture' + (' and check open reports' if person['open'] else '')
        onward = f'<button type="button" data-show="{name}" hidden>{label} ↑</button> '
    trail = [link('../../people/#p-'+person['name'], 'Reporter story')] if story else []
    for serial, label, seen in readings:
        shared = next((r['number'] for r in person['rows'] if r['number'] in seen), None)
        if shared:
            trail.append(link(f'../{serial}/#report-{shared}', label.replace(serial, 'Edition '+serial)))
    return f'''<details class="reporter" id="account-{person['uid']}"><summary><b class="who">{name}</b></summary>
<div class="entry"><p class="tale">{person['tale']}</p>{picture}{reports}<p class="onward">{onward}{' '.join(trail)}</p></div></details>'''


def stack(person):
    group = person['rows']
    columns = 1 if len(group) == 1 else min(WIDEST, max(2, ceil(sqrt(len(group) * 1.5))))
    height = ceil(len(group) / columns)
    paths = defaultdict(str)
    for i, row in enumerate(group):
        x, y = i % columns * CRATE + .75, (height - 1 - i // columns) * CRATE + .75
        paths[row['tag'], 'left' if row['after'] == 'open' else 'done'] += f'M{x} {y}h9.5v9.5h-9.5z'
    marks = ''.join(f'<path class="{kind}" data-tag="{tag}" d="{path}"/>' for (tag, kind), path in paths.items())
    name, size = h(person['name']), f'{columns * CRATE} {height * CRATE}'
    noun = 'report' if len(group) == 1 else 'reports'
    return f'''<a class="stack" href="#account-{person['uid']}" data-filed="{len(group)}" data-open="{len(person['open'])}" data-new="{len(person['new'])}" data-first="{group[0]['created']}" aria-label="{name}, {len(group):,} {noun}, {len(person['open']):,} still open"><svg aria-hidden="true" width="{columns * CRATE}" height="{height * CRATE}" viewBox="0 0 {size}">{marks}</svg><span>{name}</span></a>'''


def section(item, rows, tags, readings, links, stories):
    snapshot, previous = item['snapshot'], item.get('previous')
    first = not previous
    people = gather(rows, first)
    times = [r['published'] for r in snapshot['releases']]
    zero = min([times[0]] + [r['created'] for r in rows])
    order, counted = tally(snapshot)
    under = {r['number']: r['under'] for r in counted}
    cards = []
    for person in people:
        person['tale'] = tale(person, snapshot['end'], previous)
        cards.append(card(person, threads(person, zero, snapshot['end'], times), lists(person, order, under, links),
                          person['name'] in stories, readings, not first))
    done, waiting = sum(not p['open'] for p in people), sum(not p['closed'] for p in people)
    noun = 'names' if first else 'accounts'
    caveat = ' Edition 001 saved public names, not account IDs. We group exact spellings.' if first else ' We follow reports by number, not by name.'
    new = '' if first else f'<option value="new">New reports since {previous}</option>'
    lights = ''.join(f'<button type="button" data-light="{tag}" aria-pressed="false">{tag}</button>' for tag in tags)
    return f'''<section class="on-dark section" id="board"><div class="wrap"><div class="duo"><div><p class="kicker">People / The quay</p>
<h2>Everyone<br>on the quay.</h2></div><div><p>Each stack belongs to one person. Each crate is one report: <b class="left">mint is open</b>, <b class="done">orange is closed</b>. All {len(people)} {noun} with a report are here. Choose a stack to see what’s inside.</p>
<p class="note">A big stack means many reports, nothing more. Every report closed: {done} people. Waiting for a first close: {waiting}.{caveat}</p></div></div>
<div id="seek" class="interactive" hidden><label>Find a person or report<input type="search" id="find" placeholder="Name or #number" autocomplete="off"></label>
<label>Show<select id="which"><option value="">Everyone</option><option value="done">Every report closed</option><option value="some">Some closed, some open</option><option value="none">Waiting for a first close</option>{new}</select></label>
<label>Order<select id="sort"><option value="filed">Biggest stack first</option><option value="first">First to file</option><option value="open">Most open</option><option value="name">Name</option></select></label></div>
<div id="lights" class="interactive" role="group" aria-label="Light up the reports filed under one release" hidden><span>Light up a release</span>{lights}</div>
<p id="visible" class="note" role="status"></p>
<div id="stacks">{''.join(map(stack, people))}</div>
<div id="card" tabindex="-1" role="region" aria-label="One person’s reports" hidden><button type="button" id="shut" aria-label="Close this card">×</button></div>
<div id="ledger">{''.join(cards)}</div></div></section>'''
