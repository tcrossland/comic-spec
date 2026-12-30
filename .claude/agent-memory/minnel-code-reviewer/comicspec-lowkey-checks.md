---
name: comicspec-lowkey-checks
description: lit noir room in low key (lowkey.py, noir_dark): surviving mutants, what to look at, open points
metadata:
  type: project
---

First review 2026-12-31 (feat/noir-room; re-check the shape).

- `tests/test_lowkey.py` draws at camera zoom 1, so `/k` in `_shot`'s view survived mutation; so did the
  dark copy not being lined, `KEYLINES` dropped and `noir_dark` out of `STEPPED`. Mutate a scratch copy
  with `PYTHONPATH=<copy>/src`.
- Render all four `ROOMS` with light left and right: the bars are placed by panel frame, so they cross
  `living_room`'s night window and open doorway. The bedroom's lit lamp and moon are not in `NOIR_LIGHTS`
  and dim.
- `noir_dark` takes any pale blue fill for glass, a user's `wall:` included.
- Held up: no duplicate ids under `hatched`/`ligne-claire`; insets refuse their own `low_key`.

See [[comicspec-palette-style-checks]].
