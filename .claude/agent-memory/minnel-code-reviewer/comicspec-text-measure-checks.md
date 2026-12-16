---
name: comicspec-text-measure-checks
description: font_widths.py / widths.py / lettering.measure and _lines (0.21 Stage 4, reviewed 2026-12-13): probes that worked, what held, what to re-check when MEAN, KEPT or the faces change
metadata:
  type: project
---

First noted 2026-12-13 (feat/v021-measure, e69ce61). Re-check the code's shape before trusting a detail.

**Reader vs HarfBuzz, every character.** The shipped test shapes one sentence. Run `hb-shape --no-glyph-names --no-clusters --features=-kern,-liga,-calt <ttf> <char>` per KEPT character (one call each; multi-glyph output = hb decomposed it, skip) and compare `round(adv/upem, 4)` with `font_widths.advances`. Result: no diffs but U+00AD (hb 0, table 0.6 / 0.409) and U+202A..202F (no cmap entry; hb maps to space; table falls back to average). Kalam has format 4 (3,1), (0,3) and format 12 (3,10), Comic Neue only format 4: `_format4` and `_format12` agree on Kalam's BMP (0 differences), so both paths are checked. `hb-shape` is at /opt/homebrew/bin; CI installs only librsvg2-bin/imagemagick, so the hb test skips in CI.

**Malformed input to the reader.** Only a non-TrueType magic and a table past EOF raise ValueError. A truncated directory, a short `head`/`hhea`/`hmtx`/`cmap`, or a missing table raises struct.error or KeyError with no file name; a subtable is read from its offset to the end of `cmap`, not bounded by its own length. Dev tool over vendored fonts: Suggestion only.

**Geometry probe (works).** `git archive` old and new trees into scratch; spy on `spec.balloon` (as `tests/test_widths.py` does) while `spec._lint(spec.load(p))` runs over `specs/*.yaml`; dump text, centre, maxw, size, outline to JSON; then for each wrapped line take its measured box corners and `geometry.clearance`/`inside` against the outline. 273 page layouts: min clearance 5.0 px, same as before, none wider, 51 moved >2 px, max 16.3 px a side. Tail sweep (9 narrow texts x kinds x 5 distances x 72 angles, bezier edge crossings): 0 before and after.

**MEAN comment vs test.** `lettering.MEAN` (0.534, 0.532) matches a mean over *wrapped* lines (6,605 characters; wrapping drops the spaces at breaks). `test_each_fonts_mean_is_its_average_over_the_committed_dialogue` wraps at 10,000, so it counts 6,910 characters and gets 0.527 / 0.526 and passes only on `abs=0.01`. Comic Neue's sample is 183-190 characters.

**Docs claims about emphasis.** Before 0.21 Stage 4 the outline of `*word*` equalled the plain text's. Now it can be wider (up to the count): `I *LIKE* IT` 53.5 vs 48.8 half-width. `docs/spec-format.md` paragraph on `*word*` still said "its outline is the same" at e69ce61.

**Mutants (all killed, 2026-12-13).** Dropping the cap, emphasis scale, italic into `_lines`, the emphasis face, the average fallback. Recipe: scratch copy of src/tests/scripts/fonts/specs/cast/docs/schema/examples, `PYTHONPATH=<copy>/src`, a control run first (5,242 passed in 30 s with `-k "not hb"`).

**Not libm-sensitive.** `measure` is sums and products of table values (IEEE exact; `sum` is compensated), so the `.1f` platform-flip risk in [[comicspec-review-compare-checks]] doesn't arise from it.
