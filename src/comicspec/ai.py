"""AI cast members (`kind: ai`): a mark on a device's screen, or floating in the ether, instead of a body.

`ai_figure` draws one and `ai_voice` gives the point a balloon's tail aims at, as `figure` and `mouth` do for
people. The mark has no state for a mistake: an AI's blunders look exactly like its answers."""
import math

from .geometry import INK, E, P, f

DEVICES = ("phone", "laptop", "monitor", "ether")
STATES = ("idle", "thinking", "answering", "confident")
AI_DEF = dict(x=310, y=330, s=1.0, device="ether", state="idle", mark="#4F7FD9", lc=INK)
SCREEN, BEZEL, KEYS = "#EAF4FB", "#22262C", "#B9BEC4"
MONITOR_SCREEN = (-70, -144, 140, 102)   # x, y, width, height of the monitor's screen, from the foot of its stand

# where the mark sits, relative to (x, y), and how big, for each setting: (dx, dy, scale)
_SEAT = {"phone": (0, -31, .62), "laptop": (0, -46, 1.1), "monitor": (0, -96, 1.3), "ether": (0, 0, 1.6)}


AI_KEYS = set(AI_DEF) | {"kind", "id"}


def ai_checked(p):
    """Refuse a key, `device` or `state` the renderer doesn't draw, rather than ignore it or draw something else.
    A person's keys (`yaw`, `ground`, `degrade`, ...) mean nothing to a mark, so they are errors here."""
    unknown = sorted(set(p) - AI_KEYS)
    if unknown:
        raise ValueError(f"an AI cast member has no {', '.join(unknown)}: use {', '.join(sorted(AI_KEYS))}")
    if p["device"] not in DEVICES:
        raise ValueError(f"device must be one of {', '.join(DEVICES)}, not {p['device']!r}")
    if p["state"] not in STATES:
        raise ValueError(f"state must be one of {', '.join(STATES)}, not {p['state']!r}")
    return p


def mark(state, colour, lc=INK):
    """The mark centred on (0, 0), 30 across: a rounded square with two eyes and a mouth for its state."""
    face = E("rect", x=-15, y=-15, width=30, height=30, rx=9, fill=colour, stroke=lc, stroke_width=2)
    eyes = "".join(E("circle", cx=d, cy=-3, r=2.8, fill="#fff") for d in (-6, 6))
    mouth = {
        "idle": P("M-6 7 H6", stroke="#fff", sw=2.2),
        "thinking": "".join(E("circle", cx=d, cy=7, r=1.7, fill="#fff") for d in (-6, 0, 6)),
        "answering": P("M-6 5 Q0 13 6 5Z", fill="#fff", stroke="#fff", sw=1.2),
        "confident": P("M-7 5 Q0 11 7 5", stroke="#fff", sw=2.2),
    }[state]
    return face + eyes + mouth


def spinner(colour, r=22, n=8):
    """A loading spinner around the mark: a ring of dots fading round the circle, so it reads as spinning on a
    still page. Browsers also turn it three times (3.6 s, under WCAG's 5 s limit for motion that can't be paused)
    with an SVG animation (no script); a PNG shows it still."""
    dots = "".join(E("circle", cx=f(r*math.sin(2*math.pi*i/n)), cy=f(-r*math.cos(2*math.pi*i/n)), r=f(3.2 - 1.6*i/n),
                     fill=colour, opacity=f"{1 - .8*i/n:.2f}") for i in range(n))
    turn = '<animateTransform attributeName="transform" type="rotate" from="0" to="-360" dur="1.2s" repeatCount="3"/>'
    return f'<g class="spinner">{dots}{turn}</g>'


def _device(on, lc):
    """The device, with (0, 0) on the surface it stands on; the ether has none, only rings."""
    if on == "phone":
        return (E("rect", x=-17, y=-62, width=34, height=62, rx=6, fill=BEZEL, stroke=lc, stroke_width=2)
                + E("rect", x=-14, y=-56, width=28, height=50, rx=2, fill=SCREEN))
    if on == "laptop":
        return (E("rect", x=-60, y=-88, width=120, height=82, rx=5, fill=BEZEL, stroke=lc, stroke_width=2)
                + E("rect", x=-54, y=-82, width=108, height=72, rx=2, fill=SCREEN)
                + P("M-70 0 L70 0 L62 -7 L-62 -7Z", fill=KEYS, stroke=lc, sw=2))
    if on == "monitor":
        return (P("M-6 -36 L-6 -6 L6 -6 L6 -36Z", fill=KEYS, stroke=lc, sw=2)
                + E("ellipse", cx=0, cy=-4, rx=30, ry=5, fill=KEYS, stroke=lc, stroke_width=2)
                + E("rect", x=-76, y=-150, width=152, height=114, rx=6, fill=BEZEL, stroke=lc, stroke_width=2)
                + E("rect", x=MONITOR_SCREEN[0], y=MONITOR_SCREEN[1], width=MONITOR_SCREEN[2],
                    height=MONITOR_SCREEN[3], rx=2, fill=SCREEN))
    return ""


def ai_figure(**kw):
    p = ai_checked({**AI_DEF, **kw})
    dx, dy, k = _SEAT[p["device"]]
    rings = ""
    if p["device"] == "ether":
        rings = "".join(E("circle", cx=0, cy=0, r=r, fill="none", stroke=p["mark"], stroke_width=2, opacity=o)
                        for r, o in ((34, ".35"), (46, ".22"), (58, ".12")))
    spin = spinner(p["mark"]) if p["state"] == "thinking" else ""
    body = (_device(p["device"], p["lc"]) + rings
            + f'<g transform="translate({dx} {dy}) scale({k})">{spin}{mark(p["state"], p["mark"], p["lc"])}</g>')
    return f'<g transform="translate({f(p["x"])} {f(p["y"])}) scale({p["s"]})">{body}</g>'


def ai_voice(p):
    """Where a balloon's tail aims: the mark, on its screen or in the ether."""
    q = ai_checked({**AI_DEF, **p})
    dx, dy, _ = _SEAT[q["device"]]
    return (q["x"] + q["s"]*dx, q["y"] + q["s"]*dy)
