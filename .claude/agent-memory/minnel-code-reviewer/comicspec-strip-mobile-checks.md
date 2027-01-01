---
name: comicspec-strip-mobile-checks
description: "Checks for a strip's mobile layout: its own gutter and clips, fit captions, reframed cameras that crop what the alt text names"
metadata:
  type: project
---

Split from [[comicspec-strip-checks]] on 2026-12-16 (first noted 2026-12-05). Re-check the code's shape before trusting a detail.

**Mobile layouts have their own gutter and clips** (Siete, 2026-12-06). Mobile tier gutter was 12 (clip tops 0, 452, 764 for h 440/300), not the desktop 20: read `m-cp*` clip paths from `examples/<name>.mobile.svg` before measuring balloon tops. A desktop balloon top sat 4 and 5.5 px under the border (panels 3 and 1), and the mobile panel 1 balloon's ellipse crossed the top-left caption's corner (ellipse x 168-343 vs caption 0-200 x 0-28.2): compare each caption rect with every balloon ellipse, not only borders. Cast from `claudia` with a laptop gets a chat balloon without `kind: chat`.

- 2026-12-06 (feat/prompts-mobile, mobile: block only): a `fit: true` caption's drawn height is less than `height` x panel (307.8 for .78 x 420), so take caption rects from the SVG (`<rect ... fill="#FBF6EC">`), not the spec. Mobile clips here: gutter 12, tops 0/272/564/916. Re-rendering to scratch and `cmp` against examples/<name>.mobile.{svg,png} is a quick match check. Clean review: the partial sun under the caption at the left edge is the only sliver.

- 2026-12-07 (chore/lettering, mobile: blocks for 19 strips, uncommitted): a reframing mobile camera can crop out what alt text names (bici panel 1 lost the bicycle frame and handlebars in the boot; desktop shows them through the rear windows). Read each reframed mobile PNG (cameras at zoom >= 1.1 on wide panels) against the alt, comparing with the desktop crop. `spec.lint` checks the mobile layout too, so tests/test_lint_clean.py covers both; it only asserts `found` is non-empty for exempt strips (comic, detras, raccord), so new tangents there pass unnoticed.

- 2026-12-07 (feat/strip-do-central, piano.py props + strip): the props' spec-input tests were thorough (nan, inf, bool, None, str; errors anchored). Findings were all in the strip: alt text named a knob where the finger rests on a button row; mobile SFX 7 px off the right border (measure red pixel extents with `magick X.png -fill white +opaque '#E0453A' -trim -format '%wx%h%O' info:`, ink adds 2.5 px); a second balloon's tail runs flush under the first balloon's outline; a mobile figure's ponytail 4 px off the panel edge. The backlog's prop lists say "(the X prop is built)" once a prop ships; check the "a piano" line there.

- 2026-12-31-plan crowd scene (seen 2027-01-01, feat/strip-no-dar-de-comer): a strip whose gag is lettered in a
  `sign` prop: compute each sign's size x mobile zoom (13 and 8.5 came to 6 and 4 px), and check any "the title says
  the same" excuse word for word. Also count figures per cast entry against a "each its own" spec comment.
