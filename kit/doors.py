"""The art for Edition 002. Never select by number alone: rehearsals have their own 002."""

from html import escape as h

from .common import REPO, need
from .display import link

KEY = '179b7fb1d783de257b27e241ae29614db511674c67228765c910809e65334e7c'
FILM = REPO + '/releases/tag/edition-002-film'
DESKS = {'release': ('a-different-door', 'dispatch'), 'community': ('a-quiet-build', 'packet', 'counting-replies'),
         'asking': ('backwards', 'changing-seats')}
THREADS = {
    410: ('a-quiet-build', 'The second assertion', 'Two replies arrived. A direct check now stops our build. The nested one still gets through.'),
    32: ('backwards', 'The rightmost 2', 'The report stayed closed. The maintainer changed the answer about reverse iterators.'),
    408: ('changing-seats', 'A seat for the seventh argument', 'The million-turn test from 001 has a new control to try: change one integer to a double.'),
    853: ('counting-replies', 'The largest long double', 'The maintainer named 0.5.6. This is the one closure that counted towards the release.'),
    984: ('counting-replies', 'The other closure', 'The reporter got a good result on 0.5.5. It would be wrong to credit the next release.'),
}

# Who closed it is public on GitHub, but not part of a capture. Checked by hand on 30 December 2026.
CLOSED = link('https://github.com/rysana-os/ftlc/issues/267', '#267') + ' closed after just under 6 minutes, by its own reporter. '


def active(item):
    return item['number'] == '002' and item.get('snapshotSHA256') == KEY


def cover():
    return '''<section id="film" class="wrap cover two-doors" aria-labelledby="story">
<div class="headline"><p class="kicker">Film 02 &nbsp; / &nbsp; C++ &amp; a change of route</p>
<h1 id="story">Two doors <span>for seven.</span></h1>
<p class="intro">You rebuild the program. It still prints 7. Did the same function deliver it?</p>
<div class="row"><button type="button" id="watch" class="button" hidden><span aria-hidden="true">▶</span> Watch film <small>46.5 s</small></button>
<a class="textlink" href="#replay">Try the test ↓</a></div></div>
<figure id="player"><div class="theatre">
<video id="episode" width="1920" height="1080" controls playsinline preload="none" poster="../../kit/media/quay.webp" aria-label="Two doors for seven, a narrated film with open captions">
<source src="../../kit/media/two-doors.mp4" type="video/mp4">
<track kind="captions" label="English (also on screen)" srclang="en" src="../../kit/media/two-doors.vtt">
<a href="../../kit/media/two-doors.mp4">Download the film</a></video>
<button type="button" id="poster" hidden><span><b aria-hidden="true">▶</b> Play Two doors for seven</span></button></div>
<figcaption class="running"><span>English &nbsp; / &nbsp; AI voice &amp; film</span><a href="#transcript">Transcript</a>
<a href="../../kit/media/two-doors.mp4" download>MP4 ↓</a></figcaption></figure></section>'''


def transcript(root):
    cues = (root / 'kit/media/two-doors.vtt').read_text('utf-8').strip().split('\n\n')[1:]
    lines = ''.join(f'<p><b>{c.splitlines()[1][3:8]}</b> {h(" ".join(c.splitlines()[2:]))}</p>' for c in cues)
    return f'''<details id="transcript"><summary>Two doors for seven / Transcript &amp; credits</summary>
<p>Parcel 7 crosses the quay. The left warehouse is the pointer overload. The right is the generic template, labelled “cursor”.
The route illustrates the recorded calls, not the compiler’s internals.</p>{lines}
<p>AI animation and synthetic narration. Voice: Martha, Kitten TTS2 Mini.
{link(FILM, 'Film, captions and full credits')} / <a href="#film">Back to the film ↑</a></p></details>'''


def warehouse(x, name, colour):
    slats = ''.join(f'M76 {y}h158' for y in range(145, 227, 12))
    return f'''<g transform="translate({x} 62)"><path fill="#08283e" d="M14 234V61L155 9l141 52v173z"/>
<path fill="none" stroke="{colour}" stroke-width="6" d="M0 64L155 6l155 58M73 229h164"/>
<text x="155" y="95" font-size="29" text-anchor="middle" font-weight="700" fill="{colour}">{name}</text>
<circle cx="155" cy="40" r="5" fill="{colour}"/><path fill="#041b2c" d="M65 225V124h180v101z"/>
<g class="shutter"><path fill="#25475b" d="M76 225v-93h158v93z"/><path stroke="#0d2f43" stroke-width="3" d="{slats}"/></g>
<path stroke="{colour}" stroke-width="3" stroke-dasharray="5 13" d="M51 211v-80M259 211v-80"/></g>'''


def harbour():
    return f'''<svg viewBox="0 0 920 466" aria-hidden="true"><defs>
<linearGradient id="dusk" x2="0%" y2="100%"><stop stop-color="#0a344e"/><stop offset=".63" stop-color="#648496"/><stop offset="1" stop-color="#ffaf7a"/></linearGradient>
<linearGradient id="quay" x2="0%" y2="100%"><stop stop-color="#113f56"/><stop offset="1" stop-color="#05192b"/></linearGradient></defs>
<path fill="url(#dusk)" d="M0 0h920v241H0z"/><circle fill="#ffecb0" cx="460" cy="168" r="47"/>
<path fill="none" stroke="#ffebd4" stroke-width="2" opacity=".8" d="M388 135h44m47 45h56M365 167h27m-14-86q8-5 17 2q6-10 15-8m19-8q6-4 12 2q6-8 12-6"/>
<path fill="#26475a" d="M0 239v-41h83v41h277v-24h42v8h75v-20h9v-9h9v9h15v23h16v-24h16v33h256v-33h122v41z"/>
<path fill="#346378" d="M0 239h920v58H0z"/><path stroke="#ffce90" stroke-width="4" d="M421 250h78m-60 12h51m-71 12h35m12 0h21"/>
<path fill="url(#quay)" d="M0 296h920v170H0z"/>
<g id="pointer">{warehouse(43, 'POINTER', '#ffbf68')}</g><g id="cursor">{warehouse(567, 'CURSOR', '#90e1d0')}</g>
<path d="M197 299Q460 463 723 299" fill="none" stroke="#487083" stroke-width="46"/>
<path d="M197 299Q460 463 723 299" fill="none" stroke="#102e42" stroke-width="40"/>
<path d="M197 299Q460 463 723 299" fill="none" stroke="#3c6277" stroke-width="33" stroke-dasharray="4 14"/>
<g id="parcel"><path fill="#f07841" d="M413 302h94v78h-94z"/><path fill="#ffbe67" d="M413 302l21-18h94l-21 18z"/>
<path fill="#b73e24" d="M507 302l21-18v75l-21 21z"/><path fill="#fffbef" d="M453 380v-78l21-18h14l-21 18v78z"/>
<rect x="432" y="314" width="56" height="54" rx="4" fill="#fffbef"/><text x="460" y="356" text-anchor="middle" fill="#082942" font-size="46">7</text></g></svg>'''


def select(name, label, options):
    body = ''.join(f'<option value="{h(value)}">{h(text)}</option>' for value, text in options)
    return f'<label>{label}<select id="{name}">{body}</select></label>'


def results(card, columns, rows, caption):
    """Pivot only the recorded labels. A blank is NOT a successful build."""
    seen = set()
    observations = {case['control']: case['observed'] for case in card['cases']}
    body = []
    for key in rows:
        cells = []
        for column in columns:
            label = key + ' ' + column
            if label not in observations:
                cells.append('<td>—</td>')
                continue
            seen.add(label)
            result = observations[label]
            if card['id'] == 'dispatch':
                short = result.split('Run 0: ')[1]
            else:
                short = {'Exit 0. No diagnostic.': 'Silent', 'Exit 0. Warning:': 'Warn', 'Exit 1. Error:': 'Stop'}
                short = next(value for prefix, value in short.items() if result.startswith(prefix))
            cells.append(f'<td data-case="{h(label)}">{h(short)}</td>')
        body.append(f'<tr><th scope="row">{key}</th>{"".join(cells)}</tr>')
    need(seen == observations.keys(), 'unmapped result on '+card['id'])
    header = ''.join(f'<th scope="col">{c}</th>' for c in columns)
    return f'''<div class="tablebox comparison" tabindex="0" role="region" aria-label="{h(card['title'])}"><table>
<caption>{caption} A dash means not recorded here.</caption><thead><tr><th scope="col">Case</th>{header}</tr></thead>
<tbody>{''.join(body)}</tbody></table></div>'''


def bench(dispatch):
    columns = ['0.5.5 -O0', '0.5.6 -O0', '0.5.5 -O2', '0.5.6 -O2', 'GCC -O0', 'Clang -O0']
    cases = ['Vec begin', 'Vec data', 'Str begin', 'Str data', 'Vec traits', 'Str traits']
    grid = results(dispatch, columns, cases, 'Output in 24 runs. Traits: pointer, then class. 1 = yes.')
    return f'''<section id="replay" class="on-dark section"><div class="wrap">
<p class="kicker">Recorded runs &nbsp; / &nbsp; x86-64 Linux &nbsp; / &nbsp; C++20</p>
<h2>Send the parcel again.</h2><p>Change only the compiler. Then ask for a pointer with <code>data()</code>. These are recorded runs. Nothing compiles here.</p>
<div class="bench interactive" id="bench" hidden><div class="settings">
{select('driver', 'Compiler and flags', [(x, 'FTLC '+x if x.startswith('0') else x) for x in columns])}
{select('shape', 'Container', [('Vec', 'Vector of integers'), ('Str', 'String of digits')])}
{select('flag', 'Pass to door', [('begin', 'begin()'), ('data', 'data()')])}
<button type="button" id="reset">Start over</button></div>
<div class="stage">{harbour()}<output id="count" for="driver shape flag" aria-live="polite"></output></div></div>
<div class="sample"><pre tabindex="0" role="region" aria-label="Selected call"><code id="source">std::vector&lt;int&gt; numbers{{7, 8, 9}};
door(numbers.begin());</code></pre></div>{grid}
<a class="textlink" href="#card-dispatch">Read the program and check all 24 runs ↓</a></div></section>'''


def packet_bench(packet):
    columns = ['0.5.5', '0.5.6', 'GCC', 'Clang', '0.5.6 flag', '0.5.5 all', '0.5.6 all']
    cases = ['Direct int', 'Nested int', 'Nested char', 'Direct char', 'Atomic load']
    grid = results(packet, columns, cases, '27 builds. Stop = exit 1. Warn and Silent = exit 0. No program was run.')
    return f'''<section class="on-dark section" id="wire"><div class="wrap"><p class="kicker">#410 &nbsp; / &nbsp; Compile only</p>
<h2>Will it fit in one byte?</h2><p>Start with the four-byte field. Add the wrapper. Now swap in a one-byte field that should pass.</p>
<div class="wirebench interactive" hidden><div class="settings">
{select('wire-case', 'Check', [(x, x) for x in cases])}
{select('wire-tool', 'Compiler and warnings', [(x, x) for x in columns])}</div>
<div class="stamp-box"><div id="bytes" aria-hidden="true"></div><output for="wire-case wire-tool" aria-live="polite"></output></div></div>
<p>“flag” adds <code>-Werror=static-assert-unchecked</code>. “all” adds <code>-Werror</code>. Other columns use default warnings.</p>
{grid}<a class="textlink" href="#card-packet">Inspect the diagnostic and command for each build ↓</a></div></section>'''
