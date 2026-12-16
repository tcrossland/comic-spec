---
name: comicspec-strip-record-checks
description: "Checks for what a strip branch records about itself, and scratch recipes: fix records against the diff, backlog and retro counts, plan entries, reviewing a fixed range"
metadata:
  type: project
---

Split from [[comicspec-strip-checks]] on 2026-12-16 (first noted 2026-12-05). Re-check the code's shape before trusting a detail.

**Fix records, checked against the diff and the render** (fifth review 2026-12-05, 8fd194d). Read each value a fix changed before trusting the words: f2283ae's body said the tea arm was "shorter" when it went .7 → .82, and the record said the cup "clears the screen's code" when it sat wholly on it (no length at that angle clears it; a scratch sweep of lengths shows that fast). A fix that shrinks a small figure under a background line can land it tangent instead (Nuria's hair flush under the fence rail): scan a 2× pixel column through the head with `txt:-`. Moving a prop onto a surface's end (`x` equal to the desk's `x1`) leaves it overhanging the corner. Background LEDs at a balloon's or mantle's edge show as slivers; zoom each balloon end.

**Backlog counts that name the number of specs.** The moods and named-poses why-nows say "N of M figure entries … across the eight specs"; a new strip makes them stale. Recount with a `yaml.safe_load` script over `specs/*.yaml` (people only: skip cast entries whose own or `from:` cast file has `kind`), with and without the new spec, to confirm the old figures first. Entries / three-or-more face keys / both arms: 84/16/20 over nine specs on main at 6b6344c, 88/16/21 with La frase semilla (2026-12-05; an earlier note's 79/16/17 didn't reproduce). Panel figures with no `who` and no `kind` count as people.

**Running scratch Python.** A `bash -c '… python3 - <<EOF …'` loop tripped Claude Code's rm safety check (no rm in it); write the script to a scratch file and loop in plain zsh with `${xy%,*}`/`${xy#*,}`.

**Rewritten plan entries.** Check an edited old Deviations entry against the new entry that cites it: on 2026-12-05 the old entry's `tail_to` clause was deleted while the new entry still said "the `tail_to` that record named".

**Reviewing a fixed range while the caller keeps working:** `git worktree add --detach <scratch>/wt <commit>` and render with `PYTHONPATH=<scratch>/wt/src` and the main `.venv`; `git worktree remove` it afterwards.

**Trying a fix in scratch.** `spec.cast_dirs` looks for `cast/` beside the spec and in its parents, so copy `cast/` into the scratch folder next to a `specs/` subfolder holding the edited spec.

**The branch can move while you review.** Re-run `git log --oneline -3` and `git status` before reporting; on 2026-12-05 two commits landed mid-review and changed the last two panels, and in the re-review two more (backlog moves) landed. Review the new HEAD too and say which findings belong to which commit; for backlog-only commits, `diff <(git show A:docs/backlog.md | sort) <(git show B:… | sort)` shows whether they only move lines.

- 2026-12-06 (docs/retro-siete, a retro's plan Corrections): recount each "N found, M more" claim from the strip's fix commits (cc458e7, 13d72e3, merge 40b69db bodies) and the plan's Deviations, tallying balloons by kind (top border, caption, tail on hair); the list of kinds must sum to the stated total.
