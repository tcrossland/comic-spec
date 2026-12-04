# comicspec

Comic strips as data: a YAML spec of page layout, posable figures, cameras and lettering, rendered to SVG or HTML.

```bash
pip install -e ".[dev]"
comicspec render specs/raccord.yaml -o out/raccord.html
comicspec render specs/*.yaml -o out/          # several at once
# a PNG with the bundled fonts (needs rsvg-convert, from librsvg)
comicspec render specs/raccord.yaml -o out/raccord.svg
PANGOCAIRO_BACKEND=fc FONTCONFIG_FILE="$PWD/fonts/fonts.conf" rsvg-convert -w 1216 out/raccord.svg -o out/raccord.png
pytest -q
```

## What it does

- **Posable figures.** Heads and torsos turn in pseudo-3D (eyes, nose and hair slide round the head), arms and legs bend, and faces change expression. Anime colour or black-and-white manga with screentone.
- **Page layout.** Tiers, gutters, slanted gutters, sloped tier edges and borderless panels. Each panel is a camera onto a wider scene, so a close-up and a wide shot come from the same drawing.
- **Lettering.** Traditional comic-book grammar: caps, bold-italic emphasis, oval balloons with tails aimed at the speaker's mouth, bursts, sheepish balloons, off-panel squinks, captions and SFX.

## Examples

![Raccord, a four-panel strip in anime colour: two friends at a café table talk about continuity errors in AI art while one's jacket changes colour and the other gains glasses and a fringe between panels.](examples/raccord.png)

![Detrás de cámaras, a four-panel strip in black-and-white manga style with screentone: two characters learn they can rotate, and one turns side-on to reveal she is a flat cardboard cut-out.](examples/detras.png)

- `specs/raccord.yaml`: *Raccord / Continuity*. Two friends at a café discuss inconsistent AI art while their own clothes, hair and glasses change between panels.
- `specs/detras.yaml`: *Detrás de cámaras / Behind the Scenes*. The characters gain the ability to rotate and discover they are cardboard cut-outs.
- `specs/prompts.yaml`: *Prompt Engineering / Ingeniería de prompts*. The caption is an image prompt that grows every panel until it fills the frame, while the woman it describes shrinks into a corner.
- `specs/portfolio.yaml`: *El portafolio / The Portfolio*. An illustrator, the only figure drawn in wobbly hand-made line, is told at an interview that her work looks a bit too human.
- `specs/bucle.yaml`: *Bucle / Feedback Loop*. A 3×3 grid in which each panel is a slightly worse copy of the last, until the two speakers are blobs still talking fluently.

Rendered versions are in `examples/`.

## Docs

- `docs/spec-format.md`: every key in a spec.
- `docs/lettering.md`: the lettering rules and which ones the renderer enforces.
- `docs/roadmap.md`: strips still to make.
- `docs/backlog.md`: renderer and tooling work, in priority order.
- `CLAUDE.md`: conventions and workflow for working on this with Claude Code; `/new-strip <idea>` drafts a new one.

## Licence

The code and documentation are under the [MIT licence](LICENSE). The strips themselves (the specs in `specs/` and the rendered pages in `examples/`) are under [CC BY 4.0](LICENSE-CC-BY-4.0): reuse them freely, with credit to Tomas Crossland. The fonts in `fonts/` (Bangers, Comic Neue, Fraunces and Kalam) are under the [SIL Open Font License 1.1](https://openfontlicense.org), each with its copyright notice in its folder's `OFL.txt`.
