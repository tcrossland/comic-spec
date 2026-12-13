---
description: Draft, render and review a new comic strip spec from an idea
argument-hint: <idea or roadmap item>
---

Make a new strip for: $ARGUMENTS

1. Read `CLAUDE.md`, `docs/spec-format.md` and `docs/lettering.md`. Check `docs/roadmap.md` in case the idea is already outlined there.
2. Write the script in a short table in your reply: panel, what we see, who says what (Spanish or English per character), and the gag. The joke lands in the last panel. Wait for my OK unless I said to go straight through.
3. Choose a page layout that serves the beats: wide panels for establishing shots, narrow for reactions, a borderless or slanted panel only where it adds something.
4. Create `specs/<slug>.yaml`. Reuse cast entries and backgrounds from existing specs where it fits; add a background or prop to `scenes.py` if needed, and document it in `docs/spec-format.md`.
5. Render to PNG after each panel and look at it. Check faces aren't covered by limbs (raise the far arm, not the near one), tails point at the right mouths, balloons sit in reading order and don't make tangents. Give a balloon of three lines or more `width: auto` rather than a hand-set width, so no word sits alone on a last line; place it with `at`, since `auto` chooses a width and never a position.
6. Run `.venv/bin/pytest -q`, re-render `examples/`, and summarise what you made in two lines.
