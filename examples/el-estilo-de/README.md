# *El estilo de…*, drawn by four models

The strip [*El estilo de…*](../el-estilo-de.svg) is drawn by comicspec from
[`specs/el-estilo-de.yaml`](../../specs/el-estilo-de.yaml). The four SVG files in this folder are the same strip
drawn another way: each was written by hand, as SVG markup, by an AI language model working from
[`brief.md`](brief.md). comicspec drew none of them.

| File | Drawn by |
| --- | --- |
| [`fable.svg`](fable.svg) | Claude Fable |
| [`opus.svg`](opus.svg) | Claude Opus |
| [`sonnet.svg`](sonnet.svg) | Claude Sonnet |
| [`haiku.svg`](haiku.svg) | Claude Haiku |

- **How they were made.** On 2026-12-10, each model was given the brief and nothing else: not the spec, not the
  comicspec render, not another model's copy. Each wrote its file once, without rendering it or looking at it.
  The files are kept as they came, unedited. Fable was version 5.2; Opus, Sonnet and Haiku were the versions current on that date, and
  their version numbers weren't recorded.
- **What they keep.** The brief's output rules, which are comicspec's own: plain SVG, no `<foreignObject>`, no
  scripts, no raster, nothing fetched but the fonts comicspec loads. `tests/test_copies.py` holds each file to
  them.
- **Where they are shown.** On the strip's gallery page, under the comicspec version, with a note on each from
  [`copies.yaml`](copies.yaml).
- **Licence.** They are offered with the strips, under CC BY 4.0 (`LICENSE-CC-BY-4.0` at the repository's root).
