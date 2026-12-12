---
name: comicspec-model-bench-checks
description: Checks for scripts/model_bench.py (billed headless `claude` calls, runs model-written programs) and docs/benchmark.md's "model alone" section: probes that found real problems, mutants that survive, how to recompute the page's figures
metadata:
  type: project
---

First noted 2026-12-13, reviewing the uncommitted model_bench change on main at d504e7e. Re-check the code's shape before trusting a detail.

**Probe recipe.** Copy `scripts/model_bench.py` and the test file into a scratch tree (symlink `.venv` and `src`, copy `pyproject.toml`, the two docs the full-docs prompt reads), load the module with `importlib`, replace `mb.ask` with a fake returning a result dict, and call `cmd_run` / `cmd_repair` / `render_file` directly. Remove the symlinks before `rm -r`.

**Found on 2026-12-13 (all reproduced):**
- `--models haiku,haiku` makes two billed calls into one folder (`names` doesn't dedupe).
- A missing `rsvg-convert` (or `.venv/bin/comicspec`) raises `FileNotFoundError` from `sh`, which only catches `TimeoutExpired`. The call was already billed, no record is appended, `call.json` stays, and a re-run bills again. `pool.map` still runs every queued job before the exception shows.
- `render_file` for `script` takes a stale `three-eyes.svg` as the program's output (exit 0, writes nothing): status ok.
- `render_spec` ignores the PNG step's exit code, so a spec can be `ok` with no PNG; `repair_call`'s image read then raises, and `shuffle` just omits it.
- `repair` with RUN == OUT reads its own repair records as firsts.
- `cast_dirs` walks up from the spec: with OUT under the repo (the docs' example `out/bench`), `from: kai` resolves to `cast/kai.yaml`, against the prompt's "no cast files". The published run had no cast folder ("no cast/ folder found" in one Haiku error), so it was run outside the repo.
- Ctrl-C is safe on 3.15 (probed: queued jobs are dropped).

**Mutants that survived the tests:** removing `.shuffle` in `cmd_shuffle` (3 files, seed 4, test passes anyway); the repair job filter (`v == "text" or r["status"] == "ok"`, `startswith("spec")`); the `done` key tuples in `cmd_run`/`cmd_repair` (only `finished` itself is tested); `sh`'s timeout branch; `-I` and `cwd=folder` for the program.

**Recomputing the page.** If the author's raw results and judge score files are on disk, recompute medians per cell, the rendered counts, checklist means (drop item 1 in the first sitting), agreement, and the weighted cost (cache read x 0.1, cache write x 1.25, output x 5). On 2026-12-13 everything matched except prose ranges: "three to six times the output" holds for the file's tokens, not output with thinking; "thinking 56 to 87%" is 58 to 88 with one cell at 0 (Haiku, full docs); "3,000 to 5,000 tokens" misses Haiku's 2,043; "sixth to two fifths of the time" fails for Fable with full docs (0.46); a Limits line still said "six strips" after Haiku made nine. Check prose ranges against the tables, not the other way round. The page's figures came from an earlier private driver, not the committed script (the card's example was fixed since); the smoke run of the committed script ran outside the repo.

**Costs to state.** A full run (48 calls) was about US$29 list price and ~50 min at 4 workers; the repair arm US$16 (from `total_cost_usd` in `call.json`; the committed script no longer records it, nor `stop_reason` or the serving model).

Related: [[comicspec-review-checks]], [[comicspec-language-site-checks]]
