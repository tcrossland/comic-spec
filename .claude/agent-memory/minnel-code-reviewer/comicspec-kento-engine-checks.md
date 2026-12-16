---
name: comicspec-kento-engine-checks
description: scripts/trace_art.py --pixels kento (sorted_pixels, through_kento, kento_settings, bench_one): probe recipes, swallowed run-wide SystemExit, surviving mutants, doc claims checked
metadata:
  type: project
---

First noted 2026-12-15, re-run 2026-12-16 (claude/kento-tracer-594117). Re-check the code's shape first.

**Setup.** kento is the maintainer's own Rust program (sibling checkout `../kento`, binary `target/release/kento`, Apache-2.0, `publish = false`). As of 2026-12-16 kento's repository and its v0.1.0 release are public (the wasm URL answers 200) and the docs no longer say otherwise; re-grep for 'private' or 'not published' near kento. Originals for 16 artworks sit in the main checkout's `private/art/originals` (sha-prefixed names; `--originals DIR` finds them with no network; the 8 Yoshida-style and 3 in-copyright works are not there, so the doc's "24 artworks" figures cannot be re-run from there). Probe scripts: load the tracer as `ta` via importlib, set `KENTO`, call `ta.sorted_pixels(art, src, "magick"|"kento")`, run with `-I` from the scratchpad. `git show <base>:scripts/trace_art.py` into the scratchpad gives the old behaviour to compare.

**Verified 2026-12-15.** Default engine byte-identical. Block differences kento vs magick on 16 artworks 0.12% to 14.7% (doc: "0.1% to 15%"); ink orders equal. `kento_settings` for all 27 entries passes kento's validation; none of the 27 sets denoise or grade, so `--order`'s `replace(..., grade=0)` is only exercised by the toy. Heading slug checked with python-markdown toc. 2026-12-16: site build, mypy, ruff and tests/test_trace.py (with KENTO) all pass.

**Run-wide vs per-entry refusals (open at 2026-12-16 re-run).** `bench_one` catches every `SystemExit` around `benched`, so a missing `magick`, `rsvg-convert` or kento binary leaves out every entry and `main` writes `bench_csv([])` to `-o` (a header line; the old script stopped before writing). Probe: `--bench rhinoceros --originals DIR -o out.csv` with `PATH=/usr/bin:/bin`, or with no `kento` and `--pixels kento`. (Fixed since: `KentoRefused`, and an empty bench writes no table.) Fix shape: a `SystemExit` subclass for kento's per-entry refusals, or check the tools up front, and no `-o` write when nothing was benched. The no-original case already wrote an empty table before this branch.

**Surviving mutant (2026-12-16).** `through_kento`'s mask bound (`rows(..., key, 1)`) changed to 255 passes every test: no stand-in writes a mask with a 2 in it. The blocks bound is pinned.

**Nits seen.** `read_pgm` accepts a negative size ("P5 -1 -1 1" plus one byte) and Python-int forms like `1_0` in the width and height; `through_kento`'s size check catches it. `--pixels` help said `--palette` and `--kind`'s measures "stay on ImageMagick" while `main` refuses them. `Pixels`' docstring still says "ImageMagick's part". Pinned since the first run: engine wiring for --score, --stages, --order, --tune (with and without --jobs), --bench via a failing stand-in kento that leaves a `kento.ran` file; missing-file and bad-PGM messages; `found_kento` using `is_file` and `expanduser`.

**Mutation recipe.** Copy `scripts/`, `tests/`, `pyproject.toml` to the scratchpad, symlink `src docs examples cast specs schema fonts .venv`, mutate with a small `python -I` replace that asserts the count (BSD `sed -i` needs `''`), run `pytest -q tests/test_trace.py -k "kento or pgm or engine or order or stages or bench" -x` with `KENTO` set.
