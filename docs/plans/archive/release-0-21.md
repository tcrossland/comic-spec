# Plan: 0.21.0: lettering that fits, gradient fills and manga tones   (approved 2026-12-13)

**Status:** done (2026-12-13) — released as 0.21.0: all six stages shipped, with Stage 4's uniform margin held only
for lines no wider than their count and Stage 5's `width: auto` opt-in
<!-- The active-plan pointer is the backlog's "Now (this plan)". -->

## Goal
Close the gaps that showed when two strips were set beside copies drawn by language models: emphasis that
can't be seen in the default balloon font, balloons that wrap badly at a hand-set width, light drawn as a flat
polygon, and a `manga-bw` panel that reads as one grey. A figure's errors also learn to say whose they are.
These are the six items under `### 0.21.0` in `docs/backlog.md`.

**How it runs.** One branch a stage (`feat/v021-<stage>`), reviewed once before it merges. A stage that
changes how existing strips draw starts with a trial: the change is rendered, the strips it alters are counted
and looked at, and only then is a key's name or a threshold fixed. Every other stage keeps the examples
byte-identical. The maintainer cuts the release.

## Out of scope
- The `lighting` prop, `noir` darkening its room, rounded balloons, groups and pattern fills (0.22.0).
- Screentone at one dot size: Stage 6 moves which tone a colour takes, not the size of the dots.
- Placing balloons automatically (`at: auto`): Stage 5 chooses a width, never a position.
- Measured widths for captions, sound effects and chat text, unless Stage 4's table makes one a one-line change.
- Changing a committed strip's `width` values by hand to suit the new measure.

---

## Stage 1 — A figure's errors name the figure   [done]
- [x] An error raised while a figure is checked or drawn is prefixed with its panel and cast name, as a
  balloon's is (`panel 3, balloon 2`): `panel 3, tom: line: no 'sketchy'; use one of …`. The prefix is added
  where the panel draws its figures, not in each of `figure.checked`'s messages — files:
  `src/comicspec/spec.py`
- [x] The same for a cephalopod and an AI cast member, and for a figure in an inset, a page layer and a
  character sheet (which has no panel: the cast file's name alone)
- [x] Tests: one bad key each for a person, a cephalopod and an AI, in a panel, an inset and a layer
- Acceptance: every example byte-identical; each error names panel and figure; no message says it twice.

## Stage 2 — Emphasis that shows in Kalam   [done]
Today `*word*` is `font-style: italic; font-weight: 700` (`lettering.tspans`), inside a balloon already set at
700. Kalam has no italic, so a browser fakes a slant and the PNG, drawn from the bundled `Kalam-Bold.ttf`,
shows none. 33 of the 45 specs use emphasis, and 44 letter in Kalam.
- [x] Trial, on *A dormir* panels 1, 4 and 7 and *El estilo de…* panel 3, as SVG in a browser and as PNG:
  (a) a stroke in the ink colour on the emphasised run, so it prints heavier; (b) the run a size larger;
  (c) an underline; (d) the balloon at Kalam Regular with emphasis in Bold. Each looked at at 2x and at page
  size, and one chosen
- [x] The choice applies to a font with no italic of its own; Comic Neue keeps its bold italic, which shows.
  Captions and the caption beneath the panels go through `tspans` too: decide whether they change
- [x] If the run is wider than plain text, the wrap and the balloon's width allow for it — files:
  `src/comicspec/lettering.py` (they already do: see Deviations)
- [x] `docs/lettering.md` and `docs/spec-format.md` say how emphasis is drawn; every strip with emphasis
  re-rendered, and each changed balloon looked at
- Acceptance: "CORNERS" in *A dormir* panel 4 is told from its neighbours at page size in the PNG and in a
  browser; no balloon's text leaves its outline.

## Stage 3 — Gradient fills on a `shape`   [done]
`shape` takes a hex colour or `none` (`shape._paint`). A traced artwork already writes a `linearGradient`
beside its path, named by a hash of what it draws (`art.py`), and `palette.regraded` maps a linear gradient's
stops under a strip style; it reads `stop-color` only and no radial gradient.
- [x] `fill` may be a mapping: `{linear: [x1, y1, x2, y2], stops: […]}` or `{radial: [cx, cy, r], stops: […]}`,
  in the shape's own coordinates. A stop is `[offset, colour]` or `[offset, colour, opacity]`. The key names are
  settled on the trial's spec, before the schema is written
- [x] Every value checked as `.claude/rules/spec-inputs.md` asks: numbers refused when a bool, a string,
  `.nan` or `.inf`; offsets from 0 to 1 and rising; two stops at least; colours hex
- [x] The gradient is written beside the path with a hashed id, as a trace's is, so two shapes with one
  gradient share a definition and nothing is fetched
- [x] Under `manga-bw`, `noir` and `ukiyo-e` the stops are mapped as a trace's are: `regraded` learns
  `radialGradient` and a stop's opacity. `recolour`, `degrade` and `saturate` on the shape are tried and either
  work or are refused by name — files: `src/comicspec/shape.py`, `src/comicspec/palette.py`,
  `src/comicspec/schema.py`
- [x] *A dormir* takes it: the lamp's cone, the moonbeam and the television's glow. A strip-only change, in
  its own commit
- Acceptance: the lamp's cone in *A dormir* panel 7 reads as light at page size; the schemas regenerate; the
  output invariant's tests pass on a spec with each kind of gradient; tests probe each new key with `.nan`,
  `.inf`, `true`, `null` and a string.

## Stage 4 — Text measurement   [done]
A line's width is its character count times one factor a font (`CW = 0.64` for Kalam, whose bold caps average
0.53), in `wrap` and in the balloon's outline, so balloons come out roomy and a line of `I`s is given the room
of a line of `W`s.
- [x] A committed table of advance widths, in em, for the glyphs each lettering font can set: Kalam Bold,
  Comic Neue Bold and Bold Italic, and whatever Stage 2 chose. A dev script under `scripts/` writes it from the
  files in `fonts/`, and a test fails on a stale table, as the tracer's baseline does. The script reads the
  fonts with fontTools in the `dev` group (MIT by its PyPI metadata: unverified until its own LICENSE is read,
  before it is added) or with a short reader of the `hmtx` and `cmap` tables in the standard library; the trial
  picks one
  - Measured 2026-12-13 with `hb-shape` 15.2.0 on the 446 distinct lines of dialogue in `specs/*.yaml`, in
    capitals, shaped with the font's features and with `kern`, `liga`, `clig`, `calt`, `ccmp` and `case` off.
    Kalam Bold has no Latin kerning (its GPOS positions only Devanagari marks): every line measured the same both
    ways, so a table of advances is exact for it. Comic Neue Bold kerns: shaped lines are narrower by a median of
    0.0034 em a character and at most 0.0225 em, about 7.6 px over 20 characters at 17 px, so a table of advances
    gives its balloons that much slack; two strips of 45 set Comic Neue, one of them in a single panel. Its
    kern pairs can go in the same table if the trial shows the slack. No shaper at render time (uharfbuzz,
    harfrust): the output is text the browser or Pango shapes, and a committed table keeps the examples
    byte-stable. `hb-shape` checks the table in the trial. A measure for Fraunces captions would need its `opsz`
    axis set from the size, as browsers do.
- [x] `lettering.measure(text, font, size)`: the sum of the advances, emphasis counted in its own face, a
  glyph missing from the table at the font's average
- [x] Trial: every committed balloon laid out both ways, and a count of those whose line breaks change and
  those whose outline changes by more than 2 px. Three ways to bring it in are compared on that count:
  measure the outline only and keep the breaks; measure both, with `width` scaled so the average line holds
  as many characters as now; measure both as written
- [x] The way chosen goes in, the examples re-render, and each balloon whose breaks changed is looked at —
  files: `src/comicspec/lettering.py`, `src/comicspec/lint.py` (its gaps follow the outline)
- Acceptance: a balloon's outline clears its widest line by the same margin whatever the letters; the count of
  changed balloons is recorded under Decisions; no new lint warning in `tests/test_lint_clean.py`.

## Stage 5 — Balanced balloon lines   [done]
`wrap` breaks greedily at `width` (150 px when a balloon gives none). Of the committed balloons written on
one line of YAML, 40 of 394 give no `width`.
- [x] `width: auto` on a balloon: the widest line is chosen, between a floor and a ceiling set from the
  panel's width, to give the fewest lines that leave no word alone on one and the least difference between the
  longest and the shortest; a forced `\n` is kept. Opt-in, so the 40 balloons with no `width` stay as they are;
  whether no `width` should come to mean `auto` is decided after the trial, on a render of those 40
- [x] Trial: Pip's balloon in *A dormir* panel 9 and the three balloons of *El estilo de…* panel 5 at
  `width: auto`, beside today's
- [x] The lint warns of a line of one word in a balloon of three lines or more whose `width` is a number. The
  warnings this raises in committed strips are counted first: each is fixed in its strip, or the rule is
  narrowed, so `tests/test_lint_clean.py` pins no new count
- [x] `thought` and `chat` balloons take `auto` too, or refuse it by name — files:
  `src/comicspec/lettering.py`, `src/comicspec/lint.py`, `src/comicspec/spec.py`, `src/comicspec/schema.py`,
  `docs/spec-format.md`, `docs/lettering.md`, `.claude/commands/new-strip.md`
- Acceptance: Pip's balloon sets in four or five lines with no word alone; the same spec renders the same
  bytes twice; `width: auto` probed with the wrong types.

## Stage 6 — `manga-bw` tones by darkness   [done]
`manga-bw` already maps a fill by luma to white (0.8 and above), a light screen (0.45), a dark screen (0.2)
or ink (`palette.MANGA_BANDS`). The fault is where the edges sit: the hair, top and trousers of Tom, Lucía and
Kai all lie between 0.23 and 0.42, so all nine take the dark screen and none prints black. Two committed
strips use the style, *Cargando* and *El estilo de…*.
- [x] Trial: the ink edge raised towards 0.3 and the light screen's edge lowered, on both strips and on a
  character sheet of each shared cast member under `manga-bw`. At 0.3 Tom's jumper and trousers and Lucía's
  hair print black, and Tom's hair (0.31) stays dots, which his line in *El estilo de…* needs
- [x] If no pair of edges serves both strips, a figure's colours are spread instead: within one figure the
  darkest garment goes to ink and the lightest mid-tone to the light screen. Tried only if the edges fail
- [x] `TONE_GREYS`, `hatched` scenery (which maps fills as `manga-bw` does) and Stage 3's gradients checked
  against the new edges — files: `src/comicspec/palette.py`, `src/comicspec/ink.py`
- [x] Both strips re-rendered and looked at; their alt text and `docs/spec-format.md`'s account of the style
  brought into line
- Acceptance: each figure in *El estilo de…* panel 2 shows ink, a screen and white; Tom's hair is dots;
  *Cargando* reads no worse, judged on a render of each of its panels.

---

## Deviations
- Stage 1 puts the prefix in `spec._pose` (through `_naming`, which the three sites that draw a figure also use)
  rather than at the panel's loop alone, because `_pose` is also what the frame camera and the lint call; an
  error from either is named the same way. `_pose` now also refuses an unknown `kind`, naming the figure, where
  `_draw` did after it. A character sheet checks its figure once in `sheet_spec` (`spec.figure_checked`), so its
  error names the cast file and never `hero` or `rest`. A figure on a `page` prop's sheet of paper
  (`scenes.page`) has no cast name and keeps its messages as they were. Not covered, and as on `main`: an
  error that isn't a `ValueError` (`yaw: "x"` is a `TypeError`, `yaw: .nan` a `KeyError`) stays unnamed, and so
  does a bad value inside a cast file's `moods:`, which a sheet's moods row reports without the figure's name.
- Stage 2 does not measure the larger run wider. Counted at 1.25 characters each, emphasis re-wrapped 9 committed
  balloons, moved outlines in 21 of 45 strips and raised 17 new lint warnings in 10 of them (balloons on borders,
  tails on heads), which only hand edits to those strips would clear; counted at 1.04, Kalam Bold's real width
  against the measure, it still raised 11. A line is given 0.64 of its size a character and Kalam Bold's capitals
  average 0.53, so at 1.25 times they average 0.66 and a line that is all emphasis still sets inside the outline
  its plain count draws. Checked on every committed balloon in both layouts with the font's own advances
  (`hb-shape` on `fonts/kalam/Kalam-Bold.ttf`): of 152 lines with emphasis, the tightest keeps 5.0 px of paper
  between the line's box and the outline. So breaks and outlines are unchanged, and the examples differ only
  in the emphasised `tspan`. Stage 4's measure counts emphasis in its own face, at `lettering.EMPHASIS_LARGER`.
  A caption is the exception, after the review: its box has only 8 px of padding at each side, where an oval
  has 1.2 measures, so a caption or a caption beneath the panels in Kalam counts each emphasised character
  as 1.25 when it breaks its lines (`wrap`'s `emph`). The two committed Kalam captions with emphasis, in
  *Three Hovercraft*, break as before. A test ties `EMPHASIS_LARGER`, `CW` and Kalam's average together.
- Stage 2's premise was half right: `rsvg-convert` does fake a slant for Kalam's italic, as a browser does
  (793 px differ on "CORNERS" at 2x), but on a hand that already leans it doesn't read at any size.
- Stage 2, the rule for looking at more than five changed strips: 54 example SVGs changed (30 pages and 24
  mobile layouts). A whole page read as an image is scaled down, so "every one at page size" was done as crops
  at 1:1 of each place the new PNG differs from the old (149 places, found by a pixel diff, eight sheets), and
  one place from each of the 54 at 2x, plus the two changed panels of *Detrás* that lint warnings name.
  Workable only with that script; reading 54 full pages would not have been.
- Stage 3 hashes a shape's gradient from its own markup, not its path, so two shapes with one gradient write one
  definition under one id. A recolour or a strip style that changes its stops hashes it again (`shape.named`, called
  from `palette.swapped` and `palette.regraded`), so a gradient drawn in two styles on one page never shares an id
  with another. A traced artwork's `grade…` gradient is not renamed, as on `main`: one trace in two palette styles on
  one page still writes two definitions under one id. Out of scope here; renaming it would change every example
  that draws a graded trace under a palette.
- Stage 3's schema types a shape's `fill` by hand in `schema.item` (`SHAPE_FILL`), since its annotation,
  `str | Mapping[str, object]`, would type a gradient as any object.
- Stage 3, *A dormir*: the television's glow is a radial gradient on the wall and floor round the set, moved under
  the set where the flat polygon was drawn over it, and its screen grades from a lighter centre too; the lamp's
  cone and the moonbeam are linear gradients from their light down to the table. The skies stay flat: the stage
  names the three lights only.
- Stage 4 reads the fonts with the standard library (`scripts/font_widths.py`: `head`, `hhea`, `hmtx` and `cmap`
  formats 4 and 12), not fontTools (MIT, read from its own `LICENSE`; its `LICENSE.external` covers bundled
  fonts and data under OFL 1.1, BSD and Apache 2.0): the three faces are static TrueType files, and a test checks
  the reader against HarfBuzz's unkerned advances. The table is a Python module, `src/comicspec/widths.py`,
  holding Latin, punctuation and a few signs, not Kalam's Devanagari. Kalam's emphasis has no face of its own in
  it, only its 1.25 scale; a `comic` balloon's emphasis, and an `italic: true` one whole, is measured in Comic
  Neue Bold Italic. The new `lettering.measure(text, font, size, italic)` took the name of Stage 2's character
  counter, which is now `lettering.count`.
- Stage 4's acceptance holds in part. None of the plan's three ways raised no lint warning: any way that draws
  some balloon wider does, because the strips sit close to their border and head gaps (way 1 raised 30 in 17
  strips, way 2 39 in 20, way 3 21 in 11, and way 3 put a line's box 2.1 px over its outline). The way that went
  in is a fourth, a variant of way 1 (see Decisions): the outline follows the measured width up to the width the
  count gives and no further. So the margin is the same whatever the letters for a line no wider than its count,
  and a line of wide letters, or of Kalam's larger emphasis, keeps the outline it had, with the least paper
  between a line's box and its oval still 6.2 px. Stage 2's unmeasured emphasis is therefore measured where the
  line has room and covered by Stage 2's check where it hasn't. Lines still break by a count of characters:
  breaking by measure is left to Stage 5's `width: auto`, which is opt-in.
- Stage 5 left the rule for more than five changed strips unused: two examples changed, *A dormir* and *El
  estilo de…* (its mobile layout too), each looked at as a 2x crop of the changed panel.
- Stage 4, the rule for looking at more than five changed strips, as Stage 2 read it: 76 example SVGs changed
  (41 pages and 35 mobile layouts) and no character sheet. A pixel diff of old and new PNGs found 291 changed
  places; every one was looked at before and after at 1:1 on seven sheets (the reader scales a sheet to about
  2,000 px across, so some were seen at about 0.85), one place from each of the 76 at 2x, and the pages of
  *Comic*, *Detrás* and *Raccord*, whose 16 intended lint warnings are unchanged, at page size. Captions, sound
  effects and chat text are still counted: Fraunces and Atkinson are variable fonts, so not a one-line change.

- Stage 6, the fallback (a figure's colours spread by garment) was not tried: a pair of edges served both strips.
  Two premises of the stage were off. `hatched` scenery does not share `manga-bw`'s mapping: `ink.py` hatches by its
  own thresholds on `tone()`, so no `line: hatched` strip changed. *Cargando* draws only its framed print in
  `manga-bw` (`picture_style`), not its figures, so its check was on that print in panels 1 and 4: 7 px of the page
  differ. `TONE_GREYS` are the greys the dots average to and don't depend on the edges, and no committed strip draws
  a gradient under the style. Four examples changed: both strips' page and mobile SVGs (with their PNGs and HTML).

## Decisions
- 2026-12-13 — A balloon's outline follows its widest line's measured width, scaled so an average line is as
  wide as its count (0.64 over the font's mean advance, 0.534 em for Kalam Bold on the committed dialogue), and
  is never wider than the count gives; its lines break by the count as before. Chosen by the maintainer from a
  trial of the plan's three ways and two variants of the first, on 503 balloon layouts (every balloon but chat
  in the 45 specs, page and mobile) — because it is the only one with no new lint warning and no strip edited:
  no balloon's breaks change, and 92 layouts in 28 strips have an outline that moves more than 2 px, each a
  balloon of narrow letters drawn narrower, by 16 px a side at most.
- 2026-12-13 — Emphasis in Kalam is the run lettered 1.25 times larger, chosen by the maintainer from a trial
  of four (a stroke in the ink colour, the larger run, an underline, Kalam Regular with the run in Bold) —
  because it is the only one clean at page size and at 2x in a browser and in a PNG, on a `small` balloon too:
  the stroke clogs small letters, the underline is thin and sits on the line below, and Regular lightens every
  balloon of 82 examples to mark words in 54. A caption or a caption beneath the panels in `font: kalam`
  follows; Comic Neue, Fraunces and a chat balloon's sans keep their bold italic, which shows.
- 2026-12-13 — Balanced lines are opt-in (`width: auto`), where the backlog item had a balloon with no
  `width` take them — because about 40 of 394 committed balloons give no `width`, and each would re-render.
- 2026-12-13 — `manga-bw` keeps its two screens and its ink, and Stage 6 moves the edges between them —
  because the backlog item's premise (one dot density) was wrong: the cast's colours all fall in the dark screen.
- 2026-12-13 — The after-edit hook runs `ruff check`, not the suite — because the suite takes 80 to 90 s;
  tests now run only where the Definition of Done asks for them.
- 2026-12-13 — The Definition of Done's rule for a change that re-renders more than five strips (every
  changed example at page size, one changed panel of each at 2x) is a first guess — Stages 2 and 4 will test it.
- 2026-12-13 — This plan is 0.21.0, where it was written as 0.20.0 — because the strips, props and Benchmark
  page already under Unreleased were cut as 0.20.0 before Stage 1 began; the backlog's next group moved to 0.22.0.
- 2026-12-13 — A shape's gradient is `fill: {linear: [x1, y1, x2, y2] | radial: [cx, cy, r], stops: […]}`, the
  names the plan proposed, kept after the trial on *A dormir*'s three lights: they read plainly in the spec beside
  `points` and `d`. Offsets must rise strictly, so two stops at one offset (a hard edge) are refused — because
  `regraded` steps only a gradient whose offsets rise, and one hard edge would leave the rest of the gradient
  smooth under `manga-bw` and `noir`, in greys between their tones. A `hatched` line leaves a gradient fill unhatched: light isn't shade.
- 2026-12-13 — `width: auto` is opt-in and no `width` stays 150, chosen by the maintainer after a trial: only 3
  non-chat balloons give no `width` once cast defaults are in (the plan's "40 of 394" counted captions as well),
  and as `auto` none of the 3 changes, so the choice costs nothing now and spares a future strip a silent re-wrap.
  `auto` sets each part between forced breaks in the fewest lines no wider than a character count (the same count
  every balloon breaks by), the words shared by the least sum of squared measured widths, a lone word penalised;
  the widest count runs from 0.2 to 0.7 of the panel's width, 60 to 220 px. The count bounds, `measure` judges
  among candidates, because it is what the reader sees. A `thought` balloon takes `auto`, and a mobile balloon
  override too; a `chat` balloon refuses it by name, its width being a share of the screen.
- 2026-12-13 — The lint warns of a balloon of three lines or more, at a number of px, whose last line is one word
  (a widow), chosen by the maintainer over any lone word (131 warnings in 34 strips, 60 desktop and 71 mobile).
  `tests/test_lint_clean.py` pins the count each strip had (118 in 33 strips, both layouts, before the two trial
  strips; 114 after), so a new one fails there and a fixed one lowers it. The brief's figure of 66 counted only
  balloons whose one lone line is the last; a widow in a balloon with other lone lines is counted too.
- 2026-12-13 — *A dormir* panel 9 and *El estilo de…* panel 5 (both layouts) take `width: auto` for good, and
  their balloons move to suit: Pip's to `[.5, .27]`, Lucía's to `[.23, .3]` (mobile `[.36, .41]`), Tom's mobile
  to `[.64, .16]`. Panel 9 sets in four lines, no word alone. The brief's "three balloons" of panel 5 are two.
- 2026-12-13 — `manga-bw`'s edges are white from 0.8, the light screen from 0.4, the dark screen from 0.3 and ink
  below (were 0.45 and 0.2), chosen by the maintainer from a trial of five pairs (now; .40/.30; .35/.30; .30/.25;
  .40/.33) on both strips and the sheets of Tom, Lucía, Claudia and Octavia — because it is the pair that gives each
  figure in *El estilo de…* panel 2 ink, a screen and white while Tom's hair (luma 0.309) stays dots: Tom's jumper
  (0.284) and trousers (0.230) and Lucía's hair (0.262) and skirt (0.231) print black, her top (0.370) keeps the
  dark screen. .35/.30 also passed but put her top and the wall print's red square on the light screen, level with
  the blue circle; .30/.25 left Tom's jumper grey; .40/.33 inked Tom's hair. The margins at 0.3 are thin (0.016
  below, 0.009 above); 0.295 would have split them with the same tones.

## Corrections
