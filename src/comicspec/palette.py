"""Strip styles' palettes: each a function from a colour and the attribute it paints (`fill` or `stroke`) to the
colour the style draws it in, applied to every hex `fill` and `stroke` in an item's markup. `colour` and `grey`
have none; `grey` is a saturate filter alone. `ukiyo-e`'s is taken from a traced print: its blocks' inks and its
key block's line colour."""
import colorsys
import functools
import re
from collections.abc import Callable, Mapping

from .art import traced
from .city import MAGENTA, NEONS
from .collage import BENDAY, SKIN
from .geometry import INK, Markup
from .shape import named
from .street import LAMP, LIT

type Palette = Callable[[str, str], str]

PAINT = re.compile(r'\b(fill|stroke)="(#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3}))"')
TAG = re.compile(r"<[a-zA-Z][^>]*>")
PAINT_FILL = re.compile(r'\bfill="([^"]*)"')
PAINT_STROKE = re.compile(r'\bstroke="(#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3}))"')
# a limb: an outline path, then a fill path stroked along the same `d`
LIMB = re.compile(r'(<path d="([^"]+)"[^>]*?stroke-width="[\d.]+"[^>]*></path>)(<path d="\2"[^>]*?stroke-width="[\d.]+"[^>]*></path>)')
WHITE = "#FFFFFF"
T1, T2 = "url(#t1)", "url(#t2)"   # the light and the dark screentone, in scenes.PATTERNS

# manga-bw: a fill's luma picks white, the light tone, the dark tone or ink, at these lower edges
MANGA_BANDS = ((.8, WHITE), (.4, T1), (.3, T2))
MANGA_STROKE_WHITE = .75   # a stroke this light or lighter stays white (a glint, a window's bars); the rest is ink
# noir: four greys weighted towards black, ink the darkest, and one red kept as its accent
NOIR_BANDS = ((.8, "#D9D7D2"), (.5, "#8A8A8E"), (.2, "#45454A"))
NOIR_RED = "#B8282A"
NOIR_DARK_BANDS = ((.8, "#8A8A8E"), (.5, "#45454A"), (.2, "#2C2B2D"))   # a room in low key, each band a tone darker
NOIR_PANE = "#D9D7D2"   # but its window's glass, where its light comes from, as light as ever
GLASS_BLUE = .1         # how much more blue than red a pale fill holds to be glass
NOIR_LIGHTS = frozenset({LIT, LAMP})   # lit windows, streetlamps and headlights keep their incandescent warmth
# cyberpunk: noir's bands in three cold indigos over a blue-black, which is its ink as well, with a city's neon
# inks and its lamplight kept and a strong red drawn in the magenta tube's ink
CYBER_BANDS = ((.8, "#C9D4F2"), (.5, "#7A86C6"), (.2, "#343A6E"))
CYBER_INK = "#131129"
CYBER_LIGHTS = frozenset({LIT, LAMP, *NEONS})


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


def noir_dark(c: str, attr: str) -> str:
    """`noir` in low key, for a room's background outside its light: each grey a tone darker, the red accent and
    lamplight kept, and a window's glass, a pale blue fill, left light."""
    if c.upper() in NOIR_LIGHTS or strong_red(c):
        return noir(c, attr)
    r, _, b = rgb(c)
    if attr == "fill" and luma(c) >= NOIR_DARK_BANDS[0][0] and b - r >= GLASS_BLUE:
        return NOIR_PANE
    return banded(c, NOIR_DARK_BANDS, INK)


def cyberpunk(c: str, attr: str) -> str:
    """Three indigos weighted towards black and a blue-black below them, which is its line too, with the neon
    inks and lamplight (the colours `CYBER_LIGHTS` names) kept as they are and strong reds drawn in the magenta
    tube's ink."""
    if c.upper() in CYBER_LIGHTS:
        return c
    return MAGENTA if strong_red(c) else banded(c, CYBER_BANDS, CYBER_INK)


# ukiyo-e: the inks of a traced woodblock print, Hokusai's great wave. A fill is printed from the block whose ink
# is nearest it, and every line is the key block's colour.
# The trace is read when the module is imported; it is vendored and packaged, so a missing file is a broken install.
PRINT = {v.name: v.fill for v in traced("great-wave", "low").layers}
PRINT_BLOCKS = tuple(c for name, c in PRINT.items() if name not in ("line", "spray"))
PRINT_PAPER, PRINT_LINE = PRINT_BLOCKS[0], PRINT["line"]
PRINT_INKS = frozenset(PRINT.values())
UKIYO_STROKE_PAPER = .75   # a stroke this light or lighter is left as paper (a glint, a window's bars)
UKIYO_LIGHTNESS = 2        # how much more a step of lightness counts than the same step of hue, choosing an ink


def lab(c: str) -> tuple[float, float, float]:
    """A hex colour in CIELAB (D65): lightness from 0 to 100, then green to red and blue to yellow."""
    r, g, b = (v/12.92 if v <= .04045 else ((v + .055)/1.055)**2.4 for v in rgb(c))
    xyz = ((.4124*r + .3576*g + .1805*b)/.95047, .2126*r + .7152*g + .0722*b, (.0193*r + .1192*g + .9505*b)/1.08883)
    fx, fy, fz = (v**(1/3) if v > .008856 else 7.787*v + 16/116 for v in xyz)
    return 116*fy - 16, 500*(fx - fy), 200*(fy - fz)


@functools.cache
def nearest(c: str, inks: tuple[str, ...]) -> str:
    """The ink nearest a colour, lightness counting for more than hue so that light stays light and dark dark."""
    l0, a0, b0 = lab(c)
    def far(ink: str) -> float:
        l1, a1, b1 = lab(ink)
        return UKIYO_LIGHTNESS*(l1 - l0)**2 + (a1 - a0)**2 + (b1 - b0)**2
    return min(inks, key=far)


def ukiyo_e(c: str, attr: str) -> str:
    """A woodblock print's inks: a fill takes the nearest of the print's blocks, a stroke the key block's colour,
    or the paper's if it is light."""
    if c in PRINT_INKS:
        return c   # the print itself stays as it is, and so does a limb's stroke already given its ink as a fill
    if attr == "stroke":
        return PRINT_PAPER if luma(c) >= UKIYO_STROKE_PAPER else PRINT_LINE
    return nearest(c, PRINT_BLOCKS)


PALETTES: dict[str, Palette] = {"manga-bw": manga_bw, "noir": noir, "ukiyo-e": ukiyo_e, "cyberpunk": cyberpunk}
# A gradient (a traced artwork's graded layer, or a shape's gradient fill) under a palette: each stop's colour is
# mapped as a fill, and its opacity kept. A palette
# of a few flat tones steps the gradient, each tone held to halfway to the next, since a smooth one would put
# colours between its tones; a print's palette keeps it smooth, as a printer grades an ink.
STEPPED: frozenset[Palette] = frozenset({manga_bw, noir, noir_dark, cyberpunk})
GRADIENT = re.compile(r"(<(linear|radial)Gradient [^>]*>)(.*?)(</\2Gradient>)")
STOP = re.compile(r'<stop offset="([^"]+)" stop-color="(#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3}))"'
                  r'(?: stop-opacity="([^"]+)")?></stop>')
STOP_COLOUR = re.compile(r'\bstop-color="(#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3}))"')


def _tone(share: float) -> str:
    """The grey a screentone of `share` ink on white averages to."""
    return "#" + "".join(f"{round(255*(1 - share + c*share)):02X}" for c in rgb(INK))


# A stop can't take a pattern, so in a gradient a screentone is the grey its dots average to: the share of each
# tile of `scenes.PATTERNS` that its dot covers
TONE_GREYS = {T1: _tone(.113), T2: _tone(.358)}
# the outline a shape filled in the style's darkest colour takes instead of its darkest line, so black clothes,
# hair and arms read apart
KEYLINES: dict[str, str] = {"manga-bw": WHITE, "noir": "#8A8A8E", "ukiyo-e": PRINT["mid"], "cyberpunk": "#7A86C6"}


def hex6(c: str) -> str:
    """A hex colour as six upper-case digits, so `#abc` and `#AABBCC` compare equal."""
    h = c[1:]
    return "#" + ("".join(ch*2 for ch in h) if len(h) == 3 else h).upper()


def swapped(svg: Markup, mapping: Mapping[str, str]) -> Markup:
    """`svg` with each hex `fill` and `stroke` that `mapping` names (its keys as `hex6` spells them) swapped for
    the colour it gives, all at once, so `{A: B, B: A}` trades the two; any other paint is left as it is. One
    pass over each tag's own paints, unlike `recoloured`, which maps a limb's strokes twice."""
    if not mapping:
        return svg
    paint = lambda p: f'{p[1]}="{mapping.get(hex6(p[2]), p[2])}"'
    stop = lambda p: f'stop-color="{mapping.get(hex6(p[1]), p[1])}"'   # a gradient's stop is swapped as a fill is
    return named(TAG.sub(lambda m: STOP_COLOUR.sub(stop, PAINT.sub(paint, m[0])), svg))


def _toned(c: str, palette: Palette) -> str:
    """A gradient stop's or a pattern tile's colour under a palette, mapped as a fill, a screentone as the grey it
    averages to; one of those greys stays as it is, so twice is once."""
    if hex6(c) in TONE_GREYS.values():
        return c
    to = palette(c, "fill")
    return TONE_GREYS.get(to, to)


def regraded(svg: Markup, palette: Palette) -> Markup:
    """`svg` with each gradient's stops, linear or radial, in the palette's colours, mapped as fills, a screentone
    as the grey it averages to, each stop keeping its opacity. Under a palette in `STEPPED` the gradient is stepped:
    each stop's colour and opacity held flat and changing halfway to the next. One already stepped (two stops at
    one offset) or already in those greys stays as it is, so twice is once. A shape's gradient takes the id its new
    stops hash to (`shape.named`)."""
    toned = lambda c: _toned(c, palette)

    def one(m: re.Match[str]) -> str:
        found = STOP.findall(m[3])
        if not found or len(found) != m[3].count("<stop"):   # a stop written another way: not ours to rewrite
            return m[0]
        stops = [(float(at), toned(c), o) for at, c, o in found]
        if palette in STEPPED and all(a[0] < b[0] for a, b in zip(stops, stops[1:])):
            edges = [0.0, *((a[0] + b[0])/2 for a, b in zip(stops, stops[1:])), 1.0]
            stops = [(at, c, o) for (_, c, o), pair in zip(stops, zip(edges, edges[1:])) for at in pair]
        return m[1] + "".join(f'<stop offset="{at:g}" stop-color="{c}"' + (f' stop-opacity="{o}"' if o else "")
                              + "></stop>" for at, c, o in stops) + m[4]
    return named(GRADIENT.sub(one, svg))


# a shape's pattern fill (`shape._pattern`), whose tiles a palette maps by `repatterned` and not as other fills
SHAPE_PATTERN = re.compile(r'<pattern id="fill[0-9a-f]{12}".*?</pattern>', re.S)
PATTERN_OR_TAG = re.compile(f"{SHAPE_PATTERN.pattern}|{TAG.pattern}", re.S)
TILE_FILL = re.compile(r'\bfill="(#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3}))"')


def repatterned(svg: Markup, palette: Palette) -> Markup:
    """`svg` with each shape's pattern fill in the palette's colours, its tiles mapped as fills and a screentone as
    the grey it averages to, as a gradient's stops are (`regraded`): a tone's dots, cut at the edge of each square
    or band, read as noise. Twice is once. The pattern takes the id its new tiles hash to (`shape.named`)."""
    return named(SHAPE_PATTERN.sub(
        lambda m: TILE_FILL.sub(lambda t: f'fill="{_toned(t[1], palette)}"', m[0]), svg))


def recoloured(svg: Markup, palette: Palette, keyline: str | None = None, keep: frozenset[str] = frozenset()) -> Markup:
    """`svg` with every hex `fill` and `stroke` swapped for the palette's colour; a fill that names a pattern,
    `none` and colours given any other way are left as they are, except a print's Ben-Day dots, which take the palette's
    colour for the skin they print, a gradient's stops (`regraded`) and a shape's pattern fill (`repatterned`).
    A limb, an outline stroked with a narrower fill stroke over
    it along the same path, takes its fill stroke's colour as a fill's. With a `keyline`, a shape or a limb
    whose fill and outline both come out as the palette draws ink is outlined in the keyline's colour instead,
    unless its fill was one of the colours in `keep` (a figure's hair, whose outline stays ink)."""
    dark_fill, dark_line = palette(INK, "fill"), palette(INK, "stroke")

    def keyed(fill: str, old: str, outline: str) -> str:
        dark = fill == dark_fill and outline == dark_line
        return keyline if keyline and dark and old.upper() not in keep else outline

    def pair(m: re.Match[str]) -> str:
        outer, inner = m[1], m[3]
        o, i = PAINT_STROKE.search(outer), PAINT_STROKE.search(inner)
        own = PAINT_FILL.search(inner)
        if not (o and i) or own and own[1] not in ("none", i[1]):   # a shape with an outline of its own, a coat on a torso, is no limb
            return m[0]
        new_i = palette(i[1], "fill")
        new_o = keyed(new_i, i[1], palette(o[1], "stroke"))
        return (outer[:o.start(1)] + new_o + outer[o.end(1):]) + (inner[:i.start(1)] + new_i + inner[i.end(1):])

    def tag(m: re.Match[str]) -> str:
        if m[0].startswith("<pattern id=\"fill") and m[0].endswith("</pattern>"):
            return m[0]   # a shape's pattern fill, mapped by `repatterned`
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
    return regraded(repatterned(PATTERN_OR_TAG.sub(tag, LIMB.sub(pair, svg)), palette), palette)
