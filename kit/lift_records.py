"""Join the wrong-floor tables to the same pinned observations a reader can download."""

from collections import Counter, defaultdict
from datetime import datetime

from . import flow, history
from .common import decode, need, safe, sha, when


TAGS = ('0.5.6', '0.5.7', '0.5.8')


def wasm(rows):
    ordered = {r['tool']: r for r in rows}
    need(len(rows) == 3 and set(ordered) == set(TAGS), 'need three distinct wasm runs')
    values = defaultdict(list)
    for tag in TAGS:
        row = ordered[tag]
        # Never use the standalone test's ptr as a substitute for tank().
        start = row['lander']['before']
        need(start['type'] in ('bigint', 'number') and start['value'] == '0', 'revisit lander')
        values['tank'].append(start['value'] + ('n' if start['type'] == 'bigint' else ''))
        for name, key in [('strict', 'strictBig'), ('falsy', 'falsy')]:
            need(type(start[key]) is bool, 'need a boolean test')
            values[name].append(str(start[key]).lower())
        probe = row['pointer']
        need(row['is_null_inputs'][0] == '0n' and row['echo_inputs'][0] == '7n', 'check pointer inputs')
        result = probe['is_null'][0]
        need(result in ('number 1', 'TypeError') and probe['echo'][0] == 'bigint 7', 'revisit pointer test')
        values['is_null'].append('accepted' if result == 'number 1' else result)
        values['echo'].append(probe['echo'][0].split()[1] + 'n')
    return {k: tuple(v) for k, v in values.items()}


def loader(rows):
    cells = {}
    for r in rows:
        if r['program'] != 'load' or not r['runs']:
            continue
        key = r['case'], r['tool'], r['mode']
        need(key not in cells and len(r['runs']) == 1 and r['opt'] == 0, 'ambiguous loader result')
        result, = r['runs']
        need(not result['stderr'] and all(s['exit'] == 0 for s in r['stages']), 'check loader build')
        cells[key] = (result['stdout'].rstrip('\n'), result['exit'])
    columns = {}
    for case, name in enumerate(('direct', 'lookup', 'missing'), 1):
        def one(tool, mode='plain'):
            key = case, tool, mode
            need(key in cells, f'missing loader result {key}')
            return cells[key]
        need(one('0.5.6') == one('0.5.7') and one('gcc') == one('clang'), 'unmerge loader columns')
        need(one('0.5.8', 'off') == one('0.5.8'), 'loader flag reversal changed')
        columns[name] = tuple(x[0] for x in (one('0.5.6'), one('0.5.8'), one('0.5.8', 'loader'), one('gcc')))
    return columns


def closing(snapshot, middle, citations, matched):
    tag = '0.5.7'
    numbers = set(citations['numbers'])
    release = next(r for r in snapshot['releases'] if r['tag'] == tag)
    need(citations['sectionSHA256'] == release['notes']['sha256'] and
         len(numbers) == len(citations['numbers']) == 261, 'reconcile the notes again')
    waiting_then = {i['number'] for i in middle['issues'] if i['state'] == 'OPEN'}
    need(numbers <= waiting_then, 'cited reports were not all open at the first reading')
    comments = defaultdict(list)
    for comment in snapshot['comments']:
        comments[comment['number']].append(comment)
    matches, reporters, waiting = set(), Counter(), set()
    for issue in snapshot['issues']:
        n = issue['number']
        if n not in numbers:
            continue
        if issue['state'] == 'OPEN':
            waiting.add(n)
            continue
        end = datetime.fromisoformat(issue['closed'])
        near = [(abs((datetime.fromisoformat(c['created']) - end).total_seconds()), c) for c in comments[n]]
        near.sort(key=lambda t: t[0])
        need(near and near[0][0] <= 10 and (len(near) == 1 or near[0][0] < near[1][0]),
             f'no unique comment within ten seconds of #{n} closing')
        closest = near[0][1]
        if history.named_version(closest) == tag:
            matches.add(n)
        else:
            need(closest['account'] == issue['account'], f'check reporter attribution #{n}')
            reporters[closest['account']] += 1
    need(matches == set(matched) and sorted(reporters.values()) == [1, 2, 2, 4, 11, 58], 'revisit attribution')
    need(len(matches) + reporters.total() + len(waiting) == len(numbers), 'missing report in reading')
    return len(matches), reporters.total(), len(waiting)


def sensitivity(morning, middle, evening):
    """Keep the observed record unchanged. Recompute the contrast in the text on a separate input."""
    before, first, final = ({c['id']: c for c in snap['comments']} for snap in (morning, middle, evening))
    lost = first.keys() - final.keys()
    need(lost <= before.keys() and Counter(first[i]['number'] for i in lost) == {465: 5, 525: 2},
         'check unobserved replies')
    old = first.get(8159416951)
    need(8159416951 in lost and old['number'] == 525 and history.named_version(old) == '0.5.0', 'check #525')
    restored = dict(evening, comments=[*evening['comments'], old])
    for snap, expected in ((evening, (159, 6, 102)), (restored, (158, 6, 103))):
        _, rows = flow.tally(snap)
        counts = Counter((r['under'], r['replied']) for r in rows if r['under'])
        need((counts['0.5.7', True], counts['0.5.7', False], counts['0.5.8', False]) == expected
             and not counts['0.5.8', True], 'chart attribution changed')


def observations(site, item, data):
    sweep = data['sweeps']
    need(len(sweep) == 2, 'expected a repeat')
    cards = {c['id']: c for c in item['cards']}
    for slug, stages in [('steps', ('native', 'freshDirectories')), ('packet', ('native',))]:
        last = max(when(s[stage]['end']) for s in sweep for stage in stages)
        need(cards[slug]['observedAt'] == last, f'{slug}: use end of last described observation')
    middle = site.intervals[item['number']]['0.5.7']
    counts = closing(item['snapshot'], middle, data['noteCitations']['0.5.7'], item['delta']['matched']['0.5.7'])
    sensitivity(site.editions[item['previous']]['snapshot'], middle, item['snapshot'])
    return dict(closing=counts, **wasm(data['wasm32-wasi']['rows']), **loader(data['native']))


def read(root, site, item, digest):
    path = f"journal/{item['number']}/checks.json"
    raw = safe(root, path).read_bytes()
    need(sha(raw) == digest, 'supporting records changed during build')
    return observations(site, item, decode(raw))
