---
name: comicspec-motion-checks
description: motion.py, replay, thinking move, spirits (outline/dissolve/double): probes that held, probes that found gaps
metadata:
  type: project
---

First noted 2026-12-06 (feat/0-12-0-motion, 58f1633..606afa2); re-check the code's shape before trusting a detail.

- Probe recipe that held: random `figure()`/`cephalopod()` kwargs (holds, yaw, degrade, wobbly, cutout, thinking move,
  outline/dissolve/double), parse each result with ElementTree for well-formedness and duplicate ids; sweep `EYES` x yaw x
  gaze x glasses x blank x cutout for `motion.tween`'s "differ in more than" error (none found). Specs need a `cast/`
  folder beside them (copy `cast/lucia.yaml` into a scratch dir) or `from:` fails.
- Every animation sits inside an `id="panelN"` group in all tracked strips (walk the ElementTree; check `.click` ids exist).
- New figure keys (`outline`, `dissolve`, `double`) copy `line: wobbly`'s unvalidated `seed`: `seed: "a"` or `[1]` gives a bare
  TypeError from `random.Random` / `seed + 1`. `figure.checked` and `ceph_checked` don't test `seed`.
- `camera: {frame: fig}` ignores a `double`'s `rise`, so a double above a head can leave the panel at a close shot (untested).
- `motion._element` writes `{:g}` for begin/period: exponent forms (below 1e-4) are not SMIL clock values and miss
  `replay`'s `BEGIN` regex (internal callers only, min period .2).
- `compose` repeats the `E("g", ...)` call with and without `style` because `E` writes `style="None"` for None.
