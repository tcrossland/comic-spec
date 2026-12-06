"""Strip styles' palettes: each a function from a colour and the attribute it paints (`fill` or `stroke`) to the
colour the style draws it in, applied to every hex `fill` and `stroke` in an item's markup. `colour` and `grey`
have none; `grey` is a saturate filter alone."""
import colorsys
import re
from collections.abc import Callable

from .collage import BENDAY, SKIN
from .geometry import INK, Markup
from .street import LAMP, LIT

type Palette = Callable[[str, str], str]

PAINT = re.compile(r'\b(fill|stroke)="(#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3}))"')
TAG = re.compile(r"<[a-zA-Z][^>]*>")
PAINT_STROKE = re.compile(r'\bstroke="(#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3}))"')
# a limb: an outline path, then a fill path stroked along the same `d`
LIMB = re.compile(r'(<path d="([^"]+)"[^>]*?stroke-width="[\d.]+"[^>]*></path>)(<path d="\2"[^>]*?stroke-width="[\d.]+"[^>]*></path>)')
WHITE = "#FFFFFF"
T1, T2 = "url(#t1)", "url(#t2)"   # the light and the dark screentone, in scenes.PATTERNS

# manga-bw: a fill's luma picks white, the light tone, the dark tone or ink, at these lower edges
MANGA_BANDS = ((.8, WHITE), (.45, T1), (.2, T2))
MANGA_STROKE_WHITE = .75   # a stroke this light or lighter stays white (a glint, a window's bars); the rest is ink
# noir: four greys weighted towards black, ink the darkest, and one red kept as its accent
NOIR_BANDS = ((.8, "#D9D7D2"), (.5, "#8A8A8E"), (.2, "#45454A"))
NOIR_RED = "#B8282A"
NOIR_LIGHTS = frozenset({LIT, LAMP})   # lit windows, streetlamps and headlights keep their incandescent warmth


def rgb(c: str) -> tuple[float, float, float]:
    """A hex colour's red, green and blue, each from 0 to 1."""
    h = c[1:]
    if len(h) == 3:
        h = "".join(ch*2 for ch in h)
    r, g, b = (int(h[i:i + 2], 16)/255 for i in (0, 2, 4))
    return r, g, b


def luma(c: str) -> float:
    """A hex colour's lightness from 0 (black) to 1 (white): Rec. 709 luma of its sRGB values."""
    r, g, b = rgb(c)
    return .2126*r + .7152*g + .0722*b


def banded(c: str, bands: tuple[tuple[float, str], ...], dark: str) -> str:
    """The colour of the first band whose lower edge `c`'s luma reaches, else `dark`."""
    y = luma(c)
    return next((to for edge, to in bands if y >= edge), dark)


def manga_bw(c: str, attr: str) -> str:
    """Black and white with two screentones: fills by luma to white, the light tone, the dark tone or ink; strokes
    to white if light, else ink."""
    if attr == "stroke":
        return WHITE if luma(c) >= MANGA_STROKE_WHITE else INK
    return banded(c, MANGA_BANDS, INK)


def strong_red(c: str) -> bool:
    """A saturated red bright enough to read as one: a tail light, a dress, blood."""
    h, s, v = colorsys.rgb_to_hsv(*rgb(c))
    return (h <= 15/360 or h >= 345/360) and s >= .55 and v >= .6


def noir(c: str, attr: str) -> str:
    """Four greys weighted towards black, ink the darkest, with strong reds kept as one red accent and lamplight
    (the colours `NOIR_LIGHTS` names) kept as it is."""
    if c.upper() in NOIR_LIGHTS:
        return c
    return NOIR_RED if strong_red(c) else banded(c, NOIR_BANDS, INK)


PALETTES: dict[str, Palette] = {"manga-bw": manga_bw, "noir": noir}
# the outline a shape filled in ink takes instead of ink, so black clothes, hair and arms read apart
KEYLINES: dict[str, str] = {"manga-bw": WHITE, "noir": "#8A8A8E"}


def recoloured(svg: Markup, palette: Palette, keyline: str | None = None, keep: frozenset[str] = frozenset()) -> Markup:
    """`svg` with every hex `fill` and `stroke` swapped for the palette's colour; pattern fills, `none` and
    colours given any other way are left as they are, except a print's Ben-Day dots, which take the palette's
    colour for the skin they print. A limb, an outline stroked with a narrower fill stroke over
    it along the same path, takes its fill stroke's colour as a fill's. With a `keyline`, a shape or a limb
    whose fill and outline both come out ink is outlined in the keyline's colour instead, unless its fill was one
    of the colours in `keep` (a figure's hair, whose outline stays ink)."""
    def keyed(fill: str, old: str, outline: str) -> str:
        return keyline if keyline and fill == INK and outline == INK and old.upper() not in keep else outline

    def pair(m: re.Match[str]) -> str:
        outer, inner = m[1], m[3]
        o, i = PAINT_STROKE.search(outer), PAINT_STROKE.search(inner)
        if not (o and i):
            return m[0]
        new_i = palette(i[1], "fill")
        new_o = keyed(new_i, i[1], palette(o[1], "stroke"))
        return (outer[:o.start(1)] + new_o + outer[o.end(1):]) + (inner[:i.start(1)] + new_i + inner[i.end(1):])

    def tag(m: re.Match[str]) -> str:
        new, old = {}, {}
        def swap(p: re.Match[str]) -> str:
            old[p[1]], new[p[1]] = p[2], palette(p[2], p[1])
            return f'{p[1]}="{new[p[1]]}"'
        t = PAINT.sub(swap, m[0])
        if "fill" in new and "stroke" in new:
            k = keyed(new["fill"], old["fill"], new["stroke"])
            if k != new["stroke"]:
                t = t.replace(f'stroke="{new["stroke"]}"', f'stroke="{k}"', 1)
        return t
    # with no `keep`, the palettes map their own colours to themselves, so twice is once; with one, the kept
    # outlines come out keylined on a second pass, so a `keep` set must not be reapplied
    svg = svg.replace(f'fill="{BENDAY}"', f'fill="{SKIN}"')
    return TAG.sub(tag, LIMB.sub(pair, svg))
