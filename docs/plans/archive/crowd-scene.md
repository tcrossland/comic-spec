# Plan: a large drawn scene   (approved 2026-12-31)

**Status:** done (2027-01-01)

## Goal
One large panel can hold what an editorial cartoonist's would: a crowd in suits seen from behind, big hands in the
foreground, loose objects in the air, painted shading under pen strokes, and a line that looks drawn. The plan ends
with a scene of our own that uses all of it.

## Out of scope
- Copying any cartoon. The last stage's scene is our own subject and composition (the Originality invariant).
- The rest of "Clothes and outfits", "Age" and "Mudras" in the backlog.
- Lying, walking or running figures.
- A brush line or a watercolour wash (`sunday`, in the backlog).
- A crowd generator. The figures are placed by hand.

## Where it starts from
A trial scene was drawn with today's keys and judged against that kind of picture. `head_size`, `build`, the bald head
and the turned-up collar came out of it and are built. These gaps are left:

| Gap | What is drawn today | Stage |
|---|---|---|
| Suits | a coloured top, or a `coat` to mid-shin; from behind, no shirt collar, vent or stripe, and each arm is a tube laid beside the back | 1 |
| Hands | `open` is one outline with a thumb, a mitten once it is large; `line: hatched` leaves hands bare | 2 |
| Loose objects | each coin placed by hand, 27 of them for one handful | 3 |
| Pen over paint | `line: hatched` strokes a flat fill and leaves a gradient bare | 4 |
| A drawn line | `line: wobbly` shakes figures only, so scenery stays ruled; a figure can't be both wobbly and hatched | 5 |

The order is value for effort, the cheapest gain first. The drawn line is worth as much as the suit but costs the
most, so it comes last of the five.

**How it runs.** One branch a stage, reviewed once before it merges. Each stage that adds a look starts with a trial,
rendered and looked at before the key's name and values are fixed. After each stage the trial scene is drawn again,
before and after, for the maintainer to judge; it stays outside the repository. Existing strips stay byte-identical
unless a stage says otherwise.

---

## Stage 1 — a suit   [done]
- [x] Trial: a figure in a suit at yaw 0, 45, 90, 150 and 180, arms down and one raised, at `build` 0 and 1
- [x] `coat: suit`: a jacket to the hip. From behind, a band of shirt above its collar, a centre seam and a vent. From
      the front, lapels, the shirt in the V and a tie — files: `src/comicspec/figure.py`,
      `src/comicspec/suit.py`
- [x] Its colours: `coat_colour` for the jacket, and for the trousers unless `bottom` is given; keys for the shirt and
      the tie, with `null` for no tie
- [x] Pinstripes: a stripe colour that runs down the back, the sleeves and the trousers, following each limb
- [x] A sleeve joined to the shoulder: no outline between the two where the arm hangs or lifts, on a suit only
- [x] A shirt cuff at each wrist
- [x] The schema, `docs/spec-format.md`, the changelog; the backlog's "Clothes and outfits" narrowed
- Acceptance: the trial's turns looked at at 2x, sitting and crouching too; tests for each colour, the stripes' angle on
  a bent arm, `null`, and the refusals `.claude/rules/spec-inputs.md` asks for. Every example is byte-identical.
- Model: Opus 5.6. The shoulder join is a drawing problem in the renderer's most tangled function.

## Stage 2 — hands with fingers   [done]
- [x] Trial: each new shape at `s` 1 and 3, palm and back, both thumbs, at six forearm angles
- [x] `throw`, fingers spread and just let go, and `grasp`, fingers curled over a handful — files:
      `src/comicspec/hands.py`
- [x] `open` with fingers once it is drawn large. The trial settles the size at which they show. This one changes
      existing strips: list them, and look at each
- [x] `line: hatched` and `shadow: solid` shade a hand drawn that large
- [x] The schema, `docs/spec-format.md`, the changelog, the changed examples
- Acceptance: a stranger to the spec can say which hand is throwing and which is grabbing, from the trial sheet alone;
  a degraded hand still softens to the circle; tests that the fingers stay on the hand at every angle.
- Model: Opus 5.6. Hands are judged by eye, and one change reaches existing strips.

## Stage 3 — scatter   [done]
- [x] `{type: scatter, name: <group>, count, seed}`: a group repeated along an arc or inside an outline, with a range
      for its scale and its turn — files: a new module, registered in `src/comicspec/scenes.py`
- [x] Along an arc, the scale can run from one end's to the other's, so a handful thrown away from the reader shrinks
- [x] An upper bound on `count`, and on what one page can hold through nested groups
- [x] The schema, `docs/spec-format.md`, the changelog; CLAUDE.md's "Layout of the code"
- Acceptance: the trial's 27 hand-placed coins become one item, and its heap another, with no script; the same seed
  draws the same scatter on every render; tests that each copy lies in the outline or along the arc. Every example is
  byte-identical.
- Model: Sonnet 5.6. The keys are settled in the backlog, and each rule has a right answer to test.

## Stage 4 — hatching over a gradient   [done]
- [x] `line: hatched` strokes a `shape` filled with a gradient: bare where its stops are light, single strokes as they
      darken, crossed where darkest — files: `src/comicspec/ink.py`
- [x] The three thresholds are those a flat fill uses, measured on the tone at each place, linear and radial, with a
      stop's opacity taken over what is under it or left out, as the trial decides
- [x] `docs/spec-format.md`, the changelog
- Acceptance: a wall that fades from light to dark is stroked only at its dark end, at zoom 0.5, 1 and 1.85; tests
  that a gradient of one colour hatches as its flat fill does. No strip has a hatched panel with a gradient in it, so
  every example is byte-identical.
- Model: Sonnet 5.6, since a flat fill's hatching says what is right. Opus 5.6 if clipping by tone needs a new method.

## Stage 5 — a drawn line   [done]
- [x] Trial, before any key: one panel, figures and scenery, at three amounts, by two methods: a filter as `wobbly`
      has, and strokes rebuilt as outlines that swell and thin. Compare looks, file size and render time
- [x] The maintainer picks the method, or stops the stage here
- [x] `hand: 0` to `1` on a page, a panel or an item, over figures and scenery alike, and with `line: hatched`: lines
      that overshoot and don't quite close, uneven pressure, a slight tremor — files: `src/comicspec/handline.py`
- [x] A line at the same width on the page at any zoom, as ink is now
- [x] The schema, `docs/spec-format.md`, the changelog; the backlog's "A hand's line" narrowed to what is left
- Acceptance: the trial panel at 2x reads as drawn, not as ruled lines shaken; lettering and panel borders are
  untouched; a page with it on stays under a size the trial sets. Every example is byte-identical.
- Model: Opus 5.6. The method is open, and only looking can settle it.

## Stage 6 — the scene   [done]
- [x] A subject for one large panel, chosen with the maintainer, by the steps in `.claude/commands/new-strip.md`
- [x] The spec, its renders, its gallery page and changelog line
- [x] Whatever it still needs by hand, such as a glow round an object, goes to the backlog
- Acceptance: the maintainer reads it. Nothing in it is a path standing in for a feature this plan built.
- Model: Opus 5.6. It is composition and judgement by eye.

The model for each stage is a judgement from what the stage asks for, not from a measured run.

---

## Deviations
- 2026-12-31 — Stage 1: the shirt has no key of its own. It is the figure's `top`, so a character keeps its colour when
  the jacket comes off.
- 2026-12-31 — Stage 1: the suit is drawn in a new module, `suit.py`, from measures that `figure.py` passes it.
- 2026-12-31 — Stage 1: a thigh pointing at the reader has no stripes. It is drawn as one round shape, with no length
  for them to follow.
- 2026-12-31 — review: standard, d9f2fce..28dbfa5, 139 s, 127,472 tokens, 1 Critical, 1 Warning, 2 Suggestions
  - Critical · src/comicspec/spec.py · `bottom: null` in a spec gave default trousers, not the suit's
  - Warning · src/comicspec/figure.py · a skirt had stripes sitting and none standing
  - Suggestion · src/comicspec/figure.py · the cloth's colour was compared case-sensitively
  - Suggestion · src/comicspec/suit.py · a raised arm's join cuts the stripes off square; left
- 2026-12-31 — review: light, re-run, 28dbfa5..530e494, 31 s, 56,673 tokens, no findings
- 2027-01-01 — Stage 2: `grasp` is seen from the side, with a gap between finger and thumb. A fan of bent fingers was
  tried and read as a claw. It holds nothing itself: a prop drawn over it fills the gap.
- 2027-01-01 — Stage 2: a hand's size is the figure's `s` times the camera's zoom, so `spec.py` passes the zoom to the
  figure. Four strips change: Comic and Se ve todo to look at, De cerca and Do central outside their panels only.
- 2027-01-01 — Stage 2: an `open` hand raised on a figure facing the reader now shows its palm once it has fingers. A
  small one still shows its back, so that no other strip changes.
- 2027-01-01 — Stage 2: the stranger's test is met for `grasp` and not for `throw`. One fresh agent, shown the shapes
  with no labels and no coins, knew the grasp, but took `open` for the hand that had thrown, with `throw` its second
  choice. The maintainer accepted the shapes as drawn, from the labelled sheet.
- 2027-01-01 — Stage 2: Se ve todo's phone layout had a balloon touching the old hand's thumb, and it covered the new
  one's tip. The balloon is wider and higher there, in two lines.
- 2027-01-01 — review: standard, 29addfe..d63e912, 110 s, 116,320 tokens, 3 Suggestions
  - Suggestion · src/comicspec/hands.py · a large `open` hand reaches past the box `extent` frames
  - Suggestion · docs/backlog.md · the Mudras item's reason was out of date
  - Suggestion · docs/plans/crowd-scene.md · the status still said the review was pending
- 2027-01-01 — Stage 3: a scatter is hooked into `spec.py` beside the placed group, and not registered in `scenes.py`,
  since it needs the page's groups and a drawer there sees only its own keys. `scatter.py` says where each copy goes.
- 2027-01-01 — Stage 3: the trial's 27 coins are two items, one for each hand that throws; a group can hold both.
- 2027-01-01 — Stage 3: `s: [low, high]` is a range everywhere, and a scale that runs along an arc is `{from, to}`, so
  one form never means two things.
- 2027-01-01 — Stage 3: a scatter takes at most 500 copies, and a page draws at most 20,000 props through its groups,
  each copy counted. At that limit a page of coins is about 5 MB. It drew in 0.2 s as nested scatters of 100, and in
  1.4 s as 20 outline scatters of 500, where placing the copies is the cost.
- 2027-01-01 — review: standard, 150023c..a087d8a, 133 s, 89,331 tokens, 1 Warning, 3 Suggestions
  - Warning · src/comicspec/spec.py · nested scatters of an empty group got round the page's limit
  - Suggestion · docs/plans/crowd-scene.md · the status was stale, and one timing left out outline scatters
  - Suggestion · src/comicspec/schema.py · the schema gave an outline's points no upper limit
  - Suggestion · src/comicspec/scatter.py · the page's limit leaves out the cost of placing copies; left
- 2027-01-01 — review: light, re-run, a087d8a..3e41dd8, 48 s, 51,712 tokens, 1 Suggestion
  - Suggestion · src/comicspec/spec.py · the page's limit leaves out the wrappers of a long chain of groups; left
- 2027-01-01 — Stage 4: a gradient takes single strokes below a tone of .6, not a flat fill's .8, where an orange
  sunset was ruled with long diagonals. Crossing keeps a flat fill's .4. The third threshold, a small shape's, is kept
  too, on the gradient's average tone.
- 2027-01-01 — Stage 4: a flat fill of a tone between .6 and .8 is still hatched on its far half, where a gradient
  that stays between them is bare. The trial scene's two legs, at .60 to .65, lose their strokes by it.
- 2027-01-01 — Stage 4: a see-through stop's tone is taken over white, not over what is under it, which the pass
  doesn't know. Strokes over a surface already hatched lie on that surface's own.
- 2027-01-01 — Stage 4: a palette style's bands end the strokes at their edge, with no ragged ends past it.
- 2027-01-01 — review: standard, 5623516..125b895, 162 s, 95,843 tokens, 3 Suggestions
  - Suggestion · tests/test_hatch_gradient.py · four behaviours of the gradient's strokes had no test
  - Suggestion · src/comicspec/ink.py · a shape's `s` scales its hatching's spacing, flat fills too; left
  - Suggestion · src/comicspec/ink.py · one colour spelled two ways; refuted by a test, now kept
- 2027-01-01 — Stage 5: the trial had a third method, a filter's wobble on strokes of one width. The filter took three
  times as long to draw as a PNG (0.93 s against 0.3 s), and the two rebuilt lines took the same time as today's.
- 2027-01-01 — Stage 5: a stroke's wander, swell and taper shrink with its length, and a ring's with how far across it
  is. In the trial a small mouth filled with ink and brows thinned to nothing at 1.
- 2027-01-01 — Stage 5: the limit of three times the plain size holds for hatched pages, and a test keeps one. The trial
  scene goes from 226 KB to 494 KB. An unhatched strip can go past it: with `hand: .6`, *Retirada* is 4.8 times its
  size, and *Squeeze*, which is mostly graph paper, 13 times (35 KB to 473 KB), the most of the 48 strips.
- 2027-01-01 — Stage 5: a layer takes no `hand`, since the stage asks for a page, a panel or an item.
- 2027-01-01 — review: standard, b848ee7..9595e8b, 110 s, 94,767 tokens, 1 Critical, 3 Suggestions
  - Critical · src/comicspec/spirits.py · smooth curves (`t`, `s`) were read as straight, so waves went flat
  - Suggestion · src/comicspec/handline.py · a see-through shape's fill showed through its redrawn line
  - Suggestion · tests/test_handline.py · a framed print and a quoted great wave had no test
  - Suggestion · the commit's record · no turnaround with `hand` was recorded
- 2027-01-01 — Stage 5: the reviewer asked for more depth, so a bug hunt (`/code-review high`, b848ee7..3cdf576) went
  before a thorough re-run. Its four faults were fixed first, so that the re-run reads the fixes too:
  - src/comicspec/handline.py · a lit noir room's two copies of a line strayed differently
  - src/comicspec/handline.py · dots drawn as round line ends vanished
  - src/comicspec/handline.py · graph paper, girders and spokes tapered like hatching
  - src/comicspec/handline.py · a huge zoom took time and memory in proportion
- 2027-01-01 — review: thorough, re-run, b848ee7..35b1321, 445 s, 162,934 tokens, 2 Critical, 5 Suggestions
  - Critical · src/comicspec/motion.py · a panel with a `hand` in it no longer replayed on a click
  - Critical · src/comicspec/handline.py · animations moved onto the group outside their own
  - Suggestion · docs/spec-format.md · copies of a drawing stray alike, which the page denied
  - Suggestion · src/comicspec/handline.py · a launch tower's arm marks taper as hatching; left, and said
  - Suggestion · src/comicspec/handline.py · a short thick flick loses its round ends; left
  - Suggestion · src/comicspec/handline.py · a dot wound against the strokes it may lie on
  - Suggestion · src/comicspec/handline.py · a control character in art text stops with a parser's error; left
- 2027-01-01 — review: standard, re-run, 35b1321..ea26607, 132 s, 76,156 tokens, 2 Warnings
  - Warning · docs/spec-format.md · a prop that moves may be drawn afresh, which the page denied
  - Warning · tests/test_handline.py · the way a dot winds had no test
- 2027-01-01 — Stage 6: the scene needed a `park` background, `bench` and `tree` props and tequeños with no plate, which
  the plan hadn't named. They are in a new module, `park.py`.
- 2027-01-01 — Stage 6: still drawn by hand: the paper bag, and a shadow under each standing figure. The bag is one-off
  art; cast shadows are in the backlog.
- 2027-01-01 — Stage 6: each figure's face is its lit side, though the shadows say the light is on the left. With
  `light: left`, hatching covered the faces turned right.
- 2027-01-01 — Stage 6: on a phone the whole scene shows in a taller panel. Its balloons are set for that width. The
  sign's lettering is small there, about 6 px in Spanish and 4 px in English.
- 2027-01-01 — review: standard, aeef3a9..3906a2d, 75 s, 94,348 tokens, 4 Suggestions
  - Suggestion · docs/plans/crowd-scene.md · the title doesn't say what the small sign says
  - Suggestion · specs/no-dar-de-comer.yaml · a comment gave each of the flock a look of their own
  - Suggestion · specs/no-dar-de-comer.yaml · the alt text called the speaker the nearest, and over the bench
  - Suggestion · docs/backlog.md · the plan's status would be stale after the merge

## Decisions
- 2026-12-31 — This plan goes before `docs/plans/moving-strips.md`, which stays approved — by the maintainer.
- 2026-12-31 — A suit is a kind of `coat` — because a coat already has a colour, sleeves, a collar,
  shading and a way to take it off in a panel. An `outfit:` key was the alternative: it needs its own version of each.
- 2026-12-31 — The drawn line is tried before it has a key — because it is the costliest gap, and
  the trial may show that a cheaper line is enough.
- 2027-01-01 — Fingers show from twice a hand's own size on the page — by the maintainer, from the trial sheet.
- 2027-01-01 — A gradient is stroked below a tone of .6, and one that fades to transparent is stroked too — by the
  maintainer, from the trial panels.
- 2027-01-01 — `hand` redraws each line as the outline of a stroke that swells and thins, not by a filter — by the
  maintainer, from the trial panels.
- 2027-01-01 — The scene is *No dar de comer / Do Not Feed*: consultants fed in a park behave like pigeons — by the
  maintainer, from four subjects, a script and the drawn panel.

## Corrections
(none yet)
