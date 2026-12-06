# Tracing an artwork

comicspec can hang a public-domain artwork in a panel as vector paths: the [`painting`](spec-format.md) prop and
`greatwave`'s `source: trace` draw one. The paths come from a **trace**, made once from a scan of the artwork by
`scripts/trace_art.py` and committed in `src/comicspec/art/`. Nothing is traced when a strip renders.

This page is for someone adding an artwork or tuning one. The decision to vendor traces at all, and what they
cost, is in [ADR 0002](design/0002-traced-artworks.md).

## What a trace is

A woodblock print is made block by block: a few flat colours, then a **key block** that carries the line. The
tracer takes a scan apart the same way. It maps every pixel to one of a few named inks (the **palette**), outlines
each ink's area in cubic Bézier curves, finds the line apart as the pixels darker than their surroundings, and
lays it on top.

The result is a JSON file of named layers, bottom up: the paper, each ink from lightest to darkest (or in the
artwork's own order, [where it has one](#many-inks-on-a-dark-ground-lay-them-in-another-order)), then `line`,
and `spray` for a work with light flecks over its darks. Each layer also covers every later one, so no gap opens
where two fitted edges meet. A spec can pick layers (`layers`) and re-ink them (`colours`).

Each artwork is traced at four **levels of detail**, a file each, which a spec chooses between with `detail`:

| Level | What it keeps | Great Wave |
|---|---|---|
| `rough` | the shapes the picture is made of, and little of its line | 73 KB |
| `low` | enough to read as the artwork in a small panel | 156 KB |
| `medium` | the default | 224 KB |
| `high` | the finest line and the smallest marks | 299 KB |

A test refuses a trace file over 300 KB (450 KB for a sheet of Kuniyoshi's triptych): a page carries the paths of
every panel that hangs one.

## What you need

- The repository installed as in its README (`.venv/bin/python` below is that install).
- [ImageMagick](https://imagemagick.org/) 7, for the `magick` command: `brew install imagemagick`. It smooths the
  scan and maps its colours. The curve fitting is plain Python.
- `rsvg-convert` (from librsvg), only for the `4-<level>.png` files that `--stages` draws.

## The stages

The script is a pipeline. Each stage is a function of the same name in `scripts/trace_art.py`, unless the table
names another.

| Stage | What it does | Settings that steer it |
|---|---|---|
| `source` | Finds the original, downloaded from the artwork's `url` or given with `--source`, and refuses it unless its SHA-256 is the one recorded | `url`, `sha256` |
| `rectify` | Crops the part that is this artwork, pulls a photograph square, lifts haze and brings colour back | `region`, `corners`, `levelled`, `saturation` |
| `survey` | Suggests a first palette: the picture's main colours with their share of it, light to dark | `--palette N` |
| `quantise` | Smooths the picture, maps it to the palette, clears the fringes between colours, and keeps an ink to boxes where it belongs | `palette`, `fills_width`, `median`, `mode`, `only` |
| `key` | Finds the line as the pixels darker than their neighbourhood, and the flecks as the lighter ones | `line`, `key_width`, `key_smooth`, `key_window`, `key_threshold`, `spray`, `spray_over`, `spray_threshold` |
| trace (`layers`) | Outlines each ink's area, finds its corners, fits curves between them and writes path data | `tolerance`, `min_area`, `key_tolerance`, `key_min_area`, `spray_min_area`, `grid` |
| order (`arrange`) | Optional. Suggests an order to lay the inks in that redraws fewer edges than light to dark | `laid`, `--order` |
| budget (`at_level`, `within`) | Applies a level of detail's settings, or finds the finest trace under a size | `levels`, `--budget` |
| `check` | Traces again and compares with the committed files | `--check` |

`--stages DIR` writes what each stage made, so a setting can be judged by looking:

```bash
.venv/bin/python scripts/trace_art.py great-wave --stages out/stages/great-wave
```

| File | What it shows |
|---|---|
| `1-rectify.png` | the original as the flat picture the later stages work from |
| `2-quantise.png` | every pixel in the ink it was given |
| `3-key.png`, `3-spray.png` | the line and the flecks, black on white, for a work that has them |
| `4-<level>.svg` | the trace at that level |
| `4-<level>.png` | the rectified original and the trace side by side |

It leaves the committed files alone.

## Adding an artwork

1. **Check the licence.** Only a work in the public domain, by age or by its owner's dedication, may be vendored
   ([ADR 0001](design/0001-embedded-artwork-scans.md), [ADR 0003](design/0003-dedicated-artworks.md)). Read the
   licence on the source's own page, not an aggregator's.
2. **Get the largest original** the source offers and take its SHA-256:

    ```bash
    shasum -a 256 ~/Downloads/original.jpg
    ```

3. **Add an entry** to `ARTWORKS` in `scripts/trace_art.py`: a `name`, the `url` (or `""` for a file that isn't
   published, which must then be given with `--source` each time), the `sha256`, and a `frame`, the size in scene
   units the artwork is drawn at, in the original's proportions. Give it a placeholder `palette` of two inks.
4. **Survey its colours** and pick a palette from them:

    ```bash
    .venv/bin/python scripts/trace_art.py my-print --source ~/Downloads/original.jpg --palette 12
    ```

   It prints each suggested ink as hex with its share of the picture. Name the ones worth keeping and put them in
   `palette`, the paper first. Close colours that the print used as one ink should be one entry; an ink that
   covers little but matters (a red seal, a face) may need adding by hand, since a survey favours area.
5. **Look at each stage** with `--stages`, and adjust. The usual order: `2-quantise.png` until the inks sit where
   the artwork has them, `3-key.png` until the line is the artwork's line and not its paper grain, then the
   levels.
6. **Set the four levels** in `levels`. `tolerance` is how far a curve may stray from the pixels' edge and
   `min_area` the smallest patch kept, both in pixels of the width worked at. `high` must stay under 300 KB.
7. **Write the files**, then add a README entry in `src/comicspec/art/` naming the work, the source, the file and
   its hash, the licence as the source states it, and the files the script reported:

    ```bash
    .venv/bin/python scripts/trace_art.py my-print --source ~/Downloads/original.jpg
    ```

8. **Run the tests** (`.venv/bin/pytest -q`). They check that every trace has its README entry, parses, stays in
   its frame and under budget, and that each level is less path data than the next.

`painting` hangs any trace by name (`work: my-print`) without further code.

## Which settings suit which picture

| Picture | What helps |
|---|---|
| A print in flat colours | The defaults. One palette entry per ink. `only` boxes for an ink the scan shows where the print has none (a stain read as a colour). |
| A painting | No real blocks: choose eight to twelve tones, and expect a posterised reading. Set `key_smooth` so cracked varnish isn't traced as line, and lower `key_threshold`, since a painted edge is softer than a printed one. |
| A photograph of a framed print | `corners` to pull it square, `levelled` to lift the haze glass lays over the blacks, `saturation` to bring the colour back. Work at the photograph's own width (`fills_width`, `key_width`): enlarging adds nothing. Reflections are traced with the picture. |
| One sheet of several | `region`, a box in the original's pixels, so the sheets share one file and one hash. |

A single trace of a large, busy work can't hold its fine marks in 300 KB. Split it by `region` before raising the
budget.

### Many inks on a dark ground: lay them in another order

Because each layer covers every later one, an edge between two inks is drawn once for every place between them in
the laying order. Light to dark, an edge between paper and black is drawn in every layer. With a few inks that
costs little. With sixteen, on a print where pale bone meets a black ground everywhere, each edge was drawn 3.5
times on average.

`--order` counts the edges each pair of inks shares and suggests an order that keeps neighbours close:

```bash
.venv/bin/python scripts/trace_art.py takiyasha-left --order
```

It prints a `laid=(...)` line to paste into the artwork's entry, and how many times an edge is drawn before and
after. The first ink named becomes the bottom layer, a plain rectangle. The picture is the same; the layers are no
longer in order of darkness, so a spec that picks `layers` gets each named ink together with every ink laid after
it.

## What the tracer can't do yet

- **Graded tone** comes out as bands, one per ink. More inks soften the steps and cost bytes.
- **Thin line** (calligraphy, hatching, a lattice) is traced as a filled outline, two edges for every stroke, so
  it is the first thing lost as detail falls.
- **Photographs of people**: a dark photograph's noise traces as mottled skin, and nothing tells the tracer that a
  face deserves smaller patches than the wall behind it.
- **Any image at render time**: the artworks are entries in the script and the traces live in the package.

## What each artwork taught

### The Great Wave (`great-wave`)

Hokusai's *Under the Wave off Kanagawa*, from the Met's 3,859 px scan. Mapping the scan to its nearest colours
alone gave mush: the line is the same blue-black as the deep water, and paper grain broke every edge. Three
settings came of it.

- **The key block is found by local contrast**, not by colour: a pixel belongs to the line if it is darker than
  the median of its neighbourhood (`key_window`) by `key_threshold`. That separates a thin dark line from a large
  dark area of the same ink.
- **`spray`** is the same test turned round, for the light flecks over the dark water, kept only over the inks
  named in `spray_over`.
- **`only`** came from the sheet's stained top left corner, which mapped to the boats' pink. The `wood` ink is
  kept to a box round the boats, and its pixels elsewhere go to the nearest other ink.

### The Mona Lisa (`mona-lisa`)

Leonardo's painting, from Wikimedia Commons' 1,920 px copy of the C2RMF reproduction. A painting has no blocks,
so the palette is ten of its tones and the result reads as a screen print of it.

- **`key_smooth`** smooths the picture before the line is looked for. Without it the varnish's cracks were the
  darkest thin marks in the picture and became the line layer.
- A wider `key_window` and a lower `key_threshold` find the eyes, mouth and fingers, whose edges are soft.
- `mode` is lower than for a print: clearing fringes hard also clears the small tonal steps a face is made of.

### The pop-art print (`pop-mona`)

A print after the Mona Lisa, photographed in its frame behind glass. The photograph isn't published, so the entry
has no `url` and the file is given with `--source`.

- **`corners`**: the picture's four corners in the photograph, clockwise from the top left, pulled square before
  anything else.
- **`levelled`** and **`saturation`**: glass lays a grey haze over the blacks and flattens the colour. Setting the
  black and white points and raising the saturation brought the inks back to where a palette could separate them.
- A sharper, squarer photograph traces better than any setting can make up for. A window reflected in the glass
  is in the trace.

### Kuniyoshi's triptych (`takiyasha-left`, `takiyasha-centre`, `takiyasha-right`)

*Takiyasha the Witch and the Skeleton Spectre*, from the RISD Museum's image of its impression, 3,912 px wide and
released under CC0. A trial trace of the whole print read as the print at 1 MB and had lost the skull's teeth and
the cartouches' calligraphy at 300 KB.

- **`region`**: each sheet is its own artwork, a box of the one original, so the three share a file and a hash and
  a strip can hang a sheet to a panel.
- **`laid`**: sixteen inks, with bone against a black ground across two sheets. Laid light to dark, an edge was
  drawn 3.5 times on average and the left sheet's `high` weighed 568 KB; in the order `--order` suggested, 2.5
  times and 425 KB.
- **`levelled`** again, for another reason: the print's ground is one black ink, which the photograph shows as
  dark brown with the paper's grain in it. Setting the black point higher made it one ink and one shape.
- More grey inks (`mist`, `shade`, `ash`, `grey`, `dusk`) soften the graded shading on the skull into steps. It is
  still steps.
- The sheets keep a cap of their own, 450 KB. The lattice behind the princess comes out as dots at every level.
- An ink too small on a sheet to leave a patch at a coarse level gives an empty layer, which the renderer skips.
  An ink a sheet doesn't have at all is left out of that sheet's `laid`: the right sheet has fourteen inks.
- **Choose the source by its licence first.** The largest file of this print is a museum's photograph that the
  museum claims copyright in. This one is half the size and dedicated to the public domain by its holder, and at
  the widths a sheet is worked at, it traces as well.
