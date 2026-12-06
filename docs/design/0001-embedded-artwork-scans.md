# ADR 0001 — Embedded scans of public-domain artworks

**Status:** accepted   **Date:** 2026-12-06

## Context
comicspec drew every line of a strip as vector geometry from the spec, and its output carried no images at all.
*Bajo la ola* quotes a real artwork: its boy day-dreams Hokusai's *Under the Wave off Kanagawa* (c. 1831). A hand
redraw (`greatwave` with `source: drawn`) reads as the print but not as the print itself, and the joke lands harder
when the comic figure rides the real thing. The print is in the public domain, and museums publish scans of it
under open access.

## Decision
Output stays one self-contained SVG with no external references: no `<foreignObject>`, no scripts, no image
fetched from a URL. Drawings (figures, scenes, props and lettering) stay vector. A public-domain artwork that a strip
quotes may be embedded as a raster, as a base64 data URI, from a file vendored in `src/comicspec/art/`. Each file
there has an entry in that folder's README naming the work, its source, the file's URL, the licence as the source
states it, the date fetched and any processing. No generated images, and no scans of works still in copyright.

The first is `greatwave`'s `source: scan`, the Met's public-domain scan of the print, drawn in the same frame as
the redraw so cameras, figures and the cartouche sit the same over either.

## Consequences
- A page that embeds a scan grows by the file's size and a third again for base64: about 330 KB for the Great Wave.
- A palette style (`manga-bw`, `noir`) recolours hex colours, so it leaves a scan's colours alone; `saturate`,
  `grey` and `degrade` are filters and reach it.
- PNG output draws the scan through rsvg-convert, which reads data URIs.
- A test refuses any image in the examples that isn't a data URI, and any scan without a README entry.
- The redraw stays the default, so no existing strip changes.

## Alternatives considered
- Keep the hand redraw only — rejected for this strip: it can't be the print itself.
- Trace the scan to vector paths — rejected for now: hundreds of kilobytes of path data no one drew or can edit,
  a one-off tracing tool, and a result that still isn't the print.
- Link the museum's file by URL — rejected: the page would depend on another site and stop being self-contained.
