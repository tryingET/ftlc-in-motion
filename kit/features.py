"""House productions are registered in the kit, never imported from a submission."""

from dataclasses import dataclass
from types import ModuleType

from . import lift_records, lifts, watch
from .common import encode, need, sha


@dataclass(frozen=True)
class Feature:
    art: ModuleType
    number: str
    previous: str  # preceding snapshot digest
    snapshot: str
    readings: dict
    desks: dict
    experiments: dict  # card -> (case digest, source file digests)
    film: str
    size: int
    assets: dict
    checks: str
    decisions: dict
    continuations: dict  # prior report -> (new anchor, existing headline), including answers outside cards

    journeys: dict  # report -> (headline, source slug or /questions)
    community_anchor: str
    records: ModuleType

    @property
    def style(self):
        return self.art.__name__.split('.')[-1]

    def paths(self):
        return {f'kit/{self.style}.css', f'kit/{self.style}.js'} | self.assets.keys()

    def verify(self, site, item):
        prior = site.editions[item['previous']]
        need(item['number'] == self.number and item['snapshotSHA256'] == self.snapshot
             and prior.get('snapshotSHA256') == self.previous, 'feature needs its original readings')
        need(item.get('readings', {}) == self.readings, 'check feature intermediate reading')
        path = f'journal/{self.number}/checks.json'
        need(site.sources.get(path) == self.checks, 'missing or changed supporting records')
        cards = {c['id']: c for c in item['cards']}
        for n, (_, source) in self.journeys.items():
            need(source in cards or (source == '/questions' and item.get('questions')), f'no record for #{n}')
        for name, slugs in self.desks.items():
            for slug in slugs:
                need(slug in cards and cards[slug].get('desk') == name,
                     f'feature needs {slug} at the {name} desk')
        for slug, (digest, files) in self.experiments.items():
            card = cards[slug]
            need(card['kind'] == 'experiment' and sha(encode(card['cases'])) == digest,
                 f'{slug}: feature and recorded cases disagree')
            actual = {name.split('/')[-1]: val for name, val in card['programs'].items()}
            need(files == actual, f'{slug}: feature and program disagree')
        for desk in ('release', 'community'):
            need(any(k in self.experiments for k in self.desks[desk]), f'no {desk} experiment')
        need(any(cards[k]['kind'] == 'follow-up' for k in self.desks['asking']), 'no follow-up')


# The hook set (cover/after/play/journeys/transcript) keeps art local to the feature.
# Neither an edition number nor a matching title is an instruction to borrow a film.
FEATURES = {
    'wrong-floor': Feature(
        lifts, '003', '179b7fb1d783de257b27e241ae29614db511674c67228765c910809e65334e7c',
        '65426f88df077dc9174f20d336ce4937587e2bc2149d2bb202fff46585d2430f',
        {'0.5.7': '6b78cb1704a5b47343b4983f7b5188c63380ee699c9f2d04b82d9db8e83a30d6'},
        {'release': ('right-step', 'steps', 'empty-tank', 'ask-first'),
         'community': ('last-word', 'packet'),
         'asking': ('seventh-seat', 'left-out-test', 'nosy-operator')},
        {'steps': ('1df1231dc60c87fb7ae3d5aa24bfc7b0bb9e40086d55d6518362df4401369fc2', {
            'a.cpp': '76fa06bd5c20d1b5c43a28134ad73eb15c5ad025fd8ec3f638623f4ce2cd4ba7',
            'b.cpp': '14cbea48cf042ab3cdcd617a243339ce30a228c8e0b382120228e63ac136d734',
            'steps.h': '563fa2eb120e9e8fda35d16963ffe0b7e4ff3690d07e1d38b3759e30b50ffb47'}),
         'packet': ('543167bcd7e5723c60e5482ce42c2cc69369fa3cf09c20a05ecee93f63292cfe', {
             'packet.cpp': '1fb5df4ce07513b013b86c3f7687d871229bfc8c1b80814dd05a508331b45153'})},
        'wrong-floor', 10_478_434, {
            'kit/media/wrong-floor.mp4': '518cb381528825407dcbc95c540051f3f7d02132df16fb9a08e3eeefc9ab0d76',
            'kit/media/wrong-floor.vtt': '2b370831a5a3d4bf4c9278054bcd83c6636ed3e50ba3fc246a5fe92d329e6d9f',
            'kit/media/wrong-floor.webp': '93701a4b5c70933ea293545c7bc012cd0ac460a53c75b9bbdca2423646ce8e89',
        },
        '5bc735659f957dc24a4e1e92b0fe4c9d28f6cb2bbbe0403129e9949b3c8c6791', {
            'previous': ('investigated', 'packet', 'The four-byte nested assertion still builds on both releases.'),
            'bend-dispatch': ('investigated', 'seventh-seat', 'Keep the fallback: the long indirect cases failed.'),
            'bend-process': ('investigated', 'left-out-test', 'Generated C matched. Recheck in the original harness.'),
            'packet': ('investigated', 'packet', 'No diagnostic to promote; distinguish the atomic control.'),
            'iterators': ('investigated', 'nosy-operator', 'No separation in this probe. Check the original reports separately.'),
            'wasm': ('investigated', 'empty-tank', 'Pointer type changed. No high-address or size conclusion.'),
            'live': ('held', None, 'No identified new browser compiler bundle to compare with the original.'),
            'linkage': ('investigated', 'steps', 'The two counts now separate. Not a retest of the archive case.'),
            'plugins': ('investigated', 'ask-first', 'Flag matters at run time. No real plugin trial.'),
            'cache': ('held', None, 'Cold link-order tests are not an incremental edit or REPL trial.'),
            'library': ('investigated', '/releases/0.5.8', 'See release summaries and flat_set records. '
                        'Deduction worked without the macro in this case. No speed claim.'),
            'tools': ('held', None, 'No controlled tool or option retest. Check the new comment on #384.'),
        }, {n: (f'#journey-{n}' if target == '#questions' else target, title)
            for n, target, title, *_ in lifts.STRAND if n in (32, 410)},
        {n: (title, slug) for n, slug, title, *_ in lifts.RETURNS} |
        {n: (title, '/questions' if target == '#questions' else target.removeprefix('#card-'))
         for n, target, title, *_ in lifts.STRAND}, 'quiet', lift_records),
}


def selected(item):
    return FEATURES.get(item['feature']) if item and 'feature' in item else None


def verify(site, item):
    if 'feature' not in item:
        need(not any(f.snapshot == item.get('snapshotSHA256') for f in FEATURES.values()),
             'registered production without a feature')
        return
    need(type(item['feature']) is str and selected(item), 'unknown house feature')
    selected(item).verify(site, item)


def active_paths(site):
    return set().union(*(selected(i).paths() for i in site.editions.values() if selected(i)))


def delivery(site, outputs, number):
    """Explicit house checks supplement (never replace) browser and editorial inspection."""
    item = site.editions.get(number)
    feature = selected(item)
    need(feature and item is site.latest, 'expected a registered latest house edition, not a guest')
    feature.verify(site, item)
    watch.desk_log(item, feature.decisions)
    html = outputs[f'editions/{number}/index.html'].decode()
    for key in ('film', 'episode', 'poster', 'watch', 'transcript', 'replay', feature.community_anchor, 'journeys',
                'questions', 'matrix', 'board', 'reports', 'sources'):
        need(html.count(f'id="{key}"') == 1, f'check #{key}')
    need(f'journal/{number}/checks.json' in html, 'missing supporting records link')
    for name in feature.paths():
        need(name in html, f'no reader reference to {name}')
    poster = f'kit/media/{feature.film}.webp'
    need(poster in outputs['archive/index.html'].decode(), 'missing archive poster')
    for n in feature.journeys:
        need(f'id="journey-{n}"' in html and f'href="#report-{n}"' in html and
             f'href="#journey-{n}"' in html, f'check #{n} in both directions')
    need(' autoplay' not in html and '<video ' in html, 'check the film player')
    for card in item['cards']:
        need(f'id="card-{card["id"]}"' in html, f'unreachable {card["id"]}')
    print(f'House {number}: {item["feature"]}, both experiments and printed record checked.')
