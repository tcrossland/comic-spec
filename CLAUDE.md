# comicspec

Comic strips as data. A YAML spec describes the page (tiers, gutters, slanted or borderless panels), a cast of posable figures, a camera per panel, and the lettering. `comicspec render` turns it into a standalone SVG or HTML page. No image generation: every line we draw is vector geometry we control. Two folders hold files the renderer didn't draw: `examples/el-estilo-de/`, four copies of that strip, and `examples/a-dormir/`, one. Each copy was written as SVG by an AI language model from the brief beside it, is kept as it came, is labelled as model-drawn wherever it is shown, and is held to the output invariant by `tests/test_copies.py`. Don't add another such folder, or edit or redraw those files, unless the maintainer asks.

## Invariants

- **Output** is plain SVG: no `<foreignObject>`, no scripts, nothing fetched from a URL. Drawings are vector; the one raster allowed is a scan of an artwork a strip quotes that is in the public domain, by age or by its owner's dedication (CC0, the Unlicense: ADR 0003; by age includes a work out of copyright in its own country that the museum holding it states is public domain, though a term may still run elsewhere: ADR 0006), embedded as a data URI from `src/comicspec/art/` with its source and licence in that folder's README (ADR 0001). A trace of such an artwork (ADR 0002) is vector: path data that `scripts/trace_art.py` writes into the same folder, under the same README rule, and never edited by hand. A trace, never a scan, may also be of a work in copyright that its strip parodies, when the maintainer decides it for that work (ADR 0005). SMIL animation is allowed if it stops within 5 s (WCAG 2.2.2); PNGs show its first frame, and a click on its panel replays it. Write it with `motion.py`. Fonts are Google Fonts loaded by URL. A video (MP4 or WebM) may be made as a copy of a strip, as a PNG is: each frame drawn from the spec, joined by `ffmpeg`, which the user installs, and never committed (ADR 0007).
- **Private stays private** (`private/`, see Layout). Never copy a private character, strip or render into a tracked file or `examples/`, and don't commit inside `private/` without asking. One exception, only when the user asks for it: a public character may take a private character's look. Copy only the keys that set how the figure is drawn (`hairstyle`, `hair`, `skin`, `iris`, `top`, `bottom`, `skirt`, `glasses` and the like) into a new `cast/` file (never one in `cast/public/`: ADR 0004) under a new name, plus the language the character speaks if the user agrees, since strips need it. Nothing else comes across: not the name, not the file's other comments or notes, and no word in any tracked file of whom the look comes from.
- **Originality.** Comics quote and parody freely; draw our own version. Styles may evoke a genre (kodomo manga, 80s noir, pastoral watercolour). A public-domain work (old masters, myths, folk tales) may be named, quoted and redrawn. A work still in copyright, or a trademark, may be named and alluded to (a pose, a situation, one short quoted line) for parody, homage or commentary. It is never reproduced: no copied character designs, logos, signature costumes, trade dress or lifted panels. One exception, only when the maintainer decides it for a named work (ADR 0005): a strip that parodies or comments on a work in copyright, or on a pack that carries a trademark, may hang a trace of it. Its README entry in `src/comicspec/art/` says it is in copyright and whose it is, it is shown in that strip only (no artwork page, no panel on the Traced Artworks sheet), and it comes down if its holder asks. Never propose one unasked.
- **Real people.** A strip may caricature a public figure, or a person who appears as themselves in a published work it parodies, only within ADR 0004: satire of what they did or said in public, gags from the public record or the parodied work, our own lines, no child, nobody who is neither of those two (a private individual), no invented private fact, no traced or copied photograph or film frame, and no look taken from `private/`. Such figures are named by first name in a strip, live in `cast/public/`, and get no character sheet or cast page.

## Commands

uv manages the environment: `uv sync` makes the venv in `.venv/` (gitignored) from `uv.lock`, and commands run from it, so they work without activating it.

- Install: `uv sync` (comicspec, editable, and the `dev` dependency group, at the versions `uv.lock` pins)
- Lock (after any change to `pyproject.toml`'s dependencies or `version`, in the same commit; CI installs with `--locked` and fails on a stale `uv.lock`): `uv lock`
- Build (every spec renders): `.venv/bin/comicspec render specs/*.yaml -o out/`
- Render: `.venv/bin/comicspec render specs/raccord.yaml -o out/raccord.html` (or `.svg` or `.png`; several specs → `-o out/`, with `--format` for the type)
- Character sheet: `.venv/bin/comicspec sheet cast/lucia.yaml -o out/` (private cast → `-o private/out/sheets/`)
- JSON Schemas (after a key is added or changed; a test fails on stale ones): `.venv/bin/comicspec schema -o schema`
- Test, full set (every test; CI runs this; run it once on the tree that goes to review): `.venv/bin/pytest -q` (about 80 s)
- Test, quick (while working on a change; skips the tracer's tests, `tests/test_trace.py`, marked `slow`; a change to the renderer doesn't touch them, but run the full set after adding or re-tracing an artwork or editing `scripts/trace_art.py` or `src/comicspec/art/`, since they check the committed traces and baseline): `.venv/bin/pytest -q -m "not slow"` (about 55 s). Mark a test `slow` only for a finished dev tool's, never to hide a renderer test
- Type check: `.venv/bin/mypy` (its settings are in `pyproject.toml`; CI runs it)
- Lint: `.venv/bin/ruff check` (pyflakes rules and syntax errors, set in `pyproject.toml`; CI runs it). No `ruff format`: the code keeps its hand layout.
- Re-render examples (after any change to what a strip or sheet draws; `tests/test_examples.py` fails on a stale SVG or HTML): `for s in specs/*.yaml; do n=$(basename "$s" .yaml); [ -f "examples/$n.svg" ] && for x in svg html png; do .venv/bin/comicspec render "$s" -o "examples/$n.$x"; done; [ -f "examples/$n.svg" ] && grep -q '^mobile:' "$s" && for x in svg png; do .venv/bin/comicspec render "$s" --layout mobile -o "examples/$n.mobile.$x"; done; done; for c in cast/*.yaml; do n=$(basename "$c" .yaml); [ -f "examples/cast/$n.svg" ] && for x in svg png; do .venv/bin/comicspec sheet "$c" -o "examples/cast/$n.$x"; done; done` (about 10 s; unchanged files come out byte-identical)
- Site: `uv sync --group docs && .venv/bin/python scripts/site_pages.py && .venv/bin/zensical build --strict` (pages and their thumbnails in `docs/gallery/`, `docs/art/` and `docs/cast/` are generated and gitignored; the thumbnails need `rsvg-convert`; `zensical serve` to preview)
- Look at a render (agent): `.venv/bin/comicspec render specs/X.yaml -o /tmp/x.png`, then read the PNG. For one panel at 2x, render the SVG and crop it with `PANGOCAIRO_BACKEND=fc FONTCONFIG_FILE=$PWD/fonts/fonts.conf rsvg-convert -z 2 --left=-<2x> --top=-<2y> --page-width <2w> --page-height <2h> /tmp/x.svg -o /tmp/panel.png`, where x, y, w and h are the panel's box on the page. On macOS, Pango reads fontconfig only with `PANGOCAIRO_BACKEND=fc`; without it the crop's lettering falls back to system fonts. The PNG that `comicspec` writes is drawn by `rsvg-convert` with the bundled fonts in `fonts/` (see `fonts/fonts.conf`); it sets both variables itself, and warns if `fonts/fonts.conf` is missing.

## Layout of the code

- `src/comicspec/geometry.py`: SVG string helpers (`E`, `P`, `poly`, `hull`, `shade`).
- `src/comicspec/figure.py`: the posable figure. Pseudo-3D yaw for head and torso, two-bone limbs, expressions, hair styles, glasses, a `coat`, `cutout` gags.
- `src/comicspec/suit.py`: `coat: suit`, a jacket whose sleeves join its shoulders, its shirt, tie and stripes, drawn from the measures `figure.suited` takes.
- `src/comicspec/held.py`: the objects a figure holds (`hold`), one function each, and the hands they go in.
- `src/comicspec/hands.py`: the shape drawn at the end of each arm (`hands`, `handA`, `handB`), turned along the forearm; its fingers show from `FINGERS_AT` times its own size.
- `src/comicspec/lettering.py`: balloons, tails, captions, SFX; and `FONTS`, the one table of each font's family and Google Fonts fragment (`family`, `fonts_url`).
- `src/comicspec/layout.py`: tiers → panel polygons; `camera` maps scene → panel; `compose` clips and borders.
- `src/comicspec/scenes.py`: backgrounds and props, registered by name (`BACKGROUNDS`, `PROPS`).
- `src/comicspec/market.py`: the `market` background and a market stall's props, registered in `scenes.py`.
- `src/comicspec/collage.py`: the `collage` background, a pop-art street collage generated from a seed, and the `framed` print prop, registered in `scenes.py`.
- `src/comicspec/foundry.py`: the `foundry` background and the `molten` prop, registered in `scenes.py`.
- `src/comicspec/street.py`: the `street` background and the `car` and `bicycle` props, registered in `scenes.py`.
- `src/comicspec/kitchen.py`: an office kitchen's props, `fridge`, `note` (a sticky note) and `lunchbox`, registered in `scenes.py`.
- `src/comicspec/lottery.py`: a lottery's props, `lottery_ticket`, `kiosk` and `television` (its screen showing a draw), registered in `scenes.py`; the ticket a figure holds is in `held.py`.
- `src/comicspec/piano.py`: a stage piano's props, `stage_piano` (on its stand, in an oblique view), `pedals` (a three-pedal unit in the same view) and `stage_panel` (its control panel from above), registered in `scenes.py`.
- `src/comicspec/launch.py`: a launch site's prop, `launch_tower`, a lattice tower whose two arms catch a rocket (`catch: true` animates it), registered in `scenes.py`.
- `src/comicspec/hovercraft.py`: the `hovercraft` prop, seen from the side as a real one on its skirt, a plank with two fans (`fall: true` animates its drop) or a boat with a fan on top, any of them as a blueprint, registered in `scenes.py`.
- `src/comicspec/vectors.py`: a vector diagram's props, `lattice` (graph paper), `arrow` (an arrow with a face and stick arms) and `span` (the parallelogram two arrows make), registered in `scenes.py`.
- `src/comicspec/spectre.py`: the `ruin` background, a haunted machine room wide enough for three panels, and the `skeleton` and `scroll` props, registered in `scenes.py`.
- `src/comicspec/shore.py`: the sea from the shore: `beach`'s overcast sky, headland, surf and wet sand, and the `wave`, `surfboard` and `surfers` props, registered in `scenes.py`.
- `src/comicspec/home.py`: a home at Christmas: the `living_room` background, and the `fir_tree` (bare, dressed, netted or fallen), `cat` and `sofa` props, registered in `scenes.py`.
- `src/comicspec/park.py`: a city park in the morning: the `park` background, a path winding through lawns to a line of trees, and the `bench` and `tree` props, registered in `scenes.py`.
- `src/comicspec/city.py`: a city at night: the `city` background, and the `neon` (a sign in glowing tubes), `skycar` (a flying car) and `origami` (a folded paper unicorn, crane or frog) props, registered in `scenes.py`; its neon inks are the ones `cyberpunk` keeps.
- `src/comicspec/lowkey.py`: a lit `noir` room in low key: its background a tone darker (`palette.noir_dark`) but for the bars of light a window blind throws across the wall, called from `spec._scenery_art`.
- `src/comicspec/weather.py`: the `rain` prop, for a page layer over the figures, registered in `scenes.py`.
- `src/comicspec/lighting.py`: the `lighting` prop, a glow from below, a spot, coloured beams or a wash with the darkness round it, which blends itself with its panel, registered in `scenes.py`.
- `src/comicspec/art.py`: quoted artworks, an embedded scan (`scan`) or a trace's layers of paths (`traced`, `laid`) at a level of detail, the files and their sources in `src/comicspec/art/`; a trace is gzipped JSON (`.trace.json.gz`, read with `trace_text`).
- `scripts/trace_art.py`: traces an artwork's scan to the layers `art.traced` reads, as a pipeline of named stages, from its entry in `scripts/artworks.toml` (a dev tool; needs kento, which sorts the pixels and fits the curves, run as `kento.wasm` under the `wasmtime` package or as the native binary `$KENTO` names, and which also draws the stage pictures, scores the traces, surveys a palette and measures a kind; the tests that run it skip without kento; `docs/tracing.md` is its guide). `scripts/trace_art.baseline.csv` is its bench of the vendored artworks (`--bench --budget 200`), written again when one is traced again or added; a test fails on a stale one.
- `scripts/model_bench.py`: the model-alone benchmark of `docs/benchmark.md`: one call to a language model per strip, with no tools, then a call to repair a spec (a dev tool; needs the `claude` command, bills its account, and runs the programs models write). Its brief, reference card and judges' checklist are in `scripts/model_bench/`.
- `scripts/motion_test.py`: a trial of moving strips: one panel of *Retirada* acted out in 5 s, drawn a frame at a time and joined into `out/retirada-8.mp4` (a dev tool; needs `ffmpeg`). Its times and poses are in the script: the spec format has no keys for them.
- `src/comicspec/widths.py`: the advance width in em of each glyph the lettering faces set (Kalam Bold, Comic Neue Bold and Bold Italic), which `lettering.measure` sums for a balloon's outline. Generated, and never edited by hand.
- `scripts/font_widths.py`: writes `widths.py` from the files in `fonts/`, reading them with the standard library (a dev tool; `--check` fails on a stale table, and so does a test).
- `src/comicspec/scatter.py`: where the copies of a `type: scatter` go (a page's group repeated along an arc or inside an outline, from a seed); `spec._scatter_art` draws them.
- `src/comicspec/shape.py`: the `shape` prop, a path or polygon drawn from the spec, registered in `scenes.py`.
- `src/comicspec/painting.py`: the `painting` prop, a traced artwork (`mona-lisa`, `great-wave`, `pop-mona`, Kuniyoshi's triptych a sheet at a time, `takiyasha-left`, `-centre`, `-right`, eighteen sample works, from `red-fuji` to `toshogu-shrine`, listed in `docs/spec-format.md`, and three works in copyright kept for the strip *Caldo*: ADR 0005) hung in a frame, registered in `scenes.py`.
- `src/comicspec/greatwave.py`: the `greatwave` background, Hokusai's print redrawn by hand in its own frame, the scan of it (`source: scan`) or a trace of the scan (`source: trace`), registered in `scenes.py`.
- `src/comicspec/screen.py`: screen close-ups, a device's screen filling a panel with a chat inside.
- `src/comicspec/segments.py`: seven-segment characters (`SEGMENTS`, `digits`), shared by `turno` and `watch`.
- `src/comicspec/watch.py`: the `watch` prop, a digital, `roman` or `arabic` face, registered in `scenes.py`.
- `src/comicspec/ink.py`: a strip style's line on scenery (`scenery`): `ligne-claire` evens a background's or prop's ink outlines, `hatched` shades its fills by tone (`hatch_fills`), in strokes on large shapes, a gradient's by the tone at each place (`Grade`), and a line pattern (`hatch_defs`) on small dark ones.
- `src/comicspec/handline.py`: `hand`, a panel's finished art redrawn as a pen's strokes (`drawn`), which swell, stray and overshoot by an amount; `marked` gives one item an amount of its own, and `UNPENNED` names the props it leaves alone.
- `src/comicspec/palette.py`: strip styles' palettes (`manga-bw`, `noir`, `cyberpunk`, and `ukiyo-e`, the traced great wave's inks), applied to every hex fill and stroke an item draws; and `swapped`, an item's own `recolour`.
- `src/comicspec/spec.py`: YAML/JSON → SVG/HTML. `cli.py`: the `comicspec` command.
- `src/comicspec/lint.py`: the lettering lint (tails on heads or across other balloons, balloons on borders); `language.py` guesses a line's language for it.
- `src/comicspec/keys.py`: unknown keys refused with the nearest known one (`refuse_unknown`), colour keys' two spellings (`colour_spelled`), and `null` on a true-or-false key (`null_kept`).
- `src/comicspec/schema.py`: the JSON Schemas for specs and cast files (`comicspec schema`), built from the key lists in `spec.py` and the drawers' defaults; committed in `schema/`.
- `src/comicspec/png.py`: PNG output, drawn by `rsvg-convert` with the fonts in `fonts/`.
- `src/comicspec/ai.py`: AI cast members (`kind: ai`), drawn as a mark on a device or in the ether.
- `src/comicspec/motion.py`: SMIL animation (`animate`, `transform`, `tween` between frames of the same markup, and `replay` on a click), the one place that writes it: refuses motion past 5 s and takes its first value as the still.
- `src/comicspec/spirits.py`: figures drawn as less than solid: `outline: wavering` (a ripple stepped through page-level filters), `dissolve` (dots sampled along the figure's edges, `edge_points`) and `double`.
- `src/comicspec/thinking.py`: the `thinking` ring, a loading spinner of dots round a person's head or a cephalopod's mantle, and the thinker's `move` (eyes, tap, tilt).
- `src/comicspec/emanations.py`: `emit`, what a cast member gives off round its head (`love`, `sleep`, `music` and the rest), and `glow`, the glow line.
- `src/comicspec/cephalopod.py`: cephalopod cast members (`kind: cephalopod`): a mantle carrying `figure.face`, and numbered arms that pose and hold.
- `src/comicspec/poses.py`: named poses (`POSES`, `with_pose`), resolved after moods in `spec._pose`.
- `src/comicspec/moods.py`: moods, named bundles of face keys (`MOODS`, `with_mood`), resolved between a cast entry and a panel.
- `src/comicspec/sheet.py`: a character sheet (card, turnaround, expressions) built as an ordinary spec from a cast file.
- `examples/`: every strip and character sheet as rendered, checked against its spec by `tests/test_examples.py`. `examples/<strip>/` is a strip's copies drawn by AI models (see the opening paragraph): the brief, the SVGs, and `copies.yaml`, the notes its gallery page shows under them.
- `specs/`: one file per strip. `docs/`: spec format, lettering rules, roadmap.
- `cast/`: one file per shared character's look, pulled into a spec with `from:`.
- `cast/public/`: caricatures of real people (see Invariants, ADR 0004), pulled in with `from: public/<name>`. No character sheets and no cast pages: nothing reads this folder but a strip.
- `fonts/`: Atkinson Hyperlegible Next, Bangers, Comic Neue, Encode Sans Expanded, Fraunces and Kalam (SIL OFL 1.1, each with its `OFL.txt`) and `fonts.conf`, for PNG renders. The SVG and HTML still load these fonts from Google Fonts.
- `private/` (gitignored, its own git repo): characters and strips that must not be published, in `private/cast/` and `private/specs/`. Render them to `private/out/`. See Invariants.

## Conventions (read before editing poses or specs)

- **Angles.** `yaw`/`hyaw`: 0 faces the reader, +90 faces right, -90 left, 180 back. Limb angles are screen degrees: 0 down, +90 right, 180 up; `armA: [upper, bend]`. A leg may instead be a mapping posed in the body (`{forward, knee, out, turn}`), which turns with `yaw`; `legs: sit` and the like set both.
- **Near vs far arm.** Facing right (yaw > 0), arm A is the near arm; facing left, arm B is. A raised near arm crosses the face. To raise a hand above the head, raise the far arm. `pose:` (`wave`, `point`, `facepalm`, ...) applies this rule for you.
- **Scene space** is about 620 × 460 with the ground at y = 425 and hips at y ≈ 330. Panels never draw scene coordinates directly; they frame the scene with `camera: [cx, cy, zoom]`.
- **Lettering** follows traditional comic-book grammar (`docs/lettering.md`): caps, `--` for interruptions, exactly three periods, no spaces around them, `*word*` for emphasis (bold italic, or a size larger in Kalam, which has no italic), tails aimed at the mouth stopping ~55% of the way and short of the speaker's head, burst for shouting, `small` for sheepish, `offpanel` for off-panel speech. Chat balloons (`kind: chat`, screen text) keep sentence case. Do not "fix" these into prose punctuation.
- **Claudia** (`cast/claudia.yaml`, an AI) never signals a blunder: no sweat, wobble or pause. Her mistakes come in the same calm chat balloon as her answers, and the reader has to catch them.
- **Language.** Strips mix Spanish and English freely; keep each character's lines in the language they speak. British spelling in English.
- **Prose** (docs, comments, CLI messages): British English, direct and terse. Dates as ISO `YYYY-MM-DD`.
- **Commit style:** Conventional Commits, imperative mood, one concern per commit.
- **Changelog:** Keep a Changelog with SemVer, `CHANGELOG.md` at the root. Add each user-facing change under `## [Unreleased]` in the same commit.

## Active plan

The active plan is named under "Now (this plan)" in `docs/backlog.md`.

## Working agreement

These rules govern *how* we work, not what the code does. Global working rules
(worktree hygiene, verify-before-asserting) live in `~/.claude/CLAUDE.md` or
`~/.claude/rules/` and apply alongside these; neither scope automatically overrides the
other, so keep them consistent.

- **Plan before you leap.** If the approach isn't obvious — a structural refactor, or
  anything touching an invariant in `CLAUDE.md` — drop into plan mode and agree the
  approach before editing. This is cheap; use it freely, even for a one-file change.
- **Persist a plan only when it must outlive the session.** Write `docs/plans/<name>.md`
  when the work is multi-stage or won't finish before the context compacts or you stop —
  that is what the file is for. Otherwise do the thinking and skip the file.
- **One plan file, status folded in.** Each plan is a sequence of Stages worked through
  in order; status (current stage, ticked steps, deviations, decisions) lives in the
  same file. After a compaction or restart, resume from the active plan.
- **Review before merge.** The Definition of Done says when `/minnel:premerge` (which runs the
  `minnel:code-reviewer` subagent) runs and re-runs. There is no second reviewer; this is it. A branch
  that only adds or changes a strip (its spec in `specs/`, its renders in `examples/` and its line
  in `CHANGELOG.md`) is trivial: the maintainer reviews it by reading the strip, and the reviewer
  doesn't run. One that also touches renderer code, a cast file, a trace or the docs is not. Commit the
  reviewer's memory notes (`.claude/agent-memory/`) on the branch: in a worktree,
  uncommitted notes are lost when the worktree is removed.

## Workflow for a new strip

Use `/new-strip <idea>`. Draft the script first (beats, who speaks, the gag in the last panel), then the page layout, then poses, then lettering. Render and look after each panel, not at the end.

## Where to find more

- Spec format, lettering rules, roadmap: `docs/spec-format.md`, `docs/lettering.md`, `docs/roadmap.md`
- Tracing an artwork, stage by stage: `docs/tracing.md`
- Design decisions (ADRs): `docs/design/`
- Plans (with folded status): `docs/plans/`
- Backlog: `docs/backlog.md`
- Private/working notes: `private/` (gitignored: see Layout and Invariants), read when they bear on the task and never copied into a tracked file
- Changelog (user-facing, curated): `CHANGELOG.md`
- Definition of Done and conditional rules: `.claude/rules/`
- Subagents: the plugin's `minnel:code-reviewer` and `minnel:test-writer`
- Commands: `.claude/commands/` (`/new-strip`, and `/release <version>` for a cut, which the maintainer asks for); the plugin's skills as `/minnel:<name>`
