"""A city at night, of our own design and in a genre's manner only, with no film's or maker's signs, vehicles or
skyline: the `city` background (towers with lit windows over a wet street), the `neon` prop, a sign of glowing
tubes lettered with the strip's own words, the `skycar`, a flying car on four electric fans, and `origami`, a
folded paper animal. Its neon inks are here, where the `cyberpunk` style finds the colours
it keeps. Scene space is ~620 x 460, ground at y=425."""
import html as _html
import random
lazy from collections.abc import Callable

from .collage import _hex, _number
from .geometry import INK, Markup, Point, E, P, f, markup, mix, poly, shade
from .lettering import DISPLAY
from .shore import choice, flag
from .street import LAMP, LIT

GROUND = 425
# the neon tubes' inks: magenta, cyan, amber and acid green. `cyberpunk` keeps each as it is
MAGENTA, CYAN, AMBER, ACID = "#FF2E9A", "#22E0F0", "#FFB52E", "#B6FF3C"
NEONS: tuple[str, ...] = (MAGENTA, CYAN, AMBER, ACID)
NEON_NAMES = frozendict(magenta=MAGENTA, cyan=CYAN, amber=AMBER, acid=ACID)
WHITE = "#FFFFFF"

# ---------------- the city ----------------
# The tones are chosen for `cyberpunk` as well as for colour: the sky and the far towers fall to its ink, the
# sky's glow, the near towers and the pavement to its deep indigo, so the far towers stand against the glow and
# the near ones against them.
SKY, GLOW, FAR, NEAR, PAVEMENT, ROAD, GLASS = "#0B0D1C", "#3B3470", "#14172B", "#2E3566", "#3F4678", "#12142A", "#0C0E1E"
LEFT, RIGHT, SKY_TOP, DEEP = -700, 1320, -500, 760   # as far as a page-wide panel sees at zoom 0.65, its camera near x 310
BASE, KERB = 392, 446    # where the towers meet the pavement, and the pavement the road
WINDOW_INKS = (LIT,)*7 + (CYAN, MAGENTA, AMBER)   # most lit windows are lamplit, a few neon


def _far(rnd: random.Random) -> Markup:
    """The far towers: flat silhouettes of many heights, a scatter of small lit windows, an aerial here and there."""
    out, x = [], float(LEFT)
    while x < RIGHT:
        w, h = rnd.uniform(34, 78), rnd.uniform(150, 520)
        top = BASE - h
        out.append(E("rect", x=f(x), y=f(top), width=f(w), height=f(h + 4), fill=FAR))
        if rnd.random() < .4:
            ax = x + w*rnd.uniform(.3, .7)
            out.append(P(f"M{f(ax)} {f(top)} v{f(-rnd.uniform(18, 46))}", stroke=FAR, sw=1.6))
            out.append(E("circle", cx=f(ax), cy=f(top - 46), r=1.6, fill="#E0453A"))
        for wy in range(int(top) + 8, BASE - 8, 9):
            for wx in range(int(x) + 5, int(x + w) - 5, 7):
                if rnd.random() < .16:
                    out.append(E("rect", x=wx, y=wy, width=3, height=4, fill=rnd.choice(WINDOW_INKS), opacity=".85"))
        x += w + rnd.uniform(-6, 14)
    return "".join(out)


def _near(rnd: random.Random) -> Markup:
    """The near towers: outlined blocks with rows of windows, some lit, and what stands on their roofs: a tank, a
    stepped top or a mast."""
    out, x = [], LEFT + rnd.uniform(0, 60)
    while x < RIGHT:
        w, h = rnd.uniform(90, 170), rnd.uniform(130, 440)
        top = BASE - h
        roof = rnd.random()
        if roof < .3:     # a stepped top
            out.append(E("rect", x=f(x + w*.2), y=f(top - 26), width=f(w*.6), height=30, fill=NEAR, stroke=INK, stroke_width=2))
        elif roof < .55:  # a water tank on legs
            tx = x + w*rnd.uniform(.25, .6)
            out.append(P(f"M{f(tx + 4)} {f(top)} v-12 M{f(tx + 24)} {f(top)} v-12", stroke=NEAR, sw=2.4))   # in the towers' colour: ink is lost on the sky
            out.append(E("rect", x=f(tx), y=f(top - 34), width=28, height=22, rx=3, fill=NEAR, stroke=shade_of(NEAR), stroke_width=2))
        elif roof < .75:  # a mast with a light
            mx = x + w*rnd.uniform(.3, .7)
            out.append(P(f"M{f(mx)} {f(top)} v-52 M{f(mx - 7)} {f(top - 30)} h14", stroke=NEAR, sw=2.4))
            out.append(E("circle", cx=f(mx), cy=f(top - 54), r=2.4, fill="#E0453A"))
        out.append(E("rect", x=f(x), y=f(top), width=f(w), height=f(h), fill=NEAR, stroke=INK, stroke_width=2.2))
        cols = max(2, int((w - 16)//22))
        gap = (w - 16 - cols*14)/(cols - 1) if cols > 1 else 0
        for wy in range(int(top) + 14, BASE - 26, 26):
            for c in range(cols):
                lit = rnd.random() < .34
                out.append(E("rect", x=f(x + 8 + c*(14 + gap)), y=wy, width=14, height=16,
                             fill=rnd.choice(WINDOW_INKS) if lit else GLASS, stroke=INK, stroke_width=1.2))
        x += w + rnd.uniform(18, 110)
    return "".join(out)


def shade_of(c: str) -> str:
    """A roof tank's darker side of the towers' colour."""
    return mix(c, INK, .35)


def _street(rnd: random.Random, wet: bool) -> Markup:
    """The pavement, the kerb and the road; wet, the road smears the lights above it down its length and the
    pavement holds a few puddles."""
    out = [E("rect", x=LEFT, y=BASE, width=RIGHT - LEFT, height=KERB - BASE, fill=PAVEMENT, stroke=INK, stroke_width=2.2),
           P(" ".join(f"M{x} {BASE} l-10 {KERB - BASE}" for x in range(LEFT, RIGHT, 64)), stroke=mix(PAVEMENT, INK, .45), sw=1.2),
           E("rect", x=LEFT, y=KERB, width=RIGHT - LEFT, height=DEEP - KERB, fill=ROAD, stroke=INK, stroke_width=2.2)]
    if wet:
        for _ in range(110):
            x, w, length = rnd.uniform(LEFT, RIGHT), rnd.uniform(5, 18), rnd.uniform(40, 190)
            out.append(E("rect", x=f(x), y=KERB + 3, width=f(w), height=f(length), rx=f(w/2), fill=rnd.choice(WINDOW_INKS),
                         opacity=f(rnd.uniform(.16, .34))))
        out.append(P(" ".join(f"M{f(rnd.uniform(LEFT, RIGHT))} {f(rnd.uniform(KERB + 8, DEEP))} h{f(rnd.uniform(14, 60))}"
                              for _ in range(170)), stroke=ROAD, sw=2.2))   # ripples breaking the smears
        for _ in range(36):
            x, y, r = rnd.uniform(LEFT, RIGHT), rnd.uniform(BASE + 10, KERB - 6), rnd.uniform(9, 24)
            out.append(E("ellipse", cx=f(x), cy=f(y), rx=f(r), ry=f(r*.22), fill=mix(PAVEMENT, GLOW, .5),
                         stroke=mix(PAVEMENT, WHITE, .3), stroke_width=1))
    return "".join(out)


def city(seed: float = 1, wet: bool = True, glow: str = GLOW) -> Markup:
    """A city at night seen from the pavement across a road: a dark sky with the city's `glow` low in it, far
    towers in silhouette, near towers with rows of windows, some lit, and a wet street that smears their lights
    (`wet: false` for a dry one). `seed` builds another skyline. It hangs no signs: put a `neon` prop where the
    strip wants one. Figures stand on the pavement at y = 425."""
    seed, wet, glow = _number("city", "seed", seed, -1e9, 1e9), flag("city", "wet", wet), _hex("city", "glow", glow)
    rnd = random.Random(f"city{seed}")
    sky = (E("rect", x=LEFT, y=SKY_TOP, width=RIGHT - LEFT, height=BASE - SKY_TOP, fill=SKY)
           + E("rect", x=LEFT, y=150, width=RIGHT - LEFT, height=BASE - 150, fill=glow, opacity=".55")
           + E("rect", x=LEFT, y=250, width=RIGHT - LEFT, height=BASE - 250, fill=glow))
    return sky + _far(rnd) + _near(rnd) + _street(rnd, wet)


# ---------------- a neon sign ----------------
NEON_CW = .5    # a Bangers capital's width as a share of its size, wide enough for a frame to clear the letters


def neon(x: float = 310, y: float = 150, text: str = "OPEN", color: str = "magenta", size: float = 30,
         vertical: bool = False, frame: bool = True, back: bool = True) -> Markup:
    """A neon sign centred on (x, y): `text` in glowing tubes of `color`, one of `magenta`, `cyan`, `amber` and
    `acid` (the inks `cyberpunk` keeps lit) or a hex colour, `size` high. `vertical` stacks its letters down a
    wall. `frame` puts a tube round it, and `back` a dark board behind. The words are the strip's own."""
    x, y = _number("neon", "x", x, -10000, 10000), _number("neon", "y", y, -10000, 10000)
    size = _number("neon", "size", size, 4, 400)
    vertical, frame, back = flag("neon", "vertical", vertical), flag("neon", "frame", frame), flag("neon", "back", back)
    if not isinstance(text, str) or not text.strip():   # YAML reads an unquoted 24 or 24:00 as a number
        raise ValueError(f"neon: text must be the sign's words, not {text!r}; quote a number or a time (\"24:00\")")
    if len(text) > 40:
        raise ValueError(f"neon: text is at most 40 characters, not {len(text)}")
    ink = NEON_NAMES[color] if isinstance(color, str) and color in NEON_NAMES else _hex("neon", "color", color)
    core = mix(ink, WHITE, .7)
    lines = list(text) if vertical else [text]
    step = size*1.02
    w = (size*.9 if vertical else size*NEON_CW*len(text) + size*.2) + size*.7
    h = (step*len(lines) if vertical else size) + size*.55
    top = y - step*len(lines)/2
    def lettered(**a: object) -> Markup:
        return "".join(E("text", _html.escape(l), x=f(x), y=f(top + step*i + size*.86), font_size=f(size), text_anchor="middle",
                         font_family=DISPLAY, letter_spacing="1", **a) for i, l in enumerate(lines))
    art = ""
    if back:
        art += E("rect", x=f(x - w/2 - 5), y=f(y - h/2 - 5), width=f(w + 10), height=f(h + 10), rx=4, fill=GLASS, stroke=INK, stroke_width=2)
    if frame:
        box = dict(x=f(x - w/2), y=f(y - h/2), width=f(w), height=f(h), rx=f(size*.28), fill="none", stroke_linejoin="round")
        art += (E("rect", **box, stroke=ink, stroke_width=f(size*.26), opacity=".25")
                + E("rect", **box, stroke=ink, stroke_width=f(size*.1)) + E("rect", **box, stroke=core, stroke_width=f(size*.035)))
    art += (lettered(fill=ink, stroke=ink, stroke_width=f(size*.3), stroke_linejoin="round", opacity=".25")
            + lettered(fill=ink, stroke=ink, stroke_width=f(size*.1), stroke_linejoin="round")
            + lettered(fill=core))
    return art


# ---------------- origami ----------------
PAPER = "#F4F1EC"
FOLDS = ("unicorn", "crane", "frog")
FACINGS = ("right", "left")
# Each fold as flat facets, drawn in order, facing right with its feet on y = 0: a tone (0 the paper in the light,
# 1 and 2 its two shades) and the facet's corners. Then the rows of print a sheet from a printer shows on its
# largest facet: x0, x1 and y.
type Facet = tuple[int, tuple[Point, ...]]
FACETS: frozendict[str, tuple[Facet, ...]] = frozendict(
    unicorn=((2, ((-16, -22), (-25, -15), (-15, -16))),                      # the tail
             (2, ((-9, -12), (-3, -11), (-5, 0))), (2, ((0, -12), (5, -12), (3, 0))),   # the far legs
             (0, ((-16, -22), (6, -24), (12, -12), (-14, -10))),             # the body
             (1, ((-15, -12), (-8, -11), (-13, 0))), (1, ((5, -12), (12, -12), (9, 0))),   # the near legs
             (1, ((3, -23), (12, -13), (16, -38))),                          # the neck
             (0, ((11, -38), (25, -30), (15, -29))),                         # the head
             (2, ((11, -38), (12.5, -43), (14, -37))),                       # an ear
             (0, ((14, -37.5), (16.5, -37), (21, -51)))),                    # the horn
    crane=((2, ((-3, -5), (-24, -30), (0, -12))),                            # the tail
           (1, ((3, -5), (19, -31), (0, -12))),                              # the neck
           (0, ((19, -31), (27, -25), (17.5, -27))),                         # the head, folded down
           (2, ((-13, -3), (13, -3), (9, 0), (-9, 0))),                      # the body's base
           (1, ((0, -3), (13, -3), (2, -27))),                               # the far wing
           (0, ((-13, -3), (4, -3), (-3, -26)))),                            # the near wing
    frog=((0, ((-9, -10), (6, -15), (18, -9), (13, 0), (-5, 0))),            # the back, rising to the head
          (1, ((18, -9), (13, 0), (23, -3))),                                # the snout
          (2, ((5, -15), (9, -20.5), (12, -13))),                            # an eye's fold
          (1, ((-3, -3), (-20, -10), (-8, -11.5))), (2, ((-20, -10), (-23, 0), (-5, 0))),   # a back leg, folded twice
          (2, ((7, -5), (12, -5.5), (19, 0), (12, 0)))))                     # a front leg
PRINT: frozendict[str, tuple[tuple[float, float, float], ...]] = frozendict(
    unicorn=((-13, 3, -20), (-13, 5, -17.5), (-12, 2, -15), (-12, 6, -12.5)),
    crane=((-8, 0, -6), (-7, -1, -9), (-6, -1.5, -12), (-5, -2, -15), (-4.5, -2.5, -18)),
    frog=((-3, 10, -12), (-2, 12, -10), (0, 13, -8)))


def origami(x: float = 310, y: float = 425, s: float = 1, fold: str = "unicorn", facing: str = "right",
            color: str = PAPER, printed: bool = False) -> Markup:
    """A folded paper animal standing on (x, y), about 45 wide at `s` 1 (from 0.05 to 40): `fold` is `unicorn`
    (the default), `crane` or `frog`, looking to `facing`, in flat facets of paper `color` and two shades of it.
    `printed: true` folds it from a printed sheet: rows of print show on its largest facet."""
    x, y = _number("origami", "x", x, -10000, 10000), _number("origami", "y", y, -10000, 10000)
    s = _number("origami", "s", s, .05, 40)
    fold, facing = choice("origami", "fold", fold, FOLDS), choice("origami", "facing", facing, FACINGS)
    paper, printed = _hex("origami", "color", color), flag("origami", "printed", printed)
    tones = (paper, shade(paper, .86), shade(paper, .7))
    art = "".join(P(poly(pts), fill=tones[t], sw=1.1) for t, pts in FACETS[fold])
    if printed:
        art += P(" ".join(f"M{f(x0)} {f(at)} H{f(x1)}" for x0, x1, at in PRINT[fold]), stroke=shade(paper, .45), sw=.6)
    return markup(t'<g transform="translate({f(x)} {f(y)}) scale({-s if facing == "left" else s:g} {s:g})">{art}</g>')


# ---------------- a flying car ----------------
HULL, DUCT, ROTOR, CANOPY, TAIL = "#D8DCE6", "#4A5062", "#151827", "#7FB7D9", "#E0453A"
# the two fans on the near side, and the two beyond the hull: each duct's centre and half-width
FANS_NEAR, FANS_FAR = ((-62, -4, 32), (66, -6, 30)), ((-40, -30, 24), (78, -28, 22))


def _fan(cx: float, cy: float, r: float, near: bool) -> Markup:
    """A ducted fan seen from a little above: a short drum, its mouth an ellipse with the rotor's blur in it, and
    under a near one the glow of its motor and the air it pushes down."""
    ry, depth = r*.26, r*.34
    duct = DUCT if near else shade(DUCT, .7)
    drum = P(f"M{f(cx - r)} {f(cy)} v{f(depth)} a{f(r)} {f(ry)} 0 0 0 {f(2*r)} 0 v{f(-depth)}Z", fill=shade(duct, .78), sw=2)
    mouth = (E("ellipse", cx=f(cx), cy=f(cy), rx=f(r), ry=f(ry), fill=duct, stroke=INK, stroke_width=2)
             + E("ellipse", cx=f(cx), cy=f(cy), rx=f(r*.8), ry=f(ry*.72), fill=ROTOR, stroke=INK, stroke_width=1.2)
             + P(f"M{f(cx - r*.7)} {f(cy)} H{f(cx + r*.7)}", stroke=mix(ROTOR, WHITE, .35), sw=1.2)
             + E("circle", cx=f(cx), cy=f(cy), r=f(r*.12), fill=duct, stroke=INK, stroke_width=1))
    if not near:
        return drum + mouth
    base = cy + depth + ry
    wash = (P(poly([(cx - r*.8, base), (cx + r*.8, base), (cx + r*1.2, base + r*1.5), (cx - r*1.2, base + r*1.5)]),
              fill=CYAN, stroke="none", sw=0, opacity=".16")
            + E("ellipse", cx=f(cx), cy=f(base - 1), rx=f(r*.78), ry=f(ry*.7), fill=CYAN, opacity=".75"))
    return wash + drum + mouth


def skycar(x: float = 310, y: float = 150, s: float = 1, facing: str = "right", tilt: float = 0, color: str = HULL,
           lights: bool = True) -> Markup:
    """A flying car seen from the side, about 200 long at `s` 1 (from 0.05 to 20), its belly on (x, y) and its
    nose to `facing`, tilted `tilt` degrees, nose down when positive. A wedge of a cabin in `color` under a glass
    canopy, carried on four ducted fans, each with the cyan glow of an electric motor under it; `lights`, on by
    default, throws a headlamp's beam ahead. Our own design: no film's, game's or maker's vehicle, name or livery."""
    x, y = _number("skycar", "x", x, -10000, 10000), _number("skycar", "y", y, -10000, 10000)
    s, tilt = _number("skycar", "s", s, .05, 20), _number("skycar", "tilt", tilt, -180, 180)
    facing, hull, lights = choice("skycar", "facing", facing, FACINGS), _hex("skycar", "color", color), flag("skycar", "lights", lights)
    far = "".join(_fan(cx, cy, r, False) for cx, cy, r in FANS_FAR)
    body = (P("M-92 -10 L-82 -27 L-30 -35 L20 -35 L70 -25 L98 -13 L93 -2 L-84 0Z", fill=hull, sw=2.4)
            + P("M-92 -10 L98 -13 L93 -2 L-84 0Z", fill=shade(hull, .74), sw=2)
            + P("M-24 -35 L-8 -53 L34 -53 L62 -28 L20 -35Z", fill=CANOPY, sw=2.2)
            + P("M10 -53 L4 -35", sw=1.6) + P("M-2 -48 L14 -48 M30 -47 L44 -36", stroke=mix(CANOPY, WHITE, .6), sw=1.6)
            + P("M-74 -17 H78", stroke=CYAN, sw=2.2)
            + E("rect", x=-93, y=-24, width=5, height=9, rx=1, fill=TAIL, stroke=INK, stroke_width=1.2)
            + P("M-78 -27 L-96 -44 L-70 -29", fill=shade(hull, .86), sw=2))   # a tail fin
    arms = "".join(P(f"M{f(cx*.55)} -8 L{f(cx)} {f(cy + 2)}", stroke=INK, sw=7) + P(f"M{f(cx*.55)} -8 L{f(cx)} {f(cy + 2)}", stroke=DUCT, sw=4)
                   for cx, cy, _ in FANS_NEAR)
    near = "".join(_fan(cx, cy, r, True) for cx, cy, r in FANS_NEAR)
    lamp = E("circle", cx=95, cy=-9, r=3.6, fill=LAMP, stroke=INK, stroke_width=1.2)
    beam = P(poly([(97, -11), (290, -4), (270, 70), (97, -7)]), fill=LAMP, stroke="none", sw=0, opacity=".2") if lights else ""
    art = far + beam + body + arms + near + lamp
    turn = tilt if facing == "right" else -tilt
    return markup(t'<g transform="translate({f(x)} {f(y)})"><g transform="rotate({f(turn)}) scale({-s if facing == "left" else s:g} {s:g})">{art}</g></g>')


CITY_PROPS: frozendict[str, Callable[..., Markup]] = frozendict(neon=neon, origami=origami, skycar=skycar)
