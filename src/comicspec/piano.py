"""A stage piano's props: the instrument on its stand (`stage_piano`), a three-pedal unit on the floor (`pedals`)
and its control panel seen from above, filling a panel (`stage_panel`). Scene space is ~620 x 460, ground at y=425.

The piano and the pedals share one oblique view: the player sits at the near end facing right, and the
instrument's length runs away from the reader, up and to the right, so its top and its three pedals show."""
lazy from collections.abc import Callable

from .collage import _hex, _number
from .geometry import INK, Markup, Point, E, P, f, poly, shade

GROUND = 425
# the instrument's own colours: its case, the keys, a lit screen and button, and the pedals' brass. The accent is
# amber, in a palette of our own
CASE, IVORY, EBONY, SCREEN, ACCENT, BRASS, STEEL = "#34373E", "#F6F3EA", "#1F1F24", "#DDE8F0", "#F2B544", "#D8B45A", "#8A8F98"

# the oblique view: a step of 1 along the instrument's length moves this far right and up on the page
OX, OY = .62, -.36
LENGTH = 150       # the instrument's length, near end to far
DEPTH = 62         # from the keys' front edge to the back of the case
KEYS = 22          # how much of that depth the keys take
KEY_TOP = 92       # the keys' height above the floor
SLAB = 16          # the case's thickness under the keys
WHITES = 22        # white keys drawn: fewer than the instrument's, so each reads
BLACK_AFTER = frozenset({0, 1, 3, 4, 5})   # the white keys of an octave with a black key behind their far edge


def _at(u: float, d: float, h: float) -> Point:
    """The page point of a place on the instrument: `u` back from the keys' front edge, `d` along its length from
    the near end, `h` above the floor, the floor's near edge at y = 0."""
    return (u + d*OX, -h + d*OY)


def _face(pts: list[tuple[float, float, float]], fill: str, sw: float = 2) -> Markup:
    return P(poly([_at(*p) for p in pts]), fill=fill, sw=sw)


def _stand() -> Markup:
    """Four legs and two rails: the far pair first, so the near pair draws over them."""
    out = ""
    for d in (LENGTH - 16, 16):
        feet = [(8, d, 0), (DEPTH - 8, d, 0)]
        tops = [(8, d, KEY_TOP - SLAB), (DEPTH - 8, d, KEY_TOP - SLAB)]
        for foot, top in zip(feet, tops):
            (x0, y0), (x1, y1) = _at(*foot), _at(*top)
            out += P(f"M{f(x0)} {f(y0)} L{f(x1)} {f(y1)}", stroke=INK, sw=6) \
                + P(f"M{f(x0)} {f(y0)} L{f(x1)} {f(y1)}", stroke=STEEL, sw=3)
        (x0, y0), (x1, y1) = _at(8, d, 30), _at(DEPTH - 8, d, 30)
        out += P(f"M{f(x0)} {f(y0)} L{f(x1)} {f(y1)}", stroke=INK, sw=5) \
            + P(f"M{f(x0)} {f(y0)} L{f(x1)} {f(y1)}", stroke=STEEL, sw=2.4)
    return out


def _keys() -> Markup:
    """The keys along the player's edge: white keys ruled across, black keys behind the gaps an octave leaves."""
    h = KEY_TOP
    step = (LENGTH - 6)/WHITES
    out = _face([(2, 3, h), (KEYS, 3, h), (KEYS, LENGTH - 3, h), (2, LENGTH - 3, h)], IVORY, 1.6)
    for i in range(1, WHITES):
        (x0, y0), (x1, y1) = _at(2, 3 + i*step, h), _at(KEYS, 3 + i*step, h)
        out += P(f"M{f(x0)} {f(y0)} L{f(x1)} {f(y1)}", stroke=INK, sw=.7)
    for i in range(WHITES - 1):
        if i % 7 in BLACK_AFTER:
            d = 3 + (i + 1)*step
            out += _face([(9, d - step*.3, h), (KEYS, d - step*.3, h), (KEYS, d + step*.3, h), (9, d + step*.3, h)],
                         EBONY, .6)
    return out


def _controls() -> Markup:
    """The top of the case behind the keys: a lit screen, a row of buttons before it and knobs either side."""
    h = KEY_TOP + 2
    out = _face([(34, 58, h), (56, 58, h), (56, 96, h), (34, 96, h)], SCREEN, 1.4)
    out += _face([(34, 58, h), (39, 58, h), (39, 96, h), (34, 96, h)], ACCENT, .8)   # the screen's title bar
    for i in range(6):   # buttons, the second lit
        d = 60 + i*6
        out += _face([(27, d, h), (31, d, h), (31, d + 3.6, h), (27, d + 3.6, h)], ACCENT if i == 1 else STEEL, .8)
    for d in (14, 28, 42, 108, 120, 132):   # knobs
        x, y = _at(44, d, h)
        out += E("ellipse", cx=f(x), cy=f(y), rx=4.2, ry=3, fill=EBONY, stroke=INK, stroke_width=1) \
            + E("ellipse", cx=f(x), cy=f(y - 2.2), rx=3.4, ry=2.4, fill=STEEL, stroke=INK, stroke_width=.9)
    return out


def stage_piano(x: float = 330, y: float = GROUND, s: float = 1, color: str = CASE, stand: bool = True) -> Markup:
    """A stage piano on its stand, seen from the player's side and a little above: the keys' near corner at `x`,
    the floor under it at `y`, its length running away up and to the right. A figure at `s` 1 sitting to its
    left on a `chair`, facing right, has the keys under its hands. `stand: false` leaves the stand out, for an
    instrument on a table."""
    x, y = _number("stage_piano", "x", x, -10000, 10000), _number("stage_piano", "y", y, -10000, 10000)
    k = _number("stage_piano", "s", s, .05, 10)
    color = _hex("stage_piano", "color", color)
    if not isinstance(stand, bool):
        raise ValueError(f"stage_piano: stand must be true or false, not {stand!r}")
    lo, hi = KEY_TOP - SLAB, KEY_TOP
    back = _face([(DEPTH, 0, lo), (DEPTH, LENGTH, lo), (DEPTH, LENGTH, hi + 6), (DEPTH, 0, hi + 6)], shade(color, .7))
    top = _face([(0, 0, hi), (KEYS + 2, 0, hi), (KEYS + 2, LENGTH, hi), (0, LENGTH, hi)], shade(color, 1.1)) \
        + _face([(KEYS + 2, 0, hi + 2), (DEPTH, 0, hi + 6), (DEPTH, LENGTH, hi + 6), (KEYS + 2, LENGTH, hi + 2)], color)
    end = _face([(0, 0, lo), (DEPTH, 0, lo), (DEPTH, 0, hi + 6), (KEYS + 2, 0, hi + 2), (KEYS + 2, 0, hi), (0, 0, hi)],
                shade(color, .85), 2.2)
    art = (_stand() if stand else "") + back + top + _keys() + _controls() + end
    return f'<g transform="translate({f(x)} {f(y)}) scale({f(k)})">{art}</g>'


# ---------------- pedals ----------------
PEDAL_AT = (8, 30, 52)   # where each pedal leaves the unit, along its length: soft, sostenuto, damper


def pedals(x: float = 340, y: float = GROUND, s: float = 1, color: str = CASE, metal: str = BRASS) -> Markup:
    """A three-pedal unit lying on the floor, in the stage piano's view: a low bar running away up and to the
    right, its three pedals reaching left towards the player, the near one the right foot's. The bar's near
    corner on the player's side is at (`x`, `y`)."""
    x, y = _number("pedals", "x", x, -10000, 10000), _number("pedals", "y", y, -10000, 10000)
    k = _number("pedals", "s", s, .05, 10)
    color, metal = _hex("pedals", "color", color), _hex("pedals", "metal", metal)
    length, deep, tall = 68, 16, 9
    bar = (_face([(deep, 0, 0), (deep, length, 0), (deep, length, tall), (deep, 0, tall)], shade(color, .7), 1.6)
           + _face([(0, 0, tall), (deep, 0, tall), (deep, length, tall), (0, length, tall)], color, 1.6)
           + _face([(0, 0, 0), (deep, 0, 0), (deep, 0, tall), (0, 0, tall)], shade(color, .85), 1.6))
    levers = ""
    for d in reversed(PEDAL_AT):   # far to near, so a nearer pedal draws over the one behind
        levers += (_face([(2, d, 5), (-26, d, 9), (-30, d + 4, 9), (-26, d + 8, 9), (2, d + 8, 5)], metal, 1.4)
                   + _face([(2, d, 5), (-26, d, 9), (-26, d, 6.5), (2, d, 3)], shade(metal, .7), 1))
    return f'<g transform="translate({f(x)} {f(y)}) scale({f(k)})">{bar}{levers}</g>'


# ---------------- the control panel, seen from above ----------------
TILES = 8   # the screen's tiles, four to a row


def _knob(cx: float, cy: float, r: float, turn: float = 0) -> Markup:
    return (E("circle", cx=f(cx), cy=f(cy), r=f(r), fill=EBONY, stroke=INK, stroke_width=2)
            + E("circle", cx=f(cx), cy=f(cy), r=f(r*.68), fill=STEEL, stroke=INK, stroke_width=1.2)
            + f'<g transform="rotate({f(turn)} {f(cx)} {f(cy)})">'
            + P(f"M{f(cx)} {f(cy - r*.62)} V{f(cy - r*.2)}", stroke="#FFFFFF", sw=max(1, r*.16)) + "</g>")


def _button(x: float, y: float, w: float, h: float, lit: bool) -> Markup:
    return E("rect", x=f(x), y=f(y), width=f(w), height=f(h), rx=2, fill=ACCENT if lit else "#5A5F68", stroke=INK,
             stroke_width=1.4)


def stage_panel(x: float = 310, y: float = 120, w: float = 420, color: str = CASE, tile: float = 1) -> Markup:
    """A stage piano's control panel seen from above, `w` wide with its top edge at `y`, centred on `x`: a screen
    of eight tiles, `tile` (1 to 8) the one picked out, knobs and lit buttons either side of it, and the keys
    along the bottom edge. It is .62 of its width tall."""
    x, y = _number("stage_panel", "x", x, -10000, 10000), _number("stage_panel", "y", y, -10000, 10000)
    k = _number("stage_panel", "w", w, 20, 10000)/420
    color = _hex("stage_panel", "color", color)
    picked = _number("stage_panel", "tile", tile, 1, TILES)
    if picked != int(picked):
        raise ValueError(f"stage_panel: tile must be a whole number from 1 to {TILES}, not {tile!r}")
    case = E("rect", x=-210, y=0, width=420, height=170, fill=color, stroke=INK, stroke_width=2.6) \
        + E("rect", x=-210, y=0, width=420, height=10, fill=shade(color, .7), stroke=INK, stroke_width=1.6)
    # the screen: a title bar and two rows of four tiles
    screen = E("rect", x=-78, y=26, width=156, height=96, rx=4, fill=EBONY, stroke=INK, stroke_width=2.2) \
        + E("rect", x=-72, y=32, width=144, height=84, fill="#2A2E38", stroke="none") \
        + E("rect", x=-72, y=32, width=144, height=14, fill=ACCENT, stroke="none") \
        + E("rect", x=-30, y=37, width=60, height=4, rx=2, fill=EBONY, stroke="none")
    for i in range(TILES):
        tx, ty = -70 + (i % 4)*35.5, 50 + (i//4)*33
        on = i + 1 == int(picked)
        screen += E("rect", x=f(tx), y=f(ty), width=33, height=30, rx=2, fill=SCREEN if on else "none",
                    stroke=SCREEN, stroke_width=1.2) \
            + E("rect", x=f(tx + 5), y=f(ty + 8), width=23, height=3, rx=1.5, fill=EBONY if on else SCREEN, stroke="none") \
            + E("rect", x=f(tx + 5), y=f(ty + 16), width=14, height=3, rx=1.5, fill=EBONY if on else SCREEN,
                stroke="none", opacity=".7")
    # left of the screen: two large knobs over a block of buttons; right of it: a row of small knobs over buttons
    left = _knob(-168, 52, 17, -40) + _knob(-118, 52, 17, 55) \
        + "".join(_button(-190 + i*26, 96 + r*24, 20, 13, (i, r) in ((0, 0), (2, 1))) for i in range(4) for r in range(2))
    right = "".join(_knob(104 + i*30, 46, 10, t) for i, t in enumerate((-70, 20, -15, 80))) \
        + "".join(_button(96 + i*28, 78 + r*24, 20, 13, (i, r) == (1, 0)) for i in range(4) for r in range(2)) \
        + E("rect", x=96, y=132, width=104, height=5, rx=2.5, fill=ACCENT, stroke=INK, stroke_width=1)
    under = "".join(_button(-74 + i*19.3, 136, 14, 10, i == 2) for i in range(8))
    # the keys, their far ends meeting the case
    keys = E("rect", x=-210, y=170, width=420, height=90, fill=IVORY, stroke=INK, stroke_width=2.6)
    n = 14
    for i in range(1, n):
        keys += P(f"M{f(-210 + i*30)} 170 V260", stroke=INK, sw=1.6)
    for i in range(n - 1):
        if i % 7 in BLACK_AFTER:
            keys += E("rect", x=f(-210 + (i + 1)*30 - 9), y=170, width=18, height=56, rx=2, fill=EBONY, stroke=INK,
                      stroke_width=1.6)
    art = case + screen + left + right + under + keys
    return f'<g transform="translate({f(x)} {f(y)}) scale({f(k)})">{art}</g>'


PIANO_PROPS: frozendict[str, Callable[..., Markup]] = frozendict(stage_piano=stage_piano, pedals=pedals,
                                                                 stage_panel=stage_panel)
