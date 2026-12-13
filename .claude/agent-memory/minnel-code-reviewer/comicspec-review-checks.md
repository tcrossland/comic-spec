---
name: comicspec-review-checks
description: Recurring checks for comicspec renderer reviews: golden and byte-identical compares between trees, platform-exact SVG compares and a libm shim, SVG string post-processing, head() and pose rules, balloon tails, lettering asterisks, lint geometry, YAML numbers, private-cast leaks, DoD records, vendored fonts and CI pins
metadata:
  type: project
---

Recurring review checks for the comicspec renderer (first noted 2026-12-04; pruned 2026-12-13, each claim marked "probed" was re-run that day). Re-check the code's shape before trusting a detail. Checks for one area live in its own note: strips in [[comicspec-strip-checks]], scenes and props in [[comicspec-scene-checks]], ink and shadows in [[comicspec-ink-scenery-checks]], keys and probes of a spec in [[comicspec-keys-schema-checks]], cast in [[comicspec-cast-checks]], the tracer in [[comicspec-tracing-checks]], font widths in [[comicspec-text-measure-checks]].

## Comparing trees

**"Draws unchanged" and byte-identical claims.** `git archive <sha> src specs cast | tar -x` per commit into a scratch dir, render each tree with `.venv/bin/python -I` after `sys.path.insert(0, tree/src)` (print `__file__` to confirm which tree loaded), then `diff -rq`. Compare `figure(**pose)` over a few hundred random poses plus `to_svg` of the old specs. `import comicspec.figure as F` yields the function (the package re-exports it): use `importlib.import_module("comicspec.figure")`. On a re-review, diff the pre-fix tree against the fixed one with the fix's own inputs excluded: any other difference is unintended. For a deliberate swap, map the input on the old side and compare everything else.
**Why:** a test comparing new code with new code passes with the neutral path broken.
**How to apply:** any new knob with a neutral value, and any refactor claimed byte-identical. `tests/fixtures/main-<sha>.json` pins a few poses, backgrounds and a prop to an old main; regenerate it from that tree to confirm where it came from.

**Platform-exact SVG compares** (`tests/test_examples.py`; examples made on macOS, CI on Linux). `f()` is `.1f`, so a value within an ulp of a .x5 boundary flips if the other libm differs by an ulp. Only values fed by `sin`/`cos`/`atan2`/`hypot` are at risk; pure `+ - * /` is IEEE-exact. To count them, wrap `geometry.f` in every module whose `f is geometry.f` and record values with `abs(frac(v*10) - .5) < 1e-6` and their caller. The tolerant compare (`same_page`) must limit its 0.1 slack to one-decimal tokens: the SVGs also hold `.2f` values (opacity, stroke widths, scales) that a real change can move by under 0.1. Ask whether CI ran on the branch at all.

**Simulating another libm.** Give the module under test a `math` shim (`types.SimpleNamespace` of math's names, with `cos`/`sin`/`hypot` wrapped in `math.nextafter(v, ±inf)`), render all specs, compare. Use a non-zero cx/cy, or `-0.0` noise differs every case. Perturb one module at a time: perturbing all gives structural noise. A test that asserts "breaks on this platform without the fix" depends on the platform's own ties; the shim version holds everywhere.

## Figures

**Regex post-processing of SVG strings** (`wobble`, `flatten`, `even_lines`, `degrade_defs`). Limbs, skirt legs and the cigarette are two stacked strokes on the same `d` (outline wider, fill on top), and a width rewrite must vary them as a pair. Not every same-`d` pair is outline-under-fill: `_brow` with `halo` draws a skin band under an ink brow, so a rewrite keyed on the first tag's colour skips the ink on top. To audit a rewrite, render all specs and sheets on both trees, parse each `clip-path` group with ElementTree, zip elements in order and classify every changed and unchanged `stroke-width` by stroke, fill and pair (a regex split on `</g></g>` cuts scenes short). Ids built from user numbers stay safe only while those numbers are validated.

**Yaw thresholds in `head()`** (pony tail and tie, glasses bridge, ears, `face_vis`: each a cut on `H`, which is `hyaw` when set, not yaw + hyaw). Judge one by rendering `figure()` at a row of yaws (0, the strips' real values from `grep yaw specs/*.yaml`, then 5° steps across the cut) and cropping the heads at 2x. A test with only far-off yaws doesn't pin the cut.

**Features moved in `head()`'s draw order.** Render each with what `face()` draws after it: glasses (a band has cut the rim) and `blank` / `cutout: back` (blank keeps `brows`).

**Expression overrides vs `blank`.** `blank: true` and `cutout: back` call `head()` with `eyes="none"`; any rule that rewrites the eyes must skip "none".

**Pose mutations vs grounding.** `grounded()` uses `rested()` so feet stay on the ground under degrade. A new pose mutation in `figure()` must be reflected in `grounded()` and `mouth()`, and cutouts pass `ground=None` to the inner figure call so they aren't placed twice.

**Unknown keys.** A spec refuses an unknown figure key by name (probed: `saturate` on a figure names the panel and cast member). `figure()` called directly still drops unknown kwargs silently, so a test that calls it with a misspelt key tests nothing.

## Lettering and lint

**Lettering asterisks** (probed). A grawlix's asterisk between two non-letters is literal in `wrap` and `tspans` (`#@*%!` stays whole). A lone opening asterisk before a word is still taken as emphasis: `wrap("*SEE NOTE", 40)` closes it, and `tspans("*SEE NOTE", …)` on an unclosed part drops its last character ("SEE NOT"). Test a lettering change with a grawlix, a footnote asterisk, and a grawlix between two emphasised runs.

**Balloon tail geometry** (`balloon()`). A test over directions with one balloon shape misses the flat case: sweep text width (a one-line balloon about 480 wide is the stress case), target distance, and angles near 0° and 180°, and count edge crossings outside the ellipse body. Also sweep targets inside the balloon and exactly on its outline (`(cx+rx, cy)`): the base's pull direction has flipped and divided by zero there before. `dashed` balloons draw each shape filled and stroked in turn, so a tail base inside the balloon shows as dashes over the fill; render one when the base moves. Scan `examples/*.svg` tails by regex on the `M Q Q Z` path.

**Lint geometry** (`lint.py`). The lint measures heads with `figure.head_silhouette`; `head_outline` frames cameras only. Check either against the drawn head by composing the figure's SVG transforms (outer translate/scale, the lean `rotate`, the head group) over random poses. Cutout outlines ignore `tilt`/`lean` though the inner figure keeps them. Run `spec.lint` on synthetic specs (AI on a phone, chat, burst, offpanel, cutouts, a borderless panel) for raises. A speaker's tail stops HEAD_GAP short of its own head; `tail_to` tails and other figures' heads are not avoided.

**Captions and errors.** `caption_layout` raises ValueError on overflow and when `fit` bottoms out at size 5. The CLI adds the spec's name as a note on a render error (`cli.py`, `add_note`) and re-raises, so the user still sees a traceback (read 2026-12-13).

## Spec values

**Numbers from YAML** (`.claude/rules/spec-inputs.md`). A `<= 0` or range check lets `.nan` through and often `.inf`; `not w > 0` catches only nan. Probe both, plus `true`, `null` and a string; a `str(x)` fix draws `null` as "None". YAML reads an unquoted `3:45` as 225. Still open (probed): a balloon's `size: .inf` hangs a render, `size: .nan` and `width: "x"` raise unnamed errors, and `camera: [x, y, 1e300]` hangs the lint. Give any probe script a SIGALRM guard.

## Records, privacy, supply

**DoD records edited in place.** A record labelled "at the tree of commit X" can be rewritten by a later commit to describe that commit's content. Check the label against `git show X:<file>` and re-run what the later commit touched. A "none touching a head" or "balloons clear of borders" record has been wrong on a panel the fix didn't touch, so look at every panel ([[comicspec-strip-checks]] has the measuring recipe).

**Off-plan work.** New or renamed keys not logged under the plan's Deviations, a backlog item part-delivered and left unticked, and a new module missing from CLAUDE.md's "Layout of the code" have each been found; check all three. Compare the layout list with `ls src/comicspec` and each line with its module's docstring.

**Private cast leaks.** `private/` is gitignored and CLAUDE.md forbids copying private characters into tracked files. Check new prose in docs, the backlog and commit messages against tracked `cast/`, `specs/` and `docs/roadmap.md` only: a trait no tracked file has came from `private/`. Don't read `private/` unless the caller says the user allowed it, and never quote it in a report. For a public cast file the caller says is a deliberate copy of a private look (allowed at the user's request: look keys only, no name, notes or provenance), the recipe is in [[comicspec-cast-checks]].

**Vendored fonts and CI pins** (`fonts/`, `.github/workflows/`). Verify a vendored file against upstream by git blob SHA: `gh api repos/google/fonts/contents/ofl/<family>` lists each file's sha; compare with `git ls-tree -r <branch> fonts/`. A text file can differ only by CRLF (`core.autocrlf=input`). Encode Sans Expanded's files match impallari/Encode-Sans, not google/fonts. Read licences from the font's own name table (IDs 0, 13, 14) with a small struct parser under `python3 -I`; fontTools isn't installed. Check the render setup with `FONTCONFIG_FILE=<abs>/fonts/fonts.conf fc-match <family> file` from a scratch cwd. For action pins, `gh api repos/<owner>/<repo>/git/ref/tags/<tag>` gives the commit; read LICENSE and action.yml at that SHA. Loop over "repo tag sha" strings in `bash -c`: zsh doesn't word-split `set -- $r`, and needs a `?ref=` URL quoted.

## Mutation runs

Copy `src tests examples specs cast schema fonts docs scripts pyproject.toml` into a fresh scratchpad dir, revert or mutate there, and run `PYTHONPATH=<copy>/src .venv/bin/python -I -m pytest <copy>/tests/...` with a passing control first (site tests fail for missing files: ignore). The shell guard refuses compound commands that `cd` elsewhere or carry long paths, so put loops in a script file. A mutant that makes a loop never end shows as a hang, not a failure. A test with an unused loop variable usually hides a missing assertion: mutate the sign it should have checked.
