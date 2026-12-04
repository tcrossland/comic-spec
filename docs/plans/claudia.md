# Plan: Claudia, an AI cast member   (approved 2026-12-04)

**Status:** in progress — all stages built; review findings applied, awaiting merge

## Goal
Add Claudia to the shared cast: an AI assistant drawn as a small mark on a device's screen or floating in the ether, who speaks in chat balloons and whose blunders look exactly like her answers.

## Out of scope
- A strip introducing Claudia: the sheet shows her; a strip is roadmap work.
- A "blundering" state or any visual cue for a mistake: hiding them is the character.
- Moving each lettering font's CSS into one table: a backlog item of its own.

---

## Stage 1 — AI cast members, drawn   [done]
- [x] `ai.py`: `ai_figure` draws the mark (`mark` colour, `device: phone | laptop | monitor | ether`, `state: idle | thinking | answering | confident`) and `ai_voice` gives the tail's target; bad values raise — files: `src/comicspec/ai.py`
- [x] `render()` dispatches drawing and tail aim on `kind: ai`; any other `kind` is an error — files: `src/comicspec/spec.py`
- [x] `screen: <name>` on a figure holding a phone draws that member's mark on the phone, and a `speaker` on a held phone aims there — files: `src/comicspec/spec.py`, `src/comicspec/figure.py`
- Acceptance: tests for each `device` and `state`, bad values, tail aim and the held phone; strip examples byte-identical.

## Stage 2 — chat balloons   [done]
- [x] `kind: chat`: rounded rectangle, sentence case, a bundled OFL sans, a short wedge tail or none — files: `src/comicspec/lettering.py`, `src/comicspec/spec.py`, `fonts/`
- [x] Licence read from the font's own name table and upstream `OFL.txt`; wrap width measured
- [x] `docs/lettering.md`: chat balloons keep sentence case
- Acceptance: tests for case, shape, family, tail and CSS; mutation check on case.

## Stage 3 — her sheet, cast file and docs   [done]
- [x] AI sheets: card, four states, four devices — files: `src/comicspec/sheet.py`
- [x] `cast/claudia.yaml`, `examples/cast/claudia.{svg,png}`, README cast line
- [x] `docs/spec-format.md`, `CLAUDE.md`, `CHANGELOG.md`
- Acceptance: Definition of Done, including the review on the final branch diff.

---

## Deviations
- 2026-12-04, Stage 1 — the AI docs in `docs/spec-format.md` and the changelog line landed with Stage 1, not Stage 3: each change carries its own docs and changelog line.
- 2026-12-04, Stage 1 — the setting key is `device:`, not `on:`: YAML 1.1 reads a bare `on` key as the boolean true.
- 2026-12-04, Stage 1 — tails aim at the mark itself on every device, not the screen's lower edge: a balloon above a laptop would otherwise aim through the screen, and tails stop at 55% anyway.

- 2026-12-04, review — the review of `feat/comic-lettering..feat/claudia` at 72602c4 found no Critical issues. Its two Warnings are fixed: chat tails now leave from the straight part of an edge, clear of the rounded corners, and the spinner turns three times (3.6 s) instead of forever. Of its suggestions, AI members now refuse a person's keys, a figure-level `screen:` needs a phone, the sheet's page constants are named once, a cast file that isn't a mapping is an error, and CLAUDE.md and the README cover chat case, animation and AI sheets.
- 2026-12-04 — added at the user's request after the plan: orange for Claudia, the thinking spinner, and a strip introducing her (built on this branch).
- 2026-12-04 — the strip is `specs/presento.yaml`. Her arithmetic answer is 404 (not found) rather than the correct 391, at the user's request, so she makes two unnoticed mistakes; the glasses are still the last panel's. Valeria (a new public cast member, at the user's request) and Ren play the humans. To draw it in black and white the café gained `mono: true`, and Valeria overrides six colours in the spec (Ren too, once his cast file took ordinary colours); the table prop is still brown, which the strip-style backlog item covers.
- 2026-12-04, review — the review of `d06b9d8..4a23cdf` found no Critical issues. Its Warnings: the strip commit's record had been rewritten for the recast (restored, with a record for each tree); the README and strip comment called Claudia's mark the only colour (now naming the laptop and table too); and Valeria's language, left for the user to confirm (kept). Its suggestions are applied: tails moved off hair in panels 1, 3 and 4 (panel 3's two lines swapped so they read left to right, and panel 4's clock left off with the café's new `clock: false`), the panel 1 tangent, a mono café refusing colours it would ignore, the mono test covering strokes, and a comment on Valeria's grey skin.

Definition of Done record, at the tree of the review-fix commit: `.venv/bin/pytest -q` 237 passed; `.venv/bin/comicspec render specs/*.yaml -o out/` 6 pages; the six strip examples and the four human sheets byte-identical to their committed files; Claudia's sheet differs only in the spinner's `repeatCount`.

Definition of Done record, at the tree of the strip commit: `.venv/bin/pytest -q` 239 passed; the build renders 7 pages; the six earlier strip examples byte-identical after the café's `mono` change (fabf119); `examples/presento.png` looked at: faces clear, tails on their speakers, balloons off the borders, Tom without glasses in every panel.

Definition of Done record, at the tree of the recast commit (4a23cdf), from the review's own runs: `.venv/bin/pytest -q` 239 passed; the build renders 7 pages, byte-identical to `examples/`; the six sheets byte-identical to `examples/cast/`.
- 2026-12-04, re-review — the review of `4a23cdf..914d6da` found one Critical: panel 1's first balloon ran past the top of the page, which the record below had missed. Fixed, with panel 4's tangents (its chat balloon narrowed) and panel 2's tight balloon. Its Warnings are fixed too: a café without a clock refuses `hour` and `minute`, and the plan's note on Valeria is trimmed. Of its suggestions, an empty café colour now passes through, the CLAUDE.md exception names its keys, and the README alt text and the spec's comment are reworded.
- 2026-12-04, third review — the re-run of `914d6da..dd0b176` found no Critical issues. Its Warnings are fixed: panel 1's balloon touched the window, panel 4's tail landed on Valeria's face, and panel 3's record claimed a head was clear when Ren's balloon covered his hair. Its suggestions are applied, except panel 3's tail tips, of which Valeria's is clear and Ren's is not (see the record).

Definition of Done record, at the tree of the review-fix commit that follows 6ce51df: `.venv/bin/pytest -q` 243 passed; the build renders 7 pages; the six earlier strip examples and all six sheets byte-identical to fresh renders; `examples/presento.png` looked at, panels 1, 3 and 4 also at 2x: tails end in front of faces, not in hair; balloons clear of borders, heads and each other; Ren without glasses. (The re-review found panel 1's first balloon past the page's top edge: this record was wrong there.)

Definition of Done record, at the tree of the re-review fix commit: `.venv/bin/pytest -q` 245 passed; the build renders 7 pages; the six earlier strip examples and all six sheets byte-identical to fresh renders; `examples/presento.png` looked at, with the top edge of every panel and all of panel 4 at 2x: every balloon inside its panel with a gap, none touching another balloon, a head or the laptop; Ren without glasses. (The third review found that wrong in panel 3, where Ren's balloon sat on his hair, and found new tangents from the moves in panels 1 and 4.)

Definition of Done record, at the tree of the third review's fix commit: `.venv/bin/pytest -q` 248 passed; the build renders 7 pages; the six earlier strip examples and all six sheets byte-identical to fresh renders; panels 1, 3 and 4 looked at in 2x crops: panel 1's balloon clear of the window, panel 3's balloons clear of both heads (its camera lowered, so the awning's edge shows along the top), panel 4's balloons clear of each other and the laptop, Valeria's tails ending in front of her face. One tangent left: Ren's panel 3 tail tip meets his hair's outline, with no room between the two balloons to slant it further.

## Decisions
- 2026-12-04 — chat font: Atkinson Hyperlegible Next (OFL 1.1, read from both files' name tables and its OFL.txt; no Reserved Font Name), chosen over Inter at a seventh of the size. Measured 0.437 em per character in sentence case; wrap width 0.48.
- 2026-12-04 — Claudia is public, in `cast/` — she is fictional and fits the strips' AI theme.
- 2026-12-04 — Valeria's language (Spanish) stays, as the user confirmed.
- 2026-12-04 — her mark's shape stays clear of Anthropic's logo and other assistants' marks — the originality rule, given her name echoes Claude. Her colour is a near-black blood red (`#5A0A1C`), to look sinister, at the user's request; it was orange (`#F08A3C`) before that. `mark:` changes it.

## Corrections
- 2026-12-04 — I first kept Claudia away from orange; the user prefers orange. A colour isn't a logo, so only the mark's shape needs to stay distinct.
- 2026-12-04 — the user then asked for a more sinister colour: the mark is now `#5A0A1C`. A lighter crimson (`#8E1430`) read as wine-red and friendly.
