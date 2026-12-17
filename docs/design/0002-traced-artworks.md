# ADR 0002 — Traced public-domain artworks

**Status:** accepted   **Date:** 2026-12-06

## Context
ADR 0001 lets a strip quote a public-domain artwork as an embedded scan, and rejected tracing "for now": path data
no one drew, a one-off tool, and a result that isn't the print. The scan has costs of its own. It blurs when a
camera zooms in, a palette style (`manga-bw`, `noir`) can't recolour it, and it is the only raster in a page.

A trial trace of Hokusai's *Under the Wave off Kanagawa* changed the picture. Mapping the scan to its nearest
colours gave a poor result, but a woodblock print is already layers: a few flat colour blocks and a key block
carrying the line. Tracing each block on its own, and finding the key block as the pixels darker than their
neighbourhood, gives a drawing that reads as the print at about 300 KB, less than the scan's 330 KB.

## Decision
A public-domain artwork may also be vendored as a **trace**: JSON files in `src/comicspec/art/` (gzipped since 0.16.0) of named layers,
each a fill colour and SVG path data, written by `scripts/trace_art.py` from a scan at four levels of detail
(`rough`, `low`, `medium`, `high`), which a spec picks between with `detail`. The rules of ADR 0001 carry
over: public-domain works only, and an entry in that folder's README naming the work, the source file and its
hash, the licence as the source states it, and how it was traced. Nothing is traced when a strip renders.

The first is `greatwave`'s `source: trace`, traced from the Met's 3,859 px original (which isn't kept in the
repository) and drawn in the same frame as the redraw and the scan. Its layers can be picked (`layers`) and
given other colours (`colours`). *Bajo la ola*'s day-dream panel moves from the scan to the trace: it stays sharp
at the panel's size and the page no longer carries a raster. `source: scan` stays for a strip that wants the
sheet itself, grain and all.

The second is the *Mona Lisa*, from Wikimedia Commons' copy of the C2RMF reproduction, hung by the `painting`
prop, which draws any trace in a frame. A painting has no blocks, so it is traced as ten of its tones, each
layer a tone and all the darker ones, with a line layer for the marks darker than their surroundings: the eyes,
the mouth, the fingers. It is a posterised reading of the painting, in the way of a screen print, not a copy.

The tracer and the renderer meet only at the committed files:

```mermaid
---
config:
  layout: dagre
---
flowchart TB
  subgraph tracer["scripts/trace_art.py"]
    source["source:<br>hash checked"] --> rectify["rectify"]
    rectify --> sort["quantise, key:<br>blocks, line,<br>spray"]
    sort --> fit["trace:<br>curves,<br>per level"]
  end
  fit --> json[("Trace files,<br>four levels")]
  json --> read["art.traced()"]
  read --> laid["art.laid()"]
  laid --> props["painting,<br>greatwave"]
  read --> palette["ukiyo-e"]
```

As first built, ImageMagick rectified the original (a photograph squared up and its haze levelled out) and
sorted its pixels into blocks, line and spray, once for every level, and plain Python outlined each and fitted
cubic Béziers to the outline, more loosely at a lower level. (2026-12-16: kento, a program of its own, now fits
the curves in Python's place, to the same text. Later that day kento took over the rectifying and the sorting
as well, which it does to the same bytes on every platform, and every artwork was traced again from its
pixels.) When a strip renders, `traced()` reads a level's file and `laid()` draws
the layers a spec picks in the colours it gives; the `ukiyo-e` palette takes its inks from the same file.
[Tracing an artwork](../tracing.md) describes each stage.

## Consequences
- A trace is vector, so the output invariant holds without its raster exception, and palette styles recolour it.
- A page grows by the trace's size for each panel that draws it: 73 to 300 KB for the Great Wave by level of
  detail, 123 to 250 KB for the Mona Lisa. A test caps a trace at 300 KB, and at 450 KB for a sheet of Kuniyoshi's
  triptych, whose sixteen inks on a black ground don't read as the print in less. The repository carries all four
  levels of each, about 4.8 MB together for the six artworks.
- Detail is fixed when an artwork is traced, so a spec chooses among the levels that exist; the script's
  `--budget` writes a trace to a size for anyone who wants another.
- The path data is generated, not drawn: it is changed by changing the script's settings and tracing again, never
  by hand. `scripts/trace_art.py <name> --check` shows whether the committed file is what the script writes;
  [the tracing guide](../tracing.md) covers the script's stages and settings.
- Re-tracing needs kento (since 2026-12-16; before that, ImageMagick 7) and the original, which the script
  downloads and checks against its SHA-256. kento gives the same trace on every platform, so `--check` passes
  only the same text, and the README entry records the kento release used. Since 2026-12-17 kento also draws
  and scores the traces, and the script needs no ImageMagick.
- The method suits prints and other flat-colour work best. A painting comes out posterised, and its settings
  (the tones, the smoothing, the line's threshold) are chosen by eye for each work. `--score` puts two numbers
  beside the eye: each level's distance from the original in colour and in structure, lower being nearer.
- The sky's graded ink becomes a few flat steps, and marks finer than about a pixel of the frame are lost.

## Alternatives considered
- Keep the scan only — rejected: it can't take a palette style or a close camera.
- A general tracer (potrace, autotrace, vtracer) — rejected: potrace and autotrace are GPL and vtracer's licence
  wasn't read; none separates a key block from colour blocks, which is what made the trace read as the print;
  and about 300 lines of plain Python did the job.
- Trace at render time from the vendored scan — rejected: it needs ImageMagick wherever a strip renders, takes
  40 s for each artwork, and the 1,200 px scan loses the key block's line.
- Store curves in the frame's own units to one decimal — rejected for a whole-number grid twice the frame's
  size, which is as fine as the trace is accurate and about a third smaller.
