"""Offline checks for a project site, not a server mounted at /."""

import os
import re
import subprocess
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlsplit

from .common import SITE, need, safe, sha, unique, web, write
from . import features
from .frozen import ORIGINAL
from .pages import render

# Finished films are not part of an ordinary contribution. Pin each approved file.
MEDIA = {
    'kit/media/third-light.webp': 'f8706e1bf4e4fd9cc3a1a909ef1056488535c056fe7b9fae2fd4d151ad805f46',
    'kit/media/quay.webp': 'a87621b6b9676fd396a5086b3fac30212c6681bd72155f830f605a9522ce8953',
    'kit/media/two-doors.mp4': '1a166360ba335a8ad6273bada610127925fb2e9953c995359c448c0c45bfe56f',
    'kit/media/two-doors.vtt': 'bd6dbc326d33b540029affd04507cc60c3d86cdc234e791103ff9265b9fbe73f',
    'kit/media/two-doors.webp': 'fd8817cdf5f268d329f197e3eb7f338db56b730c752b0dd02d8f6f886b2406a4',
}
BASIC = {'kit/journal.css', 'kit/reader.js'} | MEDIA.keys()
FILM_SIZE = {'kit/media/two-doors.mp4': 4_071_119}
ASSETS = BASIC.copy()
for feature in features.FEATURES.values():
    MEDIA.update(feature.assets)
    ASSETS.update(feature.paths())
    FILM_SIZE[f'kit/media/{feature.film}.mp4'] = feature.size

OTHER = {'.gitattributes', '.gitignore', 'motion.py', 'Justfile', 'README.md', 'CONTRIBUTING.md',
         'METHOD.md', 'NOTICE.md', 'LICENSES/Frontier-Labs-Rider.txt', '.github/CODEOWNERS',
         '.github/pull_request_template.md', '.github/workflows/journal.yml',
         'skills/ftlc-report-issue/SKILL.md', 'skills/ftlc-report-issue/NOTICE.md',
         'skills/ftlc-report-issue/LICENSE', 'skills/ftlc-report-issue/scripts/draft.py'}
TOOLS = r'(?:(?:kit|tests)/[a-z_]+\.py|skills/motion-[a-z-]+/SKILL\.md)'


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.urls = []
        self.tags = []
        self.lang = self.policy = False

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        self.tags.append(tag)
        if 'id' in values:
            ident = values['id']
            need(ident and ident not in self.ids, f'empty or repeated ID {ident}')
            self.ids.add(ident)
        if tag == 'html':
            self.lang = bool(values.get('lang'))
        if values.get('http-equiv') == 'Content-Security-Policy':
            self.policy = "default-src 'none'" in values.get('content', '')
        if tag == 'img':
            need('alt' in values, 'missing alt')
        self.urls.extend(values[k] for k in ('href', 'src', 'poster') if k in values)


def local(path, link):
    if link.startswith('https://'):
        web(link, 65536)  # 001 includes encoded FTLC Live programs
        parts = urlsplit(link)
        link = parts._replace(netloc=parts.netloc.lower()).geturl()
        if not link.startswith(SITE):
            return None
    else:
        need(link and not link.startswith(('/', '\\')) and not urlsplit(link).scheme,
             f'{path}: use relative paths or HTTPS: {link}')
    full = urljoin(SITE + path, link)
    need(full.startswith(SITE), f'outside project site: {link}')
    parts = urlsplit(full[len(SITE):])
    name = unquote(parts.path)
    if not name or name.endswith('/'):
        name += 'index.html'
    return name, unquote(parts.fragment)


def links(root, names):
    ids, refs = {}, []
    for path in sorted(names):
        if path.endswith('.html'):
            reader = Links()
            reader.feed((root / path).read_text('utf-8'))
            reader.close()
            need(reader.lang and reader.policy and all(reader.tags.count(x) == 1 for x in ('h1', 'main', 'title')),
                 f'{path}: check lang, policy, title, main and h1')
            ids[path] = reader.ids
            refs.extend((path, x) for x in reader.urls)
        if path.endswith('.css'):
            data = (root / path).read_text('utf-8')
            refs.extend((path, x) for x in re.findall(r'''url\(['"]?([^'"()]+)['"]?\)''', data))
    for doc in ('README.md', 'CONTRIBUTING.md', 'NOTICE.md', 'METHOD.md'):
        path = root / doc
        if path.is_file():
            for x in re.findall(r'\]\(([^)]+)\)', path.read_text('utf-8')):
                if x.startswith('https://'):
                    refs.append((doc, x))
                else:
                    need(not x.startswith('/') and safe(root, x.split('#')[0]).exists(), f'{doc}: missing {x}')
    graph = {name: set() for name in ids}
    for path, ref in refs:
        target = local(path, ref)
        if not target:
            continue
        name, fragment = target
        need(name in names, f'{path}: broken path {ref}')
        if fragment and name in ids:
            need(fragment in ids[name], f'{path}: broken fragment {ref}')
        if path in ids and name in ids:
            graph[path].add(name)
    reached = {'index.html'}
    for _ in range(2):
        reached |= set().union(*(graph[name] for name in reached))
    need(not graph.keys() - reached, f'unreachable in two clicks: {sorted(graph.keys() - reached)}')
    return len(refs)


def public(site, generated):
    return site.originals.keys() | site.sources.keys() | generated.keys() | BASIC | features.active_paths(site)


def compare(root, outputs):
    for name in outputs:
        file = safe(root, name)
        need(file.is_file() and file.read_bytes() == outputs[name], f'stale {name}; run build')
    for folder in ('archive', 'experiments', 'people', 'join', 'editions'):
        for path in (root / folder).rglob('*'):
            need(not path.is_symlink() and (path.is_dir() or path.relative_to(root).as_posix() in outputs),
                 f'unexpected generated file: {path.name}')


def build(root, site, sample=False):
    outputs = render(root, site, sample)
    for name, data in outputs.items():
        path = safe(root, name)
        if not path.exists() or path.read_bytes() != data:
            write(path, data, replace=True)
    return outputs


def git(root, *args):
    return subprocess.check_output(['git', *args], cwd=root)


def entries(raw):
    return raw.decode().strip('\0').split('\0') if raw else []


def contribution_size(root, changed):
    need(sum((root / name).stat().st_size for name in changed) <= 24_000_000, 'PR over 24 MB')
    need(len([p for p in changed if re.fullmatch('journal/[0-9]{3}/edition.json', p)]) <= 1,
         'submit only one edition at a time')


def real_sources(item):
    reserved = ('example.com', 'example.net', 'example.org', 'example', 'invalid', 'localhost', 'test')
    for card in item['cards']:
        for citation in card['sources']:
            host = urlsplit(citation['url']).hostname.rstrip('.')
            need(not any(host == name or host.endswith('.' + name) for name in reserved),
                 f"{card['path']}: replace example or reserved citation: {host}")


def scope(root, site, outputs, base):
    for item in site.editions.values():
        if item['number'] != '001':
            for row in item['delta']['releases']:
                need(len(set(row['commit'])) > 1, 'practice or placeholder release commit')
    for item in site.editions.values():
        real_sources(item)
    for entry in entries(git(root, 'ls-files', '--stage', '-z')):
        need(entry.startswith('100644 '), f'expected a plain non-executable Git file: {entry}')
    known = public(site, outputs) | OTHER | ASSETS
    tracked = set(entries(git(root, 'ls-files', '-z', '--cached', '--others', '--exclude-standard')))
    need((public(site, outputs) | ASSETS) <= tracked, 'generated or source files missing from Git scope')
    check_mode = os.name != 'nt' and git(root, 'config', '--type=bool', '--default=true',
                                         '--get', 'core.fileMode').strip() == b'true'
    for name in sorted(tracked):
        need(name in known or re.fullmatch(TOOLS, name), f'outside the journal: {name}')
        path = safe(root, name)
        need(path.is_file(), f'missing: {name}')
        need(not check_mode or not path.stat().st_mode & 0o111, f'executable file: {name}')
        if name not in site.originals:
            capture = name.endswith(('/snapshot.json', '/changes.json')) or '/readings/' in name
            limit = 8_000_000 if capture else 2_000_000
            limit = FILM_SIZE.get(name, limit)
            need(path.stat().st_size <= limit, f'file budget exceeded: {name}')

    if not base:
        return
    try:
        commit = git(root, 'rev-parse', '--verify', '--end-of-options', base+'^{commit}').decode().strip()
        git(root, 'merge-base', '--is-ancestor', commit, 'HEAD')
    except subprocess.CalledProcessError as error:
        raise ValueError(f'Cannot verify {base} as an ancestor. Fetch and integrate the current base, '
                         'then rebuild and check again.') from error
    names = set(entries(git(root, 'ls-tree', '-r', '-z', '--name-only', commit)))
    if commit == ORIGINAL:
        need(names == site.originals.keys(), 'different first publication')
    changed = set(entries(git(root, 'diff', '--no-renames', '--name-only', '-z', commit, '--')))
    changed |= tracked - names
    locked = {p for p in names if p.startswith('journal/')}
    if commit != ORIGINAL:
        locked |= site.originals.keys()
    need(not locked & changed, f'published sources changed: {sorted(locked & changed)}')
    for name in locked:
        need(sha(git(root, 'show', commit+':'+name)) == sha(safe(root, name).read_bytes()), name)
    if any(p.startswith('journal/') for p in changed):
        need(changed <= (site.sources.keys() | outputs.keys()), 'separate contributions from kit or policy changes')
        contribution_size(root, changed)


def check(root, site, base=None, sample=False):
    outputs = render(root, site, sample)
    compare(root, outputs)
    if not sample:
        scope(root, site, outputs, base)
    names = public(site, outputs)
    for name, digest in MEDIA.items():
        need(sha(safe(root, name).read_bytes()) == digest, f'{name}: film asset differs')
    count = links(root, names)

    print(f'{len(site.editions)} edition(s), {len(site.originals)} original paths, '
          f'{len(site.sources)} added records, {count} link checks. '
          + (f'History checked against {base}.' if base else 'No Git base comparison.'))
    return names
