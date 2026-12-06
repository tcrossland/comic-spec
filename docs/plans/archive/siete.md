# Plan: Siete / Seven   (approved 2026-12-06)

**Status:** done (2026-12-06), on `feat/siete`

## Goal
A new example strip, `specs/siete.yaml`, that parodies the film Se7en (1995): seven panels, Monday to Sunday,
in which someone raids the office fridge and leaves one of the seven deadly sins on a red sticky note each day.
It needs three props the renderer doesn't have: a fridge, a sticky note and a lunchbox.

## Script

The office at night, in `noir`, so the red notes are the only colour. Lucía, a week from retiring, speaks
Spanish; Tom, her impatient new partner, English; Claudia does forensics on a laptop and answers in the
language she's asked in; Octavia is the culprit.

| # | What we see | Lines |
|---|---|---|
| 1 (wide) | Caption *LUNES.* The office at night, the fridge open, an empty yoghurt pot. A red note on the door: GULA. Lucía, arms folded; Tom points at the pot. | Lucía: "ME QUEDAN SIETE DÍAS PARA JUBILARME. NO ME CUENTES NADA." · Tom: "SOMEONE ATE MY YOGHURT. AND LEFT A *NOTE*." |
| 2 | Caption *MARTES. MIÉRCOLES. JUEVES. VIERNES.* Close on the fridge door, covered in red notes: GULA, AVARICIA, PEREZA, LUJURIA, SOBERBIA. | Lucía: "CINCO PECADOS. FALTAN DOS." |
| 3 | Claudia on the laptop; Tom leans in. | Tom: "CLAUDIA, THE KITCHEN CAMERA?" · Claudia (chat): "Footage reviewed. Nobody entered the kitchen all week." |
| 4 | Caption *SÁBADO.* Tom holds up a sealed lunchbox, TOM on the lid. | Tom (burst): "WHAT'S IN THE BOX?!" |
| 5 | Lucía, a hand on Tom's arm. | Lucía: "TOM. NO LO ABRAS. ES LO QUE QUIERE." |
| 6 | The lunchbox open: Octavia folded inside it, full, the lunch gone, the clips locked from inside. | Octavia: "ENVIDIABA TU TÚPER." |
| 7 (gag) | Caption *DOMINGO.* Tom red-faced, steam rising; Lucía, leaving, sticks the last red note, IRA, on his chest. | Lucía: "Y CON ESTO, SIETE. ME JUBILO." |

The gag: the film's last two sins are envy (the killer) and wrath (the detective). Here envy is an octopus who
wanted Tom's lunch, and wrath is Tom, so the strip completes the set of seven.

References, for the comment at the top of the spec:
- Seven panels, captioned by day from Monday to Sunday.
- The veteran detective a week from retirement.
- The film left each sin's name at its scene; here, red sticky notes.
- "WHAT'S IN THE BOX?!": the one line quoted from the film.
- "Es lo que quiere": our own nod to the partner begging the detective not to give the killer what he wants.
- Octopuses squeeze through any gap wider than their beak and open jars from inside; Octavia breaks anything
  with a lock.
- Claudia's answer is literally true: nobody entered the kitchen, because Octavia never left it. Said in her
  usual calm chat balloon.
- It echoes Retirada (*Retired*).

## Layout
- Tier 1 (h 330): panel 1 (w .6), panel 2 (w .4).
- Tier 2 (h 300): panels 3, 4 and 5, a third each.
- Tier 3 (h 330): panels 6 and 7, a half each.
- `mobile:` one panel a row.

## Out of scope
- Rain. The weather props are a backlog item of their own; the strip doesn't caption or draw rain.
- Long coats or hats for the detectives (the clothes and headwear items in the backlog).
- Anything from the film's look: no coats, no stills, no desert ending.

---

## Stage 1 — kitchen props   [done]
- [x] A module `kitchen.py`, registered in `scenes.py` as `market.py` and `foundry.py` are — files:
      `src/comicspec/kitchen.py`, `src/comicspec/scenes.py`
- [x] `fridge`: an office fridge standing on the floor at `x`, `open: true` swinging the door aside on lit
      shelves; its door takes `note` props drawn over it
- [x] `note`: a sticky note centred on (`x`, `y`), turned by `rot`, with handwritten `text` (Kalam) in `ink`
      (default a strong red, which `noir` keeps) on `color` paper
- [x] `lunchbox`: a plastic box with a clip-down lid, `open: true` lifting the lid off, `label` written on the
      lid, and `part: back` / `part: front` so a figure drawn between them sits inside it, as `car` does
- [x] Every new key checked as `.claude/rules/spec-inputs.md` says, with tests probing `.nan`, `.inf`, `true`,
      `null` and a string — files: `tests/`
- [x] `docs/spec-format.md` (Props), `CLAUDE.md` (Layout of the code), `comicspec schema -o schema`
- Acceptance: each prop renders alone in a scratch spec, looked at at 2x in colour and `noir`; tests, mypy and
  ruff pass; every existing example re-renders byte-identical.

## Stage 2 — the strip   [done]
- [x] `specs/siete.yaml`: cast from `cast/`, the page and tiers, then each panel's poses and lettering in turn,
      rendered and cropped at 2x after each panel
- [x] References commented at the top of the spec; title, subtitle and alt text match what it shows
- [x] `mobile:` block, checked on its own render
- [x] Octavia's skin is a strong red, which `noir` keeps as its red (seen in Stage 1's scratch render): decide
      whether panel 6 gives her a `skin` that greys, so the notes stay the only colour (kept red; see Decisions)
- Acceptance: the render shows no lint warnings; each panel passes the visual checks in the Definition of Done.

## Stage 3 — examples, changelog, review   [done]
- [x] `examples/siete.{svg,html,png}` and `examples/siete.mobile.{svg,png}`; the examples test updated if it
      lists strips (it globs `examples/`, so nothing to update)
- [x] CHANGELOG Unreleased: the new example strip (the three props' line went in with Stage 1; the strip's
      with Stage 2)
- [x] Remove the strip from `docs/roadmap.md` and its props from `docs/backlog.md`
- [x] Definition of Done; `minnel:code-reviewer` (model sonnet) on the branch diff before merge (no Critical;
      its Warnings fixed in cc458e7, 13d72e3 and the merge 40b69db)
- Acceptance: the Definition of Done holds.

---

## Deviations
- 2026-12-06 — Stage 1: the props' changelog line went in with the props, not in Stage 3, since CLAUDE.md asks
  for each user-facing change's line in the same commit. The props also take keys the plan didn't list: `s` and
  `color` on the fridge, `w` on the note, and `w` and `color` (the lid's) on the lunchbox.
- 2026-12-06 — Stage 2: panel 1 has no yoghurt pot; Tom points at the fridge's bare, lit shelves. In panel 7
  the IRA note is already on Tom's chest and Lucía waves on her way out, rather than being drawn sticking it on.
- 2026-12-06 — Stage 3: in panel 5 Lucía reaches for Tom's arm rather than holding it; the alt text says so. The
  review moved three balloons off borders and the caption (desktop panels 1 and 3, mobile panel 1) and put
  Lucía's mobile balloon above Tom's so it reads first.
- 2026-12-06 — Stage 3: the review's last warning, panel 3's tail tip on Tom's hair, couldn't be fixed from the
  spec, since tails were clamped to the head circle. A separate fix on `main` (61cbe55) measures to the head as
  drawn; merging it into this branch (40b69db) re-lettered panels 3 and 7 and gave mobile panel 7 its own camera.

## Decisions
- 2026-12-06 — The lunchbox is `lunchbox` in the spec and TÚPER in the dialogue, the trade name spelt the way
  Spanish says it.
- 2026-12-06 — The three props live in their own module, `kitchen.py` — because `scenes.py` already registers
  each scene's props from its own module (`market.py`, `foundry.py`, `street.py`).
- 2026-12-06 — Octavia stays red in `noir`, and the strip's rule becomes "everything red is a sin": the notes,
  Octavia (envy) and Tom's flush (wrath) — because she is a sin herself. Lucía's red top is overridden to a grey
  and the office's framed print is turned off, so no other red reaches the page.

## Corrections
- 2026-12-06 — Octavia's line said TÁPER, the spelling FundéuRAE recommends; the user chose TÚPER.
- 2026-12-06 — The strip's commit had no CHANGELOG line, since the plan put it in Stage 3; amended into the
  commit at the user's word.
- 2026-12-06 — Tangents passed the 2x crops and the commits' check records. The review found two balloons 4
  and 5.5 px under a top border and one on the "Lunes." caption; its re-review found the moved balloon 6 px from
  the left border and that caption, and a tail tip on Tom's hair; after the merge with `main`, panel 7's balloon
  sat on the "Domingo." caption in both layouts.
