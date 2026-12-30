"""A revision names one verifiable passage, never an approximate search hit."""

import re
from html.parser import HTMLParser
from pathlib import Path

from .common import load, need, plain, safe, text
from .frozen import PAGES, table


class Passage(HTMLParser):
    void = set('area base br col embed hr img input link meta param source track wbr'.split())

    breaks = set(('article aside blockquote br button dd details div dl dt fieldset figcaption figure '
                  'footer form h1 h2 h3 h4 h5 h6 header hr li main nav ol option p pre section '
                  'summary table td th tr ul').split())

    def __init__(self, anchor):
        super().__init__()
        self.anchor = anchor
        self.count = 0
        self.stack = []
        self.output = []

    def handle_starttag(self, tag, attrs):
        found = dict(attrs).get('id') == self.anchor
        if found:
            self.count += 1
        if self.stack and tag in self.breaks:
            self.output.append(' ')
        if tag not in self.void and (self.stack or found):
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if self.stack and tag in self.breaks:
            self.output.append(' ')
        if tag in self.stack:
            while self.stack.pop() != tag:
                pass

    def handle_data(self, data):
        if self.stack and not {'template', 'script', 'style'}.intersection(self.stack):
            self.output.append(data)

    def extract(self, path):
        self.feed(path.read_text('utf-8'))
        self.close()
        need(self.count == 1 and not self.stack, 'expected a unique, complete HTML section')
        return ' '.join(''.join(self.output).split())


def pointer(data, fragment):
    need(fragment.startswith('/'), 'expected #/field or #/field/0/subfield')
    for key in fragment[1:].split('/'):
        if type(data) is dict:
            need(key in data, f'unknown field: {key}')
            data = data[key]
        else:
            need(type(data) is list and re.fullmatch('0|[1-9][0-9]*', key) and int(key) < len(data),
                 f'bad index: {key}')
            data = data[int(key)]
    need(type(data) in (str, int, float), 'point to a string or number')
    return str(data)


def resolve(root, target, originals, sources):
    name, _, fragment = plain(target, 300).partition('#')
    need(name in set(originals) | set(sources), f'not an edition source: {name}')
    path = safe(root, name)
    if name in PAGES:
        return Passage(fragment).extract(path)
    if name.endswith('.json'):
        return pointer(load(path), fragment)
    if name in ('issues.tsv', 'evidence.tsv'):
        field = 'issue' if name == 'issues.tsv' else 'comment_id'
        matches = [row for row in table(root, name) if row[field] == fragment]
        need(len(matches) == 1, f'no unique {field}')
        return '\t'.join(matches[0].values())
    if Path(name).suffix in {'.cpp', '.c', '.h', '.vtt', '.tsv'}:
        need(re.fullmatch('L[1-9][0-9]*', fragment), 'use #L followed by a line number')
        return path.read_text('utf-8').splitlines()[int(fragment[1:]) - 1]
    raise ValueError(f'no correction adapter for {name}; use a sourced note')


def check_correction(root, card, originals, sources):
    name = card['target'].partition('#')[0]
    if name not in originals:
        need(name in sources and name.split('/')[1] == card['edition'],
             'place a correction alongside its target edition')
        if '/cards/' in name:
            subject = load(root / Path(*Path(name).parts[:4]).with_suffix('.json'))
            need(subject['written'] < card['written'], 'must correct an earlier card')
    else:
        need(card['edition'] == '001', 'place original corrections in 001')
    passage = resolve(root, card['target'], originals, sources)
    quote = plain(card['old'])
    need(passage.count(quote) == 1 and passage.find(quote) == passage.rfind(quote),
         'old must occur exactly once inside target; use the quote command')
    need(text(card['replacement']).strip() != quote.strip(), 'replacement must differ')
    text(card['reason'])
