"""Spirits: a figure drawn as something less than solid. `outline: wavering` makes its lines ripple, as heat haze or
a ghost's edge does; with a layer's `opacity` it draws a ghost. `dissolve` breaks a figure up into dots that drift
away while it fades. `double` raises a see-through, wavering copy of a figure out of its body, sparks of energy
round it.

The ripple is a turbulence filter displacing the figure. A few filters, each with its own noise, are written once
for the page (`waver_defs`); the figure's group steps through them a few times a second (`motion.animate` of
`filter`, discrete), stopping within 5 s on the first, which is the still a PNG shows. The motion is on the figure,
inside its panel, so a click on the panel replays it, and no filter id is written twice.

The dots of a dissolve are sampled along the edges of what the figure draws (`edge_points`), in each shape's own
colour, so they leave from its outline. `amount` is how far the still has gone; the motion runs on from there to
nothing in 4 s and stays there.

A double is the figure's own drawing again, its colours taken most of the way to the double's `colour`, half
see-through and wavering, `rise` above the body and behind it, so it rises out of it. Its sparks sit on its edges,
drawn with the emanations' glow line (`emanations.glow`), and flicker while it rises a little further."""
import math
import random
import re
import xml.etree.ElementTree as ET
lazy from collections.abc import Iterator, Sequence
lazy from typing import Any

from . import motion
from .emanations import glow
from .geometry import HEX, Markup, Point, cs, f, markup, mix, sn
from .keys import colour_spelled, refuse_unknown

OUTLINES = ("wavering",)
WAVER_FRAMES = 4      # filters the ripple steps through
WAVER_STEP = .15      # seconds on each
WAVER_TURNS = 7       # times through them: 4.2 s
WAVER_SCALE = 7       # how far the ripple pushes a line, in the figure's own units
WAVER_RE = re.compile(r"url\(#waver-\d+\)")


def seed_checked(v: object) -> None:
    """Refuse a `seed` that isn't a whole number: it picks the wobble's line weights, a dissolve's dots, a double's
    glints and a cephalopod's blots."""
    if isinstance(v, bool) or not isinstance(v, int):
        raise ValueError(f"seed must be a whole number, not {v!r}")


def outline_checked(v: object) -> None:
    """Refuse an `outline` the figure doesn't draw: one of `OUTLINES`, or null for a steady line."""
    if v is not None and (not isinstance(v, str) or v not in OUTLINES):
        raise ValueError(f"outline must be {', '.join(OUTLINES)}, or null for a steady line, not {v!r}")


def outlined(body: Markup, outline: str | None) -> Markup:
    """`body` with its outline drawn as `outline` says: unchanged for a steady line."""
    if outline != "wavering":
        return body
    frames = [f"url(#waver-{i})" for i in range(WAVER_FRAMES)]
    step = motion.animate("filter", frames, WAVER_STEP*WAVER_FRAMES, WAVER_TURNS, mode="discrete")
    return markup(t'<g filter="{frames[0]}">{step}{body}</g>')


def waver_defs(svg: Markup) -> Markup:
    """The ripple's filters, if `svg` uses them: noise stretched across, so each band of the figure shifts sideways
    by its own amount, with another seed in each."""
    if not WAVER_RE.search(svg):
        return ""
    return "".join(
        markup(t'<filter id="waver-{i}" x="-15%" y="-15%" width="130%" height="130%">'
               t'<feTurbulence type="fractalNoise" baseFrequency=".012 .07" numOctaves="2" seed="{11 + i}" '
               t'result="noise"></feTurbulence>'
               t'<feDisplacementMap in="SourceGraphic" in2="noise" scale="{WAVER_SCALE}" xChannelSelector="R" '
               t'yChannelSelector="G"></feDisplacementMap></filter>')
        for i in range(WAVER_FRAMES))


# ---------------- dissolve ----------------
DISSOLVE_KEYS = ("amount", "towards")
DIRECTIONS = {"down": 0, "right": 90, "up": 180, "left": -90}   # in screen degrees, as limbs are posed
DISSOLVE_AMOUNT, DISSOLVE_TOWARDS = .3, "up"   # the defaults
DOTS = 160            # dots a figure breaks into
DRIFT = 120           # how far the fastest-but-one dot goes by the end, in the figure's own units
SPREAD = 40           # how far a dot's path may turn from `towards`, in degrees
DISSOLVE_RUN = 4.0    # seconds from `amount` to nothing
DISSOLVE_STEPS = 5    # values each dot's motion passes through
EDGE_STEP = 3         # spacing of the points sampled along an edge

type Matrix = tuple[float, float, float, float, float, float]
IDENTITY: Matrix = (1, 0, 0, 1, 0, 0)
NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
SVG_NS = "{http://www.w3.org/2000/svg}"


def dissolve_checked(v: object) -> dict[str, float] | None:
    """A `dissolve` as its amount and the angle it drifts towards, or None for none: `true` for the defaults,
    `false` or null for none, or a mapping of `DISSOLVE_KEYS`, each `null` for its default."""
    if v is None or v is False:
        return None
    if v is True:
        v = {}
    if not isinstance(v, dict):
        raise ValueError(f"dissolve takes true, false or a mapping of {', '.join(DISSOLVE_KEYS)}, not {v!r}")
    refuse_unknown("dissolve", v, DISSOLVE_KEYS)
    amount = DISSOLVE_AMOUNT if v.get("amount") is None else v["amount"]
    if isinstance(amount, bool) or not isinstance(amount, (int, float)) or not 0 <= amount < 1:   # refuses nan, inf
        raise ValueError(f"dissolve: amount must be a number from 0 up to 1 (1 would be gone), not {amount!r}")
    towards = DISSOLVE_TOWARDS if v.get("towards") is None else v["towards"]
    if isinstance(towards, str) and towards in DIRECTIONS:
        angle: float = DIRECTIONS[towards]
    elif not isinstance(towards, bool) and isinstance(towards, (int, float)) and math.isfinite(towards):
        angle = towards
    else:
        raise ValueError(f"dissolve: towards must be {', '.join(DIRECTIONS)} or screen degrees (0 down, 90 right, "
                         f"180 up), not {towards!r}")
    return {"amount": float(amount), "angle": float(angle)}


def dissolved(body: Markup, v: object, seed: int) -> Markup:
    """`body`, in the figure's own coordinates, fading from `amount` to nothing while dots sampled along its edges
    drift away `towards`, each turned a little and at its own speed, leaving at its own moment: in the still those
    that have left by `amount` are already out. Repeatable for a `seed`. Unchanged with no dissolve."""
    d = dissolve_checked(v)
    if d is None:
        return body
    points = edge_points(body)
    rnd = random.Random(seed)
    chosen = rnd.sample(points, min(DOTS, len(points)))
    a0 = d["amount"]
    steps = [a0 + (1 - a0)*i/(DISSOLVE_STEPS - 1) for i in range(DISSOLVE_STEPS)]
    fade = [f"{1 - a:.2f}" for a in steps]
    out = [markup(t'<g opacity="{fade[0]}">') + motion.animate("opacity", fade, DISSOLVE_RUN, hold=True)
           + body + "</g>"]
    for (x, y), colour in chosen:
        turn = d["angle"] + rnd.uniform(-SPREAD, SPREAD)
        reach = DRIFT*rnd.uniform(.4, 1.4)
        vx, vy = sn(turn)*reach, cs(turn)*reach
        lag = rnd.uniform(0, .5)   # the share of the run before it leaves
        r = rnd.uniform(.9, 2.2)
        gone = [min(1.0, max(0.0, (a - lag)/(1 - lag))) for a in steps]   # how far along its path, 0 to 1
        sx, sy = x + vx*gone[0], y + vy*gone[0]
        moves = [f"{f(vx*(g - gone[0]))} {f(vy*(g - gone[0]))}" for g in gone]
        shown = [f"{0 if g == 0 else 1 - g:.2f}" for g in gone]
        out.append(markup(t'<circle cx="{f(sx)}" cy="{f(sy)}" r="{r:.1f}" fill="{colour}" opacity="{shown[0]}">')
                   + motion.transform("translate", moves, DISSOLVE_RUN, hold=True, add=True)
                   + motion.animate("opacity", shown, DISSOLVE_RUN, hold=True) + "</circle>")
    return "".join(out)


def edge_points(svg: Markup) -> list[tuple[Point, str]]:
    """Points every `EDGE_STEP` along the edge of each shape `svg` draws (paths, circles, ellipses and rects, through
    their groups' transforms), each with the shape's colour: its fill, or its stroke where it has no fill."""
    root = ET.fromstring(f'<g xmlns="http://www.w3.org/2000/svg">{svg}</g>')
    return list(_edges(root, IDENTITY))


SAMPLED = ("path", "circle", "ellipse", "rect")   # the shapes `edge_points` follows
UNDRAWN = ("animate", "animateTransform", "defs", "clipPath", "mask", "filter", "pattern", "linearGradient",
           "radialGradient", "title", "desc")   # what draws nothing of itself where it stands


def _edges(el: ET.Element, m: Matrix) -> Iterator[tuple[Point, str]]:
    m = _times(m, _transform(el.get("transform", "")))
    tag = el.tag.removeprefix(SVG_NS)
    if tag in UNDRAWN:
        return
    if tag not in SAMPLED and tag != "g":   # a shape whose edge would shed no dots or glints
        raise ValueError(f"dissolve and double can't sample the edge of a <{tag}>; draw it as a path")
    colour = next((c for c in (el.get("fill"), el.get("stroke")) if c and HEX.fullmatch(c)), None)
    if colour is not None and el.get("opacity") != "0":
        for line in _shape(tag, el):
            for p in _even(line):
                yield _apply(m, p), colour
    for child in el:
        yield from _edges(child, m)


def _times(a: Matrix, b: Matrix) -> Matrix:
    return (a[0]*b[0] + a[2]*b[1], a[1]*b[0] + a[3]*b[1], a[0]*b[2] + a[2]*b[3], a[1]*b[2] + a[3]*b[3],
            a[0]*b[4] + a[2]*b[5] + a[4], a[1]*b[4] + a[3]*b[5] + a[5])


def _apply(m: Matrix, p: Point) -> Point:
    return m[0]*p[0] + m[2]*p[1] + m[4], m[1]*p[0] + m[3]*p[1] + m[5]


def _transform(text: str) -> Matrix:
    """An SVG `transform` list as one matrix: translate, scale, rotate (about a point too) and matrix."""
    m = IDENTITY
    for kind, args in re.findall(r"(\w+)\s*\(([^)]*)\)", text):
        v = [float(n) for n in NUMBER.findall(args)]
        match kind, v:
            case "translate", [x, *rest]:
                t: Matrix = (1, 0, 0, 1, x, rest[0] if rest else 0)
            case "scale", [x, *rest]:
                t = (x, 0, 0, rest[0] if rest else x, 0, 0)
            case "rotate", [a, *about]:
                c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
                cx, cy = about if len(about) == 2 else (0, 0)
                t = (c, s, -s, c, cx - c*cx + s*cy, cy - s*cx - c*cy)
            case "matrix", [a, b, c, d, e, g]:
                t = (a, b, c, d, e, g)
            case _:
                raise ValueError(f"dissolve and double can't follow the transform {kind}({args})")
        m = _times(m, t)
    return m


def _shape(tag: str, el: ET.Element) -> list[list[Point]]:
    """A shape's edge as lines of points, in its own coordinates."""
    def num(k: str) -> float:
        return float(el.get(k, 0))
    match tag:
        case "path":
            return _path(el.get("d", ""))
        case "circle" | "ellipse":
            cx, cy = num("cx"), num("cy")
            rx, ry = (num("r"), num("r")) if tag == "circle" else (num("rx"), num("ry"))
            n = max(8, int(2*math.pi*max(rx, ry)/EDGE_STEP))
            return [[(cx + rx*math.cos(2*math.pi*i/n), cy + ry*math.sin(2*math.pi*i/n)) for i in range(n + 1)]]
        case "rect":
            x, y, w, h = num("x"), num("y"), num("width"), num("height")
            return [[(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]]
    return []   # a group


def _path(d: str) -> list[list[Point]]:
    """A path's subpaths as lines of points: its straight runs as they are, its curves and arcs sampled."""
    lines: list[list[Point]] = []
    cur = start = (0.0, 0.0)
    bent, handle = "", cur   # the last curve's kind, Q or C, and its last handle, which a T or an S straight after mirrors
    for cmd, args in re.findall(r"([MmLlHhVvCcSsQqTtAaZz])([^MmLlHhVvCcSsQqTtAaZz]*)", d):
        v = [float(n) for n in NUMBER.findall(args)]
        rel = cmd.islower()
        def pt(x: float, y: float) -> Point:
            return (cur[0] + x, cur[1] + y) if rel else (x, y)
        def mirrored(kind: str) -> Point:
            return (2*cur[0] - handle[0], 2*cur[1] - handle[1]) if bent == kind else cur
        if cmd.upper() not in "QTCS":
            bent = ""
        match cmd.upper():
            case "M":
                cur = start = pt(v[0], v[1])
                lines.append([cur])
                for i in range(2, len(v) - 1, 2):   # further pairs are lines
                    cur = pt(v[i], v[i + 1])
                    lines[-1].append(cur)
            case "L":
                for i in range(0, len(v) - 1, 2):
                    cur = pt(v[i], v[i + 1])
                    lines[-1].append(cur)
            case "H":
                for x in v:
                    cur = (cur[0] + x if rel else x, cur[1])
                    lines[-1].append(cur)
            case "V":
                for y in v:
                    cur = (cur[0], cur[1] + y if rel else y)
                    lines[-1].append(cur)
            case "Q":
                for i in range(0, len(v) - 3, 4):
                    c, e = pt(v[i], v[i + 1]), pt(v[i + 2], v[i + 3])
                    lines[-1] += _bezier((cur, c, e))
                    bent, handle, cur = "Q", c, e
            case "T":
                for i in range(0, len(v) - 1, 2):
                    c, e = mirrored("Q"), pt(v[i], v[i + 1])
                    lines[-1] += _bezier((cur, c, e))
                    bent, handle, cur = "Q", c, e
            case "C" | "S":
                k = 6 if cmd.upper() == "C" else 4
                for i in range(0, len(v) - k + 1, k):
                    ctrl = [pt(v[j], v[j + 1]) for j in range(i, i + k, 2)]
                    ctrl = ctrl if k == 6 else [mirrored("C"), *ctrl]
                    lines[-1] += _bezier((cur, *ctrl))
                    bent, handle, cur = "C", ctrl[1], ctrl[2]
            case "A":
                for i in range(0, len(v) - 6, 7):
                    e = pt(v[i + 5], v[i + 6])
                    lines[-1] += _arc(cur, v[i], v[i + 1], v[i + 2], bool(v[i + 3]), bool(v[i + 4]), e)
                    cur = e
            case "Z":
                if lines:
                    lines[-1].append(start)
                cur = start
    return lines


def _bezier(ctrl: Sequence[Point], n: int = 8) -> list[Point]:
    """A Bézier curve's points after its start, `n` of them."""
    def at(t: float) -> Point:
        pts = list(ctrl)
        while len(pts) > 1:
            pts = [(a[0] + (b[0] - a[0])*t, a[1] + (b[1] - a[1])*t) for a, b in zip(pts, pts[1:])]
        return pts[0]
    return [at(i/n) for i in range(1, n + 1)]


def _arc(p0: Point, rx: float, ry: float, phi: float, large: bool, sweep: bool, p1: Point, n: int = 10) -> list[Point]:
    """An elliptical arc's points after its start, as SVG's endpoint form draws it (SVG 1.1, appendix F.6)."""
    rx, ry = abs(rx), abs(ry)
    if not rx or not ry or p0 == p1:
        return [p1]
    c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    dx, dy = (p0[0] - p1[0])/2, (p0[1] - p1[1])/2
    x1, y1 = c*dx + s*dy, -s*dx + c*dy
    scale = x1**2/rx**2 + y1**2/ry**2
    if scale > 1:
        rx, ry = rx*math.sqrt(scale), ry*math.sqrt(scale)
    num = rx**2*ry**2 - rx**2*y1**2 - ry**2*x1**2
    k = math.sqrt(max(0.0, num/(rx**2*y1**2 + ry**2*x1**2)))*(-1 if large == sweep else 1)
    cxp, cyp = k*rx*y1/ry, -k*ry*x1/rx
    cx, cy = c*cxp - s*cyp + (p0[0] + p1[0])/2, s*cxp + c*cyp + (p0[1] + p1[1])/2
    def angle(ux: float, uy: float) -> float:
        return math.atan2(uy, ux)
    t0 = angle((x1 - cxp)/rx, (y1 - cyp)/ry)
    dt = angle((-x1 - cxp)/rx, (-y1 - cyp)/ry) - t0
    if sweep and dt < 0:
        dt += 2*math.pi
    elif not sweep and dt > 0:
        dt -= 2*math.pi
    out = []
    for i in range(1, n + 1):
        t = t0 + dt*i/n
        ex, ey = rx*math.cos(t), ry*math.sin(t)
        out.append((c*ex - s*ey + cx, s*ex + c*ey + cy))
    return out


def _even(line: Sequence[Point]) -> list[Point]:
    """Points every `EDGE_STEP` or so along a line of points."""
    out = list(line[:1])
    for a, b in zip(line, line[1:]):
        n = max(1, round(math.dist(a, b)/EDGE_STEP))
        out += [(a[0] + (b[0] - a[0])*i/n, a[1] + (b[1] - a[1])*i/n) for i in range(1, n + 1)]
    return out


# ---------------- double ----------------
DOUBLE_KEYS = ("rise", "colour")
DOUBLE_RISE, DOUBLE_COLOUR = 70, "#8FD3F4"   # the defaults
DOUBLE_TINT = .6        # how far the copy's colours go towards `colour`
DOUBLE_OPACITY = .55
DOUBLE_DRIFT = 12       # how much further it rises while it moves
DOUBLE_RUN = 4.0
SPARKS = 14
COLOURED = re.compile(r'((?:fill|stroke)=")(#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3})(")')


def double_checked(v: object) -> dict[str, Any] | None:
    """A `double` as its rise and colour, or None for none: `true` for the defaults, `false` or null for none, or a
    mapping of `DOUBLE_KEYS` (`color` too), each `null` for its default."""
    if v is None or v is False:
        return None
    if v is True:
        v = {}
    if not isinstance(v, dict):
        raise ValueError(f"double takes true, false or a mapping of {', '.join(DOUBLE_KEYS)}, not {v!r}")
    v = colour_spelled("double", v, DOUBLE_KEYS)
    refuse_unknown("double", v, DOUBLE_KEYS)
    rise = DOUBLE_RISE if v.get("rise") is None else v["rise"]
    if isinstance(rise, bool) or not isinstance(rise, (int, float)) or not 0 <= rise < math.inf:   # refuses nan
        raise ValueError(f"double: rise must be a number from 0, how far above the body it floats, not {rise!r}")
    colour = DOUBLE_COLOUR if v.get("colour") is None else v["colour"]
    if not isinstance(colour, str) or not HEX.fullmatch(colour):
        raise ValueError(f"double: colour must be a hex colour such as {DOUBLE_COLOUR}, not {colour!r}")
    return {"rise": rise, "colour": colour}


def doubled(body: Markup, v: object, seed: int) -> Markup:
    """The double of `body`, in the figure's own coordinates, to draw before (behind) it: nothing with no double."""
    d = double_checked(v)
    if d is None:
        return ""
    rise, colour = d["rise"], d["colour"]
    copy = COLOURED.sub(lambda m: m[1] + mix(m[2], colour, DOUBLE_TINT) + m[3], body)
    rnd = random.Random(seed + 1)
    points = edge_points(body)
    sparks = []
    for (x, y), _ in rnd.sample(points, min(SPARKS, len(points))):
        r, period = rnd.uniform(3, 6), rnd.uniform(.5, 1)
        flicker = motion.animate("opacity", ("1", ".2", "1"), period, int(DOUBLE_RUN // period))
        glint = glow(f"M{f(x - r)} {f(y)} L{f(x + r)} {f(y)} M{f(x)} {f(y - r)} L{f(x)} {f(y + r)}", colour, 1.2)
        sparks.append(markup(t'<g opacity="1">{flicker}{glint}</g>'))
    up = motion.transform("translate", (f"0 {f(-rise)}", f"0 {f(-rise - DOUBLE_DRIFT)}"), DOUBLE_RUN, hold=True)
    return (markup(t'<g transform="translate(0 {f(-rise)})">{up}<g opacity="{DOUBLE_OPACITY}">')
            + outlined(copy, "wavering") + "</g>" + "".join(sparks) + "</g>")
