---
name: motion-add-experiment
description: Add a recorded compiler comparison to FTLC in Motion. Use for publishable C or C++ observations with a source, controls and reproducible commands. For a hypothesis or missing observations use motion-investigate.
compatibility: Run in a full FTLC in Motion Git checkout with Python 3.11 or newer. No packages required.
license: LicenseRef-Motion-No-Training-2 (see NOTICE.md in the checkout)
metadata:
  owner: tryingET
  version: "1.1"
  last_verified: "2026-12-30"
---

# Publishable observations, not a simulator

## Scope

Check service and workspace settings before sharing the kit or original contributions. The no-training rule applies to providers, employers and agent fleets too.

Read `NOTICE.md` and `CONTRIBUTING.md` at the repository root. Tools are permitted; training and training distillation are not. Confirm permission to publish the program and evidence. Do not run any submitted code. Stop if the results, observer or exact source are missing.

## Steps

1. Choose the edition, a fresh slug and one tested LF `.c` or `.cpp` file. Adapt `python3 motion.py add experiment 001 seven --source .local/seven.c`. Check the printed card, sibling source and `sourceSHA256` against the bytes observed. No source changes after observation.
2. State the question, author, assistance, observer, `observedAt` in UTC, OS and architecture, primary sources, `issue` if applicable, method and limits. Credit original work separately from your observation. For a release comparison after 001 add `"desk": "release"`; use `"desk": "community"` for a report-led test. A new measurement of an old case can share the report number with a separate follow-up.
3. Record 2–32 distinct `cases` with `control`, `tool`, binary `toolSHA256`, exact `command`, justified `expected` and actual `observed`. Distinguish a build failure, silent acceptance, warning, run exit, signal, timeout and no run. Retain the first diagnostic and relevant output, flags and exit status. For timings include samples, units, warm-up, spread and slowest run. Do not invent missing rows to complete a grid.
4. Identify the comparison in one sentence. Hold source, target, input and flags constant when changing releases. Change one thing for the control. Report different conditions as separate variants. Explain absent comparators. Agreement with other compilers alone isn't proof. Name a counterexample that would defeat the interpretation. Do not claim a first fixed version, general speedup or implementation cause from two endpoints.

### Two patterns from Edition 002

- `journal/002/cards/dispatch.json`: identical numeric output hid a change of overload. The labels show it; `data()` is the unchanged control. Rebuilding source does not test mixing old and new object files.
- `journal/002/cards/packet.json`: a successful build can be the unexpected result. Compare direct and nested failing checks with a valid one-byte case, then isolate the flag. Do not write “passed” for silent acceptance. The 27 rows were builds, not executions.

## Verification

Run `python3 motion.py build`, `python3 motion.py check`, then `python3 motion.py preview`. Compare every selected row to the full table and original evidence. Check the source link, hash, release or issue thread, missing combinations and no-script table at phone width. If a film or illustration depicts this comparison, point to the exact rows it explains. Stop with Ctrl-C.

Return the paths, comparison, limits and any independent replication to `motion-check`. A reproducible discrepancy can go privately to `ftlc-report-issue` for a decision, not an automatic submission. No custom HTML, JavaScript, binaries, push or publication.
