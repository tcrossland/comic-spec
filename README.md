# comicspec

[![CI](https://github.com/tcrossland/comic-spec/actions/workflows/ci.yml/badge.svg)](https://github.com/tcrossland/comic-spec/actions/workflows/ci.yml)

Comic strips written as text. A YAML file (the **spec**) describes the page layout, a cast of posable figures, a camera for each panel, and the lettering; `comicspec render` turns it into an SVG or HTML page, or a PNG. Every line is vector geometry drawn from the spec, with no image generation (a strip may quote a public-domain artwork as an embedded scan), so a strip can be edited, diffed and reviewed like code: by hand, or with an AI assistant such as Claude Code.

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
- **Strip styles** that redraw a page, a panel or one figure in grey, in black and white with screentone (`manga-bw`), or in `noir` greys with a red accent.
- **Page layout** in tiers, with slanted gutters and borderless panels. Each panel is a camera onto a wider scene.
- **Lettering** in traditional comic-book grammar: balloons with tails aimed at the speaker's mouth, bursts, captions and SFX.
- **Scenes and props**, from a café to a datacentre, and screen close-ups of a phone, tablet or laptop chat.

## Install and render

You need Python 3.15 or later and [uv](https://docs.astral.sh/uv/), which makes the environment. PNG output also needs `rsvg-convert`, from librsvg (`brew install librsvg` on macOS, `apt install librsvg2-bin` on Debian or Ubuntu).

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

Run the tests with `.venv/bin/pytest -q`.

## Examples

Each strip is a spec in `specs/`, rendered to SVG, HTML and PNG in `examples/`, in mixed Spanish and English. The [gallery](https://tcrossland.github.io/comic-spec/gallery/) shows them all, and the [cast](https://tcrossland.github.io/comic-spec/cast/) the shared characters' sheets.

- [Detrás de cámaras / Behind the Scenes](https://tcrossland.github.io/comic-spec/gallery/detras/): the characters learn to rotate and discover they are cardboard cut-outs (top of this page).
- [Más de cómic / More Comic](https://tcrossland.github.io/comic-spec/gallery/comic/): an AI makes a comic "more comic" by changing only the lettering (above).
- [Raccord / Continuity](https://tcrossland.github.io/comic-spec/gallery/raccord/): two friends discuss inconsistent AI art while their own clothes and hair change between panels.
- [Prompt Engineering / Ingeniería de prompts](https://tcrossland.github.io/comic-spec/gallery/prompts/): an image prompt grows until it fills the frame, and the woman it describes shrinks into a corner.
- [El portafolio / The Portfolio](https://tcrossland.github.io/comic-spec/gallery/portfolio/): an illustrator is told her work looks a bit too human.
- [Te presento a Claudia / Meet Claudia](https://tcrossland.github.io/comic-spec/gallery/presento/): an AI assistant gets a sum and a pair of glasses wrong in the same calm tone, and nobody notices.
- [Los cefalópodos / The Cephalopods](https://tcrossland.github.io/comic-spec/gallery/cefalopodos/): an octopus and a squid break into a datacentre for its seed phrase.
- [La especificación / The Spec](https://tcrossland.github.io/comic-spec/gallery/especificacion/): Tom builds a comic renderer through the night, one YAML key at a time.
- [La frase semilla / The Seed Phrase](https://tcrossland.github.io/comic-spec/gallery/frase-semilla/): Claudia keeps Tom's seed phrase safe, until Lucía asks her for an example.
- [Bucle / Feedback Loop](https://tcrossland.github.io/comic-spec/gallery/bucle/): Lucía and Tom talk about AI trained on its own output while they and the café blur into blobs.
- [Maravillas](https://tcrossland.github.io/comic-spec/gallery/maravillas/): Valeria waits her turn at a market counter while the board crawls from 413 to 525 and her watch ages from digital to Roman numerals.
- [Autorretrato con gafas / Self-Portrait in Shades](https://tcrossland.github.io/comic-spec/gallery/autorretrato/): Maravillas's octopus hides in the pop-art portrait on Valeria's wall and makes off with its aviators, leaving the sitter with Valeria's eyes.
- [Al revés / Role Reversal](https://tcrossland.github.io/comic-spec/gallery/al-reves/): Tom asks Claudia to refactor a billing module, and she asks the questions until his usage limit runs out.
- [Retirada / Retired](https://tcrossland.github.io/comic-spec/gallery/retirada/): the same four gestures drawn with round hands and then shaped ones, and the old round-handed Tom retired into molten metal.
- [La cadena / The Pipeline](https://tcrossland.github.io/comic-spec/gallery/cadena/): comicspec's pipeline drawn as a comics studio, desk by desk, until Tom's balloon has nowhere to go.
- [La bici / The Bike](https://tcrossland.github.io/comic-spec/gallery/bici/): Tom's bicycle goes from his unlocked car the night before the ferry, and the ferry turns out to be a year away.
- [Bajo la ola / Under the Wave](https://tcrossland.github.io/comic-spec/gallery/bajo-la-ola/): Kai watches surfers wait for waves, day-dreams himself onto Hokusai's great wave, and gets down to the waterline to make one of his own.
- [P = PH](https://tcrossland.github.io/comic-spec/gallery/p-ph/): Claudia tells Nuria she has proved that P = PH, which would end public-key cryptography, and then shows the proof.
- [La captura / The Catch](https://tcrossland.github.io/comic-spec/gallery/la-captura/): a launch tower's two arms catch a rocket out of the air, and Octavia, who has eight, isn't impressed until she hears what the arms are called.
- [Do central / Middle C](https://tcrossland.github.io/comic-spec/gallery/do-central/): Tom buys a stage piano to get good at piano, and forty days later knows every knob and one note.
- [The Squeeze](https://tcrossland.github.io/comic-spec/gallery/squeeze/): two arrows span a parallelogram, and find its area capped by their lengths and, once their tips must land on grid dots, held above one.

## Make a strip

Write a spec by hand, starting from one in `specs/` and [`docs/spec-format.md`](docs/spec-format.md). Render it and look at the result after each panel: balloon positions and tails take a few tries.

With [Claude Code](https://claude.com/claude-code), run `/new-strip <idea>` in this repository. It drafts the script (who says what, and the gag in the last panel), waits for your go-ahead, then builds the spec panel by panel and checks each render. [`CLAUDE.md`](CLAUDE.md) holds the conventions it follows.

## Docs

The [documentation site](https://tcrossland.github.io/comic-spec/) holds the [spec format](https://tcrossland.github.io/comic-spec/spec-format/) (every key in a spec), the [lettering rules](https://tcrossland.github.io/comic-spec/lettering/) and the [roadmap](https://tcrossland.github.io/comic-spec/roadmap/) of strips still to make. The sources are in `docs/`, beside the [backlog](docs/backlog.md) of renderer work and the [changelog](CHANGELOG.md).

## Licence

The code and documentation are under the [MIT licence](LICENSE). The strips themselves (the specs in `specs/` and the rendered pages in `examples/`) are under [CC BY 4.0](LICENSE-CC-BY-4.0): reuse them freely, with credit to Tomas Crossland. The fonts in `fonts/` (Atkinson Hyperlegible Next, Bangers, Comic Neue, Fraunces and Kalam) are under the [SIL Open Font License 1.1](https://openfontlicense.org), each with its copyright notice in its folder's `OFL.txt`.
