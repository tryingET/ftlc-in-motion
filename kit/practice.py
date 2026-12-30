"""Disposable, deliberately fictional workshop. No examples are publication inputs."""

import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from . import cards, checks, frozen, history, journal, serve
from .common import encode, load, sha, write

STAMP = '2026-12-30T00:00:00Z'
DRAFT = '2026-12-30T00:10:00Z'
SOURCE = b'int main(void) { return 3; }\n'


def snapshot(prior):
    releases = [dict(row, id=i+1, notes=None) for i, row in enumerate(prior['releases'])]
    releases.append(dict(tag='99.0.0', id=999, published=STAMP, commit='a'*40,
                         notes=dict(first=3, last=5, sha256=sha(b'rehearsal'))))
    metadata = dict(login='sample', account=98, created=STAMP, updated=STAMP, bodySHA256=sha(b''))
    issues = [dict(id=101, number=20001, state='OPEN', closed=None, reason=None, count=0, **metadata)]
    return dict(schema=history.POLICY, maintainer=history.MAINTAINER, start=STAMP, end=STAMP,
                releases=releases, issues=issues, comments=[])


def complete(root, filename, **fields):
    path = root / filename
    item = load(path)
    item.update(author='Guest', assistance='None (fictional)', written=DRAFT)
    item.update(fields)
    write(path, encode(item), replace=True)


def make(root, source, pair=False):
    for name in set(frozen.inventory(source)) | checks.ASSETS:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, root / name)
    base = journal.read(root)
    record = snapshot(base.latest['snapshot'])
    summaries = {'99.0.0': 'Practice reading a changelog.'}
    earlier = []
    if pair:
        # The report closes after release two but the reply names the first release.
        earlier.append(record)
        published = '2026-12-30T00:02:00Z'
        closed = '2026-12-30T00:06:00Z'
        release = dict(record['releases'][-1], tag='99.0.1', published=published, id=1000, commit='b'*40,
                       notes=dict(first=1, last=3, sha256=sha(b'fictional second')))
        issue = dict(record['issues'][0], updated=closed, state='CLOSED', closed=closed, count=1)
        reply = dict(history.MAINTAINER, id=1234, number=20001, created=closed, updated=closed,
                     bodySHA256=sha(b'Fixed in 99.0.0.'), prefix='Fixed in 99.0.0.')
        record = dict(record, start=closed, end=closed, releases=record['releases']+[release],
                      issues=[issue], comments=[reply])
        summaries['99.0.1'] = 'The report closed later. Read the reply to find the named release.'
    folder = journal.new(root, base, record, lambda: DRAFT, readings=earlier)
    complete(root, folder/'edition.json', title='Practice only: the return value',
             introduction='Invented data. This is not a real release or a real test.',
             releases=summaries, questions='What variation would matter?')
    site = journal.read(root)
    example = root / 'tiny.c'
    write(example, SOURCE)
    cases = [dict(control=flag, tool='Fictional 99', toolSHA256='f'*64, command=f'example {flag} tiny.c',
                  expected='3', observed=value) for flag, value in (('-O0', '3'), ('-O1', 'not built'))]
    common = dict(text='A fictional rehearsal, not a finding.',
                  sources=[dict(label='Example only', url='https://example.org/')])
    for kind, title, other in [
        ('experiment', 'Look up a case', dict(observer='Guest', observedAt=STAMP, target='Fictional machine',
                                             method='Read exit status', limits='Not a real run', cases=cases)),
        ('follow-up', 'A question from 001', dict(issue=408, previous='001', outcome='Still a question')),
        ('profile', 'Credit a tester', dict(issue=20001, login='sample', role='Example tester')),
        ('story', 'One lead', {}),
        ('correction', 'Try an edit, not a real correction',
         dict(target='index.html#v054', old='A warning is not a jump',
              replacement='A warning is not a jump (practice)', reason='Example only')),
    ]:
        number = '001' if kind == 'correction' else '002'
        path = cards.add(root, site.editions, kind, number, 'sample-'+kind,
                         example if kind == 'experiment' else None)
        complete(root, path, title=title, **common, **other)
    return journal.read(root)


def rehearse(source, preview, port, pair=False):
    with TemporaryDirectory(prefix='motion-') as name:
        root = Path(name)
        site = make(root, source, pair)
        checks.build(root, site, sample=True)
        names = checks.check(root, site, sample=True)
        print('Rehearsal: guest edition, story, experiment, profile, follow-up, and 001 correction.')
        if pair:
            print('Two fictional releases: #20001 closes under 99.0.1; the reply names 99.0.0.')
        if preview:
            serve.preview(root, names, port, start='editions/002/')
    print('Practice files removed. No checkout changes.')
