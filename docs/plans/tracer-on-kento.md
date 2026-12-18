# Plan: the tracer on kento alone   (approved 2026-12-17)

**Status:** done — all five stages, reviewed; ready to merge

## Goal
`scripts/trace_art.py` sorts pixels and fits curves with kento, but still calls ImageMagick 7 (`magick()`, about 35 call sites) and `rsvg-convert` for everything else: the reference a trace is scored against, the scores, the palette survey, the kind measures, the stage pictures and the `--diffs` pictures. kento v0.2.0 (released 2026-12-17, `kento.wasm` SHA-256 `62bb86f4…1ff4`, checked) does all of it with byte-identical output on every machine, through `rectify`, `draw`, `score`, `survey` and `measure`. kento's `docs/plans/archive/advisory-measures.md` has a hand-over table mapping each comic-spec function to its replacement. This is the top 0.22.0 item in `docs/backlog.md`. The goal is a tracer that needs only kento (plus `wasmtime`), whose scores are the same everywhere, and a CI that no longer installs ImageMagick.

## Out of scope
- `kento curves --budget` in place of `within`. It's the second 0.22.0 item and comes after this plan.
- Retuning artworks by eye (in Later).
- rsvg-convert for comicspec's own PNG output and the site's thumbnails. It stays in `ci.yml` and `pages.yml`.

## Shared helpers (Stage 1, reused by the rest)

- `run_kento` (`scripts/trace_art.py:1637`) captures standard output as well as stderr (`config.stdout_custom` under Wasm, `capture_output` for `$KENTO`) and returns it. A new `kento_json(art, args, work, original)` parses the one JSON line `score`, `survey` and `measure` print.
- A new `rectified(art, original, size) -> (w, h, rgb bytes)` runs `kento rectify --size WxH` on `pixel_settings(art)` (:1688). The size is always passed in full, since Python's `round` is half-to-even and kento rounds nothing.
- A new `drawn_trace(text, w, h, mask=None) -> bytes` runs `kento draw` on the trace text.
- A new `png(w, h, pixels, channels) -> bytes`: a PNG writer on `zlib` and `struct`, for grey and RGB.
- `read_ppm` and `read_pgm` already exist and read kento's output.

---

## Stage 1: kento 0.2.0 and the plumbing   [done]
Suggested model: Sonnet 5.5. The design is settled and checking it is mechanical: `--check` must stay byte-identical. Opus 5.5 if capturing stdout under `wasmtime` doesn't behave as its docs say.
- [x] Pin v0.2.0: `KENTO_WASM` and `KENTO_SHA256` (:1572), with one `KENTO_VERSION` constant feeding the download message and the `gh release download` hint (:1606)
- [x] `run_kento` returns stdout; `kento_json`; `rectified`; `drawn_trace`; `png`, each with tests (the `png` writer round-tripped through `zlib`, and a toy picture rectified and drawn)
- [x] Acceptance: the quick tests, `mypy` and `ruff` pass. The full set passes, including `test_trace.py`'s check that every committed trace is what kento writes, which proves 0.2.0 changes no trace (its changelog says the output is unchanged).

## Stage 2: pictures without ImageMagick or rsvg   [done]
Suggested model: Sonnet 5.5. Each function has a one-to-one replacement in the hand-over table.
- [x] `staged` (:2266): `1-rectify.png` from `rectified` at twice the frame's width; the PPMs from `pictures` written as PNG by `png`; each level's pane drawn by `drawn_trace` and put beside the reference in Python
- [x] `--diffs`: `drawn_pixels` (:2096) becomes `drawn_trace` at exactly W × H (no resize); `diff_picture` (:2123) puts the three panes side by side with an 8-pixel white border in Python. `pictured` reports a kento failure as it reported rsvg's.
- [x] Tests in `test_trace.py` for `--stages` and `--diffs`: swap `needs_magick`/`needs_rsvg` for `needs_kento`
- [x] Acceptance: `--stages` and `--check --diffs` on a toy and on `great-wave` write the same files as before, looked at

## Stage 3: scores on kento   [done]
Suggested model: Opus 5.5. It rewrites the baseline, changes what the bars mean, and `found_levels` (:1943) uses `structure` to pick each artwork's `high` level, so a small shift in scores can move a level. Sonnet 5.5 would do if the before/after `--levels` comparison shows nothing moving.
- [x] `score` (:2546) becomes one `kento score <settings> <original> <trace> [--line line.pgm]`. Its settings are `curve_settings` (:1788), so the focus boxes go with them; `line.pgm` comes from the grids folder kento's `pixels` already writes. `Score`, `Focus` and `Line` stay as the shapes the rest reads.
- [x] Remove `reference`, `drawn`, `most_saturated`, `saturated`, `difference`, `line_reference`, `line_svg`, `line_difference`, `line_score`, `focus_difference` and `focus_score`, keeping `box_pixels` only if something else uses it
- [x] `mapped_colour` and `mapped_focus` (:1414, :1394) become `kento score` without a trace, on the `drafted` settings
- [x] `benched` and `tune_one` pass the original rather than a reference picture
- [x] Before the switch, record `--levels` for every artwork. After it, run `--levels` again and compare; give a reason in Deviations for any level that moves
- [x] Rewrite `scripts/trace_art.baseline.csv` (`--bench --budget 200 --jobs 8`, all 27 artworks; the four without a URL, `pop-mona` and the three in copyright, come from local originals)
- [x] Bars: reword their comments and docs; change their values only per the decision above
- [x] Tests: the score, accents, focus and line tests run through kento; tests of removed functions go
- [x] Acceptance: the baseline test passes on the new CSV; `--score` on a few artworks is within 0.01 of the old values (kento's archived plan reports the same on its fixtures); any moved level is explained

## Stage 4: survey and measures on kento   [done]
Suggested model: Sonnet 5.5 for the code. Re-measuring 27 artworks and checking each kind is mechanical. Opus 5.5 if more than one artwork's suggested kind changes besides `pop-mona`.
- [x] `surveyed` (:1342): `kento survey --colours N --size 400xH` (`max(POOL, N)` with `--accents`), each share a colour's count over `pixels`. `focus_surveyed` (:1371) adds `--focus`. `survey` (Python) goes if nothing else uses it. `far_apart` and `further` stay.
- [x] `measured` (:2321): `kento measure --size 600xH` on the `bare` settings. `gradient` goes.
- [x] `EDGED` from .075 to .072 (:2339). Re-measure all 27 artworks into `MEASURED` (`tests/test_trace.py:1508`), dated and with the kento version, and check each suggests its entry's kind (kento checked 24; `pop-mona`, `soup-can`, `aneto-caldo` and `avecrem` are left to check)
- [x] Palette tests run through kento; their expected colours are refreshed where kento's quantiser picks differently, with the reason in Deviations
- [x] Acceptance: `--palette` and `--kind` on `great-wave` and on the toy look sensible beside the old output; every artwork's suggested kind matches its entry

## Stage 5: ImageMagick out   [done]
Suggested model: Sonnet 5.5. It's deletion and docs, and the tests and a `git grep` check it.
- [x] Remove `magick()`, the `rectify` argument builder, `quantise`, `_mapped`, `key`, `kept_over`, `kept_grids`, `_line`/`_flecks` (keeping `OVERS` minus its `mask`), `ENGINES`, `--pixels`, `denoise`, and the near-pass of `--check` (`apart` survives only if the check report still uses it)
- [x] Tests: remove the ImageMagick-only tests (`test_with_imagemagicks_pixels_…`, `test_kento_and_imagemagick_sort_…`, `test_grids_imagemagick_sorted_…`, the `EACH_ENGINE` parametrisation, `needs_magick`)
- [x] CI: `ci.yml` stops installing ImageMagick and checking its version, and keeps librsvg; `trace-check.yml` drops ImageMagick, librsvg, the version check and `imagemagick.txt`, and its `ubuntu-26.04` comment loses its reason
- [x] Docs: `docs/tracing.md` (installs, the stages table, the kento section, scores and their noise between builds, `denoise`, the bench); CLAUDE.md's `scripts/trace_art.py` line in "Layout of the code"; the backlog item deleted and its outcome added to CHANGELOG Unreleased (Changed and Removed); the "Tracing photographs" backlog item per the decision
- [x] `git grep -i -e magick -e rsvg -- scripts/ tests/test_trace.py .github/workflows/trace-check.yml` finds nothing; elsewhere only what's meant to stay
- [x] Acceptance: the full Definition of Done (third row): build, full tests, `mypy`, `ruff`, the site, a thorough review on Sonnet via `/minnel:premerge`, and the records in the commit bodies

---

## Verification (whole plan)

- `.venv/bin/pytest -q` (about 80 s today; kento's scores in Wasm may lengthen the tracer's tests, so re-time it and mark only finished dev-tool tests `slow`)
- With ImageMagick hidden from `PATH`, every `trace_art.py` mode runs on an artwork: `--check`, `--stages`, `--check --diffs`, `--score`, `--levels`, `--bench`, `--tune`, `--palette` (with `--accents` and `--focus`) and `--kind`
- `trace_art.py --check` on all 23 published artworks passes byte-identically, as the weekly Trace check would
- `.venv/bin/mypy`, `.venv/bin/ruff check`, the site build

## Deviations
- 2026-12-17, Stage 1 — `drawn_trace` and `rectified` take the artwork, as `run_kento` names it in a refusal, and a `checked_ppm` refuses a picture of another size than asked; `size_flag` gives `--size` in full. Checks on this stage's tree: `pytest -q` (full) 9588 passed in 95 s, `mypy` and `ruff check` clean. No test retraces a vendored artwork from its original, so 0.2.0's unchanged traces rest on the toy's trace hashes (`TOY_TRACES`) and kento's changelog until the whole-plan `--check`.
- 2026-12-17, Stage 2 — `pictures` gives each level's trace as its JSON text, which `staged` writes as SVG and has kento draw; `side_by_side` lays the panes, with or without a white border. `diff_picture` and `pictured` take the artwork, for kento's refusals. `kento draw` reads only path data in the form kento writes (relative commands after the first move), so the two diff tests that draw use `DRAWN_PAPER` and `DRAWN_SQUARE`; a committed trace is always in that form. `--diffs` no longer asks for `rsvg-convert`. Looked at: `great-wave --stages` (`4-high.png`, the rectified scan beside the trace) and a diff picture of its committed `high` against `medium` (5.68% of pixels differ), both as ImageMagick and rsvg drew them. `great-wave --check` is up to date at every level under kento 0.2.0. Checks on this stage's tree: `pytest -q -m "not slow"` 9090 passed in 64 s, `pytest -q tests/test_trace.py` 498 passed in 31 s, `mypy` and `ruff check` clean.
- 2026-12-17, Stage 3 — `scores(art, original, px, text)` returns the `Score`, `Line` and `Focus` of one `kento score` run, with settings `curve_settings` plus the artwork's focus boxes (`with_focus`: at a detail of 1 where the trace isn't traced finer in them) and `--line` the grids' `line.pgm`. `mapped(art, source)` gives the mapped colour and focus colour of one traceless `kento score` in place of `mapped_colour` and `mapped_focus`; settings with curves need a name for each ink, so `with_focus` adds them. `box_pixels` stays for `focus_surveyed` (Stage 4). `--levels` before and after, all 27 artworks from local originals: no level moved. The rewritten baseline against the old: bytes and coarseness identical; `colour` moved 0.005 at the median and 0.083 at most (`pop-mona` rough), `structure` 0.0002 and 0.0036, focus `structure` 0.0045 at most, line `stray` 0.0017 at most, `accents` 0.03 and 0.38 (`wheat-field`, whose most saturated hundredth kento picks by Oklab chroma after a 3 × 3 median). The acceptance's "within 0.01" holds at the median, not at the maximum; every movement is under the bars, so they stay, and the maintainer accepted the drift (2026-12-17). `test_a_survey_with_accents_finds…` bounds the accent's cost at .6, not .5: ImageMagick put it at .46 and kento at .55 on the same inks. The tests of ImageMagick's scorers went; new ones score through kento (no distance from itself, accents, a focus, the line kept and stray, refusals). The `--tune` verdict says "the bars" for "two builds differ". `docs/tracing.md`'s `young-woman` tune sample and `pop-mona` score sample were stale before this stage (the entries have changed since) and only their wording changed; the `gh release download` line now names v0.2.0's file. Timings: `--levels` over 27 artworks 85 s at 6 jobs, `--bench --budget 200 --jobs 8` 64 s, `pytest -q tests/test_trace.py` 14 s (31 s before). Checks on this stage's tree: `pytest -q -m "not slow"` 9090 passed in 63 s, `pytest -q tests/test_trace.py` 493 passed in 15 s, `mypy` and `ruff check` clean.
- 2026-12-17, Stage 4 — `kento_survey(art, source, colours, focus)` runs `kento survey` at `SURVEY_WIDTH` on `kento_settings` (with `with_focus`'s boxes for `--focus`) and gives each colour's count over the pixels counted; `surveyed` and `focus_surveyed` call it, and `survey`, `gradient` and `box_pixels` went with their tests. `measured` runs `kento measure` at `MEASURE_WIDTH` on the bare settings. `EDGED` is .072. `--kind` on all 27 artworks (7.5 s at 8 jobs): each suggests its entry's kind, and the close calls are the same seven as before (`pop-mona`, `red-fuji`, `wheat-field`, `grande-jatte-study`, `harvesters`, `mada-primavesi`, `hirosaki-castle`); `MEASURED` holds kento's figures, dated. `great-wave --palette 8` beside ImageMagick's: kento splits the paper into two tones (27% and 25% where ImageMagick had 43%), as kento's archived plan found, and its eight inks score `colour` 5.25 against 5.39; `--accents` and `mona-lisa --palette 2 --focus` pick near colours. `test_a_survey_with_accents_finds…`: kento's quantiser keeps the red disc in a plain survey of five, so the test surveys four, where the plain survey loses it; one ink of four given to the disc costs the ground .83 in colour, so its bound is 1. 28 tests that needed ImageMagick only for the survey, the measures or the scores now need kento (or neither); with ImageMagick off the `PATH` 457 pass and 35 skip, and with neither ImageMagick nor kento 392 pass and 100 skip. Checks on this stage's tree: `pytest -q -m "not slow"` 9090 passed in 62 s, `pytest -q tests/test_trace.py` 492 passed in 12 s, `mypy` and `ruff check` clean, the build and the site build clean.

- 2026-12-17, Stage 5 — `pixels` and `through_kento` sort every trace's pixels; `kento_settings` is `pixel_settings`, and a test writes the grids it hands `kento curves` itself (`gridded`), as `kept_grids` did. `passed` and `verdict` know only the same text: `close to a fresh trace` and `CLOSE` went. `denoise` in an entry is refused as an unknown key, and in `--set` as an unknown setting. The accents survey test paints its ground and disc in Python, the disc antialiased at sixteen samples a pixel: with a hard edge kento's accents keep other inks and the disc costs the ground 1.79, antialiased .84, as ImageMagick's picture gave. Two `--diffs` tests no longer stub `shutil.which`, since nothing looks for `rsvg-convert`. The `ubuntu-26.04` runners stay, without the reason the comment gave. The plan's `git grep` over `scripts/` also finds `rsvg-convert` in `model_bench.py` and `site_pages.py`, which draw the renderer's PNGs and the site's thumbnails (out of scope); over `trace_art.py`, `tests/test_trace.py` and `trace-check.yml` it finds nothing. `docs/tracing.md` keeps ImageMagick's name where it says where the bars and the kind thresholds came from. Whole plan, on this stage's tree with ImageMagick and `rsvg-convert` off the `PATH`: `--check` on all 23 published artworks, 92 levels up to date (23 s at 6 jobs); on `great-wave`, `--stages`, `--check --diffs` (a square added to `rough` for the run, drawn and marked, then the file restored), `--score`, `--levels`, `--order`, `--bench`, `--tune`, `--palette 6` with and without `--accents`, and `--kind` exit 0, as does `mona-lisa --palette 6 --focus`; `pytest -q tests/test_trace.py` 450 passed in 11 s. Checks on this stage's tree: `pytest -q` (full) 9540 passed in 75 s, `mypy` and `ruff check` clean, the build and the site build clean.
- 2026-12-17, review — range `c532092..be6d05e`, thorough: Claude Code's `/code-review high` (run inline, no separate timing; 3 nits), then `minnel:code-reviewer` on Sonnet at high effort (4.5 min, 141,223 tokens). No Critical findings. Three Warnings, all prose: ADR 0002 still says ImageMagick draws the pictures a trace is scored against; `docs/tracing.md` says "close or not" of `--diffs`, and says the bench draws a reference picture. Four Suggestions: the `.03` test bound left from `CLOSE`; a test pinning `mapped`'s drafting to the survey width (a surviving mutant); two changelog lines that describe steps inside the unreleased cycle; the Stage 1 to 4 acceptance boxes left unticked (all seven fixed in 9278c5c). The reviewer reproduced three baseline rows byte for byte, checked the kento pin and killed 14 of 15 mutants.
- 2026-12-17, re-review — range `be6d05e..9278c5c`, standard: `/code-review medium` (inline; nothing found), then `minnel:code-reviewer` on Sonnet at medium effort (20 s, 33,502 tokens). No Critical or Warning findings; all seven fixes hold. One Suggestion, to mark the review record above as fixed, taken.

## Decisions
- 2026-12-17 — **`denoise` goes.** kento has no wavelet denoise and no entry sets one. Once `--pixels magick` is gone, nothing could run it. Remove the capture key, its tests and docs, and update the "Tracing photographs" backlog item's why-now to say a denoise step would be added to kento first.
- 2026-12-17 — **`--pixels` goes entirely.** Leaving one engine makes the flag meaningless. A run given it gets argparse's own error.
- 2026-12-17 — **The score bars keep their values.** `STRUCTURE_BAR` (.007) and `COLOUR_BAR` (.2) become "the smallest change worth calling better", no longer the noise between two ImageMagick builds. Stage 3 measures whether any artwork's `--levels` choice moves, and changes the values only if one does for no good reason.
- 2026-12-17 — **One branch and one review.** Branch `feat/tracer-on-kento` gets a commit (or a few) per stage, with the quick tests, `mypy` and `ruff` passing on each. A single thorough review runs at the end: the change touches a script, CI and every tracer test.

## Corrections
- 2026-12-17 — Said main was 4 commits ahead of origin before a push; it was 5. Stated from an earlier reading, not a fresh `git status`.
- 2026-12-18 — Said kento v0.3.0 could be pinned before its release existed: it wasn't tagged yet, and its `kento.wasm` came only once the Release workflow ran.
- 2026-12-18 — A `gh release create` command named its target as two commit IDs run together (`d3ea8fe561245d`); the right one was `d3ea8fe`.
- 2026-12-18 — retro: 3 escaped of 6 fixes since 72b1509
