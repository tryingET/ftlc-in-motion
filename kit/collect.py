"""Opt-in public REST collector. Never run as part of a build."""

import base64
import os
import re
import time
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .common import VERSION, changelog, decode, encode, match, need, now, positive, sha, unique, write
from .history import MAINTAINER, POLICY, digest, named_version

API = 'https://api.github.com/repos/rysana-os/ftlc/'
LIMIT = 8_000_000


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def public_get(endpoint, params, *, authenticated=False):
    url = API + endpoint + ('?' + urlencode(params) if params else '')
    headers = {'User-Agent': 'FTLC-in-Motion/1', 'Accept': 'application/vnd.github+json',
               'X-GitHub-Api-Version': '2022-11-28'}
    if authenticated:
        token = os.environ.get('GITHUB_TOKEN')
        need(token, 'set GITHUB_TOKEN for --authenticated or omit that flag')
        headers['Authorization'] = f'Bearer {token}'
    try:
        with build_opener(NoRedirect).open(Request(url, headers=headers), timeout=30) as reply:
            need(reply.status == 200, f'{endpoint}: unexpected HTTP {reply.status}')
            raw = reply.read(LIMIT + 1)
            need(len(raw) <= LIMIT, f'{endpoint}: response too large')
            links = reply.headers.get('Link', '')
            value = decode(raw)
    except HTTPError as error:
        error.close()
        raise ValueError(f'{endpoint}: HTTP {error.code}; check API limits and retry later') from None
    time.sleep(0.25)
    return value, next_params(links)


def next_params(links):
    # Extract paging parameters only. Always request the original fixed API endpoint.
    links_next = re.findall(r'<([^>]+)>;\s*rel="next"', links)
    if not links_next:
        need(not re.search(r'\brel\s*=\s*"?next\b', links, re.I), 'unexpected pagination link')
        return None
    need(len(links_next) == 1, 'ambiguous next page')
    parts = parse_qs(urlsplit(links_next[0]).query)
    if 'after' in parts:
        return {'after': parts['after'][0]}
    need('page' in parts, 'missing pagination parameters')
    return {'page': positive(int(parts['page'][0]))}


def pages(get, endpoint, **params):
    records = []
    more = {'page': 1}
    seen = []
    for page in range(1, 201):
        need(more not in seen, 'repeated pagination cursor')
        seen.append(more)
        batch, more = get(endpoint, dict(params, per_page=100, **more))
        need(type(batch) is list and (not more or batch), f'incomplete {endpoint} page {page}')
        records.extend(batch)
        if not more:
            unique((item['id'] for item in records), endpoint + ' id')
            return records
    raise ValueError(f'{endpoint}: exceeded 200 pages, no snapshot')


def headings(lines):
    """Only top-level release headings outside backtick and tilde code fences."""
    fence = None
    for i, line in enumerate(lines):
        if fence:
            if re.fullmatch(r' {0,3}' + fence[0] + '{' + str(len(fence)) + r',}[ \t]*', line):
                fence = None
        elif opening := re.match(r' {0,3}(`{3,}|~{3,})', line):
            # A backtick fence cannot contain another backtick in its info string.
            if opening[1][0] != '`' or '`' not in line[opening.end():]:
                fence = opening[1]
        elif line.startswith('## '):
            yield i
    need(not fence, 'unterminated changelog fence; inspect the pinned file')


def section(get, release):
    tag = release['tag']
    obj, _ = get('commits/' + tag, {})
    commit = match('[a-f0-9]{40}', obj['sha'], 'tag commit')
    obj, _ = get('contents/' + changelog(tag), {'ref': commit})
    need(obj['encoding'] == 'base64', 'missing changelog bytes; check GitHub’s 1 MB contents limit')
    data = base64.b64decode(''.join(obj['content'].split()), validate=True)
    # GitHub line anchors count LF, not form feeds or Unicode paragraph separators.
    text = data.decode().replace('\r\n', '\n')
    need('\r' not in text, 'unsupported changelog line ending')
    lines = text.removesuffix('\n').split('\n')
    positions = list(headings(lines))
    starts = [i for i in positions
              if re.fullmatch(rf'## {re.escape(tag)} \([0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}\)', lines[i])]
    need(len(starts) == 1, f'{tag}: expected exactly one changelog section')
    first = starts[0]
    last = next((i for i in positions if i > first), len(lines))
    need(any(x.strip() for x in lines[first+1:last]), f'{tag}: empty changelog')
    portion = '\n'.join(lines[first:last]) + '\n'
    release.update(commit=commit, notes=dict(first=first+1, last=last, sha256=sha(portion.encode())))
    return portion


def catalog(get):
    items = []
    for release in pages(get, 'releases'):
        if not release['draft'] and not release['prerelease']:
            tag = match(VERSION, release['tag_name'], 'stable release tag')
            items.append(dict(tag=tag, published=release['published_at'], id=release['id']))
    return sorted(items, key=lambda x: x['published'])


def record(obj, number):
    user = obj['user']
    need(user is not None, f'missing account on #{number}: inspect manually')
    return dict(id=obj['id'], number=number, login=user['login'], account=user['id'],
                created=obj['created_at'], updated=obj['updated_at'],
                bodySHA256=sha((obj['body'] or '').encode()))


def census(get):
    issues, comments, pulls = [], [], set()
    for obj in pages(get, 'issues', state='all', sort='created', direction='asc'):
        number = positive(obj['number'])
        if 'pull_request' in obj:
            pulls.add(number)
            continue
        issues.append(dict(**record(obj, number), state=obj['state'].upper(), reason=obj['state_reason'],
                           closed=obj['closed_at'], count=obj['comments']))
    for obj in pages(get, 'issues/comments', sort='created', direction='asc'):
        number = int(match(re.escape(API) + r'issues/[1-9][0-9]*', obj['issue_url'],
                           'comment issue URL').split('/')[-1])
        if number in pulls:
            continue
        row = record(obj, number)
        prefix = re.match(r'^Fixed in \S+', obj['body'] or '')
        row['prefix'] = prefix[0] if prefix else None
        if not named_version(row):
            row['prefix'] = None
        comments.append(row)
    return sorted(issues, key=lambda x: x['number']), sorted(comments, key=lambda x: x['id'])


def collect(previous, output, get, clock=now):
    start = clock()
    initial = catalog(get)
    releases = [row.copy() for row in initial]
    notes = []
    for i, release in enumerate(releases):
        if i < len(previous['releases']):
            old = previous['releases'][i]
            release.update(commit=old['commit'], notes=old.get('notes'))
        else:
            notes.append(section(get, release))
    issues, comments = census(get)
    need(initial == catalog(get), 'the release list moved; retry')
    for item in releases[max(0, len(previous['releases']) - 1):]:
        obj, _ = get('commits/' + item['tag'], {})
        need(obj['sha'] == item['commit'], f"tag moved: {item['tag']}")
    snapshot = dict(schema=POLICY, maintainer=MAINTAINER, start=start, end=clock(),
                    releases=releases, issues=issues, comments=comments)
    result = digest(previous, snapshot)
    raw = encode(snapshot, compact=True)
    need(len(raw) <= LIMIT, 'snapshot exceeds edition budget')
    write(output, raw)
    return result, notes
