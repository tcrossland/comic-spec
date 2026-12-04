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

### 0.2.0

### 0.3.0
- [ ] More held objects: a registry of things a hand can hold, like `scenes.PROPS`, so a new one doesn't touch `figure()`, and a list of `[object, hand]` pairs for `hold` so a figure can hold several things at once; start with a keyboard, a laptop, a wand, a magnifying glass, a handheld games console (generic, no maker's design), keys, a handbag, a school backpack (held by a strap, or worn, which anchors at the shoulders) and a hand-rolled cigarette — feat — value: H, effort: M — why now: a cephalopod's tentacles hold several things at once, `hold` knows only a mug, a glass, a cigarette and a phone, and each new one means editing `figure()`.
- [ ] Cephalopod figures: `kind: cephalopod` (`octopus`, `squid`, `cuttlefish`) drawn as a mantle with the people's eyes, brows and mouths, and eight or ten tentacles as bendable curves that can each hold something. Dispatched like `kind: ai` — feat — value: H, effort: H — why now: Los cefalópodos in `docs/roadmap.md` waits on it, and the only cast member that isn't a person is an AI's mark; builds on more held objects above.
- [ ] Quantum and blockchain props: a quantum computer (a cryostat's stacked gold plates, with no maker's design), qubits as spheres with an arrow, a chain of blocks linked by hashes, a padlock that can be drawn broken, and screens to work them, with the keyboards from more held objects — feat — value: M, effort: M — why now: Los cefalópodos needs them, and the AI strips talk about computing with nothing to draw it but phones, laptops and monitors.
- [ ] Datacentre background: rows of racks with status lights and a cold aisle — feat — value: M, effort: L — why now: Los cefalópodos needs somewhere to break in, and Claudia has nowhere to be shown running.

### 0.4.0
- [ ] Lettering lint: warn when a tail ends on a head, a tail crosses another balloon, or a balloon touches its panel border — feat — value: H, effort: M — why now: lettering Bucle took 11 re-renders that only moved balloons.
- [ ] Per-character moods: a cast entry carries `moods:` (`surprised`, `smug`, `embarrassed`, …), each bundling eyes, brows, mouth, tilt, lean and blush; a panel says `mood: smug`, and character sheets draw a cast file's own moods ahead of their six defaults — feat — value: H, effort: M — why now: 16 of 75 figure entries for people (cast and panel, across the seven specs) set three or more of eyes, brows, mouth, sweat, blush, tilt and lean by hand, and brows + eyes + mouth + sweat recurs 8 times.
- [ ] Hands: replace the circles with a few shapes (open, point, fist, hold) as small symbols oriented along the forearm — feat — value: M, effort: M — why now: named poses like `point` need a pointing hand to read.
- [ ] Named poses: a global library (`pose: point`, `shrug`, `arms-crossed`, `facepalm`, `wave`, `hands-on-hips`) that picks the near or far arm from `yaw` — feat — value: H, effort: M — why now: 17 of 75 figure entries for people set both `armA` and `armB` by hand, and the near-arm rule is what failed in Raccord panel 3.
- [ ] Screen close-ups: a panel that shows a device's screen head-on and fills the frame (`phone`, `tablet`, `laptop`), with the bezel at the panel's edge and a chat inside: messages as rows, left or right by sender, lettered as chat balloons, with an AI's mark as its avatar. Adds `tablet` as a device — feat — value: H, effort: M — why now: Claudia lives on screens, and zooming the camera onto a laptop only enlarges a small drawing; a screen gag needs the screen at panel size.
- [ ] Expressivity: more faces for close-ups — eyes (sparkling, tearful, half-lidded, looking aside), one brow raised, mouths (grin, gritted teeth, wavy, pout) and marks (anger vein, blush lines, shock lines, gloom on the face); line weights that stay even when the camera zooms in on a face — feat — value: H, effort: M — why now: close-ups on a face are a camera zoom away, but the face has five eyes and five mouths, and strokes thicken with the zoom.
- [ ] Emanations: an `emit:` key on any figure or AI cast member (`gloom`, `love`, `peace`, then `anger`, `sparkle`, `sleep`, `music`) that draws a mood around it: dark wisps rising, floating hearts, soft rays, steam puffs, sparkles, a trail of Zs, notes. It follows the figure and scales with it, and may drift under the 5 s animation limit — feat — value: H, effort: M — why now: the only mood drawn around a figure is the `gloom` prop's vertical lines, placed by hand at fixed x positions (Detrás panel 4), and Claudia's sinister colour has nothing to show it off.
- [ ] Sinister looks, and other temperaments (`sinister`, `smug`, `menacing`, `saintly`): a shadow across the upper face with glinting eyes, a thin wide grin, lighting from below, and the same for an AI's mark (narrowed eyes, a sharp grin); a temperament can go on a cast entry so the character always wears it, and pairs with `emit:` — feat — value: M, effort: M — why now: a figure can only look sinister through `brows: angry` and `eyes: narrow`, which read as cross, and Claudia's new colour is sinister while her face is not; builds on per-character moods and expressivity above.
- [ ] Voice defaults per character: `speaks: es` or `speaks: [en, es]` for a bilingual character, and a default balloon `kind` and `size`, so a check can flag a line in a language the speaker doesn't use — feat — value: M, effort: L — why now: language per character is a convention only, kept by hand, and a character may speak more than one language.

### Unscheduled
- [ ] PNG output: `comicspec render -o x.png` runs `rsvg-convert` with `fonts/fonts.conf` — feat — value: M, effort: L — why now: a PNG with the real fonts takes two environment variables and an absolute path today.
- [ ] CI checks `examples/` are current: re-render the example SVGs and fail on any difference — chore — value: M, effort: L — why now: every renderer fix so far needed a manual `cmp` of the examples.
- [ ] Cuttlefish skin: a cuttlefish shifts its colour and pattern within a panel — feat — value: L, effort: M — why now: it was part of the cephalopod item, and Los cefalópodos doesn't need it.
- [ ] Mobility and sensory aids: an `aid:` key that draws a wheelchair, crutches, a walking stick, a white cane, a walking frame or hearing aids. Crutches and sticks are a shaft from the hand to the floor, using the list of `[object, hand]` pairs for `hold` from more held objects so a figure can use two; the wheelchair waits on seated poses — feat — value: M, effort: M — why now: figures can't use any mobility or sensory aid, and a wheelchair user can't be drawn at all.
- [ ] Private character traits: a `traits:` list (a health condition, an addiction, autism, …) as notes for whoever writes the strip, never drawn and never written into a render. Traits live only in gitignored files under `private/`: a private cast file can layer `traits:` over a public character's look, and a check refuses `traits:` in any cast file git tracks. `/new-strip` reads them, and a character sheet shows them only when asked and only when it writes under `private/` — feat — value: M, effort: M — why now: these notes sit in YAML comments and a private notes file, where no tool can read them, and a public character can have traits that must stay private.
- [ ] Travel backgrounds: a train platform, a train carriage, a plane cabin and a hotel room, alongside `airport` and `port` — feat — value: M, effort: M — why now: a journey can only be drawn at its two ends; nothing shows the inside of a train or plane.
- [ ] Nature backgrounds: `mountains` (ridges in layers, fading with distance, optional snow) and `forest` (trunks in depth under a canopy) — feat — value: M, effort: M — why now: of the eight backgrounds only `beach` and `port` are outdoors, and both stop at the water.
- [ ] Context backgrounds: `congress` (a chamber's tiered benches and a rostrum, with no real parliament's insignia), then others as strips need them — feat — value: M, effort: M — why now: the public-figures item needs a chamber.
- [ ] Weather: a `weather:` key on a panel or the page (`rain`, `snow`, `wind`, `fog`, `sun`, with `intensity`) drawn as a layer over any background and the figures, so no background needs its own rain — feat — value: M, effort: M — why now: no background has weather, and adding it one background at a time repeats the work eight times.
- [ ] Check the filters in a browser: `line: wobbly` and `degrade` have only been looked at in rsvg — chore — value: M, effort: L — why now: the HTML output is viewed in browsers, which may draw `feDisplacementMap` and blur differently.
- [ ] Seated and crouching poses: add hip rotation so thighs can come forward when seated — feat — value: M, effort: M — why now: Raccord and Bucle stand at a café table, and El portafolio hides its interviewers' legs behind a desk.
- [ ] Body proportions: `height`, `build` and `head` per figure, beyond the uniform `s` — feat — value: M, effort: M — why now: a child can only be drawn as a scaled-down adult with `s`; `degrade` already scales the head, so reuse that.
- [ ] Caricature features: head shapes (round, long, square-jawed), more hair (swept-over, receding, bald, side parting, greying temples), facial hair, a range of skin tones, nose and brow size, and clothes (suit jacket, tie, open collar, plain T-shirt), so a figure can exaggerate a real person's signature features; builds on body proportions above — feat — value: M, effort: H — why now: a recognisable caricature needs a few features to exaggerate, and the figure has four hairstyles and one face shape.
- [ ] Public figures: one cast file per person in `cast/public/` (politicians, tech executives), each a look built from the caricature features with a comment naming what it exaggerates. Strips with them are satire: no real quotes put in their mouths, no party logos or campaign branding, and the README's licence section says so. Check who holds an office (a prime minister, say) when writing that person's file — feat — value: M, effort: M — why now: satire of public figures is a standard comic genre the cast can't cover; waits on caricature features.
- [ ] Head pitch: heads only yaw and roll; add pitch (looking up or down) by shifting feature latitudes and the cap line — feat — value: M, effort: M — why now: up and down glances are common beats the figures can't play.
- [ ] `comicspec check`: flags spec keys the renderer doesn't know and warns of a limb crossing a face (the lettering checks are the lint above) — feat — value: H, effort: H — why now: these checks are done by eye on a PNG today.
- [ ] Per-style renderers: extend `line` beyond `clean` and `wobbly` with `ligne-claire` and `hatched`; kids'-manga proportions come from body proportions — feat — value: M, effort: H — why now: the In the Style Of… strip in `docs/roadmap.md` waits on it.
- [ ] Strip style: a page-level `style:` (`colour`, `manga-bw`, later the `line` styles above) that sets the palette, screentone, line and lettering font for every background, prop and figure, with a panel or figure able to override it — feat — value: H, effort: M — why now: Te presento a Claudia overrides six colours each on Valeria and Ren and Detrás six each on Ren and Mika, and the strip needed a `mono` flag that only the café has, to match Detrás's black and white.
- [ ] Text measurement: wrap with each font's real advance widths, from a width table committed to the package (the installed package doesn't ship `fonts/`), rather than one average glyph width — feat — value: M, effort: M — why now: the fonts are vendored now, real Kalam runs narrower than `CW = 0.64` so balloons come out roomy, and Comic Neue's widths differ again.
- [ ] Lettering fonts in one table: give each lettering font (`lettering.LETTERING` and `lettering.CHAT`) its Google Fonts fragment, so `spec.fonts_css` adds whichever extra fonts a page uses — debt — value: M, effort: L — why now: Comic Neue and Atkinson Hyperlegible Next are each named in both `lettering.py` and `spec.py`.
- [ ] Balloon connectors: expose the connectors `letter()` already draws in the spec — feat — value: L, effort: L — why now: the code exists; only the spec key is missing.

## Later / maybe
- Auto-placement of balloons — feat — place them in reading order in the largest empty region above the speaker, checking for tangents; balloons are placed by hand with `at:` today.
- Ears in near-profile — fix — they read a little large; scale them down as the head approaches 90°.
- PDF export — feat — a multi-page PDF of one or more strips.

## Parked (with reason)
- (none)
