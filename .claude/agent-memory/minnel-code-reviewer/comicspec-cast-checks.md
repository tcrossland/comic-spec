---
name: comicspec-cast-checks
description: Checks for branches that add shared cast files in comicspec: sheet cmp recipe, distinctness by stacked expression rows, card pose layering, unstated genders, private-notes overlap, real-name collisions, backlog cast items
metadata:
  type: project
---

Checks for new `cast/*.yaml` files with sheets in `examples/cast/` (first noted 2026-12-05, feat/new-cast: Nuria, Priya, Alba; re-check the code's shape before trusting a detail).

**Sheet matches the committed one.** `comicspec sheet cast/<n>.yaml -o <dir>/` writes HTML by default; pass `-o <scratch>/<n>.svg` to get SVG, then `cmp` with `examples/cast/<n>.svg`. PNGs re-rendered with the "look at a render" env (`rsvg-convert -w 1216`) were byte-identical to the committed ones on this machine. Since 5a17f11 (2026-12-05) `test_every_cast_file_renders_as_a_sheet` sheets every file in `cast/` (well-formed SVG, no NaN); it does not catch unknown expression values in a card pose (see [[comicspec-strip-checks]]).

**Keys the figure draws.** Look keys are `figure()` kwargs (`style`, `fringe`, `glasses`, `skirt`, `hair`, `skin`, `iris`, `top`, `bottom`, ...); `sheet.CARD_KEYS` refuses unknown card keys. `hold` pairs come from `held.pairs`.

**Distinct from the cast.** Crop each sheet's expression row (`-crop 1216x212+0+714`) and `-append` the new character beside the ones sharing its `style`. Same style, no fringe and near-equal hair hex (Priya #1A1412 vs Valeria #17110E, both long) read as one silhouette; only skin and a dark top separate them, which fails in greyscale, `degrade` and for colour-blind readers. Ask for a silhouette difference (fringe, glasses, style) first. Also stack `-colorspace Gray` to check tops by luminance.

**Fringe hides brows** (checked 2026-12-05, `figure.head`): `face()` draws before the cap and bangs; with `fringe` the bangs reach -.02R, over the brows at -.2R (`brows: up` at -.34R sits under the cap). On blond hair (Alba) the brows show between spikes; on black hair (Priya after the fix) angry, worried and the card's `up` brows vanish. Before suggesting `fringe` as a differentiator, zoom the expression row (`-crop 620x150+410+40` of the row, `-resize 160%`) for brows.

**Card poses.** A `keys`/`handbag` in the far hand is in `HANGS`, so it draws in front of the near leg while the hand stays hidden behind it (by design since the held-objects branch): on a card it looks like keys floating on the thigh. Swinging the far arm back 18° didn't reveal the hand.

**Genders the cast leaves unstated.** `cast/ren.yaml` and `cast/mika.yaml` say "Ren's look", "Mika's look" (no pronoun); Ren's comment uses "she" only for Claudia. A backlog line that groups Ren with Tom as men assigns a gender the cast avoids.

**Private overlap.** No private cast file shared a hex value or name; hits for the new traits were all in `private/notes.md` (the user's own notes). Check overlap without printing: collect capitalised words near the hits and `grep -qw` each against the branch diff, printing only words already in the diff. Report file type, never content.

**Real names.** A surname in a cast comment can collide with a real public person (Nuria Vidal, a Spanish film critic, from recollection). The existing cast carries first names only.

**Backlog items for a cast member** (Don Anselmo). Check "for strip X in docs/roadmap.md" against the roadmap entries themselves: neither La bici (set at Plymouth) nor La granja named a fisherman. Body-shape presets: a preset equal to the default (`masculine` at bust/waist/hips 0) is a no-op unless a key it would change (shoulders) exists. Linear-algebra items: "eigenvectors stay on their line" holds only for real eigenvalues; rotations have none and a shear has one line.

Related: [[comicspec-review-checks]], [[comicspec-backlog-checks]], [[comicspec-held-objects-checks]]

## Public caricatures (cast/public/, ADR 0004; first seen 2026-12-07)
- Check a strip of real people against the ADR's "How they are drawn": traits in the cast file should be hair, eyes, beard, prop; body-build keys (`shape`, `head`) and a heavy `brow_size` are borderline, flag as notes.
- `resolve_cast` `from` guard (Path.parts + is_absolute + backslash) held under probing: `public//x`, `./public/x` pass harmlessly, NUL and `~` just miss.
- `small` balloons are for muttering or sheepishness (docs/lettering.md); a deadpan hesitant line is a stretch.
- (moved from the general note, 2026-12-13) Moving a cast look into a strip's overrides: diff the removed cast keys against the spec's new `from:` overrides key by key (a dropped `blush: false` must reappear), re-render the strip and `cmp` with `examples/`, `git grep` the cast name in every spec, and recount any backlog "why now" that counts overrides per strip. Light tops nearly vanish on the sheet's cream cells.
- (same move) A public cast file that is a deliberate copy of a private look (CLAUDE.md allows it at the user's request: look keys only): find the source with `grep -il <each hex value> private/cast/*.yaml`, compare key by key, then `git grep -i` HEAD and `git log --format=%B <range>` for the source's name and its distinctive comment words. Check the cast comment, `card.blurb`, CHANGELOG and commit messages for traits beyond the look (a spoken language counts). Never quote private content in the report.
