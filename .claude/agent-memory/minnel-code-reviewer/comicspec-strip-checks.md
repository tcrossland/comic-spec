---
name: comicspec-strip-checks
description: "Checks for a new strip spec: unvalidated expression values, swapped brows, alt text vs staging, maths recomputed from the spec, key probes, a branch moving mid-review"
metadata:
  type: project
---

Checks for a new `specs/<strip>.yaml` with its examples (first noted 2026-12-05, feat/cefalopodos; re-check the code's shape before trusting a detail).

Split by topic on 2026-12-16; the rest is in [[comicspec-strip-balloon-checks]], [[comicspec-strip-edge-checks]], [[comicspec-strip-mobile-checks]], [[comicspec-strip-record-checks]].

**Expression values are not validated** (as of 2026-12-05). `figure.face` picks eyes, mouth and brows with `if/elif` chains and silently draws nothing for an unknown value; `cephalopod.CEPH_KEYS` checks key names only. Los cefalópodos shipped `mouth: grin` (not a mouth: the list is `smile`, `open`, `o`, `flat`, `frown`, per `docs/spec-format.md`) and the octopus had no mouth while shouting, missed by a DoD record that said it had looked panel by panel. List every `eyes`/`brows`/`mouth` value the spec uses with `.venv/bin/python -I -c` + `yaml.safe_load` (system python3 has no yaml) and compare with the docs table. The sheet test and the render test both pass on unknown values.

**Brows `angry` and `worried` are drawn swapped** (`figure.face`, the `tilt` dict, checked 2026-12-05): for the left eye `angry` raises the inner end. Every sheet's expression row shows it. A strip that avoids them is fine; check the bug is tracked in `docs/backlog.md`, not only in an archived plan.

**Alt text vs staging.** Check "under X"/"beside X" against prop and figure x positions in the spec (a squid at x 305 "under" a cryostat at x 175).

**Seed phrases.** A BIP-39 English list with SHA-256 2f5eed53…dbda (2048 lines) may sit in the caller's scratchpad; check its hash, then recompute: 12 words → 132 bits, first 128 are entropy, last 4 must equal the first 4 bits of SHA-256(entropy). Run the script from a separate folder with `python3 -I`. See [[comicspec-backlog-source-checks]] for what a failed checksum does and doesn't show.

- 2026-12-06 (feat/bajo-la-ola, shore.py, greatwave.py, art.py): probe new keys with PYTHONPATH=src and a script file (python -c with exec trips the worktree guard); spec-level null on a bool flag means default. Found a speaker tail tip touching a hair spike on a back-view head, which the lint now catches (61cbe55); helper copies across modules (_seed same as collage, _flag twice, _at Bezier twice, unused _text); CHANGELOG lists each new strip as "an Nth example strip" and this branch omitted it.

- 2026-12-08 (feat/strip-squeeze, maths strip + vectors.py): recompute each panel's drawn numbers from the spec (lengths, angle via atan2, dot products), not the comments: panel 4 arrows leaned 37 degrees while its bar was split for 20 (cos^2). Balloons hid the very corner a panel is about (dashed rectangle) and lattice dots the panel is about; tails crossed a dashed ceiling. Prop tests were thorough; suggest pinning a strip's maths in a test.

- 2026-12-08 (The Squeeze re-review, b29d473): a test that reads a strip's spec for its maths (`tests/test_vectors.py`) checks the arrows and the lattice but not that each `span`'s corners equal the arrows' tips; recompute that by hand. `span` collinear test uses an absolute 1e-9 on the cross product, so a near-line (area ~1e-9 px²) still draws out-and-back. Render check: crop panels at 2x for balloon vs lattice dots (dots are tangent hazards), and mobile `panels:` camera overrides.

- Alt text vs render (2026-12-11, putting-it-up): check each prop's placement words (sill vs floor) and held objects (watch vs phone) in the alt against the spec; the author wrote alt before the last edits.

Related: [[comicspec-review-checks]], [[comicspec-cephalopod-checks]], [[comicspec-cast-checks]]
