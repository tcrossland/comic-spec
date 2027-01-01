---
name: comicspec-review-compare-checks
description: "How to compare two trees for a comicspec review: golden and byte-identical renders, platform-exact SVG compares and a libm shim, mutation runs"
metadata:
  type: project
---

Split from [[comicspec-review-checks]] on 2026-12-16 (first noted 2026-12-04). Re-check the code's shape before trusting a detail.

## Comparing trees

**"Draws unchanged" and byte-identical claims.** `git archive <sha> src specs cast | tar -x` per commit into a scratch dir, render each tree with `.venv/bin/python -I` after `sys.path.insert(0, tree/src)` (print `__file__` to confirm which tree loaded), then `diff -rq`. Compare `figure(**pose)` over a few hundred random poses plus `to_svg` of the old specs. `import comicspec.figure as F` yields the function (the package re-exports it): use `importlib.import_module("comicspec.figure")`. On a re-review, diff the pre-fix tree against the fixed one with the fix's own inputs excluded: any other difference is unintended. For a deliberate swap, map the input on the old side and compare everything else.
**Why:** a test comparing new code with new code passes with the neutral path broken.
**How to apply:** any new knob with a neutral value, and any refactor claimed byte-identical. `tests/fixtures/main-<sha>.json` pins a few poses, backgrounds and a prop to an old main; regenerate it from that tree to confirm where it came from.

**Platform-exact SVG compares** (`tests/test_examples.py`; examples made on macOS, CI on Linux). `f()` is `.1f`, so a value within an ulp of a .x5 boundary flips if the other libm differs by an ulp. Only values fed by `sin`/`cos`/`atan2`/`hypot` are at risk; pure `+ - * /` is IEEE-exact. To count them, wrap `geometry.f` in every module whose `f is geometry.f` and record values with `abs(frac(v*10) - .5) < 1e-6` and their caller. The tolerant compare (`same_page`) must limit its 0.1 slack to one-decimal tokens: the SVGs also hold `.2f` values (opacity, stroke widths, scales) that a real change can move by under 0.1. Ask whether CI ran on the branch at all.

**Simulating another libm.** Give the module under test a `math` shim (`types.SimpleNamespace` of math's names, with `cos`/`sin`/`hypot` wrapped in `math.nextafter(v, ±inf)`), render all specs, compare. Use a non-zero cx/cy, or `-0.0` noise differs every case. Perturb one module at a time: perturbing all gives structural noise. A test that asserts "breaks on this platform without the fix" depends on the platform's own ties; the shim version holds everywhere.

## Mutation runs

Copy `src tests examples specs cast schema fonts docs scripts pyproject.toml` into a fresh scratchpad dir, revert or mutate there, and run `PYTHONPATH=<copy>/src .venv/bin/python -I -m pytest <copy>/tests/...` with a passing control first (site tests fail for missing files: ignore). The shell guard refuses compound commands that `cd` elsewhere or carry long paths, so put loops in a script file. A mutant that makes a loop never end shows as a hang, not a failure. A test with an unused loop variable usually hides a missing assertion: mutate the sign it should have checked.

**Probing every spec at once (2027-01-01, fix/hand-same-on-linux).** Wrap `math`'s trig, `dist`, `hypot`, `exp` on the module `math` itself (choose the nudge by a crc of the arguments, skip 0 and ±1), clear every `comicspec` cache, render all specs in both layouts under five seeds, and run the same script on the old tree. At 6bbdc27 it still changed cargando, bici, cefalopodos, siete, maravillas, detras and menos-poligonos (none with `hand`; old code changed nearly all), though Linux CI had passed them, so it over-reports: use it to compare trees and to point at fragile spots, not as proof of a CI failure.
