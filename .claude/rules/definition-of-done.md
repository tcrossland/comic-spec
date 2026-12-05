# Definition of Done

A change is not done until ALL of these hold. Do not report a task complete
until you have checked each one and can say which command or evidence confirms it.

- [ ] Builds cleanly (`.venv/bin/comicspec render specs/*.yaml -o out/`).
- [ ] Tests pass, including new tests for the changed behaviour (`.venv/bin/pytest -q`).
- [ ] Type hints check (`.venv/bin/mypy`).
- [ ] Lints cleanly (`.venv/bin/ruff check`).
- [ ] `minnel:code-reviewer` subagent run on the final branch diff before merge, with no
      Critical findings outstanding; skipped for a trivial branch if the project's working
      agreement names what counts. Until the branch is ready to merge, report this item as
      *pending*, not FAIL. Before it runs, record each command this list names that you ran,
      with its result and the commit it ran on (for a run made before committing, the commit
      that holds that tree), in that commit's body: branches merge locally, without a PR.
      While the files a command checks are unchanged, the reviewer cites that record rather
      than run the command again.
- [ ] For visual changes, the affected spec rendered to PNG and each panel looked at,
      cropped at 2x (see "Look at a render" in CLAUDE.md): no faces covered by limbs, tails
      pointing at the right speaker, balloons inside their panel, no tangents (balloons almost
      touching art or borders), captions and balloons not hiding text in the art (signs,
      boards), figures in poses other than standing reading as meant; and the strip's
      title, subtitle and alt text matching what it now shows.
- [ ] Project invariants in CLAUDE.md still hold.
- [ ] Active plan in `docs/plans/` updated: current stage advanced, items ticked or deviations recorded.
- [ ] Docs/comments updated if the public surface changed: `docs/spec-format.md` when the
      spec gains a key, CLAUDE.md's "Layout of the code" when a module is added, and
      `examples/` re-rendered.

If any item cannot be met, stop and say so rather than working around it.
