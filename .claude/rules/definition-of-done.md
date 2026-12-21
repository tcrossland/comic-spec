# Definition of Done

A change is not done until every item that applies to it holds. Do not report a task complete
until you have checked each one and can say which command or evidence confirms it.

## Which items apply

A change fits the first or the second row only when it touches nothing else; anything else is the third
row. The site build, invariants, the plan, the changelog and the record apply to every row.

| The change touches | Build | Tests | mypy, ruff | Review | Looked at |
|---|---|---|---|---|---|
| Only docs, rules, the backlog, a plan, a `.gitignore`, or the settings (not a hook or its script), command files and notes under `.claude/` | no | no | no | yes | no |
| Only a strip: its spec, its renders, its changelog line | yes | yes | no | no: the maintainer reads the strip | its panels |
| Anything else: renderer code, a cast file, a trace, a script, a test, `pyproject.toml`, `uv.lock`, a schema, a font, a workflow | yes | yes | yes | yes | what it draws differently |

In a fresh worktree, run `uv sync` first (`uv sync --group docs` for the site): the commands below
and some tests call `.venv/bin/` under the tree's root.

## Items

- [ ] Builds cleanly (`.venv/bin/comicspec render specs/*.yaml -o out/`).
- [ ] Tests pass, including new tests for the changed behaviour (`.venv/bin/pytest -q`: the full run,
      slow tests included; `-m "not slow"` is for working, and doesn't count here).
- [ ] Type hints check (`.venv/bin/mypy`).
- [ ] Lints cleanly (`.venv/bin/ruff check`).
- [ ] The site builds with no broken link (`.venv/bin/python scripts/site_pages.py &&
      .venv/bin/zensical build --strict`).
- [ ] `/minnel:premerge` run once on the final branch diff before merge, not after every change,
      with its `minnel:code-reviewer` subagent on Sonnet (`model: "sonnet"` on the Agent call,
      re-runs included) and no Critical findings outstanding. Re-run it only where that skill
      says; check any other fix against its finding yourself, and new work after the last re-run
      against this list.
      Until the branch is ready to merge, report this item as *pending*, not FAIL.
- [ ] Each command above that you ran is recorded, with its result and the commit it ran on (for
      a run made before committing, the commit that holds that tree), in that commit's body:
      branches merge locally, without a PR. A command the table leaves out is recorded as not
      run, with the row that says so. If the review runs before the first commit, give it the
      record in its prompt and copy it into the first commit's body. While the files a command
      checks are unchanged, the reviewer cites the record rather than run the command again.
- [ ] For visual changes, the affected spec rendered to PNG and each panel looked at,
      cropped at 2x (see "Look at a render" in CLAUDE.md): no faces covered by limbs, tails
      pointing at the right speaker, balloons inside their panel, no tangents (balloons almost
      touching art or borders), captions and balloons not hiding text in the art (signs,
      boards), figures in poses other than standing reading as meant; and the strip's
      title, subtitle and alt text matching what it now shows. A change to how a head or
      figure is drawn is also rendered as a turnaround in light hair, at yaw 0, 45, -45, 90,
      -90 and 180 and at pitch -40 and 40, and looked at.
      When a change re-renders more than five strips: list the examples whose SVG changed,
      look at every one of them at page size, and at 2x at one changed panel from each and at
      every panel a lint warning names. Say how many were looked at each way.
- [ ] Project invariants in CLAUDE.md still hold.
- [ ] Active plan in `docs/plans/`, when the backlog names one, updated: current stage advanced,
      items ticked or deviations recorded.
- [ ] A user-facing change has its line under `## [Unreleased]` in `CHANGELOG.md` in the same
      commit; a plan doesn't defer it to a later stage.
- [ ] Docs/comments updated if the public surface changed: `docs/spec-format.md` when the
      spec gains a key, CLAUDE.md's "Layout of the code" when a module is added, and
      `examples/` re-rendered.

If any item cannot be met, stop and say so rather than working around it.
