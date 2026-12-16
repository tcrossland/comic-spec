---
name: comicspec-artwork-entry-checks
description: "Checks for a new or changed vendored artwork: README hashes and sizes, Commons and Met licence reads, empty layers, stale size ranges and counts in docs, multi-sheet painting"
metadata:
  type: project
---

Split from [[comicspec-tracing-checks]] on 2026-12-16; each entry keeps the date it was checked. Re-check the code's shape before trusting a detail.

**Empty layers.** Since 2026-12-07 `test_art` compares the empty set exactly with the `EMPTY` table (no more `> 12 layers` slack): a new empty layer needs an `EMPTY` entry (mada-primavesi rough `line`, takiyasha-left rough `sky`). Verify by listing `[l['name'] for l in layers if not l['d']]` per trace (layers are dicts with `name` and `d`).

**Stale size ranges.** Adding a level (`rough`) left ADR 0002's "155 to 300 KB for the Great Wave, 155 to 250 KB for the Mona Lisa" at the old floor, while `docs/spec-format.md` and the greatwave docstring were updated. After adding a level or a cap, grep `155` across `docs/`, ADRs and docstrings.

**Licence of a Commons file of a museum photograph.** Read it from the Commons API (`action=query&prop=imageinfo|templates&iiprop=extmetadata`): the Takiyasha file lists PD-Art, PD-old-100-expired, Cc-pd-mark; `LicenseShortName` "Public domain"; size 7139 x 3550, 7,667,729 bytes match the README. The British Museum's own terms claim image copyright (CC BY-NC-SA offered). ADR 0003 says a work "under a licence with terms ... is still not vendored" but has no line on a source that claims rights in a faithful photograph of a PD work; the Mona Lisa entry set the precedent (Commons PD, with a caveat about some jurisdictions). Ask for the rule to be written in an ADR.

**Adding more sample works (checked 2026-12-07, feat/sample-traces).** Cheap checks that paid off: `sha256` of every `*.trace.json` against README lines (one shasum loop), layer names from `json.load(...)['layers']` (a list of names) against README prose and `tests/test_art.py` lists, `Artwork` fields (`key_window`, `saturation`, `median`, `mode`, `min_area`) against the guide's quoted numbers. Typical drift: a sheet spec's "Last row" wording left in the header and alt after rows were added; "smallest original" claims (compare area and width, the Mona Lisa is narrower). Traces add ~3.5 MB per six works to the wheel (`package-data = art/*`).

**Second batch (2026-12-07, four Met works + a gallery strip).** Met API (`collectionapi.metmuseum.org/public/collection/v1/objects/<id>`) gives isPublicDomain, title, date, medium, accession, primaryImage: compare to README entries. Cephalopod speakers in a strip: balloon and tail land on the mantle/fin tip; crop at 2x and check the fin is not covered. A balloon beside a hung painting can touch its frame (tangent).

**Multi-sheet `painting` (checked 2026-12-07, feat/painting-sheets).** `work` list: no length cap, and the gap is a share of width per sheet, so at 85+ sheets `pw - gap*(n-1)` goes negative (negative rect sizes in the SVG); 80 sheets is 10 MB at `rough`. Probe by `painting(w=300, work=["takiyasha-left"]*n, detail="rough")` and read the `<rect>` sizes. `art._chosen`/`_inks` are private names imported by `painting.py`. Per-key refusals (bool, nested list, dict, non-str keys) all name `painting:` and the key.

**Adding an artwork (checked 2026-12-09, feat/art-glittering-sea).** README sizes and SHA-256 are of the gunzipped JSON (`gzip -dc | wc -c / shasum`), not the .gz file; the CSV's `bytes` column is that size and `gzipped` the file's. Verify a licence ground with the Commons API (`prop=imageinfo|revisions`, extmetadata plus wikitext: restorer, LoC id, PD templates). Count words in docs/tracing.md ("the sixteen artworks") and the threshold comment in `scripts/trace_art.py` go stale when ARTWORKS grows; the thresholds ones are historical, the rest may not be. README entry order should follow ARTWORKS order.

**Six Yoshida prints from Mia (checked 2026-12-09, feat/art-yoshida).** `gzip -dc f | wc -c` and `| shasum -a 256` against README: all 24 matched (do not use `$(...)` with `wc`, it drops the trailing newline and is off by 1). Mia pages are JS-rendered and `search.artsmia.org/id/<n>` returned no JSON, so "Rights: Public Domain" and accessions stay unverified from here. Doc drift found: a guide bullet said "each ... smoothed at 11 pixels" while an entry had median 14.17 (17 px); check every number in a "what it taught" section against each entry (median x 1.2 = px at fills_width 1200). `entry()` forces `line=None` only for a LINELESS *treatment*, so an `impasto` kind with its own `line` and key_* works, but the KINDS comment ("no line, which would be their shadows") now has an exception.
