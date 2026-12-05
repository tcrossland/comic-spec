---
name: comicspec-face-checks
description: Review checks for face keys and moods (figure.face, face_marks, moods.with_mood): blank and cutout-back leaks, profile mouths, gaze overflow, squid mantle width, mood paths that skip _pose, weak tests
metadata:
  type: project
---

Checks for face features (first noted 2026-12-05 on feat/faces at 38c8ba6; re-check the code's shape before trusting a detail).

**`blank` and `cutout: back` clear keys one by one.** `figure()` calls `head(dict(p, eyes="none", mouth="none", blush=False, glasses=False, sweat=False))` for a blank face, and `cutout: back` sets `blank=True` on a copy of p. Any new face key (marks, gaze, …) not added to that dict draws on the blank face and on the cardboard back. On 38c8ba6 `marks` leaked: vein, gloom, shock and blush-lines all drew on a cutout's back. Render `figure(blank=True, …)` and `figure(cutout="back", …)` with every new key set.

**Profile mouths.** Every mouth sits at `mx = R*.86*sn(H)`, on the face outline at yaw 70 (old ones too). Mouth width shrinks with `cs(H)` (floor .35) but fixed heights and fixed-count details don't: `gritted`'s five gap lines turn the 6-tall bar into a black blob from about yaw 55. Render each new mouth at yaw 0, 45, 55, 70 and zoom (`rsvg-convert -z 16`, crop).

**Gaze overflow.** Moved irises and catchlights aren't clipped to the eyeball. With `gaze: left` the catchlight and the sparkle star's tip land on skin by about 1 px at s=1; the sparkle star pokes out by ~0.3 px with no gaze. Check any moved part against the eyeball ellipse at the part's y.

**Marks on cephalopods.** `face_marks` draws in the face group (`translate(0 fy) scale(k)`), sized to a head of radius R, not to the mantle. A squid's mantle is narrower than the scaled face (half-width ~26 vs R*k 36): gloom and vein reach its outline and shock lines end on it. Render all three species with every mark, at yaw 0 and 60.

**Cephalopod shock lines** (since 6c98568, 2026-12-05: `cephalopod._shape`/`_shock` cast rays from the mantle's centre to a hull and start 8 past it). `_shape` is a third copy of the mantle's geometry (with `_mantle` and `mantle_outline`); at 6c98568 it left out `_face_side`, so side-on (|yaw| ≳ 75) an octopus's or squid's -15°/15° line started inside the face bulge. Check any shape list against `_mantle`'s full point set at yaw 0, 60, 75, 90; the shock test built its body from `_shape` itself (circular) at yaw 0 only.

**Iris vs eyeball.** With gaze left/right the open eye's iris (`ex+dx`, dx .28 rx, rx .72 rx, centred .35 ry low) bulges ~0.5 px past the eyeball at s=1 (lower outer side); a shift of ~.15 rx stays inside. Catchlights with gaze never exceed the ahead case (swept every yaw at 6c98568); the far eye at |yaw| ≈ 56 overflows ahead too (r floor 1.1 vs rx 0.8), on main as well.

**Weak tests seen.** `cephalopod(**kw) != cephalopod()` with several keys survives dropping `face_marks` from the cephalopod. A turn test comparing x at ±H survives moving the vein to the far temple (symmetric). Fade tests at degrade 1 only don't pin "fades early". At 6c98568 these survived: drawing the face's shock as well as the mantle's (test counts sw=2 lines only), the vein ignoring `wide` (test checks path end points, not stroke width), the half eye's iris at full gaze shift (tests check whites only), and `_shape` mutations (no lean, no fins). Mutation recipe in [[comicspec-cephalopod-checks]]; run the mutated copy via `sys.path.insert(0, copy/src)` and `pytest.main`, asserting `comicspec.__file__`.

**Byte-identity.** Beyond `examples/`, compare main vs branch over ~600 random old-valid poses plus cephalopods (recipe in [[comicspec-review-checks]], byte-identical claims); identical on 38c8ba6.

**Moods** (since feat/moods, 2026-12-05: `moods.with_mood`, called from `spec._pose`; `mood`/`moods` in `spec.NOT_DRAWN`). Anything that reads a cast look *without* `_pose` sees raw `mood`/`moods`: on 8e37147 `sheet._ceph_sheet` passed `_standing(look)` (which keeps them) to `cephalopod.bounds`/`face_at`, whose `ceph_checked` refuses them, so any cephalopod cast file with `moods:`/`mood:` or a card pose `mood:` couldn't be sheeted; and `spec._screen` drops NOT_DRAWN keys before `ai_checked`, so an AI's `mood` on a screen panel went from refused (main) to silently ignored. Probe each drawer path (person, cephalopod, AI figure, AI screen panel, AI on a held phone, every sheet kind) with `mood`, `moods` and a mood setting `hyaw`/`lean`/`tilt` (a cephalopod refuses hyaw and lean). Fixed at c68a969: sheets frame `sheet._drawn` (with_mood, NOT_DRAWN stripped); `_face_cam` shifts `_head_cam` by the head-outline centre delta (exact-equality short-circuit keeps global-mood sheets byte-identical); `with_mood` merges entry and figure `moods:` via `moods._own`; `_screen` refuses. Still open at c68a969: an AI shown only on a held phone (`_pose`'s `screen` branch reads `ai["mark"]` alone) accepts `mood` and any unknown key, as on main; a cephalopod mood with `hyaw`/`lean` fails with "a cephalopod has no hyaw", naming neither the mood nor the file, and a sheet draws every mood so an unused one breaks it; the cephalopod face camera following `tilt` is untested (the test only renders). Render a scratch sheet with `tilt`+`lean` and `hyaw` moods and crop the face rows (`sips -c H W --cropOffset Y 0`).

**Pre-existing, seen while testing:** `lint.border_gap` raises ZeroDivisionError on a scratch spec of one tier with two `{w: 1}` panels and a balloon each, on main too.

Related: [[comicspec-strip-checks]], [[comicspec-cephalopod-checks]]
