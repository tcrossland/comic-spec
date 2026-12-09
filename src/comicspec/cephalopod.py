"""Cephalopod cast members (`kind: cephalopod`): an octopus, a squid or a cuttlefish, drawn as a mantle carrying a
person's eyes, brows and mouth (`figure.face`, scaled) above eight arms, and for a squid or a cuttlefish two
longer tentacles, each a curve that bends towards its tip.

`cephalopod` draws one and `ceph_voice` gives the point a balloon's tail aims at, as `figure` and `mouth` do for
people. The origin (x, y) is where the arms meet the mantle; `ground` puts the lowest arm on that line instead.

Arms are numbered 1 to 8 round the base: seen facing the reader, 1 is at the back on the figure's right (the
reader's left), 4 and 5 are the front pair, and 8 is at the back on the other side. A squid's and a
cuttlefish's tentacles are 9 and 10, between arms 3 and 4 and between 5 and 6. `arms: {n: [angle, curl]}` poses
arm n: `angle` is the screen direction it leaves the mantle in, as for a person's limbs (0 down, +90 right,
180 up), and `curl` how far it turns by its tip (positive turns it from down towards right, counter-clockwise
on the page). A third number scales its length. `hold: [object, n]` puts a held object at arm n's tip."""
import math
import random
lazy from collections.abc import Sequence
lazy from typing import Any

from .keys import colour_spelled, null_default, refuse_unknown
from .figure import FLUSH, R, SHADOW_TO, SHOCK, boxed, clear, expression_checked, face, face_marks, hatching, inked, marks_of, shadow, unlit, wobble
from .geometry import HEX, INK, Box, E, Markup, P, Params, Point, f, halved, hull, mix, poly, shade, sn, cs, markup
from .held import entries, pairs, turned
from .emanations import emanations, emit_checked
from . import motion
from .thinking import TILT, ring, run, tap, thinking_checked
from .spirits import dissolve_checked, dissolved, double_checked, doubled, outline_checked, outlined, seed_checked

# per species: arm count and length, the width where an arm leaves the mantle, the radius of the ring the arms
# leave from, the tentacles (length, width) if any, the skin, the face's centre and scale on the mantle, and how
# wide its marks spread against a person's (a squid's mantle is narrower than its face's head would be)
SPECIES: frozendict[str, frozendict[str, Any]] = frozendict({
    "octopus": frozendict(length=96, width=12, base=20, tentacles=None, skin="#D66A4E", face=(-52, 1.8), marks=.8),
    "squid": frozendict(length=66, width=9, base=16, tentacles=(128, 6), skin="#E6B3A0", face=(-44, 1.5), marks=.62),
    "cuttlefish": frozendict(length=46, width=10, base=20, tentacles=(64, 5), skin="#B39674", face=(-48, 1.6), marks=.9),
})
CEPH_DEF = frozendict(x=310, y=330, s=1.0, species="octopus", yaw=0, tilt=0, skin=None, iris="#B8862B", lc=INK,
                      eyes="open", brows="neutral", mouth="smile", blush=False, glasses=False, sweat=False, gaze=None, marks=None, shadow=False, light=None,
                      arms=None, hold=None, ground=None, line="clean", outline=None, dissolve=None, double=None, seed=1, pattern=None, pattern_opacity=.3, pattern_colours=None,
                      thinking=None, emit=None)
CEPH_KEYS = set(CEPH_DEF) | {"kind", "id"}
STEPS = 16   # points along an arm's centre line
PATTERNS = ("rorschach",)


def arm_count(species: str) -> int:
    return 10 if SPECIES[species]["tentacles"] else 8


def ceph_checked(p: Params) -> dict[str, Any]:
    """Refuse a key, species or arm pose the renderer doesn't draw, rather than ignore it. A person's keys (`hyaw`,
    `armA`, `degrade`, ...) mean nothing to a cephalopod, so they are errors here."""
    refuse_unknown("a cephalopod", p, CEPH_KEYS, "cephalopod-cast-members")
    if p["species"] not in SPECIES:
        raise ValueError(f"species must be one of {', '.join(SPECIES)}, not {p['species']!r}")
    expression_checked(p)
    thinking_checked(p.get("thinking"))
    emit_checked(p.get("emit"))
    outline_checked(p.get("outline"))
    seed_checked(p["seed"])
    dissolve_checked(p.get("dissolve"))
    double_checked(p.get("double"))
    if p["pattern"] is not None and (not isinstance(p["pattern"], str) or p["pattern"] not in PATTERNS):
        raise ValueError(f"pattern must be one of {', '.join(PATTERNS)}, or left out, not {p['pattern']!r}")
    o = p["pattern_opacity"]
    if isinstance(o, bool) or not isinstance(o, (int, float)) or not 0 < o <= 1:   # refuses nan and inf too
        raise ValueError(f"pattern_opacity must be a number above 0 and at most 1, not {o!r}")
    cols = p["pattern_colours"]
    if cols is not None and not (isinstance(cols, list) and cols
                                 and all(isinstance(c, str) and HEX.fullmatch(c) for c in cols)):
        raise ValueError(f"pattern_colours must be a list of hex colours such as #E24A32, or left out, not {cols!r}")
    n = arm_count(p["species"])
    arms = p["arms"] or {}
    if not isinstance(arms, dict):
        raise ValueError(f"arms takes a mapping of arm number to [angle, curl], not {arms!r}")
    poses = {}
    for k, v in arms.items():
        num = int(k) if isinstance(k, str) and k.isdigit() else k
        if isinstance(num, bool) or not isinstance(num, int) or not 1 <= num <= n:
            raise ValueError(f"arms: a {p['species']} has arms numbered 1 to {n}, not {k!r}")
        if num in poses:
            raise ValueError(f"arms: arm {num} is posed twice")
        if not (isinstance(v, (list, tuple)) and len(v) in (2, 3)
                and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v)):
            raise ValueError(f"arms: arm {num} takes [angle, curl] or [angle, curl, length], not {v!r}")
        if len(v) == 3 and not .3 <= v[2] <= 2:
            raise ValueError(f"arms: arm {num}'s length is a scale from 0.3 to 2, not {v[2]!r}")
        poses[num] = tuple(v)
    pairs(p["hold"], arms=n)
    return {**p, "arms": poses}


def _roots(species: str, yaw: float) -> list[tuple[int, float, bool]]:
    """Each arm's number, the angle round the base it leaves from (0 faces the reader) and whether it's a tentacle."""
    out = [(k, yaw + (k - 4.5)*45, False) for k in range(1, 9)]
    if SPECIES[species]["tentacles"]:
        out += [(9, yaw - 42, True), (10, yaw + 42, True)]
    return out


def _arm(p: Params, k: int, phi: float, tentacle: bool) -> dict[str, Any]:
    """One arm: its centre line, its width at each point, and its depth (positive in front of the mantle)."""
    sp = SPECIES[p["species"]]
    L, w0 = sp["tentacles"] if tentacle else (sp["length"], sp["width"])
    side = 1 if sn(phi) >= 0 else -1
    # unless posed, the arms fan out like a skirt, the back ones wider than the front, the tips curling outwards
    rest = ((side*(12 + 18*(1 - cs(phi))), -15*side, 1) if tentacle   # tentacles hang, their clubs turned in
            else (side*(18 + 31*(1 - cs(phi)) + 10*abs(sn(phi))), side*(30 + 15*cs(phi)), 1))
    given = p["arms"].get(k, ())
    angle, curl, scale = tuple(given) + rest[len(given):]
    L *= scale
    x, y = .8*sp["base"]*sn(phi), -6.0
    pts, widths = [(x, y)], [w0]
    for i in range(1, STEPS + 1):
        t = i/STEPS
        th = angle + curl*t*t   # the turn gathers towards the tip
        x, y = x + sn(th)*L/STEPS, y + cs(th)*L/STEPS
        club = 1.5*max(0, 1 - abs(t - .82)/.14) if tentacle else 0
        pts.append((x, y))
        widths.append(w0*(1 - .8*t + club))
    return dict(k=k, z=cs(phi), pts=pts, widths=widths, curl=curl)


def _arms(p: Params) -> list[dict[str, Any]]:
    return [_arm(p, k, phi, t) for k, phi, t in _roots(p["species"], p["yaw"])]


def _grounded(p: dict[str, Any]) -> dict[str, Any]:
    """With `ground` set, put the lowest point of any arm on that line whatever the scale `s`."""
    if p["ground"] is None:
        return p
    low = max(y for a in _arms(p) for _, y in a["pts"])
    return {**p, "y": p["ground"] - p["s"]*low}


def _smooth(pts: list[Point], closed: bool = True) -> str:
    """A path through the midpoints of pts, using each point as a control point: a smooth outline."""
    mids = [((a[0] + b[0])/2, (a[1] + b[1])/2) for a, b in zip(pts, pts[1:] + pts[:1])]
    if closed:
        return f"M{f(mids[-1][0])} {f(mids[-1][1])}" + "".join(
            f"Q{f(q[0])} {f(q[1])} {f(m[0])} {f(m[1])}" for q, m in zip(pts, mids)) + "Z"
    return f"M{f(pts[0][0])} {f(pts[0][1])}" + "".join(
        f"Q{f(q[0])} {f(q[1])} {f(m[0])} {f(m[1])}" for q, m in zip(pts[1:-1], mids[1:-1])) \
        + f"L{f(pts[-1][0])} {f(pts[-1][1])}"


def _draw_arm(a: Params, col: str, lc: str, suckers: bool) -> Markup:
    """An arm as a fill with no stroke, then an outline along both sides and round the tip, left open at the root so
    an arm drawn over the mantle joins it without a seam."""
    pts, ws = a["pts"], a["widths"]
    left, right = [], []
    for i, ((x, y), w) in enumerate(zip(pts, ws)):
        (x0, y0), (x1, y1) = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        d = math.hypot(x1 - x0, y1 - y0) or 1
        nx, ny = (y1 - y0)/d, -(x1 - x0)/d
        left.append((x + nx*w/2, y + ny*w/2))
        right.append((x - nx*w/2, y - ny*w/2))
    (xa, ya), (xb, yb) = pts[-2], pts[-1]
    d = math.hypot(xb - xa, yb - ya) or 1
    tip = (xb + (xb - xa)/d*ws[-1]*.6, yb + (yb - ya)/d*ws[-1]*.6)
    outline = left + [tip] + right[::-1]
    svg = P(_smooth(outline, closed=False) + "Z", fill=col, stroke="none", sw=0) + P(_smooth(outline, closed=False), stroke=lc, sw=1.8)
    if suckers:   # pale rings along the inside of the curl
        side = 1 if a["curl"] >= 0 else -1
        for i in range(3, len(pts) - 2, 2):
            (x, y), w = pts[i], ws[i]
            nx, ny = left[i][0] - x, left[i][1] - y
            k = .45*side
            svg += E("circle", cx=f(x + nx*k), cy=f(y + ny*k), r=f(max(.9, w*.16)), fill=mix(col, "#FFF6EE", .55),
                     stroke=lc, stroke_width=.8)
    return svg


def _ellipse(cx: float, cy: float, rx: float, ry: float, step: int = 8) -> list[Point]:
    return [(cx + rx*cs(t), cy + ry*sn(t)) for t in range(0, 360, step)]


def _face_side(species: str, yaw: float) -> list[Point]:
    """Points the mantle's outline takes in on the side it faces, so the eyes and mouth stay on it side-on, as a
    person's head takes in the nose and chin; none once the face has turned away."""
    fy, k = SPECIES[species]["face"]
    out = max(0, min(1, (cs(yaw) + .25)/.25))*sn(yaw)*(k*R + 4)
    profile = ((-.7, .4), (-.45, .75), (-.15, .95), (.15, 1), (.45, .95), (.75, .75), (1, .4))   # height, reach
    return [(out*c, fy + k*R*y) for y, c in profile] if out else []


def _outline(species: str, yaw: float) -> list[Point]:
    """The mantle body's outline as it is drawn, down to the arms' ring, without fins or frill."""
    sY, side = sn(yaw), _face_side(species, yaw)
    match species:
        case "octopus":
            return hull(_ellipse(-6*sY, -66, 40, 52) + [(-22, -2), (22, -2)] + side)
        case "squid":
            return hull(_ellipse(0, -72, 26, 72) + [(-18, -2), (18, -2), (0, -160)] + side)
        case _:
            return hull(_ellipse(0, -46, 40 + 12*abs(sY), 40) + [(-22, -2), (22, -2)] + side)


def _mantle(species: str, yaw: float, col: str, lc: str) -> tuple[Markup, Markup]:
    """The mantle, standing on the arms' ring at (0, 0), with whatever is drawn behind it (fins, frill) first."""
    sY, cY = sn(yaw), cs(yaw)
    match species:
        case "octopus":
            ox = -6*sY   # the bulb leans away from where it looks
            body = P(poly(_outline(species, yaw)), fill=col, stroke=lc, sw=2)
            shine = E("ellipse", cx=f(ox - 16 + 8*sY), cy=-96, rx=7, ry=11, fill="#FFFFFF", opacity=".25")
            return "", body + shine
        case "squid":
            fw = 46*max(.3, abs(cY))
            fins = P(poly([(0, -178), (fw, -126), (0, -100), (-fw, -126)]), fill=shade(col), stroke=lc, sw=2)
            body = P(poly(_outline(species, yaw)), fill=col, stroke=lc, sw=2)
            return fins, body
        case _:   # cuttlefish: a broad oval, longer side-on, inside a frilled fin
            rx = 40 + 12*abs(sY)
            frill = [(rx*cs(t)*(1 + (6 + 2.5*sn(12*t))/rx), -46 + 40*sn(t)*(1 + (6 + 2.5*sn(12*t))/40)) for t in range(0, 360, 6)]
            body = P(poly(_outline(species, yaw)), fill=col, stroke=lc, sw=2)
            stripes = "".join(P(f"M{f(x - 10*sY)} -80 Q{f(x - 10*sY + 3)} -72 {f(x - 10*sY)} -64", stroke=shade(col, .7), sw=2.4)
                              for x in (-18, -6, 6, 18))
            return P(_smooth(frill), fill=mix(col, "#F4E6C8", .4), stroke=lc, sw=1.6), body + stripes


def _ellipse_of(species: str, yaw: float) -> tuple[float, float, float, float]:
    """The ellipse (cx, cy, rx, ry) inside each mantle's outline, fins and frill left out."""
    sY = sn(yaw)
    match species:
        case "octopus":
            return -6*sY, -66, 40, 52
        case "squid":
            return 0, -72, 26, 72
        case _:
            return 0, -46, 40 + 12*abs(sY), 40


def rorschach(species: str, yaw: float, col: str, seed: object, opacity: float,
              colours: Sequence[str] | None = None) -> Markup:
    """Faint inkblots on the mantle, mirrored about its middle as a Rorschach plate's are, and generated from
    `seed` rather than copied from any plate: a new seed re-forms them. Each blot stays inside the mantle's
    ellipse, so no mask is needed; blots near the middle merge with their mirror image. Each mirrored pair takes
    a colour from `colours`, picked by the seed, or else a darker shade of the skin."""
    cx, cy, rx, ry = _ellipse_of(species, yaw)
    rng, inks = random.Random(str(seed)), random.Random(f"{seed} inks")   # colours apart, so they don't move the blots
    def inside(x: float, y: float) -> Point:
        d = math.hypot((x - cx)/rx, (y - cy)/ry)
        k = .88/d if d > .88 else 1
        return cx + (x - cx)*k, cy + (y - cy)*k
    blots = []
    for _ in range(rng.randint(3, 5)):
        u, v, r = rng.uniform(.02, .6), rng.uniform(-.8, .45), rng.uniform(.15, .32)
        pts = [inside(cx + rx*u + rx*r*rng.uniform(.6, 1.25)*cs(t), cy + ry*v + ry*r*rng.uniform(.6, 1.25)*sn(t))
               for t in range(0, 360, 40)]
        ink = inks.choice(colours) if colours else shade(col, .6)
        blots += [(pts, ink), ([(2*cx - x, y) for x, y in pts], ink)]
    return markup(t'<g opacity="{opacity}">{"".join(P(_smooth(b), fill=ink, stroke="none") for b, ink in blots)}</g>')


def _shape(species: str, yaw: float) -> tuple[Point, list[Point]]:
    """The centre of a species' mantle and points round all of it, fins and frill included, for marks drawn round it."""
    sY, cY = sn(yaw), cs(yaw)
    side = _face_side(species, yaw)   # the face's bulge side-on, as the mantle's own outline takes it in
    match species:
        case "octopus":
            return (-6*sY, -66), _ellipse(-6*sY, -66, 40, 52) + side
        case "squid":
            fw = 46*max(.3, abs(cY))
            return (0, -72), _ellipse(0, -72, 26, 72) + [(0, -178), (fw, -126), (-fw, -126)] + side
        case _:
            return (0, -46), _ellipse(0, -46, 48 + 12*abs(sY), 48) + side


def _shock(species: str, yaw: float, lc: str) -> Markup:
    """Shock lines radiating round the whole mantle, a little clear of its outline, rather than round the face."""
    (cx, cy), pts = _shape(species, yaw)
    edge = hull(pts)
    out = []
    for a in SHOCK:
        ux, uy = cs(a), -sn(a)
        reach = 0.0   # how far the ray from the centre runs before it leaves the outline
        for (x1, y1), (x2, y2) in zip(edge, edge[1:] + edge[:1]):
            ex, ey = x2 - x1, y2 - y1
            den = ux*ey - uy*ex
            if abs(den) < 1e-9:
                continue
            t, u = ((x1 - cx)*ey - (y1 - cy)*ex)/den, ((x1 - cx)*uy - (y1 - cy)*ux)/den
            if t > 0 and 0 <= u <= 1:
                reach = max(reach, t)
        out.append(P(f"M{f(cx + ux*(reach + 8))} {f(cy + uy*(reach + 8))} L{f(cx + ux*(reach + 20))} {f(cy + uy*(reach + 20))}",
                     stroke=lc, sw=2))
    return "".join(out)


def cephalopod(**kw: Any) -> Markup:
    p = _grounded(ceph_checked({**CEPH_DEF, **null_default(colour_spelled("a cephalopod", kw, CEPH_KEYS), CEPH_DEF)}))
    sp, H, lc = SPECIES[p["species"]], p["yaw"], p["lc"]
    col = p["skin"] or sp["skin"]
    if "flush" in marks_of(p):   # flushed all over, as a cephalopod changes colour
        col = mix(col, FLUSH, .55)
    holds = {n: (obj, deg) for obj, n, deg in entries(p["hold"], arms=arm_count(p["species"]))}
    arms = sorted(_arms(p), key=lambda a: a["z"])
    th = thinking_checked(p["thinking"])
    moves = th["move"] if th is not None else ()
    # with `tap`, the nearest arm holding nothing taps its tip
    tapping = next((a["k"] for a in reversed(arms) if a["k"] not in holds), None) if "tap" in moves else None
    # each arm, then what it holds, so a far arm's object stays behind the mantle
    def with_held(a: Params, near: bool) -> Markup:
        x, y = a["pts"][-2]
        d = 1 if x >= 0 else -1
        kind, deg = holds.get(a["k"], (None, 0))
        obj = turned(kind, x, y, deg, d, lc, None) if kind else ""
        drawn = _draw_arm(a, col if near or p["line"] == "ligne-claire" else shade(col), lc, near)   # ligne claire: flat colour
        if th is not None and a["k"] == tapping:
            drawn = markup(t'<g>{drawn}{tap(th, a["pts"][0], a["pts"][-1], sn(H))}</g>')
        return drawn + obj
    far = "".join(with_held(a, False) for a in arms if a["z"] < 0)
    near = "".join(with_held(a, True) for a in arms if a["z"] >= 0)
    behind, body = _mantle(p["species"], H, col, lc)
    if p["pattern"] == "rorschach":
        body += rorschach(p["species"], H, col, p["seed"], p["pattern_opacity"], p["pattern_colours"])
    fy, k = sp["face"]
    look = ""
    if cs(H) > -.25:
        marks = face_marks(p, H, wide=sp["marks"], shock=False)
        dark = shadow(_body(p["species"], p["yaw"]), fy + k*SHADOW_TO*R) if p["shadow"] is True else ""   # under the face
        if away := unlit({**p, "hyaw": H}):   # flat ink over the side of the mantle away from the light, under the face
            edge = _outline(p["species"], H)
            centre = _shape(p["species"], H)[0]
            dark = ((inked(poly(edge), away, centre, boxed(edge), h) if (h := hatching(p)) else
                     P(poly(halved(edge, centre, away)), fill=INK, stroke="none", sw=0)) + P(poly(edge), stroke=lc, sw=2))
        look = dark + markup(t'<g transform="translate(0 {fy}) scale({k})">{face({**p, "degrade": 0}, H, nose=False)}{marks}</g>')
        if "shock" in marks_of(p):
            look += _shock(p["species"], H, lc)
    if p["sweat"]:
        sx = 34*(-1 if sn(H) > 0 else 1)
        look += P(f"M{f(sx)} {fy - 30} q5 9 0 13 q-5 -4 0 -13Z", fill="#BFE0F2", stroke=lc, sw=1.4)
    if (th := thinking_checked(p["thinking"])) is not None:   # round the mantle's middle, as wide as the mantle
        (cx, cy), pts = _shape(p["species"], H)
        back, over = ring(th, max(abs(x - cx) for x, _ in pts), H)
        behind = markup(t'<g transform="translate({f(cx)} {f(cy)})">{back}</g>') + behind
        look += markup(t'<g transform="translate({f(cx)} {f(cy)})">{over}</g>')
    if es := emit_checked(p["emit"]):   # round the whole mantle, fins and frill included
        (cx, cy), pts = _shape(p["species"], H)
        rx, ry = max(abs(x - cx) for x, _ in pts), max(abs(y - cy) for _, y in pts)
        back, over = emanations(es, rx, ry, H, unit=min(2, max(1, rx/R)))   # glyphs grow with a wider mantle
        behind = markup(t'<g transform="translate({f(cx)} {f(cy)})">{back}</g>') + behind
        look += markup(t'<g transform="translate({f(cx)} {f(cy)})">{over}</g>')
    rock = ""
    if th is not None and "tilt" in moves:   # about the mantle's foot, where the arms join it
        a = TILT*(1 if sn(H) >= 0 else -1)
        rock = motion.transform("rotate", ("0 0 0", f"{a:g} 0 0", "0 0 0"), run(th), add=True)
    mantle = markup(t'<g transform="rotate({p["tilt"]} 0 0)">{rock}{behind}{body}{look}</g>')
    body = far + mantle + near
    if p["line"] == "ligne-claire":
        body = clear(body, lc)
    if p["line"] == "wobbly":
        body = markup(t'<g filter="url(#wobble)">{wobble(body, p["seed"])}</g>')
    body = outlined(body, p["outline"])
    body = doubled(body, p["double"], p["seed"]) + dissolved(body, p["dissolve"], p["seed"])
    return markup(t'<g transform="translate({f(p["x"])} {f(p["y"])}) scale({p["s"]})">{body}</g>')


# each mantle's half-width and height above the arms' ring, for framing
MANTLE_BOX = frozendict({"octopus": (46, 118), "squid": (46, 178), "cuttlefish": (60, 92)})


def bounds(p: Params) -> tuple[float, float, float, float]:
    """The box (x0, y0, x1, y1) in scene coordinates that holds the mantle and every arm, for framing a camera."""
    q = _grounded(ceph_checked({**CEPH_DEF, **p}))
    w, h = MANTLE_BOX[q["species"]]
    t = math.radians(q["tilt"])   # the mantle's corners, rolled with it
    box = [(x*math.cos(t) - y*math.sin(t), x*math.sin(t) + y*math.cos(t)) for x, y in ((-w, 0), (w, 0), (-w, -h), (w, -h))]
    xs = [x for a in _arms(q) for x, _ in a["pts"]] + [x for x, _ in box]
    ys = [y for a in _arms(q) for _, y in a["pts"]] + [y for _, y in box]
    s = q["s"]
    return (q["x"] + s*min(xs), q["y"] + s*min(ys), q["x"] + s*max(xs), q["y"] + s*max(ys))


def face_at(p: Params) -> Point:
    """The scene point at the centre of the face on the mantle, before `tilt`."""
    q = _grounded(ceph_checked({**CEPH_DEF, **p}))
    return (q["x"], q["y"] + q["s"]*SPECIES[q["species"]]["face"][0])


def ceph_voice(p: Params) -> Point:
    """Where a balloon's tail aims: the mouth on the mantle, turned with `tilt`."""
    q = _grounded(ceph_checked({**CEPH_DEF, **p}))
    fy, k = SPECIES[q["species"]]["face"]
    mx, my = k*R*.86*sn(q["yaw"]), fy + k*.7*R
    a = math.radians(q["tilt"])
    x, y = mx*math.cos(a) - my*math.sin(a), mx*math.sin(a) + my*math.cos(a)
    return (q["x"] + q["s"]*x, q["y"] + q["s"]*y)


def mantle_outline(p: Params) -> list[Point]:
    """Points round the mantle in scene coordinates, rolled with `tilt`: a cephalopod's head, for the lettering
    lint. The hull of the ellipse `_mantle` builds each species' body round and the face's bulge side-on, without
    the arms' ring."""
    q = _grounded(ceph_checked({**CEPH_DEF, **p}))
    t, s = math.radians(q["tilt"]), q["s"]
    return [(q["x"] + s*(x*math.cos(t) - y*math.sin(t)), q["y"] + s*(x*math.sin(t) + y*math.cos(t)))
            for x, y in _body(q["species"], q["yaw"])]


def _body(species: str, yaw: float) -> list[Point]:
    """The hull round a species' mantle body, unrolled, and the face's bulge side-on, without fins or arms."""
    sY = sn(yaw)
    cx, cy, rx, ry = {"octopus": (-6*sY, -66, 40, 52), "squid": (0, -72, 26, 72),
                      "cuttlefish": (0, -46, 40 + 12*abs(sY), 40)}[species]
    return hull(_ellipse(cx, cy, rx, ry, 10) + _face_side(species, yaw))


def extent(p: Params, shot: str = "wide") -> Box:
    """The box (x0, y0, x1, y1) in scene coordinates a camera frames a cephalopod by, outline included: the mantle
    and every arm for a `wide` shot, the mantle for `close`, and for `medium` the mantle and the arms down to
    half way between the mantle's foot and the arm tips'."""
    s = p.get("s", 1)
    pad = 3*(s if isinstance(s, (int, float)) and not isinstance(s, bool) else 1)
    x0, y0, x1, y1 = bounds(p)
    wide = (x0 - pad, y0 - pad, x1 + pad, y1 + pad)
    if shot == "wide":
        return wide
    m = mantle_outline(p)
    mx0, my0 = min(x for x, _ in m) - pad, min(y for _, y in m) - pad
    mx1, my1 = max(x for x, _ in m) + pad, max(y for _, y in m) + pad
    if shot == "close":
        return (mx0, min(my0, wide[1]), mx1, my1)
    return (wide[0], wide[1], wide[2], (my1 + wide[3])/2)
