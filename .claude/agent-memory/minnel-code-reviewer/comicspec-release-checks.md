---
name: comicspec-release-checks
description: Checks for comicspec release cuts (chore(release) commits): changelog coverage against the last tag, fixes to unreleased regressions, version strings, clause accuracy
metadata:
  type: project
---

Release cuts in comicspec (first noted 2026-12-04, cut of 0.2.0; precedent 7d5c145 for 0.1.1). The shape: Unreleased moves under `## [x.y.z] - date` below an empty `## [Unreleased]`, the version rises in `pyproject.toml`, `src/comicspec/__init__.py` and, through `uv lock`, `uv.lock` (three places as of 2026-12-09, the cut of 0.18.0; CI installs with `--locked` and fails on a stale lock; `git grep` the old version to confirm). The backlog has had no `### x.y.z` headings since 0.17.0. The tag is annotated, and the GitHub release is made by hand from the changelog's section once CI passes: no workflow makes it. `.claude/commands/release.md` is the procedure. No link references at the foot of CHANGELOG.md: the project has never had them.

**Fixed lines against the last tag, not against main.** A `fix` commit between the tag and main often repairs a regression an earlier commit in the same range made. Its line belongs in the changelog only if the bug was in the tagged release. Check by `git archive <tag> src` and `git archive <fix>^ src` into scratch, calling the function under both with `.venv/bin/python -I` (the system python3 can't parse 3.15 source) and `sys.path.insert(0, tree/src)`. On 2026-12-04 af24a1e's "tail aimed inside its own balloon points away" was 3768b1e's regression, never released (0.1.1 drew that tail hidden under the fill), while the same commit's dashed-balloon reorder did fix a 0.1.1-visible artefact (a dashed line across a whisper tail's base) that no line mentioned. Render both trees to PNG for anything visual.
**Why:** a commit body describes the bug relative to its parent, not to the last release.
**How to apply:** every `fix` in `<tag>..main` whose files a `feat` or `fix` in the same range also touched.

**Clauses naming several strips or characters.** "X and Y set them in black and white" read as both strips setting both; check each pairing with `grep -n 'from:' specs/*.yaml` (Mika is only in Detrás, Ren in Detrás and Presento, as of 2026-12-04).

Related: [[comicspec-review-checks]]
