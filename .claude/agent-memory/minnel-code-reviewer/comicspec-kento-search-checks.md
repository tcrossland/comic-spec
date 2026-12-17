---
name: comicspec-kento-search-checks
description: trace_art.py within() as one `kento curves --budget` run: what feat/levels-by-kento showed, probe and mutant recipes, the KentoRefused swallow in benched, backlog claims to recheck
metadata:
  type: project
---

First noted 2026-12-17 (feat/levels-by-kento, 2a0947d..c97d0ae). Re-check the code's shape first. Related: [[comicspec-kento-only-checks]], [[comicspec-kento-wasm-checks]].

**Fixed in 3bf4842 (re-review 2026-12-17: `except KentoRefused: raise` first, bench test passes; `--tune` now stops on a fit refusal like a level's, accepted).** Was open at the first review: `benched` wraps `within` in `except SystemExit`, and `KentoRefused` subclasses `SystemExit`, so a kento refusal in a bench's fit search (not a missed budget) is printed, the entry kept without a `fit` row and the run exits 0, where docs/tracing.md says it is left out and exits 1. Pre-existing (the old `document` inside `within` did the same), but the branch's commit body and a test comment lean on "a plain SystemExit, which a bench doesn't count as refused", which `benched` ignores. Probe: a scratch test doing `from test_trace import *` (it collects every test, so use `-k`), `monkeypatch` `tracer.run_kento` to raise `KentoRefused` when `--budget` is in the args, then `tracer.main(["toy","--originals",kept,"--bench","--budget","1","-o",out])`: rc 0. Fix: `except KentoRefused: raise` first. Look for the same shape in any `except SystemExit` round a kento call.

**Verified (real kento 0.2.0 wasm).** The missed-budget message is `kento failed: kento: budget: the coarsest trace, 8 times as coarse, is N bytes, over the budget of M`, which `SEARCH_REFUSED` matches (the `(?:kento: )?` is needed for the wasm route). kento limits: `curves.coarseness` 0 to 1000, `--finest` 0.001 to 8 (so a `--config` coarseness over 1000 is now refused; Python took any). `--budget KB` is validated 1 to 100000 before `within`, so a zero budget can't reach kento. `kento rectify` and `score` timings in the backlog (mona-lisa 0.32 s, great-wave 0.49, yomei-gate 1.2 per score call) reproduce.

**Mutants (10 of the new code, run with `-m slow tests/test_trace.py`, about 10 s a run, the module alone).** All killed but two harmless: the `splitlines()[-1]` against `[0]` of kento's answer (kento says one line) and the tail `, over the budget` of the regex. Recipe: copy scripts, tests and pyproject to the scratchpad, symlink src, docs, examples, cast, specs, schema, fonts and .venv, loop replacing one asserted-unique string.

**Doc claims to check on a speed-up.** Changelog "several times faster" was true of a single fit (7.8 to 2.2 s) but a whole bench was 64 to 44 s and `--levels` 85 to 47 s: say "up to three times" or give figures. Also grep docs/tracing.md for a long line when a hunk rewraps a paragraph (the file wraps near 115).
