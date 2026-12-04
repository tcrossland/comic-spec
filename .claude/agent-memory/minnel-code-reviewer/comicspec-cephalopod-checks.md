---
name: comicspec-cephalopod-checks
description: Review checks for comicspec cephalopods (cephalopod.py, kind dispatch in spec.py, cephalopod sheets): circular tests against ceph_voice/bounds, arm numbering not pinned, held objects vs arm depth, tilt vs framing
metadata:
  type: project
---

Checks for `src/comicspec/cephalopod.py` and its dispatch (first noted 2026-12-05, feat/cephalopods at 23501e9; re-check the code's shape before trusting a detail).

**Circular tests.** Tail tests compare the tail with `ceph_voice` itself, and the ground and sheet-framing tests use `bounds`, which shares `_grounded` and `_arms` with the drawing. Mutation runs survive there: flipping the sign of `ceph_voice`'s tilt rotation, reversing the arm numbering (`(k - 4.5)*45`), moving the tentacles, storing a string arm key unparsed (`poses[k]`), dropping the side-on bulge, flipping the default curl, and dropping `s` from `_ceph_face_cam`. Ask for tests that read the drawn SVG: the mouth path's centre after the face group's transform and the mantle's `rotate`, and each arm's root x and z at yaw 0 against the documented numbering.

**Depth of held objects.** At 23501e9 every held object is drawn after the near arms, so an object in a far arm (behind the mantle) floats on the mantle and face while its arm is hidden. Render `arms: {1: [165, 10]}, hold: [phone, 1]` at yaw 0 to see it.

**Framing.** `bounds` uses arm centre lines and a fixed `MANTLE_BOX`, and ignores `tilt` and held objects; a tilted squid's top swings ~90 px sideways. The arm outline sits ~1 px below `ground` (half width at a thin tip), which is fine.

**Mutation runs.** The full suite runs in about 0.6 s, so mutate a scratch copy (`git archive HEAD | tar -x`, `PYTHONPATH=<copy>/src`) and run all of it. A small `mut.sh name file old new` that asserts `old` occurs once, copies the tree, replaces, runs pytest and prints the tail line works well.

**Dispatch.** `spec.KINDS` is a dict, so an unhashable `kind` (a YAML list) raises TypeError instead of the ValueError the old tuple test gave. `_voice`'s phone search short-circuits on `screen` before `phone_hand`, which is what keeps numbered cephalopod holds out of the person-only `pairs`.

Related: [[comicspec-held-objects-checks]], [[comicspec-review-checks]]
