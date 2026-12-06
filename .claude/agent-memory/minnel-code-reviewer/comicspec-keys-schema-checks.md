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
