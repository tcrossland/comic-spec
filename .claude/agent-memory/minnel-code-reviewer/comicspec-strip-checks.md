---
name: comicspec-strip-checks
description: Checks for branches that add a new strip spec in comicspec: unvalidated expression values, balloon and burst gaps to borders and art measured in SVG and PNG, swapped brows, scratch renders of a candidate fix, alt text vs staging, branch moving mid-review
metadata:
  type: project
---

Checks for a new `specs/<strip>.yaml` with its examples (first noted 2026-12-05, feat/cefalopodos; re-check the code's shape before trusting a detail).

**Expression values are not validated** (as of 2026-12-05). `figure.face` picks eyes, mouth and brows with `if/elif` chains and silently draws nothing for an unknown value; `cephalopod.CEPH_KEYS` checks key names only. Los cefalópodos shipped `mouth: grin` (not a mouth: the list is `smile`, `open`, `o`, `flat`, `frown`, per `docs/spec-format.md`) and the octopus had no mouth while shouting, missed by a DoD record that said it had looked panel by panel. List every `eyes`/`brows`/`mouth` value the spec uses with `.venv/bin/python -I -c` + `yaml.safe_load` (system python3 has no yaml) and compare with the docs table. The sheet test and the render test both pass on unknown values.

**Brows `angry` and `worried` are drawn swapped** (`figure.face`, the `tilt` dict, checked 2026-12-05): for the left eye `angry` raises the inner end. Every sheet's expression row shows it. A strip that avoids them is fine; check the bug is tracked in `docs/backlog.md`, not only in an archived plan.

**Balloon edges and tails, measured.** Ellipse balloons are `M x0 cy A rx ry 0 1 0 x1 cy`; outline top is cy − ry − 2.5. Compare with the panel's `clipPath` top (`grep -o '<clipPath[^>]*>[^<]*<[^>]*>'`). Tail tips are the end point of the first `Q` in `M … Q … x y Q …`; balloons repeat (fill and outline), so dedupe. Cephalopod arms also match the Q pattern: pick tails by proximity to a balloon. On 2026-12-05 one balloon crossed the border by 5 px, its replacement sat 1.7 px under it, and a burst's tail tip rested on an octopus's glasses rim; zoom each tip at 2x then `-scale 300%`.

**Bursts and art, measured** (re-review 2026-12-05). A burst is a 28-point `poly` (`M… L…Z`), not an `A` ellipse, stroked 5 wide: ink reaches 2.5 px past its points. Panel borders are stroked 3 (inner edge = clip edge ± 1.5). Its size comes from the longest wrapped line (`lettering.balloon`: rx × 1.08 × 1.32), so lowering `width` doesn't shrink it once one word sets the line ("BLOCKCHAIN!" ≈ 198 px wide). For a gap to art, scan a 2x PNG row with `magick X.png -crop 80x1+X+Y +repage txt:-` from the spike tip and count pixels to the next `#1E1A16` outline. The fix to a burst crossing a border in 8982d61 left it 1.7 px off the left border and 0.5 px off the mantle, and a moved oval's tail ran ~1 px along a monitor's bezel; the DoD record said "no balloon touching a border". Measure every balloon a fix moves, not only the one flagged.

**Gap records, checked from the SVG** (second re-review 2026-12-05, eafa0d8). The re-fix moved the burst by `at` fraction, and `at` is a fraction of the panel, so reframing with `camera` doesn't move a balloon at all; it landed 1.7 px off the border again while the record said 12 px. Take the gap from the SVG: min x of the 28-point poly − 2.5 − (clip x + 1.5); then confirm on the PNG. `rows.py`-style helpers print dark backgrounds and outlines alike as `#`, so read the colours with `txt:-` before counting. A tail aimed at a squid's mouth from above crosses its fin and ends inside the mantle ("a tail ends on a head" is the backlog's lettering lint); for a head-down cephalopod the balloon belongs beside the face, not above.

**Tail tips on background lines; props out of frame** (fourth review 2026-12-05, b30414e). The datacentre's rack uprights are ink `#1E1A16`, 2.5 px wide: panel 5's tail tip of Los cefalópodos ended on one, and no record caught it because records only measure tip-to-speaker. Sample the tip's row with `txt:-` and look for ink either side. A prop can sit wholly outside its panel: the panel's outer `<g transform="translate(tx ty) scale(z)">` maps scene x to page x (`tx + z·x`); compare each `under`/`over` prop's page x with the `clipPath`. The README alt named a padlock at scene x 500 that drew at page x ≥ 416 in a panel ending at 394.6. Also check figures drawn over background lines at eye height (a fence rail behind a small figure's glasses).

**Fix records, checked against the diff and the render** (fifth review 2026-12-05, 8fd194d). Read each value a fix changed before trusting the words: f2283ae's body said the tea arm was "shorter" when it went .7 → .82, and the record said the cup "clears the screen's code" when it sat wholly on it (no length at that angle clears it; a scratch sweep of lengths shows that fast). A fix that shrinks a small figure under a background line can land it tangent instead (Nuria's hair flush under the fence rail): scan a 2× pixel column through the head with `txt:-`. Moving a prop onto a surface's end (`x` equal to the desk's `x1`) leaves it overhanging the corner. Background LEDs at a balloon's or mantle's edge show as slivers; zoom each balloon end.

**Every balloon's top against its panel, from the SVG, not only moved ones** (La especificación, 2026-12-05). A three-line `small` balloon at `at: [0.5, 0.13]` in a 340-high tier crossed the top border by 2.3 px, under a DoD record that said each panel was looked at and tails checked at 2×. List every ellipse (`M x0 cy A rx ry 0 1 0 x1 cy`) and every chat rect (`M x0+r y0 H…`, r 10) and compute ink top − (clip top + 1.5); anything under ~8 px is a tangent. Lowering a balloon pushes its side into a neighbour below and its tail tip into hair: sweep `at` in scratch with a small measuring script (ellipse-to-rect distance, tail tip) and confirm the tip-to-hair gap on a 2× pixel column.

**Props against background edges, limbs against devices.** A per-panel `desk` `x2` changed to reach a moved laptop put the desk's side 3 px from the bed's left outline (doubled line): page x of a prop edge is `cx_page + zoom·(x − camera_x)`; the bedroom bed's rect `x` is in the SVG. A raised forearm holding a mug grazed the laptop's top-left corner, outline on outline; scan the 2× row at the corner with `txt:-`. Moving the AI (`{who: claudia, x: …}` per panel) clears it.

**Backlog counts that name the number of specs.** The moods and named-poses why-nows say "N of M figure entries … across the eight specs"; a new strip makes them stale. Recount with a `yaml.safe_load` script over `specs/*.yaml` (people only: skip cast entries whose own or `from:` cast file has `kind`), with and without the new spec, to confirm the old figures first (79/16/17 on main, 2026-12-05).

**Running scratch Python.** A `bash -c '… python3 - <<EOF …'` loop tripped Claude Code's rm safety check (no rm in it); write the script to a scratch file and loop in plain zsh with `${xy%,*}`/`${xy#*,}`.

**Rewritten plan entries.** Check an edited old Deviations entry against the new entry that cites it: on 2026-12-05 the old entry's `tail_to` clause was deleted while the new entry still said "the `tail_to` that record named".

**Reviewing a fixed range while the caller keeps working:** `git worktree add --detach <scratch>/wt <commit>` and render with `PYTHONPATH=<scratch>/wt/src` and the main `.venv`; `git worktree remove` it afterwards.

**Trying a fix in scratch.** `spec.cast_dirs` looks for `cast/` beside the spec and in its parents, so copy `cast/` into the scratch folder next to a `specs/` subfolder holding the edited spec.

**Alt text vs staging.** Check "under X"/"beside X" against prop and figure x positions in the spec (a squid at x 305 "under" a cryostat at x 175).

**The branch can move while you review.** Re-run `git log --oneline -3` and `git status` before reporting; on 2026-12-05 two commits landed mid-review and changed the last two panels, and in the re-review two more (backlog moves) landed. Review the new HEAD too and say which findings belong to which commit; for backlog-only commits, `diff <(git show A:docs/backlog.md | sort) <(git show B:… | sort)` shows whether they only move lines.

**Seed phrases.** A BIP-39 English list with SHA-256 2f5eed53…dbda (2048 lines) may sit in the caller's scratchpad; check its hash, then recompute: 12 words → 132 bits, first 128 are entropy, last 4 must equal the first 4 bits of SHA-256(entropy). Run the script from a separate folder with `python3 -I`. See [[comicspec-backlog-checks]] for what a failed checksum does and doesn't show.

Related: [[comicspec-review-checks]], [[comicspec-cephalopod-checks]], [[comicspec-cast-checks]]
