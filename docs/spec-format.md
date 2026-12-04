# Spec format

A spec is YAML (or JSON). Top level:

```yaml
title: Raccord / Continuity
subtitle: Anime · tiers, slanted gutter, borderless panel
lang: es                 # html lang attribute
alt: One-sentence description of the strip (used as the SVG's aria-label)
page: {...}
cast: {...}
panels: [...]
```

## page

```yaml
page:
  width: 1216            # art width in px
  gutter_x: 16           # gap between panels in a tier
  gutter_y: 22           # gap between tiers
  background: "#141418"  # page colour (shows in gutters and behind borderless panels)
  border: "#F4F1EC"      # panel border colour
  border_width: 3
  tiers:
    - h: 290             # tier height at the left edge
      dy: 40             # bottom edge drops 40px across the page (negative rises): irregular tiers
      panels:
        - {w: 0.56, slant: 26}      # w = fraction of the tier; slant tilts the right-hand gutter
        - {w: 0.44, border: false}  # borderless
```

Panels are numbered left to right, tier by tier, and `panels:` below must list exactly that many.

## cast

Named base poses. Each panel's figures start from a cast entry and override any key.

A cast entry can pull a character's look from a file with `from:`, so the same character looks the same in every strip. The entry's own keys override the file's:

```yaml
cast:
  lucia: {from: lucia, x: 238, y: 330, yaw: 55}   # cast/lucia.yaml, placed and posed for this strip
```

`from: lucia` reads `lucia.yaml` from the first `cast/` folder found in the spec's folder or any folder above it, nearest first. A strip in `specs/` sees the shared characters in the root `cast/`.

**Private characters.** Characters and strips you don't want published go in a `private/` folder at the root, which `.gitignore` excludes; make it a git repository of its own. It mirrors the root layout: `private/cast/` for characters, `private/specs/` for strips. A strip in `private/specs/` finds `private/cast/` first, then the shared `cast/`, so it can use both. Render it to `private/out/`:

```bash
.venv/bin/comicspec render private/specs/my-strip.yaml -o private/out/
```

| key | values | notes |
|---|---|---|
| `x`, `y`, `s` | numbers | hip position in scene space, scale |
| `ground` | number | place the figure so its lower shoe rests on this scene y, whatever `s` is; overrides `y`. Lets a figure shrink across panels without floating |
| `yaw` | degrees | body: 0 reader, 90 right, -90 left, 180 back |
| `hyaw` | degrees | head; defaults to `yaw` |
| `tilt`, `lean` | degrees | head roll; upper-body lean about the hips |
| `armA`, `armB`, `legA`, `legB` | `[upper, bend]` | screen degrees, 0 = down, 90 = right, 180 = up |
| `skin`, `hair`, `top`, `bottom`, `shoes`, `iris` | colour or `url(#t1)` / `url(#t2)` screentone | |
| `style` | `short`, `long`, `pony`, `spiky` | |
| `fringe`, `glasses`, `skirt`, `blush`, `sweat` | booleans | |
| `eyes` | `open`, `wide`, `happy`, `closed`, `narrow` | |
| `brows` | `neutral`, `up`, `angry`, `worried` | |
| `mouth` | `smile`, `open`, `o`, `flat`, `frown` | |
| `hold` | `[mug, A]`, `[glass, B]`, `[cigarette, A]`, `null` | object in hand A or B; a cigarette points the way the figure faces, with smoke rising off it |
| `cutout` | `edge`, `back` | paper-thin profile; flat cardboard back with a stand |

## panels

```yaml
- camera: [312, 248, 1.5]          # scene point at the panel centre, zoom
  background: {type: cafe, hour: 4, minute: 10}   # or a name, or `none`
  under: [ {type: focus, cx: 250, cy: 230} ]      # props drawn behind figures
  figures:
    - {who: lucia, top: "#3C6FB0", eyes: happy}   # `id:` if the same cast member appears twice
  over:  [ {type: table, x: 310} ]               # props drawn in front
  balloons:
    - text: "Muy bonita...pero nada encajaba."
      at: [0.34, 0.17]       # balloon centre as fractions of the panel's bounding box
      width: 170             # wrap width in px
      speaker: lucia         # tail aims at this figure's mouth
      # tail_to: [x, y]      # or aim at a scene point
      # offpanel: [0, 0.5]   # or run the tail to the border with a squink
      kind: normal           # normal | small | burst | dashed
      size: 14
  captions:
    - {text: "Entre viñetas.", at: top-left, width: 150, fill: "#fff", italic: true}
```

`at` for captions is a corner (`top-left`, `top-right`, `bottom-left`, `bottom-right`, `top-center`, …) or `[fx, fy]`.

Caption keys: `text`, `at`, `width` (px, or a fraction of the panel's width when 1 or less), `height` (the box's maximum height, px or a fraction of the panel's height; the box hugs shorter text), `fit: true` (shrink the text until it fits `height`), `size`, `fill`, `italic` (default true). `*word*` in a caption is bold italic, as in balloons.

```yaml
captions:
  - {text: "A woman on a beach at sunset...", at: top-left, width: .85, height: .97, fit: true, size: 40, italic: false}
```

## Backgrounds (`scenes.BACKGROUNDS`)

- `cafe`: `stripes`, `hour`, `minute`, `plant`, `wall`, `awning`
- `stage`: `spot_x`, `wall`
- `plain`: `color`
- `beach`: `sun_x`, `horizon`, `shore`, `sky`, `glow`, `sun`, `sea`, `sand` (a sunset; drawn wide enough for very wide panels)
- `none`

## Props (`scenes.PROPS`)

- `table`: `x`, `top`
- `focus`: `cx`, `cy`, `color`, `opacity` (manga speed lines)
- `floor_glow`: `x`, `rx`, `color`, `opacity`
- `strut`: `x1`, `y1`, `x2`, `y2`
- `gloom`: `xs`, `y`, `length`
- `motion`: `d` (SVG path), `color`, `width`
- `text`: `x`, `y`, `lines`, `size`, `color`, `font`
- `sfx`: `text`, `x`, `y`, `size`, `rot`, `fill`

To add one, write a function in `scenes.py` taking keyword arguments and returning an SVG string, then register it.
