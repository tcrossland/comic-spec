"""The thinking ring: a loading spinner turned into a ring of dots round a person's head or a cephalopod's mantle,
on a circle in a near-horizontal plane across it, at the forehead by default (`height`, in head radii above the
head's centre), so the dots in front cross the fringe rather than the mouth. The plane turns with the head: its
yaw sets where each dot sits, and the head's nod and the ring's `slope` (how far we see it from above) how flat
it looks. Dots behind
the head are drawn behind it and dots in front over it.

Three styles, after the spinners people wait on: `fade`, a web page's ring of dots with a fade running round it;
`orbit`, dots that chase each other round the ring, bunching as they slow and spreading as they speed up; and
`stars`, small asterisks swelling in turn, as a terminal's spinner does. Each dot is worked out frame by frame,
and drawn twice, behind and in front of the head, each copy shown only while the dot is on its side. A still (a
PNG) shows the first frame; browsers run the motion `turns` times, each `period` seconds, within WCAG's 5 s.

`move` sets the thinker moving on the ring's clock too: `eyes` drift up and aside and back, and `tilt` tips the head
and back, each once over the whole run; `tap` taps a hand (a cephalopod's arm tip) once a turn. The still is the
pose as written."""
import math
lazy from typing import Any

from . import motion
from .keys import colour_spelled, refuse_unknown
from .geometry import HEX, E, Markup, Params, Point, f, markup

STYLES = ("fade", "orbit", "stars")
MOVES = ("eyes", "tap", "tilt")
TILT = 6   # degrees a `tilt` tips the head, towards the side it faces
TAP = 5    # degrees a `tap` turns the arm at the shoulder (a cephalopod's at its root), lifting the hand
DOTS = {"fade": 8, "orbit": 5, "stars": 6}   # each style's dots when `dots` isn't given
DEFAULTS = {"style": "fade", "colour": "#2E9E5B", "size": 4.5, "period": 1.2, "turns": 3, "dots": None,
            "radius": 1.7, "slope": 18, "height": 1, "move": ()}
RANGES = {"size": (.5, 20), "period": (.2, 5), "radius": (1.1, 4), "slope": (-60, 60), "height": (-1, 1.5)}
ORBIT_FRAMES = 30   # frames an orbit is worked out at; fade and stars step once per dot
LAG = .07        # how far behind the dot before it each orbiting dot sets off, in turns
STILL = .4       # where in its turn an orbit's first frame, the still, is taken: the dots spread out, not bunched
SURGE = .85      # how much an orbiting dot slows at the side it rests on and races round the rest, 0 to 1

type Frame = tuple[float, float, float, float, float]   # x, y, depth (+1 nearest), opacity, scale


def thinking_checked(v: object) -> dict[str, Any] | None:
    """A figure's `thinking` as a full mapping of the ring's keys, or None for no ring: `true` takes the defaults,
    `false` and `null` mean none. Anything it can't draw is an error naming the key."""
    if v is None or v is False:
        return None
    if v is True:
        v = {}
    if not isinstance(v, dict):
        raise ValueError(f"thinking must be true, false or a mapping of {', '.join(DEFAULTS)}, not {v!r}")
    v = colour_spelled("thinking", v, DEFAULTS)
    refuse_unknown("thinking", v, DEFAULTS)
    t = {**DEFAULTS, **{k: x for k, x in v.items() if x is not None or k == "dots"}}   # null keeps the default
    if t["style"] not in STYLES:
        raise ValueError(f"thinking: style must be one of {', '.join(STYLES)}, not {t['style']!r}")
    if t["dots"] is None:
        t["dots"] = DOTS[t["style"]]
    if not isinstance(t["colour"], str) or not HEX.fullmatch(t["colour"]):
        raise ValueError(f"thinking: colour must be a hex colour such as #2E9E5B, not {t['colour']!r}")
    t["move"] = _moves(t["move"])
    for key, (lo, hi) in RANGES.items():
        x = t[key]
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not lo <= x <= hi:   # refuses nan and inf too
            raise ValueError(f"thinking: {key} must be a number from {lo:g} to {hi:g}, not {x!r}")
    for key, lo, hi in (("dots", 3, 24), ("turns", 1, 25)):
        if isinstance(t[key], bool) or not isinstance(t[key], int) or not lo <= t[key] <= hi:
            raise ValueError(f"thinking: {key} must be a whole number from {lo} to {hi}, not {t[key]!r}")
    if t["period"]*t["turns"] > motion.LIMIT:
        raise ValueError(f"thinking: {t['turns']} turns of {t['period']:g} s run past {motion.LIMIT} s; WCAG asks motion "
                         f"to stop within {motion.LIMIT} s, so give fewer turns or a shorter period")
    return t


def _moves(v: object) -> tuple[str, ...]:
    """`move` as the moves it names, in MOVES' order: `true` all of them, `false` and an empty list none."""
    if v is True:
        return MOVES
    if v is False or v == () or v == []:
        return ()
    if not isinstance(v, (list, tuple)) or any(m not in MOVES for m in v):
        raise ValueError(f"thinking: move must be true, false or a list of {', '.join(MOVES)}, not {v!r}")
    return tuple(m for m in MOVES if m in v)


def run(t: Params) -> float:
    """Seconds the ring runs: `period` × `turns`, the clock `eyes` and `tilt` move on."""
    return t["period"]*t["turns"]


def tap(t: Params, root: Point, tip: Point, facing: float) -> Markup:
    """An arm's tap about its root: it turns TAP degrees the way that lifts its tip and back, once a turn, then
    rests, so a hand on a desk or at the chin taps it. An arm hanging straight down swings towards `facing`."""
    dx = tip[0] - root[0]
    a = -TAP if dx > 4 else TAP if dx < -4 else TAP*(1 if facing >= 0 else -1)
    at = f" {f(root[0])} {f(root[1])}"
    return motion.transform("rotate", ("0" + at, f"{a:g}" + at, "0" + at, "0" + at), t["period"], t["turns"])


def _surge(v: float) -> float:
    """How far round an orbiting dot has gone, as a fraction of a turn, a fraction v of the way through it: slow
    at the start and end, fast in the middle."""
    return v - SURGE*math.sin(2*math.pi*v)/(2*math.pi)


def frames(t: dict[str, Any], r: float, yaw: float, nod: float = 0) -> list[list[Frame]]:
    """Each dot's frames over one period, round a head of radius r centred on the origin, the ring `height` radii
    above that centre. Angles run round the ring from the point nearest the reader, so a dot at angle th sits at
    x = sin th and depth cos th."""
    n, rr, style, up = t["dots"], t["radius"]*r, t["style"], t["height"]*r
    flat = math.sin(math.radians(t["slope"] + nod))   # how round the ring looks, its sign which way it opens
    def at(th: float, opacity: float, scale: float) -> Frame:
        th += math.radians(yaw)
        return rr*math.sin(th), rr*math.cos(th)*flat - up, math.cos(th), opacity, scale
    if style == "orbit":   # each dot rests at the ring's right and chases the one ahead round it
        return [[at(math.pi/2 + 2*math.pi*_surge((k/ORBIT_FRAMES + STILL - i*LAG) % 1), 1, 1) for k in range(ORBIT_FRAMES)]
                for i in range(n)]
    trail = [k/n for k in range(n)]   # how far behind the lead each dot is, 0 for the lead itself
    out = []
    for i in range(n):
        th = 2*math.pi*i/n
        if style == "fade":
            out.append([at(th, 1 - .8*trail[(s - i) % n], 1) for s in range(n)])
        else:   # stars: the lead swells, the rest shrink back
            out.append([at(th, 1 - .5*trail[(s - i) % n], 1.35 - .75*trail[(s - i) % n]) for s in range(n)])
    return out


def _star(size: float, colour: str, scale: float, inner: Markup = "") -> Markup:
    """An eight-armed asterisk `size` across from its centre to each tip, drawn at `scale`, with `inner` (its swell)
    inside it: the swell replaces that scale while it runs, rather than multiplying it."""
    d = " ".join(f"M{f(size*math.cos(a))} {f(size*math.sin(a))} L{f(-size*math.cos(a))} {f(-size*math.sin(a))}"
                 for a in (k*math.pi/4 for k in range(4)))
    return E("path", inner, d=d, transform=f"scale({scale:.2f})", fill="none", stroke=colour, stroke_width=f(size*.42), stroke_linecap="round")


def ring(t: dict[str, Any], r: float, yaw: float, nod: float = 0) -> tuple[Markup, Markup]:
    """(behind, in front): the ring's dots round a head of radius r centred on the origin, for drawing behind the
    head and over it. yaw (degrees) turns the ring with the head; nod (degrees, positive looking down) tips its
    front down, as the head's face nods."""
    period, turns = t["period"], t["turns"]
    sides: dict[bool, list[Markup]] = {True: [], False: []}
    for fr in frames(t, r, yaw, nod):
        moving = t["style"] == "orbit"
        for front in (True, False):
            seen = [o if (d > 0) == front else 0 for _, _, d, o, _ in fr]
            if not any(seen):
                continue
            x0, y0, d0, _, s0 = fr[0]
            def anim(attr: str, values: list[str], mode: str) -> Markup:
                if len(set(values)) == 1:
                    return ""
                if mode == "linear":   # back round to the first frame, so each turn joins the next
                    values = values + values[:1]
                return motion.animate(attr, values, period, turns, mode=mode)
            show = anim("opacity", [f"{o:.2f}" for o in seen], "discrete")
            if t["style"] == "stars":
                swell = motion.transform("scale", [f"{s:.2f}" for *_, s in fr], period, turns, mode="discrete")
                star = _star(t["size"]*(1 + .15*d0), t["colour"], s0, swell)
                sides[front].append(markup(t'<g transform="translate({f(x0)} {f(y0)})" opacity="{seen[0]:.2f}">'
                                           t'{star}{show}</g>'))
                continue
            go = (anim("cx", [f(x) for x, *_ in fr], "linear") + anim("cy", [f(y) for _, y, *_ in fr], "linear")
                  if moving else "")
            grow = anim("r", [f(t["size"]*(1 + .15*d)) for _, _, d, _, _ in fr], "linear") if moving else ""
            sides[front].append(E("circle", go + grow + show, cx=f(x0), cy=f(y0), r=f(t["size"]*(1 + .15*d0)),
                                  fill=t["colour"], opacity=f"{seen[0]:.2f}"))
    return "".join(sides[False]), "".join(sides[True])
