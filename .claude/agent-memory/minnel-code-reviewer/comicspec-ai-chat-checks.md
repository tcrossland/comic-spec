---
name: comicspec-ai-chat-checks
description: Review checks for comicspec AI cast members (ai.py), held phones (figure.held), chat balloons (lettering._chat), character sheets (sheet.py) and SVG animation; what found real bugs on 2026-12-04
metadata:
  type: project
---

Checks for the AI-cast, chat-balloon and sheet code (first noted 2026-12-04, branch feat/claudia; re-check the code's shape before trusting a detail).

**Chat balloon tails on a rounded rectangle** (`_chat` in lettering.py). The 2026-12-04 code puts the wedge base 6 px inside the *bounding box* exit point, ±7 px perpendicular to the tail, so near a corner (r = 10) a base point lands outside the rounded shape and its stroke shows as a notch. A sweep of 360 aims put a base point outside for about a third of them, all diagonal aims (roughly 15–50° off horizontal), which is the usual balloon-above-a-phone case. Check: parse the shape's x0/y0/x1/y1, test both base points with a rounded-rect `inside()` over 0–359°, and render a row of diagonal tails to PNG. Tests that only aim straight down miss it.

**AI figures accept any key.** `ai_figure(**kw)` merges into `AI_DEF` and validates only `device` and `state`; `ground`, `degrade`, `yaw`, `lean`, `line` pass silently (2026-12-04). `screen:` on a figure not holding a phone is also silently ignored until a balloon needs it. The house rule elsewhere (`checked()`, `card_of`) is to refuse what would be ignored.

**`held()` vs the drawn phone.** Verify by drawing `figure(**pose)` with `screen_mark` set to a unique colour, regex the 5×5 mark rect, apply the figure's `lean` rotation (hold sits inside the `rotate(lean)` group) then `translate(x,y) scale(s)` after `grounded(checked(...))`, and compare with `held(pose)` over random yaw, lean, s, arms, hand, degrade and ground. Matched within 0.1 px on 2026-12-04. `import comicspec.figure` returns the function (the package re-exports it): use `sys.modules["comicspec.figure"]`.

**SVG animation.** The `thinking` spinner uses SMIL `animateTransform` with `repeatCount="indefinite"`. It meets the CLAUDE.md "no scripts" rule to the letter, but endless auto motion is a WCAG 2.2.2 concern; check any new animation for a bound under 5 s or a reduced-motion path.

**Sheets.** `comicspec sheet cast/*.yaml -o <scratch> --format svg` then `cmp` against `examples/cast/*.svg` confirms the committed sheets match HEAD. `sheet.py` repeats layout defaults (page width 1216, gutter 14) in its camera maths.

**Originality of AI marks.** Judge the mark's shape against real assistants' logos (spark/starburst, knot, four-point star, ring); a plain colour or rounded square is generic. The user chose Claudia's colour knowingly (orange, then a near-black blood red, then hot pink `#FF69B4` in 454a6b1 on 2026-12-05); don't re-flag the colour, only a shape that reproduces a logo. When it changes, `git grep -i` the old colour's words ("dark red", "blood", the hex): the README alt text and `specs/presento.yaml`'s header comment both name it, and 454a6b1 left both saying red.

Related: [[comicspec-review-checks]]

- SMIL nesting (2026-12-05, thinking.py stars): an animateTransform on a child of a static `<g transform>` multiplies with it, so the first frame differs from the still. Print the markup and check each animated attribute against its wrapper.

- 2026-12-06 (feat/0-10-0, emit and temperaments): reviewed clean. Quick probe recipe that worked: loop bad values (bool, nan, ±inf, None, str, [], {}, 0, -1, nested) through `figure(emit=…)`, `cephalopod(shadow=…)`, `ai_figure(eyes=…)` under `python -I` and print only the ones not refused; every non-refusal must be a documented null. `emit: false`, `[]`, `null` mean none. `with_ai_mood` is a mood-beats-entry, panel-beats-mood merge like a person's; probe it through `spec.to_svg` with a dict spec (`panels`, `page.tiers`, `cast`), including `screen:`. `emit` strokes are coloured, so `even_lines` (INK only) skips them; `glow`'s three stacked strokes are paired by `wobble` as pair + single (cosmetic). Lint ignores emanations (hearts or cloud can sit under a balloon unwarned).
