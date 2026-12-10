---
description: Cut a release (shorten the changelog, raise the version, check, commit) and hand over the tag and push
argument-hint: <version, such as 0.19.0>
---

Cut release $ARGUMENTS. Run this only when I ask for a cut: I decide when and which version.

1. Read the state first: `git fetch --tags`, `git status -sb`, the last tag, and the commits since it. Stop and say so if the tree has changes to tracked files, if `main` is behind `origin/main`, or if the tag exists.
2. Shorten `## [Unreleased]` in `CHANGELOG.md` before moving it. Each entry is one short line: what changed for a user, and the key, flag or value to look up.
   - Order the groups Added, Changed, Fixed.
   - Merge entries for one thing (a key and its later values; a script's flags by what they are for) and point to the doc that holds the detail.
   - Name the release's new example strips in one line.
   - Drop an entry that only changes or fixes what this release adds: against the last tag it is part of the addition. Check a `fix` against the tagged code when in doubt, not against its parent commit.
   - Drop "no trace changes" and other notes that nothing a user sees has changed.
   - Keep any note an invariant or ADR asks for (a trace of a work in copyright names its ADR).
3. Move the section under `## [$ARGUMENTS] - YYYY-MM-DD` (today, ISO), below an empty `## [Unreleased]`. The changelog has no link references at its foot.
4. Raise the version in `pyproject.toml` and `src/comicspec/__init__.py`, then run `uv lock`: CI installs with `--locked` and fails on a stale `uv.lock`. `git grep` the old version to confirm there is no fourth place.
5. Run every command the Definition of Done names (build, tests, mypy, ruff) and the site build from `CLAUDE.md`. Say first how long they will take.
6. Commit the four files as `chore(release): $ARGUMENTS`, staged by path. The body says in a few lines what the release holds, what was cut from the changelog and why, and the checks with their results and the date. Say whether CI has run on the commits being released: if `main` is ahead of `origin/main`, it has not.
7. Do not tag or push. Give me one command that makes the annotated tag on the release commit and pushes `main` and the tag together: `git tag -a v$ARGUMENTS -m v$ARGUMENTS <commit> && git push origin main v$ARGUMENTS`. When the cut is made in a worktree, `main` isn't there to commit on: commit on the worktree's branch, and start the command with `cd <main checkout> && git merge --ff-only <branch> &&`.
8. After I push, wait for CI and Pages to pass on the release commit, then ask before making the GitHub release (`gh run list --limit 6` shows both runs by commit; `--commit` wants the full hash). No workflow makes it. Its notes are the changelog's section for the version, its title the tag, and it is marked latest: `awk '/^## \[$ARGUMENTS\]/{f=1;next} /^## \[/{f=0} f' CHANGELOG.md | gh release create v$ARGUMENTS --title v$ARGUMENTS --latest --notes-file -`. Confirm it with `gh release list --limit 2`.
9. If the backlog names no active plan and a finished plan is still in `docs/plans/`, say so; move it to `docs/plans/archive/` only when I ask, and repoint its relative links (the site builds plans, so `zensical build --strict` catches a broken one).

In the reply, list what the changelog lost: the entries dropped, and any merge that hides a detail I might want back.
