"""Edition 003, The wrong floor. A house with two lifts and one goods lift.

The two games take every result from a card's recorded cases. The small tables and the closing counts come
from item['observations'], which the caller derives from the test records and the tracker readings. The scripts
read the printed tables and nothing else. A combination without a row stays a dash here and says so in the game.
"""

import re
from html import escape as h

from .common import REPO, need
from .display import link, report

ALT = ('Opening frame of The wrong floor. A house at night, cut open. Lift a stands on floor 1. '
       'Lift b stands on floor 3, above a dashed box on floor 2.')
INVITE = 'Watch The wrong floor'
DURATION = '53.5 s'
RETURNING = 'Old questions, new answers'
STRIP = (('replay', 'Call the lifts'), ('quiet', 'Guess the silence'), ('journeys', 'Old questions'), ('testrecords', 'Test records'))
RECORDS = '../../journal/003/checks.json'
MEDIA = '../../kit/media/wrong-floor'

TOOLS = ('0.5.6', '0.5.7', '0.5.8', 'g++', 'clang++')
COUNTERS = {'Template': 'Template, steps 1 and 2', 'Plain': 'Plain counter, steps 1 and 2',
            'Equal': 'Template, both steps 1'}
BUILDS = {'a first -O0': 'a.cpp first, -O0', 'a first -O2': 'a.cpp first, -O2',
          'b first -O0': 'b.cpp first, -O0', 'separate -O0': 'Compiled separately, -O0'}
CHECKS = {'Direct int': 'Four bytes, checked directly', 'Nested int': 'Four bytes, one more function',
          'Nested char': 'One byte, one more function', 'Atomic load': 'A value read at run time'}
CHECKERS = ('0.5.6', '0.5.7', '0.5.8', 'GCC', 'Clang')
PITCH, GROUND, TOP = 62, 596, 8
GOLD, MINT, CORAL, NIGHT = '#ffc05f', '#7fe7cf', '#ff8a70', '#080e26'

SCENES = (
    'FTLC 0.5.7, the first two calls. Lift a stands on floor 1. Lift b stands on floor 3. A dashed box marks floor 2.',
    'One call each. a.cpp climbs one floor, b.cpp climbs two.',
    'Both lifts wait on floor 0. Four question marks.',
    'The expected floors: 1, 2, 2, 4. g++ and clang++ print them too.',
    'The source, shortened. a.cpp has a step of 1, b.cpp a step of 2. Both include steps.h.',
    'FTLC 0.5.6 with a.cpp first in the build: 1, 2, 3, 4.',
    'FTLC 0.5.6 with b.cpp first in the build: 2, 4, 6, 8.',
    'FTLC 0.5.7: 1, 3, 4, 6.',
    'FTLC 0.5.7, the second call: 1 + 2 = 3. With its own count it would be 0 + 2 = 2.',
    'Still FTLC 0.5.7, now with a plain counter: 1, 2, 2, 4.',
    'FTLC 0.5.8, with the template again: 1, 2, 2, 4.',
    'All three releases in one table, under the expected floors.',
    'Both faces share one lift. It hangs between two floors beside a question mark. This is a question, not a result.')


def rect(x, y, width, height, fill, radius=0):
    corner = f' rx="{radius}"' if radius else ''
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{fill}"{corner}/>'


def face(x, y):
    """Two moods. The stylesheet shows one of them."""
    return f'''<g transform="translate({x} {y})">{rect(-37, -21, 74, 38, NIGHT, 9)}
<circle cx="-14" cy="-5" r="8" fill="#fffdf2"/><circle cx="14" cy="-5" r="8" fill="#fffdf2"/>
<circle class="look" cx="-12" cy="-4" r="4" fill="{NIGHT}"/><circle class="look" cx="16" cy="-4" r="4" fill="{NIGHT}"/>
<path class="smile" d="M-7 7q7 7 14 0" fill="none" stroke="{CORAL}" stroke-width="3" stroke-linecap="round"/>
<path class="frown" d="M-7 11q7 -7 14 0M-24 -14l12 -5M24 -14l-12 -5" fill="none" stroke="{CORAL}" stroke-width="3" stroke-linecap="round"/></g>'''


def cabin(name, x, y, fill):
    return f'''<g class="cabin">{rect(x - 46, y - 52, 92, 50, fill, 11)}{rect(x - 46, y - 11, 92, 9, '#00000030', 5)}
{rect(x - 13, y - 63, 26, 17, fill, 6)}<text x="{x}" y="{y - 50}" class="tag">{name}</text>{face(x, y - 28)}</g>'''


def greeting():
    """The two narrators, small, above the headline. Decoration only."""
    return f'''<svg class="greeting" viewBox="0 0 236 92" aria-hidden="true"><path d="M58 0v30M178 0v12" stroke="#8d96c4" stroke-width="3"/>
{cabin('a', 58, 88, GOLD)}<g class="worried">{cabin('b', 178, 70, MINT)}</g></svg>'''


FURNITURE = {
    'sofa': rect(-46, -30, 60, 24, '#c65f56', 6) + rect(-51, -19, 13, 17, '#a94a48', 4) + rect(6, -19, 13, 17, '#a94a48', 4)
            + rect(-40, -17, 48, 11, '#dd7a68', 3) + rect(36, -38, 2, 38, NIGHT) + '<path d="M28 -34h18l-4 -12h-10z" fill="#ffe0a0"/>',
    'desk': rect(-42, -20, 84, 4, '#8a5a48') + rect(-37, -16, 4, 16, '#6a4338') + rect(33, -16, 4, 16, '#6a4338')
            + rect(-20, -46, 40, 24, NIGHT, 3) + rect(-15, -41, 18, 2, GOLD) + rect(-15, -36, 26, 2, MINT) + rect(-15, -31, 12, 2, CORAL),
    'books': rect(-40, -48, 80, 48, '#6d4640', 3) + ''.join(
        rect(-36, -44 + 15 * row, 72, 12, '#33243a') + ''.join(
            rect(-34 + 8 * k, -42 + 15 * row + (k * 3 + row) % 3, 5, 10 - (k * 3 + row) % 3, (GOLD, MINT, CORAL, '#9fb0ff', '#fff2d6')[(k * 3 + row) % 5])
            for k in range(8) if (k + row * 3) % 7 != 5) for row in range(3)),
    'plant': '<path d="M0 -14q-26 -8 -22 -28q16 4 22 28q-6 -26 0 -36q8 12 0 36q8 -26 22 -28q4 20 -22 28" fill="#4fae8d"/>'
             '<path d="M-13 -16h26l-4 16h-18z" fill="#e08259"/>',
    'cat': rect(-32, -7, 64, 7, '#a24d63', 3) + '<path d="M22 -9q22 0 17 -20" fill="none" stroke="#33304f" stroke-width="5" stroke-linecap="round"/>'
           '<ellipse cx="4" cy="-18" rx="21" ry="12" fill="#33304f"/><path d="M-26 -26l1 -14l8 7h4l8 -7l1 14q-11 13 -22 0" fill="#33304f"/>'
           f'<circle cx="-19" cy="-27" r="2" fill="{GOLD}"/><circle cx="-10" cy="-27" r="2" fill="{GOLD}"/>',
    'bed': rect(-50, -32, 6, 32, '#7a5148', 2) + rect(44, -20, 6, 20, '#7a5148', 2) + rect(-45, -13, 90, 8, '#8f6153')
           + rect(-42, -22, 24, 10, '#fffdf2', 5) + '<circle cx="-29" cy="-24" r="7" fill="#d69b7b"/>' + rect(-19, -25, 64, 14, '#6f7fd0', 6),
}
TENANTS = (('sofa', 'cat', 'books'), ('plant', 'sofa', 'bed'), ('bed', 'plant', 'sofa'), ('desk', 'bed', 'plant'), ('cat', 'books', 'desk'),
           ('sofa', 'desk', 'books'), ('plant', 'sofa', 'bed'), ('books', 'plant', 'cat'), ('desk', 'books', 'sofa'))
PAPERS = ('#7d4a63', '#47538c', '#8a5b4d', '#3d6a78', '#6a4b80')


def house():
    """Two shafts, nine floors. The script moves the lifts by whole floors; the picture knows no results."""
    ceiling = GROUND - PITCH * (TOP + 1)
    parts = []
    for floor, tenants in enumerate(TENANTS):
        base = GROUND - PITCH * floor
        for bay, (x, width) in enumerate(((20, 130), (260, 120), (490, 130))):
            parts.append(rect(x, base - PITCH, width, PITCH, PAPERS[(floor * 2 + bay) % 5])
                         + f'<use href="#lf-{tenants[bay]}" transform="translate({x + width // 2} {base - 4})"/>'
                         + (rect(x, base - PITCH, width, PITCH, '#0b1033a0') if (floor * 5 + bay * 3) % 7 == 2 else ''))
        parts.append(rect(12, base - 4, 616, 6, '#4a5189'))
    shafts, rides, flags = [], [], []
    for name, x, fill, side in (('a', 205, GOLD, -1), ('b', 435, MINT, 1)):
        shafts.append(rect(x - 55, ceiling, 110, GROUND - ceiling, '#0e1539') + ''.join(
            f'<text x="{x}" y="{GROUND - PITCH * n - 20}" class="floor">{n}</text>' for n in range(TOP + 1))
            + f'<circle cx="{x}" cy="{ceiling - 9}" r="11" fill="#4a5189"/><circle cx="{x}" cy="{ceiling - 9}" r="5" fill="{fill}"/>')
        rides.append(f'''<g class="ghost ghost-{name}" hidden><rect x="{x - 45}" y="{GROUND - 54}" width="90" height="50" rx="10" fill="#0b1033d8" stroke="{fill}" stroke-width="4" stroke-dasharray="10 7"/>
<text x="{x}" y="{GROUND - 18}" class="number number-{name}"></text></g>
<g class="ride ride-{name}"><path d="M{x - 6} {GROUND - 60}V-60M{x + 6} {GROUND - 60}V-60" stroke="#8d96c4" stroke-width="2.5"/>{cabin(name, x, GROUND - 3, fill)}</g>''')
        at = x + side * 88
        flags.append(f'''<g class="ride ride-{name} flag flag-{name}" hidden><path d="M{at - side * 20} {GROUND - 40}l{-side * 18} 10l{side * 18} 10z"/>
<rect x="{at - 25}" y="{GROUND - 55}" width="50" height="48" rx="9"/><text x="{at}" y="{GROUND - 18}" class="number"></text></g>''')
    symbols = ''.join(f'<g id="lf-{key}">{markup}</g>' for key, markup in FURNITURE.items())
    signs = ''.join(rect(x - 62, GROUND + 9, 124, 30, fill, 7) + f'<text x="{x}" y="{GROUND + 31}" class="sign">{name}.cpp <tspan class="step"></tspan></text>'
                    for name, x, fill in (('a', 205, GOLD), ('b', 435, MINT)))
    return f'''<svg class="house" viewBox="0 0 640 640" aria-hidden="true"><defs>{symbols}
<clipPath id="lf-shafts"><rect x="150" y="{ceiling}" width="110" height="{GROUND - ceiling}"/><rect x="380" y="{ceiling}" width="110" height="{GROUND - ceiling}"/></clipPath></defs>
{rect(0, GROUND, 640, 60, '#0d1230')}{rect(6, ceiling - 8, 628, 8, '#4a5189', 3)}{rect(12, ceiling, 616, GROUND - ceiling, '#262c58')}
{rect(552, ceiling - 28, 40, 20, '#262c58', 2)}{''.join(parts)}{''.join(shafts)}<g clip-path="url(#lf-shafts)">{''.join(rides)}</g>{''.join(flags)}{signs}</svg>'''


def cover(item):
    first, _, second = item['title'].partition(', ')
    title = f'{h(first)}, <span>{h(second)}</span>' if second else h(first)
    return f'''<section id="film" class="on-dark liftcover" aria-labelledby="story"><div class="wrap cover">
<div class="headline">{greeting()}<p class="kicker">Film 03 &nbsp; / &nbsp; C++ &amp; a shared count</p>
<h1 id="story">{title}</h1>
<p class="intro">Press two. The lift stops at three. Ride along through three FTLC releases and see where it lands.</p>
<div class="row"><button type="button" id="watch" class="button" hidden><span aria-hidden="true">▶</span> Watch film <small>{DURATION}</small></button>
<a class="textlink" href="#replay">Call the lifts ↓</a></div></div>
<figure id="player"><div class="theatre">
<video id="episode" width="1920" height="1080" controls playsinline preload="none" poster="{MEDIA}.webp" aria-label="The wrong floor, a narrated film with open captions. {h(ALT)}">
<source src="{MEDIA}.mp4" type="video/mp4">
<track kind="captions" label="English (also on screen)" srclang="en" src="{MEDIA}.vtt">
<a href="{MEDIA}.mp4">Download the film</a></video>
<button type="button" id="poster" hidden><span><b aria-hidden="true">▶</b> Play The wrong floor</span></button></div>
<figcaption class="running"><span>English &nbsp; / &nbsp; AI voice &amp; film</span><a href="#transcript">Transcript</a>
<a href="{MEDIA}.mp4" download>MP4 ↓</a></figcaption></figure></div></section>'''


def transcript(root):
    cues = (root / 'kit/media/wrong-floor.vtt').read_text('utf-8').strip().split('\n\n')[1:]
    need(len(cues) == len(SCENES), 'describe every scene of the film')
    lines = []
    for cue, scene in zip(cues, SCENES, strict=True):
        _, clock, *spoken = cue.splitlines()
        lines.append(f'<li><b>{h(clock[3:8])}</b><div><p>{h(" ".join(spoken))}</p><p class="note">On screen: {h(scene)}</p></div></li>')
    files = ' / '.join(link('../../journal/003/cards/steps/' + name, name) for name in ('a.cpp', 'b.cpp', 'steps.h'))
    return f'''<details id="transcript"><summary>The wrong floor / Transcript &amp; credits</summary>
<p>Lift b tells the story. Each lift stands for one of the two source files. When a run is shown, a lift stops at the number the program printed.
The house, the ride between floors and the last scene are illustrations. They don’t show how a compiler works inside.</p>
<ol class="spoken">{''.join(lines)}</ol>
<p>The code in the film is shortened. It leaves out the small enum in steps.h that holds each file’s step. The complete files: {files}</p>
<p>The scene with the plain counter is about 0.5.7 only. On 0.5.6, the same change printed 1, 1, 2, 2.</p>
<p>Story, design and animation by a Claude agent in Nodecode. Synthetic voice: Martha, Kitten TTS2 Mini. No music.
{link(REPO + '/blob/main/NOTICE.md', 'Terms for the film')} / <a href="#film">Back to the film ↑</a></p></details>'''


def small_table(caption, columns, rows):
    need(all(len(values) == len(columns) and all(type(v) is str and v for v in values) for _, *values in rows), 'incomplete row in ' + caption)
    head = ''.join(f'<th scope="col">{h(c)}</th>' for c in columns)
    body = ''.join(f'<tr><th scope="row">{h(name)}</th>' + ''.join(f'<td>{h(value)}</td>' for value in values) + '</tr>' for name, *values in rows)
    return f'''<div class="tablebox liftfacts" tabindex="0" role="region" aria-label="{h(caption)}"><table><caption>{h(caption)}</caption>
<thead><tr><th scope="col">Test</th>{head}</tr></thead><tbody>{body}</tbody></table></div>'''


def last_word(item):
    """The caller counts. The article states these numbers in words, so a different count needs a new text."""
    replied, reporters, waiting = item['observations']['closing']
    need((replied, reporters, waiting) == (160, 78, 23) and len(item['delta']['matched']['0.5.7']) == replied,
         'the closing counts differ from the article')
    total = replied + reporters + waiting
    return f'''<figure class="lastword"><svg viewBox="0 0 {total} 16" preserveAspectRatio="none" aria-hidden="true">
<rect class="spoke-maintainer" width="{replied}" height="16"/><rect class="spoke-reporter" x="{replied}" width="{reporters}" height="16"/><rect class="spoke-nobody" x="{replied + reporters}" width="{waiting}" height="16"/></svg>
<figcaption><ul><li class="spoke-maintainer"><b>{replied}</b> closed, with “Fixed in 0.5.7” from the maintainer’s account</li><li class="spoke-reporter"><b>{reporters}</b> closed without it, with a comment from the reporter’s account</li>
<li class="spoke-nobody"><b>{waiting}</b> still open</li></ul><p>Each comment was posted within ten seconds of the closing time.</p></figcaption></figure>
<p class="routes"><a href="#receipts">Check both readings ↓</a> / <a href="#board">Find a report by number ↓</a> / <a href="#report-456">#456</a> / <a href="#report-1167">#1167</a> / <a href="#report-542">#542</a></p>'''


def after(item, card):
    routes = {
        'right-step': (('#film', 'Watch the film ↑'), ('#replay', 'Call the lifts ↓'), ('#transcript', 'Transcript ↓')),
        'empty-tank': (('#testrecords', 'Test records ↓'),),
        'ask-first': (('#testrecords', 'Test records ↓'),),
        'packet': (('#journey-410', 'How this question got here ↓'), ('../002/#wire', 'The same test in Edition 002')),
        'seventh-seat': (('../../lab.html#tail', 'The first test, in 001'), ('../002/#card-changing-seats', 'The question in 002'), ('#journey-408', 'When to look again ↓'), ('#testrecords', 'Test records ↓')),
        'left-out-test': (('../../lab.html#spawn', 'The smaller test, in 001'), ('#journey-605', 'When to look again ↓'), ('#testrecords', 'Test records ↓')),
        'nosy-operator': (('../002/#replay', 'Send parcel 7 again, in 002'), ('#testrecords', 'Test records ↓')),
    }
    extra = ''
    if card['id'] == 'last-word':
        return last_word(item)
    if card['id'] in ('empty-tank', 'ask-first'):
        seen = item['observations']
    if card['id'] == 'empty-tank':
        releases = ('0.5.6', '0.5.7', '0.5.8')
        extra = small_table('The lander, before it starts', releases, (
            ('ptr = tank()', *seen['tank']), ('ptr === 0n', *seen['strict']), ('!ptr', *seen['falsy'])))
        extra += small_table('A separate test program, pointer.c', releases, (
            ('is_null(0n)', *seen['is_null']), ('echo(7n)', *seen['echo'])))
    if card['id'] == 'ask-first':
        extra = small_table('What the test printed', ('0.5.6, 0.5.7', '0.5.8', '0.5.8 with flag', 'gcc, clang'), (
            ('Find sqrt', *seen['lookup']), ('Find a made-up name', *seen['missing']), ('No library, fixed text', *seen['direct'])))
    links = ' / '.join(link(url, label) for url, label in routes.get(card['id'], ()))
    return extra + (f'<p class="routes">{links}</p>' if links else '')


def chips(name, legend, options):
    """Ordinary radio buttons, dressed as the buttons in a lift."""
    body = ''.join(f'<label><input type="radio" name="{name}" value="{h(value)}"{"" if i else " checked"}><span>{h(text)}</span></label>'
                   for i, (value, text) in enumerate(options))
    return f'<fieldset class="liftchips"><legend>{legend}</legend>{body}</fieldset>'


def recorded(card, names):
    cases = {case['control']: case for case in card['cases']}
    need(cases and cases.keys() <= names, 'unknown or missing recorded cases on ' + card['id'])
    return cases


def legend(body):
    return ' A dash means not recorded.' if '<td>—</td>' in body else ''


def lift_results(card):
    """The answers, printed. The game above them reads these cells and has no copy of its own."""
    cases = recorded(card, {f'{tool} {counter} {build}' for tool in TOOLS for counter in COUNTERS for build in BUILDS})
    groups = []
    for counter, title in COUNTERS.items():
        expected = {case['expected'] for control, case in cases.items() if f' {counter} ' in control}
        need(len(expected) == 1, 'one right answer for ' + counter)
        right = expected.pop()
        need(re.fullmatch(r'[0-8]( [0-8]){3}', right), 'four expected floors')
        rows = []
        for tool in TOOLS:
            cells = []
            for build in BUILDS:
                control = f'{tool} {counter} {build}'
                if control not in cases:
                    cells.append('<td>—</td>')
                    continue
                found = re.fullmatch(r'Build 0, no diagnostic\. Run 0: ([0-8](?: [0-8]){3})', cases[control]['observed'])
                need(found, 'four recorded floors for ' + control)
                floors = ' '.join(n if n == r else f'<em>{n}</em>' for n, r in zip(found[1].split(), right.split(), strict=True))
                cells.append(f'<td data-floors="{h(control)}">{floors}</td>')
            rows.append(f'<tr><th scope="row">{h(tool)}</th>{"".join(cells)}</tr>')
        groups.append(f'<tbody data-counter="{counter}" data-right="{right}"><tr class="group"><th scope="rowgroup" colspan="{len(BUILDS) + 1}">{title}. '
                      f'Right answer: {right}</th></tr>{"".join(rows)}</tbody>')
    head = ''.join(f'<th scope="col">{name}</th>' for name in BUILDS.values())
    body = ''.join(groups)
    return f'''<div class="tablebox liftresults" tabindex="0" role="region" aria-label="Printed floors in {len(cases)} runs"><table>
<caption>What {len(cases)} runs printed. Underlined numbers are wrong floors.{legend(body)}</caption>
<thead><tr><th scope="col">Compiler</th>{head}</tr></thead>{body}</table></div>'''


def lift_game(card):
    results = lift_results(card)
    floors = '<option value="">?</option>' + ''.join(f'<option>{n}</option>' for n in range(TOP + 1))
    calls = ''.join(f'''<li><span class="who-calls calls-{name}">{name}.cpp</span><label><span>Your guess</span><select aria-label="Your guess for call {k}, {name}.cpp">{floors}</select></label>
<span class="landed"></span></li>''' for k, name in enumerate('abab', 1))
    return f'''<section id="replay" class="on-dark liftlab" aria-labelledby="replay-title">
<p class="kicker">Recorded runs &nbsp; / &nbsp; x86-64 Linux &nbsp; / &nbsp; C++20</p>
<h3 id="replay-title">Guess first. Then press.</h3>
<p>Two separate counts, one step each. Work out where the lifts should stop. Then find out where they did.</p>
<div class="liftplay interactive" hidden>
<div class="liftpanel">{chips('lift-tool', 'Compiler', [(t, t) for t in TOOLS])}{chips('lift-counter', 'Counter', COUNTERS.items())}{chips('lift-build', 'Build', BUILDS.items())}</div>
<div class="lifthall">{house()}
<div class="liftlog"><ol class="liftcalls">{calls}</ol>
<div class="row"><button type="button" class="button callbutton">Call a.cpp</button><button type="button" class="callrest">Call the rest</button>
<button type="button" class="callagain" hidden>Guess again</button><button type="button" class="callnext" hidden></button></div>
<output class="liftsays" aria-live="polite"></output></div></div>
<p class="note">Nothing compiles here. Each stop is a number the program printed. The ride is an illustration.</p></div>
<details class="liftanswers" open><summary>All answers</summary>{results}</details></section>'''


def goods():
    """The goods lift has room for one byte. The stylesheet picks the load, the extra door and the outcome."""
    def crate(x, y):
        return (rect(x, y, 58, 58, '#d9824f', 4) + f'<path d="M{x + 5} {y + 5}l48 48M{x + 53} {y + 5}l-48 48" stroke="#a85835" stroke-width="5"/>'
                + rect(x + 12, y + 19, 34, 20, '#fff2d6', 3) + f'<text x="{x + 29}" y="{y + 34}" class="byte">byte</text>')
    slats = ''.join(rect(456, y, 116, 3, '#39416f') for y in range(92, 252, 18))
    return f'''<svg class="goods" viewBox="0 0 640 330" aria-hidden="true">{rect(0, 0, 640, 330, '#262c58')}{rect(0, 268, 640, 62, '#0d1230')}{rect(0, 262, 640, 7, '#4a5189')}
{rect(440, 40, 148, 224, '#0b1033', 8)}<path d="M514 0v52" stroke="#8d96c4" stroke-width="4"/>{slats}{rect(478, 200, 72, 62, '#1d2656', 4)}
<rect class="onebyte" x="478" y="200" width="72" height="62" rx="4" fill="none" stroke="{MINT}" stroke-width="4" stroke-dasharray="9 6"/>
<g class="onebyte">{rect(448, 48, 132, 34, MINT, 7)}<text x="514" y="71" class="sign">ROOM: 1 BYTE</text></g>
<g class="constant">{rect(448, 48, 132, 34, MINT, 7)}<text x="514" y="71" class="sign">CONSTANTS</text></g>
<g class="inspector"><path d="M92 262v-74" stroke="#4a5189" stroke-width="12"/>{rect(34, 118, 116, 72, GOLD, 14)}<g transform="translate(92 156) scale(1.3)">{face(0, 0)}</g>
<g class="onebyte">{rect(40, 90, 104, 24, GOLD, 6)}<text x="92" y="108" class="sign">fits_wire</text></g></g>
<g class="wrapper">{rect(168, 62, 14, 200, '#8d96c4')}{rect(168, 48, 236, 30, '#8d96c4', 6)}{rect(390, 62, 14, 200, '#8d96c4')}<text x="286" y="69" class="sign">check_packet</text></g>
<g class="load load-int">{''.join(crate(x, y) for x, y in ((226, 146), (288, 146), (226, 204), (288, 204)))}</g>
<g class="load load-char">{crate(257, 204)}</g>
<g class="load load-atomic">{rect(231, 184, 110, 78, '#6f7fd0', 8)}{rect(239, 210, 94, 26, '#fffdf2', 4)}<text x="286" y="228" class="sign">load()</text></g>
<g class="outcome outcome-Stop"><rect x="430" y="150" width="168" height="54" rx="6" fill="{CORAL}"/><text x="514" y="187" class="stamped">STOP</text></g>
<g class="outcome outcome-Warn"><rect x="430" y="150" width="168" height="54" rx="6" fill="{GOLD}"/><text x="514" y="187" class="stamped">WARNS</text></g>
<g class="outcome outcome-Silent"><rect x="452" y="150" width="124" height="54" rx="27" fill="#fffdf2"/><circle cx="488" cy="177" r="6" fill="{NIGHT}"/><circle cx="514" cy="177" r="6" fill="{NIGHT}"/><circle cx="540" cy="177" r="6" fill="{NIGHT}"/></g></svg>'''


def quiet_results(card):
    columns = [tool + flag for tool in CHECKERS for flag in (('', ' flag') if tool[0].isdigit() else ('',))]
    cases = recorded(card, {f'{check} {column}' for check in CHECKS for column in columns})
    rows = []
    for check, title in CHECKS.items():
        wants = {case['expected'] for control, case in cases.items() if control.startswith(check + ' ')}
        need(len(wants) == 1, 'one expectation for ' + check)
        want = wants.pop()
        cells = []
        for column in columns:
            control = f'{check} {column}'
            if control not in cases:
                cells.append('<td>—</td>')
                continue
            seen = cases[control]['observed']
            word = {'Exit 0. No diagnostic.': 'Silent'}.get(seen) or ('Warn' if seen.startswith('Exit 0. Warning: ') else 'Stop' if seen.startswith('Exit 1. Error: ') else None)
            need(word, 'unclear build result for ' + control)
            cells.append(f'<td data-build="{h(control)}" data-seen="{h(seen)}">{word}</td>')
        rows.append(f'<tr data-want="{h(want)}"><th scope="row">{h(check)}<small>{h(title)}</small></th>{"".join(cells)}</tr>')
    head = ''.join(f'<th scope="col">{h(c)}</th>' for c in columns)
    body = ''.join(rows)
    return f'''<div class="tablebox quietresults" tabindex="0" role="region" aria-label="Outcome of {len(cases)} builds"><table>
<caption>{len(cases)} builds. Stop: no program was built. Warn and Silent: a program was built.{legend(body)}</caption>
<thead><tr><th scope="col">Check</th>{head}</tr></thead><tbody>{body}</tbody></table></div>'''


def quiet_game(card):
    results = quiet_results(card)
    guesses = ''.join(f'<button type="button" value="{value}">{text}</button>' for value, text in
                      (('Stop', 'It stops'), ('Warn', 'It warns'), ('Silent', 'It says nothing')))
    return f'''<section id="quiet" class="on-dark quietlab" aria-labelledby="quiet-title">
<p class="kicker">#410 &nbsp; / &nbsp; Builds only. No program was run.</p>
<h3 id="quiet-title">One byte fits. What does the compiler say?</h3>
<p>Choose a load and a compiler. Then guess: does the build stop, warn or say nothing?</p>
<div class="quietplay interactive" hidden><div class="liftpanel">{chips('quiet-check', 'Load and check', CHECKS.items())}{chips('quiet-tool', 'Compiler', [(t, t) for t in CHECKERS])}
{chips('quiet-flag', 'Unchecked assertions', (('', 'Default warnings'), (' flag', 'Turn into errors')))}
<p class="note">FTLC can warn that it didn’t check an assertion. The second setting turns that warning into an error. Try both with the value read at run time.</p></div>
<div class="quiethall">{goods()}<div class="quietask"><p class="wanted"></p><div class="row guesses" role="group" aria-label="Your guess">{guesses}</div>
<output class="quietsays" aria-live="polite"></output><p class="diagnostic" hidden><code></code></p>
<div class="row"><button type="button" class="quietagain" hidden>Guess again</button><span class="tally"></span></div></div></div></div>
<details class="liftanswers" open><summary>All answers</summary>{results}</details></section>'''


def play(item, card):
    return {'steps': lift_game, 'packet': quiet_game}.get(card['id'], lambda _: '')(card)


# Number, card, headline, then, now, and for the two Bend reports the sign to come back.
RETURNS = (
    (408, 'seventh-seat', 'Keep the fallback', 'In 001, six whole numbers finished a million turns and seven crashed. 002 asked what happens if the seventh is a double.',
     'It finishes. But two long Bend tests still crash on all three releases when we ask for tail calls. With Bend’s fallback, they give the right answer.',
     'Both long tests give the right answer with tail calls, on a 1 MiB stack, and the machine code shows real jumps.'),
    (605, 'left-out-test', 'Try the test again', '001 checked that FTLC had the missing function. It couldn’t say whether Bend’s own test would pass.',
     'It does, on 0.5.6, 0.5.7 and 0.5.8, at -O3 with Bend’s fallback. We built the C that Bend generated. We didn’t test Bend starting FTLC by itself.',
     'A release changes one of its 24 lines, or the new program sees a file it shouldn’t.'),
)
STRAND = (
    (410, '#card-packet', 'Still silent', '002 ended by asking whether the next release would stop packet.cpp.', 'Two releases later, it still builds without a word.'),
    (32, '#questions', 'The right 2', '002 asked you to search a vector backwards, as far as v.rend().', '0.5.6, 0.5.7 and 0.5.8 all found the last 2 in the list.'),
    (456, '#card-last-word', 'Two replies', 'The first “Fixed in” reply named 0.5.0. When we read the tracker for 002, the report was open.', 'A second reply names 0.5.7. We haven’t tested either one.'),
)


def records():
    return f'''<section class="testrecords" id="testrecords" aria-labelledby="testrecords-title"><h3 id="testrecords-title">See the tests behind the stories</h3>
<p>The two games print every result they use. The other stories rest on smaller tests: the fuel reading, the library, the nosy operator and the Bend programs.
One file lists them all: the name of each test, the compiler and settings, fingerprints of the input files, and what came back.</p>
<p>Use it to check a sentence in this issue. It isn’t a complete kit for repeating the tests, because some of the source files aren’t in it.</p>
<p><a class="button" href="{RECORDS}">Open the test records (JSON)</a></p></section>'''


def journeys(item, previous):
    old = {row['number']: row for row in previous['snapshot']['issues']}
    new = {row['number']: row for row in item['snapshot']['issues']}
    cards = {card['id'] for card in item['cards']}

    def heading(number):
        states = old[number]['state'].lower() + ' → ' + new[number]['state'].lower()
        return f'<p class="kicker">{report(number)} &nbsp; / &nbsp; {h(new[number]["login"])} &nbsp; / &nbsp; {states}</p>'

    def routes(number, across=True):
        trail = [link(f'#report-{number}', 'Ledger'), link(f'../{previous["number"]}/#report-{number}', 'In ' + previous['number'])]
        return '<p class="routes">' + ' / '.join(trail + ([link(f'../../experiments/#issue-{number}', 'Across editions →')] if across else [])) + '</p>'

    large = []
    for number, slug, title, then, now, sign in RETURNS:
        need(slug in cards, 'missing card ' + slug)
        large.append(f'''<li id="journey-{number}">{heading(number)}<h3>{link('#card-' + slug, title)}</h3>
<dl><dt>Then</dt><dd>{h(then)}</dd><dt>Now</dt><dd>{h(now)}</dd><dt>Come back when</dt><dd>{h(sign)}</dd></dl>{routes(number)}</li>''')
    small = []
    for number, target, title, then, now in STRAND:
        need(target == '#questions' or target.removeprefix('#card-') in cards, 'missing target ' + target)
        small.append(f'''<li id="journey-{number}">{heading(number)}<h3>{link(target, title)}</h3>
<p>{h(then)} <strong>{h(now)}</strong></p>{routes(number, number != 456)}</li>''')
    return f'''<section class="section rule liftreturns" id="journeys"><div class="wrap"><div class="duo"><div><p class="kicker">From earlier editions &nbsp; / &nbsp; The follow-up</p>
<h2>Old questions.<br>New answers.</h2></div><div><p class="intro">Do you build Bend 2 programs with FTLC? Start with these two.</p>
<p>The states compare our reading for {previous['number']} with the one for {item['number']}. They say whether a report was open, not whether a problem is gone. The answers come from tests.</p></div></div>
<ol class="bendpair">{''.join(large)}</ol><ol class="strand">{''.join(small)}</ol>
<p class="routes"><a href="../{previous['number']}/#journeys">Follow-ups in {previous['number']}</a> / <a href="#matrix">All reports by release ↓</a> / <a href="#board">Find a person or report ↓</a> / <a href="#receipts">Tracker readings ↓</a></p>{records()}</div></section>'''
