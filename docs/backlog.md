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
`docs/plans/release-0-20.md`: 0.20.0, lettering that fits, gradient fills and manga tones.

## Next

### 0.20.0
- [ ] Emphasis that shows in Kalam: `*word*` set apart by more than bold italic in the default balloon font (a heavier stroke, a larger size or an underline), decided on a render — fix — value: H, effort: L — why now: Kalam is already bold and slanted, so "CORNERS" in *A dormir* reads as the words round it; the manga panel's Comic Neue shows the emphasis.
- [ ] Gradient fills on a `shape`: `fill: {linear: […]}` or `{radial: […]}` of hex stops with an opacity each, so a cone of lamplight or a screen's glow fades out — feat — value: H, effort: L — why now: a `shape` fills flat, so *A dormir*'s lamp cone and moonbeam are polygons at 0.16 and 0.14 opacity that barely show; its model-drawn copy grades two skies, the television's glow and the lamp's cone. Lighting would draw with it.
- [ ] Text measurement: real advance widths from a committed width table — feat — value: M, effort: M — why now: Kalam runs narrower than `CW = 0.64`, so balloons come out roomy. Balanced balloon lines waits on it.
- [ ] Balanced balloon lines: a balloon with no `width` takes the one that evens its lines and leaves no word alone on a line, and the lint warns of a one-word line in a balloon whose `width` is set — feat — value: H, effort: M — why now: every `width` is set by hand, and Pip's balloon in *A dormir* runs to seven lines, four of one word; the model-drawn copy sets it in four.
- [ ] `manga-bw` tones by darkness: the edges between ink, the two screens and white moved so that a figure shows all of them — feat — value: H, effort: M — why now: the hair, top and trousers of Tom, Lucía and Kai all have a luma between 0.23 and 0.42 and take the dark screen, which starts at 0.2, so in *El estilo de…* the figures read as one grey; the model-drawn copies spot blacks. Tom's hair stays dots in that strip, by a key if need be.
- [ ] A figure's errors name the figure: `line: no 'sketchy'` and the other checks in `figure.checked` say which cast member and panel — fix — value: M, effort: L — why now: an error from a figure's key names the key and not the figure, so in a strip of several the author has to hunt for it.

### 0.21.0
- [ ] Groups: a named `group` of items defined once on the page and placed as one item with `x`, `y`, `s` and `rot` — feat — value: H, effort: M — why now: Pip in *A dormir* is seven `shape` items held together by YAML anchors, each restating its place and scale in both panels.
- [ ] Pattern fills on a `shape`: `fill: {pattern: check | stripe | tile | dots, colours, size}` — feat — value: M, effort: L — why now: a tablecloth, floor tiles or a road's centre line each need a path a mark; Tessellation fill is the interlocking case.
- [ ] Rounded balloons: `shape: rounded` draws speech in a rounded rectangle, which holds a long line in less room than an ellipse — feat — value: M, effort: L — why now: only `kind: chat` is a rounded rectangle; three of the five model-drawn copies letter speech in one.
- [ ] Lighting: a `lighting` prop (not `light`, the key that sets a panel's or a figure's shaded side) drawn with a layer's `blend`: from below for a sinister face, a spot, coloured beams in haze, a warm wash; `stage` takes it for hall, jazz, rock and pop — feat — value: M, effort: M — why now: a light has a side (`light: left | right`) but no shape or colour; `shadow` darkens the upper face but nothing lights it from below, and the music stage planned its own. Waits on Gradient fills.
- [ ] `noir` darkens the room: scenery drops to low key, with a pool of light from the panel's `light` side and the blind's slats thrown across it — feat — value: M, effort: M — why now: `shadow: solid` halves the figures in black but the office behind stays pale grey; all four model-drawn copies darken the room. Waits on Gradient fills.
- [ ] A room at night, a `window` and a `hanging_lamp`: `night: true` on a room background, a `window` prop showing day, night, a moon or stars, and a lamp on a flex that is lit or off — feat — value: M, effort: M — why now: *A dormir* builds its kitchen twice from raw paths, and a window three times. The lamp's cone waits on Gradient fills.
- [ ] An open road: a `road` background of sky, a ridge of hills (`snow: true` caps them), fields and a road with a centre line, running across the panel or away from the reader — feat — value: M, effort: M — why now: *A dormir* draws its sierra and road as four polygons in a page layer over `plain`, flat where the model-drawn copy's road recedes.
- [ ] Depth for figures: `depth` on a figure sets its scale and ground line from the background's ground plane — feat — value: M, effort: M — why now: a group across a road is `s` and `ground` set on each figure by hand. Waits on a background that says where its ground recedes, as An open road would.

### Unscheduled

#### Figures: pose
- [ ] Lying: turn the whole figure, legs included, to lie side-on — feat — value: M, effort: M — why now: a figure lies only in bed seen from its foot (`bedroom` with `duvet`).

#### Figures: body and look
- [ ] Age and build: `age: child | adult | old` sets proportions (child: bigger head, shorter limbs; old: lines at eyes and mouth, thinner, whiter hair unless `hair` is set, a bent back), with `height`, `build` and `head` to override; `build` sets `shoulders` and the body keys rather than duplicating them — feat — value: M, effort: M — why now: a child is a scaled-down adult (`s`) and everyone is one age; `degrade` already scales the head.
- [ ] Hair and faces: more hairstyles (`curly`, `mullet`, `bob`, `bun`, `braids`, `afro`, `buzz`, swept-over, receding, bald, a side parting), facial hair beyond stubble and a short beard, and nose size, each turning with `hyaw` and fading with `degrade` — feat — value: M, effort: M — why now: six hairstyles (`short`, `long`, `pony`, `spiky`, `wavy`, `quiff`); `geometry.wave` and `geometry.fringe` are there to build on.
- [ ] Headwear: one `hat:` key (peaked cap, hard hat, beanie, sun hat, crown, hood), drawn over the hair and turning with `hyaw`, as the headphones do — feat — value: M, effort: M — why now: outfits, Yama's crown, Death's hood and caricature caps each planned their own; one key serves all.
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
- [ ] Weather props: `rain`, `snow`, `wind`, `fog`, `sun`, `heat` and `binary` (digits tumbling from a source) as props with `intensity`, put in a page layer over the figures so one declaration rains on every panel — feat — value: M, effort: M — why now: nothing falls on a figure or across a panel: `beach` has an `overcast` sky and `living_room` snow past its window, each inside its own background; page layers make a `weather:` key unnecessary; Nueve's rain and La granja's binary feed need it.
- [ ] Links: `link: [a, b, …]` draws threads of light between heads, `link: crowd` one glow over a crowd, on the emanations' glow line — feat — value: L, effort: L — why now: a shared mind can't be shown.

#### Styles
- [ ] Screentone at one dot size: `manga-bw`'s tones drawn at the page's scale, not each item's, so a figure at `s: .6` or a wide shot keeps the same dots — feat — value: M, effort: M — why now: the 0.9.0 checkpoint showed a cephalopod at `s: .6` and a car at `s: .5` blurring to flat grey.
- [ ] A style's own accents: a style may name marks a panel can switch on (`manga-bw`: sparkles and speed lines; `hatched`: stubble and eye bags), drawn from `emit` and `marks` — feat — value: L, effort: M — why now: a style changes ink and palette only, and the copies that read most as their genre added these unasked.
- [ ] Effects on any item or layer: `effect: halftone | posterise | outline`, generalising the `framed` print's `dots` — feat — value: M, effort: M — why now: Ben-Day dots exist on one prop only, and the `pop-art` style below would draw with them; dots in scene units vanish below about zoom 1.5, so settle their size with Screentone at one dot size.
- [ ] Photocopy degrade: colours posterise to toner grey, ink spreads, specks gather and lines break up with each copy, in place of the blurs — feat — value: M, effort: M — why now: blur reads as a camera, not print; Bucle's examples and alt text change with it.
- [ ] More of a traced print's style: `ukiyo-e` takes its inks and line colour from the great wave's trace; still to do are paper grain, a slight misregistration of fills against line, a graded sky, and the inks of another trace (`style: {like: mona-lisa}`) — feat — value: M, effort: M — why now: the palette half is in, and these are what would make a panel read as printed, not recoloured.
- [ ] More strip styles: `pop-art`, `risograph`, `sunday` (a brush line whose width varies along a stroke, and a watercolour wash) and `cyberpunk` on the strip styles core — feat — value: M, effort: H — why now: Nueve wants `cyberpunk`; the others wait on a strip that needs them.
- [ ] A hand's line, by degree: `hand: 0` to `1` on a page, a panel or an item moves a drawing from ruled to drawn by a person: strokes that overshoot and don't quite close, pressure that swells and thins along a stroke, a slight tremor, fills that miss their outline; the `greatwave` redraw first, whose foam claws, pale tongues in the wave's face and second swell also want redrawing after the print — feat — value: M, effort: H — why now: `wobbly` shakes every line by one amount and nothing else about a line says a hand made it; beside its trace, the redraw of the great wave reads as ruled shapes.

#### Tracing
- [ ] Traced triptychs and many-panelled works, a sheet or a panel to a file with `region`: Bosch's *Garden of Earthly Delights* first (c. 1500, public domain; the source's own terms for its photograph read before any file is fetched), then others in the public domain such as Hiroshige's snow, moon and flowers triptychs — feat — value: M, effort: M — why now: `region` and the ordered inks made Kuniyoshi's three sheets fit; a painting posterises, and Bosch's small figures will want a panel cut into several regions or a higher cap.
- [ ] Pick an ink alone: a way for `layers` to draw one ink's own area, not the ink with every ink laid after it — feat — value: M, effort: M — why now: each layer covers the later ones, so once a trace's inks are laid out of order of darkness a pick by name brings unrelated inks with it; in *Baja definición* a pick of `blue` drew the cartouches.
- [ ] A traced background that loses detail copy by copy: Bucle's panels over a trace (the great wave) at a coarser level each time, the figures kept sharp or degrading with it, decided on a render of both — feat — value: M, effort: M — why now: `detail` has four levels and Bucle has more copies than that, so it needs either more levels of one artwork or a level per panel; changing an existing strip is decided before it is done.
- [ ] Centrelines that bend and join: a thin stroke that curves or crosses another traced along its middle, with a fitted curve and its joins kept — feat — value: M, effort: H — why now: `key_stroke` draws only a straight, free-standing stroke along its middle; calligraphy, a lattice and hatching that curves are still filled outlines, two edges a stroke, and the first thing lost as detail falls.
- [ ] Gradients round a form: a tone that grades round a cheek or a slope drawn as a radial gradient, or as several — feat — value: M, effort: H — why now: `grade` fits one straight gradient to a region, so a tone that turns is still bands, one per ink.
- [ ] `comicspec trace`: trace a user's own image from the command line, and read a trace from a path, so a `painting` can hang a file from outside the vendored folder — feat — value: M, effort: H — why now: the tracer is a dev script whose artworks are entries in its source, and `art.traced` reads only the package's own folder; the user answers for the image's licence, and the output invariant would need a line for it.
- [ ] Tracing photographs: denoising before a dark photo is lifted, and a weight map in place of a person's boxes, from a measure that needs no model, so a face gets small regions without being pointed at — feat — value: L, effort: M — why now: `focus` and `focus_detail` trace a boxed face finer, but the boxes are given by hand, and a low-light portrait's noise still traces as mottled skin.
- [ ] The level from the size shown: a `painting` or `greatwave` with no `detail` takes the level its size on the page needs — feat — value: M, effort: L — why now: `detail` defaults to `medium` whatever the size, so a painting hung 100 px wide carries path data nobody sees unless the spec says `rough`.
- [ ] A halftone treatment: a trace's tone steps as dots, drawn as an SVG `<pattern>` fill and not a path a dot — feat — value: M, effort: M — why now: `ramp`, `inks`, `wash` and `cut` re-draw a trace from keys, and dots are the one treatment listed that they can't; settle the dot size with Screentone at one dot size.
- [ ] Cut shapes that keep their shared edges: adjoining shapes of a `cut` fitted along one edge, and no polygon crossing itself — fix — value: L, effort: M — why now: each outline is cut by itself, so neighbours can part along a thin seam and a high cut can cross its own edge.
- [ ] A small cut no heavier than its trace: fewer points along a curve that is nearly straight — fix — value: L, effort: L — why now: a cut takes six points along every curve, so under about 0.05 it holds more path data than the trace it is cut from.
- [ ] Look over the bench's eight added pictures: their kinds and palettes are as the tracer's own survey gave them — chore — value: L, effort: L — why now: every change to the tracer is judged on a bench a third of which nobody has checked by eye.

#### Animation
- [ ] Cephalopod skin that changes within a panel: colour shifts and `rorschach` blots re-form, on the animation helper — feat — value: L, effort: M — why now: no figure changes colour within a panel.
- [ ] A spinning pinwheel: a `thinking` style after the desktop wait cursor, a rainbow pinwheel of our own drawing that turns, alluding to the cursor without its artwork — feat — value: L, effort: L — why now: the ring's styles follow the web, desktop and terminal spinners, and the pinwheel is the one people wait on most.
- [ ] Birds round a dazed head: a `thinking` style (or a `dazed` one) of small cartoon birds circling the head, the old gag for a knock on it, flapping as they pass behind and in front; a canary of our own design, alluding to the famous one by name or a line only, never its look — feat — value: L, effort: M — why now: the ring already orbits round a head in depth, and a figure can be knocked silly but not shown dazed.

#### Lettering and text
- [ ] Imitation: `copy: {who, panel}` takes another figure's pose from an earlier panel, mirrored when they face opposite ways; a balloon's `as: <name>` borrows their voice and language, and a thought balloon with `as:` shows their face small inside — feat — value: M, effort: M — why now: a figure can echo another only by repeating its keys, and can't mirror them; a quoted sacred text is never the butt of the joke.
- [ ] Other scripts: `sa` for Sanskrit, fonts per language, right-to-left lines, caps only where a script has case, OFL fonts bundled (blocks Katha) — feat — value: M, effort: H — why now: the lint flags Sanskrit as Hindi; no bundled font has Arabic or Hebrew.
- [ ] Multilingual strips: any rendered text as a map (`{es: …, en: …}`), picked by `--lang` — feat — value: M, effort: M — why now: translating a strip means copying its spec.
- [ ] Mathematics: `$…$` typeset as SVG paths, measured as boxes, `\$` for a dollar — feat — value: M, effort: M — why now: no formula can be drawn; one spec has a single `$`, in a grawlix (`bici`), so a lone `$` must stay literal.
- [ ] Balloon connectors: expose the connectors `letter()` draws — feat — value: L, effort: L — why now: only the spec key is missing.
- [ ] SFX anchored to its source: `near:` a figure's or a prop's `id`, with an offset, in place of scene `x`, `y` — feat — value: L, effort: L — why now: an SFX is placed in scene space and is left behind when its source moves.

#### Generated pictures
- [ ] Traced render: a small ray tracer in comicspec (spheres, a checkerboard, one light) at `resolution`, `palette: ega | vga` dithered, written as merged `<rect>` runs; `rendered:` draws it part-done, the reveal on the animation helper; a key sets its shadow wrong (blocks Trazado de rayos) — feat — value: M, effort: M — why now: the strip's first panel is the render.
- [ ] Maths diagrams: a `plot` prop with `transform` (eigenvectors), `landscape` (gradient descent) and `pairs` (a spread) — feat — value: M, effort: M — why now: `lattice`, `arrow` and `span` already draw vector pictures, but a matrix acting on the plane, an optimiser's descent and quant trading's spreads have nothing to draw them with.

#### Scenes a strip waits on
- [ ] Impossible staircase: a `stairwell` background of one flight and a landing seen from above and to one side, and a `whole: true` view that joins four flights in a square, each drawn going up (the Penroses' figure, in our own geometry); figures stand on a flight at a given step (blocks Sube) — feat — value: M, effort: H — why now: no background has stairs, and the strip is the staircase.
- [ ] Tessellation fill: a floor or wall tiled edge to edge with one outline, generated from an edge curve so the tiles interlock, in two or three colours (blocks Sube) — feat — value: L, effort: M — why now: the last panel's floor, and no pattern fill is more than stripes or screentone. Builds on Pattern fills on a `shape`.
- [ ] Aquarium: a tank seen from the front, glass, gravel and rocks, a drain into a pipe that forks, and a crab tank beside it (blocks Ocho) — feat — value: M, effort: M — why now: the strip's whole scene, and no background is a tank.
- [ ] City at night: towers, `neon` signs with the strip's own text, a wet street, and `origami` (unicorn, crane, frog); genre only (blocks Nueve) — feat — value: M, effort: H — why now: no city, neon or origami.
- [ ] Reef: coral, sea grass, generic fish, light shafts, `cardboard: true` for a shoebox diorama (blocks Ultrafalso) — feat — value: M, effort: M — why now: no background is under water.
- [ ] Fish farm: net pens with a walkway and a feed barge (blocks La granja) — feat — value: M, effort: M — why now: the strip's whole scene.
- [ ] Crowds: a `crowd` prop of simplified figures packed in depth, for pens, rallies and queues (blocks La granja) — feat — value: M, effort: M — why now: a panel holds only the few figures it poses one by one.
- [ ] Yama's house: a cast file for Yama from temple and painted tradition (red, with the crown from Headwear and the noose and staff from Held objects), a doorway and a sacrificial fire; never the butt of a joke (blocks Katha) — feat — value: M, effort: M — why now: the strip needs them.
- [ ] Period computers: a 1990s PC with a CRT whose screen shows any picture, and a shelf of graphics cards; no maker's badge (blocks Trazado de rayos) — feat — value: M, effort: M — why now: no computer is older than today's laptop.
- [ ] Castle: a generic castle background, halls and battlements, no known game's or film's castle (blocks a strip not yet on the roadmap) — feat — value: M, effort: M — why now: no background is older than a street.
- [ ] 1980s home computer: a home computer with a modem on the phone line, and a retro terminal for the screen close-up, typed text in a monospace phosphor font (OFL, its licence read from its own `OFL.txt` before it is bundled); no maker's badge (blocks a strip not yet on the roadmap) — feat — value: M, effort: M — why now: `screen` shows today's devices with a chat inside.

#### Page layout
- [ ] Vignettes: an inset placed anywhere (`at: [fx, fy]`), shaped `rect`, `round` or `cloud`, with an optional trail or pointer to a figure or a scene point, and balloons of its own — feat — value: H, effort: H — why now: a dream bubble, a thought with a picture in it, a magnified detail with a pointer and a framed picture with its own camera all need a scene inside a shape anywhere in a panel; an inset is a corner rectangle with no lettering, and a thought balloon holds only lettering.
- [ ] Ring layout: `ring:` places panels round a circle, read clockwise, with an optional hub — feat — value: M, effort: M — why now: a cycle reads as one when its panels loop.

#### Tooling and writing
- [ ] Lettering sources: fold Todd Klein's rules into `docs/lettering.md`, citing him — chore — value: M, effort: L — why now: it rests on one source.
- [ ] `comicspec check`: a limb crossing a face, and a balloon over an inset — feat — value: H, effort: H — why now: these are checked by eye on a PNG.
- [ ] Shared markup: scenery or a figure drawn the same in several panels written once in `<defs>` and placed with `<use>` — debt — value: L, effort: M — why now: *El estilo de…* is 166 kB against 28 to 35 kB for its model-drawn copies, two of which place over 200 `<use>` elements; the renderer writes none.
- [ ] Writer's notes in cast files: `manner:` (catchphrases, how a character argues) in any cast file, and `traits:` only in gitignored files under `private/`, refused in tracked ones; `/new-strip` reads both, nothing draws them — feat — value: M, effort: M — why now: these notes live in YAML comments no tool reads.
- [ ] Schema hover help: a one-line description per key in the JSON Schemas, from the spec format's key tables — feat — value: M, effort: M — why now: an editor flags a wrong key but can't say what a key does; the key tables would have to become data first.
- [ ] Pinned renderer version: a top-level key naming the release a spec was written for; drawn as then where feasible, else refused with the release to install; pinning existing strips is decided strip by strip — feat — value: M, effort: H — why now: 0.7.0 changed how every figure draws, and 0.11.0 refuses keys earlier releases ignored.
- [ ] A way to mark a lint warning as intended, on the balloon or the panel, so the render stays quiet and `tests/test_lint_clean.py` can drop the warning counts it pins for three strips — feat — value: L, effort: L — why now: 16 warnings remain by design, 5 in `comic`, 7 in `detras` and 4 in `raccord`, where balloons break a border as the gag or the lesson, and each render prints them.

## Later / maybe
- Auto-placement of balloons, captions and insets — feat — in four stages, each useful alone: (1) a map of the art in each panel, from a low-resolution render without lettering, drawn with and without figures and props so faces, signs and props weigh more than scenery (the same map serves `comicspec check`); (2) a score for a balloon's place, reusing the lint's tail and border checks and adding cover of faces, text in the art and figures, tangents, and distance above the speaker; (3) a command that prints the best `at` for each balloon without changing any render; (4) `at: auto` on an inset, a caption or a balloon, placed in that order (insets are art the others avoid; a caption scores as a balloon without a speaker, with a small pull to the top left), balloons in the order `balloons:` lists them, deterministic, with a written `at` always winning so existing strips render unchanged.
- Ears in near-profile — fix — scale them down as the head nears 90°.
- PDF export — feat — a multi-page PDF of one or more strips.
- Scene library — feat — each built when a strip needs it, generic, with no real logo, livery, insignia or profile:
  - nature: `forest`;
  - travel: a train platform and carriage, a plane cabin, a hotel room;
  - work: `factory`, `lab` with a lettered `board:`;
  - space: `orbit`, a `launchpad` background (the `launch_tower` prop is built);
  - nuclear: `reactor`, `controls`, a fission diagram, fuel rods, the trefoil;
  - politics: `congress`, placards and a megaphone, a balcony of microphones, a leader's portrait and statue, invented flags, a ballot box;
  - money: a ticker, cash, a superyacht, a private jet, a tent, a food bank's table;
  - conflict: cameras, drones, a robot arm, a flip-cover `button`, a missile and mushroom cloud, a cut cable, a troll farm's phones, a jamming mast;
  - sea: a trawler and bycatch, a sea thermometer, litter, `bleached` coral;
  - life and death: a headstone (`sign` with `shape: headstone`), a candle, an hourglass, a lotus from mud, and Death as a hooded costume with a scythe;
  - practice and music: a cushion, incense, a singing bowl, an ensō; a piano (the `stage_piano` prop is built), drum kit, cello and double bass, sheet music on a stand.
- Tracer settings — feat — noted while the tracer was improved, none yet wanted by a strip: one dial for abstraction, moving smoothing and least area together; a palette from one of four places (the entry's own, surveyed to N inks, a named one, one given); a kind from a classifier outside the tracer, passed on the command line (a wrong kind cost less than the noise on 20 of 22 test pictures).
- `invert` on a trace — feat — each ink's complement; it read as a photographic negative on every work looked at, and no strip has asked.
- A treatment's own trace — feat — a silhouette or a ramp traced with the shapes of one tone merged; both are drawn from the faithful trace and carry its path data, so worth it only when a strip needs one smaller.
- The tracer's stages kept by a hash of what each read — debt — worth it only with the rectified picture kept too; decoding and rectifying are a few percent of a trace.
- Don Anselmo — feat — a retired fisherman at the port who speaks Spanish and Galician, once age and build exist.

## Parked (with reason)
- (none)
