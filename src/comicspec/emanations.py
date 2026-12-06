"""Emanations: what a cast member gives off, drawn round its head. `emit: love` floats hearts round a person's head,
a cephalopod's mantle or an AI's mark; `gloom` hangs a raincloud over it; `peace` glows behind it; `anger` boils
in a scribble and puffs steam; `sparkle` scatters sparkles and flowers behind it; `sleep` trails Zs; `music`
sends notes up from it, sweet or sour.

Each kind is drawn round a box centred on the origin, `rx` across and `ry` up and down from its centre (a head,
a mantle, a mark), so the host places and scales it as it does a thinking ring: inside its head's group, and
under the figure's `s`. `unit` sizes the glyphs (hearts, clouds) against a person's head, so an AI's smaller mark
can draw them in proportion. The kinds are still: they draw no animation.

`glow` is the glow line: one path stroked three times, wide and faint to narrow and pale, with no SVG filter, so
a PNG and the strip palettes draw it as a browser does."""
lazy from typing import Any

from .geometry import HEX, Markup, P, cs, f, markup, mix, shade, sn

KINDS = ("gloom", "love", "peace", "anger", "sparkle", "sleep", "music")
COLOURS = {"gloom": "#2E2A4A", "love": "#E0457B", "peace": "#F2C94C", "anger": "#D23A2E", "sparkle": "#E879AE",
           "sleep": "#4A5FA8", "music": "#33335C"}   # each kind's colour when none is given
KEYS = ("kind", "colour", "size", "tune")
TUNES = ("sweet", "sour")   # music's: round notes on a smooth curve, or crooked notes on a jagged one
STEAM, STEAM_LINE = "#F4F4F4", "#8A8A8E"   # anger's steam puffs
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
    tune = v.get("tune")
    if kind != "music":
        if tune is not None:
            raise ValueError(f"emit: tune is music's, not {kind}'s")
        return {"kind": kind, "colour": colour, "size": size}
    if tune is None:
        tune = "sweet"
    if not isinstance(tune, str) or tune not in TUNES:
        raise ValueError(f"emit: music's tune must be {' or '.join(TUNES)}, not {tune!r}")
    return {"kind": kind, "colour": colour, "size": size, "tune": tune}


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


def puff(cx: float, cy: float, r: float, sw: float) -> Markup:
    """A puff of steam, three overlapping circles round (cx, cy), `r` the middle one's radius."""
    return "".join(markup(t'<circle cx="{f(cx + dx*r)}" cy="{f(cy + dy*r)}" r="{f(k*r)}" fill="{STEAM}" '
                          t'stroke="{STEAM_LINE}" stroke-width="{_w(sw)}"/>')
                   for dx, dy, k in ((-.75, .25, .7), (.75, .2, .75), (0, 0, 1)))


def _anger(e: Emanation, rx: float, ry: float, side: int, g: float) -> tuple[Markup, Markup]:
    """A boiling scribble over the head, a little to the side it faces, and a puff of steam at each temple."""
    c = e["colour"]
    cx, cy, a, b = side*.5*rx, -ry - 17*g, 13*g, 6*g
    loop = lambda s: b*(1 + .35*sn(s*5.5))   # loops that swell and shrink, so the tangle isn't regular
    pts = [(cx + a*cs(s*2) + loop(s)*cs(s*14.5), cy + .55*a*sn(s*2) + .9*loop(s)*sn(s*14.5)) for s in range(0, 236)]
    scribble = P("M" + " L".join(f"{f(x)} {f(y)}" for x, y in pts), stroke=c, sw=_w(1.5*g))
    steam = "".join(puff(k*(rx + 13*g), -.4*ry - 6*g, 6*g, 1.1*g) for k in (-1, 1))
    return "", steam + scribble


def sparkle(x: float, y: float, r: float, fill: str, stroke: str, sw: float) -> Markup:
    """A four-pointed sparkle `r` from its centre to each tip, its sides drawn in."""
    i = r*.22
    d = (f"M{f(x)} {f(y - r)} Q{f(x + i)} {f(y - i)} {f(x + r)} {f(y)} Q{f(x + i)} {f(y + i)} {f(x)} {f(y + r)} "
         f"Q{f(x - i)} {f(y + i)} {f(x - r)} {f(y)} Q{f(x - i)} {f(y - i)} {f(x)} {f(y - r)}Z")
    return P(d, fill=fill, stroke=stroke, sw=_w(sw))


def flower(x: float, y: float, r: float, fill: str, stroke: str, sw: float, centre: str) -> Markup:
    """A five-petalled flower `r` across each petal's reach, its centre a dot in `centre`."""
    petals = "".join(markup(t'<ellipse cx="{f(x + .55*r*sn(a))}" cy="{f(y - .55*r*cs(a))}" rx="{f(.32*r)}" '
                            t'ry="{f(.5*r)}" transform="rotate({a} {f(x + .55*r*sn(a))} {f(y - .55*r*cs(a))})" '
                            t'fill="{fill}" stroke="{stroke}" stroke-width="{_w(sw)}"/>') for a in range(0, 360, 72))
    return petals + markup(t'<circle cx="{f(x)}" cy="{f(y)}" r="{f(.26*r)}" fill="{centre}"/>')


# sparkle's glyphs, as (across, up) in the box's half-widths, size against a person's head, and whether a flower
SPARKLES = ((-1.75, -.9, 9, False), (1.8, -.5, 7, False), (-1.25, -1.75, 6, False), (1.35, -1.55, 10, False),
            (-2.0, .6, 6, False), (2.05, .95, 8, False), (-1.55, 1.45, 8, True), (1.6, -1.05, 7, True),
            (-2.1, -.25, 7, True), (1.95, 1.7, 6, True))


def _sparkle(e: Emanation, rx: float, ry: float, side: int, g: float) -> tuple[Markup, Markup]:
    """Sparkles and small flowers scattered behind the head and the tops of the shoulders, the backdrop a romance
    comic gives a figure in love."""
    c = e["colour"]
    pale, line = mix(c, WHITE, .7), shade(c, .8)
    return "".join(flower(side*a*rx, b*ry, k*g, pale, line, 1.1*g, c) if bloom else
                   sparkle(side*a*rx, b*ry, k*g, pale, line, 1.1*g) for a, b, k, bloom in SPARKLES), ""


def zed(x: float, y: float, h: float, colour: str) -> Markup:
    """A Z `h` tall, its top left at (x, y), drawn as three strokes rather than lettered."""
    w = .8*h
    return P(f"M{f(x)} {f(y)} H{f(x + w)} L{f(x)} {f(y + h)} H{f(x + w)}", stroke=colour, sw=_w(max(1, h*.16)))


# sleep's Zs and music's notes, as (across, up) in the box's half-widths and size against a person's head; each
# trail runs out from the side the head faces, the Zs from the temple up, the notes from the mouth outwards
ZEDS = ((.95, -1.05, 7), (1.45, -1.65, 10), (2.05, -2.4, 13))
NOTES = ((1.4, .3, 11, 15), (2.05, -.15, 13, -10), (2.7, -.75, 11, 20))


def _sleep(e: Emanation, rx: float, ry: float, side: int, g: float) -> tuple[Markup, Markup]:
    """Three Zs rising and growing from the temple the head faces."""
    c = e["colour"]
    return "", "".join(zed(side*a*rx - (.8*h*g if side < 0 else 0), b*ry - h*g/2, h*g, c) for a, b, h in ZEDS)


def note(x: float, y: float, h: float, turn: float, colour: str, sour: bool) -> Markup:
    """A quaver `h` tall with its head at (x, y), turned `turn` degrees: an oval head, a stem and a flag, or for a
    sour note a squared head on a bent stem and a broken flag."""
    hr = .26*h
    if sour:
        head = P(f"M{f(-hr)} 0 L0 {f(-hr*.8)} L{f(hr)} 0 L0 {f(hr*.8)}Z", fill=colour, stroke=colour, sw=_w(h*.06))
        stem = P(f"M{f(hr*.9)} 0 L{f(hr*1.3)} {f(-h*.5)} L{f(hr*.8)} {f(-h)} L{f(hr*1.9)} {f(-h*.7)} "
                 f"M{f(hr*1.6)} {f(-h*.55)} L{f(hr*2.4)} {f(-h*.4)}", stroke=colour, sw=_w(h*.1))
    else:
        head = markup(t'<ellipse cx="0" cy="0" rx="{f(hr)}" ry="{f(hr*.72)}" transform="rotate(-25)" fill="{colour}"/>')
        stem = P(f"M{f(hr*.9)} {f(-hr*.3)} V{f(-h)} C{f(hr*.9 + h*.3)} {f(-h*.8)} {f(hr*.9 + h*.35)} {f(-h*.55)} "
                 f"{f(hr*.9 + h*.2)} {f(-h*.35)}", stroke=colour, sw=_w(h*.1))
    return markup(t'<g transform="translate({f(x)} {f(y)}) rotate({f(turn)})">{head}{stem}</g>')


def _music(e: Emanation, rx: float, ry: float, side: int, g: float) -> tuple[Markup, Markup]:
    """Notes rising from the side of the mouth the head faces, along a path that carries them: for a sweet tune a
    smooth curve and round notes, for a sour one a jagged line and crooked notes."""
    c, sour = e["colour"], e["tune"] == "sour"
    pts = [(side*a*rx, b*ry) for a, b, _, _ in NOTES]
    (x0, y0), (x1, y1), (x2, y2) = pts
    start = (side*1.05*rx, .55*ry)
    if sour:
        d = f"M{f(start[0])} {f(start[1])}" + "".join(
            f" L{f(xa + side*4*g)} {f(ya + 7*g*(-1)**i)}" for i, (xa, ya) in enumerate(pts))
    else:
        d = f"M{f(start[0])} {f(start[1])} C{f(x0)} {f(y0 + 8*g)} {f(x1)} {f(y1 + 10*g)} {f(x2 + side*6*g)} {f(y2 + 6*g)}"
    path = P(d, stroke=c, sw=_w(1*g), opacity=".45", stroke_dasharray=f"{_w(3*g)} {_w(3*g)}")
    notes = "".join(note(x, y, h*g, side*(t if not sour else -2*t), c, sour)
                    for (x, y), (_, _, h, t) in zip(pts, NOTES))
    return "", path + notes


DRAW = {"gloom": _gloom, "love": _love, "peace": _peace, "anger": _anger, "sparkle": _sparkle, "sleep": _sleep,
        "music": _music}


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

