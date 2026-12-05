# Changelog

All notable, user-facing changes. Format: Keep a Changelog; versions follow SemVer.

## [Unreleased]

### Changed

- comicspec needs Python 3.15 or later (was 3.10).
- When `comicspec render` or `comicspec sheet` stops on an error in one of several files, the error names the file.

### Fixed

- A colour, font or other value in a spec that holds a quote or an angle bracket is escaped in the SVG and HTML, so it can no longer add an attribute or an element to the page.
- A balloon's or caption's `at`, or a balloon's `offpanel`, that is neither a corner name such as `top-left` nor an `[x, y]` point stops with an error saying what `at` takes, rather than a bare `KeyError` or `IndexError`.

## [0.5.1] - 2026-12-05

### Changed

- The documentation site is published from each release, so it shows the latest release rather than every change to `main`, and its Spec and Cast file links open the files at that release.

### Fixed

- A laptop close-up's window title is drawn in the same weight in a browser as in the PNG: the SVG and HTML now load it. A title too wide for the title bar is an error, rather than running over the buttons and icons.
- `speaks: []` on a cast member is an error, rather than a lint that says the speaker "speaks ;".

## [0.5.0] - 2026-12-05

### Added

- Screen close-ups: `screen: {device, who}` on a panel fills it with a phone, tablet or laptop screen, and stacks its chat lines in order, the AI's on the left beside its mark.
- La frase semilla, a tenth example strip.
- A documentation site at https://tcrossland.github.io/comic-spec/, with a gallery of every example strip and a page for each shared character, built from `main`. It follows the reader's light or dark setting.
- `window: {title, theme}` on a laptop close-up draws the chat inside a desktop app window with a title bar, light or dark.
- A `tablet` device for AI cast members.
- `speaks` on a cast member lists the languages it speaks, and the lint warns about a line in any other; `lang:` on a balloon corrects the lint's guess.
- `balloon: {kind, size}` on a cast member sets the defaults for its balloons.
- Body shape: `bust`, `waist`, `hips`, `seat` and `shoulders` from 0 to 1, and `shape: feminine`, `hourglass` (provisional) or `masculine` as presets, change a figure's silhouette.
- `lashes`, `bow` and `corner` on an AI cast member change how its mark is drawn.

### Changed

- Claudia's mark has lashes, a bow and rounder corners.
- Every shared character says which languages they speak, and Claudia's lines are chat by default.
- Alba, Nuria, Priya and Valeria are drawn with `shape: feminine`, Lucía with `shape: hourglass`, and Tom with `shape: masculine`.

## [0.4.0] - 2026-12-05

### Added

- PNG output: `-o x.png` or `--format png`, drawn by `rsvg-convert` with the bundled fonts.
- A lettering lint on stderr: tails ending on a head or crossing a balloon, and balloons touching their panel's border.
- A third value in `hold` turns the object about the hand, as in `[mug, A, 38]`. Steam and smoke rise straight up, tea, coffee and matcha spill past 20°, and a phone or anything hanging takes no turn.
- Tests that fail when an SVG or HTML page in `examples/` is stale.
- La especificación, a ninth example strip.

### Changed

- A speaker's tail stops at least 4 px short of the speaker's head, instead of 55% of the way to the mouth.
- Tom wears a dark blue-grey top.
- Claudia's mark is hot pink by default.

### Fixed

- `eyes`, `brows` and `mouth` refuse a value they don't draw, instead of leaving the feature blank.
- A balloon with both `speaker` and `tail_to` is an error.
- `brows: angry` and `brows: worried` were drawn the wrong way round.
- With `fringe: true`, brows are drawn over the bangs and glasses over the brows.

## [0.3.0] - 2026-12-05

### Added

- `hold` takes a list of `[object, hand]` pairs, with `both` for an object between the hands and `back` for a worn backpack, and new objects: `keyboard`, `laptop`, `wand`, `magnifier`, `console`, `keys`, `handbag`, `backpack`, `rollup`, `tea`, `coffee` and `matcha`.
- Cephalopod cast members (`kind: cephalopod`): an octopus, squid or cuttlefish with a face on its mantle and arms that pose and hold things, with character sheets.
- A `datacentre` background, with a vault door, a view from outside and a seeping `miasma`.
- Computing props: `quantum`, `qubit`, `chain`, `padlock`, `keyboard` and `screen`.
- Nuria, Priya, Alba, Octavia and Décimo in the shared cast, with character sheets.
- Los cefalópodos, an eighth example strip.

### Changed

- `hold` refuses an unknown object or hand, and a hand that is in a `pocket`, instead of drawing them wrongly.

## [0.2.0] - 2026-12-04

### Added

- `comicspec sheet`: a character sheet with a card, a turnaround and six expressions for each cast file.
- AI cast members (`kind: ai`): a mark on a phone, laptop or monitor, or in the ether, with tails aimed at it; `screen:` shows one on a held phone.
- `kind: chat` balloons for screen text, in Atkinson Hyperlegible Next.
- `font: comic` letters balloons in Comic Neue.
- `mono: true` draws the café in black, white and screentone, and `clock: false` leaves out its clock.
- Claudia, Valeria, Ren and Mika in the shared cast.
- Two example strips: Más de cómic and Te presento a Claudia.

### Fixed

- A ponytail's tie no longer shows on the forehead of a figure facing the reader.
- Balloon tails no longer twist over themselves.
- A whispered balloon's tail joins it with no dashed line across its base.

## [0.1.1] - 2026-12-04

### Fixed

- PNG renders draw the real lettering fonts, bundled in `fonts/`.

## [0.1.0] - 2026-12-04

### Added

- `comicspec render`: a YAML strip spec to a standalone SVG or HTML page, with panel layouts, cameras, posable figures and comic-book lettering.
- Five example strips: Raccord, Detrás de cámaras, Prompt Engineering, El portafolio and Bucle.
- Shared characters in `cast/`, and private ones in a gitignored `private/`.
- Figures that hold a cigarette, stand on a ground line, wobble, pocket a hand, have mismatched eyes and degrade into blobs.
- Captions capped to a height, shrinking their text to fit.
- Beach, office, airport, bedroom and port scenes, with props.
- Licences: MIT for the code, CC BY 4.0 for the strips.
