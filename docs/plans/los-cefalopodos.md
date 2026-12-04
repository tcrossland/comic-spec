# Plan: Los cefalópodos   (approved 2026-12-04)

**Status:** in progress — Stage 4 of 5 current

## Goal
Make the strip Los cefalópodos / The Cephalopods (in `docs/roadmap.md`): super-intelligent cephalopods break encryption with a quantum computer, then the blockchain, one tentacle per keyboard, and find the vault holds nothing they want. Build the four 0.3.0 items it waits on first, in the order the backlog gives them.

## Out of scope
- Cephalopod skin and the Rorschach effect, cephalopods taken for AI, and the marine background: backlog items the strip doesn't need.
- Cutting 0.2.0 or 0.3.0: releases are cut on their own.
- A carry pose for `both` hands beyond drawing the object between them.

---

## Stage 1 — More held objects   [done]
Started after 0.2.0 was cut, so this work lands in 0.3.0's notes.
- [x] A registry of held objects like `scenes.PROPS`, each a function of the hand's position, the facing, the line colour and the pose's `screen_mark`, so a new one doesn't touch `figure()`; move mug, glass, cigarette and phone into it, drawn byte-identically — files: `src/comicspec/figure.py`, perhaps a new `src/comicspec/held.py`
- [x] `hold` takes a list of `[object, hand]` pairs as well as one pair, with `both` (the object drawn at the midpoint of the hands) and `back` (worn: behind the torso, and in front of it in back view) as hands; `hold` hands are `A`, `B`, `both` or `back` and anything else is refused, as `pocket` is; a phone is held in `A` or `B` only; every reader of `hold` handles the list: `spec._pose` and `spec._voice` find a phone in any position, `figure.held` and `TUPLE_KEYS` take pairs — files: `src/comicspec/spec.py`, `src/comicspec/figure.py`
- [x] The starting set: `keyboard`, `laptop` (reusing the laptop `ai._device` draws), `wand` (no franchise's design), `magnifier`, `console` (a generic handheld, no maker's design), `keys`, `handbag`, `backpack` (by a strap in a hand, or worn with `back`) and `rollup`, a hand-rolled cigarette beside the existing `cigarette`
- [x] `docs/spec-format.md`, `CHANGELOG.md` (Unreleased)
- Acceptance: tests for each object, the list form, `both`, `back` in front and back view, an unknown object, an unknown hand and a phone refused on `both` or `back`; `screen:` and tails find the phone in any position of the list; the golden fixture (`tests/fixtures/main-b0cd167.json`, which covers the mug, cigarette and glass) and every example byte-identical; each new object rendered to PNG and looked at; the Definition of Done.

## Stage 2 — Cephalopod figures   [done]
- [x] Factor the eyes, brows and mouth out of `figure.head()` as functions of head yaw and `degrade`, keeping the per-side draw order (eye, brow, blush, glasses), drawn byte-identically; a mantle scales them with a transform rather than a larger radius, since many of their sizes are fixed — files: `src/comicspec/figure.py`
- [x] `kind: cephalopod` with `species: octopus | squid | cuttlefish`, dispatched like `kind: ai` (`spec._is_ai`, `_draw`, `_voice`): a mantle carrying those eyes, brows and mouths, and eight or ten tentacles as bendable curves — files: new `src/comicspec/cephalopod.py`, `src/comicspec/spec.py`
- [x] Choose the keys that pose a tentacle and name it as a hand in a `hold` pair, and record them under Decisions; each tentacle can hold an object from Stage 1's registry; tails aim at the mouth; `screen:` on a cephalopod is refused
- [x] Character sheets for cephalopod cast files, as for AI members: `sheet_spec` sends any non-AI cast file down the person path today — files: `src/comicspec/sheet.py`
- [x] `docs/spec-format.md`, `CHANGELOG.md`
- Acceptance: tests for each species, tentacle count, a held object, tail aim, the refused `screen:` and bad values; the golden fixture and every example byte-identical; a sheet from a test cast file rendered and looked at; the Definition of Done.

## Stage 3 — Datacentre background   [done]
- [x] `datacentre`: rows of racks with status lights and a cold aisle, and `vault: closed | open | none` (default `none`), the open door showing an empty vault — files: `src/comicspec/scenes.py`
- [x] `view: outside`: the hall from its car park at night, for an establishing shot
- [x] `miasma`, from 0 to 1: a dark smoke seeping from under the racks, drifting once and stopping within 5 s
- [x] `docs/spec-format.md`, `CHANGELOG.md`
- Acceptance: tests for the background, each vault state, each view and `miasma`; rendered and looked at; examples byte-identical; the Definition of Done.

## Stage 4 — Quantum and blockchain props   [current]
- [x] Props: a quantum computer (a cryostat's stacked gold plates, no maker's design), qubits as spheres with an arrow, a chain of blocks linked by hashes, a padlock drawn whole or broken, and a desk `keyboard` that reuses Stage 1's drawing, so a tentacle can type on one it doesn't hold — files: `src/comicspec/scenes.py`
- [x] A `screen` prop with `show: code | chart | alert | blueprint | dials` and, for `chart`, `trend: up | down`, built on the monitor `ai._device` draws; `docs/spec-format.md` tells it apart from the figure key `screen:`, which puts an AI on a held phone
- [x] `docs/spec-format.md`, `CHANGELOG.md`
- Acceptance: tests for each prop, each `show:` and `trend:` value and bad values; rendered and looked at; examples byte-identical; the Definition of Done.

## Stage 5 — The strip   [not started]
- [ ] Script first, as `/new-strip` asks: beats, who speaks in which language, the gag in the last panel; agreed before layout starts. A beat to try: to open the vault, the octopus recites the seed phrase it recovered, twelve words that read as a sentence about the octopus itself. Every word is on the BIP-39 English word list, and the phrase fails BIP-39's checksum, so no wallet could have generated it.
- [ ] A cast file for each cephalopod in `cast/`, with its sheet in `examples/cast/`
- [ ] Layout, poses and lettering, rendering after each panel — files: `specs/cefalopodos.yaml`
- [ ] Re-render `examples/`; the entry leaves `docs/roadmap.md`; the strip goes in `CHANGELOG.md` and the README, rechecking the README's line that every strip is about AI
- [ ] Set this plan's status to done, clear the Now pointer and move the file to `docs/plans/archive/`
- Acceptance: the Definition of Done, including the review on the final branch diff.

---

## Deviations
- 2026-12-04, Stage 1 — the registry is `src/comicspec/held.py`; `TUPLE_KEYS` needed no change, since `held.pairs` takes a tuple of lists as readily as a list.
- 2026-12-04, Stage 1 — keys, handbags and backpacks hang below the hand, so they are drawn in a layer after the near leg (`held.HANGS`); everything else is still drawn after the near arm, which keeps the old output byte-identical.
- 2026-12-04, Stage 1 — `figure.held` refuses a figure with no phone rather than raising a KeyError.
- 2026-12-04, Stage 1 — Definition of Done record on 66a5ecf: `.venv/bin/comicspec render specs/*.yaml -o out/` renders every spec; `.venv/bin/pytest -q` gives 303 passed; 420 held-object cases (four objects × seven yaws × two hands × six variants, and `held()` for the phone), every strip, every example and every sheet compared with `cmp` against renders from before the change: byte-identical. Mutation checks on the back view, the hanging layer, the phone found anywhere in the list, the hand check, the `both` midpoint, the straps and the rollup's paper were each caught. Each new object rendered to PNG at ±40° and looked at.
- 2026-12-04, Stage 1, review — the review at 0636eda found no Critical issues. Its four Warnings are fixed: a worn backpack covers the far arm in side view; tests now catch the hanging layer losing its lean, `both` taking one hand's height and the straps going under the torso; the shipped backlog item is deleted and the items that waited on it reworded; the backpack is blue, not the default top's red. Of its Suggestions, `hold` now refuses a hand in a pocket and a second phone, the wand's tip is a filled shape that `line: wobbly` leaves alone, the refusals are under Changed in the changelog, `CLAUDE.md` lists `held.py`, and `held.py` names its key colour `KEYCAPS` and binds repeated paths once. A far hand's hanging object stays in front of the legs, now documented.
- 2026-12-04, Stage 1, review — Definition of Done record on 40db41a: `.venv/bin/comicspec render specs/*.yaml -o out/` renders every spec; `.venv/bin/pytest -q` gives 310 passed; every example and sheet byte-identical to main; the 420 held-object cases byte-identical. The re-review at af6e66f found no Critical issues or Warnings; of its Suggestions, the wand's tip now ends in a half circle that covers the stick's round cap, the pocket refusal names the pocketed hand, and this list is tidied.

- 2026-12-05, Stage 2 — `face()` takes `nose=False`: a mantle has no nose. `tilt` rolls the mantle about where the arms meet it and leaves the arms where they are.
- 2026-12-05, Stage 2 — side-on, a mantle's outline bulges towards the side it faces, as a person's head takes in the nose and chin; without it the eyes and mouth slid off the mantle's edge.
- 2026-12-05, Stage 2 — a cephalopod refuses `degrade` with a person's other keys rather than drawing it half: the face would fade while the mantle and arms stayed sharp.
- 2026-12-05, Stage 2 — `held.pairs` takes a cephalopod's number of arms, and then refuses a letter for a hand and a second object in one arm; a phone may go in any arm, since `screen:` is refused on a cephalopod.
- 2026-12-05, Stage 2 — Definition of Done record on 92677bf: `.venv/bin/comicspec render specs/*.yaml -o out/` renders every spec; `.venv/bin/pytest -q` gives 361 passed; 23,044 head variants, every strip, every sheet and the 420 held-object cases compared with `cmp` against renders from before the change: byte-identical; the private specs render. Thirteen mutation checks (shading, the mouth's tilt, `ground`, the held object at the tip, the face from behind, the tentacles, arm length, the screen and second-object refusals, the nose, the sheet and its framing) each caught. Each species rendered to PNG at six yaws, in the six moods, holding objects, on a sheet from a test cast file and in a two-panel test strip with tails, and looked at.

- 2026-12-05, Stage 2, review — the review at 23501e9 found no Critical issues. Its three Warnings are fixed: an object held by a far arm is drawn with that arm, behind the mantle; tests now pin the arm numbering and the tentacles' places; the tail test reads the mouth from the drawn SVG, and a JSON-style `"5"` must pose arm 5 itself. Of its Suggestions, tests now cover the side-on bulge, the outward curl and the moods' framing at any scale; `bounds` rolls the mantle with `tilt`; `kind` refuses a list; an arm posed twice is refused; the docs example's arms no longer cross; the docs say a cephalopod's `blush` is off by default; a cephalopod's sheet keeps its cast file's `ground`; and a new fixture, `tests/fixtures/degraded-a04b606.json`, holds twelve degraded figures drawn from main's tree, so a change to how `face()` fades is caught. Build and tests on this tree: every spec renders, 388 passed; every strip, sheet, held-object case and head variant byte-identical; 26 mutation checks caught.
- 2026-12-05, Stage 3 — the datacentre is drawn in one-point perspective down the cold aisle, so a camera can frame the vault at the end or a rack close up. The open door is drawn edge-on beside the opening, behind the nearer racks.
- 2026-12-05, Stage 3 — Definition of Done record on the tree committed as this stage's feature commit: `.venv/bin/comicspec render specs/*.yaml -o out/` renders every spec; `.venv/bin/pytest -q` gives 410 passed; every strip (SVG and HTML) and every sheet compared with `cmp` against renders from before the change and against `examples/`: byte-identical. Seven mutation checks (the vault states swapped, the door over the opening, an endless animation, the range and type checks on `miasma`, smoke that ignores its amount, a unit without its light) each caught. Each vault state rendered to PNG with and without miasma, in a close-up, under `degrade` and with a person and an octopus, and looked at.
- 2026-12-05, Stage 3, review — the review at 010ed35 found no Critical issues. Its two Warnings are fixed: the aisle now holds exactly six racks, so no sliver of a seventh puts its lights on the end wall, and a test keeps every light off the wall; the shipped Datacentre line is gone from the backlog. Of its Suggestions, smoke opacities keep two places, so a faint `miasma` still draws; the seed phrase must fail BIP-39's checksum, which can be checked, rather than match no wallet, which can't; the docstring and a test comment say what the code does. Added after the review, at the user's request: `view: outside`. Build and tests on this tree: every spec renders; `.venv/bin/pytest -q` gives 421 passed; every strip (SVG and HTML), sheet and example byte-identical to main; seven mutation checks, of which six were caught (the one missed moves the end wall back a little, which leaves a gap but puts no light on it). The open vault at zoom 4, a rack end at zoom 6, the outside view with and without miasma, and the faintest miasma rendered to PNG and looked at.
- 2026-12-05, Stage 3, re-review — the re-review at 6aa67eb found no Critical issues. Its Warning is fixed: a failed BIP-39 checksum shows no wallet could have generated a phrase, not that none accepts it, since the standard asks wallets only to warn. Of its Suggestions, the loading-bay smoke is drawn behind the fence; opacities never fall below .01, so even the faintest miasma draws every layer; the docstring names the lit windows; the outside test checks the entrance, chillers, razor wire and floodlights each by its own marker; and a test holds the end wall to the last racks. Build and tests on this tree: every spec renders; `.venv/bin/pytest -q` gives 427 passed; every example byte-identical; six mutation checks on these fixes each caught. The loading bay at zoom 3 and the faintest miasma rendered and looked at.

- 2026-12-05, Stage 4 — the chain takes `broken: n` to snap one link, which the plan didn't ask for: the strip breaks the blockchain, and its blocks keep their matching hashes, so only the link shows the break. The cryostat takes `plates` and `glow`. All six (`quantum`, `qubit`, `chain`, `padlock`, `keyboard`, `screen`) are props, not backgrounds, so any background can hold them. The shipped backlog item is gone, and the items that pointed at "the `screen` from quantum props" now name the `screen` prop.
- 2026-12-05, Stage 4 — Definition of Done record on the tree of this stage's feature commit: `.venv/bin/comicspec render specs/*.yaml -o out/` renders every spec; `.venv/bin/pytest -q` gives 473 passed; every strip (SVG and HTML) and every sheet compared with `cmp` against renders from before the change and against `examples/`: byte-identical. Ten mutation checks (a plate missing, the qubit's arrow flipped, a block carrying its own hash as its neighbour's, the wrong link snapped, `trend` allowed off a chart, a falling chart in green, the broken lock untilted, the keyboard mirrored, the glow inverted, the plate limit widened) each caught. Every prop, each `show` and both trends rendered to PNG and looked at, and an octopus typing at two desk keyboards in the datacentre.

## Decisions
- 2026-12-04 — each stage carries its own docs and changelog lines — because each merges on its own branch and must leave `main` documented.
- 2026-12-04 — Datacentre comes before the quantum props — because it is the smaller item and neither depends on the other.
- 2026-12-04 — cephalopods get character sheets — because `comicspec sheet` would otherwise draw a cephalopod cast file as a person and fail.
- 2026-12-05 — `miasma` is a key on `datacentre`, not an overlay for any background — because the strip needs it in this stage, and the smoke is shaped to the racks it seeps from.
- 2026-12-05 — the outside view is `view: outside` on `datacentre`, not a background of its own, and refuses a `vault` it can't show — because one name covers both shots of one place, and the same key can later give other backgrounds an exterior.
- 2026-12-05 — a cephalopod's arms are posed with `arms: {n: [angle, curl, length]}` and named in `hold` by number: 1 to 8 round the base from the back on the reader's left, 9 and 10 the tentacles — because numbers name ten arms without new words, the angle follows a person's limb convention, and a curl is the one thing a limb's bend can't say.

## Corrections
