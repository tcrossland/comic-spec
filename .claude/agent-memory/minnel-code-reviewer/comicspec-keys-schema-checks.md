---
name: comicspec-keys-schema-checks
description: unknown-key refusal, null_kept and generated JSON Schema review probes (0.11.0, 2026-12-06)
metadata:
  type: project
---

- Probe schema vs renderer by sweeping every key in PAGE_KEYS/PANEL_KEYS/BALLOON_KEYS/DEF with `null` and
  comparing `render()` success to jsonschema validity. 0.11.0 found schema rejecting null on many keys the
  renderer accepts (empty `under:`, `screen:`, `layers:`, `hair:` ...). Re-run after schema changes.
- `null_kept` in `spec._figure_keys` runs before moods resolve, so a figure's `sweat: null` overrides a mood's
  `sweat: true` (not "as if left out"). Check mood/null interplay.
- Prop/background drawers have no **kwargs, so signature-based refusal is safe (checked 2026-12-06).
- Private cast/specs aren't covered by tests: new refusals can break them; ask the caller to render them.
- 2026-12-06 re-review of `schema.nullable`: it makes every non-required key null-valid (verified by walking
  the built schemas; required keys stay non-null). Over-permissive now: the null sweep only covers page, panel,
  balloon, caption, tier panel and cast keys. Nested keys the render refuses on null (prop `x`, `seat`, panel
  figure `style`) now pass the schema. Sweep figure and prop keys too; compare render vs schema both ways.

## recolour / shape / caption beneath / FONTS table (reviewed 2026-12-07, feat/cartoon-keys)
- Probe recipe that worked: shell `run()` writing a 1-panel spec with `under: [{type: X, key: V}]` (a prop list key
  is `under:`/`over:`, not `props:`), looping `.nan .inf true null "str" [1]` through `comicspec render`.
- `sheet._cast_entry` drops `NOT_DRAWN`, so a new NOT_DRAWN key (recolour) is silently ignored on character sheets;
  check what each new cast-entry key does on a sheet.
- A panel's layer patch replaces a page layer's `recolour` map whole (no merge) and `recolour: null` is refused, so
  a patch can't lift the page's swap; only `{}` can.
- fonts_css refactor check: reimplement the old tail in a scratch script over `specs/*.yaml` and compare; a sign
  `font` that is unhashable fails in the set comprehension before the sign drawer's own error only if fonts_css runs
  first (it doesn't: render errors first).
- `shape.PATH` bans exponents but a 400-digit literal passes (renders, no crash); the "1e999 is infinity" comment is
  true of long literals too.

**Style defaults and `line` (2026-12-09, feat/ink-groundwork).** `figure.expression_checked` checks `line` for person and cephalopod; its error names the value but not the cast member, as its neighbours do (`shadow`, `glasses`). `spec._shot` copies a style's `STYLE_LINES` default into the fresh `pose` dict `_pose` builds per call (no leak); the AI exclusion is needed because `AI_KEYS` refuses `line`. Defaults applied only in `_shot` miss the `page` prop figure (`scenes.py`) and the screen portrait. Tests use the builtin `frozendict` (3.15), no import. Probe: a YAML strip with `line:` on a cast entry and a panel figure, through `to_svg`.
- (moved from the general note, 2026-12-13; seen 2026-12-05 to 12-06, not re-probed unless said) Probing keys: run `spec.to_svg(spec.load(path))` with mutated panels (raw `yaml.safe_load` lacks defaults and gives a false KeyError 'at'), under a SIGALRM guard. `mobile.panels` keys must be ints, so a JSON spec (string keys) can't use it. Lettering `size` is bounded 1 to 1000 and caption width/height checked (2026-12-16); balloon desktop `width` and mobile `at` still give an unnamed OverflowError on 10**400 (`math.isfinite`). Probe number checks with huge, tiny and 10**400 values, not only non-finite ones. A private spec failed to render before that change too (2026-12-16), so compare private renders against the base. `lettering._trail` takes direction (0, 1) when the tip falls inside the scallops, so a trail to a target within about 15 px of the cloud runs straight down. `schema` NULLS vs render is tested both ways per key (`_null_places`), so a new key needs a row there. `spec._override` repeats the corner-name test of `layout.anchor` and `inset_panel`. Docs have said a bad `scroll` is an error where `scroll: null` is accepted on purpose.
- **Lighting prop (2026-12-30, feat/lighting; re-check).** A docs line "`null` means the default" is false for params typed without `None` (`kind`, `shade`): probe `key: null` for every param, not only the per-kind defaults dict the test loops. A whole-scene sheet ends at a fixed box (`weather.rain` x -700..1320; `lighting.LEFT..BOTTOM` widened to reach zoom .25, same day): check a docs coverage claim against a page-wide panel at low zoom.
- **Sheets don't default `null` (2026-12-31; re-check).** `comicspec sheet` on a cast file with `key:` hands None to
  the figure; `grounded()` can run before `checked()` there, so a new key used in it (`build`) gives a TypeError that
  names no key. Probe each new figure key with `sheet`, not only a spec.
