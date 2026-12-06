"""A street of Victorian terraced townhouses, some fronts painted in colour, with a car and a bicycle to park in it:
the `street` background and the `car` and `bicycle` props. The street is drawn after the hilly terraces of a
Bristol suburb, from photographs; the car is a generic estate on a raised, cross-country stance, with no maker's
badge, grille or signature lights. Scene space is ~620 x 460, ground at y=425."""
import math
lazy from collections.abc import Sequence

from .collage import _hex, _number
from .geometry import INK, Markup, E, P, f, mix, poly, shade

GROUND = 425
LEFT, RIGHT = -400, 1020   # wide enough for very wide panels
VIEWS = ("across", "along")
FACINGS = ("right", "left")
WINDOWS = ("whole", "broken")
LOADS = ("none", "bicycle", "clutter")
PARTS = ("whole", "inside", "body")
TAILGATES = ("closed", "open")

# the fronts: Bath stone, then the painted ones the terraces are known for
FRONTS = ("#E6DABF", "#8FA9D6", "#EFC66B", "#E6DABF", "#A7C79A", "#B9A7D8", "#E79C94", "#F1EDE4")
DOORS = ("#2D4A6B", "#7A2E2E", "#2F5A3E", INK, "#5A3A6B")
STONE, SASH, SLATE, POT = "#D9CDB2", "#F7F4EC", "#5B5F68", "#B65A3A"
SKY, NIGHT_SKY, DUSK = "#BCD7EC", "#141B2C", "#1A2236"
LIT, DARK_GLASS, GLASS = "#F2D27A", "#1C2333", "#5F7489"
PAVEMENT, KERB, ROAD = "#B7B1A6", "#9C968C", "#4A4C52"
LAMP = "#F6E7B0"


def _colours(colours: object) -> tuple[str, ...]:
    if colours is None:
        return FRONTS
    if not isinstance(colours, list) or not colours:
        raise ValueError(f"street: colours must be a list of hex colours such as #8FA9D6, or left out, not {colours!r}")
    return tuple(_hex("street", "colours", c) for c in colours)


def _lit(i: int, row: int, k: int) -> bool:
    """Whether a window is lit at night: about one in three, the same every render."""
    return (i*7 + row*5 + k*3) % 9 in (0, 4, 7)


# ---------------- street ----------------
def street(view: str = "across", night: bool = False, colours: list[str] | None = None, lamp_x: float = 470,
           pole_x: float = -60, slope: float = 6) -> Markup:
    """A street of three-storey Victorian terraced townhouses, sash windows in stone surrounds, some fronts painted
    in colour. `view: across` (default) looks across the road at one terrace stepping up the hill, with the
    pavement behind the ground line, a streetlamp at `lamp_x` and a telegraph pole at `pole_x` with its wires;
    `slope` is how far each house steps up from its neighbour on the right. `view: along` looks down the
    street, a terrace on either side running to the far end. `night: true` darkens the sky and the fronts, lights
    some windows and the streetlamps, and puts the city's lights at the far end. `colours` are the fronts' colours
    in turn, repeating."""
    if not isinstance(view, str) or view not in VIEWS:
        raise ValueError(f"street: view must be one of {', '.join(VIEWS)}, not {view!r}")
    if not isinstance(night, bool):
        raise ValueError(f"street: night must be true or false, not {night!r}")
    fronts = _colours(colours)
    lamp_x = _number("street", "lamp_x", lamp_x, -10000, 10000)
    pole_x = _number("street", "pole_x", pole_x, -10000, 10000)
    slope = _number("street", "slope", slope, -20, 20)
    if night:
        fronts = tuple(mix(c, DUSK, .62) for c in fronts)
    return _across(fronts, night, lamp_x, pole_x, slope) if view == "across" else _along(fronts, night)


def _house(x: float, base: float, w: float, top: float, front: str, door: str, i: int, night: bool) -> Markup:
    """One house front from x to x + w, its ground at `base` and its cornice at `top`: a roof and a chimney stack
    behind the parapet, three floors of sash windows in stone surrounds, a door with a fanlight up two steps, and
    a canted bay on the ground floor."""
    s = []
    storey = (base - 12 - top)/3
    stone = mix(STONE, DUSK, .62) if night else STONE
    slate = mix(SLATE, DUSK, .5) if night else SLATE
    # the roof behind the parapet, and a chimney stack on the party wall to the left
    s.append(P(f"M{f(x)} {f(top)} L{f(x + 10)} {f(top - 30)} H{f(x + w - 10)} L{f(x + w)} {f(top)}Z", fill=slate,
               sw=1.8))
    s.append(E("rect", x=f(x - 12), y=f(top - 58), width=24, height=58, fill=shade(front, .9), stroke=INK,
               stroke_width=1.8)
             + "".join(E("rect", x=f(x - 10 + 8*k), y=f(top - 70), width=5, height=12, fill=POT, stroke=INK,
                         stroke_width=1.2) for k in range(3)))
    # the front, its plinth and its cornice
    s.append(E("rect", x=f(x), y=f(top), width=f(w), height=f(base - top), fill=front, stroke=INK, stroke_width=2))
    s.append(E("rect", x=f(x), y=f(base - 12), width=f(w), height=12, fill=stone, stroke=INK, stroke_width=1.6))
    s.append(E("rect", x=f(x - 3), y=f(top - 6), width=f(w + 6), height=10, fill=stone, stroke=INK, stroke_width=1.8))
    # the upper floors: two sashes each, in stone surrounds with sills
    ww, wh = w*.24, storey*.62
    for row in (1, 2):
        y0 = top + (row - 1)*storey + storey*.2
        for k, u in enumerate((.3, .7)):
            cx = x + w*u
            glass = (LIT if _lit(i, row, k) else DARK_GLASS) if night else GLASS
            s.append(E("rect", x=f(cx - ww/2 - 4), y=f(y0 - 5), width=f(ww + 8), height=f(wh + 9), fill=stone,
                       stroke=INK, stroke_width=1.4)
                     + E("rect", x=f(cx - ww/2), y=f(y0), width=f(ww), height=f(wh), fill=glass, stroke=INK,
                         stroke_width=1.4)
                     + P(f"M{f(cx - ww/2)} {f(y0 + wh/2)} h{f(ww)} M{f(cx)} {f(y0)} v{f(wh)}", stroke=SASH, sw=2.2))
    # the ground floor: a door up two steps on the left, a canted bay on the right
    gy = top + 2*storey
    dx, dw, dh = x + w*.12, w*.26, storey*.82
    dy = base - 12 - dh
    fan = LIT if night and i % 2 == 0 else (DARK_GLASS if night else GLASS)
    s.append(E("rect", x=f(dx - 4), y=f(dy - 18), width=f(dw + 8), height=f(dh + 18), fill=stone, stroke=INK,
               stroke_width=1.4)
             + P(f"M{f(dx)} {f(dy)} A{f(dw/2)} {f(dw/2)} 0 0 1 {f(dx + dw)} {f(dy)}Z", fill=fan, sw=1.4)
             + E("rect", x=f(dx), y=f(dy), width=f(dw), height=f(dh), fill=door, stroke=INK, stroke_width=1.6)
             + P(f"M{f(dx + dw*.25)} {f(dy + dh*.12)} v{f(dh*.3)} M{f(dx + dw*.75)} {f(dy + dh*.12)} v{f(dh*.3)} "
                 f"M{f(dx + dw*.25)} {f(dy + dh*.55)} v{f(dh*.3)} M{f(dx + dw*.75)} {f(dy + dh*.55)} v{f(dh*.3)}",
                 stroke=shade(door, .7), sw=1.6)
             + E("circle", cx=f(dx + dw*.82), cy=f(dy + dh*.52), r=1.8, fill="#C9A44A"))
    bx, bw = x + w*.48, w*.44
    by, bh = gy + storey*.18, base - 12 - gy - storey*.18
    glass = (LIT if _lit(i, 0, 0) else DARK_GLASS) if night else GLASS
    s.append(E("rect", x=f(bx - 5), y=f(by - 8), width=f(bw + 10), height=f(bh + 8), fill=stone, stroke=INK,
               stroke_width=1.6)
             + "".join(E("rect", x=f(bx + bw*a), y=f(by), width=f(bw*b), height=f(bh - 6), fill=glass, stroke=INK,
                         stroke_width=1.4) for a, b in ((0, .2), (.26, .48), (.8, .2)))
             + P(f"M{f(bx)} {f(by + bh*.45)} H{f(bx + bw)}", stroke=SASH, sw=2))
    return "".join(s)


def _across(fronts: tuple[str, ...], night: bool, lamp_x: float, pole_x: float, slope: float) -> Markup:
    s = [E("rect", x=LEFT, y=-400, width=RIGHT - LEFT, height=GROUND + 400, fill=NIGHT_SKY if night else SKY)]
    w, base, top = 124, 376, 70
    n = math.ceil((RIGHT - LEFT)/w)
    for i in range(n):
        x = LEFT + i*w
        lift = (n - 1 - i - n//2)*slope   # stepping up the hill to the left, level at the middle of the scene
        s.append(_house(x, base, w, top - lift, fronts[i % len(fronts)], DOORS[i % len(DOORS)], i, night))
    # the pavement, its kerb and the road
    pave, road = (mix(PAVEMENT, DUSK, .6), mix(ROAD, DUSK, .5)) if night else (PAVEMENT, ROAD)
    s.append(E("rect", x=LEFT, y=base, width=RIGHT - LEFT, height=GROUND - 6 - base, fill=pave, stroke=INK,
               stroke_width=1.8)
             + "".join(P(f"M{x} {base} l-10 {GROUND - 6 - base}", stroke=shade(pave, .85), sw=1.2)
                       for x in range(LEFT, RIGHT, 52))
             + E("rect", x=LEFT, y=GROUND - 6, width=RIGHT - LEFT, height=6, fill=shade(pave, .85), stroke=INK,
                 stroke_width=1.6)
             + E("rect", x=LEFT, y=GROUND, width=RIGHT - LEFT, height=600, fill=road)
             + P(f"M{LEFT} {GROUND} H{RIGHT}", sw=2))
    s.append(_pole(pole_x, base, night) + _lamp(lamp_x, night))
    return "".join(s)


def _pole(x: float, base: float, night: bool) -> Markup:
    """A wooden telegraph pole on the pavement, its wires sagging away to either side."""
    wood = mix("#6B4A32", DUSK, .5) if night else "#6B4A32"
    wires = "".join(P(f"M{LEFT} {f(y - 20)} Q{f((LEFT + x)/2)} {f(y + 18)} {f(x)} {f(y)} "
                      f"Q{f((x + RIGHT)/2)} {f(y + 22)} {RIGHT} {f(y - 30)}", stroke=INK, sw=1, opacity=".7")
                    for y in (30, 40))
    return (wires + E("rect", x=f(x - 5), y=18, width=10, height=f(base + 30 - 18), fill=wood, stroke=INK,
                      stroke_width=1.8)
            + E("rect", x=f(x - 26), y=26, width=52, height=6, fill=wood, stroke=INK, stroke_width=1.6))


def _lamp(x: float, night: bool, y: float = GROUND, k: float = 1) -> Markup:
    """A streetlamp standing at (x, y), k its scale: a column, an arm and a lantern, lit at night with a pool of
    light below it."""
    top = y - 270*k
    glow = (P(f"M{f(x + 26*k)} {f(top + 14*k)} L{f(x - 70*k)} {f(y)} L{f(x + 122*k)} {f(y)}Z", fill=LAMP,
              stroke="none", sw=0, opacity=".12")
            + E("ellipse", cx=f(x + 26*k), cy=f(y), rx=f(110*k), ry=f(12*k), fill=LAMP, opacity=".25")) if night else ""
    return (glow + E("rect", x=f(x - 4*k), y=f(top), width=f(8*k), height=f(270*k), fill="#3A3E48", stroke=INK,
                     stroke_width=1.6)
            + P(f"M{f(x)} {f(top + 4*k)} q6 -12 26 -8", stroke=INK, sw=4*k)
            + E("rect", x=f(x + 14*k), y=f(top + 4*k), width=f(24*k), height=f(10*k), rx=f(3*k),
                fill=LAMP if night else "#DCDDD8", stroke=INK, stroke_width=1.6))


def _along(fronts: tuple[str, ...], night: bool) -> Markup:
    """The street seen down its length: a terrace on either side running towards a vanishing point, the road
    between them, and the far end open on the city."""
    vx, vy = 310, 236
    s = [E("rect", x=LEFT, y=-400, width=RIGHT - LEFT, height=900, fill=NIGHT_SKY if night else SKY)]
    if night:   # the city's lights down the hill at the far end
        s.append(E("ellipse", cx=vx, cy=vy + 4, rx=150, ry=22, fill=LIT, opacity=".18")
                 + "".join(E("circle", cx=f(vx + dx), cy=f(vy + dy), r=1.4, fill=LIT if (dx + dy) % 3 else "#F6F1E0")
                           for dx, dy in ((-90, 6), (-70, 10), (-52, 4), (-40, 12), (-22, 7), (-8, 14), (6, 5),
                                          (18, 11), (32, 8), (46, 13), (60, 6), (78, 10), (94, 7), (-60, 16),
                                          (40, 17), (-30, 18), (12, 19))))
    else:
        s.append(P(f"M{vx - 160} {vy + 8} Q{vx - 60} {vy - 16} {vx} {vy - 4} T{vx + 160} {vy + 6} V{vy + 20} "
                   f"H{vx - 160}Z", fill="#9DB4A2", stroke="none", sw=0))

    def at(x0: float, y0: float, t: float) -> tuple[float, float]:   # a point on a plane running to (vx, vy)
        return vx + (x0 - vx)*(1 - t), vy + (y0 - vy)*(1 - t)

    depth = [1 - 1/(1 + n*.42) for n in range(16)]
    pave, road = (mix(PAVEMENT, DUSK, .6), mix(ROAD, DUSK, .5)) if night else (PAVEMENT, ROAD)
    near = 520
    s.append(P(f"M{-260} {near} L{vx} {vy} L{880} {near}Z", fill=road, stroke="none", sw=0))
    for side, front_x, kerb_x in ((-1, -560, -260), (1, 1180, 880)):
        s.append(P(f"M{front_x} {near} L{vx} {vy} L{kerb_x} {near}Z", fill=pave, sw=1.6))
        s.append(P(f"M{kerb_x} {near} L{vx} {vy}", stroke=INK, sw=2.4))
        top, base = -180, near
        for n in range(15):
            t0, t1 = depth[n], depth[n + 1]
            front = fronts[n % len(fronts)] if side < 0 else fronts[(n + 3) % len(fronts)]
            quad = [at(front_x, base, t0), at(front_x, top, t0), at(front_x, top, t1), at(front_x, base, t1)]
            s.append(P(poly(quad), fill=shade(front, .92) if side > 0 else front, sw=1.4))
            for row, (v0, v1) in enumerate(((.1, .26), (.38, .54), (.66, .86))):
                for k, (u0, u1) in enumerate(((.18, .4), (.58, .8))):
                    def pt(u: float, v: float) -> tuple[float, float]:
                        return at(front_x, top + (base - top)*v, t0 + (t1 - t0)*u)
                    lit = night and _lit(n, row, k)
                    win = [pt(u0, v0), pt(u0, v1), pt(u1, v1), pt(u1, v0)]
                    s.append(P(poly(win), fill=LIT if lit else (DARK_GLASS if night else GLASS),
                               sw=1 if n < 6 else .6))
            if n % 3 == 1 and night:
                lx, ly = at(kerb_x - side*10, near, t0)
                s.append(_lamp(lx, True, ly, (1 - t0)*1.3))
    return "".join(s)


# ---------------- bicycle ----------------
def _bike(color: str) -> Markup:
    """A bicycle facing right, its wheels on y = 0 and centred on x = 0, 180 long."""
    r, rear, front = 44, (-68, -44), (68, -44)
    bb, seat, head_t, head_b = (-6, -40), (-28, -126), (52, -128), (58, -106)
    wheels = "".join(E("circle", cx=cx, cy=cy, r=r, fill="none", stroke=INK, stroke_width=5)
                     + E("circle", cx=cx, cy=cy, r=r - 5, fill="none", stroke="#9AA0A8", stroke_width=1.6)
                     + P(" ".join(f"M{cx} {cy} l{f((r - 5)*math.cos(a*math.pi/8))} {f((r - 5)*math.sin(a*math.pi/8))}"
                                  for a in range(16)), stroke="#9AA0A8", sw=.7)
                     + E("circle", cx=cx, cy=cy, r=3, fill="#9AA0A8", stroke=INK, stroke_width=1)
                     for cx, cy in (rear, front))
    tube = (f"M{rear[0]} {rear[1]} L{bb[0]} {bb[1]} L{seat[0]} {seat[1]} Z M{bb[0]} {bb[1]} L{head_b[0]} {head_b[1]} "
            f"L{head_t[0]} {head_t[1]} L{seat[0]} {seat[1]} M{head_b[0]} {head_b[1]} L{front[0]} {front[1]}")
    frame = P(tube, stroke=INK, sw=6) + P(tube, stroke=color, sw=3.6)
    parts = (P(f"M{seat[0]} {seat[1]} L{seat[0] - 4} {seat[1] - 14}", sw=3)
             + P(f"M{seat[0] - 18} {seat[1] - 16} h26 q4 0 2 4 h-26z", fill=INK, sw=1.6)   # the saddle
             + P(f"M{head_t[0]} {head_t[1]} l-2 -16 h-12", sw=6)                       # stem and bars, outlined
             + P(f"M{head_t[0]} {head_t[1]} l-2 -16 h-12", stroke=color, sw=3.6)       # in the frame's colour
             + P(f"M{head_t[0] - 14} {head_t[1] - 16} h-8", sw=5.4)                    # a grip
             + E("circle", cx=bb[0], cy=bb[1], r=11, fill="none", stroke=INK, stroke_width=2.4)
             + P(f"M{bb[0]} {bb[1]} l10 16 M{bb[0] + 4} {bb[1] + 16} h12", sw=3))     # a crank and its pedal
    return wheels + frame + parts


# the car and the bicycle are drawn at a size that reads beside a figure at s 1 when scaled by this
SIZE = 1.0


def _placed(inner: Markup, x: float, y: float, d: int, k: float = 1) -> Markup:
    return f'<g transform="translate({f(x)} {f(y)}) scale({f(d*k)} {f(k)})">{inner}</g>'


def _facing(name: str, facing: object) -> int:
    if not isinstance(facing, str) or facing not in FACINGS:
        raise ValueError(f"{name}: facing must be right or left, not {facing!r}")
    return 1 if facing == "right" else -1


def bicycle(x: float = 310, y: float = GROUND, facing: str = "right", color: str = "#2F7DBE") -> Markup:
    """A bicycle standing side on, its wheels on the ground at `y`, centred on x, its front the way it faces."""
    x, y = _number("bicycle", "x", x, -10000, 10000), _number("bicycle", "y", y, -10000, 10000)
    return _placed(_bike(_hex("bicycle", "color", color)), x, y, _facing("bicycle", facing), SIZE)


# ---------------- car ----------------
# the car facing right, its ground at y = 0 and its middle at x = 0, 560 long
WHEELS = (-185, 175)
R_WHEEL = 46
FRONT_WIN = [(140, -142), (64, -188), (16, -188), (16, -142)]
REAR_WIN = [(4, -142), (4, -188), (-122, -188), (-122, -142)]
BACK_WIN = [(-136, -142), (-136, -188), (-228, -186), (-248, -146)]
BLANKET_END = -128   # a blanket over a bicycle stops behind the pillar between the back and rear windows
CLADDING = "#2B2B2E"
SILL, R_ARCH = -30, 56   # the body's lower edge, about a quarter of a metre up, and the wheel arches' radius


def _half(r: float) -> float:
    """Half the width of a circle of radius r about a wheel's hub where it crosses the sill."""
    return math.sqrt(r**2 - (R_WHEEL + SILL)**2)


ARCH_HALF = _half(R_ARCH)
GROUND_REL = 0   # the ground in the car's own coordinates


def _silhouette() -> str:
    """The body's side as one closed path: nose, bonnet, windscreen, roof, tailgate, and the sill broken by both
    wheel arches."""
    front_arch, rear_arch = WHEELS[1], WHEELS[0]
    a = ARCH_HALF
    return (f"M276 {SILL} L286 -70 L284 -96 L278 -124 L152 -142 L66 -196 L-230 -198 L-262 -190 L-280 -146 L-284 -108 "
            f"L-286 -70 L-276 {SILL} L{f(rear_arch - a)} {SILL} A{R_ARCH} {R_ARCH} 0 1 1 {f(rear_arch + a)} {SILL} "
            f"L{f(front_arch - a)} {SILL} A{R_ARCH} {R_ARCH} 0 1 1 {f(front_arch + a)} {SILL} Z")


def _clutter() -> Markup:
    """A car packed full: two open cardboard boxes of books in the boot, and a digital keyboard leaning across the
    back seat over its folded X-stand."""
    card, ink2 = "#C49A6C", shade("#C49A6C", .7)
    spines = ("#B5473A", "#3E6A8A", "#E2C15A", "#4F7A4A", "#6B4A7A")
    s = ""
    for x0, x1, top in ((-240, -180, -170), (-174, -114, -164)):   # each box, books standing up out of it
        books = "".join(E("rect", x=f(x0 + 5 + 11*i), y=top - 14 + 3*(i % 2), width=9, height=18,
                          fill=spines[(i + x0) % len(spines)], stroke=INK, stroke_width=1.2)
                        for i in range(int((x1 - x0 - 8)//11)))
        s += (books + P(f"M{x0} {top} H{x1} V-60 H{x0}Z", fill=card, sw=1.6)
              + P(f"M{x0} {top} l-10 -10 M{x1} {top} l10 -10", stroke=ink2, sw=3)
              + P(f"M{(x0 + x1)/2} {top + 4} V-60", stroke=ink2, sw=1.2))
    stand = P("M-50 -138 L-20 -186 M-20 -138 L-50 -186", stroke="#8A8F96", sw=4)
    body = [(-114, -146), (-6, -188), (-2, -177), (-110, -135)]
    keys = [(-108, -144), (-12, -181), (-10, -177), (-106, -140)]
    ticks = " ".join(f"M{f(-104 + 9.6*i*.94)} {f(-142 - 9.6*i*.36)} l-2 -4" for i in range(10))
    return (s + stand + P(poly(body), fill="#26272B", sw=1.6) + P(poly(keys), fill="#F2F0EA", sw=0, stroke="none")
            + P(ticks, stroke="#26272B", sw=2))


def _interior(load: str, blanket: bool, bike_color: str) -> Markup:
    """What is seen through the windows: a dark cabin, the front seat's headrest, the rear seats folded, and the
    load in the back, under a blanket if there is one."""
    cabin = P("M150 -140 L66 -192 L-230 -194 L-258 -146 Z", fill="#23272D", stroke="none", sw=0)
    seats = (E("rect", x=30, y=-182, width=22, height=18, rx=6, fill="#4A4F58", stroke=INK, stroke_width=1.4)
             + P("M34 -164 L28 -140 H70 L60 -164Z", fill="#4A4F58", sw=1.4))
    s = cabin + seats
    if load == "bicycle":
        s += _placed(_bike(bike_color), -128, -50, 1, .9)   # upright, its front wheel turned in to fit
    if blanket:
        plaid = "#7A4A6A"
        if load == "bicycle":   # draped over the bicycle's back half: the handlebars show past the pillar
            s += (P(f"M-246 -146 Q-236 -180 -200 -178 Q-176 -196 -150 -182 Q-134 -190 {BLANKET_END} -146Z",
                    fill=plaid, sw=1.8)
                  + P("M-226 -170 L-214 -150 M-190 -180 L-176 -150 M-150 -182 L-142 -150",
                      stroke=shade(plaid, .75), sw=1.4))
        else:   # left lying over the folded seats
            s += (P("M-246 -146 Q-200 -156 -150 -150 Q-110 -158 -60 -146Z", fill=plaid, sw=1.8)
                  + P("M-210 -152 L-206 -146 M-160 -151 L-156 -146 M-110 -154 L-106 -146", stroke=shade(plaid, .75),
                      sw=1.2))
    if load == "clutter":
        s += _clutter()
    return s


def _broken(win: Sequence[tuple[float, float]]) -> Markup:
    """A side window smashed: jagged glass left round its frame, cracks running from the hole, and shards on the
    ground below it."""
    (x1, yb), _, (x0, yt), _ = win
    cx, cy = (x0 + x1)/2, (yt + yb)/2
    hole = [(x0 + 10, yt + 8), (cx - 14, yt + 4), (cx + 6, yt + 12), (x1 - 8, yt + 6), (x1 - 14, cy),
            (x1 - 6, yb - 8), (cx + 10, yb - 4), (cx - 12, yb - 10), (x0 + 6, yb - 6), (x0 + 14, cy)]
    rim = f"M{x0} {yt} H{x1} V{yb} H{x0}Z " + poly(hole)
    cracks = " ".join(f"M{f(px)} {f(py)} L{f(px + (px - cx)*.4)} {f(py + (py - cy)*.4)}" for px, py in hole[::2])
    shards = "".join(P(f"M{f(cx + dx)} {f(GROUND_REL + dy)} l6 -5 l4 6z", fill="#CFE0EA", sw=1)
                     for dx, dy in ((-60, 0), (-40, -2), (-18, 1), (4, -1), (26, 0), (48, -2), (-30, 3), (16, 3)))
    return (P(rim, fill="#CFE0EA", sw=1.4, fill_rule="evenodd", opacity=".75")
            + P(cracks, stroke="#F4F8FA", sw=1.2) + shards)



def _tailgate(color: str) -> Markup:
    """The tailgate swung open, seen edge on: a slab hinged at the back of the roof, tilted up behind the car on a
    gas strut, and the dark opening it leaves at the back of the body."""
    hx, hy, length, rise, thick = -234, -200, 136, math.radians(22), 14
    ux, uy = -math.cos(rise), -math.sin(rise)
    nx, ny = uy, -ux   # across the slab, towards its underside
    ex, ey = hx + length*ux, hy + length*uy
    slab = [(hx, hy), (ex, ey), (ex + thick*nx, ey + thick*ny), (hx + thick*nx, hy + thick*ny)]
    glass = [(hx + 18*ux + 3*nx, hy + 18*uy + 3*ny), (hx + 80*ux + 3*nx, hy + 80*uy + 3*ny),
             (hx + 80*ux + 9*nx, hy + 80*uy + 9*ny), (hx + 18*ux + 9*nx, hy + 18*uy + 9*ny)]
    opening = P("M-262 -186 L-278 -146 L-282 -108 L-284 -72 L-270 -72 L-268 -108 L-264 -146 L-250 -186Z",
                fill="#141619", sw=1.4)
    strut = P(f"M-266 -132 L{f(hx + 70*ux + thick*nx)} {f(hy + 70*uy + thick*ny)}", stroke="#6E737A", sw=2.4)
    return (opening + strut + P(poly(slab), fill=color, sw=2.2) + P(poly(glass), fill="#3A4048", sw=1.2)
            + P(f"M{f(ex + 2*nx)} {f(ey + 2*ny)} l{f(10*nx)} {f(10*ny)}", stroke="#8A2A22", sw=4))


def _body(color: str, window: str, lights: bool | str, tailgate: str = "closed") -> Markup:
    """The car's body with its windows cut out of it, glass over them, the cladding, door lines, mirror, lights,
    roof rails and wheels, and the tailgate if it is open."""
    wins = (FRONT_WIN, REAR_WIN, BACK_WIN)
    holes = " ".join(poly(w) for w in wins)
    body = P(_silhouette() + " " + holes, fill=color, sw=2.4, fill_rule="evenodd")
    glass = "".join(P(poly(w), fill="#BFD6E6", stroke="none", sw=0, opacity=".22")
                    for w in wins if not (window == "broken" and w is REAR_WIN))
    glint = P("M100 -176 l-18 22 M-40 -184 l-20 26", stroke="#F4F8FA", sw=2.4, opacity=".7")
    pillars = "".join(P(poly(w), sw=2) for w in wins)
    a, w0, w1 = ARCH_HALF, WHEELS[0], WHEELS[1]
    sill = "".join(P(f"M{f(x0)} {SILL} H{f(x1)} V{SILL - 20} H{f(x0)}Z", fill=CLADDING, sw=1.8)
                   for x0, x1 in ((-276, w0 - a), (w0 + a, w1 - a), (w1 + a, 276)))
    arches = "".join(P(f"M{f(cx - _half(R_ARCH + 4))} {SILL} A{R_ARCH + 4} {R_ARCH + 4} 0 1 1 "
                       f"{f(cx + _half(R_ARCH + 4))} {SILL}", stroke=CLADDING, sw=10)
                     + P(f"M{f(cx - _half(R_ARCH + 9))} {SILL} A{R_ARCH + 9} {R_ARCH + 9} 0 1 1 "
                         f"{f(cx + _half(R_ARCH + 9))} {SILL}", sw=1.4)
                     for cx in WHEELS)
    bumpers = (P("M266 -34 L284 -38 L286 -70 L270 -68Z", fill=CLADDING, sw=1.6)
               + P("M-268 -34 L-284 -38 L-286 -74 L-270 -72Z", fill=CLADDING, sw=1.6))
    doors = P(f"M152 -142 L150 {f(R_WHEEL*-1 - R_ARCH - 8)} M10 -188 L10 {SILL - 20} M-130 -188 L-130 {SILL - 20}", sw=1.6)
    handles = "".join(E("rect", x=x, y=-128, width=18, height=4, rx=2, fill=shade(color, .7)) for x in (110, -30))
    rails = P("M-236 -206 H40", sw=4) + P("M-226 -206 v8 M30 -206 v10", sw=2.4)
    mirror = P("M136 -150 l14 -4 l4 14 l-12 4z", fill=color, sw=1.6)
    head_on = lights is True   # `tail` flashes the tail lights alone, as a car does when it is locked
    head = P("M262 -120 L280 -114 L282 -104 L262 -108Z", fill=LAMP if head_on else "#DCDDD8", sw=1.4)
    tail = P("M-276 -150 L-282 -146 L-284 -126 L-276 -126Z", fill="#E2402E" if lights else "#8A2A22", sw=1.4)
    beam = (P("M282 -110 L520 -150 L520 -40Z", fill=LAMP, stroke="none", sw=0, opacity=".18") if head_on else "")
    wells = "".join(P(f"M{f(cx - ARCH_HALF)} {SILL} A{R_ARCH} {R_ARCH} 0 1 1 {f(cx + ARCH_HALF)} {SILL}Z", fill="#141619",
                      stroke="none", sw=0)
                    for cx in WHEELS)
    wheels = wells + "".join(E("circle", cx=cx, cy=-R_WHEEL, r=R_WHEEL, fill="#22252A", stroke=INK, stroke_width=2.2)
                     + E("circle", cx=cx, cy=-R_WHEEL, r=28, fill="#A9AEB5", stroke=INK, stroke_width=1.8)
                     + P(" ".join(f"M{cx} {-R_WHEEL} l{f(26*math.cos(a*math.pi/2.5))} {f(26*math.sin(a*math.pi/2.5))}"
                                  for a in range(5)), stroke="#6E737A", sw=4)
                     + E("circle", cx=cx, cy=-R_WHEEL, r=6, fill="#6E737A", stroke=INK, stroke_width=1.2)
                     for cx in WHEELS)
    broken = _broken(REAR_WIN) if window == "broken" else ""
    gate = _tailgate(color) if tailgate == "open" else ""
    return (beam + wheels + body + glass + glint + pillars + sill + arches + bumpers + doors + handles + rails + mirror
            + head + tail + broken + gate)


def car(x: float = 310, y: float = GROUND, facing: str = "right", color: str = "#A7ACB2", window: str = "whole",
        load: str = "none", blanket: bool = False, lights: bool | str = False, part: str = "whole", s: float = 1,
        bike: str = "#2F7DBE", tailgate: str = "closed") -> Markup:
    """An estate car seen side on, on a raised cross-country stance with roof rails and black cladding over its
    wheel arches, centred on x with its wheels on the ground at `y`, its front the way it faces, `s` its scale.
    `window: broken` smashes the rear door's window, shards on the ground below it. `load: bicycle` puts a bicycle
    (of colour `bike`) in the back, seen through the rear windows, and `load: clutter` boxes of books and a
    keyboard; `blanket` covers a bicycle, or lies over the folded seats otherwise. `lights: true` lights the head and tail lights, `lights: tail` the tail lights alone. `tailgate: open` swings the tailgate up
    behind the roof. `part: inside` draws only what is seen
    through the windows and `part: body` only the body, so a figure put between them, in a panel's `under` and
    `over`, sits in the car."""
    x, y = _number("car", "x", x, -10000, 10000), _number("car", "y", y, -10000, 10000)
    k = _number("car", "s", s, .05, 10)
    d = _facing("car", facing)
    color, bike = _hex("car", "color", color), _hex("car", "bike", bike)
    for key, v, allowed in (("window", window, WINDOWS), ("load", load, LOADS), ("part", part, PARTS),
                                ("tailgate", tailgate, TAILGATES)):
        if not isinstance(v, str) or v not in allowed:
            raise ValueError(f"car: {key} must be one of {', '.join(allowed)}, not {v!r}")
    if not isinstance(blanket, bool):
        raise ValueError(f"car: blanket must be true or false, not {blanket!r}")
    if not (isinstance(lights, bool) or lights == "tail"):
        raise ValueError(f"car: lights must be true, false or tail, not {lights!r}")
    inside = _interior(load, blanket, bike) if part != "body" else ""
    body = _body(color, window, lights, tailgate) if part != "inside" else ""
    return _placed(inside + body, x, y, d, k*SIZE)
