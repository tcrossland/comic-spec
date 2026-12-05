# Plan: named layers   (approved 2026-12-05)

**Status:** done (2026-12-05) — Stages 1 to 5, each reviewed and merged

## Goal
A strip is drawn from named layers: ordered lists of backgrounds, props and figures, each layer with a `z`. A
page declares layers once and every panel draws them; a panel patches an item by its `id`, adds a layer of its
own, or hides one. A layer can carry a treatment (style, opacity, clip, blend, parallax) that applies to
everything in it at once. Today's `background`, `under`, `figures` and `over` keep working, and every existing
spec renders as it does now.

## Why
- **Repetition.** `specs/maravillas.yaml` repeats the stall in all six panels, and the hook and the octopus's
  position and arms in five (lines 31 to 127), with panel 1's hook and octopus 10 units higher. Otherwise only
  the octopus's face, its seed and the crowd change. Each tweak to the hook was a five-place edit, and a
  missed one is a continuity error. YAML anchors and merge keys (`{<<: *pulpo, seed: 2}`) load today and
  remove most of that, since specs are read with `yaml.safe_load`. They can't patch one item inside a shared
  list, and they leave the drawing order fixed, so repetition alone doesn't justify layers; order and
  treatment do.
- **Order.** The stack is fixed: background, `under`, figures, `over`. A prop can't sit between two figures,
  and a figure can't go behind an `under` prop. An octopus peering out of a shopping bag needs the octopus
  behind the bag and in front of the hall.
- **Treatment.** `style`, `saturate` and `degrade` apply per item or per panel, never to a group. Weather
  (backlog: "drawn as a layer over any background and the figures"), lighting from below for sinister looks,
  a dream tint and screentone have nowhere to live that covers several items.

## Out of scope
- New filters (`wobble`, `blur`, halftone). A layer takes the `saturate` and `degrade` items take today; each
  new filter is its own backlog item.
- Weather, lighting, emanations and screentone as features. Layers give them a place; drawing them is their
  own backlog items.
- A `z` per item. A layer of one item puts it anywhere in the stack.
- Lettering in layers. Balloons and captions stay outside the stack and are always drawn last, so the lint's
  reading of them doesn't change.
- Insets rebuilt as layers, and page layers drawn inside an inset. An inset keeps its own keys.
- Cast looks as layer patches. Cast files hold how a character looks; layers hold placement and treatment.
- A clip to an item's drawn outline (clip a layer to the print inside a frame). Stage 4 clips to a shape
  given in scene coordinates.
- Animation of any layer property.

---

## Stage 1 — one list of layers inside a panel   [done]
No new keys. The four fixed groups become an internal, ordered list of layers, so the later stages have one
place to change.
- [x] `_layers(ps)` in `spec.py` returns the panel's layers as `(name, z, items)`: `background` at 0,
      `under` at 10, `figures` at 20, `over` at 30, from the panel's keys — files: `src/comicspec/spec.py`
- [x] `_shot` draws the scene from that list, keeping today's `even_lines` calls: one over `background` and
      `under` together, one per figure with that figure's inks, and one over `over`.
- [x] `_types` (which fonts a page loads) reads background and prop types from the list, and `lint` reads
      figures from it, in place of the panel's keys, so neither can drift from what is drawn. `_types` still
      walks an inset's own keys — files: `src/comicspec/spec.py`
- Acceptance: every example byte-identical; the test suite passes unchanged; no change to
  `docs/spec-format.md` or the changelog.

## Stage 2 — page layers, panel layers and patches by `id`   [done]
- [x] `layers:` on the page: a mapping of name to `{z, items}`. Every panel draws them, except a screen
      close-up, whose scene is the screen.
- [x] `layers:` on a panel: a name the page has patches that layer; a new name adds a layer for that panel
      only. Refused on a screen close-up.
- [x] Items: a figure (it has `who`), a background (its `type` is in `BACKGROUNDS`) or a prop (its `type` is
      in `PROPS`). The two registries share no name today; a test keeps it that way.
- [x] `id` on any item. A figure's `id` defaults to its `who`, as it does now for balloons; a background or
      prop needs one to be patched. An `id` is unique across the page's and the panel's layers.
- [x] Merge rules, in `spec.py` beside the cast merge:
  - a layer's `items` given as a mapping patches items by `id`, one level deep, as a cast entry patches its
    `from:` file;
  - given as a list, it replaces the layer's items;
  - `null` against an `id` removes that item;
  - a patch may not change an item's `type` or `who`.
- [x] Errors name the panel, the layer and the `id`: an unknown `id`, a repeated `id`, a changed `type` or
      `who`, an item that is neither figure, background nor prop.
- [x] Layer names match `[A-Za-z0-9_-]+`, since Stage 4 puts them in clip ids; any other name is refused.
- [x] `z` read as the spec-input rule says: a finite number, refused if a bool, `nan`, `inf`, a string or
      `null`. Layers draw in `z` order; on a tie, in the order the page then the panel declare them, after
      the reserved layers.
- [x] `background`, `under`, `figures` and `over` are reserved layer names, built only from the panel's own
      keys, so every current spec keeps its meaning.
- [x] Rewrite `specs/maravillas.yaml` with two page layers that keep today's order: `set` at `z: 5` (the hook,
      then the stall, below the panel's `under`, which keeps the changing `turno`) and `octopus` at `z: 15`
      (below `figures`, so Valeria still draws over it). Each panel patches only what changes; panel 2, which
      shows neither hook nor octopus, removes the hook with `null` and gives `octopus` an empty list.
- [x] `docs/spec-format.md` (a Layers section with an example), CHANGELOG Added.
- Acceptance:
  - tests for each merge rule and each error, and `z` probed with `.nan`, `.inf`, `true`, `null` and a
    string;
  - the rewritten Maravillas draws the same PNG as before: ImageMagick's `magick compare -metric AE old.png
    new.png null:` (a one-off check, not a project dependency) reports 0 differing pixels. Its SVG may
    differ in the order of groups; if the pixels differ, that order changed what overlaps, and the stage
    isn't done;
  - every other example byte-identical;
  - the lint finds the same problems in Maravillas before and after.

## Stage 3 — range and treatment   [done]
- [x] `visible: false` in a panel's patch hides a page layer in that panel.
- [x] `panels: [3, 4, 5]` on a page layer limits it to those panels, counted from 1 as errors count them. A
      panel number past the page's last panel is refused.
- [x] `style` on a layer: the default style for its items, as a panel's `style` is today. An item's or
      figure's own `style` still wins.
- [x] `saturate` and `degrade` on a layer: one filter on the layer's group, written once by `saturate_defs` and
      `degrade_defs`.
- [x] `opacity` on a layer, 0 to 1: the group composited as one, so overlapping items don't show through each
      other. librsvg 2.63.4 does this in the PNG (checked 2026-12-05).
- [x] Each new key probed as in Stage 2; `docs/spec-format.md`; CHANGELOG.
- Acceptance: tests for each key's drawing and refusals; one scratch spec rendered to PNG and looked at, with
  a ghost layer at `opacity: .4` over two overlapping figures; every example byte-identical.

## Stage 4 — clip   [done]
- [x] `clip` on a layer: a rectangle `[x, y, w, h]` or a polygon of points, in scene coordinates. A window, a
      phone screen, a picture on a wall.
- [x] Clip ids scoped by shot and layer (`cp{i}-{name}`): `compose` names a panel's clip `cp{i}` today, and
      insets are shots of their own, so `i` is unique already.
- [x] Refusals as Stage 2; `docs/spec-format.md`; CHANGELOG.
- Acceptance: a test that two panels clipping a layer of the same name get distinct ids; a scratch spec with a
  layer clipped to a window, rendered to PNG and looked at; every example byte-identical.

## Stage 5 — blend and parallax   [done]
- [x] `blend` on a layer: `multiply`, `screen`, `overlay`, `darken` or `lighten`, written as
      `mix-blend-mode` on the layer's group. librsvg 2.63.4 draws `multiply` in the PNG (a yellow over a cyan
      square gave pure green, checked 2026-12-05); check the other four the same way, and in a browser.
- [x] Keep a blend inside its panel. A blended group mixes with everything beneath it up to the nearest
      isolated group, so a `multiply` layer must not darken the page background or the gutters. Check whether
      the panel's `clip-path` group isolates in librsvg and in a browser; if not, set `isolation: isolate` on
      the group of each panel that draws a blended layer, and on no other, so the examples stay
      byte-identical — files: `src/comicspec/layout.py`
- [x] `parallax` on a layer: how far it moves with the camera, 1 by default, 0 fixed to the panel. A pan only:
      the layer is drawn as if the camera's centre were `anchor + parallax × (centre − anchor)`, at the
      panel's zoom, so `even_lines` needs no change. `anchor` defaults to the camera centre of the first
      panel that draws the layer.
- [x] The lint maps a figure in a parallax layer through that layer's camera, not the panel's, so tails still
      find its head.
- [x] Refusals as Stage 2; `docs/spec-format.md`; CHANGELOG.
- Acceptance: tests for each blend value's markup and for the parallax camera; a scratch spec with a
  `multiply` layer over a panel on a dark page, its PNG showing the page background and gutters unchanged;
  a lint test with a speaker in a parallax layer; a scratch spec of three panels panning across a far
  backdrop at `parallax: .5`, rendered to PNG and looked at; every example byte-identical.

---

## Deviations
- 2026-12-05, Stage 1 — `_cast_name`, which finds a balloon speaker's cast entry, reads figures from the list
  too, through a `_figures` helper, since it read the panel's `figures` key as `lint` did.
- 2026-12-05, Stage 1 — A panel with several bad items now refuses the first in drawing order (background,
  `under`, figures, `over`); it used to check its figures first. A test pins the order, since Stage 2 reorders
  layers.
- 2026-12-05, Stage 1 — `_layers` takes no `where` yet: nothing in it can fail until Stage 2 adds checks that
  name the panel.
- 2026-12-05, Stage 2 — A panel's patch of a page layer can also change its `z`, so a panel can move a
  shared layer without redeclaring its items.
- 2026-12-05, Stage 2 — `id` is read on items of named layers only. An item in a panel's own `under` or `over`
  takes none, as before; a figure there keeps its `id` for balloons, and the uniqueness check covers it.
- 2026-12-05, Stage 2 — Two of a panel's own figures may still share a `who` with no `id`, as before; the
  uniqueness check covers every id that a named layer holds. From the code review of 5873608.
- 2026-12-05, Stage 2 — The Maravillas rewrite was checked first on a generated copy outside the tracked tree,
  then made by hand in a commit of its own to keep the spec's comments. Both drew 0 differing pixels against
  the old `examples/maravillas.png` (its PNG came out byte-identical), with the same (empty) lint; its SVG and
  HTML differ only in the order of groups.
- 2026-12-05, Stage 3 — Each panel's layers are read with a frozen `Shared` (the page's layers, the panel's
  number and the page's panel count), passed where Stage 2 passed the page's layers, so `panels` can be
  checked against the page.
- 2026-12-05, Stage 3 — `visible` is taken on a page layer too, so a layer can be hidden until a panel shows it;
  `panels` sets where a page layer is visible by default, and a panel's `visible: true` overrides it. `panels`
  is refused in a panel's patch and on a panel's own layer.
- 2026-12-05, Stage 3 — A patch's treatment keys are added to the page layer's, not put in place of them.
- 2026-12-05, Stage 3 — A figure's cast entry's `style` wins over its layer's, as it wins over a panel's.
- 2026-12-05, Stage 3 — A hidden layer's figures can't be a balloon's speaker, and the lint doesn't see them.
- 2026-12-05, Stage 3 — From the code review of 3a3298a: a screen close-up checks the page's layers too, so a
  page of screen close-ups can't hide a bad one; an error in a page layer's item names the page layer; and a
  treatment that changes nothing (`opacity: 1`), or a treated layer with no items, draws no group.
- 2026-12-05, Stage 4 — `clip` is part of a layer's treatment: a panel's patch can change it or lift it with
  `null`, and it goes round the layer's other treatment. A layer with nothing in it writes no clip path.
- 2026-12-05, Stage 4 — `_shot` takes its shot number from `render` (`len(shots)`), and its clip paths go to
  `compose`'s `<defs>` beside the panel's own `cp{i}`.
- 2026-12-05, Stage 5 — All five blend modes draw alike in librsvg 2.63.4 and Chrome 156 (a yellow layer over
  cyan and over the page). Chrome isolates a `clip-path` group and librsvg doesn't, so without isolation the
  PNG mixed a blend with the page background inside the panel; a panel that draws a blended layer gets
  `isolation: isolate`. The gutters were never touched, since the panel's clip bounds the blend.
- 2026-12-05, Stage 5 — `anchor` is a layer key as well as a default, and a panel's own layer anchors on its own
  camera. Default anchors are worked out once per spec, and only when some layer takes `parallax`, so a spec
  without one reads no camera early and its errors come in the same order. In a spec with one, a layer error
  in any panel is found before a camera or item error in an earlier one.
- 2026-12-05, Stage 5 — `parallax` is 0 or more (above 1 pans a near layer faster); `null` lifts a `blend`, as
  it lifts a `clip`. The clip stays with the panel's scene while the parallax layer moves inside it.
- 2026-12-05, Stage 5 — From the code review of a12d17e: `anchor: null` means the default anchor rather than
  none, and a shift too big for a float (a huge parallax times a far anchor) is refused, naming the layer.

## Decisions
- 2026-12-05 — The keys are `layers` and `id`, not `stack` and `as` — because figures already take `id`, and
  balloons find speakers by it.
- 2026-12-05 — A page layer can't be called `background`, `under`, `figures` or `over` — because letting a
  page layer of that name merge with a panel's list needs a rule for whether a panel's `under:` replaces the
  page's items or adds to them, and either answer surprises someone.
- 2026-12-05 — YAML anchors and merge keys are documented in `docs/spec-format.md` ("Repeating items across
  panels") as a separate change, before Stage 2 — because it costs a paragraph and helps every strip before
  page layers land.
- 2026-12-05 — The plan may close after Stage 2, with Stages 3 to 5 moved to the backlog until a strip needs
  them — because Stages 1 and 2 remove the repetition and fix the order on their own.

## Corrections
