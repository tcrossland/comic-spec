# Backlog

Ordered top to bottom. The top item is what gets picked up next.
Tag each item — type: feat/fix/debt/chore, value: H/M/L, effort: H/M/L — and a
one-line "why now". Optional ID (BL-NN) only if you want plans or commits to
reference items. Next may group its items under a heading for the release they are
meant for ("### <version>"), earliest first, with the rest under "### Unscheduled";
the release ritual lists any item still under a version's heading when that version
is cut. Later is never grouped by release. When an item ships, move its user-facing
outcome to CHANGELOG.md (Unreleased), then delete the line here. Now names the
active plan's file, and reads "(none — no active plan)" when no plan is live.

Strip ideas live in `docs/roadmap.md`; this file holds renderer and tooling work.

## Now (this plan)
- (none — no active plan)

## Next

### Unscheduled
- [ ] Fix Raccord panel 3: Tom's raised arm covers his face — fix — value: M, effort: L — why now: it's the first image on the public README.
- [ ] CI: a GitHub Actions workflow that runs the tests and renders every spec on each push — chore — value: M, effort: L — why now: the repository is public with no checks.
- [ ] Shared cast files: define each character once in `cast/<name>.yaml` and pull it into a spec (`cast: {lucia: {from: lucia}}`), overridable per key — feat — value: H, effort: L — why now: each spec redefines its characters inline, so a third strip reusing one would copy and drift.
- [ ] Named poses: a global library (`pose: point`, `shrug`, `arms-crossed`, `facepalm`, `wave`, `hands-on-hips`) that picks the near or far arm from `yaw` — feat — value: H, effort: M — why now: every gesture is hand-tuned `[upper, bend]` pairs, and the near-arm rule is what failed in Raccord panel 3.
- [ ] Per-character moods: a cast entry carries `moods:` (`surprised`, `smug`, `embarrassed`, …), each bundling eyes, brows, mouth, tilt, lean and blush; a panel says `mood: smug` — feat — value: H, effort: M — why now: panels repeat the same four- or five-key expression combinations, and personality belongs with the character.
- [ ] Voice defaults per character: `speaks: es` and a default balloon `kind` and `size`, so a check can flag a line in the wrong language — feat — value: M, effort: L — why now: language per character is a convention only, kept by hand.
- [ ] Head pitch: heads only yaw and roll; add pitch (looking up or down) by shifting feature latitudes and the cap line — feat — value: M, effort: M — why now: up and down glances are common beats the figures can't play.
- [ ] Hands: replace the circles with a few shapes (open, point, fist, hold) as small symbols oriented along the forearm — feat — value: M, effort: M — why now: named poses like `point` need a pointing hand to read.
- [ ] Seated and crouching poses: add hip rotation so thighs can come forward when seated — feat — value: M, effort: M — why now: both strips are set at a café table, with everyone standing.
- [ ] `comicspec check`: flags spec keys the renderer doesn't know, and warns of a limb crossing a face, a balloon outside its panel or a tangent — feat — value: H, effort: H — why now: these checks are done by eye on a PNG today.
- [ ] Model sheets: `comicspec sheet cast/<name>.yaml` renders a turnaround (yaw -90 to 180) and a grid of the character's moods, doubling as a regression fixture for `figure.py` — feat — value: M, effort: M — why now: pays off once shared cast files exist.
- [ ] Body proportions: `height`, `build` and `head` per figure, beyond the uniform `s` — feat — value: M, effort: M — why now: needed for a child or a tall character, and a step towards the kids'-manga renderer.
- [ ] Per-style renderers: a `render` key (ligne claire, wobbly magazine line via SVG turbulence, hatched, kids'-manga proportions) — feat — value: M, effort: H — why now: the In the Style Of… strip in `docs/roadmap.md` waits on it.
- [ ] Balloon connectors: expose the connectors `letter()` already draws in the spec — feat — value: L, effort: L — why now: the code exists; only the spec key is missing.

## Later / maybe
- Auto-placement of balloons — feat — place them in reading order in the largest empty region above the speaker, checking for tangents; balloons are placed by hand with `at:` today.
- Text measurement — feat — wrap with the real font's metrics (fontTools, licence not yet checked) rather than an average glyph width, for tighter balloons.
- Ears in near-profile — fix — they read a little large; scale them down as the head approaches 90°.
- Export — feat — PNG via `rsvg-convert` and a multi-page PDF.

## Parked (with reason)
- (none)
