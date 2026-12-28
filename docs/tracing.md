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

The result is a JSON file of named layers, gzipped on disk (`great-wave.low.trace.json.gz`), bottom up: the paper, each ink from lightest to darkest (or in the
artwork's own order, [where it has one](#many-inks-on-a-dark-ground-lay-them-in-another-order)), then `line`,
and `spray` for a work with light flecks over its darks. Each layer also covers every later one, so no gap opens
where two fitted edges meet. A spec can pick layers (`layers`) and re-ink them (`colours`).

A layer's paths are relative SVG path data in whole units: `c` for a curve, and `h`, `v` or `l` for a segment
that is exactly a line once rounded, with a command's letter written once for a run of it.

Each artwork is traced at four **levels of detail**, a file each, which a spec chooses between with `detail`:

| Level | What it keeps | May weigh | Great Wave |
|---|---|---|---|
| `rough` | the shapes the picture is made of, and little of its line | 110 KB | 68 KB |
| `low` | enough to read as the artwork in a small panel | 130 KB | 127 KB |
| `medium` | more of the line, for a picture a panel wide | 200 KB | 200 KB |
| `high` | the finest line and the smallest marks | 280 KB | 269 KB |

A spec that gives no `detail` gets the level the picture's width on the page needs: `rough` under 100 pixels,
`low` under 250, `medium` under 500 and `high` from there (`art.shown`, in the page's own pixels: a painting's
widest sheet inside its frame and mount, or the great wave's print, times the camera's zoom and any group's
scale).

A level is a [budget](#levels-are-budgets): what its trace may weigh, as JSON before it is gzipped. A picture of a
few large shapes stays far under it: Vermeer's *Study of a Young Woman* is 22 KB at `rough` and 58 KB at `high`.

A test refuses a trace file over 300 KB (450 KB for a sheet of Kuniyoshi's triptych): a page carries the paths of
every panel that hangs one.

### The file and its version

Unpacked, a trace is one JSON object. The Great Wave's at `rough` begins:

```json
{"width": 800, "height": 538,
 "layers": [{"name": "paper", "fill": "#F8F1DE", "d": "M0 0h800v538h-800z"},
            {"name": "sky", "fill": "#F3E3C4", "d": "M0 0h800c6 56 0 116 0 173..."}]}
```

| Key | What it holds |
|---|---|
| `width`, `height` | the frame the paths are drawn in |
| `layers` | the layers, bottom up: each a `name`, the hex colour it is filled in (`fill`) and its path data (`d`), which is empty for a layer too small to draw at that level |
| `version` | which version of this shape the file is in; left out, it is 1 |

This is version 1, and every vendored trace is in it. A file that holds something version 1 can't say names a
later `version`, and a comicspec that reads only up to an earlier one refuses it by name, with the version it has
and the one it reads, where it would otherwise draw the picture wrong. A `version` that isn't a whole number from
1 is refused too.

Version 2 adds the **graded layer**, a region drawn as one shape with a linear gradient. comicspec draws one,
though `scripts/trace_art.py` writes version 1 only. It has a `grade` where the others have a `fill`:

```json
{"name": "deep-pale", "d": "M0 0h800v212c-90 4...",
 "grade": {"from": [400, 12], "to": [400, 208], "stops": [[0, "deep"], [0.4, "blue"], [1, "pale"]]}}
```

| Key | What it holds |
|---|---|
| `from`, `to` | the two ends of a linear gradient, in the frame: two different points |
| `stops` | two or more, in order: how far along the gradient (0 to 1) and the name of a layer with a `fill`, whose colour the stop takes |

A stop names a layer and holds no colour, so whatever re-inks that layer re-inks the gradient.

How a strip draws and re-inks a graded layer:

- `layers` draws it when it is named, with its stops' colours whether or not their layers are drawn.
- `colours` on a block re-inks every stop that names it; `colours` on the graded layer itself paints it flat.
- A palette style maps each stop's colour as it maps a fill. `ukiyo-e` keeps the gradient smooth. `noir`,
  `manga-bw` and `cyberpunk` draw flat tones, so they step it: each stop's tone runs flat to halfway to the next. A
  `manga-bw` screentone can't be a stop's colour, so a stop takes the grey its dots average to.

## What you need

- The repository installed as in its README (`.venv/bin/python` below is that install).
- [kento](https://github.com/tcrossland/kento), a separate program, for any trace: it rectifies the original, sorts
  its pixels into blocks, finds the line and the spray ([below](#the-pixels-sorted-by-kento)) and fits the curves
  ([below](#the-curves-fitted-by-kento)). It also scores the traces, surveys a palette (`--palette`) and measures
  a picture's kind (`--kind`). The script runs its release's `kento.wasm` under the `wasmtime` package
  (installed with the repository), and downloads it on first use, pinned by its SHA-256, into
  `~/.cache/comicspec` (or `$XDG_CACHE_HOME/comicspec`). Where the script can't download it (no network, or a
  proxy it doesn't pass), fetch the file with
  `mkdir -p ~/.cache/comicspec && gh release download v0.9.0 --repo tcrossland/kento --pattern kento.wasm --output ~/.cache/comicspec/kento-3ea1dfa4e3b6fc2f.wasm`.
  `KENTO` naming a native kento binary (0.8.0 or later: an earlier one decodes a JPEG to other pixels, so its traces
  don't match the committed ones) runs that instead, for working on kento itself. The tests that run kento
  skip without one or the other. Nothing else is needed: kento draws every picture the script writes.

## The stages

The script is a pipeline. Each stage is a function of the same name in `scripts/trace_art.py`, unless the table
names another. kento does the work of `rectify`, `quantise` and `key` in one run, from the settings the script
writes for it ([below](#the-pixels-sorted-by-kento)).

| Stage | What it does | Settings that steer it |
|---|---|---|
| `source` | Finds the original, downloaded from the artwork's `url` or given with `--source`, and refuses it unless its SHA-256 is one its entry records | `url`, `sha256` |
| `rectify` (`pixel_settings`) | Crops the part that is this artwork, pulls a photograph square, lifts haze and brings colour back | `region`, and the entry's `capture`: `corners`, `levelled`, `saturation` |
| survey (`surveyed`) | Suggests a first palette: the picture's main colours with their share of it, light to dark, and what colour score a count of inks would give | `--palette N`, `--palette LO-HI`, with `--accents` or `--focus` |
| quantise (`through_kento`) | Smooths the picture, maps it to the palette, clears the fringes between colours, and keeps an ink to boxes where it belongs | `palette`, `fills_width`, `median`, `mode`, `space`, `only` |
| key (`through_kento`) | Finds the line as the pixels darker than their neighbourhood, and the flecks as the lighter ones | `line`, `key_width`, `key_smooth`, `key_window`, `key_threshold`, `spray`, `spray_over`, `spray_threshold` |
| trace (`document`) | Hands the sorted pixels to `kento curves`, which outlines each ink's area, finds its corners, fits curves between them and writes path data | `tolerance`, `min_area`, `key_tolerance`, `key_min_area`, `spray_min_area`, `grid`, `focus_detail` |
| order (`arrange`) | Optional. Suggests an order to lay the inks in that redraws fewer edges than light to dark | `laid`, `--order` |
| budget (`at_level`, `within`) | Applies a level of detail's settings, or finds the finest trace under a size | `levels`, `budgets`, `--levels`, `--budget` |
| `check` | Traces again and says how far each committed file is from the fresh trace | `--check`, `--diffs`, `--refused` |
| score (`scores`) | Traces again and says how far each level's trace is from the rectified original | `--score` |
| bench (`benched`) | Traces and scores every artwork named, or every entry, and times each level | `--bench`, `--jobs`, `--draft`, `--set`, `--originals` |

`--check` writes nothing but `--diffs`' pictures and `--refused`'s file. For each level it prints `up to date`
when the committed file is the fresh trace, or `differs from a fresh trace`, how far apart the two are, and
`where kento's pixels give the same text`. kento gives the same bytes on every platform, so only the same text
passes. The distance is the larger of two shares, the path data whose length differs, layer by layer, and the
sub-paths whose number does; another frame or other inks has none. The Trace check workflow runs `--check` for every
artwork with a published original. It is started by hand, after a change to the tracer, an entry or a trace:
`gh workflow run trace-check.yml --ref <branch>`.

`--check --diffs DIR` also draws each level that isn't up to date into `DIR` as
`<name>.<level>.diff.png`: the committed trace, the fresh one, and the committed one faded with every pixel that
differs in red, side by side at twice the frame's size. Any changed pixel counts, an edge moved by less than a
pixel included, and the check prints the share of them. kento draws them. The workflow uploads each
artwork's pictures as `diffs-<name>` and keeps them for a week, whether its check passed or not.

A download that isn't the original stops the run before anything is traced, and the message gives the size and type
of what came: a museum's new scan is a JPEG, an error page served as a success is HTML. `--check --refused DIR` also
keeps that file in `DIR`, as `<name>.<the first sixteen characters of its SHA-256>` with an ending for its type, so
it can be compared with the original the entry names. The workflow uploads it as `refused-<name>` and keeps
it for a week. An HTTP error status stops the run with that status, and nothing is kept.

A museum's server may send the same picture in more than one file, such as with its metadata and without, and change
which it sends. An entry's `sha256` may then be a list, and any file on it is taken for the original. Add a hash only
for a file that gives the same traces and decodes to the same pixels as the one they were made from. `kento decode`
writes the pixels a trace is made from. The script's own copy of kento isn't a command, so set one up, 0.9.0 or
later, as [kento's README](https://github.com/tcrossland/kento#try-it) says. kento ignores a colour profile and an
EXIF rotation, so check that the new file has no rotation, and no profile but sRGB:

```bash
kento decode original.jpg -o original.ppm
kento decode refused.jpg -o refused.ppm
shasum -a 256 original.ppm refused.ppm   # the two hashes must be the same
rm original.ppm refused.ppm
.venv/bin/python scripts/trace_art.py great-wave --source refused.jpg --check   # once its hash is in the entry
```

The artwork's entry in `src/comicspec/art/README.md` names each file. A file whose pixels differ is another original:
replace the hash and trace the artwork again.

`--score` writes nothing either. It draws each level's fresh trace at the frame's size and compares it with the
rectified original, so a change to a setting can be judged by number as well as by eye:

```bash
.venv/bin/python scripts/trace_art.py pop-mona --source ~/Pictures/pop-mona.jpg --score
```

```text
pop-mona.rough.trace.json.gz: 69,297 bytes, colour 7.79%, structure 0.3244, accents 8.54%
pop-mona.low.trace.json.gz: 120,590 bytes, colour 7.94%, structure 0.2906, accents 15.26%
pop-mona.medium.trace.json.gz: 175,191 bytes, colour 7.87%, structure 0.2771, accents 15.33%
pop-mona.high.trace.json.gz: 237,746 bytes, colour 7.79%, structure 0.2681, accents 15.32%
```

All three numbers are 0 for the same picture and grow with distance. `colour` is the root mean square difference
of the pixels in Lab, in percent of full scale: what the palette and the smoothing cost. `structure` is
the structural dissimilarity (DSSIM): what the lost edges and patches cost. `accents` is `colour` again,
taken over the hundredth of the original's pixels with the most saturated colour and nowhere else. The bytes are
the JSON's, before it is gzipped.

An artwork with a `line` has two numbers more, each a share from 0 to 1:

```text
great-wave.rough.trace.json.gz: 69,855 bytes, colour 7.69%, structure 0.2150, accents 4.60%, line 0.230 kept, 0.092 stray
great-wave.high.trace.json.gz: 270,230 bytes, colour 4.88%, structure 0.1113, accents 3.87%, line 0.839 kept, 0.000 stray
```

`kept` is how much of the original's line the trace's line covers, and `stray` how much of the trace's line
isn't in the original. The original's line is the key block's mask as `key` took it, before any level smoothed
it; the trace's is its `line` layer drawn alone at the mask's size. A pixel of one counts as covered within 1.5
thousandths of the width of the other's, about a pixel, so a stroke drawn a pixel off is kept. That is what
`colour` and `structure` get wrong about line: they count such a stroke twice, once as missing and once as
wrong, and so score a print better with its rain left out.

Checked against the eye on 2026-12-08, on three prints at four levels. `kept` falls level by level (the Great
Wave's 0.84 at `high` to 0.23 at `rough`; `sudden-shower`'s 0.82 to 0.52). With every other stroke dropped it
roughly halves. With the line moved a pixel it moves by 0.03 at most at `high`, and by nothing on the Great Wave. A Kuniyoshi
sheet keeps 0.40 of its line at `high` and 0.04 at `rough`, where its lettering and hatching are gone.

It judges a level, and a way of tracing the same mask. It can't judge the settings that take the mask
(`key_window`, `key_threshold`, `key_smooth`, `key_width`): they decide what the trace is measured against, and
a thinner mask is easier to cover.

An artwork with a `focus` has two numbers more. `focus` is a list of boxes in the frame's units, each left,
top, right and bottom, round what matters most in the picture: a face.

```text
mona-lisa.high.trace.json.gz: 274,578 bytes, colour 2.73%, structure 0.1464, accents 2.47%, line 0.396 kept, 0.000 stray, focus colour 3.68%, structure 0.1112
```

They are `colour` and `structure` again, over the boxes alone. A face is a twentieth of a portrait, and the
whole picture's scores barely move when it goes wrong. Checked on 2026-12-08 on the four portraits that have a
box (`mona-lisa`, `young-woman`, `madame-x`, `mada-primavesi`), each round the face, as their entries were
before [they were traced finer there](#what-the-vendored-artworks-set):

| Whole `structure`, then `focus` `structure` | `rough` | `high` | `high`, the face painted over flat |
|---|---|---|---|
| `mona-lisa` | 0.1650, 0.1541 | 0.1526, 0.1462 | 0.1636, 0.2930 |
| `young-woman` | 0.1519, 0.1367 | 0.1442, 0.1262 | 0.1664, 0.2573 |
| `madame-x` | 0.0533, 0.0892 | 0.0495, 0.0765 | 0.0547, 0.2423 |
| `mada-primavesi` | 0.2671, 0.2905 | 0.2213, 0.2048 | 0.2262, 0.3858 |

With the face painted over, `focus` `structure` doubles or trebles and the whole picture's moves by a tenth at
most. Level by level it improves on all four. Go by `structure`: `focus` `colour` doesn't follow detail, since a
coarser level is a smoother picture and a smooth face is close in colour (`mona-lisa`'s is 3.71% at `rough` and
4.20% at `high`). Several boxes are put together by their areas. A box changes no trace by itself:
[`focus_detail`](#finer-in-a-box-focus_detail) traces the boxes finer.

`accents` is there because `colour` is a mean over the frame, and a mean can't see a small shape. A red disc a
hundredth of the picture, painted out, moves `colour` by a tenth of what it moves `accents`. So a palette that
spends its inks on a ground's tones and has none for a sash or a sun can score better in `colour` than one that
keeps them. On a trial on 2026-12-07, two pictures traced at 200 KB with inks from `--palette N` and from
`--palette N --accents` differed by 0.09 and 0.62 in `colour`, and by 1.5 and 2.1 in `accents`. On a third, a
sunset, the two palettes tied in `colour` and the plain survey's was better in `accents` by 1.1: inks far apart
are not always the ones a picture's brightest part needs, and this is the number that says so. Read it beside
`colour` when choosing inks or a `space`. It has limits:

- It knows saturation and nothing else. A small shape that isn't saturated (a strand of hair, a tooth, a
  signature) is in neither number: look at `--stages`.
- On a picture with almost no colour, a woodcut, its hundredth is whichever pixels the paper tints most, and
  the number says little.
- Like `colour`, it rewards a line left out: `pop-mona` scores 8.5 at `rough`, where little of its line is drawn
  over the bright inks, and 15.3 at every finer level.
- It has no bar, and `--tune` prints it without weighing it.

The original keeps its grain and its gradients, so no trace scores 0, and scores compare settings for
one artwork, not one artwork with another. Finer levels score nearer in structure; colour moves little between
levels, since they share a palette.

A picture whose surface is left out on purpose, thick paint or dots (the `impasto` kind), has a high `structure`
that barely moves: `wheat-field` is 0.375 at `rough` and 0.348 at `high`, where the Great Wave goes from 0.225 to
0.112. Most of that is the brushwork, not shapes lost. Against the original smoothed by a 5 px median the same
traces score 0.209 to 0.185. The tracer doesn't score that way, because a smoothed original ranks a print's
levels backwards and the number follows the window chosen. Judge such a picture by whether its own score moves.

`--bench` does the same for many artworks at once, so a change to the tracer itself can be judged on all of them.
It takes several names, or none for every entry, the vendored file's and those of a `--config` file:

```bash
.venv/bin/python scripts/trace_art.py --bench --originals ~/tracing/originals -o bench.csv
```

```text
great-wave: pixels sorted in 1.0 s
great-wave rough: 69,855 bytes, 19,852 gzipped, colour 7.69%, structure 0.2150, accents 4.60%, line 0.230 kept, 0.092 stray, 0.7 s
great-wave low: 127,445 bytes, 37,560 gzipped, colour 6.51%, structure 0.1608, accents 4.00%, line 0.628 kept, 0.006 stray, 0.7 s
great-wave medium: 199,886 bytes, 62,269 gzipped, colour 5.53%, structure 0.1311, accents 3.81%, line 0.767 kept, 0.000 stray, 0.8 s
great-wave high: 270,230 bytes, 81,290 gzipped, colour 4.88%, structure 0.1113, accents 3.87%, line 0.839 kept, 0.000 stray, 0.8 s
...
```

For each artwork it prints the seconds it took to sort the pixels, then a line for each level: the JSON's
bytes, the bytes gzipped, the three scores, the line's `kept` and `stray` if the artwork has a line, the two
`focus` scores if it has a `focus`, and the seconds to trace, draw and compare it. `-o` writes the table as
CSV without the seconds, so two runs on one machine write the same file and a change shows as a diff. No trace is
written. An artwork whose original can't be had, or that kento refuses or fails on, is left out and named, and
the run exits 1; with nothing benched, `-o` writes no table. A missing kento stops the run.

`--bench --budget KB` adds one row to each artwork, named `fit`: the finest trace that fits that many kilobytes,
from a quarter as coarse as the artwork's finest level to eight times, with how coarse it came out. Every picture
is then scored at one size, so a change that saves bytes and a change that adds detail move the same number:
bytes saved are spent on a finer trace, and the `fit` row's `structure` falls.

```text
great-wave high: 270,230 bytes, 81,290 gzipped, colour 4.88%, structure 0.1113, accents 3.87%, line 0.839 kept, 0.000 stray, 0.8 s
great-wave fit: 196,909 bytes, 61,543 gzipped, colour 5.59%, structure 0.1324, accents 3.81%, line 0.764 kept, 0.000 stray, 1.49 times as coarse as its finest level, 1.0 s
```

A fit comes within about 2% under the budget. It is one run of `kento curves --budget`, which tries up to nine
coarsenesses (eight times the finest level, a quarter of it, then seven halvings of the range between) and
finds each layer's loops once for all of them, so it costs about as much as one level. An artwork whose
coarsest trace is over the budget has no `fit` row and is named. One that is under it at its finest is fitted
as fine as it may go, and its bytes say how far short it fell.

`scripts/trace_art.baseline.csv` is that bench for the vendored artworks, committed: each one's four levels
and its `fit` at 200 KB. A change to the tracer is judged against it. Bench again on the same machine and diff
the two files; a change to what is traced or how goes in with the baseline it makes. kento sorts
the pixels, fits the curves and scores each trace, so [the file is the same on every
machine](#the-bench-between-runs-and-builds).

The score has been tested against thirteen mistakes this guide records under
[What each artwork taught](#what-each-artwork-taught), each traced beside its fix. It ranks the fix nearer in
about two of three, and every other comparison tried (smaller, blurred, grey, edges alone) does no better. It
is right when the mistake is a way of spending bytes, such as the order the inks are laid in, as long as the two
traces are fitted to the same size with `--budget`: a trace three times the size scores nearer for that alone.
It is blind to a small thing that matters (a rose's red, a face's line), it prefers a thin line left out to
one drawn a pixel off (the rain in `sudden-shower` costs two points of `colour`), and it rewards a mottled ground
that is nearer a photograph's noise. Use it to compare sizes and settings, and look at `--stages` before
believing it about anything drawn.

<a id="the-bench-between-runs-and-builds"></a>Two runs write the same table on any machine, so a difference between two runs comes from what was
changed. The bars `--tune` and `--levels` weigh a change against, 0.007 in `structure` and 0.2 points in
`colour`, are the smallest change worth calling better. They were set at how far two builds of ImageMagick moved
the scores when it drew and compared the traces (between 7.1.2-36 on macOS and Ubuntu 26.04's 7.1.2-18:
`structure` 0.0062 at most, `colour` 0.13 points at most), and kept when kento took the scoring over. Against
ImageMagick's scores of the same traces, kento's moved `colour` by 0.005 points at the median and 0.08 at most,
and `structure` by 0.0002 and 0.0036, both under the bars, and no artwork's levels moved. `accents` moved by up
to 0.38 points (`wheat-field`): kento picks the most saturated hundredth by chroma after a 3 × 3 median, which
takes a few different pixels.

`--jobs N` works on N artworks at once and prints them in the order named, with the same table as one at a time.
kento runs on one core, so this is what shortens a bench: all 27 artworks take about a minute at `--jobs 8` on
an eight-core laptop. The seconds printed are then
those of a busy machine: compare timings only between runs with the same `--jobs`.

### The pixels sorted by kento

kento does the `rectify`, `quantise` and `key` stages. It is a separate program that does their work with its own
integer image operations, so one original and one entry give the same bytes on every platform. kento reads the
original itself and does the rectifying: the `region`, the `corners`, `levelled` and `saturation`. The script
writes kento's settings from the entry (`pixel_settings`), runs it, and leaves each pixel's ink and the masks of
the line and the spray in a folder for `kento curves` (`through_kento`).

kento runs as `kento.wasm` in the script's own process, granted two folders: the one it works in, and the
original's, read-only. Under Wasm kento says only that it failed, so the script stops with the reason kento gave on
its stderr; an I/O error there names WASI's error number (`os error 44` for a missing file, not 2). Each command is
given `--errors json`, so kento gives that reason as a line of JSON with its kind, which the script writes back in
kento's words. A search that can't meet its budget is told from kento refusing the entry by that kind, not by
the words.

kento refuses an original that is neither JPEG nor PNG, and one over 16,384 pixels a side, 150 megapixels or 512
MiB of file. It also refuses a few rare JPEGs, saying why: chroma stored at 4:1:1 or in another uncommon layout, an
unfinished progressive file, and one that breaks the format's rules. What it sorts to (the blocks, the key, and a
photograph's `corners` pulled square) may be up to 100 megapixels. Its `mode` takes the commonest ink in a window,
and it resizes with Lanczos both ways. Sorting six artworks at once on an eight-core laptop, it takes 0.3 to 1.4 s
an artwork.

### The curves fitted by kento

The `trace` stage is `kento curves`. The script writes its settings from the entry
and the level (`curve_settings`: the sizes at a coarseness of 1 with the level's `coarseness` beside them, the
focus and the inks of the line and the spray), points it at the
folder kento's pixels were written to, and reads the trace back (`document`). The script reads those grids
itself only for `--stages`' pictures. kento writes
hex inks in capitals, and an entry from a `--config` file has its inks read in capitals too, so a lower-case
`#aabbcc` there is written as `#AABBCC`.

`--levels`, `--bench` and `--tune` sort the pixels once and call `kento curves` once for each level they trace.
A search for the finest trace under a size (`within`: `--budget`, a bench's `fit` row, a level over its budget
in `--levels`) is one call of `kento curves --budget`, which loosens those sizes try by try. On an eight-core
laptop, `--bench --budget 200 --jobs 8` over all 27 artworks took 44 s where Python's search, a trace a try,
took 64 s, and `yomei-gate`'s fit took 2.2 s where it took 7.8 s.

### Sizes are shares of the width

Two settings are in pixels: `fills_width` and `key_width`, the widths the original is worked at for its colours
and for its line. Every other size is a share of one of them, so a setting means the same picture at any width:

| Setting | Unit | Of |
|---|---|---|
| `median`, `mode`, `tolerance` | thousandths of the width | `fills_width` |
| `key_smooth`, `key_window`, `key_tolerance` | thousandths of the width | `key_width` |
| `min_area` | millionths of the width squared | `fills_width` |
| `key_min_area`, `spray_min_area` | millionths of the width squared | `key_width` |

At 1,000 pixels wide the value is the size in pixels. At the default `fills_width` of 1,200, `median = 5.83` is
a window of 7 pixels (5.83 x 1.2, to the nearest odd number, which is what a window has to be), `tolerance =
1.25` is 1.5 pixels and `min_area = 20.833` is 30 pixels (20.833 x 1.2 x 1.2). To write a size you know in
pixels, divide a length by the width in thousands and an area by that squared. A window of 0 is no smoothing.

The windows this guide speaks of in pixels are these, at the widths the kinds use:

| Window | At 1,200 | At 1,600 | At 2,400 |
|---|---|---|---|
| 1 pixel | 0.83 | 0.62 | 0.42 |
| 3 pixels | 2.5 | 1.88 | 1.25 |
| 5 pixels | 4.17 | 3.12 | 2.08 |
| 7 pixels | 5.83 | 4.38 | 2.92 |
| 9 pixels | 7.5 | 5.62 | 3.75 |

A [kind](#kinds-and-treatment)'s sizes are shares too. An entry worked at another width than its kind's gets
the same share and so a different count of pixels: `sudden-shower`, worked at 800, writes `median = 8.75` to
keep a print's 7.

`--draft F` works at F times each width (`fills_width`, `key_width`), from 0.1 to 1, and changes nothing else:
every size follows the widths, a window to the nearest odd number of pixels. The frame
stays, so a draft is drawn and scored like the full trace. It goes with `--bench`, `--score` and `--stages`; a
trace that is kept is always made at full size. At 0.5 the draft's `structure` ranks the sixteen artworks' 64
traces almost as full size does (a rank correlation of 0.994, each score within 13% of the full one).

What a draft can't do is see a small change to a small window. With one setting changed at a time on the sixteen
artworks, of the 32 changes that moved `structure` clearly at full size, the half-size draft moved it the same
way for 17, the other way for none, and didn't move at all for 15: every one of those a `median` or `mode` two
pixels wider, which halves to the same odd window (5 and 7 both become 3). A quarter-size draft missed 18 and
got one backwards. So use `--draft 0.5` for a change to the tracer's code or to the key block's settings, tune
`median` and `mode` at full size, and confirm at full size before keeping anything.

`--set SETTING=VALUE` changes one setting of every artwork for the run, for `--bench`, `--score` and `--stages`:
`--set space=Oklab`, `--set median=4.17`, and more than one if given again. It takes a number or `space`, and none
of the settings a level of detail sets or scales (`grid`, `coarseness`, the tolerances and least areas). `--set line=none` traces an
artwork without its line, to see what the line costs and what it draws. A bench with it and a bench
without are the two sides of a comparison; a trace that is kept is made from its entry.

`--tune SETTING` tries one setting of one artwork at its own value and a few either side, traces and scores
each, and says which to prefer. It takes the settings `--set` takes. A window (`median`, `mode`, `key_smooth`,
`key_window`) is stepped by odd sizes in pixels, each written as its share of the width, a number from half to
half as much again, `space` through each there is;
`--tune median=2.5,4.17,7.5` tries the values given, with the entry's own. Give `--budget KB` as well and each value's
trace is fitted to that size, so they are compared at equal bytes; without it the finest level's are compared
and their sizes differ. `--jobs N` tries N values at once.

It judges a setting of the fills (`median`, `mode`, `space`). It can't judge a setting of the line (`key_window`,
`key_threshold`, `key_smooth`, `key_width`, `spray_threshold`), and says so when asked to: both scores reward a
line that is thinner or left out, since a stroke a pixel off costs more than no stroke. The line's own score,
`kept` and `stray`, doesn't help here: those settings take the mask it is measured against. On nine prints with a
line, a `key_window` smaller than the entry's scored better in `colour` on eight (the Great Wave's 5.62 at 25, 5.23
at 13) and drew the wave's edge as a row of dots. Set the line by looking at `--stages`' `3-key.png`.

What `median` a picture wants follows its line more than its grain. Tried at windows of 1, 3, 5, 7 and 9 pixels on 24 pictures,
each fitted to 200 KB: a print with a line (`--kind`'s `line` of 0.08 or more) does best at 7 or more, because
its line is drawn by a layer of its own and smoothing the fills only clears the line's remains from them; a
woodcut at 3 and nothing else; a painting at 5, or at anything when it is a figure on a plain ground. The
kinds' medians are those. A painting worked all over has no 200 KB trace at a `median` of 1 pixel at all.

```text
$ .venv/bin/python scripts/trace_art.py young-woman --tune median --budget 60 --jobs 5
median 2.5: high 96,905 bytes, colour 2.42%, structure 0.1419, accents 3.39%; fit colour 2.52%, structure 0.1470, accents 3.49%, 4.18 times as coarse
median 4.17: high 70,483 bytes, colour 2.44%, structure 0.1436, accents 3.46%; fit colour 2.45%, structure 0.1441, accents 3.52%, 1.24 times as coarse
median 5.83: high 58,238 bytes, colour 2.45%, structure 0.1442, accents 3.53%; fit colour 2.45%, structure 0.1441, accents 3.51%, 0.97 times as coarse (as entered)
median 7.5: high 50,810 bytes, colour 2.47%, structure 0.1454, accents 3.51%; fit colour 2.46%, structure 0.1453, accents 3.59%, 0.82 times as coarse
median 9.17: high 44,721 bytes, colour 2.48%, structure 0.1464, accents 3.51%; fit colour 2.47%, structure 0.1460, accents 3.57%, 0.72 times as coarse
none of these beats median 5.83, as entered, by more than the bars (structure 0.007, colour 0.2), fitted to one size
```

Read the two halves of a line together. At `high` a lighter median scores a little better and weighs far more
(97 KB at 3 against 58 KB at 7); fitted to 60 KB it scores no better, and at 3 worse. The last line prefers a
value only when it is better than the entry's by more than [the bars](#the-bench-between-runs-and-builds)
in `structure` or in `colour`, and not worse by that much in the other. It suggests, and the entry is edited by
hand, after a look at `--stages` with `--set`. With `--draft` it says when two values round to one window, which
is the reason to tune `median` and `mode` at full size. A run takes about as long as `--stages` for each value.

`--originals DIR` keeps each downloaded original in DIR, named by the first sixteen characters of its SHA-256,
and uses the ones already there; without it an original is downloaded again on every run. A file there that
isn't the original (a download cut short) is passed over and replaced by a fresh download, and a download is
checked against its hash before it is kept. It works with every
mode. An original with no `url`, such as `pop-mona`'s, is found there too if it is kept under a name that starts
with those sixteen characters.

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

Here is what it writes for the Great Wave, scaled down to 640 pixels wide for this page; of each `4-<level>.png`,
only the trace's half is shown.

![The print as scanned: cream paper, a great blue wave over three boats, Mount Fuji small behind](img/tracing/1-rectify.jpg)

`1-rectify.png`: the original as the later stages see it. This scan was already flat and square, so `rectify`
changed only its size.

![The same picture in nine flat colours, with no outlines](img/tracing/2-quantise.png)

`2-quantise.png`: every pixel in one of the palette's nine inks. The line is gone, and the cloud is now one ink
against another, `paper` on `sky`.

![The print's outlines alone, black on white](img/tracing/3-key.png)

`3-key.png`: the line, found as the pixels darker than their neighbourhood. The stray specks in the sky are the paper's
grain, which `key_min_area` drops when the line is traced.

![Dots and short strokes of foam, black on white](img/tracing/3-spray.png)

`3-spray.png`: the flecks of foam, the pixels lighter than their neighbourhood, kept only where they lie over the
inks named in `spray_over`.

![The print redrawn in broad flat shapes with a few heavy lines](img/tracing/4-rough.png)

`4-rough.svg`: the trace at `rough`, 68 KB before it is gzipped. Its fills' curves stray up to six pixels and its
line's up to ten, and small patches are dropped.

![The print redrawn with its fine line, the foam's fingers and the lettering in the cartouche](img/tracing/4-high.png)

`4-high.svg`: the trace at `high`, 269 KB before it is gzipped.

The print is Katsushika Hokusai's *Under the Wave off Kanagawa*, c. 1830–32, from the Metropolitan Museum of
Art's [Open Access image of object 45434](https://www.metmuseum.org/art/collection/search/45434), which the Met
gives as public domain.

### Levels are budgets

A level of detail is set by what it may weigh, not by tolerances chosen by hand. The four budgets are in
kilobytes of the trace's JSON, before it is gzipped:

| Level | May weigh | Step from `high` | Grid |
|---|---|---|---|
| `rough` | 110 KB | 4.2 | 1 |
| `low` | 130 KB | 2 | 1 |
| `medium` | 200 KB | 1.4 | 2 |
| `high` | 280 KB | 1 | 2 |

An artwork's own tolerances and least areas, its [kind](#kinds-and-treatment)'s unless the entry says
otherwise, are the finest it is drawn at. A level multiplies them by its `coarseness`: the tolerances by that
number and the least areas by its square, so a level 2 times as coarse lets a curve stray twice as far and
drops patches of four times the area. `grid` is how many units of the path data go to a pixel of the frame.

`--levels` finds each level's coarseness and prints the block an entry carries, with each trace's size, and
`high`'s `structure`. It writes nothing:

```bash
.venv/bin/python scripts/trace_art.py sudden-shower --levels
```

```toml
[sudden-shower.levels]
rough = { grid = 1, coarseness = 5.55 }   # 83,376 bytes
low = { grid = 1, coarseness = 3.16 }   # 128,952 bytes
medium = { grid = 2, coarseness = 2.08 }   # 198,707 bytes
high = { grid = 2, coarseness = 1.32 }   # 276,019 bytes, structure 0.1552
```

The rules it follows:

- **`high` starts at 1**, the artwork's own sizes. Over its budget, it is coarsened until it fits.
- **Under its budget, `high` goes finer only if that shows.** The trace that fills the budget (as fine as a
  quarter of the sizes) is scored against the one at 1, and kept only if its `structure` is better by more than
  0.007, [the bar](#the-bench-between-runs-and-builds). A simple picture stays where it is:
  *Study of a Young Woman* weighs 58 KB at `high`, and tracing it finer buys nothing the score can see.
- **Each other level is its step coarser than `high`**, or coarser still if its budget needs it.
- **A level that can't fit at eight times its step stops the run**, naming the size its coarsest trace has.
  Give the entry fewer inks or more smoothing, or a budget of its own.

An entry that needs more than a budget says so in `budgets`, with its reason beside it. One does:
`takiyasha-left`, whose `high` may weigh 330 KB. It weighed 327 KB before levels had budgets, and at 280 KB its
`structure` is worse by 0.0136, twice the bar.

The levels are written into the entry, so a trace that is kept doesn't search again: finding them traces the
artwork some twenty times. An entry with no
`levels` of its own has its kind's, each at its step from `high` whatever it weighs. Run `--levels` again after
a change to the entry that moves a trace's size (its inks, its smoothing, its widths).

Found on 2026-12-08 for the sixteen artworks, against the levels set by hand before. Seven `high` traces weigh
what they did, within 3 KB. Eight are heavier, up to their budget, and two of those are better by more than the
bar: `takiyasha-right` (`structure` 0.1291 to 0.1051, 168 KB to 276 KB) and `sudden-shower` (0.1744 to 0.1552,
229 KB to 279 KB). `red-fuji` is 198 KB where it was 261 KB, at a `structure` 0.0049 worse, inside the noise.
No `high` is worse by more than the bar.

The busy pictures gave up bytes below `high`, where their hand-set levels had been heavy: *The Harvesters* is
109 KB at `rough` where it was 142 KB, and 129 KB at `low` where it was 208 KB. A `rough` budget of 80 KB was
tried first and was too tight for them. To reach it *The Harvesters* had to be 54 times as coarse as its sizes
and the Mona Lisa 15 times, far past their steps, and at that coarseness a whole layer comes out empty: the
line, and with it the Mona Lisa's mouth. At 110 KB every `rough` is at or near its step.

## Adding an artwork

1. **Check the licence.** Only a work in the public domain, by age or by its owner's dedication, may be vendored
   ([ADR 0001](design/0001-embedded-artwork-scans.md), [ADR 0003](design/0003-dedicated-artworks.md)). Read the
   licence on the source's own page, not an aggregator's. The one exception is a work in copyright traced for
   the strip that parodies it, which the maintainer decides a work at a time
   ([ADR 0005](design/0005-works-in-copyright.md)). A work out of copyright in its own country and in countries
   of life and 70 years, whose term may still run elsewhere, needs its museum's own statement that it is in the
   public domain, quoted in its README entry with the date read and the country and year of the open term
   ([ADR 0006](design/0006-works-a-museum-states-are-public-domain.md)).
2. **Get the largest original** the source offers and take its SHA-256:

    ```bash
    shasum -a 256 ~/Downloads/original.jpg
    ```

3. **Add an entry** to `scripts/artworks.toml`, a table under the artwork's name, written as
   [an entries file](#trying-a-picture-out-an-entries-file) writes one: the `url` (or `""` for a file that isn't
   published, which must then be given with `--source` each time), the `sha256` (one, or
   [a list](#the-stages) for files of the same picture), and a `frame`, the size in scene units the artwork is
   drawn at, in the original's proportions. Give it a placeholder `palette` of two inks, and a `kind`, what
   [kind](#kinds-and-treatment) of picture it is: its settings start from that kind's. `--kind` suggests which.
4. **Survey its colours** and pick a palette from them:

    ```bash
    .venv/bin/python scripts/trace_art.py my-print --source ~/Downloads/original.jpg --palette 12
    ```

   It prints each suggested ink as hex with its share of the picture. kento finds them (`kento survey`): the
   rectified picture at 400 pixels wide, smoothed by a 3 × 3 median and reduced by Wu's quantiser, which may
   split a large ground into two tones close together. Name the ones worth keeping and put them in
   `palette`, the paper first. Close colours that the print used as one ink should be one entry; an ink that
   covers little but matters (a red seal, a face) may need adding by hand, since a survey favours area.

   `--accents` with `--palette` favours area less. The plain survey returns the colours that cover the most of
   the picture, so a ground that grades takes most of them. With `--accents` the picture is reduced to 64
   colours, and kento chooses the inks from those one at a time (`kento survey --accents`): the commonest, then
   whichever is both common and far in colour from every ink chosen so far, the same on every machine. A colour
   under 0.2% of the picture is taken for a speck and left out. The share printed beside each ink is its share among the 64, so the shares no longer add up to 100%.

   Klimt's *Mäda Primavesi* shows the difference. Twelve inks surveyed plainly hold no red for the roses, which
   are under one per cent of the picture, and score 4.21. With `--accents` the twelve include a rose red
   (`#D96368`, 0.5%) and two blues, and score 3.90. Over the sixteen artworks and 22 test pictures, at each
   entry's own count of inks, `--accents` scored better by more than 0.05 on 25, worse on 6 and the same on 7
   (the mean from 3.67 to 3.55). It was worse on a picture of few inks (the three of Dürer's *Rhinoceros*, 3.63
   to 3.93) and on two crowded with small strokes. Look at the picture mapped to either palette (`--stages`,
   `2-quantise.png`) before keeping it: `colour` is a mean over the frame, and can prefer a palette with no ink
   for a shape a person would name first.

   How many inks to ask for is read off a curve. With a range, `--palette 4-16`, it lists no inks and prints the
   `colour` the picture would score mapped to each count of surveyed inks, and the change from the count before:

    ```text
    4 inks: colour 5.67%
    5 inks: colour 5.65%, -0.02
    6 inks: colour 5.47%, -0.18
    ...
    10 inks: colour 5.20%, -0.06
    11 inks: colour 5.18%, -0.01
    ...
    the entry's 9 inks: colour 5.39%
    ```

   That is the Great Wave: past ten inks another buys nothing. The last line scores the entry's own palette the
   same way, and a single count prints both lines after its inks. The score is of the smoothed picture mapped to
   the inks at the survey's width, with no line and no curves, so it compares palettes of one picture and takes
   seconds; it isn't what `--score` will say of the trace. Tried on four artworks at five sizes each, it ranked
   the palettes as their traces' `colour` did but for one pair, where sixteen inks scored better mapped and
   worse traced than twelve: each extra ink makes small patches, and a level drops them.
5. **Look at each stage** with `--stages`, and adjust. The usual order: `2-quantise.png` until the inks sit where
   the artwork has them, `3-key.png` until the line is the artwork's line and not its paper grain, then the
   levels. `--tune SETTING` scores a setting's values either side of the entry's, where the pictures alone
   don't settle it.
6. **Find the four levels** with `--levels`. It prints the entry's `[name.levels]` table: put it in place of
   the one the entry has, since a second table of the same name is refused. Each level is how coarse the trace
   must be to weigh what [its level may](#levels-are-budgets). Run it again after any change to the entry that
   moves a trace's size:

    ```bash
    .venv/bin/python scripts/trace_art.py my-print --source ~/Downloads/original.jpg --levels
    ```

7. **Write the files**, then add a README entry in `src/comicspec/art/` naming the work, the source, the file and
   its hash, the licence as the source states it, and the files the script reported:

    ```bash
    .venv/bin/python scripts/trace_art.py my-print --source ~/Downloads/original.jpg
    ```

8. **Write the baseline again**, the bench of every vendored artwork, with the originals kept in a folder
   of your own (an unpublished one under its hash's first sixteen characters):

    ```bash
    .venv/bin/python scripts/trace_art.py --bench --budget 200 --jobs 8 --originals ~/tracing/originals -o scripts/trace_art.baseline.csv
    ```

9. **Run the tests** (`.venv/bin/pytest -q`). They check that every trace has its README entry, parses, stays in
   its frame and under budget, that each level is less path data than the next, and that the baseline has each
   artwork's levels at the committed files' sizes.

`painting` hangs any trace by name (`work: my-print`) without further code.

### Trying a picture out: an entries file

A picture can be tried without a vendored entry. `--config FILE` reads more entries from a TOML file, a table
for each artwork under its name, as `scripts/artworks.toml` holds the vendored ones:

```toml
[my-print]
path = "originals/my-print.jpg"   # read from the folder this file is in; or `url`, to download it
sha256 = "9f2c..."
frame = [800, 560]
kind = "print"                    # what the original is, where its settings start; measured if left out
line = "#26324A"

[my-print.palette]                # the inks, the paper first
paper = "#F8F1DE"
sky = "#F3E3C4"
deep = "#284462"

[my-print.levels.high]            # a table for each level, as `--levels` finds them; with none, the kind's steps
grid = 2
coarseness = 1.3

[my-print.budgets]                # only where a level needs more than every artwork gets, in kilobytes
high = 330

[my-print.capture]                # what the photograph did, undone first: see below
levelled = [14, 90]
saturation = 135
```

An ink's name is 1 to 64 letters, digits, `-` or `_`, and not `line` or `spray`.

```bash
.venv/bin/python scripts/trace_art.py my-print --config ~/tracing/entries.toml --stages out/stages/my-print
```

A table takes the settings a vendored entry takes, under the same names. `only` is a table of ink names,
each a list of boxes. `focus` is a list of boxes, `focus = [[140, 75, 240, 220]]`, each inside the frame, and
`focus_detail` a number from 1 to 16. The **capture** is a table of its own, `[my-print.capture]`, as it is a record of its own
in the script (`Capture`): `corners`, a list of four points, `levelled` and `saturation`. It holds
what a scan or a photograph did to the picture, which is undone before anything is measured or traced and has
nothing to do with what kind of picture it is; one of them written outside that table is refused. A key it
doesn't know, a number that is `nan`, `inf`
or `true`, a size in pixels that isn't whole (`frame`, `region`, the two widths), a `sha256` that isn't
64 characters of `0-9` and `a-f` or a list of different ones, or an ink that isn't `#RRGGBB` is refused with the file,
the artwork and the key. An entry from a
file isn't vendored: `--stages`, `--score`, `--kind`, `--palette`, `--order`, `--bench` and `--budget` with `-o`
work on it,
and the tracer refuses to write its traces or to `--check` it. Move it into `scripts/artworks.toml` when it is
ready and in the public domain.

### Another set of artworks: `--artworks` and `--into`

The vendored entries are `scripts/artworks.toml`, and their traces are written to and checked in
`src/comicspec/art/`. `--artworks FILE` names another entries file to take their place, and `--into DIR` another
folder for their traces, which must be there already. Nothing else changes: `--config` still adds entries to try
out, whose names may not be the vendored file's, and the script holds no artwork of its own.

Give the two together. `--artworks` alone writes that file's traces into `src/comicspec/art/`, over any
vendored trace of the same name.

```bash
.venv/bin/python scripts/trace_art.py my-print --artworks ~/tracing/artworks.toml --into ~/tracing/traces --check
```

## Which settings suit which picture

`space` is the colour space a pixel's nearest ink is found in. `sRGB`, the default, measures by the picture's own
numbers. `Oklab` measures nearer to how different two colours look, so a tone between two inks goes to the one it
resembles. On the bench of twenty-five pictures, traced with `--set space=Oklab` on 2026-12-07, it suited
paintings and not prints: `colour` fell by more than the 0.2 that separates two builds on five paintings
(`young-woman` and `grande-jatte-study` among the vendored ones), no painting got worse by as much, and all three
sheets of Kuniyoshi's triptych got worse, the centre one beyond that bar in both scores. Its inks were picked for flat blocks, and
in Oklab the bone's shading goes to straw and a lilac robe to grey. So the `painting` and `impasto`
[kinds](#kinds-and-treatment) map in Oklab and a print stays in sRGB. Look before keeping it, since the
score is a mean over the picture: `grande-jatte-study` is traced in Oklab, and `young-woman` is not, because a
strand of her hair went to the silk's grey while her `colour` improved.

| Picture | What helps |
|---|---|
| A print in flat colours | The defaults. One palette entry per ink. `only` boxes for an ink the scan shows where the print has none (a stain read as a colour). |
| A painting | No real blocks: choose eight to twelve tones, and expect a posterised reading. Set `key_smooth` so cracked varnish isn't traced as line, and lower `key_threshold`, since a painted edge is softer than a printed one. |
| A painting in thick paint or in dots | Raise `levelled` and `saturation` before surveying: the smoothing that clears ridges and dots averages neighbouring colours towards grey, and the palette is picked from what is left. Leave `line` out, or the ridges' shadows become it. |
| A print with graded colour | An ink for each end of the grade, and a narrow `key_window` so the light side of a hard edge isn't read as line. |
| Thin line over colour (rain, hatching on a tint) | Let the key block carry it: `key_width` at the scan's own width and a narrow `key_window`. As fills, strokes two pixels wide are smoothed away. |
| Pattern, or small bright marks | Add their inks by hand: a survey favours area and won't offer a flower's red. Expect to loosen the levels, since every mark is a patch. |
| Line alone (a woodcut, an engraving) | Three inks and no `line`: the paper, the ink, and a grey between them for hatching too close to draw. A `median` of 3 pixels and a `mode` of 1, so thin strokes survive. |
| A photograph of a framed print | `corners` to pull it square, `levelled` to lift the haze glass lays over the blacks, `saturation` to bring the colour back. Work at the photograph's own width (`fills_width`, `key_width`): enlarging adds nothing. Reflections are traced with the picture. |
| One sheet of several | `region`, a box in the original's pixels, so the sheets share one file and one hash. |

A single trace of a large, busy work can't hold its fine marks in 300 KB. Split it by `region` before raising the
budget.

### Kinds and treatment

An entry says two things apart: what the original is, its **kind**, and how its trace is to look, its
**treatment**. A kind is a named set of settings that suited the artworks of that kind traced so far. An entry
written with `kind = "woodcut"` starts from them and writes only the settings it differs by. This is the
tracer's own `kind`, not a strip's `style`.

| Kind | For | What it sets | Entries of that kind |
|---|---|---|---|
| `print` | A print in flat colours with a key line | The defaults | `great-wave`, `sudden-shower` |
| `painting` | A painting: tones and soft edges | `space` (Oklab), `fills_width`, `median`, `mode`, the `key_*` settings with `key_smooth`, and a looser line at its finest | `dance-class`, `madame-x` |
| `impasto` | Thick paint or dots | `space` (Oklab), `fills_width`, heavier `median` and `mode`, and looser fills at their finest | `wheat-field` |
| `woodcut` | Line alone | `fills_width`, light `median` and `mode`, and its own finest tolerance and least area | `rhinoceros` |

A kind sets no inks and no `line`: the palette is the picture's own (`--palette` suggests one), and `impasto` and
`woodcut` are meant without a line. It doesn't set `region` or anything in the entry's `capture` (`levelled`,
`saturation`, `corners`) either: those depend on the photograph, and no kind can reach them.

Settings are laid in one order: the defaults, the kind's, the treatment's, then the entry's own. All sixteen
artworks are written this way, each under the kind that leaves it the fewest differences, and their traces are
the same bytes as before. An entry that says `space = "sRGB"` under a kind that maps in Oklab was traced before the
kind was, and keeps its trace until it is traced again.

With no treatment an artwork is traced as its kind. The one treatment there is traces it **as another kind**
would be traced: `treatment = "woodcut"` in an entry, or `--as woodcut`
for one run. That kind's settings go over the artwork's own kind's, and the entry's own still go over both. A
kind meant without a line (`woodcut`, `impasto`) takes the entry's `line` away as a treatment: the line's
colour says what the original has, and the treatment says what is drawn.

```bash
.venv/bin/python scripts/trace_art.py madame-x --as woodcut --stages /tmp/as-woodcut
```

Tried on Sargent's *Madame X* on 2026-12-07, and no trace of it kept. As a woodcut the picture is smoothed
little, at 1,600 pixels wide, with no line drawn over it. Her profile holds from tone alone, where the painting's
entry draws it with the line. The wall, one brown in the painting's own trace, breaks into rust specks, and the
table's legs into ragged patches: the light smoothing keeps brushwork the heavier one clears. At `high` it
weighs 219 KB against 94 KB, and scores `colour` 1.66 against 1.81, `structure` 0.0484 against 0.0495 (inside
the noise) and `accents` 2.61 against 4.41. The better `colour` is the line left out, which
the score rewards, so the eye decides here and not the score.

`--kind KIND` changes what the artwork is taken to be for a run, where `--as KIND` changes how it is drawn: a
`line` stays under `--kind woodcut` and goes under `--as woodcut`. Both go with `--bench`, `--score`, `--stages`
and `--tune`, and `--set` goes over both. A trace that is kept is made from its entry.
`--score` compares two settings within a kind; a treatment departs from the original on purpose, and may score
further from it.

`--kind` alone, after the artwork's name, measures the original and suggests one. It traces nothing and changes
nothing: write the kind into the entry yourself.

An entry that names no kind is measured the same way by any run that keeps nothing (`--bench`, `--score`,
`--stages`, `--tune`, `--palette`, `--order`), traced as the kind suggested, and the run says so:

```text
my-print names no kind: traced as a print, which its measures suggest
```

Its own settings still go over that kind's, and `--kind KIND` goes over the measures. A trace that is kept
(a plain run, `--check`, `--budget` with `-o`) is refused until the entry names its kind, so the same entry
always gives the same trace.

```bash
.venv/bin/python scripts/trace_art.py my-print --source ~/Downloads/original.jpg --kind
```

```text
colour 0.129, line 0.090, edge 0.129, texture 0.008, spread 0.555
kind: print
```

kento takes the measures (`kento measure`) at 600 pixels wide, after `region` and `corners` and before
`levelled` and `saturation`, each from 0 to 1:

| Measure | What it is | What it tells |
|---|---|---|
| `colour` | The middle pixel's chroma | A woodcut has next to none |
| `line` | The share of pixels darker than their neighbourhood | A key block's line, or a woodcut's strokes |
| `edge` | The gradient one pixel in ten exceeds | Flat inks meeting at hard edges |
| `texture` | The middle pixel's gradient | Paint in ridges or dots all over |
| `spread` | The steepest tenth of pixels' share of all gradient | Low where texture is everywhere; near 1 for a clean, flat picture |

The rules, in order: `woodcut` for `colour` under 0.05 with `line` over 0.15; `print` for `line` of 0.075 or more,
`edge` of 0.072 or more, or `spread` of 0.75 or more; `impasto` for `texture` of 0.012 or more with `spread` under 0.35;
otherwise `painting`.

The thresholds were set by hand on 2026-12-07 from the sixteen artworks traced so far. They give each of the
sixteen the kind its settings were written for, which shows the rules fit those pictures and not that they
hold for others. Six of the sixteen have a measure within 15% of a threshold, and `--kind` marks such a
suggestion `a close call`. A hazy photograph measures flatter than the picture it shows (`pop-mona`, a print, is
one of the six), and a painting crowded with small figures measures near a print (`harvesters`). The measures
were ImageMagick's then. When kento took them over (kento 0.2.0, 2026-12-17), `edge`'s threshold moved from
0.075 to 0.072, where kento measures `pop-mona`'s edge just under 0.075; with that, each of the 27 artworks is
suggested the kind its entry names, with the same seven close calls.

They were then checked, on the same day, on 22 test pictures they weren't set from. Each was traced under all
four kinds at half size (`--draft 0.5`) and fitted to 200 KB, and the suggested kind's `structure` was within
the noise (0.007) of the best kind's on 20 of them. Traced again at full size, one of the other two scored best
under its suggested kind and the other came within the noise. No threshold was moved. Three things the check
showed:

- A kind names settings, not a medium. Six of the 22 were suggested `print`, all of them oil paintings or a
  fresco, hard-edged or dense with detail, and `print` scored best or within the noise on each.
- On most pictures the kinds differ by less than the noise at equal bytes, so a wrong suggestion costs little.
- `woodcut`, which draws no line of its own, gave a smooth painting a `colour` score up to 1.1 better than
  `painting` did at the same size. Try a painting without its `line` (`--set line=none`) before settling its entry.
- That gain is the line's, not the smoothing's. Nine smooth paintings were traced with and without their `line`
  on 2026-12-07, each fitted to 200 KB: without it `colour` was better on all nine, by 0.04 to 1.24, `structure`
  was never worse beyond the noise, and the files were smaller. A lighter or heavier `median` on top changed
  little. On a painting the line is mostly specks along soft edges. Give an entry a `line` only when
  `3-key.png` shows it drawing things the fills lose (a cane, a window's bars, the pattern of a dress), and
  judge that by eye: the `line` measure doesn't tell the two cases apart.

### Many inks on a dark ground: lay them in another order

Because each layer covers every later one, an edge between two inks is drawn once for every place between them in
the laying order. Light to dark, an edge between paper and black is drawn in every layer. With a few inks that
costs little. With sixteen, on a print where pale bone meets a black ground everywhere, each edge was drawn 3.5
times on average.

`--order` counts the edges each pair of inks shares and suggests an order that keeps neighbours close:

```bash
.venv/bin/python scripts/trace_art.py takiyasha-left --order
```

It prints a `laid = [...]` line for the artwork's entry, and how many times an edge is drawn before and
after. Put the line with the entry's other keys, above its first sub-table such as `[name.palette]`: below one,
TOML reads it as a key of that table, and the entry is refused. The first ink named becomes the bottom layer, a plain rectangle. The picture is the same; the layers are no
longer in order of darkness, so a spec that picks `layers` gets each named ink together with every ink laid after
it.

### Finer in a box: `focus_detail`

A trace has one tolerance and one least area for the whole picture, so a face gets the same coarse patches as
the wall behind it, and on a portrait the face is the first thing to read wrong as a level gets coarser.
`focus_detail` traces an entry's [`focus`](#the-stages) boxes that many times finer than the rest, at every
level: 1, the default, is no finer, and 16 is the most.

- An edge is fitted that many times closer where it runs through a box. An edge is fitted in runs from one
  corner to the next, and a run with a point in a box is fitted closer along its whole length.
- A block's patch or hole with a point in a box is kept from an area that many times smaller each way: at 2, a
  quarter of the least area.
- The line and the spray are fitted closer too, and keep a patch the level would drop, but none smaller than
  the artwork's finest trace keeps (its least area at a coarseness of 1). Under that they are specks, and a
  forehead shows them first: with no such floor, 3 brought a dozen out on `mona-lisa`'s at 200 KB. Above it
  they are the strokes of an eye or a mouth, which a coarse level drops with the rest of the line.

It is relative, so "twice as fine as the level" means the same at `rough` and at `high`, and under `--budget`
the fit coarsens the whole picture until it weighs what it may, the boxes still that much finer than the rest.
The bytes a face takes are paid for a little everywhere else.

Tried on 2026-12-08 on the four portraits that have a `focus`, before any entry set it, each fitted to a size
(`--budget`). The numbers
are `focus` `structure`, lower the nearer; the whole picture's moved by 0.0012 at the most.

| Fitted to | `focus_detail` 1 | 2 | 3 |
|---|---|---|---|
| `mada-primavesi`, 110 KB | 0.2779 | 0.2331 | 0.2142 |
| `mada-primavesi`, 200 KB | 0.2243 | 0.1999 | 0.1955 |
| `mona-lisa`, 110 KB | 0.1574 | 0.1497 | 0.1490 |
| `mona-lisa`, 200 KB | 0.1464 | 0.1447 | 0.1435 |
| `madame-x`, 110 KB | 0.0759 | 0.0736 | 0.0735 |
| `madame-x`, 200 KB | 0.0737 | 0.0740 | 0.0743 |
| `young-woman`, 110 KB | 0.1252 | 0.1254 | 0.1254 |
| `young-woman`, 200 KB | 0.1252 | 0.1251 | 0.1251 |

It helps a picture that is traced coarser than its pixels. `mada-primavesi` at 110 KB has no eyes or mouth at
1; at 2 it has both, and at 3 a nose and lips. `mona-lisa` at 110 KB gains the dark strokes of its eyes, nostril
and mouth at 2. It does nothing for one already traced as fine as its pixels allow:
`young-woman` at 200 KB is a quarter as coarse as its `high` with or without it, and what its face lacks is in
how the picture was mapped to inks (`median`, `mode`, the palette), which no tolerance reaches. Compare a
portrait's fitted size with its `high` before setting it: if `--bench --budget 200` says the fit is finer than
`high`, `focus_detail` has nothing to give.

A portrait already at its pixels wants [more inks](#more-inks-for-a-focus-palette-n-focus), not a finer
trace.

Try it for a run with `--set focus_detail=2`, read the `focus` scores from
`--score` or `--bench`, and look at the face in `--stages`: the score can't see a speck. After setting it in an
entry, find the levels again with `--levels`, since each level then weighs more.

### More inks for a focus: `--palette N --focus`

A palette is chosen over the whole picture, where a face is a twentieth, so a face can be left with two or
three inks and its modelling inside one of them. `--palette N --focus` surveys the entry's `focus` boxes alone
and suggests N more inks: of the colours there, the ones kento chooses as furthest from every ink the entry has
(`kento survey --more`), a colour's share of the boxes counting as `--accents` counts it.

```bash
.venv/bin/python scripts/trace_art.py young-woman --palette 3 --focus
```

Run on `young-woman` when its entry had eleven inks, it said:

```text
#040402    4.0% of the focus
#745B48    3.3% of the focus
#43352A    2.1% of the focus
with 3 more inks: colour 1.98%, focus colour 2.22%
the entry's 11 inks: colour 2.42%, focus colour 2.75%
```

The inks come in the order chosen, the one the palette is shortest of first, each with its share of the boxes.
The two lines under them are the picture mapped to the palette with and without them, nothing traced:
`colour` over the whole picture, as `--palette` gives it, and over the boxes. It writes nothing. To keep an
ink, add it to the entry's `palette` under a name of your own, and find the levels again with `--levels`.

Add the inks to the palette and leave them free. An ink kept to the focus with `only` cuts the box's outline
into the picture: on `young-woman` a dark rectangle round the head, where the same colours outside the box fall
back to the old inks. Free, the same inks left no edge and the whole picture scored better too.

Tried on 2026-12-08, before any entry took such inks, each portrait fitted to 200 KB with the inks suggested
added. The numbers are `focus`
`structure`, then the whole picture's:

| Fitted to 200 KB | As entered | 3 more inks | 6 more inks |
|---|---|---|---|
| `young-woman` | 0.1252, 0.1434 | 0.0939, 0.1039 | 0.0856, 0.0975 |
| `madame-x` | 0.0737, 0.0490 | 0.0601, 0.0431 | 0.0599, 0.0415 |
| `mona-lisa` | 0.1464, 0.1535 | 0.1241, 0.1515 | 0.1231, 0.1573 |
| `mada-primavesi` | 0.2243, 0.2319 | 0.2380, 0.2407 | 0.2639, 0.2538 |

More inks are more edges, and a size pays for them by tracing everything coarser. So they help a picture that
has bytes to spare and hurt one that hasn't: `young-woman`, traced finer than its `high` at 200 KB, gains the
modelling of its face; `mada-primavesi`, with fourteen inks and already coarser than its `high` there, gets worse
with every ink, and is the one [`focus_detail`](#finer-in-a-box-focus_detail) helps. `mona-lisa` is between:
three inks help the face at no cost to the picture, and six make the fit four times as coarse and lose the
dark strokes of the eyes. Ask for few, and compare the fitted trace (`--bench --budget 200`) before keeping
them.

### What the vendored artworks set

The four portraits were traced again on 2026-12-08 with what the two trials found. The numbers are `focus`
`structure` at each portrait's own `rough` and `high`, before and after, from
`scripts/trace_art.baseline.csv`:

| Entry | Inks from its focus | `focus_detail` | `rough` | `high` |
|---|---|---|---|---|
| `mona-lisa` | `gold`, `amber`, `sienna` | 3 | 0.1541 to 0.1286 | 0.1462 to 0.1186 |
| `young-woman` | `hazel`, `bark`, `black` | 2 | 0.1367 to 0.1004 | 0.1262 to 0.0938 |
| `madame-x` | `pearl`, `russet`, `hair` | 3 | 0.0892 to 0.0659 | 0.0765 to 0.0590 |
| `mada-primavesi` | none | 3 | 0.2905 to 0.2268 | 0.2048 to 0.1907 |

- `young-woman` and `madame-x` had bytes to spare at every level and keep their levels. They weigh more, 111 KB
  and 146 KB at `high` from 58 KB and 94 KB, and the whole picture scores better too (`young-woman`'s
  `structure` at `high` is 0.1054 from 0.1442). On `young-woman` 3 scored as 2 does and weighed a sixth more.
- `mona-lisa` had none to spare at `rough`, so its levels were found again and are coarser: 7.68 times at
  `rough` from 4.2. The whole picture's `structure` is within 0.001 at `rough` and `low` and better above. The
  cost is in the line outside the face: `kept` at `low` is 0.140 from 0.215, and the strokes between the fingers
  and along the neckline are gone there.
- `mada-primavesi` takes no inks: three more made its face and the whole picture worse at 200 KB, and at its own
  levels turned her hair grey-brown. Its levels are a little coarser (1.98 times at `high` from 1.86), and the
  whole picture's `structure` moved by 0.001 at the most.

Four more have a box that isn't a portrait's face, and no inks from it. Each went over at its levels, so they
were found again, and the rest of the picture pays:

| Entry | `focus` | `focus_detail` | `rough` | `high` | Whole picture at `high` |
|---|---|---|---|---|---|
| `takiyasha-left` | the witch | 3 | 0.3194 to 0.2585 | 0.2253 to 0.1754 | 0.2340 to 0.2417 |
| `takiyasha-centre` | the two warriors' heads | 2 | 0.2877 to 0.2654 | 0.2055 to 0.1799 | 0.1712 to 0.1748 |
| `rhinoceros` | the head | 3 | 0.2386 to 0.1956 | 0.1575 to 0.1068 | 0.1739 to 0.1864 |
| `harvesters` | the meal under the tree | 3 | 0.3346 to 0.2919 | 0.2370 to 0.2164 | 0.2226 to 0.2260 |

- The witch and Mitsukuni have eyes and a mouth at `medium`, where they had none.
- `takiyasha-centre` is at 2: at 3 its `rough` was 12.48 times as coarse, from 9.2, and the skull lost its teeth
  to pay for two heads a tenth its size. At 2 it keeps them.
- `rhinoceros` gives up the most elsewhere: the hide's scales are plainer at `high`, and the head has its eye
  and its hatching.
- `harvesters` is 17.06 times as coarse at `rough`, from 11.01. The meal's figures separate there, and the
  branch against the sky, which was line, is gone (`kept` 0.025 from 0.067).

Tried and left as they are: `great-wave` (a box round the boats cost the whole picture 0.016 of `structure` at
200 KB), `sudden-shower` (no different to the eye), `pop-mona` and `dance-class` (specks, no clearer).
`pop-mona` gained from three inks from its face (`focus` `structure` 0.2179 to 0.1960 at 200 KB, the whole
picture's 0.2711 to 0.2365) and doesn't have them yet.

## What the tracer can't do yet

- **Graded tone** is bands, one per ink: a sky, a cheek or a slope.
- **Thin line** that bends or joins (calligraphy, a lattice, hatching that curves) is traced as a filled
  outline, two edges for every stroke, so it is the first thing lost as detail falls. No stroke is
  drawn along its middle.
- **Photographs of people**: a dark photograph's noise traces as mottled skin, and nothing tells the tracer that a
  face deserves smaller patches than the wall behind it.
- **Any image at render time**: the artworks are entries in `scripts/artworks.toml` and the traces live in the
  package.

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
so the palette is thirteen of its tones and the result reads as a screen print of it.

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
- **`median`** is 7 pixels, as a lined print's should be: the line is a layer of its own, so smoothing the fills harder
  only clears what it left in them. Against 5 the sheets look the same and are 12 to 18% lighter.
- The sheets keep a cap of their own, 450 KB. The lattice behind the princess comes out as dots at every level.
- An ink too small on a sheet to leave a patch at a coarse level gives an empty layer, which the renderer skips.
  An ink a sheet doesn't have at all is left out of that sheet's `laid`: the right sheet has fourteen inks.
- **Choose the source by its licence first.** The largest file of this print is a museum's photograph that the
  museum claims copyright in. This one is half the size and dedicated to the public domain by its holder, and at
  the widths a sheet is worked at, it traces as well.

### Red Fuji (`red-fuji`)

Hokusai's *South Wind, Clear Sky*, from the Met's 3,865 px scan: the great wave's sister print, with the same flat
blocks and two colours printed graded (*bokashi*), the sky from deep blue down to pale and the slope from brown
to red.

- **A graded block is bands.** The slope is three inks (`peak`, `red`, `rose`) and the sky three more. The steps
  show, and where the grade is slow their edges wander.
- **A narrow `key_window`.** At the default 25 px, the sky under every cloud was darker than a neighbourhood that
  was mostly cloud, and each cloud got a shadow of line. At 11 px, with a higher `key_threshold`, the line is the
  mountain's outline, the cartouche and the trees.
- The trees on the lower slope are hundreds of marks a few pixels across. `high` keeps the nearer ones, and
  `rough` has none.

### Study of a Young Woman (`young-woman`)

Vermeer's painting, from the Met's 3,454 px photograph: a lit face and a silk wrap on a ground that is nearly
black.

- **A dark ground should be one ink.** With two near-black inks in the palette, the photograph's noise decided
  which a pixel went to and the ground came out mottled. One ink made it one shape, and half the picture then
  costs nothing: the whole trace is 111 KB at `high`.
- **Tone needs inks where the eye looks.** A shadow ink too grey for skin read as dirt on her cheek, so the
  face's shadows have browns of their own (`clay`, `tan`), and three darker ones that `--palette 3 --focus` found
  (`hazel`, `bark`, `black`).
- The line's threshold is higher than the Mona Lisa's. At 6 it drew her mouth as one long stroke.
- **`median`** is 7 pixels, not the `painting` kind's 5. Side by side the two read the same at every level, and 7 is
  17 to 28% lighter: large plain shapes lose nothing to more smoothing.

### Wheat Field with Cypresses (`wheat-field`)

Van Gogh's painting, from the Met's 4,000 px photograph. The paint stands off the canvas, so the photograph shows
every stroke with a lit edge and a shadow.

- **Lift the colour before mapping it.** The median that clears the ridges also averages a white stroke with the
  blue beside it. Surveyed as it was, the picture's largest ink was a grey-green and the clouds were lost.
  `levelled` and `saturation`, first written for a print behind glass, put the colours back apart before the
  palette is picked, so the inks are brighter than the photograph.
- **No line.** The darkest thin marks in the picture are the shadows of ridges, and as a line layer they covered
  the sky in dashes.
- Brushwork survives as the shape of the patches: the sky's swirls and the cypress's flames are there, and the
  wheat is specks. Fourteen inks and small patches are dear, so its kind's finest sizes are looser than a print's.

### Study for La Grande Jatte (`grande-jatte-study`)

Seurat's last study for the painting, from the Met's 1,959 px photograph, the lowest-resolution original here.

- **Dots can't be traced at this size.** A dot is three or four pixels at the width worked at, and there are
  hundreds of thousands. Each ink is what an area's dots mix to at a distance, which is what the painting was
  made to do; the surface is gone.
- The mix is mud unless the colour is lifted hard first (`saturation: 160`): neighbouring dots are near
  complements, and their average is grey.
- Patches stay ragged where two mixes meet, so this is the dearest trace by area: fifteen inks, and `high` only
  fits with patches under 80 px dropped.
- Seurat's painted border is cropped away with `region`. It is all dots.
- **`space: Oklab`**: a mix of two dots is a colour between two inks, and in Oklab it goes to the one it looks
  like. `colour` at `high` went from 5.48 to 5.26 and the file from 265 KB to 229 KB.

### The Rhinoceros (`rhinoceros`)

Dürer's woodcut, from the Met's 3,811 px scan, without the letterpress above the animal. It has one ink.

- **The key block alone was the worst reading.** Found by local contrast, as the other prints' line is, the
  hatching broke into fragments and the file was 570 KB.
- **Smooth a little and close hatching becomes a tone.** Mapped to three inks after a 3 px median, the lines
  that stand apart stay `ink` and the hatched flanks and belly average to a grey, `tone`. It reads as the woodcut
  with a wash, at half the bytes. Draw `layers: [paper, ink]` for the line without it.
- Every stroke is still an outline with two edges. At `rough` the scales and the text are blots.

### Madame X (`madame-x`)

Sargent's portrait, from the Met's 2,336 px photograph: a black dress and pale skin on a brown wall.

- **A picture of a few large shapes is cheap.** 146 KB at `high`, at the `painting` kind's own sizes. The
  likeness is in the silhouette's edge, which a trace keeps at any level.
- **A graded wall is better as one ink.** With two browns, the boundary between them wandered across the wall in
  blotches that the painting doesn't have. One ink loses the grade and keeps the wall quiet.
- The red of her hair and ear is too small an area to earn an ink from a survey of the picture. A survey of the
  face alone (`--palette 3 --focus`) found it: `russet`.

### Sudden Shower over Shin-Ōhashi Bridge (`sudden-shower`)

Hiroshige's print, from the Met's 1,335 px scan: flat blocks under hundreds of fine dark strokes of rain.

- **The rain is line, so the key block carries it.** Mapped to inks, a stroke two or three pixels wide is gone
  after the smoothing. Found by local contrast at the scan's own width (`key_width: 1184`), with a narrow window,
  the strokes come out whole. `layers` can leave the rain off: without `line` it is the print in dry weather,
  and without its outlines.
- The scan is small, so the fills are worked at 800 px. Enlarging it would add edges and no detail.

### The Harvesters (`harvesters`)

Bruegel's panel, from the Met's 3,811 px photograph: a wide landscape with many small figures.

- **Small figures cost what Kuniyoshi's did.** A reaper is a few dozen pixels tall at the width worked at. The
  group under the tree survives as shapes in white and brown; no face does, at any level.
- It is the coarsest trace here: `high` is 2.66 times as coarse as a painting's sizes, drops patches under 213
  pixels outside the meal under the tree and still fills its 280 KB. The next step would
  be `region`, a trace of the picnic alone.
- The line layer does most of the drawing of the tree: its leaves are darker than the sky behind them, and
  smaller than a patch.

### Mäda Primavesi (`mada-primavesi`)

Klimt's portrait, from the Met's 2,876 px photograph: a girl in white on a violet wall and a carpet of flowers.

- **A survey doesn't find the pattern's inks.** The roses' red is under one per cent of the picture, so a first
  palette from `--palette` drew them in mauve, and the leaves in a grey teal. `rose` and `green` were added by
  hand. `--palette 12 --accents`, added since, finds a rose red.
- **A pale face needs the line.** Her skin, her dress and the highlights are a step apart, and as fills her
  features vanished. The line layer draws the eyes, the mouth and the hands.
- The wall's brushwork is three violets in ragged patches, which is where the bytes go. A `median` of 7 pixels and
  a `mode` of 5 calm it, and its `high` is 1.98 times as coarse as a painting's sizes.

### The Dance Class (`dance-class`)

Degas's painting, from the Met's 3,710 px photograph: white tutus in a grey-green room.

- **White on pale needs two inks a step apart.** With one, the tutus merged with the floor's highlights. `white`
  and `tulle` keep the skirts' shape, and the line separates the dancers at the back.
- The room's greens and browns are close in tone, so the photograph's levels and saturation are raised before
  mapping, as for the Van Gogh.
- The crowd at the far wall is patches at every level.

### Glittering Sea (`glittering-sea`)

Yoshida Hiroshi's print of 1926, from Wikimedia Commons' 6,121 px copy of the Library of Congress's scan: two
sailing boats on a sea printed graded (*bokashi*) from sand at the horizon to deep blue, with the sun's path down
the middle and small glints all over.

- **A print can measure as a painting.** Its line is a fiftieth of the picture and most of its edges are soft, so
  `--kind` says `painting`, and its fills start there: mapped in Oklab, which gave the sky and the sea quieter
  bands than sRGB did.
- **Smooth a slow grade hard.** At a `median` and `mode` of 7 pixels the bands' edges wandered in blotches down the
  sea. At 11 they are calmer and every level is lighter.
- **The glints are `spray`.** Smoothing that hard takes the small light marks with it, so they are found apart, as
  the Great Wave's foam is, over every ink of the sea. At a `spray_threshold` of 7 the layer was mostly the paper's
  grain; 10, and a least area of 20, keep the marks and drop it. The dark ripples and the boats are the line,
  found as a print's is, at 2,400 pixels with a narrow window.
- **The sun's path runs down through the sea's grade.** Both stay bands.
- The sails are two inks (`sail`, `dusk`) where the print grades one. At `rough` the `spray` layer is empty, and
  the only light on the water is the `glint` ink down the sun's path.

### Seven more of Yoshida's prints

From the Minneapolis Institute of Art's scans: three of the six *Sailing Boats* of 1926 (`sailing-boats-evening`,
`sailing-boats-night`, `sailing-boats-mist`), *The Taj Mahal in Morning Mist, No. 5* (`taj-mahal-mist`), *Hirosaki
Castle* (`hirosaki-castle`) and *Yōmei Gate* (`yomei-gate`); and from Newfields' scan, *Tōshōgū Shrine*
(`toshogu-shrine`).

- **One set of blocks, three palettes, and not one tuning.** The *Sailing Boats* share their blocks and differ in
  their inks. Each measures as a painting, but they aren't traced alike: the evening keeps twelve inks, smoothed at
  17 pixels, with a `key_threshold` of 9; the night and the mist have seven, smoothed at 11 as *Glittering Sea* is,
  with a threshold of 6.
- **Fewer inks for a grained ground.** With fourteen surveyed inks a step apart, the paper's grain in the night
  sea and the fog came out as blotches. At seven they are flat. Smoothing those two at 17 pixels cleared the
  blotches too but took their masts, which are fainter than the evening's.
- **A line dark on dark.** At a `key_threshold` of 9 the night boat had no rigging. At 6 it has, and the mist's
  is firmer.
- **Lamps are `spray`.** The lights along the night shore are found as the Great Wave's foam is, over every ink.
- **Pick a small figure's ink by hand.** A survey of the Taj Mahal's colours, even with `--accents`, gave the saris
  one orange between them. Their pink, gold and maroon were read from the scan. `maroon` then also drew a fringe
  round the cypresses, and `only` keeps it to the figures and their reflections.
- **Lift a flat scan before finding its inks.** The Taj Mahal, the castle and the gate are scanned low in contrast,
  and their surveys were browns a step apart. With `capture` levelling the scan and raising its saturation, the
  blue trees, the green water and the gold carving each got an ink. Raised to 145 the castle turned orange all
  over; it is at 120.
- **Blossom doesn't fit.** The castle's first trace was 1.4 MB at `high`. Ten inks and a coarseness of 2.19 bring
  it to 278 KB, with single flowers lost and the sprays as patches. It measures as impasto, a close call, and
  is entered as that, with a `line`, a print's key settings and a print's tolerance as its own: a kind meant
  without a line doesn't take an entry's line away. The gate's carving is the same in less: 276 KB at a coarseness of
  2.79.
- **A second shrine, from another museum.** *Tōshōgū Shrine* (`toshogu-shrine`) is Newfields' scan, 2,973 pixels
  wide, smoothed at 11 pixels as the gate is: at 7 the courtyard's grain came out as blue specks. Its
  cedars surveyed as greys a step from the stone, and two inks moved by hand towards green part them.
