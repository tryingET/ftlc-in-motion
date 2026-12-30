"""One card is enough for a contribution. The generator treats every value as data."""

from .common import (EDITION, SLUG, encode, keys, match, need, now, plain, positive, recorded,
                     rows, safe, sha, text, unique, web, when, write)
from .targets import check_correction

FIELDS = {
    'story': '',
    'experiment': 'observer observedAt target method limits sourceSHA256 cases',
    'profile': 'login role',
    'follow-up': 'previous outcome',
    'correction': 'target old replacement reason',
}
COMMON = 'kind edition id title written author assistance text issue sources '
CASE = 'control tool toolSHA256 command expected observed'


def slug(value):
    return match(SLUG, text(value, 64), 'slug')


def byline(item):
    text(item['title'], 120)
    text(item['author'], 100)
    text(item['assistance'], 400)
    recorded(item['written'], 'writing time')


def draft(kind, number, name, clock=now):
    card = dict(kind=kind, edition=number, id=slug(name), title='TODO headline', written=clock(),
                author='TODO public byline', assistance='TODO AI use or none', text='TODO story and scope',
                issue=None, sources=[dict(label='TODO evidence', url='https://')])
    card.update({field: 'TODO ' + field for field in FIELDS[kind].split()})
    if kind == 'experiment':
        card['cases'] = [{field: 'TODO ' + field for field in CASE.split()} for _ in range(2)]
    return card


def add(root, editions, kind, number, name, source=None):
    need(number in editions, 'choose an existing edition or start one with new')
    card = draft(kind, number, name)
    path = safe(root, f'journal/{number}/cards/{name}.json')
    need(not path.exists(), f'already exists: {path.name}')
    if kind == 'experiment':
        need(source is not None, 'provide --source FILE.c or FILE.cpp')
        data = read_program(source)
        card['sourceSHA256'] = sha(data)
        write(safe(root, f'journal/{number}/cards/{name}{source.suffix}'), data)
    else:
        need(source is None, '--source is for experiments only')
    write(path, encode(card))
    return path.relative_to(root)


def read_program(path):
    need(path.suffix in ('.c', '.cpp') and path.is_file() and not path.is_symlink()
         and path.stat().st_size <= 64_000, 'expected a small regular .c or .cpp file')
    code = plain(path.read_bytes().decode('utf-8').replace('\r\n', '\n'), 64_000)
    return code.encode()


def experiment(root, path, item, sources):
    for key in ('observer', 'target', 'method', 'limits'):
        text(item[key])
    need(when(item['observedAt']) <= item['written'], 'observation after writing')
    files = [path[:-5] + suffix for suffix in ('.c', '.cpp') if path[:-5] + suffix in sources]
    need(len(files) == 1, 'provide exactly one .c or .cpp source alongside the card')
    program = read_program(safe(root, files[0]))
    need(sha(program) == item['sourceSHA256'] == sources[files[0]], 'source SHA-256 mismatch (use LF)')
    for row in rows(item['cases'], 'observed cases', 2, 32):
        keys(row, CASE)
        for field in CASE.split():
            value = plain(row[field], 1000)
            need(value.strip() != 'TODO ' + field, f'complete case field {field}')
        match('[a-f0-9]{64}', row['toolSHA256'], 'tool SHA-256')
    unique((case['control'].strip() for case in item['cases']), 'control')
    return files[0]


def check_card(root, path, item, editions, originals, sources):
    _, number, _, filename = path.split('/')
    kind = item['kind']
    need(kind in FIELDS, 'unknown contribution kind')
    extra = ''
    if 'desk' in item and kind != 'correction' and number != '001':
        need(item['desk'] in ('community', 'release', 'asking'), 'unknown editorial desk')
        extra = ' desk'
    keys(item, COMMON + FIELDS[kind] + extra)

    need(item['edition'] == number and slug(item['id']) + '.json' == filename, 'wrong card path')
    byline(item)
    need(editions[number]['written'] <= item['written'], 'card predates edition')
    text(item['text'], 12000)
    links = rows(item['sources'], 'citations', 1, 24)
    for link in links:
        keys(link, 'label url')
        text(link['label'], 120)
        web(link['url'])
    unique((entry['url'] for entry in links), 'citation URL')
    if item['issue'] is not None or kind in ('follow-up', 'profile'):
        positive(item['issue'])
    if kind == 'correction':
        check_correction(root, item, originals, sources)
    elif kind == 'profile':
        match(r'[a-zA-Z0-9][a-zA-Z0-9-]{0,38}(?:\[bot\])?', item['login'], 'public handle')
        text(item['role'], 120)
    elif kind == 'follow-up':
        previous = match(EDITION, item['previous'], 'earlier edition')
        need(previous in editions and previous < number, 'not an earlier edition')
        prior = editions[previous]
        numbers = {row['number'] for row in prior['snapshot']['issues']}
        numbers.update(row['issue'] for row in prior['cards'])
        need(item['issue'] in numbers, 'report absent from earlier edition')
        text(item['outcome'])
    elif kind == 'experiment':
        item['source'] = experiment(root, path, item, sources)
    item['path'] = path
