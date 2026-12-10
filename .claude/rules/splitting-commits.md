# Splitting one tree into several commits

When finished work has to go in as more than one commit:

- Build each commit's tree in turn, from the final files, and run the quick tests, `mypy` and `ruff check` on it
  before committing it. Don't stage single hunks with `git apply --cached --unidiff-zero`: with no context a hunk
  lands a few lines off among repeated lines (closing braces in `schema/`), and nothing says so.
- Split `CHANGELOG.md` a line at a time, not a hunk at a time: neighbouring lines belong to different commits.
- Write a commit's message file in an earlier step than the commit that reads it, and read the committed
  message back (`git log -1 --format=%B`). A failed write leaves the old file, and the commit takes it.
- Say in each commit's body which checks ran on its own tree and which only on the last one.
