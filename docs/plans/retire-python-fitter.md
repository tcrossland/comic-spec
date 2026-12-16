# Plan: retire Python's fitter   (approved 2026-12-16)

**Status:** in progress — Stage 2 of 3; Stage 1 waits for a CI run
<!-- The active-plan pointer is "Now (this plan)" in docs/backlog.md. -->

## Goal

kento's fitter becomes the only one `scripts/trace_art.py` has, and Python's fitter and its tests go. kento fits
the same curves to the same text: all 108 committed traces matched on 2026-12-16. It is the last step of Stage 7
of kento's curve-fitting plan, and needs no new kento release: the pinned v0.1.0 `kento.wasm` is enough.

## Out of scope

- `--pixels` keeps ImageMagick as its default; no artwork is traced again.
- The renderer keeps reading graded (version 2) traces: `src/comicspec/art.py` and its tests stay.
- No change in the kento repository. Its trace schema copy (kento ADR 0001) comes later.

The suggested models are judgement, not measured.

---

## Stage 1 — CI runs the kento tests   [waits for CI]   (Sonnet 5.5: two workflow steps)

CI has no `kento.wasm`, so the tests that need it skip. After Stage 3 that would be most of the tracer's.

- [x] `.github/workflows/ci.yml`: after `uv sync`, fetch it with the script's own `kento_wasm()`, which checks
  the SHA-256.
- [x] `.github/workflows/trace-check.yml`: in the `check` job, install with `uv sync --locked`, for `wasmtime`.
- Acceptance: CI's log shows the kento tests run, and pass on Linux.

## Stage 2 — Remove `key_stroke` and `grade`   [current]   (Sonnet 5.5: deletions, checked by the traces)

Done while both fitters exist, so an unchanged trace is easy to check.

- [ ] `scripts/trace_art.py`: the graded-tone code, the stroke code, the two `Artwork` fields and their limits,
  `curves_refused`, the `3-key-outlined` stage picture, and the graded branches when comparing and drawing.
- [ ] Their tests in `tests/test_trace.py`; their sections in `docs/tracing.md`.
- [ ] `docs/backlog.md`: "Centrelines that bend and join" and "Gradients round a form" now need kento work.
- [ ] `CHANGELOG.md`.
- Acceptance: `--check` says "up to date" for all 108 traces.

## Stage 3 — kento's fitter only   [not started]   (Opus 5.5: which tests and sentences to keep is judgement)

- [ ] `scripts/trace_art.py`: delete `loops` to `path_data`, `trace`, `filled` and `layers`; `document` becomes
  `kento_document`. Drop `--curves`, `FITTERS` and the `fitter` argument of `pixels`, `benched` and `tune_one`.
  `sizes`, `kept_grids`, `within`, `found_levels` and the scoring stay.
- [ ] `tests/test_trace.py`: delete the fitter's unit tests (kento has its own); replace "the same text as
  Python's" with one golden test, the toy picture traced with `--pixels kento` compared by SHA-256; tests that
  trace hand-made `Pixels` write grids with `kept_grids` and need kento.
- [ ] Docs: `docs/tracing.md`, `CLAUDE.md`'s layout line and test timings, a dated note in ADR 0002, and the
  `CHANGELOG.md` Unreleased lines about `--curves` and the faster outlines.
- Acceptance: `--check` with default flags says "up to date" for all 108; the full checks pass.

---

## Deviations

## Decisions

- 2026-12-16 — `key_stroke` and `grade` are dropped, not ported to kento — no artwork uses either; port one from
  git history if an artwork needs it.

## Corrections
