---
name: comicspec-scene-test-checks
description: "Checks for scene tests: surviving mutations, mutation harness, one-line mutants of new props, claims of mutation coverage in commit bodies, scratch renders"
metadata:
  type: project
---

Split from [[comicspec-scene-checks]] on 2026-12-16 (first noted 2026-12-05). Re-check the code's shape before trusting a detail.

**Surviving mutations.** An end wall moved back from the last rack survived the light test; ask for a test that the wall's edge meets the last rack's far edge.

**New props** (feat/quantum-props at e3ba94c, 2026-12-05). Copy the tree to scratch (`git archive HEAD | tar -x`), keep an untouched copy of `scenes.py`, and run one-line mutations with `PYTHONPATH=<copy>/src pytest -q tests` (whole suite under 1 s). Count-only tests ("2 of 3 links whole") miss *which* one: `broken == i + 2` survived while `== i` was caught only because the default `broken=0` then snapped link 0. Placement (`translate(x y)` ignored), scale ignored, sub-parts removed (cables, rods, chip, arrowheads), narrowing vs widening, and the qubit's phi depth term (tests used phi 0/180 only, where sin phi is 0) all survived; ask for one cheap test per documented claim. Props validate enumerations and counts but not numbers or bools (`sign`, `phone`, `padlock`), so don't flag missing number checks as inconsistent. `scenes` → `ai`, `held` imports are cycle-free (`ai` imports only geometry). An empty `### <version>` heading in the backlog's Next is normal until the release commit drops it (0.2.0's went in d32ed50). Stage headers: the stage's own branch marks it `[done]` and the next `[current]` (Stage 3 did, in 89abcb2). Re-review at ce55b39 (2026-12-05): all fixed; a shared constant (`ai.MONITOR_SCREEN`) is checked byte-identical by hashing `_device("monitor", INK)` from `git archive` of both commits. Still surviving: the qubit's shaft guard (`hypot > hl` → `True`); the arrowhead's 9 px cap is caught only by accident (uncapped, the phi-90 case at r 40 loses its shaft).

**Mutation harness.** `git archive <commit> | tar -x -C <scratch>/tree`, then run the venv's python with `PYTHONPATH=<tree>/src` (it beats the editable install) and `-p no:cacheprovider`; sanity-kill one mutation first. Whole suite ~7 s (1491 tests, 2026-12-05), so ~30 mutants with `-x` take 3 min. Don't mutate a value to a constant a test passes in (`cx = 100 + …` "survived" because the test used `x=100`). On market.py at cff3c14, 14 of 14 survived; at b1ffd87 all of that kind were caught.

**Scratch renders with cast `from:`.** Spec cast lookup walks up parent folders for `cast/`, and the shared scratchpad has a stray `cast/` of its own: make a fresh `mktemp -d` folder holding `specs/` and a `cast` symlink to the repo's, and never `ln -s` onto an existing folder name (it nests the link inside).

**Mutation claims in commit bodies.** feat/foundry's body said every one-line mutant was caught bar one; 12 of 15 tried survived (decor removals, SMIL `values` not ending where they start, ripple amplitude past the pool's edge, glow order). Re-run a handful rather than citing the claim; the harness above took 40 s for 15 mutants on the whole suite. The fix (5602eb0) said "17 mutants, the reviewer's survivors among them, all fail"; decor removals (windows, columns, crust, shimmer, kerb stripes, ladle bucket) and a shortened floor or kerb still survived. Ask for the claim to name which mutants were run.
