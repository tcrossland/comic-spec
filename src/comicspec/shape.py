"""The `shape` prop: one path or polygon drawn from the spec, for art no drawer has yet."""
import hashlib
import re
from collections.abc import Mapping, Sequence

from .collage import _hex, _number
from .geometry import INK, Markup, E, P, f, poly
from .keys import refuse_unknown

# path data a spec may give: it starts with a move, and holds commands and plain numbers only. No exponent and
# no run of more than DIGITS digits, either of which a renderer reads as a number however large
PATH = re.compile(r"\s*[Mm][MmLlHhVvCcSsQqTtAaZz0-9\s,.+-]*")
DIGITS = re.compile(r"\d{9}")   # eight digits in a row at most, decimals included
PATH_MAX = 20_000   # characters: a shape is one-off art, not a traced picture
REACH = 10_000      # how far from the scene's origin a coordinate may lie


# A gradient fill's definition, written beside its path. Its id is a hash of what it draws, so two shapes with one
# gradient write one definition twice, under one id, which the page keeps once (`spec._once`), and two that differ
# never share one. `named` hashes it again after a recolour or a strip style changes its stops.
FILL_ID = re.compile(r'<(linearGradient|radialGradient) id="(fill[0-9a-f]{12})"(.*?</\1>)', re.S)
FILL_URL = re.compile(r"url\(#(fill[0-9a-f]{12})\)")
GRADIENT_KEYS = ("linear", "radial", "stops")
Fill = str | Mapping[str, object]


def _said(tag: str, rest: str) -> str:
    """The id of a gradient whose markup after its id is `rest`."""
    return "fill" + hashlib.sha256(f"{tag}{rest}".encode()).hexdigest()[:12]


def named(svg: Markup) -> Markup:
    """`svg` with each shape's gradient given the id its markup hashes to now, and every `url(#…)` to it with it."""
    renamed: dict[str, str] = {}

    def one(m: re.Match[str]) -> str:
        renamed[m[2]] = new = _said(m[1], m[3])
        return f'<{m[1]} id="{new}"{m[3]}'
    svg = FILL_ID.sub(one, svg)
    # in one pass, so two gradients that trade ids keep their own paths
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
    shape's own coordinates, a stop `[offset, colour]` or `[offset, colour, opacity]`. `width` is the stroke's; a
    path that crosses itself fills by the even-odd rule."""
    outline = _outline(d, points)
    x, y = _number("shape", "x", x, -REACH, REACH), _number("shape", "y", y, -REACH, REACH)
    s = _number("shape", "s", s, .01, 100)
    grade = ""
    if isinstance(fill, Mapping):
        grade, fill = _gradient(fill)
    else:
        fill = _paint("fill", fill)
    stroke = _paint("stroke", stroke)
    if fill == stroke == "none":
        raise ValueError("shape: fill and stroke can't both be none")
    width, opacity = _number("shape", "width", width, 0, 100), _number("shape", "opacity", opacity, 0, 1)
    see_through = {"opacity": f"{opacity:.3g}"} if opacity < 1 else {}
    path = P(outline, fill=fill, stroke=stroke, sw=width, fill_rule="evenodd", **see_through)
    return E("g", grade + path, transform=f"translate({f(x)} {f(y)}) scale({s:.4g})")
