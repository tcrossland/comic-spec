# Definition of Done

A change is not done until ALL of these hold. Do not report a task complete
until you have checked each one and can say which command or evidence confirms it.

- [ ] Builds cleanly (`.venv/bin/comicspec render specs/*.yaml -o out/`).
- [ ] Tests pass, including new tests for the changed behaviour (`.venv/bin/pytest -q`: the full run,
      slow tests included; `-m "not slow"` is for working, and doesn't count here).
- [ ] Type hints check (`.venv/bin/mypy`).
- [ ] Lints cleanly (`.venv/bin/ruff check`).
- [ ] `minnel:code-reviewer` subagent run once on the final branch diff before merge, not
      after every change, with no Critical findings outstanding; skipped for a trivial
      branch, as the working agreement in CLAUDE.md names it (a strip-only change). Run it on Sonnet
      (`model: "sonnet"` on the Agent call), re-runs included. Re-run it only where its
      description says; check any other fix against its finding yourself, and new work after
      the last re-run against this list. Until the branch is ready to merge, report this
      item as *pending*, not FAIL. Before it runs, record each command this list names that you ran,
      with its result and the commit it ran on (for a run made before committing, the commit
      that holds that tree), in that commit's body: branches merge locally, without a PR.
      If the review runs before the first commit, give it that record in its prompt, and copy
      the record into the first commit's body. While the files a command checks are
      unchanged, the reviewer cites that record rather than run the command again.
- [ ] For visual changes, the affected spec rendered to PNG and each panel looked at,
      cropped at 2x (see "Look at a render" in CLAUDE.md): no faces covered by limbs, tails
      pointing at the right speaker, balloons inside their panel, no tangents (balloons almost
      touching art or borders), captions and balloons not hiding text in the art (signs,
      boards), figures in poses other than standing reading as meant; and the strip's
      title, subtitle and alt text matching what it now shows. A change to how a head or
      figure is drawn is also rendered as a turnaround in light hair, at yaw 0, 45, -45, 90,
      -90 and 180 and at pitch -40 and 40, and looked at.
- [ ] Project invariants in CLAUDE.md still hold.
- [ ] Active plan in `docs/plans/`, when the backlog names one, updated: current stage advanced, items
      ticked or deviations recorded.
- [ ] A user-facing change has its line under `## [Unreleased]` in `CHANGELOG.md` in the same
      commit; a plan doesn't defer it to a later stage.
- [ ] Docs/comments updated if the public surface changed: `docs/spec-format.md` when the
      spec gains a key, CLAUDE.md's "Layout of the code" when a module is added, and
      `examples/` re-rendered.

If any item cannot be met, stop and say so rather than working around it.
