# Plan: Autorretrato con gafas, a parody of a pop-art parody   (approved 2026-12-05)

**Status:** done (2026-12-05)

## Goal
A four-panel strip parodying a pop-art remix of a Renaissance portrait: Valeria has taken home Maravillas's octopus, which copies the remix's pose in aviators with a tequeño held like a cigar, and in the last panel finally blends into a collage, leaving only the aviators and the steaming tequeño. The renderer gains aviators, a held tequeño, coloured rorschach blots, a `collage` background and a `framed` print prop.

**Originality.** The strip nods to the portrait's pose (three-quarter, folded hands, long centre-parted hair, a half-smile), never its face or landscape, and copies nothing of the remix's collage or lettering; collage letters are generated strokes that spell nothing. Tracked files name the genre ("a Renaissance portrait", "a pop-art remix"), not the title.

**Deviation (Stage 6, 2026-12-05).** Asked for a closer likeness to the remix, the `framed` sitter now follows the public-domain portrait more closely: a bust filling the print, veil, gathered neckline, folded hands, and the remix's posterised yellow-orange skin, gold rims, cigar and darker, drippier collage. The remix's own lettering and collage layout stay out, and the collage letters still spell nothing. Under the loosened Originality rule (f37cb00) the public-domain portrait may be redrawn; the remix, still in copyright, is alluded to (aviators, a cigar, a posterised palette over a street collage), each drawn our own way, and nothing of it is reproduced. The review's Warning on likeness, made against the old rule, is settled by that.

**Deviation (Stage 6, 2026-12-05).** The story changed: the octopus hides in the print's collage from panel 1, takes the sitter's aviators (`framed` gains `glasses` and `iris`, so in panel 3 she looks out with Valeria's eyes), and in panel 4, a close-up of the print, it is back in the collage wearing them. The handbag peek and the collage photo are gone.

## Out of scope
- Insets at arbitrary positions; animating the blots; a cast file for the octopus; re-rendering Maravillas.

---

## Stage 1 — aviators   [done]
- [x] `glasses: aviator` draws dark teardrop lenses with a glint and a brow bar above the bridge, covering the eyes; on people and cephalopods — files: `src/comicspec/figure.py`
- [x] `glasses` refused unless true, false or `aviator`, in `expression_checked`
- Acceptance: a person and an octopus at four yaws looked at; tests for drawing and the refusal.

## Stage 2 — a held `tequeno`   [done]
- [x] A golden roll with a cheese end, held as a cigarette is, steam rising straight up via `RISES` — files: `src/comicspec/held.py`
- Acceptance: drawn in each hand and on a cephalopod's arm; tests.

## Stage 3 — `pattern_colours`   [done]
- [x] Each mirrored pair of blots takes a colour from the list, by the seed; refused unless a non-empty list of hex colours — files: `src/comicspec/cephalopod.py`
- Acceptance: tests; an octopus disguised against a collage looked at.

## Stage 4 — the `collage` background   [done]
- [x] `collage.py`: `_collage(box, rng, palette, scale)` draws torn blocks, drips and pseudo-letters inside a box; `collage(seed, palette, base, letters)` registered in `BACKGROUNDS`
- Acceptance: two seeds looked at; validation tests; the letters spell nothing.

## Stage 5 — the `framed` print prop   [done]
- [x] `framed(x, y, w, h, seed, frame, mount, sitter)`: a wooden frame, a mount, a small collage and a generic pop-art sitter bust; registered in `PROPS`
- Acceptance: looked at at two sizes; validation tests.

## Stage 6 — the strip   [done]
- [x] `specs/autorretrato.yaml`, rendered and looked at panel by panel; examples; README line
- Acceptance: the DoD visual list at 2x for each panel.

## Docs and close
- [x] `docs/spec-format.md`, CLAUDE.md layout (`collage.py`), CHANGELOG
- [x] DoD commands; `minnel:code-reviewer` (Sonnet) on `feat/maravillas-faces` + `feat/autorretrato`: no Critical; four Warnings fixed in 2ac6399 and e083353, re-review clean

## Corrections
- Stage 6: the octopus's folded arms and a cigar arm rising from its base both crossed its mouth, since the face sits low on the mantle; the fold was dropped and the cigar comes in from the side. A full-panel disguise couldn't hide a flat-skinned octopus in a busy collage; a wider shot makes it a hidden picture instead.
- Stage 3: picking blot colours from the shapes' random stream moved the blots when colours were added; caught by a test, fixed with a stream of its own.
