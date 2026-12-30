"""Small, script-optional HTML vocabulary. Never insert an author's markup."""

from html import escape as h

from .common import REPO, UPSTREAM
from .frozen import ORIGINAL

NAV = [('archive', 'Editions'), ('experiments', 'Experiments'), ('people', 'People'), ('join', 'Write for us')]


def link(url, label):
    return f'<a href="{h(url)}">{h(label)}</a>'


def report(number):
    return link(f'{UPSTREAM}/issues/{number}', f'#{number}')


def page(section, title, deck, content, preview=False):
    depth = '../' * (1 + section.count('/'))
    nav = []
    for key, label in NAV:
        current = ' aria-current="page"' if section == key else ''
        nav.append(f'<a href="{depth}{key}/"{current}>{label}</a>')
    flag = '<strong class="sample">Rehearsal only / invented data</strong>' if preview else ''
    return f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer"><meta name="description" content="{h(deck)}">
<title>{h(title)} | FTLC in Motion</title>
<link rel="icon" href="{depth}mark.svg">
<link rel="stylesheet" href="{depth}kit/journal.css"><script defer src="{depth}kit/reader.js"></script>
</head><body><a class="skip" href="#read">Skip to the journal</a>{flag}
<header><a class="brand" href="{depth}index.html"><i aria-hidden="true"></i>FTLC <em>in Motion</em></a>
<nav aria-label="Journal">{''.join(nav)}</nav></header>
<main id="read"><div class="lead"><div class="tag">Independent field journal / {h(section.replace('/', ' '))}</div>
<h1>{h(title)}</h1><p>{h(deck)}</p></div>
{content}
</main><footer><div>FTLC in Motion / Independent of the compiler project.</div>
<nav aria-label="Resources">{link(depth+'journal.json', 'Catalogue JSON')}{link(REPO, 'Source & tools')}{link(REPO+'/blob/main/NOTICE.md', 'Rights by path')}{link(depth+'join/', 'Submit a correction')}</nav>
</footer></body></html>
'''.encode()


def byline(item):
    return (f'<p class="fine">By <strong>{h(item["author"])}</strong> / {item["written"]} / '
            f'{h(item["assistance"])}</p>')


def experiment(root, card):
    records = []
    for row in card['cases']:
        records.append(f'''<tr><th scope="row">{h(row['control'])}</th>
<td>{h(row['expected'])}</td><td>{h(row['observed'])}</td>
<td>{h(row['tool'])}<details><summary>Command &amp; hash</summary>
<code>{h(row['command'])}</code><br>SHA-256: <code>{row['toolSHA256']}</code></details></td></tr>''')
    code = (root / card['source']).read_text('utf-8')
    return f'''<div class="lab"><p><strong>Observed by {h(card['observer'])}</strong> on {h(card['target'])}, {card['observedAt']}.
Contributor report; publication does not certify replication.</p>
<p class="prose">{h(card['method'])}</p>
<div class="switch" hidden><label>Choose a recorded case <select></select></label><output aria-live="polite"></output></div>
<p class="fine">On a small screen, scroll the table sideways to see every column.</p>
<div class="scroll" tabindex="0" role="region" aria-label="All cases: {h(card['title'])} ({card['id']})"><table>
<caption>Observations, not a simulator</caption><thead><tr><th scope="col">Control</th><th scope="col">Expected</th>
<th scope="col">Observed</th><th scope="col">Tool</th></tr></thead><tbody>{''.join(records)}</tbody></table></div>
<p class="prose"><strong>Limits:</strong> {h(card['limits'])}</p>
<details><summary>Inspect the source</summary><pre><code>{h(code)}</code></pre>
{link('../../'+card['source'], 'Source file')} / SHA-256 <code>{card['sourceSHA256']}</code></details></div>'''


def amendments(item, *targets, prefix='', label='Corrected'):
    notices = []
    for entry in item['cards']:
        if entry['kind'] != 'correction':
            continue
        target = entry['target']
        if any(target == t or target.startswith((t+'#', t+'/')) for t in targets if t):
            notices.append(link(prefix+'#card-'+entry['id'], entry['title']))
    if not notices:
        return ''
    return f'<p class="errata"><strong>{label}:</strong> ' + ' / '.join(notices) + '</p>'


def card_notice(item, card, prefix=''):
    return amendments(item, card['path'], card.get('source'), prefix=prefix)


def correction(card):
    target = card['target']
    path = target.partition('#')[0]
    where = '../../' + (target if path.endswith('.html') else path)
    direct = ''
    if '/cards/' in path:
        slug = path.split('/')[-1].split('.')[0]
        direct = link('#card-'+slug, 'the original card') + ' / '
    return f'''<p>Corrects {direct}{link(where, target)}</p>

<dl><dt>As printed</dt><dd class="prose"><del>{h(card['old'])}</del></dd>
<dt>Read instead</dt><dd class="prose"><ins>{h(card['replacement'])}</ins></dd>
<dt>Why</dt><dd class="prose">{h(card['reason'])}</dd></dl>'''


def contribution(root, item, card):
    kind = card['kind']
    detail = ''
    if kind == 'experiment':
        detail = experiment(root, card)
    elif kind == 'correction':
        detail = correction(card)
    elif kind == 'profile':
        detail = f'<p><strong>{h(card["login"])}</strong> / {h(card["role"])}</p>'
    elif kind == 'follow-up':
        prior = card['previous']
        detail = f'<p class="prose">Since {link("../"+prior+"/", "Edition "+prior)}: {h(card["outcome"])}</p>'
    cites = [link(row['url'], row['label']) for row in card['sources']]
    if card['issue']:
        cites.insert(0, report(card['issue']))
    cites.append(link('../../' + card['path'], 'Card JSON'))
    return f'''<article class="card" id="card-{card['id']}"><span class="tag">{kind}</span>
<h3>{h(card['title'])}</h3>{card_notice(item, card)}{byline(card)}<p class="prose">{h(card['text'])}</p>
{detail}<p class="refs">Sources / {' / '.join(cites)}</p></article>'''


def dispatch(root, item):
    output = []
    for correction_flag, title, anchor, empty in (
        (True, 'Corrections', 'corrections', 'No corrections recorded.'),
        (False, 'Contributions', 'contributions', 'No additional reports yet.')):
        entries = [c for c in item['cards'] if (c['kind'] == 'correction') == correction_flag]
        entries.sort(key=lambda c: c['written'], reverse=True)
        articles = '\n'.join(contribution(root, item, card) for card in entries) or f'<p>{empty}</p>'
        output.append(f'<section id="{anchor}"><h2>{title}</h2>{articles}</section>')
    return '\n'.join(output) + '<p><a href="../../join/">Send a report or correction →</a></p>'


def first_edition(item):
    rows = ''.join(f'''<article><h3>{link('../../'+r['story'],r['tag'])}</h3>{amendments(item, r['story'], 'edition.json#/releases/'+str(i), label='See correction')}<p>{h(r['summary'])}</p>
<p class="fine">{r['closedReportsWithFixReply']} closed reports with a matching reply</p></article>'''
                   for i, r in enumerate(item['releases']))
    return f'''<p class="fine">By tryingET with AI assistance / 29 Dec 2026</p>
<div class="feature"><div><div class="tag">Original dispatch</div><h2>One count short</h2>
<p>Give a program three lights. Ask it how many it sees. Then change just the way you pass them in.</p>
<a class="go" href="../../index.html#replay">Try the three lights →</a></div>
<div class="lamps" aria-hidden="true"><i></i><i></i><i></i></div></div>
<p class="refs"><a href="../../index.html#film">Film &amp; article</a> / <a href="../../lab.html">Playground</a> /
<a href="../../observatory.html">Reporter stories</a> / <a href="../../sources.html#method">Method</a> /
<a href="../../edition.json">Edition JSON</a></p>
<h2>Four releases</h2><p>At the {item['snapshot']['end']} cutoff. These are reports, not a count of distinct fixes.</p>
<div class="grid">{rows}</div>
<p class="fine">{link(REPO+'/tree/'+ORIGINAL, 'First publication, including original hashes')}.
Current pages add journal links; <a href="../../checksums.txt">these hashes</a> cover the updated files.
Later observations belong to the edition that reports them.</p>'''


def release_notes_url(row):
    notes = row['notes']
    return f"{UPSTREAM}/blob/{row['commit']}/docs/changes.md#L{notes['first']}-L{notes['last']}"


def movement(item):
    """Keep the article scannable while linking every change in the data companion."""
    delta = item['delta']
    groups = []
    for key, label in [('closed', 'Now closed'), ('reopened', 'Now open again'),
                       ('closure time changed; possible reopen and reclose', 'Closure time changed')]:
        numbers = [row['number'] for row in delta['issues'] if key in row['changes']]
        if numbers:
            groups.append(f'<p>{label} ({len(numbers)}): ' + ' '.join(map(report, numbers)) + '</p>')
    late, changed = [], []
    for row in delta['comments']:
        target = f"{UPSTREAM}/issues/{row['number']}#issuecomment-{row['comment']}"
        if any(change.startswith('late evidence for ') for change in row['changes']):
            late.append(link(target, f"#{row['number']} / {row['after']}"))
        if 'attribution changed' in row['changes'] or (row['before'] and 'no longer observed' in row['changes']):
            before = row['before'] or 'no match'
            after = row['after'] or ('not observed' if 'no longer observed' in row['changes'] else 'no match')
            changed.append(link(target, f"#{row['number']} / {before} → {after}"))
    if changed:
        groups.append('<p>Changed or missing release attributions (links may no longer resolve): '
                      + ' / '.join(changed) + '</p>')
    if late:
        groups.append('<p>Later evidence naming earlier releases (not added to old totals): '
                      + ' / '.join(late) + '</p>')
    if not groups:
        return ''
    return ('<details><summary>What happened to earlier reports?</summary>'
            '<p>Endpoint changes, not a reconstruction of every event.</p>' + ''.join(groups) + '</details>')


def excluded(delta):
    groups = []
    if delta['ambiguous']:
        rows = [report(n) + ': ' + h(', '.join(tags)) for n, tags in delta['ambiguous'].items()]
        groups.append('<details><summary>Multiple releases</summary><p>' + ' / '.join(rows) + '</p></details>')
    if delta['openWithReply']:
        names = ' '.join(map(report, delta['openWithReply']))
        groups.append(f'<details><summary>Still open with a reply</summary><p>{names}</p></details>')
    return ''.join(groups)


def later_edition(item):
    delta = item['delta']
    field = f"journal/{item['number']}/edition.json#/"
    releases = []
    for row in delta['releases']:
        tag = row['tag']
        matched = delta['matched'][tag]
        reports = ' '.join(map(report, matched)) or 'None'
        releases.append(f'''<article><h3>{tag}</h3>{amendments(item, field+'releases/'+tag)}<p class="prose">{h(item['releases'][tag])}</p>
<p>{link(UPSTREAM+'/releases/tag/'+tag, 'Release')} / {link(release_notes_url(row), 'Pinned changes')} / {row['published']}</p>
<details><summary>{len(matched)} closed reports naming this release</summary><p>{reports}</p></details></article>''')
    previous = item['previous']
    snap = item['snapshot']
    caveat = ('Edition 001 did not capture every comment or all edit metadata. Absence does not mean new.'
              if delta['priorPartial'] else 'Absence in one capture does not prove a deletion.')
    return f'''{amendments(item, field+'title', field+'author', field+'assistance', field+'written')}
{byline(item)}{amendments(item, field+'introduction')}<p class="prose">{h(item['introduction'])}</p>
<h2>Since {link('../'+previous+'/', 'Edition '+previous)} / {delta['after']}</h2>
{''.join(releases)}
<h2>At the margins</h2><p>Capture: {snap['start']} to {snap['end']}.
{len(delta['issues'])} issue differences and {len(delta['comments'])} comment differences.
{caveat}</p><p>{len(delta['ambiguous'])} closed reports named multiple releases in this window;
{len(delta['openWithReply'])} open reports had a matching reply. Neither group is counted above.
A maintainer’s reply is not a verified fix.</p>
{excluded(delta)}{movement(item)}
<p class="refs"><a href="changes.json">Full delta JSON</a> / <a href="../../journal/{item['number']}/snapshot.json">Capture</a> /
{link(REPO+'/blob/main/METHOD.md', 'Counting method')}</p>
<h2>Still asking</h2>{amendments(item, field+'questions')}<p class="prose">{h(item['questions'])}</p>'''
