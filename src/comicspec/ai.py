"""AI cast members (`kind: ai`): a mark on a device's screen, or floating in the ether, instead of a body.

`ai_figure` draws one and `ai_voice` gives the point a balloon's tail aims at, as `figure` and `mouth` do for
people. The mark has no state for a mistake: an AI's blunders look exactly like its answers."""
import math
lazy from typing import Any

from .emanations import emanations, emit_checked
from .geometry import INK, E, P, Markup, Params, Point, f, markup

DEVICES = ("phone", "tablet", "laptop", "monitor", "ether")
STATES = ("idle", "thinking", "answering", "confident")
AI_DEF: frozendict[str, Any] = frozendict(x=310, y=330, s=1.0, device="ether", state="idle", mark="#4F7FD9", lc=INK, lashes=False, bow=False,
                                         corner=9, emit=None)
SCREEN, BEZEL, KEYS = "#EAF4FB", "#22262C", "#B9BEC4"
MARK_UNIT = 15/24   # the mark's half-width against a person's head radius, for glyphs drawn round it
MONITOR_SCREEN = (-70, -144, 140, 102)   # x, y, width, height of the monitor's screen, from the foot of its stand
TABLET_SCREEN = (-35, -104, 70, 92)      # the same for a tablet propped on its stand

# where the mark sits, relative to (x, y), and how big, for each setting: (dx, dy, scale)
_SEAT = frozendict({"phone": (0, -31, .62), "tablet": (0, -58, .95), "laptop": (0, -46, 1.1), "monitor": (0, -96, 1.3),
                    "ether": (0, 0, 1.6)})


AI_KEYS = set(AI_DEF) | {"kind", "id"}


def ai_checked[T: Params](p: T) -> T:
    """Refuse a key, `device` or `state` the renderer doesn't draw, rather than ignore it or draw something else.
    A person's keys (`yaw`, `ground`, `degrade`, ...) mean nothing to a mark, so they are errors here."""
    unknown = sorted(set(p) - AI_KEYS)
    if unknown:
        raise ValueError(f"an AI cast member has no {', '.join(unknown)}: use {', '.join(sorted(AI_KEYS))}")
    if p["device"] not in DEVICES:
        raise ValueError(f"device must be one of {', '.join(DEVICES)}, not {p['device']!r}")
    if p["state"] not in STATES:
        raise ValueError(f"state must be one of {', '.join(STATES)}, not {p['state']!r}")
    for k in ("lashes", "bow"):
        if not isinstance(p[k], bool):
            raise ValueError(f"{k} must be true or false, not {p[k]!r}")
    emit_checked(p["emit"])
    c = p["corner"]
    if isinstance(c, bool) or not isinstance(c, (int, float)) or not 0 <= c <= 15:
        raise ValueError(f"corner must be a number from 0 to 15 (the mark's corner radius), not {c!r}")
    return p


def look(p: Params) -> dict[str, Any]:
    """The keys that change how an AI's mark is drawn, for `mark`."""
    return {k: p[k] for k in ("lashes", "bow", "corner")}


def mark(state: str, colour: str, lc: str = INK, lashes: bool = False, bow: bool = False, corner: float = 9) -> Markup:
    """The mark centred on (0, 0), 30 across: a rounded square with two eyes and a mouth for its state, and if
    asked for, two lashes at each eye's outer corner, a bow at the top right, and rounder corners."""
    face = E("rect", x=-15, y=-15, width=30, height=30, rx=corner, fill=colour, stroke=lc, stroke_width=2)
    eyes = "".join(E("circle", cx=d, cy=-3, r=2.8, fill="#fff") for d in (-6, 6))
    mouth = {
        "idle": P("M-6 7 H6", stroke="#fff", sw=2.2),
        "thinking": "".join(E("circle", cx=d, cy=7, r=1.7, fill="#fff") for d in (-6, 0, 6)),
        "answering": P("M-6 5 Q0 13 6 5Z", fill="#fff", stroke="#fff", sw=1.2),
        "confident": P("M-7 5 Q0 11 7 5", stroke="#fff", sw=2.2),
    }[state]
    extra = ""
    if lashes:
        extra += "".join(P(f"M{f(ex + o*a)} {f(-3 + b)} l{f(o*c)} {f(d)}", stroke="#fff", sw=1.4)
                         for ex, o in ((-6, -1), (6, 1)) for a, b, c, d in ((2.4, -1.4, 1.8, -1), (2.7, -.2, 2.2, -.2)))
    if bow:
        extra += (P("M8 -15 L3 -20 L3 -12Z", fill="#fff", stroke=lc, sw=1.4)
                  + P("M8 -15 L13 -20 L13 -12Z", fill="#fff", stroke=lc, sw=1.4)
                  + E("circle", cx=8, cy=-15.5, r=2, fill="#fff", stroke=lc, stroke_width=1.4))
    return face + eyes + mouth + extra


def spinner(colour: str, r: float = 22, n: int = 8) -> Markup:
    """A loading spinner around the mark: a ring of dots fading round the circle, so it reads as spinning on a
    still page. Browsers also turn it three times (3.6 s, under WCAG's 5 s limit for motion that can't be paused)
    with an SVG animation (no script); a PNG shows it still."""
    dots = "".join(E("circle", cx=f(r*math.sin(2*math.pi*i/n)), cy=f(-r*math.cos(2*math.pi*i/n)), r=f(3.2 - 1.6*i/n),
                     fill=colour, opacity=f"{1 - .8*i/n:.2f}") for i in range(n))
    turn = '<animateTransform attributeName="transform" type="rotate" from="0" to="-360" dur="1.2s" repeatCount="3"/>'
    return markup(t'<g class="spinner">{dots}{turn}</g>')


def _device(on: str, lc: str) -> Markup:
    """The device, with (0, 0) on the surface it stands on; the ether has none, only rings."""
    match on:
        case "phone":
            return (E("rect", x=-17, y=-62, width=34, height=62, rx=6, fill=BEZEL, stroke=lc, stroke_width=2)
                    + E("rect", x=-14, y=-56, width=28, height=50, rx=2, fill=SCREEN))
        case "tablet":
            return (P("M-16 0 L16 0 L12 -6 L-12 -6Z", fill=KEYS, stroke=lc, sw=2)
                    + E("rect", x=-41, y=-110, width=82, height=104, rx=7, fill=BEZEL, stroke=lc, stroke_width=2)
                    + E("rect", x=TABLET_SCREEN[0], y=TABLET_SCREEN[1], width=TABLET_SCREEN[2],
                        height=TABLET_SCREEN[3], rx=2, fill=SCREEN))
        case "laptop":
            return (E("rect", x=-60, y=-88, width=120, height=82, rx=5, fill=BEZEL, stroke=lc, stroke_width=2)
                    + E("rect", x=-54, y=-82, width=108, height=72, rx=2, fill=SCREEN)
                    + P("M-70 0 L70 0 L62 -7 L-62 -7Z", fill=KEYS, stroke=lc, sw=2))
        case "monitor":
            return (P("M-6 -36 L-6 -6 L6 -6 L6 -36Z", fill=KEYS, stroke=lc, sw=2)
                    + E("ellipse", cx=0, cy=-4, rx=30, ry=5, fill=KEYS, stroke=lc, stroke_width=2)
                    + E("rect", x=-76, y=-150, width=152, height=114, rx=6, fill=BEZEL, stroke=lc, stroke_width=2)
                    + E("rect", x=MONITOR_SCREEN[0], y=MONITOR_SCREEN[1], width=MONITOR_SCREEN[2],
                        height=MONITOR_SCREEN[3], rx=2, fill=SCREEN))
        case _:
            return ""


def ai_figure(**kw: Any) -> Markup:
    p = ai_checked({**AI_DEF, **kw})
    dx, dy, k = _SEAT[p["device"]]
    rings = ""
    if p["device"] == "ether":
        rings = "".join(E("circle", cx=0, cy=0, r=r, fill="none", stroke=p["mark"], stroke_width=2, opacity=o)
                        for r, o in ((34, ".35"), (46, ".22"), (58, ".12")))
    spin = spinner(p["mark"]) if p["state"] == "thinking" else ""
    back, over = emanations(emit_checked(p["emit"]), 15, 15, unit=MARK_UNIT)   # round the mark, 30 across
    body = (_device(p["device"], p["lc"]) + rings
            + markup(t'<g transform="translate({dx} {dy}) scale({k})">{back}{spin}{mark(p["state"], p["mark"], p["lc"], **look(p))}{over}</g>'))
    return markup(t'<g transform="translate({f(p["x"])} {f(p["y"])}) scale({p["s"]})">{body}</g>')


def ai_voice(p: Params) -> Point:
    """Where a balloon's tail aims: the mark, on its screen or in the ether."""
    q = ai_checked({**AI_DEF, **p})
    dx, dy, _ = _SEAT[q["device"]]
    return (q["x"] + q["s"]*dx, q["y"] + q["s"]*dy)
