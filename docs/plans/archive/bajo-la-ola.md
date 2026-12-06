# Plan: Bajo la ola, a strip at the beach   (approved 2026-12-06)

**Status:** done (2026-12-06); `feat/bajo-la-ola` (Stages 1–5) merged into main

## Goal
A six-panel strip, `specs/bajo-la-ola.yaml`: Kai, a boy who surfs, watches surfers wait for waves on a grey
northern beach, day-dreams Hokusai's *Great Wave*, then crouches at the water's edge so that a ripple towers over
the headland as the print's wave towers over Fuji. It breaks over him, and a surfer wading out says he's the only
one who caught a wave all morning. The title is the literal sense of the print's own title, "under the wave off
Kanagawa".

## Out of scope
- A lying figure, hoods, shorts and bare feet as figure keys: the strip dresses Kai with the colour keys there are.
- Reflections of figures in wet sand.
- A generic `artwork` background for any scan: `greatwave` is the one user for now.

---

## Stage 1 — an overcast beach with a headland   [done]
- [x] `beach` takes `overcast` with grey colours, and `headland` (a long flat-topped headland with a white
      lighthouse, drawn anew: `port`'s is a low wedge) at a side — files: `src/comicspec/scenes.py`, `shore.py`
- [x] Wet sand: bands of the sky's light on the sand (`wet`), and lines of white water (`surf`)
- Acceptance: existing beach renders byte-identical; tests for the new keys and their refusals.

## Stage 2 — waves, a surfboard and surfers   [done]
- [x] `wave` prop: a small breaking wave at `x`, `y`, `w`, `h`, `stage` (`lap`, `rear`, `break`)
- [x] `surfboard` prop at `x`, `y`, `rot`, `length`, `color`, to place at a hand in `over`
- [x] `surfers` prop: distant figures sitting on boards along a line, from a seed
- Acceptance: tests for each key's refusals (`.nan`, `.inf`, `true`, `null`, a string); renders looked at.

## Stage 3 — the `greatwave` background   [done]
- [x] A claw wave, foam fingers, spray, a small Fuji and a sky in Prussian blue and buff, with a cartouche
      holding `title`
- Acceptance: tests for keys and refusals; a render looked at.
- Deviation: the first, stylised wave became `shore.curl`, so `wave`'s `rear` stage is a small great wave.
- Decision (2026-12-06): redraw the print by hand against a reference instead, in its own frame
  (`greatwave.py`). Each attempt is kept, code and render, outside the repo, as material for a later strip.

## Stage 4 — embedded scans (ADR 0001)   [done]
- [x] Decision (2026-12-06): relax the vector-only invariant for scans of quoted public-domain artworks,
      embedded as data URIs; drawings stay vector. ADR 0001; CLAUDE.md, README and docs/index updated.
- [x] `src/comicspec/art/` with the Met's scan and a README of sources; `art.scan`; package data
- [x] `greatwave` takes `source: drawn | scan`, the scan in the same frame
- [x] Tests: data URI, refusals, a README entry per scan, no example image outside a data URI
- Acceptance: existing examples byte-identical; panel 3 checked at 2x.

## Stage 5 — the strip   [done]
- [x] `cast/kai.yaml`: the look keys only, under the new name
- [x] `specs/bajo-la-ola.yaml`, rendered and each panel looked at at 2x
- [x] Docs, schema, examples, CHANGELOG, README gallery
- Acceptance: Definition of Done, met on 4a2b997; the review and its re-run found nothing outstanding.
- Deviation: the roadmap had no entry for this strip, so it has nothing to tick; README's gallery gains the strip.
- Deviation: Kai's bare feet are `shoes` in a skin colour, as there is no bare-feet key.
- Review (2026-12-06): no Critical findings. Fixed: panel 5's tail touched Kai's hair; the CHANGELOG lacked the
  strip; an unused helper; helpers copied between `shore`, `greatwave` and `collage` now shared, with the
  Bezier evaluator in `geometry.cubic`.
