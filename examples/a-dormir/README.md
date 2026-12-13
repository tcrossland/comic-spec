# *A dormir / Go to Bed*, drawn by a model

The strip [*A dormir / Go to Bed*](../a-dormir.svg) is drawn by comicspec from
[`specs/a-dormir.yaml`](../../specs/a-dormir.yaml). The SVG file in this folder is the same strip drawn another
way: it was written by hand, as SVG markup, by an AI language model working from [`brief.md`](brief.md).
comicspec didn't draw it.

| File | Drawn by |
| --- | --- |
| [`opus.svg`](opus.svg) | Claude Opus |

- **How it was made.** On 2026-12-13, Claude Opus 5.5 (`claude-opus-5-5`) was given the brief and nothing else:
  not the spec, not the comicspec render. It had no tools, wrote its file once, and didn't render it or look at
  it. The file is kept as it came, unedited.
- **What it keeps.** The brief's output rules, which are comicspec's own: plain SVG, no `<foreignObject>`, no
  scripts, no raster, nothing fetched but the fonts comicspec loads. `tests/test_copies.py` holds the file to
  them.
- **Where it is shown.** On the strip's gallery page, under the comicspec version, with a note from
  [`copies.yaml`](copies.yaml).
- **Licence.** It is offered with the strips, under CC BY 4.0 (`LICENSE-CC-BY-4.0` at the repository's root).
