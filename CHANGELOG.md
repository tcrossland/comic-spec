# Changelog

All notable, user-facing changes. Format: Keep a Changelog; versions follow SemVer.

## [Unreleased]

## [0.4.0] - 2026-12-05

### Added

- PNG output: `comicspec render` and `comicspec sheet` write a PNG for an `-o` ending in `.png`, or with `--format png`, drawn by `rsvg-convert` with the bundled fonts, as wide as the page. Without `rsvg-convert` they say what to install.
- The tests check that every SVG and HTML page in `examples/` is what the renderer draws today, and name the command that re-renders a stale one.
- A lettering lint: `comicspec render` warns on stderr when a balloon's tail ends on a head or crosses another balloon, or a balloon touches or runs over its panel's border, naming the panel and the balloon's opening words.
- A third value in a `hold` entry turns the held object about the hand, as in `[mug, A, 38]`, for a person or a cephalopod's arm. Steam and smoke still rise straight up, and tea, coffee and matcha turned 20° or more spill from the rim. A phone takes no turn, and nor do keys, a handbag or a backpack, which hang straight down.
- La especificación, a ninth example strip: Tom builds a comic renderer with Claudia through the night, one YAML key at a time.

### Changed

- A speaker's tail stops at least 4 px short of the speaker's head, rather than 55% of the way to the mouth whatever lay between; a tail aimed at a nearby head used to end on the hair or the face. A balloon too near the head for a 10 px tail keeps its usual tail. Seven of the example strips are redrawn.
- Tom wears a dark blue-grey top in place of a green one. Raccord, Más de cómic, Bucle, La especificación and his character sheet are redrawn.
- Claudia's mark is hot pink by default, in place of a near-black red; `mark:` still sets another colour. Te presento a Claudia and her character sheet are redrawn.

### Fixed

- `eyes`, `brows` and `mouth` refuse a value they don't draw, listing the ones they do, rather than leaving that feature blank: `mouth: grin` used to draw a face with no mouth.
- A balloon with both `speaker` and `tail_to` is an error, since its tail aimed at the speaker and dropped `tail_to` without a word.
- `brows: angry` lowers the inner ends of the brows and `brows: worried` raises them; the two were drawn the wrong way round. The example strips and character sheets that show them are redrawn.
- With `fringe: true` the brows are drawn over the bangs, each on a thin band of skin colour, and glasses over the brows, rather than hidden under the bangs; on dark hair the brows used to vanish. Raccord and Alba's character sheet are redrawn.

## [0.3.0] - 2026-12-05

### Added

- `hold` takes a list of `[object, hand]` pairs, so a figure can hold several things, with `both` for an object between the hands and `back` for a backpack worn on the back. New objects: `keyboard`, `laptop`, `wand`, `magnifier`, `console`, `keys`, `handbag`, `backpack`, `rollup` (a hand-rolled cigarette), `tea` (a bigger mug of tea with milk), `coffee` (a small cup of black coffee) and `matcha` (a bowl of it).
- Cephalopod cast members: `kind: cephalopod` draws an octopus, a squid or a cuttlefish with a person's eyes, brows and mouth on its mantle, and eight arms (ten for a squid or a cuttlefish) that `arms:` poses one by one and that hold objects at their tips, with tails aimed at the mouth. `comicspec sheet` draws a cephalopod's card, turnaround and expressions.
- A `datacentre` background: rows of racks with status lights down a cold aisle, with `vault: closed` or `open` for a vault door in the end wall, open on an empty vault; `view: outside` for the hall from its car park at night; and `miasma` for a dark smoke seeping from the racks, or from the roof and the loading bay outside.
- Props for computing: `quantum`, a quantum computer's cryostat of gold plates; `qubit`, a sphere with its state as an arrow; `chain`, a blockchain whose blocks carry each other's hashes, with `broken` to snap a link; `padlock`, whole or `broken`; `keyboard`, the held keyboard laid on a desk; and `screen`, a monitor showing `code`, a `chart` that trends `up` or `down`, an `alert`, a `blueprint` or `dials`.
- Nuria, a night-shift datacentre engineer who speaks Catalan, Spanish and English, in the shared cast, with her character sheet in `examples/cast/`.
- Priya, a quant researcher who speaks English and Hindi, in the shared cast, with her character sheet in `examples/cast/`.
- Alba, a guitar teacher in a music shop who speaks Spanish, in the shared cast, with her character sheet in `examples/cast/`.
- Octavia, an octopus who speaks Spanish, and Décimo, a squid who speaks English, in the shared cast, with their character sheets in `examples/cast/`.
- Los cefalópodos, an eighth example strip: an octopus and a squid break into a datacentre and open its vault.

### Changed

- `hold` refuses what it used to draw wrongly: an unknown object (drawn as nothing), an unknown hand (drawn in hand B), and an object in a hand that is also in a `pocket` (drawn floating at the hip).

## [0.2.0] - 2026-12-04

### Added

- Ren and Mika, from Detrás de cámaras, in the shared cast, drawn in colour; Detrás de cámaras sets both in black and white, and Te presento a Claudia sets Ren.
- Valeria, a Spanish speaker, in the shared cast, with her character sheet in `examples/cast/`.
- Te presento a Claudia, a seventh example strip: Claudia's first appearance, in black-and-white manga.
- Más de cómic, a sixth example strip, lettered in Comic Neue from its second panel on.
- `kind: chat` balloons for screen text: sentence case in Atkinson Hyperlegible Next (bundled in `fonts/` for PNG renders), in a rounded rectangle, with no tail when nobody is drawn to aim at.
- Claudia, an AI assistant, in the shared cast, with her character sheet in `examples/cast/`. Sheets for AI cast members show the mark in each state and on each device.
- AI cast members: `kind: ai` draws a character as a mark on a phone, laptop or monitor, or floating in the ether, with tails aimed at it, and a spinner that turns three times in a browser while it's thinking; `screen:` shows one on a held phone. An AI cast member refuses a person's keys such as `yaw` or `degrade`.
- `comicspec sheet` renders a character sheet for each cast file: a card with the character's name and a typical pose, a turnaround through six angles, and six expressions. A cast file's optional `card:` block sets the card's name, blurb, pose and background. Sheets for the shared cast are in `examples/cast/`.
- `mono: true` on the café background draws it in black, white and screentone, for manga strips, and `clock: false` leaves its clock off. Each refuses the keys it would ignore: `plant`, `wall` and `awning` with `mono`, and `hour` and `minute` with no clock.
- `font: comic` letters balloons in Comic Neue, a casual comic face; set it on a page, a panel or a balloon. `fonts/` bundles Comic Neue for PNG renders.

### Fixed

- A ponytail's tie no longer sits on the forehead of a figure facing the reader: it shows only from near profile round to the back. Detrás de cámaras is re-rendered.
- Balloon tails no longer twist over themselves: about a third of tails, depending on which way they pointed, pinched to a point halfway and opened out again. The example strips are re-rendered.
- A whispered (`dashed`) balloon's tail joins it cleanly, with no dashed line across its base.

## [0.1.1] - 2026-12-04

### Fixed

- PNG renders draw the real lettering fonts: `fonts/` bundles Bangers, Fraunces and Kalam with a `fonts.conf` for `rsvg-convert`, and the example PNGs are re-rendered with them.

## [0.1.0] - 2026-12-04

### Added

- `comicspec render`: turns a YAML strip spec into an SVG or HTML page, with panel layouts, cameras, posable figures and comic-book lettering.
- Five strips: Raccord, Detrás de cámaras, Prompt Engineering, El portafolio and Bucle.
- Shared character files in `cast/`, and private characters and strips in a gitignored `private/` folder.
- Figures can hold a cigarette, stand on a ground line, be drawn in wobbly hand-made line, put a hand in a pocket, have mismatched eyes, and degrade into blobs.
- Captions can be capped to a height and shrink their text to fit.
- Beach, office, airport, bedroom and port scenes, with desk, page, duvet, phone, suitcase and sign props, and a phone figures can hold.
- Licences: MIT for the code, CC BY 4.0 for the strips.
