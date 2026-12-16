# Plan: kento sorts the pixels by default   (approved 2026-12-16)

**Status:** done (2026-12-16)

## Goal

`scripts/trace_art.py` sorts an artwork's pixels with kento unless told `--pixels magick`, and the 27 vendored
artworks are traced again that way. kento gives the same bytes on every platform, so `--check` then passes only
the same text, and the weekly trace check stops allowing ImageMagick's 3%.

## Out of scope

- ImageMagick stays for scoring, `--palette`, `--kind` and the stage pictures, and as `--pixels magick`.
- No change in the kento repository; the pinned v0.1.0 `kento.wasm` is enough.
- Levels of an artwork whose kento trace fits its budgets are left as they are.

## Measured before starting (2026-12-16)

- `--check --pixels kento` on all 27: every level differs, 0.15% (`rhinoceros` high) to 16.96% (`soup-can`
  high) apart. The 27 sort and trace in 19 s, six at a time.
- Over budget with kento's pixels, by 0.5% to 4.8%: `pop-mona` low, `takiyasha-centre` low, medium and high,
  `grande-jatte-study` rough, `sudden-shower` high, `hirosaki-castle` high, `yomei-gate` low and medium,
  `toshogu-shrine` low and high, `mada-primavesi` low.

The suggested models are judgement, not measured.

---

## Stage 1 — kento by default   (Sonnet 5.5: a default and its tests)

- [x] `--pixels` defaults to `kento`; so do `benched`, `bench_one` and `tune_one`. `--palette` and `--kind`
  refuse only a `--pixels` that is given.
- [x] Tests that leaned on ImageMagick's default say `--pixels magick`; new tests for the default and the
  refusal.
- [x] Docstring and `--help`.

## Stage 2 — levels for the eight over budget   (Opus 5.5: accepting a level is judgement)

- [x] `--levels` on each, its block pasted into the entry (`SHEET_LEVELS["centre"]` for `takiyasha-centre`).

## Stage 3 — look, then trace again   (Opus 5.5: visual judgement)

- [x] `--check --diffs` for all 27; each artwork's furthest level and `high` looked at, `--stages` where a
  diff looks wrong.
- [x] Traced again; `src/comicspec/art/README.md` entries' Traced lines rewritten by script.
- [x] `scripts/trace_art.baseline.csv` benched again (`--budget 200`), compared with the old one.

## Stage 4 — examples, CI and docs   (Sonnet 5.5 for the text; Opus 5.5 for looking at the strips)

- [x] Examples re-rendered; each changed one looked at.
- [x] `.github/workflows/trace-check.yml`: an exact check.
- [x] `docs/tracing.md`, ADR 0002, `CLAUDE.md`'s layout line, `CHANGELOG.md`.
- [x] Definition of Done; review on Sonnet; two commits.

---

## Deviations

- 2026-12-16, review — `/code-review` (high, run in the session, so with no time or tokens of its own) and
  `code-reviewer` (thorough, on Sonnet, 216 s, 111,070 tokens) on `ba925f6..1437b84`: nothing Critical. One
  Warning, the `--check` help still describing ImageMagick's leeway as the default, and five nits and four
  suggestions, all in text: the guide's claims and its example outputs, the `denoise` advice, the ADR's lead
  sentence, the workflow's comment and `rough`'s size in the spec format. All fixed in the commit after
  `1437b84`, checked against the findings and not re-reviewed.
- The tests' toy artwork is a PNG, not a PPM: kento reads only JPEG and PNG, and a toy trace now goes through it.
- `takiyasha-left` at `low` keeps a small patch of `sky` with kento's pixels, so `tests/test_art.py` no longer
  lists that layer as empty there.
- `de-cerca` has Claudia give the Seurat's size, which was the `high` trace's: 279 KB became 277 KB, in the
  balloon, the alt text and the spec's comment.
- The Unreleased changelog lines about `--pixels kento` were rewritten in place, not added to: they were never
  released.

## Decisions

- Every artwork reads at least as well from kento's pixels; looked at with `--check --diffs`, `high` and each
  artwork's furthest level. Cleaner: the Mona Lisa's face (no green mottling), red Fuji's flank, `avecrem`'s
  lettering at `rough`. Worse, accepted: `young-woman`'s face is darker and more speckled (its scores are better
  at every level, focus colour at `high` 1.93% against 2.41%), `sudden-shower`'s rain heavier at `low`,
  `mada-primavesi`'s skirt more mottled, a pale streak in `harvesters`' tree at `rough` and grey, not black,
  holes in `takiyasha-centre`'s skull at `rough`. The last two can't be seen at the sizes the strips draw them.
- The new bench against the old: 108 of 135 rows better in structure; colour's median change -0.01 points.
  Four rows worse than two builds differ, `sudden-shower` rough (+0.65 colour), low and high, and
  `takiyasha-centre` rough (+0.15 colour).
- `.github/workflows/trace-check.yml` still installs ImageMagick 7: it draws the stage pictures a failed check
  keeps.

## Corrections
