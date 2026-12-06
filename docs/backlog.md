# Backlog

Ordered top to bottom. The top item is what gets picked up next.
Tag each item — type: feat/fix/debt/chore, value: H/M/L, effort: H/M/L — and a
one-line "why now". Next may group its items under a heading for the release they are
meant for ("### <version>"), earliest first, with the rest under "### Unscheduled",
which groups them by area ("#### <area>"), each area ordered top first. Later is never
grouped by release. When an item ships, move its user-facing outcome to CHANGELOG.md
(Unreleased), then delete the line here. Now names the active plan's file, and reads
"(none — no active plan)" when no plan is live.

Strip ideas live in `docs/roadmap.md`; this file holds renderer and tooling work.
"Blocks:" names the roadmap strip an item holds up.

## Now (this plan)
- (none — no active plan)

## Next

### 0.14.0
- [ ] Lint for tangents: flag a balloon within 8 px of its panel's border (4 today) and a balloon that touches or nears a caption — feat — value: H, effort: L — why now: reviews of three strips found balloons within a few px of a border or against a caption that the lint passed; it has no caption check, and tails already keep 8 px.
- [ ] Lottery ticket: one held in each of a squid's ten limbs (blocks Diez) — feat — value: H, effort: L — why now: Diez is set on the Christmas draw of 22 December; a ticket is one function in `held.py`, and a cephalopod's numbered arms already hold.
- [ ] Lottery kiosk: a kiosk front with tickets in its window, and a television whose screen shows a draw, a drum and numbered balls; no real lottery's logo or broadcast (blocks Diez) — feat — value: H, effort: M — why now: Diez is set on the Christmas draw of 22 December, and there is no kiosk or television to draw.
- [ ] Fourth-wall gaze: `gaze: reader` turns the pupils out of the page whatever the head's `hyaw`, for the deadpan look out of a last panel (blocks Diez) — feat — value: M, effort: L — why now: `gaze` takes left, right, up and down only, so a figure in three-quarter view can't look at the reader.

### 0.15.0
- [ ] More sample traces, well-known works that strips imitate, each chosen for what it asks of the tracer: Hokusai's *Fine Wind, Clear Morning* (flat blocks and a graded sky), Vermeer's *Girl with a Pearl Earring* (soft tone on a dark ground), a Van Gogh (brushwork), Munch's *The Scream* (bands that should stay bands), Seurat's *La Grande Jatte* (dots) and Dürer's *Rhinoceros* (line alone); each from a source whose own page dedicates the image or states it is in the public domain, read before any file is fetched, with a row in the Traced Artworks sheet and a section in the tracing guide — feat — value: H, effort: M — why now: four artworks are two prints, one painting and a photograph of a print, so the guide's advice for a painting rests on one example and nothing tests line art or stippling; `--palette`, `--stages` and `--order` make a new artwork an afternoon's work.
- [ ] A `shape` prop: a path or polygon with `fill`, `stroke`, `width` and `opacity`, for one-off art drawn in the spec (blocks Edición limitada) — feat — value: M, effort: L — why now: any picture not yet in `scenes.py` needs Python; `motion` draws one stroked path and nothing filled.
- [ ] Recolour any item: `recolour: {"#F2C230": "#5FA8D8", …}` on a figure, a prop, a background or a layer maps its hex fills and strokes after drawing, as the strip styles do (blocks Edición limitada) — feat — value: M, effort: L — why now: a `framed` print's sitter can't be recoloured, so a wall of colour-swapped variants can't be drawn, and the styles' pass already does the work.
- [ ] Single-panel cartoon: a caption typeset beneath the frame, outside the border, the page growing to hold it (blocks Edición limitada) — feat — value: M, effort: L — why now: a caption is placed inside a panel (`at`, `width`), so the single-panel gag format can't be lettered.
- [ ] Fonts in one table: each extra font's Google Fonts fragment beside its family, so `fonts_css` stops naming them — debt — value: M, effort: L — why now: three fonts are named in four modules, and `fonts_css` lists what triggers each.
- [ ] `mobile:` blocks for the 16 strips still without one, one panel to a row on a phone: the three-tier strips first (`bajo-la-ola`, `bici`, `cadena`, `cefalopodos`, `especificacion`, `maravillas`, `retirada`), then the two-tier ones (`al-reves`, `autorretrato`, `baja-definicion`, `comic`, `detras`, `frase-semilla`, `portfolio`, `raccord`), then the one-tier `git-blame` — chore — value: L, effort: L — why now: on a phone their tiers shrink to fit the screen.

### Unscheduled

#### Figures: pose
- [ ] Lying: turn the whole figure, legs included, to lie side-on — feat — value: M, effort: M — why now: a figure lies only in bed seen from its foot (`bedroom` with `duvet`).

#### Figures: body and look
- [ ] Age and build: `age: child | adult | old` sets proportions (child: bigger head, shorter limbs; old: lines at eyes and mouth, thinner, whiter hair unless `hair` is set, a bent back), with `height`, `build` and `head` to override; `build` sets `shoulders` and the body keys rather than duplicating them — feat — value: M, effort: M — why now: a child is a scaled-down adult (`s`) and everyone is one age; `degrade` already scales the head.
- [ ] Hair and faces: hairstyles (`wavy`, `curly`, `mullet`, `bob`, `bun`, `braids`, `afro`, `buzz`, swept-over, receding, bald, a side parting, greying temples), facial hair, head shapes (round, long, square-jawed) and nose and brow size, each turning with `hyaw` and fading with `degrade` — feat — value: M, effort: M — why now: four hairstyles and one face shape; `geometry.wave` and `geometry.fringe` are there to build on.
- [ ] Headwear: one `hat:` key (peaked cap, hard hat, beanie, sun hat, crown, hood), drawn over the hair and turning with `hyaw` — feat — value: M, effort: M — why now: outfits, Yama's crown, Death's hood and caricature caps each planned their own; one key serves all.
- [ ] Clothes and outfits: garments (suit jacket, tie, open collar, T-shirt, long coat, fleece, epaulettes with no real insignia) and `outfit:` presets built from garments, a hat and held objects (`builder`, `trekking`), colours still overridable — feat — value: M, effort: M — why now: a figure wears a coloured top, trousers or skirt and shoes; Nueve's long coat needs this.

#### Hands and held objects
- [ ] Held objects, in batches as strips need them: feed pellets (La granja); noose and staff (Katha); a shaft to the floor for crutch, stick and walking pole; `both`-hands: a newborn and a box of desk things; a scythe; violin, guitar, saxophone, trumpet and microphone — feat — value: M, effort: L per batch — why now: each is a function in `held.py` turned by `held.turned`.
- [ ] Mobility and sensory aids: `aid:` for a wheelchair (a figure sits in it with `legs: sit`), a white cane, a walking frame and hearing aids; crutches and sticks are held objects — feat — value: M, effort: M — why now: a wheelchair user can't be drawn at all.
- [ ] Mudras: finger shapes for close-ups (the four thumb-to-fingertip contacts of Sa-Ta-Na-Ma), beyond `hands.py`'s shapes; no deity or sacred image used as a prop in a gag — feat — value: L, effort: M — why now: no gesture made with separate fingers can be drawn.

#### Cast beyond people
- [ ] AI or octopus: a cephalopod behind a device answering in chat balloons, and an AI's mark with `mark_shape: octopus` or `ghost` (a trailing wisp, no known game's ghost) — feat — value: M, effort: M — why now: an AI is only a mark and a cephalopod only a body, so neither can pass for the other.
- [ ] Robots and drones after any cast member: `robot: true` redraws a person or a cephalopod in metal on its own skeleton and shape, so a robot Ren or a robot octopus poses and holds as the original does (shell and panel lines, a visor or lit eyes, rivets at the joints); `drone: true` lifts one off the ground on rotors. No known film's or maker's robot — feat — value: M, effort: H — why now: a robot that takes a person's place on a line or at a desk can't be drawn, nor a machine copy of a character the strips already have.
- [ ] Horses and a chariot: a four-legged figure kind, then a chariot with five horses and reins, drawn generically (blocks Katha) — feat — value: M, effort: H — why now: the chariot of the self is the strip's central image, and nothing four-legged can be drawn.

#### Effects over figures (built on layers)
- [ ] Weather props: `rain`, `snow`, `wind`, `fog`, `sun`, `heat` and `binary` (digits tumbling from a source) as props with `intensity`, put in a page layer over the figures so one declaration rains on every panel — feat — value: M, effort: M — why now: only `beach`'s `overcast` sky has weather, and nothing falls from it; page layers make a `weather:` key unnecessary; Nueve's rain and La granja's binary feed need it.
- [ ] Lighting: a `light` prop drawn with a layer's `blend`: from below for a sinister face, a spot, coloured beams in haze, a warm wash; `stage` takes it for hall, jazz, rock and pop — feat — value: M, effort: M — why now: no panel can be lit; `shadow` darkens the upper face but nothing lights it from below, and the music stage planned its own.
- [ ] Links: `link: [a, b, …]` draws threads of light between heads, `link: crowd` one glow over a crowd, on the emanations' glow line — feat — value: L, effort: L — why now: a shared mind can't be shown.

#### Styles
- [ ] Screentone at one dot size: `manga-bw`'s tones drawn at the page's scale, not each item's, so a figure at `s: .6` or a wide shot keeps the same dots — feat — value: M, effort: M — why now: the 0.9.0 checkpoint showed a cephalopod at `s: .6` and a car at `s: .5` blurring to flat grey.
- [ ] Effects on any item or layer: `effect: halftone | posterise | outline`, generalising the `framed` print's `dots` — feat — value: M, effort: M — why now: Ben-Day dots exist on one prop only, and the `pop-art` style below would draw with them; dots in scene units vanish below about zoom 1.5, so settle their size with Screentone at one dot size.
- [ ] Heavy shadows: `shadow: solid` fills the side of a figure away from a light with flat black, for pulp and noir — feat — value: M, effort: M — why now: `shadow` darkens only the upper face; Nueve's dream panels in `noir` would draw with it.
- [ ] Photocopy degrade: colours posterise to toner grey, ink spreads, specks gather and lines break up with each copy, in place of the blurs — feat — value: M, effort: M — why now: blur reads as a camera, not print; Bucle's examples and alt text change with it.
- [ ] More of a traced print's style: `ukiyo-e` takes its inks and line colour from the great wave's trace; still to do are paper grain, a slight misregistration of fills against line, a graded sky, and the inks of another trace (`style: {like: mona-lisa}`) — feat — value: M, effort: M — why now: the palette half is in, and these are what would make a panel read as printed, not recoloured.
- [ ] More strip styles: `pop-art`, `risograph`, `sunday` (a brush line whose width varies along a stroke, and a watercolour wash) and `cyberpunk` on the strip styles core — feat — value: M, effort: H — why now: Nueve wants `cyberpunk`; the others wait on a strip that needs them.
- [ ] A hand's line, by degree: `hand: 0` to `1` on a page, a panel or an item moves a drawing from ruled to drawn by a person: strokes that overshoot and don't quite close, pressure that swells and thins along a stroke, a slight tremor, fills that miss their outline; the `greatwave` redraw first, whose foam claws, pale tongues in the wave's face and second swell also want redrawing after the print — feat — value: M, effort: H — why now: `wobbly` shakes every line by one amount and nothing else about a line says a hand made it; beside its trace, the redraw of the great wave reads as ruled shapes.
- [ ] Line renderers: `ligne-claire` and `hatched` beyond `clean` and `wobbly` (blocks El estilo de…) — feat — value: M, effort: H — why now: the strip waits on it.

#### Tracing
- [ ] Traced triptychs and many-panelled works, a sheet or a panel to a file with `region`: Bosch's *Garden of Earthly Delights* first (c. 1500, public domain; the source's own terms for its photograph read before any file is fetched), then others in the public domain such as Hiroshige's snow, moon and flowers triptychs — feat — value: M, effort: M — why now: `region` and the ordered inks made Kuniyoshi's three sheets fit; a painting posterises, and Bosch's small figures will want a panel cut into several regions or a higher cap.
- [ ] Hang several sheets as one: `painting` with `work` as a list draws the sheets side by side in one frame, at one `detail` — feat — value: M, effort: L — why now: a triptych in one panel takes three `painting` props placed by hand, as the Traced Artworks sheet does.
- [ ] Pick an ink alone: a way for `layers` to draw one ink's own area, not the ink with every ink laid after it — feat — value: M, effort: M — why now: each layer covers the later ones, so once a trace's inks are laid out of order of darkness a pick by name brings unrelated inks with it; in *Baja definición* a pick of `blue` drew the cartouches.
- [ ] A traced background that loses detail copy by copy: Bucle's panels over a trace (the great wave) at a coarser level each time, the figures kept sharp or degrading with it, decided on a render of both — feat — value: M, effort: M — why now: `detail` has four levels and Bucle has more copies than that, so it needs either more levels of one artwork or a level per panel; changing an existing strip is decided before it is done.
- [ ] Centreline tracing for line art: a thin line traced as one stroked path along its middle, not as a filled outline — feat — value: M, effort: H — why now: calligraphy, teeth and a lattice are the first things a trace loses under its size budget, since each thin stroke costs two edges.
- [ ] Fitted gradients for graded tone: a region whose tone grades evenly drawn as one shape with a linear gradient, not as bands — feat — value: M, effort: H — why now: a print's graded sky or shading traces as hard bands, one per ink, and more inks cost bytes.
- [ ] The tracer in CI: ImageMagick installed there, so the tests of `--stages`, `--palette` and `--order` run, and `--check` for each artwork whose original is published, weekly — debt — value: M, effort: L — why now: those three paths are tested only by hand, and a source that serves a regenerated file (the triptych's does, on request) would change its hash unnoticed.
- [ ] A budget for the traces as a whole: decide what the package may carry, then keep to it by shipping fewer levels, compressing the files or deriving coarse levels from fine ones — debt — value: M, effort: M — why now: the art folder is about 4.8 MB, every artwork adds four files, and each file has its own cap but the folder has none.
- [ ] The tracing guide with pictures: one artwork's `--stages` output beside each stage's description — chore — value: M, effort: L — why now: the guide tells a reader to judge each stage by looking and shows none of them.
- [ ] `comicspec trace`: trace a user's own image from the command line, and read a trace from a path, so a `painting` can hang a file from outside the vendored folder — feat — value: M, effort: H — why now: the tracer is a dev script whose artworks are entries in its source, and `art.traced` reads only the package's own folder; the user answers for the image's licence, and the output invariant would need a line for it.
- [ ] Tracing photographs: a subject mask, so a face gets small regions and the background large ones, denoising before a dark photo is lifted, and an ink kept for one small accent — feat — value: L, effort: M — why now: trials of a low-light portrait traced the noise as mottled skin and merged hair, hand and shoulder; the tracer's `corners` and `levelled` settings already handle a photograph of a flat print.

#### Animation
- [ ] Cephalopod skin that changes within a panel: colour shifts and `rorschach` blots re-form, on the animation helper — feat — value: L, effort: M — why now: no figure changes colour within a panel.
- [ ] A spinning pinwheel: a `thinking` style after the desktop wait cursor, a rainbow pinwheel of our own drawing that turns, alluding to the cursor without its artwork — feat — value: L, effort: L — why now: the ring's styles follow the web, desktop and terminal spinners, and the pinwheel is the one people wait on most.
- [ ] Birds round a dazed head: a `thinking` style (or a `dazed` one) of small cartoon birds circling the head, the old gag for a knock on it, flapping as they pass behind and in front; a canary of our own design, alluding to the famous one by name or a line only, never its look — feat — value: L, effort: M — why now: the ring already orbits round a head in depth, and a figure can be knocked silly but not shown dazed.

#### Lettering and text
- [ ] Imitation: `copy: {who, panel}` takes another figure's pose from an earlier panel, mirrored when they face opposite ways; a balloon's `as: <name>` borrows their voice and language, and a thought balloon with `as:` shows their face small inside — feat — value: M, effort: M — why now: a figure can echo another only by repeating its keys, and can't mirror them; a quoted sacred text is never the butt of the joke.
- [ ] Text measurement: real advance widths from a committed width table — feat — value: M, effort: M — why now: Kalam runs narrower than `CW = 0.64`, so balloons come out roomy.
- [ ] Other scripts: `sa` for Sanskrit, fonts per language, right-to-left lines, caps only where a script has case, OFL fonts bundled (blocks Katha) — feat — value: M, effort: H — why now: the lint flags Sanskrit as Hindi; no bundled font has Arabic or Hebrew.
- [ ] Multilingual strips: any rendered text as a map (`{es: …, en: …}`), picked by `--lang` — feat — value: M, effort: M — why now: translating a strip means copying its spec.
- [ ] Mathematics: `$…$` typeset as SVG paths, measured as boxes, `\$` for a dollar — feat — value: M, effort: M — why now: no formula can be drawn; one spec has a single `$`, in a grawlix (`bici`), so a lone `$` must stay literal.
- [ ] Balloon connectors: expose the connectors `letter()` draws — feat — value: L, effort: L — why now: only the spec key is missing.
- [ ] SFX anchored to its source: `near:` a figure's or a prop's `id`, with an offset, in place of scene `x`, `y` — feat — value: L, effort: L — why now: an SFX is placed in scene space and is left behind when its source moves.

#### Generated pictures
- [ ] Traced render: a small ray tracer in comicspec (spheres, a checkerboard, one light) at `resolution`, `palette: ega | vga` dithered, written as merged `<rect>` runs; `rendered:` draws it part-done, the reveal on the animation helper; a key sets its shadow wrong (blocks Trazado de rayos) — feat — value: M, effort: M — why now: the strip's first panel is the render.
- [ ] Maths diagrams: a `plot` prop with `vectors`, `transform` (eigenvectors), `landscape` (gradient descent) and `pairs` (a spread) — feat — value: M, effort: M — why now: linear algebra, optimisation and quant trading have nothing to draw them with.

#### Scenes a strip waits on
- [ ] Aquarium: a tank seen from the front, glass, gravel and rocks, a drain into a pipe that forks, and a crab tank beside it (blocks Ocho) — feat — value: M, effort: M — why now: the strip's whole scene, and no background is a tank.
- [ ] City at night: towers, `neon` signs with the strip's own text, a wet street, and `origami` (unicorn, crane, frog); genre only (blocks Nueve) — feat — value: M, effort: H — why now: no city, neon or origami.
- [ ] Reef: coral, sea grass, generic fish, light shafts, `cardboard: true` for a shoebox diorama (blocks Ultrafalso) — feat — value: M, effort: M — why now: no background is under water.
- [ ] Fish farm: net pens with a walkway and a feed barge (blocks La granja) — feat — value: M, effort: M — why now: the strip's whole scene.
- [ ] Crowds: a `crowd` prop of simplified figures packed in depth, for pens, rallies and queues (blocks La granja) — feat — value: M, effort: M — why now: a panel holds only the few figures it poses one by one.
- [ ] Yama's house: a cast file for Yama from temple and painted tradition (red, with the crown from Headwear and the noose and staff from Held objects), a doorway and a sacrificial fire; never the butt of a joke (blocks Katha) — feat — value: M, effort: M — why now: the strip needs them.
- [ ] Period computers: a 1990s PC with a CRT whose screen shows any picture, and a shelf of graphics cards; no maker's badge (blocks Trazado de rayos) — feat — value: M, effort: M — why now: nothing older than today's laptop and phone.
- [ ] Castle: a generic castle background, halls and battlements, no known game's or film's castle (blocks a strip not yet on the roadmap) — feat — value: M, effort: M — why now: no background is older than a street.
- [ ] 1980s home computer: a home computer with a modem on the phone line, and a retro terminal for the screen close-up, typed text in a monospace phosphor font (OFL, its licence read from its own `OFL.txt` before it is bundled); no maker's badge (blocks a strip not yet on the roadmap) — feat — value: M, effort: M — why now: `screen` shows today's devices with a chat inside.

#### Page layout
- [ ] Vignettes: an inset placed anywhere (`at: [fx, fy]`), shaped `rect`, `round` or `cloud`, with an optional trail or pointer to a figure or a scene point, and balloons of its own — feat — value: H, effort: H — why now: a dream bubble, a thought with a picture in it, a magnified detail with a pointer and a framed picture with its own camera all need a scene inside a shape anywhere in a panel; an inset is a corner rectangle with no lettering, and a thought balloon holds only lettering.
- [ ] Ring layout: `ring:` places panels round a circle, read clockwise, with an optional hub — feat — value: M, effort: M — why now: a cycle reads as one when its panels loop.

#### Tooling and writing
- [ ] Lettering sources: fold Todd Klein's rules into `docs/lettering.md`, citing him — chore — value: M, effort: L — why now: it rests on one source.
- [ ] `comicspec check`: a limb crossing a face, and a balloon over an inset — feat — value: H, effort: H — why now: these are checked by eye on a PNG.
- [ ] Writer's notes in cast files: `manner:` (catchphrases, how a character argues) in any cast file, and `traits:` only in gitignored files under `private/`, refused in tracked ones; `/new-strip` reads both, nothing draws them — feat — value: M, effort: M — why now: these notes live in YAML comments no tool reads.
- [ ] Schema hover help: a one-line description per key in the JSON Schemas, from the spec format's key tables — feat — value: M, effort: M — why now: an editor flags a wrong key but can't say what a key does; the key tables would have to become data first.
- [ ] Pinned renderer version: a top-level key naming the release a spec was written for; drawn as then where feasible, else refused with the release to install; pinning existing strips is decided strip by strip — feat — value: M, effort: H — why now: 0.7.0 changed how every figure draws, and 0.11.0 refuses keys earlier releases ignored.

## Later / maybe
- Auto-placement of balloons, captions and insets — feat — in four stages, each useful alone: (1) a map of the art in each panel, from a low-resolution render without lettering, drawn with and without figures and props so faces, signs and props weigh more than scenery (the same map serves `comicspec check`); (2) a score for a balloon's place, reusing the lint's tail and border checks and adding cover of faces, text in the art and figures, tangents, and distance above the speaker; (3) a command that prints the best `at` for each balloon without changing any render; (4) `at: auto` on an inset, a caption or a balloon, placed in that order (insets are art the others avoid; a caption scores as a balloon without a speaker, with a small pull to the top left), balloons in the order `balloons:` lists them, deterministic, with a written `at` always winning so existing strips render unchanged.
- Ears in near-profile — fix — scale them down as the head nears 90°.
- PDF export — feat — a multi-page PDF of one or more strips.
- A lettering font per strip style — feat — once a style needs one; the strip styles core left it out.
- Scene library — feat — each built when a strip needs it, generic, with no real logo, livery, insignia or profile:
  - nature: `mountains`, `forest`;
  - travel: a train platform and carriage, a plane cabin, a hotel room;
  - work: `factory`, `lab` with a lettered `board:`;
  - space: `orbit`, `launchpad`;
  - nuclear: `reactor`, `controls`, a fission diagram, fuel rods, the trefoil;
  - politics: `congress`, placards and a megaphone, a balcony of microphones, a leader's portrait and statue, invented flags, a ballot box;
  - money: a ticker, cash, a superyacht, a private jet, a tent, a food bank's table;
  - conflict: cameras, drones, a robot arm, a flip-cover `button`, a missile and mushroom cloud, a cut cable, a troll farm's phones, a jamming mast;
  - sea: a trawler and bycatch, a sea thermometer, litter, `bleached` coral;
  - life and death: a headstone (`sign` with `shape: headstone`), a candle, an hourglass, a lotus from mud, and Death as a hooded costume with a scythe;
  - practice and music: a cushion, incense, a singing bowl, an ensō; a piano, drum kit, cello and double bass, sheet music on a stand.
- Public figures — feat — cast files in `cast/public/` built from hair and faces, headwear and clothes; satire only, no real quotes or party branding, and who holds an office checked when writing.
- Don Anselmo — feat — a retired fisherman at the port who speaks Spanish and Galician, once age and build exist.

## Parked (with reason)
- (none)
