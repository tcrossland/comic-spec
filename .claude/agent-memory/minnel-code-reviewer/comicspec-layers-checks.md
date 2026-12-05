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
- Known gap (Warning): `_layers` returns [] for a screen panel before reading page layers, so page-layer errors (bad `panels`) vanish in a spec whose panels are all screens.
- Known nits: any treatment key present (even `saturate: 1`) flushes the even_lines run; page-layer item errors read "layer a", not "page layer a" (`_item_kind` label).
- Speaker in a hidden layer errors as "not in this panel" (by design, documented).
