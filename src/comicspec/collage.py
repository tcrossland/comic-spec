"""A pop-art street collage: the `collage` background (torn blocks of flat colour, paint drips and rows of scrawled
letters that spell nothing) and the `framed` prop, a print of one hung on a wall. Everything is generated from a
seed, never copied from a work. Scene space is ~620 x 460, ground at y=425."""
import math
import random
lazy from collections.abc import Sequence

from typing import Literal, get_args

from .geometry import HEX, INK, Markup, E, P, f, markup, poly, saturate_id, wave, fringe
lazy from .palette import KEYLINES, PALETTES, recoloured   # lazy: palette imports this module's Ben-Day colours

LEFT, TOP, RIGHT, BOTTOM = -400, -200, 1020, 700   # wide enough for very wide panels
PALETTE = ("#E24A32", "#3C9AD6", "#F4D84A", "#E0A23A", "#8A8682", "#F2EBDD", "#C23B6A")
Box = tuple[float, float, float, float]   # x0, y0, x1, y1


def _hex(name: str, key: str, v: object) -> str:
    if not isinstance(v, str) or not HEX.fullmatch(v):
        raise ValueError(f"{name}: {key} must be a hex colour such as #E9DFC9, not {v!r}")
    return v


def _palette(name: str, palette: object) -> tuple[str, ...]:
    if palette is None:
        return PALETTE
    if not isinstance(palette, list) or not palette or not all(isinstance(c, str) and HEX.fullmatch(c) for c in palette):
        raise ValueError(f"{name}: palette must be a list of hex colours such as #E24A32, or left out, not {palette!r}")
    return tuple(palette)


def _seed(name: str, seed: object) -> int:
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError(f"{name}: seed must be a whole number, not {seed!r}")
    return seed


def _inside(box: Box, x: float, y: float, pad: float = 0) -> tuple[float, float]:
    """(x, y) moved into the box, `pad` in from its edges: the half-width of a line or the radius of a dot."""
    x0, y0, x1, y1 = box
    return min(max(x, x0 + pad), x1 - pad), min(max(y, y0 + pad), y1 - pad)


def _torn(box: Box, rng: random.Random, x: float, y: float, w: float, h: float) -> list[tuple[float, float]]:
    """A block's outline: a rectangle whose edges are torn, a few points along each pulled in or out."""
    def edge(ax: float, ay: float, bx: float, by: float, n: int) -> list[tuple[float, float]]:
        nx, ny = (by - ay), -(bx - ax)
        norm = math.hypot(nx, ny) or 1
        return [_inside(box, ax + (bx - ax)*i/n + nx/norm*rng.uniform(-4, 4), ay + (by - ay)*i/n + ny/norm*rng.uniform(-4, 4))
                for i in range(n)]
    corners = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    return [pt for (a, b) in zip(corners, corners[1:] + corners[:1]) for pt in edge(*a, *b, 4)]


# the strokes a scrawled glyph is built from, in a unit box (0..1 across, 0..1 down)
STROKES = ((.1, 0, .1, 1), (.9, 0, .9, 1), (.1, 0, .9, 0), (.1, 1, .9, 1), (.1, .5, .9, .5), (.1, 1, .5, 0),
           (.5, 0, .9, 1), (.1, 0, .9, 1), (.9, 0, .1, 1), (.5, 0, .5, 1))


def _glyph(box: Box, rng: random.Random, x: float, y: float, h: float, ink: str, s: float) -> Markup:
    """A letter that isn't one: two to four strokes picked from STROKES, wobbled, in a box h tall."""
    w = h*rng.uniform(.5, .8)
    out = []
    for sx1, sy1, sx2, sy2 in rng.sample(STROKES, rng.randint(2, 4)):
        a = _inside(box, x + w*sx1 + rng.uniform(-1.5, 1.5)*s, y + h*sy1 + rng.uniform(-1.5, 1.5)*s, 1.3*s)
        b = _inside(box, x + w*sx2 + rng.uniform(-1.5, 1.5)*s, y + h*sy2 + rng.uniform(-1.5, 1.5)*s, 1.3*s)
        out.append(f"M{f(a[0])} {f(a[1])} L{f(b[0])} {f(b[1])}")
    return P(" ".join(out), stroke=ink, sw=round(2.6*s, 2))


def _drip(box: Box, rng: random.Random, x: float, y: float, colour: str, s: float) -> Markup:
    """A run of paint from (x, y) straight down, ending in a round drop; it stops at the box's bottom."""
    w, length = rng.uniform(3, 8)*s, rng.uniform(20, 90)*s
    x, y = _inside(box, x, y, .75*w)   # the drop is .75 w across either way, the run's round cap w/2
    end = min(y + length, box[3] - .75*w)
    if end <= y:
        return ""
    return (P(f"M{f(x)} {f(y)} V{f(end)}", stroke=colour, sw=round(w, 2))
            + E("circle", cx=f(x), cy=f(end), r=f(w*.75), fill=colour))


def _collage(box: Box, rng: random.Random, palette: Sequence[str], base: str, letters: bool, s: float = 1,
            drip: float = .55) -> Markup:
    """A collage filling `box`, built at scale `s`: a base coat, torn blocks of flat colour, drips running off
    some of them (each block's chance of one is `drip`) and, with `letters`, rows of scrawled glyphs. Nothing leaves the box, so it needs no clip."""
    x0, y0, x1, y1 = box
    out = [E("rect", x=f(x0), y=f(y0), width=f(x1 - x0), height=f(y1 - y0), fill=base)]
    n = max(4, round((x1 - x0)*(y1 - y0)/(70*70*s*s)))
    for _ in range(n):
        w, h = rng.uniform(40, 140)*s, rng.uniform(30, 120)*s
        x, y = rng.uniform(x0 - w/3, x1 - w*2/3), rng.uniform(y0 - h/3, y1 - h*2/3)
        colour = rng.choice(palette)
        out.append(P(poly(_torn(box, rng, x, y, w, h)), fill=colour, stroke="none", sw=0,
                     opacity=f"{rng.uniform(.7, 1):.2f}"))
        if rng.random() < drip:
            out.append(_drip(box, rng, rng.uniform(max(x, x0), min(x + w, x1)), min(max(y + h, y0), y1), colour, s))
    for _ in range(max(1, n//3)):   # splatter: a cluster of small dots of one colour
        cx, cy, colour = rng.uniform(x0, x1), rng.uniform(y0, y1), rng.choice(palette)
        for _ in range(rng.randint(5, 12)):
            r = rng.uniform(1, 4)*s
            px, py = _inside(box, cx + rng.gauss(0, 14*s), cy + rng.gauss(0, 14*s), r)
            out.append(E("circle", cx=f(px), cy=f(py), r=f(r), fill=colour))
    if letters:
        for _ in range(max(1, round((y1 - y0)/(70*s)))):
            y, x = rng.uniform(y0, y1 - 40*s), rng.uniform(x0, max(x0, x1 - 200*s))
            h = rng.uniform(18, 34)*s
            for _ in range(rng.randint(4, 9)):
                if x + h > x1:
                    break
                out.append(_glyph(box, rng, x, y, h, INK, s))
                x += h*rng.uniform(.7, 1.0)
    return markup(t'<g>{"".join(out)}</g>')


def collage(seed: int = 1, palette: list[str] | None = None, base: str = "#E9DFC9", letters: bool = True) -> Markup:
    """A pop-art street collage over the whole scene: torn blocks of flat colour from `palette`, paint drips and,
    with `letters`, rows of scrawled glyphs that spell nothing, laid out by `seed`."""
    rng = random.Random(_seed("collage", seed))
    if not isinstance(letters, bool):
        raise ValueError(f"collage: letters must be true or false, not {letters!r}")
    return _collage((LEFT, TOP, RIGHT, BOTTOM), rng, _palette("collage", palette), _hex("collage", "base", base), letters)


def _number(name: str, key: str, v: object, lo: float, hi: float) -> float:
    """A number from lo to hi. The range keeps the print's box wide enough to scale its collage by: a huge x
    loses the box's width to rounding, and a tiny w leaves it none."""
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:   # refuses nan and inf too
        raise ValueError(f"{name}: {key} must be a number from {lo:g} to {hi:g}, not {v!r}")
    return float(v)


# the print's own colours: posterised skin in three tones, gold rims, a darker and drippier collage
SKIN, SKIN_MID, SKIN_SHADE, SKIN_LIGHT = "#F2C230", "#E0862A", "#6E3B1E", "#FBE07A"
BENDAY = "url(#benday)"   # the sitter's light skin under Ben-Day dots, defined by `benday_defs`
DOT, DOT_STEP = "#D8402E", 2.2   # the dots' red, and how far apart they sit in scene px
PictureStyle = Literal["colour", "grey", "manga-bw", "noir", "ukiyo-e", "cyberpunk"]   # spec.STYLES' names; a test keeps them in step
HAIR, DRESS, DRAPE, PLEAT = "#241812", "#2E1C14", "#8A4A22", "#C77A35"
RIM, LENS, GLINT, CIGAR, ASH = "#D9A93A", "#1E2328", "#5D7488", "#7A4524", "#B8B0A6"
PRINT_PALETTE = ("#D8402E", "#5FA8D8", "#F2C230", "#E0862A", "#D8402E", "#5FA8D8", "#8A8682", "#EDE3D0")
PRINT_BASE = "#ADA08F"


def _sitter(box: Box, glasses: bool = True, iris: str = "#6B4A2E", dots: bool = False) -> Markup:
    """A pop-art sitter filling `box`, after a Renaissance portrait (public domain): a three-quarter bust, long
    dark wavy hair parted in the middle, a straight fringe, under a veil, a gathered neckline and folded hands, the skin posterised in
    three flat tones. The remix's aviators and cigar are drawn our own way. Without `glasses`, her eyes are a cartoon figure's, with an `iris` of that colour.
    With `dots`, her lightest skin is printed in red Ben-Day dots, as a pop-art comic panel prints it."""
    x0, y0, x1, y1 = box
    bw, bh, cx = x1 - x0, y1 - y0, (x0 + x1)/2
    k = bw/200   # line widths scale with the print
    skin = BENDAY if dots else SKIN

    def d(spec: str) -> str:
        """A path in box units: each pair of numbers is (u, v), u across from the centre and v down from the top,
        both as fractions of the box; letters pass through."""
        out, num = [], []
        for t in spec.split():
            if t.isalpha():
                out.append(t)
                continue
            num.append(float(t))
            if len(num) == 2:
                out.append(f"{f(cx + num[0]*bw)} {f(y0 + num[1]*bh)}")
                num = []
        return " ".join(out)

    def ell(u: float, v: float, ru: float, rv: float, fill: str, sw: float = 0) -> Markup:
        return E("ellipse", cx=f(cx + u*bw), cy=f(y0 + v*bh), rx=f(ru*bw), ry=f(rv*bh), fill=fill,
                 stroke=INK if sw else "none", stroke_width=f(sw*k) if sw else 0)

    def pt(u: float, v: float) -> tuple[float, float]:
        return cx + u*bw, y0 + v*bh

    def waves(u0: float, v0: float, u1: float, v1: float, n: int, amp: float = .012) -> str:
        return wave(pt(u0, v0), pt(u1, v1), n, amp*bw)

    # her hair falls in soft waves from the cheeks to the shoulders, under a veil
    hair_back = P(d("M -.21 .32 Q -.2 .14 .01 .14 Q .22 .14 .23 .32") + " " + waves(.23, .32, .3, .8, 6)
                  + " " + d("L -.33 .84") + " " + waves(-.33, .84, -.21, .32, 6) + "Z", fill=HAIR, stroke=INK, sw=k)
    strands = P(" ".join(f"M{f(pt(u0, v0)[0])} {f(pt(u0, v0)[1])} {waves(u0, v0, u1, v1, n, .01)}"
                         for u0, v0, u1, v1, n in ((-.2, .4, -.27, .8, 5), (-.24, .5, -.31, .82, 4),
                                                   (.21, .4, .27, .78, 5), (.25, .5, .3, .78, 4))),
                stroke="#4A3426", sw=round(1.1*k, 2))
    dress = P(d("M -.42 1 Q -.42 .86 -.31 .8 Q -.16 .74 .01 .74 Q .19 .72 .34 .76 Q .46 .8 .5 .9 L .5 1 Z"),
              fill=DRESS, stroke=INK, sw=k)
    chest = (P(d("M -.21 .8 Q -.1 .71 .01 .71 Q .13 .7 .23 .78 Q .02 .9 -.21 .8 Z"), fill=skin, stroke=INK, sw=.8*k)
             + P(d("M .08 .71 Q .17 .72 .23 .78 Q .16 .82 .09 .84 Q .14 .77 .08 .71 Z"), fill=SKIN_MID, stroke="none",
                 sw=0))
    neck = (P(d("M -.075 .58 L -.085 .74 Q .0 .78 .085 .73 L .075 .58 Z"), fill=SKIN_MID, stroke=INK, sw=.8*k)
            + P(d("M -.075 .6 Q .0 .66 .075 .6 L .077 .625 Q .0 .68 -.077 .625 Z"), fill=SKIN_SHADE, stroke="none", sw=0,
                opacity=".6"))
    neckline = (P(d("M -.21 .8 Q .02 .9 .23 .78"), stroke=PLEAT, sw=round(4*k, 2))
                + P(" ".join(d(f"M {u:.3f} {.8 + .1*(1 - ((u - .01)/.22)**2)*.75:.3f} L {u:.3f} "
                               f"{.86 + .1*(1 - ((u - .01)/.22)**2)*.75:.3f}") for u in [-.18 + .03*i for i in range(14)]),
                    stroke=PLEAT, sw=round(.8*k, 2)))
    drape = (P(d("M .15 .76 Q .31 .73 .43 .82 Q .49 .9 .5 1 L .31 1 Q .29 .87 .15 .76 Z"), fill=DRAPE, stroke=INK,
               sw=.8*k)
             + P(d("M .22 .78 Q .34 .82 .38 1 M .3 .77 Q .41 .83 .45 1"), stroke=PLEAT, sw=round(1.2*k, 2)))
    face = (ell(-.005, .4, .155, .215, skin, 1)
            + P(d("M .06 .2 Q .16 .25 .15 .42 Q .13 .57 .03 .612 Q .11 .5 .11 .4 Q .11 .28 .06 .2 Z"), fill=SKIN_MID,
                stroke="none", sw=0))
    hair_front = (P(d("M -.01 .17 Q -.17 .17 -.19 .35") + " " + waves(-.19, .35, -.22, .68, 4) + " "
                    + d("L -.155 .66 Q -.16 .5 -.155 .4 Q -.16 .2 -.01 .19 Z"), fill=HAIR, stroke=INK, sw=.8*k)
                  + P(d("M .02 .17 Q .18 .17 .2 .35") + " " + waves(.2, .35, .23, .68, 4, -.012) + " "
                      + d("L .16 .66 Q .165 .5 .155 .4 Q .17 .2 .02 .19 Z"), fill=HAIR, stroke=INK, sw=.8*k))
    bangs, cuts = fringe(pt(-.158, .27), pt(.005, .165), pt(.163, .27), 9)   # a fringe cut straight across
    bangs_svg = P(bangs, fill=HAIR, stroke=INK, sw=.8*k) + P(cuts, stroke="#4A3426", sw=round(1.1*k, 2))
    veil = P(d("M -.195 .4 Q -.185 .165 .01 .165 Q .205 .165 .215 .4"), stroke="#6A5646", sw=round(.8*k, 2), opacity=".7")
    parting = P(d("M .005 .14 L .005 .185"), stroke="#6A5040", sw=round(1.2*k, 2))
    nose = (P(d("M -.005 .45 Q .025 .49 .01 .505"), stroke=INK, sw=round(.9*k, 2))
            + ell(.0, .515, .028, .008, SKIN_SHADE))
    mouth = (P(d("M -.045 .555 Q .0 .572 .05 .548"), stroke=INK, sw=round(1.1*k, 2))
             + ell(.003, .568, .028, .009, SKIN_LIGHT))

    def lens(u: float, o: int) -> Markup:   # a teardrop, deepest on the outer side o, rimmed in gold
        return (P(d(f"M {u - o*.055} .35 L {u + o*.065} .35 Q {u + o*.075} .455 {u + o*.006} .465 "
                    f"Q {u - o*.062} .46 {u - o*.055} .35 Z"), fill=LENS, stroke=RIM, sw=round(1.3*k, 2))
                + P(d(f"M {u - o*.03} .43 L {u + o*.03} .37"), stroke=GLINT, sw=round(2.4*k, 2), opacity=".7"))
    shades = (lens(-.07, -1) + lens(.07, 1)
              + P(d("M -.015 .36 L .015 .36 M -.015 .385 Q .0 .375 .015 .385 M -.135 .355 L -.155 .365 "
                    "M .135 .355 L .155 .365"), stroke=RIM, sw=round(1.1*k, 2)))
    def eye(u: float) -> Markup:
        """A cartoon figure's open eye, as `figure.face` draws one, on the posterised face: a dark eyeball, a low
        iris, a catchlight and a lash, sized to her head as a figure's eye is to its own."""
        ex, ey, rx, ry = cx + u*bw, y0 + .405*bh, .03*bw, .043*bw
        return (E("ellipse", cx=f(ex), cy=f(ey), rx=f(rx), ry=f(ry), fill="#2A1E18")
                + E("ellipse", cx=f(ex), cy=f(ey + ry*.35), rx=f(rx*.72), ry=f(ry*.55), fill=iris)
                + E("circle", cx=f(ex - rx*.35), cy=f(ey - ry*.4), r=f(max(.4, .22*rx)), fill="#fff")
                + P(f"M{f(ex - rx*1.35)} {f(ey - ry*.55)} Q{f(ex)} {f(ey - ry*1.35)} {f(ex + rx*1.35)} {f(ey - ry*.7)}",
                    stroke=INK, sw=round(1.3*k, 2)))
    eyes = shades if glasses else eye(-.07) + eye(.065)
    tip = (-.14, .6)
    cigar = (P(d(f"M -.01 .56 L {tip[0]} {tip[1]}"), stroke=INK, sw=round(.036*bw, 2))
             + P(d(f"M -.01 .56 L {tip[0]} {tip[1]}"), stroke=CIGAR, sw=round(.026*bw, 2))
             + P(d("M -.03 .566 L -.045 .571"), stroke=RIM, sw=round(.026*bw, 2))
             + P(d(f"M -.12 .594 L {tip[0]} {tip[1]}"), stroke=ASH, sw=round(.026*bw, 2))
             + ell(tip[0] - .004, tip[1] + .001, .006, .006, "#E0503A")
             + P(d(f"M {tip[0] - .01} {tip[1] - .02} Q -.22 .52 -.16 .44 Q -.1 .36 -.18 .27 Q -.24 .2 -.17 .13"),
                 stroke="#F4F1EC", sw=round(1.4*k, 2), opacity=".75"))
    hands = (ell(.29, .955, .1, .035, SKIN_MID, .8)   # the left hand, under the right, which lies across its wrist
             + P(d("M .3 .975 Q .33 .91 .44 .915 Q .49 .93 .49 .96 L .49 .985 Q .4 .99 .3 .975 Z"), fill=skin, stroke=INK,
                 sw=.8*k)
             + P(d("M .39 .93 L .47 .935 M .38 .95 L .47 .955 M .37 .97 L .46 .972"), stroke=SKIN_MID, sw=round(.8*k, 2)))
    return (hair_back + strands + dress + chest + neck + drape + neckline + face + hair_front + bangs_svg + veil + parting + nose
            + mouth + eyes + cigar + hands)


def framed(x: float = 310, y: float = 160, w: float = 150, h: float = 200, seed: int = 1, frame: str = "#D6B47C",
           mount: str = "#F7F5F0", sitter: bool = True, glasses: bool = True, iris: str = "#6B4A2E",
           dots: bool = False, picture_style: PictureStyle | None = None) -> Markup:
    """A framed print hung on a wall, centred on (x, y), w by h overall: a wooden frame, a white mount, and a
    small collage laid out by `seed` with, if `sitter`, a pop-art sitter over it; the glass catches the light.
    `dots` prints the sitter's lightest skin in Ben-Day dots. `picture_style` draws the picture alone (the collage
    and the sitter) in a strip style, leaving the frame, the mount and the glare as the print's own style draws
    them; `null` draws it as the rest."""
    x, y = _number("framed", "x", x, -10000, 10000), _number("framed", "y", y, -10000, 10000)
    w, h = _number("framed", "w", w, 1, 10000), _number("framed", "h", h, 1, 10000)
    rng = random.Random(_seed("framed", seed))
    frame, mount = _hex("framed", "frame", frame), _hex("framed", "mount", mount)
    if not isinstance(sitter, bool):
        raise ValueError(f"framed: sitter must be true or false, not {sitter!r}")
    if not isinstance(glasses, bool):
        raise ValueError(f"framed: glasses must be true or false, not {glasses!r}")
    if not isinstance(dots, bool):
        raise ValueError(f"framed: dots must be true or false, not {dots!r}")
    if picture_style is not None and picture_style not in get_args(PictureStyle):
        raise ValueError(f"framed: picture_style must be one of {', '.join(get_args(PictureStyle))}, not "
                         f"{picture_style!r}")
    iris = _hex("framed", "iris", iris)
    x0, y0, x1, y1 = x - w/2, y - h/2, x + w/2, y + h/2
    fw = max(2, .025*min(w, h))
    box = (x0 + .13*w, y0 + .17*h, x1 - .14*w, y1 - .25*h)
    out = (E("rect", x=f(x0), y=f(y0), width=f(w), height=f(h), fill=frame, stroke=INK, stroke_width=1.6)
           + E("rect", x=f(x0 + fw), y=f(y0 + fw), width=f(w - 2*fw), height=f(h - 2*fw), fill=mount, stroke=INK,
               stroke_width=1)
           + _picture_styled(_collage(box, rng, PRINT_PALETTE, PRINT_BASE, True, (box[2] - box[0])/400, drip=.85)
                             + (_sitter(box, glasses, iris, dots) if sitter else ""), picture_style)
           + E("rect", x=f(box[0]), y=f(box[1]), width=f(box[2] - box[0]), height=f(box[3] - box[1]), fill="none",
               stroke=INK, stroke_width=.6)
           + P(poly([(x0 + fw, y0 + fw + .22*h), (x0 + fw + .2*w, y0 + fw), (x0 + fw + .28*w, y0 + fw),
                     (x0 + fw, y0 + fw + .32*h)]), fill="#FFFFFF", stroke="none", sw=0, opacity=".35"))   # glare in a corner
    return markup(t'<g>{out}</g>')


def _picture_styled(svg: Markup, style: str | None) -> Markup:
    """A print's picture in a strip style, as `spec._styled` draws an item in one: recoloured by the style's
    palette, or, in `grey`, kept to no colour. `None` and `colour` leave it as drawn."""
    if style == "grey":
        return markup(t'<g filter="url(#{saturate_id(0)})">{svg}</g>')
    pal = PALETTES.get(style) if style else None
    return recoloured(svg, pal, KEYLINES.get(style)) if pal and style else svg


def benday_defs(svg: Markup) -> Markup:
    """The Ben-Day dot pattern, if `svg` uses it: red dots on the sitter's skin yellow, on a grid turned 45°. It
    lives in scene units, so the dots grow with the camera's zoom, as the print does."""
    if BENDAY not in svg:
        return ""
    return (f'<pattern id="benday" width="{DOT_STEP}" height="{DOT_STEP}" patternUnits="userSpaceOnUse" '
            f'patternTransform="rotate(45)">' + E("rect", width=DOT_STEP, height=DOT_STEP, fill=SKIN)
            + E("circle", cx=DOT_STEP/2, cy=DOT_STEP/2, r=f"{.3*DOT_STEP:.2f}", fill=DOT) + "</pattern>")
