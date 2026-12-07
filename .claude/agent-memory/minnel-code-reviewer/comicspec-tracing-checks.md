---
name: comicspec-tracing-checks
description: Checks for scripts/trace_art.py and the vendored traces: source() path allow-list probes, redrawn/arrange brute-force check, empty-layer test slack, stale size ranges in ADR 0002, Commons licence read via API
metadata:
  type: project
---

First noted 2026-12-06 (feat/tracing-pipeline, uncommitted working tree). Re-check the code's shape before trusting a detail.

**`source()` path handling.** `PLAIN` allow-list (letters, digits, `/._-+ `) plus resolve(); anything else is copied to `cache/<sha[:16]><suffix>`. Probed with `magick identify`: a space and `+` in a path read fine, and ImageMagick picks the coder by magic bytes, so a `.msl` or `.txt` suffix on a real image is harmless (content is hash-pinned anyway). Probe by calling `source()` on files named `é`, newline, `~`, `*`: all copied. Hole: the copy goes into the `cache` (a `tempfile` dir) with no check that the cache path itself is plain (odd `TMPDIR`). The test's first assert is `== plain.resolve() or not ... <= PLAIN`, vacuous when the tmp path has an odd character.

**`redrawn`/`arrange`/`edges`.** Verified `redrawn` equals a direct count of layer-boundary pixel pairs on random grids (layer k = blocks at position >= k). `arrange` matched brute force on 39 of 40 random 3-7 block matrices (local search, documented as "not always the best"). Recipe: load the script with `importlib.util.spec_from_file_location`, `sys.modules` entry set first (dataclasses need it).

**Empty layers.** Since 2026-12-07 `test_art` compares the empty set exactly with the `EMPTY` table (no more `> 12 layers` slack): a new empty layer needs an `EMPTY` entry (mada-primavesi rough `line`, takiyasha-left rough `sky`). Verify by listing `[l['name'] for l in layers if not l['d']]` per trace (layers are dicts with `name` and `d`).

**Stale size ranges.** Adding a level (`rough`) left ADR 0002's "155 to 300 KB for the Great Wave, 155 to 250 KB for the Mona Lisa" at the old floor, while `docs/spec-format.md` and the greatwave docstring were updated. After adding a level or a cap, grep `155` across `docs/`, ADRs and docstrings.

**Licence of a Commons file of a museum photograph.** Read it from the Commons API (`action=query&prop=imageinfo|templates&iiprop=extmetadata`): the Takiyasha file lists PD-Art, PD-old-100-expired, Cc-pd-mark; `LicenseShortName` "Public domain"; size 7139 x 3550, 7,667,729 bytes match the README. The British Museum's own terms claim image copyright (CC BY-NC-SA offered). ADR 0003 says a work "under a licence with terms ... is still not vendored" but has no line on a source that claims rights in a faithful photograph of a PD work; the Mona Lisa entry set the precedent (Commons PD, with a caveat about some jurisdictions). Ask for the rule to be written in an ADR.

**Not tested:** `staged()`, `surveyed()`, the `--order`/`--palette` branches of `main` (all need ImageMagick; the other tests avoid it).

**Adding more sample works (checked 2026-12-07, feat/sample-traces).** Cheap checks that paid off: `sha256` of every `*.trace.json` against README lines (one shasum loop), layer names from `json.load(...)['layers']` (a list of names) against README prose and `tests/test_art.py` lists, `Artwork` fields (`key_window`, `saturation`, `median`, `mode`, `min_area`) against the guide's quoted numbers. Typical drift: a sheet spec's "Last row" wording left in the header and alt after rows were added; "smallest original" claims (compare area and width, the Mona Lisa is narrower). Traces add ~3.5 MB per six works to the wheel (`package-data = art/*`).

**Second batch (2026-12-07, four Met works + a gallery strip).** Met API (`collectionapi.metmuseum.org/public/collection/v1/objects/<id>`) gives isPublicDomain, title, date, medium, accession, primaryImage: compare to README entries. Cephalopod speakers in a strip: balloon and tail land on the mantle/fin tip; crop at 2x and check the fin is not covered. A balloon beside a hung painting can touch its frame (tangent).

**Gzipped traces (checked 2026-12-07, chore/trace-budget).** Traces are `*.trace.json.gz`; `art.trace_text` unpacks, README size and hash are of the unpacked JSON. Probe a corrupt file by overwriting one trace in a loop and calling `art._read` (restore after): truncated gives a bare `EOFError`, garbage `BadGzipFile`, a bad CRC `BadGzipFile`; none name the file. In `scripts/trace_art.py`, `committed()` raises on a corrupt existing file, so `write` and `check` die with a traceback instead of overwriting; `--budget -o` still writes plain JSON with `write_text` (intended). Size claim: traces 11,959,787 to 3,033,806 bytes; the folder is 3.3 MB with the scan. Grep `trace\.json` outside `.gz` finds only an archived plan and a test's refused-name list.

**Multi-sheet `painting` (checked 2026-12-07, feat/painting-sheets).** `work` list: no length cap, and the gap is a share of width per sheet, so at 85+ sheets `pw - gap*(n-1)` goes negative (negative rect sizes in the SVG); 80 sheets is 10 MB at `rough`. Probe by `painting(w=300, work=["takiyasha-left"]*n, detail="rough")` and read the `<rect>` sizes. `art._chosen`/`_inks` are private names imported by `painting.py`. Per-key refusals (bool, nested list, dict, non-str keys) all name `painting:` and the key.
