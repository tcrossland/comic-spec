---
name: comicspec-artworks-toml-checks
description: "Checks for the vendored entries living in scripts/artworks.toml (refactor/artworks-as-data, 2026-12-18): old-vs-new equality recipe, --artworks/--into probes, TOML paste traps"
metadata:
  type: project
---

First noted 2026-12-18 (refactor/artworks-as-data, 83aaffe..3bab30f). Re-check the code's shape before trusting a detail.

**Equality of moved data.** `git show <base>:scripts/trace_art.py` to the scratchpad, load both modules with `spec_from_file_location` (`sys.modules` entry first). `old.ARTWORKS[n] != new.ARTWORKS[n]` is always True: the two `Artwork` classes are different objects. Compare `repr` and a recursive `(type name, value)` walk over dataclass fields, lists, tuples and dicts (keeps dict order and int-vs-float). Both were equal for all 27 on this branch. Comments: grep each old `#` text (letters and digits only) in the new file; only the ones for code left in the script (`BUDGETS`, `KINDS`) and `SHEET_LEVELS` were absent, the triptych's sheet comments were reworded by hand.

**Probes that held (2026-12-18).** `--artworks` unreadable or invalid and `--into` not a folder give `parser.error`; the `--config` clash message names the file given to `--artworks`; `--help` renders. `report`, `write`, `scored` and `compared` take the folder, none calls `relative_to(ROOT)` on it. `benched` and `--bench` ignore `--into` (they trace to a temp folder).

**Left open (Suggestions, 2026-12-18).**
- `--artworks X` without `--into` writes X's traces into `src/comicspec/art/`, over a vendored trace if X enters a vendored name; by design, in the docs only as "nothing else changes".
- `--into` alone is `expanduser()`ed; `--config` and `--artworks` are not; `--into '~nouser/x'` is a `RuntimeError` traceback.
- `--order` prints `laid = [...]`, which must go among the entry's top-level keys, above its sub-tables, and `--levels` prints a `[name.levels]` table that is a TOML error if the entry already has one; docs/tracing.md says only "paste into the entry". Pasting wrongly errors (not silently), so it is a doc point.
- `test_the_vendored_artworks_are_the_files_entries` pins `len == 27`, a second place to edit per artwork (`MEASURED` already pins the names), and `ARTWORKS == entries(file)` is near-tautological.
- docs/design/0003-dedicated-artworks.md still says "the artwork's entry in the script".
