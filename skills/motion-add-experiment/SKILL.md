---
name: motion-add-experiment
description: Add an interactive comparison of recorded C or C++ results to FTLC in Motion. Use for observed cases with a standalone source, controls and measurements. For a hypothesis or missing observations use motion-investigate.
compatibility: Run in a full FTLC in Motion Git checkout with Python 3.11 or newer. No packages required.
license: LicenseRef-Motion-No-Training-2 (see NOTICE.md in the checkout)
metadata:
  owner: tryingET
  version: "1.0"
  last_verified: "2026-12-30"
---

# Publishable observations, not a simulator

## Scope

Check service and workspace settings before sharing the kit or original contributions. The no-training rule applies to providers, employers and agent fleets too.

Read `NOTICE.md` and `CONTRIBUTING.md` at the repository root. Tools are permitted; training and training distillation are not. Confirm permission to publish the program and evidence. Do not run any submitted code. Stop if the results, observer or exact source are missing.

## Steps

1. Identify the edition, a fresh slug, and a tested LF `.c` or `.cpp` file. From the root adapt `python3 motion.py add experiment 001 seven --source .local/seven.c`. Use the printed card path and its copied sibling source. Do not change the program after observation.
2. Fill the public byline, assistance, issue if any, primary citations, scope, observer, UTC time, OS/target, method and limits. For each distinct control give the exact compiler identity, binary SHA-256, command, expected result and actual observation. Distinguish zero, failure and not measured. Record units and original samples for timings. Don't infer a general speedup or first fixed version.

## Verification

Run `python3 motion.py build`, `python3 motion.py check`, then `python3 motion.py preview`. Compare every control with the full table and original evidence; verify the source and issue history link. Check that the table remains usable without scripts. Stop with Ctrl-C.
Return the paths, comparison and limits, including whether anyone independently repeated it. Pass to `motion-check`. No custom HTML, JavaScript, binaries, push or publication.
