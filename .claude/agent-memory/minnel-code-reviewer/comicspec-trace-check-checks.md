---
name: comicspec-trace-check-checks
description: scripts/trace_art.py --check (exact text, apart, --diffs pictures drawn by kento) and .github/workflows/trace-check.yml: probe recipes, drawable() and pictured(), job timing, run logs via gh, test gaps
metadata:
  type: project
---

First noted 2026-12-07; extended 2026-12-15 (fix/trace-check-by-pixels, fe31a29, `--check --diffs`; re-run on fix 6f43002 the same day: the probe findings below were fixed by `pictured()`, re-probed clean). Re-check the code's shape before trusting a detail. Tracer notes in [[comicspec-tracing-checks]].

**`apart` (checked 2026-12-07, feat/trace-check-close; `CLOSE` and the near-pass went with ImageMagick, 2026-12-17: a check passes only the same text, and `apart` only says how far off a differing one is).** Probe malformed JSON by calling `apart` with `layers` as a string, dict, null, list-width, 100k-deep nesting: all give None. Check test constants against real lengths: a test's `SEA` "480 characters" was 520 and the asserted sums were off, yet passed because `max()` picked the sub-path term; when a function returns `max(a, b)`, check each test makes each term the winner. Metric ignores content of equal-length paths (floor `float_info.min`, prints "0.00% apart").

**Workflow (read 2026-12-13).** `.github/workflows/trace-check.yml`: its upload steps now key on `steps.check.outcome` (read 2026-12-13), where a bare `if: failure()` fired for any failed step. `trace_art.py`'s `SystemExit` messages (a SHA refusal) exit 1, the same as a differing check. Default-mode `write()` skips a level whose text matches the committed file, so a copy of `src/comicspec/art/<name>.*` mixes committed and fresh. Since 2026-12-17 the job installs neither ImageMagick nor librsvg: kento draws every picture.

**`--diffs` pictures (checked 2026-12-15, redrawn by kento 2026-12-17).** `diff_picture`: kento draws both texts (`drawn_trace`) at the committed frame times `DIFF_SCALE`, Python marks the differing pixels, `side_by_side` lays the three panes in an 8-pixel border, and `png` writes it. `pictured` turns a `KentoRefused` or `OSError` into a `no picture:` line and refuses a committed trace of another frame (one stretched over the other differs everywhere), so a picture never changes a check's verdict. Probes: load the script as `ta`, build texts from a committed trace with one edit, call `drawable` then `pictured`; try odd fills and paths, bool width/height and deep nesting (which raised `RecursionError` from `drawable` and `apart` under rsvg; re-probe under kento). Test gap: mutating away `old is not None` in the main loop survives (a missing committed file would print "isn't a trace"); tests only cover `{}`. `check()` is now used only by tests, `main` re-implements its loop via `compared()`.

**Run logs and timing.** `gh run view <id> --json jobs --jq ...` lists conclusions and step times; `--log-failed | grep 'differs from'` gives the failing levels. Run 49412652647 (2026-12-14): 8 jobs failed, 1 cancelled (sailing-boats-night: check step 31 min, then "Keep this runner's traces" re-traces and hit the 60 min job timeout), not "nine failed". On a `--check` change, read its help and docs/tracing.md for what it says it writes (`--diffs` writes pictures). The upload step sits right after the check, before the re-trace, so pictures survive that timeout.


**Re-run on 6f43002 (2026-12-15).** Bool, nan, inf and huge-width old frames all come out as a `no picture:` line. Still untested: the `except OSError` branch and the `os.access(W_OK)` refusal (only the under-a-file case is tested); probe the first with a png path under a file (`File exists`). `--diffs` and `--refused` are checked and written as the same expanded folder (seen 2026-12-28). The docs' "nine Oklab entries all failed" holds: ARTWORKS with a url and `space == "Oklab"` are exactly the nine failed jobs (check by importing the script as a module and listing `kind`/`space`).

Refused and accepted originals (hashes, `--refused`) are in [[comicspec-original-hash-checks]].
