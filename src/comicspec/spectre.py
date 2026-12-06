"""A haunted machine room, after Kuniyoshi's triptych of Takiyasha the witch and the skeleton spectre (c. 1844,
public domain): the `ruin` background, a dark hall of dead server racks under torn blinds, wide enough for three
panels side by side; the `skeleton` prop, a giant skeleton leaning in from the right with one hand up on the
blind; and the `scroll` prop, a fanfold printout unrolling to the floor. Scene space is ~620 x 460, ground at
y=425; the hall is drawn from x = -260 to 900."""
import math
import random
lazy from collections.abc import Callable

from .collage import _hex, _number
from .geometry import INK, Markup, Point, E, P, f, poly, shade
from .kitchen import _bool

GROUND = 425
LEFT, RIGHT, TOP = -260, 900, -120
WALL, FLOOR, BLIND, RACK = "#4A6078", "#6E6A62", "#C9B48A", "#1E222C"
DEAD, FAULT = "#4A4A55", "#D8262B"   # a rack's dead lights, and the one still lit: a red `noir` keeps
BONE, SOCKET, STRAP, BADGE = "#E9E2CF", "#1E1A16", "#3A7BD5", "#F4F2EA"
PAPER, BAR, TYPE = "#F4F2EA", "#CFE6CF", "#3A3F47"   # green-bar listing paper and its print


# ---------------- ruin ----------------
def _rack(x: float, w: float, h: float, lean: float, seed: int) -> Markup:
    """A server rack standing on the floor at x, leaning `lean` degrees: rows of blanked slots, a light on each,
    all dead but one."""
    rnd = random.Random(seed)
    rows = int(h//18)
    lit = rnd.randrange(rows)
    out = E("rect", x=f(-w/2), y=f(-h), width=f(w), height=f(h), fill=RACK, stroke=INK, stroke_width=1.6)
    for i in range(rows):
        y = -h + 8 + i*18
        out += E("rect", x=f(-w/2 + 5), y=f(y), width=f(w - 10), height=11, fill=shade(RACK, 1.5), stroke="none")
        out += E("circle", cx=f(w/2 - 10), cy=f(y + 5.5), r=1.8, fill=FAULT if i == lit else DEAD)
    return E("g", out, transform=f"translate({f(x)} {GROUND}) rotate({f(lean)})")


def _blinds(colour: str) -> Markup:
    """Bamboo blinds hanging from the ceiling in strips, torn to ragged ends: long at the left, ripped short
    where the spectre has come through, at the right."""
    rnd = random.Random(1844)
    out = ""
    x: float = 150
    while x < RIGHT:
        w = rnd.uniform(34, 52)
        torn = 470 < x + w/2 < 690
        end = rnd.uniform(40, 78) if torn else rnd.uniform(118, 168)
        skew = rnd.uniform(-5, 5)
        pts: list[Point] = [(x, TOP), (x + w - 3, TOP), (x + w - 3 + skew, end - rnd.uniform(0, 14)),
                            (x + w*.62 + skew, end + rnd.uniform(2, 12)), (x + w*.3 + skew, end - rnd.uniform(0, 10)),
                            (x + skew, end + rnd.uniform(0, 8))]
        slats = "".join(f"M{f(x + 2)} {f(y)}H{f(x + w - 5)}" for y in range(TOP + 6, int(end) - 8, 7))
        out += E("path", d=poly(pts), fill=colour, stroke=INK, stroke_width=1.4, stroke_linejoin="round")
        out += E("path", d=slats, fill="none", stroke=shade(colour, .7), stroke_width=1)
        x += w
    return out


def ruin(wall: str = WALL, floor: str = FLOOR, blind: str = BLIND, racks: bool = True, blinds: bool = True) -> Markup:
    """A ruined machine room at night: a dark wall, a plank floor, dead server racks leaning where they were left
    (`racks`) and torn bamboo blinds hanging from the ceiling (`blinds`), ripped short on the right. It is drawn
    wide, from x = -260 to 900, so three panels side by side can frame one hall."""
    wall, floor, blind = _hex("ruin", "wall", wall), _hex("ruin", "floor", floor), _hex("ruin", "blind", blind)
    racks, blinds = _bool("ruin", "racks", racks), _bool("ruin", "blinds", blinds)
    edge = GROUND - 28
    out = E("rect", x=LEFT, y=TOP, width=RIGHT - LEFT, height=edge - TOP, fill=wall)
    out += E("rect", x=LEFT, y=edge, width=RIGHT - LEFT, height=700 - edge, fill=floor)
    planks = "".join(f"M{f(310 + (x - 310)*.72)} {edge}L{f(310 + (x - 310)*1.5)} 600" for x in range(LEFT, RIGHT, 56))
    out += E("path", d=planks + f"M{LEFT} {edge}H{RIGHT}", fill="none", stroke=shade(floor, .7), stroke_width=1.2)
    # a crack up the wall, behind where the spectre comes in
    out += P("M640 397l-14-52 10-38-16-44 8-30", stroke=shade(wall, .55), sw=2.2)
    if racks:
        out += "".join(_rack(x, w, h, lean, seed) for x, w, h, lean, seed in (
            (-66, 62, 232, -2.5, 3), (118, 56, 214, 4, 5), (226, 60, 240, -1.5, 8), (392, 54, 196, 9, 13)))
    if blinds:
        out += _blinds(blind)
    return out


# ---------------- skeleton ----------------
def _bone(a: Point, b: Point, w: float, colour: str) -> Markup:
    """A long bone from a to b, `w` thick, a knob at each end."""
    (ax, ay), (bx, by) = a, b
    n = math.hypot(bx - ax, by - ay) or 1
    nx, ny = -(by - ay)/n*w/2, (bx - ax)/n*w/2
    shaft = E("path", d=poly([(ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny), (ax - nx, ay - ny)]),
              fill=colour, stroke=INK, stroke_width=1.4, stroke_linejoin="round")
    knobs = "".join(E("circle", cx=f(x), cy=f(y), r=f(w*.72), fill=colour, stroke=INK, stroke_width=1.4) for x, y in (a, b))
    return shaft + knobs


def _rib(cx: float, y: float, w: float, side: int, colour: str) -> Markup:
    """One rib curving out from the spine at (cx, y) and back in to the breastbone, `w` wide."""
    x1, x2 = cx + side*w, cx + side*w*.28
    d = (f"M{f(cx)} {f(y)}C{f(cx + side*w*.7)} {f(y - 12)} {f(x1 + side*6)} {f(y + 14)} {f(x2)} {f(y + 27)}"
         f"C{f(x1 - side*4)} {f(y + 16)} {f(cx + side*w*.6)} {f(y - 2)} {f(cx)} {f(y + 7)}Z")
    return E("path", d=d, fill=colour, stroke=INK, stroke_width=1.3, stroke_linejoin="round")


def _fingers(at: Point, colour: str) -> Markup:
    """A hand of finger bones hooked over something at `at`: four fingers up and over, a thumb to the side."""
    x, y = at
    out = ""
    for i in range(4):
        fx = x - 15 + i*10
        out += _bone((fx, y + 26), (fx - 2, y), 4.4, colour) + _bone((fx - 2, y), (fx - 9, y - 13 + abs(i - 1.5)*3), 3.8, colour)
    return out + _bone((x + 22, y + 30), (x + 31, y + 12), 4.4, colour)


def _skull(colour: str) -> Markup:
    """The skull, centred on its eye line at (0, 0), turned a little to its right (the reader's left)."""
    out = E("path", fill=colour, stroke=INK, stroke_width=1.8, stroke_linejoin="round",
            d="M-52 6C-58 -44 -28 -72 4 -72C40 -72 60 -44 54 4C52 20 46 28 40 34L36 52L-32 52L-38 34C-46 28 -50 20 -52 6Z")
    # the jaw, hanging open
    out += E("path", fill=colour, stroke=INK, stroke_width=1.8, stroke_linejoin="round",
             d="M-34 62C-34 78 -22 98 -2 100C20 100 32 80 34 62L24 60C22 74 14 84 -2 84C-14 84 -22 74 -24 60Z")
    out += "".join(E("ellipse", cx=cx, cy=4, rx=15, ry=18, fill=SOCKET, stroke=INK, stroke_width=1.4) for cx in (-25, 19))
    out += "".join(E("circle", cx=cx - 5, cy=10, r=2.6, fill=colour) for cx in (-25, 19))   # it looks down at them
    out += E("path", d="M-4 22L-13 40L-4 37L5 40Z", fill=SOCKET, stroke=INK, stroke_width=1.2, stroke_linejoin="round")
    out += E("rect", x=-30, y=48, width=62, height=11, fill=colour, stroke=INK, stroke_width=1.4)
    out += E("path", d="".join(f"M{x} 48V59" for x in range(-22, 32, 8)), fill="none", stroke=INK, stroke_width=1.1)
    out += E("path", d="M-22 72" + "".join(f"L{x} {76 if i % 2 else 70}" for i, x in enumerate(range(-16, 24, 6))),
             fill="none", stroke=INK, stroke_width=1.1, stroke_linejoin="round")
    out += P("M-40 -34C-30 -30 -26 -40 -18 -34", sw=1.1) + P("M30 -52C36 -44 44 -46 46 -36", sw=1.1)   # sutures
    return out


def skeleton(x: float = 585, y: float = 170, s: float = 1, bone: str = BONE, lanyard: bool = True) -> Markup:
    """A giant skeleton leaning in from the right: its skull centred on (x, y) and about 110 across at `s` 1, the
    spine and ribs below, its right arm (the reader's left) up with the fingers hooked over something 190 to the
    left and 62 above the skull's centre, its left hanging. `bone` is the bones' colour. `lanyard` hangs an office
    pass round its neck."""
    x, y = _number("skeleton", "x", x, -10000, 10000), _number("skeleton", "y", y, -10000, 10000)
    s = _number("skeleton", "s", s, .05, 20)
    bone, lanyard = _hex("skeleton", "bone", bone), _bool("skeleton", "lanyard", lanyard)
    spine = [(8 + 34*t*t, 70 + 250*t) for t in (i/13 for i in range(14))]
    out = _bone((126, 118), (166, 214), 11, bone) + _bone((166, 214), (140, 318), 9, bone)   # the far arm, hanging
    out += "".join(_rib(cx, cy + 6, 78 - 3*abs(i - 2.5)*4, side, bone)
                   for i, (cx, cy) in enumerate(spine[2:8]) for side in (-1, 1))
    out += E("path", d=poly([(spine[2][0] - 7, 112), (spine[2][0] + 9, 112), (spine[7][0] + 6, 222), (spine[7][0] - 4, 222)]),
             fill=bone, stroke=INK, stroke_width=1.3, stroke_linejoin="round")                # the breastbone
    out += "".join(E("rect", x=f(cx - 9), y=f(cy - 7), width=18, height=13, rx=4, fill=bone, stroke=INK, stroke_width=1.3)
                   for cx, cy in (*spine[:2], *spine[8:]))
    out += _bone((14, 100), (-84, 112), 8, bone) + _bone((20, 100), (126, 118), 8, bone)       # the collarbones
    out += _bone((-84, 112), (-186, 150), 12, bone)                                           # the near arm, raised
    out += _bone((-186, 150), (-196, -22), 7, bone) + _bone((-176, 148), (-184, -24), 7, bone)
    out += _fingers((-190, -62), bone)
    if lanyard:
        out += P("M-16 66L-22 196L26 70", stroke=STRAP, sw=4)
        out += E("rect", x=-38, y=194, width=32, height=42, rx=3, fill=BADGE, stroke=INK, stroke_width=1.3,
                 transform="rotate(-6 -22 196)")
        out += E("rect", x=-33, y=201, width=13, height=15, fill=SOCKET, transform="rotate(-6 -22 196)")
        out += P("M-33 222H-12M-33 228H-18", stroke=TYPE, sw=1.4, transform="rotate(-6 -22 196)")
    out += E("g", _skull(bone), transform="rotate(-9)")
    return E("g", out, transform=f"translate({f(x)} {f(y)}) scale({s:.4g})")


# ---------------- scroll ----------------
def scroll(x: float = 60, y: float = 300, w: float = 44, length: float = 150, paper: str = PAPER) -> Markup:
    """A fanfold printout held at its top edge, centred on (x, y) and `w` wide, hanging `length` down and curling
    onto the floor at its end: green-bar listing paper with sprocket holes down both edges and lines of print.
    `paper` is the paper's colour."""
    x, y = _number("scroll", "x", x, -10000, 10000), _number("scroll", "y", y, -10000, 10000)
    w, length = _number("scroll", "w", w, 8, 1000), _number("scroll", "length", length, 20, 5000)
    paper = _hex("scroll", "paper", paper)
    sway = w*.22
    left = lambda t: -w/2 + sway*math.sin(t*math.pi*1.6)   # noqa: E731
    steps = max(8, int(length//9))
    rows = [(left(i/steps), length*i/steps) for i in range(steps + 1)]
    sheet = E("path", d=poly([*rows, *[(lx + w, ly) for lx, ly in reversed(rows)]]), fill=paper, stroke=INK,
              stroke_width=1.4, stroke_linejoin="round")
    bars, print_, holes = "", "", ""
    rnd = random.Random(int(length))
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(rows, rows[1:])):
        if i % 2:
            bars += E("path", d=poly([(x0 + 1, y0), (x0 + w - 1, y0), (x1 + w - 1, y1), (x1 + 1, y1)]), fill=BAR)
        ym, xm = (y0 + y1)/2, (x0 + x1)/2
        print_ += f"M{f(xm + w*.16)} {f(ym)}h{f(w*rnd.uniform(.2, .62))}"
        holes += E("circle", cx=f(xm + w*.07), cy=f(ym), r=f(w*.022), fill=TYPE) + E("circle", cx=f(xm + w*.93), cy=f(ym), r=f(w*.022), fill=TYPE)
    ex, ey = rows[-1]
    curl = E("path", fill=paper, stroke=INK, stroke_width=1.4, stroke_linejoin="round",
             d=f"M{f(ex)} {f(ey)}c{f(w*.1)} {f(w*.3)} {f(w*.9)} {f(w*.34)} {f(w*1.25)} {f(w*.12)}"
               f"l{f(w*.02)} {f(-w*.3)}c{f(-w*.1)} {f(w*.1)} {f(-w*.2)} {f(w*.16)} {f(-w*.27)} {f(w*.18)}Z")
    return E("g", sheet + bars + E("path", d=print_, fill="none", stroke=TYPE, stroke_width=1.1) + holes + curl,
             transform=f"translate({f(x)} {f(y)})")


SPECTRE_PROPS: frozendict[str, Callable[..., Markup]] = frozendict(skeleton=skeleton, scroll=scroll)
