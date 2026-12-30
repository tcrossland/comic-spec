---
name: comicspec-lowkey-checks
description: lit noir room in low key (lowkey.py, noir_dark): surviving mutants, what to look at, open points
metadata:
  type: project
---

First review 2026-12-31 (feat/noir-room; re-check the shape).

- Re-run 2026-12-31: `tests/test_lowkey.py` now fails on the zoom, lining, keyline and `STEPPED` mutants
  (`/k`, dark copy unlined, `KEYLINES` dropped, `noir_dark` out of `STEPPED`). Mutate a scratch copy with
  `PYTHONPATH=<copy>/src`.
- Render all four `ROOMS` with light left and right: the bars are placed by panel frame, so they cross
  `living_room`'s night window and open doorway. The bedroom's lit lamp and moon are not in `NOIR_LIGHTS`
  and dim.
- `noir_dark` takes any pale blue fill for glass, a user's `wall:` included.
- Held up: no duplicate ids under `hatched`/`ligne-claire`; insets refuse their own `low_key`.

See [[comicspec-palette-style-checks]].
