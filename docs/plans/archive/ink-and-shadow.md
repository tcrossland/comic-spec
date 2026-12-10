# Plan: Ink and shadow: line renderers, heavy shadows and a lettering font per style   (approved 2026-12-09)

**Status:** done (2026-12-10)
<!-- The active-plan pointer is the backlog's "Now (this plan)". -->

## Goal
Give a strip more than one way to be inked. A figure, and then the scenery behind it, can be drawn in an even
ligne-claire line or hatched; a figure can carry flat black shadow on the side away from a light; and a strip
style can set its own line and lettering font. Together they open the roadmap strip *El estilo de…* and the
genre looks the Styles items in the backlog aim at: pulp and noir, underground comix, ligne claire and horror
feathering.

**How it runs.** One branch a stage (`feat/ink-<stage>`), reviewed once before it merges. Every stage keeps the
existing strips and sheets byte-identical unless it says otherwise, and starts with a trial that is rendered
and looked at before a key's name or values are fixed.

## Out of scope
- Balloons, captions and panel borders taking a line.
- The brush line whose width varies along a stroke (`sunday`), and a hand's line by degree (backlog, Styles).
- New strip styles: `pop-art`, `risograph`, `cyberpunk` (backlog, Styles).
- Screentone at one dot size, unless Stage 4's hatching turns out to need it.
- Text measurement from real advance widths: a new font gets one width factor, set by eye.
- A white line cut into black.
- Raster image generation of any kind.

---

## Stage 1 — Groundwork: a checked `line`, and styles that set more than colour   [done 2026-12-09]
- [x] `line` checked in Python for a person and a cephalopod, which drew any unknown value as `clean`
  (`figure.LINES`, in `expression_checked`, which both go through). User-facing: a misspelt `line` is
  refused. The committed specs carry `wobbly` and nothing else — files: `src/comicspec/figure.py`,
  `src/comicspec/schema.py`
- [x] A strip style may set a default `line` (`spec.STYLE_LINES`, empty for now). A figure's line is its own,
  else its cast entry's, else its style's; an AI takes none — files: `src/comicspec/spec.py`
- Acceptance: every example byte-identical; tests probe `line` with `.nan`, `.inf`, `true`, `null` and a string.

## Stage 2 — Heavy shadows   [done 2026-12-09]
- [x] `shadow: solid` on a person or a cephalopod. `true` keeps today's shadow over the upper face, so the moods
  that set it don't change
- [x] A light to be away from: `light` on a panel, on the page as its default, and on a figure over both:
  `left` or `right`. With none, the side the head faces is lit
- [x] Flat ink clipped to each part's own shape on the side away from the light: the head with its hair, the
  neck, the torso and a skirt; a limb keeps its colour in a strip along its lit edge (`figure.stroked`). The eyes
  are drawn again over the black — files: `src/comicspec/figure.py`, `src/comicspec/cephalopod.py`,
  `src/comicspec/geometry.py`, `src/comicspec/spec.py`
- [x] Looked at under `colour`, `noir` and `manga-bw`, whose palettes remap ink fills. Under `manga-bw` dark
  clothes already print black, so the shadow shows on the head and on light clothes only
- [x] A committed example: the strip *Ambiente*, a figure lit from the right and then the left under `noir`
- Acceptance: a committed strip, or panels on an existing sheet, with a figure lit from each side at several
  yaws; no face unreadable.

## Stage 3 — `line: ligne-claire`   [done 2026-12-09]
- [x] A pass over the drawn figure, as `wobbly` is: every ink line one fine width (1.2), no darkening of the far
  limb, no blush or blush lines, and the fringe closed with ink of its own
- Acceptance: one character sheet rendered `clean` and `ligne-claire` side by side, looked at at 2x.

## Stage 4 — `line: hatched`   [done 2026-12-09]
- [x] Hatching on the shadow side, from Stage 2's light and shapes, with a second set crossing it where the
  shadow is deepest
- [x] The trial decides between an SVG `<pattern>`, which is cheap but changes with zoom as the screentone
  does, and strokes generated from `seed` and clipped to the shape, which stay even at any zoom: strokes
- Acceptance: a figure reads as hatched at zoom 0.6 and at 1.5; the page's size measured and recorded against
  a strip of its length.

## Stage 5 — Scenery takes the line   [done 2026-12-09]
- [x] Props and backgrounds under a style with a default line: even widths for `ligne-claire`; for `hatched`,
  dark and mid fills mapped to hatching as `manga-bw` maps them to screentone
- [x] Tried on `office`, `street` and `cafe` first. A scene that reads badly is listed, not forced
- [x] The figure a `page` prop draws takes the style's line too: it is drawn in `scenes.py`, past the place a
  panel's figures are given theirs
- Acceptance: a panel of figures in a room reads as one drawing in each renderer.

## Stage 6 — A lettering font per style   [done 2026-12-09]
- [x] A balloon's font is its own, else its panel's, the page's, the style's, then Kalam; the page loads
  whatever that resolves to
- [x] At most one new font, only if a style built here needs it: its licence read from its own `OFL.txt`
  before it is bundled
- Acceptance: a strip under that style is lettered in its font in SVG, HTML and PNG, and a strip's own `font`
  still wins.

## Stage 7 — *El estilo de…*, twice   [done 2026-12-10]
- [x] The comicspec version, from a new script (see Deviations), not the hand-built art
- [x] The copies: the same ideas drawn as SVG by a language model, once each by four models, from one brief
  that holds the script in words and the output rules, and not the comicspec render. One attempt each, kept as
  it comes; a file that breaks the output rules is that model's result, and is not repaired
- [x] A test holds each committed copy to the output invariant (plain SVG, no `<foreignObject>`, no scripts,
  nothing fetched but the fonts the project already loads)
- [x] The versions side by side on the strip's gallery page, each labelled with what drew it, with a note on
  what each kept, dropped or invented, and each file's size
- [x] Settled at this stage: the copies live in `examples/el-estilo-de/`, are offered under CC BY 4.0 with the
  strips, with a README saying which model drew each, and CLAUDE.md's opening has a clause for them
- Acceptance: both versions committed and looked at; the roadmap entry updated.

---

## Deviations
- 2026-12-10, Stage 7 — the copies. All four kept the output rules, so none is recorded as broken. The
  brief's rules are stricter than the renderer's own: no animation, no `<image>`. The versions are shown
  one under another on the gallery page, not side by side: a strip 1216 px wide can't be read at a
  fifth of the column. Their PNGs are drawn when the site is built and aren't committed. The test excuses
  no file, so a later copy that breaks the rules would need the test changed to be recorded.
- 2026-12-09, Stage 7 — every figure's hair changes, against "existing examples byte-identical". A blond
  head in the strip showed that `clean` left the fringe with no line and the cap's outline short of the
  hairline, and that `ligne-claire` differed from `clean` by little else. The maintainer chose to move the
  closed fringe and the whole outline into every line, and to give `ligne-claire` dot eyes unless a figure
  sets `eyes`. Every example was rendered again. A head's fringe now carries two clip paths, so a page
  defines each head clip once (`spec._once`). Stage 7 also added `hairstyle: quiff`, for the strip.
- 2026-12-09, Stage 7 — the comicspec version is a new script, not a port. The maintainer chose a script
  written from the roadmap's premise over a port of the hand-built art, so "panel for panel" doesn't apply.
  The strip needed scenery in a line, which Stage 5 built but no spec could reach: a panel takes `line`,
  for its figures and its scenery (`spec._line`). The noir panel stays in Kalam; no font was added.
- 2026-12-09, Stage 6 — no new font. The trial lettered one strip under each of the five styles in the two
  balloon fonts bundled. `manga-bw` reads better in Comic Neue, whose even weight sits with the screentone,
  and takes it as its default (`spec.STYLE_FONTS`); the others stay on Kalam. `noir` is the one neither font
  suits well: a font for it is left to Stage 7, to be chosen against the strip that needs it. The style
  that counts is the panel's, then the page's: an item's or a layer's own style changes no lettering, and
  captions keep Fraunces. No committed strip is under `manga-bw`, so no example changes.
- 2026-12-09, Stage 5 — hatched scenery is a hybrid, in `ink.py`. The trial tried three ways on `office`,
  `street` and `cafe`. A line pattern over every mid and dark fill read as wallpaper beside the figures'
  ragged strokes; the pattern on dark fills alone left scenery and figures in two hands; strokes on every
  shape read as one drawing but tripled the page (the street background grew by 109 KB). Built: strokes on
  a shape at least 40 units across both ways, over its half away from the light or, if dark, all over and
  crossed; the pattern on a smaller, darker shape. A fill's tone is its luma raised by half its saturation,
  so a red awning isn't taken for shadow. Measured at zoom 1: `street` +29 KB, `office` +4 KB, `cafe` +7 KB,
  `bedroom` +17 KB, `market` +12 KB, `datacentre` +41 KB, `foundry` +57 KB. Scenery's spacing is kept on the
  page between zoom 0.5 and 1.5, since the panel knows its camera where a figure doesn't; lit from the left
  unless the panel or page sets `light`.
- 2026-12-09, Stage 5 — no style sets a line yet (`STYLE_LINES` is empty), so no spec reaches scenery's line:
  no changelog line and nothing in the spec format until a style takes one. Not hatched: a shape with a
  transform or opacity of its own, a shape drawn with a tone pattern already, a fill in the ink itself,
  and text. Scenes not looked at under the line: every background but the three tried.
- 2026-12-09, Stage 5 — after the review: a quoted artwork (`painting`, the `greatwave` background), the
  collage's `framed` print and a `page` prop are drawn as they are under either line; hatching over a quoted
  work would redraw it, the print's own picture style and dots shade it already, and a sheet's figure takes
  the line as a figure. Scenery takes the line of its own `style`,
  then its layer's, as it takes their palette, and its hatching is drawn in that palette's ink. A path's
  box comes from `spirits`' path walker, so arcs and repeated relative steps are inside it.
- 2026-12-09, Stage 4 — strokes, not a pattern. In the trial the pattern's lines thickened at zoom 1.5 and
  closed into a dark mass at 0.6, and its edge towards the light was a straight cut; generated strokes keep
  the page's line width (`layout.even_lines` finds them) and end raggedly. Their spacing still follows the
  zoom: the figure doesn't know its camera. Measured on four committed strips with every person hatched: about
  7.6 KB a figure, so a four-panel strip of seven or eight figures grows from about 70 KB to about 125 KB
  (x1.8). Whole-unit coordinates and one set of strokes on limbs brought that down from 12 KB a figure.
- 2026-12-09, Stage 4 — `line: hatched` shades without `shadow: solid`; with it, flat ink takes the deep part
  and limbs stay ink. A limb is hatched through a `<mask>`, since a clip can't follow a stroke. Not hatched:
  what solid shadow leaves lit (hands, shoes, hair behind the head, a cephalopod's arms).
- 2026-12-09, Stage 3 — the pass as first planned (even width, flat far limb, no blush lines) came out almost
  the same as `clean`, which already draws outlines at 1.6 to 2.0 in flat colour. To read as its own style,
  `ligne-claire` also draws a finer line than `clean`, drops the cheek blush, and inks the fringe, the one
  shape `clean` leaves open. The fringe is drawn by the head, not by the pass: it needs the cap and bangs as
  one shape. No strip style takes `ligne-claire` as its default, so `STYLE_LINES` stays empty.
- 2026-12-09, Stage 3 — a strip style with a keyline (`noir`, `manga-bw`, `ukiyo-e`) kept ink outlines round a
  person's hair only when the spec gave `hair`; with the default colour the inked fringe came out in the keyline.
  The default hair is now kept too, in every line. No committed example changed.
- 2026-12-09, Stage 2 — `light` is `left` or `right` only. In the trial a straight cut through each part from
  above or below drew a mask across the eyes and a belt across the torso, and a diagonal light drew a sash
  across the torso. A light from above or below needs shapes of its own (eye sockets, under the chin) and is
  left for later.
- 2026-12-09, Stage 2 — not shaded: hands, shoes, ears, hair that hangs behind the head, a cross-legged lap, and
  a cephalopod's arms, fins and frill, and hair that stands out from the head.
- 2026-12-09, Stage 2 — the committed example shows two lights at one yaw under `noir`. The several yaws, both
  lights and the looks under `colour` and `manga-bw` were a trial sheet looked at and not kept.
- 2026-12-09, Stage 1 — a style's line is a table of its own, `STYLE_LINES`, not a setting inside
  `STYLES`, whose values are numbers: one table a kind keeps each typed. A style's font, in Stage 6, takes the
  same shape. `line: null` on a panel's figure is the default, `clean`, as a null is for a figure's other keys:
  it goes over the cast entry's line and the style's.

## Decisions
- 2026-12-09 — A line reaches figures first and scenery in a later stage, and never balloons or borders —
  because a hatched figure in front of a clean room reads as two drawings, while borders and balloons have
  lint and layout of their own.
- 2026-12-09 — A line renderer is a pass over drawn markup, beside `wobbly` — because strokes are written at
  several hundred call sites with their own widths, and the passes that already exist (`wobble`, `flatten`,
  `even_lines`, `recoloured`) are the one place they all go through.
- 2026-12-09 — `shadow: true` keeps its meaning — because two moods set it, and every strip that uses them
  would change.

## Corrections
- 2026-12-10, Stage 7 — drawing faults found by the maintainer's eye and then by the review, not by the
  author's look: a line across the quiff's foot, the cap's edge inked over the side hair, no line round the
  fringe, and the cap's outline wrong on a head pitched down past about 22 degrees. The Definition of Done
  now asks for a turnaround of any change to how a head or figure is drawn.
- 2026-12-10, Stage 7 — repeated ids on a page, found twice: a head's clips, then a shadow's clip that the
  first fix missed. `tests/test_examples.py` now holds every example to ids defined once and used only when
  defined.
- 2026-12-10, Stage 7 — one tree split into five commits by staging zero-context hunks: two hunks landed
  in the wrong place and a changelog line in the wrong commit, and a commit went out with a stale message
  when the write of its message failed. `.claude/rules/splitting-commits.md` is the rule that came of it.
