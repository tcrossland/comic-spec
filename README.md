# comicspec

[![CI](https://github.com/tcrossland/comic-spec/actions/workflows/ci.yml/badge.svg)](https://github.com/tcrossland/comic-spec/actions/workflows/ci.yml)

Comic strips written as text. A YAML file (the **spec**) describes the page layout, a cast of posable figures, a camera for each panel, and the lettering; `comicspec render` turns it into an SVG or HTML page, or a PNG. Every line is vector geometry drawn from the spec, with no image generation, so a strip can be edited, diffed and reviewed like code: by hand, or with an AI assistant such as Claude Code.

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

- **Posable figures.** Heads and torsos turn in pseudo-3D (eyes, nose and hair slide round the head), arms and legs bend, faces change expression, and hands hold a mug, a glass, a phone, a laptop, a keyboard, keys, a bag and more, several at once. Figures can be drawn in anime colour, in black-and-white manga with screentone, in wobbly hand-made line, or degraded into blobs ([`specs/bucle.yaml`](specs/bucle.yaml)).
- **Page layout.** Tiers, gutters, slanted gutters, sloped tier edges and borderless panels. Each panel is a camera onto a wider scene, so a close-up and a wide shot come from the same drawing.
- **Lettering.** Traditional comic-book grammar: caps, bold-italic emphasis, oval balloons with tails aimed at the speaker's mouth, bursts, sheepish balloons, off-panel squinks, captions and SFX. Balloons are lettered in Kalam, or in Comic Neue with `font: comic`.
- **Scenes and props.** Café, stage, beach, office, airport, bedroom, port and datacentre backgrounds, and props from tables and desks to suitcases, signs, duvets and a quantum computer.

## Install and render

You need Python 3.10 or later. PNG output also needs `rsvg-convert`, from librsvg (`brew install librsvg` on macOS, `apt install librsvg2-bin` on Debian or Ubuntu).

```bash
git clone https://github.com/tcrossland/comic-spec.git
cd comic-spec
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

From the repository root:

```bash
.venv/bin/comicspec render specs/raccord.yaml -o out/raccord.html   # or .svg
.venv/bin/comicspec render specs/*.yaml -o out/                     # several at once
```

The SVG and HTML load their fonts from Google Fonts. A PNG is drawn by `rsvg-convert` with the fonts bundled in `fonts/`, as wide as the page:

```bash
.venv/bin/comicspec render specs/raccord.yaml -o out/raccord.png
```

Each character in `cast/` has a sheet: a card, then a turnaround and six expressions (for an AI, its states and devices). Render one with `comicspec sheet`:

```bash
.venv/bin/comicspec sheet cast/lucia.yaml -o out/lucia.svg
```

Run the tests with `.venv/bin/pytest -q`.

## Examples

Each strip is a spec in `specs/`, rendered to SVG, HTML and PNG in `examples/`. All are in mixed Spanish and English. All but Los cefalópodos are about AI one way or another, mostly AI-generated art.

- **Detrás de cámaras / Behind the Scenes** (top of this page): the characters gain the ability to rotate and discover they are cardboard cut-outs. [`specs/detras.yaml`](specs/detras.yaml)
- **Más de cómic / More Comic** (above): Lucía asks an AI to make her comic "more comic", and all it changes is the lettering. [`specs/comic.yaml`](specs/comic.yaml)

### Raccord / Continuity

Two friends at a café discuss inconsistent AI art while their own clothes, hair and glasses change between panels. [`specs/raccord.yaml`](specs/raccord.yaml)

![Raccord, a four-panel strip in anime colour: two friends at a café table talk about continuity errors in AI art while one's jacket changes colour and the other gains glasses and a fringe between panels.](examples/raccord.png)

### Prompt Engineering / Ingeniería de prompts

The caption is an image prompt that grows every panel until it fills the frame, while the woman it describes shrinks into a corner. [`specs/prompts.yaml`](specs/prompts.yaml)

![Prompt Engineering, four wide panels of a woman on a beach at sunset: the prompt caption above her grows longer each panel while she gets smaller, until it fills the frame and she holds up her circle hands in a corner.](examples/prompts.png)

### El portafolio / The Portfolio

An illustrator, the only figure drawn in wobbly hand-made line, is told at an interview that her work looks a bit too human. [`specs/portfolio.yaml`](specs/portfolio.yaml)

![El portafolio, a four-panel strip: an illustrator drawn in wobbly line shows her portfolio to two identical interviewers, who say it looks a bit too human, and in the last panel a row of five identical interviewers wants something more consistent.](examples/portfolio.png)

### Te presento a Claudia / Meet Claudia

Valeria introduces Ren to Claudia, her AI assistant, who gets 17 × 23 wrong and Ren's glasses wrong in the same calm tone as everything else; nobody notices. [`specs/presento.yaml`](specs/presento.yaml)

![Te presento a Claudia, a four-panel strip in black-and-white manga style with screentone, colour only in the AI's hot pink mark, her laptop and the brown café table: Valeria introduces Ren to Claudia on a laptop, Ren asks what 17 times 23 is, Claudia answers 404 and Ren is impressed, and Claudia's summary says Ren was impressed in his new glasses, though he wears none.](examples/presento.png)

### Los cefalópodos / The Cephalopods

An octopus and a squid break into a datacentre at night. One breaks the encryption beside a quantum computer, the other breaks the blockchain with an arm on each keyboard, and she opens the vault by reciting its seed phrase aloud, only to find the seed phrase was all it held. [`specs/cefalopodos.yaml`](specs/cefalopodos.yaml)

![Los cefalópodos, a six-panel strip: a datacentre at night, where an octopus slips over the razor wire while a squid waits at the fence and a night-shift engineer watches from the lit doorway; a squid beside a quantum computer and a screen of code and a broken padlock says RSA is broken before his tea; a bespectacled octopus types on four keyboards at once under a broken chain of blocks; pleased with herself, she recites a twelve-word seed phrase at a vault door; the vault opens on bare shelves holding a single sheet of paper, and the engineer says the seed phrase was all they kept there; the squid points out that the octopus has just read it out, and she, mortified, lets out a cloud of ink across the floor.](examples/cefalopodos.png)

### La especificación / The Spec

Tom builds a comic renderer with Claudia, his AI assistant, one YAML key at a time, through the night. He tilts his matcha to the exact angle he types and spills it, takes her advice to call it a night literally, and by morning his spec still says it's night. [`specs/especificacion.yaml`](specs/especificacion.yaml)

![La especificación, a four-panel strip in a bedroom: at night Tom tells Claudia, a pink mark on his laptop, that he wants to draw comics as data; at 01:47 he types the angle of his bowl of matcha as 38 degrees and Claudia calmly says a full bowl only spills past 90 degrees, while the matcha he holds at that angle pours onto her laptop; at 03:30 she tells him to call it a night and he types night: true; at 06:52, in daylight, with a mug in each hand, he looks at the window while Claudia says his spec still says it's night, and he types night: false.](examples/especificacion.png)

### La frase semilla / The Seed Phrase

Tom gives Claudia his wallet's seed phrase to keep safe. Three days later Lucía asks her for an example seed phrase for a talk on security, and Claudia helpfully gives her Tom's, then reminds her never to share a real one. [`specs/frase-semilla.yaml`](specs/frase-semilla.yaml)

![La frase semilla, a four-panel strip: on Monday night Tom, at his desk, asks Claudia, a pink mark on his laptop, to keep something safe for him; on the laptop's screen he types the twelve words keep this secret phrase very safe please never repeat any word again, and Claudia replies that it's saved and safe with her; on Thursday, in a café, Lucía asks Claudia on her phone to help with a talk on security; on the phone's screen Lucía asks for an example seed phrase for a slide, Claudia offers Tom's twelve words word for word, Lucía says it even reads like advice, and Claudia reminds her never to share a real one.](examples/frase-semilla.png)

### Cast

The shared characters, as character sheets rendered by `comicspec sheet`: [Lucía](examples/cast/lucia.png), [Tom](examples/cast/tom.png), [Ren](examples/cast/ren.png), [Mika](examples/cast/mika.png), [Valeria](examples/cast/valeria.png), [Nuria](examples/cast/nuria.png), [Priya](examples/cast/priya.png), [Alba](examples/cast/alba.png), [Claudia](examples/cast/claudia.png), an AI assistant drawn as a mark on a screen, and two cephalopods, [Octavia](examples/cast/octavia.png), an octopus, and [Décimo](examples/cast/decimo.png), a squid.

![Character sheet for Nuria, a night-shift engineer with glasses and a ponytail: a card of her holding a small cup of black coffee, the figure turned through six angles, and six expressions from neutral to embarrassed.](examples/cast/nuria.png)

## Make a strip

Write a spec by hand, starting from one in `specs/` and [`docs/spec-format.md`](docs/spec-format.md). Render it and look at the result after each panel: balloon positions and tails take a few tries.

With [Claude Code](https://claude.com/claude-code), run `/new-strip <idea>` in this repository. It drafts the script (who says what, and the gag in the last panel), waits for your go-ahead, then builds the spec panel by panel and checks each render. [`CLAUDE.md`](CLAUDE.md) holds the conventions it follows.

## Docs

The documentation site, at [tcrossland.github.io/comic-spec](https://tcrossland.github.io/comic-spec/), holds the reference pages below and a gallery of every strip and character sheet.

- [`docs/spec-format.md`](docs/spec-format.md): every key in a spec.
- [`docs/lettering.md`](docs/lettering.md): the lettering rules, and which ones the renderer enforces.
- [`docs/roadmap.md`](docs/roadmap.md): strips still to make.
- [`docs/backlog.md`](docs/backlog.md): renderer and tooling work, in priority order.
- [`CHANGELOG.md`](CHANGELOG.md): what changed in each release.

## Licence

The code and documentation are under the [MIT licence](LICENSE). The strips themselves (the specs in `specs/` and the rendered pages in `examples/`) are under [CC BY 4.0](LICENSE-CC-BY-4.0): reuse them freely, with credit to Tomas Crossland. The fonts in `fonts/` (Atkinson Hyperlegible Next, Bangers, Comic Neue, Fraunces and Kalam) are under the [SIL Open Font License 1.1](https://openfontlicense.org), each with its copyright notice in its folder's `OFL.txt`.
