"""The `shape` prop: one path or polygon drawn from the spec, for art no drawer has yet."""
import re
from collections.abc import Sequence

from .collage import _hex, _number
from .geometry import INK, Markup, E, P, f, poly

# path data a spec may give: it starts with a move, and holds commands and plain numbers only. No exponent and
# no run of more than DIGITS digits, either of which a renderer reads as a number however large
PATH = re.compile(r"\s*[Mm][MmLlHhVvCcSsQqTtAaZz0-9\s,.+-]*")
DIGITS = re.compile(r"\d{9}")   # eight digits in a row at most, decimals included
PATH_MAX = 20_000   # characters: a shape is one-off art, not a traced picture
REACH = 10_000      # how far from the scene's origin a coordinate may lie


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
          fill: str = "none", stroke: str = INK, width: float = 2, opacity: float = 1) -> Markup:
    """A path (`d`, SVG path data) or a closed polygon (`points`), in scene coordinates, moved to (x, y) and
    scaled by `s` about its own origin. `fill` and `stroke` are hex colours or `none`, not both `none`; `width`
    is the stroke's; a path that crosses itself fills by the even-odd rule."""
    outline = _outline(d, points)
    x, y = _number("shape", "x", x, -REACH, REACH), _number("shape", "y", y, -REACH, REACH)
    s = _number("shape", "s", s, .01, 100)
    fill, stroke = _paint("fill", fill), _paint("stroke", stroke)
    if fill == stroke == "none":
        raise ValueError("shape: fill and stroke can't both be none")
    width, opacity = _number("shape", "width", width, 0, 100), _number("shape", "opacity", opacity, 0, 1)
    see_through = {"opacity": f"{opacity:.3g}"} if opacity < 1 else {}
    path = P(outline, fill=fill, stroke=stroke, sw=width, fill_rule="evenodd", **see_through)
    return E("g", path, transform=f"translate({f(x)} {f(y)}) scale({s:.4g})")
