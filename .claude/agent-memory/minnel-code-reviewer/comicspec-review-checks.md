---
name: comicspec-review-checks
description: "Recurring checks for any comicspec renderer review: Definition of Done records, off-plan work, private-cast leaks, vendored fonts and CI pins, Python floor and ruff"
metadata:
  type: project
---

Recurring review checks for the comicspec renderer (first noted 2026-12-04; pruned 2026-12-13, each claim marked "probed" was re-run that day). Re-check the code's shape before trusting a detail. Checks for one area live in its own note: strips in [[comicspec-strip-checks]], scenes and props in [[comicspec-scene-checks]], ink and shadows in [[comicspec-ink-scenery-checks]], keys and probes of a spec in [[comicspec-keys-schema-checks]], cast in [[comicspec-cast-checks]], the tracer in [[comicspec-tracing-checks]], font widths in [[comicspec-text-measure-checks]].

Split by topic on 2026-12-16; the rest is in [[comicspec-review-compare-checks]], [[comicspec-review-figure-checks]].

## Records, privacy, supply

**DoD records edited in place.** A record labelled "at the tree of commit X" can be rewritten by a later commit to describe that commit's content. Check the label against `git show X:<file>` and re-run what the later commit touched. A "none touching a head" or "balloons clear of borders" record has been wrong on a panel the fix didn't touch, so look at every panel ([[comicspec-strip-balloon-checks]] has the measuring recipe).

**Off-plan work.** New or renamed keys not logged under the plan's Deviations, a backlog item part-delivered and left unticked, and a new module missing from CLAUDE.md's "Layout of the code" have each been found; check all three. Compare the layout list with `ls src/comicspec` and each line with its module's docstring.

**Private cast leaks.** `private/` is gitignored and CLAUDE.md forbids copying private characters into tracked files. Check new prose in docs, the backlog and commit messages against tracked `cast/`, `specs/` and `docs/roadmap.md` only: a trait no tracked file has came from `private/`. Don't read `private/` unless the caller says the user allowed it, and never quote it in a report. For a public cast file the caller says is a deliberate copy of a private look (allowed at the user's request: look keys only, no name, notes or provenance), the recipe is in [[comicspec-cast-checks]].

**Vendored fonts and CI pins** (`fonts/`, `.github/workflows/`). Verify a vendored file against upstream by git blob SHA: `gh api repos/google/fonts/contents/ofl/<family>` lists each file's sha; compare with `git ls-tree -r <branch> fonts/`. A text file can differ only by CRLF (`core.autocrlf=input`). Encode Sans Expanded's files match impallari/Encode-Sans, not google/fonts. Read licences from the font's own name table (IDs 0, 13, 14) with a small struct parser under `python3 -I`; fontTools isn't installed. Check the render setup with `FONTCONFIG_FILE=<abs>/fonts/fonts.conf fc-match <family> file` from a scratch cwd. For action pins, `gh api repos/<owner>/<repo>/git/ref/tags/<tag>` gives the commit; read LICENSE and action.yml at that SHA. Loop over "repo tag sha" strings in `bash -c`: zsh doesn't word-split `set -- $r`, and needs a `?ref=` URL quoted.

**Python floor.** 3.15 since build/python-3.15 (reviewed 2026-12-05); CI tests 3.15 alone. The old check (compile under `/usr/bin/python3` 3.9) no longer applies: the sources use t-strings, `lazy import` and `frozendict`, so import any tree with `.venv/bin/python -I`, never the system `python3`. See [[comicspec-markup-python-checks]].

**Lint (ruff).** Since build/ruff (reviewed 2026-12-05): `ruff~=0.17.6` in the `dev` dependency group (installed by `uv sync` since 0.18.0; the `dev` and `docs` extras are gone), `select = ["F", "E9"]`, CI's test job runs `ruff check` after mypy; the DoD names it. `ruff check --show-files` lists what it covers (16 src, 3 tests, 1 script then). It parses `lazy import`/`lazy from` and t-strings: an unused lazy import is F401, a name used only inside `t"{x}"` counts as used (probed). It honours `.gitignore` only inside a git repo: in a `git archive` copy with no `git init`, `private/` and `out/` get linted (probed), so `git init -q` a scratch copy before linting it, or note that no exclude is set. `.ruff_cache/` writes its own `*` .gitignore. Licence: METADATA `License-Expression: MIT`, no Requires-Dist; dev-only binary.
