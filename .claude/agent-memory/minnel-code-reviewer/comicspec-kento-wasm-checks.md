---
name: comicspec-kento-wasm-checks
description: trace_art.py run_kento (kento.wasm under wasmtime), --curves kento, --check exactness: symlink originals, import order, ink case, mutants that survive, probe recipes
metadata:
  type: project
---

First noted 2026-12-16 (claude/kento-wasm-hookup). Re-check the code's shape first. Engine notes: [[comicspec-kento-engine-checks]].

**Setup.** `~/.cache/comicspec/kento-<sha16>.wasm` is already there on the maintainer's machine, so every kento test runs (75 under `-k "kento or curves or wasm or check or download"`, 7 s). Originals for 24 of 27 artworks are in the main checkout's `private/art/originals` (not soup-can, aneto-caldo, avecrem); `ta.source(art, None, that_dir)` finds them. Probe scripts load the tracer as `ta` (importlib, `sys.modules` entry first) and run with `-I` from the scratchpad. Reusing the test fixtures: a scratch test file doing `sys.path.insert(tests)` and `from test_trace import *`, run with `-k <name> -s` (without `-k` it collects every test).

**Found 2026-12-16 (all fixed by b86b123, re-checked by mutation the same day).**
- `run_kento` preopens `original.resolve().parent` but names `/original/<original.name>`: a symlink in an `--originals` folder whose target has another name fails with `os error 44` (the `--source` route resolves first, so it is safe). Fix: resolve `original` at the top and compare `arg` with the resolved path; preopening `original.parent.resolve()` would not do (a link out of the preopen isn't followed).
- `run_kento` imports wasmtime itself before `kento_component`, the only `ImportError` catch: without wasmtime the "run `uv sync`" message is dead (probe: `sys.modules["wasmtime"] = None`). No test for that message.
- Lower-case inks (palette, `line`, `spray`) in a `--config` entry: kento writes capitals, Python as given, so `--curves kento` text differs from Python's. `HEX_INK` accepts both cases. Probe with the toy fixture and `dataclasses.replace(art, line="#aabbcc")`.
- `str(e).strip().splitlines()[0]` raises IndexError on an empty message (`str(wasmtime.WasmtimeError(''))` is `''`).

**Mutants that survive after b86b123:** the empty-message fallback in `run_kento` (`or [type(e).__name__]`, no test), `.removesuffix("/.")`. Killed by b86b123's tests: link name, fs_mutable, cached-hash check, `_ink` upper, import order, either term of `least`. `fs_mutable=False` to True has a test now.

**Verified.** wasmtime 51.0.0 METADATA: `License-Expression: Apache-2.0 WITH LLVM-exception`, no runtime dependencies. A `Path` arg outside `work` that isn't the original gives a bare ValueError from `guest()` (no caller does it).

**Linux workers on macOS (2026-12-16).** Python 3.15 on Linux starts pool workers from a fork server that keeps its first environment; macOS spawns. To reproduce: a scratch plugin whose `pytest_configure` calls `multiprocessing.set_start_method("forkserver", force=True)`, loaded with `PYTHONPATH=<dir> pytest -p <plugin>`. `fresh_workers` in `tests/test_trace.py` forces spawn.

**Python fitter retired (2026-12-16, f1b28ba..bbb6950).** `--curves` is gone; notes above that compare with Python's text are history. `kento curves` now validates the pixel settings too, on default ImageMagick runs: open probes (ink names with spaces/accents/`line`, `only` on the paper, threshold > 100, window > 255 or 0, grid > 256, decimals > 4) fail only after ImageMagick has sorted. Probe: load HEAD and base scripts side by side on a small PNG and compare. Without kento, check tests skip and download nothing: `XDG_CACHE_HOME=<empty> https_proxy=http://127.0.0.1:9 pytest tests/test_trace.py` (418 passed, 51 skipped).

**Deleting a feature's prose.** A removal hunk in docs/tracing.md left half a sentence that said the opposite ("Only a straight, stroke is drawn along its middle"): read the whole paragraph round each removed line in the file, not the hunk.
