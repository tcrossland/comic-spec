---
name: comicspec-scene-checks
description: "Review checks for backgrounds and props in scenes.py, on the drawing: stepped loops leaving slivers, opacity rounding, second views, SMIL, low zoom, scale wrappers"
metadata:
  type: project
---

Checks for new drawing in `src/comicspec/scenes.py` (first noted 2026-12-05 on feat/datacentre at 010ed35; re-check the code's shape before trusting a detail).

Split by topic on 2026-12-16; the rest is in [[comicspec-scene-prop-checks]], [[comicspec-scene-test-checks]].

**Stepped loops.** A `while z < far` loop stepping a fixed width with `min(z + step, far)` leaves a sliver last segment when the range isn't a multiple of the step. Print each segment's extent with a `python -I` script, then check every per-segment offset (`z + .18 + …`) against the segment's own end: in `datacentre` the 7th rack per side was 0.1 deep, its 11 lights sat past the end wall's depth and drew over the end wall and the open vault door, and its unit lines were zero-length (round-cap dots). A test counting "seven racks" pinned the bug. Look at a zoom of 4 to 6 on the segment ends.

**Opacity and other fractions through `f()`.** `geometry.f` rounds to one decimal, so `opacity=f(amount * k)` goes to "0.0" for small amounts and steps in 0.1; a "thickens with amount" test comparing 0.4 with 1 can't see that.

Since 6aa67eb smoke opacities go through `scenes._op` (two places), but layer coefficients go down to .26, so `miasma` under about .02 still draws some layers at "0.00" inside (32 of 73 at .01); a "faintest" test at .05 doesn't probe that. Find the threshold with a `python -I` loop over amounts.

**Second views of a background** (`datacentre(view="outside")`, 2026-12-05). Check draw order against depth: effects appended last (the loading-bay seep) land over a fence that stands in front of them. Check the docstring against what is drawn ("windowless" over three lit windows). Tests that check only a colour present (`#F2D27A`) can be met by another feature of the same colour; ask for one marker per feature. Render at zoom .7 and 3 as well as 1, with a person and an octopus.

**SMIL in backgrounds.** Check `fill="freeze"`, no `repeatCount`, `dur` at most 5 s, and that the frozen last frame equals the first (`values` ending where they start) so the PNG matches. No ids were used (2026-12-05), so two panels can't collide; check any new `id=` against `PATTERNS` and `degrade_defs`.

**Low zoom and colour keys.** Render a background at zoom .4 in a wide panel: lines drawn past their fill (market's floor tiles fan out over the page colour) and a repeat that overshoots `RIGHT` (the last back stall) show there. `geometry.mix` passes named colours through, so a fade towards `wall: white` silently does nothing.

**Scale wrappers** (`market._scaled`, `scenes.padlock`; 2026-12-05). `scale({f(s)})` rounds to one decimal: s under .05 draws `scale(0.0)` (invisible) though validation says "above 0", and 1.25 draws 1.2 while `even_lines` divides by 1.25. Tests checked `startswith('<g transform="translate(')` and `scale(2.0)` only, so moving the anchor (`translate` values, the `(x, y)` passed in) survived; ask for an exact transform string. Render panels at s 2 and 4 with a cast member: the scaled prop's ink should match the counter's.

**`over:` props that hide what's below a line** (`molten`, `duvet`; feat/foundry at 3652b6f, 2026-12-05). A fixed bottom (`foundry.BOTTOM = GROUND + 80`, duvet's `GROUND + 60`) is not "past any panel": camera zoom has no floor, so the visible bottom is `cy + bh/(2*zoom)`. `[310, 300, .6]` in a 300-high tier showed a sunk figure's legs under the pool. Render a figure sunk to the documented depth under a low camera before accepting "any depth". Also check the prop's translucent glow isn't wider than its opaque body below the line.

**Hall width vs zoom.** A fixed `LEFT, RIGHT` span (foundry -400..1020) holds only while `bw/(2*zoom)` is under 710: a 1000-wide panel at zoom .7 or lower shows the page colour beside the hall, whatever a `BOTTOM` comment says about zoom .2. Pin both directions when a fix claims a zoom.

Recurred 2026-12-22 (`city`, `rain`: "a camera at zoom 0.5 or more" is false for a full-width panel; render one).

**Night scenes.** A default-ink `P()` stroke (a mast, a tank's legs) vanishes against a near-black sky, the more so
under a palette that maps sky and ink to one tone, leaving lights and tanks floating (`city._near`, 2026-12-22).

Related: [[comicspec-review-checks]], [[comicspec-plan-checks]], [[comicspec-backlog-checks]]
