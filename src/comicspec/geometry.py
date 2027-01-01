"""SVG string helpers and small geometry utilities. Everything renders to plain SVG strings."""
import math
import re
from functools import cache
from html import escape
lazy from collections.abc import Callable, Mapping, Sequence
from string.templatelib import Template
lazy from typing import Any

INK = "#1E1A16"
HEX = re.compile(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})")   # a hex colour, as a spec may give one

# Shapes the modules share. Markup is SVG or HTML text; a figure's, a prop's or a spec entry's keys are Params.
type Point = tuple[float, float]
type Box = tuple[float, float, float, float]   # x0, y0, x1, y1
type Markup = str
type Params = Mapping[str, Any]

CONVERSIONS: frozendict[str, Callable[[object], str]] = frozendict(r=repr, s=str, a=ascii)   # !r, !s and !a


def sn(d: float) -> float:
    return math.sin(math.radians(d))


def cs(d: float) -> float:
    return math.cos(math.radians(d))


def settled(v: float) -> float:
    """`v` without its last few bits, in which one computer's sines differ from another's: take it before rounding a
    number further or making an id of it, or one that lies on a half goes up on one machine and down on the next."""
    return round(v, 9)


def f(v: float) -> str:
    return f"{settled(v):.1f}"


@cache
def _in_attribute(strings: tuple[str, ...]) -> tuple[bool, ...]:
    """For each gap between a template's static strings, whether it falls inside a quoted attribute value (single
    or double quotes); False means content. A gap inside a tag but outside quotes is refused: a value there could
    add an attribute, and there is nothing to escape it against. A template must start outside any tag."""
    inside: list[bool] = []
    in_tag, quote = False, ""
    for i, part in enumerate(strings[:-1]):
        for ch in part:
            if quote:
                quote = "" if ch == quote else quote
            elif in_tag:
                quote, in_tag = ch if ch in "\"'" else "", ch != ">"
            else:
                in_tag = ch == "<"
        if in_tag and not quote:
            raise ValueError(f"a template's value {i + 1} sits inside a tag but not in a quoted attribute: "
                             f"{"{}".join(strings)!r}")
        inside.append(bool(quote))
    return tuple(inside)


def markup(t: Template) -> Markup:
    """A template string as SVG or HTML. A value inside a quoted attribute is escaped, so a spec's colour or name
    can't close the attribute or add one. A value in content is markup already (an element built by `E`, say) and
    goes in as it is, unless its format spec is `text`, which escapes it as text: `t"<title>{name:text}</title>"`.
    Other format specs and conversions apply as in an f-string."""
    out = list(t.strings[:1])
    for value, attr, s in zip(t.interpolations, _in_attribute(t.strings), t.strings[1:]):
        v = value.value
        if value.conversion:
            v = CONVERSIONS[value.conversion](v)
        if value.format_spec == "text":
            out.append(escape(str(v)))
        else:
            v = format(v, value.format_spec)
            out.append(escape(v) if attr else v)
        out.append(s)
    return "".join(out)


def E(tag: str, inner: Markup = "", /, **a: object) -> Markup:
    """Element. Underscores in attribute names become hyphens (stroke_width -> stroke-width); values are escaped.
    `inner` is markup, put in as it is."""
    attrs = " ".join(f'{k.replace("_", "-")}="{escape(str(v))}"' for k, v in a.items())
    return f"<{tag} {attrs}>{inner}</{tag}>"


def P(d: str, fill: str = "none", stroke: str = INK, sw: float = 2.0, **a: object) -> Markup:
    """Path with round joins and caps."""
    return E("path", d=d, fill=fill, stroke=stroke, stroke_width=sw,
             stroke_linejoin="round", stroke_linecap="round", **a)


# An outline drawn with a fill stroked over it along the same path, as a limb is: the outline's opening up to its
# width (1), the path (2), the outline's width (3), what lies between (4) and the fill's width (5).
PAIR = r'(<path d="([^"]+)"[^>]*?stroke-width=")([\d.]+)("[^>]*></path><path d="\2"[^>]*?stroke-width=")([\d.]+)'


def cubic(b: tuple[Point, Point, Point, Point], t: float) -> Point:
    """The point at `t` (0 to 1) along the cubic Bezier segment `b`: start, two controls, end."""
    u = 1 - t
    return (u**3*b[0][0] + 3*u*u*t*b[1][0] + 3*u*t*t*b[2][0] + t**3*b[3][0],
            u**3*b[0][1] + 3*u*u*t*b[1][1] + 3*u*t*t*b[2][1] + t**3*b[3][1])


def poly(pts: Sequence[Point]) -> str:
    return "M" + " L".join(f"{f(x)} {f(y)}" for x, y in pts) + "Z"


def wave(a: Point, b: Point, n: int, amp: float) -> str:
    """Path commands for a wavy line from a to b, for a path already at a: n half-waves, each a quadratic curve
    bulging `amp` to one side of the straight line, alternating sides; a negative amp starts on the other side.
    Hair, a hem, water: any edge that ripples. With amp 0 the line is straight."""
    (ax, ay), (bx, by) = a, b
    length = math.hypot(bx - ax, by - ay) or 1
    nx, ny = (by - ay)/length, -(bx - ax)/length   # a unit normal to the line
    out = []
    for i in range(n):
        t0, t1, side = i/n, (i + 1)/n, -1 if i % 2 == 0 else 1
        mx, my = ax + (bx - ax)*(t0 + t1)/2, ay + (by - ay)*(t0 + t1)/2
        out.append(f"Q{f(mx + side*2*amp*nx)} {f(my + side*2*amp*ny)} {f(ax + (bx - ax)*t1)} {f(ay + (by - ay)*t1)}")
    return " ".join(out)


def fringe(left: Point, apex: Point, right: Point, n: int) -> tuple[str, str]:
    """A fringe cut straight across: the path of its shape, the hairline curving from `left` up to `apex` and
    down to `right`, closed by the straight cut back to `left` (left and right lie on the cut); and the path of
    n strand lines rising from the cut, evenly spaced, each 45% of the way from the cut to the apex's height."""
    (lx, ly), (ax, ay), (rx, ry) = left, apex, right
    shape = f"M{f(lx)} {f(ly)} Q{f(lx)} {f(ay)} {f(ax)} {f(ay)} Q{f(rx)} {f(ay)} {f(rx)} {f(ry)}Z"
    strands = " ".join(f"M{f(lx + (rx - lx)*(i + 1)/(n + 1))} {f(ly + (ry - ly)*(i + 1)/(n + 1))} "
                       f"L{f(lx + (rx - lx)*(i + 1)/(n + 1))} {f(ly + (ry - ly)*(i + 1)/(n + 1) - .45*(ly - ay))}"
                       for i in range(n))
    return shape, strands


def outset(pts: Sequence[Point], r: float) -> list[Point]:
    """The hull round `pts` pushed out by about r: the hull of an octagon of radius r round each point, at least
    .92 r out from every point."""
    return hull([(x + r*math.cos(a*math.pi/4), y + r*math.sin(a*math.pi/4)) for x, y in pts for a in range(8)])


def hull(pts: Sequence[Point]) -> list[Point]:
    """Convex hull (monotone chain)."""
    pts = sorted(set((round(x, 2), round(y, 2)) for x, y in pts))

    def cr(o: Point, a: Point, b: Point) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo: list[Point] = []
    up: list[Point] = []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def above(polygon: Sequence[Point], y0: float) -> list[Point]:
    """The part of a convex polygon at or above the line y = y0 (y runs down the page)."""
    out: list[Point] = []
    for (ax, ay), (bx, by) in zip(polygon, [*polygon[1:], *polygon[:1]]):
        if ay <= y0:
            out.append((ax, ay))
        if (ay <= y0) != (by <= y0):
            out.append((ax + (y0 - ay)/(by - ay)*(bx - ax), y0))
    return out


def halved(polygon: Sequence[Point], at: Point, towards: Point) -> list[Point]:
    """The part of a convex polygon on the `towards` side of the line through `at` that `towards` is normal to."""
    side = lambda q: (q[0] - at[0])*towards[0] + (q[1] - at[1])*towards[1]
    out: list[Point] = []
    for a, b in zip(polygon, [*polygon[1:], *polygon[:1]]):
        sa, sb = side(a), side(b)
        if sa >= 0:
            out.append(a)
        if (sa >= 0) != (sb >= 0):
            t = sa/(sa - sb)
            out.append((a[0] + t*(b[0] - a[0]), a[1] + t*(b[1] - a[1])))
    return out


def inside(pt: Point, polygon: Sequence[Point]) -> bool:
    """Is pt inside the polygon (a list of points, either winding)? Ray casting."""
    x, y = pt
    hit = False
    for (x1, y1), (x2, y2) in zip(polygon, [*polygon[1:], *polygon[:1]]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1)*(x2 - x1)/(y2 - y1):
            hit = not hit
    return hit


def clearance(pt: Point, polygon: Sequence[Point]) -> float:
    """The distance from pt to the nearest point on the polygon's edges."""
    x, y = pt
    best = math.inf
    for (x1, y1), (x2, y2) in zip(polygon, [*polygon[1:], *polygon[:1]]):
        dx, dy = x2 - x1, y2 - y1
        t = max(0, min(1, ((x - x1)*dx + (y - y1)*dy)/(dx*dx + dy*dy))) if dx or dy else 0
        best = min(best, math.hypot(x - x1 - t*dx, y - y1 - t*dy))
    return best


def shade(c: str, k: float = 0.78) -> str:
    """Darken a hex colour; non-hex fills (pattern urls) pass through."""
    if not c.startswith("#"):
        return c
    if len(c) == 4:
        c = "#" + "".join(ch * 2 for ch in c[1:])
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02X%02X%02X" % (int(r * k), int(g * k), int(b * k))


def mix(c: str, other: str, t: float) -> str:
    """Blend hex colour c towards `other` by t (0..1); non-hex fills (pattern urls) pass through."""
    if not (c.startswith("#") and other.startswith("#")) or len(c) not in (4, 7) or len(other) not in (4, 7) or t <= 0:
        return c   # pattern urls and #RRGGBBAA pass through
    def rgb(h: str) -> list[int]:
        return [int(h[i:i + 2], 16) for i in (1, 3, 5)] if len(h) == 7 else [int(ch * 2, 16) for ch in h[1:4]]

    a, b = rgb(c), rgb(other)
    return "#%02X%02X%02X" % tuple(round(x + (y - x) * min(t, 1)) for x, y in zip(a, b))


def ramp(d: float, a: float, b: float) -> float:
    """0 up to a, 1 from b, linear between."""
    return 0.0 if d <= a else 1.0 if d >= b else (d - a) / (b - a)


# degrade: a copy of a copy. Figures and backgrounds refer to a filter by id; degrade_defs() writes each
# filter the page uses, once.
DEGRADE_RE = re.compile(r"url\(#degrade-(fig|bg)-(\d+)\)")


def degrade_id(kind: str, d: float) -> str:
    return f"degrade-{kind}-{round(d * 1000)}"


def degrade_defs(svg: Markup) -> Markup:
    """<filter> definitions for every degrade filter `svg` refers to. Figures: a wide blur with its alpha
    thresholded rounds the silhouette into a blob and fills the gaps between limbs; a lightly blurred copy of the
    figure sits on it, clipped to the blob. Backgrounds: blur and wash out."""
    out = []
    for kind, n in sorted(set(DEGRADE_RE.findall(svg))):
        d = int(n) / 1000
        head = markup(t'<filter id="degrade-{kind}-{n}" x="-25%" y="-25%" width="150%" height="150%" '
                      t'color-interpolation-filters="sRGB">')
        if kind == "fig":
            body = markup(t'<feGaussianBlur in="SourceGraphic" stdDeviation="{12 * d ** 2:.2f}" result="wide"></feGaussianBlur>'
                          t'<feColorMatrix in="wide" type="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 20 -9" '
                          t'result="blob"></feColorMatrix>'
                          t'<feGaussianBlur in="SourceGraphic" stdDeviation="{2.5 * d ** 2:.2f}" result="soft"></feGaussianBlur>'
                          t'<feComposite in="soft" in2="blob" operator="atop"></feComposite>')
        else:
            body = markup(t'<feGaussianBlur in="SourceGraphic" stdDeviation="{9 * d ** 1.5:.2f}"></feGaussianBlur>'
                          t'<feColorMatrix type="saturate" values="{1 - .5 * d:.2f}"></feColorMatrix>')
        out.append(head + body + "</filter>")
    return "".join(out)


# saturate: a background or prop drawn with less colour. Like degrade, each refers to a filter by id, written once.
SATURATE_RE = re.compile(r"url\(#saturate-(\d+)\)")


def saturate_id(s: float) -> str:
    return f"saturate-{round(s * 1000)}"


def saturate_defs(svg: Markup) -> Markup:
    """<filter> definitions for every saturate filter `svg` refers to: its colours kept to the fraction in its id."""
    return "".join(markup(t'<filter id="saturate-{n}" color-interpolation-filters="sRGB">'
                          t'<feColorMatrix type="saturate" values="{int(n) / 1000:.3f}"></feColorMatrix></filter>')
                   for n in sorted(set(SATURATE_RE.findall(svg)), key=int))
