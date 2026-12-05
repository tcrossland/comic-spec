"""SVG string helpers and small geometry utilities. Everything renders to plain SVG strings."""
import math
import re

INK = "#1E1A16"


def sn(d):
    return math.sin(math.radians(d))


def cs(d):
    return math.cos(math.radians(d))


def f(v):
    return f"{v:.1f}"


def E(tag, inner="", **a):
    """Element. Underscores in attribute names become hyphens (stroke_width -> stroke-width)."""
    attrs = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in a.items())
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
        head = (f'<filter id="degrade-{kind}-{n}" x="-25%" y="-25%" width="150%" height="150%" '
                f'color-interpolation-filters="sRGB">')
        if kind == "fig":
            body = (f'<feGaussianBlur in="SourceGraphic" stdDeviation="{12 * d ** 2:.2f}" result="wide"></feGaussianBlur>'
                    '<feColorMatrix in="wide" type="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 20 -9" '
                    'result="blob"></feColorMatrix>'
                    f'<feGaussianBlur in="SourceGraphic" stdDeviation="{2.5 * d ** 2:.2f}" result="soft"></feGaussianBlur>'
                    '<feComposite in="soft" in2="blob" operator="atop"></feComposite>')
        else:
            body = (f'<feGaussianBlur in="SourceGraphic" stdDeviation="{9 * d ** 1.5:.2f}"></feGaussianBlur>'
                    f'<feColorMatrix type="saturate" values="{1 - .5 * d:.2f}"></feColorMatrix>')
        out.append(head + body + "</filter>")
    return "".join(out)
