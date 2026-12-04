---
name: comicspec-scene-checks
description: Review checks for new backgrounds and props in comicspec scenes.py: stepped loops leaving slivers, opacity rounding (f, _op), second views such as datacentre outside, surviving mutations, SMIL, backlog line removal
metadata:
  type: project
---

Checks for new drawing in `src/comicspec/scenes.py` (first noted 2026-12-05 on feat/datacentre at 010ed35; re-check the code's shape before trusting a detail).

**Stepped loops.** A `while z < far` loop stepping a fixed width with `min(z + step, far)` leaves a sliver last segment when the range isn't a multiple of the step. Print each segment's extent with a `python -I` script, then check every per-segment offset (`z + .18 + …`) against the segment's own end: in `datacentre` the 7th rack per side was 0.1 deep, its 11 lights sat past the end wall's depth and drew over the end wall and the open vault door, and its unit lines were zero-length (round-cap dots). A test counting "seven racks" pinned the bug. Look at a zoom of 4 to 6 on the segment ends.

**Opacity and other fractions through `f()`.** `geometry.f` rounds to one decimal, so `opacity=f(amount * k)` goes to "0.0" for small amounts and steps in 0.1; a "thickens with amount" test comparing 0.4 with 1 can't see that.

Since 6aa67eb smoke opacities go through `scenes._op` (two places), but layer coefficients go down to .26, so `miasma` under about .02 still draws some layers at "0.00" inside (32 of 73 at .01); a "faintest" test at .05 doesn't probe that. Find the threshold with a `python -I` loop over amounts.

**Second views of a background** (`datacentre(view="outside")`, 2026-12-05). Check draw order against depth: effects appended last (the loading-bay seep) land over a fence that stands in front of them. Check the docstring against what is drawn ("windowless" over three lit windows). Tests that check only a colour present (`#F2D27A`) can be met by another feature of the same colour; ask for one marker per feature. Render at zoom .7 and 3 as well as 1, with a person and an octopus.

**Surviving mutations.** An end wall moved back from the last rack survived the light test; ask for a test that the wall's edge meets the last rack's far edge.

**SMIL in backgrounds.** Check `fill="freeze"`, no `repeatCount`, `dur` at most 5 s, and that the frozen last frame equals the first (`values` ending where they start) so the PNG matches. No ids were used (2026-12-05), so two panels can't collide; check any new `id=` against `PATTERNS` and `degrade_defs`.

**Backlog line when an item ships.** `docs/backlog.md`'s header says to delete an item's line when it ships and its outcome goes in CHANGELOG. Stage 2's feature commit (92677bf) deleted its line; check each stage's branch does, and that the plan's stage header moves to `[done]` (Stage 2 did that in a separate plan commit before review).

**Originality of effects.** Grep the diff and commit messages for game and brand names with `grep -iE`; "halo" matches "cephalopod", so read each hit.

Related: [[comicspec-review-checks]], [[comicspec-plan-checks]], [[comicspec-backlog-checks]]
