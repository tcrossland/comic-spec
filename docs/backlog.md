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
- [Bajo la ola](plans/bajo-la-ola.md)

## Next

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
- [ ] Links: `link: [a, b, …]` draws threads of light between heads, `link: crowd` one glow over a crowd, on the emanations' glow line — feat — value: L, effort: L — why now: a shared mind can't be shown.
- [ ] Weather props: `rain`, `snow`, `wind`, `fog`, `sun`, `heat` and `binary` (digits tumbling from a source) as props with `intensity`, put in a page layer over the figures so one declaration rains on every panel — feat — value: M, effort: M — why now: no background has weather, and page layers make a `weather:` key unnecessary; Nueve's rain and La granja's binary feed need it.
- [ ] Lighting: a `light` prop drawn with a layer's `blend`: from below for a sinister face, a spot, coloured beams in haze, a warm wash; `stage` takes it for hall, jazz, rock and pop — feat — value: M, effort: M — why now: no panel can be lit; `shadow` darkens the upper face but nothing lights it from below, and the music stage planned its own.

#### Styles
- [ ] Photocopy degrade: colours posterise to toner grey, ink spreads, specks gather and lines break up with each copy, in place of the blurs — feat — value: M, effort: M — why now: blur reads as a camera, not print; Bucle's examples and alt text change with it.
- [ ] More strip styles: `pop-art`, `risograph`, `sunday` and `cyberpunk` on the strip styles core — feat — value: M, effort: M — why now: Nueve wants `cyberpunk`; the others wait on a strip that needs them.
- [ ] Recolour any item: `recolour: {"#F2C230": "#5FA8D8", …}` on a figure, a prop, a background or a layer maps its hex fills and strokes after drawing, as the strip styles do — feat — value: M, effort: L — why now: a `framed` print's sitter can't be recoloured, so a wall of colour-swapped variants can't be drawn, and the styles' pass already does the work.
- [ ] Effects on any item or layer: `effect: halftone | posterise | outline`, generalising the `framed` print's `dots` — feat — value: M, effort: M — why now: Ben-Day dots exist on one prop only, and the `pop-art` style above would draw with them; dots in scene units vanish below about zoom 1.5, so settle their size with Screentone at one dot size.
- [ ] Screentone at one dot size: `manga-bw`'s tones drawn at the page's scale, not each item's, so a figure at `s: .6` or a wide shot keeps the same dots — feat — value: M, effort: M — why now: the 0.9.0 checkpoint showed a cephalopod at `s: .6` and a car at `s: .5` blurring to flat grey.
- [ ] A lettering font per strip style, once a style needs one (the strip styles core left it out) — feat — value: L, effort: L — why now: none yet.
- [ ] Line renderers: `ligne-claire` and `hatched` beyond `clean` and `wobbly` (blocks El estilo de…) — feat — value: M, effort: H — why now: the strip waits on it.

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
- [ ] A `shape` prop: a path or polygon with `fill`, `stroke`, `width` and `opacity`, for one-off art drawn in the spec — feat — value: M, effort: L — why now: any picture not yet in `scenes.py` needs Python; `motion` draws one stroked path and nothing filled.
- [ ] Traced render: a small ray tracer in comicspec (spheres, a checkerboard, one light) at `resolution`, `palette: ega | vga` dithered, written as merged `<rect>` runs; `rendered:` draws it part-done, the reveal on the animation helper; a key sets its shadow wrong (blocks Trazado de rayos) — feat — value: M, effort: M — why now: the strip's first panel is the render.
- [ ] Maths diagrams: a `plot` prop with `vectors`, `transform` (eigenvectors), `landscape` (gradient descent) and `pairs` (a spread) — feat — value: M, effort: M — why now: linear algebra, optimisation and quant trading have nothing to draw them with.

#### Scenes a roadmap strip waits on
- [ ] Fish farm: net pens with a walkway and a feed barge (blocks La granja) — feat — value: M, effort: M — why now: the strip's whole scene.
- [ ] Crowds: a `crowd` prop of simplified figures packed in depth, for pens, rallies and queues (blocks La granja) — feat — value: M, effort: M — why now: a panel holds only the few figures it poses one by one.
- [ ] City at night: towers, `neon` signs with the strip's own text, a wet street, and `origami` (unicorn, crane, frog); genre only (blocks Nueve) — feat — value: M, effort: H — why now: no city, neon or origami.
- [ ] Reef: coral, sea grass, generic fish, light shafts, `cardboard: true` for a shoebox diorama (blocks Ultrafalso) — feat — value: M, effort: M — why now: no background is under water.
- [ ] Period computers: a 1990s PC with a CRT whose screen shows any picture, and a shelf of graphics cards; no maker's badge (blocks Trazado de rayos) — feat — value: M, effort: M — why now: nothing older than today's laptop and phone.
- [ ] Yama's house: a cast file for Yama from temple and painted tradition (red, crown, noose and staff), a doorway and a sacrificial fire; never the butt of a joke (blocks Katha) — feat — value: M, effort: M — why now: the strip needs them.

#### Page layout
- [ ] Vignettes: an inset placed anywhere (`at: [fx, fy]`), shaped `rect`, `round` or `cloud`, with an optional trail or pointer to a figure or a scene point, and balloons of its own — feat — value: H, effort: H — why now: a dream bubble, a thought with a picture in it, a magnified detail with a pointer and a framed picture with its own camera all need a scene inside a shape anywhere in a panel; an inset is a corner rectangle with no lettering.
- [ ] Ring layout: `ring:` places panels round a circle, read clockwise, with an optional hub — feat — value: M, effort: M — why now: a cycle reads as one when its panels loop.
- [ ] A `mobile:` block for Prompt Engineering (`specs/prompts.yaml`) — chore — value: M, effort: L — why now: on a phone its four tiers shrink to fit the screen; a `mobile:` block gives it one panel to a row.
- [ ] A `mobile:` block for La bici (`specs/bici.yaml`) — chore — value: L, effort: L — why now: on a phone its three tiers shrink to fit the screen; a `mobile:` block gives it one panel to a row.
- [ ] A `mobile:` block for La cadena (`specs/cadena.yaml`) — chore — value: L, effort: L — why now: on a phone its three tiers shrink to fit the screen; a `mobile:` block gives it one panel to a row.
- [ ] A `mobile:` block for Los cefalópodos (`specs/cefalopodos.yaml`) — chore — value: L, effort: L — why now: on a phone its three tiers shrink to fit the screen; a `mobile:` block gives it one panel to a row.
- [ ] A `mobile:` block for La especificación (`specs/especificacion.yaml`) — chore — value: L, effort: L — why now: on a phone its three tiers shrink to fit the screen; a `mobile:` block gives it one panel to a row.
- [ ] A `mobile:` block for Maravillas (`specs/maravillas.yaml`) — chore — value: L, effort: L — why now: on a phone its three tiers shrink to fit the screen; a `mobile:` block gives it one panel to a row.
- [ ] A `mobile:` block for Retirada (`specs/retirada.yaml`) — chore — value: L, effort: L — why now: on a phone its three tiers shrink to fit the screen; a `mobile:` block gives it one panel to a row.
- [ ] A `mobile:` block for Al revés (`specs/al-reves.yaml`) — chore — value: L, effort: L — why now: on a phone its two tiers shrink to fit the screen; a `mobile:` block gives it one panel to a row.
- [ ] A `mobile:` block for Autorretrato con gafas (`specs/autorretrato.yaml`) — chore — value: L, effort: L — why now: on a phone its two tiers shrink to fit the screen; a `mobile:` block gives it one panel to a row.
- [ ] A `mobile:` block for Más de cómic (`specs/comic.yaml`) — chore — value: L, effort: L — why now: on a phone its two tiers shrink to fit the screen; a `mobile:` block gives it one panel to a row.
- [ ] A `mobile:` block for Detrás de cámaras (`specs/detras.yaml`) — chore — value: L, effort: L — why now: on a phone its two tiers shrink to fit the screen; a `mobile:` block gives it one panel to a row.
- [ ] A `mobile:` block for La frase semilla (`specs/frase-semilla.yaml`) — chore — value: L, effort: L — why now: on a phone its two tiers shrink to fit the screen; a `mobile:` block gives it one panel to a row.
- [ ] A `mobile:` block for El portafolio (`specs/portfolio.yaml`) — chore — value: L, effort: L — why now: on a phone its two tiers shrink to fit the screen; a `mobile:` block gives it one panel to a row.
- [ ] A `mobile:` block for Raccord (`specs/raccord.yaml`) — chore — value: L, effort: L — why now: on a phone its two tiers shrink to fit the screen; a `mobile:` block gives it one panel to a row.

#### Tooling and writing
- [ ] Fonts in one table: each extra font's Google Fonts fragment beside its family, so `fonts_css` stops naming them — debt — value: M, effort: L — why now: three fonts are named in four modules, and `fonts_css` lists what triggers each.
- [ ] Lettering sources: fold Todd Klein's rules into `docs/lettering.md`, citing him — chore — value: M, effort: L — why now: it rests on one source.
- [ ] `comicspec check`: a limb crossing a face, and a balloon over an inset — feat — value: H, effort: H — why now: these are checked by eye on a PNG.
- [ ] Writer's notes in cast files: `manner:` (catchphrases, how a character argues) in any cast file, and `traits:` only in gitignored files under `private/`, refused in tracked ones; `/new-strip` reads both, nothing draws them — feat — value: M, effort: M — why now: these notes live in YAML comments no tool reads.
- [ ] Schema hover help: a one-line description per key in the JSON Schemas, from the spec format's key tables — feat — value: M, effort: M — why now: an editor flags a wrong key but can't say what a key does; the key tables would have to become data first.
- [ ] Pinned renderer version: a top-level key naming the release a spec was written for; drawn as then where feasible, else refused with the release to install; pinning existing strips is decided strip by strip — feat — value: M, effort: H — why now: 0.7.0 changed how every figure draws, and 0.11.0 refuses keys earlier releases ignored.

## Later / maybe
- Auto-placement of balloons, captions and insets — feat — in four stages, each useful alone: (1) a map of the art in each panel, from a low-resolution render without lettering, drawn with and without figures and props so faces, signs and props weigh more than scenery (the same map serves `comicspec check`); (2) a score for a balloon's place, reusing the lint's tail and border checks and adding cover of faces, text in the art and figures, tangents, and distance above the speaker; (3) a command that prints the best `at` for each balloon without changing any render; (4) `at: auto` on an inset, a caption or a balloon, placed in that order (insets are art the others avoid; a caption scores as a balloon without a speaker, with a small pull to the top left), balloons in the order `balloons:` lists them, deterministic, with a written `at` always winning so existing strips render unchanged.
- Ears in near-profile — fix — scale them down as the head nears 90°.
- PDF export — feat — a multi-page PDF of one or more strips.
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
