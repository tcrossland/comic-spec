# Plan: a tracing pipeline, and Kuniyoshi's triptych   (approved 2026-12-06)

**Status:** in progress — Stage 4 of 4, awaiting review

## Goal
`scripts/trace_art.py` becomes a pipeline of named stages that can show their work, with a guide to it.
Kuniyoshi's triptych *Takiyasha the Witch and the Skeleton Spectre* is traced with it, a file per sheet, and
a strip hangs the three sheets with the detail falling across them.

## Out of scope
- `comicspec trace` for a user's own image, and traces loaded from outside `src/comicspec/art/` (backlog).
- Centreline tracing for line art, fitted gradients, and a subject mask for photographs (backlog).
- A `triptych` background: the sheets are `painting` works.
- Changing the nine committed traces. They come out byte-identical after the restructure.
- Any new runtime dependency.

---

## Stage 1 — triage   [done]
- [x] Merge `docs/triage-0.13`
- [x] Give tracing its own area in the backlog, with new items for `comicspec trace`, centreline tracing and
      fitted gradients — files: `docs/backlog.md`
- [x] Check the `mobile:` item's count against `specs/` (15, correct)
- [x] Point "Now (this plan)" at this file
- Acceptance: pytest passes; the backlog's rules at its top still hold.

## Stage 2 — the pipeline   [done, bar the review]

The stages, in order:

| Stage | What it does |
|---|---|
| `source` | the file, by URL or `--source`, hash-checked |
| `rectify` | crop to a region, pull a photograph square, level, resaturate |
| `survey` | suggest a palette: the image's main colours, light to dark |
| `quantise` | smooth, map to the palette, clear fringes, apply `only` boxes |
| `key` | the line and the light flecks, by local contrast |
| `trace` | loops, corners, fitted curves, path data, per layer |
| `budget` | the levels of detail, or the finest trace within a size |
| `check` | compare with the committed files |

- [x] Restructure the script so each stage is a named, pure function of explicit inputs; the tracing
      functions themselves stay as they are — files: `scripts/trace_art.py`
- [x] `--stages DIR` writes every stage's picture: the rectified source, the palette-mapped image, the key
      and spray masks, and an SVG and PNG of each level
- [x] `--palette N` prints N suggested inks as hex with their share of the image
- [x] `region` on an artwork: a box of the source to trace, so several artworks share one source file
- [x] `--source` read as a path only, so a name with `:` or `[` isn't read as a coder or a geometry
- [x] A fourth level, `rough`, coarser than `low`: traced for every artwork and accepted by `detail` on
      `greatwave` and `painting` — files: `src/comicspec/art.py`, `src/comicspec/greatwave.py`,
      `src/comicspec/painting.py`, `src/comicspec/art/`, `schema/`, `docs/spec-format.md`
- [x] `docs/tracing.md`, the guide: the stages; adding an artwork step by step; which settings suit which
      kind of image, and what the tracer can't do yet; a section per traced artwork. Linked from the art
      README, ADR 0002, CLAUDE.md and the site's navigation
- [x] Tests: each stage on small synthetic inputs; `region` crops first; `survey` returns N hex colours
      light to dark; `--stages` writes the named files; a `--source` with a colon in its name; `detail: rough`
      probed with `.nan`, `.inf`, `true`, `null` and a string; `rough` is less path data than `low` in the
      same colours — files: `tests/test_trace.py`, `tests/test_art.py`
- Acceptance: the Definition of Done; `--check` passes for `great-wave`, `mona-lisa` and `pop-mona` with the
  nine existing files unchanged; `--stages` output for the great wave looked at.

## Stage 3 — Kuniyoshi's triptych   [done, bar the review]
- [x] Three artworks, `takiyasha-left`, `-centre` and `-right`, sharing the RISD Museum's image
      (3,912 × 1,993, CC0) and each with its sheet's `region` — files: `scripts/trace_art.py`
- [x] Tuned with `--stages`: grey steps for the graded shading, the ground levelled to one black
- [x] The twelve files and a README entry for each sheet, with the source's terms as its own pages state
      them — files: `src/comicspec/art/`
- [x] `painting` hangs each sheet; the *Traced Artworks* sheet has a row of the three
- [x] A section for the print in `docs/tracing.md`
- Acceptance: the Definition of Done; every file within its cap (the left sheet's `high` is 425 KB); at `high`,
  crops of the skull, of Takiyasha's face and of the two warriors read as the print beside the source;
  `--check` passes for all six artworks.

## Stage 4 — the strip   [done, bar the review]
*Baja definición / Low Definition*, `specs/baja-definicion.yaml`: two rows of three tall panels on black, the
three sheets in order in each. Top row at `high`, `medium` and `low`; bottom row at `rough`, then `rough` with
nine inks and no line, then `rough` in three tones.

- [x] The spec, with its references commented — files: `specs/baja-definicion.yaml`
- [x] Examples and changelog
- Acceptance: the bottom row looked at at 2x, tails at the right figures, balloons clear of borders and of the
  print's own text, the lint silent; title, subtitle and alt text match.

---

## Deviations
- 2026-12-06, Stage 2 — added an optional stage, order (`arrange`, `laid`, `--order`), because Stage 3 showed
  that laying sixteen inks light to dark redraws each edge 3.4 times.
- 2026-12-06, Stage 3 — the sheets keep a cap of 450 KB, not 300, and their inks are laid in the order `--order`
  suggests; no `only` boxes were needed for the straw-gold once the inks were surveyed sheet by sheet.
- 2026-12-06, Stage 3 — a layer may be empty where its ink leaves no patch at a coarse level; the renderer skips it.
- 2026-12-06, Stage 4 — two rows, not one: the second degrades past `rough` with `layers` and `colours`; the
  lines moved to it, with "CARGANDO... 34%" added for Takiyasha.

## Decisions
- 2026-12-06 — The triptych is traced from the RISD Museum's CC0 image, not Wikimedia Commons' larger file of
  the British Museum's impression — because the British Museum claims copyright in its photographs, and a
  source whose holder dedicates it leaves nothing to argue.
- 2026-12-06 — Ink ordering plus a higher cap for the triptych — because neither alone fits: ordering takes a
  third off the fills, and the left sheet still needs 425 KB to keep the princess's face.
- 2026-12-06 — The pipeline stays a dev tool; a user-facing `comicspec trace` goes to the backlog — because
  reading traces from outside the package touches the output invariant and wants its own plan.
- 2026-12-06 — The triptych is three artworks sharing one source, not one artwork — because the whole print
  doesn't read within the 300 KB each trace keeps to, and a strip hangs one sheet to a panel.

## Corrections
