---
name: comicspec-held-objects-checks
description: Review checks for comicspec held objects (held.py registry, hold pairs, both/back hands, worn backpack, hanging layer): depth order, mutation gaps, wobble pairs, plan-stage housekeeping
metadata:
  type: project
---

Checks for `src/comicspec/held.py` and the `hold` code in `figure()` (first noted 2026-12-04, feat/held-objects at 66a5ecf; re-check the code's shape before trusting a detail).

**Byte-identity of old objects.** The random-pose compare in [[comicspec-review-checks]] works here with `hold=(mug|glass|cigarette|phone, A|B)` mixed with cutouts, pockets, degrade, wobbly, ground, lean and `screen_mark`, plus `held(pose)` for phones: 1500 poses identical main vs 66a5ecf. The scratch test run fails `test_every_font_the_pages_load_is_vendored_with_its_licence` unless `fonts/` is copied too: take a baseline before reading mutation results.

**Depth order of a worn object.** "Behind the torso" isn't enough: in side view the far arm (z = -21·sY) is further than a bag on the back's centreline, so a far arm swung back must go under the bag; near yaw 0 the arms are in front of it. On 66a5ecf `behind` came before `far_arms`, so the far arm crossed the bag at yaw 90. Render yaw 0, 40, 90, -90, 150, 180 with the far arm swung back. Check the object's colour against `DEF["top"]` (the backpack's #C0453A equalled it and Lucía's top).

**Hanging layer** (`HANGS`, drawn after the near leg in its own `rotate(lean)` group). A far-hand bag also lands in front of the torso and near leg. Tests on 66a5ecf only looked for a `<g` after the last leg: dropping the rotate, taking `both`'s y from hand A, or moving the straps under the torso each passed the suite. Ask for tests with `lean` set, asymmetric arms for `both`, and an index of the strap colour against the torso fill.

**Validation.** `held.pairs` reads one pair when `len == 2 and hold[0]` is a str; a valid list of pairs never has a str first, so it can't misread a valid value. Not refused on 66a5ecf: an object in a pocketed hand (drawn floating at the hip), two phones (both get `screen_mark`, tails aim at the first), `[]` (draws nothing, like null).

**Wobble.** New two-stroke objects keep outline then fill adjacent with the same `d`, so `_PAIR` varies them together; a third stroke on the same shape with its own `d` (the wand's white tip) varies alone and came out wider than the outline in 12 of 199 seeds.

**Housekeeping when a stage ships a backlog item.** The backlog header says delete the item when it ships; also grep sibling items for "waits on <item>" now satisfied. Plans mark a finished stage `[done]` (`docs/plans/README.md`). Check CLAUDE.md's "Layout of the code" lists a new module.
