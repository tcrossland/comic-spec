# Changelog

All notable, user-facing changes. Format: Keep a Changelog; versions follow SemVer.

## [Unreleased]

### Added

- Licences: MIT for the code and documentation, CC BY 4.0 for the strips in `specs/` and `examples/`.
- `hold: [cigarette, A]` (or `B`): a lit cigarette between the fingers, pointing the way the figure faces.
- Shared characters: `cast/<name>.yaml` holds a character's look, and a spec pulls it in with `cast: {lucia: {from: lucia}}`. Lucía and Tom now live there.
- Private characters and strips: a gitignored `private/` folder with its own `cast/` and `specs/`, looked up before the shared `cast/`.

### Fixed

- Raccord: no arm, balloon or tail crosses a face, and every panel's balloons read in speaking order.
