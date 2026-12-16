---
name: comicspec-language-screen-checks
description: "Checks for the stop-word language lint (language.py, spec.wrong_language), voice defaults and screen panels (screen.py, spec._screen)"
metadata:
  type: project
---

Checks for the language lint, voice defaults, screen close-ups and the documentation site (first noted 2026-12-05, feat/0.5.0 at 100cc2d; re-check the code's shape before trusting a detail).

Split by topic on 2026-12-16; the rest is in [[comicspec-site-build-checks]].

**Language guess false positives.** The strips' own lines are no test: none of them hit the weak spots. Probe `language.guess` with ordinary short English lines carrying "I", "a" and "me" ("I need a hand", "I want a coffee" → ca; "Give me a minute", "Make me a sandwich" → es). Cause: `a` missing from `STOP["en"]`, and words in both the English and Romance lists (a, he, i, me, no, on, us) count on both sides in round one. A scratch fix (add `a`; drop shared words from both round-one counts) cleared every probe, kept all ten strips lint-clean and changed four strip lines' guesses (three to None, one to a correct `es`). Also: `speaks: []` was refused from ff3110d (0.5.1); Devanagari always reads as `hi`, and `sa` isn't a code, so the roadmap's Sanskrit strip can't be expressed. Write probes as scratch scripts run with `.venv/bin/python -I`.
**Why:** the module promises to "stay quiet rather than guess wrong", and the lint message tells the author their character is speaking the wrong language.
**How to apply:** any change to `STOP`, the round thresholds, the word regex or `LANGUAGES`.

**After the fix (1514d27, re-review 2026-12-05).** Round one drops `SHARED` (a, he, i, me, no, on, us) from both counts. Strips: five guesses changed, none to a wrong language (two English lines now `en`, three to None). The probes above now give None. Still open: Catalan `hi` is the English greeting and `ha` the laugh, so "Hi! Hi, Claudia!" reads `ca` (pre-existing), and "Hi, hi. No, I'm on a call" went None → `ca` because the shared words no longer weigh for English. Recall fell too: "Us ho dic jo", "Em sap greu, no ho sé", "Me lo dijo ayer", "No sé nada" now None.

**Threshold tests.** On 100cc2d every threshold mutant survived. After 1514d27's `test_the_language_guess_thresholds` these still survive: `deva >= 4`…`>= 6` (its only Hindi case, "नमस्ते", is six code points; "नमस" is three), round two's `least=0` ("de la que" reads `ca`), counting shared words on the English side ("No, me he ido a la casa de mi madre" goes es → None), and dropping `a` from `STOP["en"]` ("Make me a sandwich, a big one" goes None → es). `es >= ca` is equivalent (the floor rejects ties). Run mutants in a `git archive` copy: `pyproject`'s `pythonpath = ["src"]` puts the copy's `src` ahead of the editable install, so `.venv/bin/python -m pytest` from the copy tests the copy (confirm with a control mutation, e.g. `return "hi"` → `"en"`, that must fail). Pass `-B` to quick probes of successive mutants: a same-size edit in the same second reuses the stale `.pyc`.

**Screen panels.** Probe `spec.render`/`spec.lint` on a deep-copied loaded spec with one mutation each (`screen: laptop` as a string gave "screen has no a, l, o, p, t"; chat `size: 0` a ZeroDivisionError; a non-chat line with `speaker` set raises "not in this panel" even for the screen's own AI). Window title (1b42c45, 2026-12-05): `_title_bar` refuses len × 13 × `TITLE_CW` (.52) wider than the centred room, buttons' 58 px + 8 binding both sides; at a 240 px panel 10 chars fit, 11 don't, but no test pins that boundary. No PIL or fontTools in `.venv`: measure ink width by drawing a one-line SVG with `rsvg-convert -z 4` (env `PANGOCAIRO_BACKEND=fc`, `FONTCONFIG_FILE=fonts/fonts.conf`) and decoding the PNG with zlib by hand. Sentence case at 600 measured 0.46–0.52 em/char (agrees), all caps 0.60, `M`/`W` 0.84–0.88.

Related: [[comicspec-review-checks]], [[comicspec-ai-chat-checks]], [[comicspec-cast-checks]], [[comicspec-strip-checks]]
