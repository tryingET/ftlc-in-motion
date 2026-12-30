"""Editorial input only. Watch decisions, not just changes to the tracker."""

import json
import re
from collections import defaultdict

from . import history
from .common import UPSTREAM, need, text

PUBLISHER = 260287438  # numeric GitHub account; 001 did not capture account IDs

# A permanent question has a reason to exist and a way to settle it. A reporter's
# other work and a card's issue are leads, not automatic additions to this list.
# Neither an empty digest nor a closed report takes anything off the desk.
DECISIONS = {
    'bend-dispatch': (
        [408], 'Can Bend 2 retire chunked dispatch?',
        'Compare generated indirect calls, both switches, short controls and long runs on a bounded stack. '
        'Return on calling convention, tail-call or code generator changes. A direct jump does not settle it.'),
    'bend-process': (
        [605], 'Can Bend 2 put the excluded Process.run test back?',
        'Repeat the actual generated program and descriptor controls on the candidate and the owner’s driver. '
        'Revisit after changes to spawn, libc, the driver or the workload. Check failure paths too.'),
    'packet': (
        [410], 'Can we trust a quiet build for a nested false assertion?',
        'Repeat packet.cpp: direct and nested, valid byte and nonconstant control, with and without promotion. '
        'Return on a diagnostic, flag or acceptance change.'),
    'iterators': (
        [32, 1385], 'Do we still need a reverse iterator adapter or pointer-specific overload?',
        'Revisit on lookup or iterator changes. Compare begin with data, and rend with the adapter, '
        'on the original program as well as a control.'),
    'wasm': (
        [542, 364], 'Do browser clients need to change the boundary or the shipped module?',
        'Recheck zero, nonzero and integer controls after ABI changes, then the actual client. '
        'For size, compare stripped and unstripped bytes, exports and behavior separately.'),
    'live': (
        [246, 681, 259], 'Can a live editor accept the temporary array instead of naming it?',
        'On deduction or browser bundle changes count elements in native and browser builds separately. '
        'Repeat the overload and qualification controls with that same browser bundle.'),
    'linkage': (
        [220], 'Is a successful multi-file build trustworthy?',
        'Recheck missing definitions and nonzero results after linkage changes. Vary build and link '
        'order with unequal inputs. Separate warm and cold builds.'),
    'plugins': (
        [1061, 1205, 1165, 496], 'Can a consumer use a dynamically loaded plugin?',
        'On loader, host or plugin changes check success, absent symbol and missing option at run time, '
        'then the intended plugin. An announcement or a library probe is not a consumer result.'),
    'cache': (
        [], 'Can an editor or REPL reuse earlier builds without returning stale output?',
        'On cache, multi-file or dependency changes, vary one included file, restore it, then repeat with '
        'empty caches. Compare output and dependency records with the same driver, not just elapsed time.'),
    'library': (
        [697, 701, 867], 'Can a build rely on a feature macro, or skip a costly workaround?',
        'On header, macro or front-end changes compare definedness with real instantiation. '
        'For a speed claim replay the original control with its sample spread before timing a real build.'),
    'tools': (
        [384, *range(964, 971)], 'Which tool workflows still need a workaround?',
        'On changed notes or replies read the actual request. Compare the specified option, generated artifact '
        'and caller; a comment count alone says nothing about support.'),
}


def desk_log(item, entries):
    """House-only checklist: no claim that code can judge the editorial answers."""
    need(entries.keys() == DECISIONS.keys() | {'previous'}, 'review every decision and the previous question')
    cards = {card['id'] for card in item['cards']}
    records = cards | {'/releases/' + tag for tag in item['releases']}
    for key, (status, slug, reason) in entries.items():
        need(status in ('investigated', 'held'), f'{key}: missing disposition')
        need(slug in records or (status == 'held' and slug is None), f'{key}: supply a record or explain the hold')
        text(reason)


def traces(site):
    from .features import selected
    refs = defaultdict(list)
    questions, leads, corrections = [], [], []
    for item in site.editions.values():
        number = item['number']
        if 'questions' in item:
            questions.append(dict(edition=number, written=item['written'], text=item['questions'],
                                  source=f'journal/{number}/edition.json#/questions'))
        for row in item.get('original', {}).get('comparisons', []):
            refs[row['issue']].append(dict(edition=number, source=row['record'], note=row['observation']))
        browser = item.get('original', {}).get('browser', {})
        for entry in browser.get('programs', []):
            refs[entry['issue']].append(dict(edition=number, source=browser['record'],
                                              program=entry['source'], note=browser['scope']))
        for card in item['cards']:
            ref = dict(edition=number, source=card['path'], kind=card['kind'], written=card['written'],
                       note=card.get('outcome', card['title']))
            if card['kind'] == 'correction':
                corrections.append(dict(ref, target=card['target']))
            pointed = {card['issue']} if card['issue'] else set()
            for citation in card['sources']:
                match = re.fullmatch(re.escape(UPSTREAM) + r'/issues/([1-9][0-9]*)(?:#[^?]*)?', citation['url'])
                if match:
                    pointed.add(int(match[1]))
            for issue in pointed:
                refs[issue].append(ref)
            if not card['issue'] and card['kind'] != 'correction':
                leads.append(ref)
        # A question can be answered outside a card. Name the source, not a neighbouring story.
        feature = selected(item)
        if feature:
            for n, (title, source) in feature.journeys.items():
                if source == '/questions':
                    refs[n].append(dict(edition=number, source=f'journal/{number}/edition.json#{source}',
                                        written=item['written'], kind='question', note=title))
    return questions, refs, leads, corrections


def resume(site, capture=None):
    from .features import selected
    questions, refs, leads, corrections = traces(site)
    tips = [(n, item['snapshot']) for n, item in site.editions.items()]
    if capture is not None:
        tips.append(('capture', capture))
    last = tips[-1][1]
    delta = history.digest(tips[-2][1], last) if len(tips) > 1 else None
    changes = defaultdict(list)
    if delta:
        for change in delta['issues'] + delta['comments']:
            changes[change['number']].append(change)
    readings, touched, declared = [], set(), set(refs)
    decisions = []
    for key, (numbers, question, trigger) in DECISIONS.items():
        declared.update(numbers)
        seen = []
        for edition, item in site.editions.items():
            feature = selected(item)
            if feature and key in feature.decisions:
                status, slug, reason = feature.decisions[key]
                record = None
                if slug:
                    record = (f'journal/{edition}/edition.json#{slug}' if slug.startswith('/')
                              else f'journal/{edition}/cards/{slug}.json')
                seen.append(dict(edition=edition, status=status, reason=reason, source=record))
        decisions.append(dict(key=key, issues=numbers, question=question, reopen=trigger, assessments=seen))
    # Report interim observations in chronological order. Do not shift the comparison
    # base: one digest always spans two edition endpoints (or the next named capture).
    sequence = []
    for number, final in tips:
        for tag, middle in site.intervals.get(number, {}).items():
            sequence.append((number, tag, middle))
        sequence.append((number, None, final))
    for name, interim, snap in sequence:
        issues = {i['number']: i for i in snap['issues']}
        comments = defaultdict(list)
        for c in snap['comments']:
            comments[c['number']].append(c)
        for row in snap['issues'] + snap['comments']:
            if row.get('account') == PUBLISHER:
                touched.add(row['number'])
        readings.append((name, interim, snap, issues, comments))
    reports = []
    for number in sorted(declared | touched):
        observations = []
        for name, interim, snap, issues, comments in readings:
            issue = issues.get(number)
            replies = comments[number]
            observations.append(dict(
                edition=name, interim=interim, end=snap['end'], partial=snap['schema'] != history.POLICY,
                state=issue['state'] if issue else 'not observed', count=issue['count'] if issue else None,
                publisherFiled=None if not issue or 'account' not in issue else issue['account'] == PUBLISHER,
                publisherComments=[c['id'] for c in replies if c.get('account') == PUBLISHER],
                namedReplies=[dict(id=c['id'], tag=version) for c in replies if (version := history.named_version(c))]))
        reports.append(dict(number=number, url=f'{UPSTREAM}/issues/{number}', records=refs[number],
                            readings=observations, differences=changes[number]))
    return dict(schema='motion.watch.v1', through=tips[-1][0], end=last['end'],
                comparedWith=tips[-2][0] if delta else None,
                releases=[r['tag'] for r in delta['releases']] if delta else [],
                questions=questions, decisions=decisions, reports=reports, unnumbered=leads, corrections=corrections)


def show(data, compact=False):
    print('Continuing investigations through', data['end'], '/ tracker observations, not test results.')
    for question in data['questions'][-1:]:
        print('Last question (source text):', json.dumps(question['text'], ensure_ascii=True))
    for row in data['decisions']:
        print(row['key'] + ':', row['question'], ' '.join('#'+str(n) for n in row['issues']))
        if not compact:
            print(' ', row['reopen'])
            for note in row['assessments'][-1:]:
                print(' ', note['edition'], note['status'], note['reason'], note['source'] or '')
    if not compact:
        clocks = [r['edition'] + ('/' + r['interim'] if r['interim'] else '') for r in data['reports'][0]['readings']]
        print('Readings:', ' -> '.join(clocks))
        print('* change across edition endpoints (not interim); 001 partial.')
        for row in data['reports']:
            states = [r['state'] for r in row['readings']]
            print('#'+str(row['number']), ' -> '.join(states), '*' if row['differences'] else '',
                  ', '.join(record['source'] for record in row['records']))
        print('Also inspect', len(data['unnumbered']), 'unnumbered cards and', len(data['corrections']),
              'corrections. Use --json for all questions and sources.')
