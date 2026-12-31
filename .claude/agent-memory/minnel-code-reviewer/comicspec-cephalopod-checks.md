---
name: comicspec-cephalopod-checks
description: Review checks for comicspec cephalopods (cephalopod.py, kind dispatch in spec.py, cephalopod sheets): circular tests against ceph_voice/bounds, mutation survivors, held objects per arm, tilt vs framing, the SVG-parsing mouth helper
metadata:
  type: project
---

Checks for `src/comicspec/cephalopod.py` and its dispatch (first noted 2026-12-05 on feat/cephalopods at 23501e9, re-reviewed at 192301d; re-check the code's shape before trusting a detail).

**Circular tests.** Tail tests compare the tail with `ceph_voice` itself, and ground and sheet-framing tests use `bounds`, which shares `_grounded` and `_arms` with the drawing. Since 8f3b0ed, `_drawn_mouth` in the tests reads the smile from the SVG (outer translate/scale, the mantle's `rotate`, the face group's translate/scale, the one path with stroke-width 1.7) and `test_the_voice_is_the_mouth_as_drawn` checks `ceph_voice` against it. Limits: it only works for `mouth: smile` (a frown matches the same regex and reads ~11 px off; `flat` has no Q and raises), and none of its poses set `ground`, so dropping `_grounded` from `ceph_voice` survives (a grounded octopus with raised arms is off by ~100 px).

**Survivors still open at 192301d:** `ceph_voice` without `_grounded`; flipping the y sign of `bounds`' rotated mantle box (the tilt test checks x only).

**Depth of held objects.** Fixed at 8f3b0ed: `with_held` in `cephalopod()` draws each object right after its own arm, so a far arm's object sits behind the mantle. Side effect: a near arm's object can now be covered by a nearer arm drawn later (sorted by root `z`); depth-correct, not a bug.

**Framing.** `bounds` rolls `MANTLE_BOX`'s corners with `tilt` (SVG rotate convention, x cos - y sin) since 8f3b0ed; it still ignores held objects. The arm outline sits ~1 px below `ground`, which is fine.

**Mutation runs.** The full suite runs in about 0.6 s, so mutate a scratch copy (`git archive HEAD | tar -x`, `PYTHONPATH=<copy>/src`) and run all of it. A `mut.sh name file old new` that counts `old` with Python's `str.count` (not `grep -c`, which counts lines and breaks on multi-line patterns), copies the tree, replaces, runs pytest and prints the tail line works well. Don't run that pytest with `python -I`: it ignores `PYTHONPATH`, so the editable install (unmutated) is tested and every mutant "survives" (2026-12-05). Include a no-op mutant as a control.

**Dispatch.** `_kind` refuses a non-string `kind` (a YAML list) with ValueError since 8f3b0ed. `_voice`'s phone search short-circuits on `screen` before `phone_hand`, which keeps numbered cephalopod holds out of the person-only `pairs`.

**Sheets.** `_ceph_sheet` builds `hero`/`rest` with the same expression as `sheet._standing`; check whether it now reuses it.

**Golden fixtures from main.** To confirm a fixture "from main's tree", `git archive main src | tar -x` into scratch and import with `importlib.import_module("comicspec.figure")`: `comicspec.figure` as an attribute is the function, shadowed by the package's `__init__`.

Related: [[comicspec-held-objects-checks]], [[comicspec-review-checks]]

**A head fix that keys off `figure.face`'s `outline` skips cephalopods** (2026-12-31): `cephalopod` calls `face`
with no outline, so anything `face` keeps on a person's head (mouth, cheek marks) isn't kept on a mantle. At d5ba107
an octopus or squid with `blush: true` at yaw 45 has the far blush wholly off the mantle. Render species x yaw.
