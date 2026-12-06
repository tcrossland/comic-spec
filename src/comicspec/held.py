"""Things a figure holds: `hold: [object, hand]`, or a list of such pairs to hold several at once.

Each object in `HELD` is drawn by a function of the hand's position (x, y), the way the figure faces
(`d`: 1 right or to the reader, -1 left), the line colour and the pose's `screen_mark` (an AI's mark on a phone),
so a new object needs only an entry here, not a change to `figure()`. A hand is `A`, `B`, `both` (the object
drawn between the two hands) or `back`, where `WORN` objects are worn rather than held."""
lazy from collections.abc import Callable
from math import cos, pi, sin
lazy from typing import Any

from .ai import _device
from .geometry import E, P, Markup, f, poly, markup

HANDS = ("A", "B", "both", "back")
KEYCAPS, PACK, POCKET, STRAP = "#E4E4E8", "#2F5F8A", "#264E72", "#1B3A57"
TEA, COFFEE, MATCHA, FOAM, STEAM = "#C69A6B", "#24150E", "#7FAE3E", "#B5D67A", "#B8B8B8"
TICKET, TICKET_BAND = "#F7F1DE", "#C8372D"   # a lottery ticket's paper and its stub


def mug(x: float, y: float, d: int, lc: str, mark: str | None) -> Markup:
    return (P(f"M{f(x-7)} {f(y-14)} h14 l-2 16 h-10Z", fill="#fff", stroke=lc, sw=1.6)
            + P(f"M{f(x+7)} {f(y-10)} q6 0 5 6 q-1 3 -6 3", stroke=lc, sw=1.6))


def _tea_steam(x: float, y: float) -> Markup:
    """Two wisps of steam rising from a rim centred on (x, y)."""
    return "".join(P(f"M{f(x + dx)} {f(y - 6)} q-4 -6 0 {f(-h/2)} q4 -6 0 {f(-h/2)}", stroke=STEAM, sw=1.4,
                     opacity=".7") for dx, h in ((-4, 22), (4, 16)))


def _coffee_steam(x: float, y: float) -> Markup:
    """One wisp of steam rising from a rim centred on (x, y)."""
    return P(f"M{f(x)} {f(y-4)} q-3 -4 0 -8 q3 -4 0 -8", stroke=STEAM, sw=1.2, opacity=".7")


def tea(x: float, y: float, d: int, lc: str, mark: str | None, rise: bool = True) -> Markup:
    """A big mug of tea with milk: about two thirds larger than `mug` each way, the tea showing at the rim, two
    wisps of steam rising from it, and no label."""
    return (P(f"M{f(x-12)} {f(y-24)} h24 l-3 27 h-18Z", fill="#fff", stroke=lc, sw=1.8)
            + P(f"M{f(x+12)} {f(y-18)} q10 0 8.5 9 q-1.5 5 -10 5", stroke=lc, sw=1.8)
            + E("ellipse", cx=f(x), cy=f(y-24), rx=12, ry=3.5, fill=TEA, stroke=lc, stroke_width=1.4)
            + (_tea_steam(x, y - 24) if rise else ""))


def coffee(x: float, y: float, d: int, lc: str, mark: str | None, rise: bool = True) -> Markup:
    """A small cup of black coffee, smaller than `mug`, near-black at the rim, with one wisp of steam."""
    return (P(f"M{f(x-6)} {f(y-11)} h12 l-1.5 10 q-4.5 2.5 -9 0Z", fill="#fff", stroke=lc, sw=1.5)
            + P(f"M{f(x+6)} {f(y-9)} q5 0 4 4 q-1 2.5 -4.5 2.5", stroke=lc, sw=1.4)
            + E("ellipse", cx=f(x), cy=f(y-11), rx=6, ry=1.8, fill=COFFEE, stroke=lc, stroke_width=1.2)
            + (_coffee_steam(x, y - 11) if rise else ""))


def matcha(x: float, y: float, d: int, lc: str, mark: str | None) -> Markup:
    """A bowl of matcha held from below: wide and handleless, bright green with froth on top."""
    froth = "".join(E("circle", cx=f(x + dx), cy=f(y - 12 + dy), r=1.1, fill=FOAM) for dx, dy in ((-5, 0), (-1, -1), (4, .5), (1, 1)))
    return (P(f"M{f(x-11)} {f(y-12)} h22 q-1 12 -8 13 h-6 q-7 -1 -8 -13Z", fill="#E9E1D2", stroke=lc, sw=1.6)
            + P(f"M{f(x-4)} {f(y+1)} h8 v2 h-8Z", fill="#E9E1D2", stroke=lc, sw=1.2)
            + E("ellipse", cx=f(x), cy=f(y-12), rx=11, ry=3, fill=MATCHA, stroke=lc, stroke_width=1.3)
            + froth)


def glass(x: float, y: float, d: int, lc: str, mark: str | None) -> Markup:
    return (P(f"M{f(x-6)} {f(y-24)} h12 l-2 26 h-8Z", fill="#E9F2F5", stroke=lc, sw=1.6)
            + P(f"M{f(x-4)} {f(y-14)} h8", stroke="#D9A62B", sw=4, opacity=".7"))


def _smoke(tx: float, ty: float, d: int) -> Markup:
    return P(f"M{f(tx)} {f(ty-4)} q{f(-4*d)} -6 0 -12 q{f(4*d)} -6 0 -12", stroke="#9A9A9A", sw=1.4, opacity=".6")


CIGARETTE_TIP, ROLLUP_TIP = (17, -6), (16, -5)   # the ember, from the hand facing right


def cigarette(x: float, y: float, d: int, lc: str, mark: str | None, rise: bool = True) -> Markup:
    """Between the fingers, pointing the way the figure faces, smoke rising off the ember."""
    stick = f"M{f(x+3*d)} {f(y-1)} L{f(x+17*d)} {f(y-6)}"
    tx, ty = x + CIGARETTE_TIP[0]*d, y + CIGARETTE_TIP[1]
    return (P(stick, stroke=lc, sw=4.6) + P(stick, stroke="#F4F1EC", sw=2.8)
            + E("circle", cx=f(tx), cy=f(ty), r=2.2, fill="#E0503A", stroke=lc, stroke_width=1)
            + (_smoke(tx, ty, d) if rise else ""))


def rollup(x: float, y: float, d: int, lc: str, mark: str | None, rise: bool = True) -> Markup:
    """A hand-rolled cigarette: thinner than `cigarette`, bent a little, in unbleached paper, its lit end twisted."""
    stick = f"M{f(x+3*d)} {f(y-1)} Q{f(x+10*d)} {f(y-6)} {f(x+16*d)} {f(y-5)}"
    tx, ty = x + ROLLUP_TIP[0]*d, y + ROLLUP_TIP[1]
    return (P(stick, stroke=lc, sw=3.8) + P(stick, stroke="#E8DCC0", sw=2.2)
            + P(f"M{f(tx)} {f(ty-1.6)} l{f(2.4*d)} 1.6 l{f(-2.4*d)} 1.6", stroke=lc, sw=1)
            + E("circle", cx=f(tx+1.4*d), cy=f(ty), r=1.7, fill="#E0503A", stroke=lc, stroke_width=.9)
            + (_smoke(tx, ty, d) if rise else ""))


TEQUENO_TIP = (24, -8)   # the cheese end, from the hand facing right


def _tequeno_steam(tx: float, ty: float, d: int) -> Markup:
    """Two wisps of steam off a hot tequeño's cheese end, as a cigarette's smoke rises off its ember."""
    return "".join(P(f"M{f(tx + dx)} {f(ty - 5)} q{f(-3*d)} -5 0 {f(-h/2)} q{f(3*d)} -5 0 {f(-h/2)}", stroke=STEAM,
                     sw=1.3, opacity=".75") for dx, h in ((-2, 18), (3, 13)))


def tequeno(x: float, y: float, d: int, lc: str, mark: str | None, rise: bool = True) -> Markup:
    """A tequeño held as a cigar is: a golden stick of pastry wound round cheese, pointing the way the figure
    faces, tilted up a little, the cheese showing at its end and steam rising off it."""
    x1, y1, x2, y2 = x + 1*d, y, x + 22*d, y - 7
    stick = f"M{f(x1)} {f(y1)} L{f(x2)} {f(y2)}"
    wraps = "".join(P(f"M{f(x1 + (x2 - x1)*t - 2*d)} {f(y1 + (y2 - y1)*t - 3.6)} l{f(3*d)} 7", stroke="#B0702A", sw=1)
                    for t in (.25, .45, .65, .85))
    tx, ty = x + TEQUENO_TIP[0]*d, y + TEQUENO_TIP[1]
    return (P(stick, stroke=lc, sw=9.4) + P(stick, stroke="#E3A84A", sw=7) + wraps
            + E("ellipse", cx=f(tx - 1.2*d), cy=f(ty + .4), rx=1.8, ry=3.4, fill="#FBF6E8", stroke=lc, stroke_width=.8,
                transform=f"rotate({f(-18*d)} {f(tx - 1.2*d)} {f(ty + .4)})")
            + (_tequeno_steam(tx, ty, d) if rise else ""))


def phone(x: float, y: float, d: int, lc: str, mark: str | None) -> Markup:
    """Upright in the hand, screen lit; `mark` shows an AI's mark on it."""
    out = (E("rect", x=f(x-5), y=f(y-19), width=10, height=17, rx=2, fill="#22262C", stroke=lc, stroke_width=1.4)
           + E("rect", x=f(x-3.2), y=f(y-17), width=6.4, height=12, rx=1, fill="#9FD3F0"))
    if mark:
        out += E("rect", x=f(x-2.5), y=f(y-13.5), width=5, height=5, rx=1.5, fill=mark)
    return out


def keyboard(x: float, y: float, d: int, lc: str, mark: str | None) -> Markup:
    """Held by one end and reaching the way the figure faces, its rows of keys seen from above."""
    x0 = x - 6 if d > 0 else x - 40
    rows = "".join(P(f"M{f(x0+4)} {f(y-3+3*i)} h38", stroke="#9A9EA4", sw=1.6, stroke_dasharray="2.6 1.4")
                   for i in range(3))
    return E("rect", x=f(x0), y=f(y-6), width=46, height=12, rx=2, fill=KEYCAPS, stroke=lc, stroke_width=1.4) + rows


def laptop(x: float, y: float, d: int, lc: str, mark: str | None) -> Markup:
    """Open, held by its base: the laptop an AI cast member sits on, at two fifths of its size."""
    return markup(t'<g transform="translate({f(x+14*d)} {f(y+3)}) scale(.4)">{_device("laptop", lc)}</g>')


def wand(x: float, y: float, d: int, lc: str, mark: str | None) -> Markup:
    """A plain black stick with a white tip, raised the way the figure faces."""
    stick = f"M{f(x+2*d)} {f(y+4)} L{f(x+18*d)} {f(y-20)}"
    # the white tip is a filled shape with no stroke, so `line: wobbly` can't widen it past the stick's outline
    # and it ends in a half circle as wide as the fill, covering the fill's round cap
    ux, uy, nx, ny = .55*d, -.83, .83*1.4, .55*d*1.4   # along the stick, and half its fill's width across it
    a, b = (x + 15.3*d, y - 16), (x + 18*d, y - 20)
    end = [(b[0] - nx*cos(t) + 1.4*ux*sin(t), b[1] - ny*cos(t) + 1.4*uy*sin(t)) for t in (i*pi/6 for i in range(7))]
    tip = poly([(a[0]-nx, a[1]-ny)] + end + [(a[0]+nx, a[1]+ny)])
    return P(stick, stroke=lc, sw=4.4) + P(stick, stroke="#2A2622", sw=2.8) + P(tip, fill="#F4F1EC", stroke="none", sw=0)


def magnifier(x: float, y: float, d: int, lc: str, mark: str | None) -> Markup:
    """A round lens on a handle, held up the way the figure faces."""
    cx, cy = x + 14*d, y - 17
    handle = f"M{f(x)} {f(y+4)} L{f(x+8*d)} {f(y-9)}"
    return (P(handle, stroke=lc, sw=5) + P(handle, stroke="#5A3A22", sw=3.2)
            + E("circle", cx=f(cx), cy=f(cy), r=9, fill="#CFE6F2", fill_opacity=".55", stroke=lc, stroke_width=2.4)
            + P(f"M{f(cx-5*d)} {f(cy-2)} q{f(1*d)} -4 {f(4*d)} -4.5", stroke="#fff", sw=1.4))


def console(x: float, y: float, d: int, lc: str, mark: str | None) -> Markup:
    """A generic handheld games console held side-on: a dark body, a lit screen, a cross and two buttons."""
    cx, cy = x + 10*d, y - 4
    cross = P(f"M{f(cx-11)} {f(cy)} h5 M{f(cx-8.5)} {f(cy-2.5)} v5", stroke="#C9CDD2", sw=1.6)
    buttons = "".join(E("circle", cx=f(cx+bx), cy=f(cy+by), r=1.4, fill="#E0503A") for bx, by in ((8, -1.5), (10.5, 1.5)))
    return (E("rect", x=f(cx-15), y=f(cy-8), width=30, height=16, rx=5, fill="#3A3E48", stroke=lc, stroke_width=1.4)
            + E("rect", x=f(cx-5), y=f(cy-5), width=10, height=9, rx=1, fill="#9FD3F0") + cross + buttons)


def keys(x: float, y: float, d: int, lc: str, mark: str | None) -> Markup:
    """A ring of keys hanging from the fingers: two keys, each a round bow and a toothed blade."""
    def key(bx: float, by: float, ex: float, ey: float) -> Markup:
        blade = f"M{f(bx)} {f(by+3)} L{f(ex)} {f(ey)}"
        teeth = f"M{f(bx+(ex-bx)*.6)} {f(by+3+(ey-by-3)*.6)} h2.6 M{f(bx+(ex-bx)*.8)} {f(by+3+(ey-by-3)*.8)} h2.2"
        return (P(blade, stroke=lc, sw=4) + P(blade, stroke="#C9A64A", sw=2.4) + P(teeth, stroke=lc, sw=1.4)
                + E("circle", cx=f(bx), cy=f(by), r=3.2, fill="#C9A64A", stroke=lc, stroke_width=1.2))
    return (E("circle", cx=f(x), cy=f(y+7), r=5, fill="none", stroke="#8A8E94", stroke_width=1.8)
            + key(x-3, y+13, x-6, y+27) + key(x+3, y+13, x+7, y+25))


def handbag(x: float, y: float, d: int, lc: str, mark: str | None) -> Markup:
    """Hanging from its handle."""
    handle = f"M{f(x-8)} {f(y+13)} Q{f(x)} {f(y-6)} {f(x+8)} {f(y+13)}"
    return (P(handle, stroke=lc, sw=3.6) + P(handle, stroke="#5A2E22", sw=2)
            + P(f"M{f(x-13)} {f(y+12)} h26 l3 20 h-32Z", fill="#7A3E2E", stroke=lc, sw=1.6)
            + P(f"M{f(x-13)} {f(y+18)} h26", stroke=lc, sw=1.2) + E("circle", cx=f(x), cy=f(y+18), r=1.6, fill="#D9A62B"))


PENCIL, WOOD, GRAPHITE, ERASER, FERRULE = "#E8B830", "#E9C79A", "#3A3A3E", "#E89AA0", "#B9BEC4"
HANDLE, BRISTLES = "#8A3B2A", "#1E1A16"
RULER, BALLOON = "#E2C98E", "#FFFFFF"
HAND_GAP = 5.5   # how far a tool held in the fist runs out of sight inside it, either side of the hand


def _band(x: float, y: float, d: int, t0: float, t1: float, w0: float, w1: float, fill: str, lc: str) -> Markup:
    """A piece of a tool held in the fist and slanting down the way the figure faces (`d`): from `t0` to `t1`
    along it, measured from the hand, `w0` wide at one end and `w1` at the other."""
    ux, uy = .55*d, .83   # along the tool, tip down and forward
    nx, ny = .83, -.55*d  # across it
    pts = [(x + ux*t0 + nx*w0/2, y + uy*t0 + ny*w0/2), (x + ux*t1 + nx*w1/2, y + uy*t1 + ny*w1/2),
           (x + ux*t1 - nx*w1/2, y + uy*t1 - ny*w1/2), (x + ux*t0 - nx*w0/2, y + uy*t0 - ny*w0/2)]
    return P(poly(pts), fill=fill, stroke=lc, sw=1.1)


def pencil(x: float, y: float, d: int, lc: str, mark: str | None) -> Markup:
    """A yellow pencil held to write: its sharpened point slants down the way the figure faces, its eraser shows
    above the back of the fist."""
    return (_band(x, y, d, -15, -11, 3.6, 3.6, ERASER, lc) + _band(x, y, d, -11, -8.5, 3.8, 3.8, FERRULE, lc)
            + _band(x, y, d, -8.5, -HAND_GAP, 3.6, 3.6, PENCIL, lc) + _band(x, y, d, HAND_GAP, 11, 3.6, 3.6, PENCIL, lc)
            + _band(x, y, d, 11, 15, 3.6, 1.2, WOOD, lc) + _band(x, y, d, 15, 16.6, 1.2, 0, GRAPHITE, lc))


def brush(x: float, y: float, d: int, lc: str, mark: str | None) -> Markup:
    """An ink brush held to paint: a long red handle above the back of the fist, a metal ferrule below it and
    black bristles tapering to a point, slanting down the way the figure faces."""
    return (_band(x, y, d, -22, -HAND_GAP, 2.4, 3.2, HANDLE, lc) + _band(x, y, d, HAND_GAP, 9, 3.2, 3.2, HANDLE, lc)
            + _band(x, y, d, 9, 13, 3.6, 3.6, FERRULE, lc) + _band(x, y, d, 13, 17, 3.6, 4.4, BRISTLES, lc)
            + _band(x, y, d, 17, 23, 4.4, 0, BRISTLES, lc))


def ruler(x: float, y: float, d: int, lc: str, mark: str | None) -> Markup:
    """A wooden ruler held by one end and reaching level the way the figure faces, marked along its top edge
    every few units, longer every fifth."""
    x0 = x - 6 if d > 0 else x - 66
    ticks = "".join(f"M{f(x0 + 4 + 4*i)} {f(y - 5)} v{3.6 if i % 5 == 0 else 2}" for i in range(15))
    return (E("rect", x=f(x0), y=f(y - 5), width=72, height=9, rx=1, fill=RULER, stroke=lc, stroke_width=1.4)
            + P(ticks, stroke=lc, sw=.9))


def balloon(x: float, y: float, d: int, lc: str, mark: str | None) -> Markup:
    """A blank speech balloon held up by the point of its tail, the way a letterer carries one to the page.
    It is art, not lettering: the lint reads only a spec's `balloons`."""
    cx, cy, rx, ry = x + 8*d, y - 36, 30, 18
    tail = poly([(x, y - 3), (cx - 6*d, cy + ry - 6), (cx + 6*d, cy + ry - 4)])
    return (P(tail, fill=BALLOON, stroke=lc, sw=2)
            + E("ellipse", cx=f(cx), cy=f(cy), rx=rx, ry=ry, fill=BALLOON, stroke=lc, stroke_width=2)
            + P(poly([(x + 1.2*d, y - 7), (cx - 4.4*d, cy + ry - 5), (cx + 4.4*d, cy + ry - 3.4)]), fill=BALLOON,
                stroke="none", sw=0))


def lottery_ticket(x: float, y: float, d: int, lc: str, mark: str | None) -> Markup:
    """A lottery ticket held by its lower edge and leaning back a little: paper with a coloured stub, its number a
    dark bar too small to read. The `lottery_ticket` prop draws one large, with its number."""
    cx, cy = x + 4*d, y - 8
    slip = (E("rect", x=f(cx - 12), y=f(cy - 6), width=24, height=12, rx=1, fill=TICKET, stroke=lc, stroke_width=1.2)
            + E("rect", x=f(cx - 11.2), y=f(cy - 5.2), width=5.6, height=10.4, fill=TICKET_BAND)
            + P(f"M{f(cx - 3)} {f(cy - 1.5)} H{f(cx + 9)}", stroke=lc, sw=1.8)
            + P(f"M{f(cx - 3)} {f(cy + 2.5)} H{f(cx + 6)}", stroke="#B9B2A0", sw=.9))
    return markup(t'<g transform="rotate({f(-10*d)} {f(x)} {f(y)})">{slip}</g>')


def _pack(x: float, top: float, w: float, lc: str) -> Markup:
    """A school backpack's body, `w` wide, its top at `top`: a rounded bag with a flap and a front pocket."""
    return (E("rect", x=f(x-w/2), y=f(top), width=f(w), height=34, rx=7, fill=PACK, stroke=lc, stroke_width=1.6)
            + P(f"M{f(x-w/2)} {f(top+10)} Q{f(x)} {f(top+16)} {f(x+w/2)} {f(top+10)}", stroke=lc, sw=1.4)
            + E("rect", x=f(x-w/3), y=f(top+19), width=f(w*2/3), height=11, rx=3, fill=POCKET, stroke=lc, stroke_width=1.2))


def backpack(x: float, y: float, d: int, lc: str, mark: str | None) -> Markup:
    """Carried by its top strap."""
    strap = f"M{f(x-5)} {f(y+15)} Q{f(x)} {f(y-6)} {f(x+5)} {f(y+15)}"
    return (P(strap, stroke=lc, sw=4.2) + P(strap, stroke=STRAP, sw=2.6)
            + _pack(x, y + 13, 28, lc))


def worn_backpack(chest: float, sY: float, cY: float, sw_: float, ww: float, lc: str) -> tuple[Markup, Markup]:
    """A backpack on the back: (the bag, the straps). The bag goes behind the torso, or in front of it in back
    view; the straps show over the shoulders only when the figure faces the reader."""
    d = 1 if sY >= 0 else -1
    bag = _pack(chest*.5 - d*19*abs(sY), -70, 16 + 18*abs(cY), lc)
    straps = ""
    if cY > .2:
        for s in (-1, 1):
            path = f"M{f(s*(sw_-12)+chest)} -69 L{f(s*(ww-6))} -34"
            straps += P(path, stroke=lc, sw=4.4) + P(path, stroke=STRAP, sw=2.8)
    return bag, straps


HELD: frozendict[str, Callable[..., Markup]] = frozendict(mug=mug, tea=tea, coffee=coffee, matcha=matcha, glass=glass, cigarette=cigarette, rollup=rollup, tequeno=tequeno, phone=phone, keyboard=keyboard,
                                                     laptop=laptop, wand=wand, magnifier=magnifier, console=console, keys=keys, handbag=handbag,
                                                     backpack=backpack, pencil=pencil, brush=brush, ruler=ruler, balloon=balloon, lottery_ticket=lottery_ticket)
WORN = frozendict(backpack=worn_backpack)
HANGS = frozenset({"keys", "handbag", "backpack"})   # hang below the hand, so they go in front of the near leg


def entries(hold: Any, arms: int | None = None) -> tuple[tuple[str, Any, float], ...]:
    """The (object, hand, turn) triples of a `hold` value: None, one entry, or a list of them, each
    `[object, hand]` or `[object, hand, turn]`. Refuses an unknown object or hand, a phone anywhere but hand A or
    B (an AI's mark and tails find it there), anything worn on the back but a backpack, and a second phone. A
    cephalopod passes its number of `arms`: its hands are then the arms' numbers, 1 to `arms`, each holding one
    thing, and a phone may go in any of them. `turn` is degrees from -180 to 180 (default 0); a phone stays
    upright, and anything hanging from the hand or worn on the back hangs straight down."""
    match hold:
        case None:
            return ()
        case [str(), _] | [str(), _, _]:   # one item
            items = [hold]
        case [*items]:
            pass
        case _:
            raise ValueError(f"hold takes [object, hand] or [object, hand, turn], or a list of them, not {hold!r}")
    out: list[tuple[str, Any, float]] = []   # a hand is A, B, both or back, or a cephalopod's arm number
    for it in items:
        match it:
            case [str() as obj, hand]:
                turn = 0
            case [str() as obj, hand, turn]:
                pass
            case _:
                raise ValueError(f"hold takes [object, hand] or [object, hand, turn], or a list of them, not {it!r}")
        if obj not in HELD:
            raise ValueError(f"hold: no object {obj!r}; use one of {', '.join(sorted(HELD))}")
        if isinstance(turn, bool) or not isinstance(turn, (int, float)) or not -180 <= turn <= 180:
            raise ValueError(f"hold: the {obj}'s turn is degrees from -180 to 180, not {turn!r}")
        if turn and obj == "phone":
            raise ValueError("hold: a phone stays upright (an AI's mark and tails find it there)")
        if turn and obj in HANGS:
            raise ValueError(f"hold: the {obj} hangs straight down, so it takes no turn")
        if arms is not None:
            if isinstance(hand, bool) or not isinstance(hand, int) or not 1 <= hand <= arms:
                raise ValueError(f"hold: a cephalopod holds in an arm numbered 1 to {arms}, not {hand!r}")
            if hand in [h for _, h, _ in out]:
                raise ValueError(f"hold: arm {hand} already holds the {next(o for o, h, _ in out if h == hand)}")
            out.append((obj, hand, turn))
            continue
        if hand not in HANDS:
            raise ValueError(f"hold: hand must be A, B, both or back, not {hand!r}")
        if hand == "back" and obj not in WORN:
            raise ValueError(f"hold: only a backpack is worn on the back, not {obj!r}")
        if obj == "phone" and hand not in ("A", "B"):
            raise ValueError(f"hold: a phone is held in hand A or B, not {hand!r}")
        out.append((obj, hand, turn))
    if [obj for obj, _, _ in out].count("phone") > 1:
        raise ValueError("hold: one phone at a time (an AI's mark and tails go to a single phone)")
    return tuple(out)


def pairs(hold: Any, arms: int | None = None) -> tuple[tuple[str, Any], ...]:
    """The (object, hand) pairs of a `hold` value, checked as `entries` checks them."""
    return tuple((obj, hand) for obj, hand, _ in entries(hold, arms))


# Drinks that show their drink at the rim: (rim's height above the hand, rim's half width, drink's colour).
DRINKS = frozendict(tea=(24, 12, TEA), coffee=(11, 6, COFFEE), matcha=(12, 11, MATCHA))
SPILLS_AT = 20   # degrees: a full drink turned this far or further pours from its lower rim
# What rises from a held object, straight up however it's turned: where from, relative to the hand facing
# right (x flips with the facing), and what draws it there, given that point and the facing `d`.
RISES = frozendict(tea=((0, -DRINKS["tea"][0]), lambda x, y, d: _tea_steam(x, y)),
                   coffee=((0, -DRINKS["coffee"][0]), lambda x, y, d: _coffee_steam(x, y)),
                   cigarette=(CIGARETTE_TIP, _smoke),
                   rollup=(ROLLUP_TIP, _smoke),
                   tequeno=(TEQUENO_TIP, _tequeno_steam))


def spill(kind: str, x: float, y: float, deg: float, d: int, lc: str) -> Markup:
    """What pours from a drink held at (x, y) and turned `deg` degrees, as `turned` turns it: nothing below
    SPILLS_AT, or for an object that shows no drink; else a stream from the rim's lower edge and three drops
    falling straight down from it, in the drink's colour. Facing right at a small turn, a tea's stream runs
    down past its handle."""
    if kind not in DRINKS or abs(deg) < SPILLS_AT:
        return ""
    up, w, colour = DRINKS[kind]
    a = deg * d * pi / 180
    edges = [(x + dx*cos(a) + up*sin(a), y + dx*sin(a) - up*cos(a)) for dx in (-w, w)]
    ex, ey = max(edges, key=lambda e: e[1])
    o = 1 if ex >= x else -1
    stream = P(f"M{f(ex)} {f(ey)} q{f(5*o)} 1 {f(4*o)} 11", stroke=colour, sw=3)
    drops = "".join(E("circle", cx=f(ex + dx*o), cy=f(ey + dy), r=r, fill=colour, stroke=lc, stroke_width=.6)
                    for dx, dy, r in ((4.5, 17, 2), (5, 25, 1.6), (5.3, 32, 1.2)))
    return stream + drops


def turned(kind: str, x: float, y: float, deg: float, d: int, lc: str, mark: str | None) -> Markup:
    """The held object `kind` drawn at the hand (x, y) and turned `deg` degrees about it, with whatever it
    spills: a positive turn tips its top forward, the way `d` (1 facing right, -1 facing left) points. Steam
    and smoke turn with nothing: they rise straight up from wherever the rim or the ember has gone, and a
    drink turned 90° or more, its rim facing down, has no steam."""
    if not deg:
        return HELD[kind](x, y, d, lc, mark)
    if kind not in RISES:
        body = markup(t'<g transform="rotate({f(deg * d)} {f(x)} {f(y)})">{HELD[kind](x, y, d, lc, mark)}</g>')
        return body + spill(kind, x, y, deg, d, lc)
    (dx, dy), rising = RISES[kind]
    dx, a = dx * d, deg * d * pi / 180
    body = markup(t'<g transform="rotate({f(deg * d)} {f(x)} {f(y)})">{HELD[kind](x, y, d, lc, mark, rise=False)}</g>')
    rises = "" if kind in DRINKS and abs(deg) >= 90 else rising(x + dx*cos(a) - dy*sin(a), y + dx*sin(a) + dy*cos(a), d)
    return body + rises + spill(kind, x, y, deg, d, lc)


def phone_hand(hold: Any) -> str | None:
    """The hand holding a phone, or None."""
    return next((hand for obj, hand in pairs(hold) if obj == "phone"), None)
