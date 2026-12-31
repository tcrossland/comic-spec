"""Where the copies of a `type: scatter` go: one of the page's groups repeated along an arc or inside an outline,
from a seed. `spec._scatter_art` draws the group once and puts it at each `Copy`."""
import bisect
import itertools
import math
import random
lazy from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from .collage import _number
from .geometry import Point
from .keys import refuse_unknown
from .shape import REACH

COUNT_MAX = 500      # copies in one scatter
OUTLINE_MAX = 200    # an outline's points: its triangles are found by comparing every pair of its edges
CANDIDATES = 8       # places tried for each copy in an outline, the one furthest from the rest kept
SCALES = (.01, 100)  # as a placed group's `s`
TURNS = (-1e6, 1e6)
RUN_KEYS = ("from", "to")
type Triangle = tuple[Point, Point, Point]


@dataclass(frozen=True)
class Copy:
    """One copy's place: `translate(x y) rotate(rot) scale(s)`."""
    x: float
    y: float
    s: float
    rot: float


def _whole(at: str, key: str, v: object, lo: int, hi: int) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
        raise ValueError(f"{at}: {key} must be a whole number from {lo} to {hi}, not {v!r}")
    return v


def _range(at: str, key: str, v: object, within: tuple[float, float]) -> tuple[float, float]:
    """A number, as a range of itself, or `[low, high]`, checked."""
    if not isinstance(v, (list, tuple)):
        n = _number(at, key, v, *within)
        return n, n
    if len(v) != 2:
        raise ValueError(f"{at}: {key} as a range is [low, high], not {v!r}")
    lo, hi = (_number(at, key, n, *within) for n in v)
    if lo > hi:
        raise ValueError(f"{at}: {key} as a range is [low, high], its low first, not {v!r}")
    return lo, hi


def _arc(at: str, v: object) -> tuple[Point, Point, Point]:
    """`along` as a quadratic curve's start, control point and end: `[start, end]` is straight, `[start, middle,
    end]` passes through its middle point halfway along, as a thrown thing's path does."""
    if not isinstance(v, (list, tuple)) or len(v) not in (2, 3) \
            or not all(isinstance(p, (list, tuple)) and len(p) == 2 for p in v):
        raise ValueError(f"{at}: along must be [start, end] or [start, middle, end], each point [x, y], not {v!r}")
    pts = [(_number(at, "along", x, -REACH, REACH), _number(at, "along", y, -REACH, REACH)) for x, y in v]
    (ax, ay), (bx, by) = pts[0], pts[-1]
    mx, my = pts[1] if len(pts) == 3 else ((ax + bx)/2, (ay + by)/2)
    return (ax, ay), (2*mx - (ax + bx)/2, 2*my - (ay + by)/2), (bx, by)


def on_arc(arc: tuple[Point, Point, Point], t: float) -> Point:
    """The point a share `t` of the way along a quadratic curve."""
    (ax, ay), (cx, cy), (bx, by) = arc
    u = 1 - t
    return u*u*ax + 2*u*t*cx + t*t*bx, u*u*ay + 2*u*t*cy + t*t*by


def _crossing(a: Point, b: Point, c: Point, d: Point) -> float | None:
    """The y at which edges a-b and c-d cross, or None."""
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = a, b, c, d
    den = (bx - ax)*(dy - cy) - (by - ay)*(dx - cx)
    if den == 0:
        return None
    t = ((cx - ax)*(dy - cy) - (cy - ay)*(dx - cx))/den
    u = ((cx - ax)*(by - ay) - (cy - ay)*(bx - ax))/den
    return ay + t*(by - ay) if 0 < t < 1 and 0 < u < 1 else None


def _triangles(outline: Sequence[Point]) -> list[Triangle]:
    """The outline's inside, by the even-odd rule, cut into triangles: at every height where it turns or crosses
    itself, so between two cuts its edges run side by side."""
    edges = list(zip(outline, [*outline[1:], outline[0]]))
    cross = (_crossing(*p, *q) for p, q in itertools.combinations(edges, 2))
    heights = sorted({y for _, y in outline} | {y for y in cross if y is not None})
    out: list[Triangle] = []
    for top, low in itertools.pairwise(heights):
        mid = (top + low)/2
        def at(e: tuple[Point, Point], y: float) -> float:
            (ax, ay), (bx, by) = e
            return ax + (bx - ax)*(y - ay)/(by - ay)
        sides = sorted((e for e in edges if (e[0][1] > mid) != (e[1][1] > mid)), key=lambda e: at(e, mid))
        for left, right in zip(sides[::2], sides[1::2]):
            a, b = (at(left, top), top), (at(right, top), top)
            c, d = (at(right, low), low), (at(left, low), low)
            out += [(a, b, c), (a, c, d)]
    return out


def _area(t: Triangle) -> float:
    (ax, ay), (bx, by), (cx, cy) = t
    return abs((bx - ax)*(cy - ay) - (by - ay)*(cx - ax))/2


def _within(at: str, outline: Sequence[Point], count: int, rnd: random.Random) -> list[Point]:
    """`count` points spread over the outline's inside: each is the best of a few tried, the one furthest from those
    already placed, so they neither clump nor line up. A larger count adds points and moves none."""
    if len(outline) > OUTLINE_MAX:
        raise ValueError(f"{at}: inside takes at most {OUTLINE_MAX} points, not {len(outline)}")
    for p in outline:
        for v in p:
            _number(at, "inside", v, -REACH, REACH)
    cut = _triangles(outline)
    upto = list(itertools.accumulate(_area(t) for t in cut))
    if not upto or upto[-1] <= 0:
        raise ValueError(f"{at}: inside must hold some area; its points lie on one line")

    def tried() -> Point:
        which, u, v = rnd.random(), rnd.random(), rnd.random()
        (ax, ay), (bx, by), (cx, cy) = cut[min(bisect.bisect_right(upto, which*upto[-1]), len(cut) - 1)]
        if u + v > 1:
            u, v = 1 - u, 1 - v
        return ax + u*(bx - ax) + v*(cx - ax), ay + u*(by - ay) + v*(cy - ay)

    out: list[Point] = []
    for _ in range(count):
        out.append(max([tried() for _ in range(CANDIDATES)],
                       key=lambda p: min((math.dist(p, q) for q in out), default=0)))
    return out


def copies(at: str, item: Mapping[str, object], outline: Sequence[Point] | None) -> list[Copy]:
    """Each copy of a scatter `item`, in drawing order; `at` names it in an error, and `outline` is its `inside`,
    read as a layer's `clip` is, or None. Its places, scales and turns are drawn from `seed` apart, so a change of
    one leaves the others. The smallest along an arc is drawn first, being the furthest off, and the highest in an
    outline."""
    count = _whole(at, "count", item.get("count"), 1, COUNT_MAX)
    seed = _whole(at, "seed", item.get("seed", 1), -10**9, 10**9)
    if ("along" in item) == (outline is not None):
        raise ValueError(f"{at}: give along (an arc) or inside (an outline), one of them")
    where, sizes, turns = (random.Random(f"scatter {what} {seed}") for what in ("places", "scales", "turns"))
    size = item.get("s", 1)
    run = None
    if isinstance(size, dict):
        refuse_unknown(f"{at}: s", size, RUN_KEYS)
        if outline is not None or len(size) != 2:
            raise ValueError(f"{at}: s runs {{from, to}} along an arc, with both given; inside an outline it is a number or [low, high]")
        run = _number(at, "s's from", size["from"], *SCALES), _number(at, "s's to", size["to"], *SCALES)
    lo, hi = (1, 1) if run else _range(at, "s", size, SCALES)
    left, right = _range(at, "rot", item.get("rot", 0), TURNS)
    if outline is not None:
        if "spread" in item:
            raise ValueError(f"{at}: spread is how far copies stray from an arc; inside an outline takes none")
        ways = [0.0]*count
        places = _within(at, outline, count, where)
    else:
        arc = _arc(at, item["along"])
        spread = _number(at, "spread", item.get("spread", 0), 0, REACH)
        ways, places = [], []
        for i in range(count):   # one in each equal share of the way, so none is left bare
            t = (i + where.random())/count
            r, a = spread*math.sqrt(where.random()), where.uniform(0, math.tau)
            x, y = on_arc(arc, t)
            ways.append(t)
            places.append((x + r*math.cos(a), y + r*math.sin(a)))
    out = [Copy(round(x, 2), round(y, 2),
                round(run[0] + (run[1] - run[0])*t if run else sizes.uniform(lo, hi), 4),
                round(turns.uniform(left, right), 1))
           for t, (x, y) in zip(ways, places)]
    return sorted(out, key=(lambda c: c.y) if outline is not None else (lambda c: c.s))
