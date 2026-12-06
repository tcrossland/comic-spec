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
