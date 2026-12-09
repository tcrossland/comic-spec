---
name: comicspec-ink-scenery-checks
description: ink.py (scenery in a style's line, hatch_fills, path_box) review checks: dormant-until-STYLE_LINES probes, path parsing, fill-rule in clips, palette ink mismatch, mutation survivors
metadata:
  type: project
---

Stage 5 of docs/plans/ink-and-shadow.md, reviewed 2026-12-09 (feat/ink-scenery, b1fd0ca). Re-check the code's shape first.

**Dormant code needs a monkeypatched probe.** `spec.STYLE_LINES` was empty, so no spec reaches `scenery`. Probe by setting `spec.STYLE_LINES = type(spec.STYLE_LINES)({style: "hatched"})` (module global, read at call time), render every `specs/*.yaml` via `spec.load` + `to_svg` under each of `spec.STYLES`, parse with minidom, check used `hh` patterns == defined, `hs` clip ids == referenced. Byte identity vs main: `git archive 193f21c src specs cast -o x.tar`, extract to scratch, hash all specs plus a few hundred `figure(line="hatched", ...)` poses on both trees (the guard refuses long compound commands and anything with `git` plus a second absolute path: run each step as its own call, scripts written with Write).

**Own path parser is a recurring bug.** `ink.path_box` mishandled implicit repeated relative segments (`l50 0 0 50`, `h50 50`, `c` with two triples: every pair added to the command's start), `z` followed by a relative command, and arcs (bulge ignored; a semicircle path has zero height so is never hatched). `spirits._path` already parses all of these. Compare any new path-box with a flattening reference over every BACKGROUNDS/PROPS path. Traced art (`painting`) is where compact relative paths live.

**Copying a shape into a `<clipPath>`**: `fill-rule` must become `clip-rule` there (traced paths carry `fill-rule="evenodd"`; the copy ignores it so holes get hatched). Scan art for attributes a clip copy would mis-handle (`filter`, `mask`, `clip-path`, `style`, `fill-rule`).

**Palette order.** `scenery` runs after `_styled`, so hatch ink is raw `INK`: figures under `ukiyo-e` get `PRINT_LINE` (#26324A) for strokes, scenery keeps #1E1A16. Under `noir` and `manga-bw` the darkest fill is INK itself, so ink-on-ink hatching is pure waste (noir: about half the clips; page 2.3x larger on five strips).

**Scenery style vs item style.** `_drawn` honours an item's own `style:`, but `scenery(..., STYLE_LINES.get(st))` uses the layer's. Figures use `_figure_style`.

**Under ligne-claire the page prop's figure is cleared again by `scenery`** over the whole art, so its own `line: wobbly/clean` is overridden (test only covers hatched).

**Re-run 2026-12-09 (2fd91fe).** All seven survivors killed. Mutation runner must copy `pyproject.toml` and the test file into the scratch dir and run pytest there: `pythonpath = ["src"]` in pyproject beats PYTHONPATH, so a runner in the worktree tests the unmutated code and every mutant "survives". Only open survivor: `scenery(..., ligne-claire)` with a palette ink (nothing tests `clear(svg, ink)` under ukiyo-e; 999 uneven strokes with INK). Found: a bare string prop `"page"` reaches `item.get` (AttributeError, was ValueError) once a style has a line: guard `named == "page"` with `isinstance(item, dict)`. `framed` is our own collage print, not a quoted work, so "quoted artwork" in the plan is loose. Arcs with compact flags (`a5 5 0 011 10`) are misread by `spirits._path`; no built-in path has one. Palette ink and widths, byte identity with empty STYLE_LINES, error parity for bad `style` values all held (probes: p-scripts in scratchpad, rewrite if needed).

**Older mutation survivors on tests/test_ink_scenery.py (b1fd0ca, since killed)** (scratch copy of src+tests+pyproject, PYTHONPATH, runner script in scratchpad): FINE threshold (no small shape with tone .4 to .58), SMALL floor (test shape is light anyway), `<pattern>`/`<defs>` skips, which pattern is crossed (only a count of `V`), page figure `light`, layer style vs page style, camera zoom through `spec` (only ink-level tests), `hatch_d` gap guard.
