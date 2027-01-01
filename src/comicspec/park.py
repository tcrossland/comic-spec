"""A city park in the morning: the `park` background, a gravel path winding through lawns to a line of trees, and the
`bench` and `tree` props to stand in it. Scene space is ~620 x 460, ground at y=425."""
import math
import random
lazy from collections.abc import Callable

from .collage import _hex, _number, _seed
from .geometry import INK, Markup, E, P, Point, f, mix, shade
from .market import _scaled
from .shape import _gradient

GROUND = 425
LEFT, RIGHT = -600, 1220   # wide enough for very wide panels
SKY, LAWN, PATH, LEAF, WOOD = "#BFDCE6", "#8DB36B", "#DCCFAE", "#5E8C4A", "#9A6B42"
HAZE, NIGHTFALL, IRON, BARK = "#EEF3DC", "#1E3A34", "#33403C", "#6E5640"


def _foliage(cx: float, cy: float, rx: float, ry: float, n: int, rng: random.Random) -> str:
    """Path data of a leafy outline: `n` bumps round an ellipse, each a little nearer or further than the last."""
    turns = [2*math.pi*(i + rng.uniform(-.18, .18))/n for i in range(n)]
    reach = [rng.uniform(.9, 1.06) for _ in range(n)]
    pts = [(cx + rx*r*math.cos(a), cy + ry*r*math.sin(a)) for a, r in zip(turns, reach)]
    out = [f"M{f(pts[0][0])} {f(pts[0][1])}"]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        r = math.hypot(x1 - x0, y1 - y0)*.56
        out.append(f"A{f(r)} {f(r)} 0 0 1 {f(x1)} {f(y1)}")
    return " ".join(out) + "Z"


def _leaves(cx: float, cy: float, rx: float, ry: float, n: int, size: float, rng: random.Random) -> str:
    """Path data of up to `n` small scallops inside an ellipse: the edges of the clumps that make up a canopy."""
    out: list[str] = []
    kept: list[Point] = []
    for _ in range(n):
        a, r = rng.uniform(0, 2*math.pi), math.sqrt(rng.random())*.8
        x, y = cx + rx*r*math.cos(a), cy + ry*r*math.sin(a)
        if any(abs(x - u) < 3.5*size and abs(y - v) < 2*size for u, v in kept):
            continue   # two clumps on top of each other read as one blot
        kept.append((x, y))
        out.append(f"M{f(x - size)} {f(y)} q{f(size*.5)} {f(size*.8)} {f(size)} 0 q{f(size*.5)} {f(size*.8)} {f(size)} 0")
    return " ".join(out)


def _treeline(base: float, low: float, high: float, step: float, seed: int) -> str:
    """Path data of a far line of trees standing on `base`, its crowns `low` to `high` above it."""
    rng = random.Random(seed)
    x, out = float(LEFT), [f"M{LEFT} {f(base)} V{f(base - low)}"]
    y = base - low
    while x < RIGHT:
        nx, ny = x + step*rng.uniform(.7, 1.3), base - rng.uniform(low, high)
        r = math.hypot(nx - x, ny - y)*.58
        out.append(f"A{f(r)} {f(r)} 0 0 1 {f(nx)} {f(ny)}")
        x, y = nx, ny
    return " ".join(out) + f" V{f(base)}Z"


# the path's two edges as curves end to end, each point how far across from where the path starts and how far down
# from the horizon (0) to just past the ground line (1): a bend one way, then the other
EDGES = (((-3, 0), (-40, .1), (-50, .16), (-20, .27), (40, .46), (-10, .6), (-330, 1.25)),
         ((3, 0), (10, .1), (30, .18), (90, .3), (210, .5), (330, .8), (330, 1.25)))


def _across(edge: tuple[Point, ...], t: float) -> float:
    """How far across one of the path's `EDGES` is at `t` down it."""
    curve = lambda c, u, k: ((1 - u)**3*c[0][k] + 3*(1 - u)**2*u*c[1][k] + 3*(1 - u)*u*u*c[2][k] + u**3*c[3][k])
    pts = [(curve(c, i/20, 1), curve(c, i/20, 0)) for c in (edge[:4], edge[3:]) for i in range(21)]
    return min(pts, key=lambda p: abs(p[0] - t))[1]


def park(horizon: float = 250, path_x: float = 400, sky: str = SKY, lawn: str = LAWN, path: str = PATH,
         leaf: str = LEAF) -> Markup:
    """A park in the morning: a pale sky, two lines of trees standing on `horizon`, the nearer one darker, and lawns
    down from it, with a gravel path that winds towards the reader from `path_x` on the horizon. The colours are
    `sky`, `lawn`, `path` and `leaf` (the trees'). The lawn darkens towards the reader, so a `hatched` line strokes
    its near part. Put `tree` and `bench` in front of it."""
    horizon = _number("park", "horizon", horizon, 0, 400)
    path_x = _number("park", "path_x", path_x, -10000, 10000)
    sky, lawn = _hex("park", "sky", sky), _hex("park", "lawn", lawn)
    path, leaf = _hex("park", "path", path), _hex("park", "leaf", leaf)
    w, bottom = RIGHT - LEFT, 1000
    above, air = _gradient({"linear": [0, -100, 0, horizon], "stops": [[0, sky], [1, mix(sky, HAZE, .85)]]})
    grass, green = _gradient({"linear": [0, horizon, 0, 520],
                              "stops": [[0, mix(lawn, HAZE, .45)], [.45, lawn], [1, mix(lawn, NIGHTFALL, .42)]]})
    # the trees are darkest at their feet
    far, pale = _gradient({"linear": [0, horizon - 84, 0, horizon],
                           "stops": [[0, mix(leaf, HAZE, .68)], [1, mix(leaf, HAZE, .5)]]})
    near, deep = _gradient({"linear": [0, horizon - 46, 0, horizon],
                            "stops": [[0, mix(leaf, HAZE, .34)], [1, mix(leaf, NIGHTFALL, .5)]]})
    h, px = GROUND + 75 - horizon, path_x
    left, right = ([f"{f(px + dx)} {f(horizon + h*t)}" for dx, t in e] for e in EDGES)
    d = (f"M{left[0]} C{' '.join(left[1:4])} C{' '.join(left[4:])} "
         f"L{f(px - 700)} {bottom} H{f(px + 420)} L{right[6]} C{' '.join(right[5:2:-1])} C{' '.join(right[2::-1])}Z")
    rng = random.Random(7)
    downs = [rng.uniform(.3, 1.15) for _ in range(46)]
    grit = " ".join(f"M{f(px + rng.uniform(_across(EDGES[0], t) + 12, _across(EDGES[1], t) - 16))} {f(horizon + h*t)} "
                    f"h{f(1 + 4*t*rng.random())}" for t in downs)
    tufts = []
    for _ in range(90):
        t = rng.uniform(.04, 1)**1.3
        x, y, s = rng.uniform(-420, 1040), horizon + h*t, 1.5 + 7*t
        if not _across(EDGES[0], t) - 12 < x - px < _across(EDGES[1], t) + 8:
            tufts.append(f"M{f(x)} {f(y)} l{f(-s*.4)} {f(-s)} M{f(x + s*.3)} {f(y)} l{f(s*.1)} {f(-s*1.3)} "
                         f"M{f(x + s*.6)} {f(y)} l{f(s*.5)} {f(-s*.9)}")
    return (E("defs", above + grass + far + near)
            + E("rect", x=LEFT, y=-400, width=w, height=f(horizon + 401), fill=air)
            + P(_treeline(horizon + 2, 46, 84, 46, 3), fill=pale, stroke=mix(leaf, HAZE, .3), sw=1.2)
            + P(_treeline(horizon + 2, 20, 46, 30, 11), fill=deep, sw=1.3)
            + E("rect", x=LEFT, y=f(horizon), width=w, height=f(bottom - horizon), fill=green)
            + P(f"M{LEFT} {f(horizon)} H{RIGHT}", sw=1.3)
            + P(" ".join(tufts), stroke=shade(lawn, .55), sw=1.1)
            + P(d, fill=path, sw=1.8) + P(grit, stroke=shade(path, .72), sw=1.4))


def tree(x: float = 120, y: float = GROUND, h: float = 300, w: float = 190, color: str = LEAF, seed: int = 1) -> Markup:
    """A broad-leaved tree standing on `y`, centred on `x`, `h` high and its crown `w` wide: a forked trunk under a
    canopy of leaves of `color`, darker away from the light at its upper left. `seed` picks its outline."""
    x, y = _number("tree", "x", x, -10000, 10000), _number("tree", "y", y, -10000, 10000)
    h, w = _number("tree", "h", h, 20, 5000), _number("tree", "w", w, 20, 5000)
    color = _hex("tree", "color", color)
    rng = random.Random(_seed("tree", seed))
    t, ry = h*.055, h*.34                    # half the trunk's width at the ground; half the crown's height
    cy = y - h + ry
    fork = cy + ry*.62
    defs, leafy = _gradient({"linear": [x - w*.35, cy - ry, x + w*.35, cy + ry],
                             "stops": [[0, mix(color, HAZE, .32)], [.45, color], [1, mix(color, NIGHTFALL, .62)]]})
    trunk = (f"M{f(x - t*1.5)} {f(y)} Q{f(x - t*.7)} {f(y - h*.08)} {f(x - t*.7)} {f(fork)} L{f(x - w*.2)} {f(cy)} "
             f"H{f(x + w*.2)} L{f(x + t*.7)} {f(fork)} Q{f(x + t*.7)} {f(y - h*.08)} {f(x + t*1.6)} {f(y)}Z")
    sw = min(2.2, .8 + h/200)
    return (E("defs", defs) + P(trunk, fill=BARK, sw=sw)
            + P(_foliage(x, cy, w/2, ry, max(9, round(w/17)), rng), fill=leafy, sw=sw)
            + P(_leaves(x, cy, w/2, ry, max(8, round(w/9)), max(2.5, w/30), rng), stroke=mix(color, NIGHTFALL, .7), sw=sw*.7))


def bench(x: float = 310, y: float = GROUND, w: float = 220, s: float = 1, color: str = WOOD) -> Markup:
    """A park bench seen from the front, `w` wide and centred on `x`, its cast-iron legs on `y`, drawn `s` times its
    size: three slats to its back, two to its seat, and a curled arm at each end. Put it in `under`: its seat takes
    a figure at the same `s` with `legs: sit` and the same `ground`. Its back's top rail is 92 above `y` at `s` 1,
    for anyone who would rather perch."""
    x, y = _number("bench", "x", x, -10000, 10000), _number("bench", "y", y, -10000, 10000)
    w = _number("bench", "w", w, 80, 2000)
    color = _hex("bench", "color", color)
    x0, x1 = x - w/2, x + w/2
    iron = lambda d, sw: P(d, stroke=INK, sw=sw + 3) + P(d, stroke=IRON, sw=sw)
    slat = lambda top, h, c, over: E("rect", x=f(x0 - over), y=f(y - top), width=f(w + 2*over), height=h, rx=2.5,
                                     fill=c, stroke=INK, stroke_width=1.8)
    grain = lambda top: P(f"M{f(x0 + w*.12)} {f(y - top)} h{f(w*.2)} M{f(x0 + w*.55)} {f(y - top - 1.5)} h{f(w*.28)}",
                          stroke=shade(color, .7), sw=.9)
    posts = "".join(iron(f"M{f(px)} {f(y - 90)} V{f(y - 40)}", 4) for px in (x0 + 14, x1 - 14))
    back = "".join(slat(top, 13, mix(color, "#FFFFFF", .06*i), 2) + grain(top - 7) for i, top in enumerate((60, 76, 92)))
    bolts = "".join(E("circle", cx=f(px), cy=f(y - top), r=1.3, fill=INK) for px in (x0 + 14, x1 - 14) for top in (53.5, 69.5, 85.5))
    legs = "".join(iron(f"M{f(px)} {f(y - 36)} Q{f(px + k*9)} {f(y - 18)} {f(px - k*3)} {f(y - 2)} h{f(-k*9)}", 4)
                   for px, k in ((x0 + 10, 1), (x1 - 10, -1)))
    seat = slat(47, 6, shade(color, .86), 4) + slat(41.5, 9, color, 6) + grain(37)
    curl = lambda k: f"q0 -8 {f(k*8)} -8 q{f(k*7)} 0 {f(k*6)} 6 q{f(-k)} 4 {f(-k*5)} 2"
    arms = "".join(iron(f"M{f(px)} {f(y - 38)} V{f(y - 58)} {curl(k)}", 3.4) for px, k in ((x0 - 1, 1), (x1 + 1, -1)))
    return _scaled(posts + back + bolts + legs + seat + arms, s, x, y, "bench")


PARK_PROPS: frozendict[str, Callable[..., Markup]] = frozendict(bench=bench, tree=tree)
