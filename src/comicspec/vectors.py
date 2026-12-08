"""A vector diagram's props: a `lattice` of graph-paper lines, an `arrow` with a face and stick arms, and the
`span`, the parallelogram two arrows from one tail make. All three take scene coordinates, as `shape` does, so a
tip on a lattice dot is a point the spec works out: x + i*step, y - j*step."""
import math
lazy from collections.abc import Callable
lazy from typing import Literal

from .collage import _hex, _number
from .geometry import INK, Markup, E, P, f, poly
from .kitchen import _bool
from .shape import REACH

# the lattice's lines, and how far it is ruled: past any panel a camera at the usual zooms frames
RULE = "#D3D0C8"
LEFT, RIGHT, TOP, BOTTOM = -200, 820, -100, 560
PURPLE, TEAL = "#8E5BD0", "#2FA8A0"

EYES = ("open", "closed", "wide")
MOUTHS = ("smile", "flat", "frown", "open")
ARMS = ("down", "up", "out", "none")
# an arm from the face's edge, in face radii: its elbow and its hand, for the arm on the right
ARM: frozendict[str, tuple[tuple[float, float], tuple[float, float]]] = frozendict(
    down=((1.5, .95), (1.4, 1.75)), up=((1.6, -.25), (1.9, -1.2)), out=((1.75, .2), (2.5, .05)))


def _point(name: str, key: str, v: object) -> tuple[float, float]:
    if not isinstance(v, (list, tuple)) or len(v) != 2:
        raise ValueError(f"{name}: {key} must be a point [x, y], not {v!r}")
    return _number(name, key, v[0], -REACH, REACH), _number(name, key, v[1], -REACH, REACH)


def _paint(key: str, v: object) -> str:
    """A span's fill or stroke: a hex colour, or `none`."""
    return "none" if isinstance(v, str) and v == "none" else _hex("span", key, v)


def _one_of(name: str, key: str, v: object, known: tuple[str, ...]) -> str:
    if not isinstance(v, str) or v not in known:
        raise ValueError(f"{name}: {key} must be one of {', '.join(known)}, not {v!r}")
    return v


def lattice(x: float = 160, y: float = 380, step: float = 40, dots: bool = False, color: str = RULE,
            dot: str = INK, width: float = 1.2) -> Markup:
    """Graph paper: lines `step` apart, one of each through (x, y). `dots: true` puts a bold dot of colour `dot`
    on every crossing."""
    x, y = _number("lattice", "x", x, -REACH, REACH), _number("lattice", "y", y, -REACH, REACH)
    step, width = _number("lattice", "step", step, 10, 500), _number("lattice", "width", width, .1, 20)
    color, dot, dots = _hex("lattice", "color", color), _hex("lattice", "dot", dot), _bool("lattice", "dots", dots)
    xs = [x + i*step for i in range(math.ceil((LEFT - x)/step), math.floor((RIGHT - x)/step) + 1)]
    ys = [y + j*step for j in range(math.ceil((TOP - y)/step), math.floor((BOTTOM - y)/step) + 1)]
    rules = P(" ".join([f"M{f(u)} {TOP} V{BOTTOM}" for u in xs] + [f"M{LEFT} {f(v)} H{RIGHT}" for v in ys]),
              stroke=color, sw=round(width, 2))
    if not dots:
        return rules
    # each dot a stroke too short to see but for its round caps: one path, not a circle a crossing
    return rules + P(" ".join(f"M{f(u)} {f(v)} h.1" for v in ys for u in xs), stroke=dot,
                     sw=round(max(4.0, step*.14), 2))


def span(x: float = 160, y: float = 380, a: tuple[float, float] = (400, 380), b: tuple[float, float] = (160, 220),
         fill: str = PURPLE, stroke: str = INK, opacity: float = .35, width: float = 2,
         dash: bool = False) -> Markup:
    """The parallelogram that two arrows from (x, y) span, one to `a` and one to `b`. `opacity` is the fill's;
    `dash: true` dashes the outline. With `a` and `b` on one line through (x, y) it is that line, drawn once."""
    x, y = _number("span", "x", x, -REACH, REACH), _number("span", "y", y, -REACH, REACH)
    (ax, ay), (bx, by) = _point("span", "a", a), _point("span", "b", b)
    fill, stroke = _paint("fill", fill), _paint("stroke", stroke)
    if fill == stroke == "none":
        raise ValueError("span: fill and stroke can't both be none")
    opacity, width = _number("span", "opacity", opacity, 0, 1), _number("span", "width", width, 0, 100)
    if (fill == "none" or opacity == 0) and (stroke == "none" or width == 0):
        raise ValueError(f"span: {'fill: none' if fill == 'none' else 'opacity: 0'} with "
                         f"{'stroke: none' if stroke == 'none' else 'width: 0'} draws nothing")
    dashed = {"stroke_dasharray": "7 6"} if _bool("span", "dash", dash) else {}
    corners = [(x, y), (ax, ay), (ax + bx - x, ay + by - y), (bx, by)]
    outline = poly(corners)
    # on one line to within a billionth of the area the two lengths could span, whatever the span's size
    if abs((ax - x)*(by - y) - (ay - y)*(bx - x)) <= 1e-9*math.hypot(ax - x, ay - y)*math.hypot(bx - x, by - y):
        # no area: the line between its far ends, once, so a dashed one's dashes don't fall on each other
        (px, py), (qx, qy) = min(corners), max(corners)
        if (px, py) == (qx, qy):
            raise ValueError(f"span: a and b can't both lie on ({x:g}, {y:g})")
        if stroke == "none" or width == 0:
            raise ValueError("span: a and b lie on one line through (x, y), which needs a stroke and a width "
                             "to show")
        outline = f"M{f(px)} {f(py)} L{f(qx)} {f(qy)}"
    return P(outline, fill=fill, stroke=stroke, sw=round(width, 2), fill_opacity=f"{opacity:.3g}", **dashed)


def _eyes(eyes: str, cx: float, cy: float, r: float) -> Markup:
    out = ""
    for side in (-1, 1):
        ex, ey = cx + side*.38*r, cy - .16*r
        if eyes == "closed":
            out += P(f"M{f(ex - .2*r)} {f(ey)} Q{f(ex)} {f(ey + .22*r)} {f(ex + .2*r)} {f(ey)}", sw=1.4)
        elif eyes == "wide":
            out += (E("circle", cx=f(ex), cy=f(ey), r=f(.27*r), fill="#FFFFFF", stroke=INK, stroke_width=1.1)
                    + E("circle", cx=f(ex), cy=f(ey), r=f(.11*r), fill=INK))
        else:
            out += E("circle", cx=f(ex), cy=f(ey), r=f(max(1.3, .14*r)), fill=INK)
    return out


def _mouth(mouth: str, cx: float, cy: float, r: float) -> Markup:
    my, w = cy + .42*r, .32*r
    if mouth == "open":
        return E("ellipse", cx=f(cx), cy=f(my), rx=f(.17*r), ry=f(.21*r), fill=INK)
    bend = {"smile": .3*r, "flat": 0.0, "frown": -.3*r}[mouth]
    return P(f"M{f(cx - w)} {f(my - bend/2)} Q{f(cx)} {f(my + bend)} {f(cx + w)} {f(my - bend/2)}", sw=1.5)


def _arm(arm: str, side: int, cx: float, cy: float, r: float) -> Markup:
    if arm == "none":
        return ""
    (ex, ey), (hx, hy) = ARM[arm]
    hand = (cx + side*hx*r, cy + hy*r)
    return (P(f"M{f(cx + side*.8*r)} {f(cy + .45*r)} L{f(cx + side*ex*r)} {f(cy + ey*r)} L{f(hand[0])} {f(hand[1])}",
              sw=2)
            + E("circle", cx=f(hand[0]), cy=f(hand[1]), r=f(max(1.6, .14*r)), fill=INK))


def arrow(x: float = 160, y: float = 380, to: tuple[float, float] = (160, 220), color: str = PURPLE,
          width: float = 12, r: float = 13, at: float = .6,
          eyes: Literal["open", "closed", "wide"] = "open",
          mouth: Literal["smile", "flat", "frown", "open"] = "smile",
          arms: Literal["down", "up", "out", "none"] | tuple[str, str] = "down", face: bool = True,
          dot: bool = True) -> Markup:
    """An arrow from its tail at (x, y) to its tip at `to`, `width` thick, with a round face of radius `r` a
    fraction `at` of the way along. The face and its stick arms stay upright however the arrow leans. `arms` is
    one pose for both, or the pair [left, right]. `face: false` draws a bare arrow, and `dot: false` leaves the
    bold dot off its tail."""
    x, y = _number("arrow", "x", x, -REACH, REACH), _number("arrow", "y", y, -REACH, REACH)
    tx, ty = _point("arrow", "to", to)
    length = math.hypot(tx - x, ty - y)
    if length < 1:
        raise ValueError(f"arrow: to must lie at least 1 from the tail at ({x:g}, {y:g}), not {list(to)!r}")
    color = _hex("arrow", "color", color)
    width, r = _number("arrow", "width", width, 1, 200), _number("arrow", "r", r, 4, 500)
    at = _number("arrow", "at", at, 0, 1)
    look, lips = _one_of("arrow", "eyes", eyes, EYES), _one_of("arrow", "mouth", mouth, MOUTHS)
    if isinstance(arms, str):
        arms = (arms, arms)
    if not isinstance(arms, (list, tuple)) or len(arms) != 2:
        raise ValueError(f"arrow: arms must be one of {', '.join(ARMS)}, or a pair of them [left, right], "
                         f"not {arms!r}")
    left, right = (_one_of("arrow", "arms", a, ARMS) for a in arms)
    face, dot = _bool("arrow", "face", face), _bool("arrow", "dot", dot)

    ux, uy = (tx - x)/length, (ty - y)/length   # along the arrow, and (-uy, ux) across it
    head = min(2.2*width + 8, length*.5)        # the head's length, and half its width
    wing, half = 1.2*width + 4, width/2
    bx, by = tx - ux*head, ty - uy*head
    across = lambda px, py, d: (px - uy*d, py + ux*d)
    body = P(poly([across(x, y, half), across(bx, by, half), across(bx, by, wing), (tx, ty),
                   across(bx, by, -wing), across(bx, by, -half), across(x, y, -half)]), fill=color, sw=2)
    out = body
    if dot:
        out += E("circle", cx=f(x), cy=f(y), r=f(half + 3), fill=INK)
    if face:
        cx, cy = x + ux*length*at, y + uy*length*at
        out += (_arm(left, -1, cx, cy, r) + _arm(right, 1, cx, cy, r)
                + E("circle", cx=f(cx), cy=f(cy), r=f(r), fill=color, stroke=INK, stroke_width=2)
                + _eyes(look, cx, cy, r) + _mouth(lips, cx, cy, r))
    return out


VECTOR_PROPS: frozendict[str, Callable[..., Markup]] = frozendict(lattice=lattice, arrow=arrow, span=span)
