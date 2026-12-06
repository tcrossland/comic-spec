"""Emanations: what a cast member gives off, drawn round its head. `emit: love` floats hearts round a person's head,
a cephalopod's mantle or an AI's mark; `gloom` hangs a raincloud over it; `peace` glows behind it.

Each kind is drawn round a box centred on the origin, `rx` across and `ry` up and down from its centre (a head,
a mantle, a mark), so the host places and scales it as it does a thinking ring: inside its head's group, and
under the figure's `s`. `unit` sizes the glyphs (hearts, clouds) against a person's head, so an AI's smaller mark
can draw them in proportion. The kinds are still: they draw no animation.

`glow` is the glow line: one path stroked three times, wide and faint to narrow and pale, with no SVG filter, so
a PNG and the strip palettes draw it as a browser does."""
lazy from typing import Any

from .geometry import HEX, Markup, P, f, markup, mix, shade, sn

KINDS = ("gloom", "love", "peace")
COLOURS = {"gloom": "#2E2A4A", "love": "#E0457B", "peace": "#F2C94C"}   # each kind's colour when none is given
KEYS = ("kind", "colour", "size")
SIZES = (.5, 2)   # the range of `size`, a scale on the glyphs and how far they spread
WHITE = "#FFFFFF"

type Emanation = dict[str, Any]


def _w(v: float) -> float:
    """A stroke width, to a tenth."""
    return round(v, 1)


def _one(v: object) -> Emanation:
    """One emanation, a kind's name or a mapping of `KEYS`, as a full mapping, or an error naming the key."""
    if isinstance(v, str):
        v = {"kind": v}
    if not isinstance(v, dict):
        raise ValueError(f"emit takes a kind ({', '.join(KINDS)}), a mapping of {', '.join(KEYS)}, or a list of "
                         f"them, not {v!r}")
    unknown = sorted(set(map(str, v)) - set(KEYS))
    if unknown:
        raise ValueError(f"emit has no {', '.join(unknown)}: use {', '.join(KEYS)}")
    kind = v.get("kind")
    if not isinstance(kind, str) or kind not in KINDS:
        raise ValueError(f"emit: kind must be one of {', '.join(KINDS)}, not {kind!r}")
    colour = v.get("colour")
    if colour is None:   # null keeps the kind's own colour
        colour = COLOURS[kind]
    if not isinstance(colour, str) or not HEX.fullmatch(colour):
        raise ValueError(f"emit: {kind}'s colour must be a hex colour such as {COLOURS[kind]}, not {colour!r}")
    size = v.get("size")
    if size is None:
        size = 1
    lo, hi = SIZES
    if isinstance(size, bool) or not isinstance(size, (int, float)) or not lo <= size <= hi:   # refuses nan and inf
        raise ValueError(f"emit: {kind}'s size must be a number from {lo:g} to {hi:g}, not {size!r}")
    return {"kind": kind, "colour": colour, "size": size}


def emit_checked(v: object) -> tuple[Emanation, ...]:
    """A cast member's `emit` as a tuple of full mappings, none for `null`, `false` or an empty list. Each kind
    may be given once."""
    if v is None or v is False:
        return ()
    es = tuple(_one(x) for x in (v if isinstance(v, list) else [v]))
    kinds = [e["kind"] for e in es]
    if twice := sorted({k for k in kinds if kinds.count(k) > 1}):
        raise ValueError(f"emit names {', '.join(twice)} more than once")
    return es


def glow(d: str, colour: str, width: float) -> Markup:
    """The glow line: the path `d` stroked wide and faint in `colour`, narrower and stronger, then a pale core."""
    return (P(d, stroke=colour, sw=_w(width*3.2), opacity=".25")
            + P(d, stroke=colour, sw=_w(width*1.8), opacity=".55")
            + P(d, stroke=mix(colour, WHITE, .55), sw=_w(width)))


def heart(x: float, y: float, h: float, turn: float, colour: str) -> Markup:
    """A heart `h` tall, centred on (x, y), turned `turn` degrees."""
    w = h*.55
    d = (f"M0 {f(h*.42)} C{f(-w*1.1)} {f(-h*.05)} {f(-w*.95)} {f(-h*.62)} 0 {f(-h*.26)} "
         f"C{f(w*.95)} {f(-h*.62)} {f(w*1.1)} {f(-h*.05)} 0 {f(h*.42)}Z")
    return markup(t'<g transform="translate({f(x)} {f(y)}) rotate({f(turn)})">'
                  t'{P(d, fill=colour, stroke=shade(colour, .6), sw=_w(max(.8, h*.09)))}</g>')


def cloud(cx: float, cy: float, w: float, h: float, fill: str, stroke: str, sw: float) -> Markup:
    """A flat-bottomed cloud `w` wide and `h` tall, centred on (cx, cy): four puffs over a straight base."""
    x0, x1, base = cx - w/2, cx + w/2, cy + h/2
    puffs = ((.0, .45), (.24, .8), (.55, 1), (.82, .62), (1, .4))   # where each puff's top is, along and up
    d = f"M{f(x0)} {f(base)}"
    for (a, ha), (b, hb) in zip(puffs, puffs[1:]):
        xa, xb = x0 + a*w, x0 + b*w
        top = base - h*max(ha, hb)
        d += f" C{f(xa)} {f(top - h*.25)} {f(xb)} {f(top - h*.25)} {f(xb)} {f(base - h*hb*.6)}"
    d += f" C{f(x1 + h*.2)} {f(base - h*.2)} {f(x1)} {f(base)} {f(x1)} {f(base)}Z"
    return P(d, fill=fill, stroke=stroke, sw=_w(sw))


def _gloom(e: Emanation, rx: float, ry: float, side: int, g: float) -> tuple[Markup, Markup]:
    """A raincloud over the head and ragged lines falling from it, those over the head stopping at its top and
    those beside it falling to the eyes."""
    c = e["colour"]
    w, h = max(3.1*rx, 60*g), 14*g
    cy = -ry - 24*g
    lines = []
    n = 9
    for i in range(n):
        x = (i/(n - 1) - .5)*w*.84
        top = cy + h*.5
        end = -ry - 5*g if abs(x) < rx*1.05 else -ry*.15 + (i % 2)*6*g
        if end - top < 4*g:
            continue
        steps = max(2, round((end - top)/(7*g)))
        pts = " ".join(f"L{f(x + (1.6*g if k % 2 else -1.6*g)*(k < steps))} {f(top + (end - top)*k/steps)}"
                       for k in range(1, steps + 1))
        lines.append(f"M{f(x)} {f(top)} {pts}")
    rain = P(" ".join(lines), stroke=c, sw=_w(1.3*g), opacity=".8")
    return "", rain + cloud(0, cy, w, h, mix(c, WHITE, .45), c, 1.4*g)


# where love's hearts float, as (across, up) in the box's half-widths, how tall (against a person's head), and turn
HEARTS = ((-1.45, -.55, 11, -18), (1.5, -.85, 8, 16), (-.85, -1.55, 8, -8), (.7, -1.6, 12, 10), (1.65, .1, 6.5, 24))


def _love(e: Emanation, rx: float, ry: float, side: int, g: float) -> tuple[Markup, Markup]:
    """Five hearts of two sizes floating round the top of the head, drifting a little towards the side it faces."""
    c = e["colour"]
    reach = 1 + .25*(e["size"] - 1)
    return "", "".join(heart(side*(a*rx*reach + 4*g), b*ry*reach, h*g, side*t, c) for a, b, h, t in HEARTS)


def _peace(e: Emanation, rx: float, ry: float, side: int, g: float) -> tuple[Markup, Markup]:
    """A soft glowing ring behind the head, wide enough to take in the shoulders' tops, over a faint wash."""
    c = e["colour"]
    a, b = 1.6*rx*e["size"]**.5, 1.6*ry*e["size"]**.5
    d = (f"M{f(-a)} 0 A{f(a)} {f(b)} 0 1 1 {f(a)} 0 A{f(a)} {f(b)} 0 1 1 {f(-a)} 0Z")
    wash = P(d, fill=c, stroke="none", opacity=".22")
    return wash + glow(d, c, 2.4*g), ""


DRAW = {"gloom": _gloom, "love": _love, "peace": _peace}


def emanations(es: tuple[Emanation, ...], rx: float, ry: float, yaw: float = 0, unit: float = 1) -> tuple[Markup, Markup]:
    """(behind, over): the emanations round a box `rx` by `ry` from its centre at the origin, for drawing behind
    the host and over it. yaw (degrees) says which side the head faces, for what drifts that way."""
    side = -1 if sn(yaw) < -.2 else 1
    behind, over = [], []
    for e in es:
        b, o = DRAW[e["kind"]](e, rx, ry, side, unit*e["size"])
        behind.append(b)
        over.append(o)
    return "".join(behind), "".join(over)

