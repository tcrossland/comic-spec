"""A strip style's line on scenery: backgrounds and props drawn in the line its figures take. `ligne-claire` evens
their ink outlines as it evens a figure's. `hatched` shades their fills by tone: pen strokes like a figure's over
a large shape, on its side away from the light, and a pattern of lines over a small dark one. A gradient is
hatched by its tone from place to place: its strokes end where it lightens."""
from __future__ import annotations

import bisect
import hashlib
import math
import random
import re
from dataclasses import dataclass
from functools import lru_cache
from statistics import fmean

from .figure import HATCH_RAG, HATCH_W, Hatch, clear, hatched
from .geometry import INK, Box, Markup, P, Point, f
from .palette import STOP, hex6, rgb
from .shape import FILL_ID
from .spirits import _path

GAP = 5.0             # between hatching lines, in page units between `ZOOMS`: wider than a figure's, scenery being behind it
MID, DARK = .8, .4    # a large shape's tone below which its far side is hatched, and below which all of it is, crossed
FINE, BLACK = .58, .2  # a small shape's tone below which it takes the line pattern, and below which the crossed one
VIVID = .5            # how far a saturated fill counts as lighter than its luma: a red awning is colour, not shadow
BIG, SMALL = 40, 6    # a shape's lesser side, in scene units: strokes from BIG up, a pattern from SMALL, nothing under
ZOOMS = (.5, 1.5)     # the hatching keeps its spacing on the page between these zooms, and follows the camera past them,
#                       where a pattern's lines also thicken or thin with it and the strokes don't
SEED = 1
THIN = .6             # a gradient's tone below which it is stroked: darker than a flat fill's MID, so a sunset stays clean
RAG = .05             # how far each stroke's own threshold strays from `THIN` or `DARK` over a gradient: the slower the
#                       gradient, the longer the stretch its strokes thin out over
RAMP = 1000           # the steps a gradient's tones are read in
WALK, STEPS = 3.0, 200   # how far apart, in scene units, a stroke reads the gradient under it, in this many steps at most
# drawn as they are under any line: a sheet of paper, whose figure takes the line as a figure; quoted artworks; and
# the collage's framed print, which its own picture style and dots shade already
UNLINED = ("page", "painting", "framed", "greatwave", "lighting")

SHAPES = ("rect", "path", "circle", "ellipse")
# a shape with a hex fill, or a run the pass leaves alone: clip paths, masks and patterns, whose shapes aren't drawn
_SHAPE = re.compile(r'<(clipPath|mask|pattern|defs)\b.*?</\1>'
                    r'|<(' + "|".join(SHAPES) + r')( [^>]*?\bfill="(#[0-9A-Fa-f]{6}|#[0-9A-Fa-f]{3}|url\(#fill[0-9a-f]{12}\))"[^>]*)></\2>', re.S)
_LINE = re.compile(r' (?:stroke|stroke-width|stroke-linejoin|stroke-linecap|stroke-dasharray)="[^"]*"')
_NUMBER = r"-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
_USED = re.compile(r'url\(#hh([12])-(\d+)-([0-9A-F]{6})\)')


def tone(c: str) -> float:
    """How light a fill reads, from 0 to 1: its luma, raised by its saturation, so strong colour isn't taken for shade."""
    return _toned(*rgb(c))


def _toned(r: float, g: float, b: float) -> float:
    """`tone` of a colour given as its red, green and blue, each from 0 to 1."""
    hi, y = max(r, g, b), .2126*r + .7152*g + .0722*b   # `palette.luma`
    return y + (1 - y)*VIVID*((hi - min(r, g, b))/hi if hi else 0)


@dataclass(frozen=True)
class Grade:
    """A shape's gradient fill, to read the tone at any place: `ends` are a linear one's x1, y1, x2, y2 or a radial
    one's cx, cy, r, in the shape's own coordinates, and `tones` its tones from its start to its end. A see-through
    stop's tone is the one it has over white, so a shadow that fades out is bare where it has gone. `flat` is the
    colour of one whose stops are all that colour and solid, which is a flat fill."""
    ends: tuple[float, ...]
    tones: tuple[float, ...]
    flat: str | None

    def step(self, x: float, y: float) -> int:
        """How far along its tones a place lies."""
        if len(self.ends) == 4:
            x1, y1, x2, y2 = self.ends
            dx, dy = x2 - x1, y2 - y1
            n = dx*dx + dy*dy
            t = ((x - x1)*dx + (y - y1)*dy)/n if n else 1   # its ends in one place: all of it is its last stop, as SVG says
        else:
            cx, cy, r = self.ends
            t = math.hypot(x - cx, y - cy)/r
        return round(min(max(t, 0), 1)*(len(self.tones) - 1))

    def at(self, x: float, y: float) -> float:
        return self.tones[self.step(x, y)]

    def least(self, box: Box) -> float:
        """Its darkest tone over a shape's box."""
        x0, y0, x1, y1 = box
        ends = [(x0, y0), (x1, y0), (x0, y1), (x1, y1)]
        if len(self.ends) == 3:   # a radial one begins at the place in the box nearest its centre
            ends.append((min(max(self.ends[0], x0), x1), min(max(self.ends[1], y0), y1)))
        steps = [self.step(x, y) for x, y in ends]
        return min(self.tones[min(steps):max(steps) + 1])

    def average(self, box: Box, n: int = 24) -> float:
        """Its average tone over a shape's box, read at `n` by `n` places."""
        x0, y0, x1, y1 = box
        return fmean(self.at(x0 + (x1 - x0)*i/(n - 1), y0 + (y1 - y0)*j/(n - 1)) for i in range(n) for j in range(n))


@lru_cache(maxsize=256)
def _tones(stops: tuple[tuple[float, tuple[float, float, float], float], ...]) -> tuple[float, ...]:
    """A gradient's tones at `RAMP` even steps, each colour and opacity mixed between its two stops as SVG mixes them."""
    offsets, out = [at for at, _, _ in stops], []
    for i in range(RAMP + 1):
        t = i/RAMP
        n = bisect.bisect_right(offsets, t)
        (a, ca, oa), (b, cb, ob) = stops[max(n - 1, 0)], stops[min(n, len(stops) - 1)]
        u = min(max((t - a)/(b - a), 0), 1) if b > a else 0
        r, g, blue = (p + (q - p)*u for p, q in zip(ca, cb))
        out.append(1 - (1 - _toned(r, g, blue))*(oa + (ob - oa)*u))
    return tuple(out)


def grades(svg: Markup) -> dict[str, Grade]:
    """Each gradient fill a shape in `svg` defines (`shape.FILL_ID`), by the `url(#…)` that paints with it."""
    out = {}
    for tag, fid, rest in FILL_ID.findall(svg):
        keys = {"linearGradient": ("x1", "y1", "x2", "y2"), "radialGradient": ("cx", "cy", "r")}.get(tag)
        found = STOP.findall(rest)
        if keys is None or not found:
            continue
        ends = [re.search(rf' {k}="({_NUMBER})"', rest) for k in keys]
        if all(ends):
            stops = tuple((float(at), rgb(c), float(o) if o else 1.0) for at, c, o in found)
            flat = found[0][1] if len({(c, o) for _, c, o in stops}) == 1 and stops[0][2] == 1 else None
            out[f"url(#{fid})"] = Grade(tuple(float(m[1]) for m in ends if m), _tones(stops), flat)
    return out


def graded_d(box: Box, grade: Grade, below: float, rnd: random.Random, cross: bool, gap: float,
             wide: float = HATCH_W) -> str:
    """Path data for hatching over `box` wherever the gradient's tone is under `below`: strokes at 45 degrees about
    `gap` apart, as `figure.hatch_d` lays them, each cut where the tone under it crosses a threshold of its own, a
    little either side of `below`, and no further than the gradient goes past it, so one that only nears it is bare.
    A stroke ends raggedly where the gradient is smooth and short of the edge where it steps (a palette style's
    bands), so none, `wide` in the scene, pokes out of a dark band."""
    x0, y0, x1, y1 = box
    if not all(math.isfinite(v) for v in (*box, gap)) or gap <= 0 or (rag := min(RAG, below - grade.least(box))) <= 0:
        return ""
    out, step, s = [], gap*math.sqrt(2), (1 if cross else -1)   # each stroke lies on y = s*x + c
    r = wide/2 + .1   # a stroke's round end, and the tenth its place is rounded to

    def cut(a: float, b: float, c: float, mine: float, into: int) -> float:
        """Where a stroke that crosses `mine` between `a` and `b` ends, `into` being the way to its dark side."""
        first = grade.at(a, s*a + c) < mine
        for _ in range(12):
            m = (a + b)/2
            a, b = (m, b) if (grade.at(m, s*m + c) < mine) == first else (a, m)
        if abs(grade.at(a, s*a + c) - grade.at(b, s*b + c)) <= RAG:
            return a + rnd.uniform(-HATCH_RAG, HATCH_RAG)/2
        for _ in range(40):   # a step: on until the whole of the end is past it, however the stroke meets it
            if all(grade.at(a + dx, s*a + c + dy) < mine for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r))):
                break
            a += into*r/2
        return a
    corners = [y0 - s*x0, y0 - s*x1, y1 - s*x0, y1 - s*x1]
    c, hi = min(corners) + rnd.uniform(0, step), max(corners)
    while c < hi:
        xa, xb = sorted(((y0 - c)/s, (y1 - c)/s))
        xa, xb = max(x0, xa), min(x1, xb)
        mine, start = below + rnd.uniform(-rag, rag), None
        n = min(max(math.ceil((xb - xa)/WALK), 1), STEPS)
        last = xa
        for i in range(n + 1):
            x = xa + (xb - xa)*i/n
            dark = grade.at(x, s*x + c) < mine
            if dark and start is None:
                start = xa if i == 0 else max(xa, cut(last, x, c, mine, 1))
            if start is not None and (not dark or i == n):
                end = xb if dark else min(xb, cut(last, x, c, mine, -1))
                if end - start > 1.5:
                    out.append(f"M{f(start)} {f(s*start + c)} L{f(end)} {f(s*end + c)}")
                start = None
            last = x
        c += step*rnd.uniform(.85, 1.15)
    return " ".join(out)


def path_box(d: str) -> Box | None:
    """The box of a path's points, its curves and arcs sampled as `spirits` samples them, so a curve's bulge is
    inside it. None for path data that can't be read."""
    if re.search(r"[^MmLlHhVvCcSsQqTtAaZzeE\d\s.,+-]", d):
        return None
    try:
        pts = [p for line in _path(d) for p in line]
    except (IndexError, ValueError):   # a command before the first M, or one short of numbers
        return None
    return (min(x for x, _ in pts), min(y for _, y in pts), max(x for x, _ in pts), max(y for _, y in pts)) if pts else None


def shape_box(tag: str, attrs: str) -> Box | None:
    """The box of a shape as its own attributes place it, or None for one they don't: a shape with a transform of
    its own, or a path that can't be read. A group's transform round it moves its hatching with it."""
    def num(k: str) -> float:
        m = re.search(rf' {k}="({_NUMBER})"', attrs)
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


def hatch_fills(svg: Markup, k: float = 1, light: str | None = None, ink: str = INK, w: float = HATCH_W,
                seed: int = SEED) -> Markup:
    """Scenery with its fills hatched in `ink`, for a camera at zoom `k`, lit from `light` (the left unless it says
    right). A shape at least `BIG` across both ways takes strokes `w` wide clipped to it, as a figure's part does:
    over the half away from the light, or, if its tone is dark, all over with a set crossing them. A smaller shape
    of a darker tone takes a pattern of lines, crossed if it is near black. Light fills, fills in the ink itself,
    see-through shapes and shapes under `SMALL` are left as drawn. A gradient of more than one colour is hatched by
    the tone at each place: over a large shape it is stroked under `THIN` and crossed under `DARK`, whichever side
    the light is on, its own shading showing that; over a small one its average tone decides."""
    dark: Point = (-1, 0) if light == "right" else (1, 0)
    kk, h, graded = kept(k), Hatch(ink, seed, False), grades(svg)

    def one(m: re.Match[str]) -> str:
        if m.group(2) is None:
            return m.group(0)
        tag, attrs, fill = m.group(2), m.group(3), m.group(4)
        grade = graded.get(fill)
        flat = grade.flat if grade else fill
        if grade is None and not fill.startswith("#") or " opacity=" in attrs or " fill-opacity=" in attrs:   # a pattern fill
            return m.group(0)
        if flat and (tone(flat) >= MID or hex6(flat) == hex6(ink)):
            return m.group(0)
        box = shape_box(tag, attrs)
        if box is None or (side := min(box[2] - box[0], box[3] - box[1])) < SMALL:
            return m.group(0)
        t = tone(flat) if flat else grade.average(box) if grade and side < BIG else 0
        if side < BIG and t >= FINE:
            return m.group(0)
        bare = _LINE.sub("", attrs)
        if side < BIG:
            lines = f'fill="url(#hh{2 if t < BLACK else 1}-{round(100*kk)}-{hex6(ink)[1:]})"'
            return f'{m.group(0)}<{tag}{bare.replace(f'fill="{fill}"', lines)}></{tag}>'
        if grade and not flat:
            rnd = random.Random(f"{seed}|{m.group(0)}")
            lays = [graded_d(box, grade, below, rnd, crossed, GAP/kk, HATCH_W/k) for below, crossed in ((THIN, False), (DARK, True))]
            d = " ".join(filter(None, lays))
            strokes = P(d, stroke=ink, sw=HATCH_W) if d else ""
        else:   # named with its colour for its fill, so a gradient of one colour takes the strokes the flat fill does
            whole = box[0] - GAP if dark[0] > 0 else box[2] + GAP
            key = m.group(0).replace(f'fill="{fill}"', f'fill="{flat}"')
            strokes = hatched(box, dark, whole if t < DARK else (box[0] + box[2])/2, h, key, cross=t < DARK, gap=GAP/kk)
        if not strokes:
            return m.group(0)
        strokes = strokes.replace(f'stroke-width="{HATCH_W}"', f'stroke-width="{w:.2f}"') if w != HATCH_W else strokes
        cid = "hs" + hashlib.md5(m.group(0).encode(), usedforsecurity=False).hexdigest()[:10]
        clip = bare.replace(" fill-rule=", " clip-rule=")   # a clip path's holes follow its clip rule
        return f'{m.group(0)}<clipPath id="{cid}"><{tag}{clip}></{tag}></clipPath><g clip-path="url(#{cid})">{strokes}</g>'
    return _SHAPE.sub(one, svg)


def hatch_defs(svg: Markup) -> Markup:
    """The line patterns `svg`'s hatched scenery uses, one for each zoom and ink it is seen in: lines `GAP` apart
    and `HATCH_W` wide on the page, the second pattern crossed."""
    def pattern(n: str, z: str, ink: str) -> str:
        s = f"{100/int(z):.3f}"
        d = f"M0 0 H{GAP:g}" + (f" M0 0 V{GAP:g}" if n == "2" else "")
        return (f'<pattern id="hh{n}-{z}-{ink}" width="{GAP:g}" height="{GAP:g}" patternUnits="userSpaceOnUse" '
                f'patternTransform="rotate(-45) scale({s})"><path d="{d}" fill="none" stroke="#{ink}" '
                f'stroke-width="{HATCH_W}"></path></pattern>')
    return "".join(pattern(*use) for use in sorted(set(_USED.findall(svg))))


def scenery(svg: Markup, line: str | None, k: float = 1, light: str | None = None, ink: str = INK) -> Markup:
    """A background's or a prop's art in a strip style's `line`, whose ink lines are drawn in `ink`, for a camera
    at zoom `k`: unchanged for no line or one that changes a figure only. Hatching in the page's own ink is left
    for `layout.even_lines` to narrow; in a style's ink, which that pass doesn't know, it is narrowed here."""
    if line == "ligne-claire":
        return clear(svg, ink)
    return hatch_fills(svg, k, light, ink, HATCH_W if hex6(ink) == hex6(INK) else HATCH_W/k) if line == "hatched" else svg
