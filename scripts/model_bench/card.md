# comicspec: a reference card

comicspec renders a YAML spec to a comic strip. A spec has `title`, `lang`, `alt`, `page`, `cast` and `panels`.

## An example (a different strip)

```yaml
title: Putting It Up
lang: en
alt: "One sentence describing what the strip shows."
page:
  width: 1216
  gutter_x: 16
  gutter_y: 20
  background: "#141418"
  tiers:                      # rows of panels; each w is a share of the row
    - h: 340
      panels: [{w: .6}, {w: .4}]
cast:
  ana: {hairstyle: long, hair: "#3A2A1E", top: "#B0483C", bottom: "#3A3A44", y: 330}
  ben: {shape: masculine, hairstyle: short, hair: "#6A4A2E", top: "#3D4A5C", bottom: "#3A3A44", ground: 425}
panels:                       # in reading order, one per panel of the tiers
  - camera: [310, 262, 1.0]   # scene point at the panel's centre, then zoom
    background: &room {type: living_room, door_x: 520, window_x: 90}
    under:                    # props behind the figures
      - {type: chair, x: 500, facing: left}
      - {type: cat, x: 30, s: .9}
    figures:
      - {who: ana, x: 240, yaw: 55, hyaw: 50, eyes: happy, mouth: open, armA: [50, 100], armB: [40, 110]}
      - {who: ben, x: 500, yaw: -60, hyaw: -50, legs: sit, eyes: half, mouth: flat, hold: [mug, B], armB: [-40, -90]}
    over:                     # props in front of the figures
      - {type: shape, points: [[190, 255], [290, 255], [290, 325], [190, 325]], fill: "#F6F1E4", stroke: "#2A2A2A", width: 1.5}
    balloons:
      - {text: "LOVELY TREE!", at: [.2, .2], width: 130, speaker: ana}
      - {text: "NO.\nI THOUGHT THE\nLIVING ROOM.", at: [.6, .2], width: 140, speaker: ben}
  - camera: [215, 235, 1.5]
    background: *room
    figures:
      - {who: ana, x: 270, yaw: 20, eyes: wide, mouth: wavy, brows: worried}
    balloons:
      - {text: "...", at: [.72, .2], speaker: ana, kind: small}
      - {text: "WHAT?", at: [.3, .3], width: 90, offpanel: [0, .4]}   # a speaker out of shot: no `speaker`, the tail runs to the border point
```

## Scene space and the camera

- The scene is about 620 wide and 460 high. The floor is at y = 425. A standing adult's hips are at y = 330 (`y: 330`), the head near y = 215 and its top near y = 190.
- `camera: [cx, cy, zoom]` puts scene point (cx, cy) at the panel's centre. At zoom 1 a panel shows as many scene units as it has pixels; at zoom 2, half as many. A close-up of a head is a zoom of about 1.8 centred a little above the head.
- A child is drawn with `s` below 1 and `ground: 425` (feet on the floor, whatever `s` is). At `s: 0.72` the head is near y = 265.
- A seated figure: `legs: sit` and `ground: 425`, on `{type: chair, x: <the figure's x>, facing: left}` in `under`. Seated, an adult's head is near y = 245.

## Figures

Each panel figure names a cast entry with `who` and may override any key.

- `x`, `y` (hips) or `ground`, `s` (scale).
- `yaw` (body) and `hyaw` (head): 0 faces the reader, 90 right, -90 left.
- `armA`, `armB`: `[upper, bend]` in screen degrees: 0 down, 90 right, 180 up, -90 left. Facing right, arm A is the near arm; facing left, arm B is. A raised near arm crosses the face.
- `pose`: `point`, `wave`, `shrug`, `arms-crossed`, `facepalm`, `hands-on-hips`.
- `legs`: `sit`, `floor`, `crouch`, `cross-legged`.
- `hold`: `[object, hand]`, hand `A` or `B`; objects include `mug`, `phone`, `pencil`.
- `eyes`: `open`, `wide`, `happy`, `closed`, `narrow`, `dot`, `half`, `stare`.
- `brows`: `neutral`, `up`, `angry`, `worried`, `sly`.
- `mouth`: `smile`, `open`, `o`, `flat`, `frown`, `grin`, `wavy`, `smirk`.
- `gaze`: `left`, `right`, `up`, `down`.
- `marks`: a list of `shock`, `gloom`, `blush-lines`, `vein`. `sweat: true`, `blush: true`.
- Look: `hairstyle` (`short`, `long`, `pony`, `spiky`, `wavy`, `quiff`), `hair`, `skin`, `iris`, `top`, `bottom` (hex colours), `shape: masculine`.

Any other value for these keys is an error, and so is an unknown key.

## Backgrounds and props

- `{type: living_room, door_x: N, window_x: N}`: a room on a snowy night with a doorway and a window; `door: false` or `window: false` leaves one off.
- `{type: chair, x, facing: left|right|front}`: an office chair.
- `{type: fir_tree, x, s}`: a dressed Christmas tree standing on the floor.
- `{type: cat, x, y, s, pose: sit|crouch|wash, facing: left|right}`: a ginger cat, on the floor by default.
- `{type: shape, ...}`: one-off art in scene coordinates. Either `points: [[x, y], ...]` (a closed polygon) or `d: "M..."` (SVG path data starting with M, plain numbers), moved by `x`, `y` and scaled by `s`. `fill` and `stroke` are hex colours or `none` (not both `none`), `width` the stroke's. There is no lamp, paper or eye prop: draw them with shapes. An eye is `d: "M-9 0q9-9 18 0q-9 9-18 0z"` with a pupil `d: "M-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0z"`, each placed with `x`, `y`.
- YAML anchors (`&name`, `*name`, `<<: *name`) repeat an item.

## Balloons

- `text`, `at: [fx, fy]` (the balloon's centre as fractions of the panel), `width` (wrap width in px), `speaker` (a cast name: the tail aims at the mouth).
- Capitals. `\n` in a double-quoted string breaks a line. `*WORD*` is emphasis. An ellipsis is three full stops.
- `offpanel: [fx, fy]` in place of `speaker` for someone out of shot. `speaker` must be a figure in the panel.
- First speaker top-left. Keep a balloon at least 8 px inside its panel and well clear of the speaker's head: the renderer warns about a tail that ends on a head and a balloon that touches the border.
