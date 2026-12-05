# Plan: La cadena   (approved 2026-12-05)

**Status:** done (2026-12-05) — Stages 1 and 2

## Goal
Make La cadena / The Pipeline (`docs/roadmap.md`): seven panels in tiers of two, three and two, comicspec's pipeline drawn
as a comics studio's production line. First give figures what the strip holds and does with its hands.

## Out of scope
- Text measurement (backlog): the last panel's gag rests on the guessed letter widths that make Tom's balloon
  roomier than its words.
- The rest of the held objects' batches (feed pellets, noose and staff, a shaft to the floor, and so on).

---

## Stage 1 — held objects and a viewfinder hand   [done]
- [x] `pencil`, `brush`, `ruler` and `balloon` (a blank speech balloon) in `held.py`'s `HELD`; the lint reads
      only a spec's `balloons`, so a held balloon is art to it — files: `src/comicspec/held.py`
- [x] `frame`: a hand shape with the index finger out along the forearm and the thumb out at a right angle,
      so two hands make a viewfinder — files: `src/comicspec/hands.py`
- [x] Tests, `docs/spec-format.md`, CHANGELOG Unreleased, the backlog's first batch of held objects deleted.
- Acceptance: each object and the shape drawn at several yaws and turns and cropped at 2x; a cephalopod holds
  eight pencils; examples byte-identical.
- Deviation: `frame` is drawn palm out, its thumb on the other side from every other shape. The arms are too
  short to hold two L's at eye level without one crossing the face, so a viewfinder is held beside the head with
  the far arm behind it (yaw 15, `armA: [-61, 258]`, `armB: [-151, 46]`).

## Stage 2 — the strip   [done]
- [x] `specs/cadena.yaml`, built and looked at panel by panel; examples, README line, roadmap item removed,
      CHANGELOG line.
- Acceptance: the Definition of Done; the last panel's balloon only looks as if it touches the border, and
  the lint is quiet.
- Decisions: first built in six panels, then split to seven at the user's request, so Décimo's two beats and
  Valeria's choice of style each have a panel and the crowd's panel is wider.
  Each desk's gift and price go into its characters' lines, not extra captions. Tom asks when the letters go
  on and Claudia answers, so her line is the reply. Tom carries the blank balloon in both hands at
  chest height; raised, it crossed his speech balloon's tail or his face. His speech balloon sits about 4 px
  from the panel's corner, the closest the lint allows.
