# Plan: Al revés / Role Reversal   (approved 2026-12-05)

**Status:** done (2026-12-05) — Stages 1 to 6, reviewed and merged, with a battery and the thinking ring added after review

## Goal
Make Al revés (roadmap item 3): Tom asks Claudia to refactor a billing module, she turns the session round and
asks him question after question while his usage meter fills, until a 429 banner stops him and he answers like
an assistant. The renderer gains a usage meter and banner on a screen, a scrolled chat, a person on a screen's
answering side, head pitch, and a `chair` prop.

## Why
- A screen's rows stack top-down and refuse to overflow, so eight short lines need a tier about 520 px high.
- A screen's `who` must be an AI, so the chat can't be turned round.
- No figure can look down, and nothing draws a meter, a banner or a chair.

## Out of scope
- Hip rotation: its own plan after this one (decided 2026-12-05). Tom sits behind the desk on the `chair`,
  lowered, the desk hiding his legs.
- Animated meters; a person's `state` on a screen; scrolling the chat on a figure's held phone.

---

## Stage 1 — usage meter and limit banner   [done]
- [x] `meter: <0-100>` on `screen:`: a bar with its percentage in the chat font, in the title bar left of the
  icons with a `window`, else in the screen's top-right corner; green, amber past 70, red past 90 — files:
  `src/comicspec/screen.py`, `src/comicspec/spec.py`
- [x] `banner: <text>`: a strip across the top of the screen, below any title bar, in a red that carries white
  text at 4.5:1; chat rows start below it; too long for the screen is an error
- [x] The title's fit check counts the meter's width; `fonts_css` loads the chat font for a meter or banner
- [x] Checks per `.claude/rules/spec-inputs.md`; tests; `docs/spec-format.md`; CHANGELOG
- Acceptance: meter at 0, 41 and 100 in light and dark, and a banner on each device, rendered and looked at;
  pytest, mypy and ruff clean; examples byte-identical.

## Stage 2 — scrolled chat   [done]
- [x] `scroll: true` lays rows from the bottom up; rows wholly above the top are dropped, a row partly above is
  clipped to the screen below the bar and banner (`cs{i}` in the panel's clips)
- [x] The lint skips dropped and clipped rows; `scroll` must be a bool
- Acceptance: eight rows in a 320 px tier, scrolled, rendered and looked at.

## Stage 3 — a person on the screen   [done]
- [x] `_screen` takes a person as `who`, drawn as a small head beside their lines (`figure.portrait`); the
  AI's lines go to the asking side; `state` with a person is an error
- [x] `wrong_language` checks the person's chat lines
- Acceptance: Tom's head beside his lines, Claudia's on the right, rendered and looked at.

## Stage 4 — head pitch   [done]
- [x] `pitch:` on a person, -40 to 40 degrees, positive looks down; feature latitudes, the cap line, fringe and
  ears move with it; `mouth()` and `head_outline` follow; moods may set it
- Acceptance: pitch -30, 0 and 30 at four yaws rendered and looked at; tails still reach the mouth.

## Stage 5 — `chair` prop   [done]
- [x] An office chair, side or three-quarter, its back showing above a desk
- Acceptance: rendered behind a desk with a lowered figure and looked at.

## Stage 6 — the strip   [done]
- [x] `specs/al-reves.yaml`: four panels as roadmap item 3, panel 2 scrolled at `meter: 87`, panel 3 Tom pitched
  down, panel 4 `who: tom` with the 429 banner at `meter: 100`
- [x] Title, subtitle, alt, reference comments; examples; README; roadmap item removed; backlog items deleted
- Acceptance: each panel cropped at 2x and checked against the Definition of Done's visual list.

## Deviations
- 2026-12-05, Stage 1 — Without a title bar the meter takes a strip of its own across the top of the screen,
  under any banner, so the person's first line on the right can't run into it.
- 2026-12-05, Stage 2 — Scrolled-out rows are kept and clipped rather than dropped, so a screen panel's
  balloons stay one to one with its rows; the lint skips any row above the top of the chat. A scrolled chat
  sits at the bottom of the screen even when it would fit.
- 2026-12-05, Stage 3 — A cephalopod as a screen's `who` is an error; the portrait is drawn plainly (no
  tilt, drift, wobble or degrade), as an app's avatar would be.
- 2026-12-05, Stage 4 — Pitch splits by the head's yaw: a face turned to the reader moves each feature by
  its depth (`nod`: eyes, brows, glasses, blush, nose and mouth each at their own), and a profile turns in the
  picture plane about the neck, weighted by sin(yaw)·|sin(yaw)| so a three-quarter head nods mostly by its face.
  The ears move half as far, the hairline and bangs move down with the face, and the cap's outline shortens to
  a raised hairline. A nodding face's eyes and brows are clipped to the head's outline (`hd<hash>`), since
  looking up at three-quarters carries the far brow past the narrowing head.
- 2026-12-05, Stage 5 — The chair is drawn side on only, with `x`, `seat`, `back`, `facing` and `color` in place of
  the planned `y`, `h` and `yaw`: it stands on the floor, and a three-quarter view would need the hip rotation
  this plan leaves out. A 10**400 probe found `collage._number` overflowing in `math.isfinite`; it now checks the
  range alone, which refuses nan and inf too.
- 2026-12-05, Stage 6 — Panel 2's meter reads 87, as the roadmap's script has it, not 41: amber before panel 4's
  red 100. Its chat opens with Tom's request and Claudia's reply scrolled off the top. Panel 4's question from
  Claudia is "Should the invoices round up or down?", so Tom's answer misses it. The page's `lang` is `en`, the
  strip's only language, with the subtitle and alt text in English.
  Panel 1 tells the time on an inset of Tom's watch, a Roman face at 23:40, in place of a caption.
- 2026-12-05, after review — `battery: <0-100>` on a screen draws a charge left in the meter's place, red at
  20 or less; panel 4 shows Tom's at 4% instead of a meter at 100, so his own charge is what has run out.
- 2026-12-05, after review — `thinking:` on a person or a cephalopod rings the head with an animated spinner of
  dots in a near-horizontal plane at the forehead, turned and tipped by the head (`thinking.py`); panel 3 rings
  Tom's slumped head with it, so the swap begins before the last panel.

## Decisions
- 2026-12-05: hip rotation gets its own plan; Tom sits on a `chair` here.

## Corrections
