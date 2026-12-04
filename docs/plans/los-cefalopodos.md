# Plan: Los cefalópodos   (approved 2026-12-04)

**Status:** in progress — Stage 1 of 5

## Goal
Make Los cefalópodos (strip 2 in `docs/roadmap.md`): super-intelligent cephalopods break encryption with a quantum computer, then the blockchain, one tentacle per keyboard, and find the vault holds nothing they want. Build the four 0.3.0 items it waits on first, in the order the backlog gives them.

## Out of scope
- Cephalopod skin and the Rorschach effect, cephalopods taken for AI, and the marine background: backlog items the strip doesn't need.
- Cutting 0.2.0 or 0.3.0: releases are cut on their own.
- A `both`-hand carry pose beyond what the registry needs to hold a thing in two hands.

---

## Stage 1 — More held objects   [current]
- [ ] A registry of held objects like `scenes.PROPS`, each a function of the hand's position and the facing, so a new one doesn't touch `figure()`; move mug, glass, cigarette and phone into it, drawn byte-identically — files: `src/comicspec/figure.py`, perhaps a new `src/comicspec/held.py`
- [ ] `hold` takes a list of `[object, hand]` pairs as well as one pair, with `both` as a hand for something carried in two
- [ ] The starting set: keyboard, laptop, wand, magnifying glass, a generic handheld games console, keys, handbag, school backpack (held by a strap, or worn at the shoulders) and a hand-rolled cigarette
- [ ] `docs/spec-format.md`, `CHANGELOG.md` (Unreleased)
- Acceptance: tests for each object, the list form, `both` and an unknown object; the golden fixture and every example byte-identical; each new object rendered to PNG and looked at.

## Stage 2 — Cephalopod figures   [not started]
- [ ] `kind: cephalopod` with `species: octopus | squid | cuttlefish`, dispatched like `kind: ai`: a mantle carrying the people's eyes, brows and mouths, and eight or ten tentacles as bendable curves — files: new `src/comicspec/cephalopod.py`, `src/comicspec/spec.py`
- [ ] Each tentacle can hold an object from Stage 1's registry; tails aim at the mouth
- [ ] Character sheets for cephalopod cast members, as for AI members — files: `src/comicspec/sheet.py`
- [ ] `docs/spec-format.md`, `CHANGELOG.md`
- Acceptance: tests for each species, tentacle count, a held object, tail aim and bad values; a sheet rendered and looked at; examples byte-identical.

## Stage 3 — Datacentre background   [not started]
- [ ] `datacentre`: rows of racks with status lights and a cold aisle, and a vault door drawn shut or open on an empty vault (`vault: shut | open | none`) — files: `src/comicspec/scenes.py`
- [ ] `docs/spec-format.md`, `CHANGELOG.md`
- Acceptance: tests for the background and each vault state; rendered and looked at; examples byte-identical.

## Stage 4 — Quantum and blockchain props   [not started]
- [ ] Props: a quantum computer (a cryostat's stacked gold plates, no maker's design), qubits as spheres with an arrow, a chain of blocks linked by hashes, a padlock drawn whole or broken — files: `src/comicspec/scenes.py`
- [ ] A `screen` prop with `show: code | chart | alert | blueprint | dials` (`chart` rising or crashing), built on the monitor `ai` draws
- [ ] `docs/spec-format.md`, `CHANGELOG.md`
- Acceptance: tests for each prop and `show:` value and bad values; rendered and looked at; examples byte-identical.

## Stage 5 — the strip   [not started]
- [ ] Script first, as `/new-strip` asks: beats, who speaks in which language, the gag in the last panel; agreed before layout starts
- [ ] Layout, poses and lettering, rendering after each panel — files: `specs/cefalopodos.yaml`
- [ ] Re-render `examples/`; the roadmap entry leaves `docs/roadmap.md` and the strip goes in `CHANGELOG.md` and the README
- Acceptance: Definition of Done, including the review on the final branch diff.

---

## Deviations

## Decisions
- 2026-12-04 — each stage carries its own docs and changelog lines — because each merges on its own branch and must leave `main` documented.
- 2026-12-04 — Datacentre comes before the quantum props — because it is cheaper and neither depends on the other.

## Corrections
