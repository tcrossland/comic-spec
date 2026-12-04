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

### 0.1.1

### 0.2.0
- [ ] Lettering font: a `font:` key on a page, panel or balloon, with Comic Neue (SIL OFL 1.1) vendored in `fonts/` and loaded alongside Kalam — feat — value: M, effort: L — why now: an example strip lettered in a comic-style font needs it.
- [ ] Lettering lint: warn when a tail ends on a head, a tail crosses another balloon, or a balloon touches its panel border — feat — value: H, effort: M — why now: lettering Bucle took 11 re-renders that only moved balloons.
- [ ] Per-character moods: a cast entry carries `moods:` (`surprised`, `smug`, `embarrassed`, …), each bundling eyes, brows, mouth, tilt, lean and blush; a panel says `mood: smug` — feat — value: H, effort: M — why now: 9 of 57 figure entries (cast and panel, across the five specs) set three or more expression keys by hand, and brows + eyes + mouth + sweat recurs 6 times.
- [ ] Hands: replace the circles with a few shapes (open, point, fist, hold) as small symbols oriented along the forearm — feat — value: M, effort: M — why now: named poses like `point` need a pointing hand to read.
- [ ] Named poses: a global library (`pose: point`, `shrug`, `arms-crossed`, `facepalm`, `wave`, `hands-on-hips`) that picks the near or far arm from `yaw` — feat — value: H, effort: M — why now: 13 of 57 figure entries set both `armA` and `armB` by hand, and the near-arm rule is what failed in Raccord panel 3.
- [ ] Voice defaults per character: `speaks: es` or `speaks: [en, es]` for a bilingual character, and a default balloon `kind` and `size`, so a check can flag a line in a language the speaker doesn't use — feat — value: M, effort: L — why now: language per character is a convention only, kept by hand, and a character may speak more than one language.

### Unscheduled
- [ ] PNG output: `comicspec render -o x.png` runs `rsvg-convert` with `fonts/fonts.conf` — feat — value: M, effort: L — why now: a PNG with the real fonts takes two environment variables and an absolute path today.
- [ ] CI checks `examples/` are current: re-render the example SVGs and fail on any difference — chore — value: M, effort: L — why now: every renderer fix so far needed a manual `cmp` of the examples.
- [ ] Crutches: `hold: [crutch, A]`, a shaft from the hand to the floor, with `hold` taking a list so a figure can use two — feat — value: M, effort: L — why now: figures can't use crutches or any other floor-length aid.
- [ ] More held objects: a registry of things a hand can hold, like `scenes.PROPS`, so a new one doesn't touch `figure()`; start with a wand, a magnifying glass, a handheld games console (generic, no maker's design), keys, a handbag, a school backpack (held by a strap, or worn, which anchors at the shoulders) and a hand-rolled cigarette — feat — value: M, effort: M — why now: `hold` knows only a mug, a glass, a cigarette and a phone, and strips need more; it builds on the list form of `hold` in the crutches item above.
- [ ] Check the filters in a browser: `line: wobbly` and `degrade` have only been looked at in rsvg — chore — value: M, effort: L — why now: the HTML output is viewed in browsers, which may draw `feDisplacementMap` and blur differently.
- [ ] Seated and crouching poses: add hip rotation so thighs can come forward when seated — feat — value: M, effort: M — why now: Raccord and Bucle stand at a café table, and El portafolio hides its interviewers' legs behind a desk.
- [ ] Body proportions: `height`, `build` and `head` per figure, beyond the uniform `s` — feat — value: M, effort: M — why now: a child can only be drawn as a scaled-down adult with `s`; `degrade` already scales the head, so reuse that.
- [ ] Model sheets: `comicspec sheet cast/<name>.yaml` renders a turnaround (yaw -90 to 180) and a grid of the character's moods, doubling as a regression fixture for `figure.py` — feat — value: M, effort: M — why now: shared cast files now exist (Lucía, Tom, Ren, Mika) alongside private ones.
- [ ] Head pitch: heads only yaw and roll; add pitch (looking up or down) by shifting feature latitudes and the cap line — feat — value: M, effort: M — why now: up and down glances are common beats the figures can't play.
- [ ] `comicspec check`: flags spec keys the renderer doesn't know and warns of a limb crossing a face (the lettering checks are the lint above) — feat — value: H, effort: H — why now: these checks are done by eye on a PNG today.
- [ ] Per-style renderers: extend `line` beyond `clean` and `wobbly` with `ligne-claire` and `hatched`; kids'-manga proportions come from body proportions — feat — value: M, effort: H — why now: the In the Style Of… strip in `docs/roadmap.md` waits on it.
- [ ] Text measurement: wrap with each font's real advance widths, from a width table committed to the package (the installed package doesn't ship `fonts/`), rather than one average glyph width — feat — value: M, effort: M — why now: the fonts are vendored now, real Kalam runs narrower than `CW = 0.64` so balloons come out roomy, and Comic Neue's widths differ again.
- [ ] Balloon connectors: expose the connectors `letter()` already draws in the spec — feat — value: L, effort: L — why now: the code exists; only the spec key is missing.

## Later / maybe
- Auto-placement of balloons — feat — place them in reading order in the largest empty region above the speaker, checking for tangents; balloons are placed by hand with `at:` today.
- Ears in near-profile — fix — they read a little large; scale them down as the head approaches 90°.
- PDF export — feat — a multi-page PDF of one or more strips.

## Parked (with reason)
- (none)
