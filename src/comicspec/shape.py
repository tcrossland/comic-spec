"""The `shape` prop: one path or polygon drawn from the spec, for art no drawer has yet."""
import hashlib
import re
from collections.abc import Mapping, Sequence

from .collage import _hex, _number
from .geometry import INK, Markup, E, P, f, poly
from .keys import colour_spelled, refuse_unknown

# path data a spec may give: it starts with a move, and holds commands and plain numbers only. No exponent and
# no run of more than DIGITS digits, either of which a renderer reads as a number however large
PATH = re.compile(r"\s*[Mm][MmLlHhVvCcSsQqTtAaZz0-9\s,.+-]*")
DIGITS = re.compile(r"\d{9}")   # eight digits in a row at most, decimals included
PATH_MAX = 20_000   # characters: a shape is one-off art, not a traced picture
REACH = 10_000      # how far from the scene's origin a coordinate may lie


# A gradient or pattern fill's definition, written beside its path. Its id is a hash of what it draws, so two shapes
# with one fill write one definition twice, under one id, which the page keeps once (`spec._once`), and two that
# differ never share one. `named` hashes it again after a recolour or a strip style changes its stops or its tiles.
FILL_ID = re.compile(r'<(linearGradient|radialGradient|pattern) id="(fill[0-9a-f]{12})"(.*?</\1>)', re.S)
FILL_URL = re.compile(r"url\(#(fill[0-9a-f]{12})\)")
GRADIENT_KEYS = ("linear", "radial", "stops")
FILL_PATTERNS = ("check", "stripe", "tile", "dots")
PATTERN_KEYS = ("pattern", "colours", "size", "angle")
SIZE = (1, 1000)       # a pattern's size, in the shape's own units
GROUT = .1             # a tile pattern's grout, as a share of a tile's side
DOT = .15              # a dot's radius, as a share of the distance between dots along a row
Fill = str | Mapping[str, object]


def _said(tag: str, rest: str) -> str:
    """The id of a gradient or pattern whose markup after its id is `rest`."""
    return "fill" + hashlib.sha256(f"{tag}{rest}".encode()).hexdigest()[:12]


def named(svg: Markup) -> Markup:
    """`svg` with each shape's gradient and pattern given the id its markup hashes to now, and every `url(#…)` to it
    with it."""
    renamed: dict[str, str] = {}

    def one(m: re.Match[str]) -> str:
        renamed[m[2]] = new = _said(m[1], m[3])
        return f'<{m[1]} id="{new}"{m[3]}'
    svg = FILL_ID.sub(one, svg)
    # in one pass, so two fills that trade ids keep their own paths
    return FILL_URL.sub(lambda m: f"url(#{renamed.get(m[1], m[1])})", svg) if renamed else svg


def _stops(given: object) -> Markup:
    """A gradient's stops: two or more `[offset, colour]` or `[offset, colour, opacity]`, offsets rising from 0 to 1."""
    if not isinstance(given, (list, tuple)) or len(given) < 2:
        raise ValueError(f"shape: fill's stops must be two or more [offset, colour] or [offset, colour, opacity], "
                         f"not {given!r}")
    out, last = "", -1.0
    for stop in given:
        if not isinstance(stop, (list, tuple)) or len(stop) not in (2, 3):
            raise ValueError(f"shape: fill's stop must be [offset, colour] or [offset, colour, opacity], not {stop!r}")
        at = _number("shape", "fill's stop offset", stop[0], 0, 1)
        if at <= last:
            raise ValueError(f"shape: fill's stop offsets must rise, each above the one before, not {at:g} after {last:g}")
        colour = _hex("shape", "fill's stop colour", stop[1])
        o = _number("shape", "fill's stop opacity", stop[2], 0, 1) if len(stop) == 3 else 1.0
        see = {"stop_opacity": f"{o:.3g}"} if o < 1 else {}
        out += E("stop", offset=f"{at:g}", stop_color=colour, **see)
        last = at
    return out


def _ends(key: str, v: object, n: int) -> list[float]:
    names = "[x1, y1, x2, y2]" if n == 4 else "[cx, cy, r]"
    if not isinstance(v, (list, tuple)) or len(v) != n:
        raise ValueError(f"shape: fill's {key} must be {names}, in the shape's own coordinates, not {v!r}")
    return [_number("shape", f"fill's {key}", c, -REACH, REACH) for c in v]


def _gradient(v: Mapping[str, object]) -> tuple[Markup, str]:
    """A gradient fill's definition and the `url(#…)` that paints with it."""
    refuse_unknown("shape: fill", v, GRADIENT_KEYS)
    if ("linear" in v) == ("radial" in v):
        raise ValueError("shape: fill as a gradient takes linear: [x1, y1, x2, y2] or radial: [cx, cy, r], one of them")
    stops = _stops(v.get("stops"))
    if "linear" in v:
        x1, y1, x2, y2 = _ends("linear", v["linear"], 4)
        if (x1, y1) == (x2, y2):
            raise ValueError(f"shape: fill's linear must run between two points, not from {[x1, y1]} to itself")
        tag, at = "linearGradient", {"x1": f"{x1:g}", "y1": f"{y1:g}", "x2": f"{x2:g}", "y2": f"{y2:g}"}
    else:
        cx, cy, r = _ends("radial", v["radial"], 3)
        if r <= 0:
            raise ValueError(f"shape: fill's radial needs a radius above 0, not {r:g}")
        tag, at = "radialGradient", {"cx": f"{cx:g}", "cy": f"{cy:g}", "r": f"{r:g}"}
    rest = E(tag, stops, gradientUnits="userSpaceOnUse", **at).removeprefix(f"<{tag}")
    said = _said(tag, rest)
    return f'<{tag} id="{said}"{rest}', f"url(#{said})"


def _pattern(v: Mapping[str, object]) -> tuple[Markup, str]:
    """A pattern fill's definition and the `url(#…)` that paints with it: `colours`' first as the ground and its
    second as the marks, `size` in the shape's own units, turned `angle` degrees about the shape's origin."""
    v = colour_spelled("shape: fill", v, PATTERN_KEYS)
    refuse_unknown("shape: fill", v, PATTERN_KEYS)
    kind = v.get("pattern")
    if not isinstance(kind, str) or kind not in FILL_PATTERNS:
        raise ValueError(f"shape: fill's pattern must be one of {', '.join(FILL_PATTERNS)}, not {kind!r}")
    given = v.get("colours")
    if not isinstance(given, (list, tuple)) or len(given) != 2:
        raise ValueError(f"shape: fill's colours must be two hex colours, the ground and the marks, not {given!r}")
    ground, mark = (_hex("shape", "fill's colours", c) for c in given)
    n = _number("shape", "fill's size", v.get("size", 10), *SIZE)
    angle = _number("shape", "fill's angle", v.get("angle", 0), -360, 360)
    side = n if kind in ("tile", "dots") else 2*n
    base = E("rect", width=f"{side:g}", height=f"{side:g}", fill=ground)
    if kind == "check":
        tiles = base + E("path", d=f"M0 0H{n:g}V{n:g}H0ZM{n:g} {n:g}H{side:g}V{side:g}H{n:g}Z", fill=mark)
    elif kind == "stripe":
        tiles = base + E("rect", width=f"{n:g}", height=f"{side:g}", fill=mark)
    elif kind == "tile":   # the grout is the ground the faces sit on, half of it on each side of a tile
        g = GROUT*n/2
        tiles = (E("rect", width=f"{side:g}", height=f"{side:g}", fill=mark)
                 + E("rect", x=f"{g:g}", y=f"{g:g}", width=f"{n - 2*g:g}", height=f"{n - 2*g:g}", fill=ground))
    else:                  # dots on a staggered grid, none crossing the tile's edge
        tiles = base + "".join(E("circle", cx=f"{c:g}", cy=f"{c:g}", r=f"{DOT*n:g}", fill=mark) for c in (n/4, 3*n/4))
    turn = {"patternTransform": f"rotate({angle:g})"} if angle % 360 else {}
    rest = E("pattern", tiles, width=f"{side:g}", height=f"{side:g}", patternUnits="userSpaceOnUse",
             **turn).removeprefix("<pattern")
    said = _said("pattern", rest)
    return f'<pattern id="{said}"{rest}', f"url(#{said})"


def _fill(v: Mapping[str, object]) -> tuple[Markup, str]:
    """A fill given as a mapping: a gradient or a pattern."""
    patterned = any(k in v for k in (*PATTERN_KEYS, "colors"))
    if patterned and any(k in v for k in GRADIENT_KEYS):
        raise ValueError("shape: fill is a gradient (linear or radial, with stops) or a pattern "
                         "(pattern, colours, size, angle), not both")
    return _pattern(v) if patterned else _gradient(v)


def _paint(key: str, v: object) -> str:
    """A fill or a stroke: a hex colour, or `none`."""
    return "none" if v == "none" and isinstance(v, str) else _hex("shape", key, v)


def _outline(d: object, points: object) -> str:
    """The shape's path data, from `d` or from `points` closed into a polygon; exactly one is given."""
    if d == "" and points == ():
        raise ValueError("shape: give d (SVG path data) or points (three or more [x, y])")
    if d != "" and points != ():
        raise ValueError("shape: give d or points, not both")
    if d != "":
        if not isinstance(d, str) or not PATH.fullmatch(d) or DIGITS.search(d) or len(d) > PATH_MAX:
            raise ValueError(f"shape: d must be SVG path data that starts with M, of commands and plain numbers "
                             f"(no exponents, none longer than eight digits) and at most {PATH_MAX} characters, "
                             f"not {str(d)[:60]!r}")
        return d
    if not isinstance(points, (list, tuple)) or len(points) < 3 \
            or not all(isinstance(p, (list, tuple)) and len(p) == 2 for p in points):
        raise ValueError(f"shape: points must be three or more [x, y], not {points!r}")
    return poly([(_number("shape", "points", px, -REACH, REACH), _number("shape", "points", py, -REACH, REACH))
                 for px, py in points])


def shape(d: str = "", points: Sequence[tuple[float, float]] = (), x: float = 0, y: float = 0, s: float = 1,
          fill: Fill = "none", stroke: str = INK, width: float = 2, opacity: float = 1) -> Markup:
    """A path (`d`, SVG path data) or a closed polygon (`points`), in scene coordinates, moved to (x, y) and
    scaled by `s` about its own origin. `fill` and `stroke` are hex colours or `none`, not both `none`; `fill` may
    also be a gradient, `{linear: [x1, y1, x2, y2], stops: […]}` or `{radial: [cx, cy, r], stops: […]}` in the
    shape's own coordinates, a stop `[offset, colour]` or `[offset, colour, opacity]`, or a pattern,
    `{pattern: check | stripe | tile | dots, colours: [ground, marks], size, angle}`, also in the shape's own
    coordinates. `width` is the stroke's; a path that crosses itself fills by the even-odd rule."""
    outline = _outline(d, points)
    x, y = _number("shape", "x", x, -REACH, REACH), _number("shape", "y", y, -REACH, REACH)
    s = _number("shape", "s", s, .01, 100)
    grade = ""
    if isinstance(fill, Mapping):
        grade, fill = _fill(fill)
    else:
        fill = _paint("fill", fill)
    stroke = _paint("stroke", stroke)
    if fill == stroke == "none":
        raise ValueError("shape: fill and stroke can't both be none")
    width, opacity = _number("shape", "width", width, 0, 100), _number("shape", "opacity", opacity, 0, 1)
    see_through = {"opacity": f"{opacity:.3g}"} if opacity < 1 else {}
    path = P(outline, fill=fill, stroke=stroke, sw=width, fill_rule="evenodd", **see_through)
    return E("g", grade + path, transform=f"translate({f(x)} {f(y)}) scale({s:.4g})")
