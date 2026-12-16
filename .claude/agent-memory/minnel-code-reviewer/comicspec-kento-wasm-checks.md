---
name: comicspec-kento-wasm-checks
description: trace_art.py run_kento (kento.wasm under wasmtime), --curves kento, --check exactness: symlink originals, import order, ink case, mutants that survive, probe recipes
metadata:
  type: project
---

First noted 2026-12-16 (claude/kento-wasm-hookup, 93fc734..8fed5a2). Re-check the code's shape first. Engine notes: [[comicspec-kento-engine-checks]].

**Setup.** `~/.cache/comicspec/kento-<sha16>.wasm` is already there on the maintainer's machine, so every kento test runs (75 under `-k "kento or curves or wasm or check or download"`, 7 s). Originals for 24 of 27 artworks are in the main checkout's `private/art/originals` (not soup-can, aneto-caldo, avecrem); `ta.source(art, None, that_dir)` finds them. Probe scripts load the tracer as `ta` (importlib, `sys.modules` entry first) and run with `-I` from the scratchpad. Reusing the test fixtures: a scratch test file doing `sys.path.insert(tests)` and `from test_trace import *`, run with `-k <name> -s` (without `-k` it collects every test).

**Found 2026-12-16 (all fixed by b86b123, re-checked by mutation the same day).**
- `run_kento` preopens `original.resolve().parent` but names `/original/<original.name>`: a symlink in an `--originals` folder whose target has another name fails with `os error 44` (the `--source` route resolves first, so it is safe). Fix: resolve `original` at the top and compare `arg` with the resolved path; preopening `original.parent.resolve()` would not do (a link out of the preopen isn't followed).
- `run_kento` imports wasmtime itself before `kento_component`, the only `ImportError` catch: without wasmtime the "run `uv sync`" message is dead (probe: `sys.modules["wasmtime"] = None`). No test for that message.
- Lower-case inks (palette, `line`, `spray`) in a `--config` entry: kento writes capitals, Python as given, so `--curves kento` text differs from Python's. `HEX_INK` accepts both cases. Probe with the toy fixture and `dataclasses.replace(art, line="#aabbcc")`.
- `str(e).strip().splitlines()[0]` raises IndexError on an empty message (`str(wasmtime.WasmtimeError(''))` is `''`).

**Mutants that survive after b86b123:** the empty-message fallback in `run_kento` (`or [type(e).__name__]`, no test), `.removesuffix("/.")`. Killed by b86b123's tests: link name, fs_mutable, cached-hash check, `_ink` upper, import order, either term of `least`. Earlier list, before the fix (run `pytest tests/test_trace.py -k "kento or curves or wasm or check or download"` in a scratch copy): `fs_mutable=False` to True (the read-only claim holds by hand: writing into `/original` gives `os error 63`, no test); the cached file's hash check in `kento_wasm` dropped (no test of a corrupt cached file being replaced); the first term of `curve_settings`' `least` max (the test's second term always wins, the `max()` trap in [[comicspec-trace-check-checks]]); `.removesuffix("/.")` (WASI takes `/work/.`). Killed: `exact = False` in `--check`.

**Verified.** Default path byte-identical: `--check great-wave --originals DIR` says up to date for four levels; `_number` old vs new on 2M random (units, decimals) equal; `pow(x, .5)` and `sqrt` differ in about 0.1% of random products on macOS (so `within`'s mid can move one ulp: harmless to text). kento's curves equal Python's text on mona-lisa, takiyasha-left, rhinoceros, madame-x (focus works) and great-wave, 4 levels each. wasmtime 51.0.0 METADATA: `License-Expression: Apache-2.0 WITH LLVM-exception`, no runtime dependencies; `uv lock --check` clean. A `Path` arg outside `work` that isn't the original gives a bare ValueError from `guest()` (no caller does it).

**Re-running a kento timing (2026-12-16).** `--check --pixels kento` on a magick-traced artwork reports "differs from a fresh trace ... % apart" at every level by design (yomei-gate: 27 s with `--curves python`): not a regression. To compare an old and new tracer function, exec the function body cut from the script's source with the old lines swapped back, in `dict(vars(script))`.

**Docs nits.** `--check` help still says "pass if close" (not that `--pixels kento` passes only the same text). docs/tracing.md's `gh release download --output ~/.cache/comicspec/...` doesn't create the folder (unverified for gh).

**Linux workers on macOS (2026-12-16).** Python 3.15 on Linux starts pool workers from a fork server that keeps its first environment; macOS spawns. To reproduce: a scratch plugin whose `pytest_configure` calls `multiprocessing.set_start_method("forkserver", force=True)`, loaded with `PYTHONPATH=<dir> pytest -p <plugin>`. `fresh_workers` in `tests/test_trace.py` forces spawn.
