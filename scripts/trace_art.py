"""Trace a public-domain artwork to vector paths, for a source such as `greatwave`'s `source: trace`.

A woodblock print is laid down block by block, so it is traced block by block: the scan is smoothed and mapped to
the print's own few colours, each colour's area is outlined in cubic Béziers, and the key block (the line) is found
apart, as the pixels darker than their neighbourhood, and laid on top. The result is a JSON file of named layers in
`src/comicspec/art/`, which the renderer reads; nothing is traced when a strip renders.

The work is a pipeline of stages, each a function below (docs/tracing.md is the guide to them):

    source     the original's file, given or downloaded, refused unless its hash matches     `source`
    rectify    a region cropped, a photograph pulled square, levelled and resaturated         `rectify`
    survey     a first palette suggested: the picture's main colours, light to dark           `survey`
    quantise   smoothed and mapped to the palette, fringes cleared, `only` boxes applied      `quantise`
    key        the line and the light flecks, by local contrast                               `key`
    trace      loops, corners, fitted curves and path data, a layer at a time                 `layers`
    order      (optional) the blocks laid in an order that redraws fewer edges                 `arrange`, `laid`
    budget     the levels of detail, or the finest trace within a size                        `at_level`, `within`
    check      how far the committed files are from a fresh trace                             `check`, `apart`
    score      how far each level's trace is from the rectified original                       `score`, `difference`

    .venv/bin/python scripts/trace_art.py great-wave            # download the original, trace, write the JSON
    .venv/bin/python scripts/trace_art.py great-wave --source ~/Downloads/DP130155.jpg
    .venv/bin/python scripts/trace_art.py great-wave --check    # trace again and compare with the committed files
    .venv/bin/python scripts/trace_art.py great-wave --check --diffs /tmp/wave  # and a picture of each that differs
    .venv/bin/python scripts/trace_art.py great-wave --budget 200 -o /tmp/wave.json   # the finest under 200 KB
    .venv/bin/python scripts/trace_art.py great-wave --palette 12       # suggest twelve inks; write nothing
    .venv/bin/python scripts/trace_art.py great-wave --palette 4-16     # the colour score of each count of inks
    .venv/bin/python scripts/trace_art.py great-wave --tune median --budget 200   # median's values either side, scored
    .venv/bin/python scripts/trace_art.py great-wave --order            # suggest an order to lay the inks in
    .venv/bin/python scripts/trace_art.py great-wave --kind             # suggest a kind from the original's measures
    .venv/bin/python scripts/trace_art.py great-wave --stages /tmp/wave  # each stage's picture; trace nothing else
    .venv/bin/python scripts/trace_art.py great-wave --score            # each level's distance from the original
    .venv/bin/python scripts/trace_art.py great-wave --pixels kento --stages /tmp/wave   # blocks and line by kento
    .venv/bin/python scripts/trace_art.py great-wave --curves kento --levels   # the curves by kento

A picture can be tried out from an entry in a TOML file (`--config FILE`, `entries`); no trace of one is written
to the package.

An entry says what kind of picture its original is (`KINDS`, `entry`): `print`, `painting`, `impasto` or
`woodcut`. Its settings start from that kind's, and it writes only those it differs by. `--kind` suggests which,
from five measures of the original (`measured`, `suggested`). `--as KIND` traces a picture as another kind would
be traced, a painting as a woodcut, for one run.

An artwork is traced at four levels of detail, `rough`, `low`, `medium` and `high`, a file each
(`great-wave.low.trace.json.gz`, the JSON gzipped), which a spec picks between with `detail`.

It needs ImageMagick 7 (`magick`) for the smoothing and the colour mapping; the tracing is plain Python. The
original is refused unless its SHA-256 is the one its entry below names. `--stages` draws its PNGs of the traces
with `rsvg-convert`, and leaves them out without it; `--score` needs it.

`--pixels kento` sorts the pixels into blocks and finds the line and the spray with kento, a program of its own that
gives the same bytes on every platform, where ImageMagick's builds differ (`kento_settings`, `through_kento`).
`--curves kento` fits the curves with it, to the same text as the script's own fitter (`curve_settings`,
`kento_document`). kento runs as its release's `kento.wasm`, pinned by its SHA-256, in this process under the
`wasmtime` package (`run_kento`), or as the native binary `$KENTO` names. Everything else still runs on ImageMagick.
"""
import argparse
import concurrent.futures
import contextlib
import dataclasses
import difflib
import functools
import gzip
import hashlib
import itertools
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
import urllib.request
import zlib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
ART = ROOT / "src" / "comicspec" / "art"

type Point = tuple[float, float]
type Corner = tuple[int, int]                     # a pixel's corner, on the pixel grid
type Cubic = tuple[Point, Point, Point, Point]
type Box = tuple[float, float, float, float]      # x0, y0, x1, y1, in the artwork's frame
type Rows = Sequence[bytes | bytearray]           # one value per pixel, a row at a time
type Region = tuple[int, int, int, int]           # x0, y0, x1, y1, in the original's pixels


@dataclass(frozen=True)
class Capture:
    """How a picture reached us, whatever it is a picture of: what a scan or a photograph did to it, undone
    before anything is measured or traced (`rectify`). No kind of picture sets any of it."""
    corners: tuple[Point, Point, Point, Point] | None = None   # a photograph taken at an angle: the picture's
    #                                               corners in it (in its region, if it has one), clockwise from
    #                                               the top left
    levelled: tuple[float, float] | None = None   # a photograph through glass: its black and white points, in percent
    saturation: float = 100                       # and its colour brought back up, in percent
    denoise: float = 0                            # a photograph in low light: its noise taken out before it is
    #                                               lifted, a wavelet threshold in percent; 0 is none


@dataclass(frozen=True)
class Artwork:
    """What to trace and how. Sizes named `*_width` are the widths the original is worked at, in pixels; every
    other size is relative to one of them, a length in thousandths of it and an area in millionths of its square,
    so a setting means the same at any width (`sizes` gives the pixels). Boxes are in the frame the paths are
    written in."""
    name: str
    url: str
    sha256: str
    frame: tuple[int, int]                        # the size the renderer draws it at; boxes are in this frame
    palette: tuple[tuple[str, str], ...]          # the blocks' names and colours; the first is the paper
    line: str | None = None                       # the key block's colour; None for a work with no line
    laid: tuple[str, ...] = ()                    # the blocks' names in the order they are laid, if not light to dark
    region: Region | None = None                  # the part of the original that is this artwork: one sheet of three
    capture: Capture = Capture()                  # what the scan or photograph did to it
    spray: str | None = None                      # the colour of the light flecks laid over the dark blocks
    spray_over: tuple[str, ...] = ()              # the blocks a fleck may lie on
    levels: Mapping[str, Mapping[str, float]] = field(default_factory=dict)   # each level of detail's settings:
    #                                               how coarse it is and its grid, as `--levels` finds them
    budgets: Mapping[str, float] = field(default_factory=dict)   # what a level may weigh, in kilobytes, where
    #                                               that isn't `BUDGETS`: an entry says why
    only: Mapping[str, tuple[Box, ...]] = field(default_factory=dict)   # a block kept to these boxes
    focus: tuple[Box, ...] = ()                   # the boxes that matter most, a face: a trace is scored over
    #                                               them as well as over the whole picture (`focus_score`)
    focus_detail: float = 1                       # how many times finer than the rest of the picture those boxes
    #                                               are traced, at any level (`trace`); 1 is no finer
    space: str = "sRGB"                           # the colour space a pixel's nearest ink is found in (`SPACES`)
    fills_width: int = 1200
    key_width: int = 2400
    median: float = 5.83                          # the smoothing before the colours are mapped, a window in
    #                                               thousandths of `fills_width`: 7 pixels at 1,200
    mode: float = 5.83                            # and after, on the mapped colours, to clear fringes
    key_smooth: float = 0                         # a smoothing before the line is looked for: a painting's cracks
    key_window: float = 10.42                     # the neighbourhood a line is darker than, of `key_width`
    key_threshold: float = 9                      # by this much, in percent of full scale
    spray_threshold: float = 9
    key_stroke: float = 0                         # the least length, in thousandths of `key_width`, of a thin
    #                                               straight stroke of the line drawn as a lens along its middle
    #                                               and kept at every level (`strokes`); 0 outlines every stroke
    # the next five are the finest a trace is drawn: a level of detail is so many times coarser (`coarseness`)
    tolerance: float = 1.25                       # how far a curve may stray from the pixels' edge, in thousandths
    key_tolerance: float = 1.0417                 # of `fills_width`, and the line's of `key_width`
    min_area: float = 20.833                      # a block's patch smaller than this is dropped, in millionths of
    key_min_area: float = 8.6806                  # `fills_width` squared, and the line's and the spray's of
    spray_min_area: float = 4.1667                # `key_width` squared
    grade: float = 0                              # the least share of the picture, in percent, that a region
    #                                               whose tone grades evenly covers to be drawn as one gradient
    #                                               and not as bands (`graded`); 0 grades nothing
    coarseness: float = 1                         # how many times as loosely as that it is traced (`coarser`)
    grid: int = 2                                 # path units to one unit of the frame: whole numbers, half a
    decimals: int = 0                             # unit fine, are shorter than tenths
    kind: str | None = None                       # what the original is (`KINDS`): where its settings start
    treatment: str | None = None                  # how its trace looks, if not as its kind does (`entry`)
    path: str | None = None                       # the original's file, for an entry that names one (`entries`)


# Kuniyoshi's inks, as his triptych's three sheets share them
TAKIYASHA = (("paper", "#F7E8D0"), ("bone", "#E9DAC8"), ("mist", "#D5C6B2"), ("straw", "#D1AB74"),
             ("peach", "#ECC49C"), ("shade", "#A9A096"), ("sky", "#A9C2C8"), ("gold", "#AC8E6E"),
             ("ash", "#8C766B"), ("red", "#D06845"), ("rust", "#A56F57"), ("grey", "#6D6660"),
             ("blue", "#6591A0"), ("dusk", "#4A382C"), ("deep", "#415B65"), ("black", "#241A14"))

# What a level of detail may weigh, in kilobytes of its trace's JSON. An entry that needs more says so (`budgets`)
BUDGETS: Mapping[str, float] = {"rough": 110, "low": 130, "medium": 200, "high": 280}
# How many times coarser than `high` a level is at the least, so a simple picture, which fits any budget, still
# has four levels that differ; and the grid each is written on
STEPS: Mapping[str, float] = {"rough": 4.2, "low": 2, "medium": 1.4, "high": 1}
GRIDS: Mapping[str, int] = {"rough": 1, "low": 1, "medium": 2, "high": 2}
# The levels of an entry whose own haven't been found yet (`--levels`): each its step from `high`, whatever it weighs
STEPPED: Mapping[str, Mapping[str, float]] = {
    level: dict(grid=GRIDS[level], coarseness=step) for level, step in STEPS.items()}

# A kind says what an original is, and is where its settings start: the ones that suited the artworks of that
# kind traced so far, for an entry to take whole and then change. It sets nothing of how the picture reached us
# (`Capture`) and none of its inks, which stay the entry's own, as a `line` does. Its tolerances and least areas
# are the finest a picture of that kind is drawn, and each level is so many times coarser.
KINDS: Mapping[str, Mapping[str, Any]] = {
    # a print in flat colours, a key block's line over them: the defaults, as the great wave has them
    "print": dict(levels=STEPPED),
    # a painting: tones, not blocks, and a soft edge, its inks mapped in Oklab, which suits tones that grade. Smoothed
    # before the line is looked for, as varnish cracks; give the entry a `line` only if the picture has one. A
    # print's tolerances in pixels, its line being found at 1,600 and not 2,400
    "painting": dict(space="Oklab", fills_width=1200, median=4.17, mode=2.5, key_width=1600, key_smooth=3.12,
                     key_window=19.38, key_threshold=7, key_tolerance=1.5625, key_min_area=19.5313, levels=STEPPED),
    # thick paint or dots: smoothed hard to clear the ridges, and no line, which would be their shadows
    # (an entry whose picture has a key block all the same gives a `line` and the line's settings as its own)
    "impasto": dict(space="Oklab", fills_width=1200, median=5.83, mode=4.17, tolerance=1.667, min_area=31.25,
                    levels=STEPPED),
    # line alone, a woodcut or an engraving: smoothed little, so thin strokes survive, and no line of its own
    "woodcut": dict(fills_width=1600, median=1.88, mode=0.62, tolerance=1.3125, min_area=17.1875, levels=STEPPED),
}
# The kinds meant without a line: their levels have no settings for one
LINELESS = frozenset({"impasto", "woodcut"})


def _kind(what: str, kind: Any, where: str = "") -> str:
    if not isinstance(kind, str) or kind not in KINDS:
        raise ValueError(f"{where}no {what} {kind!r}; there are {', '.join(KINDS)}")
    return kind


def _laid(kind: str | None, treatment: str | None) -> dict[str, Any]:
    """What a kind and a treatment set between them, the treatment's over the kind's."""
    return {**(KINDS[kind] if kind else {}), **(KINDS[treatment] if treatment else {})}


def entry(kind: str, treatment: str | None = None, **own: Any) -> Artwork:
    """An artwork from what it is and how it is to look. Its settings are laid in one order: the defaults, its
    kind's, its treatment's, then the entry's own. The one treatment there is traces it as another kind would be
    traced, a painting as a woodcut: that kind's settings go over its own kind's. A kind meant without a line
    takes the entry's `line` away as a treatment, the one setting where a treatment goes over the entry's own:
    the line's colour says what the original has, and the treatment says what is drawn."""
    _kind("kind", kind)
    if treatment is not None:
        _kind("treatment", treatment)
    settings = {**_laid(kind, treatment), **own}
    if treatment in LINELESS:
        settings["line"] = None
    return Artwork(**{**settings, "kind": kind, "treatment": treatment})

# The triptych's levels, a sheet at a time
SHEET_LEVELS = {
    "left": {
        "rough": dict(grid=1, coarseness=10.13),
        "low": dict(grid=1, coarseness=5.58),
        "medium": dict(grid=2, coarseness=3.98),
        "high": dict(grid=2, coarseness=2.41),
    },
    "centre": {
        "rough": dict(grid=1, coarseness=10.8),
        "low": dict(grid=1, coarseness=5.76),
        "medium": dict(grid=2, coarseness=3.97),
        "high": dict(grid=2, coarseness=2.57),
    },
    "right": {
        "rough": dict(grid=1, coarseness=5.21),
        "low": dict(grid=1, coarseness=2.48),
        "medium": dict(grid=2, coarseness=1.77),
        "high": dict(grid=2, coarseness=1.24),
    },
}

# Each artwork as its kind and what it differs by. Its `levels` are how coarse each must be to weigh what it
# may (`BUDGETS`), as `--levels` found them: run it again after a change to the entry that moves a trace's
# size. An entry of a kind that maps in Oklab which says `space="sRGB"` was settled so before the kind was, and
# its committed trace is of that setting
ARTWORKS = {a.name: a for a in (
    entry(
        "print",
        name="great-wave",
        url="https://images.metmuseum.org/CRDImages/as/original/DP130155.jpg",
        sha256="cbb9988f2f18b9180a1cc0cf5dbb0e3bbf8f2e85d17930cf6ca9ab36fac36303",
        frame=(800, 538),
        palette=(("paper", "#F8F1DE"), ("sky", "#F3E3C4"), ("pale", "#D6DED1"), ("wood", "#E1B597"),
                 ("haze", "#C4C2B4"), ("dusk", "#A3A59E"), ("dark", "#828787"), ("mid", "#436A88"),
                 ("deep", "#284462")),
        line="#26324A",
        spray="#F8F1DE",
        spray_over=("mid", "deep"),
        # the sheet's top left corner is stained: no boat's wood up there, and no haze
        only={"wood": ((0, 230, 800, 538),), "haze": ((130, 0, 800, 538), (0, 200, 130, 538))},
        spray_threshold=12, spray_min_area=6.9444,   # a fleck under 40 pixels is grain
        levels={
            "rough": dict(grid=1, coarseness=4.2),
            "low": dict(grid=1, coarseness=2),
            "medium": dict(grid=2, coarseness=1.47),
            "high": dict(grid=2, coarseness=1),
        },
    ),
    entry(
        "painting",
        name="mona-lisa",
        # Wikimedia Commons' 1,920 px rendering of the C2RMF reproduction; the original is 90 MB
        url="https://upload.wikimedia.org/wikipedia/commons/thumb/e/ec/"
            "Mona_Lisa%2C_by_Leonardo_da_Vinci%2C_from_C2RMF_retouched.jpg/"
            "1920px-Mona_Lisa%2C_by_Leonardo_da_Vinci%2C_from_C2RMF_retouched.jpg",
        sha256="276868845c54914913c965b208eec75db55c1675489e563852f155c5db58b536",
        frame=(400, 596),
        focus=((140, 75, 240, 220),),   # the face
        focus_detail=3,
        # a painting has no blocks: these are thirteen of its tones, and each layer is a tone and all the darker ones.
        # The line is what a woodblock's key block would carry: the eyes, the nose, the mouth, the fingers.
        # `gold`, `amber` and `sienna` are the face's own tones (`--palette 3 --focus`)
        palette=(("light", "#DBB75C"), ("gold", "#CCA34A"), ("flesh", "#A79B5C"), ("amber", "#AC8339"),
                 ("ochre", "#9A7033"), ("sage", "#818956"), ("moss", "#677249"), ("sienna", "#855A29"),
                 ("umber", "#744A29"), ("olive", "#4F533E"), ("earth", "#4E332A"), ("shadow", "#322028"),
                 ("dark", "#191021")),
        line="#191021",
        space="sRGB", key_threshold=6,
        levels={
            "rough": dict(grid=1, coarseness=7.68),
            "low": dict(grid=1, coarseness=3.66),
            "medium": dict(grid=2, coarseness=1.95),
            "high": dict(grid=2, coarseness=1.14),
        },
    ),
    entry(
        "print",
        name="pop-mona",
        # a photograph of a framed print behind glass, which isn't published: there is nothing to download
        url="",
        sha256="f853146df19f1cf656dacfea0743bac6f48bf25d7563b9c62125609aa45c3252",
        frame=(400, 510),
        capture=Capture(corners=((198, 301), (971, 292), (976, 1285), (200, 1287)),
                        levelled=(14, 90), saturation=135),   # the glass lays a haze over the print's blacks
        # a print in flat colours over a collage: fourteen of its inks, and the black line on top
        palette=(("paper", "#E8CFA8"), ("pale", "#C9C6BC"), ("yellow", "#F2C81E"), ("ochre", "#C99A4A"),
                 ("sky", "#6FB4D6"), ("orange", "#E08A2A"), ("grey", "#8A857C"), ("green", "#5E9A58"),
                 ("red", "#C8372D"), ("blue", "#2E6FA8"), ("brown", "#7A4A2A"), ("slate", "#55504A"),
                 ("umber", "#4A2418"), ("black", "#1A1410")),
        line="#1A1410",
        fills_width=800, median=6.25, mode=6.25,
        key_width=800, key_smooth=3.75, key_window=31.25, key_threshold=10,
        levels={
            "rough": dict(grid=1, coarseness=5.21),
            "low": dict(grid=1, coarseness=3.07),
            "medium": dict(grid=2, coarseness=1.92),
            "high": dict(grid=2, coarseness=1.24),
        },
    ),
    *(entry(
        "print",
        # one sheet of Kuniyoshi's triptych *Takiyasha the Witch and the Skeleton Spectre*: the three share
        # the RISD Museum's image and its hash, and each is its `region` of it, 1,230 x 1,845
        name=f"takiyasha-{sheet}",
        url="https://iiif.micr.io/mveAK/full/max/0/default.jpg",
        sha256="87b0418e4177ffc07b0d721594da71a520bd45fb062537d35c2f06085d45e13b",
        frame=(400, 600),
        region=(x, y, x + 1230, y + 1845),
        focus=focus, focus_detail=finer,
        capture=Capture(levelled=(12, 100)),   # the ground is black ink, which the photograph shows as dark brown
        laid=laid,   # sixteen inks on a black ground: laid light to dark, an edge is drawn 3.5 times; so, 2.5
        palette=tuple(ink for ink in TAKIYASHA if ink[0] in laid),
        line="#221F1C",
        # the left sheet's `high` may weigh 330 KB: it weighed 327 before levels had budgets, and at 280 its
        # structure score is worse by 0.0136, twice the bar
        budgets={"high": 330} if sheet == "left" else {},
        levels=SHEET_LEVELS[sheet],
        # a median of 7 pixels, a print's at 1,200, kept at 800: the line is a layer of its own, so smoothing the
        # fills clears only its remains
        fills_width=800, median=8.75, mode=6.25,
        key_width=1230, key_window=12.2,
    ) for sheet, x, y, focus, finer, laid in (
        # the witch, and the two warriors' heads, less fine: at 3 the centre sheet's `rough` paid for them with the
        # skull's teeth. The right sheet is ribs from edge to edge
        ("left", 80, 88, ((95, 120, 215, 270),), 3,
         ("paper", "red", "bone", "peach", "straw", "gold", "rust", "shade", "mist", "ash", "grey", "black", "dusk",
          "blue", "deep", "sky")),
        ("centre", 1336, 88, ((40, 320, 260, 440),), 2,
         ("sky", "peach", "straw", "paper", "bone", "mist", "gold", "shade", "ash", "grey", "dusk", "black", "rust",
          "red", "blue", "deep")),
        ("right", 2596, 88, (), 1,
         ("sky", "red", "rust", "gold", "straw", "peach", "mist", "bone", "paper", "black",
          "dusk", "shade", "grey", "ash")))),   # this sheet has no blue or deep
    entry(
        "print",
        name="red-fuji",
        # Hokusai's *South Wind, Clear Sky*: flat blocks, and a sky and a slope printed graded, which come out as
        # bands. A narrow window keeps the line to the print's own: a wide one read the sky under each cloud as line
        url="https://images.metmuseum.org/CRDImages/as/original/DP141062.jpg",
        sha256="93bfb76167159d101f3cba62c3dda63e0668faca3e91f5f62afcb74e735afbb3",
        frame=(800, 550),
        region=(140, 90, 3750, 2570),
        palette=(("paper", "#E8DCC0"), ("pale", "#D7D3C0"), ("haze", "#A0AA9E"), ("rose", "#C98872"),
                 ("red", "#C07460"), ("teal", "#638A95"), ("blue", "#487990"), ("peak", "#7A5548"),
                 ("forest", "#3E5E6C"), ("deep", "#224666")),
        fills_width=1600, median=4.38, mode=4.38,   # a print's 7 pixels, at this width
        line="#1F3A55",
        key_window=4.58, key_threshold=12,
        levels={
            "rough": dict(grid=1, coarseness=4.2),
            "low": dict(grid=1, coarseness=2),
            "medium": dict(grid=2, coarseness=1.4),
            "high": dict(grid=2, coarseness=1),
        },
    ),
    entry(
        "painting",
        name="young-woman",
        # Vermeer's *Study of a Young Woman*: soft tone on a dark ground, which is one ink and one shape
        url="https://images.metmuseum.org/CRDImages/ep/original/DP353256.jpg",
        sha256="e36184c22ef6b2719c76185328722899c03d8fba95171962da7d6625898d2fd4",
        frame=(400, 452),
        focus=((125, 90, 260, 270),),   # the face
        focus_detail=2,
        region=(66, 44, 3398, 3812),
        # `hazel`, `bark` and `black` are the face's shadows (`--palette 3 --focus`): without them her cheek
        # goes to the silk's greys
        palette=(("light", "#D0AE96"), ("flesh", "#C39476"), ("silk", "#9D9C97"), ("clay", "#AB8468"),
                 ("fold", "#798486"), ("tan", "#8A6A52"), ("hazel", "#745B48"), ("grey", "#5C6162"),
                 ("brown", "#5F4A36"), ("slate", "#3B4443"), ("bark", "#43352A"), ("umber", "#33291C"),
                 ("dark", "#17120A"), ("black", "#040402")),
        line="#0F0D07",
        # a median of 7 reads as 5 does at every level and weighs a sixth less. In Oklab a strand of her hair
        # goes to the silk's grey, so the inks stay mapped in sRGB
        space="sRGB", median=5.83, key_threshold=8,
        levels={
            "rough": dict(grid=1, coarseness=4.2),
            "low": dict(grid=1, coarseness=2),
            "medium": dict(grid=2, coarseness=1.4),
            "high": dict(grid=2, coarseness=1),
        },
    ),
    entry(
        "impasto",
        name="wheat-field",
        # Van Gogh's *Wheat Field with Cypresses*: the photograph's colour is lifted before it is mapped, or the
        # smoothing that clears the brushwork's ridges greys every ink. No line: the ridges' shadows are not drawn
        url="https://images.metmuseum.org/CRDImages/ep/original/DP-42549-001.jpg",
        sha256="b46d02a42fd3bb13b022cefc5beaa997b1d7a28cd7b53e4413d940aa0dc4014d",
        frame=(800, 627),
        region=(103, 114, 3897, 3086),
        capture=Capture(levelled=(4, 82), saturation=130),
        palette=(("cream", "#D9D6BA"), ("cloud", "#C1CCC8"), ("mint", "#A2C5B1"), ("sky", "#93B5CB"),
                 ("haze", "#99B1AA"), ("straw", "#CD9F25"), ("blue", "#6AA4CD"), ("teal", "#69A0A9"),
                 ("gold", "#AE8E23"), ("leaf", "#668E50"), ("ochre", "#9F751B"), ("deep", "#44769A"),
                 ("cypress", "#385736"), ("dark", "#1E3A2A")),
        space="sRGB",
        levels={
            "rough": dict(grid=1, coarseness=4.2),
            "low": dict(grid=1, coarseness=2.64),
            "medium": dict(grid=2, coarseness=1.5),
            "high": dict(grid=2, coarseness=1),
        },
    ),
    entry(
        "impasto",
        name="grande-jatte-study",
        # Seurat's study for *La Grande Jatte*: dots average to mud, so the colour is lifted hard before it is
        # mapped, and the inks are what the dots mix to at a distance. Its painted border is left out
        url="https://images.metmuseum.org/CRDImages/ep/original/DP259921.jpg",
        sha256="8a29dffca27e38032e364ca47542759da3e5943be9836311e07e9a5a708c55b0",
        frame=(800, 534),
        region=(39, 34, 1926, 1293),
        capture=Capture(levelled=(8, 78), saturation=160),
        palette=(("cream", "#E0D8C0"), ("grey", "#B8B9AD"), ("sand", "#D1A955"), ("lime", "#BEAD3D"),
                 ("grass", "#A4A153"), ("leaf", "#65913D"), ("moss", "#678D57"), ("water", "#688196"),
                 ("rose", "#976957"), ("green", "#4F6F4D"), ("red", "#AC5333"), ("olive", "#526739"),
                 ("mauve", "#5C5470"), ("pine", "#3A5F53"), ("dark", "#464B43")),
        # mapped in Oklab, as its kind is: dots of two colours side by side go to the ink their mixture resembles,
        # not the nearest by number
        levels={
            "rough": dict(grid=1, coarseness=4.56),
            "low": dict(grid=1, coarseness=3.11),
            "medium": dict(grid=2, coarseness=1.63),
            "high": dict(grid=2, coarseness=1),
        },
    ),
    entry(
        "woodcut",
        name="rhinoceros",
        # Dürer's woodcut, without the text above it: line alone. Smoothed a little, close hatching averages to a
        # grey, which is its own ink (`tone`), and the lines that stand apart stay `ink`
        url="https://images.metmuseum.org/CRDImages/dp/original/DT241450.jpg",
        sha256="0ef189016f40f7edd267b263ca1984d1deeb5e586ff3d9d45cc91f82e7f62988",
        frame=(800, 564),
        focus=((640, 115, 795, 455),), focus_detail=3,   # the head
        region=(20, 340, 3790, 3000),
        palette=(("paper", "#EEEEE2"), ("tone", "#B4B4AA"), ("ink", "#2A2C30")),
        levels={
            "rough": dict(grid=1, coarseness=4.88),
            "low": dict(grid=1, coarseness=2.44),
            "medium": dict(grid=2, coarseness=1.69),
            "high": dict(grid=2, coarseness=1.16),
        },
    ),
    entry(
        "painting",
        name="madame-x",
        # Sargent's *Madame X*: a few large shapes, and the wall's graded brown as one ink
        url="https://images.metmuseum.org/CRDImages/ad/original/DP-29006-001.jpg",
        sha256="ecab5a2ec286266f190149823b54cbbfb591f8fad7066c1ab86ef21f94fb9aeb",
        frame=(400, 772),
        focus=((145, 90, 240, 185),),   # the face
        focus_detail=3,
        region=(230, 172, 2114, 3806),
        # `pearl`, `russet` and `hair` are the head's own tones (`--palette 3 --focus`)
        palette=(("light", "#DCC8B4"), ("pearl", "#C5B4A9"), ("flesh", "#B6A697"), ("shade", "#907F72"),
                 ("russet", "#8C6957"), ("taupe", "#6A6057"), ("table", "#684A38"), ("wall", "#4C3F30"),
                 ("rust", "#472C1F"), ("umber", "#332D25"), ("sheen", "#2A2B2E"), ("hair", "#281D18"),
                 ("black", "#131213")),
        line="#131213",
        space="sRGB", key_threshold=6,
        levels={
            "rough": dict(grid=1, coarseness=4.2),
            "low": dict(grid=1, coarseness=2),
            "medium": dict(grid=2, coarseness=1.4),
            "high": dict(grid=2, coarseness=1),
        },
    ),
    entry(
        "print",
        name="sudden-shower",
        # Hiroshige's *Sudden Shower over Shin-Ōhashi Bridge and Atake*: the rain is the key block's line, found at the
        # scan's own width, since the strokes are two or three pixels across
        url="https://images.metmuseum.org/CRDImages/as/original/DP121525.jpg",
        sha256="94f50331d96a44b6fa522fe40928c61f5a423d60a309f19dcac1c637d1065fde",
        frame=(400, 605),
        region=(81, 44, 1265, 1834),
        palette=(("paper", "#E0BD8F"), ("tan", "#CBA37A"), ("water", "#93A996"), ("wood", "#9E8B72"),
                 ("brown", "#8C7666"), ("red", "#CB6456"), ("slate", "#6A7678"), ("grey", "#5D6161"),
                 ("deep", "#314A5E"), ("black", "#3A3B39")),
        line="#2A2A2C",
        # the windows a print has in pixels at its own widths, at these
        fills_width=800, median=8.75, mode=8.75, key_width=1184, key_window=12.67,
        levels={
            "rough": dict(grid=1, coarseness=5.46),
            "low": dict(grid=1, coarseness=3.27),
            "medium": dict(grid=2, coarseness=2.11),
            "high": dict(grid=2, coarseness=1.3),
        },
    ),
    entry(
        "painting",
        name="glittering-sea",
        # Yoshida's *Glittering Sea*: a shin-hanga print whose graded sea and sky measure as a painting's tones, so
        # its fills start from a painting's settings, smoothed harder to keep the bands' edges quiet. The sun's
        # path is an ink, `glint`, and the small glints over the rest of the sea are the spray
        url="https://upload.wikimedia.org/wikipedia/commons/4/40/Hiroshi_Yoshida%2C_Hikaru_umi%2C_1926.jpg",
        sha256="2ca8c067b2997d1ae5168d5916c70071f80a6dee10a4a2e93478dbbae18d4b46",
        frame=(400, 608),
        region=(200, 188, 5935, 8905),
        palette=(("paper", "#DEC9A8"), ("glint", "#EFE0B5"), ("blush", "#DBBD9E"), ("sand", "#CCB598"),
                 ("mint", "#BAC3A2"), ("haze", "#B4A891"), ("grey", "#969889"), ("sea", "#778982"),
                 ("slate", "#596463"), ("teal", "#516B70"), ("hull", "#A5704F"), ("dusk", "#424245"), ("sail", "#4E3A33"),
                 ("blue", "#284559"), ("deep", "#1E354B"), ("black", "#1E252C")),
        line="#1E252C",
        spray="#EFE0B5",
        spray_over=("blush", "sand", "mint", "haze", "grey", "sea", "slate", "teal", "blue", "deep"),
        median=9.17, mode=9.17,
        # the boats and the ripples are a key block's line, found as a print's is
        key_width=2400, key_smooth=0, key_window=10.42, key_threshold=9, key_tolerance=1.0417, key_min_area=8.6806,
        spray_threshold=10, spray_min_area=20,   # under that a fleck is the paper's grain
        levels={
            "rough": dict(grid=1, coarseness=4.2),
            "low": dict(grid=1, coarseness=2),
            "medium": dict(grid=2, coarseness=1.4),
            "high": dict(grid=2, coarseness=1),
        },
    ),
    entry(
        "painting",
        name="sailing-boats-evening",
        # Three of Yoshida's six *Sailing Boats*, one set of blocks printed in the colours of an hour. Each measures
        # as a painting and is smoothed hard, with a print's key line for the rigging: this one at 17 pixels, the
        # other two at 11
        url="https://img.artsmia.org/web_objects_cache/117000/400/60/117464/mia_9001768_full.jpg",
        sha256="04fefdcf3b7d442f727e5fff914f532d7ae11e970d91c37ee663f3a392500187",
        frame=(400, 576),
        region=(800, 868, 8890, 12519),
        palette=(("glow", "#DCD7CC"), ("blush", "#CDB2A5"), ("peach", "#C39C93"), ("rose", "#B48B8A"),
                 ("mauve", "#A98588"), ("lilac", "#967D83"), ("dusk", "#86787B"), ("wood", "#766965"),
                 ("slate", "#69666B"), ("hull", "#695955"), ("shadow", "#5B5B65"), ("dark", "#4D4D52")),
        line="#4D4D52",
        median=14.17, mode=14.17,
        key_width=2400, key_smooth=0, key_window=10.42, key_threshold=9, key_tolerance=1.0417, key_min_area=8.6806,
        levels={
            "rough": dict(grid=1, coarseness=4.2),
            "low": dict(grid=1, coarseness=2),
            "medium": dict(grid=2, coarseness=1.4),
            "high": dict(grid=2, coarseness=1),
        },
    ),
    entry(
        "painting",
        name="sailing-boats-night",
        # the lamps along the far shore are the spray; the line is found at a lower threshold, dark on dark
        url="https://img.artsmia.org/web_objects_cache/058000/600/60/58666/mia_9001769_full.jpg",
        sha256="dbca0890eb6db9ebeb8e7d0d55b143e168db6de2e6800b538553afdca56fbdb1",
        frame=(400, 568),
        region=(758, 881, 8888, 12432),
        palette=(("sail", "#789289"), ("glow", "#6D8B84"), ("jade", "#5C7575"), ("sea", "#435D65"),
                 ("night", "#31454E"), ("hull", "#383D43"), ("dark", "#35373C")),
        line="#35373C",
        spray="#C9D2B0",
        spray_over=("sail", "glow", "jade", "sea", "night", "hull", "dark"),
        median=9.17, mode=9.17,
        key_width=2400, key_smooth=0, key_window=10.42, key_threshold=6, key_tolerance=1.0417, key_min_area=8.6806,
        levels={
            "rough": dict(grid=1, coarseness=4.2),
            "low": dict(grid=1, coarseness=2),
            "medium": dict(grid=2, coarseness=1.4),
            "high": dict(grid=2, coarseness=1),
        },
    ),
    entry(
        "painting",
        name="sailing-boats-mist",
        # seven inks: more of them, a step apart, drew the paper's grain as blotches in the fog
        url="https://img.artsmia.org/web_objects_cache/058000/300/10/58315/mia_9001767_full.jpg",
        sha256="f09ca413d14be4d664144ef26f64a5012a19a6f5387045998da487dffdf7ed82",
        frame=(400, 566),
        region=(942, 740, 9061, 12229),
        palette=(("paper", "#BDB3A2"), ("haze", "#A49A8B"), ("grey", "#84837C"), ("sail", "#84786B"),
                 ("shade", "#726D64"), ("hull", "#675D53"), ("dark", "#5C5149")),
        line="#5C5149",
        median=9.17, mode=9.17,
        key_width=2400, key_smooth=0, key_window=10.42, key_threshold=6, key_tolerance=1.0417, key_min_area=8.6806,
        levels={
            "rough": dict(grid=1, coarseness=4.2),
            "low": dict(grid=1, coarseness=2),
            "medium": dict(grid=2, coarseness=1.4),
            "high": dict(grid=2, coarseness=1),
        },
    ),
    entry(
        "painting",
        name="taj-mahal-mist",
        # its inks are picked by hand, the saris' from the scan: a survey gives the small bright figures no ink.
        # `maroon` is kept to the figures and their reflections, off the cypresses' edges
        url="https://img.artsmia.org/web_objects_cache/058000/300/20/58320/mia_25161b_full.jpg",
        sha256="3375fb8556c46da25c381dfb7d1637f1c660d29e760788c21b9d55f5ee40637c",
        frame=(800, 563),
        region=(74, 70, 2658, 1890),
        palette=(("paper", "#FCCA84"), ("sand", "#EBBA8A"), ("haze", "#CEBA90"), ("mist", "#AEB295"),
                 ("marble", "#95AB96"), ("terrace", "#A79979"), ("stone", "#908E74"), ("gold", "#C0792B"),
                 ("shade", "#6D766B"), ("pink", "#C6504C"), ("orange", "#BD522D"), ("coat", "#765C2D"),
                 ("rust", "#9D4A1F"), ("slate", "#505A5C"), ("maroon", "#6D3A3B"), ("dark", "#25241D")),
        line="#25241D",
        only={"maroon": ((110, 350, 560, 540),)},
        capture=Capture(levelled=(6, 90), saturation=145),
        median=5.83, mode=4.17,
        key_width=2400, key_smooth=0, key_window=10.42, key_threshold=9, key_tolerance=1.0417, key_min_area=8.6806,
        levels={
            "rough": dict(grid=1, coarseness=4.2),
            "low": dict(grid=1, coarseness=2),
            "medium": dict(grid=2, coarseness=1.4),
            "high": dict(grid=2, coarseness=1),
        },
    ),
    entry(
        "impasto",
        name="hirosaki-castle",
        # blossom all over the sheet measures as impasto. The scan is flat and brown, so its colour is lifted before
        # the inks are found, and the trace is far coarser than the others to fit a page
        url="https://img.artsmia.org/web_objects_cache/063000/200/80/63285/mia_7007163_full.jpg",
        sha256="5c638da81846d00f558982ee44a3843ee3f8eeca5449b1511d12006e274ef065",
        frame=(400, 617),
        region=(610, 560, 4560, 6650),
        palette=(("sky", "#E6C48D"), ("cream", "#E2B579"), ("ochre", "#D8A669"), ("moss", "#ABA372"),
                 ("peach", "#D38A53"), ("sage", "#949266"), ("amber", "#B87946"), ("slate", "#787757"),
                 ("rust", "#99643A"), ("brown", "#8E502D")),
        line="#8E502D",
        capture=Capture(levelled=(8, 88), saturation=120),
        median=9.17, mode=9.17,
        tolerance=1.25, min_area=20.833,   # the blossom is small flat patches, kept as a print's are
        key_width=2400, key_smooth=0, key_window=10.42, key_threshold=9, key_tolerance=1.0417, key_min_area=8.6806,
        levels={
            "rough": dict(grid=1, coarseness=9.2),
            "low": dict(grid=1, coarseness=4.38),
            "medium": dict(grid=2, coarseness=3.07),
            "high": dict(grid=2, coarseness=2.19),
        },
    ),
    entry(
        "painting",
        name="yomei-gate",
        # carving in sixteen inks, its colour lifted as the castle's is
        url="https://img.artsmia.org/web_objects_cache/117000/500/10/117518/mia_7007092_full.jpg",
        sha256="a8ad2372acb6aacad794d35e93c6f3cc47dd9cec4e0cc62bec25380fdc7837b0",
        frame=(400, 615),
        region=(374, 491, 4424, 6720),
        palette=(("sky", "#E8B977"), ("sand", "#D8AA68"), ("stone", "#C79A63"), ("gold", "#E59530"),
                 ("tan", "#B58A5B"), ("sage", "#958B63"), ("wood", "#A77A53"), ("orange", "#C8742C"),
                 ("moss", "#887755"), ("amber", "#AC6E33"), ("clay", "#9B6C4A"), ("green", "#766E53"),
                 ("rust", "#965929"), ("slate", "#665B48"), ("brown", "#794728"), ("dark", "#653D2C")),
        line="#653D2C",
        capture=Capture(levelled=(6, 90), saturation=145),
        median=9.17, mode=9.17,
        key_width=2400, key_smooth=0, key_window=10.42, key_threshold=9, key_tolerance=1.0417, key_min_area=8.6806,
        levels={
            "rough": dict(grid=1, coarseness=11.72),
            "low": dict(grid=1, coarseness=6.26),
            "medium": dict(grid=2, coarseness=4.04),
            "high": dict(grid=2, coarseness=2.79),
        },
    ),
    entry(
        "painting",
        name="toshogu-shrine",
        # from Newfields, whose scan is a third the pixels of the Minneapolis ones. `moss` and `pine` are set greener
        # than the survey's greys, so the cedars part from the stone
        url="https://iiif.discovernewfields.org/iiif/3/72168-28d90ba8f40488d9/full/max/0/default.jpg",
        sha256="ad4f3d9e1b95d5dc0617da8335aa92ecd89157e772b41c5460374cd3ad62947f",
        frame=(400, 609),
        region=(92, 92, 2855, 4297),
        palette=(("sky", "#E8C897"), ("sand", "#C9AD8C"), ("mist", "#A7A89C"), ("stone", "#A99685"), ("gold", "#AA925F"), ("taupe", "#958979"), ("blue", "#71858C"),
                 ("bark", "#917568"), ("red", "#B16955"), ("moss", "#6E7A66"), ("pine", "#5F6A58"), ("rust", "#8C543C"), ("slate", "#5A5955"), ("dark", "#584D48")),
        line="#584D48",
        capture=Capture(levelled=(6, 90), saturation=130),
        median=9.17, mode=9.17,
        key_width=2400, key_smooth=0, key_window=10.42, key_threshold=9, key_tolerance=1.0417, key_min_area=8.6806,
        levels={
            "rough": dict(grid=1, coarseness=5.93),
            "low": dict(grid=1, coarseness=3.01),
            "medium": dict(grid=2, coarseness=2.12),
            "high": dict(grid=2, coarseness=1.41),
        },
    ),
    entry(
        "painting",
        name="harvesters",
        # Bruegel's *The Harvesters*: a panorama of small figures in thirteen inks, the coarsest of the traces
        url="https://images.metmuseum.org/CRDImages/ep/original/DP119115.jpg",
        sha256="3d2a611f7787bee1a38ba1e9976535ea5497c2e4a26cd52ae2142c5f74dc6a49",
        frame=(800, 587),
        focus=((420, 400, 745, 555),), focus_detail=3,   # the meal under the tree
        region=(20, 20, 3791, 2789),
        capture=Capture(levelled=(2, 88), saturation=120),
        palette=(("sky", "#F5DFC7"), ("haze", "#EAD2B5"), ("grey", "#BFAC96"), ("wheat", "#DFA251"),
                 ("gold", "#DD932E"), ("straw", "#A08D67"), ("tan", "#B88438"), ("sage", "#7B8460"),
                 ("ochre", "#A35E14"), ("olive", "#6C684D"), ("brown", "#5F4F2C"), ("umber", "#573210"),
                 ("dark", "#2C1F0B")),
        line="#2C1F0B",
        space="sRGB",
        levels={
            "rough": dict(grid=1, coarseness=17.06),
            "low": dict(grid=1, coarseness=10.19),
            "medium": dict(grid=2, coarseness=5),
            "high": dict(grid=2, coarseness=2.66),
        },
    ),
    entry(
        "painting",
        name="mada-primavesi",
        # Klimt's *Mäda Primavesi*: pattern, in high-key colour. The flowers' inks (`rose`, `green`) are added by
        # hand, being too small for a survey to find; the line gives the face its features
        url="https://images.metmuseum.org/CRDImages/ep/original/DP243354.jpg",
        sha256="708f5e75a0d13796630a208308d61dcbbefeb0222917dada970f1c3d1e28ba42",
        frame=(400, 543),
        focus=((170, 12, 235, 85),),   # the face
        focus_detail=3,
        region=(40, 40, 2840, 3840),
        capture=Capture(levelled=(4, 92), saturation=140),
        palette=(("white", "#EFE9E0"), ("cream", "#E8D2AC"), ("pale", "#DCDAD8"), ("skin", "#E6C2AE"),
                 ("mint", "#ACC7B7"), ("blush", "#D0A6A6"), ("pink", "#CB91CC"), ("lilac", "#B098C9"),
                 ("green", "#3FA878"), ("rose", "#E0607A"), ("violet", "#B272B6"), ("brown", "#856C5D"),
                 ("blue", "#5463A3"), ("hair", "#5A3A2C")),
        line="#5A3A2C",
        # a heavier median and mode than a painting's calm the wall's brushwork, three violets in ragged patches
        space="sRGB", median=5.83, mode=4.17, key_threshold=8,
        levels={
            "rough": dict(grid=1, coarseness=8.32),
            "low": dict(grid=1, coarseness=4.23),
            "medium": dict(grid=2, coarseness=2.97),
            "high": dict(grid=2, coarseness=1.98),
        },
    ),
    entry(
        "painting",
        name="dance-class",
        # Degas's *The Dance Class*: white on pale. The tutus are two inks a step apart (`white`, `tulle`)
        url="https://images.metmuseum.org/CRDImages/ep/original/DP-20101-001.jpg",
        sha256="10059dd5a1da4ea6bf30e778c0d1a334e1ea104018415a93e4c79525a73bdeaf",
        frame=(400, 441),
        region=(110, 100, 3580, 3930),
        capture=Capture(levelled=(4, 78), saturation=140),
        palette=(("white", "#DAD8C4"), ("tulle", "#BEBA93"), ("skin", "#D0A15B"), ("floor", "#988F62"),
                 ("wall", "#6A8755"), ("tan", "#8C764A"), ("wood", "#8B6937"), ("sage", "#68714E"),
                 ("red", "#B44717"), ("brown", "#6A5833"), ("umber", "#4C391B"), ("dark", "#281C0D")),
        line="#281C0D",
        space="sRGB",
        levels={
            "rough": dict(grid=1, coarseness=5.03),
            "low": dict(grid=1, coarseness=3.37),
            "medium": dict(grid=2, coarseness=1.89),
            "high": dict(grid=2, coarseness=1.14),
        },
    ),
    # ---- works in copyright, traced for the strip that parodies them (ADR 0005). Their originals aren't
    # downloaded: there is no url, and the README says where each was found ----
    entry(
        "print",
        name="soup-can",
        # one of Warhol's paintings of a Campbell's tomato soup can: a canvas in four flat colours
        url="",
        sha256="9e991560814aece25404f92206b67dcd7fd4b0ed24490dee79e33156a7e176d4",
        frame=(400, 495),
        palette=(("paper", "#FCFCFB"), ("canvas", "#D8D2CA"), ("gold", "#CDA037"), ("red", "#CF2A33"),
                 ("black", "#322427")),
        line="#322427",
        # flat enough to fit every level's budget at these, the finest steps `--levels` tries
        levels={
            "rough": dict(grid=1, coarseness=4.2),
            "low": dict(grid=1, coarseness=2),
            "medium": dict(grid=2, coarseness=1.4),
            "high": dict(grid=2, coarseness=1),
        },
    ),
    entry(
        "print",
        name="aneto-caldo",
        # a carton of Aneto's vegetable stock, photographed at an angle: green gingham and dark green lettering
        url="",
        sha256="2fcef23710a2e847b76690b3c914c122c66d0bef024fd844c79d5cb3a7e87ab1",
        frame=(300, 479),
        palette=(("paper", "#FBFBFB"), ("pale", "#E5EDE8"), ("light", "#BAD4A8"), ("bright", "#A9D075"),
                 ("mid", "#8CAF72"), ("deep", "#719F58"), ("shade", "#345E37"), ("dark", "#053512")),
        line="#053512",
        # flat enough to fit every level's budget at these, the finest steps `--levels` tries
        levels={
            "rough": dict(grid=1, coarseness=4.2),
            "low": dict(grid=1, coarseness=2),
            "medium": dict(grid=2, coarseness=1.4),
            "high": dict(grid=2, coarseness=1),
        },
    ),
    entry(
        "print",
        name="avecrem",
        # the front of a pack of Gallina Blanca's Avecrem stock cubes: flat inks, and a photograph of a casserole
        url="",
        sha256="9ead071803bac015a54c39e2c126866ad7ac0beca317841935efb6c3cc140f58",
        frame=(500, 247),
        palette=(("paper", "#FBFBFB"), ("steam", "#D3E6EC"), ("pale", "#CBD0B0"), ("yellow", "#FDCF02"),
                 ("crust", "#DCA244"), ("haze", "#5DB0D3"), ("sky", "#26B2E6"), ("roast", "#B95F26"),
                 ("band", "#027DC3"), ("sauce", "#674935"), ("navy", "#0D4E91"), ("red", "#E10811")),
        line="#0D4E91",
        # flat enough to fit every level's budget at these, the finest steps `--levels` tries
        levels={
            "rough": dict(grid=1, coarseness=4.2),
            "low": dict(grid=1, coarseness=2),
            "medium": dict(grid=2, coarseness=1.4),
            "high": dict(grid=2, coarseness=1),
        },
    ),
)}
LEVELS = ("rough", "low", "medium", "high")
# The colour spaces a pixel's nearest ink may be found in. sRGB is the picture's own, mapped by ImageMagick. In
# Oklab equal distances are nearer to equal differences to the eye, so a pixel between two inks goes to the one
# it looks like: on the bench that suits a painting's tones and not a print's flat inks
SPACES = ("sRGB", "Oklab")


def own(art: Artwork) -> dict[str, Any]:
    """An artwork's own settings: those its kind and treatment don't give it, the ones it differs by."""
    given = {f.name: f.default for f in dataclasses.fields(Artwork) if f.default is not dataclasses.MISSING}
    given |= {"levels": {}, "only": {}, "budgets": {}} | _laid(art.kind, art.treatment)
    return {f.name: getattr(art, f.name) for f in dataclasses.fields(Artwork)
            if f.name not in ("kind", "treatment") and (f.name not in given or getattr(art, f.name) != given[f.name])}


def recast(art: Artwork, kind: str | None = None, treatment: str | None = None) -> Artwork:
    """An artwork as another kind, or treated as one, for a run: its own settings laid over the new start."""
    kind, treatment = kind or art.kind, treatment or art.treatment
    if kind is None:   # an entry that names no kind: only the treatment's settings go under its own
        settings = {**_laid(None, treatment), **own(art)} | ({"line": None} if treatment in LINELESS else {})
        return Artwork(**{**settings, "treatment": treatment})
    return entry(kind, treatment, **own(art))


# ---------------- entries from a file ----------------

HEX_INK = re.compile(r"#[0-9A-Fa-f]{6}")
CAPTURED = frozenset(f.name for f in dataclasses.fields(Capture))   # the settings an artwork's capture holds
_FIELDS = (*dataclasses.fields(Artwork), *dataclasses.fields(Capture))
NUMBERS = frozenset(f.name for f in _FIELDS if f.type in (int, float, "int", "float"))
WHOLE = frozenset(f.name for f in _FIELDS if f.type in (int, "int"))   # counted in pixels or units


def held(art: Artwork, key: str) -> Any:
    """A setting's value, from whichever of the artwork's records holds it."""
    return getattr(art.capture if key in CAPTURED else art, key)


def altered(art: Artwork, **changes: Any) -> Artwork:
    """The artwork with settings changed, each in the record that holds it."""
    mine: dict[str, Any] = {k: v for k, v in changes.items() if k not in CAPTURED}
    captured = {k: v for k, v in changes.items() if k in CAPTURED}
    if captured:
        mine["capture"] = dataclasses.replace(art.capture, **captured)
    return dataclasses.replace(art, **mine)
SHA256 = re.compile(r"[0-9a-f]{64}")
LEVEL_SETTINGS = frozenset({"grid", "coarseness", "tolerance", "min_area", "key_tolerance", "key_min_area",
                            "spray_min_area"})


BIGGEST = 1e9   # no setting is near it; past 1e308 a whole number isn't a float at all
# The least a setting may be where that isn't 0: a width in pixels, and the grid a frame is multiplied by
AT_LEAST = {"fills_width": 1, "key_width": 1, "grid": 1, "coarseness": .01, "focus_detail": 1}
AT_MOST = {"denoise": 100, "grade": 100, "focus_detail": 16}   # a threshold and a share, in percent; and so many
#                                                                times finer is past any picture's pixels


def _finite(what: str, value: object) -> float:
    """A number an entry gives: TOML has `nan`, `inf` and booleans, and none of them is a size."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or abs(value) > BIGGEST or not math.isfinite(value):
        shown = repr(value) if len(repr(value)) <= 40 else repr(value)[:37] + "..."   # a 400-digit whole number
        raise ValueError(f"{what} must be a number, not {shown}")
    return value



def _setting(what: str, key: str, value: object) -> int | float:
    """A numeric setting an entry or `--set` gives: a number, whole where it counts pixels, and not below the
    least that means anything, so a wrong one is refused here by name and not by ImageMagick later."""
    number = _whole(what, value) if key in WHOLE else _finite(what, value)
    if number < AT_LEAST.get(key, 0):
        raise ValueError(f"{what} must be {AT_LEAST.get(key, 0)} or more, not {number!r}")
    if number > AT_MOST.get(key, BIGGEST):
        raise ValueError(f"{what} must be {AT_MOST[key]} or less, not {number!r}")
    return number


def _whole(what: str, value: object) -> int:
    """A whole number an entry gives: 400.0 is one, and 400.7 isn't cut down to one."""
    number = _finite(what, value)
    if number != int(number):
        raise ValueError(f"{what} must be a whole number, not {value!r}")
    return int(number)


def _numbers(what: str, value: object, count: int) -> tuple[float, ...]:
    if not isinstance(value, list) or len(value) != count:
        raise ValueError(f"{what} must be {count} numbers, not {value!r}")
    return tuple(_finite(what, v) for v in value)


def _wholes(what: str, value: object, count: int) -> tuple[int, ...]:
    if not isinstance(value, list) or len(value) != count:
        raise ValueError(f"{what} must be {count} whole numbers, not {value!r}")
    return tuple(_whole(what, v) for v in value)


def _ink(what: str, value: object) -> str:
    if not isinstance(value, str) or not HEX_INK.fullmatch(value):
        raise ValueError(f"{what} must be a hex colour such as \"#284462\", not {value!r}")
    return value.upper()   # as the vendored entries spell them, and kento writes them: one trace, whichever fitter


def _space(what: str, value: object) -> str:
    if not isinstance(value, str) or value not in SPACES:
        raise ValueError(f"{what} must be one of {', '.join(SPACES)}, not {value!r}")
    return value


def _names(what: str, value: object) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ValueError(f"{what} must be a list of ink names, not {value!r}")
    return tuple(value)


def _known(what: str, given: Mapping[str, object], known: frozenset[str] | set[str]) -> None:
    for key in given:
        if key not in known:
            near = difflib.get_close_matches(key, sorted(known), 1)
            raise ValueError(f"{what}: unknown key {key!r}" + (f"; did you mean {near[0]!r}?" if near else ""))


def _captured(what: str, value: object) -> Capture:
    """An entry's `capture` table: `corners`, `levelled`, `saturation` and `denoise`, each checked as it is read."""
    if not isinstance(value, Mapping):
        raise ValueError(f"{what} must be a table of {', '.join(sorted(CAPTURED))}, not {value!r}")
    _known(what, value, CAPTURED)
    out: dict[str, Any] = {}
    for key, given in value.items():
        mine = f"{what}: {key}"
        if key == "levelled":
            out[key] = _numbers(mine, given, 2)
        elif key == "corners":
            if not isinstance(given, list) or len(given) != 4:
                raise ValueError(f"{mine} must be four points, clockwise from the top left, not {given!r}")
            out[key] = tuple(_numbers(mine, v, 2) for v in given)
        else:
            out[key] = _setting(mine, key, given)
    return Capture(**out)


def entered(name: str, given: Mapping[str, Any], folder: Path) -> Artwork:
    """One artwork from its table in an entries file: an `Artwork`'s settings under their own names, `palette` a
    table of ink names to colours in the order they are written, `path` the original's file (read from `folder`
    if it isn't absolute), `kind` what the original is, `treatment` another kind to trace it as, and `capture` a table of what its scan or photograph
    needs undone (`Capture`)."""
    if not isinstance(given, Mapping):
        raise ValueError(f"{name} must be a table of settings, not {given!r}")
    for key in given:
        if key in CAPTURED:   # what the scan or photograph did is kept apart from what the picture is
            raise ValueError(f"{name}: {key} goes in the table [{name}.capture]")
    _known(name, given, {f.name for f in dataclasses.fields(Artwork)} - {"name"})
    for needed in ("sha256", "frame", "palette"):
        if needed not in given:
            raise ValueError(f"{name}: {needed} is missing")
    out: dict[str, Any] = {"name": name, "url": ""}
    for key, value in given.items():
        what = f"{name}: {key}"
        if key in NUMBERS:
            out[key] = _setting(what, key, value)
        elif key in ("line", "spray"):
            out[key] = _ink(what, value)
        elif key == "space":
            out[key] = _space(what, value)
        elif key in ("kind", "treatment"):
            out[key] = _kind(key, value, f"{name}: ")
        elif key in ("url", "sha256", "path"):
            if not isinstance(value, str):
                raise ValueError(f"{what} must be text, not {value!r}")
            if key == "sha256" and not SHA256.fullmatch(value):
                raise ValueError(f"{what} must be the original's SHA-256, 64 characters of 0-9 and a-f, not {value!r}")
            out[key] = str(folder / Path(value).expanduser()) if key == "path" else value
        elif key == "palette":
            if not isinstance(value, Mapping) or len(value) < 2:
                raise ValueError(f"{what} must be a table of two or more ink names and their colours, not {value!r}")
            out[key] = tuple((ink, _ink(f"{what}: {ink}", colour)) for ink, colour in value.items())
        elif key == "frame":
            out[key] = _wholes(what, value, 2)
            if min(out[key]) <= 0:
                raise ValueError(f"{what} must be a width and a height over 0, not {value!r}")
        elif key == "region":
            out[key] = x0, y0, x1, y1 = _wholes(what, value, 4)
            if not (0 <= x0 < x1 and 0 <= y0 < y1):
                raise ValueError(f"{what} must be a box in the original's pixels, left, top, right, bottom, "
                                 f"not {value!r}")
        elif key == "capture":
            out[key] = _captured(what, value)
        elif key in ("laid", "spray_over"):
            out[key] = _names(what, value)
        elif key == "only":
            if not isinstance(value, Mapping) or not all(isinstance(v, list) for v in value.values()):
                raise ValueError(f"{what} must be a table of ink names, each a list of boxes, not {value!r}")
            out[key] = {ink: tuple(_numbers(f"{what}: {ink}", box, 4) for box in boxes) for ink, boxes in value.items()}
        elif key == "focus":
            if not isinstance(value, list):
                raise ValueError(f"{what} must be a list of boxes, each left, top, right, bottom in the frame, not {value!r}")
            out[key] = tuple(_numbers(what, box, 4) for box in value)
        elif key == "levels":
            if not isinstance(value, Mapping) or not all(isinstance(v, Mapping) for v in value.values()):
                raise ValueError(f"{what} must be a table of levels, each a table of settings, not {value!r}")
            _known(what, value, set(LEVELS))
            for level, settings in value.items():
                _known(f"{what}: {level}", settings, LEVEL_SETTINGS)
            out[key] = {level: {k: _setting(f"{what}: {level}: {k}", k, v) for k, v in settings.items()}
                        for level, settings in value.items()}
        elif key == "budgets":
            if not isinstance(value, Mapping):
                raise ValueError(f"{what} must be a table of levels and what each may weigh, in kilobytes, not {value!r}")
            _known(what, value, set(LEVELS))
            out[key] = {level: _finite(f"{what}: {level}", kb) for level, kb in value.items()}
            if low := [level for level, kb in out[key].items() if not 1 <= kb <= 100_000]:
                raise ValueError(f"{what}: {low[0]} must be from 1 to 100000 kilobytes, not {value[low[0]]!r}")
    inks = {ink for ink, _ in out["palette"]}
    for key in ("laid", "spray_over", "only"):
        if stray := sorted(set(out.get(key, ())) - inks):
            raise ValueError(f"{name}: {key} names {', '.join(stray)}, which the palette doesn't have")
    fw, fh = out["frame"]
    for x0, y0, x1, y1 in out.get("focus", ()):
        if not (0 <= x0 < x1 <= fw and 0 <= y0 < y1 <= fh):
            raise ValueError(f"{name}: focus must be boxes in the frame, {fw} by {fh}, each left, top, right, "
                             f"bottom, not {[x0, y0, x1, y1]!r}")
    kind, treatment = out.pop("kind", None), out.pop("treatment", None)
    if kind is None:
        if treatment is not None:
            raise ValueError(f"{name}: treatment needs a kind, what the original is")
        return Artwork(**out)
    return entry(kind, treatment, **out)


def entries(path: Path) -> dict[str, Artwork]:
    """The artworks a TOML file enters, a table each under its name. They are for trying a picture out: nothing
    here is vendored, so `main` writes no trace of one into the package."""
    try:
        tables = tomllib.loads(path.read_text())
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as e:
        raise ValueError(f"{path} can't be read as entries: {e}") from None
    out = {}
    for name, given in tables.items():
        try:
            out[name] = entered(name, given, path.resolve().parent)
        except ValueError as e:
            raise ValueError(f"{path.name}: {e}") from None
    return out


# The settings `--set` may change for a run: a number or the space, and none that a level of detail sets itself
SETTABLE = (NUMBERS | {"space"}) - LEVEL_SETTINGS


def setting(given: str) -> tuple[str, Any]:
    """A setting and its value from `SETTING=VALUE`, checked as an entries file's would be."""
    key, parted, text = given.partition("=")
    if key == "line" and parted:   # only taken away: a line's colour is the entry's, with the inks
        if text != "none":
            raise ValueError(f"--set line takes none, to trace an artwork without its line, not {text!r}")
        return key, None
    if not parted or key not in SETTABLE:
        raise ValueError(f"--set takes SETTING=VALUE, the setting one of {', '.join(sorted(SETTABLE))}, or line=none, "
                         f"not {given!r}")
    if key == "space":
        return key, _space(f"--set {key}", text)
    try:
        value: int | float = int(text)
    except ValueError:
        try:
            value = float(text)
        except ValueError:
            raise ValueError(f"--set {key} must be a number, not {text!r}") from None
    return key, _setting(f"--set {key}", key, value)


# ---------------- stage 7, budget: how fine a trace is ----------------

def at_level(art: Artwork, level: str) -> Artwork:
    """The artwork with a level of detail's settings."""
    return dataclasses.replace(art, **art.levels[level])   # type: ignore[arg-type]


def coarser(art: Artwork, by: float) -> Artwork:
    """The artwork traced `by` times as loosely: curves may stray that much further, and patches must be that
    much bigger each way to be kept."""
    return dataclasses.replace(art, coarseness=art.coarseness*by)


@dataclass(frozen=True)
class Sizes:
    """An artwork's sizes in the pixels it is worked at: the windows whole and odd, as ImageMagick takes them."""
    median: int
    mode: int
    key_smooth: int
    key_window: int
    tolerance: float
    key_tolerance: float
    min_area: float
    key_min_area: float
    spray_min_area: float


WINDOWS = frozenset({"median", "mode", "key_smooth", "key_window"})   # odd sizes in pixels; 0 is none
SIZED = frozenset(f.name for f in dataclasses.fields(Sizes))


def width_of(art: Artwork, key: str) -> int:
    """The width a size is relative to: the line and the spray are found at `key_width`, the rest at `fills_width`."""
    return art.key_width if key.startswith(("key_", "spray_")) else art.fills_width


def sizes(art: Artwork) -> Sizes:
    """The one place a relative size becomes pixels. A window is the odd number nearest; a tolerance or an area
    is rounded to a thousandth, so 8.333 millionths of 1,200 squared is 12 pixels and not 11.99952; and the
    artwork's coarseness loosens what comes of that."""
    by = art.coarseness
    def pixels(key: str) -> float:
        value, per = getattr(art, key), width_of(art, key)/1000
        if key in WINDOWS:
            return _odd(value*per) if value else 0   # a smoothing of 0 is none, at any size
        if key.endswith("area"):
            return round(value*per*per, 3)*by*by
        return round(value*per, 3)*by
    return Sizes(**{key: pixels(key) for key in SIZED})   # type: ignore[arg-type]


def _odd(size: float) -> int:
    """The odd whole number nearest `size`, 1 at least: a window ImageMagick's statistics take."""
    return max(1, 2*round((size - 1)/2) + 1)


def drafted(art: Artwork, by: float) -> Artwork:
    """The artwork worked at `by` times its widths, a draft. Every other size is relative to a width, so nothing
    else is scaled and the trace is the same picture from fewer pixels. The frame and the path units stay, so a
    draft is scored and drawn like the full trace. A curve's corners and tangents are still found over the same
    count of pixels (`corners`, `TANGENT`), which a draft doesn't scale."""
    return dataclasses.replace(art, fills_width=max(1, round(art.fills_width*by)),
                               key_width=max(1, round(art.key_width*by)))


# ---------------- stage 6, trace: outlines, the boundary of a set of pixels ----------------

def loops(rows: Rows, level: int) -> list[list[Corner]]:
    """The closed boundaries of the pixels valued `level` or more, each a list of pixel corners with those pixels
    on its right: clockwise round a patch, anticlockwise round a hole. Patches that touch only at a corner come
    out as separate loops, and holes that touch only at a corner as one."""
    h, w = len(rows), len(rows[0]) if rows else 0
    after: dict[Corner, list[Corner]] = {}
    blank = bytes(w)
    for y in range(h):
        row, up, down = rows[y], rows[y - 1] if y else blank, rows[y + 1] if y < h - 1 else blank
        for x in range(w):
            if row[x] < level:
                continue
            if up[x] < level:
                after.setdefault((x, y), []).append((x + 1, y))
            if down[x] < level:
                after.setdefault((x + 1, y + 1), []).append((x, y + 1))
            if x == 0 or row[x - 1] < level:
                after.setdefault((x, y + 1), []).append((x, y))
            if x == w - 1 or row[x + 1] < level:
                after.setdefault((x + 1, y), []).append((x + 1, y + 1))
    out = []
    # every corner is in `after` by now and only leaves it, so the next start is the first of `keys` still there.
    # `next(iter(after))` finds the same corner, but steps over every one deleted before it, on every loop
    keys, i = list(after), 0
    while after:
        while keys[i] not in after:
            i += 1
        start = keys[i]
        ends = after[start]
        a, b = start, ends.pop()
        if not ends:
            del after[start]
        loop = [a]
        while b != start:
            loop.append(b)
            ends = after[b]
            if len(ends) == 1:
                c = ends[0]
                del after[b]
            else:   # two patches meet at this corner: turn right, back round the patch this loop is on
                dx, dy = b[0] - a[0], b[1] - a[1]
                c = max(ends, key=lambda e: dx*(e[1] - b[1]) - dy*(e[0] - b[0]))
                ends.remove(c)
            a, b = b, c
        out.append(loop)
    return out


def area(loop: Sequence[Point] | Sequence[Corner]) -> float:
    """A closed polygon's signed area: positive when it runs clockwise on the page, y down."""
    return sum(a[0]*b[1] - b[0]*a[1] for a, b in zip(loop, [*loop[1:], loop[0]]))/2


def midpoints(loop: Sequence[Corner]) -> list[Point]:
    """The middle of each edge of a loop: the staircase of pixel edges becomes a run of diagonals."""
    return [((a[0] + b[0])/2, (a[1] + b[1])/2) for a, b in zip(loop, [*loop[1:], loop[0]])]


def _simplify(pts: Sequence[Point], lo: int, hi: int, eps: float, keep: set[int]) -> None:
    """Douglas-Peucker on pts[lo..hi]: add to `keep` the points further than eps from the line kept so far."""
    stack = [(lo, hi)]
    while stack:
        lo, hi = stack.pop()
        (ax, ay), (bx, by) = pts[lo], pts[hi]
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy) or 1
        worst, at = eps, -1
        for i in range(lo + 1, hi):
            d = abs((pts[i][0] - ax)*dy - (pts[i][1] - ay)*dx)/length
            if d > worst:
                worst, at = d, i
        if at >= 0:
            keep.add(at)
            stack += [(lo, at), (at, hi)]


def corners(pts: Sequence[Point], eps: float = 1.3, angle: float = 55) -> list[int]:
    """The indices at which a closed outline turns by more than `angle` degrees, judged on its Douglas-Peucker
    skeleton so that the pixels' own steps don't count."""
    n = len(pts)
    far = max(range(n), key=lambda i: math.dist(pts[i], pts[0]))
    keep = {0, far}
    _simplify(pts, 0, far, eps, keep)
    _simplify([*pts, pts[0]], far, n, eps, keep)
    kept = sorted(k % n for k in keep)
    out = []
    for j, k in enumerate(kept):
        a, b, c = pts[kept[j - 1]], pts[k], pts[kept[(j + 1) % len(kept)]]
        ux, uy, vx, vy = b[0] - a[0], b[1] - a[1], c[0] - b[0], c[1] - b[1]
        lu, lv = math.hypot(ux, uy), math.hypot(vx, vy)
        if lu and lv and math.degrees(math.acos(max(-1.0, min(1.0, (ux*vx + uy*vy)/(lu*lv))))) > angle:
            out.append(k)
    return out


# ---------------- curves: Schneider's fit of cubic Béziers to points (Graphics Gems, 1990) ----------------

TANGENT = 5   # a run's direction at a point is taken to the point this many along: nearer ones follow the pixels' steps

def _unit(x: float, y: float) -> Point:
    length = math.hypot(x, y) or 1
    return x/length, y/length


def bezier(c: Cubic, t: float) -> Point:
    s = 1 - t
    a, b, d, e = s*s*s, 3*s*s*t, 3*s*t*t, t*t*t
    return (a*c[0][0] + b*c[1][0] + d*c[2][0] + e*c[3][0], a*c[0][1] + b*c[1][1] + d*c[2][1] + e*c[3][1])


def _least_squares(pts: Sequence[Point], u: Sequence[float], t1: Point, t2: Point) -> Cubic:
    """The cubic from the first point to the last, leaving along t1 and arriving against t2, that best fits the
    points at parameters u."""
    p0, p3 = pts[0], pts[-1]
    c00 = c01 = c11 = x0 = x1 = 0.0
    for p, t in zip(pts, u):
        s = 1 - t
        b0, b1, b2, b3 = s*s*s, 3*s*s*t, 3*s*t*t, t*t*t
        a1x, a1y, a2x, a2y = t1[0]*b1, t1[1]*b1, t2[0]*b2, t2[1]*b2
        c00 += a1x*a1x + a1y*a1y
        c01 += a1x*a2x + a1y*a2y
        c11 += a2x*a2x + a2y*a2y
        tx = p[0] - (p0[0]*(b0 + b1) + p3[0]*(b2 + b3))
        ty = p[1] - (p0[1]*(b0 + b1) + p3[1]*(b2 + b3))
        x0 += a1x*tx + a1y*ty
        x1 += a2x*tx + a2y*ty
    det = c00*c11 - c01*c01
    chord = math.dist(p0, p3)
    left = right = 0.0
    if abs(det) > 1e-12:
        left, right = (x0*c11 - x1*c01)/det, (c00*x1 - c01*x0)/det
    if left < 1e-6*chord or right < 1e-6*chord or left > 4*chord or right > 4*chord:
        left = right = chord/3   # the fit ran away (a near-straight or looping run): fall back to an even curve
    return p0, (p0[0] + t1[0]*left, p0[1] + t1[1]*left), (p3[0] + t2[0]*right, p3[1] + t2[1]*right), p3


def _by_chord(pts: Sequence[Point]) -> list[float]:
    u = [0.0]
    for a, b in zip(pts, pts[1:]):
        u.append(u[-1] + math.dist(a, b))
    return [x/(u[-1] or 1) for x in u]


def _worst(pts: Sequence[Point], c: Cubic, u: Sequence[float]) -> tuple[float, int]:
    """The largest squared distance from a point to the curve at its parameter, and that point's index."""
    worst, at = 0.0, len(pts)//2
    for i, (p, t) in enumerate(zip(pts, u)):
        q = bezier(c, t)
        dx, dy = q[0] - p[0], q[1] - p[1]
        d = dx*dx + dy*dy   # squared by multiplying, as kento does: `**2` is the platform's `pow`, not always exact
        if d > worst:
            worst, at = d, i
    return worst, at


def _reparameterise(pts: Sequence[Point], c: Cubic, u: Sequence[float]) -> list[float]:
    """Each parameter moved one Newton step towards its point's nearest place on the curve."""
    d1 = [(3*(c[i + 1][0] - c[i][0]), 3*(c[i + 1][1] - c[i][1])) for i in range(3)]
    d2 = [(2*(d1[i + 1][0] - d1[i][0]), 2*(d1[i + 1][1] - d1[i][1])) for i in range(2)]
    out = []
    for p, t in zip(pts, u):
        q, s = bezier(c, t), 1 - t
        q1 = (s*s*d1[0][0] + 2*s*t*d1[1][0] + t*t*d1[2][0], s*s*d1[0][1] + 2*s*t*d1[1][1] + t*t*d1[2][1])
        q2 = (s*d2[0][0] + t*d2[1][0], s*d2[0][1] + t*d2[1][1])
        num = (q[0] - p[0])*q1[0] + (q[1] - p[1])*q1[1]
        den = q1[0]*q1[0] + q1[1]*q1[1] + (q[0] - p[0])*q2[0] + (q[1] - p[1])*q2[1]
        out.append(min(1.0, max(0.0, t - num/den)) if abs(den) > 1e-12 else t)
    return out


def fit(pts: Sequence[Point], t1: Point, t2: Point, tolerance: float) -> list[Cubic]:
    """Cubics through a run of points, from its first to its last, leaving along t1 and arriving against t2,
    none straying more than `tolerance` from the points."""
    out: list[Cubic] = []
    err = tolerance*tolerance
    stack = [(list(pts), t1, t2)]
    while stack:
        run, a, b = stack.pop()
        if len(run) == 2:
            d = math.dist(run[0], run[1])/3
            out.append((run[0], (run[0][0] + a[0]*d, run[0][1] + a[1]*d),
                        (run[1][0] + b[0]*d, run[1][1] + b[1]*d), run[1]))
            continue
        u = _by_chord(run)
        c = _least_squares(run, u, a, b)
        e, at = _worst(run, c, u)
        tries = 4 if e < err*16 else 0
        while e >= err and tries:
            u = _reparameterise(run, c, u)
            c = _least_squares(run, u, a, b)
            e, at = _worst(run, c, u)
            tries -= 1
        if e < err:
            out.append(c)
            continue
        at = max(1, min(len(run) - 2, at))
        k = min(TANGENT, at, len(run) - 1 - at)
        tc = _unit(run[at - k][0] - run[at + k][0], run[at - k][1] - run[at + k][1])
        stack.append((run[at:], (-tc[0], -tc[1]), b))   # pushed first, so the earlier half comes out first
        stack.append((run[:at + 1], a, tc))
    return out


def _end_tangent(pts: Sequence[Point], last: bool = False) -> Point:
    k = min(TANGENT, len(pts) - 1)
    a, b = (pts[-1], pts[-1 - k]) if last else (pts[0], pts[k])
    return _unit(b[0] - a[0], b[1] - a[1])


def boxed(pts: Sequence[Point], boxes: Sequence[Box]) -> bool:
    """Whether any of the points is in any of the boxes, edges included."""
    return any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in boxes for x, y in pts)


def outline(loop: Sequence[Corner], tolerance: float, boxes: Sequence[Box] = (), detail: float = 1) -> list[Cubic]:
    """A closed loop of pixel corners as cubics, end to end: sharp where the loop turns a corner, smooth between.
    A run between two corners with a point in one of `boxes`, which are in the loop's pixels, is fitted `detail`
    times as closely, along its whole length."""
    pts = midpoints(loop)
    n = len(pts)
    if n <= 2*TANGENT:
        return [(p, p, q, q) for p, q in zip(pts, [*pts[1:], pts[0]])]
    close = lambda run: tolerance/detail if boxes and boxed(run, boxes) else tolerance
    at = corners(pts)
    if not at:   # smooth all the way round: one run from the first point back to it, with one tangent there
        t = _unit(pts[TANGENT][0] - pts[-TANGENT][0], pts[TANGENT][1] - pts[-TANGENT][1])
        return fit([*pts, pts[0]], t, (-t[0], -t[1]), close(pts))
    out = []
    for a, b in zip(at, [*at[1:], at[0] + n]):
        run = [pts[i % n] for i in range(a, b + 1)]
        out += fit(run, _end_tangent(run), _end_tangent(run, last=True), close(run))
    return out


# ---------------- path data ----------------

def _number(units: int, decimals: int) -> str:
    """A whole number of 10**-decimals as the shortest SVG number: `-.5`, `12`, `3.2`."""
    if not decimals or not units:
        return str(units)
    whole, part = divmod(abs(units), 10**decimals)
    return ("-" if units < 0 else "") + (str(whole) if whole else "") + (f".{part:0{decimals}}".rstrip("0") if part else "")


def _joined(numbers: Sequence[str]) -> str:
    """Numbers set side by side, a space only where the next has no minus sign to part them."""
    return "".join(n if i == 0 or n.startswith("-") else " " + n for i, n in enumerate(numbers))


def _straight(x1: int, y1: int, x2: int, y2: int, x: int, y: int) -> bool:
    """Whether a cubic from the origin, its control points and end given in whole units, draws the line to its
    end exactly: both control points on the chord, in order along it."""
    if x1*y - y1*x or x2*y - y2*x:
        return False
    if not x and not y:   # back where it began: a point if its control points are there too, a loop if not
        return not (x1 or y1 or x2 or y2)
    return 0 <= x1*x + y1*y <= x2*x + y2*y <= x*x + y*y


def path_data(curves: Sequence[Cubic], sx: float = 1, sy: float = 1, decimals: int = 1) -> str:
    """One closed subpath, `M` then relative segments then `z`, scaled by (sx, sy) and rounded to `decimals`
    places. Each segment starts where the last one's rounded end fell, so rounding doesn't drift. A segment that
    is exactly a line once rounded is written as `h`, `v` or `l`, the rest as `c`; one that goes nowhere is left
    out, and a command's letter is written once for a run of it. Nothing is left of a subpath that never leaves
    its start."""
    k = 10**decimals
    snap = lambda p: (round(p[0]*sx*k), round(p[1]*sy*k))
    x, y = snap(curves[0][0])
    out = ["M" + _joined([_number(x, decimals), _number(y, decimals)])]
    last = "M"
    for c in curves:
        (x1, y1), (x2, y2), (x3, y3) = (snap(p) for p in c[1:])
        units = (x1 - x, y1 - y, x2 - x, y2 - y, x3 - x, y3 - y)
        x, y = x3, y3
        dx, dy = units[4:]
        written: tuple[int, ...]
        if not _straight(*units):
            command, written = "c", units
        elif not dx and not dy:
            continue
        elif not dy:
            command, written = "h", (dx,)
        elif not dx:
            command, written = "v", (dy,)
        else:
            command, written = "l", (dx, dy)
        numbers = _joined([_number(u, decimals) for u in written])
        # a letter again only when the command changes; after `M` more numbers would be absolute line-tos
        out.append(command + numbers if command != last else numbers if numbers.startswith("-") else " " + numbers)
        last = command
    return "".join(out) + "z" if last != "M" else ""


def trace(rows: Rows, level: int, tolerance: float, min_area: float, sx: float = 1, sy: float = 1,
          decimals: int = 1, boxes: Sequence[Box] = (), detail: float = 1, least: float | None = None) -> str:
    """The path data of the pixels valued `level` or more: a subpath per patch and per hole, patches and holes
    under `min_area` pixels left out. Fill it with `fill-rule="evenodd"`.
    `boxes`, in the rows' pixels, are traced `detail` times finer: a run of an edge with a point in one is fitted
    that much closer, and a patch or hole with a point in one is kept from an area of `least` pixels, which is
    `min_area` over `detail` squared unless given. With no boxes, or a `detail` of 1, the trace is the same as
    without them."""
    if not boxes or detail == 1:
        return "".join(path_data(outline(loop, tolerance), sx, sy, decimals)
                       for loop in loops(rows, level) if abs(area(loop)) >= min_area)
    least = min_area/(detail*detail) if least is None else min(least, min_area)
    return "".join(path_data(outline(loop, tolerance, boxes, detail), sx, sy, decimals)
                   for loop in loops(rows, level)
                   if (size := abs(area(loop))) >= min_area or size >= least and boxed(midpoints(loop), boxes))


# ---------------- pixels: reading what ImageMagick and kento hand back ----------------

def _netpbm(data: bytes) -> tuple[list[bytes], int]:
    """A netpbm header's four fields (its magic number, width, height and largest value), and where its pixels
    start."""
    parts: list[bytes] = []
    i = 0
    while len(parts) < 4:
        while data[i:i + 1].isspace() or data[i:i + 1] == b"#":   # a comment runs to the end of its line
            i = data.find(b"\n", i) + 1 or len(data) if data[i:i + 1] == b"#" else i + 1
        j = i
        while j < len(data) and not data[j:j + 1].isspace():
            j += 1
        if j == len(data):
            raise ValueError("truncated netpbm header")
        parts.append(data[i:j])
        i = j
    return parts, i + 1


def read_ppm(data: bytes) -> tuple[int, int, bytes]:
    """A binary PPM's width, height and pixels, three bytes each."""
    parts, i = _netpbm(data)
    if parts[0] != b"P6" or parts[3] != b"255":
        raise ValueError(f"not an 8-bit binary PPM: {parts[0]!r}, depth {parts[3]!r}")
    w, h = int(parts[1]), int(parts[2])
    return w, h, data[i:i + w*h*3]


def read_pgm(data: bytes) -> tuple[int, int, bytes]:
    """A binary PGM's width, height and pixels, a byte each and none over its largest value: what kento writes,
    an ink's index or a mask's 0 or 1."""
    parts, i = _netpbm(data)
    if parts[0] != b"P5" or not parts[3].isdigit() or not 1 <= int(parts[3]) <= 255:
        raise ValueError(f"not an 8-bit binary PGM: {parts[0]!r}, largest value {parts[3]!r}")
    if not (parts[1].isdigit() and parts[2].isdigit()):
        raise ValueError(f"a PGM's size is {parts[1]!r} x {parts[2]!r}, not two counts of pixels")
    w, h, most = int(parts[1]), int(parts[2]), int(parts[3])
    pixels = data[i:]
    if len(pixels) != w*h:
        raise ValueError(f"a {w} x {h} PGM holds {w*h} bytes of pixels, not {len(pixels)}")
    if pixels and max(pixels) > most:
        raise ValueError(f"a PGM's pixel is {max(pixels)}, over its largest value {most}")
    return w, h, pixels


def magick(*args: str, given: bytes | None = None) -> bytes:
    """Run ImageMagick, on `given` as its standard input if there is any, and return what it writes to standard
    output."""
    exe = shutil.which("magick")
    if exe is None:
        raise SystemExit("trace_art needs ImageMagick 7 (`magick`): brew install imagemagick")
    return subprocess.run([exe, *args], check=True, capture_output=True, input=given).stdout


def _hex(c: str) -> bytes:
    return bytes.fromhex(c[1:])


def labels(w: int, h: int, pixels: bytes, colours: Sequence[str]) -> list[bytearray]:
    """Each pixel as the index of its colour in `colours`, a row at a time."""
    index = {_hex(c): i for i, c in enumerate(colours)}
    try:
        flat = bytes(index[pixels[k:k + 3]] for k in range(0, w*h*3, 3))
    except KeyError as e:
        raise ValueError(f"a pixel of colour #{e.args[0].hex()} isn't in the palette") from None
    return [bytearray(flat[y*w:(y + 1)*w]) for y in range(h)]


def _linear(v: int) -> float:
    u = v/255
    return u/12.92 if u <= .04045 else ((u + .055)/1.055)**2.4


def in_oklab(rgb: bytes) -> tuple[float, float, float]:
    """An sRGB colour in Oklab (Ottosson, 2020)."""
    r, g, b = (_linear(v) for v in rgb)
    l, m, s = ((.4122214708*r + .5363325363*g + .0514459929*b)**(1/3),
               (.2119034982*r + .6806995451*g + .1073969566*b)**(1/3),
               (.0883024619*r + .2817188376*g + .6299787005*b)**(1/3))
    return (.2104542553*l + .7936177850*m - .0040720468*s, 1.9779984951*l - 2.4285922050*m + .4505937099*s,
            .0259040371*l + .7827717662*m - .8086757660*s)


def nearest(w: int, h: int, pixels: bytes, colours: Sequence[str]) -> list[bytearray]:
    """Each pixel as the index of the colour in `colours` it is nearest in Oklab, a row at a time: an exact
    search, the first colour winning a tie. ImageMagick's `-remap` in another colour space isn't one: on three
    artworks it gave 22% to 40% of pixels to another ink than the nearest in Lab."""
    inks = [in_oklab(_hex(c)) for c in colours]
    found: dict[bytes, int] = {}
    flat = bytearray(w*h)
    for k in range(w*h):
        pixel = pixels[3*k:3*k + 3]
        at = found.get(pixel)
        if at is None:
            x, y, z = in_oklab(pixel)
            at = found[pixel] = min(range(len(inks)), key=lambda i: (x - inks[i][0])**2 + (y - inks[i][1])**2
                                    + (z - inks[i][2])**2)
        flat[k] = at
    return [flat[y*w:(y + 1)*w] for y in range(h)]


def by_darkness(palette: Sequence[tuple[str, str]]) -> list[tuple[str, str]]:
    """The palette with the paper first and the other blocks from lightest to darkest, the order they are laid."""
    luma = lambda c: .2126*int(c[1:3], 16) + .7152*int(c[3:5], 16) + .0722*int(c[5:7], 16)
    return [palette[0], *sorted(palette[1:], key=lambda nc: -luma(nc[1]))]


# ---------------- stage 2, rectify: the original as the flat picture ----------------

def squared(art: Artwork, corners: tuple[Point, Point, Point, Point]) -> tuple[int, int]:
    """The size a photograph's `corners` are pulled square to: as wide as its top edge, in the frame's shape."""
    (x0, y0), (x1, y1), *_ = corners
    w = round(math.hypot(x1 - x0, y1 - y0))
    return w, round(w*art.frame[1]/art.frame[0])


def rectify(art: Artwork, source: Path) -> list[str]:
    """ImageMagick's arguments that read the original as the flat picture: its `region` cropped out first, then a
    photograph's `corners` pulled square and cropped to them, its noise taken out (`denoise`), its haze levelled
    out and its colour brought back.
    It reads the artwork's region, frame and capture, and nothing of how it is traced."""
    shot = art.capture
    args = [str(source)]
    if art.region is not None:
        rx0, ry0, rx1, ry1 = art.region
        args += ["-crop", f"{rx1 - rx0}x{ry1 - ry0}+{rx0}+{ry0}", "+repage"]
    if shot.corners is not None:
        w, h = squared(art, shot.corners)
        to = ((0, 0), (w, 0), (w, h), (0, h))
        pairs = "  ".join(f"{a:g},{b:g} {c},{d}" for (a, b), (c, d) in zip(shot.corners, to))
        args += ["-virtual-pixel", "edge", "-distort", "Perspective", pairs, "-crop", f"{w}x{h}+0+0", "+repage"]
    if shot.denoise:   # before the levels are stretched, which stretches the noise with them
        args += ["-wavelet-denoise", f"{shot.denoise:g}%"]
    if shot.levelled is not None:
        args += ["-level", f"{shot.levelled[0]:g}%,{shot.levelled[1]:g}%"]
    if shot.saturation != 100:
        args += ["-modulate", f"100,{shot.saturation:g}"]
    return args


# ---------------- stage 3, survey: a first palette ----------------

SURVEY_WIDTH = 400   # the width the picture is surveyed at: its main colours don't need more

def survey(pixels: bytes) -> list[tuple[str, float]]:
    """The colours among RGB pixels, each with its share of them, from the lightest to the darkest."""
    counts: dict[bytes, int] = {}
    for k in range(0, len(pixels) - 2, 3):
        counts[pixels[k:k + 3]] = counts.get(pixels[k:k + 3], 0) + 1
    total = sum(counts.values()) or 1
    luma = lambda c: .2126*c[0] + .7152*c[1] + .0722*c[2]
    return [("#" + c.hex().upper(), n/total) for c, n in sorted(counts.items(), key=lambda cn: (-luma(cn[0]), cn[0]))]


POOL = 64      # the colours a survey that keeps accents chooses among
LIFT = .5      # the power a colour's share is raised to in that choice: under 1, so a small shape counts for more
LEAST = .002   # the share of the picture under which a colour is a speck, not an accent

def far_apart(found: Sequence[tuple[str, float]], inks: int) -> list[tuple[str, float]]:
    """At most `inks` of the surveyed colours, chosen to keep a picture's accents: the commonest first, then each
    time the one whose share (raised to `LIFT`) times its squared distance in Oklab from the nearest colour
    already chosen is greatest. A ground that grades takes few of them, since its tones are near each other, and
    a small saturated shape takes one. A colour under `LEAST` of the picture is left out, unless that leaves
    none. The earlier colour wins a tie. Lightest first, as they were given."""
    pool = [cs for cs in found if cs[1] >= LEAST] or list(found)
    at = {c: in_oklab(_hex(c)) for c, _ in pool}
    far = lambda c, chosen: min(sum((a - b)**2 for a, b in zip(at[c], at[k])) for k in chosen)
    chosen = [max(pool, key=lambda cs: cs[1])[0]] if pool else []
    while len(chosen) < min(inks, len(pool)):
        chosen.append(max((cs for cs in pool if cs[0] not in chosen), key=lambda cs: cs[1]**LIFT * far(cs[0], chosen))[0])
    return [cs for cs in pool if cs[0] in chosen]


def surveyed(art: Artwork, source: Path, inks: int, accents: bool = False) -> list[tuple[str, float]]:
    """A palette of at most `inks` colours suggested for the artwork: the rectified picture, smoothed as it will
    be before its colours are mapped, reduced to that many colours. A start for a person to pick from and name.
    Reduced so, the colours are the ones that cover the most of the picture. With `accents` the picture is
    reduced to `POOL` colours and `far_apart` chooses among them, and each colour's share is of the pool's picture:
    the pixels it would take from the colours left out aren't counted."""
    h = round(SURVEY_WIDTH*art.frame[1]/art.frame[0])
    data = magick(*rectify(art, source), "-resize", f"{SURVEY_WIDTH}x{h}!", "-statistic", "median", "3x3",
                  "+dither", "-colors", str(max(POOL, inks) if accents else inks), "-depth", "8", "ppm:-")
    found = survey(read_ppm(data)[2])
    return far_apart(found, inks) if accents else found


def further(pool: Sequence[tuple[str, float]], have: Sequence[str], inks: int) -> list[tuple[str, float]]:
    """At most `inks` of the surveyed colours to add to the colours an artwork has: each time the one whose share
    (raised to `LIFT`) times its squared distance in Oklab from the nearest colour had or already chosen is
    greatest, as `far_apart` chooses. A colour under `LEAST` of what was surveyed, or one the artwork has, is
    left out. In the order chosen: the one the artwork is shortest of first."""
    pool = [cs for cs in pool if cs[1] >= LEAST and cs[0] not in have]
    at = {c: in_oklab(_hex(c)) for c in [*have, *(c for c, _ in pool)]}
    chosen = list(have)
    far = lambda c: min(sum((a - b)**2 for a, b in zip(at[c], at[k])) for k in chosen) if chosen else 1.0
    out: list[tuple[str, float]] = []
    while len(out) < min(inks, len(pool)):
        best = max((cs for cs in pool if cs[0] not in chosen), key=lambda cs: cs[1]**LIFT * far(cs[0]))
        chosen.append(best[0])
        out.append(best)
    return out


def focus_surveyed(art: Artwork, source: Path, inks: int) -> list[tuple[str, float]]:
    """At most `inks` more inks suggested for the artwork from its `focus` boxes: the boxes' pixels, smoothed as
    `surveyed` smooths them and reduced to `POOL` colours, and of those the ones furthest from every ink the
    artwork has (`further`). Each with its share of the boxes. What a face lacks when it is one flat ink: the
    palette was chosen over the whole picture, where a face is a twentieth."""
    h = round(SURVEY_WIDTH*art.frame[1]/art.frame[0])
    w, _, pixels = read_ppm(magick(*rectify(art, source), "-resize", f"{SURVEY_WIDTH}x{h}!", "-statistic", "median",
                                   "3x3", "-depth", "8", "ppm:-"))
    kx, ky = SURVEY_WIDTH/art.frame[0], h/art.frame[1]
    boxed = bytearray()
    for x0, y0, x1, y1 in art.focus:
        left, top, wide, high = box_pixels((x0*kx, y0*ky, x1*kx, y1*ky))
        for y in range(top, min(top + high, h)):
            boxed += pixels[(y*w + left)*3:(y*w + min(left + wide, w))*3]
    strip = b"P6\n%d 1\n255\n" % (len(boxed)//3) + bytes(boxed)
    reduced = magick("ppm:-", "+dither", "-colors", str(POOL), "-depth", "8", "ppm:-", given=strip)
    return further(survey(read_ppm(reduced)[2]), [c for _, c in art.palette], inks)


def with_inks(art: Artwork, colours: Sequence[str]) -> Artwork:
    """The artwork with inks added to its palette, named `focus1` and on, to see what they would score."""
    return dataclasses.replace(art, palette=art.palette + tuple((f"focus{i}", c) for i, c in enumerate(colours, 1)),
                               laid=())


def mapped_focus(art: Artwork, source: Path) -> float:
    """`mapped_colour` over the artwork's `focus` boxes alone: how far the picture mapped to its palette is from
    the picture itself there, several boxes put together by their areas."""
    small = drafted(art, min(1.0, SURVEY_WIDTH/art.fills_width))
    order, grid = quantise(small, source)
    w, h = len(grid[0]), len(grid)
    kx, ky = w/art.frame[0], h/art.frame[1]
    with tempfile.TemporaryDirectory() as tmp:
        mapped, picture = Path(tmp)/"mapped.png", Path(tmp)/"picture.png"
        magick("ppm:-", str(mapped), given=ppm(grid, [c for _, c in order]))
        magick(*rectify(art, source), "-resize", f"{w}x{h}!", str(picture))
        return focus_difference(picture, mapped, [(x0*kx, y0*ky, x1*kx, y1*ky) for x0, y0, x1, y1 in art.focus]).colour


def mapped_colour(art: Artwork, source: Path) -> float:
    """How far the picture mapped to the artwork's palette is from the picture itself, as `--score` measures
    colour: found at the survey's width with the settings scaled to it, and with nothing traced. It is what the
    inks and the smoothing cost before a line is laid or a curve fitted, so it compares palettes for one picture.
    It isn't a trace's score: a trace loses small patches, the more of them the more inks there are, and gains
    its line."""
    small = drafted(art, min(1.0, SURVEY_WIDTH/art.fills_width))
    order, grid = quantise(small, source)
    size = f"{len(grid[0])}x{len(grid)}!"
    return 100*float(magick("(", *rectify(art, source), "-resize", size, ")", "ppm:-", "-alpha", "off",
                            "-colorspace", "Lab", "-metric", "RMSE", "-compare", "-format", "%[distortion]", "info:",
                            given=ppm(grid, [c for _, c in order])))


def palette_scores(art: Artwork, source: Path, counts: Sequence[int],
                   accents: bool = False) -> list[tuple[int, float]]:
    """For each count of inks, how many the survey found (it may find fewer) and the colour the picture would
    have mapped to them: the curve a palette's size is chosen against."""
    out = []
    for count in counts:
        inks = tuple((f"ink{i}", colour) for i, (colour, _) in enumerate(surveyed(art, source, count, accents)))
        tried = dataclasses.replace(art, palette=inks, laid=(), only={}, spray_over=())
        out.append((len(inks), mapped_colour(tried, source)))
    return out


def ink_counts(given: str) -> list[int]:
    """The counts of inks `--palette` is asked for: `12`, or `4-16` for each from 4 to 16."""
    found = re.fullmatch(r"(\d+)(?:-(\d+))?", given)
    lo, hi = (int(found[1]), int(found[2] or found[1])) if found else (0, 0)
    if not 2 <= lo <= hi <= 64:
        raise ValueError("--palette takes a count of inks from 2 to 64, or a range of them such as 4-16")
    return list(range(lo, hi + 1))


# ---------------- stage 4, quantise: every pixel given to a block ----------------

def _mapped(art: Artwork, source: Path, size: tuple[int, int], colours: Sequence[str]) -> list[bytearray]:
    """The original at `size`, smoothed and mapped to `colours`, as labels: each pixel to its nearest colour in
    the artwork's `space`, the fringes that leaves cleared, and what the clearing left mapped again."""
    smoothed = [*rectify(art, source), "-resize", f"{size[0]}x{size[1]}!",
                "-statistic", "median", f"{sizes(art).median}x{sizes(art).median}"]
    cleared = ["-statistic", "mode", f"{sizes(art).mode}x{sizes(art).mode}"]
    if art.space == "sRGB":
        swatches = [f"xc:{c}" for c in colours]
        remap = ["+dither", "-remap", "mpr:palette"]
        data = magick("(", *swatches, "+append", "-write", "mpr:palette", "+delete", ")",
                      *smoothed, *remap, *cleared, *remap, "-depth", "8", "ppm:-")
        w, h, pixels = read_ppm(data)
        return labels(w, h, pixels, colours)
    w, h, pixels = read_ppm(magick(*smoothed, "-depth", "8", "ppm:-"))
    mapped = nearest(w, h, pixels, colours)
    # the mode is taken a channel at a time, so it can leave a colour that is no ink: those are mapped again
    w, h, pixels = read_ppm(magick("ppm:-", *cleared, "-depth", "8", "ppm:-", given=ppm(mapped, colours)))
    return nearest(w, h, pixels, colours)


def laying(art: Artwork) -> list[tuple[str, str]]:
    """The blocks in the order they are laid: the artwork's own (`laid`), or light to dark."""
    if not art.laid:
        return by_darkness(art.palette)
    inks = dict(art.palette)
    if sorted(art.laid) != sorted(inks):
        raise ValueError(f"{art.name}: laid must name each of the palette's blocks once")
    return [(name, inks[name]) for name in art.laid]


def edges(rows: Rows, inks: int) -> list[list[int]]:
    """How many pixel edges each pair of blocks shares: `edges(rows, n)[a][b]` for blocks a and b."""
    shared = [[0]*inks for _ in range(inks)]
    for y, row in enumerate(rows):
        below = rows[y + 1] if y + 1 < len(rows) else None
        for x, a in enumerate(row):
            for b in ((row[x + 1],) if x + 1 < len(row) else ()) + ((below[x],) if below is not None else ()):
                if a != b:
                    shared[a][b] += 1
                    shared[b][a] += 1
    return shared


def redrawn(shared: Sequence[Sequence[int]], order: Sequence[int]) -> int:
    """The pixel edges a trace draws when the blocks are laid in `order`: each layer covers every later one, so an
    edge between two blocks is drawn once for every place between them in the order."""
    at = {block: i for i, block in enumerate(order)}
    return sum(shared[a][b]*abs(at[a] - at[b]) for a in at for b in at if a < b)


def arrange(shared: Sequence[Sequence[int]]) -> list[int]:
    """An order to lay the blocks in that redraws few edges, block 0 nearer its start than its end: from the order
    given and from its reverse, blocks are moved one at a time to wherever costs least, until no move helps. A
    good order, not always the best; the same for the same counts."""
    def settled(order: list[int]) -> list[int]:
        cost = redrawn(shared, order)
        moved = True
        while moved:
            moved = False
            for block in list(order):
                rest = [b for b in order if b != block]
                tries = [[*rest[:i], block, *rest[i:]] for i in range(len(order))]
                best = min(tries, key=lambda o: redrawn(shared, o))
                if redrawn(shared, best) < cost:
                    order, cost, moved = best, redrawn(shared, best), True
        return order
    n = len(shared)
    best = min((settled(list(range(n))), settled(list(range(n - 1, -1, -1)))), key=lambda o: redrawn(shared, o))
    return best if best.index(0) <= (n - 1)/2 else best[::-1]


def quantise(art: Artwork, source: Path) -> tuple[list[tuple[str, str]], list[bytearray]]:
    """The blocks in the order they are laid, and each pixel's block as its index in that order. A block kept
    to boxes (`only`) gives up its pixels outside them to whichever block that isn't so kept is nearest in colour."""
    order = laying(art)
    w = art.fills_width
    h = round(w*art.frame[1]/art.frame[0])
    grid = _mapped(art, source, (w, h), [c for _, c in order])
    if art.only:
        free = [nc for nc in order if nc[0] not in art.only]
        other = _mapped(art, source, (w, h), [c for _, c in free])
        back = [order.index(nc) for nc in free]   # an index in `free` as one in `order`
        kept = {[n for n, _ in order].index(name): boxes for name, boxes in art.only.items()}
        sx, sy = art.frame[0]/w, art.frame[1]/h
        for y, row in enumerate(grid):
            for x in range(w):
                boxes = kept.get(row[x])
                if boxes is not None and not any(x0 <= x*sx < x1 and y0 <= y*sy < y1 for x0, y0, x1, y1 in boxes):
                    row[x] = back[other[y][x]]
    return order, grid


# ---------------- stage 5, key: the line and the flecks ----------------

def key(art: Artwork, source: Path, light: bool = False) -> list[bytearray]:
    """The pixels darker than their neighbourhood (the key block's line), or with `light` the lighter ones,
    as rows of 0 and 1."""
    w = art.key_width
    h = round(w*art.frame[1]/art.frame[0])
    threshold = art.spray_threshold if light else art.key_threshold
    size = sizes(art)
    smooth = ["-statistic", "median", f"{size.key_smooth}x{size.key_smooth}"] if size.key_smooth else []
    grey = [*rectify(art, source), "-resize", f"{w}x{h}!", "-colorspace", "Gray", *smooth]
    around = ["(", "+clone", "-statistic", "median", f"{size.key_window}x{size.key_window}", ")"]
    # MinusSrc takes the second image from the first: the neighbourhood less the pixel for a dark line
    order = [] if light else ["+swap"]
    data = magick(*grey, *around, *order, "-compose", "MinusSrc", "-composite",
                  "-threshold", f"{threshold}%", "-type", "TrueColor", "-depth", "8", "ppm:-")
    pw, ph, pixels = read_ppm(data)
    return [bytearray(1 if pixels[(y*pw + x)*3] else 0 for x in range(pw)) for y in range(ph)]


def kept_over(mask: list[bytearray], grid: Rows, allowed: set[int]) -> list[bytearray]:
    """The mask where the block under it, in a grid that may be coarser, is one of `allowed`."""
    h, w, gh, gw = len(mask), len(mask[0]), len(grid), len(grid[0])
    return [bytearray(1 if v and grid[y*gh//h][x*gw//w] in allowed else 0 for x, v in enumerate(row))
            for y, row in enumerate(mask)]


# ---------------- stages 4 and 5 by kento, in place of ImageMagick, and stage 6, in place of Python ----------------

ENGINES = ("magick", "kento")   # what sorts the pixels into blocks and finds the layers over them (`--pixels`)
FITTERS = ("python", "kento")   # what traces the blocks and the layers as curves (`--curves`)

# The kento that runs: its release's kento.wasm, one file for every machine, pinned as an original is (kento's ADR 0002)
KENTO_WASM = "https://github.com/tcrossland/kento/releases/download/v0.1.0/kento.wasm"
KENTO_SHA256 = "0a70312341d6f5586a247813f08042c592cdda3ca16829a37d077126c938297e"
KENTO_RUN = "wasi:cli/run@0.2.12"   # the interface a WASI 0.2 command exports its `run` in
PIXEL_SETTINGS, CURVE_SETTINGS, TRACED = "pixels.json", "curves.json", "trace.json"   # kento's files in its folder


class KentoRefused(SystemExit):
    """kento refusing an entry, or failing on its original: a bench leaves that entry out, where a missing kento,
    ImageMagick or rsvg-convert stops it."""


def kento_exe() -> str:
    """The native kento the file `$KENTO` names, run in place of kento.wasm: for working on kento itself."""
    given = os.environ.get("KENTO", "")
    path = Path(given).expanduser()
    if not (given and path.is_file() and os.access(path, os.X_OK)):
        raise SystemExit(f"KENTO is {given!r}, which isn't a program: point it at kento's binary, or unset it to run "
                         "kento.wasm")
    return str(path)


def kento_cache() -> Path:
    """Where kento.wasm is kept once downloaded: `$XDG_CACHE_HOME/comicspec`, or `~/.cache/comicspec`."""
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "comicspec"


def kento_wasm() -> Path:
    """kento.wasm: the file kept in `kento_cache` under the first sixteen characters of its SHA-256, if it is the
    release's, or else downloaded there, refused unless its SHA-256 matches."""
    path = kento_wasm_path()
    if not (path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == KENTO_SHA256):
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            downloaded(KENTO_WASM, KENTO_SHA256, path, "kento 0.1.0's kento.wasm")
        except OSError as e:   # urllib's errors among them
            raise SystemExit(f"kento.wasm can't be downloaded from {KENTO_WASM}: {e}. Fetch it another way, such "
                             f"as `gh release download v0.1.0 --repo tcrossland/kento --pattern kento.wasm --output "
                             f"{path}`") from None
    return path


def kento_wasm_path() -> Path:
    """Where kento.wasm is kept, whether it is there or not."""
    return kento_cache() / f"kento-{KENTO_SHA256[:16]}.wasm"


@functools.cache
def kento_component() -> tuple[Any, Any]:
    """kento.wasm compiled, once a process, and the engine it was compiled for."""
    try:
        import wasmtime
        from wasmtime import component
    except ImportError:
        raise SystemExit("kento runs under the wasmtime package, which isn't installed: run `uv sync`") from None
    engine = wasmtime.Engine()
    return engine, component.Component.from_file(engine, str(kento_wasm()))


def run_kento(art: Artwork, args: Sequence[str | Path], work: Path, original: Path | None = None) -> None:
    """Run kento with `args`, whose paths are `work`, files in it, and `original`: kento.wasm, in this process,
    granted those two folders and nothing else, the original's read-only; or the native kento `$KENTO` names. If
    kento fails, the run stops saying why: kento.wasm gives its reason on stderr alone, since WASI 0.2 carries
    no exit code, and an I/O error there names WASI's error number (`os error 44`, not 2)."""
    if os.environ.get("KENTO"):
        ran = subprocess.run([kento_exe(), *map(str, args)], capture_output=True, text=True)
        if ran.returncode:
            raise KentoRefused(f"{art.name}: kento failed: {ran.stderr.strip() or f'exit {ran.returncode}'}")
        return
    engine, compiled = kento_component()   # first: it says how to install wasmtime if it isn't
    import wasmtime
    from wasmtime import component
    home = work.resolve()
    # a link's target, folder and name both: WASI follows no link out of a folder it grants
    real = None if original is None else original.resolve()
    def guest(arg: str | Path) -> str:
        if isinstance(arg, str):
            return arg
        if real is not None and arg == original:
            return f"/original/{real.name}"
        return ("/work/" + arg.resolve().relative_to(home).as_posix()).removesuffix("/.")
    config = wasmtime.WasiConfig()
    config.argv = ["kento", *map(guest, args)]
    config.preopen_dir(str(home), "/work")
    if real is not None:
        config.preopen_dir(str(real.parent), "/original", fs_mutable=False)
    said: list[bytes] = []
    config.stderr_custom = lambda chunk: said.append(bytes(chunk))
    store = wasmtime.Store(engine)
    store.set_wasi(config)
    linker = component.Linker(engine)
    linker.add_wasip2()
    trapped = ""
    try:
        instance = linker.instantiate(store, compiled)
        index = instance.get_export_index(store, "run", instance.get_export_index(store, KENTO_RUN))
        run = None if index is None else instance.get_func(store, index)
        if run is None:
            raise SystemExit(f"kento.wasm exports no run in {KENTO_RUN}")
        ok = run(store).tag == "ok"
    except (wasmtime.Trap, wasmtime.WasmtimeError) as e:   # a panic, or memory past Wasm's 4 GiB
        ok, trapped = False, (str(e).strip().splitlines() or [type(e).__name__])[0]
    if not ok:
        reason = b"".join(said).decode(errors="replace").strip()
        raise KentoRefused(f"{art.name}: kento failed: " + "; ".join(filter(None, (reason, trapped)))
                           if reason or trapped else f"{art.name}: kento failed, giving no reason")


def pixel_settings(art: Artwork) -> dict[str, Any]:
    """kento's settings, version 1, for what `quantise` and `key` read of an artwork, in pixels. Its inks are in
    the order the blocks are laid, so an index in kento's `blocks.pgm` is one in `quantise`'s order."""
    order = laying(art)
    names = [n for n, _ in order]
    fw, fh = art.frame
    size = sizes(art)
    shot = art.capture
    rectified: dict[str, Any] = {"saturation": shot.saturation}
    if art.region is not None:
        rectified["region"] = list(art.region)
    if shot.corners is not None:
        rectified["corners"] = {"points": [list(p) for p in shot.corners], "size": list(squared(art, shot.corners))}
    if shot.levelled is not None:
        rectified["levelled"] = list(shot.levelled)
    settings: dict[str, Any] = {
        "version": 1, "frame": [fw, fh], "inks": [c for _, c in order], "space": art.space, "rectify": rectified,
        "blocks": {"width": art.fills_width, "height": round(art.fills_width*fh/fw), "median": size.median,
                   "mode": size.mode, "only": [{"ink": names.index(name), "boxes": [list(b) for b in boxes]}
                                               for name, boxes in art.only.items()]}}
    if art.line or art.spray:
        settings["key"] = {"width": art.key_width, "height": round(art.key_width*fh/fw), "smooth": size.key_smooth,
                           "window": size.key_window}
    if art.line:
        settings["line"] = {"threshold": art.key_threshold}
    if art.spray:
        settings["spray"] = {"threshold": art.spray_threshold, "over": [names.index(n) for n in art.spray_over]}
    return settings


def kento_settings(art: Artwork) -> dict[str, Any]:
    """`pixel_settings`, for kento to sort the pixels by: a setting it has no step for yet is refused, not left out."""
    for key, value in (("denoise", art.capture.denoise), ("grade", art.grade)):
        if value:
            raise KentoRefused(f"{art.name}: kento has no {key} yet; trace it with --pixels magick")
    return pixel_settings(art)


def read_grids(art: Artwork, folder: Path, settings: Mapping[str, Any], inks: int
               ) -> tuple[list[bytearray], dict[str, list[bytearray]]]:
    """The grids kento's pixels are in, in `folder`, checked against the `settings` they were sorted with: each
    pixel's block, and each mask the artwork has an ink for, by name."""
    def rows(name: str, size: tuple[int, int], most: int) -> list[bytearray]:
        path = folder / name
        if not path.is_file():
            raise KentoRefused(f"{art.name}: kento wrote no {name}")
        try:
            w, h, flat = read_pgm(path.read_bytes())
        except ValueError as e:
            raise KentoRefused(f"{art.name}: kento's {name} isn't a PGM this reads: {e}") from None
        if (w, h) != size or (flat and max(flat) > most):
            raise KentoRefused(f"{art.name}: kento's {name} is {w} x {h} up to {max(flat, default=0)}, where "
                               f"{size[0]} x {size[1]} up to {most} was asked for")
        return [bytearray(flat[y*w:(y + 1)*w]) for y in range(h)]
    blocks = settings["blocks"]["width"], settings["blocks"]["height"]
    key = (settings["key"]["width"], settings["key"]["height"]) if "key" in settings else (0, 0)
    grid = rows("blocks.pgm", blocks, inks - 1)
    return grid, {over.name: rows(f"{over.name}.pgm", key, 1) for over in OVERS if getattr(art, over.ink)}


def through_kento(art: Artwork, source: Path, work: Path | None = None, read: bool = True
                  ) -> tuple[list[tuple[str, str]], list[bytearray], dict[str, list[bytearray]]]:
    """What `quantise` and each of `OVERS` give, from kento: the blocks in the order they are laid, each pixel's
    block as its index in that order, and each mask the artwork has an ink for, by name. kento writes them into
    `work`, where they stay for `kento curves` with its settings beside them; with no folder they are read and
    let go. Unless `read`, they are left in the folder, and the grids returned are empty."""
    settings = kento_settings(art)
    order = laying(art)
    with tempfile.TemporaryDirectory() if work is None else contextlib.nullcontext(str(work)) as kept:
        folder = Path(kept)
        (folder / PIXEL_SETTINGS).write_text(json.dumps(settings, allow_nan=False))
        run_kento(art, ["pixels", folder / PIXEL_SETTINGS, source, "-o", folder], folder, source)
        grid, masks = read_grids(art, folder, settings, len(order)) if read else ([], {})
    return order, grid, masks


def pgm(rows: Rows, most: int) -> bytes:
    """Rows of values from 0 to `most` as a binary PGM, as kento reads one."""
    return b"P5\n%d %d\n%d\n" % (len(rows[0]), len(rows), most) + b"".join(rows)


def kept_grids(art: Artwork, folder: Path, order: Sequence[tuple[str, str]], grid: Rows,
               masks: Mapping[str, Rows]) -> None:
    """Grids sorted by ImageMagick, written into `folder` as kento's pixels would be, settings and all, for
    `kento curves` to read: the settings' sizes are the grids' own."""
    settings = pixel_settings(art)
    settings["blocks"] |= {"width": len(grid[0]), "height": len(grid)}
    (folder / "blocks.pgm").write_bytes(pgm(grid, max(1, len(order) - 1)))
    for name, rows in masks.items():
        settings["key"] |= {"width": len(rows[0]), "height": len(rows)}
        (folder / f"{name}.pgm").write_bytes(pgm(rows, 1))
    (folder / PIXEL_SETTINGS).write_text(json.dumps(settings, allow_nan=False))


def curves_refused(art: Artwork) -> None:
    """Stop at a setting `kento curves` has no step for yet, rather than leave it out."""
    for key, value in (("key_stroke", art.key_stroke), ("grade", art.grade)):
        if value:
            raise KentoRefused(f"{art.name}: kento has no {key} yet; trace it with --curves python")


def curve_settings(art: Artwork, px: Pixels, pixel: Mapping[str, Any]) -> dict[str, Any]:
    """kento's settings for `kento curves`: the ones its grids were sorted with, `pixel`, and what `layers` traces
    them at, each ink's name, the level's sizes, the focus and the layers' inks. A line's or a spray's least area
    in the focus is given as `layers` works it out."""
    curves_refused(art)
    size = sizes(art)
    finest = sizes(dataclasses.replace(art, coarseness=1))
    curves: dict[str, Any] = {"grid": art.grid, "decimals": art.decimals, "tolerance": size.tolerance,
                              "min_area": size.min_area}
    if art.focus and art.focus_detail > 1:
        curves["focus"] = {"boxes": [list(b) for b in art.focus], "detail": art.focus_detail}
    for over in OVERS:
        if (ink := getattr(art, over.ink)) and over.name in pixel:
            least = max(getattr(size, over.min_area)/(art.focus_detail*art.focus_detail),
                        getattr(finest, over.min_area)*FOCUS_SPECK)
            curves[over.name] = {"fill": ink, "tolerance": getattr(size, over.tolerance),
                                 "min_area": getattr(size, over.min_area), "least": least}
    return {**pixel, "names": [name for name, _ in px.order], "curves": curves}


def kento_document(art: Artwork, px: Pixels) -> str:
    """`document`, by `kento curves` from the grids in `px.grids`."""
    if px.grids is None:
        raise ValueError("kento traces the grids in a folder, and these pixels have none")
    folder = px.grids
    settings = curve_settings(art, px, json.loads((folder / PIXEL_SETTINGS).read_text()))
    (folder / CURVE_SETTINGS).write_text(json.dumps(settings, allow_nan=False))
    (folder / TRACED).unlink(missing_ok=True)
    run_kento(art, ["curves", folder / CURVE_SETTINGS, folder, "-o", folder / TRACED], folder)
    if not (folder / TRACED).is_file():
        raise KentoRefused(f"{art.name}: kento wrote no {TRACED}")
    return (folder / TRACED).read_bytes().decode()


def sorted_pixels(art: Artwork, source: Path, engine: str
                  ) -> tuple[list[tuple[str, str]], list[bytearray], dict[str, list[bytearray]]]:
    """The blocks in the order they are laid, each pixel's block, and each mask the artwork has an ink for, from
    the engine named: ImageMagick (`quantise` and `key`) or kento (`through_kento`)."""
    if engine == "kento":
        return through_kento(art, source)
    if engine != "magick":
        raise ValueError(f"no engine {engine!r}; there are {', '.join(ENGINES)}")
    order, grid = quantise(art, source)
    return order, grid, {over.name: over.mask(art, source, order, grid) for over in OVERS if getattr(art, over.ink)}


# ---------------- stages 4 and 5 together, then stage 6 a layer at a time ----------------

# ---------------- graded tone: bands that are one gradient ----------------

# Lengths here are in thousandths of `fills_width`, as an entry's are
GRADE_BLUR = 1.25      # the blur the original is read through: a band's boundary is judged on tone, not on grain
GRADE_REACH = 2.5      # how far behind each side of a boundary the original is read
GRADE_SHARED = 37.5    # the boundary two patches must share to be judged at all
GRADE_GROW = 1.9       # how far a graded shape reaches under a darker ink beside it
GRADE_SOFT = .5        # a crossing is soft if the original changes by under this share of the two inks' distance
GRADE_JOIN = .6        # two patches are one region if this share of their boundary is soft
GRADE_INK = .05        # an ink counts in a region, and gets a stop, from this share of it
GRADE_SLACK = 1.1      # how much further from the original than its bands a gradient may be and still be taken:
#                        bands follow the tone's own contours and a gradient's are straight. A sky passes at 1.0 to
#                        1.1; at 1.2 the Great Wave's cloud dissolved; a face and a mountain are at 1.7 and over
GRADE_LOST = 1.3       # a patch the gradient is this much further from the original over than its own flat ink is
#                        a shape the gradient would lose (a far shore in haze): it stays a band
GRADE_UPRIGHT = 10     # a gradient within this many degrees of straight down or across is drawn straight
GRADE_SNAP = 1.02      # if that is no further from the original than this times the free fit
GRADE_BINS = 64        # the steps the tone's profile along the gradient is taken in, to place the stops
GRADE_SAMPLE = 2       # every so many pixels each way is enough to fit a gradient and to measure it

type Colour = tuple[float, float, float]


def patches(blocks: Rows) -> tuple[list[list[int]], dict[int, int], dict[int, int]]:
    """Each pixel's patch, a connected area of one ink (by its four neighbours), as rows of ids; and each patch's
    ink and its area in pixels."""
    w, h = len(blocks[0]), len(blocks)
    parent: list[int] = []

    def find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    label = [[0]*w for _ in range(h)]
    for y in range(h):
        row, lab = blocks[y], label[y]
        x = 0
        while x < w:
            v, x0 = row[x], x
            while x < w and row[x] == v:
                x += 1
            k = len(parent)
            parent.append(k)
            if y:
                up, upl = blocks[y - 1], label[y - 1]
                for i in range(x0, x):
                    if up[i] == v and (a := find(upl[i])) != (b := find(k)):
                        parent[b] = a
            lab[x0:x] = [k]*(x - x0)
    ink: dict[int, int] = {}
    area: dict[int, int] = {}
    for y in range(h):
        lab = label[y]
        for x in range(w):
            r = lab[x] = find(lab[x])
            area[r] = area.get(r, 0) + 1
            ink[r] = blocks[y][x]
    return label, ink, area


def soft_regions(blocks: Rows, tone: bytes, inks: Sequence[Colour], reach: int, shared: int,
                 least: float) -> tuple[list[list[int]], int]:
    """The regions whose bands are a graded tone's: each pixel's region as rows of indices, -1 for none, and how
    many there are, largest first. `tone` is the blurred original, three bytes a pixel. A crossing, two
    neighbouring pixels of different inks, is soft if the original `reach` pixels behind each differs by less
    than `GRADE_SOFT` of what the two inks do: at an edge in the picture it differs by all of it. Two patches
    that share `shared` crossings, most of them soft, are one region; one counts if two inks or more each fill
    `GRADE_INK` of it and it covers `least` of the picture."""
    w, h = len(blocks[0]), len(blocks)
    label, ink, area = patches(blocks)
    far = lambda a, b: math.dist(a, b)
    met: dict[tuple[int, int], int] = {}
    gentle: dict[tuple[int, int], int] = {}
    for y in range(h):
        row, lab = blocks[y], label[y]
        for x in range(w):
            a = row[x]
            for dx, dy in ((1, 0), (0, 1)):
                x2, y2 = x + dx, y + dy
                if x2 >= w or y2 >= h or (b := blocks[y2][x2]) == a:
                    continue
                xa, ya, xb, yb = x - dx*reach, y - dy*reach, x2 + dx*reach, y2 + dy*reach
                if xa < 0 or ya < 0 or xb >= w or yb >= h:
                    continue
                p, q = 3*(ya*w + xa), 3*(yb*w + xb)
                one, other = lab[x], label[y2][x2]
                pair = (one, other) if one < other else (other, one)
                met[pair] = met.get(pair, 0) + 1
                if far(tone[p:p + 3], tone[q:q + 3]) < GRADE_SOFT*max(1, far(inks[a], inks[b])):
                    gentle[pair] = gentle.get(pair, 0) + 1
    group = {r: r for r in area}

    def find(a: int) -> int:
        while group[a] != a:
            group[a] = group[group[a]]
            a = group[a]
        return a
    for (a, b), n in met.items():
        if n >= shared and gentle.get((a, b), 0) >= GRADE_JOIN*n:
            group[find(b)] = find(a)
    held: dict[int, dict[int, int]] = {}
    for r, n in area.items():
        by = held.setdefault(find(r), {})
        by[ink[r]] = by.get(ink[r], 0) + n
    found = sorted(((sum(by.values()), g) for g, by in held.items()
                    if sum(by.values()) >= least*w*h and sum(n >= GRADE_INK*sum(by.values()) for n in by.values()) >= 2),
                   key=lambda v: (-v[0], v[1]))
    index = {g: i for i, (_, g) in enumerate(found)}
    return [[index.get(find(v), -1) for v in lab] for lab in label], len(found)


def shaded(inks: Sequence[Colour], stops: Sequence[tuple[float, int]], s: float) -> Colour:
    """A gradient's colour `s` along it: between the inks of the stops either side, and flat past its ends."""
    if s <= stops[0][0]:
        return inks[stops[0][1]]
    for (s0, k0), (s1, k1) in zip(stops, stops[1:]):
        if s <= s1:
            f = (s - s0)/(s1 - s0) if s1 > s0 else 0
            u, v = inks[k0], inks[k1]
            return (u[0] + (v[0] - u[0])*f, u[1] + (v[1] - u[1])*f, u[2] + (v[2] - u[2])*f)
    return inks[stops[-1][1]]


def upright(direction: tuple[float, float]) -> tuple[float, float] | None:
    """The axis a direction is within `GRADE_UPRIGHT` degrees of, if it is and isn't on it already."""
    dx, dy = direction
    axis = (0.0, math.copysign(1, dy)) if abs(dy) >= abs(dx) else (math.copysign(1, dx), 0.0)
    off = math.degrees(math.acos(min(1, abs(dx*axis[0] + dy*axis[1]))))
    return axis if 0 < off <= GRADE_UPRIGHT else None


def fitted_grade(points: Sequence[tuple[int, int, int, Colour]], inks: Sequence[Colour],
                 direction: tuple[float, float] | None = None
                 ) -> tuple[tuple[float, float], list[tuple[float, int]], float, float]:
    """One linear gradient for a region's pixels, each an x, a y, its ink and the original's colour there: its
    direction, the least squares slope of the original's grey on position; a stop for each ink that fills
    `GRADE_INK` of the region, how far along that direction it sits; and how far the original is, root mean
    square in RGB, from the bands and from the gradient. The stops start at the mean of each ink's pixels and are
    then moved, in turn and keeping their order, to where the gradient through them all is nearest the tone's
    profile along the direction: a narrow dark band above a wide flat one puts the wide one's stop at its near
    edge, not its middle."""
    n = len(points)
    grey = [.2126*c[0] + .7152*c[1] + .0722*c[2] for _, _, _, c in points]
    mx, my, mg = sum(p[0] for p in points)/n, sum(p[1] for p in points)/n, sum(grey)/n
    sxx, syy = sum((p[0] - mx)**2 for p in points), sum((p[1] - my)**2 for p in points)
    sxy = sum((p[0] - mx)*(p[1] - my) for p in points)
    sxg = sum((p[0] - mx)*(g - mg) for p, g in zip(points, grey))
    syg = sum((p[1] - my)*(g - mg) for p, g in zip(points, grey))
    det = sxx*syy - sxy*sxy
    a, b = ((sxg*syy - syg*sxy)/det, (syg*sxx - sxg*sxy)/det) if det else (0.0, 1.0)
    dx, dy = direction or (_unit(a, b) if a or b else (0.0, 1.0))
    along = [p[0]*dx + p[1]*dy for p in points]
    total: dict[int, float] = {}
    count: dict[int, int] = {}
    for (_, _, k, _), s in zip(points, along):
        total[k] = total.get(k, 0) + s
        count[k] = count.get(k, 0) + 1
    stops = sorted((total[k]/count[k], k) for k in count if count[k] >= GRADE_INK*n)
    shade = lambda placed, s: shaded(inks, placed, s)
    lo, hi = min(along), max(along)
    step = (hi - lo)/GRADE_BINS or 1
    tally = [[0.0, 0.0, 0.0, 0.0] for _ in range(GRADE_BINS)]
    for (_, _, _, c), s in zip(points, along):
        cell = tally[min(GRADE_BINS - 1, int((s - lo)/step))]
        cell[0] += 1
        cell[1] += c[0]
        cell[2] += c[1]
        cell[3] += c[2]
    profile = [(lo + (i + .5)*step, m, (r/m, g/m, b/m)) for i, (m, r, g, b) in enumerate(tally) if m]
    miss = lambda placed: sum(m*math.dist(c, shade(placed, s))**2 for s, m, c in profile)
    for _ in range(4):
        for i in range(len(stops)):
            low = stops[i - 1][0] if i else lo
            high = stops[i + 1][0] if i + 1 < len(stops) else hi
            tries = [low + (high - low)*j/24 for j in range(25)]
            best = min(tries, key=lambda s: miss([*stops[:i], (s, stops[i][1]), *stops[i + 1:]]))
            stops[i] = (best, stops[i][1])
    banded = math.sqrt(sum(math.dist(c, inks[k])**2 for _, _, k, c in points)/n)
    graded = math.sqrt(sum(math.dist(c, shade(stops, s))**2 for (_, _, _, c), s in zip(points, along))/n)
    return (dx, dy), stops, banded, graded


@dataclass(frozen=True)
class Grade:
    """A region drawn as one gradient: its layer's name, the block it is laid over (the lightest of its inks,
    which its pixels are given), its pixels and a little of the darker inks beside it, the two ends of the
    gradient in pixels and its stops, each an offset between the ends and the name of a block."""
    name: str
    over: int
    mask: tuple[bytes, ...]
    start: Point
    end: Point
    stops: tuple[tuple[float, str], ...]


def toned(art: Artwork, source: Path, w: int, h: int) -> bytes:
    """The rectified original at the blocks' size, blurred, three bytes a pixel: what a graded region is judged on."""
    blur = max(.5, GRADE_BLUR*w/1000)
    pw, ph, data = read_ppm(magick(*rectify(art, source), "-resize", f"{w}x{h}!", "-blur", f"0x{blur:g}",
                                   "-type", "TrueColor", "-depth", "8", "ppm:-"))
    return data


def graded(order: Sequence[tuple[str, str]], grid: Rows, tone: bytes, least: float
           ) -> tuple[list[bytearray], tuple[Grade, ...]]:
    """The regions of `grid` whose bands are a tone grading evenly, each as a `Grade`, and the grid with their
    pixels given their lightest ink, so the bands between them are traced no more. A region is graded if it
    covers `least` of the picture and one linear gradient is no further from the original than `GRADE_SLACK`
    times what its bands are. A patch of it that the gradient is `GRADE_LOST` times further from than its own ink
    is left out, to stay a band, and the gradient fitted again to the rest: the fit is a mean over the region,
    and a small shape in a wide sky doesn't move it. A gradient nearly straight down or across is drawn straight
    if that costs the fit little."""
    w, h = len(grid[0]), len(grid)
    inks: list[Colour] = [(c[0], c[1], c[2]) for c in (_hex(colour) for _, colour in order)]
    scaled = lambda size: max(1, round(size*w/1000))
    member, count = soft_regions(grid, tone, inks, scaled(GRADE_REACH), scaled(GRADE_SHARED), least)
    out = [bytearray(row) for row in grid]
    grades: list[Grade] = []
    grow = scaled(GRADE_GROW)
    label = patches(grid)[0] if count else []

    def sampled(r: int) -> list[tuple[int, int, int, Colour]]:
        return [(x, y, grid[y][x], (tone[3*(y*w + x)], tone[3*(y*w + x) + 1], tone[3*(y*w + x) + 2]))
                for y in range(0, h, GRADE_SAMPLE) for x in range(0, w, GRADE_SAMPLE) if member[y][x] == r]

    def fitted(points: Sequence[tuple[int, int, int, Colour]]
               ) -> tuple[tuple[float, float], list[tuple[float, int]], float, float]:
        free = fitted_grade(points, inks)
        if (axis := upright(free[0])) is not None:
            straight = fitted_grade(points, inks, axis)
            if straight[3] <= GRADE_SNAP*free[3]:
                return straight
        return free
    for r in range(count):
        if not (points := sampled(r)):
            continue
        (dx, dy), stops, banded, fit = fitted(points)
        if len(stops) < 2 or fit > GRADE_SLACK*banded:   # judged whole first: leaving its worst patches out
            continue                                     # would pass a sky with a cloud in it
        # each patch's distance from the original as its flat ink and as the gradient, squared and summed
        err: dict[int, list[float]] = {}
        for x, y, k, c in points:
            e = err.setdefault(label[y][x], [0.0, 0.0])
            e[0] += math.dist(c, inks[k])**2
            e[1] += math.dist(c, shaded(inks, stops, x*dx + y*dy))**2
        lost = {patch for patch, (flat, sloped) in err.items() if sloped > GRADE_LOST**2*max(flat, 1)}
        if lost:
            for y in range(h):
                row, lab = member[y], label[y]
                for x in range(w):
                    if row[x] == r and lab[x] in lost:
                        row[x] = -1
            if len(points := sampled(r))*GRADE_SAMPLE**2 < least*w*h:
                continue
            (dx, dy), stops, banded, fit = fitted(points)
        if len(stops) < 2 or stops[-1][0] <= stops[0][0] or fit > GRADE_SLACK*banded:
            continue
        over = min(k for _, k in stops)
        mask = [bytearray(w) for _ in range(h)]
        for y in range(h):
            for x in range(w):
                if member[y][x] == r:
                    out[y][x] = over
                    mask[y][x] = 1
        # grown a little under the darker inks beside it, which are laid later and cover the overlap: no sliver
        # of the flat ink shows where two fitted edges part
        for y in range(h):
            for x in range(w):
                if member[y][x] == r:
                    for yy in range(max(0, y - grow), min(h, y + grow + 1)):
                        for xx in range(max(0, x - grow), min(w, x + grow + 1)):
                            if out[yy][xx] > over and member[yy][xx] != r:
                                mask[yy][xx] = 1
        s0, s1 = stops[0][0], stops[-1][0]
        name = f"{order[stops[0][1]][0]}-{order[stops[-1][1]][0]}"
        taken = {g.name for g in grades} | {n for n, _ in order} | {v.name for v in OVERS}
        name = name if name not in taken else next(f"{name}-{i}" for i in itertools.count(2) if f"{name}-{i}" not in taken)
        grades.append(Grade(name, over, tuple(bytes(m) for m in mask), (s0*dx, s0*dy), (s1*dx, s1*dy),
                            tuple((round((s - s0)/(s1 - s0), 3), order[k][0]) for s, k in stops)))
    return out, tuple(grades)


def _line(art: Artwork, source: Path, order: Sequence[tuple[str, str]], grid: Rows) -> list[bytearray]:
    return key(art, source)


def _flecks(art: Artwork, source: Path, order: Sequence[tuple[str, str]], grid: Rows) -> list[bytearray]:
    names = [n for n, _ in order]
    return kept_over(key(art, source, light=True), grid, {names.index(n) for n in art.spray_over})


FOCUS_SPECK = 1.0   # the smallest patch of the line or the spray kept in a focus, over the least area the
#                     artwork has at a coarseness of 1


def focused(art: Artwork, rows: Rows) -> list[Box]:
    """The artwork's `focus` in a grid's pixels, if it is traced finer there (`focus_detail`); none if it isn't."""
    if art.focus_detail <= 1:
        return []
    kx, ky = len(rows[0])/art.frame[0], len(rows)/art.frame[1]
    return [(x0*kx, y0*ky, x1*kx, y1*ky) for x0, y0, x1, y1 in art.focus]


def filled(art: Artwork, rows: Rows, tolerance: float, min_area: float, least: float | None = None) -> str:
    """A mask's pixels as filled outlines, in the frame times `grid`: the one way a layer is traced so far. In the
    artwork's `focus` its edges are fitted `focus_detail` times closer, and a patch is kept from `least` pixels,
    `focus_detail` squared times smaller than `min_area` unless given."""
    fw, fh = art.frame[0]*art.grid, art.frame[1]*art.grid
    return trace(rows, 1, tolerance, min_area, fw/len(rows[0]), fh/len(rows), art.decimals,
                 focused(art, rows), art.focus_detail, least)


# ---------------- thin line: a stroke drawn along its middle ----------------

# A stroke of rain or hatching is two edges as an outline, and the first thing a coarser level smooths away. One
# that is long, thin and straight is drawn as a lens instead: two curves from end to end, four points in all.
# Lengths here are in thousandths of the mask's width.
STROKE_THIN = 3.0       # the widest a stroke may be, at the middle of its widths
STROKE_STEADY = 1.25    # and the most its width may vary, between its quartiles
STROKE_BEND = 1.5       # how far its middle may lie from the straight line between its ends
STROKE_TURN = -.7       # two runs that meet are one stroke if their directions' cosine is under this: within 45 degrees
STROKE_MET = 2          # a line that others end on at this many places is a rail or a wall, not a stroke
STROKE_LOOK = 5         # a run's direction where it meets another is taken to the pixel this many along
STROKE_LEAST = 1.5      # the narrowest a lens is drawn, in pixels of the mask: a thinner one hardly draws
STROKE_SWELL = 1.5      # a lens's width at its middle over its mean width: it covers two thirds of its box

type Pixel = tuple[int, int]
AROUND = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))


@dataclass(frozen=True)
class Stroke:
    """A straight stroke in a mask's pixels: its two ends and its mean width."""
    a: Point
    b: Point
    width: float


@dataclass(frozen=True)
class Strokes:
    """A mask's strokes, and the mask less the pixels that were theirs: what is still traced as outlines."""
    rest: tuple[bytes, ...]
    found: tuple[Stroke, ...]


def thinned(rows: Rows) -> list[bytearray]:
    """The mask thinned to a line a pixel wide, each shape keeping its ends and its joins (Zhang and Suen's)."""
    w, h = len(rows[0]), len(rows)
    on = {(x, y) for y in range(h) for x in range(w) if rows[y][x]}
    ring = ((0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1))
    changed = True
    while changed:
        changed = False
        for second in (False, True):
            gone = []
            for x, y in on:
                p = [(x + dx, y + dy) in on for dx, dy in ring]
                if not 2 <= sum(p) <= 6 or sum(1 for i in range(8) if not p[i] and p[(i + 1) % 8]) != 1:
                    continue
                if (p[0] and p[2] and p[6]) or (p[0] and p[4] and p[6]) if second else \
                        (p[0] and p[2] and p[4]) or (p[2] and p[4] and p[6]):
                    continue
                gone.append((x, y))
            if gone:
                on.difference_update(gone)
                changed = True
    out = [bytearray(w) for _ in range(h)]
    for x, y in on:
        out[y][x] = 1
    return out


def to_edge(rows: Rows) -> list[list[float]]:
    """Each of the mask's pixels' distance to the nearest pixel outside it, 0 outside: a chamfer distance, in two
    passes. Beyond the picture's edge counts as outside."""
    w, h = len(rows[0]), len(rows)
    far = float(w + h)
    d = [[far if v else 0.0 for v in row] for row in rows]
    diagonal = math.sqrt(2)
    for ys, xs, step in ((range(h), range(w), -1), (range(h - 1, -1, -1), range(w - 1, -1, -1), 1)):
        for y in ys:
            row, beside = d[y], d[y + step] if 0 <= y + step < h else None
            for x in xs:
                if not row[x]:
                    continue
                inside = 0 <= x + step < w
                best = min(row[x], (row[x + step] if inside else 0) + 1, (beside[x] if beside else 0) + 1)
                if beside:
                    if inside:
                        best = min(best, beside[x + step] + diagonal)
                    if 0 <= x - step < w:
                        best = min(best, beside[x - step] + diagonal)
                row[x] = best
    return d


def branches(skeleton: Rows) -> list[list[Pixel]]:
    """A thinned mask as runs of pixels, each from an end or a join to the next, and each loop with neither. An
    end is a pixel with one neighbour and a join one with three or more."""
    w, h = len(skeleton[0]), len(skeleton)
    on = lambda x, y: 0 <= x < w and 0 <= y < h and skeleton[y][x]

    def around(x: int, y: int) -> list[Pixel]:
        found = [(x + dx, y + dy) for dx, dy in AROUND if on(x + dx, y + dy)]
        # a diagonal neighbour reached through a straight one is not a second way out
        straight = {(p, q) for p, q in found if p == x or q == y}
        return [(p, q) for p, q in found if (p, q) in straight or not ((p, y) in straight or (x, q) in straight)]
    degree = {(x, y): len(around(x, y)) for y in range(h) for x in range(w) if skeleton[y][x]}
    nodes = {p for p, n in degree.items() if n != 2}
    seen: set[tuple[Pixel, Pixel]] = set()

    def walk(start: Pixel, onward: Pixel) -> list[Pixel]:
        run = [start, onward]
        seen.update({(start, onward), (onward, start)})
        before, here = start, onward
        while here not in nodes:
            ways = [p for p in around(*here) if p != before]
            if not ways:
                break
            before, here = here, ways[0]
            if here == run[0] and here not in nodes:
                run.append(here)
                break
            seen.update({(before, here), (here, before)})
            run.append(here)
        return run
    out = [walk(node, onward) for node in sorted(nodes) for onward in around(*node) if (node, onward) not in seen]
    done = {p for run in out for p in run}
    for p, n in sorted(degree.items()):   # what is left is loops with no end and no join
        if n == 2 and p not in done:
            run = walk(p, around(*p)[0])
            done.update(run)
            out.append(run)
    return out


def followed(runs: Sequence[list[Pixel]], spur: float = 0) -> list[tuple[list[Pixel], bool]]:
    """Runs joined where one carries straight on into another, so a stroke is followed through the strokes that
    cross it: at each meeting point the two whose directions are most nearly opposite are joined first, if
    their cosine is under `STROKE_TURN`. With each, whether it holds other line together: other runs end on it at
    `STROKE_MET` places or more along its length, as posts do on a rail and joints on a wall, where a stroke of
    rain is crossed, or forks once. A run under `spur` pixels long with a free end doesn't count as one: the
    thinning leaves such spurs on any stroke."""
    ends: dict[Pixel, list[tuple[int, int]]] = {}
    for i, run in enumerate(runs):
        if len(run) > 1 and run[0] != run[-1]:
            ends.setdefault(run[0], []).append((i, 0))
            ends.setdefault(run[-1], []).append((i, 1))

    def leaving(i: int, end: int) -> Point:
        run = runs[i]
        a = run[-1] if end else run[0]
        b = run[max(-STROKE_LOOK - 1, -len(run))] if end else run[min(STROKE_LOOK, len(run) - 1)]
        return _unit(b[0] - a[0], b[1] - a[1])
    link: dict[tuple[int, int], tuple[int, int]] = {}
    branched: set[tuple[int, int]] = set()   # the ends that carry on where another run stops
    for meets in ends.values():
        ways = {u: leaving(*u) for u in meets}
        pairs = sorted((ways[u][0]*ways[v][0] + ways[u][1]*ways[v][1], u, v)
                       for k, u in enumerate(meets) for v in meets[k + 1:] if u[0] != v[0])
        for cosine, u, v in pairs:
            if cosine > STROKE_TURN:
                break
            if u not in link and v not in link:
                link[u], link[v] = v, u
        solid = [u for u in meets if not (len(runs[u[0]]) < spur and len(ends[runs[u[0]][0 if u[1] else -1]]) == 1)]
        if any(u not in link for u in solid):
            branched.update(u for u in meets if u in link)
    out: list[tuple[list[Pixel], bool]] = []
    done: set[int] = set()

    def chain(i: int, end: int) -> None:
        path: list[Pixel] = []
        touched = 0
        while i not in done:
            done.add(i)
            run = runs[i][::-1] if end else runs[i]
            path += run[1:] if path else run
            onward = link.get((i, 1 - end))
            if onward is None:
                break
            touched += (i, 1 - end) in branched
            i, end = onward
        out.append((path, touched >= STROKE_MET))
    for i in range(len(runs)):   # from each run with a free end, then whatever rings of runs are left
        if i not in done and ((i, 0) not in link or (i, 1) not in link):
            chain(i, 0 if (i, 0) not in link else 1)
    for i in range(len(runs)):
        if i not in done:
            chain(i, 0)
    return out


def nearest_run(mask: Rows, runs: Sequence[Sequence[Pixel]]) -> list[list[int]]:
    """Each of the mask's pixels' run: the one nearest it, going through the mask's pixels only. -1 outside."""
    w, h = len(mask[0]), len(mask)
    own = [[-1]*w for _ in range(h)]
    front: list[Pixel] = []
    for i, run in enumerate(runs):
        for x, y in run:
            if own[y][x] < 0:
                own[y][x] = i
                front.append((x, y))
    while front:
        onward = []
        for x, y in front:
            for dx, dy in AROUND:
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and 0 <= yy < h and mask[yy][xx] and own[yy][xx] < 0:
                    own[yy][xx] = own[y][x]
                    onward.append((xx, yy))
        front = onward
    return own


def crossing(s: Stroke, t: Stroke) -> bool:
    """Whether two strokes' middles cross or touch. Their widths aren't looked at: two lenses side by side may
    still overlap at their middles by a fraction of a pixel."""
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = s.a, s.b, t.a, t.b
    if max(ax, bx) < min(cx, dx) or max(cx, dx) < min(ax, bx) or max(ay, by) < min(cy, dy) or max(cy, dy) < min(ay, by):
        return False
    side = lambda px, py, qx, qy, rx, ry: (qx - px)*(ry - py) - (qy - py)*(rx - px)
    return (side(ax, ay, bx, by, cx, cy)*side(ax, ay, bx, by, dx, dy) <= 0
            and side(cx, cy, dx, dy, ax, ay)*side(cx, cy, dx, dy, bx, by) <= 0)


def strokes(art: Artwork, mask: Rows) -> Strokes | None:
    """The mask's long, thin, straight strokes, and the mask without them. The mask is thinned to its middle,
    the middle followed through its crossings, and a run taken as a stroke if it is `key_stroke` long from end
    to end, nowhere further than `STROKE_BEND` from the line between its ends, no wider than `STROKE_THIN`,
    steady in width, and not a line that others end on (`followed`). Of two such strokes that cross, the longer
    is taken and the other stays an outline: lenses are filled even-odd with the layer's outlines, and two that
    overlapped would cut a hole in each other. A stroke's pixels, those nearer its middle than any other run's,
    leave the mask, and their count gives the lens its width, so it covers what the stroke did. None if
    `key_stroke` is 0 or nothing is found."""
    if not art.key_stroke:
        return None
    w = len(mask[0])
    per = w/1000
    parts = branches(thinned(mask))
    traced = followed(parts, STROKE_THIN*per)
    runs = [run for run, _ in traced]
    edge = to_edge(mask)
    own = nearest_run(mask, runs)
    owned = [0]*len(runs)
    for row in own:
        for i in row:
            if i >= 0:
                owned[i] += 1
    fit: list[tuple[float, int, Stroke]] = []
    for i, run in enumerate(runs):
        (ax, ay), (bx, by) = run[0], run[-1]
        chord = math.hypot(bx - ax, by - ay)
        if not chord or chord < art.key_stroke*per:
            continue
        if traced[i][1]:   # it holds other line together: a lens's points would part it from them
            continue
        if max(abs((x - ax)*(by - ay) - (y - ay)*(bx - ax)) for x, y in run) > STROKE_BEND*per*chord:
            continue
        widths = sorted(2*edge[y][x] - .5 for x, y in run)   # a pixel's distance is to the next pixel's middle
        n = len(widths)
        if widths[n//2] > STROKE_THIN*per or widths[3*n//4] - widths[n//4] > STROKE_STEADY*per:
            continue
        width = min(STROKE_THIN*per, max(STROKE_LEAST/STROKE_SWELL, owned[i]/chord))
        fit.append((chord, i, Stroke((ax + .5, ay + .5), (bx + .5, by + .5), width)))
    found: dict[int, Stroke] = {}
    for _, i, stroke in sorted(fit, key=lambda v: (-v[0], v[1])):   # the longest first
        if not any(crossing(stroke, other) for other in found.values()):
            found[i] = stroke
    if not found:
        return None
    rest = tuple(bytes(0 if k in found else v for v, k in zip(row, mine)) for row, mine in zip(mask, own))
    return Strokes(rest, tuple(found[i] for i in sorted(found)))


def lens(stroke: Stroke, sx: float = 1, sy: float = 1, decimals: int = 1) -> str:
    """A stroke as a closed subpath of two quadratic curves, a point at each end and `STROKE_SWELL` times its
    mean width at the middle, written as `path_data` writes an outline, to go in the same layer's path. Nothing
    if rounding leaves it no width or no length."""
    k = 10**decimals
    snap = lambda x, y: (round(x*sx*k), round(y*sy*k))
    (ax, ay), (bx, by) = stroke.a, stroke.b
    length = math.hypot(bx - ax, by - ay) or 1
    # a quadratic curve reaches half as far from its chord as its control point lies
    reach = STROKE_SWELL*stroke.width/length
    nx, ny = -(by - ay)*reach, (bx - ax)*reach
    mx, my = (ax + bx)/2, (ay + by)/2
    (x0, y0), (x1, y1) = snap(ax, ay), snap(bx, by)
    (px, py), (qx, qy) = snap(mx + nx, my + ny), snap(mx - nx, my - ny)
    dx, dy = x1 - x0, y1 - y0
    if not (dx or dy) or not ((px - x0)*dy - (py - y0)*dx or (qx - x0)*dy - (qy - y0)*dx):
        return ""
    numbers = (px - x0, py - y0, dx, dy, qx - x1, qy - y1, -dx, -dy)
    return ("M" + _joined([_number(x0, decimals), _number(y0, decimals)])
            + "q" + _joined([_number(v, decimals) for v in numbers]) + "z")


@dataclass(frozen=True)
class Over:
    """A layer laid over the blocks: where its ink and its pixels come from, and how they are traced. A new way
    to draw part of a picture is an entry in `OVERS`, not a branch in `pixels`, `layers` and `pictures`."""
    name: str                                      # the layer's name in a trace's file
    ink: str                                       # the entry's setting that holds its colour; None there is no layer
    mask: Callable[[Artwork, Path, Sequence[tuple[str, str]], Rows], list[bytearray]]   # its pixels, 0 or 1
    tolerance: str                                 # the two of `Sizes` it is traced at
    min_area: str
    traced: Callable[[Artwork, Rows, float, float, float | None], str]   # its mask as path data, and the least
    #                                                area of a patch in the artwork's `focus`
    picture: str                                   # its mask's file among `--stages`' pictures
    strokes: Callable[[Artwork, Rows], Strokes | None] | None = None   # the strokes taken out of its mask first


OVERS = (Over("line", "line", _line, "key_tolerance", "key_min_area", filled, "3-key.ppm", strokes),
         Over("spray", "spray", _flecks, "key_tolerance", "spray_min_area", filled, "3-spray.ppm"))   # bottom up


@dataclass(frozen=True)
class Pixels:
    """An artwork's pixels sorted into blocks and the layers over them (the line, the flecks), by ImageMagick or
    kento: the same at every level of detail."""
    order: tuple[tuple[str, str], ...]            # the blocks in the order they are laid
    blocks: tuple[bytes, ...]                     # each pixel's block, as its index in `order`
    masks: tuple[tuple[str, tuple[bytes, ...]], ...] = ()   # each of `OVERS` the artwork has, by name: 0 or 1
    grades: tuple[Grade, ...] = ()                # the regions drawn as a gradient, their pixels in `blocks`
    #                                               given the block each is laid over
    strokes: tuple[tuple[str, Strokes], ...] = ()   # the strokes found in a mask, by its name, and what is left
    grids: Path | None = None                     # with kento's fitter, the folder the grids are kept in for it,
    #                                               their settings beside them: then `document` is kento's

    def mask(self, name: str) -> tuple[bytes, ...] | None:
        return dict(self.masks).get(name)

    def stroked(self, name: str) -> Strokes | None:
        return dict(self.strokes).get(name)


def pixels(art: Artwork, source: Path, engine: str = "magick", fitter: str = "python", work: Path | None = None,
           read: bool = False) -> Pixels:
    """An artwork's pixels sorted by `engine`, to be traced by `fitter`. kento's fitter traces the grids in a
    folder, `work`, where kento's pixels are left or ImageMagick's written, and Python reads them only if `read`
    (for the pictures of `--stages`, or a bench's line): its own fitter always does."""
    if fitter not in FITTERS:
        raise ValueError(f"no fitter {fitter!r}; there are {', '.join(FITTERS)}")
    if fitter == "kento":
        if work is None:
            raise ValueError("kento's fitter traces the grids in a folder: give pixels one")
        curves_refused(art)
    else:
        work, read = None, True
    if engine == "kento":
        order, grid, found_masks = through_kento(art, source, work, read)
    else:
        order, grid, found_masks = sorted_pixels(art, source, engine)
        if work is not None:
            kept_grids(art, work, order, grid, found_masks)
        if not read:
            grid, found_masks = [], {}
    frozen = lambda rows: tuple(bytes(r) for r in rows)
    masks = tuple((name, frozen(rows)) for name, rows in found_masks.items())
    grades: tuple[Grade, ...] = ()
    if art.grade:   # after the masks, which are kept to the blocks as they were mapped
        grid, grades = graded(order, grid, toned(art, source, len(grid[0]), len(grid)), art.grade/100)
    found = tuple((over.name, taken) for over in OVERS for name, mask in masks
                  if over.strokes and name == over.name and (taken := over.strokes(art, mask)))
    return Pixels(tuple(order), frozen(grid), masks, grades, found, work)


def layers(art: Artwork, px: Pixels) -> list[dict[str, Any]]:
    """The artwork's layers from the bottom up, each a name, a fill and its path data, in the frame times `grid`:
    the paper, each block (covering every later block too, so no gap opens between two fitted edges), then each
    of `OVERS` the work has, the key block's line and the spray. A graded region's layer comes straight after
    the block it is laid over, and has a `grade` where the others have a `fill`: the gradient's two ends and its
    stops, each an offset and the name of the block whose ink it takes."""
    fw, fh = art.frame[0]*art.grid, art.frame[1]*art.grid
    out: list[dict[str, Any]] = []
    sx, sy = fw/len(px.blocks[0]), fh/len(px.blocks)
    size = sizes(art)
    boxes = focused(art, px.blocks)
    finest = sizes(dataclasses.replace(art, coarseness=1))
    for level in range(len(px.order)):
        name, colour = px.order[level]
        out.append({"name": name, "fill": colour, "d": f"M0 0h{fw}v{fh}h-{fw}z" if level == 0 else
                    trace(px.blocks, level, size.tolerance, size.min_area, sx, sy, art.decimals, boxes, art.focus_detail)})
        for g in px.grades:
            if g.over == level:
                ends = {"from": [round(g.start[0]*sx), round(g.start[1]*sy)], "to": [round(g.end[0]*sx), round(g.end[1]*sy)]}
                out.append({"name": g.name, "d": filled(art, g.mask, size.tolerance, size.min_area),
                            "grade": {**ends, "stops": [[at if at % 1 else int(at), ink] for at, ink in g.stops]}})
    for over in OVERS:
        ink, mask = getattr(art, over.ink), px.mask(over.name)
        if ink and mask:
            taken = px.stroked(over.name)   # its strokes are the same at every level: a lens is four points
            # in a focus the line keeps a patch a level would drop, down to a share of what its finest trace
            # keeps: under that they are specks, and a forehead shows them first
            least = max(getattr(size, over.min_area)/(art.focus_detail*art.focus_detail), getattr(finest, over.min_area)*FOCUS_SPECK)
            d = over.traced(art, taken.rest if taken else mask, getattr(size, over.tolerance), getattr(size, over.min_area),
                            least)
            if taken:
                mx, my = fw/len(mask[0]), fh/len(mask)
                d += "".join(lens(s, mx, my, art.decimals) for s in taken.found)
            out.append({"name": over.name, "fill": ink, "d": d})
    return out


def document(art: Artwork, px: Pixels) -> str:
    """The traced artwork as the JSON text the renderer reads. A file that says no `version` is version 1, which
    this is: a frame and layers of filled paths. A file that holds more says so, and an older renderer refuses
    it: one with a graded layer is version 2. The fitter is kento if the pixels keep their grids for it."""
    if px.grids is not None:
        return kento_document(art, px)
    laid = layers(art, px)
    version = {"version": 2} if any("grade" in v for v in laid) else {}
    data = {**version, "width": art.frame[0]*art.grid, "height": art.frame[1]*art.grid, "layers": laid}
    return json.dumps(data, separators=(",", ":")) + "\n"


def within(art: Artwork, px: Pixels, budget: int, steps: int = 7, finest: float = 1.0) -> tuple[str, float]:
    """The finest trace of at most `budget` bytes, and how many times coarser than the artwork's own settings it
    is: found by halving the range from `finest` times those settings (as fine as they are, unless told finer)
    to eight times coarser."""
    lo, hi = finest, 8.0
    best = document(coarser(art, hi), px)
    if len(best) > budget:
        raise SystemExit(f"{art.name} can't be traced in {budget} bytes: the coarsest trace is {len(best)}")
    text = document(coarser(art, lo), px) if lo != 1 else document(art, px)
    if len(text) <= budget:
        return text, lo
    by = hi
    for _ in range(steps):
        mid = math.sqrt(lo*hi)   # correctly rounded everywhere, where `**.5` is the platform's `pow`
        text = document(coarser(art, mid), px)
        if len(text) <= budget:
            best, by, hi = text, mid, mid
        else:
            lo = mid
    return best, by


def budget(art: Artwork, level: str) -> int:
    """What a level may weigh, in bytes: the entry's own budget for it, or the one every artwork has."""
    return round({**BUDGETS, **art.budgets}[level]*1000)


@dataclass(frozen=True)
class Found:
    """A level as `--levels` found it: how coarse, on what grid, what it weighs, and its score if it was scored."""
    level: str
    coarseness: float
    grid: int
    size: int
    structure: float | None = None


def _up(by: float) -> float:
    """A coarseness to two decimals, never finer than the one found: what an entry is given must still fit."""
    return math.ceil(round(by*100, 6))/100


def found_levels(art: Artwork, px: Pixels, structure: Callable[[str], float]) -> list[Found]:
    """Each level's coarseness, from what it may weigh (`budget`). `high` starts at the artwork's own tolerances,
    the finest its kind is drawn: over its budget it is coarsened to fit, and under it goes finer only if the
    trace at the budget is better by more than two builds differ (`structure` scores a trace's text), so a
    simple picture doesn't spend bytes for nothing. Each other level is its step coarser than `high` (`STEPS`),
    or coarser still if its budget needs it. A level that can't fit at eight times its step ends the run, as
    `within` does."""
    def traced(level: str, by: float) -> tuple[Artwork, str]:
        at = dataclasses.replace(art, grid=GRIDS[level], coarseness=by)
        return at, document(at, px)
    def kept(level: str, by: float) -> tuple[float, str]:
        """The level at the coarseness found, rounded up, and its trace: a rounded one can weigh a little more
        than the one `within` found, so it is stepped up until it fits."""
        for step in range(100):
            text = traced(level, by)[1]
            if len(text) <= budget(art, level):
                return by, text
            by = _up(by + .01)
        raise SystemExit(f"{art.name}'s {level} can't be traced in {budget(art, level)} bytes: at {by:g} times "
                         f"as coarse it is still {len(text)}")
    out = []
    at, text = traced("high", 1)
    high = 1.0
    if len(text) > budget(art, "high"):
        high, text = kept("high", _up(within(at, px, budget(art, "high"))[1]))
    else:
        finer, by = within(at, px, budget(art, "high"), finest=FINER)
        if by < 1 and structure(text) - structure(finer) > STRUCTURE_BAR:
            high, text = kept("high", _up(by))
    out.append(Found("high", high, GRIDS["high"], len(text), structure(text)))
    for level in ("medium", "low", "rough"):
        step = _up(STEPS[level]*high)
        at, text = traced(level, step)
        if len(text) > budget(art, level):
            step, text = kept(level, _up(step*within(at, px, budget(art, level))[1]))
        out.append(Found(level, step, GRIDS[level], len(text)))
    return out[::-1]


def levels_block(found: Sequence[Found]) -> str:
    """The levels found, as an entry writes them."""
    lines = [f'    "{f.level}": dict(grid={f.grid}, coarseness={f.coarseness:g}),   # {f.size:,} bytes'
             + ("" if f.structure is None else f", structure {f.structure:.4f}") for f in found]
    return "levels={\n" + "\n".join(lines) + "\n},"


def target(art: Artwork, level: str) -> Path:
    return ART / f"{art.name}.{level}.trace.json.gz"


def packed(text: str) -> bytes:
    """A trace's JSON as its file holds it: gzipped, with no timestamp, so the same text packs alike each time."""
    return gzip.compress(text.encode(), compresslevel=9, mtime=0)


def committed(path: Path) -> str | None:
    """The JSON in a trace's file, or None without one or with one that doesn't unpack, which a fresh trace
    then replaces."""
    try:
        return gzip.decompress(path.read_bytes()).decode() or None   # an empty file unpacks to nothing
    except (OSError, EOFError, zlib.error, UnicodeDecodeError):
        return None


def write(path: Path, text: str) -> bool:
    """Write a trace's file, unless it already holds this text: another zlib packs the same text to other bytes,
    and a file that says nothing new shouldn't change. Whether it was written."""
    if committed(path) == text:
        return False
    part = path.with_name(path.name + ".part")   # written whole, then moved: a stopped run leaves no half file
    part.write_bytes(packed(text))
    part.replace(path)
    return True


def report(path: Path, text: str) -> str:
    digest = hashlib.sha256(text.encode()).hexdigest()
    return f"{path.name}: {len(text):,} bytes, SHA-256 `{digest}`"


# ---------------- stage 8, check ----------------

CLOSE = .03   # how far apart a committed trace and a fresh one may be and still pass a check

def apart(old: str | None, new: str) -> float | None:
    """How far a committed trace's text is from a fresh one's: 0 only for the same text, else the larger of two
    shares, the path data whose length differs, layer by layer, and the sub-paths whose number does. None when
    they aren't one picture's layers (another frame, other inks or another order, or a file of another version,
    whose layers hold other things) or `old` isn't a trace at all.
    Another build of ImageMagick maps a few pixels to another ink, which moves an edge here and drops a small
    patch there: under two parts in a hundred on the fifteen artworks measured. A changed setting moves far more.
    It measures sizes and counts, not coordinates: two texts of the same sizes are the least distance apart."""
    if old == new:
        return 0.0
    try:
        a, b = json.loads(old or ""), json.loads(new)
        if (a["width"], a["height"]) != (b["width"], b["height"]) or a.get("version", 1) != b.get("version", 1):
            return None
        # a graded layer has no fill: the inks its stops name stand for one. Its ends and offsets are
        # coordinates, which another build moves as it moves an edge
        mine, fresh = ([(str(layer["name"]), str(layer["fill"] if "grade" not in layer else
                                                 [ink for _, ink in layer["grade"]["stops"]]),
                         str(layer["d"])) for layer in doc["layers"]] for doc in (a, b))
    except (ValueError, TypeError, KeyError, IndexError):
        return None
    if [v[:2] for v in mine] != [v[:2] for v in fresh]:
        return None
    chars = sum(abs(len(x[2]) - len(y[2])) for x, y in zip(mine, fresh))/max(1, sum(len(x[2]) for x in mine))
    paths = (sum(abs(x[2].count("M") - y[2].count("M")) for x, y in zip(mine, fresh))
             /max(1, sum(x[2].count("M") for x in mine)))
    return max(chars, paths, sys.float_info.min)


def passed(far: float | None, exact: bool = False) -> bool:
    """Whether a level whose committed file is `far` from a fresh trace passes a check. ImageMagick's builds sort a
    few pixels differently, so with its pixels a close trace passes. kento gives the same bytes on every platform,
    so with its pixels (`exact`) only the same text does."""
    return far is not None and (far == 0 if exact else far <= CLOSE)


def verdict(far: float | None, exact: bool = False) -> str:
    """What a check says of a level whose committed file is `far` from a fresh trace, `exact` as in `passed`."""
    if far is None:
        return "differs from a fresh trace: not the same version, frame and inks"
    if far == 0:
        return "up to date"
    if exact:   # nothing is close when the same pixels must give the same text
        apart_by = "the same sizes, other coordinates" if far == sys.float_info.min else f"{far:.2%} apart"
        return f"differs from a fresh trace: {apart_by}, where kento's pixels give the same text"
    if far == sys.float_info.min:
        return "close to a fresh trace: the same sizes, other coordinates"
    return f"{'close to' if passed(far) else 'differs from'} a fresh trace: {far:.2%} apart"


def compared(art: Artwork, px: Pixels) -> list[tuple[Path, str | None, str]]:
    """Each level's committed file, the text it holds (None if there is none) and a fresh trace's text."""
    return [(target(art, level), committed(target(art, level)), document(at_level(art, level), px))
            for level in LEVELS]


def check(art: Artwork, px: Pixels) -> list[tuple[Path, float | None]]:
    """Each level's committed file, and how far it is from a fresh trace (`apart`)."""
    return [(path, apart(old, new)) for path, old, new in compared(art, px)]


DIFF_SCALE = 2           # a diff picture's panes, in pixels a frame unit: a 400-wide frame draws 800 wide
DIFF_FADE = .7           # how far toward white an unchanged pixel of the difference pane is faded
DIFF_MARK = b"\xe0\x10\x2f"   # a changed pixel of the difference pane: red, which no faded pixel can be


def diff_size(text: str) -> tuple[int, int]:
    """The size a diff picture's panes are drawn at, from a trace's frame."""
    data = json.loads(text)
    return round(float(data["width"])*DIFF_SCALE), round(float(data["height"])*DIFF_SCALE)


def drawn_pixels(text: str, w: int, h: int) -> bytes:
    """A trace drawn at w by h with rsvg-convert, three bytes a pixel, row by row."""
    rsvg = shutil.which("rsvg-convert")
    if rsvg is None:
        raise SystemExit("--diffs needs rsvg-convert, from librsvg: brew install librsvg")
    png = subprocess.run([rsvg, "-w", str(w), "-h", str(h)], check=True, capture_output=True,
                         input=svg(text).encode()).stdout
    # rsvg keeps the frame's shape, which may round a pixel off w by h
    return read_ppm(magick("png:-", "-alpha", "off", "-resize", f"{w}x{h}!", "-depth", "8", "ppm:-", given=png))[2]


def difference_pixels(old: bytes, new: bytes) -> tuple[bytes, int]:
    """The difference pane between two pictures of the same size, three bytes a pixel: `old` faded toward white
    where the two are the same, `DIFF_MARK` where they aren't. And how many pixels differ. Any change counts, an
    antialiased edge's included: the same path data in the same inks draws the same pixels, so a changed pixel is
    a moved edge or another colour."""
    out = bytearray(len(old))
    changed = 0
    for k in range(0, len(old), 3):
        if old[k:k + 3] == new[k:k + 3]:
            out[k:k + 3] = bytes(v + round((255 - v)*DIFF_FADE) for v in old[k:k + 3])
        else:
            out[k:k + 3] = DIFF_MARK
            changed += 1
    return bytes(out), changed


def diff_picture(old: str, new: str, png: Path) -> float:
    """Write the committed trace `old`, the fresh trace `new` and the difference between them side by side as
    `png`, each pane at the committed frame's size times `DIFF_SCALE`, and return the share of pixels that differ."""
    w, h = diff_size(old)
    a, b = drawn_pixels(old, w, h), drawn_pixels(new, w, h)
    pane, changed = difference_pixels(a, b)
    header = b"P6\n%d %d\n255\n" % (w, h)
    png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        panes = []
        for name, pixels in (("old", a), ("new", b), ("diff", pane)):
            path = Path(tmp) / f"{name}.ppm"
            path.write_bytes(header + pixels)
            panes.append(str(path))
        magick(*panes, "-bordercolor", "#FFFFFF", "-border", "8", "+append", str(png))
    return changed/(w*h)


def drawable(text: str) -> bool:
    """Whether a committed file's text reads as a trace: a frame above 0 and layers `svg` takes. rsvg-convert may
    still refuse the SVG it makes (`pictured`)."""
    try:
        w, h = diff_size(text)
        svg(text)
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
        return False
    return w > 0 and h > 0


def pictured(old: str, new: str, png: Path) -> str:
    """Draw the diff picture of a committed trace `old` and a fresh one `new` as `png` (`diff_picture`), and say
    what came of it. A picture is only ever a report: one that can't be drawn says why, and never changes a
    check's verdict."""
    if not drawable(old):
        return "no picture: the committed file isn't a trace"
    if diff_size(old) != diff_size(new):   # one stretched over the other would differ everywhere
        return "no picture: the committed trace has another frame"
    try:
        share = diff_picture(old, new, png)
    except subprocess.CalledProcessError as e:
        return f"no picture: {Path(str(e.cmd[0])).name} failed: {e.stderr.decode(errors='replace').strip()[:200]}"
    except OSError as e:
        return f"no picture: {e}"
    return f"{share:.2%} of pixels differ: {png}"


def diff_name(path: Path) -> str:
    """A diff picture's file name, from its committed trace's: `great-wave.high.diff.png`."""
    return path.name.removesuffix(".trace.json.gz") + ".diff.png"


# ---------------- stage 1, source ----------------

PLAIN = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/._-+ ")

def source(art: Artwork, given: Path | None, cache: Path) -> Path:
    """The original's file, the one given, one already in `cache` (named by the first sixteen characters of its
    SHA-256) or one downloaded into it, refused unless its SHA-256 matches. A file in `cache` that doesn't match
    is passed over, and replaced by the download if it has the download's name.
    `given` is a path and nothing else: one whose name ImageMagick could read as more than a file (a coder such as
    `msl:`, a frame such as `[0]`) is copied into `cache` under a plain name first."""
    if given is None and art.path:
        given = Path(art.path)
    sha = lambda data: hashlib.sha256(data).hexdigest()
    if given is not None:
        path = given.expanduser().resolve()
        if not path.is_file():
            raise SystemExit(f"{given} isn't a file: --source takes the original's path")
        data = path.read_bytes()
        if sha(data) != art.sha256:
            raise SystemExit(f"{path} isn't {art.name}'s original: its SHA-256 is {sha(data)}, not {art.sha256}")
    else:
        # a file kept under the hash's first characters is used if it is the original: one that isn't (a download
        # cut short, a copy of something else) is passed over, and a fresh download takes its place
        kept = [p for p in sorted(cache.glob(f"{art.sha256[:16]}*")) if p.is_file()] if len(art.sha256) == 64 else []
        found = next(((p, d) for p, d in ((p, p.read_bytes()) for p in kept) if sha(d) == art.sha256), None)
        if found:
            path, data = found
        elif not art.url:
            if kept:
                raise SystemExit(f"{kept[0]} isn't {art.name}'s original: its SHA-256 is {sha(kept[0].read_bytes())}, "
                                 f"not {art.sha256}")
            raise SystemExit(f"{art.name}'s original isn't published: give its file with --source, or keep it in the "
                             f"--originals folder under a name that starts {art.sha256[:16]}")
        else:
            suffix = Path(art.url).suffix if Path(art.url).suffix[1:].isalnum() else ""
            path = cache / f"{art.sha256[:16]}{suffix}"
            data = downloaded(art.url, art.sha256, path, f"{art.name}'s original")
    if not set(str(path)) <= PLAIN:
        suffix = path.suffix if path.suffix[1:].isalnum() else ""
        path = cache / f"{art.sha256[:16]}{suffix}"
        path.write_bytes(data)
    return path


def downloaded(url: str, sha256: str, path: Path, what: str) -> bytes:
    """The file at `url`, kept at `path`, refused unless its SHA-256 is `sha256`: `what` it should be says why."""
    print(f"downloading {url}", file=sys.stderr)
    request = urllib.request.Request(url, headers={"User-Agent": "comicspec-trace-art"})
    with urllib.request.urlopen(request, timeout=120) as response:
        data = response.read()
    found = hashlib.sha256(data).hexdigest()
    if found != sha256:   # checked before it is kept: a wrong file never lands in the folder
        raise SystemExit(f"{url} isn't {what}: its SHA-256 is {found}, not {sha256}")
    # written whole, then moved: two runs at once may want one file, and neither reads half of it
    part = path.with_name(f".{path.name}.{os.getpid()}.part")
    try:
        part.write_bytes(data)
        part.replace(path)
    finally:
        part.unlink(missing_ok=True)
    return data


# ---------------- the stages' pictures ----------------

def ppm(rows: Rows, colours: Sequence[str]) -> bytes:
    """Rows of colour indices as a binary PPM."""
    inks = [_hex(c) for c in colours]
    return b"P6\n%d %d\n255\n" % (len(rows[0]), len(rows)) + b"".join(inks[v] for row in rows for v in row)


def svg(text: str) -> str:
    """A trace's JSON text as a standalone SVG, drawn as the renderer draws it."""
    data = json.loads(text)
    inks = {v["name"]: v["fill"] for v in data["layers"] if "fill" in v}
    paths = ""
    for i, v in enumerate(data["layers"]):
        fill = v.get("fill")
        if "grade" in v:   # a gradient between the inks its stops name
            g = v["grade"]
            stops = "".join(f'<stop offset="{at}" stop-color="{inks[ink]}"/>' for at, ink in g["stops"])
            paths += (f'<linearGradient id="g{i}" gradientUnits="userSpaceOnUse" x1="{g["from"][0]}" '
                      f'y1="{g["from"][1]}" x2="{g["to"][0]}" y2="{g["to"][1]}">{stops}</linearGradient>')
            fill = f"url(#g{i})"
        paths += f'<path d="{v["d"]}" fill="{fill}" fill-rule="evenodd"/>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {data["width"]} {data["height"]}">'
            f"{paths}</svg>\n")


def pictures(art: Artwork, px: Pixels) -> dict[str, bytes | str]:
    """What each stage after `rectify` made, by file name: the blocks as a PPM in their own colours, each mask
    over them (the line, the flecks) as a PPM in black on white, and each level's trace as an SVG."""
    out: dict[str, bytes | str] = {"2-quantise.ppm": ppm(px.blocks, [c for _, c in px.order])}
    for over in OVERS:
        if mask := px.mask(over.name):
            out[over.picture] = ppm(mask, ["#FFFFFF", "#000000"])
            if taken := px.stroked(over.name):   # what is still outlined, the strokes taken out
                out[over.picture.replace(".ppm", "-outlined.ppm")] = ppm(taken.rest, ["#FFFFFF", "#000000"])
    for level in LEVELS:
        if level in art.levels:
            out[f"4-{level}.svg"] = svg(document(at_level(art, level), px))
    return out


def staged(art: Artwork, original: Path, px: Pixels, out: Path) -> list[Path]:
    """Write every stage's picture into `out` as PNG and SVG, and say which files: the rectified original, the
    blocks, the line and the flecks, and each level's trace, with a PNG of it beside the rectified original if
    `rsvg-convert` is there to draw one."""
    out.mkdir(parents=True, exist_ok=True)
    w = art.frame[0]*2
    h = round(w*art.frame[1]/art.frame[0])
    flat = out / "1-rectify.png"
    magick(*rectify(art, original), "-resize", f"{w}x{h}!", str(flat))
    written = [flat]
    rsvg = shutil.which("rsvg-convert")
    for name, content in pictures(art, px).items():
        path = out / name
        if isinstance(content, bytes):
            path = path.with_suffix(".png")
            magick("ppm:-", str(path), given=content)
        else:
            path.write_text(content)
            if rsvg:
                drawn = subprocess.run([rsvg, "-w", str(w), "-h", str(h), str(path)], check=True,
                                       capture_output=True).stdout
                written.append(path)
                path = path.with_suffix(".png")
                magick(str(flat), "png:-", "+append", str(path), given=drawn)
        written.append(path)
    return written


# ---------------- which kind: a picture measured ----------------

MEASURE_WIDTH = 600   # the width a picture is measured at: the thresholds below were set at it

@dataclass(frozen=True)
class Measures:
    """What tells one kind of picture from another, each from 0 to 1, measured on the rectified original before
    it is levelled or resaturated."""
    colour: float    # the middle pixel's chroma: next to none in a woodcut
    line: float      # the share of pixels darker than their neighbourhood: a key block's line, a woodcut's strokes
    edge: float      # the gradient that one pixel in ten exceeds: high where flat inks meet at hard edges
    texture: float   # the middle pixel's gradient: high where paint stands in ridges or dots all over
    spread: float    # the share of all gradient in the steepest tenth of pixels: low where texture is everywhere


def gradient(w: int, h: int, grey: bytes) -> tuple[float, float, float]:
    """A grey picture's `edge`, `texture` and `spread`: of its pixels' gradients, by central differences and as a
    share of full scale, the one that nine in ten fall under, the middle one, and the steepest tenth's share of
    their sum."""
    mags = sorted(math.hypot(grey[i + 1] - grey[i - 1], grey[i + w] - grey[i - w])/510
                  for y in range(1, h - 1) for i in range(y*w + 1, y*w + w - 1))
    if not mags:
        return 0.0, 0.0, 0.0
    n, total = len(mags), sum(mags)
    return mags[n*9//10], mags[n//2], sum(mags[n*9//10:])/total if total else 0.0


def measured(art: Artwork, source: Path) -> Measures:
    """The original's measures, at `MEASURE_WIDTH`."""
    bare = altered(art, levelled=None, saturation=100)
    w = MEASURE_WIDTH
    h = round(w*art.frame[1]/art.frame[0])
    flat = [*rectify(bare, source), "-resize", f"{w}x{h}!", "-alpha", "off"]
    colour = float(magick(*flat, "-colorspace", "HCL", "-channel", "1", "-separate", "-format", "%[fx:median]", "info:"))
    line = float(magick(*flat, "-colorspace", "Gray", "(", "+clone", "-statistic", "median", "9x9", ")", "+swap",
                        "-compose", "MinusSrc", "-composite", "-threshold", "9%", "-format", "%[fx:mean]", "info:"))
    pw, ph, pixels = read_ppm(magick(*flat, "-statistic", "median", "3x3", "-colorspace", "Gray", "-type", "TrueColor",
                                     "-depth", "8", "ppm:-"))
    edge, texture, spread = gradient(pw, ph, pixels[0::3])
    return Measures(colour=colour, line=line, edge=edge, texture=texture, spread=spread)


# The thresholds between kinds, set by hand from the sixteen artworks traced so far: they sort those sixteen, and
# a picture unlike them may fall on the wrong side
GREY, STROKES = .05, .15        # a woodcut has less colour than this and more line
LINED, EDGED = .075, .075       # a print has this much line, or edges this hard,
FLAT = .75                      # or, clean and sparse, this much of its gradient in a tenth of its pixels
RIDGED, EVEN = .012, .35        # thick paint has this much texture, spread this evenly
NEAR = .15                      # a measure within this share of its threshold makes the call a close one


def suggested(m: Measures) -> tuple[str, bool]:
    """The kind a picture's measures suggest, and whether a measure that decided it was near its threshold."""
    compared: list[tuple[float, float]] = []
    def over(value: float, threshold: float) -> bool:
        compared.append((value, threshold))
        return value >= threshold
    if not over(m.colour, GREY) and over(m.line, STROKES):
        kind = "woodcut"
    elif over(m.line, LINED) or over(m.edge, EDGED) or over(m.spread, FLAT):
        kind = "print"
    elif over(m.texture, RIDGED) and not over(m.spread, EVEN):
        kind = "impasto"
    else:
        kind = "painting"
    return kind, any(abs(value/threshold - 1) < NEAR for value, threshold in compared)


def suggestion(m: Measures) -> str:
    kind, close = suggested(m)
    return (f"colour {m.colour:.3f}, line {m.line:.3f}, edge {m.edge:.3f}, texture {m.texture:.3f}, "
            f"spread {m.spread:.3f}\nkind: {kind}" + (", a close call: look at --stages before keeping it" if close else ""))


# ---------------- stage 9, score ----------------

@dataclass(frozen=True)
class Score:
    """How far a drawn trace is from the rectified original, both 0 for the same picture. `colour` is the root
    mean square difference of the pixels in Lab, in percent of full scale: what the palette and the smoothing
    cost. `structure` is the structural dissimilarity (DSSIM): what the lost edges and patches cost. `accents` is
    `colour` over the original's most saturated hundredth alone: what a small bright shape cost, which a mean
    over the frame hides."""
    colour: float
    structure: float
    accents: float


def reference(art: Artwork, original: Path, png: Path) -> None:
    """Write the picture a trace is scored against: the rectified original at the frame's size, its noise left
    in. A trace is scored against the picture, not against what `denoise` made of it, or more denoising would
    always score better."""
    magick(*rectify(altered(art, denoise=0), original), "-resize", f"{art.frame[0]}x{art.frame[1]}!", "-alpha", "off", str(png))


def drawn(art: Artwork, text: str, png: Path) -> None:
    """Draw a trace's JSON text to a PNG at the frame's size, with rsvg-convert."""
    rsvg = shutil.which("rsvg-convert")
    if rsvg is None:
        raise SystemExit("--score needs rsvg-convert, from librsvg: brew install librsvg")
    subprocess.run([rsvg, "-w", str(art.frame[0]), "-h", str(art.frame[1]), "-o", str(png)], check=True,
                   capture_output=True, input=svg(text).encode())


ACCENTS = .01   # the share of a picture, its most saturated pixels, that `accents` is scored over


def most_saturated(w: int, h: int, pixels: bytes, share: float = ACCENTS) -> bytes:
    """A mask of a picture's pixels, a byte each: 255 for the `share` of them with the most chroma in Oklab, the
    earlier first among equals, and 0 for the rest."""
    chroma = [a*a + b*b for _, a, b in (in_oklab(pixels[k:k + 3]) for k in range(0, 3*w*h, 3))]
    kept = sorted(range(w*h), key=lambda k: -chroma[k])[:max(1, round(w*h*share))]
    mask = bytearray(w*h)
    for k in kept:
        mask[k] = 255
    return bytes(mask)


def saturated(picture: Path) -> Path:
    """The mask of a picture's accents, a file beside it, made if it isn't there: its most saturated hundredth,
    found after a light median so a speck of the photograph's noise isn't taken for one. A mask that is there is
    taken as this picture's, so a folder holds one picture's reference and no other's under the same name."""
    mask = picture.with_name(picture.stem + ".accents.png")
    if not mask.is_file():
        w, h, px = read_ppm(magick(str(picture), "-alpha", "off", "-statistic", "median", "3x3", "-depth", "8", "ppm:-"))
        magick("pgm:-", str(mask), given=b"P5\n%d %d\n255\n" % (w, h) + most_saturated(w, h, px))
    return mask


def difference(a: Path, b: Path) -> Score:
    """How far picture `b` is from picture `a`, which must be the same size."""
    def measured(*metric: str) -> float:
        return float(magick(str(a), str(b), "-alpha", "off", *metric, "-compare", "-format", "%[distortion]", "info:"))
    # the mean square difference in Lab where the mask is, as RMSE takes it over the frame, and the mask's share
    in_lab = lambda p: ("(", str(p), "-alpha", "off", "-colorspace", "Lab", "-set", "colorspace", "sRGB", ")")
    mask = ("(", str(saturated(a)), "-alpha", "off", "-set", "colorspace", "sRGB", ")")
    within, share = (float(v) for v in magick(
        *in_lab(a), *in_lab(b), "-compose", "difference", "-composite", "-evaluate", "Pow", "2",
        *mask, "-compose", "multiply", "-composite", *mask, "-format", "%[fx:mean]\n", "info:").split())
    return Score(colour=100*measured("-colorspace", "Lab", "-metric", "RMSE"), structure=measured("-metric", "DSSIM"),
                 accents=100*math.sqrt(within/share))


LINE = "line"      # the key block's layer, by its name in a trace's file and in `OVERS`
LINE_REACH = 1.5   # how far, in thousandths of the width, a stroke may lie from where it was and still be the stroke


@dataclass(frozen=True)
class Line:
    """How a trace's line compares with the original's, each a share from 0 to 1: `kept`, how much of the
    original's line the trace's covers, and `stray`, how much of the trace's line isn't in the original. A pixel
    counts as covered within `LINE_REACH` of the other's line, so a stroke drawn a pixel off is kept, where
    `colour` and `structure` count it twice, once as missing and once as wrong."""
    kept: float
    stray: float


def line_reference(px: Pixels, png: Path) -> bool:
    """Write the line a trace's is scored against, white on black: the key block's mask as the tracer took it
    from the original, before any level smoothed it. False, and nothing written, if the artwork has no line."""
    rows = dict(px.masks).get(LINE)
    if rows is None:
        return False
    data = b"P5\n%d %d\n255\n" % (len(rows[0]), len(rows)) + bytes(255 if v else 0 for row in rows for v in row)
    magick("pgm:-", str(png), given=data)
    return True


def line_svg(text: str) -> str:
    """A trace's line alone as a standalone SVG, white on black."""
    data = json.loads(text)
    d = "".join(str(v["d"]) for v in data["layers"] if v["name"] == LINE)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {data["width"]} {data["height"]}">'
            f'<rect width="100%" height="100%" fill="#000"/><path d="{d}" fill="#FFF" fill-rule="evenodd"/></svg>\n')


def line_difference(original: Path, traced: Path) -> Line:
    """How the line in picture `traced` compares with the line in `original`, each white on black and the same
    size. With no line in the original all of it is kept, and with none in the trace none of it is stray."""
    w = int(magick(str(original), "-format", "%w", "info:"))
    disk = f"Disk:{max(1.0, LINE_REACH*w/1000):.2f}"
    bit = lambda p: ("(", str(p), "-alpha", "off", "-colorspace", "Gray", "-threshold", "50%", ")")
    near = lambda p: ("(", str(p), "-alpha", "off", "-colorspace", "Gray", "-threshold", "50%",
                      "-morphology", "Dilate", disk, ")")
    mean = lambda *args: float(magick(*args, "-format", "%[fx:mean]", "info:"))
    there, drawn_ = mean(*bit(original)), mean(*bit(traced))
    kept = mean(*bit(original), *near(traced), "-compose", "Multiply", "-composite")/there if there else 1.0
    lone = 1 - mean(*bit(traced), *near(original), "-compose", "Multiply", "-composite")/drawn_ if drawn_ else 0.0
    return Line(kept=min(1.0, kept), stray=max(0.0, lone))


def line_score(art: Artwork, text: str, against: Path, tmp: Path) -> Line | None:
    """A trace's line against the mask `line_reference` wrote beside the picture `against`, if it wrote one:
    the line drawn alone, at the mask's size, in the folder `tmp`."""
    mask = against.with_name(against.stem + ".line.png")
    if not mask.is_file():
        return None
    rsvg = shutil.which("rsvg-convert")
    if rsvg is None:
        raise SystemExit("--score needs rsvg-convert, from librsvg: brew install librsvg")
    w, h = (int(v) for v in magick(str(mask), "-format", "%w %h", "info:").split())
    png = tmp / "line.png"
    subprocess.run([rsvg, "-w", str(w), "-h", str(h), "-o", str(png)], check=True, capture_output=True,
                   input=line_svg(text).encode())
    magick(str(png), "-resize", f"{w}x{h}!", str(png))   # rsvg keeps the frame's shape, a pixel off the mask's
    return line_difference(mask, png)


@dataclass(frozen=True)
class Focus:
    """How far a drawn trace is from the original over the artwork's `focus` boxes alone: `colour` and
    `structure` as a `Score` has them. A face is a twentieth of a portrait, and the whole picture's scores
    barely move when it goes wrong."""
    colour: float
    structure: float


def box_pixels(box: Box) -> tuple[int, int, int, int]:
    """A box in the frame as whole pixels of a picture at the frame's size: left, top, width, height."""
    x0, y0 = round(box[0]), round(box[1])
    return x0, y0, max(1, round(box[2]) - x0), max(1, round(box[3]) - y0)


def focus_difference(a: Path, b: Path, boxes: Sequence[Box]) -> Focus:
    """How far picture `b` is from picture `a` over `boxes`, the two the same size and the boxes in their
    pixels. Each box is scored as a picture of its own (`difference`), and several are put together by their
    areas: `colour` as the root of the mean square, `structure` as the mean."""
    squares = structure = total = 0.0
    for x, y, w, h in map(box_pixels, boxes):
        crop = lambda p: ("(", str(p), "-alpha", "off", "-crop", f"{w}x{h}+{x}+{y}", "+repage", ")")
        measured = lambda *metric: float(magick(*crop(a), *crop(b), *metric, "-compare", "-format",
                                                "%[distortion]", "info:"))
        squares += w*h*(100*measured("-colorspace", "Lab", "-metric", "RMSE"))**2
        structure += w*h*measured("-metric", "DSSIM")
        total += w*h
    return Focus(colour=math.sqrt(squares/total), structure=structure/total)


def focus_score(art: Artwork, text: str, against: Path, tmp: Path) -> Focus | None:
    """A trace's score over the artwork's `focus` boxes against the picture `reference` wrote, drawing it in
    the folder `tmp`. None for an artwork with no boxes."""
    if not art.focus:
        return None
    png = tmp / "focus.png"
    drawn(art, text, png)
    return focus_difference(against, png, art.focus)


def focus_said(focus: Focus | None) -> str:
    return "" if focus is None else f", focus colour {focus.colour:.2f}%, structure {focus.structure:.4f}"


def score(art: Artwork, text: str, against: Path, tmp: Path) -> Score:
    """A trace's score against the picture `reference` wrote, drawing it in the folder `tmp`."""
    png = tmp / "trace.png"
    drawn(art, text, png)
    return difference(against, png)


def line_said(line: Line | None) -> str:
    return "" if line is None else f", line {line.kept:.3f} kept, {line.stray:.3f} stray"


def scored(path: Path, text: str, s: Score, line: Line | None = None, focus: Focus | None = None) -> str:
    return (f"{path.name}: {len(text):,} bytes, colour {s.colour:.2f}%, structure {s.structure:.4f}, "
            f"accents {s.accents:.2f}%{line_said(line)}{focus_said(focus)}")


# ---------------- stage 10, bench: every entry traced and scored ----------------

@dataclass(frozen=True)
class Benched:
    """One level of one artwork, traced and scored."""
    name: str
    level: str
    size: int          # bytes of JSON, what a page carries
    packed: int        # bytes gzipped, what the repository carries
    colour: float
    structure: float
    accents: float
    seconds: float     # to trace, draw and compare this level, the pixels already sorted
    coarser: float | None = None   # for the trace fitted to a size: how many times as coarse as the finest level
    line: Line | None = None       # its line against the original's, if the artwork has one
    focus: Focus | None = None     # its score over the artwork's `focus` boxes, if it has any


FIT = "fit"     # the name a bench gives the trace fitted to a size, where a level's name goes
FINER = .25     # how much finer than its finest level a fitted trace may go, so bytes saved can be spent on detail


def benched(art: Artwork, original: Path, tmp: Path, budget: int | None = None, engine: str = "magick",
            fitter: str = "python") -> tuple[float, list[Benched]]:
    """The seconds it took to sort an artwork's pixels and write the picture it is scored against, and
    each level it has, traced and scored. With a `budget` in bytes, one trace more: the finest that fits it, from
    a quarter as coarse as the artwork's finest level to eight times, which puts every picture and every change
    on one scale. An artwork that can't be traced that small has no such row."""
    start = time.perf_counter()
    grids = tmp / "grids"
    grids.mkdir(exist_ok=True)
    px = pixels(art, original, engine, fitter, grids, read=True)   # read: the line is scored against its mask
    against = tmp / "reference.png"
    reference(art, original, against)
    line_reference(px, against.with_name(against.stem + ".line.png"))
    sorting = time.perf_counter() - start
    rows = []
    for level in LEVELS:
        if level in art.levels:
            start = time.perf_counter()
            text = document(at_level(art, level), px)
            s = score(art, text, against, tmp)
            line = line_score(art, text, against, tmp)
            focus = focus_score(art, text, against, tmp)
            rows.append(Benched(art.name, level, len(text), len(packed(text)), s.colour, s.structure, s.accents,
                                time.perf_counter() - start, line=line, focus=focus))
    finest = [level for level in LEVELS if level in art.levels][-1:]
    if budget is not None and finest:
        start = time.perf_counter()
        try:
            text, by = within(at_level(art, finest[0]), px, budget, finest=FINER)
        except SystemExit as e:
            print(e, file=sys.stderr)
        else:
            s = score(art, text, against, tmp)
            line = line_score(art, text, against, tmp)
            focus = focus_score(art, text, against, tmp)
            rows.append(Benched(art.name, FIT, len(text), len(packed(text)), s.colour, s.structure, s.accents,
                                time.perf_counter() - start, by, line, focus))
    return sorting, rows


def bench_one(art: Artwork, cache: Path, budget: int | None = None, engine: str = "magick",
              fitter: str = "python") -> tuple[float, list[Benched]] | str:
    """`benched` for an artwork whose original is in `cache` or can be had, in a folder of its own, so several can
    run at once; or why it can't be benched: its original can't be had, or kento refuses the entry or fails."""
    try:
        original = source(art, None, cache)
    except (SystemExit, OSError) as e:   # no original to hand, or its download failed
        return str(e)
    with tempfile.TemporaryDirectory() as tmp:
        try:
            return benched(art, original, Path(tmp), budget, engine, fitter)
        except KentoRefused as e:
            return str(e)


# ---------------- tune: one setting's values either side of the entry's ----------------

# How far the scores move between two builds of ImageMagick: a smaller change is noise
STRUCTURE_BAR, COLOUR_BAR = .007, .2


def either_side(key: str, value: Any) -> list[Any]:
    """Values of a setting to try round the one an entry has: for a window, odd sizes a step or two each way, the
    step a quarter of the window; for the space, each there is; for another number, from half to half as much
    again. The entry's own is among them. Nothing but it comes back where there is nothing to step from (a 0
    that isn't a window): those values are given by hand."""
    if key == "space":
        return list(SPACES)
    if key in WINDOWS:
        if not value:
            return [0, 3, 5]
        step = max(2, 2*round(value/8))
        return sorted({v for v in (value + k*step for k in (-2, -1, 0, 1, 2)) if v >= 1})
    scaled = [value*k for k in (.5, .75, 1, 1.25, 1.5) if value*k >= AT_LEAST.get(key, 0)]
    return sorted({round(v) if key in WHOLE else round(v, 6) for v in scaled})


def tuning(art: Artwork, given: str) -> tuple[str, list[Any]]:
    """The setting `--tune` names and the values to try: those given, `median=3,5,9`, with the entry's own
    added, or the ones either side of it."""
    key, parted, listed = given.partition("=")
    if key not in SETTABLE:
        raise ValueError(f"--tune takes one of {', '.join(sorted(SETTABLE))}, with values if you like "
                         f"(median=3,5,9), not {given!r}")
    own = held(art, key)
    if not parted and key in WINDOWS:
        # a window is stepped in pixels, where its odd sizes are, and each written back as a share of its width
        per, mine = width_of(art, key)/1000, getattr(sizes(art), key)
        values = [own if size == mine else round(size/per, 2) for size in either_side(key, mine)]
    elif not parted:
        values = either_side(key, own)
    else:
        try:
            values = [setting(f"{key}={text}")[1] for text in listed.split(",")]
        except ValueError as e:
            raise ValueError(str(e).replace("--set", "--tune")) from None
    values = sorted({*values, own}, key=lambda v: (isinstance(v, str), v))
    if len(values) < 2:
        raise ValueError(f"--tune {key}: nothing either side of {own!r} to try; give values, {key}=A,B")
    return key, values


def tune_one(art: Artwork, original: Path, budget: int | None, engine: str = "magick", fitter: str = "python"
             ) -> list[Benched]:
    """`benched` in a folder of its own, so several values can be tried at once."""
    with tempfile.TemporaryDirectory() as tmp:
        return benched(art, original, Path(tmp), budget, engine, fitter)[1]


# Settings of the line. Both scores reward a line that is thinner or left out: a stroke a pixel off costs more than
# no stroke. On nine lined prints a smaller `key_window` scored better in colour on eight and drew a broken line
LINE_SETTINGS = frozenset({"key_width", "key_smooth", "key_window", "key_threshold", "spray_threshold", "key_stroke"})
LINE_CAVEAT = ("{key} sets the line, and both scores reward a line that is thinner or left out: look at --stages' "
               "3-key.png before taking a value from this")


def tuned_line(key: str, value: Any, rows: Sequence[Benched], own: bool) -> str:
    """One value's result: its finest level's size and scores, and its fitted trace's if it has one."""
    levels = [r for r in rows if r.level != FIT]
    fits = [r for r in rows if r.level == FIT]
    scores = lambda r: f"colour {r.colour:.2f}%, structure {r.structure:.4f}, accents {r.accents:.2f}%"
    said = [f"{r.level} {r.size:,} bytes, {scores(r)}" for r in levels[-1:]]
    said += [f"fit {scores(r)}, {r.coarser:.2f} times as coarse" for r in fits]
    return f"{key} {value}: " + "; ".join(said or ["no trace"]) + (" (as entered)" if own else "")


def tuned_verdict(key: str, own: Any, results: Sequence[tuple[Any, Sequence[Benched]]], fitted: bool) -> str:
    """Which value to prefer to the entry's, if any: one that is better by more than two builds differ in
    `structure` or in `colour`, and not worse by that much in the other; of several, the best by structure. The
    fitted traces are compared if there are any, the finest level's if not. It suggests; the entry is edited by
    hand."""
    def judged(rows: Sequence[Benched]) -> Benched | None:
        mine = [r for r in rows if (r.level == FIT) == fitted]
        return mine[-1] if mine else None
    scores = {value: r for value, rows in results if (r := judged(rows)) is not None}
    where = "fitted to one size" if fitted else "at the finest level, where sizes differ: give --budget to compare at one"
    bars = f"structure {STRUCTURE_BAR}, colour {COLOUR_BAR}"
    if own not in scores:
        return f"{key} {own}, as entered, has no trace to compare with"
    mine = scores[own]
    better = [v for v, r in scores.items()
              if (mine.structure - r.structure > STRUCTURE_BAR or mine.colour - r.colour > COLOUR_BAR)
              and r.structure - mine.structure <= STRUCTURE_BAR and r.colour - mine.colour <= COLOUR_BAR]
    if not better:
        return f"none of these beats {key} {own}, as entered, by more than two builds differ ({bars}), {where}"
    best = scores[min(better, key=lambda v: scores[v].structure)]
    value = next(v for v in better if scores[v] is best)
    return (f"{key} {value} does better than {own}, as entered, {where}: structure {best.structure:.4f} against "
            f"{mine.structure:.4f}, colour {best.colour:.2f}% against {mine.colour:.2f}% (two builds differ by {bars})")


def bench_line(row: Benched) -> str:
    fitted = "" if row.coarser is None else f", {row.coarser:.2f} times as coarse as its finest level"
    return (f"{row.name} {row.level}: {row.size:,} bytes, {row.packed:,} gzipped, colour {row.colour:.2f}%, "
            f"structure {row.structure:.4f}, accents {row.accents:.2f}%{line_said(row.line)}"
            f"{focus_said(row.focus)}{fitted}, "
            f"{row.seconds:.1f} s")


def bench_csv(rows: Sequence[Benched]) -> str:
    """A bench's table as CSV, without the seconds: two runs of one bench then write the same file."""
    lines = ["artwork,level,bytes,gzipped,colour,structure,accents,coarser,kept,stray,focus_colour,focus_structure"]
    lines += [f"{r.name},{r.level},{r.size},{r.packed},{r.colour:.3f},{r.structure:.5f},{r.accents:.3f},"
              + ("" if r.coarser is None else f"{r.coarser:.3f}")
              + (",," if r.line is None else f",{r.line.kept:.4f},{r.line.stray:.4f}")
              + (",," if r.focus is None else f",{r.focus.colour:.3f},{r.focus.structure:.5f}") for r in rows]
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    with tempfile.TemporaryDirectory() as grids:   # kento's grids, kept for its fitter until the run is over
        return traced(argv, Path(grids))


def traced(argv: Sequence[str] | None, grids: Path) -> int:
    """`main`, with a folder for the grids that lasts the run."""
    parser = argparse.ArgumentParser(description="Trace an artwork in the public domain to vector paths.")
    parser.add_argument("name", nargs="*",
                        help="an artwork entered in this script, or in the file --config names; --bench takes "
                             "several, or none for every entry")
    parser.add_argument("--config", type=Path, metavar="FILE",
                        help="a TOML file of more entries, to try pictures out; no trace of one is written to the package")
    parser.add_argument("--source", type=Path, help="the original's file, a path; downloaded if not given")
    parser.add_argument("--originals", type=Path, metavar="DIR",
                        help="keep downloaded originals in DIR, and use the ones already there")
    parser.add_argument("--check", action="store_true",
                        help="compare with the committed files, which pass if close, or with --pixels kento only if "
                             "the same; write nothing but --diffs' pictures")
    parser.add_argument("--diffs", type=Path, metavar="DIR",
                        help="with --check, write a picture into DIR of each level that isn't up to date: the "
                             "committed trace, the fresh one and the pixels that differ, side by side")
    parser.add_argument("--budget", type=float,
                        help="trace once, as fine as fits this many kilobytes; needs -o. With --bench, add such a "
                             "trace to each artwork's rows")
    parser.add_argument("-o", "--output", type=Path, help="where --budget writes its trace, or --bench its table as CSV")
    parser.add_argument("--palette", metavar="N",
                        help="suggest N inks for a new artwork and say what colour score they would give; with a "
                             "range, 4-16, say it for each count; trace nothing")
    parser.add_argument("--accents", action="store_true",
                        help="with --palette, choose inks far apart in colour as well as common, so a small "
                             "saturated shape keeps an ink a graded ground would take")
    parser.add_argument("--focus", action="store_true",
                        help="with --palette, suggest N more inks from the artwork's focus boxes, the colours "
                             "there furthest from the inks it has, and say what they would score")
    parser.add_argument("--levels", action="store_true",
                        help="find how coarse each level of detail must be to weigh what it may, and print the "
                             "levels for the entry; write nothing")
    parser.add_argument("--order", action="store_true",
                        help="suggest an order to lay the blocks in that redraws fewer edges; trace nothing")
    parser.add_argument("--stages", type=Path, metavar="DIR",
                        help="write each stage's picture into DIR; leave the committed files alone")
    parser.add_argument("--kind", nargs="?", const=True, metavar="KIND",
                        help="alone, after the artwork's name: suggest what kind of picture the original is from "
                             "its measures, and trace nothing. With a kind, trace the artwork as that kind for "
                             "this run, for --bench, --score, --stages and --tune")
    parser.add_argument("--as", dest="treatment", metavar="KIND",
                        help="trace the artwork as another kind would be traced, a painting as a woodcut, for "
                             "this run, for --bench, --score, --stages and --tune")
    parser.add_argument("--score", action="store_true",
                        help="say how far each level's trace is from the original; write nothing")
    parser.add_argument("--bench", action="store_true",
                        help="trace and score every artwork named, or every entry: each level's size, score and "
                             "seconds; write no trace")
    parser.add_argument("--tune", metavar="SETTING",
                        help="trace and score one artwork with a setting's values either side of its own, or with "
                             "those given (median=3,5,9), and say which does best; with --budget, each fitted to that "
                             "size; write nothing")
    parser.add_argument("--draft", type=float, metavar="F",
                        help="work at F times each width, from 0.1 to 1, every size following it: quicker and "
                             "rougher, for --bench, --score and --stages")
    parser.add_argument("--set", action="append", default=[], metavar="SETTING=VALUE", dest="settings",
                        help="change a setting of every artwork for this run, such as space=Oklab or median=4.17, or "
                             "line=none to leave the line out, for --bench, --score and --stages; may be given more "
                             "than once")
    parser.add_argument("--jobs", type=int, default=1, metavar="N",
                        help="how many artworks --bench works on at once; 1 if not given")
    parser.add_argument("--pixels", choices=ENGINES, default="magick",
                        help="what sorts the pixels into blocks and finds the line and the spray: ImageMagick, the "
                             "default, or kento (kento.wasm, downloaded once; $KENTO names a native kento to run "
                             "instead). Scores stay on ImageMagick; --palette and --kind, which trace nothing, are "
                             "refused with kento")
    parser.add_argument("--curves", choices=FITTERS, default="python",
                        help="what traces the blocks and the layers as curves: this script, the default, or kento, "
                             "as for --pixels. --palette, --kind and --order, which fit no curves, are refused with "
                             "kento")
    args = parser.parse_args(argv)
    tried: dict[str, Artwork] = {}
    if args.config is not None:
        try:
            tried = entries(args.config)
        except ValueError as e:
            parser.error(str(e))
        if clash := sorted(set(tried) & set(ARTWORKS)):
            parser.error(f"{args.config.name} enters {', '.join(clash)}, which this script already has")
    known = {**ARTWORKS, **tried}
    names: list[str] = list(dict.fromkeys(args.name)) or (list(known) if args.bench else [])
    for name in names:
        if name not in known:
            parser.error(f"no artwork {name!r}; there are {', '.join(sorted(known))}")
    if len(names) != 1 and not args.bench:
        parser.error("name one artwork; only --bench takes several, or none for every entry")
    art = known[names[0]]
    suggests = args.kind is True   # a bare --kind is a thing to do; with a kind it is a setting for a run
    # the runs whose trace is kept: written to the package, checked against it, or written where -o says
    kept = not (args.bench or args.score or args.stages is not None or args.tune is not None or suggests
                or args.order or args.levels or args.palette is not None)
    if not args.bench and names[0] in tried and (args.check or not any(
            (args.budget is not None, args.palette is not None, args.stages is not None, args.order, args.levels, args.score,
             suggests, args.tune is not None))):
        parser.error(f"{names[0]} is entered in {args.config.name}, not vendored: no trace of it is written to the "
                     "package or checked there. Use --stages, --score, --kind, --palette, --order, --levels, --bench, "
                     "--tune or --budget with -o")
    fits = args.bench or args.tune is not None   # the two that take --budget as a size to fit a trace to
    if args.budget is not None and args.output is None and not fits:
        parser.error("--budget needs -o")
    if args.budget is not None and not 1 <= args.budget <= 100_000:   # a nan is refused here too
        parser.error("--budget takes kilobytes, from 1 to 100000")
    if args.output is not None and (args.tune is not None or (args.budget is None and not args.bench)):
        parser.error("-o goes with --budget or --bench")
    if args.diffs is not None:   # found out now, not after minutes of tracing
        args.diffs = args.diffs.expanduser()   # checked and written as the same folder, a quoted ~ included
        if not args.check:
            parser.error("--diffs goes with --check")
        if args.diffs.exists() and not args.diffs.is_dir():
            parser.error(f"--diffs takes a folder, and {args.diffs} is a file")
        nearest = args.diffs.resolve()   # the folder, or the nearest folder above it that is there
        while not nearest.exists():
            nearest = nearest.parent
        if not nearest.is_dir() or not os.access(nearest, os.W_OK):
            parser.error(f"--diffs {args.diffs} can't be written: {nearest} isn't a folder this run may write in")
        if shutil.which("rsvg-convert") is None:
            parser.error("--diffs needs rsvg-convert, from librsvg: brew install librsvg")
    if sum(v is not None and v is not False for v in (None if fits else args.budget, args.palette, args.stages,
                                                           args.check, args.order, args.levels, args.score, suggests,
                                                           args.bench, args.tune)) > 1:
        parser.error("--check, --budget, --palette, --order, --levels, --stages, --score, --kind, --bench and --tune are one "
                     "at a time")
    if args.bench and args.output is not None:
        folder = args.output.expanduser().resolve().parent   # found out now, not after minutes of tracing
        there = args.output.exists()
        if (args.output.is_dir() or not folder.is_dir() or not os.access(folder, os.W_OK)
                or (there and not os.access(args.output, os.W_OK))):
            parser.error(f"-o {args.output} can't be written: it must be a file in a folder that is there")
    if args.bench and args.source is not None:
        parser.error("--source is one artwork's original: for --bench, keep the originals in --originals DIR")
    # what a run changes of each artwork, in order, once its kind is known: a kind's settings go under them all
    steps: list[Callable[[Artwork], Artwork]] = []
    if isinstance(args.kind, str) or args.treatment is not None:
        if not (args.bench or args.score or args.stages is not None or args.tune is not None):
            parser.error("--kind KIND and --as go with --bench, --score, --stages or --tune: a trace that is kept is "
                         "made from its entry. A --kind that suggests one goes last, with no kind after it")
        try:
            cast = None if args.kind is None else _kind("kind", args.kind)
            treated = None if args.treatment is None else _kind("kind", args.treatment)
        except ValueError as e:
            parser.error(str(e))
        steps.append(lambda a: recast(a, cast, treated))   # before --set, which goes over both
    if args.settings:
        if not (args.bench or args.score or args.stages is not None or args.tune is not None):
            parser.error("--set goes with --bench, --score, --stages or --tune: a trace that is kept is made from "
                         "its entry")
        try:
            changes = dict(setting(given) for given in args.settings)
        except ValueError as e:
            parser.error(str(e))
        steps.append(lambda a: altered(a, **changes))   # before a draft scales them
    draft: Callable[[Artwork], Artwork] = lambda a: a
    if args.draft is not None:
        if not .1 <= args.draft <= 1:   # a nan is refused here too: no comparison with it holds
            parser.error("--draft takes from 0.1 to 1")
        if not (args.bench or args.score or args.stages is not None or args.tune is not None):
            parser.error("--draft goes with --bench, --score, --stages or --tune: a trace that is kept is made at "
                         "full size")
        draft = lambda a: drafted(a, args.draft)
    if args.pixels == "kento" and (args.palette is not None or suggests):
        parser.error("--pixels kento sorts a trace's pixels, and --palette and --kind trace nothing: run them "
                     "without it")
    if args.curves == "kento" and (args.palette is not None or suggests or args.order):
        parser.error("--curves kento fits a trace's curves, and --palette, --kind and --order fit none: run them "
                     "without it")
    if args.accents and args.palette is None:
        parser.error("--accents goes with --palette")
    if args.focus and (args.palette is None or args.accents):
        parser.error("--focus goes with --palette, and not with --accents")
    if args.jobs < 1 or (args.jobs > 1 and not fits):
        parser.error("--jobs takes 1 or more, and goes with --bench or --tune")
    counts: list[int] = []
    if args.palette is not None:
        try:
            counts = ink_counts(args.palette)
        except ValueError as e:
            parser.error(str(e))
    with tempfile.TemporaryDirectory() as tmp:
        cache = Path(tmp)
        if args.originals is not None:
            cache = args.originals.expanduser().resolve()
            cache.mkdir(parents=True, exist_ok=True)
        # an entry that names no kind: a run that keeps nothing takes the kind its measures suggest, and says so
        for name in names if not (suggests or isinstance(args.kind, str)) else []:
            if known[name].kind is not None:
                continue
            try:
                guess: tuple[str, bool] | None = suggested(measured(known[name], source(
                    known[name], None if args.bench else args.source, cache)))
            except (SystemExit, OSError, subprocess.CalledProcessError):   # no original to hand: what follows says so, as it would have
                guess = None
            call = "" if guess is None else f"{guess[0]}, which its measures suggest" + (", a close call" if guess[1] else "")
            if kept:
                parser.error(f"{name} names no kind, and a trace that is kept is made from its entry: write its kind "
                             f"there" + (f". It looks like a {call}" if call else "; --kind suggests one"))
            if guess is not None:
                print(f"{name} names no kind: traced as a {call}", file=sys.stderr)
                known[name] = recast(known[name], guess[0])
        tried_values: list[tuple[Any, Artwork]] = []
        if args.tune is not None:
            base = functools.reduce(lambda a, step: step(a), steps, known[names[0]])
            try:
                tuned, values = tuning(base, args.tune)
            except ValueError as e:
                parser.error(str(e))
            # each value goes in before a draft scales the settings, as --set's do
            entered_value = held(base, tuned)
            tried_values = [(v, draft(altered(base, **{tuned: v}))) for v in values]
        known |= {name: draft(functools.reduce(lambda a, step: step(a), steps, known[name])) for name in names}
        art = known[names[0]]
        if args.bench:
            began = time.perf_counter()
            rows: list[Benched] = []
            left_out = []
            arts = [known[name] for name in names]
            # a worker imports this script by name: the folder it is in goes on the path they are started with
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            try:
                with concurrent.futures.ProcessPoolExecutor(args.jobs) if args.jobs > 1 else contextlib.nullcontext() as pool:
                    budget = None if args.budget is None else round(args.budget*1000)
                    results = (pool.map(bench_one, arts, [cache]*len(arts), [budget]*len(arts), [args.pixels]*len(arts),
                                        [args.curves]*len(arts))
                               if pool else (bench_one(art, cache, budget, args.pixels, args.curves) for art in arts))
                    for name, result in zip(names, results):   # in the order named, whichever finishes first
                        if isinstance(result, str):
                            print(f"{name}: left out: {result}", file=sys.stderr)
                            left_out.append(name)
                            continue
                        sorting, levels = result
                        print(f"{name}: pixels sorted in {sorting:.1f} s")
                        for row in levels:
                            print(bench_line(row))
                        sys.stdout.flush()
                        rows += levels
            finally:
                sys.path.pop(0)
            if args.output is not None and rows:
                args.output.write_text(bench_csv(rows))
            elif args.output is not None:
                print(f"{args.output} not written: nothing was benched", file=sys.stderr)
            print(f"{len(rows)} traces of {len(names) - len(left_out)} artworks in {time.perf_counter() - began:.0f} s"
                  + (f"; left out {', '.join(left_out)}" if left_out else ""))
            return 1 if left_out else 0
        original = source(art, args.source, cache)
        if args.tune is not None:
            budget = None if args.budget is None else round(args.budget*1000)
            sys.path.insert(0, str(Path(__file__).resolve().parent))   # as for --bench: workers import this script
            try:
                with concurrent.futures.ProcessPoolExecutor(args.jobs) if args.jobs > 1 else contextlib.nullcontext() as pool:
                    arts = [a for _, a in tried_values]
                    tuned_rows = (pool.map(tune_one, arts, [original]*len(arts), [budget]*len(arts),
                                           [args.pixels]*len(arts), [args.curves]*len(arts))
                                  if pool else (tune_one(a, original, budget, args.pixels, args.curves) for a in arts))
                    outcomes = []
                    for (value, _), rows in zip(tried_values, tuned_rows):
                        print(tuned_line(tuned, value, rows, value == entered_value))
                        sys.stdout.flush()
                        outcomes.append((value, rows))
            finally:
                sys.path.pop(0)
            print(tuned_verdict(tuned, entered_value, outcomes, fitted=budget is not None))
            if tuned in LINE_SETTINGS:
                print(LINE_CAVEAT.format(key=tuned))
            same = [(v, w) for i, (v, a) in enumerate(tried_values) for w, b in tried_values[i + 1:]
                    if a == b or (tuned in SIZED and sizes(a) == sizes(b))]
            if same:   # a window is the nearest odd size in pixels, and at a draft two values can land on one
                print("at this width " + ", ".join(f"{v} and {w}" for v, w in same)
                      + f" are one setting, the same window in pixels: tune {tuned} at full size")
            return 0
        if args.palette is not None and args.focus:
            if not art.focus:
                parser.error(f"--focus surveys an entry's focus boxes, and {art.name} has none")
            if len(counts) != 1:
                parser.error("--focus takes one count of inks, --palette 3, not a range")
            suggested_inks = focus_surveyed(art, original, counts[0])
            for ink, share in suggested_inks:
                print(f"{ink}  {share:6.1%} of the focus")
            more = with_inks(art, [ink for ink, _ in suggested_inks])
            print(f"with {len(suggested_inks)} more inks: colour {mapped_colour(more, original):.2f}%, "
                  f"focus colour {mapped_focus(more, original):.2f}%")
            print(f"the entry's {len(art.palette)} inks: colour {mapped_colour(art, original):.2f}%, "
                  f"focus colour {mapped_focus(art, original):.2f}%")
            return 0
        if args.palette is not None:
            if len(counts) == 1:
                for ink, share in surveyed(art, original, counts[0], args.accents):
                    print(f"{ink}  {share:6.1%}")
            before = None
            for found, colour in palette_scores(art, original, counts, args.accents):
                # `or 0`: a change that rounds to nothing is +0.00, not -0.00
                print(f"{found} inks: colour {colour:.2f}%"
                      + ("" if before is None else f", {round(colour - before, 2) or 0:+.2f}"))
                before = colour
            print(f"the entry's {len(art.palette)} inks: colour {mapped_colour(art, original):.2f}%")
            return 0
        if suggests:
            print(suggestion(measured(art, original)))
            return 0
        if args.order:
            # the blocks alone: the line, the spray and the grade play no part in their order
            blocks, grid, _ = sorted_pixels(dataclasses.replace(art, line=None, spray=None, grade=0), original,
                                            args.pixels)
            shared = edges(grid, len(blocks))
            best = arrange(shared)
            total = sum(map(sum, shared))//2 or 1
            print("laid=(" + ", ".join(f'"{blocks[i][0]}"' for i in best) + "),")
            print(f"an edge is drawn {redrawn(shared, range(len(blocks)))/total:.2f} times as it is laid now, "
                  f"{redrawn(shared, best)/total:.2f} times in this order")
            return 0
        px = pixels(art, original, args.pixels, args.curves, grids, read=args.stages is not None or args.score)
        if args.levels:
            with tempfile.TemporaryDirectory() as scoring:
                against = Path(scoring) / "reference.png"
                reference(art, original, against)
                fitted = found_levels(art, px, lambda text: score(art, text, against, Path(scoring)).structure)
            print(levels_block(fitted))
            return 0
        if args.stages is not None:
            for path in staged(art, original, px, args.stages):
                print(path)
            return 0
        if args.score:
            against = Path(tmp) / "reference.png"
            reference(art, original, against)
            line_reference(px, against.with_name(against.stem + ".line.png"))
            for level in LEVELS:
                if level in art.levels:
                    text = document(at_level(art, level), px)
                    print(scored(target(art, level), text, score(art, text, against, Path(tmp)),
                                 line_score(art, text, against, Path(tmp)),
                                 focus_score(art, text, against, Path(tmp))))
            return 0
    if args.budget is not None:
        text, by = within(at_level(art, "high"), px, round(args.budget*1000))
        args.output.write_text(text)
        print(f"{report(args.output, text)}, {by:.2f} times as coarse as high")
        return 0
    if args.check:
        fars = []
        exact = args.pixels == "kento"
        for path, old, new in compared(art, px):
            far = apart(old, new)
            fars.append(far)
            print(f"{path.name}: {verdict(far, exact)}")
            if args.diffs is not None and far != 0 and old is not None:
                print(f"  {pictured(old, new, args.diffs / diff_name(path))}")
        return 0 if all(passed(far, exact) for far in fars) else 1
    for level in LEVELS:
        text, path = document(at_level(art, level), px), target(art, level)
        write(path, text)
        print(report(path, text))
    return 0


if __name__ == "__main__":
    sys.exit(main())
