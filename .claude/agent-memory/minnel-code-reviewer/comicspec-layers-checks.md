---
name: comicspec-layers-checks
description: Checks for the layers feature in spec.py (_layers, _patched, shared page layers): probe recipe, known gaps, reviewed 2026-12-05
metadata:
  type: project
---

Reviewed feat/layers-stage-2 on 2026-12-05. Re-check the code's shape first.

- Probe via `to_svg` with a spec carrying `page.tiers` (omitting tiers gives a raw KeyError that hides everything). Loop `.nan .inf true null "x"` over page z, panel z, layers, items, id, patch, patch-items.
- A bare `to_svg` of a spec using cast `from:`/moods needs the CLI's cwd handling; use `comicspec render` to compare PNGs for such specs (maravillas).
- Gaps found, all fixed in 973dd63 (re-check they stay fixed): `z: 10**400` raises OverflowError (math.isfinite on a huge int); callers `_figures`/`_types`/`_cast_name` default `where="panel"`, so errors from resolve_voices and fonts_css (run before render) lack the panel number; the duplicate-id check only runs on the slow path, so two same-`who` figures with no ids pass without layers and fail with them; `id` on an under/over prop is stripped silently in `_shot` (main raised TypeError).
- Fast path (`shared is None and layers is None`) keeps old byte output; all examples pass.

Reviewed feat/layers-stage-3 on 2026-12-05 (visible, panels, style, treatment, `Shared`):
- All new keys refuse nan/inf/bool/null/str/10**400 (loop in a scratch script with `width`, `tiers: [{h, panels}]`; item prop type `table`, background `none`). `panels` is checked even on a `visible: false` layer.
- Fixed in 18f0e5c (re-reviewed 2026-12-05, no findings): screen panels now call `_page_layers`; item errors say "page layer"; `treated` uses effective values and needs items. Splitting an even_lines run is markup-neutral because `even_lines` is a per-path regex sub (checked).
- Speaker in a hidden layer errors as "not in this panel" (by design, documented).

Reviewed feat/layers-stage-4 on 2026-12-05 (`clip`, `_clip`, `cp{i}-<layer>`): no Critical or Warning.
- Verified by librsvg render (zoom 2 camera, beach item clipped to a rect): clipPath in compose's top-level defs resolves in the referencing group's scene space. Insets take no `layers`, so only panel shots emit clips; reserved layers are refused by `_named`, so `figures` can't clip.
- Probe (use tests' `_layered` helper, not a hand-built spec): tuples refused (JSON never gives them); finite 1e299 coordinates pass and write 300-digit paths (cap is `abs < 1e300`); 1e-9 sizes give an empty clip silently. Ids `cp{i}-name` can't collide: i has no hyphen.

Reviewed feat/layers-stage-5 on 2026-12-05 (`blend`, `parallax`, `anchor`, `_anchors`, `isolate`): no Critical.
- `lint` rewrite gave identical output on specs/*.yaml (compare with `git archive main src` into scratch, `load` + `lint`).
- Found: `anchor: null` on a page layer sets the key, so `setdefault` in `_page_layers` keeps None and parallax does nothing silently; `parallax: 1e299` with `anchor: [-1e299, 0]` writes `translate(-inf ...)` (the 1e300 cap checks inputs, not the product); with parallax in a spec, a layer error in a panel now beats that panel's camera error (`_anchors` runs `_layers` first).
- Probe recipe: item `{"type": "table", "x": 300}`; `_anchors(spec)` direct for hidden-first and `panels: [2]` cases (both anchor on the first drawing panel, correct).
- Re-reviewed d72e752 (2026-12-05): both Stage 5 warnings fixed (`_anchored` drops a None anchor then fills the page default; `_parallax_shift` takes `at` and refuses a non-finite shift). No findings. Lint computes shifts per figure only, so a huge-shift layer with no figure errors in render, not lint (fine).
- **Scatter and groups' bounds (2026-12-31, feat/scatter; re-check `_drawn_props`).** A cap that counts drawn leaves
  is zero for an empty group (`items: []` is accepted), so copies of it multiply unbounded: probe a cap with empty,
  nested groups and large counts. A scatter's cost also includes placing (`_within`), which the cap doesn't count.
  Re-run 3e41dd8: empty groups now count 1. A chain of one-item wrapper groups still writes depth x 20,000 wrappers
  (50 deep: 44 MB), linear in spec size; raised as a Suggestion. Probe spec: `page.tiers` `[{h, panels: [{w: 1}]}]`,
  top-level `panels: [{camera: [300, 200, 1], over: [...]}]`.
