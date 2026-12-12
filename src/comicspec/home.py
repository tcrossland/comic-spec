"""A home at Christmas: the `living_room` background, and the `fir_tree`, `cat` and `sofa` props. Scene space is
~620 x 460, ground at y=425."""
import math
lazy from collections.abc import Callable
from typing import Literal

from .collage import _hex, _number
from .geometry import INK, Markup, E, P, f, mix, poly, shade

SW = 620
GROUND = 425

# the room's own colours: its wall and boards by default, the paintwork, the hall beyond the door, the night outside
WALL, BOARDS, PAINT, HALL, NIGHT = "#EADFC8", "#B98B5E", "#FBF8F0", "#5A5560", "#2B3554"
# the tree's: its needles by default, its trunk, pot and net, and what it is dressed in (the red one `noir` keeps)
FIR, TRUNK, POT, NET, STAR = "#2F7D4F", "#7A5232", "#B5372E", "#F4F1EC", "#F2C230"
BAUBLES = ("#D8262B", "#F2C230", "#4A7CC2")
# the cat's: a ginger coat by default, its eyes, and the pink of its nose and tongue
COAT, EYE, PINK = "#D9893B", "#CFE07A", "#E88FA0"

STATES = ("bare", "dressed", "netted", "fallen")
POSES = ("sit", "crouch", "wash")
FACINGS = ("right", "left")
State = Literal["bare", "dressed", "netted", "fallen"]
Pose = Literal["sit", "crouch", "wash"]
Facing = Literal["right", "left"]


def _bool(name: str, key: str, v: object) -> bool:
    if not isinstance(v, bool):
        raise ValueError(f"{name}: {key} must be true or false, not {v!r}")
    return v


def _one_of(name: str, key: str, v: object, names: tuple[str, ...]) -> str:
    if not isinstance(v, str) or v not in names:
        raise ValueError(f"{name}: {key} must be one of {', '.join(names)}, not {v!r}")
    return v


# ---------------- living room ----------------
def _snow(x0: float, y0: float, w: float, h: float, n: int = 16) -> Markup:
    """Flakes falling past a window, placed by the golden angle so they never line up."""
    return "".join(E("circle", cx=f(x0 + 6 + (i*.618034 % 1)*(w - 12)), cy=f(y0 + 6 + (i*.381966*2.7 % 1)*(h - 12)),
                     r=f(1.2 + i % 3*.5), fill="#FFFFFF", opacity=".9") for i in range(n))


def living_room(wall: str = WALL, floor: str = BOARDS, door: bool = True, window: bool = True, door_x: float = 96,
                window_x: float = 490) -> Markup:
    """A living room on a winter night: a plain wall, an open doorway onto a dark hall centred on `door_x`, a
    window with snow falling past it centred on `window_x`, its sill deep enough to sit a cat on (its top at
    y = 262), a skirting board and a floor of bare boards. `door: false` and `window: false` leave each off."""
    wall, floor = _hex("living_room", "wall", wall), _hex("living_room", "floor", floor)
    door, window = _bool("living_room", "door", door), _bool("living_room", "window", window)
    dx = _number("living_room", "door_x", door_x, -10000, 10000) - 96
    wx = _number("living_room", "window_x", window_x, -10000, 10000) - 490
    s = [E("rect", x=-400, y=-200, width=SW + 800, height=GROUND + 200, fill=wall)]
    if window:
        s.append(f'<g transform="translate({f(wx)} 0)">'
                 + E("rect", x=420, y=110, width=140, height=152, fill=NIGHT, stroke=INK, stroke_width=2.2)
                 + _snow(420, 110, 140, 152)
                 + P("M490 110 V262 M420 186 H560", stroke=PAINT, sw=5) + P("M490 110 V262 M420 186 H560", sw=1.2)
                 + E("rect", x=420, y=110, width=140, height=152, fill="none", stroke=PAINT, stroke_width=7)
                 + E("rect", x=416, y=106, width=148, height=160, fill="none", stroke=INK, stroke_width=2)
                 + E("rect", x=406, y=262, width=168, height=10, rx=2, fill=PAINT, stroke=INK, stroke_width=2)
                 + "</g>")
    s.append(E("rect", x=-400, y=GROUND - 12, width=SW + 800, height=12, fill=PAINT, stroke=INK, stroke_width=1.6)
             + E("rect", x=-400, y=GROUND, width=SW + 800, height=300, fill=floor)
             + "".join(P(f"M-400 {y} H{SW + 400}", stroke=shade(floor, .8), sw=1.4) for y in (441, 462, 490, 526, 572))
             + P(f"M-400 {GROUND} H{SW + 400}", sw=2.2))
    if door:
        s.append(f'<g transform="translate({f(dx)} 0)">'
                 + E("rect", x=30, y=112, width=132, height=GROUND - 112, fill=PAINT, stroke=INK, stroke_width=2.2)
                 + E("rect", x=42, y=124, width=108, height=GROUND - 124, fill=HALL, stroke=INK, stroke_width=2)
                 + P(poly([(42, GROUND), (150, GROUND), (150, GROUND - 14), (42, GROUND - 6)]), fill=shade(floor, .6),
                     stroke="none", sw=0)
                 + "</g>")
    return "".join(s)


# ---------------- fir tree ----------------
# the tree standing on y = 0, its trunk on x = 0 and its tip at y = -250: four tiers of boughs, each (base, apex,
# half-width), over a trunk in a pot
TIERS = ((-40, -140, 76), (-98, -186, 60), (-150, -224, 44), (-196, -250, 27))
HANG = ((-48, -52, 0), (6, -48, 1), (50, -54, 2), (-30, -108, 1), (30, -110, 0), (-18, -160, 2), (20, -162, 1),
        (0, -204, 0))   # where the baubles hang, and which colour each is
LOOSE = ((300, 10, 0), (330, 34, 1), (-30, 6, 2), (-64, 26, 1), (368, 4, 0))   # where they roll to when it falls


def _tier(base: float, apex: float, hw: float, fill: str) -> Markup:
    """One tier of boughs: a triangle from `apex` down to `base`, its lower edge hanging in points."""
    n = 5
    xs = [hw - 2*hw*i/n for i in range(n + 1)]
    edge = " ".join(f"Q{f((a + b)/2)} {f(base - 12)} {f(b)} {f(base + (4 if 0 < i + 1 < n else 0))}"
                    for i, (a, b) in enumerate(zip(xs, xs[1:])))
    return P(f"M0 {f(apex)} L{f(hw)} {f(base)} {edge}Z", fill=fill, sw=2.2)


def _bauble(x: float, y: float, color: str) -> Markup:
    return (E("circle", cx=f(x), cy=f(y), r=6, fill=color, stroke=INK, stroke_width=1.4)
            + E("circle", cx=f(x - 2), cy=f(y - 2), r=1.6, fill="#FFFFFF", opacity=".8"))


def _star(x: float, y: float, r: float) -> Markup:
    pts = [(x + (r if i % 2 == 0 else r*.45)*math.sin(i*math.pi/5), y - (r if i % 2 == 0 else r*.45)*math.cos(i*math.pi/5))
           for i in range(10)]
    return P(poly(pts), fill=STAR, sw=1.6)


def _standing(color: str, dressed: bool, star: bool) -> Markup:
    pot = (E("rect", x=-6, y=-46, width=12, height=24, fill=TRUNK, stroke=INK, stroke_width=1.8)
           + P(poly([(-20, -24), (20, -24), (15, 0), (-15, 0)]), fill=POT, sw=2.2)
           + E("rect", x=-23, y=-28, width=46, height=8, rx=2, fill=shade(POT, .86), stroke=INK, stroke_width=1.8))
    boughs = "".join(_tier(base, apex, hw, shade(color, .8 + .07*i)) for i, (base, apex, hw) in enumerate(TIERS))
    if not dressed:
        return pot + boughs
    swags = "".join(P(f"M{f(-hw*.62)} {f(base - 34)} Q0 {f(base - 6)} {f(hw*.62)} {f(base - 34)}", stroke=STAR, sw=2.4)
                    for base, _, hw in TIERS[:3])
    return (pot + boughs + swags + "".join(_bauble(x, y, BAUBLES[c]) for x, y, c in HANG)
            + (_star(0, -254, 15) if star else ""))


def _netted(color: str) -> Markup:
    """The tree as it is sold: its boughs bound up in a net, the cut trunk showing below."""
    def half(y: float) -> float:   # the bundle's half-width at y: a point at the tip, widest low down
        t = (y + 250)/226
        return 4 + 30*math.sin(math.pi*t**.75)**.8
    ys = [-250 + 226*i/14 for i in range(15)]
    outline = [(half(y), y) for y in ys] + [(-half(y), y) for y in reversed(ys)]
    bundle = P(poly(outline), fill=shade(color, .9), sw=2.2)
    net = "".join(P(f"M{f(-half(y))} {f(y)} L0 {f(y + 9)} L{f(half(y))} {f(y)}", stroke=NET, sw=1.2, opacity=".75")
                  for y in ys[2:-1])
    stub = (E("rect", x=-6, y=-26, width=12, height=26, fill=TRUNK, stroke=INK, stroke_width=1.8)
            + E("ellipse", cx=0, cy=0, rx=6, ry=2.4, fill=mix(TRUNK, "#FFFFFF", .45), stroke=INK, stroke_width=1.2))
    return stub + bundle + net


def fir_tree(x: float = 310, y: float = GROUND, s: float = 1, state: State = "dressed", rot: float = 0,
             color: str = FIR) -> Markup:
    """A Christmas tree a little taller than a figure at `s` 1, its trunk standing on (x, y) and the whole turned
    `rot` degrees clockwise about that point. `state: bare` is the tree in its pot; `dressed`, the default, hangs
    baubles and swags of tinsel on it and tops it with a star; `netted` binds it up in a net as it is sold, with
    no pot, to be carried; `fallen` lays the dressed tree on its side, its tip to the right, the star gone and
    five baubles rolled off across the floor."""
    x, y = _number("fir_tree", "x", x, -10000, 10000), _number("fir_tree", "y", y, -10000, 10000)
    k = _number("fir_tree", "s", s, .05, 10)
    rot = _number("fir_tree", "rot", rot, -360, 360)
    which, color = _one_of("fir_tree", "state", state, STATES), _hex("fir_tree", "color", color)
    if which == "netted":
        art = _netted(color)
    elif which == "fallen":
        art = (f'<g transform="translate(24 -22) rotate(86)">{_standing(color, True, False)}</g>'
               + "".join(_bauble(bx, by, BAUBLES[c]) for bx, by, c in LOOSE)
               + f'<g transform="translate(292 40) rotate(24)">{_star(0, 0, 15)}</g>')
    else:
        art = _standing(color, which == "dressed", True)
    return f'<g transform="translate({f(x)} {f(y)}) rotate({f(rot)}) scale({f(k)})">{art}</g>'


# ---------------- cat ----------------
# the cat on y = 0, facing right, its body centred on x = 0: about 66 tall sitting, ears included


def _tail(d: str, color: str) -> Markup:
    return P(d, stroke=INK, sw=10) + P(d, stroke=color, sw=6.4)


def _head(cx: float, cy: float, color: str, eyes: str, flat: bool = False) -> Markup:
    """The head, r 14 round (cx, cy), turned a little to the right: its ears (laid `flat` and back for a cat about to
    pounce), stripes, eyes (`open`, `wide` or `closed`), nose, mouth and whiskers."""
    pale, dark = mix(color, "#FFFFFF", .6), shade(color, .62)
    if flat:
        ears = [[(-12, -6), (-22, -14), (-6, -12)], [(6, -12), (20, -17), (13, -5)]]
    else:
        ears = [[(-12, -6), (-10, -25), (0, -12)], [(2, -13), (12, -25), (13, -5)]]
    s = "".join(P(poly([(cx + x, cy + y) for x, y in ear]), fill=color, sw=2) for ear in ears)
    s += E("circle", cx=f(cx), cy=f(cy), r=14, fill=color, stroke=INK, stroke_width=2.2)
    s += E("ellipse", cx=f(cx + 3), cy=f(cy + 6), rx=7.5, ry=5.5, fill=pale)
    s += "".join(P(f"M{f(cx + x)} {f(cy - 13)} V{f(cy - 8)}", stroke=dark, sw=1.8) for x in (-3, 1, 5))
    for ex in (-3.5, 8):
        if eyes == "closed":
            s += P(f"M{f(cx + ex - 3)} {f(cy - 2)} q3 3 6 0", sw=1.6)
        else:
            r = 4.4 if eyes == "wide" else 3.2
            s += E("ellipse", cx=f(cx + ex), cy=f(cy - 2), rx=f(r*.86), ry=f(r), fill=EYE, stroke=INK, stroke_width=1.2)
            s += E("ellipse", cx=f(cx + ex + .6), cy=f(cy - 2), rx=f(r*.62 if eyes == "wide" else 1), ry=f(r*.72),
                   fill=INK)
    s += P(poly([(cx + 1.4, cy + 3.4), (cx + 5, cy + 3.4), (cx + 3.2, cy + 5.6)]), fill=PINK, sw=.8)
    s += P(f"M{f(cx + 3.2)} {f(cy + 5.6)} q-2.4 3 -4.6 1 M{f(cx + 3.2)} {f(cy + 5.6)} q2.4 3 4.6 1", sw=1.2)
    s += P(f"M{f(cx - 5)} {f(cy + 5)} l-11 -2 M{f(cx - 5)} {f(cy + 7)} l-11 2 M{f(cx + 11)} {f(cy + 5)} l10 -2 "
           f"M{f(cx + 11)} {f(cy + 7)} l10 2", sw=.8)
    return s


def _sitting(color: str, washing: bool) -> Markup:
    pale, dark = mix(color, "#FFFFFF", .6), shade(color, .62)
    tail = _tail("M-14 -6 C-34 -4 -38 -18 -30 -30", color)
    body = P("M-19 0 C-26 -22 -12 -46 3 -46 C15 -46 19 -24 17 0Z", fill=color, sw=2.2)
    chest = P("M4 -38 C12 -32 13 -16 10 -4 C4 -10 1 -28 4 -38Z", fill=pale, stroke="none", sw=0)
    stripes = "".join(P(f"M{f(-17 + i*1.5)} {f(-14 - 8*i)} q5 -2 8 2", stroke=dark, sw=1.8) for i in range(3))
    haunch = P("M-17 -2 C-16 -16 -4 -20 2 -8", sw=1.6)
    legs = P("M6 -20 V-2 M13 -20 V-2", sw=1.4) + "".join(
        E("ellipse", cx=cx, cy=-2.5, rx=5, ry=3, fill=pale, stroke=INK, stroke_width=1.4) for cx in (5, 13))
    if not washing:
        return tail + body + chest + stripes + haunch + legs + _head(7, -54, color, "open")
    # one forepaw lifted to the mouth, the head bowed to it and the tongue out
    paw = (P("M11 -22 C17 -28 19 -34 17 -41", stroke=INK, sw=8.4)
           + P("M11 -22 C17 -28 19 -34 17 -41", stroke=color, sw=5.4)
           + E("ellipse", cx=17, cy=-42, rx=4.6, ry=3.6, fill=pale, stroke=INK, stroke_width=1.4))
    one_leg = P("M6 -20 V-2", sw=1.4) + E("ellipse", cx=5, cy=-2.5, rx=5, ry=3, fill=pale, stroke=INK, stroke_width=1.4)
    head = f'<g transform="rotate(14 7 -52)">{_head(7, -54, color, "closed")}</g>'
    tongue = E("ellipse", cx=14.5, cy=-45.5, rx=2, ry=3, fill=PINK, stroke=INK, stroke_width=.8,
               transform="rotate(-30 14.5 -45.5)")
    return tail + body + chest + stripes + haunch + one_leg + head + tongue + paw


def _crouching(color: str) -> Markup:
    """Low on its belly, haunches up and head down, eyes wide, ears back and the tail held out straight behind."""
    pale, dark = mix(color, "#FFFFFF", .6), shade(color, .62)
    tail = _tail("M-36 -14 C-54 -12 -62 -6 -74 -11", color)
    body = P("M-40 0 C-47 -28 -22 -36 -4 -27 C10 -22 22 -20 24 -8 L24 0Z", fill=color, sw=2.2)
    stripes = "".join(P(f"M{f(-30 + 10*i)} {f(-31 + 2.4*i)} q3 5 1 10", stroke=dark, sw=1.8) for i in range(4))
    haunch = P("M-38 -2 C-36 -18 -22 -22 -16 -6", sw=1.6)
    paws = "".join(E("ellipse", cx=cx, cy=-2.5, rx=6, ry=3, fill=pale, stroke=INK, stroke_width=1.4)
                   for cx in (26, 37))
    return tail + body + stripes + haunch + _head(30, -17, color, "wide", flat=True) + paws


def cat(x: float = 310, y: float = GROUND, s: float = 1, pose: Pose = "sit", facing: Facing = "right",
        color: str = COAT) -> Markup:
    """A cat on the floor (or a sill, or a fallen tree) at (x, y), about a quarter of a figure's height at `s` 1,
    its coat `color` with darker stripes and a pale chest and muzzle. `pose: sit`, the default, sits upright and
    watches; `crouch` is flat on its belly with wide eyes, ears back and its tail straight out, about to pounce;
    `wash` sits licking a lifted forepaw, eyes shut. `facing` turns it `right` (the default) or `left`."""
    x, y = _number("cat", "x", x, -10000, 10000), _number("cat", "y", y, -10000, 10000)
    k = _number("cat", "s", s, .05, 20)
    how, way = _one_of("cat", "pose", pose, POSES), _one_of("cat", "facing", facing, FACINGS)
    color = _hex("cat", "color", color)
    art = _crouching(color) if how == "crouch" else _sitting(color, how == "wash")
    return f'<g transform="translate({f(x)} {f(y)}) scale({f(-k if way == "left" else k)} {f(k)})">{art}</g>'


# ---------------- sofa ----------------
SOFA = "#B0603A"   # a rust-red sofa by default


def sofa(x: float = 310, w: float = 300, seat: float = 384, back: float = 290, cushions: int = 2,
         color: str = SOFA) -> Markup:
    """A sofa seen from the front, `w` wide and centred on `x`, on short feet on the floor: a back of `cushions`
    cushions (1 to 4) whose top is at `back`, the same number of seat cushions whose top is at `seat`, and a
    padded arm at each end. Put it in `under`: the default seat takes a figure at `s` 1 with `legs: sit` on the
    ground at 425, its hips over a seat cushion."""
    x, w = _number("sofa", "x", x, -10000, 10000), _number("sofa", "w", w, 120, 2000)
    seat, back = _number("sofa", "seat", seat, -10000, GROUND - 40), _number("sofa", "back", back, -10000, 10000)
    if back > seat - 30:
        raise ValueError(f"sofa: back must be at least 30 above the seat (seat {seat:g}), not {back:g}")
    if isinstance(cushions, bool) or not isinstance(cushions, int) or not 1 <= cushions <= 4:
        raise ValueError(f"sofa: cushions must be a whole number from 1 to 4, not {cushions!r}")
    color = _hex("sofa", "color", color)
    dark, deep = shade(color, .82), shade(color, .68)
    arm = 34                              # each arm's width
    x0, x1 = x - w/2, x + w/2             # the sofa's outer edges
    i0, i1 = x0 + arm, x1 - arm           # between the arms
    foot = GROUND - 12                    # the underside of its base, on short feet
    cw = (i1 - i0)/cushions
    s = [E("rect", x=f(x0 + 18), y=f(foot), width=10, height=12, fill=INK),
         E("rect", x=f(x1 - 28), y=f(foot), width=10, height=12, fill=INK),
         # the frame behind the back cushions, and the base below the seat
         E("rect", x=f(i0 - 6), y=f(back - 8), width=f(i1 - i0 + 12), height=f(seat - back + 8), rx=14, fill=deep,
           stroke=INK, stroke_width=2.2),
         E("rect", x=f(x0 + 4), y=f(seat + 14), width=f(w - 8), height=f(foot - seat - 14), rx=4, fill=dark,
           stroke=INK, stroke_width=2.2)]
    s += [E("rect", x=f(i0 + i*cw + 2), y=f(back), width=f(cw - 4), height=f(seat - back + 4), rx=12, fill=color,
            stroke=INK, stroke_width=2) for i in range(cushions)]
    s += [E("rect", x=f(i0 + i*cw), y=f(seat - 4), width=f(cw), height=22, rx=8, fill=mix(color, "#FFFFFF", .08),
            stroke=INK, stroke_width=2) for i in range(cushions)]
    s += [E("rect", x=f(ax), y=f(seat - 36), width=arm, height=f(foot - seat + 36), rx=14, fill=color, stroke=INK,
            stroke_width=2.2) for ax in (x0, i1)]
    s += [P(f"M{f(ax + 8)} {f(seat - 26)} Q{f(ax + arm/2)} {f(seat - 32)} {f(ax + arm - 8)} {f(seat - 26)}",
            stroke=dark, sw=1.6) for ax in (x0, i1)]   # the roll of each arm's top
    return "".join(s)


HOME_PROPS: frozendict[str, Callable[..., Markup]] = frozendict(fir_tree=fir_tree, cat=cat, sofa=sofa)
