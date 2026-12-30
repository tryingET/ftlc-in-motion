"""Private work sheet. No collection, renderer, compiler, fix inference or posting."""

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import date

from . import cards, flow, history, journal
from .common import (EDITION, ROOT, VERSION, changelog, decode, encode, keys, load, match, need, plain,
                     positive, recorded, safe, sha, when)


# Deliberately narrower than Markdown. Every occurrence has a position and a disposition.
HEADING = re.compile(rf'## ({VERSION}) \(([0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}})\)')
REFERENCE = re.compile(r'#[0-9]+')


def verify_source(release, pin, raw):
    """The caller must establish provenance; these comparisons only detect disagreement."""
    keys(pin, 'id tag published observed commit blob sha256')
    positive(pin['id'])
    for key in ('id', 'tag', 'published', 'commit'):
        need(pin[key] == release[key], f'source mismatch: {key}')
    need(when(pin['published']) <= recorded(pin['observed'], 'observation'), 'premature pin')
    need(sha(raw) == pin['sha256'], 'file SHA-256 mismatch')
    header = f'blob {len(raw)}\0'.encode()
    need(hashlib.sha1(header + raw, usedforsecurity=False).hexdigest() == pin['blob'],
         'Git blob mismatch')
    text = raw.decode('utf-8').replace('\r\n', '\n')
    need('\r' not in text and '<!--' not in text and '-->' not in text, 'unsupported source')
    lines = text.removesuffix('\n').split('\n')
    starts = {}
    for pos, line in enumerate(lines):
        if line.strip(' \t'):
            plain(line, 32002)
        need(not re.search(r'[\u2028\u2029]', line), 'ambiguous line separator')
        need(not line.lstrip().startswith(('```', '~~~')), 'inspect fences manually')
        if line.lstrip().startswith('##'):
            hit = HEADING.fullmatch(line)
            need(hit and hit[1] not in starts, 'ambiguous heading')
            date.fromisoformat(hit[2])
            starts[hit[1]] = pos
    start = starts.get(release['tag'])
    need(start is not None, 'release heading missing')
    end = next((pos for pos in starts.values() if pos > start), len(lines))
    portion = '\n'.join(lines[start:end]) + '\n'
    need(release['notes'] == dict(first=start+1, last=end, sha256=sha(portion.encode())),
         'section span or SHA-256 mismatch')
    return [(pos + 1, lines[pos]) for pos in range(start+1, end) if lines[pos]]


def candidates(line, issues, previous):
    """Lexical leads only. A matching number does not establish a local link."""
    need(line.startswith('- ') and not re.search(r'``|\\`', line) and line.count('`') % 2 == 0,
         'inspect complex list or markup manually')
    plain(line[2:], 32000)
    code = False
    for token in re.finditer(r'`|'+REFERENCE.pattern, line):
        if token[0] == '`':
            code = not code
            continue
        start, end = token.span()
        number = int(token[0][1:])
        if code:
            kind = 'code'
        elif (str(number) != token[0][1:] or not number or line[start-1] not in ' (,'
              or (end < len(line) and line[end] not in ' ),.;:!?')):
            kind = 'nonlocal-or-unclear'
        elif number not in issues:
            kind = 'previous-only' if number in previous else 'untyped'
        else:
            kind = 'issue-candidate'
        yield dict(column=start+1, number=number, kind=kind)


def index_notes(lines, issues, section, previous=()):
    bullets, kinds, mentions = [], Counter(), defaultdict(list)
    for ordinal, (line_no, line) in enumerate(lines, 1):
        occurrences = list(candidates(line, issues, previous))
        for item in occurrences:
            kinds[item['kind']] += 1
            if item['kind'] == 'issue-candidate':
                mentions[item['number']].append(ordinal)
        bullets.append(dict(line=line_no, key=[section, ordinal, sha(line[2:].encode())],
                            occurrences=occurrences, symptomMapping='unreviewed'))
    need(bullets, 'no bullets')
    return dict(bullets=bullets, dispositions=dict(kinds),
                noLiteral=[b['key'][1] for b in bullets if not b['occurrences']],
                distinctIssueCandidates=len(mentions)), mentions


def prior_label(old, issue, cutoff):
    if issue['number'] in old:
        return old[issue['number']]['state']
    return 'FILED' if issue['created'] > cutoff else 'NOT PREVIOUSLY SEEN'


def census(old, new, cutoff):
    groups = defaultdict(list)
    for number in sorted(old.keys() | new.keys()):
        if number not in new:
            groups[old[number]['state']+'->missing'].append(number)
            continue
        label = prior_label(old, new[number], cutoff)
        groups[label+'->'+new[number]['state']].append(number)
    return dict(before=dict(Counter(i['state'] for i in old.values())),
                after=dict(Counter(i['state'] for i in new.values())), groups=dict(groups))


def cohorts(snapshot, tag, cited):
    """Reproduce the chart's filing and closing buckets, not the digest's matching rule."""
    order, rows = flow.tally(snapshot)
    preceding = order[order.index(tag) - 1]
    open_prior = {i['number'] for i in rows if i['filed'] == preceding and i['state'] == 'OPEN'}
    filed = {i['number'] for i in rows if i['filed'] == tag}
    by_reply = {i['number'] for i in rows if i['under'] == tag and i['replied']}
    by_time = {i['number'] for i in rows if i['under'] == tag and not i['replied']}
    selected = cited | open_prior | filed | by_reply | by_time
    return dict(preceding=preceding, precedingOpen=sorted(open_prior),
                both=sorted(cited & open_prior), onlyCited=sorted(cited - open_prior),
                onlyPrecedingOpen=sorted(open_prior - cited), filed=sorted(filed),
                chartByReply=sorted(by_reply), chartByClosingTime=sorted(by_time),
                ids={str(i['number']): i['id'] for i in rows if i['number'] in selected})


def named_replies(snapshot):
    replies = defaultdict(list)
    for c in snapshot['comments']:
        version = history.named_version(c)
        if version:
            replies[c['number']].append(dict(tag=version, id=c['id'], created=c['created'],
                                              updated=c['updated'], bodySHA256=c.get('bodySHA256')))
    return replies


def compare(previous, snapshot, pin, raw):
    delta = history.digest(previous, snapshot)
    tags = [r['tag'] for r in delta['releases']]
    need(pin['tag'] in tags, 'select a newly covered stable tag')
    tag = pin['tag']
    release = delta['releases'][tags.index(tag)]
    lines = verify_source(release, pin, raw)
    old = {i['number']: i for i in previous['issues']}
    new = {i['number']: i for i in snapshot['issues']}
    for key in ('issues', 'comments'):
        by_id = {i['id']: i for i in previous[key] if 'id' in i}
        for row in snapshot[key]:
            prior = by_id.get(row['id'])
            if prior:
                need(all(prior[k] == row[k] for k in ('number', 'created', 'account') if k in prior),
                     f'{key}: identity drift')
                need(prior.get('updated', '') <= row['updated'], f'{key}: update time regressed')
    notes, mentions = index_notes(lines, new, release['notes']['sha256'], old)
    matched = set(delta['matched'][tag])
    replies = named_replies(snapshot)
    earlier = named_replies(previous)
    # All named replies for this tag, not only the closed or referenced ones.
    named = {n for n, rows in replies.items() if any(r['tag'] == tag for r in rows)}
    cited = set(mentions)
    transitions = Counter()
    rows = []
    groups = cohorts(snapshot, tag, cited)
    for n in sorted(named | set(map(int, groups['ids']))):
        item = new[n]
        before = prior_label(old, item, previous['end'])
        if n in cited:
            transitions[before+'->'+item['state']] += 1
        rows.append(dict(number=n, id=item['id'], before=before, after=item['state'],
                         created=item['created'], updated=item['updated'], closed=item['closed'],
                         previousReasonRecorded='reason' in old.get(n, {}),
                         previousNamedReplies=earlier[n],
                         previousReason=old.get(n, {}).get('reason'), reason=item['reason'],
                         ordinals=mentions.get(n, []),
                         namedReplies=replies[n], matched=n in matched))
    common = [r['tag'] for r in previous['releases']]
    # Missing reports and replies are not negative evidence. Keep the two gaps distinct.
    comment_ids = {c['id'] for c in snapshot['comments']}
    gaps = dict(issues=sorted(old.keys() - new.keys()),
                comments=sorted(c['id'] for c in previous['comments'] if c['id'] not in comment_ids))
    return dict(schema='motion.private-reconciliation.v4', repository='rysana-os/ftlc',
                path=changelog(tag), pin=pin, section=release['notes'],
                windows=[[s['start'], s['end']] for s in (previous, snapshot)],
                snapshotDigests=[sha(encode(s, compact=True)) for s in (previous, snapshot)],
                population=census(old, new, previous['end']), noLongerObserved=gaps,
                runtime='NOT RUN', notes=notes, citedTransitions=dict(transitions),
                cohorts=groups,
                candidatesWithoutMatch=sorted(cited-matched), matchesWithoutCandidate=sorted(matched-cited),
                intersection=sorted(cited & matched), rows=rows, editionDelta=delta,
                priorTagComparison=dict(tags=common, partial=delta['priorPartial'],
                                        before=history.attribution(previous, common),
                                        after=history.attribution(snapshot, common)))


def read_local(name, limit):
    path = safe(ROOT, '.local/'+name)
    need(path.is_file() and path.stat().st_size <= limit, 'missing or oversized input')
    return path.read_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--edition', help='archived number, starting with 002')
    source.add_argument('--capture', help='local capture stem, compared with latest edition here')
    parser.add_argument('tag', help='new stable tag; requires .local/TAG.pin and .local/TAG.md')
    args = parser.parse_args()
    try:
        tag = match(VERSION, args.tag, 'version')
        site = journal.read(ROOT)
        if args.edition is not None:
            number = match(EDITION, args.edition, 'edition')
            need(number in site.editions and number != '001', 'select an edition from 002 on')
            item = site.editions[number]
            previous = site.editions[item['previous']]['snapshot']
            current = item['snapshot']
        else:
            previous = site.latest['snapshot']
            current = load(safe(ROOT, f'.local/{cards.slug(args.capture)}.json'))
        pin = decode(read_local(tag+'.pin', 4096))
        need(pin['tag'] == tag, 'incorrect pin')
        result = compare(previous, current, pin, read_local(tag+'.md', 1_000_000))
        print(json.dumps(result, sort_keys=True, allow_nan=False))
    except (OSError, ValueError, TypeError, KeyError, IndexError, RecursionError) as error:
        parser.error(f'cannot reconcile: {ascii(str(error)[:150])}')


if __name__ == '__main__':
    main()
