---
name: comicspec-scene-checks
description: Review checks for new backgrounds and props in comicspec scenes.py: stepped loops leaving slivers, opacity rounding (f, _op), second views such as datacentre outside, surviving mutations (count-only and placement tests), SMIL, backlog line removal, stage headers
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

**Backlog line when an item ships.** `docs/backlog.md`'s header says to delete an item's line when it ships and its outcome goes in CHANGELOG. Stage 2's feature commit (92677bf) deleted its line; check each stage's branch does, and that the plan's stage header moves to `[done]` (Stage 2 did that in a separate plan commit before review). Not every plan keeps this: in 0.7.0 (checked 2026-12-05) the plan commit c1c7e36 dropped Site headings' line, but More faces (Expressivity) and Moods shipped with theirs still under `### 0.7.0`; flag it per branch, and say the earlier stage's is pre-existing.

**New props** (feat/quantum-props at e3ba94c, 2026-12-05). Copy the tree to scratch (`git archive HEAD | tar -x`), keep an untouched copy of `scenes.py`, and run one-line mutations with `PYTHONPATH=<copy>/src pytest -q tests` (whole suite under 1 s). Count-only tests ("2 of 3 links whole") miss *which* one: `broken == i + 2` survived while `== i` was caught only because the default `broken=0` then snapped link 0. Placement (`translate(x y)` ignored), scale ignored, sub-parts removed (cables, rods, chip, arrowheads), narrowing vs widening, and the qubit's phi depth term (tests used phi 0/180 only, where sin phi is 0) all survived; ask for one cheap test per documented claim. Props validate enumerations and counts but not numbers or bools (`sign`, `phone`, `padlock`), so don't flag missing number checks as inconsistent. `scenes` → `ai`, `held` imports are cycle-free (`ai` imports only geometry). An empty `### <version>` heading in the backlog's Next is normal until the release commit drops it (0.2.0's went in d32ed50). Stage headers: the stage's own branch marks it `[done]` and the next `[current]` (Stage 3 did, in 89abcb2). Re-review at ce55b39 (2026-12-05): all fixed; a shared constant (`ai.MONITOR_SCREEN`) is checked byte-identical by hashing `_device("monitor", INK)` from `git archive` of both commits. Still surviving: the qubit's shaft guard (`hypot > hl` → `True`); the arrowhead's 9 px cap is caught only by accident (uncapped, the phi-90 case at r 40 loses its shaft).

**User text on boards** (feat/market at cff3c14, 2026-12-05). A board sized from one string but carrying another overflows: `turno` sized its box from `number` only, so a long `label` spilled out; the back-row name boards in `market` were a fixed 110 wide for any `signs` entry. `scenes.sign` sizes by `.62*size` per character; compare each new board with that and render a 25-character value. Check a list key given as a bare string (`signs: FRUTAS` drew one letter per board; `produce` and `sign` wrap a str) and a YAML number in a text key (`_html.escape(7)` raises AttributeError; `str()` first, as `number` does).

**Low zoom and colour keys.** Render a background at zoom .4 in a wide panel: lines drawn past their fill (market's floor tiles fan out over the page colour) and a repeat that overshoots `RIGHT` (the last back stall) show there. `geometry.mix` passes named colours through, so a fade towards `wall: white` silently does nothing.

**Mutation harness.** `git archive <commit> | tar -x -C <scratch>/tree`, then run the venv's python with `PYTHONPATH=<tree>/src` (it beats the editable install) and `-p no:cacheprovider`; sanity-kill one mutation first. Whole suite ~7 s (1491 tests, 2026-12-05), so ~30 mutants with `-x` take 3 min. Don't mutate a value to a constant a test passes in (`cx = 100 + …` "survived" because the test used `x=100`). On market.py at cff3c14, 14 of 14 survived; at b1ffd87 all of that kind were caught.

**Scale wrappers** (`market._scaled`, `scenes.padlock`; 2026-12-05). `scale({f(s)})` rounds to one decimal: s under .05 draws `scale(0.0)` (invisible) though validation says "above 0", and 1.25 draws 1.2 while `even_lines` divides by 1.25. Tests checked `startswith('<g transform="translate(')` and `scale(2.0)` only, so moving the anchor (`translate` values, the `(x, y)` passed in) survived; ask for an exact transform string. Render panels at s 2 and 4 with a cast member: the scaled prop's ink should match the counter's.

**Scratch renders with cast `from:`.** Spec cast lookup walks up parent folders for `cast/`, and the shared scratchpad has a stray `cast/` of its own: make a fresh `mktemp -d` folder holding `specs/` and a `cast` symlink to the repo's, and never `ln -s` onto an existing folder name (it nests the link inside).

**`over:` props that hide what's below a line** (`molten`, `duvet`; feat/foundry at 3652b6f, 2026-12-05). A fixed bottom (`foundry.BOTTOM = GROUND + 80`, duvet's `GROUND + 60`) is not "past any panel": camera zoom has no floor, so the visible bottom is `cy + bh/(2*zoom)`. `[310, 300, .6]` in a 300-high tier showed a sunk figure's legs under the pool. Render a figure sunk to the documented depth under a low camera before accepting "any depth". Also check the prop's translucent glow isn't wider than its opaque body below the line.

**Mutation claims in commit bodies.** feat/foundry's body said every one-line mutant was caught bar one; 12 of 15 tried survived (decor removals, SMIL `values` not ending where they start, ripple amplitude past the pool's edge, glow order). Re-run a handful rather than citing the claim; the harness above took 40 s for 15 mutants on the whole suite. The fix (5602eb0) said "17 mutants, the reviewer's survivors among them, all fail"; decor removals (windows, columns, crust, shimmer, kerb stripes, ladle bucket) and a shortened floor or kerb still survived. Ask for the claim to name which mutants were run.

**Hall width vs zoom.** A fixed `LEFT, RIGHT` span (foundry -400..1020) holds only while `bw/(2*zoom)` is under 710: a 1000-wide panel at zoom .7 or lower shows the page colour beside the hall, whatever a `BOTTOM` comment says about zoom .2. Pin both directions when a fix claims a zoom.

**Originality of effects.** Grep the diff and commit messages for game and brand names with `grep -iE`; "halo" matches "cephalopod", so read each hit.

**Market tweaks** (feat/maravillas-faces at ab7b866, 2026-12-05). Bool keys (`awnings`, `awning: str|False`) refused with isinstance checks and probed with nan/inf/None/str/1; a new font on a board needs checking against `spec.FONTS_CSS` (Fraunces 600 is loaded). Check burst/balloon tails against name boards (the VERDURAS board edge) and an inset's top edge against hung props in the render.

Related: [[comicspec-review-checks]], [[comicspec-plan-checks]], [[comicspec-backlog-checks]]
