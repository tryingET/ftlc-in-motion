#!/usr/bin/env python3
"""Render a reviewed v1 case from stdin. No files, network, execution or posting."""

import datetime as dt
import json
import re
import sys
import unicodedata

TEMPLATE = '1495d6a363393d159da940d934971a53925521d8'
FIELDS = '''v route checked template latest asset driver docs search rights kind banner
            host commands files expected build run control'''.split()


class InvalidCase(ValueError):
    """Only static, non-sensitive explanations may be shown to the reader."""


def require(condition, message='check version and required fields'):
    if not condition:
        raise InvalidCase(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), 'duplicate JSON key')
    return obj


def text(value):
    require(isinstance(value, str) and value.strip() and len(value.encode()) <= 16000,
            'expected nonblank text, at most 16000 bytes')
    require(all(c in '\t\n' or unicodedata.category(c) not in {'Cc', 'Cf', 'Zp', 'Zl'} for c in value),
            'unsupported control or formatting character')
    return value


def fence(value, lang='text'):
    ticks = '`' * max([3] + [len(part) + 1 for part in re.findall('`+', value)])
    end = '' if value.endswith('\n') else '\n'
    return f'{ticks}{lang}\n{value}{end}{ticks}'


def validate(case):
    require(isinstance(case, dict) and type(case.get('v')) is int and case['v'] == 1)
    route = case.get('route')
    require(route in ('new', 'thread', 'requested', 'stop', 'incomplete'), 'unknown route')
    if route in ('stop', 'incomplete'):
        require(set(case) == {'v', 'route', 'reason', 'evidence'})
        text(case['reason'])
        text(case['evidence'])
        return

    fields = set(FIELDS)
    if route != 'thread':
        fields.add('title')
    if route != 'new':
        fields.update(['issue', 'delta'])
    if route == 'requested':
        fields.add('request')
    require(set(case) == fields, 'wrong fields for route')
    for key in fields - {'v', 'files', 'issue', 'run'}:
        text(case[key])
    if 'issue' in case:
        require(type(case['issue']) is int and 0 < case['issue'] <= 2**53 - 1, 'issue number')
    if 'request' in case:
        require(re.fullmatch(r'https://github\.com/rysana-os/ftlc/issues/' + str(case['issue']) +
                             r'#issuecomment-[1-9][0-9]*', case['request']), 'request URL')
    if 'title' in case:
        require(len(case['title']) <= 160 and not set('\n\t').intersection(case['title']), 'title')
    checked = case['checked']
    require(re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z', checked), 'UTC time')
    instant = dt.datetime.strptime(checked, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=dt.UTC)
    require(instant <= dt.datetime.now(dt.UTC), 'check time is in the future')
    require(case['template'] == TEMPLATE, 'template changed: hold')
    for key in ('asset', 'driver'):
        require(re.fullmatch('[a-f0-9]{64}', case[key]), 'expected SHA-256')
    match = re.fullmatch(r'ftlc ([0-9]+\.[0-9]+\.[0-9]+) \([A-Za-z0-9][A-Za-z0-9._-]*(?:, experimental)?\)', case['banner'])
    require(match and match[1] == case['latest'], 'latest release/banner mismatch')
    require(case['kind'] in ('wrong', 'reject', 'crash'), 'compiler failure kind')
    if case['kind'] == 'wrong':
        text(case['run'])
    else:
        require(case['run'] is None, 'no run after failed build')
    files = case['files']
    require(isinstance(files, dict) and 1 <= len(files) <= 12, 'expected 1–12 files')
    require(len({name.lower() for name in files}) == len(files), 'case collision')
    for name, source in files.items():
        require(len(name) <= 120 and re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*\.[A-Za-z0-9]+', name)
                and name.split('.')[0].lower() not in {'con', 'prn', 'aux', 'nul'}
                and not re.match(r'(?i)(com|lpt)[0-9]\.', name), 'use portable flat filenames')
        require(text(source).endswith('\n'), 'each source needs a final LF')


def render(c):
    route = c['route']
    if route in ('stop', 'incomplete'):
        return 1, f"NO DRAFT: {route}\n{fence(c['reason'])}\n{fence(c['evidence'])}\n"
    prefix = [f'PRIVATE REVIEW ONLY: {route}']
    if 'title' in c:
        prefix += ['Suggested title', fence(c['title'])]
    prefix += ['Checks (not for posting)', fence('\n'.join(
        f'{key}: {c[key]}' for key in ('checked', 'latest', 'template', 'asset', 'driver', 'docs', 'search', 'rights')))]
    body = []
    if 'issue' in c:
        link = 'Related to' if route == 'requested' else 'Retest of'
        body += [f"{link} #{c['issue']}", fence(c['delta'])]
    if 'request' in c:
        body.append('New report requested here: ' + c['request'])
    body += ['**Version** (`ftlc --version`):', f"`{c['banner']}`", fence(c['host']),
             '**Command:**', fence(c['commands'], 'sh'), '**Source** (as small as you can make it):']
    for name, source in c['files'].items():
        body += [f'`{name}`', fence(source, 'c' if name.endswith('.c') else 'cpp')]
    body += ['**Expected:**', fence(c['expected']), '**Got:**', 'Build', fence(c['build'])]
    if c['run'] is not None:
        body += ['Run', fence(c['run'])]
    body += ['Controls', fence(c['control'])]
    result = '\n\n'.join(prefix + ['--- DRAFT BODY ---'] + body) + '\n'
    return 0, result


def main():
    try:
        raw = sys.stdin.buffer.read(128001)
        require(len(raw) <= 128000, 'input too long')
        case = json.loads(raw.decode('utf-8'), object_pairs_hook=unique)
        validate(case)
        status, output = render(case)
        require(output.count('--- DRAFT BODY ---') == (1 if status == 0 else 0), 'reserved separator')
        require(len(output.encode()) <= 60000, 'reduce output to 60000 bytes')
    except InvalidCase as problem:
        print(f'Invalid case: {problem}. See SKILL.md.', file=sys.stderr)
        return 2
    except (ValueError, RecursionError, OverflowError):
        print('Invalid case. Check the v1 fields, limits and release evidence in SKILL.md.', file=sys.stderr)
        return 2
    sys.stdout.buffer.write(output.encode())
    return status


if __name__ == '__main__':
    sys.exit(main())
