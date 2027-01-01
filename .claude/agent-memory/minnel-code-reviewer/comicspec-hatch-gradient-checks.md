---
name: comicspec-hatch-gradient-checks
description: ink.Grade / graded_d (hatching over a shape's gradient) review checks: poke-out probe, surviving mutants, shape `s` scales the pen spacing
metadata:
  type: project
---

Reviewed 2026-12-31/2027-01-01 (feat/hatch-gradients, 125b895). Re-check the code's shape first. See [[comicspec-ink-scenery-checks]].

- **Probe that held:** a few hundred random `shape` gradients through `recoloured` (stepped palettes) and `hatch_fills`: no stroke end or run in a light band (76,000 strokes). Cost is small (0.2 s for a 6000-unit square).
- **Survived the tests then (tests added since):** dropping `stops[0][2] == 1` from `grades`' flat test; `ink` to `INK` in the graded strokes; either source of raggedness in `graded_d`. Copy `specs/` into the scratch tree too, or test_ink_scenery fails at baseline.
- **Pre-existing:** `shape_box` is in the shape's own coordinates, so `s` scales the hatch spacing and the BIG/SMALL class. Check with an `s: 5` shape.
- Not a fault: `#999` with `#999999` is one colour. `grades` puts each stop through `rgb` before `flat` compares them; a
  finding read from the code said otherwise, and a run refuted it.
