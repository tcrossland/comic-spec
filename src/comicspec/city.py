"""A city at night, of our own design and in a genre's manner only, with no film's or maker's signs, vehicles or
skyline: the `city` background (towers with lit windows over a wet street) and the `neon` prop, a sign of glowing
tubes lettered with the strip's own words. Its neon inks are here, where the `cyberpunk` style finds the colours
it keeps. Scene space is ~620 x 460, ground at y=425."""
import html as _html
import random
lazy from collections.abc import Callable

from .collage import _hex, _number
from .geometry import INK, Markup, E, P, f, mix
from .lettering import DISPLAY
from .shore import flag
from .street import LIT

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
LEFT, RIGHT, SKY_TOP, DEEP = -700, 1320, -500, 760   # as far as a camera at zoom 0.5 sees, and a little over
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
            out.append(P(f"M{f(tx + 4)} {f(top)} v-12 M{f(tx + 24)} {f(top)} v-12", sw=2))
            out.append(E("rect", x=f(tx), y=f(top - 34), width=28, height=22, rx=3, fill=shade_of(NEAR), stroke=INK, stroke_width=2))
        elif roof < .75:  # a mast with a light
            mx = x + w*rnd.uniform(.3, .7)
            out.append(P(f"M{f(mx)} {f(top)} v-52 M{f(mx - 7)} {f(top - 30)} h14", sw=2))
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
    if not isinstance(text, (str, int, float)) or isinstance(text, bool) or not str(text).strip():
        raise ValueError(f"neon: text must be the sign's words, not {text!r}")
    text = str(text)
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


CITY_PROPS: frozendict[str, Callable[..., Markup]] = frozendict(neon=neon)
