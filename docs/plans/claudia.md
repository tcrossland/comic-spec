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
- 2026-12-04 — the strip is `specs/presento.yaml`. Her arithmetic answer is 404 (not found) rather than the correct 391, at the user's request, so she makes two unnoticed mistakes; the glasses are still the last panel's. Valeria (a new public cast member, at the user's request) and Ren play the humans. To draw it in black and white the café gained `mono: true`, and Valeria overrides six colours in the spec; the table prop is still brown, which the strip-style backlog item covers.

Definition of Done record, at the tree of the review-fix commit: `.venv/bin/pytest -q` 237 passed; `.venv/bin/comicspec render specs/*.yaml -o out/` 6 pages; the six strip examples and the four human sheets byte-identical to their committed files; Claudia's sheet differs only in the spinner's `repeatCount`.

Definition of Done record, at the tree of the strip commit: `.venv/bin/pytest -q` 239 passed; the build renders 7 pages; the six earlier strip examples byte-identical after the café's `mono` change (fabf119); `examples/presento.png` looked at: faces clear, tails on their speakers, balloons off the borders, Ren without glasses in every panel.

## Decisions
- 2026-12-04 — chat font: Atkinson Hyperlegible Next (OFL 1.1, read from both files' name tables and its OFL.txt; no Reserved Font Name), chosen over Inter at a seventh of the size. Measured 0.437 em per character in sentence case; wrap width 0.48.
- 2026-12-04 — Claudia is public, in `cast/` — she is fictional and fits the strips' AI theme.
- 2026-12-04 — her mark's shape stays clear of Anthropic's logo and other assistants' marks — the originality rule, given her name echoes Claude. Her colour is a near-black blood red (`#5A0A1C`), to look sinister, at the user's request; it was orange (`#F08A3C`) before that. `mark:` changes it.

## Corrections
- 2026-12-04 — I first kept Claudia away from orange; the user prefers orange. A colour isn't a logo, so only the mark's shape needs to stay distinct.
- 2026-12-04 — the user then asked for a more sinister colour: the mark is now `#5A0A1C`. A lighter crimson (`#8E1430`) read as wine-red and friendly.
