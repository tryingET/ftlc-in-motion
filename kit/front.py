"""The journal front. Release publication and the issue census run on different clocks."""

from datetime import datetime
from html import escape as h

from . import doors, features
from .display import link
from .press import date, span


def controls(site, item, path):
    first = item['number'] == '001'
    releases = item['releases'] if first else item['delta']['releases']
    snap = item['snapshot']
    start = snap['releases'][-1-len(releases)]['published']
    end = releases[-1]['published']
    period = datetime.fromisoformat(end) - datetime.fromisoformat(start)
    minutes, seconds = divmod(int(period.total_seconds()), 60)
    hours, minutes = divmod(minutes, 60)
    distance = f'{hours} h {minutes:02} min {seconds:02} s'
    times = date(start)
    if start[:7] == end[:7] and start[:10] != end[:10]:
        times = str(int(start[8:10]))+'–'+date(end)
    elif start[:10] != end[:10]:
        times += ' → '+date(end)
    tags = ' / '.join(link('../'+r['story'] if first else path+'#v'+r['tag'], r['tag']) for r in releases)
    opened = {r['number'] for r in snap['issues'] if r['state'] == 'OPEN'}
    count = f'{len(opened):,} open reports'
    label = 'First count'
    if not first:
        previous = site.editions[item['previous']]['snapshot']['issues']
        held = len(opened & {r['number'] for r in previous if r['state'] == 'OPEN'})
        count = f'{held:,} open at both counts'
        label = 'From Edition '+item['previous']
    stamp = snap['end']
    n = len(releases)
    return f'''<dl class="interval">
<div><dt>{n} {'release' if n == 1 else 'releases'} covered</dt><dd>{tags}</dd></div>
<div><dt>Release span / {distance}</dt><dd>{times}</dd></div>
<div><dt>Issue count / UTC</dt><dd><time datetime="{stamp}">{date(stamp)}, {stamp[11:16]}</time></dd></div>
<div><dt>{label}</dt><dd>{link(path+'#matrix', count+' →')}</dd></div></dl>'''


def frame(item, reader, path):
    first = item['number'] == '001'
    if first:
        still, title, length = 'third-light', 'The third light', '55.5 s'
        scene = 'A lighthouse shines across the bay. Three lights mark the way home.'
    elif profile := features.selected(item):
        poster = f'../kit/media/{profile.film}.webp'
        return f'''<figure><a href="{reader}#film"><img width="1920" height="1080" src="{poster}"
alt="{h(profile.art.ALT)}"></a>
<figcaption class="running"><a href="{reader}#film"><span aria-hidden="true">▶</span> {h(profile.art.INVITE)} / {h(profile.art.DURATION)}</a>
<span>Opening frame / AI film &amp; voice</span></figcaption></figure>'''
    elif doors.active(item):
        still, title, length = 'two-doors', 'Two doors for seven', '46.5 s'
        scene = 'Parcel 7 at a fork between two loading bays marked Pointer and Cursor.'
    else:
        # Do not borrow another issue’s visual identity or suggest that a film exists.
        return f'''<div class="front-note"><p class="kicker">Still asking</p>
<p class="intro">{h(item['questions'].strip().splitlines()[0][:240])}</p>
<a class="textlink" href="{path}#asking">Read the open questions →</a></div>'''
    return f'''<figure><a href="{reader}#film"><img width="1920" height="1080" src="../kit/media/{still}.webp"
alt="Open the film {title}. {scene}"></a>
<figcaption class="running"><a href="{reader}#film"><span aria-hidden="true">▶</span> {title} / {length}</a>
<span>Opening frame / AI film &amp; voice</span></figcaption></figure>'''


def issue(site, item):
    serial = item['number']
    first = serial == '001'
    latest = 'Latest / ' if item is site.latest else ''
    path = '../editions/'+serial+'/'
    reader = '../index.html' if first else path
    if first:
        heading = 'The third <em>light.</em>'
        question = 'Three numbers go in. Two lights come on. What happens if we give the array a name?'
    elif doors.active(item):
        heading = 'The file you <em>want to fail.</em>'
        question = 'The program still prints 7. A different function prints it. In our second test, the surprise is a build that succeeds.'
    else:
        heading = h(item['title'])
        lead = item['introduction'].strip().splitlines()[0]
        question = h(lead if len(lead) <= 200 else lead[:199]+'…')
    fixes = sum(card['kind'] == 'correction' for card in item['cards'])
    if profile := features.selected(item):
        trail = link(path+'#journeys', profile.art.RETURNING)
    elif doors.active(item):
        trail = link(path+'#journeys', 'Five follow-ups')
    else:
        trail = link(reader+'#replay', 'Playground')
    return f'''<article class="front" id="edition-{serial}" aria-labelledby="title-{serial}">
<div class="cover"><div class="headline">
<p class="kicker">{latest}Edition {serial} / <time datetime="{item['written']}">{date(item['written'])}</time></p>
<h2 id="title-{serial}"><a href="{reader}">{heading}</a></h2>
<p class="route">FTLC {span(item)}</p><p class="intro">{question}</p>
<div class="row"><a class="button" href="{reader}">Read {serial} →</a>
<a class="textlink" href="{path}#matrix">Matrix</a>{trail}</div></div>
{frame(item, reader, path)}</div>
{controls(site, item, path)}
<div class="front-credit"><span>By {h(item['author'])} / {h(item['assistance'])}</span>
<span>{link(path+'#contributions', ('Additions: ' if first else 'Contributions: ')+str(len(item['cards'])-fixes))} / {link(path+'#corrections', 'Corrections: '+str(fixes))}</span></div></article>'''


def archive(site):
    rows = '\n'.join(issue(site, item) for item in reversed(site.editions.values()))
    return f'''<div class="wrap insert"><h1 class="sr-only">All editions, newest first</h1>
{rows}
<section class="duo rule section"><div><p class="kicker">Across editions</p><h2>Pick up a thread.</h2></div>
<div><p class="intro">Where does a seventh argument go? Follow <a href="../experiments/#issue-408">report #408</a> from one compiler to the next.</p>
<p>The span runs from the publication of the version on the left to the one on the right. Only the releases after the starting point count. Times use UTC. We compare reports by number at each count, not continuously.</p>
<a class="textlink" href="../join/">Write for the journal →</a></div></section></div>'''
