---
name: comicspec-garment-checks
description: "Review probes for a new garment or layer on a person (coat): skirt and seat poke-out, lean, shadow and hatched, cast-colour with a null kind"
metadata:
  type: project
---

First noted 2026-12-22 (feat/nueve, `coat` in figure.py). Re-check the code's shape before trusting a detail.

A new garment is tested for "draws and parses" at every yaw and style, which sees none of these. Render a probe
sheet (call `figure()` in a row, `rsvg-convert` it) with:

- `skirt: true` and each `shape` preset, with and without a skirt: the skirt's flare and the torso's `seat` curve
  are wider than a coat drawn from `widths()` and showed behind it at every yaw, in a shipped strip.
- `lean: ±20, ±34`: parts inside the lean `rotate` group swing off the legs, which stay upright.
- `shadow: solid` with `light:`, and `line: hatched`: a new shape needs its own `inked(...)`; sleeves get it
  from `limb`, a torso overlay doesn't.
- A cast entry setting the garment and its colour, then a panel figure setting the garment `null`.

In the strip, crop every figure wearing it at 4x to 6x behind the legs.

Poses (2026-12-22): `sitting()` counts a kneel with a thigh past 45 degrees, so the coat loses its skirt; a kneel on
both knees (thigh under 45) hangs the hem below the ground line.

Garment tests pass without their fix; mutate each one (scratch copy from `git archive`, `PYTHONPATH` at it):
- `<clipPath` counts against the plain figure: limbs add their own. Compare with the same light and no coat.
- `seat` alone changes only `seat_d`; the torso's curve needs `shape: hourglass`.
- A mac's flare clamp only matters near yaw 0.

**A coat is two filled paths on one `d`** (torso, then coat), which passes that pair limbs by can misread: `geometry.PAIR`
(`layout.even_lines`, wobble, `_CLEAR`) and `palette.LIMB` (`recoloured`). A fix to one needs the others checked. At
90cf032 (2026-12-31) `even_lines` was fixed, but `LIMB` still gave the pair limb colours, so under `ukiyo-e` the coat
and torso lines weren't ink and didn't narrow. Probe each palette style at zoom 2.5 and `coat_colour: "#1E1A16"`.
At ce74a9c (2026-12-31) the coat/limb test told the two apart by fill-vs-stroke and by equal widths, so an ink-coloured
coat under a palette, and a dark mac (widths 2 and 1.4), still read as limbs. Probe long and mac, every `PALETTES` style,
`coat_colour` exactly `INK` as well as other darks: a test with default colours passes. A fix comparing the two paths'
fills must allow for the zero-width `stroke="none"` overlays in bici and siete.

**A body-size key** (2026-12-31, `build`; re-check). Bare legs under a skirt aren't drawn from `girths()` but from
`bare_leg()` (the `skirt_leg` lambda and `posed_leg_drawn`'s shin), since 92a56c0. Render `skirt: true`, standing and
sitting, for any key that claims to thicken limbs.

**`null` with its own meaning** (2026-12-31, `coat: suit`; re-check). `spec._figure_keys` applies `null_default` before
`figure()` sees a key, so a `null` on a key with a non-None default (`bottom: null` meaning "the suit's cloth") works
when `figure()` is called directly and not from a spec or sheet. Probe any documented `null` through `to_svg` with a
cast entry, a panel figure and a `from:` file, not only `figure()`. Also render `skirt: true` sitting with any leg
decoration: `posed_leg_drawn` draws the skirt's thigh as a limb, so it gets what trousers get.
Since 35c862d (2026-12-31) `_figure_keys` leaves a person's `bottom` out of those defaults; the probe still applies
to any other such key.
