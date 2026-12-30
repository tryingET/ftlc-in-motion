"""The house sheet. The original film pages are frozen; share their CSS, not a lookalike."""

from html import escape as h

from .common import REPO
from . import doors, features

MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()


def date(stamp):
    year, month, day = map(int, stamp[:10].split('-'))
    return f'{day} {MONTHS[month-1]} {year}'


def span(item):
    start = '0.5.1' if item['number'] == '001' else item['delta']['after']
    return start + ' → ' + item['snapshot']['releases'][-1]['tag']


def mast(depth, section, item):
    brand = f'''<a class="brand" href="{depth}archive/"><img src="{depth}mark.svg" width="64" height="64" alt=""><span>FTLC <b>in Motion</b></span></a>'''
    links = [('archive', 'Editions'), ('experiments', 'Experiments'), ('people', 'People'), ('join', 'Write for us')]
    nav = ''.join(f'<a href="{depth}{key}/"' + (' class="current" aria-current="page"' if section == key else '')
                  + f'>{label}</a>' for key, label in links)
    running = f'<span class="date">Field journal</span><span>Independent of FTLC</span><a href="{REPO}">Source &amp; tools</a>'
    if item:
        running = f'''<span class="date">Edition {item['number']} &nbsp; / &nbsp; {date(item['written'])}</span>
<span>{span(item)}</span><span>An independent field journal</span>
<span class="row"><a href="{depth}archive/">All editions</a><a href="#corrections">Corrections</a><a href="{depth}join/">Write for us</a></span>'''
        if 'delta' in item:
            feature = 'Film' if doors.active(item) or features.selected(item) else 'Cover'
            nav = f'''<a href="#film" class="current" aria-current="page">{feature}</a><a href="#releases">Releases</a><a href="#replay">Playground</a>
<a href="#board">People</a><a href="#reports">Reports</a><a href="#matrix">Matrix</a><a href="#sources">Sources</a>'''
    return f'''<header class="wrap"><div class="mast">{brand}<nav aria-label="Journal">{nav}</nav></div>
<div class="running">{running}</div></header>'''


def page(section, title, deck, content, preview=False, item=None, full=False):
    depth = '../' * (1 + section.count('/'))
    flag = '<strong class="proof">Rehearsal only / invented data</strong>' if preview else ''
    if not full:
        content = f'''<div class="wrap insert"><div class="lead"><p class="kicker">{h(section.replace('/', ' / '))}</p>
<h1>{h(title)}</h1><p class="intro">{h(deck)}</p></div>{content}</div>'''
    edition = ' '+item['number'] if item else ''
    resources, css = '', ''
    if profile := features.selected(item):
        css = f' class="magazine {profile.style}"'
        resources = (f'<link rel="stylesheet" href="{depth}kit/{profile.style}.css">'
                     f'<script defer src="{depth}kit/{profile.style}.js"></script>')
    return f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self'; media-src 'self'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer"><meta name="theme-color" content="#fbf6ea"><meta name="description" content="{h(deck)}">
<title>{h(title)} | FTLC in Motion{edition}</title>
<link rel="icon" href="{depth}mark.svg">
<link rel="stylesheet" href="{depth}type.css"><link rel="stylesheet" href="{depth}cover.css">
<link rel="stylesheet" href="{depth}people.css"><link rel="stylesheet" href="{depth}kit/journal.css">
<script defer src="{depth}kit/reader.js"></script>
{resources}</head><body id="top"{css}><a class="skip" href="#read">Skip to the journal</a>{flag}
{mast(depth, section, item)}
<main id="read">{content}</main>
<footer class="wrap sitefoot"><div class="endlinks"><a class="brand" href="{depth}archive/">FTLC <b>in Motion</b></a>
<nav class="row" aria-label="Resources"><a href="{depth}index.html">Original 001</a><a href="{depth}journal.json">Catalogue JSON</a><a href="{REPO}">Source &amp; tools</a>
<a href="{REPO}/blob/main/NOTICE.md">Rights by path</a><a href="{depth}join/">Submit a correction</a><a href="#top">Top ↑</a></nav></div>
<p>An independent field journal. Not affiliated with the compiler project.</p></footer></body></html>
'''.encode()
