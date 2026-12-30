---
name: comicspec-review-figure-checks
description: "Checks for figure, lettering and spec-value changes: SVG string regexes, head() yaw cuts and draw order, pose grounding, lettering asterisks, balloon tails, lint geometry, YAML numbers"
metadata:
  type: project
---

Split from [[comicspec-review-checks]] on 2026-12-16 (first noted 2026-12-04). Re-check the code's shape before trusting a detail.

## Figures

**Regex post-processing of SVG strings** (`wobble`, `flatten`, `even_lines`, `degrade_defs`). Limbs, skirt legs and the cigarette are two stacked strokes on the same `d` (outline wider, fill on top), and a width rewrite must vary them as a pair. Not every same-`d` pair is outline-under-fill: `_brow` with `halo` draws a skin band under an ink brow, so a rewrite keyed on the first tag's colour skips the ink on top. To audit a rewrite, render all specs and sheets on both trees, parse each `clip-path` group with ElementTree, zip elements in order and classify every changed and unchanged `stroke-width` by stroke, fill and pair (a regex split on `</g></g>` cuts scenes short). Ids built from user numbers stay safe only while those numbers are validated.

**Yaw thresholds in `head()`** (pony tail and tie, glasses bridge, ears, `face_vis`: each a cut on `H`, which is `hyaw` when set, not yaw + hyaw). Judge one by rendering `figure()` at a row of yaws (0, the strips' real values from `grep yaw specs/*.yaml`, then 5° steps across the cut) and cropping the heads at 2x. A test with only far-off yaws doesn't pin the cut.

**Heads from behind** (2026-12-30, `face_points`). Tabulate how far the hull's points pass `RH` per shape, yaw and pitch on base, tip and the last tag: a change that hides a jaw looking up can also show one looking down. From directly behind, `pitched` gives no turn, so the head as a whole doesn't nod.

**Sign of a nod by view** (2026-12-30, `ear_height`). `pf` changes sign at cos H = 0, but `face_vis` cuts at cos H = -.25. Anything that picks a direction by view: tabulate it at yaw 95, 100, 104, 105 and pitch ±40, for the wrong sign in that band and a jump at 104.5. `BEHIND` in `tests/test_head_back.py` starts at 110.

**Features moved in `head()`'s draw order.** Render each with what `face()` draws after it: glasses (a band has cut the rim) and `blank` / `cutout: back` (blank keeps `brows`).

**Expression overrides vs `blank`.** `blank: true` and `cutout: back` call `head()` with `eyes="none"`; any rule that rewrites the eyes must skip "none".

**Pose mutations vs grounding.** `grounded()` uses `rested()` so feet stay on the ground under degrade. A new pose mutation in `figure()` must be reflected in `grounded()` and `mouth()`, and cutouts pass `ground=None` to the inner figure call so they aren't placed twice.

**Unknown keys.** `figure()` called directly drops unknown kwargs silently (a spec refuses them), so a test calling it with a misspelt key tests nothing.

## Lettering and lint

**Lettering asterisks** (probed). A grawlix's asterisk between two non-letters is literal in `wrap` and `tspans` (`#@*%!` stays whole). A lone opening asterisk before a word is still taken as emphasis: `wrap("*SEE NOTE", 40)` closes it, and `tspans("*SEE NOTE", …)` on an unclosed part drops its last character ("SEE NOT"). Test a lettering change with a grawlix, a footnote asterisk, and a grawlix between two emphasised runs.

**Balloon tail geometry** (`balloon()`). A test over directions with one balloon shape misses the flat case: sweep text width (a one-line balloon about 480 wide is the stress case), target distance, and angles near 0° and 180°, and count edge crossings outside the ellipse body. Also sweep targets inside the balloon and exactly on its outline (`(cx+rx, cy)`): the base's pull direction has flipped and divided by zero there before. `dashed` balloons fill and stroke each shape in turn, so a tail base inside shows as dashes: render one when the base moves.

**Lint geometry** (`lint.py`). The lint measures heads with `figure.head_silhouette`; `head_outline` frames cameras only. Check either against the drawn head by composing the figure's SVG transforms (outer translate/scale, the lean `rotate`, the head group) over random poses. Cutout outlines ignore `tilt`/`lean` though the inner figure keeps them. Run `spec.lint` on synthetic specs (AI on a phone, chat, burst, offpanel, cutouts, a borderless panel) for raises. A speaker's tail stops HEAD_GAP short of its own head; `tail_to` tails and other figures' heads are not avoided.

**Captions and errors.** `caption_layout` raises ValueError on overflow and when `fit` bottoms out at size 5. The CLI adds the spec's name as a note on a render error (`cli.py`, `add_note`) and re-raises, so the user still sees a traceback (read 2026-12-13).

## Spec values

**Numbers from YAML** (`.claude/rules/spec-inputs.md`). A `<= 0` or range check lets `.nan` through and often `.inf`; `not w > 0` catches only nan. Probe both, plus `true`, `null` and a string; a `str(x)` fix draws `null` as "None". YAML reads an unquoted `3:45` as 225. Still open (probed): a balloon's `size: .inf` hangs a render, `size: .nan` and `width: "x"` raise unnamed errors, and `camera: [x, y, 1e300]` hangs the lint. Give any probe script a SIGALRM guard.
