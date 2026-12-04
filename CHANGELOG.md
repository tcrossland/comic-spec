# Changelog

All notable, user-facing changes. Format: Keep a Changelog; versions follow SemVer.

## [Unreleased]

### Added

- Licences: MIT for the code and documentation, CC BY 4.0 for the strips in `specs/` and `examples/`.
- `hold: [cigarette, A]` (or `B`): a lit cigarette between the fingers, pointing the way the figure faces.
- Shared characters: `cast/<name>.yaml` holds a character's look, and a spec pulls it in with `cast: {lucia: {from: lucia}}`. Lucía and Tom now live there.
- Private characters and strips: a gitignored `private/` folder with its own `cast/` and `specs/`, looked up before the shared `cast/`.
- Prompt Engineering / Ingeniería de prompts, a new strip.
- Captions: `height` caps the box (text that won't fit is an error), `fit: true` shrinks the text to fit it, `width` and `height` can be fractions of the panel, and `*word*` is bold italic.
- Figures: `ground` keeps the feet on a line at any scale `s`.
- A `beach` background (sunset).
- El portafolio / The Portfolio, a new strip.
- Figures: `line: wobbly` for hand-made line (with `seed`), `pocket` to put a hand in a pocket, and mismatched eyes with `eyes: [left, right]`.
- An `office` background, and `desk` and `page` props (a sheet with a figure drawn on it).
- `degrade: 0..1` on figures, backgrounds and props: each step draws them as a worse copy, down to smooth blobs.
- Bucle / Feedback Loop, a new strip.

### Fixed

- `*several words*` of emphasis stay bold italic when a balloon or caption line breaks inside them.
- Tom has brown hair, not black (Raccord and Bucle re-rendered).
- Raccord: no arm, balloon or tail crosses a face, and every panel's balloons read in speaking order.
