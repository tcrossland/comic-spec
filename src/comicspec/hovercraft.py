"""A hovercraft, three ways, each of our own design: `hovercraft`, seen from the side as a real one on its skirt
(`build: real`), as a plank with two fans, a battery and a steering stick (`build: plank`), or as a boat with a
fan on top (`build: boat`). Scene space is ~620 x 460, ground at y=425."""
lazy from collections.abc import Callable
from dataclasses import dataclass

from . import motion
from .collage import _hex, _number
from .geometry import INK, Markup, E, P, f, markup, shade
from .shore import choice, flag

BUILDS = ("real", "plank", "boat")
FACINGS = ("right", "left")
HULL, TRIM, GLASS, STEEL, SKIRT = "#EDE6D2", "#D2553B", "#9CC8E4", "#6B6F78", "#2F2F36"
WOOD, FAN, GLUE, CASE, CELL, LOW = "#B98A54", "#7FA6A0", "#A8D66B", "#3A3F47", "#6FCF6A", "#E0453A"
FOAM, FOAM_EDGE, AIR, WATER = "#FFFFFF", "#B9CFDA", "#DDEAF0", "#3F8FA6"
PAPER, CHALK = "#2B5C9E", "#EAF2FB"   # a blueprint's paper and its line
CELLS = 3
# a fall, in seconds: the plank is down at DOWN, and the splash has risen by SPLASH_BY
DOWN, SPLASH_BY = 1.6, 2.0


@dataclass(frozen=True)
class Pen:
    """What a build is drawn with: the line's colour, and whether fills are a blueprint's paper."""
    line: str = INK
    blueprint: bool = False

    def fill(self, colour: str) -> str:
        return PAPER if self.blueprint else colour

    def path(self, d: str, fill: str | None = None, sw: float = 2.2, **a: object) -> Markup:
        return P(d, fill="none" if fill is None else self.fill(fill), stroke=self.line, sw=sw, **a)

    def box(self, x: float, y: float, w: float, h: float, fill: str, rx: float = 0, sw: float = 2.2) -> Markup:
        return E("rect", x=f(x), y=f(y), width=f(w), height=f(h), rx=f(rx), fill=self.fill(fill), stroke=self.line,
                 stroke_width=sw)

    def marks(self, d: str, colour: str, sw: float = 1.4) -> Markup:
        """Lines drawn on a surface, in a colour of their own, or in the blueprint's line."""
        return P(d, stroke=self.line if self.blueprint else colour, sw=sw)


def _spray() -> Markup:
    """Spray round a hovercraft's skirt: puffs along the waterline, the largest streaming off behind."""
    puffs = ((-176, 22), (-150, 30), (-124, 24), (-96, 15), (-60, 11), (-22, 13), (18, 10), (56, 13), (92, 15),
             (120, 20), (142, 13))
    return "".join(E("circle", cx=x, cy=f(-r*.45), r=r, fill=FOAM, stroke=FOAM_EDGE, stroke_width=1.5) for x, r in puffs)


def _real(pen: Pen, hull: str, spray: bool) -> Markup:
    """A hovercraft on its skirt, bow to the right, its skirt's foot on y = 0: a cabin forward, a lift intake
    amidships, a ducted propeller on a pylon aft with two rudders behind it."""
    rudders = pen.box(-124, -110, 9, 58, TRIM, 2) + pen.box(-124, -76, 9, 4, shade(TRIM, .7), 0, 1.2)
    duct = (pen.box(-117, -114, 39, 66, shade(hull, .9), 9)
            + E("ellipse", cx=-78, cy=-81, rx=5, ry=30, fill=pen.fill("#3A3A44"), stroke=pen.line, stroke_width=1.8)
            + pen.marks("M-78 -108 V-54 M-82 -81 H-74", "#9AA0A8", 1.6))
    pylon = pen.box(-99, -50, 12, 18, STEEL)
    cabin = (pen.path("M10 -34 V-66 Q10 -72 18 -72 H70 Q80 -72 88 -60 L100 -34 Z", hull)
             + pen.path("M22 -64 H68 Q74 -64 79 -56 L84 -46 H22 Z", GLASS, 1.8) + pen.path("M48 -64 V-46", sw=1.6))
    intake = pen.path("M-44 -34 V-44 Q-22 -53 0 -44 V-34 Z", STEEL) + pen.marks("M-34 -45 V-35 M-22 -47 V-35 M-10 -45 V-35", "#3E4148")
    deck = pen.box(-120, -34, 240, 14, hull, 3) + pen.marks("M-118 -25 H118", TRIM, 4)
    skirt = (pen.path("M-118 -20 Q-128 0 -108 0 H108 Q128 0 118 -20 Z", SKIRT)
             + pen.marks(" ".join(f"M{x} -18 V-2" for x in range(-99, 100, 18)), "#55555F"))
    return rudders + duct + pylon + cabin + intake + deck + skirt + (_spray() if spray else "")


def _gauge(pen: Pen, charge: int) -> Markup:
    """The plank's battery: a case with three cells, `charge` of them lit, the last one red, and a red stroke
    across an empty one."""
    lit = LOW if charge == 1 else CELL
    cells = "".join(E("rect", x=-47 + 10*i, y=-37, width=7, height=11, fill=pen.fill(lit if i < charge else "#22252A"),
                      stroke=pen.line, stroke_width=1.2) for i in range(CELLS))
    slash = "" if charge else pen.marks("M-49 -24 L-19 -40", LOW, 2.6)
    return pen.box(-51, -41, 35, 19, CASE, 3) + pen.box(-16, -35, 4, 7, CASE, 1, 1.6) + cells + slash


def _plank(pen: Pen, wood: str, charge: int, falling: bool) -> Markup:
    """A plank with a fan under each end, stuck on with blobs of glue, a battery and a steering stick: the fans'
    feet on y = 0, their blades just under it. With charge left the fans blow down; `falling` adds the streaks it leaves above it."""
    board = pen.box(-86, -23, 172, 9, wood, 2) + pen.marks("M-70 -19 H-20 M4 -18 H60 M-40 -16 H10", shade(wood, .72))
    def fan(cx: float) -> tuple[Markup, Markup]:
        glue = pen.path(f"M{cx - 12} -11 q-5 -6 2 -9 q3 -6 9 -3 q7 -4 10 2 q7 3 2 10 z", GLUE, 1.8)
        blades = pen.box(cx - 17, 0, 34, 3, STEEL, 1.5, 1.4)
        drum = pen.box(cx - 24, -13, 48, 13, FAN, 3) + pen.marks(" ".join(f"M{cx + dx} -11 V-2" for dx in (-14, -5, 5, 14)), shade(FAN, .6))
        wind = P(f"M{cx - 12} 5 v13 M{cx} 5 v20 M{cx + 12} 5 v13", stroke=pen.line if pen.blueprint else AIR, sw=2.4) if charge else ""
        return blades + drum + wind, glue
    stick = (pen.path("M-4 -23 q4 -6 10 0 z", GLUE, 1.8) + P("M1 -25 L10 -62", stroke=pen.line, sw=5.4)
             + P("M1 -25 L10 -62", stroke=pen.fill(wood), sw=2.6)
             + E("circle", cx=10, cy=-65, r=6, fill=pen.fill(TRIM), stroke=pen.line, stroke_width=2))
    streaks = P("M-62 -58 v-36 M10 -84 v-40 M66 -58 v-36", stroke=pen.line, sw=2) if falling else ""
    (aft, aft_glue), (fore, fore_glue) = fan(-60), fan(60)
    return aft + fore + board + aft_glue + fore_glue + _gauge(pen, charge) + stick + streaks


def _boat(pen: Pen, hull: str) -> Markup:
    """A boat sitting in the water, its waterline on y = 0, bow to the right: a hull, a small cabin, and a fan
    hung from a post over the deck, blowing down on it."""
    body = pen.path("M-112 -30 H114 Q106 -4 86 13 H-92 Q-106 -6 -112 -30 Z", hull) + pen.marks("M-108 -22 H110", TRIM, 3)
    cabin = pen.box(26, -54, 46, 24, hull, 3) + pen.box(34, -48, 30, 10, GLASS, 1, 1.6)
    post = P("M-84 -30 V-108 H-22", stroke=pen.line, sw=6) + P("M-84 -30 V-108 H-22", stroke=pen.fill(STEEL), sw=3)
    drum = (pen.box(-50, -104, 48, 13, FAN, 3)
            + pen.marks(" ".join(f"M{x} -102 V-93" for x in (-40, -31, -21, -12)), shade(FAN, .6)))
    air = "".join(P(f"M{x} -84 V-46 M{x - 5} -53 L{x} -45 L{x + 5} -53", stroke=pen.line if pen.blueprint else AIR, sw=2.2)
                  for x in (-40, -26, -12))
    sea = P("M-150 0 q10 -6 20 0 t20 0 t20 0 t20 0 t20 0 t20 0 t20 0 t20 0 t20 0 t20 0 t20 0 t20 0 t20 0 t20 0 t20 0",
            stroke=pen.line if pen.blueprint else WATER, sw=2.2)
    return post + body + cabin + drum + air + sea


def _splash() -> Markup:
    """Where a plank went in: two rings on the water and a crown of drops."""
    rings = (E("ellipse", cx=0, cy=0, rx=46, ry=8, fill="none", stroke=FOAM, stroke_width=3)
             + E("ellipse", cx=0, cy=0, rx=24, ry=4.5, fill=FOAM, stroke=FOAM_EDGE, stroke_width=1.5))
    crown = P("M-20 -4 Q-26 -30 -36 -40 M-7 -6 Q-8 -34 -12 -52 M7 -6 Q9 -34 14 -50 M20 -4 Q28 -28 38 -36", stroke=FOAM, sw=4)
    return rings + crown


def _whole(key: str, v: object, lo: int, hi: int) -> int:
    """A whole number from lo to hi: not a bool, text, a fraction, nan or inf."""
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi or v != int(v):
        raise ValueError(f"hovercraft: {key} must be a whole number from {lo} to {hi}, not {v!r}")
    return int(v)


def hovercraft(x: float = 310, y: float = 425, s: float = 1, build: str = "real", facing: str = "right",
               tilt: float = 0, color: str | None = None, spray: bool = False, charge: int = CELLS,
               fall: bool = False, drop: float = 150, blueprint: bool = False) -> Markup:
    """A hovercraft seen from the side, about 240 wide at `s` 1, centred on x with its foot on y, its bow to
    `facing`, turned `tilt` degrees about that foot, bow down when positive. `build: real` is one on its skirt, a
    cabin forward and a ducted propeller aft, with `spray: true` in a cloud of spray; `plank` is a plank with a
    fan under each end, a steering stick, and a battery showing `charge` cells of three, its fans blowing while
    any is left; `boat` is a boat in the water, its waterline on y, with a fan hung over its deck blowing down.
    `color` is the hull's colour, or the plank's. `blueprint: true` draws any of them as a white line on
    blueprint paper (#2B5C9E), for a `plain` background of that colour. With `fall: true` a plank drops `drop`
    down the scene within 2 s and goes under, leaving a splash; a PNG shows it before it falls, streaks above
    it. Each is our own design: no maker's, game's or company's design, name or livery."""
    x, y = _number("hovercraft", "x", x, -10000, 10000), _number("hovercraft", "y", y, -10000, 10000)
    s, tilt = _number("hovercraft", "s", s, .05, 20), _number("hovercraft", "tilt", tilt, -180, 180)
    build, facing = choice("hovercraft", "build", build, BUILDS), choice("hovercraft", "facing", facing, FACINGS)
    spray, fall, blueprint = flag("hovercraft", "spray", spray), flag("hovercraft", "fall", fall), flag("hovercraft", "blueprint", blueprint)
    charge, drop = _whole("charge", charge, 0, CELLS), _number("hovercraft", "drop", drop, 0, 4000)
    hull = _hex("hovercraft", "color", (WOOD if build == "plank" else HULL) if color is None else color)
    if fall and build != "plank":
        raise ValueError(f"hovercraft: fall needs build: plank, the one that flies, not build: {build}")
    if spray and build != "real":
        raise ValueError(f"hovercraft: spray needs build: real, the one on a skirt, not build: {build}")
    pen = Pen(CHALK, True) if blueprint else Pen()
    art = (_real(pen, hull, spray) if build == "real" else _plank(pen, hull, charge, fall) if build == "plank"
           else _boat(pen, hull))
    turn = tilt if facing == "right" else -tilt
    craft = markup(t'<g transform="rotate({f(turn)}) scale({f(-s if facing == "left" else s)} {f(s)})">{art}</g>')
    splash = ""
    if fall:
        d = f(drop)
        sink = motion.transform("translate", ("0 0", f"0 {f(drop*.1)}", f"0 {f(drop*.4)}", f"0 {d}"), DOWN, hold=True)
        gone = motion.animate("opacity", ("1",)*7 + ("0",), DOWN, hold=True)   # under at the end of the fall
        craft = markup(t'<g>{craft}{sink}{gone}</g>')
        risen = motion.animate("opacity", ("0",)*4 + ("1",), SPLASH_BY, hold=True)   # nothing until the plank is down
        splash = markup(t'<g transform="translate(0 {d}) scale({f(s)})" opacity="0">{_splash()}{risen}</g>')
    return markup(t'<g transform="translate({f(x)} {f(y)})">{craft}{splash}</g>')


HOVERCRAFT_PROPS: frozendict[str, Callable[..., Markup]] = frozendict(hovercraft=hovercraft)
