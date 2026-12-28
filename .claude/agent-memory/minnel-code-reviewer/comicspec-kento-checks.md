---
name: comicspec-kento-checks
description: scripts/trace_art.py on kento (run_kento under wasmtime, KentoRefused and --errors json, within's --budget search, survey and score): setup, probe and mutation recipes, refusal shapes, stale-prose greps, figures that reproduce
metadata:
  type: project
---

Merged 2026-12-18 from the kento engine, wasm, kento-only and search notes (reviews 2026-12-15 to 2026-12-18). Re-check the code's shape first.

**Setup.** `~/.cache/comicspec/kento-<sha16>.wasm` is on the maintainer's machine, so every kento test runs; check it hashes to `KENTO_SHA256`, and the pin against `gh release download v<version> --repo tcrossland/kento`. The sibling checkout `../kento` may hold a stale `target/release/kento` (it was 0.1.0 on 2026-12-18): rebuild before using it as `$KENTO`. Originals for 24 of 27 artworks are in the main checkout's `private/art/originals` (not soup-can, aneto-caldo, avecrem); `--originals DIR` finds them with no network.

**Probe recipes.** Load the tracer as `ta` (importlib, `sys.modules` entry first) and run with `python -I` from the scratchpad. To reuse test fixtures, a scratch test doing `sys.path.insert(tests)` and `from test_trace import *`, run with `-k <name> -s` (without `-k` it collects every test). Compare with the base: `git show <base>:scripts/trace_art.py` into the scratchpad and run both scripts on the same originals. Without kento, tests skip and download nothing: `XDG_CACHE_HOME=<empty> https_proxy=http://127.0.0.1:9 pytest tests/test_trace.py`.

**Mutation recipe.** Copy `scripts/`, `tests/`, `pyproject.toml` to the scratchpad, symlink `src docs examples cast specs schema fonts .venv`, and loop a `python -I` replace that asserts the old string is unique, then `pytest -q -x tests/test_trace.py` (about 10 to 18 s).

**Refusals.** `KentoRefused` subclasses `SystemExit`: a bench leaves one entry out for it, where a plain `SystemExit` (no kento, no wasmtime) stops the run. Any `except SystemExit` round a kento call needs `except KentoRefused: raise` first (`benched` swallowed it until 3bf4842). Since kento 0.3.0 every command gets `--errors json`; `refused()` reads the last stderr line into `KentoRefused.refusal` (`refused`, `message`, plus `coarsest`/`budget` for a missed budget) and writes it back as `kento: <message>`. `within` tells a missed budget by `refused == "budget"` and an int `coarsest`: kento's `budget` kind also covers refusals with no `coarsest`, so tests need both an other-kind case with `coarsest` and a budget case without. `__reduce__` keeps `refusal` across a pool. A too-old native `$KENTO` answers `unknown option --errors` (its parser is hand-written, not clap).

**kento limits.** `curves.coarseness` 0 to 1000, `--finest` 0.001 to 8; originals over 16,384 a side are refused; JSON sizes are u64 (a float width is refused). `--budget KB` is validated 1 to 100000 before `within`.

**Wasm specifics.** `run_kento` resolves `original` before preopening its folder (a symlink to another name failed with `os error 44`). WASI error numbers differ (44 for a missing file). Surviving mutants: the empty-message fallback (`or [type(e).__name__]`) and `.removesuffix("/.")`. Linux pool workers come from a fork server that keeps its first environment, macOS spawns: reproduce with a scratch plugin calling `multiprocessing.set_start_method("forkserver", force=True)`; `fresh_workers` in the tests forces spawn.

**Figures that reproduce.** `--bench --budget 200 --jobs 8` over all 27 rewrites `scripts/trace_art.baseline.csv` byte-identically (about 42 s); `--check` passes 108 levels. Art README hashes and byte counts are of the decompressed JSON (gunzip first). kento's survey choices (`--accents`, `--more`) equal the old Python rule's on every artwork; the tests' Python oracle's closest near-tie is 6e-4 relative, far from libm ulps. Score-call timings in the backlog (mona-lisa 0.32 s, great-wave 0.49, yomei-gate 1.2) reproduce.

**Docs and changelog.**
- After removing a tool or feature: `git grep -i <tool> -- . ':!docs/plans'`, and read the whole paragraph round each removed line, not the hunk (a half-deleted sentence once said the opposite).
- After a retrace: grep docs/tracing.md for the old baseline's byte counts; example outputs (`mona-lisa.high`, a bench `fit` pair, a `--levels` block) were left stale before.
- A speed-up claim: check a whole bench and `--levels`, not one fit (one fit was 3.5 times faster, a bench 1.45).
- docs/tracing.md wraps near 115 columns: look for a long or ragged line where a hunk rewraps.
- Compare Unreleased lines with `git show <last tag>:CHANGELOG.md`: a line describing a step between two unreleased states is detail a later release replaced. Art README entries name the kento release that wrote them; that is a record, not a fault.
- A kento pin bump that moves traces (0.8.0, 2026-12-28): the "`KENTO` ... X or later" minimum in docs/tracing.md must rise to the release that writes the committed traces. README hashes and sizes, baseline `bytes`, and PNG examples (re-render to scratch, `cmp`) all check in a minute. docs/tracing.md's Great Wave KB table and Young Woman sizes were already stale then.
- A pin bump that moves no trace (0.9.0, 2026-12-28): the docs minimum and art README keep the release that wrote the traces. Enough: release asset's sha256 against the pin, kento's `git log v<old>..v<new>` and changelog, `pytest tests/test_trace.py -k 'kento or wasm'` (about 11 s), the recorded `--check` and bench.
