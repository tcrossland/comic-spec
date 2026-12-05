"""Hands: the shape drawn at the end of an arm. `round` is the plain circle every figure had before shapes; the
others are drawn small, turned along the forearm and mirrored so the thumb sits on the side it should."""
lazy from collections.abc import Callable
import math

from .geometry import E, P, Markup, Point, f

HAND_SHAPES = ("round", "open", "point", "fist", "hold", "thumbs-up", "frame")
HAND_KEYS = ("hands", "handA", "handB")
R_HAND = 5.5   # the round hand's radius, which a degraded shape drifts back towards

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
OUTLINES: frozendict[str, Path] = frozendict({k: _path(v) for k, v in _OUTLINES.items()})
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


def hand(shape: str, at: Point, fore: float, thumb: int, skin: str, lc: str, dg: float = 0, face: int = 1) -> Markup:
    """A hand of `shape` at `at`, its forearm at screen angle `fore` (0 down, 90 right), the thumb on side `thumb`
    (1 or -1), as `thumb_side` gives it. `face` is the side a thumbs-up's knuckles face, as `knuckle_side` gives
    it. `degrade` pulls the shape back towards the round hand."""
    x, y = at
    if shape == "round":
        return E("circle", cx=f(x), cy=f(y), r=R_HAND, fill=skin, stroke=lc, stroke_width=1.6)
    if shape == "thumbs-up":
        return _thumbs_up(at, fore, skin, lc, dg, face)
    if shape == "frame":   # seen palm out, as a viewfinder made of the hands is, so the thumb is on the other side
        thumb = -thumb
    r = math.radians(fore)
    u, n = (math.sin(r), math.cos(r)), (math.cos(r)*thumb, -math.sin(r)*thumb)
    def to(q: Point) -> Point:
        a, b = _soft(q, dg)
        return x + a*u[0] + b*n[0], y + a*u[1] + b*n[1]
    out = P(_d(OUTLINES[shape], to, True), fill=skin, stroke=lc, sw=1.6)
    if dg < CREASES_UNTIL:
        out += "".join(P(_d(line, to, False), stroke=lc, sw=1.2) for line in DETAIL.get(shape, ()))
    return out


def _thumbs_up(at: Point, fore: float, skin: str, lc: str, dg: float, face: int) -> Markup:
    """A fist just beyond the wrist with its fingers stacked level and the thumb straight up, whatever the
    forearm's angle, its knuckles towards `face`."""
    r = math.radians(fore)
    cx, cy = at[0] + 2*math.sin(r), at[1] + 2*math.cos(r)
    def to(q: Point) -> Point:
        a, b = _soft(q, dg)
        return cx + a*face, cy + b
    out = P(_d(THUMBS_UP, to, True), fill=skin, stroke=lc, sw=1.6)
    if dg < CREASES_UNTIL:
        out += "".join(P(_d(line, to, False), stroke=lc, sw=1.2) for line in THUMBS_UP_DETAIL)
    return out
