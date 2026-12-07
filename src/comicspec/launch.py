"""A launch site's prop, of our own design, with no company's name, logo or livery: `launch_tower`, a lattice tower
whose two arms catch a returning rocket out of the air. Scene space is ~620 x 460, ground at y=425."""
lazy from collections.abc import Callable

from . import motion
from .collage import _hex, _number
from .geometry import INK, Markup, E, P, f, markup, poly, shade
from .shore import choice, flag

GROUND = 425
TOWER, HULL = "#5E7F86", "#F1E9D6"   # the lattice's blue-grey and the rocket's cream, by default
ARM, TRIM, GLASS, STEEL = "#D9A441", "#D2553B", "#9CC8E4", "#6B6F78"   # the arms, the rocket's nose and fins, its porthole, the mount
FLAME, HOT = "#F2A03A", "#FBE7A0"
SHIPS = ("none", "coming", "caught")
TOWER_SIDES = ("right", "left")
# the tower as drawn, standing on y = 0 and centred on x = 0, its arms reaching right: its height, the height the
# arms leave it at, their pivot and length, the rocket's middle and half-width, and the arms' angle open and shut
H, ARM_Y, PIVOT, REACH, SHIP_X, SHIP_R, OPEN, SHUT = 330, -205, 24, 132, 118, 19, 22, 7
# a catch, in seconds: the rocket is down at DESCENT, the arms shut by SHUT_BY and the flame out by OUT_BY. Each
# runs from 0, waiting on its first value, so a click on the panel starts all three over together
DESCENT, SHUT_BY, OUT_BY = 3.0, 3.3, 3.6


def _lattice(color: str) -> Markup:
    """The tower: two legs with a zigzag of braces between them, a cap, a mast, and the carriage the arms ride on."""
    dark = shade(color, .7)
    body = E("rect", x=-15, y=-H, width=30, height=H, fill=color, stroke=INK, stroke_width=2.2)
    braces = P(" ".join(f"M-15 {-y} L15 {-y - 15} L-15 {-y - 30}" for y in range(0, H - 29, 30)), stroke=dark, sw=2)
    girders = P(" ".join(f"M-15 {-y} H15" for y in range(30, H, 30)), stroke=dark, sw=1.4)
    cap = (E("rect", x=-20, y=-H - 12, width=40, height=14, fill=dark, stroke=INK, stroke_width=2.2)
           + P(f"M0 {-H - 12} V{-H - 44}", sw=2.4) + E("circle", cx=0, cy=-H - 46, r=3, fill=TRIM, stroke=INK, stroke_width=1.4))
    foot = E("rect", x=-26, y=-10, width=52, height=10, fill=dark, stroke=INK, stroke_width=2.2)
    return body + braces + girders + cap + foot


def _mount() -> Markup:
    """The launch mount under the arms: a low table on four legs."""
    legs = P(f"M{SHIP_X - 30} 0 V-30 M{SHIP_X - 12} 0 V-30 M{SHIP_X + 12} 0 V-30 M{SHIP_X + 30} 0 V-30", stroke=INK, sw=5.4) + \
           P(f"M{SHIP_X - 30} 0 V-30 M{SHIP_X - 12} 0 V-30 M{SHIP_X + 12} 0 V-30 M{SHIP_X + 30} 0 V-30", stroke=STEEL, sw=2.6)
    return legs + E("rect", x=SHIP_X - 38, y=-42, width=76, height=13, rx=2, fill=STEEL, stroke=INK, stroke_width=2.2)


def _arm(angle: float, near: bool, closing: Markup) -> Markup:
    """One arm, drawn level and turned `angle` degrees about its pivot: a tapered beam with a truss's marks and a
    pad where it meets the rocket. The near arm is the lighter."""
    fill = ARM if near else shade(ARM, .78)
    tip = PIVOT + REACH
    beam = P(poly([(PIVOT, ARM_Y - 6.5), (tip, ARM_Y - 3.5), (tip, ARM_Y + 3.5), (PIVOT, ARM_Y + 6.5)]), fill=fill, sw=2.2)
    marks = P(" ".join(f"M{PIVOT + x} {ARM_Y - 4} l8 8" for x in range(10, REACH - 50, 16)), stroke=shade(fill, .72), sw=1.4)
    pad = E("rect", x=SHIP_X - 26, y=f(ARM_Y - 5.5), width=52, height=11, rx=2, fill=shade(fill, .62), stroke=INK, stroke_width=1.6)
    return markup(t'<g transform="rotate({f(angle)} {PIVOT} {ARM_Y})">{beam}{marks}{pad}{closing}</g>')


def _ship(hull: str, lit: bool, out: Markup) -> Markup:
    """The rocket where the arms hold it, their height just under its shoulders: a cream hull with a rounded nose,
    a band, a porthole and two fins, and with `lit` a flame under it."""
    x, r, top, base = SHIP_X, SHIP_R, ARM_Y - 44, ARM_Y + 106
    flame = ""
    if lit:
        flame = (P(f"M{x - 13} {base + 4} Q{x - 16} {base + 40} {x} {base + 74} Q{x + 16} {base + 40} {x + 13} {base + 4}Z",
                   fill=FLAME, sw=2)
                 + P(f"M{x - 6} {base + 5} Q{x - 8} {base + 26} {x} {base + 44} Q{x + 8} {base + 26} {x + 6} {base + 5}Z",
                     fill=HOT, stroke="none", sw=0))
        flame = markup(t'<g>{flame}{out}</g>')
    fins = "".join(P(poly([(x + d*r, base - 44), (x + d*(r + 15), base + 4), (x + d*r, base - 4)]), fill=TRIM, sw=2.2)
                   for d in (-1, 1))
    bell = P(poly([(x - 11, base), (x + 11, base), (x + 14, base + 8), (x - 14, base + 8)]), fill=STEEL, sw=2)
    body = P(f"M{x - r} {base} V{ARM_Y - 6} Q{x - r} {top + 8} {x} {top} Q{x + r} {top + 8} {x + r} {ARM_Y - 6} V{base}Z",
             fill=hull, sw=2.4)
    nose = P(f"M{x - r + 3.4} {ARM_Y - 22} Q{x - r + 6} {top + 8} {x} {top} Q{x + r - 6} {top + 8} {x + r - 3.4} {ARM_Y - 22}Z",
             fill=TRIM, sw=2)
    band = E("rect", x=x - r, y=ARM_Y + 40, width=2*r, height=10, fill=TRIM, stroke=INK, stroke_width=1.6)
    port = E("circle", cx=x, cy=ARM_Y + 22, r=6.5, fill=GLASS, stroke=INK, stroke_width=2)
    shadow = P(f"M{x + r - 6} {ARM_Y - 4} V{base - 3}", stroke=shade(hull, .82), sw=5)
    return flame + bell + fins + body + shadow + nose + band + port


def launch_tower(x: float = 310, y: float = GROUND, h: float = 330, side: str = "right", ship: str = "none",
                 drop: float = 110, catch: bool = False, color: str = TOWER, hull: str = HULL) -> Markup:
    """A launch tower standing on y and centred on x, `h` high to its cap: a lattice of `color` with two arms
    reaching to `side`, seen from the side as a pair of chopsticks, and a launch mount under them. `ship: coming`
    puts a rocket of `hull` between the open arms, `drop` above where they would hold it, its engine lit;
    `caught` shuts the arms on it, the flame out; `none`, the default, leaves the arms open and empty. With
    `catch: true` a rocket that is coming comes down and the arms shut on it, within 4 s, and it stays caught;
    a PNG shows it coming. The design is our own: it carries no company's name, logo or livery."""
    x, y = _number("launch_tower", "x", x, -10000, 10000), _number("launch_tower", "y", y, -10000, 10000)
    h = _number("launch_tower", "h", h, 10, 4000)
    side, ship = choice("launch_tower", "side", side, TOWER_SIDES), choice("launch_tower", "ship", ship, SHIPS)
    drop, catch = _number("launch_tower", "drop", drop, 0, 4000), flag("launch_tower", "catch", catch)
    tower, hull = _hex("launch_tower", "color", color), _hex("launch_tower", "hull", hull)
    if catch and ship != "coming":
        raise ValueError(f"launch_tower: catch needs ship: coming, a rocket to bring down, not ship: {ship}")
    angle = SHUT if ship == "caught" else OPEN
    def closing(a: float) -> Markup:
        if not catch:
            return ""
        still, shut = f"{f(a)} {PIVOT} {ARM_Y}", f"{f(a*SHUT/OPEN)} {PIVOT} {ARM_Y}"
        return motion.transform("rotate", (still,)*4 + (shut,), SHUT_BY, hold=True)   # open for three quarters, then shut
    rocket = ""
    if ship != "none":
        up = drop if ship == "coming" else 0
        fall = out = ""
        if catch:
            fall = motion.transform("translate", (f"0 {f(-up)}", f"0 {f(-up*.4)}", f"0 {f(-up*.12)}", "0 0"), DESCENT, hold=True)
            out = motion.animate("opacity", ("1",)*8 + ("0",), OUT_BY, hold=True)   # lit until the last eighth
        rocket = markup(t'<g transform="translate(0 {f(-up)})">{_ship(hull, ship == "coming", out)}{fall}</g>')
    carriage = E("rect", x=11, y=ARM_Y - 24, width=20, height=48, rx=2, fill=shade(tower, .6), stroke=INK, stroke_width=2.2)
    art = _mount() + _lattice(tower) + _arm(-angle, False, closing(-angle)) + rocket + _arm(angle, True, closing(angle)) + carriage
    k = h/H
    return f'<g transform="translate({f(x)} {f(y)}) scale({f(-k if side == "left" else k)} {f(k)})">{art}</g>'


LAUNCH_PROPS: frozendict[str, Callable[..., Markup]] = frozendict(launch_tower=launch_tower)
