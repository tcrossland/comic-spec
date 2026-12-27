# comicspec

[![CI](https://github.com/tcrossland/comic-spec/actions/workflows/ci.yml/badge.svg)](https://github.com/tcrossland/comic-spec/actions/workflows/ci.yml)

Comic strips written as text, for anyone who would rather type a strip than draw one. A YAML file (the **spec**) describes the page layout, a cast of posable figures, a camera for each panel, and the lettering. `comicspec render` turns it into an SVG or HTML page, or a PNG.

Every line is vector geometry drawn from the spec, with no image generation, so a strip can be edited, diffed and reviewed like code: by hand, or with an AI assistant such as Claude Code. A strip may also quote an artwork, hung in a panel as a trace of its scan in flat vector shapes or as the scan itself; [the art folder's README](src/comicspec/art/README.md) gives each one's source and licence.

![Detrás de cámaras, a four-panel strip in black-and-white manga style with screentone: two characters learn they can rotate, and when one turns side-on it is revealed as a flat cardboard cut-out on a stand.](examples/detras.png)

## A spec, and what it draws

![Más de cómic, a four-panel strip in anime colour: Lucía asks an AI to make her comic "more comic", the next panel is identical except that every balloon is now in a Comic Sans-style font, and Tom recognises the font with horror.](examples/comic.png)

The first two panels of this strip come from this part of [`specs/comic.yaml`](specs/comic.yaml) (abridged):

```yaml
cast:                               # base poses; each panel starts from these
  lucia: {from: lucia, x: 218, y: 330, yaw: 55, armA: [70, 60], hold: [phone, A]}
  tom: {from: tom, x: 410, y: 330, yaw: -55, armB: [-55, -45], hold: [mug, B]}

panels:
  - camera: [312, 222, 1.2]         # scene point at the panel's centre, and zoom
    background: {type: cafe}
    figures: [{who: lucia, eyes: happy, mouth: open}, {who: tom}]
    over: [{type: table, x: 310}]
    balloons:                       # `at` is a fraction of the panel; tails aim at the speaker's mouth
      - {text: "Le he pedido a la IA que lo haga más de cómic.", at: [0.52, 0.1], width: 270, speaker: lucia}
      - {text: "More comic how?", at: [0.565, 0.46], width: 80, speaker: tom, size: 13}

  - camera: [312, 222, 1.2]         # the same shot...
    font: comic                     # ...lettered in Comic Neue
    background: {type: cafe}
    figures: [{who: lucia, eyes: happy}, {who: tom, mouth: open}]
    over: [{type: table, x: 310}]
    balloons:
      - {text: "Did anything change?", at: [0.47, 0.11], width: 130, speaker: tom, size: 13}
      - {text: "Mira las letras.", at: [0.465, 0.44], width: 80, speaker: lucia}
```

`from: lucia` pulls her look from [`cast/lucia.yaml`](cast/lucia.yaml), so a character looks the same in every strip. Every key is in [`docs/spec-format.md`](docs/spec-format.md).

## What it does

- **Posable figures** that turn in pseudo-3D, bend, change expression and temperament, give off hearts, gloom or sleep, and hold things, in anime colour, black-and-white manga, wobbly hand-made line, or degraded into blobs.
- **Other cast members**: cephalopods, whose numbered arms pose and hold, and AI assistants, drawn as a mark on a phone, tablet, laptop or monitor, or in the air.
- **Strip styles** that redraw a page, a panel or one figure in grey, in black and white with screentone, the dot patterns manga prints its greys in (`manga-bw`), in `noir` greys with a red accent, in `cyberpunk` indigos with neon kept lit, or in the inks of a Japanese woodblock print (`ukiyo-e`).
- **Page layout** in tiers (rows of panels), with slanted gutters (the gaps between panels) and borderless panels. Each panel is a camera onto a wider scene, and a `mobile:` block lays the same panels out again for a phone.
- **Lettering** in traditional comic-book grammar: balloons with tails aimed at the speaker's mouth, bursts, captions and sound effects (SFX). Rendering warns when a tail lands on a head, a balloon touches a border, or a character speaks a language they don't.
- **Scenes and props**, from a café to a datacentre, and screen close-ups of a phone, tablet or laptop chat.
- **Quoted artworks**: paintings and prints traced to vector shapes and hung in a frame, as they are or redrawn in the tones of one colour (`ramp`), in a few inks (`inks`), as a wash (`wash`) or in cut paper (`cut`).
- **Motion**: short SVG animation with no script, which stops within five seconds and replays on a click. A PNG shows its first frame.

## Install and render

Install it from a clone of this repository; there is no package on PyPI yet. You need Python 3.15 or later and [uv](https://docs.astral.sh/uv/), which makes the environment. PNG output also needs `rsvg-convert`, from librsvg (`brew install librsvg` on macOS, `apt install librsvg2-bin` on Debian or Ubuntu).

```bash
git clone https://github.com/tcrossland/comic-spec.git
cd comic-spec
uv sync
```

`uv sync` makes `.venv/` and installs comicspec there with its development tools, at the versions `uv.lock` pins. From the repository root:

```bash
.venv/bin/comicspec render specs/raccord.yaml -o out/raccord.html   # or .svg, or .png
.venv/bin/comicspec render specs/*.yaml -o out/                     # several at once
```

A spec with a [`mobile:`](docs/spec-format.md#mobile) block lays its panels out again for a phone: its HTML page shows that copy on a narrow screen, and `--layout mobile` renders it alone to SVG or PNG.

The SVG and HTML load their fonts from Google Fonts; a PNG uses the fonts bundled in `fonts/`. Render a character sheet (a card, a turnaround and a face for each of its moods) with `.venv/bin/comicspec sheet cast/lucia.yaml -o out/lucia.svg`.

To have an editor check a spec's keys as you type, point it at the JSON Schema in `schema/`: see [Checking a spec in an editor](docs/spec-format.md#checking-a-spec-in-an-editor).

## Examples

Each strip is a spec in `specs/`, rendered to SVG, HTML and PNG in `examples/`, in mixed Spanish and English. The [gallery](https://tcrossland.github.io/comic-spec/gallery/) shows them all, and the [cast](https://tcrossland.github.io/comic-spec/cast/) the shared characters' sheets. Ten to start with:

- [Detrás de cámaras / Behind the Scenes](https://tcrossland.github.io/comic-spec/gallery/detras/): the characters learn to rotate and discover they are cardboard cut-outs (top of this page).
- [Más de cómic / More Comic](https://tcrossland.github.io/comic-spec/gallery/comic/): an AI makes a comic "more comic" by changing only the lettering (above).
- [Raccord / Continuity](https://tcrossland.github.io/comic-spec/gallery/raccord/): two friends discuss inconsistent AI art while their own clothes and hair change between panels.
- [Prompt Engineering / Ingeniería de prompts](https://tcrossland.github.io/comic-spec/gallery/prompts/): an image prompt grows until it fills the frame, and the woman it describes shrinks into a corner.
- [Te presento a Claudia / Meet Claudia](https://tcrossland.github.io/comic-spec/gallery/presento/): an AI assistant gets a sum and a pair of glasses wrong in the same calm tone, and nobody notices.
- [Los cefalópodos / The Cephalopods](https://tcrossland.github.io/comic-spec/gallery/cefalopodos/): an octopus and a squid break into a datacentre for its seed phrase.
- [Traced Artworks](https://tcrossland.github.io/comic-spec/gallery/traced-artworks/): not a strip but a sheet of twenty-one public-domain masterpieces and a pop print traced to flat vector shapes, one panel a work, each opening a page of its trace at every level of detail.
- [Maravillas](https://tcrossland.github.io/comic-spec/gallery/maravillas/): Valeria waits her turn at a market counter while the board crawls from 413 to 525 and her watch ages from digital to Roman numerals.
- [Bajo la ola / Under the Wave](https://tcrossland.github.io/comic-spec/gallery/bajo-la-ola/): Kai watches surfers wait for waves, day-dreams himself onto Hokusai's great wave, and gets down to the waterline to make one of his own.
- [La captura / The Catch](https://tcrossland.github.io/comic-spec/gallery/la-captura/): a launch tower's two arms catch a rocket out of the air, and Octavia, who has eight, isn't impressed until she hears what the arms are called.

## Make a strip

Write a spec by hand, starting from one in `specs/` and [`docs/spec-format.md`](docs/spec-format.md). Render it and look at the result after each panel: balloon positions and tails take a few tries.

With [Claude Code](https://claude.com/claude-code), run `/new-strip <idea>` in this repository. It drafts the script (who says what, and the gag in the last panel), waits for your go-ahead, then builds the spec panel by panel and checks each render. [`CLAUDE.md`](CLAUDE.md) holds the conventions it follows.

## Develop

```bash
.venv/bin/pytest -q                  # every test
.venv/bin/pytest -q -m "not slow"    # without the artwork tracer's tests, which are slow
.venv/bin/mypy                       # type check
.venv/bin/ruff check                 # lint
```

CI runs all three tools. [`CLAUDE.md`](CLAUDE.md) lists the other commands (re-rendering `examples/`, the JSON Schemas, the documentation site) and where each part of the code lives.

## Docs

The [documentation site](https://tcrossland.github.io/comic-spec/) holds the [spec format](https://tcrossland.github.io/comic-spec/spec-format/) (every key in a spec), the [lettering rules](https://tcrossland.github.io/comic-spec/lettering/), the [tracing guide](https://tcrossland.github.io/comic-spec/tracing/) for adding an artwork, and the [roadmap](https://tcrossland.github.io/comic-spec/roadmap/) of strips still to make. The sources are in `docs/`, beside the [backlog](docs/backlog.md) of renderer work and the [changelog](CHANGELOG.md).

## Status

comicspec is a personal project, actively developed and pre-1.0: spec keys can still change between minor versions, and the [changelog](CHANGELOG.md) says when they do. Bug reports are welcome as issues. Open an issue before a pull request, so we can agree the change first.

## Licence

| What | Licence |
|---|---|
| Code and documentation | [MIT](LICENSE) |
| The strips: the specs in `specs/` and the rendered pages in `examples/` | [CC BY 4.0](LICENSE-CC-BY-4.0): reuse them freely, with credit to Tomas Crossland |
| The fonts in `fonts/`: Atkinson Hyperlegible Next, Bangers, Comic Neue, Encode Sans Expanded, Fraunces and Kalam | [SIL Open Font License 1.1](https://openfontlicense.org), each with its copyright notice in its folder's `OFL.txt` |
| The scans and traces of artworks in `src/comicspec/art/` | public domain, by age or dedication, but for the three below; [that folder's README](src/comicspec/art/README.md) gives each one's source, and for four prints of the 1930s the year a United States term may run to |

Three traced artworks in `src/comicspec/art/` (`soup-can`, `aneto-caldo` and `avecrem`) are under none of these: they are works in copyright, traced for the one strip that parodies them, and stay their holders'. That goes for the three as they appear in the strip *Caldo* too (`examples/caldo.*`): CC BY covers the strip's own drawing and lettering, not the works it shows.
