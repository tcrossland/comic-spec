---
name: comicspec-trace-line-checks
description: "Checks for the tracer's and art.py's finer layers: graded traces as art.py reads them, focus and stepped detail"
metadata:
  type: project
---

Split from [[comicspec-tracing-checks]] on 2026-12-16; each entry keeps the date it was checked. Re-check the code's shape before trusting a detail.

**Gone from the tracer (2026-12-16, claude/retire-python-fitter).** `key_stroke` (lenses), `grade` (graded tone) and Python's fitter were removed; `art.py` still draws version 2 (graded) traces.

**Graded traces in art.py (checked 2026-12-08).** `art._number` calls `math.isfinite(int)`, so a 400-digit integer in a `grade` raises a bare `OverflowError`; `_grade` accepts from == to and two stops at one offset; a version 1 file may carry `grade` layers. `palette.regraded` runs on every `linearGradient` in a page and drops stops it doesn't match; `float("50%")` would raise.

**Focus and stepped detail (checked 2026-12-08, feat/trace-focus).** Doc claims in `docs/tracing.md` ("What the vendored artworks set") checked against the baseline CSV vs main: all figures matched (focus structure before/after, whole-picture deltas <= 0.001, `kept`). `art.stepped` probes (script in scratchpad, run with `-I`): a 400-digit `step` raises a bare `OverflowError` (`math.isfinite(int)` again; fix with a `BIGGEST` guard as in the tracer's `_finite`); `step: 1e-9` writes `dur="2e-09s"`, which is not a SMIL clock value (`:g` format uses exponents below 1e-4); no minimum step. Two-value frames use `from`/`to` with `calcMode="discrete"`, fine. Click replay is added by the page-level `motion.replay` to every `<animate>`, works for the stepped groups.
