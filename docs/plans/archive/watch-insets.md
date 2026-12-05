# Plan: inset panels, a digital watch prop, and watch-style lettering for `turno`   (approved 2026-12-05)

**Status:** done (2026-12-05)

## Goal
A panel can hold an inset: a small bordered panel in one corner with its own camera and scene. A `watch` prop draws a 1980s-style digital watch face for one, and `turno` shares the watch's lettering (Encode Sans Expanded, OFL 1.1) and its seven-segment digits.

## Out of scope
- Balloons and captions inside an inset; nested insets; a lint check for a balloon covering an inset.
- Insets fitted to slanted panels: an inset sits against the panel's bounding box.
- A real watch's trade dress: no maker's name, model number or water-resist badge; label text is the strip's own.
- `ticket` keeps Bangers.

---

## Stage 1 — one seven-segment drawer   [done]
- [x] Move `SEGMENTS` and the bar geometry from `market.py` to `segments.py`: `segments(cx, top, w, h, t, slant)` and `digits(text, x, top, ...)`, which refuses characters as `turno` does — files: `src/comicspec/segments.py`, `src/comicspec/market.py`
- [x] Add `S` (drawn as 5)
- Acceptance: examples byte-identical; existing turno tests pass unchanged.

## Stage 2 — Encode Sans Expanded   [done]
- [x] `fonts/encodesansexpanded/`: Regular and Bold TTFs and `OFL.txt`, from github.com/impallari/Encode-Sans
- [x] `WATCH_CSS` in `spec.py`, added by `fonts_css` only when a page draws a `turno` or a `watch`, insets included
- [x] `turno`'s label in Encode Sans Expanded Bold
- Acceptance: tests for the font condition; a PNG render shows the font.

## Stage 3 — the `watch` prop   [done]
- [x] `watch.py`, registered in `scenes.py`: case, strap stubs, buttons, bezel, LCD with `time`, `seconds`, `day`, `date`, `pm`, `label`, `legends`
- [x] Refuse a bad `time` or `seconds`
- [x] `docs/spec-format.md` and CHANGELOG
- Acceptance: tests for the digits shown and each option; a render looked at.

## Stage 4 — inset panels   [done]
- [x] `layout.inset_panel` places a rectangular panel in a corner of its parent's bounding box
- [x] `render`'s panel body becomes `_shot`, used for panels and insets; an inset is composed right after its parent
- [x] Refusals: unknown key, balloons or captions, nested inset, bad corner, size out of range
- [x] `docs/spec-format.md` (Insets) and CHANGELOG
- Acceptance: placement, clipping, order, style and refusal tests; a spec without insets renders byte-identical; mutants on placement, order and the font condition killed.

## Stage 5 — analogue faces for `watch`   [done]
- [x] `face: roman | arabic` beside the default `digital`: a round case with lugs and a crown, a dial with a minute track, numerals (Roman in Fraunces, with IIII; Arabic in Encode Sans Expanded) and sword hands, and a red seconds hand when `seconds` is given
- [x] `strap` for any face, `dial` for an analogue one; the digital-only keys refused on an analogue face, `dial` on a digital one
- [x] `docs/spec-format.md` and CHANGELOG
- Acceptance: the digital face draws byte-identically to Stage 3's; tests for numerals, hand angles, the seconds hand, colours and refusals; mutants killed; a render looked at.

---

## Deviations
- 2026-12-05, Stage 3 — three side buttons (two left, one right), as the genre's watches have, not four; the label gets its own row above the legends and shrinks to fit the face.

## Decisions
- 2026-12-05 — Stage 5 added after Stage 4 on request, so a strip can show a watch moving on through the ages as a wait drags on; on this branch so one review covers it.
- 2026-12-05 — A general inset (own camera, background, props, figures) rather than a watch-only overlay — because close-up inserts are a common comics device and the scene machinery already exists.
- 2026-12-05 — Bundle Encode Sans Expanded for PNG renders, as the other fonts are — because PNGs are drawn with the fonts in `fonts/`.

## Corrections
- 2026-12-05 — Maravillas's panel 5 seated pose read as a broken hip (caught by the user): the seat curve in `figure.seat_d` assumes hanging legs, so the strip sets `seat: 0`.
- 2026-12-05 — In Maravillas, captions hid stall boards and the panel 1 burst nearly touched the turno board, after the PNG had been reported as looked at (caught by the review).
- 2026-12-05 — Maravillas's subtitle ("Cuatro relojes") and alt text no longer matched the strip when it was published (caught by the review).
- 2026-12-05 — `watch` let `w: .inf` through and crashed on a `label` that isn't text: the same gap as `_cam`'s nan and inf, fixed earlier the same day.
- 2026-12-05 — `segments.py` and `watch.py` were not added to CLAUDE.md's "Layout of the code" (caught by the review).
- 2026-12-05 — A commit hash was quoted that no tool output had given (1d1f0b7; the commit was a8eded1).
