# Plan: Nueve / Nine, and the pieces it waits on   (approved 2026-12-22)

**Status:** done (2026-12-22)

## Goal
Draw the roadmap's strip *Nueve / Nine*, and build what it waits on: the `cyberpunk` style, rain, a city at night
with neon signs, origami, a flying car, and a long coat and a clear raincoat for a figure.

## Out of scope
- Weather other than rain (snow, wind, fog, sun, heat, binary), and a `weather:` key: rain is a prop in a page layer.
- Garments other than the two coats, and `outfit:` presets.
- Strip styles other than `cyberpunk`.
- Anything of a known film's designs: no copied vehicle, costume, sign, logo or line. Genre only.

---

Each stage ends with the quick tests, `mypy`, `ruff check`, its line in `CHANGELOG.md`, its entry in
`docs/spec-format.md`, regenerated `schema/`, and a look at what it draws at 2x. The model beside each stage is a
judgement, not from a measured run.

## Stage 1 — `cyberpunk` style   [done]
Model: Opus 5.6 (one table to add to, but the inks are a visual choice; Sonnet 5.6 if the palette were given).
- [x] A `cyberpunk` palette beside `noir`: cold indigo tones by luma, neon inks and lit windows kept — files: `src/comicspec/palette.py`, `src/comicspec/spec.py`
- Acceptance: a strip in `style: cyberpunk` renders; neon inks survive it; twice is once.

## Stage 2 — `rain` prop   [done]
Model: Sonnet 5.6 (one module on an existing pattern, checked by tests; up a model if the layer code must change).
- [x] `weather.py`: `rain` with `intensity`, `slant`, `seed`, `color`, `splash`, registered in `scenes.py`
- [x] One declaration in a page layer above the figures rains on the panels it names
- Acceptance: number keys refuse `.nan`, `.inf`, `true`, `null` and a string; no layer code changed.

## Stage 3 — `city` background and `neon` prop   [done]
Model: Fable 5.2 (a new scene, all visual judgement).
- [x] `city.py`: `city` (night sky, two depths of seeded towers with lit windows, a wet street with reflections)
- [x] `neon`: tube lettering with a glow, the strip's own `text`
- Acceptance: looked at in colour and in `cyberpunk` at 2x.

## Stage 4 — `origami` and `skycar` props   [done]
Model: Opus 5.6 (drawing on the pattern of `launch.py` and `hovercraft.py`).
- [x] `origami`: `fold: unicorn | crane | frog`, flat facets in two shades of the paper; `printed: true` for a printed sheet
- [x] `skycar`: a cabin between four ducted fans, a headlamp, a glow under the fans; our own design, no livery
- Acceptance: each fold and the car looked at at 2x, facing both ways.

## Stage 5 — `coat` on a figure   [done]
Model: Fable 5.2 (changes how a figure is drawn at every yaw).
- [x] `coat: long | mac` and `coat_colour` — files: `src/comicspec/figure.py`, `src/comicspec/schema.py`
- [x] Sitting, the coat ends at the seat; it goes over a `skirt`; a `mac` goes over `hivis` and a `long` coat is refused there
- Acceptance: no coat leaves every example byte-identical; a turnaround of each coat at yaw 0, 45, -45, 90, -90
  and 180 and pitch -40 and 40, in light hair, looked at.

## Stage 6 — the strip   [done]
Model: Fable 5.2 (poses, a line-up and lettering judged panel by panel).
- [x] `specs/nueve.yaml`, seven panels: the office at night, Tom asleep, the city in the rain, the line-up, the
  bitten copy, the last copy's speech, the morning and the unicorn
- [x] `examples/nueve.*`, the mobile pair, the roadmap entry and the backlog items
- Acceptance: every panel looked at at 2x; the lint clean.

## Stage 7 — finish   [done]
Model: the reviewer on Sonnet 5.6, as the project's rule says.
- [x] `CLAUDE.md`'s layout of the code; the full Definition of Done; `/minnel:premerge` at `high`
- Acceptance: no Critical findings outstanding.

---

## Deviations
- 2026-12-22, Stage 1 — `cyberpunk` draws its darkest tone and its line in a blue-black of its own, not the page's ink, because the warm ink read brown beside the indigos.
- 2026-12-22, Stage 6 — the bitten copy holds its hand up inside the panel: a figure can't be drawn through its panel's border without new layout code. The copies' differences are grey, glasses, `manga-bw`, a size too big and the clear raincoat; a flipped parting and swapped arms can't be drawn. The line-up comes before the bitten copy, which reads as a reaction to it.
- 2026-12-22, Stage 3 — `city` takes `seed`, `wet` and `glow`, not `towers` and `haze`: the skyline is the seed's, and the glow's colour is what a strip would change.
- 2026-12-22, Stage 7 — `city` and `rain` keep their span (x -700 to 1320) and their docs now claim a page-wide panel at zoom 0.65, not any camera at 0.5: widening them would redraw every seed's skyline.
- 2026-12-22, Stage 7 — pre-merge review, thorough (`high`), range `ad7bcbb..e811e6a`: `/code-review high` first (three findings, all in the coat), then `minnel:code-reviewer` on Sonnet, 5 min 33 s, 192,148 tokens. No Critical, seven Warnings, nine Suggestions. Fixed: all seven Warnings (a skirt or seat behind the coat, the coat under `lean`, its shading, mobile panel 1's balloon, the alt text, rooftop masts lost on the sky, the span the docs claimed) and Suggestions 1, 2, 4, 5, 6 and 8. Left: a neon frame sized for average letters (3), and REVERT off the phone's panel 3 (7). Suggestion 9, archiving this plan, is done with the last commit.
- 2026-12-22, Stage 7 — re-run, thorough, range `e811e6a..a16b257`: `/code-review high` first (one finding, `coat: null` on a `from:` entry, fixed in a16b257), then the reviewer on Sonnet, 3 min 38 s, 137,238 tokens. No Critical, one Warning (five coat tests that passed with their fix removed: strengthened with the assertions it gave), three Suggestions (the kneel limit is now in `docs/spec-format.md`; the last copy's coat ends at his seat and stays). No further re-run: the fixes are tests and prose.

## Decisions
- 2026-12-22 — Claudia's first line reports fifteen mutants and her last offers nine — because the first is the
  line the strip was asked for, and a simpler loop has fewer places to mutate, so the title holds.
- 2026-12-22 — The redundant guard of Claudia's line is read as Tom, the guard of his own dream — because it
  gives the last copy's speech its sting and the unicorn its doubt.
- 2026-12-22 — Each piece is built as far as the strip needs it; the backlog items are narrowed, not closed.

## Corrections
