# Plan: hip rotation   (approved 2026-12-05)

**Status:** done (2026-12-05) — Stages 1 to 4, reviewed and merged, with Maravillas's floor-sitting Valeria posed

## Goal
Thighs come forward, so a figure sits on a chair or the floor, crouches, or sits cross-legged or in lotus, at
any yaw. A leg given as a mapping is posed in the body in 3D and projected by `yaw`; a leg given as a list keeps
its screen angles and draws as before. Named leg poses go on a new key, `legs:`.

## Why
- Legs are 2D: `legA: [upper, bend]` are screen angles. In profile that already sits a figure (Maravillas puts
  Valeria on the floor with `legA: [85, 0], seat: 0`), but no thigh can come towards the reader, so a figure
  seated facing the reader or at three-quarter can't be drawn. Al revés hides Tom's legs behind his desk.
- Facing the reader both legs are drawn behind the torso, and the near arms are drawn before any leg in front,
  so hands on a lap would be covered.
- `grounded` rests the lower shoe on the ground; a floor sitter rests on its seat.
- `seat_d` and `skirt_d` assume hanging legs, and skirt legs are straight skin lines from the hem.
- The `chair` prop is side-on only, with a seat too high for a seated figure's feet to reach the floor.

## Design
`legA: {forward: 90, knee: 90, out: 10, turn: 0}`, all degrees:
- `forward`: hip flexion, the thigh swung towards the way the figure faces (0 hanging, 90 level, up to 140).
- `knee`: knee flexion, the shin folding back from the thigh's line (0 straight, up to 160).
- `out`: abduction, the thigh swung out to its own side (-20 to 80).
- `turn`: external rotation of the thigh about its own axis, which turns the plane the knee folds in outwards
  (0 to 90); cross-legged and lotus need it to bring the shins across the front.

Body frame: x the figure's right, y down, z the way it faces. The thigh is (0, 1, 0) rotated by out, forward and
turn; the shin is the thigh rotated back by knee in the turned plane. Projected as the head is: screen x =
x·cos yaw + z·sin yaw, depth = z·cos yaw - x·sin yaw, screen y = y.

## Out of scope
- Kneeling, lying down, a wheelchair, piano stools; cephalopods' arms; hands placed on knees by a pose; shoes
  seen sole-on beyond the ellipse turning.
- Updating existing strips (Maravillas, Raccord, Bucle, El portafolio, Al revés): ask first, after this plan.

---

## Stage 1 — 3D legs   [done]
- [x] Project a mapping leg into thigh and shin, drawn as `limb` draws, with a knee cap where the thigh is
  foreshortened below 40% — files: `src/comicspec/figure.py`
- [x] Validate per `.claude/rules/spec-inputs.md`: a list of two numbers or a mapping of the four keys; each
  number refused for bool, non-number, nan, inf or out of range; an unknown key named; `null` keeps 0
- [x] Layering, only with a mapping leg: a leg whose knee is in front of the body's mid-plane goes over the
  torso, sorted by depth; near arms and held objects drawn after it, so hands lie over the lap
- [x] `rested` leaves mapping legs as given; `sheet.py` and `spec._pose` pass mappings through
- [x] Checkpoint: a seated figure at yaw 0, 30, 60, 90, 135 and 180 looked at before Stage 2
- Accept: examples byte-identical; tests for the projection (yaw 90, forward 90 matches the list leg
  `[90, -90]` within 0.01), depth order, hands over the lap, each invalid input; mutants killed

## Stage 2 — seat, skirt and ground for bent legs   [done]
- [x] `grounded` takes the lowest of each shoe and the seat's underside, so a floor sitter rests on its seat
- [x] `seat_d` with a flexed thigh runs round under to the thigh's underside
- [x] With a skirt, a flexed thigh is drawn in the skirt's colour to the knee and the shin in skin
- Accept: renders at the Stage 1 yaws with `seat` 0 and 1, skirt and trousers, on `ground`, cropped at 2x; no
  gap or doubled outline at the hip; tests for the ground rule

## Stage 3 — leg poses and the chair   [done]
- [x] `legs: sit | floor | crouch | cross-legged | lotus` in `poses.py`, resolved in `spec._pose` beside
  `pose`; keys given beside it win; refused on an AI or a cephalopod
- [x] `chair`: default seat lowered to a seated figure's hip height at s 1, and `facing: front`
- Accept: each pose at yaw 0, 45, 90, 180 on `ground`, `sit` on a front and a side chair, cropped at 2x; feet
  and seats on their lines within 2 px; `pose:` arms still apply over `legs:`

## Stage 4 — docs and close   [done]
- [x] `docs/spec-format.md`, CHANGELOG Unreleased, backlog item deleted
- [x] `minnel:code-reviewer` (Sonnet) on the branch: no Critical
- [x] Ask before updating any existing strip: the user chose Maravillas, where Valeria now sits on the floor
  with `legs: floor` and her own seat (no more `seat: 0`); the others stay as they are

## Decisions
- 2026-12-05: legs as a mapping beside the list form, so no existing figure moves; leg poses on `legs:`, apart
  from `pose:`, so a figure can sit and wave; a degraded copy of a seated figure stays seated.
- 2026-12-05 (Stage 1): ranges widened from the plan: `forward` from -45 (a leg swung back, as in a stride)
  and `turn` from -45 (turned in). A posed leg is seen from 30° above (`ELEV`), so a thigh coming at the reader
  shows as a lap; at 18° the lap hid under the torso's hem. Checkpoint: at yaw 0 the seated figure read as
  standing on short legs until a foreshortened thigh (below 60% of its length) was drawn widening to a round
  knee over the shin; with that it reads as seated. The skirt's lap (Stage 2's) came in Stage 1, as the
  straight skirt legs can't bend. List legs are now checked too: two finite numbers.
- 2026-12-05 (Stage 2): a figure sits once a posed thigh comes forward past 45°. Its seat then rests 8 below
  the hips, runs round under to the thigh even at `seat` 0, and is drawn in the skirt's colour with a skirt,
  whose flare and a round seat are dropped. A shoe turns to point along the foot when the toes point up or
  down the page (legs out on the floor).
- 2026-12-05 (Stage 3): values from renders: `crouch` out 15; `cross-legged` forward 80, out 45, turn 65,
  knee 150; `lotus` forward 95, out 55, turn 90, knee 160 (knees wide and level, feet in the lap). Thighs
  spread at least 20 and folded past 90 fill the lap between them, so no ground shows between the thighs.
  The chair's default seat is 384 and back 294, so a `sit` figure at s 1 on ground 425 sits on it; a framed
  print's figure takes `legs` too. Weakest view: `floor` facing the reader, where legs coming straight at the
  reader read as short legs with round knees; a strip should turn the figure.

## Corrections

## Review (2026-12-05, on 43f1338)
No Critical. Three Warnings, three Suggestions:
- W1, the plan's open steps: review ticked; the ask about existing strips is with the user.
- W2, `ground` takes a posed foot's true height while the shoe is drawn with the `ELEV` shift, so a foot
  set forward sinks below the line at yaw 0 and a straight leg swung forward floats at yaw 90: kept as
  meant (nearer is lower; a swung straight leg is lifted), and said so in `docs/spec-format.md`.
- W3, leg errors don't name the figure: as every other error `checked()` raises (`pitch`, `degrade`);
  left for a change across all of them.
- S1, a `null` example in the leg mapping's docs: added. S2, a Changed line for the chair's defaults: not
  needed, as the chair is unreleased. S3, `.claude/launch.json` stays untracked.
- Re-review of 61fd152: no Critical or Warning; its one Suggestion (a swung leg lifts its foot above the
  other foot's level, not off the ground) taken verbatim.

