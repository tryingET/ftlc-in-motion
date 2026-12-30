"""Read the 001 inventory. Only the exact navigation overlay is reversible."""

import csv
from io import StringIO

from .common import load, need, safe, sha

ORIGINAL = '0b67cbb3de3f560947add1aafa8fd3e8aa4e312b'
MANIFEST = 'e64c079f03c33819d417ddd6c9079681cec02c2e22581861c416203356372e93'
PAGES = ('index.html', 'lab.html', 'observatory.html', 'sources.html', 'contribute.html')
NAV = (
    ('An independent field journal</span>',
     'An independent field journal</span><span class="row"><a href="archive/">All editions</a>'
     '<a href="editions/001/#corrections">Corrections</a><a href="join/">Write for us</a></span>'),
    ('<div class="row"><a href="sources.html#credits">',
     '<div class="row"><a href="archive/">Journal archive</a>'
     '<a href="editions/001/#corrections">Edition notes</a><a href="sources.html#credits">'),
)
POINTER = ('  "edition": "001",', '  "edition": "001",\n  "journal": "journal.json",')


def original(name, data):
    if name not in PAGES and name != 'edition.json':
        return data
    for before, after in (NAV if name in PAGES else [POINTER]):
        need(data.count(after.encode()) == 1, f'{name}: missing journal navigation')
        data = data.replace(after.encode(), before.encode())
    return data


def inventory(root):
    """Authenticate the entire inventory before opening any named file."""
    current = safe(root, 'checksums.txt').read_bytes()
    restored = current
    for name in (*PAGES, 'edition.json'):
        data = safe(root, name).read_bytes()
        base = original(name, data)
        restored = restored.replace(f'{sha(data)}  {name}\n'.encode(), f'{sha(base)}  {name}\n'.encode())
    need(sha(restored) == MANIFEST, '001 overlay or checksums differ from the original release')
    files = {'checksums.txt': sha(current), '.nojekyll': sha(b'')}
    for line in current.decode().splitlines():
        digest, name = line.split('  ')
        files[name] = digest
    for name, expected in files.items():
        need(sha(safe(root, name).read_bytes()) == expected, f'001 file changed: {name}')
    return files


def table(root, name):
    data = (root / name).read_text('utf-8')
    return csv.DictReader(StringIO(data), delimiter='\t', quoting=csv.QUOTE_NONE)


def baseline(root):
    """Adapter, not an assertion that the first census included every comment."""
    info = load(root / 'edition.json')
    commits = {entry['version']: entry['commit'] for entry in info['endpoints']}
    releases = []
    for line in (root / 'releases.tsv').read_text('utf-8').splitlines():
        tag, published = line.split('\t')
        releases.append(dict(tag=tag, published=published, commit=commits.get(tag)))
    issues = [dict(number=int(row['issue']), login=row['reporter'], state=row['state'],
                   created=row['filed_utc'], closed=row['closed_utc'] or None,
                   count=int(row['comments'])) for row in table(root, 'issues.tsv')]
    comments = [dict(number=int(row['issue']), login=row['author'], id=int(row['comment_id']),
                     created=row['created_utc'], updated=row['updated_utc'], prefix=row['prefix'])
                for row in table(root, 'evidence.tsv')]
    return dict(schema='motion.partial.001', start=info['collected']['start'], end=info['collected']['end'],
                releases=releases, issues=issues, comments=comments)
