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
- `docs/plans/hip-rotation.md`: hip rotation, with legs posed in 3D, leg poses (`legs:`) and a chair seen from the front

## Next

### 0.8.0
- [ ] Hip rotation: thighs come forward, so a figure sits on a chair or the floor, crouches, or sits cross-legged and in lotus — feat — value: M, effort: M — why now: Raccord and Bucle stand at a café table, El portafolio hides its interviewers' legs, and Maravillas sits Valeria on the floor with `seat: 0`; a wheelchair, a piano and meditation wait on it, and Al revés hides Tom's legs behind his desk.

### 0.9.0
- [ ] Temperaments as moods: `sinister`, `smug`, `menacing` and `saintly` added to `MOODS`, with the face keys they need (a shadow across the upper face, glinting eyes, a thin wide grin), and the same for an AI's mark (narrowed eyes, a sharp grin) — feat — value: M, effort: M — why now: a figure can look sinister only through `brows: angry` and `eyes: narrow`, which read as cross. Lighting from below is Lighting's, under Effects.
- [ ] Emanations: `emit:` on a figure or an AI's mark (`gloom`, `love`, `peace` first; then `anger`, `sparkle`, `sleep`, `music` with `tune: sweet` or `sour`), drawn round it and scaled with it. Makes the glow line that links and spirits reuse — feat — value: H, effort: M — why now: `marks: [gloom]` is the only mood that follows a figure, and Detrás places its `gloom` prop by hand (panel 4); decide whether `emit: gloom` replaces the mark.
- [ ] Strip styles from palette and screentone: a style is a preset of a palette map (colours swapped for the style's) and a screentone fill (Ben-Day dots, hatching), plus a lettering font. Build those two, then `noir`, `manga-bw`, `pop-art`, `risograph`, `sunday` and `cyberpunk` on them; line renderers come later — feat — value: H, effort: M — why now: Te presento a Claudia overrides five colours and the blush on Valeria and Ren, Detrás the same on Ren and Mika, and the café needed its own `mono` flag.

### Unscheduled

#### Figures: pose
- [ ] Lying: turn the whole figure, legs included, to lie side-on — feat — value: M, effort: M — why now: a figure lies only in bed seen from its foot (`bedroom` with `duvet`).

#### Figures: body and look
- [ ] Age and build: `age: child | adult | old` sets proportions (child: bigger head, shorter limbs; old: lines at eyes and mouth, thinner, whiter hair unless `hair` is set, a bent back), with `height`, `build` and `head` to override; `build` sets `shoulders` and the body keys rather than duplicating them — feat — value: M, effort: M — why now: a child is a scaled-down adult (`s`) and everyone is one age; `degrade` already scales the head.
- [ ] Hair and faces: hairstyles (`wavy`, `curly`, `mullet`, `bob`, `bun`, `braids`, `afro`, `buzz`, swept-over, receding, bald, a side parting, greying temples), facial hair, head shapes (round, long, square-jawed) and nose and brow size, each turning with `hyaw` and fading with `degrade` — feat — value: M, effort: M — why now: four hairstyles and one face shape; `geometry.wave` and `geometry.fringe` are there to build on.
- [ ] Headwear: one `hat:` key (peaked cap, hard hat, beanie, sun hat, crown, hood), drawn over the hair and turning with `hyaw` — feat — value: M, effort: M — why now: outfits, Yama's crown, Death's hood and caricature caps each planned their own; one key serves all.
- [ ] Clothes and outfits: garments (suit jacket, tie, open collar, T-shirt, long coat, fleece, hi-vis vest, epaulettes with no real insignia) and `outfit:` presets built from garments, a hat and held objects (`builder`, `trekking`), colours still overridable — feat — value: M, effort: M — why now: a figure wears a coloured top, trousers or skirt and shoes; Nueve's long coat needs this.

#### Hands and held objects
- [ ] Held objects, in batches as strips need them: pencil, brush, ruler and a held blank balloon kept out of the lint (blocks La cadena); feed pellets (La granja); noose and staff (Katha); a shaft to the floor for crutch, stick and walking pole; `both`-hands: a newborn and a box of desk things; a scythe; violin, guitar, saxophone, trumpet and microphone — feat — value: M, effort: L per batch — why now: each is a function in `held.py` turned by `held.turned`; La cadena waits only on its batch.
- [ ] Mudras: finger shapes for close-ups (the four thumb-to-fingertip contacts of Sa-Ta-Na-Ma), beyond `hands.py`'s shapes; no deity or sacred image used as a prop in a gag — feat — value: L, effort: M — why now: no gesture made with separate fingers can be drawn.
- [ ] Mobility and sensory aids: `aid:` for a wheelchair (after hip rotation), a white cane, a walking frame and hearing aids; crutches and sticks are held objects — feat — value: M, effort: M — why now: a wheelchair user can't be drawn at all.

#### Cast beyond people
- [ ] Robots and drones after any cast member: `robot: true` redraws a person or a cephalopod in metal on its own skeleton and shape, so a robot Ren or a robot octopus poses and holds as the original does (shell and panel lines, a visor or lit eyes, rivets at the joints); `drone: true` lifts one off the ground on rotors. No known film's or maker's robot — feat — value: M, effort: H — why now: a robot that takes a person's place on a line or at a desk can't be drawn, nor a machine copy of a character the strips already have.
- [ ] AI or octopus: a cephalopod behind a device answering in chat balloons, and an AI's mark with `mark_shape: octopus` or `ghost` (a trailing wisp, no known game's ghost) — feat — value: M, effort: M — why now: an AI is only a mark and a cephalopod only a body, so neither can pass for the other.
- [ ] Horses and a chariot: a four-legged figure kind, then a chariot with five horses and reins, drawn generically (blocks Katha) — feat — value: M, effort: H — why now: the chariot of the self is the strip's central image, and nothing four-legged can be drawn.

#### Effects over figures (built on layers)
- [ ] Spirits: `outline: wavering` on a figure; with a layer's `opacity` it makes a ghost, a muse behind someone, or a double rising from a body (its energy points on the emanations' glow line); `dissolve:` lets an outline drift apart into particles. No deity or sacred image used as a prop in a gag — feat — value: M, effort: L — why now: layers' `opacity` already draws a see-through figure; only the wavering edge and the particles are missing.
- [ ] Weather props: `rain`, `snow`, `wind`, `fog`, `sun`, `heat` and `binary` (digits tumbling from a source) as props with `intensity`, put in a page layer over the figures so one declaration rains on every panel — feat — value: M, effort: M — why now: no background has weather, and page layers make a `weather:` key unnecessary; Nueve's rain and La granja's binary feed need it.
- [ ] Lighting: a `light` prop drawn with a layer's `blend`: from below for a sinister face, a spot, coloured beams in haze, a warm wash; `stage` takes it for hall, jazz, rock and pop — feat — value: M, effort: M — why now: no panel can be lit, and sinister looks and the music stage each planned their own lighting.
- [ ] Links: `link: [a, b, …]` draws threads of light between heads, `link: crowd` one glow over a crowd, on the emanations' glow line — feat — value: L, effort: L — why now: a shared mind can't be shown.

#### Styles
- [ ] Line renderers: `ligne-claire` and `hatched` beyond `clean` and `wobbly` (blocks El estilo de…) — feat — value: M, effort: H — why now: the strip waits on it.
- [ ] Photocopy degrade: colours posterise to toner grey, ink spreads, specks gather and lines break up with each copy, in place of the blurs — feat — value: M, effort: M — why now: blur reads as a camera, not print; Bucle's examples and alt text change with it.

#### Animation
- [ ] One animation helper: SMIL that ends within 5 s and whose first frame is the still a PNG shows, with a test that checks both; built with the first animated item (emanations' drift, cephalopod skin, `dissolve`, the traced reveal, maths transforms) — debt — value: M, effort: L — why now: five items each plan the same rule.
- [ ] Cephalopod skin that changes within a panel: colour shifts and `rorschach` blots re-form, on the helper above — feat — value: L, effort: M — why now: no figure changes colour within a panel.
- [ ] Thinking beyond the ring: a figure in thought moves while its `thinking` ring runs (eyes drifting up and aside, a finger tapping the chin or the desk, a slow tilt of the head), on the helper above — feat — value: M, effort: M — why now: `thinking` rings a head with a spinner, but the figure inside it stays still.
- [ ] A spinning pinwheel: a `thinking` style after the desktop wait cursor, a rainbow pinwheel of our own drawing that turns, alluding to the cursor without its artwork — feat — value: L, effort: S — why now: the ring's styles follow the web, desktop and terminal spinners, and the pinwheel is the one people wait on most.
- [ ] Birds round a dazed head: a `thinking` style (or a `dazed` one) of small cartoon birds circling the head, the old gag for a knock on it, flapping as they pass behind and in front; a canary of our own design, alluding to the famous one by name or a line only, never its look — feat — value: L, effort: M — why now: the ring already orbits round a head in depth, and a figure can be knocked silly but not shown dazed.

#### Lettering and text
- [ ] Thought balloons: `kind: thought`, a cloud with a trail of bubbles — feat — value: M, effort: L — why now: nothing shows what a character thinks.
- [ ] Imitation: `copy: {who, panel}` takes another figure's pose from an earlier panel, mirrored when they face opposite ways; a balloon's `as: <name>` borrows their voice and language, and a thought balloon with `as:` shows their face small inside — feat — value: M, effort: M — why now: a figure can echo another only by repeating its keys, and can't mirror them; a quoted sacred text is never the butt of the joke.
- [ ] Text measurement: real advance widths from a committed width table — feat — value: M, effort: M — why now: Kalam runs narrower than `CW = 0.64`, so balloons come out roomy.
- [ ] Other scripts: `sa` for Sanskrit, fonts per language, right-to-left lines, caps only where a script has case, OFL fonts bundled (blocks Katha) — feat — value: M, effort: H — why now: the lint flags Sanskrit as Hindi; no bundled font has Arabic or Hebrew.
- [ ] Multilingual strips: any rendered text as a map (`{es: …, en: …}`), picked by `--lang` — feat — value: M, effort: M — why now: translating a strip means copying its spec.
- [ ] Mathematics: `$…$` typeset as SVG paths, measured as boxes, `\$` for a dollar — feat — value: M, effort: M — why now: no formula can be drawn; no spec uses `$` yet.
- [ ] Balloon connectors: expose the connectors `letter()` draws — feat — value: L, effort: L — why now: only the spec key is missing.

#### Generated pictures
- [ ] Traced render: a small ray tracer in comicspec (spheres, a checkerboard, one light) at `resolution`, `palette: ega | vga` dithered, written as merged `<rect>` runs; `rendered:` draws it part-done, the reveal on the animation helper; a key sets its shadow wrong (blocks Trazado de rayos) — feat — value: M, effort: M — why now: the strip's first panel is the render.
- [ ] Maths diagrams: a `plot` prop with `vectors`, `transform` (eigenvectors), `landscape` (gradient descent) and `pairs` (a spread) — feat — value: M, effort: M — why now: linear algebra, optimisation and quant trading have nothing to draw them with.

#### Scenes a roadmap strip waits on
- [ ] Street, car and bicycle: a side-on car whose window shows a bicycle under a blanket and can be broken, a bicycle, a `street` with `night:`; no maker's badge (blocks La bici) — feat — value: M, effort: M — why now: nothing with wheels but the suitcase.
- [ ] Fish farm: net pens with a walkway and a feed barge (blocks La granja) — feat — value: M, effort: M — why now: the strip's whole scene.
- [ ] Crowds: a `crowd` prop of simplified figures packed in depth, for pens, rallies and queues (blocks La granja) — feat — value: M, effort: M — why now: a panel holds only the few figures it poses one by one.
- [ ] City at night: towers, `neon` signs with the strip's own text, a wet street, and `origami` (unicorn, crane, frog); genre only (blocks Nueve) — feat — value: M, effort: H — why now: no city, neon or origami.
- [ ] Reef: coral, sea grass, generic fish, light shafts, `cardboard: true` for a shoebox diorama (blocks Ultrafalso) — feat — value: M, effort: M — why now: no background is under water.
- [ ] Period computers: a 1990s PC with a CRT whose screen shows any picture, and a shelf of graphics cards; no maker's badge (blocks Trazado de rayos) — feat — value: M, effort: M — why now: nothing older than today's laptop and phone.
- [ ] Yama's house: a cast file for Yama from temple and painted tradition (red, crown, noose and staff), a doorway and a sacrificial fire; never the butt of a joke (blocks Katha) — feat — value: M, effort: M — why now: the strip needs them.

#### Page layout
- [ ] Mobile layout: a `mobile:` block with its own width, tiers and positions, both in the HTML behind a media query, `--layout mobile` for SVG and PNG — feat — value: H, effort: M — why now: at 375 px a 1216 px page shrinks lettering to about 3.3 px.
- [ ] Ring layout: `ring:` places panels round a circle, read clockwise, with an optional hub — feat — value: M, effort: M — why now: a cycle reads as one when its panels loop.

#### Tooling and writing
- [ ] `comicspec check`: unknown spec keys, a limb crossing a face, and a balloon over an inset — feat — value: H, effort: H — why now: these are checked by eye on a PNG.
- [ ] Pinned renderer version: a top-level key naming the release a spec was written for; drawn as then where feasible, else refused with the release to install; pinning existing strips is decided strip by strip — feat — value: M, effort: H — why now: 0.7.0 changed how every figure draws.
- [ ] Writer's notes in cast files: `manner:` (catchphrases, how a character argues) in any cast file, and `traits:` only in gitignored files under `private/`, refused in tracked ones; `/new-strip` reads both, nothing draws them — feat — value: M, effort: M — why now: these notes live in YAML comments no tool reads.
- [ ] Fonts in one table: each extra font's Google Fonts fragment beside its family, so `fonts_css` stops naming them — debt — value: M, effort: L — why now: three fonts are each named in two files.
- [ ] `label: null` draws "None" on `watch`, and `turno` needs the same check — fix — value: L, effort: L — why now: the spec-inputs rule asks what null means.
- [ ] Lettering sources: fold Todd Klein's rules into `docs/lettering.md`, citing him — docs — value: M, effort: L — why now: it rests on one source.

## Later / maybe
- Auto-placement of balloons — feat — in reading order, in the largest empty region above the speaker, checking for tangents.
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
