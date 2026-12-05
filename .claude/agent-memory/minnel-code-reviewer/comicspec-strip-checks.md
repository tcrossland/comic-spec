---
name: comicspec-strip-checks
description: Checks for branches that add a new strip spec in comicspec: unvalidated expression values, balloon-to-border and tail-tip measurements, swapped brows, alt text vs staging, branch moving mid-review
metadata:
  type: project
---

Checks for a new `specs/<strip>.yaml` with its examples (first noted 2026-12-05, feat/cefalopodos; re-check the code's shape before trusting a detail).

**Expression values are not validated** (as of 2026-12-05). `figure.face` picks eyes, mouth and brows with `if/elif` chains and silently draws nothing for an unknown value; `cephalopod.CEPH_KEYS` checks key names only. Los cefalópodos shipped `mouth: grin` (not a mouth: the list is `smile`, `open`, `o`, `flat`, `frown`, per `docs/spec-format.md`) and the octopus had no mouth while shouting, missed by a DoD record that said it had looked panel by panel. List every `eyes`/`brows`/`mouth` value the spec uses with `.venv/bin/python -I -c` + `yaml.safe_load` (system python3 has no yaml) and compare with the docs table. The sheet test and the render test both pass on unknown values.

**Brows `angry` and `worried` are drawn swapped** (`figure.face`, the `tilt` dict, checked 2026-12-05): for the left eye `angry` raises the inner end. Every sheet's expression row shows it. A strip that avoids them is fine; check the bug is tracked in `docs/backlog.md`, not only in an archived plan.

**Balloon edges and tails, measured.** Ellipse balloons are `M x0 cy A rx ry 0 1 0 x1 cy`; outline top is cy − ry − 2.5. Compare with the panel's `clipPath` top (`grep -o '<clipPath[^>]*>[^<]*<[^>]*>'`). Tail tips are the end point of the first `Q` in `M … Q … x y Q …`; balloons repeat (fill and outline), so dedupe. Cephalopod arms also match the Q pattern: pick tails by proximity to a balloon. On 2026-12-05 one balloon crossed the border by 5 px, its replacement sat 1.7 px under it, and a burst's tail tip rested on an octopus's glasses rim; zoom each tip at 2x then `-scale 300%`.

**Alt text vs staging.** Check "under X"/"beside X" against prop and figure x positions in the spec (a squid at x 305 "under" a cryostat at x 175).

**The branch can move while you review.** Re-run `git log --oneline -3` and `git status` before reporting; on 2026-12-05 two commits landed mid-review and changed the last two panels. Review the new HEAD too and say which findings belong to which commit.

**Seed phrases.** A BIP-39 English list with SHA-256 2f5eed53…dbda (2048 lines) may sit in the caller's scratchpad; check its hash, then recompute: 12 words → 132 bits, first 128 are entropy, last 4 must equal the first 4 bits of SHA-256(entropy). Run the script from a separate folder with `python3 -I`. See [[comicspec-backlog-checks]] for what a failed checksum does and doesn't show.

Related: [[comicspec-review-checks]], [[comicspec-cephalopod-checks]], [[comicspec-cast-checks]]
