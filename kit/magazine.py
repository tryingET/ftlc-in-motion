"""One running order. The edition supplies its investigation, controls and visual motif."""

from html import escape as h

from . import doors, features, ledger
from .common import REPO, UPSTREAM
from .display import (amendments, byline, card_notice, contribution, dispatch, excluded, first_edition,
                      link, movement, release_notes_url, report)
from .press import date, span


def neighbours(site, item):
    previous, current = item['previous'], item['number']
    links = []
    if previous:
        links.append(link('../'+previous+'/', '← Edition '+previous))
    links += [link('../../archive/', 'All editions'), link('../../experiments/', 'Follow a report'), link('../../people/', 'Reporter stories')]
    for number, other in site.editions.items():
        if other['previous'] == current:
            links.append(link('../'+number+'/', 'Edition '+number+' →'))
    return '<nav class="row neighbours" aria-label="Read across editions">' + ''.join(links) + '</nav>'


def original(root, site, item, contents):
    onward = ''
    if doors.active(site.editions.get('002', {'number': ''})):
        onward = '''<section class="section rule"><div class="duo"><div><p class="kicker">After publication / Edition 002</p>
<h2>Which reports came back?</h2></div><div><p>The question about the seventh argument is still open. Another report got a different answer even though it stayed closed.</p>
<p><a class="textlink" href="../002/#journeys">Follow five reports into 0.5.6 →</a></p>
<p><a href="../002/#matrix">Compare both readings</a> / <a href="../002/#board">Find an issue by number</a></p></div></div></section>'''
    return f'''<div class="wrap"><div class="lead"><p class="kicker">First edition / 0.5.2 through 0.5.5</p>
<h1>{h(item['title'])}</h1><p class="intro"><a href="../../index.html">Read the original issue with its film and playground →</a></p></div>
{contents}{first_edition(item)}{onward}</div>{ledger.original(site, item)}
<div class="wrap section">{dispatch(root, item)}{neighbours(site, item)}</div>'''


def digest(item, themed):
    delta = item['delta']
    cards = [c for c in item['cards'] if c['kind'] == 'experiment']
    old = sum(map(len, delta['matched'].values()))
    accounts = {issue['account'] for issue in item['snapshot']['issues'] if issue['state'] == 'OPEN'}
    rows = [('releases', len(delta['releases']), 'Release' if len(delta['releases']) == 1 else 'Releases', 'in this edition'),
            ('replay', sum(len(c['cases']) for c in cards), 'Recorded cases', 'in the lab'),
            ('journeys' if themed else 'releases', old, 'Closed report' if old == 1 else 'Closed reports', 'with a fix reply'),
            ('board', len(accounts), 'Accounts with', 'open reports')]
    entries = ''.join(f'<a href="#{anchor}"><b>{n:02d}</b><span>{top}<br>{bottom}</span></a>' for anchor, n, top, bottom in rows)
    return f'<nav class="wrap digest" aria-label="In this edition">{entries}</nav>'


def journey(previous, item, cards):
    old = {r['number']: r for r in previous['snapshot']['issues']}
    new = {r['number']: r for r in item['snapshot']['issues']}
    profiles = {p['name'] for p in previous['people']}
    entries = []
    for n, (slug, title, lead) in doors.THREADS.items():
        name = new[n]['login']
        reporter = link('../../people/#p-'+name, name) if name in profiles else h(name)
        state = old[n]['state'].lower()+' → '+new[n]['state'].lower()
        entries.append(f'''<li id="journey-{n}"><div class="kicker">{report(n)} &nbsp; / &nbsp; {reporter} &nbsp; / &nbsp; {state}</div>
<h3>{link('#card-'+slug, title)}</h3>{card_notice(item, cards[slug])}<p>{lead}</p>
<p class="note"><a href="#report-{n}">Ledger</a> / <a href="../../experiments/#issue-{n}">Across editions →</a></p></li>''')
    return f'''<section class="wrap section rule" id="journeys"><div class="duo">
<div><p class="kicker">From Edition 001 &nbsp; / &nbsp; The follow-up</p><h2>Five reports.<br>Two closures.<br>One match.</h2>
<p class="intro">If you only read the closing notices, you’ll miss the change of mind on #32.</p>
<p>We followed the same numbers from the <a href="../../issues.tsv">001 issue list</a> to <a href="../../journal/002/snapshot.json">the next capture</a>. Only #408 had a full test in the first issue. These are selected stories, not five new tests.</p>
<p><a class="textlink" href="#matrix">See the whole matrix ↓</a></p></div><ol class="strand">{''.join(entries)}</ol></div></section>'''


def releases(item, field, themed):
    delta = item['delta']
    log = []
    for row in delta['releases']:
        tag = row['tag']
        matched = delta['matched'][tag]
        numbers = ' '.join(map(report, matched)) or 'None'
        heading = 'Rebuild both sides.' if themed else 'FTLC '+tag
        log.append(f'''<article id="v{tag}"><header>{link(UPSTREAM+'/releases/tag/'+tag, tag)}
<time datetime="{row['published']}">{date(row['published'])}, {row['published'][11:16]} UTC</time>
<small>{len(matched)} matched</small></header><div><h3>{heading}</h3>{amendments(item, field+'releases/'+tag)}
<p class="prose">{h(item['releases'][tag])}</p><p>{link(release_notes_url(row), 'Pinned changes')} / {link(UPSTREAM+'/tree/'+row['commit'], 'Release tree')}</p>
<details><summary>{len(matched)} closed reports naming this release</summary><p>{numbers}</p></details></div></article>''')
    return f'''<section class="wrap section rule" id="releases"><div class="duo"><div><p class="kicker">Release notebook</p>
<h2>{span(item)}</h2></div><div><p>Since {link('../'+item['previous']+'/', 'Edition '+item['previous'])}. Publication times are UTC. A match means a closed report and a qualifying maintainer reply naming exactly one release in this window. It doesn’t mean we verified the fix.</p>
<a href="#sources">How we counted ↓</a></div></div><div class="log">{''.join(log)}</div></section>'''


def receipts(item):
    if not item.get('readings'):
        return ''
    folder = '../../journal/'+item['number']+'/readings/'
    return '<p id="receipts">'+' / '.join(
        link(folder+t+'.json', 'Capture / '+t) for t in item['releases'] if t in item['readings'])+'</p>'


def sources(root, item, themed):
    profile = features.selected(item)
    art = profile.art if profile else doors if themed else None
    snap, delta = item['snapshot'], item['delta']
    caveat = ('Edition 001 did not capture every comment or all edit metadata. Absence does not mean new.'
              if delta['priorPartial'] else 'Absence in one capture does not prove a deletion.')
    return f'''<section class="wrap section rule" id="sources"><div class="duo"><div><p class="kicker">Sources &amp; credits</p><h2>How we counted.</h2>
<p>Capture: {snap['start']} to {snap['end']}. {len(delta['issues']):,} issue differences and {len(delta['comments']):,} comment differences. {caveat}</p>
<p>{len(delta['ambiguous'])} closed reports named multiple releases in this window; {len(delta['openWithReply'])} open reports had a matching reply for this window. Neither group is counted here. The filing matrix also looks for older replies.</p>
{excluded(delta)}{movement(item)}</div><div><p class="kicker">Field records</p>
<p><a href="changes.json">Full delta JSON</a> / <a href="../../journal/{item['number']}/snapshot.json">Capture</a> /
{link(REPO+'/blob/main/METHOD.md', 'Counting method')}</p>{byline(item)}
{receipts(item)}{art.transcript(root) if art else ''}</div></div></section>'''


def desks(item, themed):
    profile = features.selected(item)
    groups = {key: list(ids) if themed or profile else []
              for key, ids in (profile.desks if profile else doors.DESKS).items()}
    printed = {slug for group in groups.values() for slug in group}
    for card in item['cards']:
        if card['kind'] != 'correction' and card['id'] not in printed:
            default = 'asking' if card['kind'] == 'follow-up' else 'community'
            groups[card.get('desk', default)].append(card['id'])
    return groups


def edition(root, site, item, contents):
    previous = site.editions[item['previous']]
    themed = doors.active(item)
    profile = features.selected(item)
    art = profile.art if profile else None
    if profile:
        # Keep the presentation join outside the archival record and the watch feed.
        item = dict(item, observations=profile.records.read(root, site, item, profile.checks))
    field = f"journal/{item['number']}/edition.json#/"
    groups = desks(item, themed)
    cards = {card['id']: card for card in item['cards']}
    printed = [slug for group in groups.values() for slug in group]
    intro = item['introduction'].split('\n\n', 1)
    cover = art.cover(item) if art else doors.cover() if themed else f'''<section class="wrap cover" id="film"><div class="headline">
<p class="kicker">Field report / FTLC {span(item)}</p><h1>{h(item['title'])}</h1></div>
<div><p class="intro">{h(intro[0])}</p><a class="textlink" href="#releases">Read the release notebook ↓</a></div></section>'''
    cover_notice = amendments(item, field+'title', field+'author', field+'assistance', field+'written')
    opening = h(item['title']) if themed or profile else 'Inside the issue.'
    jumps = ''.join(link('#'+key, label) for key, label in art.STRIP) if art else ''
    foreword = f'''<section class="wrap section duo read-in" id="contributions">
<div><p class="kicker">In this edition &nbsp; / &nbsp; {h(item['author'])}</p><h2>{opening}</h2>
{cover_notice}{amendments(item, field+'introduction')}{'<p class="intro">'+h(intro[0])+'</p>' if themed or profile else ''}</div>
<div><p class="prose">{h(intro[1]) if len(intro)>1 else ''}</p>
<nav class="row textlink" aria-label="Desks"><a href="#release-desk">From the release desk</a><a href="#community">From the community</a><a href="#asking">Open questions ↓</a>{'<a href="#journeys">Five follow-ups ↓</a>' if themed else jumps}</nav></div></section>'''

    def articles(key):
        output = []
        for slug in groups[key]:
            card = cards[slug]
            title, after = None, ''
            if themed and slug in ('a-different-door', 'a-quiet-build'):
                title = card['title'].partition(': ')[2]
                if slug == 'a-different-door':
                    after = '<p>The film is now at the top of this page: <a href="#film">watch it ↑</a> / '+link(doors.FILM, 'Film and credits')+'</p>'
            if themed and slug in ('dispatch', 'packet'):
                output += [card_notice(item, card), doors.bench(card) if slug == 'dispatch' else doors.packet_bench(card)]
            play = ''
            if art:
                after = art.after(item, card)
                if slug in profile.experiments:
                    play = art.play(item, card)
            html = contribution(root, item, card, after=after, play=play, title=title,
                                spread=card['kind'] != 'experiment')
            output.append(f'<div class="wrap">{html}</div>')
        return ''.join(output)

    release = articles('release')
    community = articles('community') or '<p class="wrap">No community report in this issue yet. <a href="../../join/">Send one →</a></p>'
    lab = ''
    if not themed and not art:
        links = ' / '.join(link('#card-'+c['id'], c['title']) for c in cards.values() if c['kind'] == 'experiment')
        lab = f'''<section id="replay" class="on-dark section"><div class="wrap"><p class="kicker">Playground</p>
<h2>Inspect the tests.</h2><p>{links or 'No recorded experiment in this edition.'}</p>
<a href="../../experiments/">Follow the experiments across editions →</a></div></section>'''
    question = ' id="questions"' if art else ''
    return f'''{cover}{digest(item, themed)}<div class="wrap">{contents}</div>{foreword}
<section id="release-desk"><header class="wrap desk"><p class="kicker">01 / What changed when we rebuilt?</p><h2>From the release desk</h2></header>
{release}{releases(item, field, themed)}{lab}</section>
<section id="community"><header class="wrap desk"><p class="kicker">02 / What did programmers discover?</p><h2>From the community</h2></header>
{community}</section>{art.journeys(item, previous) if art else journey(previous, item, cards) if themed else ''}
<section id="asking"><header class="wrap desk"><p class="kicker">03 / What would settle it?</p><h2>Still asking</h2>
{amendments(item, field+'questions')}<p{question} class="intro prose">{h(item['questions'])}</p></header>
{articles('asking')}<p class="wrap send"><a class="textlink" href="../../join/">Bring a result to the next issue →</a></p></section>
{ledger.census(site, previous, item)}{sources(root, item, themed)}<div class="wrap section rule">{dispatch(root, item, printed)}
{neighbours(site, item)}</div>'''
