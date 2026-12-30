---
name: motion-correction
description: Propose a dated correction to a published FTLC in Motion passage. Use for errors present at publication, including in an earlier correction. If evidence changed later use motion-follow-up instead.
compatibility: Run in a full FTLC in Motion Git checkout with Python 3.11 or newer. No packages required.
license: LicenseRef-Motion-No-Training-2 (see NOTICE.md in the checkout)
metadata:
  owner: tryingET
  version: "1.2"
  last_verified: "2026-12-30"
---

# Correct without erasing

## Scope

Check service and workspace settings before sharing the kit or original contributions. The no-training rule applies to providers, employers and agent fleets too.

Read `NOTICE.md` and the target table in `CONTRIBUTING.md` from the root. Tool use is allowed, training and training distillation are not. For a privacy, credential or rights incident stop and escalate privately without reproducing the material.

## Steps

1. Find the edition and exact primary source. Confirm the original was wrong when written. Look for an existing correction and other affected passages. A newly announced fix, a later retest or a maintainer reversing earlier advice (as in #32) is a `motion-follow-up`, not a reason to rewrite an accurate account of the earlier evidence.
2. Adapt `python3 motion.py quote 'index.html#v054'` to the actual anchor, input field or row. Pick a contiguous `old` passage that occurs only once there. For a generated card use the original record, for example `python3 motion.py quote 'journal/002/cards/backwards.json#/outcome'`. No stable target? Use `motion-investigate` for a sourced story. For a bundle target one named file and line, e.g. `journal/NNN/cards/counters/steps.h#L2` with the real path and line. Check the program, its case table, film and any later decision separately. Never invent a quote.
3. Adapt `python3 motion.py add correction 001 wording` to **the target edition**. Fill the printed card's byline, assistance and date. Set `target`, `old`, `replacement` and `reason`. Explain effects, scope and other occurrences in `text`; cite the primary evidence. Include the issue number when relevant. Do not set `desk` on a correction. Leave the original alone.

## Verification

Run `python3 motion.py build`, `python3 motion.py check`, then `python3 motion.py preview`. Follow the front-page correction link and check the return link on a corrected card. Compare the original, replacement and explanation with their sources. Check affected summaries, experiments, ledger links and film claims; flag any other affected locations to the editor. Do not silently replace a film, recount an old release or alter an archived observation. Stop with Ctrl-C. Give `motion-check` the changed paths and citations. Don't post, push or edit history.
