---
name: comicspec-held-objects-checks
description: "Review checks for held objects (held.py): masked byte compares, depth order, the hanging layer, pocket and phone refusals, wobble pairs, size claims, plan-stage housekeeping"
metadata:
  type: project
---

Checks for `src/comicspec/held.py` and the `hold` code in `figure()` (first noted 2026-12-04, feat/held-objects at 66a5ecf, re-reviewed at af6e66f; re-check the code's shape before trusting a detail).

Split by topic on 2026-12-16; the rest is in [[comicspec-hands-pose-checks]].

**Byte-identity of old objects.** The random-pose compare in [[comicspec-review-compare-checks]] works here with `hold=(mug|glass|cigarette|phone, A|B)` mixed with cutouts, pockets, degrade, wobbly, ground, lean and `screen_mark`, plus `held(pose)` for phones: 1500 poses identical main vs 66a5ecf. The scratch test run fails `test_every_font_the_pages_load_is_vendored_with_its_licence` unless `fonts/` is copied too: `git archive HEAD | tar -x` into scratch and `PYTHONPATH=<copy>/src` gets the whole tree, and PYTHONPATH wins over the editable install. Take a baseline before reading mutation results.

**Depth order of a worn object.** "Behind the torso" isn't enough: in side view the far arm (z = -21·sY) is further than a bag on the back's centreline, so a far arm swung back must go under the bag; near yaw 0 the arms are in front of it. Fixed at 40db41a by swapping `behind`/`far_arms` when `abs(sY) > .5` (yaw past 30); rendered yaw 0 to 180 and it reads right. When the bag is empty the swap is a no-op, so old poses stay byte-identical. Check an object's colour against `DEF["top"]` and the cast's tops (the first backpack's red equalled Lucía's top; now blue `PACK`).

**Hanging layer** (`HANGS`, drawn after the near leg in its own `rotate(lean)` group). A far-hand bag also lands in front of the torso and near leg (documented in spec-format as intended at 40db41a). Tests now cover the lean, `both`'s midpoint height and straps over the torso.

**Validation.** `held.pairs` reads one pair when `len == 2 and hold[0]` is a str; a valid list of pairs never has a str first. From 40db41a `pairs` refuses a second phone and `figure.checked` refuses a hold in a pocketed hand (`both` with any pocket; `back` allowed). Still accepted: `[]` (draws nothing, like null). Card poses in `cast/` (`card: pose:` with `hold`) reach sheets only, not strips; private specs and every sheet still render with the refusals.

**Wobble.** Two-stroke objects keep outline then fill adjacent with the same `d`, so `_PAIR` varies them together; a third stroke on the same shape with its own `d` varies alone. The wand's tip is now a filled polygon with `stroke="none"`, 2.8 wide: at the narrowest wobble the outline is 2.9, so it stays inside by 0.05. The stick's inner round cap still shows dark past the tip's flat end.

**Size claims on a new object** (`tea`, 2026-12-05). "Half as large again as `mug`" was 1.69× tall and 1.71× wide (≈2.9× the area), and its test asserted `>= 1.5×` height only, so neither the claim nor width was pinned. Compute each dimension from the path (`M x y hW l-dx H h-w Z`) and ask for an equality test. `mug` and `tea` ignore `d`: the handle is always on +x. Steam repeats `_smoke`'s wave with its own colour.

**Drinks** (`coffee`, `matcha`, 2026-12-05). Tests pin colours and "no handle" by the absence of other objects' path strings, which is weak. A cephalopod holds at `a["pts"][-2]`, so the arm tip runs on past the object: behind a handleless bowl it pokes out at the rim and reads as a handle (Octavia's card). Render a person at yaws 30, -30, 0, 90 with the object in each hand (`figure()` draws with its hips at the origin, head near y -170, feet near y +90) and a cephalopod card before passing a new object. On a card, also check the unposed neighbouring arms against the object: at 8fd194d Octavia's default arm ran along the matcha bowl's rim once arm 5 curled.

**Housekeeping when a stage ships a backlog item.** The backlog header says delete the item when it ships; also grep sibling items for "waits on <item>" now satisfied. Plans mark a finished stage `[done]` (`docs/plans/README.md`). Check CLAUDE.md's "Layout of the code" lists a new module. DoD records: this project merges locally without a PR and records DoD runs in commit bodies (caller, 2026-12-05); cite those bodies and don't flag their location again. The DoD text still names plan Deviations or the PR description; that mismatch was raised once (2026-12-05) as a suggestion to update the DoD file.
