"""One deterministic graph for the nested archive. All links start at the page being read."""

from collections import defaultdict
from html import escape as h

from .common import REPO, encode, sha
from . import doors, features, front, magazine
from .display import amendments, card_notice, link, report
from .press import page
from .frozen import ORIGINAL

TITLES = {220: 'An archive that reads zero', 605: 'Which files does a child inherit?',
          867: 'The cost of a friend', 408: 'One argument too many?', 246: 'Count three lights',
          364: 'The bytes left behind', 697: 'When zero is a version',
          681: 'The extra passenger', 259: 'The cargo crane'}


def url(number):
    return 'editions/' + number + '/'


def jump(card):
    return link('../'+url(card['edition'])+'#card-'+card['id'], card['edition']+' / '+card['title'])


def histories(site):
    labs, people = defaultdict(list), defaultdict(list)
    first = site.editions['001']
    def legacy(*targets):
        return amendments(first, *targets, prefix='../editions/001/', label='See correction')

    for i, row in enumerate(first['original']['comparisons']):
        notice = legacy(row['story'], row['record'], f'edition.json#/comparisons/{i}', 'issues.tsv#'+str(row['issue']))
        labs[row['issue']].append(f'''<div><div class="tag">001 / {h(row['target'])}</div>
{notice}<p>{h(row['observation'])}</p><p>{link('../'+row['story'], 'Read the experiment')} / {link('../'+row['record'], 'Record')}</p></div>''')
    browser = first['original']['browser']
    roots = (browser['record']+'#/', 'edition.json#/browser/')
    shared = [path+key for path in roots for key in browser if key != 'programs']
    for i, row in enumerate(browser['programs']):
        exact = [path+'programs/'+str(i) for path in roots]
        notice = legacy(browser['story'], row['source'], 'issues.tsv#'+str(row['issue']), *shared, *exact)
        labs[row['issue']].append(f'''<div><div class="tag">001 / Browser, no native version</div>
{notice}<p>{link('../'+browser['story'], 'Try '+row['source'])} / {link('../'+browser['record'], 'Record')}</p></div>''')
    for i, row in enumerate(first['people']):
        login = row['name']
        story = 'observatory.html#p-'+login
        notice = legacy(story, f'observatory.json#/people/{i}', 'issues.tsv#'+str(row['pick']))
        people[login].append(f'''<div>{notice}<p>{h(row['story'])}</p>
<p>{link('../'+story, '001 / Reporter profile')} / {report(row['pick'])}</p></div>''')
    spellings = {login.casefold(): login for login in people}
    extra = []
    for item in site.editions.values():
        if doors.active(item):
            reports = {r['number']: r for r in item['snapshot']['issues']}
            old = {r['number']: r for r in first['snapshot']['issues']}
            for n, (slug, title, lead) in doors.THREADS.items():
                path = '../editions/002/'
                source = next(c for c in item['cards'] if c['id'] == slug)
                notice = card_notice(item, source, path)
                state = old[n]['state'].lower()+' → '+reports[n]['state'].lower()
                trail = f'''<div><div class="tag">001 → 002 / {state}</div>{notice}<p>{h(lead)}</p>
<p>{link('../issues.tsv', '001 issue list')} / {link(path+'#report-'+str(n), '002 ledger')} /
{link(path+'#journey-'+str(n), title)}</p></div>'''
                labs[n].append(trail)
                name = reports[n]['login']
                if name in people and old[n]['login'] == name:
                    people[name].append('<div>'+notice+'<p>'+link(path+'#journey-'+str(n), f'002 / #{n}: '+title)+'</p></div>')
        # A question can be answered in a feature, even without a new card on that issue.
        feature = features.selected(item)
        if feature:
            number = item['number']
            path = '../' + url(number)
            reports = {r['number']: r for r in item['snapshot']['issues']}
            prior = {r['number']: r for r in site.editions[item['previous']]['snapshot']['issues']}
            cards = {c['id']: c for c in item['cards']}
            for n, (title, source) in feature.journeys.items():
                row = reports[n]
                login = row['login']
                if (login not in people or not row.get('account') or login != prior[n]['login'] or
                        row['account'] != prior[n].get('account')):
                    continue  # never infer a person from a matching historical spelling alone
                notice = (card_notice(item, cards[source], path) if source in cards else
                          amendments(item, f'journal/{number}/edition.json#{source}', prefix=path))
                route = link(path + f'#journey-{n}', f'{number} / #{n}: {title}')
                people[login].append(f'<div>{notice}<p>{route}</p></div>')
            covered = {(c['issue'], '#card-'+c['id']) for c in item['cards']
                       if c['kind'] not in ('profile', 'correction')}
            for n, (target, title) in feature.continuations.items():
                if (n, target) not in covered:
                    source = feature.journeys[n][1]
                    notice = (card_notice(item, cards[source], path) if source in cards else
                              amendments(item, f'journal/{number}/edition.json#{source}', prefix=path))
                    answer = link('../'+url(number)+target, number+' / '+title)
                    labs[n].append(f'<div>{notice}<p>{answer}</p></div>')
        for card in item['cards']:
            notice = card_notice(item, card, '../'+url(item['number']))
            if card['kind'] == 'profile':
                login = spellings.setdefault(card['login'].casefold(), card['login'])
                people[login].append(f'<div>{notice}<p>{jump(card)} / {h(card["role"])}</p></div>')
            else:
                trail = f'<div>{notice}<p>{jump(card)} / {card["kind"]} / {card["written"][:10]}</p></div>'
                if card['issue']:
                    labs[card['issue']].append(trail)
                elif card['kind'] == 'experiment':
                    extra.append(trail)
    return labs, people, extra


def experiments(labs, extra):
    output = ['<p>Each thread follows a report, not a single cause. Read the controls and limits before comparing results. See each edition for corrections.</p>']
    for number, entries in labs.items():
        output.append(f'''<article class="thread" id="issue-{number}">
<div><div class="tag">Report {report(number)}</div><h2>{TITLES.get(number, 'Field report '+str(number))}</h2></div>
<div>{''.join(entries)}</div></article>''')
    if extra:
        output.append('<article class="thread"><h2>Independent experiments</h2><div>'
                      + ''.join(extra) + '</div></article>')
    return '\n'.join(output)


def profiles(people):
    output = ['''<p>The first edition profiled 23 reporters, including ties. These are selected public contributions, not a leaderboard or a complete list of authors.
<a href="../observatory.html#board">How the original selection worked</a>.</p>
<div class="filter" hidden><label>Find a person or topic <input type="search"></label><output aria-live="polite"></output></div><div class="grid profiles">''']
    for login in sorted(people, key=str.casefold):
        output.append(f'<article id="p-{h(login)}"><h2>{h(login)}</h2>{"".join(people[login])}</article>')
    return '\n'.join(output) + '</div>'


def join():
    return f'''<div class="feature"><div><div class="tag">Smallest contribution</div>
<h2>One report. One source.</h2><p>Tell us what you saw and what you still don’t know. A pull request can be as small as one dated correction.</p>
<a class="go" href="{REPO}/blob/main/CONTRIBUTING.md">Get the writer’s guide →</a></div>
<div class="lamps" aria-hidden="true"><i></i><i></i><i></i></div></div>
<div class="grid"><article><h2>Write by hand</h2>
<p>Fork {link(REPO, 'the journal')}. Follow the writer’s guide to set up upstream. Use Python 3.11 or later. Try the practice edition and stop it with Ctrl-C before adding a card.</p>
<pre><code>python3 motion.py rehearse --preview
python3 motion.py add story 001 my-report</code></pre>
<p>Fill the file it names. Use only material you can publish.</p></article>
<article><h2>Bring your agent</h2><p>Choose a {link(REPO+'/tree/main/skills', 'journal skill')}. Have it collect evidence, prepare the same files and show you the diff. Check the original sources yourself.</p>
<p>Tools are welcome. Don’t train on the journal kit or original journal contributions, or distill either for training, even through agents. Check your settings and {link(REPO+'/blob/main/NOTICE.md', 'read the terms')} first. The separate ftlc-report-issue skill is {link(REPO+'/blob/main/skills/ftlc-report-issue/LICENSE', 'MIT only')}.</p></article>
<article><h2>Check and propose</h2><pre><code>python3 motion.py build
python3 motion.py check --base upstream/main
python3 motion.py preview</code></pre>
<p>Read it locally. Include the sources and rebuilt pages in a PR. Editors check evidence, credit and permissions before merging. No film required.</p></article>
<article><h2>Just a lead?</h2><p>{link(REPO+'/issues/new', 'Send the journal a public tip')} with a link, not private files. For an upstream compiler problem, use the separate <a href="../contribute.html">compiler report helper</a>.</p></article></div>'''


def later_reports(site, number):
    links = []
    for later, edition in site.editions.items():
        feature = features.selected(edition)
        if feature and edition['previous'] == number:
            for n, (anchor, title) in feature.continuations.items():
                links.append(link('../'+later+'/'+anchor, f'{later} / #{n}: {title}'))
        for card in edition['cards']:
            if card['kind'] == 'follow-up' and card['previous'] == number:
                where = '../'+later+'/#card-'+card['id']
                links.append(link(where, f"{later} / #{card['issue']}: {card['title']}"))
    if not links:
        return ''
    return '<p class="refs"><strong>Later follow-ups:</strong> ' + ' / '.join(links) + '</p>'


def render(root, site, sample=False):
    labs, people, extra = histories(site)
    pages = {
        'archive': ('All editions', 'An independent journal of FTLC releases, films and experiments.', front.archive(site)),
        'experiments': ('The long test', 'Follow the same question from one release to the next.', experiments(labs, extra)),
        'people': ('Behind the reports', 'Read the test, meet the reporter, follow the evidence.', profiles(people)),
        'join': ('Write for us', 'Add a single observation or edit the next edition.', join()),
    }
    files = {path+'/index.html': page(path, *values, sample, full=path == 'archive') for path, values in pages.items()}
    entries = []
    for number, item in site.editions.items():
        path = url(number)
        if number == '001':
            deck = 'A missing count and four releases, from 0.5.2 through 0.5.5.'
            builder = magazine.original
            source = 'edition.json'
        else:
            deck = f"Edition {number} / After FTLC {item['delta']['after']} through {item['snapshot']['releases'][-1]['tag']}"
            builder = magazine.edition
            source = f'journal/{number}/edition.json'
            files[path+'changes.json'] = encode(item['delta'])
        contents = ''
        revisions = [link('#card-'+c['id'], c['title']) for c in item['cards'] if c['kind'] == 'correction']
        if revisions:
            contents += '<p class="errata"><strong>Corrections in this edition:</strong> ' + ' / '.join(revisions) + '</p>'
        contents += later_reports(site, number)
        story = builder(root, site, item, contents)
        files[path+'index.html'] = page(path[:-1], item['title'], deck, story, sample, item=item, full=True)
        entries.append(dict(number=number, previous=item['previous'], title=item['title'], path=path,
                            through=item['snapshot']['releases'][-1]['tag'], source=source,
                            delta=None if number == '001' else path+'changes.json',
                            cards=[dict(kind=c['kind'], source=c['path'], issue=c['issue'],
                                        target=c['target'] if c['kind'] == 'correction' else None,
                                        written=c['written'], path=path+'#card-'+c['id']) for c in item['cards']]))
    files['journal.json'] = encode(dict(schema='motion.catalogue.v1', originalCommit=ORIGINAL,
                                        notice=REPO+'/blob/main/NOTICE.md',
                                        latest=entries[-1]['number'], rehearsal=sample,
                                        editions=entries, records=site.sources,
                                        generated={path: sha(data) for path, data in files.items()}))
    return files
