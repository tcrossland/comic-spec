"""Trace a public-domain artwork to vector paths, for a source such as `greatwave`'s `source: trace`.

A woodblock print is laid down block by block, so it is traced block by block: the scan is smoothed and mapped to
the print's own few colours, each colour's area is outlined in cubic Béziers, and the key block (the line) is found
apart, as the pixels darker than their neighbourhood, and laid on top. The result is a JSON file of named layers in
`src/comicspec/art/`, which the renderer reads; nothing is traced when a strip renders.

The work is a pipeline of stages, each a function below (docs/tracing.md is the guide to them):

    source     the original's file, given or downloaded, refused unless its hash matches     `source`
    rectify    a region cropped, a photograph pulled square, levelled and resaturated         `pixel_settings`
    survey     a first palette suggested: the picture's main colours, light to dark           `surveyed`
    quantise   smoothed and mapped to the palette, fringes cleared, `only` boxes applied      `through_kento`
    key        the line and the light flecks, by local contrast                               `through_kento`
    trace      the blocks and layers as fitted curves and path data, by kento                 `document`
    order      (optional) the blocks laid in an order that redraws fewer edges                 `arrange`, `laid`
    budget     the levels of detail, or the finest trace within a size                        `at_level`, `within`
    check      how far the committed files are from a fresh trace                             `check`, `apart`
    score      how far each level's trace is from the rectified original                       `scores`

    .venv/bin/python scripts/trace_art.py great-wave            # download the original, trace, write the JSON
    .venv/bin/python scripts/trace_art.py great-wave --source ~/Downloads/DP130155.jpg
    .venv/bin/python scripts/trace_art.py great-wave --check    # trace again and compare with the committed files
    .venv/bin/python scripts/trace_art.py great-wave --check --diffs /tmp/wave  # and a picture of each that differs
    .venv/bin/python scripts/trace_art.py great-wave --check --refused /tmp/wave  # keep a download that isn't the original
    .venv/bin/python scripts/trace_art.py great-wave --budget 200 -o /tmp/wave.json   # the finest under 200 KB
    .venv/bin/python scripts/trace_art.py great-wave --palette 12       # suggest twelve inks; write nothing
    .venv/bin/python scripts/trace_art.py great-wave --palette 4-16     # the colour score of each count of inks
    .venv/bin/python scripts/trace_art.py great-wave --tune median --budget 200   # median's values either side, scored
    .venv/bin/python scripts/trace_art.py great-wave --order            # suggest an order to lay the inks in
    .venv/bin/python scripts/trace_art.py great-wave --kind             # suggest a kind from the original's measures
    .venv/bin/python scripts/trace_art.py great-wave --stages /tmp/wave  # each stage's picture; trace nothing else
    .venv/bin/python scripts/trace_art.py great-wave --score            # each level's distance from the original

The artworks it vendors are entries in `scripts/artworks.toml`, a TOML table each (`entries`), and their traces
are written to and checked in `src/comicspec/art/`; `--artworks FILE` and `--into DIR` name another file and
folder. A picture can be tried out from an entry in another TOML file (`--config FILE`); no trace of one is
written.

An entry says what kind of picture its original is (`KINDS`, `entry`): `print`, `painting`, `impasto` or
`woodcut`. Its settings start from that kind's, and it writes only those it differs by. `--kind` suggests which,
from five measures of the original (`measured`, `suggested`). `--as KIND` traces a picture as another kind would
be traced, a painting as a woodcut, for one run.

An artwork is traced at four levels of detail, `rough`, `low`, `medium` and `high`, a file each
(`great-wave.low.trace.json.gz`, the JSON gzipped), which a spec picks between with `detail`.

It needs kento, a program of its own, to rectify the original, sort its pixels into blocks, find the line and the
spray (`pixel_settings`, `through_kento`) and fit the curves (`curve_settings`, `document`). kento gives the same
bytes on every platform, so a trace is the same text wherever it is made. It runs as its release's `kento.wasm`,
pinned by its SHA-256, in this process under the `wasmtime` package (`run_kento`), or as the native binary
`$KENTO` names. The original is refused unless its SHA-256 is one its entry names.

kento also draws the stage pictures and the `--diffs` pictures (`rectified`, `drawn_trace`), written as PNG by
`png`, scores a trace against its original (`scores`), surveys a palette (`kento_survey`) and measures a picture's
kind (`measured`), so a run needs no other program.
"""
import argparse
import concurrent.futures
import contextlib
import dataclasses
import difflib
import functools
import gzip
import hashlib
import json
import math
import os
import re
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
ART = ROOT / "src" / "comicspec" / "art"            # where the vendored artworks' traces are written
ARTWORKS_FILE = ROOT / "scripts" / "artworks.toml"  # and the entries they are traced from

type Point = tuple[float, float]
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


@dataclass(frozen=True)
class Artwork:
    """What to trace and how. Sizes named `*_width` are the widths the original is worked at, in pixels; every
    other size is relative to one of them, a length in thousandths of it and an area in millionths of its square,
    so a setting means the same at any width (`sizes` gives the pixels). Boxes are in the frame the paths are
    written in."""
    name: str
    url: str
    sha256: tuple[str, ...]                       # the original's: more than one where its server sends the same
    #                                               picture in several files, with its metadata and without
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
    #                                               are traced, at any level (`curve_settings`); 1 is no finer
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
    # the next five are the finest a trace is drawn: a level of detail is so many times coarser (`coarseness`)
    tolerance: float = 1.25                       # how far a curve may stray from the pixels' edge, in thousandths
    key_tolerance: float = 1.0417                 # of `fills_width`, and the line's of `key_width`
    min_area: float = 20.833                      # a block's patch smaller than this is dropped, in millionths of
    key_min_area: float = 8.6806                  # `fills_width` squared, and the line's and the spray's of
    spray_min_area: float = 4.1667                # `key_width` squared
    coarseness: float = 1                         # how many times as loosely as that it is traced (`coarser`)
    grid: int = 2                                 # path units to one unit of the frame: whole numbers, half a
    decimals: int = 0                             # unit fine, are shorter than tenths
    kind: str | None = None                       # what the original is (`KINDS`): where its settings start
    treatment: str | None = None                  # how its trace looks, if not as its kind does (`entry`)
    path: str | None = None                       # the original's file, for an entry that names one (`entries`)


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


LEVELS = ("rough", "low", "medium", "high")
# The colour spaces a pixel's nearest ink may be found in. sRGB is the picture's own numbers. In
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
INK_NAME = re.compile(r"[A-Za-z0-9_-]{1,64}")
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
AT_MOST = {"focus_detail": 16, "grid": 256, "decimals": 4}   # so many times finer is past any picture's pixels


def _finite(what: str, value: object) -> float:
    """A number an entry gives: TOML has `nan`, `inf` and booleans, and none of them is a size."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or abs(value) > BIGGEST or not math.isfinite(value):
        shown = repr(value) if len(repr(value)) <= 40 else repr(value)[:37] + "..."   # a 400-digit whole number
        raise ValueError(f"{what} must be a number, not {shown}")
    return value



def _setting(what: str, key: str, value: object) -> int | float:
    """A numeric setting an entry or `--set` gives: a number, whole where it counts pixels, and not below the
    least that means anything, so a wrong one is refused here by name and not by kento later."""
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
    return value.upper()   # as the vendored entries spell them, and kento writes them


def _ink_name(what: str, name: str) -> str:
    """An ink's name as kento writes it into a trace, as its layer's: plain, and not one a layer over the inks has."""
    if not INK_NAME.fullmatch(name) or name in {over.name for over in OVERS}:
        raise ValueError(f"{what}: an ink's name is 1 to 64 letters, digits, - or _, and not line or spray, not {name!r}")
    return name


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
    """An entry's `capture` table: `corners`, `levelled` and `saturation`, each checked as it is read."""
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


def _hashes(what: str, value: Any) -> tuple[str, ...]:
    """An original's SHA-256, or a list of them, each of another file of the same picture."""
    given = value if isinstance(value, list) else [value]
    if not given:
        raise ValueError(f"{what} must be a SHA-256 or a list of them, not an empty list")
    for v in given:
        if not isinstance(v, str):
            raise ValueError(f"{what} must be text, not {v!r}")
        if not SHA256.fullmatch(v):
            raise ValueError(f"{what} must be the original's SHA-256, 64 characters of 0-9 and a-f, not {v!r}")
        if given.count(v) > 1:
            raise ValueError(f"{what} lists {v} more than once")
    return tuple(given)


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
        elif key == "sha256":
            out[key] = _hashes(what, value)
        elif key in ("url", "path"):
            if not isinstance(value, str):
                raise ValueError(f"{what} must be text, not {value!r}")
            out[key] = str(folder / Path(value).expanduser()) if key == "path" else value
        elif key == "palette":
            if not isinstance(value, Mapping) or len(value) < 2:
                raise ValueError(f"{what} must be a table of two or more ink names and their colours, not {value!r}")
            out[key] = tuple((_ink_name(what, ink), _ink(f"{what}: {ink}", colour)) for ink, colour in value.items())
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
    """The artworks a TOML file enters, a table each under its name: the vendored ones in `ARTWORKS_FILE`, or
    those `--artworks` or `--config` names. Which file it is decides whether their traces are kept: `main` writes
    and checks only the vendored ones."""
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
    """An artwork's sizes in the pixels it is worked at: the windows whole and odd, as kento takes them."""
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
    """The odd whole number nearest `size`, 1 at least: a window kento's medians and modes take."""
    return max(1, 2*round((size - 1)/2) + 1)


def drafted(art: Artwork, by: float) -> Artwork:
    """The artwork worked at `by` times its widths, a draft. Every other size is relative to a width, so nothing
    else is scaled and the trace is the same picture from fewer pixels. The frame and the path units stay, so a
    draft is scored and drawn like the full trace. A curve's corners and tangents are still found over the same
    count of pixels, which a draft doesn't scale."""
    return dataclasses.replace(art, fills_width=max(1, round(art.fills_width*by)),
                               key_width=max(1, round(art.key_width*by)))


# ---------------- pixels: reading what kento hands back ----------------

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


def _hex(c: str) -> bytes:
    return bytes.fromhex(c[1:])


def by_darkness(palette: Sequence[tuple[str, str]]) -> list[tuple[str, str]]:
    """The palette with the paper first and the other blocks from lightest to darkest, the order they are laid."""
    luma = lambda c: .2126*int(c[1:3], 16) + .7152*int(c[3:5], 16) + .0722*int(c[5:7], 16)
    return [palette[0], *sorted(palette[1:], key=lambda nc: -luma(nc[1]))]


# ---------------- stage 2, rectify: a photograph's corners pulled square ----------------

def squared(art: Artwork, corners: tuple[Point, Point, Point, Point]) -> tuple[int, int]:
    """The size a photograph's `corners` are pulled square to: as wide as its top edge, in the frame's shape."""
    (x0, y0), (x1, y1), *_ = corners
    w = round(math.hypot(x1 - x0, y1 - y0))
    return w, round(w*art.frame[1]/art.frame[0])


# ---------------- stage 3, survey: a first palette ----------------

SURVEY_WIDTH = 400   # the width the picture is surveyed at: its main colours don't need more

SURVEYED = "survey.json"   # what `kento survey` and `kento measure` read


def kento_survey(art: Artwork, source: Path, colours: int, focus: bool = False, choose: Sequence[str] = ()
                 ) -> list[tuple[str, float]]:
    """`kento survey`: the rectified picture at `SURVEY_WIDTH`, smoothed by a 3 x 3 median and reduced to at most
    `colours` colours, each with its share of the pixels counted, lightest first; with `focus`, of the pixels in
    the artwork's `focus` boxes alone, each counted once. `choose` is `--accents N` or `--more N`, which keep N of
    those colours, as `surveyed` and `focus_surveyed` say."""
    h = round(SURVEY_WIDTH*art.frame[1]/art.frame[0])
    settings = with_focus(art, pixel_settings(art)) if focus else pixel_settings(art)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / SURVEYED).write_text(json.dumps(settings, allow_nan=False))
        said = kento_json(art, ["survey", folder / SURVEYED, source, "--colours", str(colours),
                                *size_flag(SURVEY_WIDTH, h), *(["--focus"] if focus else []), *choose], folder, source)
    try:
        total = int(said["pixels"]) or 1
        return [(str(c["colour"]), int(c["pixels"])/total) for c in said["colours"]]
    except (AttributeError, KeyError, TypeError, ValueError):
        raise KentoRefused(f"{art.name}: kento survey wrote {json.dumps(said)[:200]}, not a survey") from None


POOL = 64      # the colours a survey that keeps accents, or adds inks, chooses among


def surveyed(art: Artwork, source: Path, inks: int, accents: bool = False) -> list[tuple[str, float]]:
    """A palette of at most `inks` colours suggested for the artwork: the rectified picture, smoothed as it will
    be before its colours are mapped, reduced to that many colours (`kento survey`). A start for a person to pick
    from and name. Reduced so, the colours are the ones that cover the most of the picture. With `accents` the
    picture is reduced to `POOL` colours and kento keeps `inks` of them (`--accents`): the commonest first, then
    each time the one whose share's square root times its squared distance in Oklab from the nearest colour
    already chosen is greatest, so a graded ground takes few and a small saturated shape takes one, and a colour
    under 0.2% of the picture is a speck. Each colour's share is of the pool's picture: the pixels it would take
    from the colours left out aren't counted."""
    if accents:
        return kento_survey(art, source, max(POOL, inks), choose=["--accents", str(inks)])
    return kento_survey(art, source, inks)


def focus_surveyed(art: Artwork, source: Path, inks: int) -> list[tuple[str, float]]:
    """At most `inks` more inks suggested for the artwork from its `focus` boxes: the boxes' pixels, smoothed as
    `surveyed` smooths them and reduced to `POOL` colours (`kento survey --focus`), and of those the ones kento
    chooses to add to the inks the artwork has (`--more`), as `surveyed` chooses accents with those inks chosen
    from the start: the one the artwork is shortest of first. Each with its share of the boxes. What a face lacks
    when it is one flat ink: the palette was chosen over the whole picture, where a face is a twentieth."""
    return kento_survey(art, source, POOL, focus=True, choose=["--more", str(inks)])


def with_inks(art: Artwork, colours: Sequence[str]) -> Artwork:
    """The artwork with inks added to its palette, named `focus1` and on, to see what they would score."""
    return dataclasses.replace(art, palette=art.palette + tuple((f"focus{i}", c) for i, c in enumerate(colours, 1)),
                               laid=())


def mapped(art: Artwork, source: Path) -> tuple[float, float | None]:
    """How far the picture mapped to the artwork's palette is from the picture itself, as `--score` measures
    colour, and the same over its `focus` boxes alone if it has any, several boxes put together by their areas:
    found by `kento score` with no trace, at the survey's width with the settings scaled to it. It is what the
    inks and the smoothing cost before a line is laid or a curve fitted, so it compares palettes for one picture.
    It isn't a trace's score: a trace loses small patches, the more of them the more inks there are, and gains
    its line."""
    small = drafted(art, min(1.0, SURVEY_WIDTH/art.fills_width))
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / SCORE_SETTINGS).write_text(json.dumps(with_focus(small, pixel_settings(small)), allow_nan=False))
        said = kento_json(small, ["score", folder / SCORE_SETTINGS, source], folder, source)
    try:
        focus = said.get("focus")
        return float(said["colour"]), None if focus is None else float(focus["colour"])
    except (AttributeError, KeyError, TypeError, ValueError):
        raise KentoRefused(f"{art.name}: kento score wrote {json.dumps(said)[:200]}, not a palette's scores") from None


def palette_scores(art: Artwork, source: Path, counts: Sequence[int],
                   accents: bool = False) -> list[tuple[int, float]]:
    """For each count of inks, how many the survey found (it may find fewer) and the colour the picture would
    have mapped to them: the curve a palette's size is chosen against."""
    out = []
    for count in counts:
        inks = tuple((f"ink{i}", colour) for i, (colour, _) in enumerate(surveyed(art, source, count, accents)))
        tried = dataclasses.replace(art, palette=inks, laid=(), only={}, spray_over=())
        out.append((len(inks), mapped(tried, source)[0]))
    return out


def ink_counts(given: str) -> list[int]:
    """The counts of inks `--palette` is asked for: `12`, or `4-16` for each from 4 to 16."""
    found = re.fullmatch(r"(\d+)(?:-(\d+))?", given)
    lo, hi = (int(found[1]), int(found[2] or found[1])) if found else (0, 0)
    if not 2 <= lo <= hi <= 64:
        raise ValueError("--palette takes a count of inks from 2 to 64, or a range of them such as 4-16")
    return list(range(lo, hi + 1))


# ---------------- order: the blocks laid in an order that redraws fewer edges ----------------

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


# ---------------- stages 4 and 5, quantise and key, and stage 6, trace, by kento ----------------

# The kento that runs: its release's kento.wasm, one file for every machine, pinned as an original is (kento's ADR 0002)
KENTO_VERSION = "0.8.0"
KENTO_WASM = f"https://github.com/tcrossland/kento/releases/download/v{KENTO_VERSION}/kento.wasm"
KENTO_SHA256 = "e67fa9a7a27e5ee44bd76d7104ec9f93383bd438448fc901f3e129019802e5f2"
KENTO_RUN = "wasi:cli/run@0.2.12"   # the interface a WASI 0.2 command exports its `run` in
PIXEL_SETTINGS, CURVE_SETTINGS, TRACED = "pixels.json", "curves.json", "trace.json"   # kento's files in its folder


class KentoRefused(SystemExit):
    """kento refusing an entry, or failing on its original: a bench leaves that entry out, where a missing kento
    stops it. `refusal` is kento's own account of it, the line `--errors json` writes: `refused`, its kind, and
    `message`, with `coarsest` and `budget` when a search can't meet its budget, and the like; or nothing, when
    kento wrote no such line (a panic, or a refusal of the script's own)."""

    def __init__(self, message: str, refusal: Mapping[str, Any] | None = None) -> None:
        super().__init__(message)
        self.refusal: dict[str, Any] = dict(refusal or {})

    def __reduce__(self) -> tuple[Any, ...]:   # whole across a pool's processes
        return (type(self), (str(self), self.refusal))


ERRORS_JSON = ["--errors", "json"]   # a kento command's refusal as a line of JSON, its kind told by no wording


def refused(said: str) -> tuple[str, dict[str, Any]]:
    """kento's reason for failing, from what it wrote on standard error, and its refusal read if the last line is
    one: an object with `refused` and `message`, written back here as kento writes it as text (`kento: ` and the
    message), so a reason reads the same either way. Anything else, a panic or a stand-in's text, is kept as it
    was written, with no refusal read."""
    lines = said.strip().splitlines()
    try:
        last = json.loads(lines[-1])
    except (IndexError, ValueError):
        return said.strip(), {}
    if not (isinstance(last, dict) and isinstance(last.get("refused"), str) and isinstance(last.get("message"), str)):
        return said.strip(), {}
    return "\n".join([*lines[:-1], f"kento: {last['message']}"]), last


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
            stored(path, downloaded(KENTO_WASM, (KENTO_SHA256,), f"kento {KENTO_VERSION}'s kento.wasm"))
        except OSError as e:   # urllib's errors among them
            raise SystemExit(f"kento.wasm can't be downloaded from {KENTO_WASM}: {e}. Fetch it another way, such "
                             f"as `gh release download v{KENTO_VERSION} --repo tcrossland/kento --pattern kento.wasm "
                             f"--output {path}`") from None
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


def kento_found() -> None:
    """Stop now if there is no kento to run: the one `$KENTO` names, or kento.wasm and `wasmtime` to run it."""
    if os.environ.get("KENTO"):
        kento_exe()
    else:
        kento_component()


def run_kento(art: Artwork, args: Sequence[str | Path], work: Path, original: Path | None = None) -> bytes:
    """Run kento with `args`, whose paths are `work`, files in it, and `original`, and return what it writes to
    standard output: kento.wasm, in this process, granted those two folders and nothing else, the original's
    read-only; or the native kento `$KENTO` names. If kento fails, the run stops saying why: kento.wasm gives its
    reason on stderr alone, since WASI 0.2 carries no exit code, and an I/O error there names WASI's error number
    (`os error 44`, not 2). A command is given `--errors json`, so a refusal comes with its kind (`refused`)."""
    args = [*args, *ERRORS_JSON]
    if os.environ.get("KENTO"):
        ran = subprocess.run([kento_exe(), *map(str, args)], capture_output=True)
        if ran.returncode:
            why, refusal = refused(ran.stderr.decode(errors="replace"))
            raise KentoRefused(f"{art.name}: kento failed: {why or f'exit {ran.returncode}'}", refusal)
        return ran.stdout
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
    out: list[bytes] = []
    config.stdout_custom = lambda chunk: out.append(bytes(chunk))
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
        reason, refusal = refused(b"".join(said).decode(errors="replace"))
        raise KentoRefused(f"{art.name}: kento failed: " + "; ".join(filter(None, (reason, trapped)))
                           if reason or trapped else f"{art.name}: kento failed, giving no reason", refusal)
    return b"".join(out)


def kento_json(art: Artwork, args: Sequence[str | Path], work: Path, original: Path | None = None) -> Any:
    """What a kento command that answers in a line of JSON on standard output (`score`, `survey`, `measure`)
    says, read."""
    said = run_kento(art, args, work, original).decode(errors="replace").strip()
    try:
        return json.loads(said.splitlines()[-1])
    except (IndexError, ValueError):
        raise KentoRefused(f"{art.name}: kento {args[0]} wrote no line of JSON: {said[:200]!r}") from None


def size_flag(w: int, h: int) -> list[str]:
    """kento's `--size`, given in full: kento rounds no size it is given, and Python's `round` is half-to-even."""
    return ["--size", f"{w}x{h}"]


def rectified(art: Artwork, original: Path, w: int, h: int) -> bytes:
    """The original as kento's pixels see it (cropped to its `region`, pulled square, levelled and resaturated)
    resized to `w` by `h`, three bytes a pixel: what a trace is scored against, at any size."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / PIXEL_SETTINGS).write_text(json.dumps(pixel_settings(art), allow_nan=False))
        run_kento(art, ["rectify", folder / PIXEL_SETTINGS, original, "-o", folder / "rectified.ppm",
                        *size_flag(w, h)], folder, original)
        return checked_ppm(art, (folder / "rectified.ppm").read_bytes(), w, h, "rectified picture")


def drawn_trace(art: Artwork, text: str, w: int, h: int) -> bytes:
    """A trace's JSON text drawn by kento at exactly `w` by `h`, three bytes a pixel: each layer filled even-odd
    over the ones below, the same bytes on every machine."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / TRACED).write_text(text)
        run_kento(art, ["draw", folder / TRACED, "-o", folder / "drawn.ppm", *size_flag(w, h)], folder)
        return checked_ppm(art, (folder / "drawn.ppm").read_bytes(), w, h, "drawing")


def checked_ppm(art: Artwork, data: bytes, w: int, h: int, what: str) -> bytes:
    """The pixels of a PPM kento wrote, refused unless it is `w` by `h`."""
    try:
        pw, ph, pixels = read_ppm(data)
    except ValueError as e:
        raise KentoRefused(f"{art.name}: kento's {what} isn't a PPM this reads: {e}") from None
    if (pw, ph) != (w, h) or len(pixels) != w*h*3:
        raise KentoRefused(f"{art.name}: kento's {what} is {pw} x {ph}, where {w} x {h} was asked for")
    return pixels


def png(w: int, h: int, pixels: bytes, channels: int = 3) -> bytes:
    """A picture as a PNG, 8 bits a channel: `channels` 3 for RGB, 1 for grey, a row at a time with no filter."""
    if channels not in (1, 3) or len(pixels) != w*h*channels or w < 1 or h < 1:
        raise ValueError(f"{len(pixels)} bytes aren't a {w} x {h} picture of {channels} channel(s)")
    def chunk(kind: bytes, data: bytes) -> bytes:
        return len(data).to_bytes(4, "big") + kind + data + zlib.crc32(kind + data).to_bytes(4, "big")
    stride = w*channels
    rows = b"".join(b"\0" + pixels[y*stride:(y + 1)*stride] for y in range(h))
    header = w.to_bytes(4, "big") + h.to_bytes(4, "big") + bytes([8, 2 if channels == 3 else 0, 0, 0, 0])
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows, 6))
            + chunk(b"IEND", b""))


def pixel_settings(art: Artwork) -> dict[str, Any]:
    """kento's settings, version 1, for what its `pixels` reads of an artwork, in pixels. Its inks are in the
    order the blocks are laid (`laying`), so an index in kento's `blocks.pgm` is one in that order."""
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
    """The pixels sorted by kento: the blocks in the order they are laid, each pixel's block as its index in that
    order, and each of `OVERS`' masks the artwork has an ink for, by name. kento writes them into
    `work`, where they stay for `kento curves` with its settings beside them; with no folder they are read and
    let go. Unless `read`, they are left in the folder, and the grids returned are empty."""
    settings = pixel_settings(art)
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


def curve_settings(art: Artwork, px: Pixels, pixel: Mapping[str, Any]) -> dict[str, Any]:
    """kento's settings for `kento curves`: the ones its grids were sorted with, `pixel`, and what it traces them
    at, each ink's name, the level's sizes, the focus and the layers' inks. The sizes are the artwork's at a
    coarseness of 1, with its `coarseness` beside them, which kento multiplies in as `sizes` does, so a search
    (`within`) can loosen them try by try. In a focus the line and the spray keep a patch a level would drop, down
    to the least area over the focus's detail squared, or `speck` if that is larger: what their finest trace
    keeps, since under that they are specks, and a forehead shows them first."""
    finest = sizes(dataclasses.replace(art, coarseness=1))
    curves: dict[str, Any] = {"grid": art.grid, "decimals": art.decimals, "coarseness": art.coarseness,
                              "tolerance": finest.tolerance, "min_area": finest.min_area}
    if art.focus and art.focus_detail > 1:
        curves["focus"] = {"boxes": [list(b) for b in art.focus], "detail": art.focus_detail}
    for over in OVERS:
        if (ink := getattr(art, over.ink)) and over.name in pixel:
            curves[over.name] = {"fill": ink, "tolerance": getattr(finest, over.tolerance),
                                 "min_area": getattr(finest, over.min_area),
                                 "speck": getattr(finest, over.min_area)*FOCUS_SPECK}
    return {**pixel, "names": [name for name, _ in px.order], "curves": curves}


FOCUS_SPECK = 1.0   # the smallest patch of the line or the spray kept in a focus, over the least area the
#                     artwork has at a coarseness of 1


@dataclass(frozen=True)
class Over:
    """A layer laid over the blocks: where its ink and its pixels come from, and the sizes it is traced at. A
    new way to draw part of a picture is an entry in `OVERS`, not a branch in `pixels`, `curve_settings` and
    `pictures`."""
    name: str                                      # the layer's name in a trace's file
    ink: str                                       # the entry's setting that holds its colour; None there is no layer
    tolerance: str                                 # the two of `Sizes` it is traced at
    min_area: str
    picture: str                                   # its mask's file among `--stages`' pictures


OVERS = (Over("line", "line", "key_tolerance", "key_min_area", "3-key.ppm"),
         Over("spray", "spray", "key_tolerance", "spray_min_area", "3-spray.ppm"))   # bottom up


@dataclass(frozen=True)
class Pixels:
    """An artwork's pixels sorted into blocks and the layers over them (the line, the flecks), by kento: the same
    at every level of detail."""
    order: tuple[tuple[str, str], ...]            # the blocks in the order they are laid
    blocks: tuple[bytes, ...]                     # each pixel's block, as its index in `order`
    masks: tuple[tuple[str, tuple[bytes, ...]], ...] = ()   # each of `OVERS` the artwork has, by name: 0 or 1
    grids: Path | None = None                     # the folder the grids are kept in for kento to trace, their
    #                                               settings beside them

    def mask(self, name: str) -> tuple[bytes, ...] | None:
        return dict(self.masks).get(name)


def pixels(art: Artwork, source: Path, work: Path, read: bool = False) -> Pixels:
    """An artwork's pixels sorted by kento, their grids left in the folder `work` for kento to trace. They are
    read back only if `read`, for the pictures of `--stages`."""
    kento_found()   # one that can't be had is said now, not after the sorting
    order, grid, found_masks = through_kento(art, source, work, read)
    frozen = lambda rows: tuple(bytes(r) for r in rows)
    masks = tuple((name, frozen(rows)) for name, rows in found_masks.items())
    return Pixels(tuple(order), frozen(grid), masks, work)


def document(art: Artwork, px: Pixels) -> str:
    """The traced artwork as the JSON text the renderer reads, by `kento curves` from the grids in `px.grids`: a
    frame and its layers from the bottom up, each a name, a fill and its path data, in the frame times `grid`. The
    paper, each block (covering every later block too, so no gap opens between two fitted edges), then each of
    `OVERS` the work has, the key block's line and the spray. A file that says no `version` is version 1, which
    this is."""
    return _curves(art, px, [])[0]


def _curves(art: Artwork, px: Pixels, more: Sequence[str]) -> tuple[str, bytes]:
    """`kento curves` on the grids in `px.grids`, given `more` arguments: the trace it writes, and what it says."""
    if px.grids is None:
        raise ValueError("kento traces the grids in a folder, and these pixels have none")
    folder = px.grids
    settings = curve_settings(art, px, json.loads((folder / PIXEL_SETTINGS).read_text()))
    (folder / CURVE_SETTINGS).write_text(json.dumps(settings, allow_nan=False))
    (folder / TRACED).unlink(missing_ok=True)
    said = run_kento(art, ["curves", folder / CURVE_SETTINGS, folder, "-o", folder / TRACED, *more], folder)
    if not (folder / TRACED).is_file():
        raise KentoRefused(f"{art.name}: kento wrote no {TRACED}")
    return (folder / TRACED).read_bytes().decode(), said


def within(art: Artwork, px: Pixels, budget: int, finest: float = 1.0) -> tuple[str, float]:
    """The finest trace of at most `budget` bytes, and how many times coarser than the artwork's own settings it
    is: found by `kento curves --budget`, which tries eight times coarser, then `finest` times those settings
    (as fine as they are, unless told finer), then halves the range between them seven times by the geometric
    mean, keeping the finest try that fits. kento finds each layer's loops once for all the tries."""
    try:
        text, said = _curves(art, px, ["--budget", str(budget), *(["--finest", repr(finest)] if finest != 1 else [])])
    except KentoRefused as e:
        coarsest = e.refusal.get("coarsest")
        if e.refusal.get("refused") == "budget" and type(coarsest) is int:   # a size it can't meet, not a refusal
            raise SystemExit(f"{art.name} can't be traced in {budget} bytes: the coarsest trace is {coarsest}"
                             ) from None
        raise
    try:
        return text, float(json.loads(said.decode(errors="replace").strip().splitlines()[-1])["by"])
    except (IndexError, KeyError, TypeError, ValueError):
        raise KentoRefused(f"{art.name}: kento curves --budget wrote {said[:200]!r}, not the coarseness it chose"
                           ) from None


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
    trace at the budget is better by more than `STRUCTURE_BAR` (`structure` scores a trace's text), so a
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


def levels_block(name: str, found: Sequence[Found]) -> str:
    """The levels found, as an entry in an artworks file writes them: its `levels` table."""
    lines = [f"{f.level} = {{ grid = {f.grid}, coarseness = {f.coarseness:g} }}   # {f.size:,} bytes"
             + ("" if f.structure is None else f", structure {f.structure:.4f}") for f in found]
    return f"[{name}.levels]\n" + "\n".join(lines)


def target(art: Artwork, level: str, into: Path | None = None) -> Path:
    """A level's trace file, in the folder the traces are written to: `into`, or the vendored ones' (`ART`)."""
    return (ART if into is None else into) / f"{art.name}.{level}.trace.json.gz"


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

def apart(old: str | None, new: str) -> float | None:
    """How far a committed trace's text is from a fresh one's: 0 only for the same text, else the larger of two
    shares, the path data whose length differs, layer by layer, and the sub-paths whose number does. None when
    they aren't one picture's layers (another frame, other inks or another order, or a file of another version,
    whose layers hold other things) or `old` isn't a trace at all. A check passes only the same text; this says
    how far off a trace that differs is. It measures sizes and counts, not coordinates: two texts of the same
    sizes are the least distance apart."""
    if old == new:
        return 0.0
    try:
        a, b = json.loads(old or ""), json.loads(new)
        if (a["width"], a["height"]) != (b["width"], b["height"]) or a.get("version", 1) != b.get("version", 1):
            return None
        mine, fresh = ([(str(layer["name"]), str(layer["fill"]), str(layer["d"])) for layer in doc["layers"]]
                       for doc in (a, b))
    except (ValueError, TypeError, KeyError, IndexError):
        return None
    if [v[:2] for v in mine] != [v[:2] for v in fresh]:
        return None
    chars = sum(abs(len(x[2]) - len(y[2])) for x, y in zip(mine, fresh))/max(1, sum(len(x[2]) for x in mine))
    paths = (sum(abs(x[2].count("M") - y[2].count("M")) for x, y in zip(mine, fresh))
             /max(1, sum(x[2].count("M") for x in mine)))
    return max(chars, paths, sys.float_info.min)


def passed(far: float | None) -> bool:
    """Whether a level whose committed file is `far` from a fresh trace passes a check: kento gives the same bytes
    on every platform, so only the same text does."""
    return far == 0


def verdict(far: float | None) -> str:
    """What a check says of a level whose committed file is `far` from a fresh trace."""
    if far is None:
        return "differs from a fresh trace: not the same version, frame and inks"
    if far == 0:
        return "up to date"
    apart_by = "the same sizes, other coordinates" if far == sys.float_info.min else f"{far:.2%} apart"
    return f"differs from a fresh trace: {apart_by}, where kento's pixels give the same text"


def compared(art: Artwork, px: Pixels, into: Path | None = None) -> list[tuple[Path, str | None, str]]:
    """Each level's committed file in `into`, the text it holds (None if there is none) and a fresh trace's text."""
    return [(target(art, level, into), committed(target(art, level, into)), document(at_level(art, level), px))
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


def side_by_side(panes: Sequence[bytes], w: int, h: int, border: int = 0) -> tuple[int, int, bytes]:
    """Pictures of `w` by `h`, three bytes a pixel, each framed in `border` pixels of white and put side by side
    from left to right: the width and height of the whole, and its pixels."""
    pw, ph = w + 2*border, h + 2*border
    white = b"\xff"*(3*pw*border)
    rows = []
    for y in range(h):
        rows.append(b"".join(b"\xff"*(3*border) + pane[y*w*3:(y + 1)*w*3] + b"\xff"*(3*border) for pane in panes))
    top = white*len(panes)
    return pw*len(panes), ph, b"".join([top, *rows, top])


def diff_picture(art: Artwork, old: str, new: str, png_path: Path) -> float:
    """Write the committed trace `old`, the fresh trace `new` and the difference between them side by side as
    `png_path`, each pane drawn by kento at the committed frame's size times `DIFF_SCALE` in an 8-pixel white
    border, and return the share of pixels that differ."""
    w, h = diff_size(old)
    a, b = drawn_trace(art, old, w, h), drawn_trace(art, new, w, h)
    pane, changed = difference_pixels(a, b)
    whole = side_by_side((a, b, pane), w, h, border=8)
    png_path.parent.mkdir(parents=True, exist_ok=True)
    png_path.write_bytes(png(*whole))
    return changed/(w*h)


def drawable(text: str) -> bool:
    """Whether a committed file's text reads as a trace: a frame above 0 and layers `svg` takes. kento may still
    refuse to draw it (`pictured`)."""
    try:
        w, h = diff_size(text)
        svg(text)
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
        return False
    return w > 0 and h > 0


def pictured(art: Artwork, old: str, new: str, png_path: Path) -> str:
    """Draw the diff picture of a committed trace `old` and a fresh one `new` as `png_path` (`diff_picture`), and
    say what came of it. A picture is only ever a report: one that can't be drawn says why, and never changes a
    check's verdict."""
    if not drawable(old):
        return "no picture: the committed file isn't a trace"
    if diff_size(old) != diff_size(new):   # one stretched over the other would differ everywhere
        return "no picture: the committed trace has another frame"
    try:
        share = diff_picture(art, old, new, png_path)
    except KentoRefused as e:
        return f"no picture: {str(e).removeprefix(f'{art.name}: ')[:200]}"
    except OSError as e:
        return f"no picture: {e}"
    return f"{share:.2%} of pixels differ: {png_path}"


def diff_name(path: Path) -> str:
    """A diff picture's file name, from its committed trace's: `great-wave.high.diff.png`."""
    return path.name.removesuffix(".trace.json.gz") + ".diff.png"


# ---------------- stage 1, source ----------------

PLAIN = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/._-+ ")

def source(art: Artwork, given: Path | None, cache: Path) -> Path:
    """The original's file, the one given, one already in `cache` (named by the first sixteen characters of its
    SHA-256) or one downloaded into it, refused unless its SHA-256 is one the entry names. A file in `cache` that
    doesn't match is passed over, and replaced by the download if it has the download's name.
    `given` is a path and nothing else: one whose name isn't plain (`PLAIN`), which a program handed it could read
    as more than a file, is copied into `cache` under a plain name first."""
    if given is None and art.path:
        given = Path(art.path)
    sha = lambda data: hashlib.sha256(data).hexdigest()
    either = " or ".join(art.sha256)
    if given is not None:
        path = given.expanduser().resolve()
        if not path.is_file():
            raise SystemExit(f"{given} isn't a file: --source takes the original's path")
        data = path.read_bytes()
        if sha(data) not in art.sha256:
            raise SystemExit(f"{path} isn't {art.name}'s original: its SHA-256 is {sha(data)}, not {either}")
    else:
        # a file kept under a hash's first characters is used if it is the original: one that isn't (a download
        # cut short, a copy of something else) is passed over, and a fresh download takes its place
        kept = [p for one in art.sha256 for p in sorted(cache.glob(f"{one[:16]}*")) if p.is_file()]
        found = next(((p, d) for p, d in ((p, p.read_bytes()) for p in kept) if sha(d) in art.sha256), None)
        if found:
            path, data = found
        elif not art.url:
            if kept:
                raise SystemExit(f"{kept[0]} isn't {art.name}'s original: its SHA-256 is {sha(kept[0].read_bytes())}, "
                                 f"not {either}")
            raise SystemExit(f"{art.name}'s original isn't published: give its file with --source, or keep it in the "
                             f"--originals folder under a name that starts {' or '.join(v[:16] for v in art.sha256)}")
        else:
            suffix = Path(art.url).suffix if Path(art.url).suffix[1:].isalnum() else ""
            data = downloaded(art.url, art.sha256, f"{art.name}'s original")
            path = stored(cache / f"{sha(data)[:16]}{suffix}", data)   # named for the file that came, of those it may be
    if not set(str(path)) <= PLAIN:
        suffix = path.suffix if path.suffix[1:].isalnum() else ""
        path = cache / f"{sha(data)[:16]}{suffix}"
        path.write_bytes(data)
    return path


class RefusedDownload(SystemExit):
    """A download whose SHA-256 isn't the one it should have. `data` is what came, for `--refused` to keep."""

    def __init__(self, message: str, data: bytes) -> None:
        super().__init__(message)
        self.data = data

    def __reduce__(self) -> tuple[Any, ...]:   # whole across a pool's processes
        return type(self), (str(self), self.data)


# what a file is by the bytes it starts with, and the ending its name takes
SIGNATURES = ((b"\xff\xd8\xff", "a JPEG", ".jpg"), (b"\x89PNG\r\n\x1a\n", "a PNG", ".png"),
              (b"II*\0", "a TIFF", ".tif"), (b"MM\0*", "a TIFF", ".tif"))


def file_type(data: bytes) -> tuple[str, str]:
    """What a file is by its first bytes, whatever its name or its server calls it, and an ending for its name."""
    for start, kind, suffix in SIGNATURES:
        if data.startswith(start):
            return kind, suffix
    head = data[:1024].lower()
    if b"<html" in head or b"<!doctype html" in head:   # a server's error or challenge page, at the picture's address
        return "an HTML page", ".html"
    return "of no type known here", ".bin"


def keep_refused(name: str, data: bytes, folder: Path) -> str:
    """Write a refused download into `folder`, named for the artwork, the file's own SHA-256 and what it is, and
    say where it is. One that can't be written says why: the download is refused either way."""
    path = folder / f"{name}.{hashlib.sha256(data).hexdigest()[:16]}{file_type(data)[1]}"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    except OSError as e:
        return f"not kept: {e}"
    return f"kept as {path}"


def downloaded(url: str, sha256: tuple[str, ...], what: str) -> bytes:
    """The file at `url`, refused unless its SHA-256 is one of `sha256`: `what` it should be says why, with the size
    and type of what came."""
    print(f"downloading {url}", file=sys.stderr)
    request = urllib.request.Request(url, headers={"User-Agent": "comicspec-trace-art"})
    with urllib.request.urlopen(request, timeout=120) as response:
        data = response.read()
    found = hashlib.sha256(data).hexdigest()
    if found not in sha256:   # checked before it is kept: a wrong file never lands in the folder
        raise RefusedDownload(f"{url} isn't {what}: its SHA-256 is {found}, not {' or '.join(sha256)}. "
                              f"It is {len(data):,} bytes, {file_type(data)[0]}", data)
    return data


def stored(path: Path, data: bytes) -> Path:
    """`path`, once `data` is in it: written whole, then moved, since two runs at once may want one file, and
    neither may read half of it."""
    part = path.with_name(f".{path.name}.{os.getpid()}.part")
    try:
        part.write_bytes(data)
        part.replace(path)
    finally:
        part.unlink(missing_ok=True)
    return path


# ---------------- the stages' pictures ----------------

def ppm(rows: Rows, colours: Sequence[str]) -> bytes:
    """Rows of colour indices as a binary PPM."""
    inks = [_hex(c) for c in colours]
    return b"P6\n%d %d\n255\n" % (len(rows[0]), len(rows)) + b"".join(inks[v] for row in rows for v in row)


def svg(text: str) -> str:
    """A trace's JSON text as a standalone SVG, drawn as the renderer draws it."""
    data = json.loads(text)
    paths = "".join(f'<path d="{v["d"]}" fill="{v["fill"]}" fill-rule="evenodd"/>' for v in data["layers"])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {data["width"]} {data["height"]}">'
            f"{paths}</svg>\n")


def pictures(art: Artwork, px: Pixels) -> dict[str, bytes | str]:
    """What each stage after `rectify` made, by file name: the blocks as a PPM in their own colours, each mask
    over them (the line, the flecks) as a PPM in black on white, and each level's trace as its JSON text, which
    `staged` writes as an SVG."""
    out: dict[str, bytes | str] = {"2-quantise.ppm": ppm(px.blocks, [c for _, c in px.order])}
    for over in OVERS:
        if mask := px.mask(over.name):
            out[over.picture] = ppm(mask, ["#FFFFFF", "#000000"])
    for level in LEVELS:
        if level in art.levels:
            out[f"4-{level}.svg"] = document(at_level(art, level), px)
    return out


def staged(art: Artwork, original: Path, px: Pixels, out: Path) -> list[Path]:
    """Write every stage's picture into `out` as PNG and SVG, and say which files: the rectified original, the
    blocks, the line and the flecks, and each level's trace, as an SVG and as a PNG of it drawn by kento beside
    the rectified original."""
    out.mkdir(parents=True, exist_ok=True)
    w = art.frame[0]*2
    h = round(w*art.frame[1]/art.frame[0])
    flat = rectified(art, original, w, h)
    (out / "1-rectify.png").write_bytes(png(w, h, flat))
    written = [out / "1-rectify.png"]
    for name, content in pictures(art, px).items():
        path = out / name
        if isinstance(content, bytes):
            path = path.with_suffix(".png")
            path.write_bytes(png(*read_ppm(content)))
        else:
            path.write_text(svg(content))
            written.append(path)
            path = path.with_suffix(".png")
            path.write_bytes(png(*side_by_side((flat, drawn_trace(art, content, w, h)), w, h)))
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


def measured(art: Artwork, source: Path) -> Measures:
    """The original's measures, at `MEASURE_WIDTH` (`kento measure`), before it is levelled or resaturated."""
    bare = altered(art, levelled=None, saturation=100)
    h = round(MEASURE_WIDTH*art.frame[1]/art.frame[0])
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / SURVEYED).write_text(json.dumps(pixel_settings(bare), allow_nan=False))
        said = kento_json(art, ["measure", folder / SURVEYED, source, *size_flag(MEASURE_WIDTH, h)], folder, source)
    try:
        return Measures(**{k: float(said[k]) for k in ("colour", "line", "edge", "texture", "spread")})
    except (AttributeError, KeyError, TypeError, ValueError):
        raise KentoRefused(f"{art.name}: kento measure wrote {json.dumps(said)[:200]}, not its measures") from None


# The thresholds between kinds, set by hand from the artworks traced so far: they sort those, and a picture unlike
# them may fall on the wrong side. `EDGED` moved from .075 to .072 when kento took the measures over, where
# kento measures `pop-mona`'s edge just under .075
GREY, STROKES = .05, .15        # a woodcut has less colour than this and more line
LINED, EDGED = .075, .072       # a print has this much line, or edges this hard,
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
    over the frame hides. kento works each out (`kento score`), the same on every machine."""
    colour: float
    structure: float
    accents: float


@dataclass(frozen=True)
class Line:
    """How a trace's line compares with the original's, each a share from 0 to 1: `kept`, how much of the
    original's line the trace's covers, and `stray`, how much of the trace's line isn't in the original. A pixel
    counts as covered within 1.5 thousandths of the width of the other's line, so a stroke drawn a pixel off is
    kept, where `colour` and `structure` count it twice, once as missing and once as wrong."""
    kept: float
    stray: float


@dataclass(frozen=True)
class Focus:
    """How far a drawn trace is from the original over the artwork's `focus` boxes alone: `colour` and
    `structure` as a `Score` has them, each box scored as a picture of its own and put together by their areas. A
    face is a twentieth of a portrait, and the whole picture's scores barely move when it goes wrong."""
    colour: float
    structure: float


SCORE_SETTINGS, SCORED = "score.json", "scored.json"   # what `kento score` reads, in the grids' folder


def with_focus(art: Artwork, settings: dict[str, Any]) -> dict[str, Any]:
    """kento's settings with the artwork's `focus` boxes in them, for `kento score` to score each on its own:
    in its curves, where a trace already has them if they are traced finer, or added there at a detail of 1,
    which traces them no finer."""
    if not art.focus or "focus" in settings.get("curves", {}):
        return settings
    size = sizes(art)
    curves = settings.get("curves") or {"grid": art.grid, "tolerance": size.tolerance, "min_area": size.min_area}
    return {"names": [n for n, _ in laying(art)], **settings,   # curves need a name for each ink
            "curves": {**curves, "focus": {"boxes": [list(b) for b in art.focus], "detail": 1}}}


def scores(art: Artwork, original: Path, px: Pixels, text: str) -> tuple[Score, Line | None, Focus | None]:
    """A trace's scores against the original (`kento score`): the trace drawn at the frame's size against the
    original rectified at it, its noise left in, so more smoothing never scores better by itself. With its line
    against the line kento found (`line.pgm` beside the grids), if the artwork has one, and over its `focus`
    boxes, if it has any."""
    if px.grids is None:
        raise ValueError("kento scores a trace beside its grids, and these pixels have none")
    folder = px.grids
    (folder / SCORE_SETTINGS).write_text(json.dumps(with_focus(art, curve_settings(art, px, pixel_settings(art))),
                                                    allow_nan=False))
    (folder / SCORED).write_text(text)
    line = folder / "line.pgm"
    against_line: list[str | Path] = ["--line", line] if art.line and line.is_file() else []
    said = kento_json(art, ["score", folder / SCORE_SETTINGS, original, folder / SCORED, *against_line], folder,
                      original)
    try:
        focus, lined = said.get("focus"), said.get("line")
        return (Score(float(said["colour"]), float(said["structure"]), float(said["accents"])),
                None if lined is None else Line(float(lined["kept"]), float(lined["stray"])),
                None if focus is None else Focus(float(focus["colour"]), float(focus["structure"])))
    except (AttributeError, KeyError, TypeError, ValueError):
        raise KentoRefused(f"{art.name}: kento score wrote {json.dumps(said)[:200]}, not a trace's scores") from None


def focus_said(focus: Focus | None) -> str:
    return "" if focus is None else f", focus colour {focus.colour:.2f}%, structure {focus.structure:.4f}"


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
    seconds: float     # to trace and score this level, the pixels already sorted
    coarser: float | None = None   # for the trace fitted to a size: how many times as coarse as the finest level
    line: Line | None = None       # its line against the original's, if the artwork has one
    focus: Focus | None = None     # its score over the artwork's `focus` boxes, if it has any


FIT = "fit"     # the name a bench gives the trace fitted to a size, where a level's name goes
FINER = .25     # how much finer than its finest level a fitted trace may go, so bytes saved can be spent on detail


def benched(art: Artwork, original: Path, tmp: Path, budget: int | None = None) -> tuple[float, list[Benched]]:
    """The seconds it took to sort an artwork's pixels, and each level it has, traced and scored. With a `budget` in bytes, one trace more: the finest that fits it, from
    a quarter as coarse as the artwork's finest level to eight times, which puts every picture and every change
    on one scale. An artwork that can't be traced that small has no such row."""
    start = time.perf_counter()
    grids = tmp / "grids"
    grids.mkdir(exist_ok=True)
    px = pixels(art, original, grids)
    sorting = time.perf_counter() - start
    rows = []
    for level in LEVELS:
        if level in art.levels:
            start = time.perf_counter()
            text = document(at_level(art, level), px)
            s, line, focus = scores(art, original, px, text)
            rows.append(Benched(art.name, level, len(text), len(packed(text)), s.colour, s.structure, s.accents,
                                time.perf_counter() - start, line=line, focus=focus))
    finest = [level for level in LEVELS if level in art.levels][-1:]
    if budget is not None and finest:
        start = time.perf_counter()
        try:
            text, by = within(at_level(art, finest[0]), px, budget, finest=FINER)
        except KentoRefused:
            raise   # kento refusing the entry, which `bench_one` leaves out, and not a budget it can't meet
        except SystemExit as e:
            print(e, file=sys.stderr)
        else:
            s, line, focus = scores(art, original, px, text)
            rows.append(Benched(art.name, FIT, len(text), len(packed(text)), s.colour, s.structure, s.accents,
                                time.perf_counter() - start, by, line, focus))
    return sorting, rows


def bench_one(art: Artwork, cache: Path, budget: int | None = None) -> tuple[float, list[Benched]] | str:
    """`benched` for an artwork whose original is in `cache` or can be had, in a folder of its own, so several can
    run at once; or why it can't be benched: its original can't be had, or kento refuses the entry or fails."""
    try:
        original = source(art, None, cache)
    except (SystemExit, OSError) as e:   # no original to hand, or its download failed
        return str(e)
    with tempfile.TemporaryDirectory() as tmp:
        try:
            return benched(art, original, Path(tmp), budget)
        except KentoRefused as e:
            return str(e)


# ---------------- tune: one setting's values either side of the entry's ----------------

# The smallest change in a score worth calling better. They were set at how far two machines' scores moved when
# another program drew and compared the traces; kento scores alike everywhere, and the bars stay as they were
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


def tune_one(art: Artwork, original: Path, budget: int | None) -> list[Benched]:
    """`benched` in a folder of its own, so several values can be tried at once."""
    with tempfile.TemporaryDirectory() as tmp:
        return benched(art, original, Path(tmp), budget)[1]


# Settings of the line. Both scores reward a line that is thinner or left out: a stroke a pixel off costs more than
# no stroke. On nine lined prints a smaller `key_window` scored better in colour on eight and drew a broken line
LINE_SETTINGS = frozenset({"key_width", "key_smooth", "key_window", "key_threshold", "spray_threshold"})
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
    """Which value to prefer to the entry's, if any: one that is better by more than the bars in `structure` or
    in `colour`, and not worse by that much in the other; of several, the best by structure. The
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
        return f"none of these beats {key} {own}, as entered, by more than the bars ({bars}), {where}"
    best = scores[min(better, key=lambda v: scores[v].structure)]
    value = next(v for v in better if scores[v] is best)
    return (f"{key} {value} does better than {own}, as entered, {where}: structure {best.structure:.4f} against "
            f"{mine.structure:.4f}, colour {best.colour:.2f}% against {mine.colour:.2f}% (the bars: {bars})")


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


# The vendored artworks, a table each in `ARTWORKS_FILE`: their traces are written to `ART` and checked there
ARTWORKS = entries(ARTWORKS_FILE)


def main(argv: Sequence[str] | None = None) -> int:
    with tempfile.TemporaryDirectory() as grids:   # the grids, kept for kento to trace until the run is over
        return traced(argv, Path(grids))


def traced(argv: Sequence[str] | None, grids: Path) -> int:
    """`main`, with a folder for the grids that lasts the run."""
    parser = argparse.ArgumentParser(description="Trace an artwork in the public domain to vector paths.")
    parser.add_argument("name", nargs="*",
                        help="an artwork entered in the file --artworks names, or in the one --config names; --bench "
                             "takes several, or none for every entry")
    parser.add_argument("--artworks", type=Path, metavar="FILE",
                        help="the TOML file of the vendored entries, whose traces are written to and checked in "
                             "--into's folder; scripts/artworks.toml if not given")
    parser.add_argument("--into", type=Path, default=ART, metavar="DIR",
                        help="the folder the vendored traces are written to and checked in; src/comicspec/art if "
                             "not given")
    parser.add_argument("--config", type=Path, metavar="FILE",
                        help="a TOML file of more entries, to try pictures out; no trace of one is written or checked")
    parser.add_argument("--source", type=Path, help="the original's file, a path; downloaded if not given")
    parser.add_argument("--originals", type=Path, metavar="DIR",
                        help="keep downloaded originals in DIR, and use the ones already there")
    parser.add_argument("--check", action="store_true",
                        help="compare with the committed files, which pass only if the same; write nothing but "
                             "--diffs' pictures and --refused's file")
    parser.add_argument("--diffs", type=Path, metavar="DIR",
                        help="with --check, write a picture into DIR of each level that isn't up to date: the "
                             "committed trace, the fresh one and the pixels that differ, side by side")
    parser.add_argument("--refused", type=Path, metavar="DIR",
                        help="with --check, keep in DIR a download that is refused because it isn't the original, "
                             "named for what it is")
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
    args = parser.parse_args(argv)
    for flag in ("artworks", "into", "config"):   # a quoted ~ is the home folder too, as with --diffs
        if (given := getattr(args, flag)) is not None:
            try:
                setattr(args, flag, given.expanduser())
            except RuntimeError as e:   # ~someone who isn't a user here
                parser.error(f"--{flag}: {e}")
    vendored, tried = ARTWORKS, {}
    if args.artworks is not None:
        try:
            vendored = entries(args.artworks)
        except ValueError as e:
            parser.error(str(e))
    if not args.into.is_dir():
        parser.error(f"--into takes the folder the traces are in, and {args.into} is not one")
    if args.config is not None:
        try:
            tried = entries(args.config)
        except ValueError as e:
            parser.error(str(e))
        if clash := sorted(set(tried) & set(vendored)):
            parser.error(f"{args.config.name} enters {', '.join(clash)}, which "
                         f"{(args.artworks or ARTWORKS_FILE).name} already has")
    known = {**vendored, **tried}
    names: list[str] = list(dict.fromkeys(args.name)) or (list(known) if args.bench else [])
    for name in names:
        if name not in known:
            parser.error(f"no artwork {name!r}; there are {', '.join(sorted(known))}")
    if len(names) != 1 and not args.bench:
        parser.error("name one artwork; only --bench takes several, or none for every entry")
    art = known[names[0]]
    suggests = args.kind is True   # a bare --kind is a thing to do; with a kind it is a setting for a run
    # the runs whose trace is kept: written to --into's folder, checked against it, or written where -o says
    kept = not (args.bench or args.score or args.stages is not None or args.tune is not None or suggests
                or args.order or args.levels or args.palette is not None)
    if not args.bench and names[0] in tried and (args.check or not any(
            (args.budget is not None, args.palette is not None, args.stages is not None, args.order, args.levels, args.score,
             suggests, args.tune is not None))):
        parser.error(f"{names[0]} is entered in {args.config.name}, not vendored: no trace of it is written or "
                     "checked. Use --stages, --score, --kind, --palette, --order, --levels, --bench, "
                     "--tune or --budget with -o")
    fits = args.bench or args.tune is not None   # the two that take --budget as a size to fit a trace to
    if args.budget is not None and args.output is None and not fits:
        parser.error("--budget needs -o")
    if args.budget is not None and not 1 <= args.budget <= 100_000:   # a nan is refused here too
        parser.error("--budget takes kilobytes, from 1 to 100000")
    if args.output is not None and (args.tune is not None or (args.budget is None and not args.bench)):
        parser.error("-o goes with --budget or --bench")
    for flag in ("diffs", "refused"):   # found out now, not after minutes of tracing
        if (given := getattr(args, flag)) is None:
            continue
        folder = given.expanduser()   # checked and written as the same folder, a quoted ~ included
        setattr(args, flag, folder)
        if not args.check:
            parser.error(f"--{flag} goes with --check")
        if folder.exists() and not folder.is_dir():
            parser.error(f"--{flag} takes a folder, and {folder} is a file")
        nearest = folder.resolve()   # the folder, or the nearest folder above it that is there
        while not nearest.exists():
            nearest = nearest.parent
        if not nearest.is_dir() or not os.access(nearest, os.W_OK):
            parser.error(f"--{flag} {folder} can't be written: {nearest} isn't a folder this run may write in")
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
            except (SystemExit, OSError):   # no original to hand, or kento refused: what follows says so, as it would have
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
                    results = (pool.map(bench_one, arts, [cache]*len(arts), [budget]*len(arts))
                               if pool else (bench_one(art, cache, budget) for art in arts))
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
        try:
            original = source(art, args.source, cache)
        except RefusedDownload as e:
            if args.refused is None:
                raise
            raise SystemExit(f"{e}; {keep_refused(art.name, e.data, args.refused)}") from None
        if args.tune is not None:
            budget = None if args.budget is None else round(args.budget*1000)
            sys.path.insert(0, str(Path(__file__).resolve().parent))   # as for --bench: workers import this script
            try:
                with concurrent.futures.ProcessPoolExecutor(args.jobs) if args.jobs > 1 else contextlib.nullcontext() as pool:
                    arts = [a for _, a in tried_values]
                    tuned_rows = (pool.map(tune_one, arts, [original]*len(arts), [budget]*len(arts))
                                  if pool else (tune_one(a, original, budget) for a in arts))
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
            for said, inked in ((f"with {len(suggested_inks)} more inks", more),
                                (f"the entry's {len(art.palette)} inks", art)):
                colour, focus = mapped(inked, original)
                print(f"{said}: colour {colour:.2f}%, focus colour {focus or 0:.2f}%")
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
            print(f"the entry's {len(art.palette)} inks: colour {mapped(art, original)[0]:.2f}%")
            return 0
        if suggests:
            print(suggestion(measured(art, original)))
            return 0
        if args.order:
            # the blocks alone: the line and the spray play no part in their order
            blocks, grid, _ = through_kento(dataclasses.replace(art, line=None, spray=None), original)
            shared = edges(grid, len(blocks))
            best = arrange(shared)
            total = sum(map(sum, shared))//2 or 1
            print("laid = [" + ", ".join(f'"{blocks[i][0]}"' for i in best) + "]")
            print(f"an edge is drawn {redrawn(shared, range(len(blocks)))/total:.2f} times as it is laid now, "
                  f"{redrawn(shared, best)/total:.2f} times in this order")
            return 0
        px = pixels(art, original, grids, read=args.stages is not None)
        if args.levels:
            print(levels_block(art.name, found_levels(art, px, lambda text: scores(art, original, px, text)[0].structure)))
            return 0
        if args.stages is not None:
            for path in staged(art, original, px, args.stages):
                print(path)
            return 0
        if args.score:
            for level in LEVELS:
                if level in art.levels:
                    text = document(at_level(art, level), px)
                    print(scored(target(art, level, args.into), text, *scores(art, original, px, text)))
            return 0
    if args.budget is not None:
        text, by = within(at_level(art, "high"), px, round(args.budget*1000))
        args.output.write_text(text)
        print(f"{report(args.output, text)}, {by:.2f} times as coarse as high")
        return 0
    if args.check:
        fars = []
        for path, old, new in compared(art, px, args.into):
            far = apart(old, new)
            fars.append(far)
            print(f"{path.name}: {verdict(far)}")
            if args.diffs is not None and far != 0 and old is not None:
                print(f"  {pictured(art, old, new, args.diffs / diff_name(path))}")
        return 0 if all(passed(far) for far in fars) else 1
    for level in LEVELS:
        text, path = document(at_level(art, level), px), target(art, level, args.into)
        write(path, text)
        print(report(path, text))
    return 0


if __name__ == "__main__":
    sys.exit(main())
