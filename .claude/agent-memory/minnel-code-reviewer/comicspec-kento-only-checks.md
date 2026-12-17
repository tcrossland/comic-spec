---
name: comicspec-kento-only-checks
description: trace_art.py with ImageMagick gone (kento draw/score/survey/measure, png writer, diffs): what a review of feat/tracer-on-kento found, probe and mutation recipes, stale-prose greps
metadata:
  type: project
---

First noted 2026-12-17 (feat/tracer-on-kento, c532092..be6d05e). Re-check the code's shape first. Earlier engine notes: [[comicspec-kento-engine-checks]], [[comicspec-kento-wasm-checks]].

**Verified.** `--bench --budget 200` rows for rhinoceros, wheat-field and mona-lisa reproduce `trace_art.baseline.csv` byte for byte (originals: copy the main checkout's `private/art/originals` to the scratchpad, `--originals DIR --jobs 3 -o x.csv`, grep rows by `^name,`). Cached `~/.cache/comicspec/kento-<16>.wasm` hashes to `KENTO_SHA256`. 450 tests of test_trace.py pass with ImageMagick and rsvg off the PATH (strip homebrew and local from PATH). `pictured` degrades cleanly on a committed frame of 100000 square (kento: at most 16384 a side), a float width (kento's JSON wants u64) and 1x1. Run-wide kento failures (`SystemExit`) still stop a bench; `KentoRefused` leaves one entry out.

**Mutation run (15 mutants of the new code, all killed but one).** Survivor: `mapped`'s `drafted(art, min(1.0, SURVEY_WIDTH/art.fills_width))`, since every test artwork is under the survey width, so the scaling to 400 is never exercised. Recipe: scratch copy of scripts, tests, pyproject with symlinks, a `python -I` loop that replaces one asserted-unique string and runs `pytest -q -x tests/test_trace.py`.

**Stale prose to grep after removing a tool.** Found: ADR 0002 Consequences ("ImageMagick 7 still draws the pictures a trace is scored against"), docs/tracing.md bench section ("sort the pixels and draw the picture they are scored against") and `--check --diffs` ("close or not", after the near-pass went), a test's `> .03` bound and its "another sorting once moved" comment. `git grep -i magick -- . ':!docs/plans'` found the first; grep also for `close`, `near`, `CLOSE` in docs and tests. Art README entries still say "kento 0.1.0" (the release that wrote them; 0.2.0 gives the same text), which ADR 0002 says the entry records: not a fault.

**Changelog.** v0.21.0 has no kento at all, so any Unreleased line that describes a step between two unreleased states (kento 0.2.0 "same as 0.1.0's", `--diffs` "no longer needs rsvg-convert") is detail a later release replaced. Compare each line with `git show <last tag>:CHANGELOG.md`.
