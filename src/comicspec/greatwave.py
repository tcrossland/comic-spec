"""The `greatwave` background: Hokusai's *Under the Wave off Kanagawa* (c. 1831, public domain), redrawn by hand
in flat colour, as a woodblock print is cut: a giant wave rearing from the left with claws of foam along its lip,
a dark face inside its pale back, Fuji small and snow-capped in the trough under the lip, a swell rising on the
right, three long boats of rowers and a cartouche for the title.
It is drawn in the print's own frame, 800 x 538, placed in scene space with its top left at (-90, -37.5), so a
panel 800 x 538 with `camera: [310, 231.5, 1]` shows the whole print. Scene space is ~620 x 460, ground at y=425."""
import math
import random
from html import escape
lazy from collections.abc import Sequence
from typing import Literal

from .art import frames, laid, scan, stepped, traced
from .collage import _seed
from .geometry import Markup, Point, E, P, cubic, f
from .lettering import SERIF
from .shore import flag

PRINT_W, PRINT_H, ORIGIN = 800, 538, (-90, -37.5)
SKY, CLOUD, HAZE = "#E6D7B5", "#F1E8D4", "#6F6D66"
DEEP, MID, PALE, FOAM = "#1F3A6E", "#3F6FA8", "#A8C4DA", "#F3EFE3"
WOOD, DECK, CARTOUCHE = "#E3C2A2", "#C9A27E", "#EFE6CF"
LINE = "#26324A"   # the key block's line: a dark blue-black, softer than the strip's ink

Pts = Sequence[Point]


def _path(pts: Pts, close: bool = True) -> str:
    """A smooth path through points (Catmull-Rom as cubic Béziers)."""
    p = list(pts)
    if close:
        p = [p[-1], *p, p[0], p[1]]
    else:
        p = [p[0], *p, p[-1]]
    out = f"M{f(p[1][0])} {f(p[1][1])}"
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
        c1 = (b[0] + (c[0] - a[0])/6, b[1] + (c[1] - a[1])/6)
        c2 = (c[0] - (d[0] - b[0])/6, c[1] - (d[1] - b[1])/6)
        out += f" C{f(c1[0])} {f(c1[1])} {f(c2[0])} {f(c2[1])} {f(c[0])} {f(c[1])}"
    return out + (" Z" if close else "")


def _along(pts: Pts, n: int) -> list[tuple[Point, Point]]:
    """n points spread evenly along a polyline, each with its unit direction of travel."""
    seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    total, out = sum(seg), []
    for k in range(n):
        d, i = total*(k + .5)/n, 0
        while i < len(seg) - 1 and d > seg[i]:
            d -= seg[i]
            i += 1
        (ax, ay), (bx, by) = pts[i], pts[i + 1]
        t = d/seg[i] if seg[i] else 0
        L = seg[i] or 1
        out.append(((ax + (bx - ax)*t, ay + (by - ay)*t), ((bx - ax)/L, (by - ay)/L)))
    return out


def _finger(c: Point, n: Point, t: Point, L: float, w: float, hook: float) -> str:
    """One tapering finger of foam from its root at c: out along n, then curling over along t, its tip hooking
    back down towards the water like a talon."""
    (cx, cy), (nx, ny), (tx, ty) = c, n, t
    ctrl = ((0, 0), (.75, -.05), (1.05, .55*hook), (.6, .85*hook))   # (out along n, along t), in L
    pts = []
    for i in range(13):
        u = i/12
        a, b = cubic(ctrl, u)
        pts.append((cx + nx*L*a + tx*L*b, cy + ny*L*a + ty*L*b))
    left, right = [], []
    for i, (px, py) in enumerate(pts):
        qx, qy = pts[min(i + 1, len(pts) - 1)]
        rx, ry = pts[max(i - 1, 0)]
        dx, dy = qx - rx, qy - ry
        d = math.hypot(dx, dy) or 1
        k = w*(1 - i/(len(pts) - 1))**.75
        left.append((px - dy/d*k, py + dx/d*k))
        right.append((px + dy/d*k, py - dx/d*k))
    return _path(left + right[::-1])


def _claws(edge: Pts, n: int, size: float, rng: random.Random, side: int = 1, hook: float = 1) -> Markup:
    """Fingers of foam along an edge, on its left as it runs (`side` -1 for its right), each reaching out and
    curling over forward along the edge, with a smaller finger or two branching from it, the way the print's foam
    grasps."""
    out = []
    for (cx, cy), (tx, ty) in _along(edge, n):
        nx, ny = ty*side, -tx*side
        L = size*rng.uniform(.75, 1.2)
        d = _finger((cx, cy), (nx, ny), (tx, ty), L, L*.3, hook)
        for _ in range(rng.choice((1, 2))):   # a smaller finger branching back from halfway out
            r = rng.uniform(.35, .55)
            root = (cx + nx*L*r, cy + ny*L*r)
            bx, by = nx*.8 - tx*.6, ny*.8 - ty*.6
            m = math.hypot(bx, by)
            d += " " + _finger(root, (bx/m, by/m), (tx, ty), L*.5, L*.16, hook)
        out.append(P(d, fill=FOAM, stroke=LINE, sw=.7))
    return "".join(out)


def _bands(pts: Sequence[Pts], fill: str) -> Markup:
    return "".join(P(_path(p), fill=fill, stroke=LINE, sw=.8) for p in pts)


def _dots(rng: random.Random, box: tuple[float, float, float, float], n: int, r: tuple[float, float]) -> Markup:
    x0, y0, x1, y1 = box
    return "".join(E("circle", cx=f(rng.uniform(x0, x1)), cy=f(rng.uniform(y0, y1)), r=f(rng.uniform(*r)), fill=FOAM)
                   for _ in range(n))


def _boat(bow: Point, stern: Point, beam: float, rowers: int, rng: random.Random, crowd_at: float = .7,
          sag: float = 0) -> Markup:
    """A long, slim boat from its bow to its stern, its keel bending `sag` down at the middle as it rides a swell,
    the rowers huddled low towards the stern."""
    (ax, ay), (bx, by) = bow, stern
    L = math.dist(bow, stern)
    tx, ty = (bx - ax)/L, (by - ay)/L
    nx, ny = ty, -tx   # up from the keel
    def at(u: float, v: float) -> Point:
        return ax + tx*u*L + nx*v*beam, ay + ty*u*L + ny*v*beam + sag*math.sin(math.pi*u)
    us = [i/16 for i in range(17)]
    keel = [at(u, -.5*math.sin(math.pi*u)**.5 + .4*(u < .05) - .1) for u in us]
    gunwale = [at(u, .2 + .35*u**3 + .25*(1 - u)**6) for u in reversed(us)]
    hull = keel + gunwale
    deck = [at(u, .05 + .3*u**3) for u in us[1:-1]] + [at(u, .2 + .33*u**3) for u in reversed(us[1:-1])]
    s = [P("M" + " L".join(f"{f(x)} {f(y)}" for x, y in hull) + " Z", fill=WOOD, stroke=LINE, sw=1.1)]
    s.append(P("M" + " L".join(f"{f(x)} {f(y)}" for x, y in deck) + " Z", fill=DECK, stroke=LINE, sw=.7))
    s.append("".join(P(f"M{f(at(u, .08)[0])} {f(at(u, .08)[1])} L{f(at(u + .015, .3)[0])} {f(at(u + .015, .3)[1])}",
                       stroke=LINE, sw=.6) for u in [.15 + .05*i for i in range(15)]))
    for i in range(rowers):
        u = crowd_at + (1 - crowd_at - .06)*i/max(rowers - 1, 1) + rng.uniform(-.01, .01)
        hx, hy = at(u, .55 + rng.uniform(0, .25))
        s.append(E("ellipse", cx=f(hx), cy=f(hy), rx=f(beam*.28), ry=f(beam*.22), fill=FOAM, stroke=LINE,
                   stroke_width=.8)
                 + P(f"M{f(hx - beam*.28)} {f(hy)} A{f(beam*.28)} {f(beam*.22)} 0 0 1 {f(hx + beam*.28)} {f(hy)} Z",
                     fill=DEEP, stroke=LINE, sw=.6))
    return "".join(s)


def _fuji() -> Markup:
    base = 386
    cone = _path([(452, base + 2), (478, 372), (500, 352), (510, 347), (520, 352), (542, 372), (570, base + 2)], close=False)
    snow = [(482, 368), (498, 354), (510, 347), (522, 354), (538, 368), (530, 366), (524, 372), (516, 365),
            (508, 373), (500, 364), (492, 371)]
    return (P(cone + " Z", fill=DEEP, stroke=LINE, sw=1)
            + P("M" + " L".join(f"{f(x)} {f(y)}" for x, y in snow) + " Z", fill=FOAM, stroke=LINE, sw=.8)
            + P(f"M420 {base} Q470 {base - 6} 510 {base - 1} T600 {base}", fill=DEEP, stroke=LINE, sw=.9))


def _print(fuji: bool, boats: bool, rng: random.Random) -> Markup:
    s = [E("rect", x=-300, y=-300, width=1400, height=1200, fill=SKY)]
    s.append(P(_path([(420, 120), (470, 70), (560, 52), (650, 70), (720, 48), (800, 70), (860, 160), (760, 200),
                      (620, 190), (520, 205), (440, 180)]), fill=CLOUD, stroke="none", sw=0))
    # the haze darkening towards the horizon behind the mountain, in bands as a graded block prints it
    for k in range(16):
        s.append(E("rect", x=300, y=f(270 + 7*k), width=600, height=f(130 - 7*k), fill=HAZE, opacity=".07"))
    s.append(_dots(rng, (330, 230, 620, 385), 70, (.8, 2.2)))
    if fuji:
        s.append(_fuji())
    s.append(E("rect", x=300, y=386, width=400, height=20, fill=DEEP))
    # the swell on the right, rising to the edge of the print
    swell = [(420, 404), (520, 398), (620, 360), (690, 300), (760, 236), (810, 206), (900, 210), (900, 600), (430, 600)]
    s.append(P(_path(swell), fill=FOAM, stroke=LINE, sw=1.1))
    s.append(_bands([[(470, 420), (600, 372), (720, 312), (820, 262), (830, 330), (700, 380), (560, 440)],
                     [(560, 470), (700, 420), (830, 370), (840, 430), (700, 470), (600, 500)],
                     [(640, 520), (760, 480), (850, 450), (850, 520), (740, 540)]], DEEP))
    s.append(_bands([[(520, 410), (640, 360), (760, 300), (820, 280), (760, 320), (640, 380)],
                     [(600, 455), (720, 405), (830, 352), (760, 400), (660, 450)]], MID))
    s.append(_claws([(690, 286), (740, 248), (790, 218), (820, 206)], 7, 14, rng))
    if boats:
        s.append(_boat((440, 374), (728, 284), 22, 8, rng, .62, sag=62))
    # the great wave: dark water under a pale crest, a lip of foam curling over and clawing at the air
    body = [(-120, 280), (-20, 220), (60, 160), (140, 104), (220, 66), (290, 48), (350, 50), (405, 72), (445, 110),
            (470, 158), (462, 200), (440, 214), (400, 190), (360, 160), (330, 160), (322, 210), (336, 270),
            (370, 326), (412, 372), (440, 400), (400, 470), (-120, 470)]
    s.append(P(_path(body), fill=DEEP, stroke=LINE, sw=1.3))
    for k in range(7):   # streaks of lighter water down the face, sweeping into the trough
        x = 214 + 17*k
        s.append(P(_path([(x - 8, 126 - 5*k), (x + 22, 112 - 3*k), (x + 46, 146), (x + 50, 226 + 5*k),
                          (x + 80, 300 + 7*k)], close=False), stroke=MID, sw=3.2 - .25*k))
    for k in range(5):   # and down the back, under the crest
        x = 40 + 30*k
        s.append(P(_path([(x, 200 - 22*k), (x + 30, 214 - 18*k), (x + 70, 300 - 10*k), (x + 110, 360)], close=False),
                   stroke=MID, sw=2.6))
    crest = [(-120, 262), (-40, 232), (40, 176), (120, 118), (200, 76), (270, 52), (300, 48), (352, 50), (405, 72),
             (445, 110), (470, 158), (462, 200), (440, 214), (400, 190), (360, 160), (334, 150), (318, 108),
             (276, 78), (214, 94), (140, 136), (66, 188), (-14, 240), (-120, 280)]
    s.append(P(_path(crest), fill=FOAM, stroke=LINE, sw=1.2))
    s.append(_claws([(-60, 258), (-14, 240), (66, 188), (140, 136), (214, 94), (276, 78), (318, 108)], 26, 30, rng,
                    side=-1, hook=1))
    s.append(_claws([(230, 62), (300, 46), (352, 48), (404, 70), (446, 110), (472, 158), (462, 202), (440, 216)],
                    22, 50, rng, side=1, hook=1.25))
    s.append(_claws([(440, 216), (400, 192), (360, 162), (334, 152)], 10, 22, rng, side=1, hook=.8))
    s.append(_dots(rng, (330, 150, 480, 330), 40, (1.2, 3)))
    s.append(_dots(rng, (200, 120, 340, 320), 30, (.8, 2)))
    # the wave's lower left: a band of dark water and the boat diving through it
    s.append(_bands([[(-120, 300), (-20, 250), (60, 236), (120, 280), (170, 340), (200, 400), (60, 420), (-120, 420)]],
                    DEEP))
    s.append(_claws([(-40, 250), (20, 232), (70, 236), (120, 272)], 7, 18, rng))
    s.append(_bands([[(-120, 200), (-60, 180), (0, 186), (40, 210), (-20, 222), (-120, 240)]], DEEP))
    s.append(_claws([(-80, 186), (-20, 180), (30, 196)], 4, 12, rng))
    if boats:
        s.append(_boat((24, 268), (190, 392), 30, 7, rng, .45))
    # the foreground wave, its peak echoing the mountain, the third boat in the trough before it
    front = [(-120, 420), (0, 380), (100, 360), (200, 340), (262, 326), (300, 330), (360, 352), (450, 400), (540, 432),
             (620, 452), (700, 480), (900, 500), (900, 700), (-120, 700)]
    s.append(P(_path(front), fill=FOAM, stroke=LINE, sw=1.2))
    s.append(_bands([[(300, 360), (380, 400), (470, 440), (560, 470), (680, 510), (560, 520), (440, 480), (350, 420)],
                     [(-120, 450), (0, 420), (100, 410), (180, 430), (220, 480), (220, 560), (-120, 560)]], DEEP))
    s.append(_bands([[(330, 400), (420, 440), (520, 480), (420, 470)], [(20, 452), (120, 446), (170, 470), (90, 462)]],
                    MID))
    s.append(_bands([[(-40, 410), (60, 386), (160, 366), (250, 344), (296, 338), (330, 372), (270, 384), (170, 404),
                      (60, 428), (-40, 446)]], DEEP))
    s.append(_bands([[(40, 412), (150, 390), (250, 366), (180, 394), (80, 418)]], MID))
    s.append(_bands([[(170, 452), (280, 446), (400, 486), (500, 540), (380, 540), (290, 490)],
                     [(260, 400), (330, 430), (380, 470), (320, 450)]], DEEP))
    s.append(_bands([[(220, 470), (300, 468), (380, 500), (440, 540), (360, 524), (290, 490)]], MID))
    s.append(_claws([(0, 384), (60, 368), (120, 356), (190, 342), (250, 328), (292, 330)], 12, 17, rng))
    s.append(_claws([(-80, 452), (0, 424), (90, 412), (170, 428), (212, 470)], 10, 18, rng))
    if boats:
        s.append(_boat((326, 406), (652, 498), 26, 8, rng, .7))
    s.append(_dots(rng, (0, 240, 330, 520), 50, (1, 2.4)))
    return "".join(s)


def _cartouche(title: str) -> Markup:
    """The title in a tall pale box at the print's top left, its lines as columns of upright letters, read left
    to right."""
    cols = title.split("\n")
    rows = max(len(c) for c in cols)
    step, cw = 15, 18
    w, h = max(36, 10 + cw*len(cols)), max(124, 12 + step*rows)   # at least as big as the print's own cartouche
    x0, y0 = 40, 36
    s = [E("rect", x=x0, y=y0, width=f(w), height=f(h), fill=CARTOUCHE, stroke=LINE, stroke_width=1.2)]
    for i, col in enumerate(cols):
        for j, ch in enumerate(col):
            if ch != " ":
                s.append(E("text", escape(ch), x=f(x0 + 5 + cw*i + cw/2), y=f(y0 + 6 + step*(j + 1) - 2),
                           text_anchor="middle", font_family=SERIF, font_size=13, font_weight=600,
                           fill=LINE))
    return "".join(s)


SOURCES = ("drawn", "scan", "trace")
Detail = Literal["rough", "low", "medium", "high"]


def greatwave(title: str = "", fuji: bool = True, boats: bool = True, seed: int = 7, source: str = "drawn",
              layers: list[str] | None = None, colours: dict[str, str | None] | None = None,
              detail: Detail | list[Detail] | None = None, step: float | None = None,
              ramp: Literal["sepia", "grisaille", "blueprint", "silhouette"] | None = None,
              inks: int | None = None, wash: float | None = None, cut: float | None = None) -> Markup:
    """Hokusai's great wave in the print's frame (see the module's docstring). `source: drawn`, the default, is the
    hand redraw; `source: scan` is the print itself, the Met's public-domain scan embedded as a data URI (ADR 0001);
    `source: trace` is that scan traced to vector paths, a layer for each of the print's colour blocks with the key
    block's line over them (ADR 0002). `title`, if given, is lettered down a tall cartouche at the top left, over
    the print's own, each line a column; `fuji: false` and `boats: false` leave the redraw's mountain and boats
    off, to put something else there; `seed` varies the redraw's foam. A scan or a trace can't leave them off or
    vary. `layers` names the trace's layers to draw, `colours` gives a layer another colour, and `detail` (`rough`,
    `low`, `medium` or `high`; with none, a spec draws the level its width on the page needs) picks how finely it is
    traced, from about 75 KB of paths to about
    300; only a trace has them. A list of two or more levels as `detail` steps through them, each shown for
    `step` seconds (half a second if not given) and the last one staying: the first is the still, and the page
    holds every level's paths. `ramp` (`sepia`, `grisaille`, `blueprint` or `silhouette`) draws the trace in the
    tones of one colour, each ink by its rank in lightness, with `colours` over it. `inks` prints the trace in
    that many colours, the inks closest in colour becoming one. `wash`, from 0 to 1, lightens every layer but the
    line towards the paper. `cut`, from 0 to 1, draws every outline in straight edges, as shapes cut from paper, and
    leaves the line out."""
    if title is None:
        title = ""
    if isinstance(title, bool) or not isinstance(title, (str, int, float)):
        raise ValueError(f"greatwave: title must be text, not {title!r}")
    fuji, boats = flag("greatwave", "fuji", fuji), flag("greatwave", "boats", boats)
    seed = _seed("greatwave", seed)
    if not isinstance(source, str) or source not in SOURCES:
        raise ValueError(f"greatwave: source must be one of {', '.join(SOURCES)}, not {source!r}")
    if source != "trace":
        own = [k for k, v in (("layers", layers), ("colours", colours), ("detail", detail), ("step", step),
                                 ("ramp", ramp), ("inks", inks), ("wash", wash), ("cut", cut))
               if v is not None]
        if own:
            raise ValueError(f"greatwave: {', '.join(own)} only shape a trace; use source: trace")
    if source != "drawn":
        changed = [k for k, v, d in (("fuji", fuji, True), ("boats", boats, True), ("seed", seed, 7)) if v != d]
        if changed:
            raise ValueError(f"greatwave: {', '.join(changed)} can't change a {source}; use source: drawn")
    if source == "trace":
        order = frames("greatwave", detail)
        if step is not None and len(order) == 1:
            raise ValueError("greatwave: step only times a list of details; give detail two or more levels")
        art = stepped("greatwave", {v: laid("greatwave", traced("great-wave", v), PRINT_W, PRINT_H, layers, colours,
                                                 ramp, inks, wash, cut)
                                    for v in dict.fromkeys(order)}, order, step)
    elif source == "scan":
        art = E("image", href=scan("great-wave.jpg"), x=0, y=0, width=PRINT_W, height=PRINT_H,
                preserveAspectRatio="none")
    else:
        art = _print(fuji, boats, random.Random(seed))
    if title:
        art += _cartouche(str(title))
    return E("g", art, transform=f"translate({f(ORIGIN[0])} {f(ORIGIN[1])})")
