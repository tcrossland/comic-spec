"""Hands: the shape drawn at the end of an arm. `round` is the plain circle every figure had before shapes; the
others are turned along the forearm and mirrored so the thumb sits on the side it should. Drawn large, an open
hand has fingers, and every hand takes the figure's shadow."""
lazy from collections.abc import Callable, Sequence
from dataclasses import dataclass
import math

from .geometry import Box, E, P, Markup, Point, f

HAND_SHAPES = ("round", "open", "point", "fist", "hold", "thumbs-up", "frame", "throw", "grasp")
HAND_KEYS = ("hands", "handA", "handB")
R_HAND = 5.5   # the round hand's radius, which a degraded shape drifts back towards
FINGERS_AT = 2   # how many times its own size a hand is drawn before its fingers, creases and shadow show
# how far from the wrist these reach, their line included. The others are taken as 12, which a large `open` passes by
# about 4: `extent` can't know the zoom, and a frame's default margin covers it, but `margin: 0` may clip a fingertip
REACH: frozendict[str, float] = frozendict(throw=17.5, grasp=18)

# Each shape in the hand's own frame: `a` runs from the wrist along the forearm to the fingertips, `b` across the
# hand towards the thumb. A path is a sequence of (command, points); `DETAIL` lines (creases, a curled thumb) drop out at `CREASES_UNTIL`.
type Path = tuple[tuple[str, tuple[Point, ...]], ...]
type Drawn = list[tuple[str, list[Point]]]   # a path as written below, frozen with `_path`


def _path(drawn: Drawn) -> Path:
    return tuple((c, tuple(pts)) for c, pts in drawn)


_BACK: Drawn = [("Q", [(-5.4, 5.4), (-5.4, 0)]), ("Q", [(-5.4, -5.4), (1, -5.4)])]   # the round back of the palm
_FIST: Drawn = [("M", [(1, -5.4)]), ("Q", [(7.4, -5.4), (7.4, -1)]), ("L", [(7.4, 1.4)]), ("Q", [(7.4, 5.4), (2, 5.4)]),
               *_BACK]
_THUMB: Drawn = [("M", [(.4, 5.2)]), ("Q", [(5.6, 5), (5.8, 1.4)])]   # curled across the fingers
_OUTLINES: dict[str, Drawn] = {
    "open": [("M", [(1, -5.2)]), ("L", [(6, -5.2)]), ("Q", [(11.8, -5.2), (11.8, -.6)]), ("Q", [(11.8, 4), (6, 4.2)]),
             ("L", [(5.2, 4.2)]), ("Q", [(8.6, 8.8), (4.6, 9.6)]), ("Q", [(1.8, 10), (.4, 5.4)]),
             ("Q", [(-5.4, 5.4), (-5.4, 0)]), ("Q", [(-5.4, -5.2), (1, -5.2)])],
    "fist": _FIST,
    "hold": _FIST,
    "point": [("M", [(1, -5.4)]), ("Q", [(6.8, -5.4), (7, -2)]), ("L", [(7, -.6)]), ("L", [(14, -.6)]),
              ("Q", [(16.2, -.6), (16.2, 1.5)]), ("Q", [(16.2, 3.6), (14, 3.6)]), ("L", [(6.4, 3.8)]),
              ("Q", [(5.4, 5.4), (1.6, 5.4)]), *_BACK],
    # half a viewfinder: the index finger out along the forearm and the thumb out at a right angle to it
    "frame": [("M", [(1, -5.4)]), ("Q", [(6.8, -5.4), (7, -2)]), ("L", [(7, -.6)]), ("L", [(14, -.6)]),
              ("Q", [(16.2, -.6), (16.2, 1.5)]), ("Q", [(16.2, 3.6), (14, 3.6)]), ("L", [(6.4, 3.8)]),
              ("L", [(5.6, 4.6)]), ("L", [(5.6, 11.4)]), ("Q", [(5.6, 13.4), (3.6, 13.4)]),
              ("Q", [(1.6, 13.4), (1.6, 11.4)]), ("L", [(1.6, 5.4)]), *_BACK],
}


@dataclass(frozen=True)
class Finger:
    """A finger of two straight parts from `base`: the first `length` long at `angle` (degrees from the forearm's
    line towards the thumb), the second `reach` long at `bend`, `w` half as wide at its base and `tip` at its end."""
    base: Point
    angle: float
    length: float
    bend: float
    reach: float
    w: float
    tip: float


def _dir(deg: float) -> Point:
    return math.cos(math.radians(deg)), math.sin(math.radians(deg))


def _along(p: Point, d: Point, k: float, e: Point = (0, 0), s: float = 0) -> Point:
    """The point `k` along `d` and `s` along `e` from `p`."""
    return p[0] + d[0]*k + e[0]*s, p[1] + d[1]*k + e[1]*s


def _edge(g: Finger, side: int) -> list[Point]:
    """One edge of a finger, from its base to where its tip begins to round: its base, three points of the curve
    round its joint, and its end. `side` is 1 for the edge towards the thumb, -1 for the other."""
    d, e = _dir(g.angle), _dir(g.bend)
    n, m = (-d[1], d[0]), (-e[1], e[0])   # across each part
    joint, wide = _along(g.base, d, g.length), side*(g.w + g.tip)/2
    half = math.radians((g.bend - g.angle)/2)
    across = _dir((g.angle + g.bend)/2 + 90)
    return [_along(g.base, n, side*g.w), _along(joint, d, -.38*g.length, n, wide), _along(joint, across, wide/max(.6, math.cos(half))),
            _along(joint, e, .3*g.reach, m, wide), _along(joint, e, g.reach - g.tip, m, side*g.tip)]


def _web(p: Finger, q: Finger) -> Point:
    """Where the edges of two neighbouring fingers meet, or halfway between their bases if they run apart."""
    (a, b), (c, d) = _along(p.base, _dir(p.angle + 90), p.w), _along(q.base, _dir(q.angle + 90), -q.w)
    (u, v), (s, t) = _dir(p.angle), _dir(q.angle)
    det = u*t - v*s
    k = ((c - a)*t - (d - b)*s)/det if abs(det) > .05 else math.inf
    return (a + u*k, b + v*k) if -1 < k < 4 else ((a + c)/2, (b + d)/2)


def _fingered(fingers: Sequence[Finger], half: float = 4.9, heel: float = -5.4) -> Drawn:
    """A palm with its fingers, the little one first and the thumb last, as one outline."""
    out: Drawn = [("M", [(1, -half)])]
    for i, g in enumerate(fingers):
        near, far = _edge(g, -1), _edge(g, 1)
        e = _dir(g.bend)
        m, tip = (-e[1], e[0]), _along(_along(g.base, _dir(g.angle), g.length), e, g.reach)
        out += [("L", [_web(fingers[i - 1], g) if i else near[0]]), ("L", [near[1]]), ("Q", near[2:4]), ("L", [near[4]]),
                ("Q", [_along(tip, m, -g.tip), tip]), ("Q", [_along(tip, m, g.tip), far[4]]), ("L", [far[3]]), ("Q", [far[2], far[1]])]
    a, b = _edge(fingers[-1], 1)[0]
    return out + [("Q", [(a + .4, b - .2), (a - 1.4, half - .4)]), ("Q", [(heel, half - .4), (heel, 0)]), ("Q", [(heel, -half), (1, -half)])]


# The fingers of the shapes that show them: little, ring, middle, index, thumb
_OPEN = (Finger((4.4, -3.6), -9, 4, -6, 3.2, 1.35, 1.2), Finger((5.2, -1.2), -3, 5, -2, 3.8, 1.4, 1.25),
         Finger((5.3, 1.3), 3, 5.3, 2, 4.1, 1.4, 1.25), Finger((4.6, 3.7), 10, 4.6, 7, 3.5, 1.4, 1.25),
         Finger((.2, 3.6), 56, 4.8, 36, 4.2, 2, 1.6))
_THROW = (Finger((3.6, -3.4), -42, 5.4, -36, 4, 1.55, 1.35), Finger((4.8, -1.3), -14, 6.2, -11, 4.8, 1.6, 1.4),
          Finger((4.8, 1.2), 11, 6.6, 9, 5, 1.6, 1.4), Finger((3.8, 3.3), 37, 6, 32, 4.6, 1.6, 1.4),
          Finger((0, 3.4), 80, 5.2, 62, 4.6, 2.05, 1.65))
_OUTLINES["throw"] = _fingered(_THROW)
# seen from the side, the index finger arching over to the thumb, with a gap between them for what is held
_OUTLINES["grasp"] = [("M", [(1, -5)]), ("Q", [(4, -6.4), (7.8, -6.2)]), ("Q", [(13.4, -5.6), (14, .4)]), ("Q", [(14.2, 4.4), (12.5, 6.1)]),
                      ("Q", [(10.7, 7.2), (10.4, 5)]), ("Q", [(11, 2), (9.6, -.5)]), ("Q", [(8.1, -2.4), (6.1, -1.3)]),
                      ("Q", [(4.2, -.2), (4.2, 2.4)]), ("Q", [(4.4, 5), (6.6, 7.6)]), ("Q", [(8.2, 9.6), (6.6, 11)]),
                      ("Q", [(4.8, 12), (2.4, 9.8)]), ("Q", [(.2, 7.6), (-.6, 4.8)]), ("Q", [(-5.4, 4.6), (-5.4, 0)]), ("Q", [(-5.4, -5), (1, -5)])]
OUTLINES: frozendict[str, Path] = frozendict({k: _path(v) for k, v in _OUTLINES.items()})
FINGERED: frozendict[str, Path] = frozendict(open=_path(_fingered(_OPEN)))   # what a shape turns into once drawn large
# a grasp's little, ring and middle fingers, each past the last, behind the index
BEHIND: tuple[Path, ...] = tuple(
    _path([("M", [(3, -5.4)]), ("Q", [(12.6 + a, -7 + b), (14 + a, .4 + b)]), ("Q", [(14.2 + a, 4.4 + b), (12.5 + a, 6.1 + b)]),
           ("Q", [(10.7 + a, 7.2 + b), (10.4 + a, 5 + b)]), ("Q", [(11 + a, 2 + b), (8 + a, -2 + b)])])
    for a, b in ((3.6, -1.4), (2.8, -.3), (1.5, .1)))
_KNUCKLES: tuple[Path, ...] = tuple(_path([("M", [(a, b - .75)]), ("Q", [(a + .8, b), (a, b + .75)])])
                                    for a, b in ((3.4, -3.4), (4.2, -1.2), (4.2, 1.2), (3.4, 3.3)))
_CREASES: tuple[Path, ...] = (_path([("M", [(-2, 3)]), ("Q", [(1.8, 2.2), (2.4, -1)])]), _path([("M", [(3.2, -3.2)]), ("Q", [(1.9, -.4), (3.4, 2.6)])]))
_BENT: tuple[Path, ...] = (_path([("M", [(11.5, -3)]), ("Q", [(10.5, -2.7), (10, -1.9)])]),)   # the index finger's joint
_DETAIL: dict[str, list[Drawn]] = {
    "fist": [[("M", [(7.4, -2.6)]), ("L", [(4.8, -2.6)])], [("M", [(7.4, -.2)]), ("L", [(4.8, -.2)])], _THUMB],
    "hold": [_THUMB],
    "point": [[("M", [(7, -3)]), ("L", [(4.6, -3)])]],
    "frame": [[("M", [(7, -3)]), ("L", [(4.6, -3)])]],
}
DETAIL: frozendict[str, tuple[Path, ...]] = frozendict({k: tuple(_path(d) for d in v) for k, v in _DETAIL.items()})
# A thumbs-up keeps its own frame, whatever the forearm's angle: x towards the knuckles, y down the page, so the
# thumb stands straight up from the fist
THUMBS_UP: Path = _path([("M", [(-5.6, -3.6)]), ("L", [(-5.6, -11.4)]), ("Q", [(-5.6, -14), (-2.9, -14)]),
                   ("Q", [(-.2, -14), (-.2, -11.4)]), ("L", [(-.2, -5)]), ("L", [(3.8, -5)]),
                   ("Q", [(6.4, -5), (6.4, -1.8)]), ("L", [(6.4, 3)]), ("Q", [(6.4, 6), (3, 6)]),
                   ("L", [(-2.6, 6)]), ("Q", [(-5.6, 6), (-5.6, 3)])])
THUMBS_UP_DETAIL: tuple[Path, ...] = (_path([("M", [(6.4, -1.4)]), ("L", [(2.2, -1.4)])]),
                                     _path([("M", [(6.4, 1.8)]), ("L", [(2.2, 1.8)])]))
CREASES_UNTIL = .5   # the degrade at which DETAIL lines drop out


def _soft(pt: Point, dg: float) -> Point:
    """A point of a shape pulled `dg` of the way to the round hand's circle."""
    a, b = pt
    r = math.hypot(a, b) or 1
    return (a + (a*R_HAND/r - a)*dg, b + (b*R_HAND/r - b)*dg)


def _d(path: Path, to: Callable[[Point], Point], close: bool) -> str:
    out = "".join(c + " ".join(f"{f(x)} {f(y)}" for x, y in map(to, pts)) for c, pts in path)
    return out + ("Z" if close else "")


type Shade = Callable[[str, Box], Markup]   # a shadow's drawing over an outline, given its path and its box


def _shaded(path: Path, to: Callable[[Point], Point], skin: str, lc: str, shade: Shade | None) -> Markup:
    """An outline filled and drawn, and the shadow over it if there is one."""
    d = _d(path, to, True)
    xs, ys = zip(*(to(q) for _, pts in path for q in pts))
    return P(d, fill=skin, stroke=lc, sw=1.6) + (shade(d, (min(xs), min(ys), max(xs), max(ys))) if shade else "")


def palm_out(which: str, thumb: int) -> bool:
    """Whether the palm shows, not the back, of hand `which`: `A` is the figure's right hand and `B` its left."""
    return thumb == (-1 if which == "A" else 1)


def thumb_side(sY: float, shoulder_x: float) -> int:
    """Which way across the forearm the thumb sits, as `hand` takes it. Turned away from the reader, both thumbs
    point the way the figure faces; facing the reader, each points in towards the body."""
    if abs(sY) > .3:
        return 1 if sY > 0 else -1
    return 1 if shoulder_x < 0 else -1


def knuckle_side(sY: float, shoulder_x: float) -> int:
    """Which way a thumbs-up's knuckles face, as `hand` takes it (1 right, -1 left). Turned away from the reader,
    the way the figure faces; facing the reader, outwards, so the thumb stands on the inside and the two hands
    mirror each other."""
    th = thumb_side(sY, shoulder_x)
    return th if abs(sY) > .3 else -th


def hand(shape: str, at: Point, fore: float, thumb: int, skin: str, lc: str, dg: float = 0, face: int = 1,
         palm: bool = False, size: float = 1, shade: Shade | None = None) -> Markup:
    """A hand of `shape` at `at`, its forearm at screen angle `fore` (0 down, 90 right), the thumb on side `thumb`
    (1 or -1), as `thumb_side` gives it. `face` is the side a thumbs-up's knuckles face, as `knuckle_side` gives
    it. `degrade` pulls the shape back towards the round hand. `size` is how many times its own size it is drawn: from
    `FINGERS_AT` an open hand has fingers, with its palm's creases (`palm`) or its knuckles, and `shade` draws its shadow."""
    x, y = at
    large = size >= FINGERS_AT
    shade = shade if large else None
    if shape == "round":
        r = R_HAND
        return (E("circle", cx=f(x), cy=f(y), r=r, fill=skin, stroke=lc, stroke_width=1.6)
                + (shade(f"M{f(x - r)} {f(y)}a{r} {r} 0 1 0 {2*r} 0a{r} {r} 0 1 0 {-2*r} 0Z", (x - r, y - r, x + r, y + r)) if shade else ""))
    if shape == "thumbs-up":
        return _thumbs_up(at, fore, skin, lc, dg, face, shade)
    if shape == "frame":   # seen palm out, as a viewfinder made of the hands is, so the thumb is on the other side
        thumb = -thumb
    r = math.radians(fore)
    u, n = (math.sin(r), math.cos(r)), (math.cos(r)*thumb, -math.sin(r)*thumb)
    def to(q: Point) -> Point:
        a, b = _soft(q, dg)
        return x + a*u[0] + b*n[0], y + a*u[1] + b*n[1]
    shown = FINGERED.get(shape, OUTLINES[shape]) if large else OUTLINES[shape]
    lines = DETAIL.get(shape, ())
    if large:
        lines += _BENT if shape == "grasp" else (_CREASES if palm else _KNUCKLES) if shape in ("open", "throw") else ()
    behind = BEHIND if shape == "grasp" and large and dg < CREASES_UNTIL else ()
    out = "".join(_shaded(part, to, skin, lc, shade) for part in (*behind, shown))
    if dg < CREASES_UNTIL:
        out += "".join(P(_d(line, to, False), stroke=lc, sw=1.2) for line in lines)
    return out


def _thumbs_up(at: Point, fore: float, skin: str, lc: str, dg: float, face: int, shade: Shade | None) -> Markup:
    """A fist just beyond the wrist with its fingers stacked level and the thumb straight up, whatever the
    forearm's angle, its knuckles towards `face`."""
    r = math.radians(fore)
    cx, cy = at[0] + 2*math.sin(r), at[1] + 2*math.cos(r)
    def to(q: Point) -> Point:
        a, b = _soft(q, dg)
        return cx + a*face, cy + b
    out = _shaded(THUMBS_UP, to, skin, lc, shade)
    if dg < CREASES_UNTIL:
        out += "".join(P(_d(line, to, False), stroke=lc, sw=1.2) for line in THUMBS_UP_DETAIL)
    return out
