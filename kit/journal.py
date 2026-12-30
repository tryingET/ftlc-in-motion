"""Source of truth: one original edition, plus journal/NNN/ records. No generated inputs."""

import re
from dataclasses import dataclass

from . import cards, frozen, history
from .common import (EDITION, SLUG, encode, keys, load, need, now, safe, sha,
                     text, write)

PATH = rf'journal/({EDITION})/(edition\.json|snapshot\.json|cards/{SLUG}\.(?:json|c|cpp))'


@dataclass
class Journal:
    originals: dict
    sources: dict
    editions: dict

    @property
    def latest(self):
        return self.editions[next(reversed(self.editions))]


def records(root):
    directory = safe(root, 'journal')
    sources = {}
    for path in sorted(directory.rglob('*')):
        name = path.relative_to(root).as_posix()
        need(not path.is_symlink(), f'symlink: {name}')
        if path.is_dir():
            continue
        need(re.fullmatch(PATH, name), f'unknown journal file: {name}')
        limit = 8_000_000 if path.name == 'snapshot.json' else 192_000
        need(path.is_file() and path.stat().st_size <= limit, f'oversized record: {name}')
        raw = path.read_bytes()
        need(b'\r' not in raw, f'{name}: save with LF line endings, then rebuild')
        sources[name] = sha(raw)

    return sources


def first(root):
    snapshot = frozen.baseline(root)
    original = load(root / 'edition.json')
    replies = history.attribution(snapshot, [row['tag'] for row in original['releases']])
    for row in original['releases']:
        need(row['closedReportsWithFixReply'] == len(replies['matched'][row['tag']]),
             f"reply count differs for {row['tag']}")
    return dict(number='001', previous=None, title='The third light', author='tryingET',
                assistance='With AI assistance', written=snapshot['end'], snapshot=snapshot,
                releases=original['releases'], cards=[], original=original,
                people=load(root / 'observatory.json')['people'])


def read(root):
    site = Journal(frozen.inventory(root), records(root), {'001': first(root)})
    used = set()
    for path in site.sources:
        if not path.endswith('/edition.json') or '/cards/' in path:
            continue
        number = path.split('/')[1]
        try:
            item = load(root / path)
            keys(item, 'number previous title author assistance written introduction releases questions snapshotSHA256')
            need(item['number'] == number == f'{len(site.editions) + 1:03d}' and
                 item['previous'] == site.latest['number'], 'non-contiguous edition chain')
            cards.byline(item)
            text(item['introduction'], 10000)
            text(item['questions'])
            capture = f'journal/{number}/snapshot.json'
            need(capture in site.sources and site.sources[capture] == item['snapshotSHA256'],
                 f'{capture}: snapshot hash mismatch')
            snap = load(root / capture)
            need(snap['end'] <= item['written'], 'edition written before capture ended')
            delta = history.digest(site.latest['snapshot'], snap)
            tags = [r['tag'] for r in delta['releases']]
            need(tags and type(item['releases']) is dict and set(item['releases']) == set(tags),
                 'summarize exactly the new stable releases')
            for summary in item['releases'].values():
                text(summary)
        except (KeyError, ValueError, TypeError, IndexError) as error:
            raise ValueError(f'{path}: {error}') from error
        site.editions[number] = dict(item, snapshot=snap, delta=delta, cards=[])
        used.update((path, capture))
    for path in site.sources:
        if '/cards/' not in path or not path.endswith('.json'):
            continue
        number = path.split('/')[1]
        need(number in site.editions, f'{path}: edition missing')
        try:
            item = load(root / path)
            cards.check_card(root, path, item, site.editions, site.originals, site.sources)
        except (KeyError, ValueError, TypeError, IndexError) as error:
            raise ValueError(f'{path}: {error}') from error
        site.editions[number]['cards'].append(item)
        used.add(path)
        if 'source' in item:
            used.add(item['source'])
    need(used == site.sources.keys(), f'unused sources: {sorted(site.sources.keys() - used)}')
    for edition in site.editions.values():
        edition['cards'].sort(key=lambda card: (card['written'], card['id']))
    return site


def new(root, site, snapshot, clock=now):
    prior = site.latest
    number = f'{len(site.editions)+1:03d}'
    need(len(number) == 3, 'edition counter exhausted')
    delta = history.digest(prior['snapshot'], snapshot)
    need(delta['releases'], 'no new stable release; use add for a contribution to an existing edition')
    data = encode(snapshot, compact=True)
    need(len(data) <= 8_000_000, 'capture too large')
    item = dict(number=number, previous=prior['number'], title='TODO headline', written=clock(),
                author='TODO public byline', assistance='TODO AI use or none', introduction='TODO the story',
                questions='TODO open questions', snapshotSHA256=sha(data),
                releases={r['tag']: 'TODO in your own words, with scope' for r in delta['releases']})
    folder = safe(root, f'journal/{number}')
    need(not folder.exists(), f'already exists: {folder}')
    write(folder / 'snapshot.json', data)
    write(folder / 'edition.json', encode(item))
    return folder.relative_to(root)
