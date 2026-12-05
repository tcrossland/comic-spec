---
name: comicspec-readme-checks
description: Checks for README-only branches in comicspec: dropped examples vs the feature list, alt text against the PNG, sheet freshness, link resolution, changelog scope
metadata:
  type: project
---

README edits (first noted 2026-12-05, docs/readme-cefalopodos: Bucle dropped from Examples, Nuria's sheet under Cast). Re-check the README's shape before trusting a detail.

**Dropping an example strip.** Grep "What it does" for features only that strip shows: `grep -ln '<key>' specs/*.yaml` per feature. As of 2026-12-05 `degrade` is used only in `specs/bucle.yaml`, and the bullet still says "degraded into blobs" with no example left on the page. Also check the Examples intro ("All but Los cefalópodos are about AI") and any strip count; the README has none, CHANGELOG's "eighth example strip" counts `specs/`, not the README.

**Alt text against the image.** Read the PNG, then crop the detail the alt names (`magick <png> -crop WxH+X+Y -resize 400%`); for a held object, the `held.py` docstring gives the intended look. Sheet alt texts follow one pattern: card, "turned through six angles", "six expressions from neutral to embarrassed".

**Sheet is current.** `comicspec sheet cast/<n>.yaml -o <scratch>/<n>.svg`, `cmp` with `examples/cast/<n>.svg`; PNG via the look-at-a-render env was byte-identical (see [[comicspec-cast-checks]]).

**Links.** `grep -o '](\([^)h#][^)]*\))' README.md`, strip the brackets, test `-e` each path. Also `git grep` for `README.md#<anchor>` of a removed heading.

**Changelog.** CHANGELOG.md has never logged README-only changes (no "README" line as of 2026-12-05); don't ask for one.

**Commit-message placement claims.** "the strip at the top" is Detrás (README's first image); Más de cómic is the second, under "A spec, and what it draws".

Related: [[comicspec-review-checks]], [[comicspec-release-checks]]
