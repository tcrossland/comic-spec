# Plan: improve the tracer by measured iterations   (approved 2026-12-07)

**Status:** in progress — Stage 1 of 6
<!-- The active-plan pointer is the backlog's "Now (this plan)". -->

## Goal
Make `scripts/trace_art.py` trace more kinds of picture well, at the same size or smaller, by changing one thing
at a time and keeping a change only when a bench of pictures says it helped. The stages run from what the tracer
already does (filled outlines of flat inks) to what it can't do yet: graded tone, thin line and faces
([Tracing an artwork](../tracing.md#what-the-tracer-cant-do-yet)).

## How an iteration runs
Every stage after the first is a series of iterations, each the same five steps:

1. **Name one weakness** and the pictures that show it, from the bench's worst scores or from looking at
   `--stages`.
2. **Change one thing**, behind a setting that defaults to the old behaviour.
3. **Run the bench** with the setting off and on.
4. **Keep it** if the pictures it was for improve and no other picture gets worse by more than the noise Stage 1
   measures. A change that helps one style and hurts another becomes that style's setting, not a default.
   Otherwise remove it and record why.
5. **Log it** under Iterations below: the change, the numbers before and after, kept or dropped.

A number never decides alone. Each kept change is also looked at, the trace beside the original at `high` and at
`rough`, because `--score` rewards closeness to the original and a trace can be closer and read worse.

## Out of scope
- Tracing at render time, and any tracer under a copyleft licence ([ADR 0002](../design/0002-traced-artworks.md)
  rejected both).
- A learned vectoriser, or any model weights.
- Vendoring a work that isn't in the public domain. A picture still in copyright may be scored on a developer's
  machine as a test and is never committed, as a scan, a trace or a rendered example.
- How a strip style prints a trace (paper grain, misregistration): the backlog's "More of a traced print's style".
- New artworks for their own sake. A picture joins the vendored set only when a stage needs it as a fixture and
  it is in the public domain.

---

## Stage 1 — A bench and a baseline   [current]
The loop needs a fixed set of pictures, one command that scores them all, and a known noise floor.

- [x] Read artwork entries from a file as well as from `ARTWORKS` (`--config entries.toml`), so a test picture
  needs no edit to the script — files: `scripts/trace_art.py`, `tests/test_trace.py`, `docs/tracing.md`
- [x] Choose the bench: the sixteen vendored artworks, plus test pictures chosen to stress one thing each (graded
  sky, brushwork, dots, straight edges and circles, crowds of small figures, dark tonal range). Their entries
  live in a config file outside the tracked tree; record here only how many there are and what each stresses.
  Chosen 2026-12-07: 24 pictures, the sixteen and eight more, one each for a graded sky, brushwork all over,
  dots, straight edges and circles, crowds of small figures, a dark tonal range, a smooth face on a dark ground,
  and a portrait photograph in low light. Fourteen further pictures are held out, for checking a change or a
  threshold on pictures it wasn't fitted to. The eight's styles and palettes are as `--style` and `--palette 12`
  gave them, not yet reviewed by eye
- [x] `--bench`: trace every entry given, and for each level print bytes of JSON, bytes gzipped, `colour`,
  `structure` and seconds; `--bench -o FILE` writes the table as CSV — files: `scripts/trace_art.py`. The
  24 pictures' 96 traces took 603 s on 2026-12-07 (ImageMagick 7.1.2-36, macOS), none left out
- [ ] Rectify each original once and reuse it across `quantise`, `key`, `measured` and `reference`: a bench of
  thirty pictures runs ImageMagick on each original five times as the stages stand
- [ ] A draft scale for the loop: trace at a fraction of each working width, with the settings counted in pixels
  (`median`, `mode`, `key_window`, `tolerance`, the least areas) scaled with it. Bench the vendored sixteen at
  full size and at the draft's, and keep the draft only for the changes whose ranking it preserves; a kept change
  is always confirmed at full size
- [ ] Measure the noise: the bench twice on one machine (it should be nil), and the vendored sixteen on the second
  ImageMagick build the weekly check uses. The larger difference is the bar a change must clear
- [ ] Test the score against the eye: take pairs of traces where one plainly reads better (two levels of one
  artwork; a setting the guide records as a mistake against its fix) and check `structure` ranks each pair the
  same way. Where it doesn't, try the comparison at a lower resolution or on edges only, and record what was kept
- [ ] One headline number per picture: `structure` at a fixed size, found with `--budget`, so a change that saves
  bytes and a change that adds detail are judged on one scale
- [ ] Commit the baseline table for the vendored sixteen — files: `docs/tracing.md` or a CSV beside the script
- Acceptance: one command benches every entry and finishes in a time worth waiting for (record it); a second run
  gives the same table; the noise bar and the headline number are written under Decisions.

## Stage 2 — Smaller paths, the same picture   [not started]
Changes that should leave the pixels alone, judged by bytes at an unchanged score.

- [ ] Straight runs as `l`, `h` and `v`: `path_data` writes every segment as a cubic, six numbers where a line
  takes two, and writes a tiny loop as degenerate cubics
- [ ] Smooth joins as `s` where a segment's first control point mirrors the last one's second
- [ ] Count what each saves gzipped as well as raw, since the files are gzipped and the page budget is on the JSON
- [ ] Decide whether the 300 KB cap should be raised in detail, not lowered in bytes: spend the saving on `high`
- Acceptance: bytes fall on every benched picture; `colour` and `structure` move by less than the noise bar; the
  renderer draws old and new traces alike (`tests/test_art.py`).

## Stage 3 — Better inks and settings   [not started]
The quantise stage decides most of the colour score. Iterate on how inks are chosen and mapped.

- [ ] Map pixels to inks in a perceptual space, not sRGB, and bench it
- [ ] Score a palette: `--palette N` to report the `colour` each N would give, so the number of inks is chosen
  against a curve, not guessed
- [ ] `--tune SETTING`: try a setting's values either side of the entry's (`median`, `mode`, `key_threshold`,
  `key_window`) and print the score and size of each. It suggests; the entry is edited by hand
- [ ] Check the `--style` thresholds on the bench's test pictures, which they were not set from: record how many
  it calls right, move a threshold only with the before and after for all pictures, and add a style if a group of
  pictures needs settings no style has
- [ ] Re-derive each style's settings from the bench: where `--tune` moves most pictures of a style the same way,
  move the style
- Acceptance: the headline number improves on at least the pictures each change was for, none worse beyond the
  bar; `--style`'s record on pictures it wasn't fitted to is written in the guide.

## Stage 4 — Graded tone   [not started]
The backlog's "Fitted gradients for graded tone". A second tracer for a layer: a shape with a linear gradient
where the tone grades evenly, in place of bands.

- [ ] Find graded regions: neighbouring inks whose boundary follows the tone's contour, not an edge in the picture
- [ ] Fit one linear gradient to the region and write it as a layer the renderer draws (`art.laid`, a
  `<linearGradient>` in plain SVG) — files: `scripts/trace_art.py`, `src/comicspec/art.py`, `schema/` if a key
  changes
- [ ] Decide how palette styles and `colours` re-ink a graded layer
- Acceptance: on the bench's graded pictures the bands are gone at `high` for fewer bytes than the banded trace;
  flat pictures are byte-identical with the setting off.

## Stage 5 — Thin line   [not started]
The backlog's "Centreline tracing for line art". A third tracer: a thin stroke as one stroked path along its
middle, half the edges of a filled outline.

- [ ] Thin the key mask to a skeleton and fit curves to its branches, with a width for each
- [ ] Choose per stroke between centreline and outline: a line that swells stays an outline
- [ ] Draw stroked layers in the renderer, and decide what `layers` and `colours` mean for them
- Acceptance: on the bench's line pictures, lettering, hatching and lattices survive one level lower than they do
  now, at no more bytes.

## Stage 6 — Detail where it matters   [not started]
The backlog's "Tracing photographs", widened: any picture where one region deserves finer settings than the rest.

- [ ] Boxes in an entry with their own `tolerance` and `min_area`, as `only` has boxes for an ink
- [ ] A score weighted by the same boxes, so the bench sees a face improve
- [ ] Denoise before a dark photograph is lifted, as its own rectify setting
- Acceptance: on the bench's portraits the boxed region scores better at the same total size.

---

## Iterations
<!-- One line per iteration: date, stage, the change, headline before → after on the pictures it was for,
     the worst regression elsewhere, kept or dropped. -->

## Deviations
- 2026-12-07 — Stage 1: the CSV that `--bench -o` writes leaves the seconds out, so a second run writes the same
  file; they are printed only.
- 2026-12-07 — Stage 1: `--originals DIR` was added with `--bench`. Without a folder that keeps originals a bench
  downloads every one on each run, and an unpublished original could only be given to one artwork with `--source`.

## Decisions
- 2026-12-07 — `--score` reports `colour` (root mean square difference in Lab) and `structure` (DSSIM) — because
  of five metrics tried on committed traces these ranked `low`, `medium` and `high` in order and the perceptual
  hash did not. With `rough` included, `colour` no longer ranks pop-mona's levels; Stage 1 tests the score
  further.
- 2026-12-07 — a style or a suggestion never changes an entry by itself — because a trace must be reproducible
  from its entry.

## Corrections
