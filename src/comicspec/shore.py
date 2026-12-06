"""The sea seen from the shore: the `beach` background's overcast sky, headland, surf and wet sand; the `wave`,
`surfboard` and `surfers` props, the wave rearing as a small great wave.
Scene space is ~620 x 460, ground at y=425."""
import math
import random
lazy from collections.abc import Sequence

from .collage import _hex, _number
from .geometry import INK, Markup, Point, E, P, f, mix, shade

LEFT, RIGHT = -800, 1400   # the beach's own width, for very wide panels
STAGES = ("lap", "rear", "break")
FACINGS = ("right", "left")
SIDES = ("none", "left", "right")
FOAM = "#F4F2EA"

Bez = tuple[Point, Point, Point, Point]


def _at(b: Bez, t: float) -> Point:
    u = 1 - t
    return (u**3*b[0][0] + 3*u*u*t*b[1][0] + 3*u*t*t*b[2][0] + t**3*b[3][0],
            u**3*b[0][1] + 3*u*u*t*b[1][1] + 3*u*t*t*b[2][1] + t**3*b[3][1])


def _d(segs: Sequence[Bez], close: bool = False) -> str:
    """A path through cubic segments that join end to start."""
    out = f"M{f(segs[0][0][0])} {f(segs[0][0][1])}"
    for _, c1, c2, e in segs:
        out += f" C{f(c1[0])} {f(c1[1])} {f(c2[0])} {f(c2[1])} {f(e[0])} {f(e[1])}"
    return out + (" Z" if close else "")


def _flag(name: str, key: str, v: object) -> bool:
    if not isinstance(v, bool):
        raise ValueError(f"{name}: {key} must be true or false, not {v!r}")
    return v


def _choice(name: str, key: str, v: object, options: Sequence[str]) -> str:
    if not isinstance(v, str) or v not in options:
        raise ValueError(f"{name}: {key} must be one of {', '.join(options)}, not {v!r}")
    return v


def _seed(name: str, v: object) -> int:
    if isinstance(v, bool) or not isinstance(v, int):
        raise ValueError(f"{name}: seed must be a whole number, not {v!r}")
    return v


def _text(name: str, key: str, v: object) -> str:
    if v is None:
        return ""
    if isinstance(v, bool) or not isinstance(v, (str, int, float)):
        raise ValueError(f"{name}: {key} must be text, not {v!r}")
    return str(v)


# ---------------- the beach under cloud ----------------
# cloud banks: left edge, base, width and height, the base wandering a little
CLOUDS = ((-760, 60, 620, 110), (-120, 90, 700, 130), (420, 50, 760, 120), (-300, 160, 520, 70),
          (560, 160, 600, 80), (120, 200, 460, 50), (-520, 214, 380, 40), (900, 216, 420, 44), (380, 230, 300, 30))


def _cloud(x: float, base: float, w: float, h: float, light: str, under: str) -> Markup:
    """A cloud bank: a lumpy top over a flat base, its underside in shadow."""
    n = max(3, round(w/70))
    top = f"M{f(x)} {f(base)}"
    for i in range(n):
        a, b = x + w*i/n, x + w*(i + 1)/n
        lift = h*(.55 + .45*abs(math.sin(i*1.7 + x*.013)))
        top += f" C{f(a)} {f(base - lift)} {f(b)} {f(base - lift)} {f(b)} {f(base - lift*.3 if i < n - 1 else base)}"
    body = P(top + " Z", fill=light, stroke="none", sw=0)
    belly = P(f"M{f(x + w*.02)} {f(base)} C{f(x + w*.2)} {f(base - h*.5)} {f(x + w*.8)} {f(base - h*.5)} {f(x + w*.98)} {f(base)} Z",
              fill=under, stroke="none", sw=0)
    return body + belly


def sky_overcast(horizon: float, sky: str) -> Markup:
    """An overcast sky: banks of grey cloud with darker bellies, thinning towards the horizon."""
    light, under = mix(sky, "#FFFFFF", .55), shade(sky, .86)
    s = [E("rect", x=LEFT, y=-200, width=RIGHT - LEFT, height=f(horizon + 200), fill=sky)]
    s += [_cloud(x, min(base, horizon - 12), w, h, light, under) for x, base, w, h in CLOUDS]
    s.append(E("rect", x=LEFT, y=f(horizon - 26), width=RIGHT - LEFT, height=26, fill=mix(sky, "#FFFFFF", .3),
               opacity=".6"))
    return "".join(s)


def headland(side: str, x: float, horizon: float, colour: str = "#55574A") -> Markup:
    """A long, flat-topped headland on the horizon, its cliff end at `x`, running off to `side`, with a white
    lighthouse near its far end."""
    d = 1 if side == "right" else -1
    top = horizon - 26
    pts = [(x - 6*d, horizon), (x, horizon - 10), (x + 8*d, top + 2), (x + 30*d, top - 2), (x + 90*d, top),
           (x + 150*d, top - 4), (x + 230*d, top - 3), (x + 320*d, top + 1), (x + 1400*d, top)]
    land = "M" + " L".join(f"{f(a)} {f(b)}" for a, b in pts) + f" L{f(x + 1400*d)} {f(horizon)} Z"
    face = P(f"M{f(x)} {f(horizon - 10)} L{f(x + 8*d)} {f(top + 2)} L{f(x + 16*d)} {f(horizon)}",
             fill=shade(colour, .8), stroke="none", sw=0)
    lx = x + 250*d
    light = (E("rect", x=f(lx - 3), y=f(top - 21), width=6, height=19, fill="#F4F1EC", stroke=INK, stroke_width=1.1)
             + E("rect", x=f(lx - 4), y=f(top - 25), width=8, height=5, fill="#3A3E48", stroke=INK, stroke_width=1))
    return P(land, fill=colour, sw=1.6) + face + light


def surf(horizon: float, shore: float, foam: str = FOAM) -> Markup:
    """Lines of broken white water rolling in between the horizon and the shore: short and far apart out by the
    horizon, longer and thicker near the shore, the same every render."""
    rng = random.Random(11)
    s = []
    for t, sw, run in ((.2, 1.4, 50), (.45, 2.2, 90), (.68, 3.2, 160), (.88, 4.4, 260)):
        y = horizon + (shore - horizon)*t
        s.append(P(f"M{LEFT} {f(y + sw)} H{RIGHT}", stroke=shade(foam, .55), sw=1, opacity=".35"))
        x = LEFT + rng.uniform(0, run)
        while x < RIGHT:
            L = run*rng.uniform(.5, 1.3)
            s.append(P(f"M{f(x)} {f(y + rng.uniform(-2, 2))} q{f(L/4)} {f(-sw)} {f(L/2)} 0 t{f(L/2)} 0", stroke=foam,
                       sw=sw))
            x += L + run*rng.uniform(.3, 1.2)
    s.append(P(f"M{LEFT} {f(shore - 2)} " + " ".join("q12 -4 24 0" for _ in range((RIGHT - LEFT)//24)),
               stroke=foam, sw=4))
    return "".join(s)


def wet(shore: float, sand: str, sky: str) -> Markup:
    """Wet sand: the sky's light laid on the sand in long bands, brightest by the water."""
    s = []
    for k, (dy, h, o) in enumerate(((3, 16, .8), (26, 10, .6), (46, 24, .55), (84, 10, .45), (116, 36, .4))):
        s.append(E("rect", x=f(LEFT + 60*k), y=f(shore + dy), width=RIGHT - LEFT, height=h,
                   fill=mix(mix(sand, sky, .7), "#FFFFFF", .2), opacity=f(o)))
    return "".join(s)


# ---------------- a breaking wave ----------------
# The curl, facing right, in a unit box: back foot at (0, 0), crest at (.6, -1), front foot at (1, 0).
CURL: tuple[Bez, ...] = (
    ((0, 0), (.28, 0), (.33, -.9), (.55, -1)),               # the back, up to the crest
    ((.55, -1), (.85, -1.1), (1.1, -.88), (1.04, -.62)),     # the lip, rolling over
    ((1.04, -.62), (1, -.52), (.92, -.54), (.9, -.62)),      # the lip's tip, hooking in
    ((.9, -.62), (.84, -.78), (.66, -.64), (.72, -.32)),     # under the lip and down into the tube
    ((.72, -.32), (.74, -.1), (.88, 0), (1, 0)),             # the face, down to the front foot
)


def _mapper(x: float, y: float, w: float, h: float, facing: str):   # type: ignore[no-untyped-def]
    d = 1 if facing == "right" else -1

    def m(p: Point) -> Point:
        return x + d*(p[0] - .5)*w, y + p[1]*h
    return m


def _claws(segs: Sequence[Bez], spans: Sequence[tuple[int, float, float, int]], size: float, mirrored: bool,
           foam: str, rng: random.Random) -> Markup:
    """Fingers of foam along an edge, each curling forward along it, the way the lip is travelling."""
    out = []
    for i, t0, t1, n in spans:
        for k in range(n):
            t = t0 + (t1 - t0)*(k + .5)/n
            p, q = _at(segs[i], max(t - .02, 0)), _at(segs[i], min(t + .02, 1))
            tx, ty = q[0] - p[0], q[1] - p[1]
            norm = math.hypot(tx, ty) or 1
            tx, ty = tx/norm, ty/norm
            nx, ny = (ty, -tx) if not mirrored else (-ty, tx)   # outward: left of travel on screen
            c = _at(segs[i], t)
            L = size*(1 if k % 2 else .7)*rng.uniform(.85, 1.15)
            a, b = (c[0] - tx*L*.35, c[1] - ty*L*.35), (c[0] + tx*L*.35, c[1] + ty*L*.35)
            tip = (c[0] + nx*L*.75 + tx*L*1.05, c[1] + ny*L*.75 + ty*L*1.05)
            out.append(P(f"M{f(a[0])} {f(a[1])} Q{f(c[0] + nx*L*1.15)} {f(c[1] + ny*L*1.15)} {f(tip[0])} {f(tip[1])} "
                         f"Q{f(c[0] + nx*L*.45 + tx*L*.5)} {f(c[1] + ny*L*.45 + ty*L*.5)} {f(b[0])} {f(b[1])} Z",
                         fill=foam, sw=max(.8, size*.06)))
    return "".join(out)


def curl(x: float, y: float, w: float, h: float, facing: str, colour: str, foam: str, seed: int,
         claws: float = 1, stripes: int = 3) -> Markup:
    """A wave rearing up and curling over, its foot centred on (x, y), `w` wide and `h` high: body, stripes of
    lighter water following its back, a crest of foam and claws of foam along the lip, and flecks falling from
    the lip's tip."""
    rng = random.Random(seed)
    m = _mapper(x, y, w, h, facing)
    segs = [(m(a), m(b), m(c), m(d)) for a, b, c, d in CURL]
    light, deep = mix(colour, "#FFFFFF", .35), shade(colour, .72)
    s = [P(_d(segs, close=True), fill=colour, sw=max(1.4, h*.012))]
    s.append(P(_d(segs[3:]), stroke=deep, sw=max(1.6, h*.03), opacity=".6"))
    for k in range(stripes):
        v = .3 + .55*k/max(stripes - 1, 1)
        line = ((.12 + .25*(1 - v), -.02), (.3, -.03), (.4, -.88*v), (.6, -v))
        a, b, c, d = (m(p) for p in line)
        s.append(P(_d([(a, b, c, d)]), stroke=light, sw=max(1.2, h*.018)))
        a2 = m((.6, -v)), m((.7, -v*1.02)), m((.72, -v*.75)), m((.7, -v*.6))
        s.append(P(_d([a2]), stroke=light, sw=max(1.2, h*.018)))
    lip = [_at(segs[0], .62 + .38*i/8) for i in range(9)] + [_at(seg, i/10) for seg in segs[1:3] for i in range(1, 11)]
    s.append(P("M" + " L".join(f"{f(a)} {f(b)}" for a, b in lip), stroke=foam, sw=max(2.4, h*.045)))
    if claws:
        s.append(_claws(segs, ((0, .7, 1, 3), (1, 0, 1, 8), (2, 0, .9, 2)), h*.11*claws, facing == "left",
                        foam, rng))
    tip = m((.9, -.5))
    for _ in range(round(12*claws)):
        fx, fy = tip[0] + (1 if facing == "right" else -1)*rng.uniform(0, w*.18), tip[1] + rng.uniform(0, h*.45)
        s.append(E("circle", cx=f(fx), cy=f(fy), r=f(max(.8, h*.012*rng.uniform(.6, 1.4))), fill=foam,
                   stroke=INK, stroke_width=f(max(.5, h*.004))))
    return "".join(s)


def _lap(x: float, y: float, w: float, h: float, colour: str, foam: str, rng: random.Random) -> Markup:
    """A last wash of water sliding up the sand towards the reader: a thin sheet of water, `h` deep from its back
    to its front edge at `y`, the front edge a scalloped lace of foam."""
    x0, n = x - w/2, max(4, round(w/22))
    back = f"M{f(x0)} {f(y - h*.5)} C{f(x0 + w*.25)} {f(y - h*1.1)} {f(x0 + w*.6)} {f(y - h*.9)} {f(x0 + w)} {f(y - h*.6)}"
    front, lace = [], []
    for i in range(n, 0, -1):
        a, b = x0 + w*i/n, x0 + w*(i - 1)/n
        dip = h*rng.uniform(.1, .3)
        front.append(f"Q{f((a + b)/2)} {f(y + dip)} {f(b)} {f(y)}")
    edge = f"M{f(x0 + w)} {f(y)} " + " ".join(front)
    sheet = P(back + f" L{f(x0 + w)} {f(y)} " + " ".join(front) + " Z", fill=colour, stroke="none", sw=0, opacity=".75")
    band = P(edge, stroke=foam, sw=max(2.5, h*.28))
    for _ in range(n*2):
        lace.append(E("ellipse", cx=f(x0 + w*rng.uniform(.03, .97)), cy=f(y - h*rng.uniform(.05, .2)),
                      rx=f(max(1.2, w*.012)), ry=f(max(.6, h*.05)), fill=colour))
    streaks = "".join(P(f"M{f(x0 + w*rng.uniform(0, .8))} {f(y - h*k)} h{f(w*rng.uniform(.1, .2))}",
                        stroke=foam, sw=max(1, h*.06), opacity=".8") for k in (.35, .5, .62, .45))
    return sheet + streaks + band + "".join(lace) + P(edge, stroke=INK, sw=max(.8, h*.03), opacity=".6")


def _break(x: float, y: float, w: float, h: float, colour: str, foam: str, rng: random.Random) -> Markup:
    """White water exploding where the lip has landed: a heap of foam and a spray of drops above it."""
    puffs = []
    n = max(5, round(w/30))
    for i in range(n):
        t = (i + .5)/n
        r = h*(.22 + .3*math.sin(math.pi*t))*rng.uniform(.85, 1.15)
        puffs.append((x - w/2 + w*t, y - r*.8 - h*.25*math.sin(math.pi*t), r))
    for _ in range(4):
        puffs.append((x + w*rng.uniform(-.25, .25), y - h*rng.uniform(.55, .8), h*rng.uniform(.14, .22)))
    back = P(f"M{f(x - w/2)} {f(y)} Q{f(x)} {f(y - h*.5)} {f(x + w/2)} {f(y)} Z", fill=colour, sw=1.6)
    rims = "".join(E("circle", cx=f(a), cy=f(b), r=f(r), fill=foam, stroke=INK, stroke_width=f(max(1.2, h*.014)))
                   for a, b, r in puffs)
    fill = "".join(E("circle", cx=f(a), cy=f(b), r=f(max(r - max(1.2, h*.014)/2 - .3, .5)), fill=foam)
                   for a, b, r in puffs)
    shadow = "".join(P(f"M{f(a - r*.5)} {f(b + r*.2)} q{f(r*.5)} {f(r*.35)} {f(r)} 0", stroke=mix(foam, INK, .35),
                       sw=max(1, h*.01)) for a, b, r in puffs[:n:2])
    drops = "".join(E("circle", cx=f(x + w*rng.uniform(-.55, .55)), cy=f(y - h*rng.uniform(.85, 1.25)),
                      r=f(max(1, h*.025*rng.uniform(.5, 1.3))), fill=foam, stroke=INK, stroke_width=1)
                    for _ in range(14))
    return back + rims + fill + shadow + drops


def wave(x: float = 310, y: float = 425, w: float = 300, h: float = 120, stage: str = "rear",
         facing: str = "right", color: str = "#4E7480", foam: str = FOAM, seed: int = 1) -> Markup:
    """A wave standing on the water at (x, y), `w` wide and `h` high. `stage: lap` is a last wash sliding up the
    sand with a lacy edge, `rear` a wave curling over with claws of foam on its lip, the way it breaks
    (`facing`), and `break` the white water where it has landed, throwing up spray."""
    x, y = _number("wave", "x", x, -10000, 10000), _number("wave", "y", y, -10000, 10000)
    w, h = _number("wave", "w", w, 1, 10000), _number("wave", "h", h, 1, 10000)
    stage = _choice("wave", "stage", stage, STAGES)
    facing = _choice("wave", "facing", facing, FACINGS)
    color, foam = _hex("wave", "color", color), _hex("wave", "foam", foam)
    rng = random.Random(_seed("wave", seed))
    if stage == "lap":
        return _lap(x, y, w, h, color, foam, rng)
    if stage == "break":
        return _break(x, y, w, h, color, foam, rng)
    return curl(x, y, w, h, facing, color, foam, seed)


# ---------------- a surfboard and surfers ----------------
def _board(L: float, color: str) -> Markup:
    """A soft-top surfboard seen deck on, nose to the right, centred on the origin."""
    a, b = L/2, L*.135
    out = (f"M{f(-a)} {f(-b*.72)} C{f(-a*.4)} {f(-b*1.06)} {f(a*.5)} {f(-b)} {f(a)} 0 "
           f"C{f(a*.5)} {f(b)} {f(-a*.4)} {f(b*1.06)} {f(-a)} {f(b*.72)} Z")
    rail = (f"M{f(-a*.92)} {f(-b*.5)} C{f(-a*.4)} {f(-b*.78)} {f(a*.45)} {f(-b*.72)} {f(a*.86)} 0 "
            f"C{f(a*.45)} {f(b*.72)} {f(-a*.4)} {f(b*.78)} {f(-a*.92)} {f(b*.5)}")
    return (P(out, fill=color, sw=max(1.2, L*.009)) + P(rail, stroke=mix(color, "#FFFFFF", .5), sw=max(1, L*.012))
            + P(f"M{f(-a*.96)} 0 H{f(a*.9)}", stroke=shade(color, .7), sw=max(.6, L*.005)))


def surfboard(x: float = 310, y: float = 330, rot: float = 0, length: float = 240, color: str = "#F2D23C") -> Markup:
    """A soft-top surfboard seen deck on, centred on (x, y), `length` long, its nose turned `rot` degrees
    clockwise from pointing right. Put it in `over` at a hand and it looks carried; under a figure's feet, ridden."""
    x, y = _number("surfboard", "x", x, -10000, 10000), _number("surfboard", "y", y, -10000, 10000)
    rot = _number("surfboard", "rot", rot, -360, 360)
    length = _number("surfboard", "length", length, 1, 10000)
    color = _hex("surfboard", "color", color)
    return E("g", _board(length, color), transform=f"translate({f(x)} {f(y)}) rotate({f(rot)})")


VESTS = ("#1E1E22", "#E8D23A", "#1E1E22", "#1E1E22", "#E8D23A")
BOARDS = ("#F2D23C", "#F4F1EC", "#5AA8F0", "#F2D23C")
SKIN = ("#E2B48C", "#C98E62", "#EAC5A0")


def surfers(x1: float = 80, x2: float = 560, y: float = 300, n: int = 6, s: float = 1, seed: int = 3,
            sea: str = "#5E7378") -> Markup:
    """`n` surfers far out, spread from `x1` to `x2` along the water line `y`, most sitting up on their boards
    waiting for a wave and some lying on them to paddle; in black wetsuits, some in yellow vests. `s` scales
    them (1: a head about 7 px across); `seed` sets who sits where."""
    x1, x2 = _number("surfers", "x1", x1, -10000, 10000), _number("surfers", "x2", x2, -10000, 10000)
    y, s = _number("surfers", "y", y, -10000, 10000), _number("surfers", "s", s, .1, 10)
    if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= 30:
        raise ValueError(f"surfers: n must be a whole number from 1 to 30, not {n!r}")
    sea = _hex("surfers", "sea", sea)
    rng = random.Random(_seed("surfers", seed))
    out = []
    for i in range(n):
        cx = x1 + (x2 - x1)*(i + rng.uniform(.2, .8))/n
        cy = y + rng.uniform(-3, 3)*s
        vest, board, skin = rng.choice(VESTS), rng.choice(BOARDS), rng.choice(SKIN)
        d = rng.choice((1, -1))
        if rng.random() < .75:   # sitting up, legs in the water
            body = (P(f"M{f(cx)} {f(cy - 1*s)} L{f(cx + d*.6*s)} {f(cy - 9*s)}", stroke=INK, sw=5.6*s)
                    + P(f"M{f(cx)} {f(cy - 1*s)} L{f(cx + d*.6*s)} {f(cy - 9*s)}", stroke=vest, sw=4*s)
                    + E("circle", cx=f(cx + d*.9*s), cy=f(cy - 12.4*s), r=f(3.4*s), fill=skin, stroke=INK,
                        stroke_width=f(.9*s))
                    + P(f"M{f(cx + d*.9*s - 3.4*s)} {f(cy - 12.6*s)} A{f(3.4*s)} {f(3.4*s)} 0 0 1 "
                        f"{f(cx + d*.9*s + 3.4*s)} {f(cy - 12.6*s)} Z", fill="#3A2A1E", sw=.8*s))
            nose = (P(f"M{f(cx - d*6*s)} {f(cy)} L{f(cx + d*14*s)} {f(cy - 2.4*s)}", stroke=INK, sw=3.4*s)
                    + P(f"M{f(cx - d*6*s)} {f(cy)} L{f(cx + d*14*s)} {f(cy - 2.4*s)}", stroke=board, sw=2*s))
            out.append(nose + body)
        else:                     # lying on the board, paddling
            out.append(E("ellipse", cx=f(cx), cy=f(cy - 1*s), rx=f(14*s), ry=f(2.2*s), fill=board, stroke=INK,
                         stroke_width=f(.9*s))
                       + P(f"M{f(cx - d*9*s)} {f(cy - 3*s)} L{f(cx + d*5*s)} {f(cy - 3.4*s)}", stroke=INK, sw=4.4*s)
                       + P(f"M{f(cx - d*9*s)} {f(cy - 3*s)} L{f(cx + d*5*s)} {f(cy - 3.4*s)}", stroke=vest, sw=3*s)
                       + E("circle", cx=f(cx + d*8*s), cy=f(cy - 5*s), r=f(3*s), fill=skin, stroke=INK,
                           stroke_width=f(.9*s)))
        out.append(P(f"M{f(cx - 16*s)} {f(cy + .6*s)} q{f(8*s)} {f(-2*s)} {f(16*s)} 0 t{f(16*s)} 0",
                     stroke=mix(sea, "#FFFFFF", .6), sw=1.2*s))
    return "".join(out)
