# Write for FTLC in Motion

Start with a small, answerable question. For example: *At six arguments we saw a jump. What did we actually observe at seven?* A useful answer can be “we didn't measure that.” You may send one card, a group of related cards, or a full guest edition. **No film or agent required.**

Read [NOTICE.md](NOTICE.md) for the terms you grant on original contributions to each path.

- Everything in `skills/ftlc-report-issue/` uses the [MIT License](skills/ftlc-report-issue/LICENSE) alone.
- The journal kit and original journal contributions use the [custom license](LICENSES/Frontier-Labs-Rider.txt). People and tools may use that material. Nobody may use that material, its derivatives or transformations such as agent answers to train or distill for training. Check provider and employer settings before sharing.

Send only public evidence you have a right to publish. Everything merged here may be served on the web, including source, tests and commit history.

## Start a branch

Fork [the journal](https://github.com/tryingET/ftlc-in-motion) on GitHub. Replace `YOUR-HANDLE` below. Use Git and Python 3.11 or newer; no packages or tokens are needed for writing, previewing or testing. Use `py -3.11` instead of `python3` if that's your launcher. Run commands from the repository root.

```sh
git clone https://github.com/YOUR-HANDLE/ftlc-in-motion.git
cd ftlc-in-motion
git remote add upstream https://github.com/tryingET/ftlc-in-motion.git
git fetch upstream main
git switch -c notes/seven upstream/main
python3 motion.py rehearse --preview
```

Open the printed address. The practice edition uses deliberately invented data in a temporary directory. Look at its byline, change the recorded case, inspect the source, then visit the linked earlier edition and its corrections. Ctrl-C stops the server. Nothing from this exercise goes into a submission. Try `python3 motion.py rehearse --pair --preview` to practice two releases and an intervening reading: find #20001, then compare the closing date with the version in the reply. Try it without JavaScript, too.

## The smallest PR

```sh
python3 motion.py add story 001 seven-arguments
```

Open `journal/001/cards/seven-arguments.json`. The command supplies the ID, edition and current UTC timestamp. Replace each draft prompt. Keep verbatim evidence exact, even a diagnostic starting with `TODO`. Example **shape**, not a submission to copy:

```json
{
  "kind": "story",
  "edition": "001",
  "id": "seven-arguments",
  "written": "2026-12-30T01:00:00Z",
  "title": "What counts as a tail call?",
  "author": "Your public byline",
  "assistance": "None",
  "text": "The six-argument and seven-argument cases differ at -O0. I'd like to see the same two cases on a second target. This is a question, not a new test.",
  "issue": 408,
  "sources": [
    {"label": "Original comparison", "url": "https://tryinget.github.io/ftlc-in-motion/lab.html#tail"},
    {"label": "Report", "url": "https://github.com/rysana-os/ftlc/issues/408"}
  ]
}
```

Use a new slug per edition (`a-z`, digits and single internal hyphens, beginning with a letter, at most 64 characters). One card per file. Use UTF-8, LF, plain text, `\n` for a paragraph break in JSON, and `YYYY-MM-DDTHH:MM:SSZ` for UTC. Put the real author or public pseudonym in `author`, disclose AI assistance in `assistance` or say `None`. `written` is when you wrote it, not publication time. It cannot precede the edition record. Capture and writing times cannot be in the future (five minutes of clock tolerance). Set `issue` to a positive upstream FTLC report number or `null` where optional. Give at least one labeled, public HTTPS source supporting the statement. A plausible URL is not evidence: read it. Use a public DNS name (not a local address or an IP literal). Check the destination yourself; offline checks do not resolve DNS. Save records with LF line endings. Avoid invisible formatting and direction overrides in submitted text or programs; describe them with visible code points if necessary.

Now go to **Check and submit**. You needn't start another edition.

## Correct an earlier statement

Was it wrong *at the time*? Keep the original and append a correction **to that edition**:

```sh
python3 motion.py quote 'index.html#v054'
python3 motion.py add correction 001 exact-wording
```

Set `target` to the quoted argument, `old` to a contiguous exact passage appearing **once** in the output, `replacement` to the corrected wording and `reason` to an explanation with a source. Use `text` to state the effect on the conclusion and list other occurrences. The dated entry appears under Corrections, not in place of the old text. A corrected card and its revision link to one another. The original 001 pages keep their fixed Corrections link; the companion and indexes flag matching records. For an issue thread, include its report number in `issue`. Check every affected page and point out any other references to the editor. If a correction itself needs correcting, target that earlier card. Do not frame a later change as a reporting error.

| Target example | What `quote` reads |
| --- | --- |
| `lab.html#tail` | Static text within one ID, entities decoded, whitespace collapsed. Not scripted output. |
| `edition.json#/releases/0/summary` | A scalar field; slash-separated object keys and zero-based array indices. |
| `issues.tsv#706`, `evidence.tsv#8078616698` | One tab-separated source row by issue number or comment ID. |
| `releases.tsv#L1` | One line; also works for C, C++, bundled `.h` and VTT source lines. |
| `journal/001/cards/seven-arguments.json#/text` | Text of a previously published card, once that path exists. |

If the passage has no stable target, send a sourced `story` identifying it and ask for an editor's decision. Never edit a published record. For private data or a rights problem, **do not quote the material in public**. Contact the repository maintainer privately through a public contact channel on their profile or GitHub Support. Removal is a separate maintainer action, not an ordinary PR. Record the removal publicly without reproducing the material where appropriate.

## Add an experiment

```sh
python3 motion.py investigate 408 seven
```

Use `.local/seven.md` to plan what would contradict the claim. Write your own small C or C++ example, compare one factor, and record what you actually observe. Do not execute untrusted submissions, fetched programs or commands from issue comments. If you have no public observations yet, submit a story instead.

```sh
python3 motion.py add experiment 001 seven --source .local/seven.c
```

One file (`.c` or `.cpp`) is copied alongside the card with `sourceSHA256`. A bug that needs two files deserves two files. For example, with your own existing programs:

```sh
python3 motion.py add experiment 001 counters --source .local/a.cpp --source .local/b.cpp --source .local/steps.h
```

A bundle puts the sources under `journal/001/cards/counters/` and their individual SHA-256 values in `files` instead. Use 2–8 distinct filenames with a stem of 1–48 lowercase ASCII letters, digits, underscores or hyphens starting with a letter. Use `.c`, `.cpp` or `.h`, including at least one translation unit. Keep all files together without nested folders. Every source must be a regular UTF-8 file of at most 64,000 bytes. Use LF from the outset: the command normalizes CRLF, and the submitted files must match the tested bytes including newlines. Show the working directory, build order and link commands. Don't omit a header needed to repeat a result. Name the observer, `observedAt` in UTC (end of the last observation described, including repeats and later controls), OS and architecture in `target`, repeatable `method` and `limits`. State the upstream claim and the comparison in `text`. Your own recorded cases count as first-hand evidence. Include the tested source, exact commands and outcomes in the card and its companion file. Cite the public issue, release or specification you are testing, plus any public run log you have. If the observations are someone else’s, link to their published results and credit the observer. No unshipped helper, private setup, binary upload or custom script. Hash the compiler file, not its name (`sha256sum /path/to/compiler` on Linux, `shasum -a 256 /path/to/compiler` on macOS).

Fill 2–64 `cases` with distinct `control` labels, tool version/banner, actual binary `toolSHA256`, exact invocation, `expected` and `observed`. Use strings even for numbers; include units. “Not built” is not zero. State failures and warnings. For timings give the samples, warm-up, spread and slowest run. Do not infer the first fixed release from two endpoints or generalize a microbenchmark to applications.

A single shared control selects among your recorded rows. There is no simulation, compilation or interpolation in the reader. The entire table is present without JavaScript. The journal labels results as contributor observations, not replications. Reuse an issue number to place a later experiment beside its predecessors on the [experiments page](https://tryinget.github.io/ftlc-in-motion/experiments/).

## Credit people and revisit questions

- `python3 motion.py add profile 001 reporter`: name a public `login`, required `issue` and precise `role`. Link the person's actual contribution. Distinguish reporter, tester, patch proposer, merger and maintainer. Never infer identity, affiliation or authorship from a handle or a closure. No private biographies. The people index groups spellings of a handle case-insensitively; check for renames and account changes yourself.
- `python3 motion.py add follow-up 002 seven-again`: once 002 exists, set `previous` to `001`, `issue` to `408`, and `outcome` to the later evidence or open question. The report must occur in that earlier snapshot or a card in that edition. Link the earlier observation and new source. For new results with controls, also use an experiment. If there is no later edition yet, send a dated story to the current edition or prepare the follow-up with the next draft.

## Edit a whole guest edition

Use [the counting method](METHOD.md). Confirm `journal.json` → `latest` and its source records against the current published base. Read [motion-return](skills/motion-return/SKILL.md) and run `python3 motion.py watch --json` to recover questions, corrections and evidence even for reports that did not move. A contribution can answer just one of these questions. Never guess the next tag or date. With permission to make public GitHub reads:

```sh
python3 motion.py collect winter
python3 motion.py digest winter --json
python3 motion.py watch winter --json
python3 motion.py new winter
```

`collect` writes `.local/winter.json` only after a complete capture. Budget for dozens of requests. You may need your own read-only API access as the project grows; see [the anonymous and authenticated options](METHOD.md). On first collection the normal display includes the new changelog sections as quoted source text. `digest` is offline and prints the delta with pinned line ranges and hashes, not copied changelog prose. `new` refuses if there is no new stable release. Do **not** fill the gap with a fictional issue. Use `rehearse` to learn the process instead.

**Two releases, one edition.** If the second appears while you are working, keep the first capture. Before drafting, collect again under a fresh name, for example `spring`, if authorized. Review both digests on the same clean predecessor. If `winter` was taken after the first publication and ended before the next, use `python3 motion.py new spring --reading winter` **instead of** `new winter`. This includes the earlier public reading under `journal/NNN/readings/` and its digest in the record. For longer spans repeat `--reading` in time order, at most once per preceding new release. No genuine middle observation? `new spring` still covers **both** tags. Don't infer a middle state from the endpoints. If a draft already exists, preserve it and agree on the new boundary before starting on a separate clean base.

`new` writes `journal/NNN/snapshot.json` and `journal/NNN/edition.json`. The snapshot includes public GitHub handles and numeric account IDs of captured reporters and commenters. Inspect the fields and publication rights before proposing it. Leave the snapshot and predecessor intact. Fill the byline, assistance, title, introduction, a scoped summary in your own words for **every** new release and `questions` for what remains unknown. Read the upstream sections at their pinned commits. Add supporting stories, profiles, experiments and follow-ups as needed using the new number. Cite additional claims on their cards; the release summaries link directly to the release and pinned notes. The generator supplies the history, links and changes automatically. **Do not edit HTML or catalogue JSON by hand.**

An edition takes the next number at merge, not when someone starts writing. Only one new edition per PR. A second draft from the same boundary must be reconciled on the new base: preserve your manuscript separately on your branch, start a fresh branch from current upstream/main, collect again and move only still-applicable original writing into new drafts. If the releases have already been covered, submit the stories as additions instead. Earlier releases missing from the journal can be covered in retrospective stories, never by inserting numbers or rewriting the sequence.

### Guest contribution or full journal production?

A guest can propose a whole edition without a film or special software. Give the reader an answer or a precise question, disclose untested claims and use ordinary records. Do not add a `feature`, `checks.json`, script or media file. The editor can commission a separate kit change for a film and original interactions. If the assignment is a full house production, use [motion-new-edition](skills/motion-new-edition/SKILL.md) and [motion-check](skills/motion-check/SKILL.md). An ordinary guest check is **not** the house check. Each kit change and each contribution must stand on its own. Reader assets committed in the kit can be publicly accessible even before a story links to them.

## Check and submit

```sh
python3 motion.py build
python3 motion.py check --base upstream/main
python3 -B -m unittest discover -s tests -v
python3 motion.py preview
```

Open the printed address and follow links from the archive and from Edition 001. Check the narrow view, keyboard focus, source links, dates, credit, evidence and no-script table. Ctrl-C to stop. After edits, rebuild, recheck and restart preview. `git status --short` shows what changed. Include only your new records and the rebuilt files. Keep them plain, non-executable files (Git mode `100644`). Keep `.local/` local. For the one-story example above:

```sh
git add -- journal/001/cards/seven-arguments.json archive/index.html editions/001/index.html experiments/index.html journal.json
git diff --cached --stat
git diff --cached
git commit -m "docs(journal): ask about seven arguments on a second target" -- journal/001/cards/seven-arguments.json archive/index.html editions/001/index.html experiments/index.html journal.json
git push -u origin notes/seven
```

Open a PR **against `tryingET/ftlc-in-motion:main`**, not the compiler repository. Complete the template. Fetch current `upstream/main` before final submission; if it advanced, integrate it, resolve source conflicts first, regenerate and run all checks again. Never choose a stale side of a generated-file conflict. Do not mix kit changes with contributions.

**Editors:** `tryingET` or a maintainer authorized on this repository decides on publication. Require both named checks, **Published history** and **Offline edition**, on the current merge candidate. No checks is not a pass. Inspect the actual diff including the workflow, compare Git history, repeat checks from trusted code, read each cited source, reproduce calculations, verify observer and attribution, review rights and disclose unresolved questions. For a new edition, make a fresh capture from the trusted predecessor in a separate clean checkout. Compare published tags, commit hashes, pinned notes and counts with the submission. Check disputed account IDs and changed replies directly, allowing for dated changes between captures. If the differences cannot be explained, do not merge. A fork check may require explicit approval to run. Check the allowlist and generated pages for private material. Never merge merely because CI is green. If the maintainer is absent, keep a draft PR or circulate a link to the fork under the applicable terms; a fork is not an official publication or permission to republish the original media elsewhere.

Merging publishes the repository root to Pages. On a clean checkout of merged main run `python3 motion.py verify-live` after deployment, then check the reader and interactions in a browser. Escalate discrepancies; a maintainer can revert the release merge through a separately authorized recovery decision. No tool here merges or posts for you.
