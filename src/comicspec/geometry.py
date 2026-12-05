"""SVG string helpers and small geometry utilities. Everything renders to plain SVG strings."""
import math
import re
from functools import cache
from html import escape
from string.templatelib import Template

INK = "#1E1A16"


def sn(d):
    return math.sin(math.radians(d))


def cs(d):
    return math.cos(math.radians(d))


def f(v):
    return f"{v:.1f}"


@cache
def _in_attribute(strings):
    """For each gap between a template's static strings, whether it falls inside a quoted attribute value."""
    inside, in_tag, quoted = [], False, False
    for part in strings[:-1]:
        for ch in part:
            if quoted:
                quoted = ch != '"'
            elif in_tag:
                quoted, in_tag = ch == '"', ch != ">"
            else:
                in_tag = ch == "<"
        inside.append(quoted)
    return inside


def markup(t: Template) -> str:
    """A template string as SVG or HTML. A value inside a quoted attribute is escaped, so a spec's colour or name
    can't close the attribute or add one. A value in content is markup already (an element built by `E`, say) and
    goes in as it is, unless its format spec is `text`, which escapes it as text: `t"<title>{name:text}</title>"`.
    Other format specs and conversions apply as in an f-string."""
    out = list(t.strings[:1])
    for value, attr, s in zip(t.interpolations, _in_attribute(t.strings), t.strings[1:]):
        v = value.value
        if value.conversion:
            v = {"r": repr, "s": str, "a": ascii}[value.conversion](v)
        if value.format_spec == "text":
            out.append(escape(str(v)))
        else:
            v = format(v, value.format_spec)
            out.append(escape(v) if attr else v)
        out.append(s)
    return "".join(out)


def E(tag, inner="", **a):
    """Element. Underscores in attribute names become hyphens (stroke_width -> stroke-width); values are escaped.
    `inner` is markup, put in as it is."""
    attrs = " ".join(f'{k.replace("_", "-")}="{escape(str(v))}"' for k, v in a.items())
    return f"<{tag} {attrs}>{inner}</{tag}>"


def P(d, fill="none", stroke=INK, sw=2.0, **a):
    """Path with round joins and caps."""
    return E("path", d=d, fill=fill, stroke=stroke, stroke_width=sw,
             stroke_linejoin="round", stroke_linecap="round", **a)


def poly(pts):
    return "M" + " L".join(f"{f(x)} {f(y)}" for x, y in pts) + "Z"


def hull(pts):
    """Convex hull (monotone chain)."""
    pts = sorted(set((round(x, 2), round(y, 2)) for x, y in pts))

    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def inside(pt, polygon):
    """Is pt inside the polygon (a list of points, either winding)? Ray casting."""
    x, y = pt
    hit = False
    for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1)*(x2 - x1)/(y2 - y1):
            hit = not hit
    return hit


def clearance(pt, polygon):
    """The distance from pt to the nearest point on the polygon's edges."""
    x, y = pt
    best = math.inf
    for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1]):
        dx, dy = x2 - x1, y2 - y1
        t = max(0, min(1, ((x - x1)*dx + (y - y1)*dy)/(dx*dx + dy*dy))) if dx or dy else 0
        best = min(best, math.hypot(x - x1 - t*dx, y - y1 - t*dy))
    return best


def shade(c, k=0.78):
    """Darken a hex colour; non-hex fills (pattern urls) pass through."""
    if not c.startswith("#"):
        return c
    if len(c) == 4:
        c = "#" + "".join(ch * 2 for ch in c[1:])
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02X%02X%02X" % (int(r * k), int(g * k), int(b * k))


def mix(c, other, t):
    """Blend hex colour c towards `other` by t (0..1); non-hex fills (pattern urls) pass through."""
    if not (c.startswith("#") and other.startswith("#")) or len(c) not in (4, 7) or len(other) not in (4, 7) or t <= 0:
        return c   # pattern urls and #RRGGBBAA pass through
    rgb = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)] if len(h) == 7 else [int(ch * 2, 16) for ch in h[1:4]]
    a, b = rgb(c), rgb(other)
    return "#%02X%02X%02X" % tuple(round(x + (y - x) * min(t, 1)) for x, y in zip(a, b))


def ramp(d, a, b):
    """0 up to a, 1 from b, linear between."""
    return 0.0 if d <= a else 1.0 if d >= b else (d - a) / (b - a)


# degrade: a copy of a copy. Figures and backgrounds refer to a filter by id; degrade_defs() writes each
# filter the page uses, once.
DEGRADE_RE = re.compile(r"url\(#degrade-(fig|bg)-(\d+)\)")


def degrade_id(kind, d):
    return f"degrade-{kind}-{round(d * 1000)}"


def degrade_defs(svg):
    """<filter> definitions for every degrade filter `svg` refers to. Figures: a wide blur with its alpha
    thresholded rounds the silhouette into a blob and fills the gaps between limbs; a lightly blurred copy of the
    figure sits on it, clipped to the blob. Backgrounds: blur and wash out."""
    out = []
    for kind, n in sorted(set(DEGRADE_RE.findall(svg))):
        d = int(n) / 1000
        head = (markup(t'<filter id="degrade-{kind}-{n}" x="-25%" y="-25%" width="150%" height="150%" '
                t'color-interpolation-filters="sRGB">'))
        if kind == "fig":
            body = (markup(t'<feGaussianBlur in="SourceGraphic" stdDeviation="{12 * d ** 2:.2f}" result="wide"></feGaussianBlur>'
                    t'<feColorMatrix in="wide" type="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 20 -9" '
                    t'result="blob"></feColorMatrix>'
                    t'<feGaussianBlur in="SourceGraphic" stdDeviation="{2.5 * d ** 2:.2f}" result="soft"></feGaussianBlur>'
                    t'<feComposite in="soft" in2="blob" operator="atop"></feComposite>'))
        else:
            body = (markup(t'<feGaussianBlur in="SourceGraphic" stdDeviation="{9 * d ** 1.5:.2f}"></feGaussianBlur>'
                    t'<feColorMatrix type="saturate" values="{1 - .5 * d:.2f}"></feColorMatrix>'))
        out.append(head + body + "</filter>")
    return "".join(out)
