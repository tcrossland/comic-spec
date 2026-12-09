# Plan: improve the tracer by measured iterations   (approved 2026-12-07)

**Status:** done — all 8 stages, 2026-12-08
<!-- The active-plan pointer is the backlog's "Now (this plan)". -->

## Goal
Make `scripts/trace_art.py` trace more kinds of picture well, at the same size or smaller, by changing one thing
at a time and keeping a change only when a bench of pictures says it helped. The stages run from what the tracer
already does (filled outlines of flat inks) to what it can't do yet: graded tone, thin line and faces
([Tracing an artwork](../../tracing.md#what-the-tracer-cant-do-yet)).

## How an iteration runs
Every stage after the first is a series of iterations, each the same five steps:

1. **Name one weakness** and the pictures that show it, from the bench's worst scores or from looking at
   `--stages`.
2. **Change one thing**, behind a setting that defaults to the old behaviour.
3. **Run the bench** with the setting off and on.
4. **Keep it** if the pictures it was for improve and no other picture gets worse by more than the noise Stage 1
   measures. A change that helps one style and hurts another becomes that style's setting, not a default.
   Otherwise remove it and record why.
5. **Log it** under Iterations below: the change, the numbers before and after, kept or dropped. A change that
   moves the bench's time by more than a tenth adds a row under Timings.

A number never decides alone. Each kept change is also looked at, the trace beside the original at `high` and at
`rough`, because `--score` rewards closeness to the original and a trace can be closer and read worse.

## Out of scope
- Tracing at render time, and any tracer under a copyleft licence ([ADR 0002](../../design/0002-traced-artworks.md)
  rejected both).
- A learned vectoriser, or any model weights.
- Vendoring a work that isn't in the public domain. A picture still in copyright may be scored on a developer's
  machine as a test and is never committed, as a scan, a trace or a rendered example.
- How a strip style prints a trace (paper grain, misregistration): the backlog's "More of a traced print's style".
- New artworks for their own sake. A picture joins the vendored set only when a stage needs it as a fixture and
  it is in the public domain.

---

## Stage 1 — A bench and a baseline   [done 2026-12-07]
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
- [x] ~~Rectify each original once and reuse it across `quantise`, `key`, `measured` and `reference`~~ Replaced
  by `--jobs N`, which benches N artworks at once: the profile under Timings showed rectifying costs under a
  second a picture, and that nothing in the bench used more than one core — files: `scripts/trace_art.py`,
  `tests/test_trace.py`, `docs/tracing.md`
- [x] A draft scale for the loop: trace at a fraction of each working width, with the settings counted in pixels
  (`median`, `mode`, `key_window`, `tolerance`, the least areas) scaled with it. Bench the vendored sixteen at
  full size and at the draft's, and keep the draft only for the changes whose ranking it preserves; a kept change
  is always confirmed at full size. Built as `--draft F`; what it preserves is under Decisions — files:
  `scripts/trace_art.py`, `tests/test_trace.py`, `docs/tracing.md`
- [x] Measure the noise: the bench twice on one machine (it should be nil), and the vendored sixteen on the second
  ImageMagick build the weekly check uses. The larger difference is the bar a change must clear. Nil on one
  machine; the bar between builds is under Decisions
- [x] Test the score against the eye: take pairs of traces where one plainly reads better (two levels of one
  artwork; a setting the guide records as a mistake against its fix) and check `structure` ranks each pair the
  same way. Where it doesn't, try the comparison at a lower resolution or on edges only, and record what was kept.
  Done 2026-12-07: the levels rank in order for all sixteen; of thirteen mistakes rebuilt, `structure` ranks the
  fix nearer in seven or eight. Nothing tried does better, so the score stays as it is and its limits are under
  Decisions
- [x] One headline number per picture: `structure` at a fixed size, found with `--budget`, so a change that saves
  bytes and a change that adds detail are judged on one scale. Built as `--bench --budget KB`, which adds a `fit`
  row to each artwork; the size is under Decisions — files: `scripts/trace_art.py`, `tests/test_trace.py`,
  `docs/tracing.md`
- [x] Commit the baseline table for the vendored sixteen — files: `docs/tracing.md` or a CSV beside the script.
  It is `scripts/trace_art.baseline.csv`, each artwork's four levels and its fit at 200 KB, written in 268 s; a
  test fails when a level's bytes there aren't its committed file's
- Acceptance: one command benches every entry and finishes in a time worth waiting for (record it); a second run
  gives the same table; the noise bar and the headline number are written under Decisions.

## Stage 2 — Smaller paths, the same picture   [done 2026-12-07]
Changes that should leave the pixels alone, judged by bytes at an unchanged score.

- [x] Straight runs as `l`, `h` and `v`: `path_data` writes every segment as a cubic, six numbers where a line
  takes two, and writes a tiny loop as degenerate cubics
- [x] ~~Smooth joins as `s` where a segment's first control point mirrors the last one's second~~ Measured and
  left out: see Iterations
- [x] Count what each saves gzipped as well as raw, since the files are gzipped and the page budget is on the JSON
- [x] Decide whether the 300 KB cap should be raised in detail, not lowered in bytes: spend the saving on `high`
  (decided: not in this stage, see Decisions)
- Acceptance: bytes fall on every benched picture; `colour` and `structure` move by less than the noise bar; the
  renderer draws old and new traces alike (`tests/test_art.py`).

## Stage 3 — Better inks and settings   [done 2026-12-07]
The quantise stage decides most of the colour score. Iterate on how inks are chosen and mapped.

- [x] Map pixels to inks in a perceptual space, not sRGB, and bench it (kept as a setting, `space: Oklab`; see
  Iterations)
- [x] Score a palette: `--palette N` to report the `colour` each N would give, so the number of inks is chosen
  against a curve, not guessed
- [x] `--tune SETTING`: try a setting's values either side of the entry's (`median`, `mode`, `key_threshold`,
  `key_window`) and print the score and size of each. It suggests; the entry is edited by hand
- [x] Check the `--style` thresholds on the bench's test pictures, which they were not set from: record how many
  it calls right, move a threshold only with the before and after for all pictures, and add a style if a group of
  pictures needs settings no style has
- [x] Review by eye the eight test pictures' styles and palettes, which Stage 1 took as `--style` and
  `--palette 12` gave them: the steps below are judged on them (the styles stand; the palettes and the line
  don't: Iterations)
- [x] A survey that keeps a picture's accents (`--palette N --accents`; Iterations). `--palette N` asks ImageMagick for the N colours that cover the
  most pixels, so a ground that grades takes most of them and a small saturated shape gets none: a red disc is
  traced brown, a blue sky grey. Weigh a colour by how far it is from the inks already chosen as well as by its
  area, behind a setting, and judge it by eye first: `colour` can't see the fault (Iterations)
- [x] Measure what the settings are now guessed from, and suggest them as `--tune` does: grain (for `median`),
  the line's width (for `key_window` and `key_width`), haze (for `levelled`), the original's resolution against
  the frame. A measure is kept only if its suggestion is within one step of the value `--tune` picks, at full
  size, on most of the bench; one that isn't is dropped and logged. None was kept (Iterations): `median`
  follows the `line` measure the styles already rest on, `--tune` can't judge the line's settings and now says
  so, a picture's darkest and lightest tones don't give its `levelled`, and no benched original is narrower
  than its working width
- [x] Re-derive each style's settings that aren't levels (`median`, `mode`, `space`, and whether it draws a
  line): where `--tune` moves most pictures of a style the same way, move the style, and where a measure above
  predicts a setting, the style stops holding it. A style is judged at full size (the half-size run had two
  the wrong way round: Iterations). The level blocks wait for Stage 4's byte budgets, so nothing is set twice.
  Known cases:
  - `painting`'s `colour` on smooth paintings doesn't improve from `rough` to `high`, and `woodcut`'s settings
    beat it by up to 1.1 at equal bytes. Separate the line from the smoothing, then fix the one that costs
  - `space: Oklab` for `painting` and `impasto`, which it helped, and not for the prints, which it hurt
  - `young-woman`'s `median` 5 → 7 (a tie on `structure` at a 60 KB fit, `high` 58 KB against 70 KB), once
    `rough`, `low` and `medium` have been scored and looked at with it
- [x] A score that sees a small saturated shape (`accents`; Iterations), or a note beside `colour` that it doesn't: the mean over the
  frame prefers twelve inks spent on the ground to six spent on the shapes a person names first
- [x] Decide how a picture whose texture is removed on purpose is scored (as every other, and read against itself: Decisions). The headline's worst are brushwork and
  dots (`structure` 0.33 to 0.36) and no stage aims at them: score an `impasto` against its smoothed original,
  or say here that the mean isn't expected to move on them
- [x] Review: the code review on Stage 2's and this stage's branches, one diff since the second holds the first
  (2026-12-07: no Critical; two Warnings on unchecked settings, and two more on its re-run, all fixed)
- [x] Merge, before Stage 4 starts (2026-12-07, with Stage 2's branch inside it)
- Acceptance: the headline number improves on at least the pictures each change was for, none worse beyond the
  bar; `--style`'s record on pictures it wasn't fitted to is written in the guide.

## Stage 4 — The shape of the settings   [done 2026-12-08]
Changes to where a setting lives, not to what a trace looks like. Each step but the byte budgets leaves every
committed trace byte-identical, and a difference that can't be avoided is explained in Iterations.

- [x] Keep the capture apart from the kind (a `Capture` record in an entry; Iterations): scan or photograph owns `corners`, `levelled` and `saturation`,
  whatever the picture is
- [x] Denoising before a dark photograph is lifted is a capture setting too (`denoise`; Iterations), added here behind its own setting
  and benched on the portraits
- [x] Split a style in two (`KINDS`, `entry`, `--kind`, `--as`; Iterations). A style now says both what the original is and how its trace looks, so an oil
  painting can't be traced as a flat poster. An entry gets a **kind** (what is in the pixels) and a
  **treatment** (how the trace looks; faithful, the default, is what the kind implies). Both are presets laid in
  one order: defaults, capture, kind, treatment, the entry's own, the level's
  - The kinds are today's four (`print`, `woodcut`, `painting`, `impasto`). Another (engraving, drawing) is
    added only when a benched picture needs settings none of them has
  - The one treatment built here is **as another kind**: that kind's quantise and line settings with this
    picture's capture settings, so an oil painting is traced as a woodcut. The others are Stage 8
- [x] Take the kind from the entry or the command line (Iterations), with `--style`'s measures as the fallback and its
  `a close call` as how sure it is. A kind is written into the entry before it is used, as a suggestion is now,
  so a trace stays reproducible
- [x] Sizes relative to the working width (`sizes`; Iterations; the frame was the first idea), not in pixels of a working width (`median`, `mode`, `key_window`, the least
  areas), so `drafted` rescales nothing. A draft still can't judge a small window, since a window of 3 pixels
  has no half: the Decision that `median` and `mode` are tuned at full size stands
- [x] Levels as byte budgets (`BUDGETS`, `--levels`; Iterations, Deviations), the one step here that changes traces. An entry says what each level may weigh and
  `within` finds its coarseness, in place of four blocks of hand-set tolerances; this is where Stage 2's saving
  is spent on `high`
  - A stopping rule as well as a ceiling: a level stops short of its budget once a finer trace improves
    `structure` by less than the bar, so a simple picture doesn't spend bytes for nothing
  - A busy picture that can't meet a budget is reported with the size its coarsest trace has, as `--budget` does
    now, and its entry says what to give up
  - The coarseness found is written beside the entry (or into the baseline), so a retrace doesn't search again:
    four searches a picture is about four times the bench's fitting time (Timings)
- Acceptance: every committed trace is byte-identical after each step but the last; after the last, each level is
  within its budget, `high` is no worse on any vendored artwork, and an entry holds no level block of its own
  unless it says why.

## Stage 5 — Graded tone   [done 2026-12-08]
The backlog's "Fitted gradients for graded tone". A second tracer for a layer: a shape with a linear gradient
where the tone grades evenly, in place of bands.

- [x] First, layers as a list (`OVERS`; Iterations). `pixels` and `layers` know three kinds of layer (blocks, line, flecks), all filled
  outlines. Make each layer an extractor, a mask and how it is traced, so a graded layer here and a stroked one in
  Stage 6 are added to a list and not written into both functions. Traces are byte-identical after it
- [x] A format version in a trace's file (`art.READS`; Iterations), which has none now (`width`, `height`, `layers`): this stage and the
  next both change what a file holds, and `art.traced` should refuse a file newer than it reads by saying so
- [x] Decide how palette styles and `colours` re-ink a graded layer (Decisions, 2026-12-08), before the file's shape is fixed. A
  gradient's stops name inks and hold no colours of their own, or neither can reach them
- [x] Find graded regions (`soft_regions`; Iterations): neighbouring inks whose boundary follows the tone's contour, not an edge in the picture
- [x] Fit one linear gradient to the region (`fitted_grade`; Iterations) and write it as a layer the renderer draws (`art.laid`, a
  `<linearGradient>` in plain SVG) — files: `scripts/trace_art.py`, `src/comicspec/art.py`, `schema/` if a key
  changes
- Acceptance (changed 2026-12-08; Deviations): on the bench's graded prints the bands are gone at `high` by eye,
  the trace no more than 5% heavier than the banded one and `structure` no worse beyond the bar; flat pictures
  are byte-identical with the setting off.

## Stage 6 — Thin line   [done 2026-12-08]
The backlog's "Centreline tracing for line art". A third tracer: a thin stroke as one stroked path along its
middle, half the edges of a filled outline.

- [x] First, a score for line (`kept` and `stray`; Iterations): how much of the original's line mask a trace's line covers, and how much of the
  trace's line isn't in the original. `structure` over the whole frame barely sees a lattice lost
- [x] Thin the key mask to a skeleton and follow its strokes through their crossings, with a width for each
  (`thinned`, `branches`, `followed`, `strokes`; Iterations). No curve is fitted: a stroke taken is straight
- [x] Choose per stroke between a lens and an outline (`key_stroke`; Iterations): a stroke that bends, swells,
  or holds other line together stays an outline
- [x] ~~Draw stroked layers in the renderer~~ Not needed (Deviations): a lens is a filled subpath in the `line`
  layer, so the file and the renderer are as they were
- Acceptance (changed 2026-12-08; Deviations): with `key_stroke` set, each level of a bench line picture keeps
  more of its line than it does outlined; lettering and hatching are looked at at `rough`; traces are
  byte-identical with the setting off.

## Stage 7 — Detail where it matters   [done 2026-12-08]
The backlog's "Tracing photographs", widened: any picture where one region deserves finer settings than the rest.

- [x] First, a score over an entry's boxes (`focus`, `focus_score`; Iterations), so the bench sees a face
  improve. The boxes change no trace
- [x] Trace the boxes finer: one number, `focus_detail`, how many times finer than the rest (Deviations), as
  `only` has boxes for an ink. Boxes given by a person, and no weight map: one measured for a face needs a
  detector, which is a model's weights (Out of scope). A trial first, with numbers and faces side by side
  (Iterations). Set on no vendored artwork
- [x] A face already traced as fine as its pixels allow: `focus_detail` gives it nothing (`young-woman`,
  `madame-x` at 200 KB), since what it lacks is in how the picture is mapped to inks. A trial first, with
  numbers and faces side by side, of two candidates: the smoothing (`median`, `mode`) smaller inside the boxes,
  and inks surveyed from the boxes and kept to them, as `only` keeps a block to its boxes. Built as a survey,
  `--palette N --focus`, that suggests the inks and changes no trace (Iterations)
- Acceptance: on the bench's portraits the boxed region scores better at the same total size. Met as tried, not
  as vendored: at 200 KB each of the four has a way to a better face (`mona-lisa` and `mada-primavesi` with
  `focus_detail` 3, 0.1464 to 0.1435 and 0.2243 to 0.1955; `young-woman` and `madame-x` with three inks from
  `--palette 3 --focus`, 0.1252 to 0.0939 and 0.0737 to 0.0601). Vendored after the stage closed, on
  2026-12-08 (Iterations): the four entries set `focus_detail`, three have the inks, and all four are traced
  again; four more artworks then took a focus of their own.

## Stage 8 — Treatments   [done 2026-12-08]
Traces that depart from the original on purpose. The score can't judge these (it rewards closeness), so each is
judged by eye in a strip that uses it, and one is built only when a strip asks for it. After Stages 5 and 6,
because tonal wants gradients and the line treatments want centrelines.

- [x] A treatment is a preset on three axes, not a code path each: **inks** (how many, and from the picture, a
  ramp or a named palette), **line** (none, with the fills, alone) and **edge** (curved or straight, how smooth).
  An entry may set an axis itself without a new name
  - [x] Met on the spec's side, not the tracer's (2026-12-08, Deviations): the axes are keys a `painting` or
    `greatwave` sets, with no named presets. Inks: `inks`, `ramp`, `colours`. Line: `layers`, `wash`, and `cut`
    leaves it out. Edge: `cut`
- [x] Traced, since each needs its own quantise or fit: **poster** (few inks, no line, smooth); **line and wash**
  (the line over three or four lightened tints); **tonal** (quantised on lightness alone, the steps mapped to a
  ramp: sepia, grisaille, blueprint); **silhouette** (one threshold, the largest shapes, no line); **cut paper**
  (poster's inks, `fit` kept to straight lines)
  - [x] None was traced (2026-12-08, Deviations): all five are drawn from the faithful trace, below
- [x] Drawn from the faithful trace, with no files of their own: **line only** (`layers`), **inverted** and **a
  given palette** of the same ink count (`colours`, `palette`). Check each reads well before giving it a name in
  the spec
  - [x] Looked at on 2026-12-08 (Iterations). **Tonal** joins this list and leaves the traced one: a ramp laid
    on the faithful trace's inks reads well, so it is built as `ramp` (`sepia`, `grisaille`, `blueprint`) on
    `painting` and `greatwave`, and shown in the strip *Filtro*
  - [x] Line only and inverted get no name (2026-12-08, Deviations): `layers: [line]` draws the first, and no
    strip has asked for the second
  - [x] **Silhouette** joins this list too (2026-12-08, Iterations): two tones laid on the faithful trace's
    inks read on most of the works, so it is `ramp: silhouette`, shown in the strip *Siluetas*
  - [x] **Poster** joins this list (2026-12-08, Iterations): the faithful trace's inks grouped by colour read
    as a poster at six, four and two inks, so it is `inks`, a number, shown in the strip *Recortes*
  - [x] **Line and wash** joins this list (2026-12-08, Iterations): the fills lightened towards the paper under
    the line read on a print, so it is `wash`, a number from 0 to 1, shown in the strip *Gotera*
  - [x] **Cut paper** joins this list (2026-12-08, Deviations): each outline of the faithful trace fitted with
    straight edges reads as cut paper, so it is `cut`, a number from 0 to 1, shown in the strip
    *Menos polígonos*
  - [x] Shown on the site, not on the sheet (2026-12-08, Iterations): each traced artwork has a page of its
    own with its levels, and the great wave's, the Mona Lisa's and the pop print's carry the re-inkings. The
    *Traced Artworks* sheet is one panel a work, each opening its page
- [x] The spec's side: how a `painting` asks for a treatment, with its schema, `docs/spec-format.md` and an example
  - [x] `ramp`, `inks`, `wash` and `cut` on `painting` and `greatwave`, each in the schema and the spec format,
    with the strips *Filtro*, *Siluetas*, *Recortes*, *Gotera* and *Menos polígonos* as their examples
- A traced treatment is four more files an artwork: trace one for the artworks a strip uses, not every
  combination. How small a picture is shown is the level's business, not a treatment's.
- Acceptance: each treatment built is in a committed strip, looked at panel by panel, and its files are within
  the page budget.

## Later, not in a stage
Settings a person or the tracer could use, noted on 2026-12-07 and not yet given a stage.

- The size a trace is shown at, so a spec's panel picks the level: a painting hung 100 px wide needs `rough`.
- One dial for abstraction, moving smoothing and least area together.
- A kind from a classifier outside the tracer, passed on the command line. A wrong style cost less than the noise
  on 20 of 22 test pictures, so it buys little; and the tracer ships no model (Out of scope).
- A weight map in place of Stage 7's boxes, if a measure without a model proves good enough to draw one.
- A **halftone** treatment: tone steps as dots, drawn as an SVG `<pattern>` fill and not a path a dot. The one
  treatment that changes what a trace's file holds.
- A palette from one of four places: the entry's own, surveyed to N inks, a named one, one given.
- `Artwork` as a record per stage, each stage's result kept by a hash of what it read. Worth it only with the
  rectified picture kept too, and decoding and rectifying are a few percent of a trace (Timings).

---

## Timings
Measured on one eight-core laptop (four fast cores), macOS, ImageMagick 7.1.2-36 from Homebrew (no OpenMP),
Python 3.15. Seconds are wall-clock; compare rows only at the same `--jobs`.

### The whole bench

| Date | Bench | `--jobs` | Wall | Sorting pixels | Tracing and scoring levels | Note |
|---|---|---|---|---|---|---|
| 2026-12-07 | 24 pictures, 96 traces | 1 | 603 s | 233 s | 370 s | the baseline |
| 2026-12-07 | 25 pictures, 100 traces | 1 | 634 s | | | 603 s and the 25th picture's 31 s, run apart |
| 2026-12-07 | 25 pictures, 100 traces | 4 | 189 s | 267 s | 446 s | the same table as one job |
| 2026-12-07 | 25 pictures, 100 traces | 8 | 149 s | 363 s | 632 s | the same table as one job |
| 2026-12-07 | the vendored 16, 64 traces | 8 | 97 s | | | full size |
| 2026-12-07 | the vendored 16, 64 traces | 8 | 39 s | | | `--draft 0.5` |
| 2026-12-07 | the vendored 16, 64 traces | 8 | 29 s | | | `--draft 0.25` |
| 2026-12-07 | 25 pictures, 125 traces | 8 | 422 s | | | `--budget 200`: the fits alone sum to 1,704 s over the workers |
| 2026-12-07 | 25 pictures, 125 traces | 8 | 168 s | | | `--budget 200 --draft 0.5` |
| 2026-12-07 | the vendored 16, 80 traces | 8 | 268 s | | | `--budget 200`: the committed baseline |
| 2026-12-07 | the vendored 16, 80 traces | 8 | 274 s | | | the same, with Stage 2's path writer |
| 2026-12-07 | the vendored 16, 64 traces | 4 | 301 s | | | full size, in the Ubuntu 26.04 container below |
| 2026-12-07 | the vendored 16, 64 traces | 4 | 60 s | | | `--draft 0.5`, in the same container |

The two stage columns are sums over the workers, so with more jobs than fast cores they grow while the wall
time falls.

### One picture's ImageMagick calls, 2026-12-07

| Picture | Decode | Rectify | Map to inks | Key (line, spray) | Reference | All sorting |
|---|---|---|---|---|---|---|
| `great-wave` | 0.1 s | 0.1 s | 2 × 2.2 s | 2 × 14.4 s | 0.2 s | 33.8 s |
| `mada-primavesi` | 0.1 s | 0.6 s | 5.1 s | 10.9 s | 0.7 s | 16.3 s |
| a test picture, straight edges and circles | 0.1 s | 0.1 s | 2.3 s | 15.0 s | 0.3 s | 17.6 s |
| a held-out picture, 30 MB original | 0.9 s | 0.4 s | 3.3 s | 17.6 s | 0.9 s | 21.2 s |

Decode and rectify were timed alone; the other columns are the calls a bench makes, each of which rectifies
again. The key stage's neighbourhood median (`key_window` of 25 to 31 at a `key_width` of 1,600) is two thirds or
more of the sorting, and `great-wave` pays it twice, once for the line and once for the spray. The draft scale
is aimed at that, and at the levels' 370 s of curve fitting, drawing and comparing.

## Iterations
<!-- One line per iteration: date, stage, the change, headline before → after on the pictures it was for,
     the worst regression elsewhere, kept or dropped. -->

Stage 2's savings were first counted on the 64 committed traces by rewriting their path data, without tracing
again (11,959,723 bytes of JSON, 3,032,833 gzipped at level 9):

| Change, each added to the one above | JSON | Gzipped | Kept |
|---|---|---|---|
| a segment that is exactly a line as `h`, `v` or `l` (134,399 of 859,317 segments) | −10.4% | −4.4% | yes |
| a segment that goes nowhere left out (4,011) | −10.4% | −4.5% | yes |
| a command's letter once for a run | −12.5% | −8.7% | yes |
| a mirrored first control point as `s` (8,239 segments) | −12.7% | −8.5% | no |
| collinear lines merged into one | −12.5% | −8.7% | no |
| the closing line left to `z` | −12.7% | −8.9% | no |

- 2026-12-07 — Stage 2: `path_data` writes exact lines as `h`, `v` and `l`, leaves out a segment that goes
  nowhere, and writes a command's letter once for a run. Bench of the vendored sixteen at `--budget 200`: every
  level row has the same `colour` and `structure` to the last digit printed, at 12.5% fewer bytes over all (5.7%
  to 26.9% a trace) and 8.7% fewer gzipped (5.8% to 23.1%). The headline, `structure` on the `fit` row, falls on
  all sixteen, mean 0.2049 → 0.1995, most on rhinoceros (0.2280 → 0.2132) and least on madame-x (0.0491 →
  0.0490); the fits are 1.1 to 1.4 times finer for the same 200 KB. With the test pictures, twenty-five in all, the
  same holds: no level's score moves, every trace is 5.7% to 26.9% smaller, and the headline's mean falls from
  0.2014 to 0.1971, rising on none. One rendered example's PNG differs, by one step of 255 in one channel. Kept,
  with no setting: the committed baseline is the run with it off.
- 2026-12-07 — Stage 2: `s` for a mirrored control point. An exact mirror is rare after rounding (1% of
  segments), saves 0.25% of the JSON and costs 0.2% gzipped, since it breaks the runs of `c`. Dropped.
- 2026-12-07 — Stage 2: merging collinear lines and leaving the closing line to `z` save 0.2% between them.
  Dropped: not worth the code.
- 2026-12-07 — Stage 3: `--set SETTING=VALUE`, to bench with a setting changed on every picture. Not a change to
  a trace; the means of every iteration after it.
- 2026-12-07 — Stage 3: inks mapped by ImageMagick's `-remap` with the picture and palette taken to Lab, Luv or
  Oklab. Headline at half size, twenty-five pictures, mean 0.1981 → 0.2041, 0.2008, 0.2054; none better beyond
  the bar, 7, 3 and 12 worse; level rows 9%, 4% and 13% larger. Dropped, and not a fair test: that remap isn't a
  nearest-colour search off sRGB. On three artworks it gave 22% to 40% of pixels to another ink than the nearest
  in Lab, and left more Lab error (7.68, 5.29, 12.21) than its sRGB mapping (7.23, 4.49, 11.60), where an exact
  search leaves less (6.49, 4.27, 9.81). (`-quantize SPACE` changes nothing in a remap on this build.)
- 2026-12-07 — Stage 3: inks mapped by an exact nearest-ink search in Lab. Headline at half size 0.1981 → 0.2015,
  five pictures worse beyond the bar, none better, `colour` up 0.04 on the level rows. Dropped: Lab's lightness
  outweighs hue between dark inks, and the palettes were picked under sRGB.
- 2026-12-07 — Stage 3: the same search in Oklab, `space: Oklab`. At full size the headline's mean goes 0.1971 →
  0.1964 and `colour` 5.29 → 5.20. `colour` is better by over 0.2 on five paintings (young-woman 2.42 → 2.21,
  grande-jatte-study 5.65 → 5.35, and three test pictures by 0.23 to 0.36), and `structure` beyond the bar on
  one of those three (0.0980 → 0.0894). Worst elsewhere: takiyasha-centre,
  `structure` 0.2051 → 0.2133 and `colour` 7.46 → 7.71, both beyond the bar, with the other two sheets worse
  within it. Level rows: bytes −0.3% on average, −15% to +17%. Looked at: in dance-class the floor loses its
  stray green patches; in takiyasha-centre the skull's grey shading takes straw and the lilac robe goes
  grey-brown. Kept as a setting with sRGB the default: it helps paintings and hurts that print, so it is for the
  `painting` and `impasto` styles to take when their settings are derived again, not for every entry. No entry
  uses it yet. Sorting a picture takes about half a second longer at half size with it.
- 2026-12-07 — Stage 3: `--palette N` scores its inks and `--palette LO-HI` scores each count (`mapped_colour`:
  the smoothed picture mapped to the inks at the survey's width, against the picture, nothing traced; 8 s for
  thirteen counts of the Great Wave). Not a change to a trace. Checked against traces at half size, `high`, on
  mona-lisa, red-fuji, takiyasha-centre and dance-class with 4, 6, 9, 12 and 16 surveyed inks: the quick score
  and the trace's `colour` rank the palettes alike in 15 of 16 steps (red-fuji from 12 to 16 inks: 2.31 → 2.07
  mapped, 3.45 → 3.56 traced). The gap between the two grows with the inks (mona-lisa 0.0 at 4, 0.26 at 16;
  red-fuji 0.3 at 4, 1.5 at 16), which is the small patches a level drops. Across the sixteen vendored
  artworks, their own palettes' quick scores against their `high` traces': rank correlation 0.86. What the
  curves say of the entries: the Great Wave's nine inks score 5.39 where nine surveyed score 5.26 and the floor
  is 5.18 from eleven; the Mona Lisa's ten hand-picked inks score what sixteen surveyed do (2.69). `structure`
  doesn't follow the count: red-fuji's is best at six inks (0.1435) and worse at sixteen (0.1573).
- 2026-12-07 — Stage 3: `--tune SETTING`, for any setting `--set` takes, with `--budget` to compare the values at
  equal bytes, as the Decisions ask. Not a change to a trace. It prefers a value only when it beats the entry's
  by more than the noise bar in `structure` or `colour` and isn't worse by the bar in the other. First run,
  young-woman's `median` at 1, 3, 5, 7 and 9 fitted to 60 KB, full size, 65 s at five jobs: the entry's 5 stands
  (fit `structure` 0.1470, 0.1441, 0.1441, 0.1453 for 3, 5, 7, 9; 1 can't be fitted). At `high` the lighter
  medians score better by 0.002 and weigh up to 75% more, which is the case for comparing at one size. At half
  size 1 and 3 are one window, as are 5 and 7; the command says so.
- 2026-12-07 — Stage 3: `--style`'s thresholds checked on 22 test pictures they weren't set from, each traced
  under all four styles at `--draft 0.5` with a 200 KB fit (88 traces; `woodcut` couldn't be fitted on 13). The
  suggested style's `structure` was within the bar of the best style's on 20, and the best outright on 14. The
  two misses at full size: one reversed (suggested `print` 0.2612, `painting` 0.2767), one within the bar
  (suggested `painting` 0.1148, `woodcut` 0.1115) with `colour` 1.06 worse. No threshold moved, no style added.
  For the re-derive step: `painting`'s `colour` barely changes from `rough` to `high` on smooth paintings (3.86
  to 3.85 on one) while `woodcut`'s falls (3.06 to 2.38), so its fixed cost is the line or the smoothing, not
  the bytes; and the half-size run had the two misses the wrong way round, so a style is judged at full size.

- 2026-12-07 — Stage 3: the eight test pictures looked at, original beside `high` and `rough` and the line alone
  (`--stages`). Not a change to the tracer. The styles stand: the one `print` among paintings has a clean line,
  the `impasto` reads as the picture. Three faults the scores hadn't shown. The surveyed palettes hold no
  accents: on five of the eight the ground's tones take the inks, and the straight-edges picture's red, blue,
  violet, yellow and green shapes are all traced brown or grey, the graded sky's blue and orange a grey. With six
  of its twelve inks picked by hand from those shapes the same picture reads truer and scores worse at `high`
  (`colour` 4.83 → 5.53, `structure` 0.1078 → 0.1231, 217 KB → 180 KB), so `colour` can't be what chooses a
  palette alone. The `painting` style's line is specks on four of the five paintings that have it, where the
  original has no line to find. And two originals carry their frame or the wall into the trace, which spends
  inks and bytes on it: a capture setting the entries lack. The low-light photograph traces as one dark shape,
  its face gone, as Stage 7 expects; its hand-set eight inks score 4.98 where eight surveyed score 2.63.

- 2026-12-07 — Stage 3: `--palette N --accents`, a survey that chooses its inks from 64 surveyed colours: the
  commonest, then each time the one whose share (to the power 0.5) times its squared distance in Oklab from the
  nearest ink chosen is greatest, with a colour under 0.2% left out. The plain survey is the default, as before.
  Scored as `--palette` scores (the picture mapped to the inks, nothing traced) on the sixteen and the 22 test
  pictures, at each entry's own count: better by over 0.05 on 25, worse on 6, mean 3.670 → 3.545. Worst:
  rhinoceros, three inks, 3.63 → 3.93, and two test pictures crowded with small strokes, + 0.31 and + 0.20. By
  eye on the pictures the review named: the straight-edges picture gets its red, violet and black, the graded
  sky its blue, the dots their blue water and violet dress; four of the first's small coloured discs and the
  second's orange sun are still lost at twelve inks. With the share's power at 0.35 the mean is 3.612, at 0.7
  it is 3.512: 0.5 was kept as the value looked at, and 0.7 not looked at. No entry's palette is changed by
  this, vendored or test: that is the re-derive step's, with the entries' frames and lines.

- 2026-12-07 — Stage 3: a measure of grain for `median`, tried and dropped. The 24 bench pictures were traced
  with `median` 1, 3, 5, 7 and 9, each fitted to 200 KB at full size (120 jobs, 40 min at eight jobs). At equal
  bytes `median` matters little: the entry's own is within the bar of the best `structure` on 22 of 24, and six
  pictures score within the bar at all five. Grain, the middle pixel's change under a median of 3 at the fills'
  width (0.01 to 6.2 of 255), doesn't predict the least `median` a picture needs: a picture of 0.95 needs 7 and
  one of 6.15 is content with 3. Divided by the gap between the palette's inks it does no better. What does
  predict it is the `line` measure `--style` already takes: under 0.01 any `median` does (the Mona Lisa excepted, which
  has no fit at 1), from 0.01 to 0.07 the least is 3 or 5 (`pop-mona` excepted, content with any up to 7), a
  lined print of 0.08 or more needs 7 (six of eight; the other two are content with less), and the woodcut
  needs 3 and nothing else. The styles' own medians (print 7, painting 5, impasto 7, woodcut 3) are
  within the bar of the best on all 24, so no new measure is added for `median`. For the re-derive step:
  `--tune` prefers 7 or 9 to the 5 two Kuniyoshi sheets have, and 9 to the Great Wave's 7. Six paintings worked
  all over, and no print, have no 200 KB trace at `median` 1: their `rough` alone is over 200 KB.
- 2026-12-07 — Stage 3: the styles' settings that aren't levels, re-derived. The line against the smoothing:
  nine smooth paintings (four vendored, five test) traced with and without `line`, and at lighter and heavier
  smoothing, each fitted to 200 KB at full size. Without the line `colour` is better on all nine (0.04 to 1.24,
  over the 0.2 bar on five), `structure` never worse beyond the bar, and the file smaller; a change of `median`
  or `mode` on top is mixed and within the bar. So the cost was the line. The `painting` style keeps its `key_*`
  settings, since a style sets no `line` and they apply only when an entry gives one; the guide now says to
  give one only when `3-key.png` shows it drawing features, by eye, as the `line` measure doesn't separate the
  cases (`mada-primavesi` needs its line at 0.028, a test painting doesn't at 0.020). Five test entries lost
  their line; looked at, one is plainly cleaner without it. `dance-class` is mixed (its line draws the cane, the
  stand and the window's bars, and specks as well) and keeps its line until someone decides. `space`: Oklab
  went into `painting` and `impasto`. Vendored entries, each looked at side by side at every level before its
  retrace: the three Kuniyoshi sheets' `median` 5 → 7 (`high` 373 → 327, 327 → 279 and 194 → 168 KB, `structure`
  within the bar); `young-woman`'s `median` 5 → 7 (`high` 70 → 58 KB) but not Oklab, where `colour` improved
  2.45 → 2.25 and a strand of hair turned the silk's grey, the small-shape blindness the next step is about;
  `grande-jatte-study` to Oklab (`colour` 5.48 → 5.26, `high` 265 → 229 KB). Left alone, as their gains were
  within the bar: `great-wave` (`--tune` leans to `median` 9), `mona-lisa`, `madame-x`, `harvesters`,
  `mada-primavesi`, `wheat-field`. No measure predicted a setting well enough for a style to stop holding it
  (the entries above). `mode` was not tuned on its own. Baseline written again (80 traces of 16 artworks,
  348 s at six jobs).
- 2026-12-07 — Stage 3: `accents`, a third score: `colour`'s Lab RMSE over the hundredth of the original's
  pixels with the most chroma in Oklab (after a 3 × 3 median), in `--score`, `--bench`, its CSV and `--tune`'s
  lines. Three candidates were tried first on pictures mapped to a palette and not traced: `colour` weighted by
  chroma, the error over the most chromatic hundredth, and the mean shift of the worst hundredth of 8 px cells.
  The last two both told a plain survey's palette from an accent survey's where `colour` barely did (11.2
  against 8.3 on `mada-primavesi`, `colour` 3.84 against 3.75); the hundredth was kept as the one that says
  what the step asked for. On traces fitted to 200 KB it held: `mada-primavesi` 10.1 against 8.6 (`colour` 4.50
  against 4.41), the straight-edges picture 8.0 against 5.9 (5.24 against 4.62). On the sunset it went the
  other way, the plain survey 3.3 against the accent survey's 4.4 with `colour` tied, so the test entry's
  accent palette wants another look. It does not see `young-woman`'s strand of hair going grey in Oklab (3.41
  in sRGB, 2.61 in Oklab): the strand is small and not saturated, and the guide says to look. It shares
  `colour`'s bias to a line left out (`pop-mona` 8.5 at `rough`, 15.3 above). No noise bar was measured for it,
  so `--tune`'s verdict doesn't weigh it. Baseline written again with the column (80 traces, 332 s at six jobs).

- 2026-12-07 — Stage 3: `key_window` tuned on the nine lined prints of the bench, seven or eight values each
  fitted to 200 KB at full size (66 jobs, 31 min at eight jobs). A smaller window scores better in `colour` on eight of nine, and in `structure` on seven: the Great
  Wave's 25 → 13 moves `colour` 5.62 → 5.23 and `structure` 0.1336 → 0.1286, a Kuniyoshi sheet's 15 → 7 moves
  `colour` 7.46 → 6.13. Looked at, the smaller window draws a thinner, broken line (the wave's edge a row of
  dots, the sheet's lettering thinned) and the entries' windows stand: this is the bias the Decisions record, a
  stroke a pixel off costing more than no stroke. So `--tune` can't judge a setting of the line; it now says so
  for `key_window`, `key_threshold`, `key_smooth`, `key_width` and `spray_threshold`, and the guide does. Stage
  6's score for line is what would let it.
- 2026-12-07 — Stage 3: two more measures tried and dropped, and one put off. The line's width (of a mask taken
  at a window of 37, the width nine in ten of its pixels' strokes fall under): twice that and one is within a
  step of the hand-set `key_window` on five of seven vendored prints (red-fuji's 11 against 35, where the mask
  takes in dark patches) — not most, and with no score to check it against it waits for Stage 6. Haze: a
  picture's darkest and lightest hundredths don't give its `levelled`. `pop-mona`'s black point is 14 where its
  darkest hundredth is 0.8, `mada-primavesi`'s is 4 where it is 33, and the Great Wave has none at 20: the
  setting says what the print's black should be, which the photograph doesn't hold. Resolution: every benched
  original is wider than its `fills_width` (the least 853 against 800), so there is nothing to test a warning on.
- 2026-12-07 — Stage 4: the capture is a record of its own. `corners`, `levelled` and `saturation` moved from
  `Artwork` into `Capture`, held in an entry's `capture` (`[name.capture]` in an entries file, where one of the
  three written outside it is refused by name). `rectify` reads the region, the frame and the capture; `held`
  and `altered` read and change a setting in whichever record holds it, so `--set saturation=` and `--tune`
  work as before. Checked two ways: every vendored entry resolves to the settings it had (a dump before and
  after, equal), and all 16 artworks traced afresh are byte-identical to the committed files at every level
  (103 s at six jobs). The baseline was not written again: with identical traces and an identical reference it
  can't differ.
- 2026-12-07 — Stage 4: `denoise`, a capture setting: ImageMagick's `-wavelet-denoise` at a threshold in
  percent, applied in `rectify` before the levels are stretched; 0, the default, is none, so no trace changes.
  The picture a trace is scored against leaves it out, or more denoising would always score better. Tuned at
  full size at each artwork's `high`, 0 against 4: the low-light portrait 11.8 → 8.4 KB (`colour` 2.59 → 2.62,
  `structure` 0.0930 → 0.0949), the smooth face on a dark ground 114.6 → 105.5 KB (2.08 → 2.09, 0.0754 →
  0.0762), `young-woman` 58.2 → 50.3 KB (2.45 → 2.44, 0.1442 → 0.1448, `accents` 3.53 → 3.23), `pop-mona` 237.7
  → 196.7 KB (7.79 → 7.41, 0.2681 → 0.2764). Looked at on the portrait: the mapped picture's ragged edges come
  out clean, and the loose hair at its edge goes with them. No entry was changed: a vendored one would be
  traced again, which this stage's last step does, and `pop-mona` (at 2: 215 KB, `colour` 7.59, `structure`
  inside the bar) and `young-woman` are the candidates there.
- 2026-12-07 — Stage 4: a style split into kind and treatment. `STYLES` is `KINDS`, `styled` is `entry(kind,
  treatment, **own)`, an entries file's `style` is `kind`, and `--style` is `--kind`; no alias for the old names.
  Settings are laid defaults, kind, treatment, the entry's own. The capture isn't in that order because no
  preset may set it: it is a record of its own, and a test holds the kinds to that. The one treatment is as
  another kind, which takes the entry's `line` away when that kind is meant without one. All sixteen entries
  are rewritten as the kind that leaves fewest differences (seven prints, six paintings, two impasto, one
  woodcut; `rhinoceros` differs by nothing) and each resolves to the settings it had: every level of all
  sixteen traced byte-identical (103 s at six jobs), so the baseline stands. Seven entries say `space="sRGB"`
  under a kind that maps in Oklab: traced before the kind changed, for step 5 to settle. Level blocks that
  differ stay until then too. For a run, `--kind KIND` and `--as KIND` lay an entry's differences over another
  start (`recast`): an entry is its kind and what it differs by, so a setting it writes that equals its kind's
  follows the new kind. Tried: `madame-x --as woodcut` at `high` is 219 KB against 94 KB, `colour` 1.66 against
  1.81, `structure` 0.0484 against 0.0495, `accents` 2.61 against 4.41; by eye the profile holds without the
  line and the wall breaks into specks. No trace of it kept.
- 2026-12-08 — Stage 4: where a kind comes from. An entry that names none is measured by a run that keeps
  nothing (`--bench`, `--score`, `--stages`, `--tune`, `--palette`, `--order`) and traced as the kind
  suggested, its own settings over that kind's, with a line on stderr saying so and `a close call` when it is
  one. A kept trace (a plain run, `--check`, `--budget -o`) is refused until the entry names its kind, with
  the suggestion in the message when the original is to hand. `--kind KIND` goes over the measures; `--as`
  doesn't, since it says how to draw and not what the picture is. To put the kind under a run's other
  changes, `main` now applies `--kind`, `--as`, `--set` and `--draft` in one place, after the kind is known.
  All sixteen vendored entries name a kind, so nothing of theirs changes: the settings comparison is equal.
- 2026-12-08 — Stage 4: sizes as shares of the working width. A length (`median`, `mode`, `key_smooth`,
  `key_window`, the tolerances) is in thousandths of `fills_width` or `key_width`, a least area in millionths of
  that width squared, and `sizes` is the one place either becomes pixels: a window the nearest odd number, a
  tolerance or an area rounded to a thousandth so 8.333 millionths of 1,200 squared is 12 and not 11.99952.
  Of the width and not the frame, so a kind gives artworks of different shapes the same pixels. `drafted`
  scales the two widths and nothing else. Converted by script from the pixel values, each to the shortest
  number that comes back exactly (windows to two decimals): every entry's pixel sizes at every level equal
  those before, and every level of all sixteen traced byte-identical (105 s at six jobs). What it cost: a
  kind's share is a different count of pixels at another width, so the entries worked at other widths than
  their kind's restate their windows (`pop-mona`, the three Kuniyoshi sheets, `red-fuji`, `sudden-shower`),
  `sudden-shower` has a level block of its own, and `painting` its own level table, its line being found at
  1,600 and not 2,400. Step 5's budgets take the level blocks away again. `coarser` no longer rewrites the
  tolerances: an artwork carries a `coarseness`, applied after the pixels are derived, which keeps a fitted
  trace's arithmetic as it was and is where step 5 can record what `within` finds. `--tune` steps a window in
  pixels and writes each value as its share. The private test entries were converted the same way.
- 2026-12-08 — Stage 4: levels as byte budgets. A level is what it may weigh (`BUDGETS`: 110, 130, 200 and
  280 KB of JSON for `rough` to `high`) and a `coarseness`, which multiplies the artwork's tolerances and
  squares into its least areas; a kind's own sizes are the finest it is drawn at, the old `high`. `--levels`
  finds each (`found_levels`): `high` from 1, coarsened to fit or taken finer (to a quarter) only if the trace
  at the budget beats it by more than the bar; each other level its step from `high` (`STEPS`: 4.2, 2, 1.4) or
  what its budget needs. The block it prints is written into the entry, so a kept trace searches nothing.
  `budgets` in an entry gives a level more: `takiyasha-left`'s `high` has 330 KB, having weighed 327 and
  scoring 0.0136 worse at 280. First the curve: 176 traces of the sixteen at eleven coarsenesses (318 s)
  showed a simple picture's `structure` barely moving (`young-woman` 0.004 over 20 to 195 KB) and a busy one's
  never levelling off, hence a ceiling with a one-way rule for finer and not a stopping rule on every level.
  Three searches (the first 440 s at six jobs). The first, at steps of 6, 2.3 and 1.7 with `rough` at 80 KB,
  emptied the line layer at `rough` on three paintings: 6 squared is 36 times the least area where the old
  tables had 18. The second, at 4.2, 2 and 1.4, changed nothing for the eight pictures whose `rough` the
  budget set and not the step: `harvesters` needed 54 times its sizes and `mona-lisa` 15, and lost the line.
  Measured at their steps, `rough` weighs 68 to 121 KB, so the third raised its budget to 110 KB, and every
  `rough` is at or near its step. Against the baseline before: no `high` worse beyond the bar; `takiyasha-right`
  0.1291 to 0.1051 (168 to 276 KB) and `sudden-shower` 0.1744 to 0.1552 (229 to 279 KB) better beyond it;
  `red-fuji` 261 to 198 KB at +0.0049; `harvesters` 142, 208 and 258 KB below `high` to 109, 129 and 197. By
  eye, all sixteen at four levels and the changed ones beside what was committed: `high` the same or finer,
  `harvesters` at `rough` simpler with its tree and line kept, the Mona Lisa's mouth kept. Layers newly empty
  at a level: `great-wave`'s flecks at `rough`, `takiyasha-centre`'s `deep` at `rough`, `takiyasha-left`'s `sky`
  at `medium`.
- 2026-12-08 — Stage 5: layers as a list. The line and the spray are two entries in `OVERS`, each an `Over`:
  the layer's name, the entry's setting that holds its ink, how its mask is extracted, the sizes it is traced
  at, how it is traced (`filled`, the one way so far) and its `--stages` picture. `Pixels` holds `masks` by
  name in place of `line` and `flecks`, and `pixels`, `layers` and `pictures` loop over the list. The blocks
  stay a loop over the palette: they join the list only if a graded layer has to sit between two of them.
  All sixteen artworks traced afresh at four levels are byte for byte the committed files (105 s at six jobs),
  so the baseline wasn't written again.
- 2026-12-08 — Stage 5: a format version. A file that names no `version` is version 1, so no committed trace,
  hash or baseline row changes, and a flat picture's file stays as it is whatever later steps add: the tracer
  will write `"version": 2` only into a file that holds what version 1 can't say. `art._read` refuses a version
  above `art.READS` by the file's name, and one that isn't a whole number from 1; `Trace` carries it. The
  tracer's `--check` calls a committed file of another version not the same picture's layers (`apart`). `svg`
  draws only text the tracer has just made, so it checks nothing.
- 2026-12-08 — Stage 5: graded regions, found and fitted, behind `grade` (off by default; no vendored artwork
  sets it, so no committed trace changes). A boundary between two inks is soft where the blurred original
  changes across it by less than half the inks' distance; patches are joined when 60% of their shared boundary
  is soft; one least-squares linear gradient is fitted per region, its stops placed on the tone's profile, and
  kept if the region covers `grade` percent of the picture and the gradient's error is within 1.1 times the
  bands'. Two things dropped on the way: stops fixed at the inks' means, which rejected real skies (their
  tone doesn't pass each ink at an even pace), and a mask grown under every darker ink, which cost 47 KB on
  `red-fuji` (the region now grows a few pixels under them). A slack of 1.2 dissolved the Great Wave's
  cloud into its sky; 1.1 keeps it. At `high` with `grade = 5`: `red-fuji` 198,467 to 203,997 bytes (+2.8%),
  `structure` 0.1531 to 0.1514; `sudden-shower` 278,895 to 274,294 (−1.6%), 0.1552 to 0.1540; `great-wave` and
  `young-woman` unchanged, nothing fitting (ratios of 1.17 for the wave's sky and 1.7 to 2.3 for a face, a
  slope and a dark ground, against 1.01 to 1.07 for the two skies). The file is version 2 when it has a graded
  layer, drawn by `art.laid` as a `<linearGradient>` named by a hash of what it draws; `palette.regraded`
  maps its stops and steps them under `noir` and `manga-bw`. Kept. Open: whether `red-fuji` and
  `sudden-shower` turn it on, a by-eye call (on `sudden-shower` a region holding the far shore passes the fit).
- 2026-12-08 — Stage 5: a shape a gradient would lose, and a gradient's tilt. On `sudden-shower` the far
  shore's region (5.5% of the picture, one patch of sky and small patches of shore) passed the fit at 0.998:
  the shore is 7% of it and doesn't move a mean. A per-ink ratio doesn't catch it either (1.10 for the shore's
  ink, and 1.29 for a real sky's narrowest band). Per patch it does: the shore's patches are 1.3 to 1.6 times
  further from the original as the gradient than as their own ink. So a patch over `GRADE_LOST` (1.3) stays a
  band and the rest is fitted again; here the rest is one ink, and the region is dropped. The region is
  judged whole first: judged after, the Great Wave's sky passed with its cloud left out, and half the cloud
  went. For the tilt on `red-fuji`'s top band (3 degrees): a level gradient fits 9% worse (1.094 against
  1.007), so the tilt is the print's and stays. A gradient within 10 degrees of an axis is drawn straight
  only if that fits within 2% (`GRADE_SNAP`), which takes `red-fuji`'s horizon and `sudden-shower`'s water.
  At `high` with `grade = 5`: `red-fuji` 198,467 to 204,901 bytes (+3.2%), `structure` 0.1531 to 0.1516;
  `sudden-shower` 278,895 to 278,448 (−0.2%), 0.1552 to 0.1531, its far shore whole; `great-wave` and
  `young-woman` unchanged. Kept.
- 2026-12-08 — Stage 6: a score for line. Two shares: `kept`, how much of the original's line the trace's
  line covers, and `stray`, how much of the trace's line isn't in the original. The original's line is the
  key block's mask as `pixels` holds it; the trace's is its `line` layer drawn alone at the mask's size; a
  pixel is covered within 1.5 thousandths of the width of the other's line (ImageMagick's `Dilate`), so a
  stroke a pixel off is kept. In `--score`, `--bench` and the baseline, which gains two columns and is
  otherwise the committed one figure for figure (80 traces in 309 s at six jobs). Against the eye, on
  `sudden-shower`, `takiyasha-left` and `great-wave` at four levels: `kept` falls with each level (0.82,
  0.74, 0.63, 0.52; 0.40, 0.25, 0.15, 0.04; 0.84, 0.77, 0.63, 0.23); with every other sub-path dropped it
  roughly halves (0.82 to 0.35, 0.40 to 0.20, 0.84 to 0.51); with the line moved a pixel it moves 0.03 at
  most at `high` and nothing on the Great Wave, and two pixels off a thin stroke is lost, as it should be.
  Kept. What it shows before any centreline is traced: at `high` six artworks keep under 0.6 of their
  line (`red-fuji` 0.18, `takiyasha-left` 0.40, `mona-lisa` 0.45, `takiyasha-centre` 0.55,
  `mada-primavesi` 0.59 and `harvesters` 0.60), and at `rough` seven keep under 0.1, `mada-primavesi`
  none. `madame-x`, whose `high` is 94 KB, keeps 0.90 there and 0.97 in its `fit` row, traced twice as
  fine to fill 200 KB: the line lost at a level is lost to the level's coarseness, not to the mask. Thirteen of the sixteen have a line; `wheat-field`, `grande-jatte-study` and
  `rhinoceros` have no `line` layer and no score. It can't judge the key settings, which take the mask it
  is measured against: `--tune`'s note stands. `red-fuji`'s 0.18 is that case seen from the other side: its
  wide `key_window` takes dark patches into the mask that no level then draws.
- 2026-12-08 — Stage 6: thin strokes as lenses (`key_stroke`). Four trial rounds outside the tracer, then
  built. (1) Every branch of the skeleton as a stroked polyline: `sudden-shower`'s line at `high` 151 KB to
  98 KB at the same `kept`, but lettering broke into sticks and rain became a hairline of one width; dropped.
  (2) Per connected shape, as lenses: lettering safe, saving 9%; dropped. (3) Whole strokes followed through
  crossings, each given the mask pixels nearest it, as lenses kept at every level: rain reads at `rough`.
  (4) Lens width from the stroke's own area: `kept` above the outline's at every level. Built, a 3x look at
  `high` showed what the score didn't: rail and wall drawn as chains of lenses, parted at their joins. Bars and
  triangles for joined ends cut holes where two crossed (one even-odd path). Kept: a line that two or more
  others end on stays an outline, spurs of the thinning not counted. `sudden-shower`, `key_stroke = 8`, line
  bytes and `kept`, outlined to lenses: `rough` 51 KB 0.52 to 83 KB 0.64; `low` 73 KB 0.63 to 96 KB 0.74;
  `medium` 114 KB 0.74 to 126 KB 0.80; `high` 151 KB 0.82 to 146 KB 0.84; `stray` at `rough` 0.22 to 0.13.
  `takiyasha-left`, `key_stroke = 24`: `rough` 5 KB 0.04 to 13 KB 0.09, `high` 121 KB 0.40 to 123 KB 0.42,
  lettering untouched; at 8 its characters became lenses. `great-wave` and `rhinoceros` (its `ink` block read
  as line, in the trial only) have 13 and 9 such strokes. The setting is off for every vendored artwork:
  turning it on means finding that artwork's levels again, since `rough` and `low` grow. Looked at beside
  the outlined trace after it was built: the rain at `rough` and `high`, and `dance-class` at 8, a painting,
  where the score and the eye disagree. Its 70 strokes raise `kept` at every level (`rough` 0.06 to 0.13) and
  read as stray dashes at `rough`: pieces of a soft edge whose other pieces that level drops. The setting is
  for a print's free-standing strokes. `rhinoceros` has no `line` layer, so it is unchanged.
- 2026-12-08 — Stage 6, from the review: two lenses that cross cut a hole in each other, the layer being filled
  even-odd (a 3 by 3 pixel hole where a 2-pixel bar crossed another). Of two strokes that cross or touch the
  longer is now taken and the other stays an outline. `sudden-shower` at 8 takes 1,667 strokes where it took
  1,690, its line bytes and `kept` the same to three figures at every level; `takiyasha-left` at 24 is
  unchanged (323 strokes); `dance-class` at 8 takes 69. Kept. Also found, and written into the guide: a mask
  under 500 pixels wide takes no two-pixel stroke, and a slanted stroke's staircase edge makes its width
  waver, so some are refused.
- 2026-12-08 — Stage 7: a score over the boxes that matter. An entry's `focus` is a list of boxes in the frame;
  `focus_score` takes `colour` and `structure` over them alone, each box a crop of the reference and of the
  drawn trace, several put together by area. In `--score`, `--bench` and the baseline, which gains two columns
  and is otherwise the committed one. Four portraits have a box round the face: `mona-lisa` (140, 75, 240,
  220), `young-woman` (125, 90, 260, 270), `madame-x` (145, 90, 240, 185), `mada-primavesi` (170, 12, 235, 85).
  Against the eye: `focus` `structure` improves level by level on all four (`mona-lisa` 0.1541, 0.1517, 0.1468,
  0.1462; `young-woman` 0.1367, 0.1296, 0.1271, 0.1262; `madame-x` 0.0892, 0.0818, 0.0785, 0.0765;
  `mada-primavesi` 0.2905, 0.2607, 0.2252, 0.2048), and with the face painted over flat at `high` it goes to
  0.2930, 0.2573, 0.2423 and 0.3858 while the whole picture's moves by 0.011, 0.022, 0.005 and 0.005. Kept.
  `focus` `colour` is not a measure of detail: on `mona-lisa` and `madame-x` it is better at `rough` than at
  `high` (3.71% against 4.20%, 2.58% against 2.95%), a smoother face being nearer in colour. What it shows
  before any box is traced finer: the levels differ little over a face (`young-woman` 0.1367 to 0.1262 across
  four levels), so the tolerance may not be what a face is short of. The fitted rows say the same: at 200 KB
  `young-woman` is traced four times as fine as its `high` (195 KB against 58 KB) and its face moves from
  0.1262 to 0.1252; `madame-x`, twice as fine, from 0.0765 to 0.0737. The baseline took 320 s for its 80
  traces at six jobs (309 s before): each portrait's row draws its trace once more.
- 2026-12-08 — Stage 7: the boxes traced finer (`focus_detail`). A run of an edge with a point in a box is
  fitted that many times closer, and a block's patch with a point in one kept from an area that much smaller
  each way. Trial first, patched in memory: five portraits, each fitted to 110 KB and 200 KB at 1, 2 and 3.
  It helped the two traced coarser than their pixels (`mada-primavesi` at 110 KB, `focus` `structure` 0.2779,
  0.2331, 0.2142, a face with no eyes or mouth gaining both; `mona-lisa` at 110 KB 0.1574, 0.1497, 0.1490) and
  did nothing for the three traced as fine as their pixels allow (`young-woman` 0.1252 at every setting, a
  quarter as coarse as its `high`; `madame-x` at 200 KB; the low-light photograph, whose finest trace is 40 KB
  and whose face is one ink). The trial divided the line's least area too, and at 3 `mona-lisa` at 200 KB had
  a dozen specks on the forehead and scored worse (0.1469 against 0.1464). Tried next with the line's and the
  spray's least areas left alone: no speck, and `mona-lisa` scored best of all (0.1482, 0.1450 at 110 KB;
  0.1443, 0.1425 at 200 KB), but at 110 KB it lost the dark strokes of the eyes and mouth the trial's smaller
  line patches had brought back, and read worse: the score prefers the soft face with no mouth. Then a floor:
  in a box the line keeps a patch the level would drop, down to a share of the least area the artwork has at a
  coarseness of 1. At a share of 1, 0.5 and 0.25, `mona-lisa` at 200 KB and 3 scored 0.1435, 0.1441 and 0.1462
  with two marks by the brow (the two the level has at 1), a few more, and a dozen; at 110 KB the floor never
  binds and every share gives the trial's face. Built at 1 (`FOCUS_SPECK`), a rule with nothing to tune:
  `mona-lisa` 0.1574, 0.1497, 0.1490 at 110 KB and 0.1464, 0.1447, 0.1435 at 200 KB; `mada-primavesi` 0.2779,
  0.2331, 0.2142 and 0.2243, 0.1999, 0.1955; `madame-x` 0.0759, 0.0736, 0.0735 and 0.0737, 0.0740, 0.0743;
  `young-woman` 0.1252 to 0.1254 throughout. The whole picture's `structure` moves by 0.0012 at the most. Kept,
  at 1 for every vendored artwork, whose traces are the same bytes. Splitting a run where it
  crosses a box's edge was not tried: nothing outside the boxes showed a cost. What it leaves: a face already
  at its pixels needs its inks or its smoothing chosen inside the box, a different change.
- 2026-12-08 — After Stage 7: a focus for four more. The other eight artworks with something to box were each
  given one for a run and fitted to 200 KB with and without `focus_detail` 3. Four gained by eye and by score
  and now set it: `takiyasha-left` (the witch, 3), `takiyasha-centre` (the warriors' heads, 2: at 3 its `rough`
  lost the skull's teeth), `rhinoceros` (the head, 3) and `harvesters` (the meal, 3). Levels found again, each
  coarser; the whole picture's `structure` at `high` is worse by 0.004 to 0.013. `great-wave`, `sudden-shower`,
  `pop-mona` and `dance-class` are left: the box cost more than it gave, or gave specks. `pop-mona` gained from
  three inks from its face (0.2179 to 0.1960) and hasn't got them.

- 2026-12-08 — After Stage 7: the four portraits' entries take what the trials found. Tried first at each
  portrait's own levels, with and without three inks from the focus and at `focus_detail` 1, 2 and 3, faces
  looked at side by side. `young-woman` (three inks, 2) and `madame-x` (three inks, 3) keep their levels and
  weigh 111 KB and 146 KB at `high`; `mona-lisa` (three inks, 3) went over at `rough`, `low` and `medium`, so
  its levels were found again, 7.68 times as coarse at `rough` from 4.2, the whole picture's `structure` within
  0.001 and its line outside the face thinner (`kept` 0.140 from 0.215 at `low`); `mada-primavesi` (no inks,
  3) has levels a little coarser. Inks turned `mada-primavesi`'s hair grey-brown and are left out. `focus`
  `structure` at `rough`: 0.1541 to 0.1286, 0.1367 to 0.1004, 0.0892 to 0.0659, 0.2905 to 0.2268. The baseline
  is written again, its other twelve artworks' rows unchanged.

- 2026-12-08 — Stage 7: a face already at its pixels. Trial, patched in memory, four portraits fitted to 200 KB.
  The smoothing halved inside the box gained about 0.005 of `focus` `structure` (`young-woman` 0.1252 to
  0.1187) and none at all speckled the forehead: dropped. Inks surveyed from the box, the colours there furthest
  from the entry's own, and kept to it with `only`: `young-woman` 0.0941 with three and 0.0837 with six,
  `madame-x` 0.0603 and 0.0593, `mona-lisa` 0.1242 and 0.1185, and the low-light photograph from 0.0834 to
  0.0456 with six, a face of one flat ink become one with a nose, a cheek and lips. But kept to the box they
  cut its outline into the picture (a dark rectangle round `young-woman`'s head). The same inks free: no edge,
  the face the same (`young-woman` 0.0845 with six), and the whole picture better (`structure` 0.1434 to
  0.0819; the photograph's 0.0928 to 0.0668). So nothing in the trace changes: built as `--palette N --focus`
  (`focus_surveyed`, `further`), which suggests the inks and says what the picture mapped to them would score,
  whole and over the boxes. With the inks it suggests, at 200 KB: `young-woman` 0.0939 and 0.0856, `madame-x`
  0.0601 and 0.0599, `mona-lisa` 0.1241 and 0.1231 (six make its fit 4.65 times as coarse as `high` and lose
  the strokes of the eyes), and `mada-primavesi` worse with every ink, 0.2243 to 0.2380 and 0.2639: it is short
  of bytes, not of inks, and is the one `focus_detail` helps. Each of the four portraits is helped by one of
  the two. No vendored artwork's palette is changed: that is a choice a picture at a time, and means tracing it
  again.

- 2026-12-08 — Stage 8: the treatments that need no files, looked at. `mona-lisa`, `great-wave`, `madame-x`,
  `rhinoceros` and `sudden-shower` at `medium`, each drawn faithful, line only, inverted (each ink's RGB complement)
  and on three ramps, a ramp's tones given to the inks by their rank in lightness. No score: a treatment departs
  from the original on purpose. The ramps read on every picture looked at, the face and the hands of the Mona Lisa
  as clear in sepia as in her own inks: built, as `ramp`. Line only carries the great wave and the sudden shower and
  is scattered marks on the two paintings, whose line is accents (eyes, mouth, fingers): it is a print's treatment,
  and `layers: [line]` already draws it. Inverted reads as a photographic negative: nothing built. By rank and not
  by lightness itself, because nine of Madame X's fourteen inks are darker than 0.4 of the way from black to white,
  and by lightness they would crowd a ramp's dark end. The strip *Filtro* hangs the Mona Lisa on all three ramps at
  `low`; its page is 693 KB with five panels of the one trace, the three ramps adding no trace to it.


## Deviations
- 2026-12-08 — Stage 8: cut paper is drawn, not traced, and the stage's last items close. An earlier look
  replaced each curve with a straight line to its end, which was too close to the faithful trace to read as cut
  paper, and concluded that it needed a fit in the tracer. A fit at drawing time does it: each outline is taken
  as points, six along each curve, and thinned (Douglas and Peucker's fit) to a polygon no further from those points than `cut` times 4% of the
  picture's longer side. Looked at on the great wave, the wheat field, the Mona Lisa, Red Fuji, the sudden
  shower and Madame X at `low` in five inks: 0.25 reads as cut paper and 0.5 as a few large facets on each. A
  line layer cut the same way is splinters (the wave's spray, the shower's rain), so a cut leaves it out. A
  polygon may cross itself at a high cut, which the even-odd fill would show as a sliver: none seen in the
  works looked at. The great wave's paths at `low` are 126 KB as traced, 20 KB at 0.25 and 9 KB at 0.5; under about 0.05 a cut is larger than the trace, a curve being several short edges. With it every treatment the stage listed as traced is
  drawn from the faithful trace, so no artwork has a treatment's files and the page budget is the faithful
  trace's. The three axes are keys in the spec and not presets in the tracer. Line only stays
  `layers: [line]` and inverted is not built: no strip has asked for either.
- 2026-12-08 — Stage 8: line and wash is drawn, not traced. Every layer but `line` is mixed towards the
  trace's lightest ink, its paper, by `wash`. On Hiroshige's *Sudden Shower* at 0.45 the colours are pale and
  at 0.8 the picture is the rain and the bridge in line on tan paper. "Three or four tints" is `inks` beside
  it, not a setting of its own. It is offered on every trace and reads only where the line is a whole layer:
  a painting's few strokes leave it a pale picture.
- 2026-12-08 — Stage 8: poster is drawn, not traced, and the rest were looked at. Eight works were drawn from
  their faithful traces at `low` in each treatment the stage had left. **Poster**: grouping the inks by
  lightness loses the hues (Red Fuji goes grey, the wheat field all green); merging the two inks closest in
  Oklab, again and again, keeps them (the wheat field at four is sky, cypress, wheat and bush), on twelve works
  at six, four, three and two inks. Every ink counts the same: weighting by a block's path length gave much the
  same pictures, and without it the grouping is the same at every level, so a stepped wave doesn't change
  colour. The group's mean reads better than its largest ink, which gave Madame X a blue ground. **Inverted**
  reads as a negative on every work, and is not built: no strip has asked. **Line and wash** and **line only**
  read on the prints, which have a whole line layer (the wave, Hiroshige, the triptych), and not on the
  paintings, whose line layer is a few strokes. **Cut paper** is the one that needs the tracer: a curve
  replaced by a straight line to its end changes almost nothing, the paths being many short segments, so it
  wants a straight-line fit of its own.
- 2026-12-08 — Stage 8: silhouette is drawn, not traced. Fourteen works were drawn in two tones from their
  faithful traces at `rough`, split three ways: at a lightness of 0.3, at 0.45, and at the middle ink by rank. No
  one lightness serves every picture (Red Fuji is blank at 0.3, the Klimt nearly so at 0.45); the split by rank
  reads on the wave, the rhinoceros, Madame X, the Mona Lisa, the Vermeer, the wheat field, the triptych's centre
  sheet and the pop print, and comes out muddy on the Klimt and the Hiroshige. It is a threshold print, not the
  stage's "largest shapes": small shapes stay, and the page carries the faithful trace's path data. A trace of
  its own would merge the shapes of one tone; worth it only if a strip needs a silhouette smaller than the
  faithful trace. A graded layer is drawn flat, in the tone of its stops' mean lightness.
- 2026-12-08 — Stage 8: the comparisons moved from the sheet to a page an artwork. `scripts/site_pages.py`
  writes sixteen artwork pages (each trace at four levels, its longer side shown at 640 px), a gallery page lays a
  link over each panel that shows only an artwork, and the sheet went from thirty panels to fourteen: 1.5 MB as
  SVG, from 3.9. The strip's SVG holds no link, so no invariant changed. Not in the stage as written: it came
  from the sheet's weight. One deviation from what was agreed: the wave's page has no `grey` picture, since
  `grey` is a filter the renderer applies and not a palette; it shows `manga-bw` and `noir`.
- 2026-12-08 — Stage 8: tonal is drawn, not traced. The stage listed it among the treatments that need their own
  quantise, on lightness alone. Laid on the faithful trace's inks by their rank in lightness it reads as a
  drawing in one colour on a print and on two paintings, costs no files, and one trace serves every ramp. A
  quantise on lightness would merge inks of one lightness and another hue into one shape, which a ramp by rank
  keeps as two shapes of one tone: the same picture, with more path data than it needs. Worth a trace of its
  own only if a strip needs a tonal picture smaller than the faithful one.
- 2026-12-08 — Stage 8: the spec's key is `ramp`, not `palette`. A strip's `style` already has palettes
  (`manga-bw`, `noir`, `ukiyo-e`), which recolour everything an item draws; a ramp re-inks one trace's layers.
- 2026-12-08 — Stage 7: boxes take one number, not a `tolerance` and a `min_area` each. `focus` says where,
  `focus_detail` how many times finer than the rest. A level already says how coarse the
  picture is, so "twice as fine as the level" means the same at every level and under `--budget`, where a box
  with tolerances of its own would be finer than `high` at `rough` and no finer at `high`. And with the boxes
  apart from the number, a picture is scored over its boxes with every trace as it was.
- 2026-12-08 — Stage 6: no stroked layer, so no version 3 file and no renderer change. A stroke along its
  middle needs a `stroke-width`, one per path, and a rain stroke tapers; a filled lens tapers, sits in the
  existing `line` layer and is re-inked with it. Only straight, free-standing strokes are taken: bent ones and
  lettering stay outlines, so the stage's first acceptance (each level keeping what the level above keeps now,
  at no more bytes) is not met and was reworded. What is met: more line kept at every level, and at `low` and
  `medium` what the level above kept outlined in 15% and 17% fewer bytes of line. A block traced as line
  (`rhinoceros`) is not built: it had nothing to gain.
- 2026-12-08 — Stage 5: `grade` stays off for `red-fuji` and `sudden-shower`, decided by eye from banded
  against graded at `high` and `rough`. The setting, the version 2 file and the renderer's graded layer are
  kept, and no vendored trace is graded. So the acceptance's "on the bench's graded prints the bands are gone
  at `high`" holds only for a trace made with `--set grade=5`, not for the committed ones.
- 2026-12-08 — Stage 5's acceptance is changed, agreed before the tracer was touched. "For fewer bytes" can't
  be met: a trial on `red-fuji`, `great-wave`, `sudden-shower` and `young-woman` (soft boundaries joined into
  regions, one least-squares gradient each) left a graded trace 0.1% to 3% heavier, since a sky's two or three
  band edges cost less than the graded shape's own outline, and moved `structure` by 0.002 at most, inside the
  bar. What a gradient buys is the look of a graded sky on the prints that have one. So: on the bench's graded
  prints the bands are gone at `high` by eye, the trace no more than 5% heavier and `structure` no worse beyond
  the bar; off by default, and flat pictures byte-identical with it off. The trial also showed what not to
  grade: a face as one gradient reads as a mask, and the bands traced today read better.
- 2026-12-08 — Stage 4, levels as byte budgets, against its sub-points. The stopping rule is on `high` only:
  the other levels are steps from it, so a simple picture's lower levels stay light without a search each. A
  level's coarseness is written in the entry, not the baseline. And "an entry holds no level block of its own
  unless it says why" is met differently: every entry holds its `levels`, as `--levels` found them, and what
  needs a reason is a budget of its own (`budgets`), of which there is one.
- 2026-12-08 — Stage 4: the `rough` budget is 110 KB, not the 80 KB first agreed, after two searches showed 80
  costing the busy pictures a layer (Iterations).
- 2026-12-07 — Stage 3 was accepted with its acceptance line met on three of the five artworks whose settings
  changed, not all five. The headline (`structure` fitted to 200 KB, before the stage → after): `takiyasha-centre`
  0.2051 → 0.1948, `takiyasha-right` 0.1245 → 0.1189 with `colour` 6.92 → 6.71, `grande-jatte-study` 0.3256 →
  0.3193 with `colour` 5.65 → 5.35. `takiyasha-left` (0.2752 → 0.2764) and `young-woman` (0.1416 → 0.1434) moved
  inside the noise bar: their `median` 5 → 7 was for bytes, 12% and 17 to 28% smaller at a picture that looks the
  same, and the line as written asks for a better headline. No artwork is worse beyond the bar, and the eleven
  left alone are identical. Accepted as it stands, not reverted.
- 2026-12-07 — the plan was reshaped during Stage 3, from six stages to eight. Stage 3 keeps the measured work on
  inks and settings; its structural steps (capture and kind apart, relative sizes, levels as byte budgets) became
  Stage 4, with byte-identical traces as their test; graded tone, thin line and detail moved to 5, 6 and 7; and
  the treatments became Stage 8, after the tracers two of them need. The two Decisions that named a later stage
  were renumbered with it.
- 2026-12-07 — Stage 2: the path writer changed with no setting for the old behaviour, against "behind a setting
  that defaults to the old behaviour". The change is exact, so there is nothing to choose between, and two
  writers would both need keeping.
- 2026-12-07 — Stage 1: the CSV that `--bench -o` writes leaves the seconds out, so a second run writes the same
  file; they are printed only.
- 2026-12-07 — Stage 1: `--originals DIR` was added with `--bench`. Without a folder that keeps originals a bench
  downloads every one on each run, and an unpublished original could only be given to one artwork with `--source`.

- 2026-12-07 — Stage 1: "rectify once and reuse" was dropped for `--jobs N`. Decoding and rectifying take 0.2 to
  1.3 s of a picture's 16 to 34 s of sorting, so reusing them would save a few percent; running artworks side by
  side cut the bench from 634 s to 149 s with the same table.

## Decisions
- 2026-12-07 — the 300 KB cap stays, and Stage 2's saving isn't spent on `high` yet — because spending it means
  setting each artwork's levels again, and Stage 3 changes the inks and settings those levels rest on: tuning
  them twice is waste. Until then the saving is a smaller page (the largest `high` is 274 KB, a Kuniyoshi sheet
  373 KB). The fitted rows show what it buys when spent: Stage 4's byte budgets set `high` against the cap.
- 2026-12-07 — `--score` reports `colour` (root mean square difference in Lab) and `structure` (DSSIM) — because
  of five metrics tried on committed traces these ranked `low`, `medium` and `high` in order and the perceptual
  hash did not. With `rough` included, `colour` no longer ranks pop-mona's levels; Stage 1 tests the score
  further.
- 2026-12-07 — a style or a suggestion never changes an entry by itself — because a trace must be reproducible
  from its entry.

- 2026-12-07 — the loop's draft is `--draft 0.5`, for changes to the tracer's code and to the key block's
  settings; `median` and `mode` are tuned at full size, and `--draft 0.25` isn't used to judge anything — because
  of what the vendored sixteen showed. Their 64 traces' `structure` at half size ranks as at full size (rank
  correlation 0.994, each within 13% of the full score; 0.963 and up to 45% at a quarter), and every artwork's
  four levels keep their order at both. With one setting changed at a time (`median` + 2, `mode` + 2,
  `key_threshold` + 2, `key_window` × 1.6) at `high`, 32 changes moved `structure` by 0.002 or more at full size:
  the half-size draft moved it the same way for 17, the other way for none, and not at all for 15, each a
  `median` or `mode` that halves to the same odd window; the quarter-size draft agreed on 13, missed 18 and got
  one backwards. The change in bytes had the full size's direction in all 58 cases at half size.

- 2026-12-07 — the noise bar: on one machine none, so any difference between two runs there is the change's;
  between builds 0.007 in `structure`, 0.2 points of `colour`, 1.5% of the JSON's bytes and 2% gzipped, and a
  change is called an improvement only when the pictures it was for clear that — because of two measurements.
  Three runs of the 25-picture bench on macOS (ImageMagick 7.1.2-36 Q16-HDRI, rsvg-convert 2.63.4) wrote the
  same table byte for byte, and so did three half-size runs of the vendored sixteen. The sixteen in an Ubuntu
  26.04 container with apt's packages, as the weekly check installs them (ImageMagick 7.1.2-18 Q16 with OpenMP,
  rsvg-convert 2.61.3, Python 3.14), differed in every one of the 64 rows, a little:

  | Column | Median | Nine in ten under | Most | Where |
  |---|---|---|---|---|
  | `structure` | 0.0003 | 0.0018 | 0.0062 | `young-woman`, the same at all four levels |
  | `colour` | 0.02 points | 0.05 points | 0.13 points | `pop-mona`, the one pulled square |
  | bytes | 0.08% | | 0.67% | `harvesters` at `rough` |
  | gzipped | 0.09% | | 0.80% | `pop-mona` at `medium` |

  At half size the most were 0.0062, 0.15 points, 1.04% and 1.74% (`wheat-field`). The bar is those rounded up.
  Without `young-woman` no `structure` differs by more than 0.0020: an offset that is the same at every level
  is in the picture a trace is scored against, not in the trace. The container was arm64, as the laptop is;
  GitHub's runner is x86-64, which this didn't measure.

- 2026-12-07 — the score decides a change to how a picture is spent on bytes, and only advises on a change to
  what is drawn — because of thirteen mistakes the guide records, each rebuilt by undoing one setting of a
  committed entry and traced at `high` beside the committed trace, at its own size and with both fitted to the
  smaller's bytes:

  | Measure | Own size: fix nearer | clears the bar | Equal bytes: fix nearer | clears the bar |
  |---|---|---|---|---|
  | `structure` | 8 of 13 | 1 | 7 of 13 | 2 |
  | `colour` | 9 | 5 | 9 | 5 |
  | `structure` at half size | 8 | 1 | 7 | 4 |
  | `structure` at quarter size | 9 | 2 | 8 | 4 |
  | `structure`, blurred | 9 | 3 | 8 | 4 |
  | `structure`, grey | 9 | 2 | 7 | 2 |
  | edges only | 8 | | 8 | |

  No other comparison is better than the two `--score` has, so they stay. Where they were right and clear, the
  mistake was a way of spending bytes: `takiyasha-left` laid light to dark (0.029 nearer in the committed order
  at equal bytes), `rhinoceros` as a key block alone (0.065 nearer than the committed trace at its own 730 KB,
  0.072 further at equal bytes), `red-fuji`'s wide key window. Where they were wrong, the mistake was one of
  three kinds the score can't see. A small thing that matters: `mada-primavesi`'s roses without their red, her
  face without the line, the great wave's stain, each a few pixels in a hundred. A thin line: `sudden-shower`
  without its rain scores 2.2 points nearer in colour, a stroke a pixel off costing more than a stroke left
  out, and at equal bytes nearer in structure too. The original's noise: `young-woman`'s mottled ground is
  nearer the photograph than one flat ink. So: Stage 2 is judged by the score alone at fixed size; Stages 3
  to 6 need the eye on every kept change, as the iteration steps say; and Stage 7's weighted score is what
  would let the bench see a face or a small ink.
- 2026-12-07 — a pair of traces is compared at equal bytes, never each at its own size — because at their own
  sizes two of the thirteen mistakes scored far nearer only by spending three times the bytes.

- 2026-12-07 — the headline number is the `structure` of the `fit` row of `--bench --budget 200`, read with that
  row's bytes — because 200 KB is a size every bench picture can be traced to (the dearest needed 3.1 times as
  coarse as its `high`, of the 8 a fit may go) and is under the 300 KB cap, so bytes a change saves show as a
  finer trace. A fit may go four times finer than `high`: without that, a picture already under the budget
  couldn't spend a saving. Twenty-four of the 25 came out at 194 to 200 KB; the low-light photograph reaches
  only 54 KB at its finest and is read at that. Four pictures under the budget at `high` were fitted finer and
  gained next to nothing (`young-woman` 0.1436 to 0.1419 for 2.5 times the bytes, `madame-x` 0.0495 to
  0.0491): what limits them is the inks, not the curves, which is Stage 3's ground. At half size the fitted
  rows rank as at full size (rank correlation 0.983, the furthest 0.020 apart), so the loop reads the headline
  from `--draft 0.5` and confirms at full size.
- 2026-12-07 — a picture whose texture is removed on purpose (`wheat-field`, `grande-jatte-study`) is scored
  against its original like every other, and the headline's mean isn't expected to move on it — because a
  smoothed original can't be a score for all pictures, and for these two it depends on a number nothing fixes.
  Seven vendored artworks' levels were scored against the original and against it smoothed by a median of 3, 5
  and 9 px at the frame's size. Against a median of 5 the two fall from the bench's worst `structure` (0.348 and
  0.315 at `high`) to 0.185 and 0.190, among the others, and their levels keep their order: the floor is the
  brushwork and the dots, not shapes lost. But the answer is the window's: 0.249 at 3, 0.185 at 5, and at 9
  `rough` scores best. And on a picture with a line or fine detail the smoothed original ranks the levels
  backwards (the Great Wave at 5: 0.135, 0.133, 0.132, 0.137 from `rough` to `high`; the rhinoceros at 9:
  `rough` best), since it has lost what the finer trace keeps. So no second reference. These pictures are read
  against themselves, a change judged by whether their own `structure` moves, and when the mean is quoted for a
  change that doesn't aim at them it may be quoted without them. Stage 8's treatments meet this again: a
  treatment departs on purpose and wants a look, not a score.
- 2026-12-08 — how a graded layer is re-inked (Stage 5) — because a hand-made graded sky on `red-fuji`, drawn
  plain, with `colours` and under each palette, as bands, smooth, stepped and flat, showed where each goes wrong.
  A graded layer holds `name`, `d` and a `grade` (two points and stops) and no `fill`; a stop is an offset and
  the name of a block in the same file, so `colours` on a block reaches every stop that names it. With a colour
  of its own the sky stayed blue under a dusk re-inking. `colours` naming the graded layer paints it flat in
  that colour; `layers` draws it when chosen, its stops inked whether or not their blocks are drawn. A palette
  treats a stop's colour as a fill: `ukiyo-e` keeps the gradient smooth, and `noir` and `manga-bw` step it
  (hard stops in the one `<linearGradient>`), since smooth put greys between their four tones. A stop can't
  take a pattern, so in a gradient a `manga-bw` screentone is its average grey, which is what a hung trace's
  dots already come to. A file with a graded layer is version 2. Left to the steps that find and fit: the
  layer's name, and ids when a painting hangs twice with different `colours`.

## Corrections
