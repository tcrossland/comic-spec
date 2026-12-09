"""A strip style's line on scenery: backgrounds and props drawn in the line its figures take. `ligne-claire` evens
their ink outlines as it evens a figure's. `hatched` shades their fills by tone: pen strokes like a figure's over
a large shape, on its side away from the light, and a pattern of lines over a small dark one."""
from __future__ import annotations

import hashlib
import re

from .figure import HATCH_W, Hatch, clear, hatched
from .geometry import INK, Box, Markup, Point
from .palette import luma, rgb

GAP = 5.0             # between hatching lines, in page units at any zoom: wider than a figure's, scenery being behind it
MID, DARK = .8, .4    # a large shape's tone below which its far side is hatched, and below which all of it is, crossed
FINE, BLACK = .58, .2  # a small shape's tone below which it takes the line pattern, and below which the crossed one
VIVID = .5            # how far a saturated fill counts as lighter than its luma: a red awning is colour, not shadow
BIG, SMALL = 40, 6    # a shape's lesser side, in scene units: strokes from BIG up, a pattern from SMALL, nothing under
ZOOMS = (.5, 1.5)     # the hatching keeps its spacing on the page between these zooms, and follows the camera past them
SEED = 1

SHAPES = ("rect", "path", "circle", "ellipse")
# a shape with a hex fill, or a run the pass leaves alone: clip paths, masks and patterns, whose shapes aren't drawn
_SHAPE = re.compile(r'<(clipPath|mask|pattern|defs)\b.*?</\1>'
                    r'|<(' + "|".join(SHAPES) + r')( [^>]*?\bfill="(#[0-9A-Fa-f]{6}|#[0-9A-Fa-f]{3})"[^>]*)></\2>', re.S)
_LINE = re.compile(r' (?:stroke|stroke-width|stroke-linejoin|stroke-linecap|stroke-dasharray)="[^"]*"')
_NUMBER = re.compile(r"-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
_COMMAND = re.compile(r"([MmLlHhVvCcSsQqTtAaZz])([^MmLlHhVvCcSsQqTtAaZz]*)")   # not `e`, which is a number's exponent
_USED = re.compile(r'url\(#hh([12])-(\d+)\)')


def tone(c: str) -> float:
    """How light a fill reads, from 0 to 1: its luma, raised by its saturation, so strong colour isn't taken for shade."""
    r, g, b = rgb(c)
    hi, y = max(r, g, b), luma(c)
    return y + (1 - y)*VIVID*((hi - min(r, g, b))/hi if hi else 0)


def path_box(d: str) -> Box | None:
    """A path's box from its end points and control points, which holds the path: wider than a curve's own box,
    which its clip forgives. None for path data it can't read."""
    xs: list[float] = []
    ys: list[float] = []
    x = y = 0.0
    if re.search(r"[^MmLlHhVvCcSsQqTtAaZzeE\d\s.,+-]", d):
        return None
    for cmd, args in _COMMAND.findall(d):
        v = [float(n) for n in _NUMBER.findall(args)]
        ox, oy, c = (x, y, cmd.upper()) if cmd.islower() else (0.0, 0.0, cmd)
        if c == "Z":
            continue
        if c == "H":
            pts = [(ox + a, y) for a in v]
        elif c == "V":
            pts = [(x, oy + a) for a in v]
        elif c == "A":
            pts = [(ox + v[i + 5], oy + v[i + 6]) for i in range(0, len(v) - 6, 7)]
        else:
            pts = [(ox + v[i], oy + v[i + 1]) for i in range(0, len(v) - 1, 2)]
        if pts:
            xs += [p[0] for p in pts]
            ys += [p[1] for p in pts]
            x, y = pts[-1]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def shape_box(tag: str, attrs: str) -> Box | None:
    """The box of a shape as its own attributes place it, or None for one they don't: a shape with a transform of
    its own, or a path that can't be read. A group's transform round it moves its hatching with it."""
    def num(k: str) -> float:
        m = re.search(rf' {k}="({_NUMBER.pattern})"', attrs)
        return float(m.group(1)) if m else 0.0
    if " transform=" in attrs:
        return None
    if tag == "rect":
        return num("x"), num("y"), num("x") + num("width"), num("y") + num("height")
    if tag == "circle":
        return num("cx") - num("r"), num("cy") - num("r"), num("cx") + num("r"), num("cy") + num("r")
    if tag == "ellipse":
        return num("cx") - num("rx"), num("cy") - num("ry"), num("cx") + num("rx"), num("cy") + num("ry")
    d = re.search(r' d="([^"]*)"', attrs)
    return path_box(d.group(1)) if d else None


def kept(k: float) -> float:
    """The zoom the hatching is spaced for: the camera's, held between `ZOOMS`, in steps of a twentieth."""
    return round(20*min(max(k, ZOOMS[0]), ZOOMS[1]))/20


def hatch_fills(svg: Markup, k: float = 1, light: str | None = None, seed: int = SEED) -> Markup:
    """Scenery with its fills hatched, for a camera at zoom `k`, lit from `light` (the left unless it says right).
    A shape at least `BIG` across both ways takes strokes clipped to it, as a figure's part does: over the half
    away from the light, or, if its tone is dark, all over with a set crossing them. A smaller shape of a darker
    tone takes a pattern of lines, crossed if it is near black. Light fills, see-through shapes and shapes under
    `SMALL` are left as drawn."""
    dark: Point = (-1, 0) if light == "right" else (1, 0)
    kk, h = kept(k), Hatch(INK, seed, False)

    def one(m: re.Match[str]) -> str:
        if m.group(2) is None:
            return m.group(0)
        tag, attrs, t = m.group(2), m.group(3), tone(m.group(4))
        box = shape_box(tag, attrs) if t < MID and " opacity=" not in attrs and " fill-opacity=" not in attrs else None
        if box is None or (side := min(box[2] - box[0], box[3] - box[1])) < SMALL or (side < BIG and t >= FINE):
            return m.group(0)
        bare = _LINE.sub("", attrs)
        if side < BIG:
            lines = f'url(#hh{2 if t < BLACK else 1}-{round(100*kk)})'
            return f'{m.group(0)}<{tag}{bare.replace(f"""fill="{m.group(4)}\"""", f"""fill="{lines}\"""")}></{tag}>'
        whole = box[0] - GAP if dark[0] > 0 else box[2] + GAP
        strokes = hatched(box, dark, whole if t < DARK else (box[0] + box[2])/2, h, m.group(0), cross=t < DARK, gap=GAP/kk)
        if not strokes:
            return m.group(0)
        cid = "hs" + hashlib.md5(f"{m.group(0)}".encode()).hexdigest()[:10]
        return f'{m.group(0)}<clipPath id="{cid}"><{tag}{bare}></{tag}></clipPath><g clip-path="url(#{cid})">{strokes}</g>'
    return _SHAPE.sub(one, svg)


def hatch_defs(svg: Markup) -> Markup:
    """The line patterns `svg`'s hatched scenery uses, one for each zoom it is seen at: lines `GAP` apart and
    `HATCH_W` wide on the page, the second pattern crossed."""
    def pattern(n: str, z: str) -> str:
        s = f"{100/int(z):.3f}"
        d = f"M0 0 H{GAP:g}" + (f" M0 0 V{GAP:g}" if n == "2" else "")
        return (f'<pattern id="hh{n}-{z}" width="{GAP:g}" height="{GAP:g}" patternUnits="userSpaceOnUse" '
                f'patternTransform="rotate(-45) scale({s})"><path d="{d}" fill="none" stroke="{INK}" '
                f'stroke-width="{HATCH_W}"></path></pattern>')
    return "".join(pattern(n, z) for n, z in sorted(set(_USED.findall(svg))))


def scenery(svg: Markup, line: str | None, k: float = 1, light: str | None = None) -> Markup:
    """A background's or a prop's art in a strip style's `line`, for a camera at zoom `k`: unchanged for no line
    or one that changes a figure only."""
    if line == "ligne-claire":
        return clear(svg, INK)
    return hatch_fills(svg, k, light) if line == "hatched" else svg
