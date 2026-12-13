---
name: comicspec-palette-style-checks
description: Checks for strip-style palettes (palette.py, spec._styled): idempotence with keep, leftover colours, doc claims about what a style reaches, screentone legibility
metadata:
  type: project
---

First noted 2026-12-06 (feat/0-9-0, manga-bw and noir). Re-check the code's shape before trusting a detail.

**Idempotence claim.** `recoloured`'s comment says twice equals once. True with `keep` empty; false with a figure's `keep` (hair): the first pass leaves the hair's outline ink, the second sees fill INK (no longer in `keep`) and adds the keyline. Probe: monkeypatch `spec.recoloured` to apply twice and compare over every spec in both styles (20 diffs on 2026-12-06, all hair). It is harmless while `_styled` runs once per item; check no new path styles markup twice (layer items go `_drawn` then `_treated`, which only saturates).

**Leftover colours.** Set `page.style`, pop each panel's `style`, `to_svg`, then list hex fill/stroke that are not white, ink or palette outputs. Expected leftovers: the page paper (#141418, #F4F1EC) and lettering. Items with their own `style: colour` (maravillas) keep colour by design. Pop item-level styles too if testing a whole page.

**Doc claim "Balloons, captions and SFX keep their colour in every style"** (spec-format, Strip styles). `type: sfx` is a prop and goes through `_drawn`, so manga-bw tones it (BIP-BIP in bici) and noir greys it unless red. Only panel balloons and captions are exempt.

**Screentone and text.** Light text on a dark-but-not-ink fill (a sign: fill #1F3A5F luma .215, ink #F4F1EC) comes out white on the dark dot tone and is hard to read in manga-bw; noir reads fine. Render the port panel with `page.style` set and look at 2x.

**even_lines inks.** For figures `_shot` passes the palette's stroke of each ink minus white; the noir keyline (#8A8A8E) is not in it, so keyline strokes scale with zoom while ink strokes stay even. Check a zoomed panel if a keyline looks heavy.

**Renders for looking.** `spec.load(path)`, set `["page"]["style"]`, `spec.to_svg`, then `rsvg-convert -w 1400` with `PANGOCAIRO_BACKEND=fc FONTCONFIG_FILE=<repo>/fonts/fonts.conf`. The scratchpad is crowded; use a fresh subfolder.

**ukiyo-e and the tracer (reviewed 2026-12-06).** `palette.py` loads `traced("great-wave","low")` at import (a missing JSON breaks the whole package; cost is small). `ukiyo_e` is idempotent over 3000 random colours and through `recoloured` with the keyline; it matches ink hex case-sensitively (a lowercase ink-coloured stroke goes to the line colour once, then settles). Probe recipe for new item keys: loop nan/inf/True/None/"a"/[] over each key; all were refused. `scripts/trace_art.py` `--check` for great-wave (~55 s) and mona-lisa (~30 s) download their sources and pass; run them rather than trusting a record. `read_ppm` loops forever on a header cut off before its last token (`b"P6 2 1"`).

**STYLE_FONTS (reviewed 2026-12-09, Stage 6).** `spec._font` is the one resolver (balloons, lint, mobile and fonts_css all go through `_balloons`/`fonts_css`); a `null` style or font raises as on main. Probe recipe: a scratch `git archive` of main under the scratchpad, run one probe script against both `src` trees (PYTHONPATH). Mutation harness: a Python script that rewrites a copy of `spec.py` per mutant. Comments that say "kalam (default)" lag a new fall-through: `lettering.py` module docstring and the `spec-format.md` page-example line.

**Shape gradient ids (reviewed 2026-12-13, feat/v021-gradients).** `shape.named` re-hashes `fill<12 hex>` gradient ids after `swapped` and `regraded`, renaming `url(#old)` with sequential `str.replace`: two gradients in ONE item whose ids trade places (same geometry, stop colours swapped by a `{A: B, B: A}` recolour) end up both pointing at one id. Probe: two shapes with reversed stops, swap mapping with values in the stops' own case (mapping values are written verbatim, so upper-case values change the hash and hide the bug). Mobile `m-` prefixing runs after render on finished SVG, so it is safe. Non-hex `fill` colours are refused by `_hex`, so no markup injection. Probe scaffolding: a spec outside the repo needs a `cast` symlink beside it.
