"""A release window is not a time interval for counting replies."""

import re
from collections import Counter, defaultdict

from .common import VERSION, keys, match, need, plain, positive, recorded, rows, unique, when

MAINTAINER = {'login': 'jrysana', 'account': 51100181}
POLICY = 'motion.snapshot.v1'


def named_version(comment):
    """Matching is by named release, not timestamp, adjacency or issue state."""
    if comment['login'] != MAINTAINER['login']:
        return None
    if comment.get('account', MAINTAINER['account']) != MAINTAINER['account']:
        return None
    hit = re.fullmatch(rf'Fixed in ({VERSION})[.,:;!?]*', comment['prefix'] or '')
    return hit[1] if hit else None


def attribution(snapshot, tags):
    by_issue = defaultdict(set)
    for comment in snapshot['comments']:
        version = named_version(comment)
        if version in tags:
            by_issue[comment['number']].add(version)
    matched = {tag: [] for tag in tags}
    ambiguous, still_open = {}, []
    for issue in snapshot['issues']:
        number = issue['number']
        names = sorted(by_issue[number])
        if not names:
            continue
        if issue['state'] == 'OPEN':
            still_open.append(number)
        elif len(names) != 1:
            ambiguous[str(number)] = names
        else:
            matched[names[0]].append(number)
    return dict(matched=matched, ambiguous=ambiguous, openWithReply=still_open)


def check_releases(releases, before, end):
    rows(releases, 'releases', len(before))
    unique((r['tag'] for r in releases), 'release tag')
    unique((positive(r['id']) for r in releases), 'release id')
    last_time = ''
    for i, item in enumerate(releases):
        keys(item, 'id tag published commit notes')
        tag = match(VERSION, item['tag'], 'release tag')
        stamp = when(item['published'])
        need(stamp <= end, f'{tag}: published after capture end; check your UTC clock and collect again')
        need(last_time < stamp, f'out of order or tied publication: {tag}')
        last_time = stamp
        if i < len(before):
            prior = before[i]
            for field in ('tag', 'published', 'commit', 'id', 'notes'):
                if field in prior:
                    need(prior[field] == item[field], f'changed predecessor {tag}: {field}')
            continue
        match('[a-f0-9]{40}', item['commit'], 'release commit')
        notes = item['notes']
        keys(notes, 'first last sha256')
        need(positive(notes['first']) <= positive(notes['last']), 'empty changelog section')
        match('[a-f0-9]{64}', notes['sha256'], 'changelog hash')


def check_records(snap):
    issues = rows(snap['issues'], 'issues')
    comments = rows(snap['comments'], 'comments', 0)
    unique((c['id'] for c in comments), 'comment id')
    unique((i['number'] for i in issues), 'issue number')
    unique((i['id'] for i in issues), 'issue id')
    counts = Counter(c['number'] for c in comments)
    opened = {i['number']: i['created'] for i in issues}
    need(counts.keys() <= opened.keys(), 'comment refers to an absent issue')
    fields = 'id number login account created updated bodySHA256 '
    for is_issue, records in ((True, issues), (False, comments)):
        for entry in records:
            keys(entry, fields + ('state closed reason count' if is_issue else 'prefix'))
            positive(entry['id'])
            number = positive(entry['number'])
            plain(entry['login'], 100)
            positive(entry['account'])
            match('[a-f0-9]{64}', entry['bodySHA256'], 'body hash')
            created = when(entry['created'])
            updated = when(entry['updated'])
            need(updated <= snap['end'], f'#{number}: update after capture end; check your UTC clock and collect again')
            need(opened[number] <= created <= updated, f'bad time on #{number}')
            if is_issue:
                need(type(entry['count']) is int and counts[number] == entry['count'],
                     f'incomplete comments on #{number}; repeat the capture')
                need(entry['state'] in ('OPEN', 'CLOSED'), 'unrecognized issue state')
                if entry['reason'] is not None:
                    plain(entry['reason'], 50)
                if entry['state'] == 'OPEN':
                    need(entry['closed'] is None, 'open issue with closed date')
                else:
                    need(created <= when(entry['closed']) <= entry['updated'], 'bad close time')
            elif entry['prefix'] is not None:
                need(named_version(entry), 'only recognized maintainer prefixes may be stored')


def validate(snap, previous):
    keys(snap, 'schema maintainer start end releases issues comments')
    need(snap['schema'] == POLICY and snap['maintainer'] == MAINTAINER, 'check collection policy')
    recorded(snap['end'], 'capture end')
    need(previous['end'] <= when(snap['start']) <= snap['end'], 'overlapping capture windows')
    check_releases(snap['releases'], previous['releases'], snap['end'])
    check_records(snap)
    for row in snap['releases'][:len(previous['releases'])]:
        if previous['schema'] != POLICY:
            need(row['notes'] is None, 'do not reconstruct 001 notes')


def differences(previous, snapshot, kind):
    issues = kind == 'issues'
    key = 'number' if issues else 'id'
    old = {entry[key]: entry for entry in previous[kind]}
    new = {entry[key]: entry for entry in snapshot[kind]}
    result = []
    last_tag = previous['releases'][-1]['tag']
    older = {row['tag'] for row in previous['releases']}
    for ident in sorted(old.keys() | new.keys()):
        first, second = old.get(ident), new.get(ident)
        changes = []
        if not second:
            changes.append('no longer observed')
        elif not first:
            changes.append('new' if second['created'] > previous['end'] else 'not previously captured')
        else:
            for field in ('id', 'number', 'created'):
                need(field not in first or first[field] == second[field], f'{kind} identity drift: {ident}')
            if issues:
                if first['state'] != second['state']:
                    changes.append('reopened' if second['state'] == 'OPEN' else 'closed')
                elif first['closed'] != second['closed']:
                    changes.append('closure time changed; possible reopen and reclose')
            for field in ('account', 'login', 'count', 'reason', 'updated', 'bodySHA256'):
                if field in first and first[field] != second.get(field):
                    changes.append(f'{field} changed')
            if not issues and named_version(first) != named_version(second):
                changes.append('attribution changed')
        if not changes:
            continue
        record = dict(number=(second or first)['number'], changes=changes)
        if not issues:
            before = named_version(first) if first else None
            after = named_version(second) if second else None
            record.update(comment=ident, before=before, after=after)
            if after in older and (not first or before != after) and second['updated'] > previous['end']:
                changes.append(f'late evidence for {after} (at or before {last_tag})')
        result.append(record)
    return result


def digest(previous, snap):
    validate(snap, previous)
    window = snap['releases'][len(previous['releases']):]
    tags = [r['tag'] for r in window]
    return dict(after=previous['releases'][-1]['tag'], releases=window,
                priorPartial=previous['schema'] != POLICY, **attribution(snap, tags),
                issues=differences(previous, snap, 'issues'), comments=differences(previous, snap, 'comments'))
