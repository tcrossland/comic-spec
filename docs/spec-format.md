# Spec format

A spec is YAML (or JSON). Top level:

```yaml
title: Raccord / Continuity
subtitle: Anime · tiers, slanted gutter, borderless panel
lang: es                 # html lang attribute
alt: One-sentence description of the strip (used as the SVG's aria-label)
caption: The catalogue lists eight works.   # optional: set beneath the panels (see page)
page: {...}
cast: {...}
panels: [...]
mobile: {...}            # optional: the same panels laid out for a phone (see mobile)
```

A key that nothing reads is an error, not ignored. The error names where the key is and the nearest key that
is read: `panel 1, ana: a person has no eyse; did you mean eyes?`. Any other error found while a figure is checked
or drawn starts the same way (`panel 3, tom: line: no 'sketchy'; use one of …`), in a panel, an inset or a layer (the layer isn't named), for a
person, a cephalopod or an AI; in an inset it reads `panel 3 inset, tom: …`. A character sheet has no panel, so its
errors start with the cast file's name alone.

A colour key takes either spelling: `colour` or `color`, `colours` or `colors`, `pattern_colours` or
`pattern_colors`, `recolour` or `recolor`, `beard_colour` or `beard_color`, `coat_colour` or `coat_color`. The tables below give each key as its item spells it. Both spellings on one item are an
error.

`null` on a key that is true or false sets it to the renderer's default, and so does `null` on any key of a
person, a cephalopod or an AI that has a default (`hair`, `x`, `s`, `eyes`). On a panel figure that default wins
over the cast entry's value and the mood's: `blush: null` draws the blush that a cast entry's `blush: false` took
away, `sweat: null` takes away the sweat that `mood: worried` adds, and `hair: null` undoes a cast entry's dye.
Where a key's `null` means something of its own (a watch's `label: null`, a screen's `meter: null`), its entry
below says so. Anywhere else `null` is an error naming the item and the key: `page: width can't be null; give it
a value`.

## Checking a spec in an editor

`schema/spec.schema.json` and `schema/cast.schema.json` are JSON Schemas for a spec and a cast file. An editor
that checks YAML against JSON Schema, such as VS Code with Red Hat's YAML extension, flags an unknown key, a
misspelt value or a list of the wrong length as you type. Name the schema in a comment at the top of the file;
the path is relative to the file:

```yaml
# yaml-language-server: $schema=../schema/spec.schema.json
```

A cast file names `../schema/cast.schema.json`, and a JSON spec gives the path as its `$schema` key. The schema
checks key names and simple value types. The render still checks the rest: that a `speaker` names a cast member,
that a `from:` file exists, that a number is in range.

Quote a time such as `"3:45"`. comicspec reads YAML 1.1, where an unquoted `3:45` is the number 225; the
editor's YAML 1.2 reads it as text, so the schema can't catch it.

After changing a key, regenerate the schemas with `.venv/bin/comicspec schema -o schema`. A test fails while
the committed files are stale.

## page

```yaml
page:
  width: 1216            # art width in px
  gutter_x: 16           # gap between panels in a tier
  gutter_y: 22           # gap between tiers
  background: "#141418"  # page colour (shows in gutters and behind borderless panels)
  border: "#F4F1EC"      # panel border colour
  border_width: 3
  font: kalam            # balloon lettering: kalam (the default; under manga-bw, comic) or comic (Comic Neue)
  style: colour          # strip style: colour (default), grey, manga-bw, noir, ukiyo-e or cyberpunk; see Strip styles
  # light: left          # the side every `shadow: solid` or `line: hatched` figure is lit from: left or right; see cast. It also darkens a `noir` room: see Strip styles
  # low_key: false       # keep a `noir` room light when the panel has a `light`; see Strip styles
  # hand: .5             # how far every line strays from a ruled one, 0 (the default) to 1; see A drawn line
  # layers: ...          # named layers drawn in every panel; see Layers
  # groups: ...          # named sets of props, each placed as one item or scattered; see Groups and Scatter
  tiers:
    - h: 290             # tier height at the left edge
      dy: 40             # bottom edge drops 40px across the page (negative rises): irregular tiers
      panels:
        - {w: 0.56, slant: 26}      # w = fraction of the tier; slant tilts the right-hand gutter
        - {w: 0.44, border: false}  # borderless
```

A **tier** is a row of panels across the page. Panels are numbered left to right, tier by tier, and `panels:` below must list exactly that many.

`font` sets the lettering of balloons: `kalam`, a hand-lettered script, or `comic`, Comic Neue, a casual comic face in the Comic Sans tradition. A panel's `font` overrides the page's, and a balloon's overrides its panel's. With none of the three set, a panel under the strip style `manga-bw`, its own or the page's, is lettered in `comic`, and any other in `kalam`. Captions are set in Fraunces unless a caption's own `font` says otherwise (see Caption keys), and SFX in Bangers. A page that uses `comic` loads Comic Neue from Google Fonts as well.

### A caption beneath the panels

A top-level `caption` is set beneath the last tier, outside the borders, and the page grows to hold it: the
caption of a single-panel cartoon, where the line under the picture is the joke. It is the caption's text, or
a mapping:

```yaml
caption: "El catálogo dice ocho obras.\n*The catalogue says eight.*"
# or
caption:
  text: The catalogue lists eight works.
  size: 22               # default 22, from 6 to 96
  font: fraunces         # fraunces (default), kalam or comic, as a panel's caption
  italic: true           # default true
  fill: "#F4F1EC"        # the text's colour, on the page's background; default #F4F1EC
```

The text is centred across the page's width with no box, and wraps to fit. `*word*` is emphasised and a
newline breaks the line, as in a panel's caption, so one line can carry its translation beneath it. `text` is
needed, and any other key, a `size` outside 6 to 96, a `fill` that isn't a hex colour or an unknown `font` is
an error; `italic: null` keeps the slant and `caption: null` is no caption. A panel's own captions are
`captions:`, in the panel.

## cast

Base looks. Each panel's figures start from a cast entry and override any key.

A cast entry can pull a character's look from a file with `from:`, so the same character looks the same in every strip. The entry's own keys override the file's:

```yaml
cast:
  lucia: {from: lucia, x: 238, y: 330, yaw: 55}   # cast/lucia.yaml, placed and posed for this strip
```

`from: lucia` reads `lucia.yaml` from the first `cast/` folder found in the spec's folder or any folder above it, nearest first. A strip in `specs/` sees the shared characters in the root `cast/`. `from: public/billy` reads `cast/public/billy.yaml`: `from` takes a name or a path below `cast/`, never one that climbs out of it. `cast/public/` holds caricatures of real people, which get no character sheet ([ADR 0004](design/0004-caricatures-of-real-people.md)).

**Private characters.** Characters and strips you don't want published go in a `private/` folder at the root, which `.gitignore` excludes; make it a git repository of its own. It mirrors the root layout: `private/cast/` for characters, `private/specs/` for strips. A strip in `private/specs/` finds `private/cast/` first, then the shared `cast/`, so it can use both. Render it to `private/out/`:

```bash
.venv/bin/comicspec render private/specs/my-strip.yaml -o private/out/
```

| key | values | notes |
|---|---|---|
| `x`, `y`, `s` | numbers | hip position in scene space, scale; above 1, the ink keeps its width on the page (see [Panels](#panels)) |
| `bust`, `waist`, `hips`, `seat`, `shoulders` | 0 (default) to 1 | body shape, in silhouette only. `bust` curves the torso out at the chest on the side the figure faces, and `seat` curves the trousers or skirt out at the back below the waist; both grow as the figure turns from the reader, so they show in three-quarter view and profile. `waist` narrows the waist; `hips` widens the hips, and a `skirt` with them; `shoulders` broadens the shoulders, and the arms move out with them |
| `shape` | `feminine`, `hourglass`, `masculine` | a preset: `feminine` sets `bust` .6, `waist` .5, `hips` .5 and `seat` .6; `hourglass`, provisional while its drawing is tuned, sets `bust` .7, `waist` .6, `hips` .6 and `seat` .6, draws the bust lower, about halfway from shoulder to waist, and with trousers draws a rounder, higher seat: the back dips in below the waist, the seat is fullest at the top's hem and folds level into the thigh; `masculine` sets `shoulders` .6. Any of the five keys set beside it overrides the preset's value; `hourglass` still draws its bust and seat its own way |
| `build` | 0 (default) to 1 | how thickset the body is: broader shoulders, a thicker waist and hips from every side, thicker limbs and neck. It goes over the shape keys, so `waist` still narrows and `shoulders` still broadens. The height stays the same |
| `head_size` | 0.5 to 1.5 | the head's size, 1 as usual, with its hair, face and whatever is on it or round it. It grows and shrinks from the neck, and its ink stays as wide as the body's. About 0.7 looks like an adult drawn to life; above 1 is a child's or a caricature's. `head` is its shape |
| `ground` | number | place the figure so its lower shoe rests on this scene y, whatever `s` is, or its seat when it sits lower than its feet (on the floor); overrides `y`. Lets a figure shrink across panels without floating |
| `yaw` | degrees | body: 0 reader, 90 right, -90 left, 180 back |
| `hyaw` | degrees | head; defaults to `yaw` |
| `tilt`, `lean` | degrees | head roll; upper-body lean about the hips |
| `pitch` | degrees, -40 to 40 | looking down (positive) or up: a face turned to the reader moves its features and hairline down or up, and a profile nods about the neck |
| `armA`, `armB`, `legA`, `legB` | `[upper, bend]` | screen degrees, 0 = down, 90 = right, 180 = up. A leg may instead be a mapping posed in the body, `{forward, knee, out, turn}`, which turns with `yaw`: see [Leg poses](#leg-poses) |
| `skin`, `hair`, `top`, `bottom`, `shoes`, `iris` | colour or `url(#t1)` / `url(#t2)` screentone | |
| `hairstyle` | `short`, `long`, `pony`, `spiky`, `wavy`, `quiff`, `bald` | `bald` is no hair at all, with the ears showing from the front and the back too; `hair` then colours only a beard, and `fringe` and `greying` draw nothing; `wavy` is long hair worn loose, its edge rippling; `quiff` is short hair with one tuft swept up over the forehead; any other value is an error |
| `greying` | 0 to 1 | grey streaks through the hair, in a lighter tone of `hair`: the temples first, then round the head, and down `long` or `wavy` hair |
| `beard` | `stubble`, `short` | a beard along the jaw, with a moustache: `short` in solid colour, `stubble` a shadow of it. It fades with `degrade` |
| `beard_colour` | hex colour or screentone | the beard's, where it differs from `hair` (`beard_color` is read too). Under `manga-bw` a mid-toned beard takes the skin's screentone and only its outline shows: give it a dark colour there |
| `brow_size` | 0.5 to 2 | how heavy the brows are, 1 as usual: thicker and a little longer above it. `brows` still sets their expression |
| `freckles` | `true` or `false` (default) | a scatter of freckles across each cheek |
| `headphones` | `true`, `false` (default) or a colour | on-ear headphones: a thin band over the hair and a cup at each ear, dark unless a hex colour or a screentone is given. A cardboard `cutout` seen from the back wears none |
| `head` | `round`, `long`, `square` | the head's shape: a shorter chin and fuller jaw, a longer chin, or a wide jaw set low. Left out, the usual pointed chin |
| `style` | `colour`, `grey`, `manga-bw`, `noir`, `ukiyo-e`, `cyberpunk` | the figure's strip style, over its panel's and the page's: see [Strip styles](#strip-styles). A panel figure's wins over its cast entry's |
| `hand` | 0 to 1 | how far the figure's lines stray from ruled ones, over its panel's and the page's: see [A drawn line](#a-drawn-line). A panel figure's wins over its cast entry's. An AI takes none of the page's or its panel's |
| `fringe`, `skirt`, `blush`, `sweat` | booleans | |
| `glasses` | `true`, `false` or `aviator` | `aviator` draws dark teardrop lenses that hide the eyes, with a brow bar; any other value is an error |
| `hivis` | `true` or `false` (default) | a fluorescent yellow high-visibility vest over the top, with two reflective bands; the sleeves keep the `top` colour |
| `coat` | `long`, `mac`, `suit` | a coat over the clothes: `long` and `mac` to mid-shin, `suit` a jacket to the hip (see [Suits](#suits)). `long` is an overcoat with its collar turned up, open in a V at the neck where the `top` shows, its sleeves in the coat's colour. `mac` is a clear raincoat with its hood down: the clothes show through it. Sitting, the coat ends at the seat, and a posed thigh more than 45 degrees forward counts as sitting, a kneel on one knee included; with both thighs under that, the coat hangs to its full length, so on a figure kneeling on both knees its hem goes below the ground. A `long` coat hides a `skirt`, and can't go over `hivis`, which it would hide. `coat: null` on a panel figure, or on a cast entry that takes its look `from:` a file, takes off the coat it would inherit, colour and all |
| `coat_colour` | hex colour | the coat's, where it isn't its kind's own: taupe `#6E6253` for `long`, a pale blue film `#DCEFF5` for `mac`, navy `#3E4660` for `suit` (`coat_color` is read too) |
| `coat_stripe` | hex colour, or `null` (default) for none | a suit's pinstripes, down the jacket, the sleeves and trousers of the same cloth. Refused without `coat: suit` |
| `tie` | hex colour, or `null` (default) for none | a tie, with `coat: suit` only |
| `eyes` | `open`, `wide`, `happy`, `closed`, `narrow`, `dot`, `sparkle`, `tearful`, `half`, `glint`, `stare`, or a pair `[left, right]` | `stare` is wide open and shows its colour: the white, the whole `iris` and a pupil, where `wide` is a white with a dot. `sparkle` is an open eye with a star for a catchlight; `tearful` an open eye welling up along the lower lid, a drop at its outer corner; `half` half-lidded; `glint` narrowed under a lid sloping down to the nose, a hard point of light on the iris. `dot` is a plain pupil (what every eye becomes past `degrade` 0.45); a pair draws mismatched eyes, left and right as the reader sees them. Any other value is an error, as for `brows`, `mouth`, `gaze` and `marks` |
| `gaze` | `left`, `right`, `up`, `down`, `reader` | where the pupils look, left and right as the reader sees them, whichever way the head turns. `reader` turns them out of the page, against the head's `hyaw`: a head in three-quarter view looks at the reader from the corner of its eyes, and a head facing the reader looks as it does with no gaze. It moves the pupils of `open`, `wide`, `half`, `sparkle` and `tearful` eyes, except that a `half` eye's can't look up past its lid; the others have none to move. Default: ahead |
| `brows` | `neutral`, `up`, `angry`, `worried`, `sly`, or a pair `[left, right]` | `sly` arches the brow over the eye nearer the reader and lowers the other. A pair sets each brow, left and right as the reader sees them: `[up, neutral]` raises one |
| `mouth` | `smile`, `open`, `o`, `flat`, `frown`, `grin`, `gritted`, `wavy`, `pout`, `grawlix`, `leer`, `smirk` | `grin` is wide open with a band of upper teeth; `gritted` clenched teeth; `wavy` a flustered, wobbling line; `pout` small, pursed lips; `grawlix` a black band over the mouth with the symbols comics print for curses; `leer` a thin, wide grin with sharp corners and a sliver of teeth; `smirk` one corner drawn up, on the side the head turns to |
| `marks` | a list of `vein`, `blush-lines`, `shock`, `gloom`, `flush`, or one of them | drawn on or round the head: `vein` an anger mark at the temple nearer the reader, `blush-lines` hatching across the cheeks, `shock` lines radiating round the head, `gloom` vertical lines hanging over the upper face, `flush` the face and ears gone red (a cephalopod reddens all over). Each but `shock` turns with the head, and all fade early as `degrade` rises. Shock lines lie outside the head's outline, so the lint doesn't warn when a balloon or tail covers them |
| `shadow` | `true`, `solid`, `false` (default) | `true`: ink laid over the face from the crown to just below the eyes, which glint through it: the shadow a brim or a frown casts on a sinister face. It fades as the brows do. `solid`: flat black over the side of the figure away from its `light`, as a pulp or noir strip spots its blacks: half the head, hair included, with the eyes showing in the black, half the neck, torso and skirt, and each arm and leg but for a strip along its lit edge. Shoes, ears, hands that aren't [drawn large](#hands-drawn-large) and hair that hangs behind the head or stands out from it (a ponytail, long hair, spikes, curls) stay lit. The cut runs straight down each part as the part is drawn, so a tilted head or a leaning body carries its shadow's edge round with it. `solid` does not fade with `degrade` |
| `light` | `left`, `right` | the side of the page a `shadow: solid` or `line: hatched` figure is lit from. Left out, it is the panel's `light` (for a figure in an inset, the inset's panel's), then the page's, and with none of those the side the head faces, so the face is the lit part. It draws nothing without one of those two |
| `hold` | `[object, hand]` or `[object, hand, turn]`, a list of them, or `null` | objects: `mug`, `tea` (a bigger mug, of tea with milk), `coffee` (a small cup of black coffee), `matcha` (a bowl of it), `glass`, `cigarette`, `rollup` (hand-rolled), `tequeno` (held as a cigar, steaming), `phone`, `keyboard`, `laptop`, `wand`, `magnifier`, `console`, `keys`, `handbag`, `backpack`, `pencil`, `brush` (an ink brush), `ruler`, `balloon` (a blank speech balloon, held up by its tail; it is art, so the lint doesn't read it), `lottery_ticket` (a paper ticket with a coloured stub, too small to read; the `lottery_ticket` prop draws one large with its number). Hands: `A`, `B`, `both` (the object drawn between the two hands; pose the arms to meet it) or `back` (a `backpack` worn on the back, its straps showing from the front). `hold: [[keys, B], [phone, A]]` holds two things. A pencil's or a brush's point slants down the way the figure faces, and a ruler reaches level that way. Cigarettes, tequeños, wands and magnifiers point the way the figure faces; keys, handbags and backpacks hang from the hand in front of the legs, whichever hand holds them. A phone is held upright with its screen lit, in hand `A` or `B` only, one phone per figure. A third value turns the object that many degrees about the hand, from -180 to 180: positive tips its top the way the figure faces, so `[mug, A, 38]` tips a mug forward. Steam and smoke still rise straight up, a drink turned 90° or more shows no steam, and `tea`, `coffee` and `matcha` turned 20° or more spill from the lower edge of the rim. A phone takes no turn, and nor do `keys`, a `handbag` or a `backpack`, which hang straight down. Any other object, hand or turn is an error, and so is a hand that is also in a `pocket` |
| `cutout` | `edge`, `back` | paper-thin profile; flat cardboard back with a stand |
| `pocket` | `A`, `B`, `both` | that hand in a pocket: the arm bends to the hip and the hand is hidden; overrides `armA`/`armB` |
| `pose` | `point`, `wave`, `shrug`, `arms-crossed`, `facepalm`, `hands-on-hips` | sets the arms and hands at once, picking the near or far arm from `yaw`: see [Poses](#poses) |
| `legs` | `sit`, `floor`, `crouch`, `cross-legged`, `lotus` | poses both legs at once, apart from `pose`, so a figure can sit and wave: see [Leg poses](#leg-poses) |
| `hands`, `handA`, `handB` | `open`, `point`, `fist`, `hold`, `thumbs-up`, `frame`, `throw`, `grasp`, `round` | the shape of both hands, or of one. `handA` or `handB` wins over `hands`. Unset, a hand that holds something takes `hold` and any other `open`. Each shape turns along the forearm with its thumb on the side it should be, pointing the way the figure faces, or in towards the body when the figure faces the reader. A `thumbs-up` points up whatever the forearm's angle, its knuckles the way the figure faces, or, when it faces the reader, outwards on its own shoulder's side. `frame` is half a viewfinder, seen palm out: the index finger along the forearm and the thumb out at a right angle on the other side, so a hand with its forearm up at the bottom left and one pointing left at the top right make the two corners. `throw` has its fingers spread, as a hand that has just let go; `grasp` is seen from the side, its fingers curled over towards the thumb round a gap, where a prop drawn over it is held (see [Hands drawn large](#hands-drawn-large)). `round` is a plain circle, the hand every figure had before 0.7.0. A hand in a `pocket` draws no shape, so `handA` or `handB` on it is an error; `hands` still sets the other. `degrade` softens a shape back towards the circle |
| `line` | `clean` (default), `wobbly`, `ligne-claire`, `hatched` | `wobbly` draws the figure in hand-made line: strokes displaced by low-frequency noise and stroke widths varied. `ligne-claire` draws it as a clear-line album does: every ink line one fine width, flat colour with no blush, no `blush-lines` and no darker far arm, and dot eyes unless the figure, its cast entry or its mood sets `eyes` (`eyes: open`, or `null`, for the open eye). A held object's lines take the figure's width; `shadow: solid` still falls across it. `hatched` shades the figure in pen strokes on the side away from its `light` (the side the head faces, unless `light` says): strokes at 45°, ending raggedly towards the light, with a second set crossing them where the shadow is deepest; limbs are hatched across and keep an edge of colour towards the light. A cephalopod's mantle is hatched, not its arms. It needs no `shadow`; with `shadow: solid` the deep part is flat black, with no crossing set, and the hatching is its edge. The strokes come from `seed`, and keep the line's width on the page at any zoom, though they sit closer together as the camera pulls back. At an `s` above 1 they keep both their width and their spacing, up to `s: 8`, past which they spread with the figure. Shoes, hair that hangs behind the head (a ponytail, long hair) and hands that aren't [drawn large](#hands-drawn-large) aren't shaded, though the hair on the head is. A hatched figure adds about 7 KB to the page, more at a larger `s`, and twice that with `double`, which draws it twice. Any other value is refused; `null` is the default, `clean` |
| `outline` | `wavering`, or `null` (default) for a steady line | `wavering` makes the whole figure ripple sideways, band by band, as through heat haze, a few times a second for 4.2 s; a PNG shows the first ripple. It goes with `line: wobbly`. In a layer with `opacity` it draws a ghost |
| `dissolve` | `true`, or `{amount, towards}`; `false` or `null` (default) for none | the figure breaks into dots sampled along its edges, in its own colours, that drift away `towards` (`up`, the default, `down`, `left`, `right`, or screen degrees: 0 down, 90 right, 180 up), each turned a little and at its own speed, while the figure fades. `amount`, from 0 up to 1 (default 0.3), is how far the still has gone, and what a PNG shows; in a browser it runs on to nothing in 4 s and stays gone until the panel is clicked. `seed` sets which dots and how they go |
| `double` | `true`, or `{rise, colour}`; `false` or `null` (default) for none | a see-through, wavering copy of the figure rises out of its body, `rise` above it (default 70), drawn behind it, its colours taken most of the way to `colour` (default `#8FD3F4`), with glints of the same colour on its edges. In a browser it rises 12 further over 4 s while the glints flicker |
| `seed` | integer | which stroke-width variation a `wobbly` figure gets: change it between panels and the line weights re-vary. The wobble of the line itself comes from one filter shared by the page, so the same pose wobbles the same way in every panel. Also sets which way a `degrade`d figure drifts |
| `degrade` | 0 to 1 | a copy of a copy. The head grows and drifts, brows, nose, eyes and mouth fade in turn, spikes and bangs shrink back, limbs fall to rest, line weights even out, and the silhouette is smoothed into a blob. 0 draws the figure unchanged. Keep `seed` fixed across panels so the drift accumulates one way |
| `thinking` | `true`, `false`, or a mapping of the ring's keys | a ring of dots round the head, as a loading spinner rings an AI's mark: see [Thinking](#thinking). A mood may set it |
| `emit` | a kind, a mapping of its keys, or a list of them | what the figure gives off, drawn round its head: see [Emanations](#emanations). A mood may set it |

### Hands drawn large

A hand shows more once it is drawn at twice its own size or larger on the page: the figure's `s` times the camera's zoom. Below that, details this fine would clog.

- `open` has fingers, where a smaller one is a single outline with a thumb.
- `open` and `throw` show knuckles on the back of the hand and creases on the palm, and `grasp` shows its other three fingers behind the index.
- Every shape takes the figure's shading, from `line: hatched` or `shadow: solid`.

On a figure that faces the reader or has its back to them, a `throw` hand turns its palm the way the figure faces. So does an `open` hand raised above the elbow, once it has fingers.

A cardboard `cutout: back` keeps its plain hands at any size.

### Suits

`coat: suit` is a jacket to the hip and trousers of the same cloth. From the front it is open in a V over a shirt; from behind, the shirt's collar shows above the jacket's, over a seam and a vent.

```yaml
cast:
  banker: {coat: suit, coat_colour: "#2D3340", coat_stripe: "#8C94AE", top: "#EDE8DA", tie: "#7A2E2E"}
```

- `top` is the shirt: its collar, the V at the chest and a cuff at each wrist.
- `coat_colour` is the cloth, the trousers' too unless `bottom` gives them another colour. Trousers in another colour have no stripes. A cast file that sets `bottom` keeps it, so set `bottom: null` to wear the whole suit.
- `coat_stripe` follows each sleeve and leg as it bends, and closes up towards the sides of the body. A thigh pointing at the reader has none.
- `tie: null`, the default, leaves the shirt's collar bare.
- With `skirt: true` it is a jacket over a skirt of the same cloth, with no stripes on the skirt.
- Sitting, the jacket ends at the seat.
- It can't go over `hivis`, which it would hide. Another `coat`, or `coat: null`, in a panel takes the stripes and the tie off with it.

### Moods

A mood is a named face: `mood: angry` sets the eyes, brows and mouth together. Six come with every character: `neutral` (sets nothing), `happy`, `surprised`, `angry`, `worried` and `embarrassed`. Every character can also take `cursing` (narrowed eyes, angry brows, a `grawlix` mouth and `marks: [flush]`) and four temperaments, which character sheets don't draw: `sinister` (`glint` eyes, `sly` brows, a `leer` and `shadow`), `smug` (`half` eyes, `sly` brows, a `smirk`), `menacing` (`glint` eyes, `angry` brows, `gritted` teeth and `shadow`) and `saintly` (closed eyes, raised brows, a smile and `emit: peace`). A cast entry or cast file adds its own with `moods:`, or overrides one of these whole:

```yaml
# cast/nuria.yaml
moods:
  unimpressed: {eyes: narrow, mouth: flat}
```

```yaml
figures:
  - {who: nuria, hyaw: -40, mood: unimpressed}   # mood: on a figure, or on a cast entry
```

A figure's keys resolve in three layers, each over the one before: its cast entry's, its mood's, then the panel's own. So `{who: nuria, mood: unimpressed, mouth: frown}` frowns. A mood sets only `eyes`, `brows`, `mouth`, `gaze`, `blush`, `sweat`, `marks`, `tilt`, `pitch`, `lean`, `hyaw`, `thinking`, `emit` and `shadow`; any other key in a mood is an error, as is a mood the figure doesn't have, and the error names those it has. A spec's cast entry with `moods:` adds to its cast file's moods, and a figure's `moods:` adds to its cast entry's; a mood of the same name replaces the earlier one whole. A cephalopod's head doesn't turn, lean or nod, so its moods can't set `hyaw`, `lean` or `pitch`. An AI takes only the four temperaments as a `mood` (see [AI cast members](#ai-cast-members)), and `moods` on one is an error.

### Poses

A pose is named arms: `pose: wave` sets `armA`, `armB`, `handA`, `handB` and `pocket` together, choosing the arm by the figure's `yaw` so that a raised hand never crosses the face.

| Pose | What it draws |
|---|---|
| `point` | the near arm held straight out the way the figure faces, its hand pointing |
| `wave` | the far hand raised beside the head |
| `shrug` | both forearms held out to the sides, palms open |
| `arms-crossed` | each forearm across the body, hands in fists; side on, both forearms forward |
| `facepalm` | the near hand over the face |
| `hands-on-hips` | both hands on the hips (`pocket: both`), so the figure can't hold anything |

The near arm is `A` facing right (yaw above 0) and `B` facing left. Facing the reader, and within a few degrees of it, the near arm is `B`, on the reader's right, so `point` points right and `wave` raises the hand on the reader's left. A cardboard cutout is posed at the yaw it is drawn at: facing the reader for `cutout: back`, side on for `edge`.

```yaml
figures:
  - {who: ren, yaw: 40, pose: wave}
  - {who: lucia, yaw: -50, pose: point, armA: [20, 10]}   # armA, given beside the pose, wins
```

A pose goes over its cast entry's `armA`, `armB`, `handA`, `handB` and `pocket`, and those keys given beside it (in the same cast entry or panel figure) win over the pose, as do the panel figure's. So a panel's `pose:` replaces a cast entry's `armA` or `pocket`, while a cast entry's `pose:` keeps the cast entry's own. A pose leaves a hand's shape alone where `hands` is set anywhere (`hands: round` stays round), where the hand is in a pocket, and where it holds something, which keeps the `hold` shape: `pose: point` with a phone in the near hand holds the phone out. An unknown pose is an error naming the six, and a pose on an AI or a cephalopod is an error. This `pose` is a single name; a sheet's `card: {pose: {...}}` is different, a mapping of the card figure's keys.

### Leg poses

A leg given as `[upper, bend]` is drawn in screen angles, as an arm is, which can sit a figure side on but can't bring a thigh towards the reader. A leg given as a mapping is posed in the body and turns with `yaw`, so a figure can sit, crouch or sit cross-legged facing the reader:

| Key | Degrees | What it does |
|---|---|---|
| `forward` | -45 to 140 | swings the thigh forward, the way the figure faces: 0 hangs straight, 90 is level, as sitting, and below 0 swings it back |
| `knee` | 0 to 160 | bends the knee, folding the shin back from the thigh's line |
| `out` | -20 to 80 | swings the thigh out to its own side |
| `turn` | -45 to 90 | turns the thigh outwards about its own length, so a bent knee brings its shin across the front, as sitting cross-legged |

Each key defaults to 0 and `null` keeps it, so `legA: {}` stands and `legA: {forward: null, knee: 90}` is `{knee: 90}`; a whole leg can't be `null`. Any other key, or a value that isn't a number in its range, is an error naming it; so is a leg that is neither a mapping nor two numbers. A posed leg is seen from a little above, so a thigh coming at the reader shows as a short lap widening to a round knee. Legs whose knees are nearer the reader than the hips are drawn over the torso and under the hands, so hands rest on a lap. Once a thigh comes forward past 45° the figure sits: its seat shows round under the thigh even at `seat` 0, a skirt becomes the lap, and `ground` rests it on its seat when that is lower than its feet. `ground` goes by how high each foot really is, not where it is drawn: a foot set forward towards the reader is drawn lower than the ground line, as anything nearer is, and a straight leg swung forward lifts its foot above the other foot's level. `degrade` leaves a posed leg as it is, so a copy of a sitter still sits.

`legs:` names a pose for both legs:

| `legs` | Each leg |
|---|---|
| `sit` | `{forward: 90, knee: 90}`: on a chair, feet on the floor |
| `floor` | `{forward: 90, knee: 0}`: on the floor, legs out in front |
| `crouch` | `{forward: 120, knee: 140, out: 15}`: on the feet, knees up |
| `cross-legged` | `{forward: 80, out: 45, turn: 65, knee: 150}`: shins crossed in front, the lap filled between the thighs |
| `lotus` | `{forward: 95, out: 55, turn: 90, knee: 160}`: knees wide and level, feet in the lap |

```yaml
under:
  - {type: chair, x: 310, facing: front}
figures:
  - {who: ren, x: 310, ground: 425, legs: sit, pose: wave}   # on the chair, waving
  - {who: lucia, yaw: 30, legs: cross-legged, legB: {forward: 80, out: 45, turn: 65, knee: 120}}
```

As with `pose`, a `legA` or `legB` given beside `legs` (in the same cast entry or panel figure) wins, as does the panel figure's, and a panel's `legs` replaces a cast entry's legs. An unknown name is an error naming the five, and `legs` on an AI or a cephalopod is an error. Sitting facing the reader with the legs out (`floor`) reads least well, as short legs with round knees; turn the figure. The `chair` prop's default seat takes a `sit` figure at `s` 1 on `ground: 425` with its hips at the chair's `x`.

### Thinking

`thinking: true` rings a person's head with dots, a loading spinner seen in the round. The ring lies in a near-horizontal plane across the head at the forehead, seen a little from above, and turns and tips with the head: yaw sets where each dot sits, a nod tips the ring's front down. Dots behind the head are drawn behind it, dots in front over the fringe. A cephalopod takes it too, the ring round the middle of its mantle.

```yaml
- {who: tom, thinking: true}
- {who: tom, thinking: {style: orbit, colour: "#D97757", period: 1, turns: 4}}
```

| Key | Values | Default |
|---|---|---|
| `style` | `fade`: still dots with a fade running round them, as a web page's spinner; `orbit`: dots chasing each other round the ring, bunching as they slow and spreading as they speed up; `stars`: small asterisks swelling in turn, as a terminal's spinner | `fade` |
| `colour` | a hex colour | `#2E9E5B` |
| `size` | the dots' radius in px, 0.5 to 20 | 4.5 |
| `period` | seconds for one turn, 0.2 to 5 | 1.2 |
| `turns` | how many turns a browser runs, a whole number from 1 to 25 | 3 |
| `dots` | a whole number from 3 to 24 | 8 for `fade`, 5 for `orbit`, 6 for `stars` |
| `radius` | the ring's radius in head radii, 1.1 to 4 (for a cephalopod, half its mantle's width) | 1.7 |
| `slope` | degrees we see the ring from above, -60 (from below) to 60 | 18 |
| `height` | the ring's height above the head's centre, in head radii, -1 to 1.5 | 1 (the forehead) |
| `move` | `true` for all, or a list of `eyes`, `tap` and `tilt`: the thinker moves while the ring turns (see below) | none |

A key given as `null` keeps its default. The motion is an SVG animation, with no script: `period` × `turns` must stay within 5 s, as WCAG 2.2.2 asks of motion that can't be paused. A PNG shows the first frame, which is the still the page shows once the motion stops. Clicking a panel that moves runs its motion again from the start, so a reader who scrolls to a strip after its 5 s can still see it; a panel with no motion doesn't respond. A screen's portrait of a person draws no ring.

`move` sets the thinker moving on the ring's clock, and the motion ends when the ring's does:

- `eyes`: the eyes look up, then aside (the way the head faces), then back, once over the whole run. Eyes drawn without an iris or a pupil (`closed`, `happy`, `narrow`, `dot`) stay as they are.
- `tilt`: the head tips 6° towards the side it faces and back, once over the whole run; a cephalopod's mantle rocks on its arms.
- `tap`: the near arm turns 5° at the shoulder, the way that lifts the hand, and back, once a turn, so a hand on a desk or at the chin taps it. If the near hand holds something, is in a pocket, or is by the face (where a tap would cross it), the far arm taps instead, and if that one is busy too, nothing taps. A cephalopod taps the tip of its nearest arm that holds nothing.

The still is the pose as written: a PNG of a figure with `move` is the PNG without it.

```yaml
- {who: lucia, armA: [15, 115], thinking: {style: orbit, move: [eyes, tilt]}}
- {who: octavia, thinking: {style: stars, move: true}}
```

### Emanations

`emit` draws what a figure gives off round its head: a person's head, a cephalopod's mantle or an AI's mark. It scales with the figure, turns to the side the head faces where a kind drifts, and on a person fades as `degrade` rises, as the marks do. Emanations are still: they draw no animation. The lettering lint doesn't read them, so check by eye that no balloon or tail covers a cloud or a heart.

```yaml
- {who: tom, emit: gloom}
- {who: lucia, emit: [love, peace]}
- {who: claudia, emit: {kind: love, colour: "#D97757", size: 1.4}}
```

| Kind | Draws | Colour |
|---|---|---|
| `gloom` | a raincloud over the head, ragged rain falling from it: onto the hair over the head, to the eyes beside it. `marks: [gloom]` is something else, lines shading the upper face; the two combine | `#2E2A4A` |
| `love` | five hearts of two sizes floating round the top of the head, drifting to the side it faces | `#E0457B` |
| `peace` | a soft glowing ring behind the head and the tops of the shoulders, over a faint wash | `#F2C94C` |
| `anger` | a boiling scribble over the head, a little to the side it faces, and a puff of steam at each temple. The `vein` mark stays a mark | `#D23A2E` |
| `sparkle` | sparkles and small flowers scattered behind the head and the tops of the shoulders, a romance comic's backdrop, pale in the colour given | `#E879AE` |
| `sleep` | three Zs rising and growing from the temple on the side the head faces | `#4A5FA8` |
| `music` | notes rising from the side of the mouth along a dashed path. `tune: sweet` (default) draws round quavers on a smooth curve, `tune: sour` crooked notes on a jagged line | `#33335C` |

A mapping takes `kind`, `colour` (a hex colour), `size` (0.5 to 2, default 1: how big the glyphs are and, for `peace`, how far the glow reaches) and, for `music` only, `tune`. `null` keeps a key's default. A list may name each kind once; `sleep` and `music` share the side the head faces, the Zs above the notes.

### How a cast member speaks

Any cast entry, a person, an AI or a cephalopod, can say which languages it speaks and how its balloons look by default. These keys belong in a cast file, so each character carries them into every strip:

```yaml
speaks: [ca, es, en]             # or one code: speaks: es
balloon: {kind: chat, size: 12}  # defaults for every balloon with this speaker
```

| key | values | notes |
|---|---|---|
| `speaks` | a language code or a list of them: `en`, `es`, `ca`, `hi`, `fr`, `de`, `it`, `pt`, `ja` | the lint warns about a line its speaker doesn't speak ([lettering](lettering.md#lint)). Any other code, or an empty list, is an error |
| `balloon` | `{kind, size, shape}` | the `kind`, `size` and `shape` a balloon with this `speaker` takes when it doesn't set its own; `shape` skips a burst, thought or chat balloon. Any other key is an error |

A balloon whose `speaker` is a figure's `id` takes the defaults of that figure's cast entry.

### AI cast members

A cast entry with `kind: ai` is an AI assistant, drawn as a small mark on a device's screen or floating in the ether instead of as a body. Its balloons' tails aim at the mark.

```yaml
cast:
  claudia: {from: claudia}   # cast/claudia.yaml sets kind: ai and mark
panels:
  - figures: [{who: claudia, device: laptop, x: 310, y: 318, state: answering}]
```

| key | values | notes |
|---|---|---|
| `kind` | `ai` | leave it out for a person; `cephalopod` is below; any other value is an error |
| `mark` | colour | the mark's colour |
| `lashes` | `true`, `false` (default) | two lashes at each eye's outer corner |
| `bow` | `true`, `false` (default) | a bow at the mark's top right |
| `corner` | 0 to 15 (default 9) | the corner radius of the mark, 30 px across: 0 is square, 15 round |
| `device` | `phone`, `tablet`, `laptop`, `monitor`, `ether` (default) | a device stands on the surface at `y`; in the ether, `y` is the mark's centre, ringed by faint circles |
| `emit` | as for a person | drawn round the mark, in proportion to it: see [Emanations](#emanations). Claudia never shows a blunder, so her strips give her no `gloom`, `anger` or `sleep` |
| `eyes` | `round` (default), `narrow`, `glint`, `closed` | `narrow`: slits sloping down to the middle; `glint`: the slits with a point of light off the outer corner; `closed`: calm arcs |
| `mouth` | `null` (default), `grin`, `smirk` | `null` keeps the state's mouth; `grin` is a crescent of sharp teeth, `smirk` one corner up |
| `mood` | `sinister`, `smug`, `menacing`, `saintly` | the temperaments as the mark shows them: `sinister` glinting eyes and a smirk, `smug` closed eyes and a smirk, `menacing` slits and a grin, `saintly` closed eyes and `emit: peace`. The cast entry's keys, then the mood's, then the panel's, as for a person. None of them is a state, and none marks a mistake |
| `state` | `idle` (default), `thinking`, `answering`, `confident` | the mark's face. `thinking` adds a spinner: a ring of dots fading round the mark, which browsers also turn with an SVG animation (a PNG shows it still). There is no state for a mistake: an AI's blunders look like its answers |
| `x`, `y`, `s` | numbers | position and scale, as for a person |

A person holding a phone can show an AI on it: `hold: [phone, A], screen: claudia` draws the AI's mark on the phone's screen. A balloon with `speaker: claudia` in a panel where Claudia isn't drawn aims its tail at that phone.

### Cephalopod cast members

A cast entry with `kind: cephalopod` is an octopus, a squid or a cuttlefish: a mantle carrying a person's eyes, brows and mouth, above eight arms, and for a squid or a cuttlefish two longer tentacles with clubs at their ends. Each arm is a curve that bends towards its tip. Its balloons' tails aim at the mouth on the mantle.

```yaml
cast:
  olga: {kind: cephalopod, species: octopus, x: 310, ground: 425}
panels:
  - figures: [{who: olga, yaw: 30, arms: {4: [-70, 30], 5: [70, -30]}, hold: [[mug, 4], [keyboard, 5]]}]
```

| key | values | notes |
|---|---|---|
| `kind` | `cephalopod` | |
| `species` | `octopus` (default), `squid`, `cuttlefish` | an octopus has a round bulb and eight long arms; a squid a tall mantle with fins at the top, eight short arms and two long tentacles; a cuttlefish a broad striped mantle in a frilled fin, eight short arms and two tentacles |
| `x`, `y`, `s` | numbers | (x, y) is where the arms meet the mantle; scale |
| `ground` | number | place the lowest point of any arm on this scene y, whatever `s` is; overrides `y` |
| `yaw` | degrees | as for a person: the face slides round the mantle and the arms turn with it, and from behind there is no face |
| `tilt` | degrees | the mantle's roll about where the arms meet it; the arms stay put |
| `arms` | `{n: [angle, curl]}` or `{n: [angle, curl, length]}` | poses arm `n`. Arms 1 to 8 run round the base: facing the reader, 1 is at the back on the reader's left, 4 and 5 are the front pair, 8 is at the back on the right. A squid's or cuttlefish's tentacles are 9 and 10, between arms 3 and 4 and between 5 and 6. `angle` is the screen direction the arm leaves the mantle in (0 down, 90 right, 180 up), `curl` how far it turns by the tip (positive turns it from down towards right), `length` scales it from 0.3 to 2. Arms left out fan out like a skirt, their tips curling outwards. Arms behind the mantle are drawn behind it, shaded; those in front are drawn over it, with suckers |
| `hold` | `[object, n]` or `[object, n, turn]`, or a list of them | any object a person can hold, at the tip of arm `n`, one per arm, and turned as a person turns it, except that a positive turn tips the object's top away from the mantle, towards whichever side the arm's tip is on. A phone may go in any arm, but shows no AI: `screen:` on a cephalopod is an error |
| `skin`, `iris` | colour | default per species: an orange-red octopus, a pale pink squid, a sandy cuttlefish; amber eyes |
| `eyes`, `brows`, `mouth`, `gaze`, `marks`, `shadow`, `light`, `blush`, `glasses`, `sweat`, `thinking`, `emit`, `mood`, `moods` | as for a person | drawn larger, on the mantle; there is no nose. `blush` is off unless set, where a person's is on. `shock` lines radiate round the whole mantle, fins and frill included, and `vein` and `gloom` narrow to fit it. `emit` is drawn round the whole mantle |
| `line`, `outline`, `dissolve`, `double`, `seed` | as for a person | `seed` also places the blots of a `pattern` |
| `pattern`, `pattern_opacity` | `rorschach`; a number above 0 and at most 1 (default 0.3) | faint inkblots on the mantle, mirrored about its middle, under the face and inside its outline; a new `seed` re-forms them. Generated, never copied from a test plate |
| `pattern_colours` | a list of hex colours | each mirrored pair of blots takes one, picked by `seed`, so a cephalopod can take on its background's colours; left out, the blots are a darker shade of the skin. The colours never move the blots |

A person's keys that mean nothing to a cephalopod (`hyaw`, `armA`, `pocket`, `degrade`, `beard`, `freckles`, `brow_size`, ...) are errors, as are an arm numbered past 8 (10 for a squid or a cuttlefish), an arm posed twice and a hand given as a letter.

### Character sheets and `card:`

`comicspec sheet` renders a character sheet for each cast file it's given: a card with the character in a typical pose, their name and a line about them; the figure turned through yaw -90, -45, 0, 45, 90 and 180; and a face for each of its [moods](#moods), in rows of six: the cast file's own first, then neutral, happy, surprised, angry, worried and embarrassed.

```bash
.venv/bin/comicspec sheet cast/*.yaml -o out/sheets/
.venv/bin/comicspec sheet private/cast/my-character.yaml -o private/out/sheets/
```

An AI cast member (`kind: ai`) gets a sheet of its own: the card, its mark in each `state` in the ether, and the mark on each `device`. Its `card.pose` takes `device`, `state`, `x` and `y` (default: a laptop standing on y 425).

A cephalopod (`kind: cephalopod`) gets the same three rows as a person: the card, the cephalopod turned through the six angles, and its moods' faces on its mantle. Its `card.pose` takes the cephalopod's keys (default: yaw 30, standing on y 425 or the cast file's own `ground`), and each panel is framed to hold its mantle and every arm.

A cast file can say how its card looks with an optional `card:` block. Strips that pull the file in with `from:` ignore it.

```yaml
card:
  name: Lucía                     # default: the file name, capitalised
  blurb: Speaks Spanish.          # one line under the name
  pose: {yaw: 55, armA: [70, 60], hold: [phone, A], eyes: happy}   # figure keys; default yaw: 30
  background: {type: cafe}        # default: plain paper
  over: [{type: table, x: 310}]   # props, as in a panel's `under` and `over`
```

The figure stands at x 310 on the ground at y 425 (or the cast file's own `ground`). Cameras are set from its scale `s`, so a child drawn at `s: 0.72` fills its panels as an adult does. A `card` key other than these is an error.

## panels

```yaml
- camera: [312, 248, 1.5]          # scene point at the panel centre, zoom; or {frame: [lucia]}, see Camera framing
  background: {type: cafe, hour: 4, minute: 10}   # or a name, or `none`
  under: [ {type: focus, cx: 250, cy: 230} ]      # props drawn behind figures
  # font: comic                                    # this panel's balloons in Comic Neue
  # style: grey                                    # this panel's strip style
  # light: right                                   # the side this panel's `shadow: solid` or `line: hatched` figures are lit from, over the page's. It also darkens a `noir` room: see Strip styles
  # low_key: false                                 # keep this panel's `noir` room light, over the page's: see Strip styles
  # line: ligne-claire                             # the line this panel's figures and scenery are drawn in: see Strip styles
  # hand: .5                                       # how far its lines stray from ruled ones, over the page's: see A drawn line
  # inset: {at: top-right, w: .3, h: .4, camera: [310, 230, .5], over: [{type: watch}]}   # see Insets
  figures:
    - {who: lucia, top: "#3C6FB0", eyes: happy}   # `id:` if the same cast member appears twice
  over:  [ {type: table, x: 310} ]               # props drawn in front
  balloons:
    - text: "Muy bonita...pero nada encajaba."
      at: [0.34, 0.17]       # balloon centre as fractions of the panel's bounding box
      width: 170             # wrap width in px; a newline ("\n" in a double-quoted string) forces a break
      speaker: lucia         # tail aims at this figure's mouth
      # tail_to: [x, y]      # or aim at a scene point; a balloon with both speaker and tail_to is an error
      # offpanel: [0, 0.5]   # or run the tail to the border with a squink
      kind: normal           # normal | small | burst | dashed | thought | chat (screen text: sentence case, a sans, a rounded rectangle; no tail without a speaker)
      # shape: rounded       # oval (default) | rounded: speech in a rounded rectangle (normal, small and dashed only)
      size: 14             # the lettering's size, from 1 to 1000
      # italic: true         # letter the whole balloon in italics (default false)
      # font: comic          # this balloon only
      # lang: en             # the line's language, when the lint's guess is wrong
  captions:
    - {text: "Entre viñetas.", at: top-left, width: 150, fill: "#fff", italic: true}
```

The camera's zoom scales the drawing but not its ink: an ink line is as wide on the page in a close-up as in a wide shot. Ink is a stroke in the ink colour, or in a figure's own `lc` (degraded, too). A limb keeps its thickness, and only its outline thins. Strokes in other colours zoom with the drawing, as fills do, and so does a shape stroked in its own colour, such as ink-coloured hair. The one exception is the band of skin under a brow drawn over a fringe, which thins with the brow. A person's, a cephalopod's or an AI's own `s` above 1 works the same way, so a figure in the foreground is inked as finely as the rest of the page. At an `s` below 1 the ink shrinks with the figure, since at its full width it would clog a small one. A camera's three values must be finite numbers, with a zoom above 0.

`comicspec render` warns on stderr about a balloon whose tail ends on a head, stops within 8 px of one or crosses another balloon, or that touches or runs over its panel's border; see [the lint](lettering.md#lint).

A balloon's `kind` is one of the six above; `null` reads as `normal`, and any other value is an error naming the balloon. Its `size`, a cast entry's `balloon:` default included, is a number from 1 to 1000, as a caption's and a mobile override's are; anything else is an error naming it.

`kind: thought` draws a cloud, and for a tail a trail of shrinking circles towards the thinker's head: three, or up to six on a long trail, the last stopping short of the head as a tail does. A thought balloon can't take `offpanel`. `italic: true` letters a balloon of any kind in italics, for a thought, a whisper, a transmitted voice or a non-word; `*word*` inside it stays emphasised, and `null` letters it upright. Kalam has no italic of its own, so its italic is the upright slanted by the browser or `rsvg-convert`, a slant that hardly shows on a hand that already leans.

`shape: rounded` draws a speech balloon as a rounded rectangle round its lines, in place of an oval (`shape: oval`, the default; `null` is an oval too). The lines break as they would in an oval, `width: auto` included, but the box needs less room round them: the same text takes less width and height, so a long line fits a narrow panel or the space above a head. Its corners are rounded to a radius of the lettering's size, and no more than half the box's height, so a balloon of one line can become a pill. The tail is an oval's, aimed and stopped short of the head the same way, and leaves from the straight part of the edge that faces the speaker, clear of the corners; a side too short for it gives the tail to the top or bottom edge. It works with `kind: normal`, `small` (smaller lettering, a roomier box) and `dashed`, and with `offpanel`, `italic` and `font`. A `burst`, a `thought` or a `chat` balloon draws its own shape, so `shape: rounded` on one is an error naming the balloon, and so is any value but `oval` or `rounded`. A cast entry's `balloon:` defaults may set it, `null` included, and the default reaches that speaker's `normal`, `small` and `dashed` balloons only: the speaker still shouts in a burst, thinks in a cloud and types in chat. A mobile panel's `balloons:` overrides may not set it. The lint reads the rounded outline, corners included.

`*word*` in a balloon is emphasis. In Comic Neue (`font: comic`) and in a chat balloon it is bold italic. In Kalam, which has no italic and is already bold, it is lettered a size larger, 1.25 times the balloon's lettering, and reads the same in a browser and in a PNG. In a balloon its lines break where they would without the asterisks. The larger words are measured at their size when the outline is drawn, so emphasis can widen a balloon, but never past the width a count of the line's characters gives (see the next paragraph). A line is counted wider than Kalam's letters take, and that slack holds a line that is all emphasis: on the committed strips the tightest emphasised line keeps 5 px of paper inside its outline. If a line that is mostly emphasis sets tight, widen the balloon.

A balloon's or caption's text wraps at spaces to fit `width`. A newline in the text, written `\n` inside double quotes (`"...Wow.\n¡La hostia!"`), forces a line break there, and each part wraps on its own. A balloon's lines break by a count of characters, each taken as 0.64 of the lettering's size, so `width` is the most a line is counted as, not its width in ink. Its outline is then drawn round the widest line as measured from the font's own letter widths: a line of narrow letters (`ILL...I'LL LIE STILL.`) gets a narrower balloon than a line of wide ones with as many characters, and no line gets a wider balloon than its count gives. A `kind: chat` balloon and a caption go by the count alone.

`width: auto` on a balloon sets its lines for you: of the widths from 0.2 to 0.7 of the panel's width (at least 60 px, at most 220), it takes the one that leaves no word alone on a line, then gives the fewest lines, then the least difference between the longest and the shortest, and within that width it shares the words between the lines as evenly as the font's letters measure them. A forced `\n` is kept, and each part between breaks is balanced on its own. It still breaks by the character count, so no line passes what `width` of that many px would allow. A balloon with no `width` is wrapped at 150 as before, and so is one with a number. `auto` works on `thought` balloons and in a mobile panel's `balloons:` overrides, and is refused, naming the balloon, on `kind: chat`, whose width is a share of the screen. `width` is a number above 0 or `auto`; anything else is an error naming the balloon. The lint warns of a balloon of three lines or more at a number of px whose last line is one word: `width: auto` is the usual fix, and widths that clear it are a few px either way.

`at` for captions is a corner (`top-left`, `top-right`, `bottom-left`, `bottom-right`, `top-center`, …) or `[fx, fy]`.

Caption keys: `text`, `at`, `width` (px, or a fraction of the panel's width when 1 or less), `height` (the box's maximum height, px or a fraction of the panel's height; the box hugs shorter text, and text that won't fit is an error), `fit: true` (shrink the text until it fits `height`, down to size 5), `size` (default 12.5, from 1 to 1000), `fill`, `italic` (default true), `font` (`fraunces`, typeset, the default; or `kalam` or `comic`, the balloons' hand, as a narrator's captions were lettered in the comics of the 1940s and 50s). `*word*` in a caption is emphasised as in a balloon of its font, bold italic in `fraunces` and `comic` and a size larger in `kalam` (where each emphasised character counts as 1.25 when the lines are broken, since a box has no room to spare at its sides), and `*several words*` stays emphasised when a line breaks inside it. A `width` or `height` that isn't a finite number above 0 is an error naming the caption; `height: null` is no height.

```yaml
captions:
  - {text: "A woman on a beach at sunset...", at: top-left, width: .85, height: .97, fit: true, size: 40, italic: false}
```

### Camera framing

`camera: {frame: …}` works the camera out from the figures it names, in place of `[x, y, zoom]`: it fits their boxes in the panel and centres them, so the panel follows them when they move or the panel changes shape. A list camera is still drawn exactly as written.

```yaml
- camera: {frame: [lucia, tom]}                  # both, head to foot
- camera: {frame: tom, shot: medium, margin: 0}  # tom from the hips up, to the panel's sides
```

| Key | Takes | Does |
|---|---|---|
| `frame` | a name, or a list of them | the figures to frame: a figure's `id`, or a cast name, which takes every figure of that cast member in the panel. A name the panel doesn't draw is an error |
| `shot` | `close`, `medium` or `wide` (default) | how much of each figure: `wide` from the top of the hair to the shoes, `medium` down to the hips, with any hand above them, `close` the head and shoulders. A cephalopod's `close` is its mantle and `medium` its mantle and the arms half way down; an AI's device is framed whole in any shot |
| `margin` | a number from 0 up to 0.5; default 0.1 | the space kept clear at each side, as a fraction of the panel's width or height |
| `headroom` | a number from 0 up to 0.8; default 0.25 in a panel with balloons or captions, else 0 | the space kept clear above the figures for lettering, as a fraction of the panel's height |
| `zoom` | a number above 0 | replaces the fitted zoom, keeping the framed centre |

A figure's box counts its hair, hands and shoes, and reaches up over a `double`; what it holds and what it gives off (`emit`, `thinking`) aren't counted, nor how far a layer's `parallax` moves it. An inset's camera frames the inset's own figures. `null` on any key but `frame` keeps its default.

### Layers

A panel draws four layers of its own, from its keys: `background` at z 0, `under` at 10, `figures` at 20 and `over` at 30. `layers:` adds named layers, each with a `z` and a list of `items`, drawn in z order among them. Layers declared on the page draw in every panel; a panel can patch one of them or add a layer of its own.

```yaml
page:
  layers:
    set:  {z: 5,  items: [{type: hook, id: hook, x1: 510, x2: 590, y: 150}, {type: stall, x1: 370, x2: 660}]}
    pulpo: {z: 15, items: [{who: pulpo, x: 550, y: 207, s: .38, eyes: half}]}
panels:
  - camera: [415, 285, 1]
    figures: [{who: valeria}]               # z 20, so Valeria draws over the octopus
    layers:
      pulpo: {items: {pulpo: {eyes: closed, mouth: wavy}}}   # patch the octopus by its id
  - camera: [445, 205, 3]
    layers:
      set:   {items: {hook: null}}          # no hook in this panel
      pulpo: {items: []}                     # nor the octopus
      sign:  {z: 35, items: [{type: sign, x: 445, y: 215, lines: [CERRADO]}]}   # this panel only
```

- **Items.** A figure (it has `who`), a background or a prop (its `type` names one). An item takes an `id` for a panel to patch it by; a figure's `id` defaults to its `who`. An `id` in a named layer is used once in its panel, the panel's own figures included; two of a panel's own figures may still share a `who`, as before. A prop in a panel's own `under` or `over` takes no `id`.
- **Patches.** A panel's `layers.<name>` for a page layer can change its `z`, and its `items`: a list replaces them; a mapping of ids changes those items one level deep (a nested mapping such as a cephalopod's `arms` is replaced whole), or removes one given `null`. A patch can't change an item's `type` or `who`. To empty a page layer in one panel, give it `items: []`; `null` in place of the whole layer is refused.
- **Order.** Layers draw in z order; on a tie, a panel's own four first, then the page's layers, then the panel's, each in the order written. Items draw in list order.
- **Names.** Letters, digits, `_` and `-`; `background`, `under`, `figures` and `over` are the panel's own and can't name another layer. `z` is a number, not `.nan`, `.inf`, a bool or text.
- Page layers draw in panels, not in their insets or in screen close-ups, and a screen close-up takes no `layers`.

A layer can also say where it draws and how its items look. These keys go on a page layer, on a panel's own layer, or in a panel's patch of a page layer, except `panels`, which only a page layer takes.

| Key | Value | What it does |
|---|---|---|
| `visible` | `true` (default) or `false` | `false` hides the layer, its figures included, so a balloon can't name one as its speaker. On a page layer it hides it everywhere until a panel's patch says `visible: true`. |
| `panels` | a list of panel numbers, counted from 1 | The panels a page layer draws in; it is hidden in the rest, unless a panel's patch says `visible: true`. A number past the page's last panel is refused. |
| `recolour` | a mapping of hex colours, such as `{"#F2C230": "#5FA8D8"}` | Colours swapped in every item of the layer, as `recolour` on an item (see Props). An item's own `recolour`, or a figure's cast entry's, is added over it, colour by colour. A panel's patch replaces the layer's map whole, and `recolour: {}` lifts it for that panel. |
| `style` | `colour`, `grey`, `manga-bw`, `noir`, `ukiyo-e` or `cyberpunk` | The style the layer's items are drawn in, as a panel's `style` sets it. An item's own `style`, or a figure's cast entry's, still wins. |
| `saturate` | 0 to 1 | One saturate filter over the whole layer: 0 grey, 1 as drawn. |
| `degrade` | 0 to 1 | One degrade filter over the whole layer, as `degrade` on a background: a blur and a wash-out, even over figures, whose own `degrade` draws differently. |
| `opacity` | 0 to 1 | The layer drawn as one see-through group, so its overlapping items don't show through each other. |
| `clip` | `[x, y, w, h]` with `w` and `h` above 0, or a list of three or more `[x, y]` points | Only what falls inside this rectangle or polygon is drawn: a view through a window, a picture on a wall, a phone's screen. In scene coordinates, so it moves and zooms with the camera. `null` in a panel's patch lifts the page layer's clip. |
| `blend` | `multiply`, `screen`, `overlay`, `darken` or `lighten` | The layer mixes with what is drawn beneath it in its panel: `multiply` for shadow and tint, `screen` for light and glow. It mixes only inside its own panel, never with the page or the gutters. `null` in a panel's patch lifts it. |
| `parallax` | a number, 0 or more; 1 by default | How far the layer moves with the camera: 1 as the scene does, 0 fixed to the panel, between them a far backdrop that pans more slowly, above 1 a near layer that pans faster. Zoom is the panel's. |
| `anchor` | a scene point `[x, y]` | Where the layer sits as drawn: in a panel whose camera centre is the anchor, a parallax layer is where its items say. By default, the camera centre of the first panel that draws the layer; a panel's own layer anchors on its own camera. `null` means the default, so a panel's patch can drop the page layer's anchor. |

A patch's keys are added to the page layer's, so a panel can turn a page layer grey or fade it without repeating its other keys. A clip goes round the layer's other treatment, so a faded layer is faded inside its clip, and stays with the panel's scene while a parallax layer moves behind it, as a window does. A figure in a parallax layer is drawn where the layer moves it, and a balloon's tail and the lint find it there.

```yaml
page:
  layers:
    dream: {z: 25, panels: [3, 4], opacity: .4, items: [{who: ana, x: 300}, {who: leo, x: 345}]}
panels:
  # ... panels 1 and 2 don't draw it
  - camera: [320, 280, 1]
    layers:
      dream: {saturate: 0}        # panel 3: the ghosts in grey
  - camera: [320, 280, 1.4]
    layers:
      dream: {visible: false}     # panel 4: gone after all
```

### Repeating items across panels

A YAML spec can name an item where it first appears and reuse it in later panels: `&name` names it, `*name` repeats it, and a merge key, `<<: *name`, repeats a mapping with some keys changed. Specs are read with PyYAML's `safe_load`, which handles all three; JSON has no equivalent.

```yaml
panels:
  - camera: [310, 300, 1]
    background: market
    under: &stall                        # name the list
      - {type: stall, x1: 370, x2: 560, top: 330}
    figures:
      - &lucia {who: lucia, x: 250, y: 330, yaw: 30, eyes: happy}
  - camera: [310, 300, 1]
    background: market
    under: *stall                        # the same list again
    figures:
      - {<<: *lucia, eyes: closed}       # Lucía as before, eyes closed
```

- A name must be defined above where it is used, in the same file; a cast file can't use a spec's names.
- A merge key copies the named mapping's keys and lets the keys beside it win, one level deep: a nested mapping such as a cephalopod's `arms` is replaced whole, not merged.
- A list can be repeated whole, but not changed item by item: `*stall` with one item more or less needs the list written out, and `<<:` takes only a mapping.

To draw one object from several props in more than one place, at a different position or scale each time, define it once as a group (next section) rather than repeat each item's `x`, `y` and `s`.

### Groups

A **group** is a named set of props defined once under `page.groups` and placed in a panel as one item. Its items are drawn in the group's own coordinates, so they are written once and moved, scaled and turned together.

```yaml
page:
  groups:
    pip:                                   # a name: letters, digits, _ and -
      items:                               # drawn around (0, 0), the point a placement puts at x, y
        - {type: shape, d: "M-8 0 L-3 -30 M8 0 L3 -30 M0 -30 L0 -64", stroke: "#7A5230", width: 5}
        - {type: shape, d: "M-12 -78 a12 12 0 1 0 24 0 a12 12 0 1 0 -24 0z", fill: "#9A6A3C"}
panels:
  - camera: [310, 236, 1]
    under:
      - {type: group, name: pip, x: 548, y: 376, s: .5}            # small, in a corner
  - camera: [310, 230, 1]
    under:
      - {type: group, name: pip, x: 340, y: 404, s: 1.6, rot: -8}  # close, and tilted
```

A placement is a prop with `type: group`. It goes wherever a prop goes: a panel's `under` or `over`, an inset's, or a layer's `items`.

| Key | Value | What it does |
|---|---|---|
| `name` | one of the page's groups | The group to draw. Required. |
| `x`, `y` | -10000 to 10000; 0 by default | Where the group's (0, 0) goes in the scene. |
| `s` | 0.01 to 100; 1 by default | The group's scale, about its (0, 0). Strokes scale with it, as a `shape`'s own `s` scales its stroke, and so does a panel's `line` (`hatched`, `ligne-claire`) drawn on its items. |
| `rot` | degrees, -1000000 to 1000000; 0 by default | The group's turn about its (0, 0), clockwise. |
| `style` | a strip style | The style the group's items are drawn in, as on any prop; an item's own `style` still wins. |
| `hand` | 0 to 1 | How far the items' lines stray from ruled ones, over the panel's: see [A drawn line](#a-drawn-line). An item's own still wins. |
| `recolour` | a mapping of hex colours | Colours swapped in every item of the group, over its layer's `recolour`; an item's own goes over both. |
| `degrade`, `saturate` | 0 to 1 | One filter over the whole group, as on a background. |

- **Transform.** A placement draws its items as they would draw alone, then moves them as one: scaled by `s`, turned by `rot`, then moved to `x`, `y` (SVG's `translate(x y) rotate(rot) scale(s)`). An item keeps its own `x`, `y` and `s` inside the group, so a shape at `x: 10, s: 2` in a group placed at `x: 300, s: .5` lands at scene x 305, at scale 1.
- **Items.** A group holds props, `shape` and `motion` included, and placements of other groups. It holds no figure and no background. A group that holds itself, directly or through another, is refused, and so is an item with an `id`: give the placement the `id` instead.
- **Layers.** A placement is one item of its layer, so the layer's treatment (`opacity`, `clip`, `parallax` and the rest) applies to it whole. In a named layer it takes an `id`, so a panel's patch can move or hide it: `{items: {pip1: {x: 200}}}`.
- **How much.** A page draws at most 20,000 props through its groups and [scatters](#scatter), each copy counted: one inside another multiplies.
- Every group on the page is checked, whether or not a panel places it. `groups: null` is no groups. Each number is a finite number: not `.nan`, `.inf`, a bool, `null` or text.

### Scatter

A **scatter** repeats one of the page's [groups](#groups) along an arc or inside an outline, from a seed: a handful of thrown coins, leaves on the ground, confetti.

```yaml
page:
  groups:
    coin:
      items:
        - {type: shape, d: "M-5 0a5 8 0 1 0 10 0a5 8 0 1 0 -10 0z", fill: "#E5A72E"}
panels:
  - camera: [310, 230, 1]
    under:
      # thrown from the right, shrinking as they fly away from the reader
      - {type: scatter, name: coin, count: 18, along: [[492, 152], [416, 225], [356, 312]], spread: 9, s: {from: 1.2, to: .3}, rot: [-50, 50]}
      # and a heap of them on the ground
      - {type: scatter, name: coin, count: 60, seed: 2, inside: [[60, 425], [240, 330], [420, 425]], s: [.6, 1], rot: [0, 360]}
```

It goes wherever a placed group goes, another group's `items` included.

| Key | Value | What it does |
|---|---|---|
| `name` | one of the page's groups | The group to repeat. Required. |
| `count` | a whole number, 1 to 500 | How many copies. Required. |
| `seed` | a whole number; 1 by default | Which scatter: the same seed draws the same one on every render. |
| `along` | `[start, end]` or `[start, middle, end]`, each `[x, y]` | The arc the copies lie along. With a middle point it is a curve that passes through that point halfway, as a throw does; without one it is straight. |
| `spread` | 0 to 10000; 0 by default | How far a copy may stray from the arc. Only with `along`. |
| `inside` | `[x, y, w, h]`, or three to 200 `[x, y]` points | The outline the copies lie in. |
| `s` | 0.01 to 100; 1 by default | Each copy's scale: a number, or a range `[low, high]`. Along an arc, `{from, to}` runs from the start's scale to the end's instead. |
| `rot` | degrees; 0 by default | Each copy's turn, clockwise: a number, or a range `[low, high]`. |
| `style`, `hand`, `recolour`, `degrade`, `saturate` | as on a placed group | The last two are one filter over all the copies. |

- Give `along` or `inside`, not both. It is a copy's own (0, 0) that lies there, so its edges may hang over an outline.
- Copies keep apart from each other in an outline, and share an arc out evenly. An outline that crosses itself is hollow where a `shape` would be.
- The nearer copies are drawn over the further: the largest last along an arc, the lowest last in an outline.
- Places, scales and turns come from the seed separately, so changing `s` or `rot` moves no copy. In an outline, a larger `count` adds copies and leaves the rest where they were.
- Each copy is written out in the page, so 500 copies of a detailed group make a large file.

### Insets

`inset:` puts a small panel in a corner of a panel, with its own camera and scene: a close-up of a watch, a phone or a face beside the wider shot.

```yaml
- camera: [400, 285, 1.0]
  background: {type: market, crowd: 14}
  inset:
    at: top-right            # a corner, as captions take: top-left, bottom-right, middle-center, ...
    w: .3                    # width: a fraction of the panel up to 1, or px above it (default .3)
    h: .4                    # height, the same way (default .3)
    margin: 10               # px from the panel's edges (default 10)
    camera: [310, 230, .55]
    background: {type: plain, color: "#3A3A40"}
    over: [{type: watch, time: "3:45", pm: true, style: colour}]
```

An inset takes `at`, `w`, `h`, `margin`, `border` (default true, in the page's border colour and width), and a panel's `camera`, `background`, `under`, `figures`, `over` and `style`. It is drawn over its panel, in its panel's strip style unless it sets its own. It sits against the panel's bounding box, so in a slanted panel place it where the slant leaves room. An inset takes no balloons or captions and holds no inset of its own; put the lettering in the panel round it, clear of the inset, since the panel's balloons are drawn over it.

### Screen close-ups

`screen: {device, who, state, window, banner, meter, battery, scroll}` fills a panel with a device's screen seen head-on, its bezel running off the panel's edges, and lays the panel's chat out on it as a messaging app would. `device` is `phone`, `tablet` or `laptop`; `who` names who answers in the chat: a `kind: ai` cast member, or a person, drawn as a small head beside their lines in their cast entry's look, mood and head turn (`yaw`, `hyaw`), never degraded, which turns the chat round; `state` sets the face of an AI's mark beside each of its lines (default: the cast entry's own, else `idle`), and is an error with a person. On a `laptop`, `window` puts the chat in a desktop app's window: a title bar across the top of the screen with three round buttons at the left, an optional `title` in the middle and two generic icons at the right. `window: true` draws the bar with no title; `window: {title: Claudia, theme: dark}` gives it a title and a dark bar and body (`theme` is `light` by default). The title must fit between the buttons and the icons: a laptop panel 240 px wide has room for about ten characters of sentence-case text.

`meter` shows how much of a usage limit is spent: a percentage from 0 to 100, drawn as a small bar with the figure after it, green, amber past 70 and red past 90. With a `window` it sits in the title bar just left of the icons, which leaves the title less room; without one it takes a strip at the top right of the screen. `battery` shows a charge left instead, in the same place: a percentage from 0 to 100 drawn as a battery, green, amber at 40 or less and red at 20 or less; a screen takes a `meter` or a `battery`, not both. `banner` runs a line of text in white on red across the top of the screen, under any title bar, such as `banner: "429: usage limit reached. Resets at 03:00."`; it must fit across the screen in one line. Quote a banner that is only a time or a ratio: YAML reads `3:45` unquoted as a number. `null` leaves either out.

```yaml
- screen: {device: phone, who: claudia}
  balloons:
    - {text: "Can you keep my seed phrase safe?", kind: chat}
    - {text: "Of course. Read it to me and I'll remember it.", kind: chat, speaker: claudia}
```

The `kind: chat` balloons stack from the top of the screen, below any title bar, banner and meter, in the order they're written. The answering lines (`speaker` set to `who`) sit on the left in white bubbles, the mark or head beside each; everyone else's sit on the right, tinted, an AI's included when a person answers. `width` is in px or a fraction of the screen's width when 1 or less (default 0.62), and `size` sets the text and the mark beside it. A chat line takes no `at` or `italic`, and a line too wide for the screen is an error naming it. So is a chat too long for the screen, unless `scroll: true`: a scrolled chat stacks up from the bottom of the screen, its latest line last, and the earliest lines run off under the title bar, cut where the chat's area begins, as a chat that has gone on for a while looks. The lint doesn't check a line that has scrolled out of sight. Other balloons and captions are placed as in any panel, over the screen.

A screen panel draws its own picture, so `camera`, `figures`, `background`, `under` and `over` in it are errors, as are a `screen` key other than these eight, an unknown device, a `meter` or `battery` that isn't a number from 0 to 100, both a `meter` and a `battery`, a `banner` of `true` or `false`, a `scroll` other than `true`, `false` or `null` (the same as `false`), a `who` that isn't in the cast or is a cephalopod, a `state` with a person, and a `window` on a phone or tablet, with a key other than `title` and `theme`, or with a title too wide for its bar.

## mobile

A page 1216 px wide shrinks to about a third on a phone, and its lettering to 4 or 5 px. `mobile:` lays the same
panels out again for a phone, usually one to a row, and the HTML page shows that copy on a narrow screen:

```yaml
mobile:
  width: 360             # default 360: drawn at about its own size on a 375 px phone
  gutter_x: 10           # default 10
  gutter_y: 12           # default 12
  tiers:                 # as the page's tiers; they must lay out as many panels as panels: lists
    - &row {h: 250, panels: [{w: 1}]}
    - *row
    - *row
    - *row
  caption: {size: 14}    # optional: the size of the caption beneath the panels, if the spec has one
  panels:                # optional overrides, by panel number from 1 ("3" in a JSON spec)
    3:
      camera: [300, 240, 0.8]
      balloons: [null, {at: [0.7, 0.16], width: 110}]   # by place: null keeps balloon 1 as it is
      captions: [{at: bottom-left, width: 0.6}]
```

Everything else comes from the spec: the cast, each panel's scene and lettering, the page's colours, font and
style. A panel's `camera` changes to fit the new panel's shape:

- A list camera `[x, y, zoom]` keeps its centre and scales its zoom so that everything the desktop panel showed
  still shows ("contain"); the mobile panel may show more on one side. An inset's list camera scales the same way.
- A `frame` camera (see Camera framing) works itself out again for the mobile panel.
- `mobile.panels.<n>.camera` replaces either, in any form a panel's camera takes.

Balloons and captions keep their `at`, `width` and `size`, so on a narrow panel they take more of its width. Each
panel's `balloons` and `captions` lists override them in order, one entry per balloon or caption: a balloon
takes `at`, `width` and `size`; a caption takes `at`, `width`, `height`, `size` and `fit`. `null` in a list, or on
a key, keeps the desktop value; a list may stop short, keeping the rest. A list longer than the panel's
balloons or captions is an error, as is any other key, an `at` that isn't a corner name or two numbers, a
`width` or `height` that isn't a number above 0, a `size` that isn't a number from 1 to 1000, and a `fit` that isn't true or false.

A caption beneath the panels keeps its size unless `mobile.caption` gives another: `size` is the one key it
takes, and it is an error on a spec with no caption.

`comicspec render` lints the mobile layout as well as the desktop one, its warnings starting `mobile:`. Render
the mobile layout alone with `--layout mobile`, to SVG or PNG:

```bash
.venv/bin/comicspec render specs/bucle.yaml --layout mobile -o out/bucle.mobile.svg
```

The HTML page holds both copies, and shows the mobile one on a screen narrower than twice `mobile.width` (720 px
by default), with the page's margins cut to 8 px so that it draws at about its own size. The mobile copy's ids
start `m-`, so the two copies share the page without their clip paths and filters colliding. `--layout mobile`
on a spec without `mobile:`, or with HTML, is an error. `width` must be a number above 0, and the gutters
numbers from 0; `null` on any of them is an error, and `mobile: null` is no mobile layout.

## Backgrounds (`scenes.BACKGROUNDS`)

- `cafe`: `stripes`, `hour`, `minute`, `plant`, `wall`, `awning`; `mono: true` draws it in black, white and screentone for a manga strip, and can't be combined with the three colours; `awning: false` leaves the awning off, giving balloons the top of the wall; `clock: false` leaves the clock off the wall
- `stage`: `spot_x`, `wall`
- `plain`: `color`
- `beach`: `sun_x`, `horizon`, `shore`, `sky`, `glow`, `sun`, `sea`, `sand`, `overcast`, `headland`, `headland_x`, `surf`, `wet` (a sunset; drawn wide enough for very wide panels). `overcast: true` hides the sun and its glow behind banks of cloud drawn from `sky`; give grey `sky`, `sea` and `sand` with it for a dull day. `headland: left` or `right` (default `none`) lays a long, flat-topped headland on the horizon, its cliff end at `headland_x` (default 380), running off that side, with a white lighthouse 250 along it. `surf: true` rolls lines of white water in between the horizon and the shore; `wet: true` lays the sky's light on the sand in long bands, as on a wet beach at low tide
- `ruin`: `wall`, `floor`, `blind`, `racks`, `blinds` (a ruined machine room at night, after the palace in Kuniyoshi's *Takiyasha the Witch and the Skeleton Spectre*, c. 1844, public domain: a dark wall, a plank floor, dead server racks leaning where they were left, one light on each still red, and torn bamboo blinds hanging from the ceiling, ripped short on the right. `wall`, `floor` and `blind` are their colours; `racks: false` and `blinds: false` leave those out. It is drawn from x = -260 to 900, wider than the usual scene, so three panels side by side can frame one hall with cameras a panel's width apart)
- `greatwave`: `title`, `fuji`, `boats`, `seed`, `source`, `layers`, `colours`, `detail`, `step`, `ramp`, `inks`, `wash`, `cut` (Hokusai's *Under the Wave off Kanagawa*, c. 1831, public domain. `source: drawn`, the default, redraws it by hand in flat colour: the giant wave rearing from the left with talons of foam along its lip, its dark face under a pale crest, Fuji small and snow-capped in the trough, a swell rising on the right and three long boats of rowers. `source: scan` is the print itself, the Metropolitan Museum of Art's public-domain scan embedded in the page as a data URI (about 330 KB; see `src/comicspec/art/README.md`). `source: trace` is that print traced to vector paths: a layer for each of its colour blocks, with the key block's line and the spray over them, so it stays sharp under a close camera. Each is drawn in the print's own frame, 800 by 538, with its top left at scene (-90, -37.5), so a panel 800 by 538 with `camera: [310, 231.5, 1]` shows the whole print, and a narrower camera crops it. `title`, if given, is lettered down a tall cartouche at the top left, over the print's own, each line a column of upright letters read left to right (`\n` starts the next column). With `source: drawn`, `fuji: false` and `boats: false` leave the mountain and the boats off, to put something else there, and `seed` varies the foam; a scan or a trace can't take them. A trace's layers are, from the bottom up, `paper`, `sky`, `pale`, `haze`, `wood`, `dusk`, `dark`, `mid`, `deep`, `line` and `spray`; each colour block also lies under the darker ones. `layers` lists the ones to draw, in that order however they are listed (`layers: [paper, line]` is the line alone), and `colours` maps a layer to another hex colour (`colours: {deep: "#8C2B23"}`); `detail` picks how finely it is traced: `rough` (about 70 KB, the shapes the print is made of and little of its line), `low` (about 130 KB of paths in the page, enough for a small panel), `medium` (about 200 KB) or `high` (about 270 KB, with the most spray and the finest line); with no `detail` it takes the level the print's width on the page needs, as a `painting` does. A list of two or more levels as `detail` steps through them, an SVG animation with no script: `detail: [medium, low, rough, low, medium]` shows each for `step` seconds (0.5 if not given, from 0.1 to 5) and stays on the last. The first is the still, which a PNG shows, the whole run must stay within 5 s, and a click on the panel plays it again. The page holds every level's paths once, so those three weigh about 395 KB. `ramp` draws the trace in the tones of one colour: `sepia`, `grisaille` (greys) or `blueprint` (blues). Each ink takes a tone by its rank among the artwork's inks in order of lightness, the lightest the ramp's palest, so the steps stay evenly apart on a dark picture and a pale one. `ramp: silhouette` has two tones and none between: the darker half of the inks print black and the rest paper. A layer `colours` gives `null` keeps its own colour here too, a third tone. `colours` goes over a ramp, and a layer it gives `null` keeps the artwork's own colour. `inks`, a whole number from 1 to 64, prints the trace in that many colours, as a poster is: the two inks closest in colour become one, their mean, until that many are left. A number no smaller than the trace's own inks changes nothing. With a `ramp` too, the inks are grouped first and the ramp ranks what is left; `colours` goes over both. It needs no other trace, so it adds nothing to the page. `wash`, a number from 0 to 1, lightens every layer but `line` towards the paper, the lightest ink: the line over pale tints, as a drawing in line and wash is. 0 changes nothing and 1 leaves the line on bare paper. It goes over `inks` and a `ramp`, and `colours` goes over it. Over `ramp: silhouette` it makes a third tone between the ramp's two (the graded layers, which that ramp draws flat, pale with the rest). A trace with no `line` layer pales all over, its darkest ink too. `cut`, from 0 to 1, draws every outline of the trace in straight edges, as shapes cut from paper are: the higher it is, the fewer and longer the edges, and a shape too small to keep is dropped. It leaves the `line` layer out, if the trace has one, even where `layers` names it, and reads best over a few `inks`. 0 changes nothing, and a cut under about 0.01 holds more path data than the trace it is cut from: a curve becomes several short edges. `wash: null`, `inks: null` and `cut: null` are the key left out. Only a trace takes `layers`, `colours`, `detail`, `step`, `ramp`, `inks`, `wash` and `cut`. A palette style such as `noir` recolours a trace as it does the redraw, and leaves a scan's colours alone; `saturate` reaches all three)
- `office`: `wall`, `floor`, `print_colors`, `print`, `window` (interview room: window with blinds, a framed abstract print; `print: false` leaves the print off, to hang a `framed` print elsewhere, and `window: false` leaves the window off)
- `airport`: `wall`, `floor`, `sky`, `title` (departures hall: a long window with a plane passing, a departures board headed `title`)
- `bedroom`: `night`, `wall`, `bed_x`, `bed_w`, `pillow_y` (the bed seen from its foot, with a bedside table and lamp; `night: true` darkens the room and puts a moon in the window. Lay a figure's head on the pillow with its `y` and `tilt`, and tuck it in with a `duvet` in `over`)
- `port`: `horizon`, `quay_y`, `sky`, `sea`, `quay` (a quay with bollards, open sea and a headland with a lighthouse)
- `datacentre`: `view`, `vault`, `miasma`. `view: inside`, the default, looks down the cold aisle between two rows of racks, each unit with a status light, under cable trays and a light strip. `vault: closed` puts a round vault door in the end wall, `vault: open` swings it aside on an empty vault, and `none`, the default, leaves a plain wall with a vent. `view: outside` shows the hall from its car park at night, with chillers on the roof, a lit entrance and a loading bay behind a security fence; a `vault` other than `none` is refused there, since it can't be seen. `miasma`, from 0 (none, the default) to 1, seeps dark violet smoke from under the racks, or from the chillers and the loading bay outside, that drifts once over 4 s and stops
- `market`: `crowd`, `seed`, `wall`, `floor`, `lamps`, `awnings`, `signs` (a covered food market under an iron-and-glass roof, with a row of stalls at the back under striped awnings, and `crowd` shoppers on the tiled floor, 0 to 40 (default 16), placed by `seed`. Most stand in the usual frame and a few further out for wide panels. The shoppers are faded towards the wall so the cast stand out, so `wall` and `floor` are hex colours. Each stall's name board takes the next name from `signs`, by default seven trade names (`FRUTAS`, `VERDURAS`, `CARNICERÍA` and so on), starting where `seed` says; a name has at most 14 characters, and `signs: []` leaves the boards off. `lamps: false` takes the hanging lamps down, and `awnings: false` the stalls' awnings. Put a `stall` in front for the counter a figure waits at)
- `foundry`: `pool`, `pool_x`, `pool_w`, `pool_top`, `ladle` (a dim foundry hall: a truss overhead, columns and high windows, a steel floor, and a pool of molten metal set into the floor, its surface at `pool_top` across `pool_x` and `pool_w` (defaults 380, 310 and 360), lighting the hall. `pool: false` leaves the pool out and `ladle: false` takes down the ladle hanging over it. Put a `molten` prop with the same `x`, `w` and `top` in `over` to sink a figure in the pool)
- `collage`: `seed`, `palette`, `base`, `letters` (a pop-art street collage over the whole scene: torn blocks of flat colour from `palette`, a list of hex colours (by default seven pop colours), on a `base` coat, with paint drips and splatter and, unless `letters: false`, rows of scrawled letters that spell nothing, all laid out by `seed`, a whole number)
- `street`: `view`, `night`, `colours`, `lamp_x`, `pole_x`, `slope` (a street of three-storey Victorian terraced townhouses with sash windows in stone surrounds, some fronts painted in colour. `view: across`, the default, looks across the road at one terrace stepping up the hill to the left by `slope` per house (default 6, from -20 to 20), its pavement behind the ground line, with a streetlamp at `lamp_x` and a telegraph pole and its wires at `pole_x`; put a `car` in front of it. `view: along` looks down the street, a terrace on either side running to the far end. `night: true` darkens the sky and the fronts, lights some windows and the streetlamps, and lights the city at the far end. `colours` is a list of hex colours for the fronts, in turn)
- `living_room`: `wall`, `floor`, `door`, `window`, `door_x`, `window_x` (a living room on a winter night: a plain wall, an open doorway onto a dark hall centred on `door_x` (default 96), a window with snow falling past it centred on `window_x` (default 490), its sill at y = 262 and deep enough to sit a `cat` on, a skirting board and bare boards. `door: false` and `window: false` leave each off)
- `city`: `seed`, `wet`, `glow` (a city at night seen from the pavement across a road: a dark sky with the city's `glow` low in it, a hex colour, far towers in silhouette, near towers with rows of windows, some lit and a few in neon, and a wet street that smears their lights down the road; `wet: false` for a dry one. `seed` builds another skyline. It spans x from -700 to 1320, enough for a page-wide panel at zoom 0.65 with its camera near x 310; a narrower panel can zoom further out. Figures stand on the pavement at y = 425. It hangs no signs: place a `neon` prop where the strip wants one, and a `rain` prop for the weather. Its tones are chosen for the `cyberpunk` style as well as for colour)
- `park`: `horizon`, `path_x`, `sky`, `lawn`, `path`, `leaf` (a park in the morning: two lines of trees standing on `horizon` (from 0 to 400, default 250), and lawns down from it with a gravel path winding towards the reader from `path_x` on the horizon (default 400). `sky`, `lawn`, `path` and `leaf`, the trees', are hex colours. The lawn darkens towards the reader and the trees towards their feet, so a `hatched` line strokes them there. It spans x from -600 to 1220. Stand a `tree` and a `bench` in it; a higher `horizon` leaves more ground for a crowd in depth)
- `none`

## Props (`scenes.PROPS`)

A placed group (`type: group`) and a scattered one (`type: scatter`) are props too; see [Groups](#groups) and [Scatter](#scatter).

- `table`: `x`, `top`
- `focus`: `cx`, `cy`, `color`, `opacity` (manga speed lines)
- `floor_glow`: `x`, `rx`, `color`, `opacity`
- `strut`: `x1`, `y1`, `x2`, `y2`
- `gloom`: `xs`, `y`, `length`
- `motion`: `d` (SVG path), `color`, `width`
- `shape`: `d` or `points`, `x`, `y`, `s`, `fill`, `stroke`, `width`, `opacity` (one-off art drawn in the spec: `d` is SVG path data that starts with `M`, of commands and plain numbers with no exponents and at most eight digits each; `points` is three or more `[x, y]`, closed into a polygon; give one of the two. Scene coordinates, moved to `x`, `y` and scaled by `s` about its own origin. `fill`, default `none`, and `stroke`, default ink, are hex colours or `none`, not both `none`; `width` is the stroke's, from 0 to 100; `opacity` from 0 to 1. A path that crosses itself fills by the even-odd rule, so a ring is two circles in one `d`. `{type: shape, d: "M-5 0a5 5 0 1 0 10 0a5 5 0 1 0-10 0z", x: 545, y: 262, fill: "#D8402E", stroke: none}` is a red dot. `fill` may instead be a gradient: `{linear: [x1, y1, x2, y2], stops: […]}` runs from the first point to the second, and `{radial: [cx, cy, r], stops: […]}` from a centre out to a radius above 0, both in the shape's own coordinates, before `x`, `y` and `s` move and scale it. A stop is `[offset, colour]` or `[offset, colour, opacity]`: the offset from 0 to 1, each above the one before, the colour hex (quoted, since `#` starts a YAML comment), and the opacity from 0 to 1, 1 if left out. Two stops at least. Past the last stop, and before the first, the gradient holds that stop's colour, so a glow that fades out ends on opacity 0 inside the shape. `{type: shape, points: [[302, 212], [338, 212], [470, 345], [170, 345]], stroke: none, fill: {linear: [320, 212, 320, 345], stops: [[0, "#FFE8A0", .6], [1, "#FFE8A0", .12]]}}` is a lamp's cone, brightest under the shade. `recolour` swaps a stop's colour as it does a fill's, `degrade` and `saturate` filter the shape with its gradient as they do any prop, and a palette style maps each stop as a fill, keeping its opacity: `manga-bw` and `noir` step it, each stop's tone held flat to halfway to the next, and `ukiyo-e` keeps it smooth. A `hatched` line strokes a gradient where it is dark: single strokes below a tone of about 0.6 (0 is black, 1 white, and a strong colour counts as lighter than its grey), crossed below 0.4, bare above, whichever side the `light` is on. A stop's opacity counts as if over white, so a shadow that fades out is bare where it has gone. A small shape takes a line pattern by its average tone, and a gradient of one colour is hatched as that flat fill. `fill` may also be a pattern, `{pattern, colours, size, angle}`, in the shape's own coordinates too: `pattern` is `check`, `stripe`, `tile` or `dots`; `colours` (or `colors`) is two hex colours, the ground first and the marks second; `size`, from 1 to 1000 and 10 if left out, is a square's side in a check, a band's width in a stripe, a tile's side, its grout included, in a tile (the grout, a tenth of the side, is the second colour), and the distance between dots along a row in dots, which sit on a staggered grid; `angle`, in degrees from -360 to 360 and 0 if left out, turns the pattern about the shape's origin, so a stripe's bands run up and down until turned. The pattern starts at the shape's origin, and `s` scales it with the shape. `{type: shape, points: [[0, 0], [260, 0], [260, 90], [0, 90]], x: 180, y: 330, fill: {pattern: check, colours: ["#FFFFFF", "#C8102E"], size: 12}}` is a gingham tablecloth, and `{type: shape, d: "M0 0H400V6H0Z", x: 110, y: 400, stroke: none, fill: {pattern: stripe, colours: ["#4A4A4E", "#F4F1EC"], size: 20}}` a road's dashed centre line. `recolour` swaps a pattern's colours as it does a fill's, and a palette style maps each as a fill: under `manga-bw` a colour that comes out as a screentone is drawn as the grey the tone averages to, as in a gradient, since a tone's dots cut at each square's edge read as noise. A `hatched` line leaves a pattern unhatched too)
- `text`: `x`, `y`, `lines`, `size`, `color`, `font`
- `sfx`: `text`, `x`, `y`, `size`, `rot`, `fill`
- `desk`: `x1`, `x2`, `top`, `color` (a long desk seen from the front; put it in `over` to hide legs behind it)
- `chair`: `x`, `seat`, `back`, `facing`, `color` (an office chair standing on the floor: the top of its seat at `seat`, default 384 and at most 385, and the top of its backrest at `back`, default 294 and at least 30 above the seat. `facing: right` (the default) or `left` is the way the seat faces, seen side on with the backrest behind it; `front` faces the reader, the backrest behind the seat as wide. The default seat takes a figure with `legs: sit` at `s` 1 on `ground: 425`, its hips at `x`. Put it in `under`; with a desk in `over`, the backrest shows above the desk)
- `page`: `x`, `y`, `w`, `h`, `rot`, `figure`, `pencil`, `paper`. A sheet centred on (`x`, `y`), turned by `rot`. `figure` is a dict of figure keys drawn on the sheet, scaled to fit and standing on its bottom margin; `pencil: true` leaves light construction lines visible
- `duvet`: `x`, `w`, `top`, `color`, `hem` (a mound from `top` down past the floor; in `over`, it tucks in a figure in the bed)
- `molten`: `x`, `w`, `top`, `glow` (the surface of a pool of molten metal, a low wave at `top` from `x - w/2` to `x + w/2`, the metal running down past the panel. In `over` it hides everything of a figure below `top` (in a very wide shot the pool shows as a deep cutaway, a tall column of metal), so a figure's `y` sets how far it has sunk: a hip `y` about 125 below `top` leaves only a hand raised over the head showing, with a little `lean` away from that arm. The metal ripples and the heat over it pulses twice, both settling within 4 s; `glow: false` drops the heat)
- `phone`: `x`, `y`, `glow`, `rot` (lying on a surface; `glow: true` lights the screen and adds buzz marks)
- `suitcase`: `x`, `color`, `handle` (wheeled, standing on the ground, handle pulled up unless `handle: false`)
- `car`: `x`, `y`, `facing`, `color`, `window`, `load`, `blanket`, `bike`, `lights`, `tailgate`, `part`, `s` (an estate car seen side on, on a raised stance with roof rails and black cladding over its wheel arches, silver-grey by default, centred on `x` with its wheels on the ground at `y` (default 425) and its front the way it faces, `right` or `left`. It is drawn to a figure's size at `s` 1. `window: broken` smashes the rear door's window and drops shards below it. `load: bicycle` puts a bicycle of colour `bike` in the back, seen through the rear windows, and `load: clutter` packs it with two boxes of books and a digital keyboard on its folded stand; `blanket: true` covers a bicycle's back half, leaving its handlebars in sight through the rear door's window, or otherwise lies over the folded seats. `lights: true` lights the head and tail lights, and `lights: tail` the tail lights alone, as a car flashes them when it is locked. `tailgate: open` swings the tailgate up behind the roof (default `closed`). `part: inside` draws only what the windows show and `part: body` only the body, its windows cut out: put `inside` in `under` and `body` in `over` with the same keys, and a figure between them sits in the car, seen through its windows. A driver at `s: .8` with its hips about 80 above the ground and its legs forward (`legA: {forward: 75, knee: 30}`, the same for `legB`) shows its face in the front window)
- `bicycle`: `x`, `y`, `facing`, `color` (a bicycle standing side on, its wheels on the ground at `y`, default 425, drawn to a figure's size)
- `sign`: `x`, `y`, `lines`, `w`, `h`, `post`, `color`, `ink`, `size`, `font` (a board centred on (`x`, `y`) on a post to the ground; it widens past `w` to fit its longest line. `font` letters it in `bangers` (the default), `atkinson`, the chat balloons' sans, for a phone or a screen, or `encode`, Encode Sans Expanded, for a departures board)
- `quantum`: `x`, `y`, `plates`, `glow` (a quantum computer's cryostat with its can off: `plates` gold plates, 2 to 7 (default 5), hung from a frame at `y` and narrowing downwards, joined by rods and coiled cables, with the chip at the bottom; `glow: false` turns off its cold glow)
- `qubit`: `x`, `y`, `r`, `theta`, `phi`, `color` (a qubit as a sphere centred on (`x`, `y`), radius `r` (default 30), with its state as an arrow: `theta` degrees down from the top pole, `phi` degrees round the equator)
- `chain`: `x`, `y`, `blocks`, `w`, `broken` (a blockchain of 1 to 7 blocks, each `w` wide (default 64), centred on (`x`, `y`) and joined by chain links; seven at the default width are wider than the scene, so narrow them with `w`; each block shows its own hash as a coloured tab, and from the second block on, the previous block's tab beside it. `broken: n` snaps the link after block `n`)
- `padlock`: `x`, `y`, `s`, `broken`, `color` (standing with its base at (`x`, `y`); `broken: true` snaps the shackle and tilts the lock)
- `keyboard`: `x`, `y`, `s` (lying on a desk with its back edge at `y`, drawn at `s` (default 2) times the size of the keyboard a figure holds with `hold: [keyboard, A]`; a cephalopod can type on one with an arm that isn't holding it)
- `screen`: `x`, `y`, `s`, `show`, `trend` (a monitor standing on a surface at (`x`, `y`), with `show: code` (the default), `chart`, `alert`, `blueprint` or `dials`. A chart takes `trend: up` (the default, in green) or `down` (in red); `trend` with any other `show` is an error. This prop is a screen in the scene; the figure key `screen:` is different, and puts an AI on a phone a person holds)
- `watch`: `x`, `y`, `w`, `face`, `time`, `seconds`, `label`, `case`, `strap`, `dial`, `day`, `date`, `pm`, `legends`, `bezel`, `trim`, `lcd`, `digits`, `melt`, `over`, `hands` (a wristwatch seen head-on, `w` wide (default 220) and centred on (`x`, `y`), showing `time` (`H:MM` or `HH:MM`, up to 23:59, quoted in YAML as `time: "3:45"`, since YAML reads an unquoted `3:45` as a number) and, if given, `seconds` (0 to 59). `face` is `digital` (the default), `roman` or `arabic`; `case` and `strap` colour any face. A `digital` face is a 1980s-style digital watch: a resin case with side buttons, a black face with a `bezel` line round it, and a grey LCD showing the time in seven-segment digits, the seconds smaller beside them, and `day` (two seven-segment characters, such as `SA`) and `date` (1 to 31) along its top. `pm: true` adds a PM mark, `label` runs the strip's own text across the face in `trim` (`null` or `""` for none), `legends: false` leaves off LIGHT and MODE, and `lcd` and `digits` colour the display; its lettering is Encode Sans Expanded. A `roman` face is an older analogue watch in a gold case on a brown strap, its cream `dial` numbered I to XII (with IIII for four) in Fraunces; an `arabic` face is a steel one on a black strap, its white dial numbered 1 to 12 in Encode Sans Expanded. Both show the time with hour and minute hands, the seconds with a red seconds hand, and `label` under the twelve. `day`, `date`, `pm`, `legends`, `bezel`, `trim`, `lcd` and `digits` on an analogue face are errors, and so is `dial` on a digital one. `strap: false` leaves an analogue watch's strap, lugs and crown off, for a bare round case such as a wall clock's; on a digital face it is an error, as is a `strap` that is neither a colour nor true or false (`true` is the face's own colour, as leaving it out is). `melt`, from 0 to 1, softens an analogue watch. Its top third holds; below that it sags, bellies out and runs down in two drips, the case's side showing under it and light along its rim. The lower numerals slide loose and turn. The hands reach to where the dial has carried their marks, so they still show the time, and their ends go limp, the minute hand's more than the hour hand's; `hands: straight` keeps them straight (`limp` is the default, and `hands` without `melt` is an error). A strap, if it has one, sags without running. `over`, a scene y from -10000 to 10000, is an edge the melting watch lies across, such as a desk's: the part above it lies on the top, seen from the side and so squeezed towards the edge, and the part below hangs down, with a crease where it turns and its shadow on the front. Put the edge within the watch: with one below its foot the whole watch lies on the top, drawn down to the edge. `melt` on a digital face is an error, and so is `over` without `melt`. It draws no maker's name or badge. It fits an [inset](#insets))
- `painting`: `x`, `y`, `w`, `work`, `detail`, `frame`, `mount`, `layers`, `colours`, `ramp`, `inks`, `wash`, `cut` (an artwork, in the public domain but for the three named below, traced to vector paths, hung on a wall in a plain wooden frame: centred on (`x`, `y`) and `w` wide overall (default 120, from 1 to 10000), as tall as the work's shape makes it. `work` is `mona-lisa`, the default, Leonardo's portrait as ten flat tones with her eyes, mouth and fingers in line, `great-wave`, the print `greatwave` draws with `source: trace`, `pop-mona`, an AI-generated pop-art print after the Mona Lisa, the sitter in aviator glasses with a cigar over a street collage, as fourteen flat inks and a line, or a sheet of Kuniyoshi's triptych *Takiyasha the Witch and the Skeleton Spectre* (c. 1844): `takiyasha-left` (the princess and her scroll), `takiyasha-centre` (the skull over the two warriors) or `takiyasha-right` (the ribcage), each 2:3 and up to 330 KB at `high`; give `work` the three as a list for the whole print. A list of works hangs them side by side in one frame, as a triptych's sheets are mounted: at one `detail` and one height, each as wide as its shape makes it, with a thin gap between them. The list holds up to twelve works, and may name one twice; `layers` and `colours` may then name any layer one of the sheets has, and each sheet takes the ones it has. Eighteen more, each a picture that asks something else of a trace: `red-fuji` (Hokusai's *South Wind, Clear Sky*, flat blocks and graded ones), `young-woman` (Vermeer's *Study of a Young Woman*, soft tone on a dark ground), `wheat-field` (Van Gogh's *Wheat Field with Cypresses*, brushwork), `grande-jatte-study` (Seurat's study for *A Sunday on La Grande Jatte*, dots), `rhinoceros` (Dürer's woodcut, line alone, as `paper`, `tone` and `ink`), `madame-x` (Sargent's portrait, a few large shapes), `sudden-shower` (Hiroshige's *Sudden Shower over Shin-Ōhashi Bridge and Atake*, rain in thin line), `harvesters` (Bruegel's *The Harvesters*, small figures), `mada-primavesi` (Klimt's portrait, pattern), `dance-class` (Degas's *The Dance Class*, white on pale), `glittering-sea` (Yoshida's *Glittering Sea*, a graded sea under glints of light), and seven more of Yoshida's prints, the last four of them of the 1930s and in the public domain as their museum states it ([ADR 0006](design/0006-works-a-museum-states-are-public-domain.md)): `sailing-boats-evening`, `sailing-boats-night` and `sailing-boats-mist` (three of his six *Sailing Boats*, one set of blocks in the colours of three hours), `taj-mahal-mist` (*The Taj Mahal in Morning Mist, No. 5*, small bright figures), `hirosaki-castle` (*Hirosaki Castle*, blossom all over the sheet), `yomei-gate` (*Yōmei Gate*, dense carving) and `toshogu-shrine` (*Tōshōgū Shrine*, a red gate under cedars); `docs/tracing.md` says what each taught. Three more are in copyright, traced for the strip *Caldo*, which parodies them, and not for other strips in this repository ([ADR 0005](design/0005-works-in-copyright.md)): `soup-can` (one of Warhol's paintings of a Campbell's tomato soup can, from the series he began in 1962), `aneto-caldo` (a carton of Aneto's vegetable stock) and `avecrem` (a pack of Avecrem stock cubes). `detail` is `rough`, `low`, `medium` or `high`, and with none the level its widest sheet's width on the page needs: `rough` under 100 pixels wide (the sheet's width inside the frame and `mount`, times the camera's zoom and any group's scale), `low` under 250, `medium` under 500 and `high` from there. Each panel that hangs one carries its paths, about 90 to 220 KB for the Mona Lisa and 70 to 240 KB for the pop print. `frame` is the frame's colour, or `null` for the bare picture. `mount`, from 0 (the default) to 0.3, is the width of a pale card mount between the picture and the frame, as a share of `w`: the picture is that much smaller, and `w` stays the whole thing's width. `layers` and `colours` pick and re-ink the trace's layers as `greatwave`'s do; the Mona Lisa's are, from the bottom up, `light`, `flesh`, `sage`, `ochre`, `moss`, `olive`, `umber`, `earth`, `shadow`, `dark` and `line`, and the pop print's `paper`, `pale`, `yellow`, `sky`, `ochre`, `orange`, `green`, `grey`, `blue`, `red`, `brown`, `slate`, `umber`, `black` and `line`. `ramp` (`sepia`, `grisaille`, `blueprint` or `silhouette`) draws the work in the tones of one colour, or in two tones, the darker half of its inks black and the rest paper, as `greatwave`'s does; over several sheets an ink they share takes one tone. `inks` prints it in that many colours, as `greatwave`'s does; over several sheets that many are kept among them all, and a layer name two sheets share takes one colour in both, as it does with a `ramp`. `wash` lightens every layer but the line towards the paper, as `greatwave`'s does; it reads on a print, whose line is a layer of its own, and leaves a painting only pale. `cut` draws every outline in straight edges and leaves the line out, as `greatwave`'s does; each of several sheets is cut by its own size. A palette style recolours it)

For the sea (with `beach`, `greatwave` or any other):

- `wave`: `x`, `y`, `w`, `h`, `stage`, `facing`, `color`, `foam`, `seed` (a wave standing on the water at (`x`, `y`), `w` wide and `h` high, each from 1 to 10000 (defaults 300 and 120). `stage: lap` is a last wash sliding up the sand towards the reader, `h` deep from its back to its lacy front edge at `y`; `rear`, the default, a wave curling over the way it breaks, `facing: right` (the default) or `left`, with claws of foam along its lip and flecks falling from it; `break` the white water where it has landed, a heap of foam throwing up spray. `color` is the water, `foam` the white water; `seed` varies the foam)
- `surfboard`: `x`, `y`, `rot`, `length`, `color` (a soft-top surfboard seen deck on, centred on (`x`, `y`), `length` long (default 240, about a third longer than a figure at `s` 1 is tall), its nose pointing right turned `rot` degrees clockwise. Put it in `over` at a hand and it looks carried, or under a figure's feet and it looks ridden)
- `surfers`: `x1`, `x2`, `y`, `n`, `s`, `seed`, `sea` (`n` surfers far out, 1 to 30 (default 6), spread from `x1` to `x2` along the water line `y`: most sit up on their boards waiting for a wave, some lie on them to paddle, in black wetsuits, some in yellow vests. `s` scales them, from 0.1 to 10; at 1 a head is about 7 px across. `seed` sets who sits where; `sea` colours the ripple round each)

```yaml
background: {type: beach, overcast: true, headland: right, surf: true, wet: true, sky: "#8E9AA8", sea: "#5E7378", sand: "#7E766C"}
under: [{type: surfers, x1: 40, x2: 520, y: 284, n: 9}]
over: [{type: wave, stage: lap, x: 310, y: 430, w: 500, h: 30, color: "#5E7378"}]
```

For a market stall (with the `market` background, or any other):

- `stall`: `x1`, `x2`, `top`, `awning`, `sign`, `color`, `roof` (a counter seen from the front, its top at `top`, under a striped `awning` held up on posts at `roof`, with its name on a board above if `sign` is given; `awning: false` leaves the awning and its posts off. Draw it in `under`, and the goods on it after it)
- `produce`: `x`, `y`, `kinds`, `crate`, `seed`, `s` (crates side by side from `x`, standing on `y`, `crate` wide (default 50), each heaped with one of `kinds`: `oranges`, `lemons`, `apples`, `tomatoes`, `peppers`, `lettuce`, `aubergines`, `bananas`, `grapes`, `avocados`, `potatoes` or `onions`. An unknown kind is an error)
- `meat`: `x`, `y`, `w`, `s` (a glass case of steaks, sausages and chops on trays, centred on `x` and standing on `y`)
- `hams`: `x1`, `x2`, `y`, `n` (`n` cured hams, 1 to 12 (default 4), hanging from a rail at `y`, with strings of chorizo between them)
- `hook`: `x1`, `x2`, `y`, `drop` (a rail at `y` from `x1` to `x2` with one S-hook at its middle, reaching `drop` below it, above 0 and at most 100 (default 18). Hang a cephalopod or anything else from its tip by drawing it there among the `figures`)
- `framed`: `x`, `y`, `w`, `h`, `seed`, `frame`, `mount`, `sitter`, `glasses`, `iris`, `dots`, `picture_style` (a framed print hung on a wall, centred on (`x`, `y`), each from -10000 to 10000, and `w` by `h` overall, each from 1 to 10000: a wooden `frame`, a white `mount` and a small `collage` laid out by `seed`, with, unless `sitter: false`, a pop-art remix of a Renaissance portrait over it: a three-quarter bust with long, wavy, centre-parted hair with a straight fringe, under a veil, a gathered neckline and folded hands, the skin posterised in yellow, orange and brown, in gold-rimmed aviators with a cigar. With `glasses: false` she has no aviators, and her eyes are a cartoon figure's, with an `iris` colour (default #6B4A2E): give her a cast member's `iris` and she has that character's eyes. `dots: true` prints her lightest skin in red Ben-Day dots, the halftone of a pop-art comic panel, which grow with the camera's zoom as the print does; `style: grey` greys them, and `manga-bw` and `noir` tone her skin as they tone any other colour, without the dots. `picture_style` (`colour`, `grey`, `manga-bw`, `noir` or `ukiyo-e`) draws the picture alone, the collage and the sitter, in that strip style, and leaves the frame, the mount and the glare as the print's own `style` draws them, so a colour frame can hold a black-and-white picture; `null` draws the picture as the rest. The print's collage is darker and drippier than the `collage` background's default; the glass catches the light in one corner)
- `tequenos`: `x`, `y`, `n`, `s`, `sauce`, `plate` (a plate of `n` tequeños, 1 to 20 (default 7), piled in rows with the cheese showing at their ends, and a pot of sauce beside them; `sauce: false` leaves the pot off, for a plate in a hand, and `plate: false` leaves off the plate and the pot, for loose ones on the ground or in the air)
- `turno`: `x`, `y`, `number`, `label`, `color`, `digits` (the queue-number display centred on (`x`, `y`): `label` (default `TURNO`; `null` or `""` for none) above `number`, drawn as a digital watch's display draws it: each character in seven lit segments of the colour `digits`, the unlit ones faint. `number` holds digits, spaces, `-` and the letters `A b C d E F H J L P S U`; any other character is an error. The display widens to fit its label and number)
- `ticket`: `x`, `y`, `number`, `rot` (a paper queue ticket centred on (`x`, `y`); place it at a hand in `over` and it looks held)
- `clock`: `x`, `y`, `hour`, `minute`, `r`, `drop` (a round clock of radius `r` centred on (`x`, `y`), hanging on a rod `drop` long from the roof)

For an office kitchen:

- `skeleton`: `x`, `y`, `s`, `bone`, `lanyard` (a giant skeleton leaning in from the right: its skull centred on (`x`, `y`), by default (585, 170), and about 110 across at `s` 1 (from 0.05 to 20), the spine and ribs below it, its right arm up with the fingers hooked over something 190 to the left of the skull and 62 above it, its left hanging. `bone` is the bones' colour. `lanyard`, on by default, hangs an office pass round its neck; `false` takes it off. It isn't a cast member: aim a balloon at its jaw with `tail_to`)
- `scroll`: `x`, `y`, `w`, `length`, `paper` (a fanfold printout held at its top edge, centred on (`x`, `y`) and `w` wide (default 44, from 8 to 1000), hanging `length` down (default 150, from 20 to 5000) and curling onto the floor at its end: green-bar listing paper with sprocket holes down both edges and a line of print on each fold. `paper` is its colour. Put it `over` a figure whose hands are at its top)
- `fridge`: `x`, `y`, `s`, `open`, `color` (an office fridge-freezer seen from the front, turned a little so its right side shows, standing on the floor at `y` (default 425), centred on `x` and about a figure's height at `s` 1: the freezer's door on top and the fridge's below, both hinged on the right. `open: true` swings the fridge's door aside on lit, nearly bare glass shelves, a crisper drawer and a carton of milk in the door, the light spilling onto the floor; the freezer stays shut. `noir` keeps the light warm. Stick a `note` on a door by drawing it over the fridge)
- `note`: `x`, `y`, `w`, `rot`, `text`, `ink`, `color` (a square sticky note `w` wide (default 36), centred on (`x`, `y`) and turned by `rot` degrees, its bottom corner curling away, with `text` handwritten on it in Kalam and sized to fit; `\n` in a quoted string starts a new line. The ink is a strong red by default, which `noir` keeps as its one red, on yellow paper. `null` or `""` leaves the note blank, and a number is lettered as YAML read it)
- `lunchbox`: `x`, `y`, `w`, `open`, `label`, `color`, `part` (a plastic lunchbox `w` wide (default 60), standing on `y` and centred on `x`, seen from the front and a little above: a pale tub with a lid of `color` clipped down on it, `label` written on the lid in marker (`null` or `""` for none). `open: true` lifts the lid off and leans it behind the tub, its clips standing out and the label upright. `part: back` draws what lies behind a figure sitting in the open tub (the lid, the tub's inside and its back rim) and `part: front` what hides it (the tub's front and lip): put `back` in `under` and `front` in `over` with the same keys, and a figure between them sits in the box)

```yaml
under:
  - {type: fridge, x: 250, open: true}
  - {type: lunchbox, x: 430, y: 330, w: 120, open: true, label: TOM, part: back}
figures: [{who: octavia, x: 430, y: 262, s: .3}]
over:
  - {type: note, x: 236, y: 190, text: GULA, rot: -6}
  - {type: lunchbox, x: 430, y: 330, w: 120, open: true, label: TOM, part: front}
```

For a lottery, of our own design, with no lottery's name or logo:

- `lottery_ticket`: `x`, `y`, `w`, `number`, `rot`, `color` (a ticket `w` wide (default 90), centred on (`x`, `y`) and turned `rot` degrees: a stub of `color` with a star, and its `number`. The number is one to five digits **in quotes**, `number: "01230"`: YAML reads a bare `01230` as another number and drops a leading zero, so a bare number is refused. `null`, the default, prints rules where the number would be. The market's queue ticket is `ticket`.)
- `kiosk`: `x`, `y`, `w`, `sign`, `color`, `awning` (a lottery kiosk standing on `y` (default 425) and centred on `x`, its booth `w` wide (default 180, a little under a figure's height across and a little over it high): a booth of `color` with a striped `awning`, a board on its roof lettered with `sign` (default `LOTERÍA`, up to 24 characters; `null` leaves it blank, and a number or `true` letters as YAML read it), rows of tickets clipped up in its window and a hatch to buy at.)
- `television`: `x`, `y`, `w`, `screen`, `number` (a flat television `w` wide (default 170), its foot standing on `y` and centred on `x`. `screen: draw`, the default, shows a lottery draw: a curtain, two wire drums of small balls and, with a `number` (quoted digits, as a ticket's), that number as a row of balls. `screen: "off"` is dark glass, and needs its quotes: YAML reads a bare `off` as false.)

```yaml
under:
  - {type: kiosk, x: 200, sign: EL DÉCIMO}
  - {type: television, x: 480, y: 330, number: "01230"}
figures:
  - {who: decimo, hold: [[lottery_ticket, 1], [lottery_ticket, 2]], gaze: reader}
over:
  - {type: lottery_ticket, x: 100, y: 100, number: "01230", rot: -6}
```

For a home at Christmas (with the `living_room` background, or any other):

- `fir_tree`: `x`, `y`, `s`, `state`, `rot`, `color` (a Christmas tree a little taller than a figure at `s` 1 (from 0.05 to 10), its trunk standing on (`x`, `y`), by default on the floor, and the whole turned `rot` degrees clockwise about that point. `state: dressed`, the default, hangs baubles and swags of tinsel on it and tops it with a star; `bare` is the tree in its pot; `netted` binds it up in a net as it is sold, with no pot, to be carried: put it in `under`, turned with `rot`, and a figure drawn over it carries it under an arm; `fallen` lays the dressed tree on its side, its tip to the right, with its star and five baubles on the floor round it. `color` is the needles' green)
- `cat`: `x`, `y`, `s`, `pose`, `facing`, `color` (a cat on the floor at (`x`, `y`), or on a sill or a fallen tree, about a quarter of a figure's height at `s` 1 (from 0.05 to 20): a coat of `color`, ginger by default, with darker stripes and a pale chest and muzzle. `pose: sit`, the default, sits upright and watches; `crouch` lies flat with wide eyes, its ears back and its tail straight out, about to pounce; `wash` sits licking a lifted forepaw, eyes shut. `facing` turns it `right`, the default, or `left`)
- `sofa`: `x`, `w`, `seat`, `back`, `cushions`, `color` (a sofa seen from the front, `w` wide (from 120 to 2000, default 300) and centred on `x`, on short feet on the floor, with a padded arm at each end. It has `cushions` cushions (a whole number from 1 to 4, default 2) on its back and as many on its seat; the top of the seat is at `seat` (default 384, at most 385) and the top of the back at `back` (default 290, at least 30 above the seat). Put it in `under`: the default seat takes a figure at `s` 1 with `legs: sit` on `ground: 425`, its hips over a seat cushion; a smaller figure sits on it with `y` set instead, its feet off the floor. `color` is the upholstery, rust red by default)

```yaml
background: {type: living_room, door_x: 520, window_x: 90}
under:
  - {type: fir_tree, x: 170, state: fallen}
  - {type: sofa, x: 470, w: 240}
over:
  - {type: cat, x: 330, y: 398, s: 1.2, pose: wash}   # sitting in the branches
```

For a park (with the `park` background, or any other):

- `bench`: `x`, `y`, `w`, `s`, `color` (a park bench seen from the front, `w` wide (from 80 to 2000, default 220) and centred on `x`, its iron legs on `y` (default 425), drawn `s` times its size (up to 4): slats of `color` for its back and seat, and a curled arm at each end. Put it in `under`: a figure at the same `s` with `legs: sit` and the bench's `y` as its `ground` sits on it. The top of its back is 92 × `s` above `y`, for a figure with `legs: crouch` to perch on)
- `tree`: `x`, `y`, `h`, `w`, `color`, `seed` (a broad-leaved tree standing on `y` and centred on `x`, `h` high (default 300) with a crown `w` wide (default 190), each from 20 to 5000. Its leaves are `color`, lighter at the upper left and darker at the lower right; `seed`, a whole number, picks its outline)

```yaml
background: {type: park, horizon: 185}
under:
  - {type: tree, x: 228, y: 226, h: 140, w: 116, seed: 2}
  - {type: bench, x: 200}
figures:
  - {who: lucia, x: 200, yaw: 40, ground: 425, legs: sit}
```

For a race between hovercraft, each of our own design, with no maker's, game's or company's design, name or livery:

- `hovercraft`: `x`, `y`, `s`, `build`, `facing`, `tilt`, `color`, `spray`, `charge`, `fall`, `drop`, `blueprint` (a hovercraft seen from the side, about 240 wide at `s` 1 (from 0.05 to 20), centred on `x` with its foot on `y` (default 425), its bow to `facing` (`right`, the default, or `left`), turned `tilt` degrees about that foot (from -180 to 180), bow down when positive. `build: real`, the default, is one on a black skirt, with a cabin forward and a ducted propeller aft; `spray: true` puts it in a cloud of spray. `build: plank` is a plank with a fan stuck under each end, a steering stick, and a battery showing `charge` cells of three lit (a whole number from 0 to 3, default 3): the last cell is red, an empty battery is struck through, and the fans blow while any charge is left. `build: boat` is a boat in the water, its waterline on `y`, with a fan hung from a post over its deck, blowing down. `color` is the hull's colour, or the plank's. `blueprint: true` draws any build as a white line on blueprint paper, `#2B5C9E`, to go on a `plain` background of that colour. `fall: true`, with `build: plank` only, drops the plank `drop` down the scene (default 150, from 0 to 4000) within 2 s, where it goes under and leaves a splash; a click on the panel runs it again, and a PNG shows it before it falls, with streaks above it. `spray` with any build but `real` is an error)

```yaml
under:
  - {type: hovercraft, x: 300, y: 260, build: plank, charge: 0, tilt: 22, fall: true, drop: 85}
```

For a launch site, of our own design, with no company's name, logo or livery:

- `launch_tower`: `x`, `y`, `h`, `side`, `ship`, `drop`, `catch`, `color`, `hull` (a lattice launch tower standing on `y` (default 425) and centred on `x`, `h` high to its cap (default 330, from 10 to 4000), in `color`, with two arms reaching to `side` (`right`, the default, or `left`), seen from the side as a pair of chopsticks, and a launch mount under them; the arms and the rocket scale with `h`. `ship: none`, the default, leaves the arms open and empty. `ship: coming` puts a rocket of `hull` between the open arms, its engine lit, `drop` above where they would hold it (default 110, from 0 to 4000, measured on a tower of the default height). `ship: caught` shuts the arms on it, the flame out. `catch: true`, with `ship: coming` only, brings the rocket down and shuts the arms on it within 4 s, and it stays caught; a click on the panel runs it again, and a PNG shows the rocket coming)

```yaml
under:
  - {type: launch_tower, x: 250, ship: coming, drop: 90, catch: true}
```

For a city at night (with the `city` background, or any other), of our own design, and for weather:

- `neon`: `x`, `y`, `text`, `color`, `size`, `vertical`, `frame`, `back` (a neon sign centred on (`x`, `y`): `text`, up to 40 characters and the strip's own words (quote a number or a time, `"24:00"`, which YAML reads as a number and the prop refuses), in glowing tubes `size` high (default 30, from 4 to 400), lettered in Bangers. `color` is `magenta` (the default), `cyan`, `amber` or `acid`, the four inks the `cyberpunk` style keeps lit, or a hex colour, which that style tones like any other. `vertical: true` stacks the letters down a wall. `frame` puts a tube round the words and `back` a dark board behind them; both are on by default)
- `rain`: `intensity`, `slant`, `seed`, `color`, `splash`, `ground` (rain over the scene from x -700 to 1320 and y -300 to 700, enough for a page-wide panel at zoom 0.65 with its camera near x 310: `intensity` from 0, none, to 1, a downpour (default 0.5), falling `slant` degrees off the vertical, from -60 to 60 (default 12, blown to the right as it falls), in `color`, two depths of streak with the far ones finer. `splash`, on by default, rings the ground where drops land, at `ground` (default 425). `seed` scatters it. A prop in `over` rains on one panel; to rain on several, and over their figures, put it in a page [layer](#layers) above them: `layers: {rain: {z: 25, panels: [3, 4], items: [{type: rain}]}}`)
- `lighting`: `kind`, `x`, `y`, `to`, `w`, `side`, `spread`, `reach`, `color`, `colours`, `strength`, `dark`, `shade`, `dots` (a light and the darkness round it: see [Lighting](#lighting))
- `origami`: `x`, `y`, `s`, `fold`, `facing`, `color`, `printed` (a folded paper animal standing on (`x`, `y`), about 45 wide at `s` 1 (from 0.05 to 40): `fold` is `unicorn` (the default), `crane` or `frog`, looking to `facing` (`right` or `left`), in flat facets of paper `color` and two shades of it. `printed: true` folds it from a printed sheet, with rows of print on its largest facet)
- `skycar`: `x`, `y`, `s`, `facing`, `tilt`, `color`, `lights` (a flying car seen from the side, about 200 long at `s` 1 (from 0.05 to 20), its belly on (`x`, `y`) (default 310, 150) and its nose to `facing` (`right`, the default, or `left`), tilted `tilt` degrees, nose down when positive: a wedge of a cabin in `color` under a glass canopy, carried on four ducted fans, each with the cyan glow of an electric motor under it. `lights`, on by default, throws a headlamp's beam ahead. Our own design: no film's, game's or maker's vehicle, name or livery)

For a stage piano, of our own design, with no maker's name or logo, in a palette of its own:

- `stage_piano`: `x`, `y`, `s`, `color`, `stand` (a stage piano on its stand, seen from the player's side and a little above: the keys' near corner at `x` (default 330), the floor under it at `y` (default 425), and its length running away up and to the right, so its top shows, with the keys, a lit screen, buttons and knobs. It is drawn to a figure's size at `s` 1 (from 0.05 to 10): a figure sitting on a `chair` about 80 to its left, facing right, has the keys under its hands. `color` is its case, a hex colour; `stand: false` leaves the stand out)
- `pedals`: `x`, `y`, `s`, `color`, `metal` (a three-pedal unit lying on the floor in the same view: a low bar running away up and to the right, its near corner on the player's side at (`x`, `y`), by default (340, 425), and three pedals reaching left towards the player, the nearest the right foot's. `color` is the bar and `metal` the pedals, brass by default. Put it after the `stage_piano` in `under`, so it draws over the stand)
- `stage_panel`: `x`, `y`, `w`, `color`, `tile` (the piano's control panel seen from above, to fill a panel: `w` wide (default 420, from 20) and .62 of that tall, centred on `x` with its top edge at `y`. A screen of eight tiles, four to a row, with `tile` (a whole number from 1 to 8, default 1) the one picked out; knobs and lit buttons either side of it; the keys along the bottom edge)

```yaml
under:
  - {type: chair, x: 250}
  - {type: stage_piano, x: 326}
  - {type: pedals, x: 360, s: 1.4}
figures:
  - {who: tom, x: 250, ground: 425, legs: sit, yaw: 70, armA: [68, 30], armB: [62, 36]}   # hands on the keys
```

For a vector diagram, in scene coordinates as `shape` is:

- `lattice`: `x`, `y`, `step`, `dots`, `color`, `dot`, `width` (graph paper: lines `step` apart (default 40, from 10 to 500) and `width` thick (default 1.2, from 0.1 to 20), in `color`, one of each through (`x`, `y`), ruled well past the scene's edges. `dots: true` puts a bold dot, in `dot`, on every crossing. The crossing `i` steps right of (`x`, `y`) and `j` up is at `x + i*step`, `y - j*step`)
- `arrow`: `x`, `y`, `to`, `color`, `width`, `r`, `at`, `eyes`, `mouth`, `arms`, `face`, `dot` (an arrow as a character: from its tail at (`x`, `y`) to its tip at the point `to`, `width` thick (default 12, from 1 to 200), with a bold dot on the tail and a round face of radius `r` (default 13, from 4 to 500) a fraction `at` of the way along (default .6, from 0 to 1). The face and its stick arms stay upright however the arrow leans. `eyes` is `open`, `closed` or `wide`; `mouth` is `smile`, `flat`, `frown` or `open`; `arms` is `down`, `up`, `out` or `none`, or a pair `[left, right]`. `face: false` draws a bare arrow, and `dot: false` leaves the dot off. An arrow shorter than 1 is an error. It isn't a cast member: aim a balloon at its face with `tail_to`)
- `span`: `x`, `y`, `a`, `b`, `fill`, `stroke`, `opacity`, `width`, `dash` (the parallelogram that two arrows from (`x`, `y`) span, one to the point `a` and one to `b`. `fill` and `stroke` are hex colours or `none`, not both `none`; `opacity`, default .35 and from 0 to 1, is the fill's, so a lattice shows through; `width`, default 2 and from 0 to 100, is the outline's; `dash: true` dashes the outline, for a bound or a shape that was. A span that would draw nothing is an error: no fill, or one of `opacity` 0, with no stroke or one of `width` 0. With `a` and `b` on one line through (`x`, `y`) the span has no area and draws that line, once, between its far ends: a dashed bound, say. That includes `a` or `b` on (`x`, `y`) itself, which leaves the line to the other; both there is an error. It needs a stroke and a `width` above 0)

```yaml
under:
  - {type: lattice, x: 160, y: 380, step: 40, dots: true}
  - {type: span, x: 160, y: 380, a: [280, 340], b: [200, 260]}
over:
  - {type: arrow, x: 160, y: 380, to: [280, 340], color: "#8E5BD0"}                 # tip at (3, 1)
  - {type: arrow, x: 160, y: 380, to: [200, 260], color: "#2FA8A0", arms: up}       # tip at (1, 3)
balloons:
  - {text: "THAT'S OUR AREA.", at: [.7, .3], tail_to: [184, 308]}
```

In all three, `x`, `y` and each coordinate of a point (`to`, `a`, `b`) run from -10000 to 10000.

`s` draws `produce`, `meat` or `tequenos` up to 4 times its size (default 1), about (`x`, `y`): the middle of its foot for `meat` and `tequenos`, the left end of the crates for `produce`, which grow rightwards. Its ink lines keep their usual width, so the goods read in a medium shot without a close-up.

```yaml
background: {type: market, crowd: 24}
under:
  - {type: hams, x1: 330, x2: 610, y: 70}
  - {type: stall, x1: 300, x2: 640, top: 300, sign: CHARCUTERÍA}
  - {type: turno, x: 420, y: 200, number: 413}
over:
  - {type: meat, x: 470, y: 300}
  - {type: tequenos, x: 580, y: 300}
```

Any background or prop given as a mapping takes `degrade` (0 to 1) as well: it blurs and washes out, as a copy of a copy would.

```yaml
background: {type: cafe, degrade: .5}
over: [{type: table, x: 311, degrade: .5}]
```

It takes `saturate` too, from 0 (grey) to 1 (as drawn, the default): the share of its colour it keeps. Greying the background and most props leaves the colour on what the strip is about:

```yaml
background: {type: market, saturate: 0}
under: [{type: stall, saturate: 0}, {type: turno}]
over: [{type: tequenos}]
```

`recolour` swaps colours after an item is drawn: a mapping from a hex colour the item draws to the one wanted
in its place, each quoted, since an unquoted `#` starts a YAML comment. Every `fill` and `stroke` in that
colour changes, all at once, so `{A: B, B: A}` trades two colours. Three and six digits and either case name
the same colour. A colour the item doesn't draw is left out without an error. A `shape`'s gradient or
pattern fill has its colours swapped as a fill's are; `none` is never touched. A cast file's `recolour` is
drawn on its character sheet as in a strip.

```yaml
under:
  - {type: framed, x: 150}
  - {type: framed, x: 310, recolour: {"#F2C230": "#5FA8D8", "#E0862A": "#3B6FA8"}}   # the same print, its sitter blue
figures:
  - {who: octavia, recolour: {"#C0453A": "#5FA8D8"}}
```

It goes on a prop, a background given as a mapping, a panel figure, a cast entry or a layer. A figure takes
its layer's swaps, then its cast entry's, then its own, colour by colour. The swap comes before the strip
style, so `manga-bw` tones the new colours. To find the colours an item draws, render it and read the SVG's
`fill` and `stroke` values. Anything but a mapping of hex colours to hex colours is an error, as is one colour
given twice in two spellings.

### Lighting

`{type: lighting}` lights a scene and darkens what the light doesn't reach. In a panel's `over`, or in a page [layer](#layers) above the figures, it falls on them; in `under` it stays behind them. It mixes itself with what is drawn beneath it in its panel, so it needs no layer `blend`: its darkness and its tint are multiplied, which keeps ink black, and its beams are screened, as light glows in haze. `kind` picks the light, and each kind takes its own keys. A key its kind doesn't take is refused, and `null` means the default.

| `kind` | What it draws | Its keys, with their defaults |
|---|---|---|
| `below` (default) | a glow up from (`x`, `y`), such as a torch or a fire, dark from `reach` away | `x` 310, `y` 440, `reach` 380, `color` `#FFD98A`, `strength` 0.5, `dark` 0.8 |
| `spot` | a cone from a lamp at (`x`, `y`) to a pool `w` wide at `to`, with a half-lit rim | `x` 310, `y` -60, `to` the floor under the lamp, `w` 260, `color` `#FFD98A`, `strength` 0.5, `dark` 0.6, `dots` |
| `beams` | a fan down from (`x`, `y`), a beam for each of `colours` (1 to 12) over `spread` degrees (0 to 180), fading out at `reach` | `x` 310, `y` -60, `spread` 70, `reach` 640, `colours` red, cream and blue, `strength` 0.7, `dark` 0.4 |
| `wash` | light across the scene from `side` (`left`, `right`, `top` or `bottom`), `reach` from its lightest edge to its darkest, with (`x`, `y`) halfway | `x` 310, `y` 230, `side` `left`, `reach` 620, `color` `#FFD98A`, `strength` 0.5, `dark` 0.6 |

`strength` is how much of the light's colour falls, and `dark` how deep the darkness is, each from 0 to 1. `shade` is the darkness's colour, a near-black indigo (`#17142E`) by default. `x`, `y` and `to` lie from -5000 to 5000, `reach` from 10 to 5000 and `w` from 10 to 2000. The darkness covers the scene from x -2200 to 2820 and y -1300 to 1760, enough for a page-wide panel at zoom 0.25 with its camera near (310, 230); a placed group's `s` scales that box with the light.

`dots: true` draws a spot's darkness in the ink dots of a screentone: the dark tone with the light one on its rim for a `dark` of 0.5 or more, and the light tone alone below that; `shade` isn't used. `manga-bw` draws a spot so unless it says `dots: false`.

- Put `beams` in `under`: over the figures, they wash out faces and hair.
- `below` lights the whole scene. For a sinister face, give the figure `shadow: true` as well.
- In a layer that has a `clip`, an `opacity`, a `saturate` or a `degrade`, or a placed group that has one of the last two, a light is laid on without mixing and greys the ink. Give such a layer `blend: multiply`, or `blend: screen` for `beams`, which then lose their darkness.

```yaml
over: [{type: lighting, kind: spot, x: 330, to: [220, 425], w: 210}]           # one figure picked out
```

```yaml
under: [{type: lighting, kind: beams, colours: ["#FF4FA3", "#33D6E8", "#FFD23F"], spread: 90}]   # a pop concert
```

### Strip styles

`style` sets how a strip is drawn: `colour` (the default), `grey`, which is `saturate: 0`, `manga-bw`, `noir`, `ukiyo-e` or `cyberpunk`. It goes on the page, a panel, a background or prop given as a mapping, a panel figure or a cast entry. A string background (`background: cafe`) and a screen close-up take their panel's style. Balloons and captions keep their colour; an `sfx` prop takes its style like any prop. A panel's `line` (`clean`, `wobbly`, `ligne-claire` or `hatched`) draws the whole panel in a figure's [`line`](#cast): every person and cephalopod in it that names no `line` of its own, and under `ligne-claire` and `hatched` its background and props as well. `ligne-claire` evens their ink outlines to one fine width. `hatched` shades their fills by tone, on the side away from the panel's `light`: pen strokes on large shapes, a line pattern on small dark ones. A `shape`'s gradient is stroked where it is dark. A `painting`, `framed`, `greatwave` or `lighting` and a `page` prop's paper keep their own drawing, and an AI on a device takes no line. The page and an inset take no `line`.

A style may set the font its panels' balloons are lettered in: `manga-bw` sets `comic`, which a `font` on the page, the panel or the balloon overrides.

`manga-bw`, `noir` and `cyberpunk` redraw every colour an item paints by its lightness (Rec. 709 luma):

| Style | Fills | Strokes |
|---|---|---|
| `manga-bw` | white from 0.8 up, the light screentone from 0.4, the dark one from 0.3, ink below | white from 0.75 up, ink below |
| `noir` | light grey from 0.8 up, mid grey from 0.5, dark grey from 0.2, ink below; a strong red stays red, and lamplight (lit windows, streetlamps, headlights and floodlights) keeps its warm yellow | as fills |
| `cyberpunk` | pale indigo from 0.8 up, mid indigo from 0.5, deep indigo from 0.2, a blue-black below, which is its line as well; a strong red is drawn in neon magenta, and the four neon inks (magenta `#FF2E9A`, cyan `#22E0F0`, amber `#FFB52E`, acid green `#B6FF3C`) and lamplight are kept as they are, so give a sign or a light one of them to have it glow | as fills |

A `noir` room goes dark when its panel has a `light`, its own or the page's. An `office`, `cafe`, `bedroom` or `living_room` background is drawn a tone darker than in the table, and light through a window blind falls across it from the lit side in bars, where the room keeps the table's tones. A window's pale blue glass, or any other pale blue fill, lamplight and the red stay as they are. The bars are placed by the panel's frame, not by the room's window, so they may cross a window or a doorway, and fall on the background only: props and figures keep the table's tones. A wall set to a mid grey comes out darker still. `low_key: false`, on the page or a panel, keeps the room light; a panel's wins over the page's, and an inset takes its panel's.

```yaml
panels:
  - {style: noir, light: left, background: office}                  # dark, with the blind's light on the wall
  - {style: noir, light: left, low_key: false, background: office}  # the figures lit from the left, the room light
```

`ukiyo-e` prints an item in the inks of a woodblock print, the ones the traced great wave is drawn in (`greatwave` with `source: trace`): a cream paper, a warmer sky, a pale blue-grey, a wood pink, three greys, and a mid and a deep Prussian blue. A fill takes the ink nearest its colour, lightness counting twice as much as hue, so a green jumper and a brown one of the same lightness come out the same ink. A stroke takes the key block's blue-black, or the paper's cream if it is light (luma 0.75 or more). A figure drawn in it sits in the print as if cut on the same blocks, and the traced wave itself is unchanged by it.

A shape whose fill and outline both come out ink is outlined in white (`manga-bw`), mid grey (`noir`), the print's mid blue (`ukiyo-e`) or mid indigo (`cyberpunk`) instead, so black clothes and the arms over them read apart; a figure's hair keeps its ink outline. A limb's colour is toned as a fill. Two colours of one lightness come out the same, so give a figure's keys a colour of its own lightness where they must read apart. The screentone's dots are drawn at the item's own scale, so an item scaled down, or a camera zoomed out, draws finer dots.

Each item is drawn with the most specific setting it has:

1. its own `saturate`, for a background or prop;
2. its own `style`; for a figure, its panel entry's, then its cast entry's;
3. its panel's `style`;
4. the page's `style`;
5. `colour`.

A grey page with colour kept on the two things a strip is about:

```yaml
page:
  style: grey
cast:
  lucia: {from: lucia, style: colour}   # in colour in every panel
panels:
  - background: market
    under: [{type: stall}, {type: turno, style: colour}]
```

A figure's hair is `hairstyle`; `style: long` on a figure is an error that says so. A figure takes `style`, not `saturate`, which is an error on a figure or its cast entry.

### A drawn line

`hand`, from 0 (the default) to 1, redraws an item's lines as a pen held by a person would: each one swells and thins, wanders a little, and overshoots or stops short at a corner. Around 0.5 suits a whole strip. At 1 it is a loose sketch, where an outline can leave the edge of its colour.

```yaml
page:
  hand: .5
panels:
  - camera: [310, 230, 1]
    background: office
    under: [{type: table, x: 330, hand: 1}]   # looser than the rest
    figures: [{who: ana, x: 200, y: 330}]
  - camera: [310, 230, 1]
    hand: 0                                   # ruled, as without the key
    background: office
    figures: [{who: ana, x: 200, y: 330}]
```

It goes on the page, a panel, a background or prop given as a mapping, a placed group or a scatter, a panel figure or a cast entry, and the most specific one wins, as with `style`. An inset is drawn by its panel's. A layer takes none of its own. `null` is the key left out.

- **What it leaves alone.** Lettering, balloons, panel borders, screen close-ups, a `painting`, a `framed` print, a `greatwave` that is scanned or traced, and a `lighting` are untouched. So are a dashed line, one that is animated, and a shape under 5 px across on the page. An AI is redrawn only by a `hand` of its own.
- **With the other lines.** It works on the finished drawing, so it goes with every `style` and every `line`. Under `line: hatched` the strokes of the hatching taper to a point.
- **On the page.** A line strays as far in pixels at any camera zoom. Short lines, such as a brow or a mouth, stray less, so a face keeps its expression.
- **The same each time.** A line comes out the same on every render. Lines that differ stray differently, and a scatter's copies stray alike. A prop that is moved or changes shape may be drawn afresh.
- **Size.** The SVG grows, to about twice its size for a typical strip and nearly five times for one of many small drawings. Graph paper grows most, since each of its rules becomes a stroke: a strip drawn mostly on `lattice` goes from 35 KB to 473 KB at 0.6.

To add one, write a function in `scenes.py`, or in a module it imports as it does `market.py`, taking keyword arguments and returning an SVG string, then register it.
