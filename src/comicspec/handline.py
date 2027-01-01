"""`hand`: a panel's art redrawn as if by a pen. Each thin line becomes one stroke or more, split where it turns
sharply; each stroke wanders a little, overshoots or falls short at its ends, and swells and thins along the way. It
works on finished art, after every other style, and only where a part of it is marked with an amount above 0."""
from __future__ import annotations

import math
import random
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache

lazy import xml.etree.ElementTree as ET   # only a strip with a hand in it needs it

from .geometry import Markup, Point, settled
from .spirits import _path

MARK = "data-hand"     # on a group while a panel is drawn: how much of a hand its art takes. None reaches the page
# lengths below are in page pixels, so a line is as much a hand's at any zoom
THIN = 4.0             # a line up to this wide is a pen's; a wider one is a shape, such as a limb
LIMB = 3.5             # over its own outline, a line wider than this, in its own units, is a limb's fill and not a brow
STEP = 11.0            # between the points of a stroke, which also takes one wherever it has turned by `BEND`
BEND, CORNER = .42, .7   # in radians: a turn that needs a point of its own, and one where the pen lifts
WANDER, TREMOR = (70, 1.9), (17, .55)   # how far apart the two ways a line strays turn, and how far each goes at 1
PRESSURE = 42.0        # how far apart a stroke's swellings are
SWELL, BOLD, TAPER = .55, .15, .75   # at 1: the share of its width a stroke gains or loses, gains all along, and loses at an end
FIRM = .7              # the least of its width a stroke keeps between its ends
OVERSHOOT = 4.5        # how far past its end a stroke may run at 1; it may stop nearly half as far short
TINY = 5.0             # a shape less than this across is left as it is: no one would see its line change
LONG = 55.0            # a stroke shorter than this strays, swells and tapers by less, in proportion, so a face stays itself
RIM = .55              # the share of a limb's outline that its swelling takes at 1
WIDE_RIM = 1.2         # how far the edge of a wide line with no outline may move
DOT = .2               # a round-capped line no longer than this share of its width is a dot
TURNS = 2000           # the most turns a stroke takes, however far a close-up enlarges it
SLACK = 1e-9           # taken off a length that is counted in steps: five fifths of a step come to one, whatever the last bit says
# never redrawn: what isn't drawn itself (a clip, a mask), and lettering
SKIP = frozenset({"clipPath", "mask", "defs", "pattern", "linearGradient", "radialGradient", "filter", "text", "style"})
# kept as drawn under any hand: quoted artworks, the collage's framed print and a light; `greatwave` too, unless it is
# the drawing of it
UNPENNED = ("painting", "framed", "lighting")
SHAPES = frozenset({"path", "rect", "circle", "ellipse"})
# what a line's own way of straying comes from: where it goes and not its colour, so that a room drawn twice, in light
# and in shade, has each line in one place
PLACED = frozenset({"d", "x", "y", "width", "height", "cx", "cy", "r", "rx", "ry"})
NUMBER = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
_FUNCTION = re.compile(r"(\w+)\(([^)]*)\)")

type Noise = Callable[[float], float]


def marked(svg: Markup, hand: float) -> Markup:
    """`svg` as a group that `drawn` redraws by `hand`, whatever the art round it takes."""
    return f'<g {MARK}="{hand:g}">{svg}</g>'


def _noise(rnd: random.Random, wave: float, length: float) -> Noise:
    """Smooth noise from -1 to 1 along a stroke `length` long, a new turn about every `wave`, and `TURNS` at most."""
    wave = max(wave, length/TURNS)
    v = [rnd.uniform(-1, 1) for _ in range(int(length/wave) + 4)]

    def at(x: float) -> float:
        i = min(max(math.floor(x/wave), 0), len(v) - 2)
        u = min(max(x/wave - i, 0), 1)
        u = u*u*(3 - 2*u)
        return v[i]*(1 - u) + v[i + 1]*u
    return at


def _turn(a: Point, b: Point, c: Point) -> float:
    """How sharply a line from `a` turns at `b` towards `c`, in radians from 0 to pi."""
    d = math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(b[1] - a[1], b[0] - a[0])
    return abs((d + math.pi) % (2*math.pi) - math.pi)


def outline(tag: str, attrs: Mapping[str, str]) -> list[list[Point]]:
    """A shape's edge as lines of points, its curves sampled; none for path data that can't be read."""
    def n(k: str) -> float:
        return float(attrs.get(k) or 0)
    if tag == "circle" or tag == "ellipse":
        cx, cy, rx, ry = n("cx"), n("cy"), n("r") or n("rx"), n("r") or n("ry")
        return [[(cx + rx*math.cos(i*math.pi/16 - 2), cy + ry*math.sin(i*math.pi/16 - 2)) for i in range(33)]]
    if tag == "rect":
        x, y, w, h = n("x"), n("y"), n("width"), n("height")
        r = min(n("rx") or n("ry"), w/2, h/2)
        arc = f"a{r} {r} 0 0 1 "
        d = (f"M{x + r} {y}h{w - 2*r}{arc}{r} {r}v{h - 2*r}{arc}{-r} {r}h{2*r - w}{arc}{-r} {-r}v{2*r - h}{arc}{r} {-r}Z" if r > 0
             else f"M{x} {y}h{w}v{h}h{-w}Z")
    else:
        d = attrs.get("d", "")
    try:
        return _path(d)
    except (IndexError, ValueError):
        return []


def pens(line: Sequence[Point], u: float) -> list[tuple[list[Point], bool]]:
    """A line of points as the strokes a pen makes of it, lifted wherever it turns by more than `CORNER`, each with
    whether it is a closed curve. `u` is a page pixel in the line's units."""
    p = [line[0]]
    for q in line[1:]:
        if math.dist(p[-1], q) > .05*u:
            p.append(q)
    if len(p) < 2:
        return []
    shut = len(p) > 3 and math.dist(p[0], p[-1]) < .1*u
    cut = [i for i in range(1, len(p) - 1) if _turn(p[i - 1], p[i], p[i + 1]) > CORNER]
    if shut and _turn(p[-2], p[0], p[1]) <= CORNER:
        if not cut:
            return [(p, True)]
        first = cut[0]   # begun at a corner, so no stroke starts in the middle of an edge
        p, cut = p[first:-1] + p[:first + 1], [i - first for i in cut[1:]]
    ends = [0, *cut, len(p) - 1]
    return [(p[a:b + 1], False) for a, b in zip(ends, ends[1:])]


def _points(run: Sequence[Point], step: float) -> tuple[list[Point], float]:
    """Points along a run, one each `step` or wherever it has turned by `BEND`, and the run's length."""
    length = sum(math.dist(a, b) for a, b in zip(run, run[1:]))
    small = max(step/5, length/400)
    fine = [run[0]]
    for a, b in zip(run, run[1:]):
        n = max(1, math.ceil(math.dist(a, b)/small - SLACK))
        fine += [(a[0] + (b[0] - a[0])*i/n, a[1] + (b[1] - a[1])*i/n) for i in range(1, n + 1)]
    out, gone, turned = [fine[0]], math.dist(fine[0], fine[1]), 0.0
    for a, b, c in zip(fine, fine[1:], fine[2:]):
        turned += _turn(a, b, c)
        if gone >= step*(1 - SLACK) or turned > BEND:
            out.append(b)
            gone, turned = 0.0, 0.0
        gone += math.dist(b, c)
    if len(out) > 2 and math.dist(out[-1], fine[-1]) < step/4:
        out.pop()
    return [*out, fine[-1]], length


def _joined(numbers: Sequence[str]) -> str:
    """Numbers as path data, a minus sign standing for the space before it."""
    return "".join(n if not i or n.startswith("-") else f" {n}" for i, n in enumerate(numbers))


@dataclass(frozen=True)
class Pen:
    """How one line is drawn: `hand` from 0 to 1, `u` a page pixel in the line's units, its width `w`, and `rim` the
    width of the outline it leaves round a limb drawn over it, None for a line that has none."""
    hand: float
    u: float
    w: float
    rim: float | None = None

    @property
    def places(self) -> int:
        """The decimals that keep a tenth of a page pixel."""
        return max(0, math.ceil(.5 - math.log10(self.u)))

    def number(self, v: float) -> str:
        s = f"{settled(v):.{self.places}f}"
        s = s.rstrip("0").rstrip(".") if "." in s else s
        return {"-0": "0", "": "0"}.get(s, s.replace("0.", ".", 1) if s.startswith(("0.", "-0.")) else s)

    def at(self, p: Point) -> Point:
        """Where `p` is once written, so that steps from it don't drift."""
        return round(settled(p[0]), self.places), round(settled(p[1]), self.places)

    def steps(self, here: Point, *to: Point) -> str:
        """The points `to` as path data measured from `here`, which takes less room than where they are."""
        return _joined([self.number(v) for p in to for v in (p[0] - here[0], p[1] - here[1])])

    def curve(self, p: Sequence[Point], start: str) -> str:
        """Path data for a smooth line through or near the points `p`, after the command `start`."""
        here = self.at(p[0])
        out = [f"{start}{_joined([self.number(v) for v in here])}"]
        if len(p) == 2:
            return f"{out[0]}l{self.steps(here, self.at(p[1]))}"
        mids = [((a[0] + b[0])/2, (a[1] + b[1])/2) for a, b in zip(p[1:-2], p[2:-1])]
        for q, end in zip(p[1:-1], (*mids, p[-1])):
            end = self.at(end)
            out.append(f"q{self.steps(here, self.at(q), end)}")
            here = end
        return "".join(out)

def _stroke(run: Sequence[Point], shut: bool, pen: Pen, rnd: random.Random) -> str:
    """Path data for one stroke of the pen along `run`, as the outline of a line that swells and thins."""
    u, hand = pen.u, pen.hand
    whole = sum(math.dist(a, b) for a, b in zip(run, run[1:]))
    size = min(1, (whole/math.pi if shut else whole)/(LONG*u))   # a ring counts by how far across it is
    p, length = _points(run, min(STEP*u, max(whole/(12 if shut else 4), 2*u)))   # a small shape takes enough to keep its own
    if shut:
        p = [*p, p[1]]   # past where it began, and a little off it
    elif pen.rim is None:
        def past(a: Point, b: Point) -> Point:
            t = rnd.uniform(-.45, 1)*OVERSHOOT*hand*size*u/(math.dist(a, b) or 1)
            return b[0] + (b[0] - a[0])*t, b[1] + (b[1] - a[1])*t
        p = [past(p[1], p[0]), *p[1:-1], past(p[-2], p[-1])]
    (wide, far), (close, near) = WANDER, TREMOR
    slow, quick, pressure = (_noise(rnd, n*u, 1.3*length + 2*STEP*u) for n in (wide, close, PRESSURE))
    limit = math.inf if pen.rim is None else .45*pen.rim
    left: list[Point] = []
    right: list[Point] = []
    half: list[float] = []
    s = 0.0
    ends = max(1, min(3, (len(p) - 1)/4))   # how many points a stroke tapers over: a brow's only at its tips
    for i, q in enumerate(p):
        a, b = p[max(i - 1, 0)], p[min(i + 1, len(p) - 1)]
        d = math.dist(a, b) or 1
        nx, ny = (a[1] - b[1])/d, (b[0] - a[0])/d   # across the stroke
        s += math.dist(p[i - 1], q) if i else 0
        off = min(max(hand*size*u*(far*slow(s) + near*quick(s)), -limit), limit)
        if pen.rim is not None:
            h = pen.w/2 + RIM*pen.rim*hand*pressure(s)
        else:
            end = min(1, min(i, len(p) - 1 - i)/ends)
            h = pen.w/2*max(FIRM, 1 + hand*size*(BOLD + SWELL*pressure(s)))*(1 - TAPER*hand*size*(1 - end)**1.5)
        left.append((q[0] + nx*(off + h), q[1] + ny*(off + h)))
        right.append((q[0] + nx*(off - h), q[1] + ny*(off - h)))
        half.append(h)
    right.reverse()
    if pen.rim is None:
        return f"{pen.curve(left, 'M')}{pen.curve(right, 'L')}Z"
    cap = lambda h, to: f"A{_joined([pen.number(h), pen.number(h), '0', '0', '0', *map(pen.number, to)])}"
    return f"{pen.curve(left, 'M')}{cap(half[-1], right[0])}{pen.curve(right, 'L')}{cap(half[0], left[0])}Z"


def _taper(line: Sequence[Point], pen: Pen, rnd: random.Random) -> str:
    """Path data for one stroke of hatching: a sliver from its full width to a point, which a hand of less leaves
    blunter. It has four corners, since a panel may hold thousands."""
    (ax, ay), (bx, by) = line
    d = math.dist(*line) or 1
    nx, ny = (ay - by)/d, (bx - ax)/d
    h = pen.w/2*(1 + .5*pen.hand*rnd.uniform(-.6, 1))
    tip, off = h*(1 - pen.hand)**2, 1.5*pen.hand*pen.u*rnd.uniform(-1, 1)
    corners = ((ax + nx*h, ay + ny*h), (bx + nx*(off + tip), by + ny*(off + tip)),
               (bx + nx*(off - tip), by + ny*(off - tip)), (ax - nx*h, ay - ny*h))
    first, *rest = (pen.at(c) for c in corners)
    return f"M{_joined([pen.number(v) for v in first])}{''.join(f'l{pen.steps(a, b)}' for a, b in zip((first, *rest), rest))}Z"


def _hatching(lines: Sequence[Sequence[Point]]) -> bool:
    """Whether a path's lines are a shadow's strokes (`figure.hatch_d`, `ink.graded_d`): four or more, each from one
    point to another at 45 degrees, but for what rounding takes. Graph paper and spokes are not; a prop's own marks
    at 45 degrees, as on a launch tower's arms, pass for it."""
    if len(lines) < 4 or any(len(line) != 2 for line in lines):
        return False
    runs = [(abs(b[0] - a[0]), abs(b[1] - a[1])) for a, b in lines]
    return sum(abs(x - y) for x, y in runs) <= .25*sum(max(r) for r in runs)


def _dot(line: Sequence[Point], pen: Pen) -> str:
    """Path data for a round dot as wide as the pen's line, which a line too short to see but for its caps draws.
    It winds as a stroke does, so one over the other leaves no hole."""
    (x, y), r = line[0], pen.w/2
    return (f"M{_joined([pen.number(x - r), pen.number(y)])}" + "".join(
        f"A{_joined([pen.number(r), pen.number(r), '0', '0', '0', pen.number(to), pen.number(y)])}" for to in (x + r, x - r)) + "Z")


@lru_cache(maxsize=4096)
def _redrawn(tag: str, attrs: tuple[tuple[str, str], ...], pen: Pen) -> str:
    """Path data for a shape's line as `pen` draws it, the same each time for the same line."""
    lines = [line for line in outline(tag, dict(attrs)) if len(line) > 1]
    xs, ys = ([p[i] for line in lines for p in line] for i in (0, 1))
    if not lines or max(max(xs) - min(xs), max(ys) - min(ys)) < TINY*pen.u:
        return ""
    rnd = random.Random(f"{tag}{[(k, v) for k, v in attrs if k in PLACED]}")
    if pen.rim is None and _hatching(lines):
        return "".join(_taper(line, pen, rnd) for line in lines)
    capped = ("stroke-linecap", "round") in attrs
    def inked(line: list[Point]) -> str:
        if capped and sum(math.dist(a, b) for a, b in zip(line, line[1:])) <= DOT*pen.w:
            return _dot(line, pen)
        return "".join(_stroke(run, shut, pen, rnd) for run, shut in pens(line, pen.u))
    return "".join(inked(line) for line in lines)


def _scale(transform: str) -> float:
    """How many times larger a transform draws what is in it."""
    s = 1.0
    for name, args in _FUNCTION.findall(transform):
        v = [float(n) for n in re.findall(NUMBER, args)]
        if name == "scale" and v:
            s *= math.sqrt(abs(v[0]*v[-1]))
        elif name == "matrix" and len(v) == 6:
            s *= math.sqrt(abs(v[0]*v[3] - v[1]*v[2]))
    return s


def _pen(el: ET.Element, before: ET.Element | None, after: ET.Element | None, hand: float, u: float) -> Pen | None:
    """The pen that redraws an element's line, or None for one left as it is. A line under another along the same
    path is that one's outline (`geometry.PAIR`), and keeps to the rim that shows round it."""
    stroke, w = el.get("stroke") or "none", float(el.get("stroke-width") or 1)
    if not stroke.startswith("#") or el.get("fill") == stroke or w <= 0 or el.get("stroke-dasharray"):
        return None
    along = lambda other: (other is not None and el.tag == "path" and other.get("d") == el.get("d")
                           and (other.get("stroke") or "none") != "none")
    if after is not None and along(after) and after.get("fill") == "none" \
            and (rim := (w - float(after.get("stroke-width") or 1))/2) > 0:
        return Pen(hand, u, w, rim) if rim <= THIN*u else None
    if before is not None and along(before) and el.get("fill") == "none" and w > LIMB:
        return None
    if w <= THIN*u:
        return Pen(hand, u, w)
    return Pen(hand, u, w, min(WIDE_RIM*u, w/4)) if el.get("stroke-linecap") == "round" else None


def _walk(parent: ET.Element, hand: float, u: float) -> None:
    """Redraw the lines of what `parent` holds, in place: `hand` and `u` are what its own marks and transforms, and
    those round it, come to."""
    kids = list(parent)
    out: list[ET.Element] = []
    for i, el in enumerate(kids):
        if el.tag in SKIP:
            out.append(el)
            continue
        scale = _scale(el.get("transform") or "")
        here = u/scale if scale else 0
        if el.tag == "g":
            mark = el.attrib.pop(MARK, None)
            _walk(el, hand if mark is None else float(mark), here)
            # only a mark's own group goes: a bare one may hold an animation, which moves what it is in
            out += [el] if mark is None or el.attrib else list(el)
            continue
        # a shape that holds an animation stays as it is: its frames' paths must match
        if hand <= 0 or not 0 < here < math.inf or el.tag not in SHAPES or len(el):
            out.append(el)
            continue
        pen = _pen(el, kids[i - 1] if i else None, kids[i + 1] if i + 1 < len(kids) else None, hand, here)
        d = _redrawn(el.tag, tuple(el.attrib.items()), pen) if pen else ""
        if not d:
            out.append(el)
            continue
        kept = {k: v for k, v in el.attrib.items() if k in ("transform", "opacity", "clip-path", "style")}
        see = {"fill-opacity": v for k, v in el.attrib.items() if k == "stroke-opacity"}
        line = ET.Element("path", {"d": d, "fill": el.attrib["stroke"], **see, **kept})
        if el.get("fill", "#000") == "none":
            out.append(line)
            continue
        fill = ET.Element(el.tag, {k: v for k, v in el.attrib.items() if not k.startswith("stroke")})
        if "opacity" not in kept:
            out += [fill, line]
            continue
        both = ET.Element("g", {"opacity": kept["opacity"]})   # faded as one, so the fill doesn't show through its line
        for part in (fill, line):
            del part.attrib["opacity"]
            both.append(part)
        out.append(both)
    parent[:] = out


def drawn(svg: Markup, hand: float, k: float) -> Markup:
    """A panel's art redrawn by `hand` at the camera's zoom `k`, each part `marked` with an amount of its own by that.
    Art with no hand in it comes back as it was."""
    if hand <= 0 and MARK not in svg:
        return svg
    root = ET.fromstring(f"<g>{svg}</g>")
    _walk(root, hand, 1/k)
    return "".join(ET.tostring(el, encoding="unicode", short_empty_elements=False) for el in root)
