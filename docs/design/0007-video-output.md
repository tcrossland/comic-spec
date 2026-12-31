# ADR 0007 — Video as an output

**Status:** accepted   **Date:** 2026-12-31

## Context
comicspec writes a strip as SVG or HTML, or as a PNG drawn from the SVG. Some props and effects move already, as SVG
animation (SMIL) that stops within 5 s, since a page offers no way to pause it (WCAG 2.2.2).

A trial, `scripts/motion_test.py`, acted out one panel of *Retirada*: a wave, a head turn, a balloon appearing. It
drew all 120 frames and joined them in 2.6 s, and the drawing style held. SVG animation can't carry that kind of
acting. It moves the values of shapes that stay the same, and a turning figure's shapes come, go and change places:
its body's at eight angles between -120 and 120 degrees, its head's at fourteen. Drawing every frame has no such
limit, but frames in sequence are a video, which is pixels, and the project's output so far is vector with a PNG
copy.

## Decision
A strip can also be rendered as a video: `comicspec render specs/x.yaml -o x.mp4`, or `.webm`.

- **It is a copy, as a PNG is.** Every frame is drawn from the spec as SVG and turned to pixels by `rsvg-convert` with
  the bundled fonts. No frame is generated, interpolated or retouched by anything else.
- **The still strip stays the work.** A spec with motion renders to the same SVG, HTML and PNG as without it, and each
  panel ends with its figures, lettering and camera as printed. A prop or effect that moves by itself ends where its
  own animation does.
- **`ffmpeg` joins the frames.** It is an optional program that the user installs, run as a separate process like
  `rsvg-convert`. comicspec neither links to it nor ships it. Without it, only video output fails, with a message that
  says how to install it.
- **The 5 s limit stays for SVG and HTML.** A video may run longer because its player can pause it. A page of ours
  that shows one gives it controls, doesn't start it by itself, and carries the strip's alt text.
- **Nothing flashes more than three times in a second** (WCAG 2.3.1), since a pause button comes too late for that.
- **Videos aren't committed.** They are built from the spec, as `out/` is.

The "Output" invariant in `CLAUDE.md` says this in short.

## Consequences
- Strips can go where SVG can't: messaging apps, social sites, slides.
- Motion needs keys in the spec format, which then have to be kept working. `docs/plans/moving-strips.md` plans them.
- Layering that is right in any one still can jump between two frames, so the renderer gets a new kind of fault to
  test for.
- Two encoders may write different bytes from the same frames. Tests compare the frames' SVG, never the video file.
- `ffmpeg`'s licence depends on how it was built. The Homebrew build read on 2026-12-31 says GPL version 3 or later
  and includes x264, whose licence file is the GPL version 2. WebM's encoder, libvpx, has a BSD-style licence. None of
  this reaches comicspec's own licence while `ffmpeg` is a program the user runs.
- There is no sound. Adding it would need a decision of its own: voices, music and their rights.

## Alternatives considered
- SVG animation alone — rejected for acting, because of the shapes that come and go; it stays for props and effects.
- Animating in the page with a script — rejected because output carries no scripts.
- Blender — rejected as the renderer: figures are flat drawings that fake their depth, so each would be rebuilt as a
  3D model, and the output would still be pixels.
- GIF — rejected: at most 256 colours a frame, larger files, and no pause.
- Committing the videos beside the examples — rejected: the trial's 5 s came to 465 KB, and every change to how a
  figure is drawn would write them all again.
