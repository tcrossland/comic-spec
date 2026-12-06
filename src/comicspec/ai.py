"""AI cast members (`kind: ai`): a mark on a device's screen, or floating in the ether, instead of a body.

`ai_figure` draws one and `ai_voice` gives the point a balloon's tail aims at, as `figure` and `mouth` do for
people. The mark has no state for a mistake: an AI's blunders look exactly like its answers."""
import math
lazy from typing import Any

from .keys import null_default, refuse_unknown
from .emanations import emanations, emit_checked
from .geometry import INK, Box, E, P, Markup, Params, Point, cs, f, markup, sn

DEVICES = ("phone", "tablet", "laptop", "monitor", "ether")
STATES = ("idle", "thinking", "answering", "confident")
AI_EYES = ("round", "narrow", "glint", "closed")
AI_MOUTHS = ("grin", "smirk")   # beside the state's own mouth, which `mouth: null` keeps
# the temperaments as an AI's mark shows them; `mood` picks one, and the entry's or panel's own keys win over it
AI_MOODS: frozendict[str, frozendict[str, Any]] = frozendict({
    "sinister": frozendict(eyes="glint", mouth="smirk"),
    "smug": frozendict(eyes="closed", mouth="smirk"),
    "menacing": frozendict(eyes="narrow", mouth="grin"),
    "saintly": frozendict(eyes="closed", emit="peace"),
})
AI_DEF: frozendict[str, Any] = frozendict(x=310, y=330, s=1.0, device="ether", state="idle", mark="#4F7FD9", lc=INK, lashes=False, bow=False,
                                         corner=9, emit=None, eyes="round", mouth=None)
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
    refuse_unknown("an AI cast member", p, AI_KEYS, "ai-cast-members")
    if p["device"] not in DEVICES:
        raise ValueError(f"device must be one of {', '.join(DEVICES)}, not {p['device']!r}")
    if p["state"] not in STATES:
        raise ValueError(f"state must be one of {', '.join(STATES)}, not {p['state']!r}")
    for k in ("lashes", "bow"):
        if not isinstance(p[k], bool):
            raise ValueError(f"{k} must be true or false, not {p[k]!r}")
    emit_checked(p["emit"])
    if p["eyes"] not in AI_EYES:
        raise ValueError(f"eyes must be one of {', '.join(AI_EYES)} on an AI's mark, not {p['eyes']!r}")
    if p["mouth"] is not None and p["mouth"] not in AI_MOUTHS:
        raise ValueError(f"mouth must be {' or '.join(AI_MOUTHS)} on an AI's mark, or null for its state's, "
                         f"not {p['mouth']!r}")
    c = p["corner"]
    if isinstance(c, bool) or not isinstance(c, (int, float)) or not 0 <= c <= 15:
        raise ValueError(f"corner must be a number from 0 to 15 (the mark's corner radius), not {c!r}")
    return p


def look(p: Params) -> dict[str, Any]:
    """The keys that change how an AI's mark is drawn, for `mark`."""
    return {k: p[k] for k in ("lashes", "bow", "corner", "eyes", "mouth")}


def with_ai_mood(who: str, entry: Params, own: Params) -> dict[str, Any]:
    """An AI's keys: its cast entry's, then its mood's, then the panel's, as a person's are. The mood is one of
    `AI_MOODS`, the panel's over the entry's."""
    if "moods" in entry or "moods" in own:
        raise ValueError(f"{who}: an AI takes a mood of {', '.join(AI_MOODS)}, not moods of its own: set eyes "
                         f"and mouth")
    name = own.get("mood", entry.get("mood"))
    keys = {k: v for k, v in {**entry, **own}.items() if k != "mood"}
    if name is None:
        return keys
    if not isinstance(name, str) or name not in AI_MOODS:
        raise ValueError(f"{who}: no mood {name!r} for an AI: use {', '.join(AI_MOODS)}")
    return {**{k: v for k, v in entry.items() if k != "mood"}, **AI_MOODS[name],
            **{k: v for k, v in own.items() if k != "mood"}}


def _ai_eyes(eyes: str) -> Markup:
    """The mark's two eyes, white on its colour: round dots, slits sloping down to the middle, the same slits with
    a point of light, or closed arcs."""
    match eyes:
        case "narrow" | "glint":
            slits = "".join(P(f"M{d*9} -5 L{d*3} -2", stroke="#fff", sw=2.6) for d in (-1, 1))
            gx, gy, r = -9.5, -11, 2.4   # a glint off the outer corner of the reader's left eye
            star = " ".join(f"Q{gx} {gy} {f(gx + r*sn(a))} {f(gy - r*cs(a))}" for a in (90, 180, 270, 0))
            return slits + (P(f"M{gx} {f(gy - r)} {star}Z", fill="#fff", stroke="#fff", sw=.4) if eyes == "glint" else "")
        case "closed":
            return "".join(P(f"M{d*6 - 3} -3 Q{d*6} 0 {d*6 + 3} -3", stroke="#fff", sw=2) for d in (-1, 1))
        case _:
            return "".join(E("circle", cx=d, cy=-3, r=2.8, fill="#fff") for d in (-6, 6))


def mark(state: str, colour: str, lc: str = INK, lashes: bool = False, bow: bool = False, corner: float = 9,
         eyes: str = "round", mouth: str | None = None) -> Markup:
    """The mark centred on (0, 0), 30 across: a rounded square with two eyes and a mouth for its state, and if
    asked for, two lashes at each eye's outer corner, a bow at the top right, and rounder corners. `eyes` and
    `mouth` change its look for a mood: a `grin` of sharp teeth or a `smirk` in place of the state's mouth."""
    face = E("rect", x=-15, y=-15, width=30, height=30, rx=corner, fill=colour, stroke=lc, stroke_width=2)
    look = _ai_eyes(eyes)
    teeth = " ".join(f"L{-6 + i*1.5:g} {5.6 + 2.4*(i % 2):g}" for i in range(1, 8))
    drawn = {
        "idle": P("M-6 7 H6", stroke="#fff", sw=2.2),
        "thinking": "".join(E("circle", cx=d, cy=7, r=1.7, fill="#fff") for d in (-6, 0, 6)),
        "answering": P("M-6 5 Q0 13 6 5Z", fill="#fff", stroke="#fff", sw=1.2),
        "confident": P("M-7 5 Q0 11 7 5", stroke="#fff", sw=2.2),
        "grin": P("M-8 4 Q0 13 8 4 Q0 7 -8 4Z", fill="#fff", stroke="#fff", sw=1) + P(f"M-7.5 5.2 {teeth}", stroke=colour, sw=.9),
        "smirk": P("M-6 7.5 Q1 9 7 3", stroke="#fff", sw=2.2) + P("M8.4 1.6 q.9 1.4 .2 2.8", stroke="#fff", sw=1.2),
    }
    mouth_drawn = drawn[mouth or state]
    extra = ""
    if lashes:   # at each eye's outer corner: a round eye's edge, or a slit's or a closed eye's end
        ex, ey = {"round": (6, -3), "narrow": (6.8, -4.2), "glint": (6.8, -4.2), "closed": (6.4, -2.2)}[eyes]
        extra += "".join(P(f"M{f(o*ex + o*a)} {f(ey + b)} l{f(o*c)} {f(d)}", stroke="#fff", sw=1.4)
                         for o in (-1, 1) for a, b, c, d in ((2.4, -1.4, 1.8, -1), (2.7, -.2, 2.2, -.2)))
    if bow:
        extra += (P("M8 -15 L3 -20 L3 -12Z", fill="#fff", stroke=lc, sw=1.4)
                  + P("M8 -15 L13 -20 L13 -12Z", fill="#fff", stroke=lc, sw=1.4)
                  + E("circle", cx=8, cy=-15.5, r=2, fill="#fff", stroke=lc, stroke_width=1.4))
    return face + look + mouth_drawn + extra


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
    p = ai_checked({**AI_DEF, **null_default(kw, AI_DEF)})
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


# each device's width and height, at s=1, with the mark on it; the ether's is its rings, centred on (x, y)
AI_BOX = frozendict({"phone": (34, 62), "tablet": (82, 110), "laptop": (140, 88), "monitor": (152, 150), "ether": (116, 116)})


def extent(p: Params, shot: str = "wide") -> Box:
    """The box (x0, y0, x1, y1) in scene coordinates a camera frames an AI by: its device standing on y, or its
    rings in the ether round (x, y), whatever the shot."""
    q = ai_checked({**AI_DEF, **p})
    w, h = AI_BOX[q["device"]]
    s, x, y = q["s"], q["x"], q["y"]
    if q["device"] == "ether":
        return (x - w*s/2, y - h*s/2, x + w*s/2, y + h*s/2)
    return (x - w*s/2 - 2*s, y - h*s - 2*s, x + w*s/2 + 2*s, y + 2*s)
