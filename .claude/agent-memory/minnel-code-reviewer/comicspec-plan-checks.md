---
name: comicspec-plan-checks
description: Checks for docs/plans reviews in comicspec built from backlog items: stage vs item both ways, every call site a step breaks, input validation a new key value needs, byte-identical refactors, Now pointer, release-cut order
metadata:
  type: project
---

Checks for branches that write or revise a plan in `docs/plans/` (first noted 2026-12-04, docs/plan-cephalopods; re-check the code's shape before trusting a detail). A docs-only branch needs no build or test run: confirm with `git diff main...HEAD --stat -- src specs tests cast examples` being empty. See [[comicspec-backlog-checks]] for the backlog side.

**Stage vs backlog item.** Diff each stage against its item both ways: a deliverable dropped in a move (keyboards "from more held objects" left the quantum stage) or added (cephalopod sheets), and fold the addition back into the item. Check option values against existing pairs (`eyes: open | closed`, so not `shut`) and that every variant the step names has a key (chart rising or crashing; worn backpack). Check the Out of scope list names real backlog items.

**Call sites.** For each step, grep every reader its change breaks, not only the file named. On 2026-12-04 `hold` was one pair read as `kind, which = p["hold"]` in `figure()`, `hold[0]` in `spec._pose` and `spec._voice`, `hold[1]` in `figure.held`, and `TUPLE_KEYS` tuple-converts it. Since 66a5ecf they read it through `held.pairs` and `held.phone_hand` (see [[comicspec-held-objects-checks]]).

**Validation a new value needs.** When a plan adds values to a key, check what the code does with a bad one today. On 2026-12-04 `hold` had no check in `figure.checked`: a hand other than `A` silently drew at hand B, and an unknown object drew nothing; `figure.held` builds `q["arm" + which]`, so a phone with a new hand (`both`, `back`) raises KeyError. `pocket` is the precedent (`A`, `B`, `both`, checked with a ValueError). Ask for tests of a bad hand and of an object/hand pair that makes no sense (a phone on `back`), not only an unknown object.

**Byte-identical refactors.** Read the code being factored, not the plan's summary. On 2026-12-04 `figure.head()` drew per side, in order, eye, brow, blush and glasses inside one loop, then nose and mouth; features depend on head yaw `H` and `degrade` fades as well as the module constant `R`, and many sizes are absolute pixels (mouth width 5.5, `o` ry 3.6, stroke widths), so "a function of the head radius" won't scale them to a bigger mantle. Golden fixture `tests/fixtures/main-b0cd167.json` (loaded as `GOLDEN` in tests) then held mug, cigarette and glass holds; phone only in examples and `test_an_ai_on_someones_phone_shows_its_mark_and_takes_the_tail`. Since 1cb3db5 (2026-12-05) those features live in `figure.face(p, H, nose=True)`; it moved verbatim and 3000 random poses matched main. The fixture has no degraded pose, so a change to a `keep(a, b)` fade threshold in `face()` passes every test.

**Housekeeping.** The previous Now pointer was a Markdown link with no stage number (archived `claudia.md`); a pointer carrying the stage count must change with every stage. Ask for the release-cut order if Unreleased still holds another version's lines (on 2026-12-04 it held 0.2.0's, and the plan waited on that cut). A worn or carried object drawn "behind the torso" needs its back-view order stated: `figure()` swaps near and far arms when `cY < -.2`.
