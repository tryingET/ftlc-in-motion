"""Data boundaries shared by the reader, generator and collector."""

import errno
import hashlib
import json
import os
import re
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
REPO = 'https://github.com/tryingET/ftlc-in-motion'
SITE = 'https://tryinget.github.io/ftlc-in-motion/'
UPSTREAM = 'https://github.com/rysana-os/ftlc'
STAMP = '%Y-%m-%dT%H:%M:%SZ'
VERSION = r'[0-9]+\.[0-9]+\.[0-9]+'
EDITION = r'[0-9]{3}'
SLUG = r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def now():
    return datetime.now(timezone.utc).strftime(STAMP)


def when(value):
    need(type(value) is str and datetime.strptime(value, STAMP).strftime(STAMP) == value,
         f'use UTC YYYY-MM-DDTHH:MM:SSZ, not {value!r}')
    return value


def recorded(value, label):
    allowance = datetime.now(timezone.utc) + timedelta(minutes=5)
    need(when(value) <= allowance.strftime(STAMP), f'{label} in the future: {value}')
    return value


def sha(data):
    return hashlib.sha256(data).hexdigest()


def match(pattern, value, label):
    need(type(value) is str and re.fullmatch(pattern, value), f'invalid {label}: {value!r}')
    return value


def changelog(tag):
    """The last single-file release was 0.5.7. Never guess or retry on a different ref."""
    match(VERSION, tag, 'release tag')
    if tuple(map(int, tag.split('.'))) < (0, 5, 8):
        return 'docs/changes.md'
    return f'docs/changes/v{tag}.md'


def positive(value):
    need(type(value) is int and value > 0, f'expected positive integer, got {value!r}')
    return value


def plain(value, limit=4000):
    need(type(value) is str and 0 < len(value) <= limit and value.strip()
         and not re.search(r'[\x00-\x08\x0b-\x1f\x7f-\x9f\ud800-\udfff]', value),
         f'expected plain text (max {limit} characters): {str(value)[:55]!r}')
    need(not re.search(r'[\u061c\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]', value),
         'invisible or directional control: describe it using a visible code point instead')
    return value


# Match our actual prompts, not words like TODOlist or verbatim diagnostics.
PROMPTS = {'TODO', 'TODO headline', 'TODO public byline', 'TODO AI use or none', 'TODO story and scope',
           'TODO evidence', 'TODO the story', 'TODO open questions', 'TODO in your own words, with scope',
           'TODO observer', 'TODO target', 'TODO method', 'TODO limits', 'TODO role', 'TODO outcome',
           'TODO reason', 'TODO replacement'}


def text(value, limit=4000):
    need(plain(value, limit).strip() not in PROMPTS, f'expected finished text: {value!r}')
    return value


def web(link, limit=1024):
    parts = urlsplit(text(link, limit))
    # Public DNS names only, not IP literals. An editor still needs to visit the source.
    host = parts.netloc.lower()
    labels = host.split('.')
    need(link.startswith('https://') and host.isascii() and len(host) <= 253 and len(labels) >= 2
         and all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', x) for x in labels)
         and labels[-1][0].isalpha() and labels[-1] not in ('local', 'internal', 'localhost', 'lan')
         and not re.search(r'[\s\\<>"\']', link),
         f'expected public https:// link: {link!r}')
    return link


def keys(data, fields):
    need(type(data) is dict, 'expected a JSON object')
    difference = set(data) ^ set(fields.split())
    need(not difference, f'missing or unexpected fields: {sorted(difference)}')


def rows(items, label, minimum=1, maximum=100000):
    need(type(items) is list and minimum <= len(items) <= maximum,
         f'{label} must be a list with {minimum} to {maximum} entries')
    return items


def unique(items, label):
    items = list(items)
    need(len(items) == len(set(items)), f'duplicate {label}')


def encode(data, *, compact=False):
    options = dict(separators=(',', ':')) if compact else dict(indent=2)
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, allow_nan=False, **options) + '\n').encode()


def decode(data):
    def obj(pairs):
        unique((name for name, _ in pairs), 'JSON field')
        return dict(pairs)
    return json.loads(data.decode('utf-8'), object_pairs_hook=obj,
                      parse_constant=lambda x: need(False, f'not JSON: {x}'))


def safe(root, name):
    path = root
    need(not Path(name).is_absolute() and '..' not in Path(name).parts, f'invalid path: {name}')
    for component in Path(name).parts:
        path = path / component
        need(not path.is_symlink(), f'symlink: {path}')
    return path


def load(path, limit=8_000_000):
    need(path.is_file() and path.stat().st_size <= limit, f'missing or oversized: {path}')
    try:
        return decode(path.read_bytes())
    except ValueError as error:
        raise ValueError(f'{path}: {error}') from error



def write(path, data, *, replace=False):
    """Never overwrite new inputs. Publish atomically where hard links are supported."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(data)
            handle.close()
            temp.chmod(0o644)
            if replace:
                temp.replace(path)
            else:
                try:
                    os.link(temp, path)
                except OSError as error:
                    unsupported = {errno.ENOTSUP, getattr(errno, 'EOPNOTSUPP', None),
                                   errno.EPERM, errno.EACCES, errno.ENOSYS}
                    if error.errno not in unsupported and getattr(error, 'winerror', None) != 1:
                        raise
                    # FAT and some mounted workspaces cannot link. Still create exclusively.
                    with path.open('xb') as output:
                        output.write(data)
                    path.chmod(0o644)

        finally:
            temp.unlink(missing_ok=True)
