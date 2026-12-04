---
name: comicspec-review-checks
description: Checks that found real bugs in comicspec renderer reviews: golden compare vs main, string post-processing of SVG, limb stroke pairs, private-cast leaks in docs
metadata:
  type: project
---

Recurring review checks for the comicspec renderer (first noted 2026-12-04, branch strips/roadmap; re-check the code's shape before trusting a detail).

**"Feature at 0 draws unchanged" claims.** Tests in tests/test_comicspec.py tend to compare new code with new code (`figure(degrade=0) == figure()`), which can't catch drift from main. Verify by `git archive <main-sha>` and the branch into a scratch dir, import each tree's `src/` with `python -I`, and compare `figure(**pose)` over a few hundred random poses plus `to_svg` of the old specs. Suggest a golden fixture.
**Why:** the tautological test would pass with the 0-path broken.
**How to apply:** any new knob on `figure()` or `_drawn`/`_caption` with a neutral value.

**Regex post-processing of SVG strings** (`wobble`, `flatten` in figure.py; `degrade_defs` scanning for `url(#…)`). Limbs are two stacked strokes from `limb()` (outline `w+3.6`, fill `w`); anything that scales stroke widths independently per attribute can make the fill wider than its outline, so the limb loses its ink line. Check outline/fill pairs, and the cigarette pair (4.6/2.8) in `hold`. Also check ids built from user numbers (negative values break `\d+` regexes, leaving an undefined filter reference).

**Expression overrides vs `blank`.** `blank: true` and `cutout: back` call `head()` with `eyes="none"`; any rule that rewrites `e` (e.g. degrade forcing "dot") must skip "none" or the cardboard back grows eyes.

**`grounded()` runs before pose changes** made later in `figure()` (degrade drifting legs to rest), so feet leave the ground line. Any new pose mutation in `figure()` must happen before grounding, and `mouth()` must mirror it.

**Private cast leaks.** `private/` is gitignored; CLAUDE.md forbids copying private characters into tracked files. Backlog "why now" lines have cited traits of private characters. Check new prose in docs/ and commit messages against tracked `cast/` and `specs/` only: a trait no tracked file has came from private/. Never read private/ to confirm.

**Captions.** `caption_layout` `height` without `fit` caps the box but not the text (overflow); `fit` stops at size 5 silently. `wrap()` can split `*two words*` across lines, leaving literal asterisks.

Related: [[minnel-dod-record]]
