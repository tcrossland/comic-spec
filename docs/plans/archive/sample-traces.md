# Plan: more sample traces   (2026-12-06)

**Status:** done 2026-12-07

## Goal
Trace six more well-known works, each chosen for what it asks of the tracer, so the guide's advice rests on
more than four artworks: a `painting` work, a place in the Traced Artworks sheet and a section in
`docs/tracing.md` for each.

## Out of scope
- A budget for the traces as a whole, centreline tracing and fitted gradients (backlog). What these works show
  about them is written into the guide and the backlog items.
- A strip that uses the new works (drawn after all: see Deviations).
- Works whose only source is not in the public domain by age or by its holder's dedication (see Decisions).

---

## Stage 1 — sources   [done]
All six are objects of The Metropolitan Museum of Art. Its collection API states `isPublicDomain: true` for
each and each object's page says Public Domain (both read 2026-12-06), under the Open Access programme the
great wave's entry already records. Files are under `https://images.metmuseum.org/CRDImages/`, fetched
2026-12-06.

| Work | Name | Met object | File | Bytes | SHA-256 | Asks of the tracer |
|---|---|---|---|---|---|---|
| Hokusai, *South Wind, Clear Sky* (Red Fuji), c. 1830–32 | `red-fuji` | 36490 (JP9) | `as/original/DP141062.jpg` | 3,158,200 | `93bfb761…5afbb3` | flat blocks and graded ones |
| Vermeer, *Study of a Young Woman*, c. 1665–67 | `young-woman` | 437879 | `ep/original/DP353256.jpg` | 3,111,487 | `e36184c2…8d2fd4` | soft tone on a dark ground |
| Van Gogh, *Wheat Field with Cypresses*, 1889 | `wheat-field` | 436535 | `ep/original/DP-42549-001.jpg` | 8,291,194 | `b46d02a4…c4014d` | brushwork |
| Seurat, *Study for "A Sunday on La Grande Jatte"*, 1884 | `grande-jatte-study` | 437658 | `ep/original/DP259921.jpg` | 2,472,624 | `8a29dffc…8c55b0` | dots |
| Dürer, *The Rhinoceros*, 1515 | `rhinoceros` | 356497 | `dp/original/DT241450.jpg` | 3,384,443 | `0ef18901…f62988` | line alone |
| Sargent, *Madame X*, 1883–84 | `madame-x` | 12127 | `ad/original/DP-29006-001.jpg` | 1,574,173 | `ecab5a2e…fb9aeb` | a few large shapes |

The full hashes are in `scripts/trace_art.py` and `src/comicspec/art/README.md`.

- [x] Find a source for each work and read its terms
- [x] Download each original, take its SHA-256 and dimensions
- Acceptance: each file's hash recorded; each object's page read in the browser for its Open Access statement.

## Stage 2 — trace   [done]
- [x] An entry in `ARTWORKS` per work, its palette from `--palette`, tuned with `--stages`, four levels each
      within 300 KB — files: `scripts/trace_art.py`
- [x] The trace files and a README entry per work — files: `src/comicspec/art/`
- [x] `painting` hangs each by name; tests' work lists follow — files: `tests/test_art.py`, `tests/test_trace.py`
- Acceptance: the Definition of Done; `--check` passes for every artwork; each `high` beside its original looked at.

## Stage 3 — sheet and guide   [done]
- [x] Two rows in the Traced Artworks sheet — files: `specs/traced-artworks.yaml`, `examples/`
- [x] A section per work in `docs/tracing.md`, and the "which settings suit which picture" table revised;
      `docs/spec-format.md`, `CLAUDE.md`, changelog
- Acceptance: the Definition of Done; the sheet's title, subtitle and alt text match.

---

## Deviations
- 2026-12-06, Stage 1 — Vermeer's *Study of a Young Woman* stands in for *Girl with a Pearl Earring*, and
  Seurat's large study and Van Gogh's wheat field for the works first named: see Decisions.
- 2026-12-06, Stage 1 — no Munch: see Decisions.
- 2026-12-06, Stage 1 — a sixth work, Sargent's *Madame X*, added at the user's suggestion.
- 2026-12-06, Stage 1 — the Seurat and the Sargent files came 3,432 and 21,713 bytes smaller than the server's
  `content-length` had said; the hashes are of the files as received.
- 2026-12-07, Stage 2 — the 24 files add 3.5 MB to the art folder. A budget for the traces as a whole stays a
  backlog item.
- 2026-12-07, after Stage 3 — a strip that uses the new works, *De cerca* (`specs/de-cerca.yaml`), drawn at the
  user's request, though this plan had put one out of scope.
- 2026-12-07, Stage 2 — `test_rough_is_looser_than_low_for_every_artwork` checks the line's settings only for a
  work that has a line: three of the new works have none.

## Decisions
- 2026-12-06 — No *Girl with a Pearl Earring* — because the Mauritshuis's page allows its image for
  non-commercial use only.
- 2026-12-06 — No *The Scream* — because the Nasjonalmuseet's photograph of the painting is under CC BY 4.0, an
  attribution licence and not a dedication, and the Met's 1895 lithograph is not marked public domain.
- 2026-12-06 — The Met's Seurat and Van Gogh, not the Art Institute of Chicago's *Grande Jatte* and
  *Bedroom* — because the Institute's site refused every read of its terms from here, so they could not be
  verified, though its API marks both public domain.
- 2026-12-06 — *Madame X* as the sixth work, not Bruegel's *The Harvesters* — because a panorama of small figures
  repeats what Kuniyoshi's triptych showed about the cap, and a picture of a few large shapes was not yet tried.
- 2026-12-07 — The rhinoceros as three inks and no line — because the key block alone was 570 KB and broke the
  hatching into fragments.

## Corrections
