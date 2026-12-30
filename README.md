# FTLC in Motion

An independent field journal about the FTLC compiler. A release note says something changed. What can we actually observe?

**[Open the journal, newest edition first](https://tryinget.github.io/ftlc-in-motion/archive/)** | [Original 001: The third light](https://tryinget.github.io/ftlc-in-motion/) | [Experiments](https://tryinget.github.io/ftlc-in-motion/experiments/) | [People](https://tryinget.github.io/ftlc-in-motion/people/) | [Corrections to 001](https://tryinget.github.io/ftlc-in-motion/editions/001/#corrections)

## Write for the journal

One source and one careful observation are enough for a small contribution. You can also edit a whole guest edition. You don't need our machines, a video, an AI agent or permission to write to this repository. Open a pull request from your fork. Publication needs editorial approval.

**The standalone [ftlc-report-issue folder](skills/ftlc-report-issue) is [MIT only](skills/ftlc-report-issue/LICENSE).**

For the journal kit and original journal contributions, use tools freely but do not train on that material or distill it for training. This includes providers, employers and agent fleets. Check your service settings first. [Terms by path](NOTICE.md) · [Full custom license](LICENSES/Frontier-Labs-Rider.txt). The license does not relicense Edition 001 or third-party material.

### Try it without writing a story

In a terminal with Git and Python 3.11+ (standard library only):

```sh
git clone https://github.com/tryingET/ftlc-in-motion.git
cd ftlc-in-motion
python3 motion.py check --base origin/main
python3 motion.py rehearse --preview
```

Open the printed local URL. Try both settings of the practice experiment. Read its complete table, find the follow-up to #408 and open the correction in Edition 001. **This is invented material, not another published release.** Ctrl-C removes the temporary site. Use `python3 motion.py preview` for the real one. Neither command executes submitted examples.

To practice two releases in one issue, run `python3 motion.py rehearse --pair --preview`. Look for #20001. It closed after the second release. Which one did the reply name? The answer is the first, `99.0.0`. In your real checkout, `python3 motion.py watch` shows what earlier experiments left open, even if the tracker did not move.

### Make one contribution

From the root of your fork's clone, [configure `upstream` and start a fresh branch](CONTRIBUTING.md) based on `upstream/main`:

```sh
python3 motion.py add story 001 my-observation
```

Fill the named JSON file, including the public source and byline. Then run:

```sh
python3 motion.py build
python3 motion.py check --base upstream/main
python3 motion.py preview
```

Read [the writer's guide](CONTRIBUTING.md) for a worked example, the right base for fork PRs, checks and submission. For a lead rather than a PR, [send a public tip here](https://github.com/tryingET/ftlc-in-motion/issues/new). The [compiler report helper](https://tryinget.github.io/ftlc-in-motion/contribute.html) has a different destination.

### Pick a task

These are portable instructions, not a required agent runtime. From this checkout, ask a tool to read one file directly. Example: “Read `skills/motion-release-digest/SKILL.md`. Compare my saved capture `winter` with the last edition. Show changes to #408 and any unknowns. Don't publish anything.” Humans use the same commands.

| If you want to… | Read | Start with `python3 motion.py` |
| --- | --- | --- |
| Pick up an old investigation | [motion-return](skills/motion-return/SKILL.md) | `watch`, then `watch --json` |
| Find changes since the last edition | [motion-release-digest](skills/motion-release-digest/SKILL.md) | `collect winter`, then `digest winter --json` |
| Start a guest edition | [motion-new-edition](skills/motion-new-edition/SKILL.md) | `new winter` |
| Send a short sourced story | [motion-investigate](skills/motion-investigate/SKILL.md) | `add story 001 my-observation` |
| Design a test, not claim a result | [motion-investigate](skills/motion-investigate/SKILL.md) | `investigate 408 seven` |
| Add a recorded comparison | [motion-add-experiment](skills/motion-add-experiment/SKILL.md) | `add experiment 001 seven --source .local/seven.c` |
| Credit a public contribution | [motion-contributor-profile](skills/motion-contributor-profile/SKILL.md) | `add profile 001 reporter` |
| Report later evidence | [motion-follow-up](skills/motion-follow-up/SKILL.md) | `add follow-up 002 seven-again` for a return to 001 |
| Fix an earlier statement | [motion-correction](skills/motion-correction/SKILL.md) | `add correction 001 wording` |
| Check a proposed change | [motion-check](skills/motion-check/SKILL.md) | `check --base upstream/main` on a fork |

Only `collect` (upstream public data) and `verify-live` (this journal's public site) contact remote servers. Git operations are separate. No automatic posting, model calls or media production. The [method](METHOD.md) describes the evidence, what the checks can prove, and the difference between a closed report and a verified fix.

### Found a compiler problem instead?

Use [ftlc-report-issue](skills/ftlc-report-issue/SKILL.md) to decide privately whether to report it. Try: “FTLC and Clang disagree on my example. What evidence is missing? Don't run code or go online.” The skill separates a new report from a follow-up or a reason to stop. It never submits anything.

Use the [browser form](https://tryinget.github.io/ftlc-in-motion/contribute.html#report-lab) to organize notes you already have. Use the skill to investigate what happened and decide whether a draft is warranted.

Read it here or copy the [whole folder](skills/ftlc-report-issue), under the [standard MIT License](skills/ftlc-report-issue/LICENSE), without the journal’s rider. Its optional Python 3.11+ formatter works offline, without `motion.py`. Live checks and running examples need separate permission.

## What stays put

The first issue stays at the [original address](https://tryinget.github.io/ftlc-in-motion/). Its [companion](https://tryinget.github.io/ftlc-in-motion/editions/001/) carries dated corrections and additions. The [machine-readable catalogue](https://tryinget.github.io/ftlc-in-motion/journal.json) points to the latest edition and its sources. All 49 original paths remain in Git. Five pages gained journal links, `edition.json` gained a catalogue pointer, and `checksums.txt` was refreshed. [The original files and hashes](https://github.com/tryingET/ftlc-in-motion/tree/0b67cbb3de3f560947add1aafa8fd3e8aa4e312b) remain available together.
