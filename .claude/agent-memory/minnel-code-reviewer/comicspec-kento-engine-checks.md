---
name: comicspec-kento-engine-checks
description: scripts/trace_art.py --pixels kento (sorted_pixels, through_kento, kento_settings): probe recipes, wiring mutants that survive, doc claims checked, private-repo reference
metadata:
  type: project
---

First noted 2026-12-15 (claude/kento-tracer-594117, uncommitted). Re-check the code's shape first.

**Setup.** kento is the maintainer's own Rust program (its own repository, binary at `target/release/kento`, Apache-2.0 in LICENSE and Cargo.toml, not published while comic-spec is). The docs, CHANGELOG and the not-found error say it is not published yet; check they still do, or link it once it is. Originals for 16 artworks sit in the main checkout's `private/art/originals` (sha-prefixed names; `source(art, None, cache)` finds them with no network; the 8 Yoshida-style and 3 in-copyright works are not there). Probe scripts: load the tracer as `ta` (see the tracing note), set `KENTO`, call `ta.sorted_pixels(art, src, "magick"|"kento")`, run with `-I` from the scratchpad.

**Verified 2026-12-15.** Default engine byte-identical (`--check rhinoceros` output identical against HEAD's script). Block differences kento vs magick on 16 artworks: 0.12% to 14.7%, matching the doc's "0.1% to 15%"; kento 0.2 to 1.0 s, magick 2 to 40 s; ink orders equal. `--check --pixels kento` on great-wave says "differs" (5.06%): documented. `kento_settings` for all 27 entries passes kento's own settings validation (probe with a tiny PNG: only the region check fails). `--order`, `--bench --jobs 2` work through kento. Anchor slug for the new heading checked with python-markdown toc.

**Survivors (pinned since).** Fixed on the same branch by `test_pixels_kento_runs_kento_for_each_run_that_sorts_pixels` and `test_a_bench_through_kento_leaves_out_an_entry_kento_fails_on` (a failing stand-in kento that leaves a `kento.ran` file); each mutant below now fails a test. Originally: mutating `main` to pass `"magick"` to `pixels(...)`, dropping `args.pixels` from `tune_one`/`bench_one`, or from `--order`, passes every test: the `EACH_ENGINE` kento cases cannot tell which engine ran (the toy gives 0.0% block difference). Only the monkeypatched `lambda art, original, engine` stubs fail, on a TypeError, when the argument is dropped entirely. Fix shape: a stand-in kento (as `stand_in` does) or a spy on `through_kento` in a `main` test. Scratch recipe: copy `scripts/` and `tests/` to the scratchpad, symlink `src`, `docs`, `examples`, `cast`, `specs`, `schema`, `fonts`; BSD `sed -i` needs `''`, so mutate with a small `python -I -c` replace that asserts the count.

**Error paths (fixed on the branch: each now names the artwork, and a refused entry is left out of a bench).** Malformed output (`read_pgm` ValueError) and a kento that exits 0 without writing a file (FileNotFoundError) both end in a bare traceback; `read_pgm` accepts "-1 -1" with one pixel byte (`through_kento`'s size check catches it). `bench_one` catches SystemExit only around `source()`, so a refused entry stops the whole bench.

**Test helper (fixed: `is_file` and `expanduser`).** `found_kento()` used `os.access(X_OK)`, true for a directory: `KENTO=/tmp` fails 7 tests instead of skipping (`kento_exe` uses `is_file`). It also skips `expanduser`.

**Doc drift to look for.** "the seconds ImageMagick took to sort" in `benched`'s docstring and the bench section after an engine is added; "--palette and --kind's measures stay on ImageMagick" while the script refuses the combination.
