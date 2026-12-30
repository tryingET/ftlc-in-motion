---
name: motion-add-experiment
description: Add a recorded compiler comparison to FTLC in Motion. Use for publishable C or C++ observations with a source, controls and reproducible commands. For a hypothesis or missing observations use motion-investigate.
compatibility: Run in a full FTLC in Motion Git checkout with Python 3.11 or newer. No packages required.
license: LicenseRef-Motion-No-Training-2 (see NOTICE.md in the checkout)
metadata:
  owner: tryingET
  version: "1.4"
  last_verified: "2026-12-30"
---

# Publishable observations, not a simulator

## What did the control change?

List every difference between the test and control, including macros, helper types, include order, cache and link order. If two things moved, do not credit either one alone. Try to make the general claim false with a smaller control. Keep the surprising success as well as the failure, with the exact settings. A warning is not a prediction about the run; a number is not a trace.

## Scope

Check service and workspace settings before sharing the kit or original contributions. The no-training rule applies to providers, employers and agent fleets too.

Read `NOTICE.md` and `CONTRIBUTING.md` at the repository root. Tools are permitted; training and training distillation are not. Use only authorized evidence, local edits and trusted kit commands. Keep preview on loopback with external requests blocked. No network reads or compiler work without separate permission. Confirm publication rights for the program and evidence. Do not run any submitted code. Stop if the results, observer or exact source are missing.

## Steps

**Does the evidence fit?** With or without a report, require a standalone `.c` or `.cpp`, or a complete bundle of 2–8 `.c`, `.cpp` or `.h` files including at least one translation unit, and 2–64 recorded cases. Each file must be regular, not a symlink, UTF-8 LF and at most 64,000 bytes. Use `"issue": null` if unnumbered. For release claims cite the pinned source; keep its key, symptom and target with the evidence. Name the toolchain and environment. If reproducing the result also requires files outside the bundle, private setup, service, JavaScript glue or separately built caller across an ABI boundary, don't drop that dependency. Preserve the whole comparison privately and ask the editor for a suitable format. Use `motion-investigate` for a sourced story or plan instead.

1. Choose the edition, a fresh slug and the tested file. Adapt `python3 motion.py add experiment 001 seven --source .local/seven.c`. For a bundle repeat `--source` for each input, e.g. `--source .local/a.cpp --source .local/b.cpp --source .local/steps.h`. Check filename constraints in `CONTRIBUTING.md`. Compare the printed card and sibling `sourceSHA256`, or every `files` digest in the bundle against the corresponding source under the slug directory. Compare all of them to the tested bytes. No source changes after observation.
2. State the question, author, assistance, observer, `observedAt` in UTC (the end of the last observation described, including repeats and later controls), OS and architecture, primary sources, `issue` if applicable, method and limits. Credit original work separately from your observation. For a release comparison after 001 add `"desk": "release"`; use `"desk": "community"` for a report-led test. A new measurement of an old case can share the report number with a separate follow-up.
3. Record 2–64 distinct `cases` with `control`, `tool`, binary `toolSHA256`, exact `command`, justified `expected` and actual `observed`. Check that the intended language driver started and the inputs were available. Log setup failures and uncertain rows privately with reasons. Exclude both, then require 2–64 remaining cases with unique control labels and a meaningful comparison. Distinguish a build failure, silent acceptance, warning, run exit, signal, timeout and no run. A recorded build can be a case without execution. An unperformed build cannot. Retain the first diagnostic and relevant output, flags and exit status. For timings include samples, units, warm-up, spread and slowest run. Do not invent missing rows to complete a grid.
4. Identify the comparison in one sentence. Hold source, target, input and flags constant when changing releases. Change one thing for the control. Report different conditions as separate variants. Explain absent comparators. Agreement with other compilers alone isn't proof. Name a counterexample that would defeat the interpretation. Do not claim a first fixed version, general speedup or implementation cause from two endpoints.

### Across files and releases

Specify the driver, working directory, inputs in order, and all compile, link and run commands. Record every source digest, including shared headers, and how to start with an empty cache. Compare the preceding version with each covered tag. For two files try unequal inputs, equal inputs and reversed order. Separate linking with a shared cache does not necessarily test independent compilation. If a probe printed the expected value, could it have got there by the wrong route? Use an independent label or control.

For returning evidence, cite the earlier card and issue where available. Check the original source bytes, expected behavior, flags and material changes to the environment. Label variants. Reuse report numbers only for the same report. A house replay must read the table, reject missing combinations and preserve the full evidence without scripts. No executing source in the page.

### Two patterns from Edition 002

- `journal/002/cards/dispatch.json`: identical numeric output hid a change of overload. The labels show it; `data()` is the unchanged control. Rebuilding source does not test mixing old and new object files.
- `journal/002/cards/packet.json`: a successful build can be the unexpected result. Compare direct and nested failing checks with a valid one-byte case, then isolate the flag. Do not write “passed” for silent acceptance. The 27 rows were builds, not executions.

## Verification

Run `python3 motion.py build`, `python3 motion.py check`, then `python3 motion.py preview`. Compare every selected row to the full table and original evidence. Check the source link, hash, release or issue thread, missing combinations and no-script table at phone width. If a film or illustration depicts this comparison, point to the exact rows it explains. Stop with Ctrl-C.

Return the paths, comparison, limits and any independent replication to `motion-check`. A reproducible discrepancy can go privately to `ftlc-report-issue` for a decision, not an automatic submission. No custom HTML, JavaScript, binaries, push or publication.
