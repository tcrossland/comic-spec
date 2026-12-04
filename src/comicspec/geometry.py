"""SVG string helpers and small geometry utilities. Everything renders to plain SVG strings."""
import math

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


def shade(c, k=0.78):
    """Darken a hex colour; non-hex fills (pattern urls) pass through."""
    if not c.startswith("#"):
        return c
    if len(c) == 4:
        c = "#" + "".join(ch * 2 for ch in c[1:])
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02X%02X%02X" % (int(r * k), int(g * k), int(b * k))
