---
name: comicspec-review-checks
description: Checks that found real bugs in comicspec reviews: golden compare vs main, SVG string post-processing, tail crossings on flat balloons, font width measurement, lettering asterisks, private-cast leaks, vendored fonts and CI pins verified against upstream
metadata:
  type: project
---

Recurring review checks for the comicspec renderer (first noted 2026-12-04, branch strips/roadmap; re-check the code's shape before trusting a detail).

**"Feature at 0 draws unchanged" claims.** Verify by `git archive <sha> src` for main and the branch into a scratch dir, import each tree's `src/` with `python -I`, and compare `figure(**pose)` over a few hundred random poses plus `to_svg` of the old specs. On a re-review, also diff the pre-fix commit's tree against the fixed one with the new fixes' inputs excluded (glasses, blank, ground): any other difference is an unintended change. As of 2026-12-04 `tests/fixtures/main-<sha>.json` pins eight poses, three backgrounds and a prop to main; regenerate it from main's tree to confirm it really came from main. Mismatched-eye tuples differ from main by design (main had no pair support).
**Why:** a test comparing new code with new code passes with the 0-path broken.
**How to apply:** any new knob on `figure()` or `_drawn`/`_caption` with a neutral value.

**Regex post-processing of SVG strings** (`wobble`, `flatten` in figure.py; `degrade_defs` scanning for `url(#…)`). Limbs, skirt legs and the cigarette are two stacked strokes on the same `d` (outline wider, fill on top). Since 2026-12-04 `wobble` varies them as a pair via `_PAIR`; check any new per-attribute width rewrite the same way (find adjacent same-`d` paths, compare widths over random poses and seeds). Ids built from user numbers: degrade is now validated to 0..1 in `checked()` and `spec._drawn`, which is what keeps `\d+` id regexes safe.

**Expression overrides vs `blank`.** `blank: true` and `cutout: back` call `head()` with `eyes="none"`; any rule that rewrites `e` must skip "none".

**Pose mutations vs grounding.** `grounded()` uses `rested()` so feet stay on the ground under degrade. Any new pose mutation in `figure()` must be reflected in `grounded()` and `mouth()`, and cutouts pass `ground=None` to the inner figure call so they aren't placed twice.

**Lettering asterisks.** `wrap()` treats an odd `*` count on a line as open emphasis (since 2026-12-04), so a lone `*` (grawlix `#@*%!`, footnote `*SEE…`) gets a closing `*` and part of the line turns bold italic. `tspans` also drops the last character of a part that starts with an unpaired `*`. Test lettering changes with a lone asterisk.

**Balloon tail geometry** (`balloon()` in lettering.py, as of 2026-12-04). A test over directions with one balloon shape misses the flat case: sweep text width (a one-line 480-wide balloon is the stress case), target distance and angles near 0°/180°, and count crossings outside the ellipse body (inside ones are hidden by the fill). The equal-bow tail is crossing-free only when the base chord b1→b2 is perpendicular to the mid→tip axis; on a flat ellipse it isn't. Also scan `examples/*.svg` tails by regex on the `M Q Q Z` path shape. Since 3768b1e the base is built perpendicular to the tail and pulled inward until inside 0.96 of the ellipse; that holds by construction for targets outside the balloon, so also sweep targets *inside* it (r² < 1, and just under 1 from rounding) and exactly on the outline (target `(cx+rx, cy)`): the 2026-12-04 code took the pull direction from e→tip, which flips for inside targets (base thrown up to rx+ry outside) and is zero on the outline (ZeroDivisionError despite `or 1`). Measure how close the specs' real targets sit by wrapping `spec.balloon` (closest was r² 1.56 then). `dashed` balloons draw each shape filled and stroked in turn, so any tail base inside the balloon shows as dashed lines over the fill; render one when the base moves.

**Font width figures.** Check a claimed average caps width by parsing `hmtx` + `cmap` format 4 with `struct` under `python3 -I` over the uppercased balloon texts of `specs/*.yaml` (Kalam Bold 0.529, Comic Neue Bold 0.528 on 2026-12-04; `CW` = 0.64 is a tuned value, not a measurement).

**Byte-identical claims across commits.** `git archive <sha> src specs cast | tar -x` per commit into scratch, render each tree with `python -I` after `sys.path.insert(0, tree/src)` (print `__file__` to confirm), `diff -rq`.

**Captions.** `caption_layout` raises ValueError on overflow (and fit bottoming out at size 5). The CLI doesn't catch ValueError, so render errors arrive as tracebacks without the spec's name.

**Private cast leaks.** `private/` is gitignored; CLAUDE.md forbids copying private characters into tracked files. Backlog "why now" lines have cited traits of private characters. Check new prose in docs/ and commit messages against tracked `cast/`, `specs/` and `docs/roadmap.md` only: a trait no tracked file has came from private/. A list of generic objects with no character named passed review; a "why now" citing strips that no tracked file has is worth a Suggestion. Don't read private/ unless the caller says the user allowed it. When a public cast file is a deliberate copy of a private look (2026-12-04, `cast/valeria.yaml`, user-approved: look keys only, private name never tracked): find the source with `grep -il <each hex value> private/cast/*.yaml`, compare key by key, then `git grep -i` HEAD and `git log --format=%B <range>` for the source's name and its distinctive comment words. Check the cast comment, `card.blurb`, CHANGELOG and commit messages for traits beyond the look (a spoken language counts). Never quote private content in the report.

**DoD records edited in place.** A record labelled "at the tree of commit X" can be rewritten by a later commit to describe that commit's content (names only the later commit has). Check the label against `git show X:<file>`; re-run what the later commit touched.

**Looking at strip PNGs.** Crop at 2x (`rsvg-convert -w 2432`, then `magick big.png -crop WxH+X+Y`) to see tail tips: a balloon close to a head sends its ~55% tail into the hair, drawn over it. For "the only colour is X" claims in alt text, count `fill="#…"` values in the SVG (props like the table keep their colours).

**Vendored fonts and CI pins** (since 2026-12-04, `fonts/` and `.github/workflows/ci.yml`). Verify a vendored file against upstream by git blob SHA: `gh api repos/google/fonts/contents/ofl/<family>` lists each file's blob sha; compare with `git ls-tree -r <branch> fonts/`. A text file can differ only by CRLF because this checkout has `core.autocrlf=input` (Bangers' OFL.txt does). Read licences from the font's own name table (IDs 0, 13, 14) with a small struct parser under `python3 -I`; fontTools isn't installed. Check the render setup with `FONTCONFIG_FILE=<abs>/fonts/fonts.conf fc-match <family> file` from a scratch cwd. For action pins, `gh api repos/<owner>/<repo>/git/ref/tags/<tag>` gives the commit; read LICENSE and action.yml at that SHA. Loop over "repo tag sha" strings in `bash -c`, not zsh: zsh doesn't word-split `set -- $r`.

Related: [[minnel-dod-record]]
