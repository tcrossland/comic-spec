# Changelog

All notable, user-facing changes. Format: Keep a Changelog; versions follow SemVer.

## [Unreleased]

### Changed

- uv manages the development environment: `uv sync` replaces `python3.15 -m venv .venv` and `pip install -e ".[dev]"`, and installs the versions `uv.lock` pins, as CI now does. The `dev` and `docs` extras are gone: they are dependency groups, and the site's tools come with `uv sync --group docs`.
- The *Traced Artworks* sheet is laid out again, one panel a work in three rows: the great wave beside Kuniyoshi's triptych in one frame, a row of landscapes and a row of portraits, every caption naming the artist. The strip styles, ramps, layers and inks and the levels of detail have gone to the artworks' own pages. Its page is 1.5 MB, from 4.8.
- `takiyasha-left`, `takiyasha-centre`, `rhinoceros` and `harvesters` are traced finer where they matter most (the witch, the warriors' heads, the head, the meal) and a little coarser elsewhere.
- `mona-lisa`, `young-woman`, `madame-x` and `mada-primavesi` are traced finer in the face (`focus_detail`), the first three with three more inks found there: eyes and mouths survive at `rough`, and `young-woman` and `madame-x` weigh 111 KB and 146 KB at `high`, from 58 KB and 94 KB.
- Traced artworks are 6 to 27% smaller in the page and draw the same: `scripts/trace_art.py` writes straight segments as `h`, `v` and `l`, and a command's letter once for a run.
- `takiyasha-left`, `-centre`, `-right` and `young-woman` are traced with more smoothing (`median: 7`) and `grande-jatte-study` with `space: Oklab`: 11 to 28% smaller, and to the eye the same.
- `scripts/trace_art.py`'s `painting` and `impasto` kinds map inks in Oklab.
- `scripts/trace_art.py` enters each of the sixteen artworks as its kind and what it differs by; no trace changes.
- `scripts/trace_art.py` sizes are shares of the width worked at, not pixels: `median`, `mode`, `key_smooth`, `key_window` and the tolerances in thousandths of it, the least areas in millionths of its square, in entries, `--set` and `--tune`. `median = 7` at 1,200 wide is now `median = 5.83`; no trace changes.
- The sixteen traced artworks are traced again at levels found from what each may weigh (110, 130, 200 and 280 KB): `high` is as fine or finer (`takiyasha-right`, `sudden-shower`), and the busy pictures are lighter below it (`harvesters` at `low` 129 KB, from 208 KB). Three small layers now come out empty at a level, `takiyasha-left`'s `sky` at `medium` among them.
- `scripts/trace_art.py` entries keep `corners`, `levelled` and `saturation` in a `capture` record (`[name.capture]` in a `--config` file), apart from how the picture is traced; no trace changes.

### Fixed

- `scripts/trace_art.py` refuses a setting below 0 (a width below 1) or absurdly large by name, from `--set`, `--tune` and a `--config` file, where it failed later inside ImageMagick or with a traceback.

### Added

- The documentation site has a page for each traced artwork, under Artworks: its trace at `rough`, `low`, `medium` and `high`, each shown with its longer side at 640 px, so a portrait is as tall as a landscape is wide, with the weight a page pays for it. The great wave's page also shows it in `manga-bw` and `noir`, its key block alone, reprinted in red, stepping through its levels, redrawn by hand, and as the scan; the Mona Lisa's shows her in `ukiyo-e` and on each ramp, and the pop print's in `ukiyo-e`.
- On the site, a strip's page lists the traced artworks it hangs, each linked to its page, and a panel that shows only an artwork opens that page on a click. The strip's SVG holds no link.
- A trace's file may name its `version`, 1 if it names none; a trace newer than comicspec reads is refused by name and version.
- `painting` and `greatwave` take `ramp`, to draw a trace in the tones of one colour: `sepia`, `grisaille` or `blueprint`.
- `ramp: silhouette` draws a trace in two tones, the darker half of its inks black and the rest paper.
- Example strip *Siluetas* (Tom names three works from their silhouettes, and Valeria the fourth).
- `painting` and `greatwave` take `inks`, a whole number, to print a trace in that many colours as a poster is: the inks closest in colour become one.
- Example strip *Recortes* (one Van Gogh in fourteen inks, four, two and one, as the museum's budget is cut).
- `painting` and `greatwave` take `wash`, from 0 to 1, to lighten a trace's colours under its line: line and wash.
- Example strip *Gotera* (a Hiroshige downpour washes out as the roof leaks).
- `painting` and `greatwave` take `cut`, from 0 to 1, to draw a trace in straight edges without its line, as shapes cut from paper.
- Example strip *Menos polígonos* (a client asks for fewer polygons until the great wave is one triangle).
- `painting` takes `mount`, a card mount between the picture and its frame, as a share of `w`.
- Example strip *Caldo* (a Warhol soup can, and the stock a Spanish kitchen has instead), with three traces of works in copyright kept for it alone: see ADR 0005.
- Example strip *Filtro* (Tom ages the Mona Lisa with his phone's filters, a ramp each; Valeria guards the room).
- `greatwave`'s `detail` takes a list of levels to step through as an animation, each shown for `step` seconds: `detail: [medium, low, rough, low, medium]`.
- `scripts/trace_art.py` entries take `grade`, to trace a graded sky as one shape with a linear gradient in place of bands; 0, the default, grades nothing, and no vendored artwork sets it.
- `scripts/trace_art.py` entries take `key_stroke`, to draw long, thin, straight strokes of the line (rain, hatching) as lenses that every level of detail keeps; 0, the default, outlines every stroke, and no vendored artwork sets it.
- `scripts/trace_art.py` entries take `focus`, boxes round what matters most (a face), which `--score` and `--bench` score on their own, and `focus_detail`, how many times finer those boxes are traced; 1, the default, is no finer.
- `scripts/trace_art.py --palette N --focus` suggests N more inks from an entry's `focus` boxes, the colours a face has that the palette lacks, and says what they would score.
- A traced artwork may hold graded layers (a version 2 file): `colours` and palette styles re-ink their stops, and `noir` and `manga-bw` draw them stepped.
- `scripts/trace_art.py` entries take `denoise` in their `capture`, to take a photograph's noise out before it is lifted; 0, the default, is none.
- `scripts/trace_art.py --levels` finds how coarse each level of detail must be to fit its budget and prints the entry's `levels`; `budgets` in an entry gives a level more.
- `lattice`, `arrow` and `span` props, for a vector diagram: graph paper with optional dots, an arrow with a face and stick arms, and the parallelogram two arrows span.
- Example strip *The Squeeze*: two arrows find their area capped by their lengths and, on a grid, held above one.
- `stage_piano`, `pedals` and `stage_panel` props: a stage piano on its stand, its three-pedal unit, and its control panel seen from above.
- Example strip *Do central / Middle C*: forty days at a stage piano, and one note to show for them.
- `launch_tower` prop: a lattice launch tower whose two arms hold a rocket that is `coming` or `caught`; `catch: true` brings the rocket down and shuts the arms on it within 4 s.
- Example strip *La captura / The Catch*, a parody of the first tower catch of a Starship upper stage.
- P = PH, a twenty-first example strip: Claudia proves that the polynomial hierarchy collapses, twice.
- `scripts/trace_art.py` has kinds, `print`, `painting`, `impasto` and `woodcut`: an entry names what its original is (`entry("painting", ...)`, or `kind` in a `--config` file) and its settings start from that kind's.
- `scripts/trace_art.py --as KIND` traces an artwork as another kind would be traced, a painting as a woodcut, for one run (`treatment` in an entry); `--kind KIND` changes its kind for a run.
- `scripts/trace_art.py` entries take `space: Oklab`, to give each pixel the ink it looks nearest; `sRGB` stays the default.
- `scripts/trace_art.py --tune SETTING` traces and scores an artwork at a setting's values either side of its own, or at those given, and says which to prefer.
- `scripts/trace_art.py --palette N` also says what colour score N inks would give, and `--palette 4-16` says it for each count.
- `scripts/trace_art.py --score`, `--bench` and `--tune` give a third score, `accents`: the colour error over the original's most saturated hundredth, which sees a small bright shape that `colour` averages away.
- `scripts/trace_art.py --tune` warns that its scores can't judge a setting of the line (`key_window`, `key_threshold`): they reward a thinner one.
- `scripts/trace_art.py --palette N --accents` suggests inks far apart in colour as well as common, so a small saturated shape keeps one.
- `scripts/trace_art.py --set SETTING=VALUE` changes a setting of every artwork for one `--bench`, `--score` or `--stages`; `--set line=none` leaves the line out.
- `scripts/trace_art.py --draft F` works at a fraction of each width with the settings scaled, for a quicker `--bench`, `--score` or `--stages`.
- `scripts/trace_art.py --bench` traces and scores every artwork named, or every entry, and `-o` writes the table as CSV; `--budget KB` adds a trace fitted to one size; `--jobs N` works on N at once; `--originals DIR` keeps downloaded originals.
- `scripts/trace_art.py --config FILE` reads more artworks from a TOML file, to try a picture out without an entry in the script.
- `scripts/trace_art.py --kind` measures an original and suggests which kind it is; a `--config` entry with no `kind` is traced as the one suggested, for runs that keep no trace.
- `scripts/trace_art.py --score` says how far each level's trace is from the original, in colour and in structure.

## [0.17.0] - 2026-12-07

### Added

- `hairstyle: wavy` draws long hair worn loose, its edge rippling.
- `greying` on a figure, from 0 to 1, streaks its hair with grey, the temples first.
- `head: round`, `long` or `square` sets the shape of a figure's head.
- `beard: stubble` or `short` gives a figure a beard, in `beard_colour` where that differs from its hair.
- `brow_size`, from 0.5 to 2, makes a figure's brows lighter or heavier.
- `freckles: true` scatters freckles across a figure's cheeks.
- `headphones: true`, or a colour, puts on-ear headphones on a figure.
- `eyes: stare` draws a wide-open eye that shows its `iris`.
- `from: public/<name>` pulls in a cast file from a folder below `cast/`; `cast/public/` holds the first three caricatures.
- `painting` takes a list of works as `work` and hangs them side by side in one frame, as a triptych's sheets.
- `melt` on an analogue `watch`, from 0 to 1, sags it into drips, its hands' ends limp (`hands: straight` for straight ones), and `over` drapes it across an edge.
- `strap: false` draws an analogue `watch` as a bare case, as a wall clock is.
- Example strip *Se ve todo / You Can See It All*, a parody of the documentary *You Can See Everything*.
- `docs/tracing.md` shows the Great Wave after each stage of the tracer.

### Changed

- `scripts/trace_art.py --check` says how far each committed trace is from a fresh one, and passes one within 3%, as another build of ImageMagick makes.
- A `hairstyle` the figure doesn't know is an error that names the styles; it used to draw `short`.
- A cast entry's `from` that climbs out of `cast/` (`../x`, an absolute path) is an error.
- A `watch`'s `strap` that is not a colour, `true` or `false` is an error.

### Fixed

- A figure with `long` or `pony` hair and `emit` renders; it used to stop with a type error.

## [0.16.1] - 2026-12-07

### Fixed

- A thought cloud draws the same on every platform: a scallop's end could fall a pixel either way with the machine's maths library.

## [0.16.0] - 2026-12-07

### Added

- `recolour` on a prop, a background, a figure, a cast entry or a layer: a map of hex colours swapped after drawing, such as `{"#F2C230": "#5FA8D8"}`.
- `shape` prop: a path (`d`) or polygon (`points`) with `fill`, `stroke`, `width` and `opacity`, for one-off art drawn in the spec.
- A top-level `caption`, set beneath the panels with the page growing to hold it, for a single-panel cartoon; `mobile.caption` sets its `size` on a phone.
- Example strip *El fantasma en la máquina* (Valeria asks Tom where Claudia is, in a data centre with a ghost in it).

### Changed

- Every example strip now has a `mobile:` layout, one panel to a row on a phone, with its `examples/<name>.mobile.svg` and `.png`.
- The traced artworks are stored gzipped (`*.trace.json.gz`), so a checkout or an install is about 9 MB smaller. Pages are unchanged.

### Fixed

- Lettering tangents in twelve example strips: balloons moved clear of borders, captions and heads, so only `comic`, `detras` and `raccord` still print lint warnings, by design.

## [0.15.0] - 2026-12-07

### Added

- `painting` hangs ten more traced works, among them `red-fuji`, `wheat-field`, `rhinoceros`, `madame-x`, `sudden-shower` and `harvesters`; `docs/spec-format.md` lists them and `docs/tracing.md` says what each taught the tracer.
- Example strips *De cerca* (Lucía and Octavia in a gallery of the traced works, with Claudia as the audio guide) and *Procedencia* (Priya, Ren and Décimo in the next room, checking the paintings' hashes).

## [0.14.0] - 2026-12-06

### Added

- `greatwave` takes `source: trace`: the print traced to vector paths, sharp at any zoom and recoloured by `manga-bw` and `noir`; `layers` picks its layers, `colours` re-inks them and `detail` (`rough`, `low`, `medium`, `high`) sets how finely it is traced.
- `painting` prop: a traced artwork in a frame: the `mona-lisa`, the `great-wave`, `pop-mona` (a pop-art print after the Mona Lisa), or a sheet of Kuniyoshi's triptych *Takiyasha the Witch and the Skeleton Spectre* (`takiyasha-left`, `takiyasha-centre`, `takiyasha-right`); it takes `detail` too.
- `ukiyo-e` strip style: any item printed in the traced great wave's inks, with its blue-black line.
- `scripts/trace_art.py` traces a public-domain artwork's scan to layers of paths, at four levels of detail or to a size (`--budget`); `--stages` writes each stage's picture, `--palette` suggests inks and `--order` an order to lay them in (`docs/tracing.md`).
- `lottery_ticket`, `kiosk` and `television` props, the television's screen showing a lottery draw with its `number`; `hold` takes `lottery_ticket`, one in each of a squid's ten limbs.
- `gaze: reader`: the pupils look out of the page whichever way the head is turned.
- Example strips *Git Blame* (a triptych after Kuniyoshi's skeleton spectre, with a `ruin` background and `skeleton` and `scroll` props), *Baja definición* (the traced triptych losing detail panel by panel) and *Diez* (a squid, ten lottery tickets and the Christmas draw).
- Traced Artworks, an example sheet of the traced artworks in each strip style.

### Changed

- The lettering lint flags a balloon within 8 px of its panel's border (4 before), and one that lies over a caption or comes within 8 px of it.
- Bajo la ola's day-dream panel draws the traced print instead of the scan.

## [0.13.0] - 2026-12-06

### Added

- A grey day at the beach: `beach` takes `overcast`, a `headland` with a lighthouse, `surf` and `wet` sand.
- `wave` (lapping, rearing or breaking), `surfboard` and `surfers` props.
- `greatwave` background: Hokusai's *Great Wave* redrawn by hand in flat colour, or the museum's public-domain scan of it (`source: scan`), with a title cartouche.
- A strip may quote a public-domain artwork as a scan embedded in the page; the output still fetches nothing.
- Office kitchen props: a `fridge` that opens on lit shelves, a sticky `note` with handwritten text, and a `lunchbox` with a clip-down lid that a figure can sit inside (`part: back` and `front`).
- Bajo la ola / Under the Wave, a nineteenth example strip, and Kai (`cast/kai.yaml`), who surfs.
- Siete / Seven, a twentieth example strip, in `noir`: a sin on the office fridge each day for a week.
- Prompt Engineering has a `mobile:` layout, one panel to a row.

### Changed

- A speaker's tail stops 8 px short of their head as drawn, hair included, instead of touching the hair; a few example strips' balloons moved to make room.
- The lettering lint measures to the head as drawn, and flags a tail that stops within 8 px of a head.

## [0.12.0] - 2026-12-06

### Added

- Thought balloons, `kind: thought`: a cloud with a trail of shrinking circles towards the thinker's head.
- `italic: true` on a balloon letters it in italics, for a thought, a whisper or a voice over the radio.
- Clicking a panel that moves in an SVG or HTML page runs its motion again, for a reader who arrives after the 5 s.
- `thinking: {move: [eyes, tap, tilt]}` sets a thinker moving while the ring turns: the eyes look up and aside, a hand taps, the head tips.
- `camera: {frame: [lucia, tom]}` frames the named figures, with `shot`, `margin`, `headroom` and `zoom` to adjust it.
- `mobile:` lays a strip's panels out again for a phone: the HTML page shows that copy on a narrow screen, and `--layout mobile` renders it to SVG or PNG. `Bucle`, `Te presento a Claudia` and `Cargando` have one.
- Cargando / Loading, a seventeenth example strip.
- La reunión / The Meeting, an eighteenth example strip, with a ghost, a double and a dissolve.
- `dots: true` on a `framed` print prints the sitter's skin in Ben-Day dots.
- `picture_style` on a `framed` print draws its picture in a strip style, such as `manga-bw`, inside a frame left in colour.
- `print: false` on the `office` background leaves its abstract print off the wall, so a panel can hang its own.
- `window: false` on the `office` background leaves its window off the wall.
- `outline: wavering` makes a person's or cephalopod's lines ripple; in a layer with `opacity` it draws a ghost.
- `dissolve: {amount, towards}` breaks a figure into dots that drift away while it fades.
- `double: {rise, colour}` raises a see-through, glinting copy of a figure out of its body.
- On the documentation site, each strip and character page links the one before and after it, and ← and → follow
  those links.

### Fixed

- A `seed` that isn't a whole number is an error naming the key, not a crash or a silent default.

## [0.11.1] - 2026-12-06

### Fixed

- `null` no longer draws the word `None` or crashes: on a cast member's key it sets the default (`hair: null`), and elsewhere, as on `page.width` or a prop's `x`, it is an error naming the key.

## [0.11.0] - 2026-12-06

### Added

- `comicspec schema` writes JSON Schemas for specs and cast files, so an editor can check a spec's keys as it is typed.
- Colour keys take either spelling: `colour` or `color`, `colours` or `colors`.

### Changed

- A key nothing reads is an error, where it used to be ignored; it names where the key is and the nearest known one.
- `null` on a true-or-false key sets the renderer's default, so `blush: null` draws a blush; it used to read as false.

## [0.10.0] - 2026-12-06

### Added

- `emit` on a person, a cephalopod or an AI: what it gives off, drawn round its head: `gloom`, `love`, `peace`, `anger`, `sparkle`, `sleep`, and `music` with a sweet or sour `tune`.
- Four temperaments as moods, `sinister`, `smug`, `menacing` and `saintly`, on a person, a cephalopod or an AI's mark.
- `eyes: glint`, `brows: sly`, `mouth: leer` and `smirk`, and `shadow: true` over the upper face.
- An AI's mark takes `eyes`, `mouth` and `mood`.

## [0.9.0] - 2026-12-06

### Added

- Retirada / Retired, a fourteenth example strip.
- La cadena / The Pipeline, a fifteenth example strip.
- La bici / The Bike, a sixteenth example strip.
- Held tools: `hold: [pencil, A]`, and `brush`, `ruler` and `balloon`, a blank speech balloon the lint doesn't read.
- `hands: frame`: half a viewfinder, so two hands frame a shot.
- A `street` background: a terrace of Victorian townhouses, some fronts painted in colour, seen across the road or down it (`view: along`), by day or `night`.
- A `car` prop, an estate seen side on, loaded with a bicycle under a blanket or with clutter, and a `bicycle` prop; `part: inside` and `body` seat a figure in the car.
- `mouth: grawlix`, `marks: [flush]` and the `cursing` mood, for a figure swearing.
- `hivis: true` puts a figure in a high-visibility vest.
- `font` on a `sign`: `atkinson` for a screen or `encode` for a departures board.
- `font` on a caption: `kalam` or `comic` letters it in the balloons' hand rather than Fraunces.
- Two strip styles, `style: manga-bw` (black, white and screentone) and `style: noir` (greys with a red accent and warm lamplight).

### Fixed

- `label: null` on a `watch` or a `turno` draws no label, not the word "None".
- Emphasis closed after punctuation (`*BRISTOL.*`) ends there, rather than running on into the next line.
- Bold italic in a caption (`*word*`) is Fraunces's own in a browser, not a faked bold.

## [0.8.0] - 2026-12-05

### Added

- `awnings: false` on the `market` background and `awning: false` on a `stall` leave the awnings off.
- A `hook` prop: a rail with one S-hook, to hang a cephalopod or anything else from.
- `glasses: aviator` draws dark aviator lenses on a person or a cephalopod.
- A `collage` background: a pop-art street collage of torn colour blocks, drips and scrawled letters, laid out by `seed`.
- A `framed` prop: a pop-art remix of a Renaissance portrait, its sitter in aviators with a cigar, or looking out with `glasses: false`.
- `hold: [tequeno, A]`: a steaming tequeño, held as a cigar, by a person or a cephalopod.
- `pattern: rorschach` on a cephalopod draws faint mirrored inkblots on its mantle, re-formed by `seed`, in a shade of its skin or the `pattern_colours` given.
- `layers:` on the page and on a panel: named layers of backgrounds, props and figures drawn in `z` order among a panel's own, page layers in every panel, patched per panel by `id`.
- `visible`, `panels`, `style`, `saturate`, `degrade` and `opacity` on a layer: show it in some panels only, and treat all its items as one group.
- `clip` on a layer: a rectangle or polygon in scene coordinates that the layer is drawn through, such as a window.
- `blend` and `parallax` on a layer: mix it with the panel beneath (`multiply`, `screen` and others), and pan a backdrop slower or faster than the camera.
- `meter` and `banner` on a screen close-up: a usage meter, filling green to red, and a line of warning across the top of the screen.
- `battery` on a screen close-up: a charge left, in the meter's place, red when it runs low.
- `thinking` on a person or a cephalopod: a ring of dots round the head after a loading spinner, in the style `fade`, `orbit` or `stars`.
- A person as a screen close-up's `who`: their head beside their lines, and an AI's lines on the asking side.
- `pitch` on a person: look down or up, the face's features and hairline moving with it; a mood may set it.
- `scroll: true` on a screen close-up: a chat too long for the screen stacks up from the bottom, its earliest lines running off the top.
- A `chair` prop: an office chair seen side on or, with `facing: front`, from the front, its seat at a seated figure's height.
- A leg posed in the body, `legA: {forward: 90, knee: 90}`, which turns with `yaw`, so a figure sits, crouches or sits cross-legged facing the reader.
- Leg poses: `legs: sit`, `floor`, `crouch`, `cross-legged` or `lotus` poses both legs, apart from `pose`.
- Autorretrato con gafas, a twelfth example strip.
- Al revés / Role Reversal, a thirteenth example strip.

### Changed

- Maravillas: Valeria's watch ages from digital to Roman numerals, the captions are larger, an octopus hangs where the hams were, and she sits on the floor with posed legs.
- The `market` background letters its stall boards in a smaller, softer serif, so they sit behind a strip's lettering.
- `glasses` takes only `true`, `false` or `aviator`; any other value, `null` and `0` included, is now an error.
- `legA` or `legB` given as a list must be two finite numbers; anything else is now an error.
- The site's gallery and cast pages show thumbnail cards of each first panel, loaded as they scroll into view, instead of every full-size PNG.

## [0.7.0] - 2026-12-05

### Added

- More faces: new eyes (`sparkle`, `tearful`, `half`) and mouths (`grin`, `pout`, …), `gaze`, a pair of `brows`, and `marks` such as `vein` and `gloom`.
- `awning: false` leaves the café background's awning off.
- A newline (`\n`) in a balloon's or caption's text forces a line break.
- Moods: `mood: angry` sets a figure's face at once, and a cast file adds its own with `moods:`, which its character sheet draws first; Nuria, Lucía and Valeria each have one.
- `hands`, `handA` and `handB` set a hand's shape: `open`, `point`, `fist`, `hold`, `thumbs-up` or `round`.
- Named poses: `pose: point`, `wave`, `shrug`, `arms-crossed`, `facepalm` or `hands-on-hips` sets a figure's arms and hands, picking the near or far arm from its yaw.
- A busy `market` background, and props for a market stall: `stall`, `produce`, `meat`, `hams`, `tequenos`, `turno` (its number in seven-segment digits, lettered like a digital watch), `ticket` and `clock`; `produce`, `meat` and `tequenos` take `s` to draw larger, and `tequenos` takes `sauce: false` to leave its pot off.
- `saturate` on any background or prop, from 0 (grey) to 1, keeps that share of its colour.
- Strip styles: `style: grey` on the page, a panel, a background, a prop or a figure draws it in grey, and `style: colour` keeps colour where it matters.
- Insets: `inset:` puts a small panel, with its own camera and scene, in a corner of a panel.
- A `watch` prop showing a `time`, and optionally `seconds`: a 1980s-style digital watch by default, or an analogue one with `face: roman` or `face: arabic`.
- A `foundry` background with a pool of molten metal, and a `molten` prop for `over:` that sinks a figure in it to any depth.
- Maravillas, an eleventh example strip.

### Changed

- A figure's hair style is `hairstyle`, not `style`: `hairstyle: long`. A figure or cast entry with `style:` is an error saying so.
- Ink lines keep their width on the page whatever the camera's zoom, so close-ups and wide shots share one line weight.
- Hands are shapes rather than circles: open, or holding when the hand holds something. `hands: round` keeps the circles.
- A camera's values must be finite numbers and its zoom above 0: anything else is an error naming the panel.
- Te presento a Claudia: Ren asks for 13 × 31, so Claudia's 404 is off by one as well as not found.

### Fixed

- A strip's title or a character's name shows as written in the site's headings, with no Markdown formatting.

## [0.6.0] - 2026-12-05

### Changed

- comicspec needs Python 3.15 or later (was 3.10).
- An error in a batch render or sheet run names the file it stopped on.

### Fixed

- Spec values holding a quote or an angle bracket are escaped, so they can't add an attribute or an element to the SVG or HTML.
- A malformed `at` or `offpanel` stops with an error saying what it takes, not a bare `KeyError` or `IndexError`.

## [0.5.1] - 2026-12-05

### Changed

- The documentation site is published from each release, and its file links open the files at that release.

### Fixed

- A laptop close-up's window title has the same weight in a browser as in the PNG, and a title too wide for its bar is an error.
- `speaks: []` on a cast member is an error, rather than a lint that says the speaker "speaks ;".

## [0.5.0] - 2026-12-05

### Added

- Screen close-ups: `screen: {device, who}` fills a panel with a phone, tablet or laptop screen showing the chat.
- La frase semilla, a tenth example strip.
- A documentation site at https://tcrossland.github.io/comic-spec/, with a gallery of the example strips and a page for each shared character.
- `window: {title, theme}` frames a laptop close-up's chat in a light or dark app window.
- A `tablet` device for AI cast members.
- `speaks` on a cast member lists its languages, and the lint warns about a line in any other; `lang:` on a balloon overrides the guess.
- `balloon: {kind, size}` on a cast member sets the defaults for its balloons.
- Body shape: `bust`, `waist`, `hips`, `seat` and `shoulders` (0 to 1), or a `shape:` preset: `feminine`, `hourglass` (provisional) or `masculine`.
- `lashes`, `bow` and `corner` on an AI cast member change how its mark is drawn.

### Changed

- Claudia's mark has lashes, a bow and rounder corners.
- Every shared character says which languages they speak, and Claudia's lines are chat by default.
- Alba, Nuria, Priya and Valeria are drawn with `shape: feminine`, Lucía with `shape: hourglass`, and Tom with `shape: masculine`.

## [0.4.0] - 2026-12-05

### Added

- PNG output: `-o x.png` or `--format png`, drawn by `rsvg-convert` with the bundled fonts.
- A lettering lint on stderr: tails ending on a head or crossing a balloon, and balloons touching their panel's border.
- A third value in `hold` turns the object about the hand, as in `[mug, A, 38]`; drinks spill past 20°.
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

- `hold` takes a list of `[object, hand]` pairs, with `both` and `back` as hands, and twelve new objects such as `laptop`, `backpack` and `tea`.
- Cephalopod cast members (`kind: cephalopod`): an octopus, squid or cuttlefish with a face on its mantle and arms that pose and hold things.
- A `datacentre` background, with a vault door, a view from outside and a seeping `miasma`.
- Computing props: `quantum`, `qubit`, `chain`, `padlock`, `keyboard` and `screen`.
- Nuria, Priya, Alba, Octavia and Décimo in the shared cast, with character sheets.
- Los cefalópodos, an eighth example strip.

### Changed

- `hold` refuses an unknown object or hand, and a hand that is in a `pocket`, instead of drawing them wrongly.

## [0.2.0] - 2026-12-04

### Added

- `comicspec sheet`: a character sheet with a card, a turnaround and six expressions for each cast file.
- AI cast members (`kind: ai`): a mark on a phone, laptop or monitor, or in the ether; `screen:` shows one on a held phone.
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

- `comicspec render`: a YAML strip spec to a standalone SVG or HTML page.
- Five example strips: Raccord, Detrás de cámaras, Prompt Engineering, El portafolio and Bucle.
- Shared characters in `cast/`, and private ones in a gitignored `private/`.
- Figures that hold a cigarette, stand on a ground line, wobble, pocket a hand, have mismatched eyes and degrade into blobs.
- Captions capped to a height, shrinking their text to fit.
- Beach, office, airport, bedroom and port scenes, with props.
- Licences: MIT for the code, CC BY 4.0 for the strips.
