# Changelog

All notable, user-facing changes. Format: Keep a Changelog; versions follow SemVer.

## [Unreleased]

### Added

- An example strip, *No dar de comer / Do Not Feed*: one large panel, drawn by `hand` and hatched.
- A `park` background, and `bench` and `tree` props to stand in it.
- `plate: false` on `tequenos` draws them loose, with no plate or sauce.
- `hairstyle: bald`: a head with no hair, its ears showing at every turn.
- `head_size`, from 0.5 to 1.5: a smaller or larger head on the same body.
- `build`, from 0 to 1: a thickset body, broader and thicker from every side.
- `coat: suit`: a jacket and trousers over a shirt, with a `tie` and pinstripes (`coat_stripe`) if given.
- A scatter: `{type: scatter, name, count, seed}` repeats a group `along` an arc or `inside` an outline, each copy with its own scale and turn.
- `hand`, from 0 to 1, on a page, a panel or an item: its lines are redrawn as if by a pen, swelling, wandering and overshooting.
- `hands: throw`, fingers spread as if just let go, and `hands: grasp`, fingers curled over towards the thumb.
- A `lighting` prop, a light and the darkness round it: a glow from `below`, a `spot`, coloured `beams` in haze or a `wash` from one side. In `manga-bw` a spot's darkness is a screentone.
- `low_key: false`, on a page or a panel, keeps a lit `noir` room light.
- `scripts/trace_art.py --check --refused DIR` keeps a download whose SHA-256 isn't the original's, and any such refusal now gives the file's size and type.
- An artwork entry's `sha256` may be a list, for a picture its museum's server sends in more than one file. `great-wave`, `grande-jatte-study` and `madame-x` each take two.

### Changed

- A page draws at most 20,000 props through its groups, each copy counted.
- `line: hatched` strokes a `shape`'s gradient where it is dark, crossed where it is darkest; it left gradients bare.
- An `open` hand drawn at twice its size or more has fingers, and any hand that large takes the figure's shading.
- In a `noir` panel with a `light`, an `office`, `cafe`, `bedroom` or `living_room` goes a tone darker, with light through a blind across the wall.
- `scripts/trace_art.py` runs kento 0.9.0, which decodes a JPEG to the same pixels as libjpeg-turbo.
- Every traced artwork is traced again from those pixels, so each draws slightly differently; `takiyasha-left` and `mada-primavesi` have new levels of detail to stay within their budgets.

### Fixed

- A person seen from behind no longer shows their chin below their hair, and the neck goes into the collar, not over it.
- From behind, no lock of the fringe or edge of an ear shows past short hair.
- From behind, a bald head's ears, the shade of `shadow: true` and headphones' cups go down as the head looks down and up as it looks up; they went the other way.
- A face just past profile (`yaw` 91 to 104) goes down as the head looks down and up as it looks up; it went the other way. From behind, a balloon's tail aims at the mouth of a nodding head, and stops at its hair.
- From behind, the jaw's corners no longer show as ticks past short hair when the head looks up, or on a `long` head. When it looks down, as much of the jaw shows as when it is level.
- A figure drawn at an `s` above 1 is inked and hatched as finely as the rest of the page.
- A mouth stays on the face as the head turns; past about 45 degrees it hung off the jaw. A balloon's tail aims at it there.
- Blush, freckles and `blush-lines` no longer hang off the far cheek of a turned head.
- A `coat` is outlined as finely as the rest of the page in a close-up and at an `s` above 1.
- From behind, a `coat: long`'s collar rises from the shoulders in a curve; it was a tall box.
- The dots of a `dissolve` and the sparks of a `double` follow the curves of a `wavy` mouth; they cut straight across them.

## [0.22.0] - 2026-12-27

### Added

- Three new strips: *Ribbit*, *Hielo* and *Nueve / Nine*.
- A strip style, `style: cyberpunk`: cold indigos by lightness, with four neon inks and lamplight kept in colour.
- A `city` background, a city at night over a wet street, with `neon`, `origami` and `skycar` props (`docs/spec-format.md`).
- A `rain` prop (`intensity`, `slant`, `splash`): in a page layer above the figures, it rains on every panel the layer names.
- A figure's `coat`: `long`, an overcoat to mid-shin, or `mac`, a clear raincoat; `coat_colour` sets its colour.
- Groups: a named set of props under `page.groups`, placed in a panel as one item with `{type: group, name, x, y, s, rot}`.
- A `shape`'s `fill` may be a pattern: `{pattern: check | stripe | tile | dots, colours, size, angle}`.
- Rounded balloons: `shape: rounded` on a balloon, or in a cast entry's `balloon:` defaults.
- `scripts/trace_art.py --check --diffs DIR` draws each level that isn't up to date beside its fresh trace.
- `scripts/trace_art.py --artworks FILE` and `--into DIR` name another entries file and traces folder.

### Changed

- A `painting`, or a traced `greatwave`, with no `detail` takes the level its width on the page needs: `rough` under 100 px, `low` under 250, `medium` under 500, `high` from there. It was always `medium`.
- `scripts/trace_art.py` does all its work with kento 0.7.0 (pixels, curves, scores, stage pictures, palettes), run as `kento.wasm` under the `wasmtime` package or as the binary `$KENTO` names; see `docs/tracing.md`.
- kento gives the same bytes on every platform, so `--check` passes a level only when the fresh trace is the committed text.
- Every traced artwork is traced again from kento's pixels, so each draws a little differently; eight have new levels of detail.
- The vendored artworks' entries moved from `scripts/trace_art.py` to `scripts/artworks.toml`; `--levels` and `--order` print TOML to paste into an entry.
- `scripts/trace_art.py --kind`'s `edge` threshold for a print is 0.072, where it was 0.075.
- A `--config` entry's ink names are letters, digits, `-` or `_`, and `grid` and `decimals` at most 256 and 4.

### Removed

- `scripts/trace_art.py` no longer needs ImageMagick.
- Its `grade`, `key_stroke` and `denoise` settings, which no artwork set. comicspec still draws a graded trace.

### Fixed

- A gradient drawn in more than one panel is defined once on the page, not once per panel under the same id.
- A balloon's `kind` that isn't one of the six is an error naming the balloon, not a normal balloon.
- A `size`, `width` or `height` on a balloon or caption, or a mobile override's `at`, that isn't a usable number (`true`, `.nan`, far too big) is an error naming it; a `size` is from 1 to 1000.

## [0.21.0] - 2026-12-13

### Added

- A `shape`'s `fill` may be a gradient: `{linear: [x1, y1, x2, y2], stops: […]}` or `{radial: [cx, cy, r], stops: […]}`, each stop `[offset, colour]` or `[offset, colour, opacity]`; strip styles and `recolour` apply to its stops.
- `width: auto` on a balloon (also `thought`, and in a mobile override) balances its lines: the fewest that leave no word alone, between a floor and a ceiling taken from the panel's width. A `width` that is neither a number above 0 nor `auto` is an error naming the balloon.
- The lint warns of a balloon of three lines or more, at a width in px, whose last line is one word.

### Changed

- `*word*` emphasis in Kalam, the default balloon font, is lettered 1.25 times larger, where its faked bold italic hardly showed; a caption in `font: kalam` follows and counts the larger words when it wraps. Comic Neue, Fraunces and chat balloons keep their bold italic.
- A balloon's outline follows the measured width of its widest line, from the fonts' own letter widths: a line of narrow letters draws a narrower balloon, none is wider than before and no line breaks differently.
- `manga-bw` prints ink below a luma of 0.3 (was 0.2) and the light screen from 0.4 (was 0.45), so dark clothes and hair print black where a figure came out one grey.
- A figure's error starts with its panel and cast member (`panel 3, tom: line: no 'sketchy'; …`), for a person, a cephalopod and an AI, in a panel, an inset or a layer; a character sheet's starts with the cast file's name.
- *A dormir* grades its lamp's cone, its moonbeam and its television's glow, and sets panel 9's balloon with `width: auto`; *El estilo de…* sets panel 5's the same way.

## [0.20.0] - 2026-12-13

### Added

- `hovercraft` prop: `build: real` (on its skirt, with `spray`), `plank` (two fans; `fall: true` drops it into the sea) or `boat` (a fan on top); `blueprint: true` draws any of them as a blueprint.
- A `living_room` background, and `fir_tree` (`state: bare`, `dressed`, `netted` or `fallen`) and `cat` (`pose: sit`, `crouch` or `wash`) props.
- `sofa` prop: a sofa seen from the front, with `w`, `seat`, `back`, `cushions` and `color`.
- Five example strips: *Putting It Up*, *Three Eyes*, *Three Hovercraft*, *Stick or Swallow* and *A dormir / Go to Bed*.
- The gallery page of *A dormir / Go to Bed* shows the strip once more, written as SVG by Claude Opus from a brief, in `examples/a-dormir/`.
- The documentation site has a Benchmark page: the time and tokens three routes cost a language model to draw one strip (a spec, typed SVG, a script). `scripts/model_bench.py` runs the single-call benchmark.

## [0.19.0] - 2026-12-10

### Added

- `shadow: solid` lays flat black over the side of a person or cephalopod away from the light; `light` (`left` or `right`) on a figure, a panel or the page says which side is lit.
- `line: ligne-claire` draws a figure in one fine, even line with flat colour and dot eyes, and `line: hatched` shades it in pen strokes on the side away from its `light`. On a panel, `line` draws the scenery that way too.
- `hairstyle: quiff`: short hair with one tuft swept up over the forehead.
- `painting` hangs eight woodblock prints by Yoshida Hiroshi as traced works, from `glittering-sea` (1926) to `toshogu-shrine` (1937), listed in `docs/spec-format.md` and shown on the *Traced Artworks* sheet (ADR 0006).
- Two example strips: *Ambiente* and *El estilo de…*.
- The gallery page of *El estilo de…* shows the strip four more times, each written as SVG by a language model (Fable, Opus, Sonnet, Haiku) from one brief, in `examples/el-estilo-de/`.

### Changed

- A person's fringe and the top of the hair are outlined in every line, so every strip's figures change a little; light hair shows it most.
- A page or panel under `style: manga-bw` letters its balloons in `comic` unless a `font` says otherwise; it lettered them in `kalam` before.
- Under `noir`, `manga-bw` and `ukiyo-e`, a person whose `hair` isn't given keeps ink outlines round the hair; it drew them in the style's keyline before.
- A figure's `line` is checked: an unknown value is refused, where it drew as `clean` before.

## [0.18.0] - 2026-12-09

### Added

- `painting` and `greatwave` take `ramp`, to draw a trace in the tones of one colour (`sepia`, `grisaille`, `blueprint`) or in two tones (`silhouette`).
- `painting` and `greatwave` take `inks`, a whole number, to print a trace in that many colours, as a poster is.
- `painting` and `greatwave` take `wash`, from 0 to 1, to lighten a trace's colours under its line.
- `painting` and `greatwave` take `cut`, from 0 to 1, to draw a trace in straight edges without its line, as shapes cut from paper.
- `painting` takes `mount`, a card mount between the picture and its frame, as a share of `w`.
- `greatwave`'s `detail` takes a list of levels to step through as an animation, each shown for `step` seconds.
- `lattice`, `arrow` and `span` props, for a vector diagram: graph paper, an arrow with a face and stick arms, and the parallelogram two arrows span.
- `stage_piano`, `pedals` and `stage_panel` props: a stage piano on its stand, its pedals, and its control panel from above.
- `launch_tower` prop, a lattice tower whose two arms catch a rocket; `catch: true` animates the catch.
- Ten example strips: *Siluetas*, *Recortes*, *Gotera*, *Menos polígonos*, *Filtro*, *The Squeeze*, *Do central / Middle C*, *La captura / The Catch*, *P = PH*, and *Caldo*, which hangs three traces of works in copyright kept for it alone (ADR 0005).
- The documentation site has a page for each traced artwork, under Artworks, showing it at each level of detail with the weight a page pays for it. A strip's page links to the artworks it hangs.
- A trace's file names its `version`, and a trace newer than comicspec reads is refused. A version 2 file may hold graded layers.
- `scripts/trace_art.py` has kinds (`print`, `painting`, `impasto`, `woodcut`): an entry names what its original is and says only how it differs. `--kind` suggests one, and `--as KIND` traces a picture as another kind would be.
- `scripts/trace_art.py` measures a trace against its original: `--score` for one artwork, `--bench` for a table of them, `--tune SETTING` to compare a setting's values, and `--levels` to fit each level of detail to a weight.
- `scripts/trace_art.py` takes `--set SETTING=VALUE` and `--draft F` for a trial run, and `--config FILE` to read more artworks from a TOML file.
- `scripts/trace_art.py --palette` says what each count of inks would score, and suggests inks with `--accents` or `--focus`.
- `scripts/trace_art.py` entries take `space: Oklab`, `grade`, `key_stroke`, `focus`, `focus_detail`, `denoise` and `budgets`: see `docs/tracing.md`.

### Changed

- uv manages the development environment: `uv sync` replaces the venv and `pip install -e ".[dev]"`, and installs what `uv.lock` pins. The `dev` and `docs` extras are now dependency groups (`uv sync --group docs`).
- The sixteen traced artworks are traced again, each level of detail fitted to a weight (110, 130, 200 and 280 KB), finer in faces and where a picture matters most, and their paths written shorter.
- The *Traced Artworks* sheet shows one work a panel, in three rows; the styles, ramps and levels of detail have moved to the artworks' own pages. Its page is 1.5 MB, from 4.8.
- `scripts/trace_art.py` sizes are shares of the width worked at, not pixels: `median = 7` at 1,200 wide is now `median = 5.83`.
- `scripts/trace_art.py` entries keep `corners`, `levelled` and `saturation` in a `capture` record.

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
