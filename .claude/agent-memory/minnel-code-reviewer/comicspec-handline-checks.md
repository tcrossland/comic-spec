---
name: comicspec-handline-checks
description: "handline.py (`hand`) and any pass that re-parses finished panel SVG: animation replay and parents, unwrapped groups, seeds, probe recipes"
metadata:
  type: project
---

`handline.drawn` re-serialises a whole panel through ElementTree when any part of it has `hand`. Reviewed 2027-01-01 on feat/drawn-line (35b1321); re-check the code's shape.

**Both Criticals found there came from the round trip, not the drawing.** Two earlier reviews looked only at lines and PNG stills, which can't show either.
- `motion.replay`'s `ANIMATION` regex matched only `<animate .../>`; ET writes `></animate>`, so click-to-replay went.
- `_walk` unwrapped every `<g>` with no attributes, including `motion`'s bare wrappers, so an `<animate>` moved onto the parent group.

**How to apply** to this or any later post-processor of finished art (rewrites, minifiers, new passes): on every strip, with the pass on and off, compare (1) `.click` counts, (2) each animation's parent tag, attributes and child count, (3) duplicate ids with the pass on alternate panels (`spec._once` dedupes by exact text). Try an item-only key too: it rewrites the whole panel.

Also probed and fine at 35b1321: the two low-key room copies match, hatching is detected, huge zoom is bounded, no stroke is inherited from a group. Open and minor: copies from a scatter or a moved prop wobble alike; `launch_tower`'s arm marks taper as hatching.
