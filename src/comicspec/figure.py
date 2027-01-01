"""Posable figure: a pose spec (dict) -> SVG group.

Conventions
- Figure origin is the hip point (x, y); the figure is ~230 units tall at s=1, feet ~92 below the hip.
- yaw / hyaw: degrees. 0 faces the reader, +90 faces right (+x), -90 faces left, 180 shows the back.
  Head and torso are projected in pseudo-3D (orthographic), so features slide round the head.
- Limb angles are screen-space degrees: 0 points straight down, +90 points right, 180 points up.
  armA/armB/legA/legB = (upper angle, bend relative to the upper segment). A leg may instead be a mapping posed in
  the body ({forward, knee, out, turn}, see `leg_vectors`), projected by yaw and seen from ELEV above.
- cutout: None | "edge" (paper-thin profile) | "back" (flat cardboard with a stand).
- degrade: 0..1, a copy of a copy. Proportions drift, features fade (brows first, mouth last), hair loses its
  spikes, line weights even out and the silhouette is smoothed into a blob. 0 draws the figure unchanged.
"""
from dataclasses import dataclass
import hashlib
import math
import random
import re
import sys
lazy from collections.abc import Iterator, Mapping, Sequence
lazy from typing import Any
from .keys import colour_spelled, null_default, refuse_unknown
from .geometry import HEX, INK, PAIR, Box, Markup, Params, Point, sn, cs, f, E, P, above, halved, outset, poly, hull, settled, shade, mix, ramp, wave, degrade_id, markup
from .held import HANGS, WORN, entries, pairs, phone_hand, turned
from .emanations import emanations, emit_checked
from . import motion, suit
from .layout import even_lines
from .thinking import TILT, ring, run, tap, thinking_checked
from .spirits import dissolve_checked, dissolved, double_checked, doubled, outline_checked, outlined, seed_checked
from .hands import FINGERS_AT, HAND_KEYS, HAND_SHAPES, REACH, hand as hand_drawn, knuckle_side, palm_out, thumb_side

R = 24  # head radius

DEF: frozendict[str, Any] = frozendict(x=0, y=0, s=1.0, yaw=0, hyaw=None, tilt=0, pitch=0, lean=0,
                                       armA=(8, 0), armB=(-8, 0), legA=(4, 0), legB=(-4, 0),
                                       skin="#F6DCC0", hair="#3A2A20", top="#C0453A", bottom="#2E3A6B", shoes=INK, iris="#7A4A2A",
                                       hairstyle="short", fringe=False, glasses=False, eyes="open", mouth="smile", brows="neutral",
                                       blush=True, sweat=False, gaze=None, marks=None, shadow=False, light=None, lc=INK, cutout=None, blank=False, skirt=False, hivis=False, hold=None, ground=None, pocket=None, line="clean", outline=None, dissolve=None, double=None, seed=1, degrade=0,
                                       bust=0, waist=0, hips=0, shoulders=0, seat=0, shape=None, thinking=None, emit=None,
                                       hands=None, handA=None, handB=None, greying=0, head=None,
                                       beard=None, beard_colour=None, brow_size=1, freckles=False, headphones=False,
                                       coat=None, coat_colour=None, coat_stripe=None, tie=None, head_size=1, build=0)
HAIRSTYLES = ("short", "long", "pony", "spiky", "wavy", "quiff", "bald")
# head shapes: how far down the chin sits, how far out and how far down the jaw's corners, in head radii
HEADS: frozendict[str | None, tuple[float, float, float]] = frozendict({None: (1.2, .72, .78), "round": (1.08, .8, .7),
                                                                         "long": (1.36, .66, .9), "square": (1.17, .88, .94)})
GREY = "#E2E2E2"   # what greying hair is mixed towards
BEARDS = ("stubble", "short")
STUBBLE = .32   # how dark stubble lies over the skin, as an opacity
FRECKLE = "#9A5E3C"   # what freckles mix the skin towards
HEADPHONES = "#2B2B30"   # headphones' colour unless the key gives one
PERSON_KEYS = frozenset(DEF) | {"kind", "id", "screen"}   # what a person takes; any other key is refused

# body shape: each key from 0 (the plain torso) to 1, and the presets a `shape` stands for
SHAPE_KEYS = ("bust", "waist", "hips", "shoulders", "seat")
STOUT = frozendict(shoulders=.35, waist=.6, hips=.45)   # how much broader `build: 1` makes the torso, front on and side on
HEAD_SIZES = (.5, 1.5)   # what `head_size` may be
SHAPES = frozendict({"feminine": frozendict({"bust": .6, "waist": .5, "hips": .5, "seat": .6}),
                     "hourglass": frozendict({"bust": .7, "waist": .6, "hips": .6, "seat": .6}),
                     "masculine": frozendict({"shoulders": .6})})
# how a preset draws beyond its keys: how far down the bust sits; and for a round seat, how far it stands out
# against SEAT_DEPTH, how far the back dips in below the waist first, and the y where it folds into the thigh.
# `hourglass` is provisional (docs/spec-format.md says so): its drawing may change while it is tuned
DRAWN: frozendict[str, Mapping[str, float]] = frozendict({"hourglass": frozendict({"bust_drop": 6, "seat_out": 1.5, "lower_back": 3, "crease": 24})})
BUST_DEPTH, BUST_TURN = 12, .5   # the bust's depth at bust 1 in profile, and how soon it shows as the figure turns
SEAT_DEPTH = 9                   # the seat's, at seat 1; it shows as soon as the bust does

EYES = ("open", "wide", "happy", "closed", "narrow", "dot", "sparkle", "tearful", "half", "glint", "stare")
BROWS = ("neutral", "up", "angry", "worried", "sly")
MOUTHS = ("smile", "open", "o", "flat", "frown", "grin", "gritted", "wavy", "pout", "grawlix", "leer", "smirk")
LINES = ("clean", "wobbly", "ligne-claire", "hatched")   # how a figure's line is drawn
CLAIRE = 1.2   # the one width `ligne-claire` draws every ink line at: a pen's, where `clean` is a marker's
FRINGE = 1.6   # the width of the line round the cap and fringe in the other lines
LIGHTS: frozendict[str, Point] = frozendict(left=(-1, 0), right=(1, 0))   # the way to each light, on the page
LIT = .5   # how much of a limb's width `shadow: solid` leaves lit when the light is square on to it
SHADOW, SHADOW_TO = .38, .32   # how dark `shadow` lays ink over the upper face, and how far down, in head radii


def shadow(outline: Sequence[Point], y0: float) -> Markup:
    """`shadow`'s ink over the part of a head's outline above y0."""
    return P(poly(above(outline, y0)), fill=INK, stroke="none", sw=0, opacity=f"{SHADOW:.2f}")
GAZES = ("left", "right", "up", "down", "reader")
MARKS = ("vein", "blush-lines", "shock", "gloom", "flush")
FLUSH = "#D8392E"   # the red a face goes with `marks: [flush]`
# where each gaze moves a pupil, as fractions of the eye's half-width and half-height
GAZE = frozendict({None: (0, 0), "left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)})
READER = 1.4   # how fast `gaze: reader` turns the pupils back as the head turns away: all the way by about 45 degrees


def gaze_shift(gaze: str | None, H: float) -> tuple[float, float]:
    """Where `gaze` moves a pupil on a head turned H degrees, as fractions of the eye's half-width and half-height.
    `reader` turns the pupils against the head's turn, so they look out of the page: nowhere on a head facing the
    reader, and to the eye's edge on one in three-quarter view or beyond."""
    if gaze == "reader":
        return max(-1.0, min(1.0, -READER*sn(H))), 0
    return GAZE[gaze]


TEAR = "#8CC8EA"
BLUSH_LINES, VEIN, GLOOM = "#D0574A", "#C8302C", "#2E2A4A"
SHOCK = (-15, 15, 40, 65, 115, 140, 165, 195)   # the directions shock lines radiate in, in degrees, 90 straight up


def _sides(key: str, v: Any) -> tuple[Any, ...]:
    """A face key that takes one value or a [left, right] pair, as a tuple of one or two."""
    match v:
        case [left, right]:
            return left, right
        case [*other]:
            raise ValueError(f"{key} takes one value or a [left, right] pair, not {other!r}")
        case one:
            return (one,)


def _side(v: Any, k: int) -> Any:
    """The value of a one-or-pair face key for side k (-1 the reader's left, 1 right)."""
    return v[0 if k < 0 else 1] if isinstance(v, (list, tuple)) else v


def marks_of(p: Params) -> tuple[str, ...]:
    """A face's `marks` as a tuple: none, one name, or a list of names."""
    match m := p.get("marks"):
        case None:
            return ()
        case str():
            return (m,)
        case [*ms]:
            return tuple(ms)
        case _:
            raise ValueError(f"marks takes a list of {', '.join(MARKS)}, not {m!r}")


def expression_checked[T: Params](p: T) -> T:
    """Refuse an `eyes`, `brows`, `mouth`, `gaze` or `marks` value the face doesn't draw: an unknown one would
    leave that feature blank. `eyes` and `brows` may be one value or a [left, right] pair."""
    for key, known, values in (("eyes", EYES, _sides("eyes", p["eyes"])), ("brows", BROWS, _sides("brows", p["brows"])),
                               ("mouth", MOUTHS, (p["mouth"],)), ("marks", MARKS, marks_of(p))):
        for v in values:
            if not isinstance(v, str) or v not in known:
                raise ValueError(f"{key}: no {v!r}; use one of {', '.join(known)}")
    if (g := p.get("gaze")) is not None and g not in GAZES:
        raise ValueError(f"gaze: no {g!r}; use one of {', '.join(GAZES)}")
    if not any(p.get("glasses", False) is v if isinstance(v, bool) else p.get("glasses") == v for v in GLASSES):
        raise ValueError(f"glasses: true, false or aviator, not {p.get('glasses')!r}")
    sh = p.get("shadow", False)
    if not (isinstance(sh, bool) or (isinstance(sh, str) and sh == "solid")):   # not 1 or 0, which equal true and false
        raise ValueError(f"shadow must be true, false or solid, not {sh!r}")
    if (lt := p.get("light")) is not None and (not isinstance(lt, str) or lt not in LIGHTS):
        raise ValueError(f"light: no {lt!r}; use one of {', '.join(LIGHTS)}")
    if (ln := p.get("line")) is not None and (not isinstance(ln, str) or ln not in LINES):   # a null draws the default
        raise ValueError(f"line: no {ln!r}; use one of {', '.join(LINES)}")
    return p


def nod(y: float, z: float, pf: float) -> tuple[float, float]:
    """A feature at height y on a face, z radii in front of the head's centre, once the face tips down pf degrees
    (up when negative): its new height, and the factor its distance from the face's middle line shrinks or grows
    by as it turns away from the reader or towards them."""
    if not pf:
        return y, 1
    return y*cs(pf) + z*R*sn(pf), (z*R*cs(pf) - y*sn(pf))/(z*R)


def _nodded_x(x: float, H: float, z: float, k: float) -> float:
    """x moved as `nod` moves a feature on a head turned to H: the part of x that comes from the feature's depth,
    z radii, scaled by k."""
    return x if k == 1 else x + z*R*sn(H)*(k - 1)


def _near(H: float) -> int:
    """The eye nearer the reader on a head turned to H: -1 the reader's left, 1 the right; the left facing us."""
    return 1 if sn(H) < 0 else -1


def _brow(p: Params, k: int, q: float, ex: float, halo: bool = False, pf: float = 0, H: float = 0) -> Markup:
    """The brow over eye k (-1 the reader's left, 1 right), foreshortened by q, at x = ex; it fades first as
    `degrade` rises. With halo, a band of skin colour under it keeps it readable over dark hair. A `sly` brow is
    raised and arched over the eye nearer the reader (H says which) and drawn low over the other."""
    o = 1 - ramp(p.get("degrade", 0), .05, .4)
    if o <= 0:
        return ""
    b = _side(p["brows"], k)
    if b == "sly":
        b = "arched" if k == _near(H) else "low"
    by, _ = nod(-.2*R if b not in ("up", "arched") else -.27*R if b == "arched" else -.34*R, .88, pf)   # an arch peaks clear of a fringe
    if b == "low":
        by += 1.5
    bs = p.get("brow_size", 1)   # a heavier brow is thicker and a little longer
    bl = .26*R*q*(1 + (bs - 1)*.3)
    tilt = {"neutral": 0, "up": -1, "angry": -4*k, "worried": 4*k, "arched": 0, "low": -2*k}[b]   # angry: inner ends down
    d = (f"M{f(ex-bl)} {f(by+1.5)} Q{f(ex)} {f(by-4)} {f(ex+bl)} {f(by+1)}" if b == "arched"
         else f"M{f(ex-bl)} {f(by-tilt)} L{f(ex+bl)} {f(by+tilt)}")
    svg = (P(d, stroke=p["skin"], sw=3.4*bs) if halo else "") + P(d, stroke=p["lc"], sw=1.8*bs)
    return svg if o >= 1 else markup(t'<g opacity="{o:.2f}">{svg}</g>')


def _eyes_at(H: float) -> Iterator[tuple[int, float, float]]:
    """(k, q, ex) for each eye in view on a head turned to H: its side, how far it faces the reader, its x."""
    for k, L in ((-1, H-24), (1, H+24)):
        if cs(L) >= .15:
            yield k, cs(L), R*.94*sn(L)


GLASSES = (True, False, "aviator")
AVIATOR_LENS = "#1E2328"


def _lens(p: Params, q: float, ex: float, k: int = 0, pf: float = 0) -> Markup:
    """The glasses' rim round the eye at x = ex, foreshortened by q; it fades as `degrade` rises. Aviators are a
    dark teardrop that hides the eye, deepest on the outer side (k: -1 the reader's left eye, 1 the right), with
    a glint across its upper corner."""
    rx, ry, ey = .19*R*q, .27*R, nod(.12*R, .85, pf)[0]
    o = 1 - ramp(p.get("degrade", 0), .2, .6)
    if p["glasses"] == "aviator":
        w, top, low, out = rx*1.75 + 1, ey - ry*1.05, ey + ry*1.3, k or 1
        svg = (P(f"M{f(ex - out*w*.95)} {f(top)} L{f(ex + out*w*.9)} {f(top - .5)} "
                 f"Q{f(ex + out*w*1.2)} {f(top)} {f(ex + out*w*1.05)} {f(ey + ry*.35)} "
                 f"Q{f(ex + out*w*.9)} {f(low)} {f(ex)} {f(low)} "
                 f"Q{f(ex - out*w*.85)} {f(low - ry*.2)} {f(ex - out*w*.95)} {f(ey)}Z",
                 fill=AVIATOR_LENS, stroke=p["lc"], sw=1.6)
               + P(f"M{f(ex + out*w*.2)} {f(top + ry*.3)} l{f(out*w*.45)} {f(ry*.55)}", stroke="#fff", sw=1.6, opacity=".55"))
    else:
        svg = E("rect", x=f(ex-rx*1.6-1), y=f(ey-ry*1.05), width=f(rx*3.2+2), height=f(ry*2.1), rx=3, fill="#fff",
                fill_opacity=".15", stroke=p["lc"], stroke_width=1.6)
    return "" if o <= 0 else svg if o >= 1 else markup(t'<g opacity="{o:.2f}">{svg}</g>')


def _frame(p: Params, H: float, pf: float = 0) -> Markup:
    """The glasses' bridge and temple, which fade with the rims; none once the face has turned well away."""
    if cs(H) <= .1:
        return ""
    lc, side = p["lc"], -1 if sn(H) > 0 else 1
    Ls = H + side*60
    (y, k), (y0, k0), (yb, kb) = nod(.04*R, .9, pf), nod(0, .9, pf), nod(-.13*R, .9, pf)
    def x(v: float, kk: float) -> str: return f(_nodded_x(v, H, .9, kk))
    svg = (P(f"M{x(R*.94*sn(H-12), k)} {f(y)} L{x(R*.98*sn(H+12), k)} {f(y)}", stroke=lc, sw=1.4)
           + P(f"M{x(R*.94*sn(H+side*40), k)} {f(y)} L{x(R*.98*sn(Ls+side*20), k0)} {f(y0 if pf else .0)}", stroke=lc, sw=1.4))
    if p["glasses"] == "aviator":   # the brow bar above the bridge
        svg += P(f"M{x(R*.94*sn(H-14), kb)} {f(yb)} L{x(R*.98*sn(H+14), kb)} {f(yb)}", stroke=lc, sw=1.4)
    o = 1 - ramp(p.get("degrade", 0), .2, .6)
    return "" if o <= 0 else svg if o >= 1 else markup(t'<g opacity="{o:.2f}">{svg}</g>')


def _eyes_nodded(H: float, pf: float) -> Iterator[tuple[int, float, float]]:
    """`_eyes_at`, with each eye's x moved as the face tips down pf degrees."""
    _, kx = nod(.12*R, .85, pf)
    for k, q, ex in _eyes_at(H):
        yield k, q, _nodded_x(ex, H, .86, kx)


def over_fringe(p: Params, H: float, pf: float = 0) -> Markup:
    """What a fringe would hide, drawn after it: each brow on a band of skin colour, then the glasses. A blank
    face (no eyes) gets no brows. pf tips the face down (see `nod`)."""
    out = "" if p["eyes"] == "none" else "".join(_brow(p, k, q, ex, True, pf, H) for k, q, ex in _eyes_nodded(H, pf))
    if p["glasses"]:
        out += "".join(_lens(p, q, ex, k, pf) for k, q, ex in _eyes_nodded(H, pf)) + _frame(p, H, pf)
    return out


# how far each mouth reaches on the side the face turns to: points (across, in half mouth widths, and down) on its edge
MOUTH_REACH: frozendict[str, tuple[Point, ...]] = frozendict({
    "smile": ((1, -1), (.5, .5), (0, 1)), "open": ((1, -2), (.5, 1.75), (0, 3)), "o": ((.55, 1), (.39, 3.5), (0, 4.6)),
    "flat": ((.8, 0),), "frown": ((1, 2),), "grin": ((1.25, -2), (.62, 2.9), (0, 4.5)), "gritted": ((1.1, -3), (1.1, 3)),
    "wavy": ((1, 0), (.75, 1.2)), "grawlix": ((1.9, -3.5), (1.9, 3.5)), "leer": ((1.55, -3), (.78, 0), (0, 1)),
    "smirk": ((1, -3), (.2, 1)), "pout": ((.5, 1), (.35, 2.6), (0, 3.8))})


def _edge(outline: Sequence[Point], side: float, y: float) -> float:
    """How far out a head's `outline`, a convex polygon, is at height y on one side of it (-1 left, 1 right), or no
    limit above and below it."""
    xs = [side*(a[0] + (y - a[1])/(b[1] - a[1])*(b[0] - a[0])) for a, b in zip(outline, [*outline[1:], outline[0]])
          if a[1] != b[1] and min(a[1], b[1]) <= y <= max(a[1], b[1])]
    return max(xs, default=math.inf)


def head_clip(outline: str) -> tuple[str, Markup]:
    """The id of a clip to a head's outline, a path, and its definition: one id per outline, so a page can repeat it."""
    clip_id = "hd" + hashlib.md5(outline.encode(), usedforsecurity=False).hexdigest()[:10]
    return clip_id, markup(t'<clipPath id="{clip_id}"><path d="{outline}"></path></clipPath>')


def _on_cheek(marks: Markup, x: float, y: float, q: float, H: float, outline: Sequence[Point]) -> Markup:
    """The marks of a cheek centred on (x, y), q its foreshortening, on a head turned to H: cut off at the head's
    `outline` where they would cross it, since that much of the cheek has turned out of sight."""
    side = -1 if sn(H) < 0 else 1
    reach = 4*q + 2   # the blush or the hatching, whichever is wider, and 3.3 up or down for the freckles
    if not marks or all(side*x + reach <= _edge(outline, side, y + down) for down in (-3.3, 3.3)):
        return marks
    clip_id, clip = head_clip(poly(outline))
    return clip + markup(t'<g clip-path="url(#{clip_id})">{marks}</g>')


def _mouth_x(m: str, mx: float, my: float, mw: float, H: float, outline: Sequence[Point]) -> float:
    """The x of mouth `m`, `mw` its half width, on a head turned to H: `mx`, or as near it as keeps the mouth inside
    the head's `outline`, a convex polygon. The jaw slopes back from the nose to the chin, so on a turned face a mouth
    left at its depth would hang off it; in profile it meets the edge. It never moves back past the chin: on a face
    looking steeply down, the chin hides the mouth rather than pushing it aside."""
    side = -1 if sn(H) < 0 else 1
    chin = side*max(outline, key=lambda q: q[1])[0]
    fits = min(_edge(outline, side, my + down) - across*mw for across, down in MOUTH_REACH[m])
    return side*min(side*mx, max(chin, fits))


def _mouth_at(m: str, H: float, pf: float, outline: Sequence[Point] | None) -> tuple[float, float, float]:
    """Where mouth `m` is drawn on a head of radius R turned to H and nodded by pf: its x and y, and half its width.
    `outline` is the head's, which it is kept inside as far as the chin allows; None leaves it at its depth."""
    my, km = nod(.7*R, .86, pf)
    mx, mw = R*.86*sn(H)*km, 5.5*max(.35, cs(H))
    return (_mouth_x(m, mx, my, mw, H, outline) if outline and m in MOUTH_REACH else mx), my, mw


def face(p: Params, H: float, nose: bool = True, fringe: bool = False, pf: float = 0,
         outline: Sequence[Point] | None = None) -> Markup:
    """The eyes, brows, blush, glasses, nose and mouth of a head of radius R turned to H, centred on (0, 0).
    Each eye is drawn with its brow, blush and lens in that order; features fade as `degrade` rises (brows
    first, mouth last). A cephalopod's mantle draws them too, scaled, without the nose. With fringe=True the
    brows and glasses are left for `over_fringe` to draw over the bangs. pf tips the face down, each feature
    moving by its depth (see `nod`). If `outline`, the head's, is given, the mouth is kept inside it (see
    `_mouth_at`) and a cheek's marks are cut off at it (see `_on_cheek`). A thinker whose ring moves its `eyes`
    looks up, aside and back on its clock.
    """
    if (rt := thinking_checked(p.get("thinking"))) is not None and "eyes" in rt["move"]:
        calm, still = {**p, "thinking": None}, p.get("gaze")
        aside = "right" if sn(H) >= 0 else "left"
        return motion.tween([face({**calm, "gaze": g}, H, nose, fringe, pf, outline) for g in (still, "up", aside, still)], run(rt))
    lc, d = p["lc"], p.get("degrade", 0)
    keep = lambda a, b: 1 - ramp(d, a, b)
    def fade(svg: Markup, o: float) -> Markup:
        return "" if o <= 0 else svg if o >= 1 else markup(t'<g opacity="{o:.2f}">{svg}</g>')
    feat: list[Markup] = []
    gx, gy = gaze_shift(p.get("gaze"), H)
    for k, q, ex in _eyes_nodded(H, pf):
        ey = nod(.12*R, .85, pf)[0]
        rx, ry = .19*R*q, .27*R
        e = _side(p["eyes"], k)
        if d >= .45 and e != "none": e = "dot"   # degraded: every expression collapses to a dot
        eye_at = len(feat)
        dx, dy = gx*rx*.28, gy*ry*(.5 if gy < 0 else .12)   # an open eye's iris sits low, so it rises further
        iris_dx = gx*rx*.15   # the iris itself moves less sideways than its catchlight, to stay inside the eyeball
        lash = P(f"M{f(ex-rx*1.35)} {f(ey-ry*.55)} Q{f(ex)} {f(ey-ry*1.35)} {f(ex+rx*1.35)} {f(ey-ry*.7)}", stroke=lc, sw=2.6)
        def fits(x: float, y: float, r: float, top: float = -1) -> bool:
            """Whether a catchlight of radius r at (x, y) lies inside the eye: its left, right, top and bottom points
            within the eye's ellipse, and below `top` (in eye heights from the centre; the lower half for a half eye)."""
            return y - r >= ey + top*ry and all(((x+a-ex)/rx)**2 + ((y+b-ey)/ry)**2 <= 1
                                                for a, b in ((r, 0), (-r, 0), (0, r), (0, -r)))
        def moved(x: float, y: float, r: float, top: float = -1) -> Point:
            """A catchlight at (x, y) moved with the gaze, as far as it stays inside the eye. One that doesn't fit
            even ahead stays where it is, as before gaze existed."""
            if not fits(x, y, r, top):
                return x, y
            t = next((t for t in (1, .75, .5, .25) if fits(x + t*dx, y + t*dy, r, top)), 0)
            return x + t*dx, y + t*dy
        def eyeball(catch: Markup) -> Markup:
            return (E("ellipse", cx=f(ex), cy=f(ey), rx=f(rx), ry=f(ry), fill="#2A1E18")
                    + E("ellipse", cx=f(ex+iris_dx), cy=f(ey+ry*.35+dy), rx=f(rx*.72), ry=f(ry*.55), fill=p["iris"]) + catch)
        def glint() -> Markup:   # the open eye's round catchlight, high on the reader's left
            r = max(1.1, 2.2*q)
            cx, cy = moved(ex-rx*.35, ey-ry*.4, r)
            return E("circle", cx=f(cx), cy=f(cy), r=f(r), fill="#fff")
        tear: Markup = ""
        match e:
            case "dot":
                feat.append(E("circle", cx=f(ex), cy=f(ey), r=f(max(1.2, 3.2*q)), fill="#2A1E18"))
            case "open":
                feat.append(eyeball(glint()) + lash)
            case "sparkle":   # a four-pointed star for a catchlight, and a second, smaller one low on the iris
                r = min(max(1.6, 3.2*q), .7*rx)
                cx, cy = moved(ex-rx*.15, ey-ry*.35, r)
                star = " ".join(f"Q{f(cx)} {f(cy)} {f(cx+r*sn(a))} {f(cy-r*cs(a))}" for a in (90, 180, 270, 0))
                r2 = max(.7, 1.1*q)
                sx, sy = moved(ex+rx*.35, ey+ry*.45, r2)
                feat.append(eyeball(P(f"M{f(cx)} {f(cy-r)} {star}Z", fill="#fff", stroke="none", sw=0)
                                    + E("circle", cx=f(sx), cy=f(sy), r=f(r2), fill="#fff")) + lash)
            case "tearful":   # welling up along the lower lid, with a drop at the outer corner, drawn over the blush
                feat.append(eyeball(glint()) + lash)
                tear = (P(f"M{f(ex-rx*1.1)} {f(ey+ry*1.0)} Q{f(ex)} {f(ey+ry*1.4)} {f(ex+rx*1.1)} {f(ey+ry*1.0)}", stroke=TEAR, sw=1.8)
                        + P(f"M{f(ex+k*rx*1.05)} {f(ey+ry*1.05)} q2 4 0 6 q-2 -2 0 -6Z", fill=TEAR, stroke=lc, sw=.9))
            case "half":   # the upper lid down to the middle of the eye: its lower half, under a heavy lid line
                # The iris moves less, to stay in the narrower half, and not up at all: its top already meets the lid.
                ix, iy = ex+gx*rx*.16, ey+ry*.4+max(gy, 0)*ry*.12
                r = max(.9, 1.6*q)
                cx, cy = moved(ex-rx*.3, ey+ry*.25, r, top=0)
                feat.append(P(f"M{f(ex-rx)} {f(ey)} A{f(rx)} {f(ry)} 0 0 0 {f(ex+rx)} {f(ey)}Z", fill="#2A1E18", stroke="none", sw=0)
                    + E("ellipse", cx=f(ix), cy=f(iy), rx=f(rx*.72), ry=f(ry*.4), fill=p["iris"])
                    + E("circle", cx=f(cx), cy=f(cy), r=f(r), fill="#fff")
                    + P(f"M{f(ex-rx*1.35)} {f(ey+.5)} Q{f(ex)} {f(ey-ry*.3)} {f(ex+rx*1.35)} {f(ey)}", stroke=lc, sw=2.8))
            case "wide":
                feat.append(E("ellipse", cx=f(ex), cy=f(ey), rx=f(rx*1.05), ry=f(ry), fill="#fff", stroke=lc, stroke_width=1.6)
                    + E("circle", cx=f(ex+gx*rx*.5), cy=f(ey+1+gy*ry*.45), r=f(max(1.2, 2*q)), fill=lc))
            case "stare":   # wide open and showing its colour: the white, an iris whole inside it, the pupil, a point of light
                ix, iy = ex + gx*rx*.34, ey + .5 + gy*ry*.3
                feat.append(E("ellipse", cx=f(ex), cy=f(ey), rx=f(rx*1.05), ry=f(ry), fill="#fff", stroke=lc, stroke_width=1.6)
                    + E("ellipse", cx=f(ix), cy=f(iy), rx=f(rx*.64), ry=f(ry*.56), fill=p["iris"], stroke=lc, stroke_width=.7)
                    + E("ellipse", cx=f(ix), cy=f(iy), rx=f(rx*.28), ry=f(ry*.25), fill="#2A1E18")
                    + E("circle", cx=f(ix - rx*.22), cy=f(iy - ry*.2), r=f(max(.6, .9*q)), fill="#fff"))
            case "happy":
                feat.append(P(f"M{f(ex-rx*1.2)} {f(ey+3)} Q{f(ex)} {f(ey-7)} {f(ex+rx*1.2)} {f(ey+3)}", stroke=lc, sw=2.4))
            case "closed":
                feat.append(P(f"M{f(ex-rx*1.2)} {f(ey)} Q{f(ex)} {f(ey+5)} {f(ex+rx*1.2)} {f(ey)}", stroke=lc, sw=2.4))
            case "narrow":
                feat.append(E("ellipse", cx=f(ex), cy=f(ey+1), rx=f(rx), ry=f(ry*.4), fill="#2A1E18")
                    + P(f"M{f(ex-rx*1.4)} {f(ey-2)} L{f(ex+rx*1.4)} {f(ey-3)}", stroke=lc, sw=2.8))
            case "glint":   # narrowed under a lid that slopes down to the nose, a hard point of light on the iris
                out_x, in_x = ex + k*rx*1.4, ex - k*rx*1.4
                r = max(.9, 1.7*q)
                gxx, gyy = ex - k*rx*.15 + gx*rx*.2, ey - ry*.02
                star = " ".join(f"Q{f(gxx)} {f(gyy)} {f(gxx+r*sn(a))} {f(gyy-r*cs(a))}" for a in (90, 180, 270, 0))
                feat.append(E("ellipse", cx=f(ex), cy=f(ey+1), rx=f(rx), ry=f(ry*.42), fill="#2A1E18")
                    + E("ellipse", cx=f(ex+gx*rx*.15), cy=f(ey+1.2), rx=f(rx*.55), ry=f(ry*.3), fill=p["iris"])
                    + P(f"M{f(gxx)} {f(gyy-r)} {star}Z", fill="#fff", stroke="none", sw=0)
                    + P(f"M{f(out_x)} {f(ey-ry*.55)} L{f(in_x)} {f(ey-ry*.05)}", stroke=lc, sw=2.8))
        feat[eye_at:] = [fade("".join(feat[eye_at:]), keep(.55, .95))]
        if not fringe:
            feat.append(_brow(p, k, q, ex, pf=pf, H=H))
        cheek, cheek_at = nod(.45*R, .8, pf)[0], len(feat)
        if p["blush"] and p.get("line") != "ligne-claire":   # ligne claire: flat skin
            feat.append(fade(E("ellipse", cx=f(ex+sn(H)*2), cy=f(cheek), rx=f(4*q+1), ry=2, fill="#E88A7A", opacity=".5"), keep(.1, .4)))
        if p.get("freckles"):   # a scatter across each cheek, over the blush
            cx, tone = ex + sn(H)*2, mix(p["skin"], FRECKLE, .6)
            feat.append(fade("".join(E("circle", cx=f(cx + a*q), cy=f(cheek + b), r=.65, fill=tone)
                                     for a, b in ((-3.4, -1.6), (-.4, -2.6), (2.8, -1.4), (-1.9, .5), (1.2, .2), (4, .7), (-4.6, .1))), keep(.1, .4)))
        if "blush-lines" in marks_of(p) and p.get("line") != "ligne-claire":   # hatching across the cheek
            cx = ex+sn(H)*2
            feat.append(fade(P(" ".join(f"M{f(cx+i*2.6*q+1.3)} {f(cheek-2.2)} L{f(cx+i*2.6*q-1.3)} {f(cheek+2.2)}" for i in (-1, 0, 1)),
                               stroke=BLUSH_LINES, sw=1.1), keep(.1, .4)))
        if outline and not pf:   # `head` clips the whole of a nodding face
            feat[cheek_at:] = [_on_cheek("".join(feat[cheek_at:]), ex + sn(H)*2, cheek, q, H, outline)]
        if tear:
            feat.append(fade(tear, keep(.55, .95)))
        if p["glasses"] and not fringe:
            feat.append(_lens(p, q, ex, k, pf))
    if p["glasses"] and not fringe:
        feat.append(_frame(p, H, pf))
    # nose and mouth
    ny, kn = nod(.34*R, 1, pf)
    nx = R*1.0*sn(H)*kn
    if nose and abs(sn(H)) < .55: feat.append(fade(P(f"M{f(nx)} {f(ny)} l{f(1.5*(1 if sn(H)>=0 else -1))} 3", stroke=lc, sw=1.4), keep(.15, .45)))
    m = p["mouth"]
    mx, my, mw = _mouth_at(m, H, pf, outline)
    mouth_at = len(feat)
    match m:
        case "smile": feat.append(P(f"M{f(mx-mw)} {f(my-1)} Q{f(mx)} {f(my+3)} {f(mx+mw)} {f(my-1)}", stroke=lc, sw=1.7))
        case "open": feat.append(P(f"M{f(mx-mw)} {f(my-2)} Q{f(mx)} {f(my+8)} {f(mx+mw)} {f(my-2)}Z", fill="#7A2F2F", stroke=lc, sw=1.5))
        case "o": feat.append(E("ellipse", cx=f(mx), cy=f(my+1), rx=f(mw*.55), ry=3.6, fill="#7A2F2F", stroke=lc, stroke_width=1.4))
        case "flat": feat.append(P(f"M{f(mx-mw*.8)} {f(my)} L{f(mx+mw*.8)} {f(my)}", stroke=lc, sw=1.7))
        case "frown": feat.append(P(f"M{f(mx-mw)} {f(my+2)} Q{f(mx)} {f(my-3)} {f(mx+mw)} {f(my+2)}", stroke=lc, sw=1.7))
        case "grin":   # wide open, with a band of upper teeth
            w = mw*1.25
            edge = f"M{f(mx-w)} {f(my-2)} Q{f(mx)} {f(my+11)} {f(mx+w)} {f(my-2)}Z"
            feat.append(P(edge, fill="#7A2F2F", stroke=lc, sw=1.5)
                        + P(f"M{f(mx-w*.86)} {f(my-1.3)} Q{f(mx)} {f(my+4)} {f(mx+w*.86)} {f(my-1.3)}Z", fill="#fff", stroke="none", sw=0)
                        + P(edge, stroke=lc, sw=1.5))
        case "gritted":   # clenched teeth: a closed bar of teeth, the line where they meet, and their gaps
            w = mw*1.1
            n = min(5, int(w) - 1)   # gaps about 2 apart, fewer as the head turns and the bar narrows
            feat.append(E("rect", x=f(mx-w), y=f(my-3), width=f(2*w), height=6, rx=2, fill="#fff", stroke=lc, stroke_width=1.4)
                        + P(f"M{f(mx-w)} {f(my)} H{f(mx+w)}" + "".join(f" M{f(mx-w+j*2*w/(n+1))} {f(my-3)} V{f(my+3)}" for j in range(1, n+1)),
                            stroke=lc, sw=.9))
        case "wavy":   # flustered: a line that wobbles twice
            feat.append(P(f"M{f(mx-mw)} {f(my)} q{f(mw/4)} -2.4 {f(mw/2)} 0 t{f(mw/2)} 0 t{f(mw/2)} 0 t{f(mw/2)} 0", stroke=lc, sw=1.7))
        case "grawlix":   # swearing censored: a black band over the mouth with comics' symbols for curses on it
            w, h = mw*1.9, 7
            sym = ("M1.3 -2 v4 M2.7 -2 v4 M.6 -.8 h2.8 M.6 .8 h2.8"                              # a hash
                   " M6.8 .3 a.8 .8 0 1 0 -.8 .8 h.8 v-1.1 a1.7 1.7 0 1 0 .9 1.5"               # an at sign
                   " M10 -2.2 v2.8 M10 1.9 v.1"                                                 # a bang
                   " M12.6 0 h2.8 M13.2 -1.4 l1.6 2.8 M14.8 -1.4 l-1.6 2.8"                     # a star
                   " M19 -1.2 q-1 -.8 -2 0 t1 1.2 t1 1.2 q-1 .8 -2 0 M18 -2.4 v4.8")             # a dollar
            # drawn on a band 20 wide, squeezed to the band's width so a turned head keeps them on it
            feat.append(E("rect", x=f(mx-w), y=f(my-h/2), width=f(2*w), height=f(h), rx=1.6, fill=lc, stroke=lc, stroke_width=1)
                        + markup(t'<g transform="translate({f(mx-w)} {f(my)}) scale({2*w/20:.3f} 1)">{P(sym, stroke="#fff", sw=.8)}</g>'))
        case "leer":   # a thin, wide grin, its corners drawn up sharp, a sliver of teeth between the lips
            w = mw*1.55
            edge = f"M{f(mx-w)} {f(my-3)} Q{f(mx)} {f(my+5)} {f(mx+w)} {f(my-3)} Q{f(mx)} {f(my+2)} {f(mx-w)} {f(my-3)}Z"
            feat.append(P(edge, fill="#fff", stroke=lc, sw=1.5)
                        + P(f"M{f(mx-w*.8)} {f(my-.6)} Q{f(mx)} {f(my+3.6)} {f(mx+w*.8)} {f(my-.6)}", stroke=lc, sw=.8))
        case "smirk":   # one corner drawn up, on the side the head turns to, with a crease beside it
            s = -1 if sn(H) < -.1 else 1
            crease = P(f"M{f(mx+s*(mw+1.5))} {f(my-4.5)} q{f(s*1.2)} 1.6 {f(s*.4)} 3.4", stroke=lc, sw=1.1)
            feat.append(P(f"M{f(mx-s*mw)} {f(my+.5)} Q{f(mx+s*mw*.2)} {f(my+2)} {f(mx+s*mw)} {f(my-3)}", stroke=lc, sw=1.7)
                        + (crease if abs(sn(H)) < .5 else ""))   # turned away, the crease would leave the face
        case "pout":   # small and pushed out: a short pursed top lip over a rounded lower one
            w = mw*.5
            feat.append(P(f"M{f(mx-w)} {f(my+1)} Q{f(mx)} {f(my-2.5)} {f(mx+w)} {f(my+1)}", stroke=lc, sw=1.6)
                        + P(f"M{f(mx-w*.7)} {f(my+2.6)} Q{f(mx)} {f(my+5)} {f(mx+w*.7)} {f(my+2.6)}", stroke=lc, sw=1.6))
    feat[mouth_at:] = [fade("".join(feat[mouth_at:]), keep(.5, .95))]
    return "".join(feat)


def face_marks(p: Params, H: float, wide: float = 1, shock: bool = True, pf: float = 0) -> Markup:
    """The marks drawn over a head of radius R turned to H, after its hair: an anger vein at the temple nearer the
    reader, gloom lines hanging over the upper face, and shock lines round the head. `blush-lines` belong to the
    cheeks and are drawn by `face`. They fade early as `degrade` rises. `wide` narrows the vein and the gloom for
    a face on a narrower head (a squid's mantle); shock=False leaves the shock lines to the caller, for a head
    that isn't round. pf tips the face down (see `nod`)."""
    ms, lc = marks_of(p), p["lc"]
    o = 1 - ramp(p.get("degrade", 0), .05, .4)
    if not ms or o <= 0:
        return ""
    out: list[Markup] = []
    if "gloom" in ms:
        (top, kg) = nod(-.62*R, .8, pf)
        out.append(P(" ".join(f"M{f(_nodded_x(R*.92*wide*sn(H+i*16), H, .8*wide, kg))} {f(top)} "
                              f"V{f(nod((.02 + .1*(i % 2))*R, .8, pf)[0])}"
                              for i in range(-3, 4) if cs(H+i*16) > .15), stroke=GLOOM, sw=1.2, opacity=".7"))
    if "vein" in ms:   # four arcs bowed towards their centre, as an anger mark is drawn
        L = H - 40*(1 if sn(H) >= 0 else -1)
        (cy, kv), a, b = nod(-.42*R, .8, pf), 4.5, 1.4
        cx = _nodded_x(R*.8*wide*sn(L), H, .8*wide, kv)
        out.append(P(" ".join(f"M{f(cx+i*a)} {f(cy+j*b)} Q{f(cx+i*b)} {f(cy+j*b)} {f(cx+i*b)} {f(cy+j*a)}"
                              for i in (-1, 1) for j in (-1, 1)), stroke=VEIN, sw=1.6))
    if "shock" in ms and shock:   # short strokes radiating round the head, clear of spiky hair
        out.append("".join(P(f"M{f(1.6*R*cs(a))} {f(-1.6*R*sn(a))} L{f(1.95*R*cs(a))} {f(-1.95*R*sn(a))}", stroke=lc, sw=1.5)
                           for a in SHOCK))
    svg = "".join(out)
    return svg if o >= 1 else markup(t'<g opacity="{o:.2f}">{svg}</g>')


# how far in front of the head's centre its features sit, in radii: how far down they move as the head nods
PITCH_Z = .85
PITCH_MAX = 40


def pitched(p: Params, H: float) -> tuple[float, float]:
    """A head's `pitch` (degrees, positive looking down) split for a head turned to H: the part that tips the face
    down or, when negative, up, moving its features with it, whichever way the head is turned; and the part that
    turns the whole head in the picture plane, as a profile nods."""
    pt = p.get("pitch", 0)
    face, turn = pt*abs(cs(H)), pt*sn(H)*abs(sn(H))
    # a three-quarter head nods mostly by its face, a profile by turning; each part exactly 0 at a profile or face on
    return (face if abs(face) > 1e-9 else 0), (turn if abs(turn) > 1e-9 else 0)


def lat(y: float, pf: float) -> float:
    """Where a feature at height y on the front of the head lands when the face tips down by pf degrees."""
    return y if not pf else y*cs(pf) + PITCH_Z*R*sn(pf)


RH = R*1.07   # the hair cap's radius: the round of the head as drawn, hair included


def on_head(X: float, Y: float, Z: float, H: float, pf: float = 0) -> Point:
    """Where a point of the head lands as drawn: X to the figure's left of the middle line, Y down from the head's
    centre and Z out through the face, on a head turned to H and nodded by pf (see `nod`)."""
    if pf:   # nodding turns it about the head's left-right axis
        Y, Z = Y*cs(pf) + Z*sn(pf), Z*cs(pf) - Y*sn(pf)
    return (X*cs(H) + Z*sn(H), Y)


# the top edge of a beard down one side of the face, in head radii (X, Y, Z): down the sideburn, low under the
# cheek, and up to the moustache under the nose
BEARD_EDGE = ((.97, .12, .05), (.88, .44, .3), (.76, .68, .46), (.52, .7, .7), (.34, .54, .86), (.16, .49, .94), (0, .48, .96))


def beard_shapes(H: float, pf: float = 0) -> list[list[Point]]:
    """A beard's two halves on a head turned to H, each a polygon from its top edge down past the chin: the head's
    outline, which clips them, is their lower edge. The half turned away narrows to nothing."""
    out = []
    for s in (-1, 1):
        edge = [on_head(s*x*R, y*R, z*R, H, pf) for x, y, z in BEARD_EDGE]
        # then down the middle past the chin, and back up the jaw to the sideburn, from behind the jaw's corner
        out.append([*edge, on_head(0, 1.7*R, .5*R, H, pf), on_head(s*.8*R, 1.7*R, .3*R, H, pf), on_head(s*.9*R, .8*R, .24*R, H, pf)])
    return out


def crown_radius(p: Params) -> float:
    """The radius of the round of a head as drawn: its hair cap's, or a bald skull's."""
    return R if p["hairstyle"] == "bald" else RH


def bald_ears(H: float) -> list[tuple[float, float]]:
    """The ears of a bald head turned to H that stand out from behind its edge, each as (x, half-width): with no hair
    to hide them, they show from the front and the back, where `head` draws no ear on the side of the head."""
    return [(R*sn(L), 4) for L in (H - 90, H + 90) if -.25 < cs(L) <= .25]


def ear_height(pf: float = 0) -> float:
    """How far below the head's centre its ears are, on a head nodded by pf: lower as it looks down and higher as it
    looks up."""
    return .12*R*cs(pf) + .5*PITCH_Z*R*sn(pf)


def headphone_parts(H: float, pf: float = 0, crown: float = RH) -> tuple[list[Point], list[tuple[float, float, float, float]]]:
    """Headphones on a head turned to H: the points of the band, over the crown from ear to ear, and each cup in
    view as (x, y, half-width, half-height). A cup faces out from its ear, so it is a disc in profile and a sliver
    from the front; the one on the far side of a turned head is hidden. On a head nodded by pf they move with the
    ears. `crown` is the radius of what the band goes over: the hair cap's, or a bald skull's."""
    band = [((crown + 2.6)*cs(a)*cs(H), -(crown + 2.6)*sn(a)) for a in range(4, 177, 6)]
    ear = ear_height(pf)
    # a cup sits on its ear where the ear shows, and out beside the hair where it doesn't
    cups = [((crown + 1 - (crown + 1 - .98*R)*max(cs(L), 0))*sn(L), ear, 2.4 + 5.6*max(cs(L), 0), 7.6) for L in (H - 90, H + 90) if cs(L) > -.2]
    return band, cups


def headphones_drawn(p: Params, H: float, pf: float = 0) -> Markup:
    """The headphones `headphones` puts on a head turned to H: a thin band and its cups, in the key's colour."""
    col = p["headphones"] if isinstance(p["headphones"], str) else HEADPHONES
    band, cups = headphone_parts(H, pf, crown_radius(p))
    d = "M" + " L".join(f"{f(x)} {f(y)}" for x, y in band)
    return (P(d, stroke=p["lc"], sw=4.6) + P(d, stroke=col, sw=2.6)
            + "".join(E("ellipse", cx=f(x), cy=f(y), rx=f(rx), ry=f(ry), fill=col, stroke=p["lc"], stroke_width=1.6)
                      + (E("ellipse", cx=f(x), cy=f(y), rx=f(rx*.5), ry=f(ry*.55), fill=mix(col, "#FFFFFF", .2)) if rx > 5 else "")
                      for x, y, rx, ry in cups))


JAW_TICK = .06   # from behind, a jaw's corner that stands out past short hair by less than this, in head radii, looks like a stray tick: it is lifted by this much


def face_points(H: float, pf: float = 0, shape: str | None = None, chin: bool = True) -> list[Point]:
    """The points whose hull is the face of a head of radius R turned to H and nodded by pf (see `nod`): round
    the skull, the chin, the jaw's corners and, while the face shows, the nose. `shape` is the head's (`HEADS`). From
    behind, the chin is up at the jaw's line while the neck hides it, and at its full drop once it is clear of the
    neck, about 30 degrees round. From behind, at any turn, the jaw doesn't tip with `pf`: its corners would come out
    past the hair. `chin=False` leaves the chin out."""
    down, jaw, drop = HEADS[shape]
    behind = cs(H) <= -0.25
    clear = ramp(abs(sn(H)), 0, .5) if behind else 1
    if 0 < math.hypot(jaw, drop) - RH/R < JAW_TICK:
        drop -= JAW_TICK*(1 - clear)
    def proj(X: float, Y: float, Z: float) -> Point:
        return on_head(X, Y, Z, H, 0 if behind else pf)
    pts = [(R*cs(a), R*sn(a)) for a in range(0, 360, 8)]
    if chin:
        pts.append(proj(0, (drop + (down - drop)*clear)*R, .38*R))
    pts += [proj(-jaw*R, drop*R, .35*R), proj(jaw*R, drop*R, .35*R)]
    if not behind: pts.append(proj(0, .36*R, 1.1*R))
    return pts


def spikes(H: float, spike: float) -> list[tuple[Point, Point, Point]]:
    """Each spike of `spiky` hair on a head turned to H, its point `spike` of the cap's radius proud of the cap:
    (one root, the point, the other root)."""
    out = []
    for a in range(30, 160, 22):
        ang = a + 8*sn(H)
        bx, by = RH*cs(ang), -RH*sn(ang)
        out.append(((RH*cs(ang-10), -RH*sn(ang-10)), (bx*(1+spike), by*(1+spike)), (RH*cs(ang+10), -RH*sn(ang+10))))
    return out


QUIFF = .42   # how far a quiff's tip stands proud of the cap, in the cap's radii


def quiff(H: float, lift: float = QUIFF) -> tuple[Point, Point, Point, Point, Point]:
    """The tuft of `quiff` hair on a head turned to H, its tip `lift` of the cap's radius proud of the cap: the root
    towards the face, a control, the tip, a control, the root towards the crown. It stands over the forehead,
    swept up and back; on a head facing the reader it leans to the reader's right."""
    side = 1 if sn(H) >= 0 else -1
    mid = 90 - 40*sn(H)
    def at(a: float, r: float) -> Point:
        return (RH*r*cs(mid + side*a), -RH*r*sn(mid + side*a))
    return at(-14, 1), at(-20, 1 + 1.05*lift), at(9, 1 + lift), at(3, 1 + .3*lift), at(14, 1)


def hair_mass(style: str, H: float) -> tuple[tuple[Point, Point, Point], tuple[Point, Point, Point]]:
    """The two quadratic curves, (start, control, end) each, that outline a ponytail or long hair hanging from a
    head turned to H. A ponytail's second curve starts where its first ends; long hair's starts across from it."""
    if style == "pony":
        tx = -R*.95*sn(H)
        end = (tx - 10*sn(H), 2.1*R)
        return ((tx-6, -.3*R), (tx - 22*sn(H) - 4, .9*R), end), (end, (tx+10, R), (tx+6, -.3*R))
    bx = -.4*R*sn(H)
    return (((bx-1.05*R, -.2*R), (bx-1.25*R, 1.6*R), (bx-.85*R, 2.3*R)),
            ((bx+.85*R, 2.3*R), (bx+1.25*R, 1.6*R), (bx+1.05*R, -.2*R)))


WAVE = 2.4   # how far wavy hair's edge ripples to each side of its line


def wavy_mass(H: float) -> list[tuple[Point, Point, int, float]]:
    """The edge of long wavy hair hanging from a head turned to H, a little fuller than `long`: each stretch as
    (from, to, half-waves, how far they bulge), down one side, across the ends and up the other."""
    bx = -.4*R*sn(H)
    pts = [(bx - 1.08*R, -.25*R), (bx - 1.3*R, 1.1*R), (bx - 1.02*R, 2.45*R),
           (bx + 1.02*R, 2.45*R), (bx + 1.3*R, 1.1*R), (bx + 1.08*R, -.25*R)]
    return [(a, b, n, amp) for a, b, (n, amp) in zip(pts, pts[1:], ((3, WAVE), (3, WAVE), (5, WAVE*.7), (3, WAVE), (3, WAVE)))]


GREYING = (-82, 82, -62, 64, -98, 100, -40, 44, -120, 124, -16, 20, -150, 154, 2, 180)   # where hair greys, the temples first


def greyed(hair: str) -> str:
    """The lighter tone that streaks greying hair of this colour."""
    return mix(hair, GREY, .72)


def grey_streaks(p: Params, H: float, a0: float, face_vis: bool) -> str:
    """Path data for the grey streaks on the cap of a head turned to H: slivers down the hair from near the crown,
    more of them as `greying` rises, each stopping at the hairline (the cap is cut at a0 degrees above the
    middle), above the ear or, behind it, at the nape. Shapes to fill, not lines: a strip style's palette inks
    every stroke, and would lose them in dark hair."""
    lines = []
    for i, k in enumerate(GREYING[:round(p.get("greying", 0)*len(GREYING))]):
        L = H + k
        if cs(L) < .12: continue
        low = int(a0) + 6 if face_vis and abs(k) < 75 else 14 if abs(k) < 110 else -18   # the hairline, the ear, the nape
        las = [*range(66 - 7*(i % 3), low, -8), low]
        down = [(1.02*R*sn(L - 2.2)*cs(la), -1.02*R*sn(la)) for la in las[:-1]]
        up = [(1.02*R*sn(L + 2.2)*cs(la), -1.02*R*sn(la)) for la in las[-2::-1]]
        lines.append(poly([*down, (1.02*R*sn(L)*cs(low), -1.02*R*sn(low)), *up]))   # tapering to a point at its foot
    return " ".join(lines)


def mass_streaks(H: float, greying: float) -> str:
    """Path data for the grey streaks down long or wavy hair: up to four slivers from the ear to near the ends."""
    bx = -.4*R*sn(H)
    return " ".join(f"M{f(bx + u*1.02*R - .8)} {f(.1*R)} Q{f(bx + u*1.2*R - .8)} {f(1.1*R)} {f(bx + u*.95*R)} {f(2.1*R)} "
                    f"Q{f(bx + u*1.2*R + .8)} {f(1.1*R)} {f(bx + u*1.02*R + .8)} {f(.1*R)}Z"
                    for u in (-.95, .95, -.68, .68)[:round(greying*4)])


def head(p: Params) -> tuple[Markup, Markup]:
    H = p["hyaw"] if p["hyaw"] is not None else p["yaw"]
    pf, _ = pitched(p, H)
    clip = ""   # the head's outline, set below, that a nodding face's features are kept inside
    def inside(svg: Markup) -> Markup:   # a nodding face's eyes and brows, kept inside the head's outline
        return markup(t'<g clip-path="url(#{clip})">{svg}</g>') if clip and svg else svg
    lc, hr = p["lc"], p["hair"]
    out_back: list[Markup] = []
    out: list[Markup] = []
    worn = p.get("degrade", 0)   # not `d`: the hair masses below unpack their curves into a, b, c, d
    keep = lambda a, b: 1 - ramp(worn, a, b)   # how much of a feature is left: gone between degrade a and b
    def fade(svg: Markup, o: float) -> Markup:
        return "" if o <= 0 else svg if o >= 1 else markup(t'<g opacity="{o:.2f}">{svg}</g>')
    face_vis = cs(H) > -0.25
    bald, skull = p["hairstyle"] == "bald", ""   # and the outline of a bald head from behind, set below
    fringe = p["fringe"] and not bald
    ear_y = ear_height(pf)
    # face silhouette = hull(circle, chin, nose, jaw)
    pts = face_points(H, pf, p.get("head"))
    outline = poly(hull(pts))
    flush = .6*(1 - ramp(p.get("degrade", 0), .05, .4)) if "flush" in marks_of(p) else 0   # fading as marks do
    def ear(x: float, rx: float) -> Markup:   # toned as the face is, and gone once degraded
        tone = mix(mix(p["skin"], FLUSH, flush), INK, SHADOW*keep(.05, .4) if p.get("shadow") is True else 0)
        return fade(E("ellipse", cx=f(x), cy=f(ear_y), rx=f(rx), ry=6, fill=tone, stroke=lc, stroke_width=1.6), keep(.3, .7))
    def skin(shape: list[Point]) -> list[Markup]:   # the face, or a bald head from behind, with its flush and its shadow
        drawn = [P(poly(shape), fill=p["skin"], stroke=lc, sw=1.9)]
        if flush > 0:   # the whole face gone red, its outline kept
            drawn.append(P(poly(shape), fill=FLUSH, stroke="none", sw=0, opacity=f"{flush:.2f}"))
        if p.get("shadow") is True:   # ink from the crown to below the eyes, which glint through it
            drawn.append(fade(shadow(shape, nod(SHADOW_TO*R, .85, pf)[0]), keep(.05, .4)))
        return drawn
    if bald:   # under the face's outline, so half of each stands out from it
        out.extend(ear(x, rx) for x, rx in bald_ears(H))
    out.extend(skin(hull(pts)))
    dark = unlit(p)
    beard = p.get("beard") if face_vis else None
    if pf or beard:
        clip_id, clipped = head_clip(outline)
        out.append(clipped)
        if pf:   # moved up, the eyes and brows of a turned head would cross its edge, where the head narrows
            clip = clip_id
        if beard:   # over the skin and under the ears, the face and the head's own outline, drawn again over its edge
            col = p.get("beard_colour") or hr   # None unless given: `checked` refuses an empty one
            shapes = P(" ".join(poly(s) for s in beard_shapes(H, pf)), fill=col, stroke="none", sw=0)   # one shape: where the halves overlap, stubble is no darker
            hairs = markup(t'<g clip-path="url(#{clip_id})">{shapes}</g>') + P(outline, stroke=lc, sw=1.9)
            out.append(fade(hairs, keep(.1, .5)*(STUBBLE if beard == "stubble" else 1)))
    if not face_vis:   # from behind, the jaw is beyond the neck: it goes with what is drawn behind the body
        out_back, out = out, []
        if bald:
            back = hull(face_points(H, pf, p.get("head"), chin=False))   # one line round skull and jaw, the chin beyond the neck
            skull = poly(back)
            out.extend(skin(back))
    # side / back hair crescents bounded by meridians H-75 / H+75
    for L, side in ((H-75, -1), (H+75, 1)):
        if cs(L) <= 0 or bald: continue
        mer = [(R*sn(L)*cs(lat), -R*sn(lat)) for lat in range(-30, 91, 6)]
        arc = [(side*RH*cs(lat), -RH*sn(lat)) for lat in range(90, -31, -6)]
        out.append(P(poly(mer + arc), fill=hr, stroke=lc, sw=1.8))
    # ears
    for L in (H-90, H+90):
        if cs(L) > .25 and (face_vis or bald):   # from behind, hair covers them
            out.append(ear(R*.95*sn(L), 2 + 4*cs(L)))
    if face_vis:
        out.append(inside(face(p, H, fringe=fringe, pf=pf, outline=hull(pts))))
    if not bald:
        # top cap + bangs
        cut = lat(-.34*R, pf)   # the hairline: more of the crown shows as the head nods
        a0 = math.degrees(math.asin(-cut/RH))
        steps = max(2, math.ceil((180 - 2*a0)/6))   # from hairline to hairline exactly, so its lower edge is level
        cap = [(RH*cs(a), -RH*sn(a)) for a in (a0 + (180 - 2*a0)*i/steps for i in range(steps + 1))]
        locks = [poly(cap)]   # the cap and each bang: drawn one by one, or as one inked shape (`ligne-claire`)
        tipY = lat(-.02*R if fringe else -.2*R, pf)
        ks = (-62, -40, -18, 4, 26, 48, 66) if fringe else (-58, -30, -6, 22, 50)
        bangs = keep(.1, .5)   # degraded bangs shorten into the cap
        tipY = cut - 2 + (tipY - cut + 2)*bangs
        for k in ks:
            L = H + k
            if cs(L) < .05 or bangs <= 0: continue
            x1, x2, xt = RH*sn(L-12)*.97, RH*sn(L+12)*.97, R*.96*sn(L+4)
            if pf:   # a raised hairline leaves a narrower cap: keep each bang's root on it
                half = math.sqrt(max(RH*RH - (cut - 2)**2, 0))
                x1, x2, xt = (min(max(v, -half), half) for v in (x1, x2, xt))
            locks.append(f"M{f(x1)} {f(cut-2)} L{f(xt)} {f(tipY + (abs(k)/70)*6*bangs)} L{f(x2)} {f(cut-2)}Z")
        if face_vis:
            # a closed shape: ink round the cap and bangs together, the fill over its inner half, kept inside the head
            # so the crown has the one line of the cap's outline below. Under `ligne-claire`, `clear` sets this width
            # again; a portrait, which it doesn't pass over, takes it from here
            inked = CLAIRE if p.get("line") == "ligne-claire" else FRINGE
            whole = " ".join(locks)
            # the side hair below the cap is left out of what the fringe may draw on: there its edge and a lock's are
            # hair on hair, and take no line
            low = cut - inked - 1   # clear of the ink on the cap's edge. Only the ink is cut away: the fill, drawn whole,
            # covers the seam
            sides = ""
            for L, side in ((H-75, -1), (H+75, 1)):
                if cs(L) <= 0 or abs(low) >= R: continue
                top_m, top_a = math.degrees(math.asin(-low/R)), math.degrees(math.asin(-low/RH))
                mer = [(R*sn(L)*cs(a), -R*sn(a)) for a in (-30 + (top_m + 30)*i/8 for i in range(9))]   # straight but for its foreshortening
                arc = [(side*RH*cs(a), -RH*sn(a)) for a in (top_a - (top_a + 30)*i/40 for i in range(41))]   # fine steps: a coarse arc leaves a sliver of ink at the head's edge
                sides += " " + poly(mer + arc)
            kept = f"M{f(RH)} 0 A{f(RH)} {f(RH)} 0 1 0 {f(-RH)} 0 A{f(RH)} {f(RH)} 0 1 0 {f(RH)} 0Z{sides}"
            fid = "fr" + hashlib.md5((whole + kept).encode(), usedforsecurity=False).hexdigest()[:10]
            ink = fade(P(whole, fill=hr, stroke=lc, sw=1 + 2*inked, clip_path=f"url(#{fid}i)"), keep(.2, .5))
            out.append(markup(t'<clipPath id="{fid}"><circle cx="0" cy="0" r="{f(RH)}"></circle></clipPath>')
                       + markup(t'<clipPath id="{fid}i"><path d="{kept}" clip-rule="evenodd"></path></clipPath>')
                       + markup(t'<g clip-path="url(#{fid})">{ink}{P(whole, fill=hr, stroke=hr, sw=1)}</g>'))
        if face_vis and fringe:   # a fringe falls over the brows and the glasses' rims: draw them over it
            out.append(inside(over_fringe(p, H, pf)))
        arcs: list[tuple[float, float]] = [(20, 80), (60, 120)]   # the cap's outline; a raised hairline shortens it to the cap that is left
        if face_vis:   # the closed fringe's ink is kept inside the head: the cap's whole edge is this line
            arcs = [(a0, 180 - a0)]
        if pf:
            arcs = [(max(a, a0), min(b, 180 - a0)) for a, b in arcs if min(b, 180 - a0) > max(a, a0)]
        out.append(fade(P(" ".join(f"M{f(RH*cs(a))} {f(-RH*sn(a))} A{f(RH)} {f(RH)} 0 {int(b - a > 180)} 0 {f(RH*cs(b))} {f(-RH*sn(b))}" for a, b in arcs), stroke=lc, sw=1.9), keep(.2, .5)))
        spike = .38*keep(0, .45)   # degraded spikes shrink back into the head
        if p["hairstyle"] == "spiky" and spike > .02:
            for (x1, y1), (bx, by), (x2, y2) in spikes(H, spike):
                out.append(P(f"M{f(x1)} {f(y1)} L{f(bx)} {f(by)} L{f(x2)} {f(y2)}Z", fill=hr, stroke=lc, sw=1.6))
        if p["hairstyle"] == "quiff" and spike > .02:   # it shrinks back into the head as spikes do
            (ax, ay), (bx, by), (tx, ty), (cx, cy), (dx, dy) = quiff(H, QUIFF*spike/.38)
            tuft = f"M{f(ax)} {f(ay)} Q{f(bx)} {f(by)} {f(tx)} {f(ty)} Q{f(cx)} {f(cy)} {f(dx)} {f(dy)}"
            out.append(P(tuft + "Z", fill=hr, stroke="none", sw=0))   # its foot covers the cap's outline, so the hair is one shape
            out.append(P(tuft, stroke=lc, sw=1.6))
        if not face_vis:
            out.append(E("circle", cx=0, cy=0, r=f(RH), fill=hr, stroke=lc, stroke_width=1.9))
        grey, greying = greyed(hr), p.get("greying", 0)
        def streaked(d: str) -> Markup:   # grey slivers through the hair, lost as the outlines are
            return fade(P(d, fill=grey, stroke="none", sw=0), keep(.2, .5)) if d else ""
        out.append(streaked(grey_streaks(p, H, a0, face_vis)))
    if dark:   # flat ink over the side of the head away from the light, hair and all; the eyes show in the black
        h = hatching(p, p["head_size"])   # hatched: strokes there, and the ink, if any, over the deep part alone
        deep = (1 if dark[0] > 0 else -1)*HATCH_DEEP*2*RH if h else 0
        shade_d = poly(halved([(-2*R + deep, -2*R), (2*R + deep, -2*R), (2*R + deep, 2*R), (-2*R + deep, 2*R)], (deep, 0), dark))
        jaw = markup(t'<path d="{outline}"></path>')
        round_ = markup(t'<path d="{skull}"></path>') if skull else markup(t'<circle cx="0" cy="0" r="{f(RH)}"></circle>')
        ears = ""
        if bald and keep(.3, .7) > 0:   # its ears stand out from the head, so they are shaded with it until they fade
            ears = "".join(E("ellipse", cx=f(x), cy=f(ear_y), rx=f(rx), ry=6) for x, rx in
                           [*bald_ears(H), *((R*.95*sn(L), 2 + 4*cs(L)) for L in (H - 90, H + 90) if cs(L) > .25)])
        if bald:
            jaw, round_ = jaw + ears, (round_ + ears if skull else "")   # with its face in view, the outline is the whole head
        kind = f"bald{ears}" if bald else ""   # in each clip's id, since the ears are in the clip
        def shaded(shapes: Markup, key: str) -> tuple[Markup, str]:   # the shading inside `shapes`, and its clip's id
            hid = "sh" + hashlib.md5((outline + shade_d + key).encode(), usedforsecurity=False).hexdigest()[:10]
            ink = P(shade_d, fill=INK, stroke="none", sw=0) if not h or h.solid else ""
            strokes = hatched((-RH, -RH, RH, 1.5*R), dark, 0, h, "head") if h else ""
            return (markup(t'<clipPath id="{hid}">{shapes}</clipPath>')
                    + "".join(markup(t'<g clip-path="url(#{hid})">{part}</g>') for part in (strokes, ink) if part)), hid
        if not face_vis:   # the jaw is shaded where it is drawn, behind the neck
            out_back.append(shaded(jaw, "jaw" + kind)[0])
        black, hid = shaded(jaw + round_ if face_vis else round_, ("" if face_vis else "back") + kind)
        if face_vis and (not h or h.solid):
            eyes = face(dict(p, mouth="none", blush=False, freckles=False, marks=None), H, nose=False, fringe=fringe, pf=pf)
            black += (markup(t'<clipPath id="{hid}e"><path d="{shade_d}"></path></clipPath>')
                      + markup(t'<g clip-path="url(#{hid})"><g clip-path="url(#{hid}e)">{eyes}</g></g>'))
        out.append(black)
    # pony / long hair behind or in front
    match p["hairstyle"]:
        case "pony":
            tx = -R*.95*sn(H)
            (a, b, c), (_, d, e) = hair_mass("pony", H)
            tail = P(f"M{f(a[0])} {f(a[1])} Q{f(b[0])} {f(b[1])} {f(c[0])} {f(c[1])} Q{f(d[0])} {f(d[1])} {f(e[0])} {f(e[1])}Z", fill=hr, stroke=lc, sw=1.8)
            (out_back if cs(H) > -.2 else out).append(tail)
            # the tie sits on the back of the head: in view from near profile round to the back, hidden behind the
            # head and the side hair when the figure faces the reader (it would otherwise land on the forehead)
            tie = E("circle", cx=f(tx), cy=f(-.3*R), r=3, fill="#E0453A", stroke=lc, stroke_width=1.2)
            (out if cs(H) < .2 else out_back).append(tie)
        case "long":
            (a, b, c), (d, e, g) = hair_mass("long", H)
            mass = P(f"M{f(a[0])} {f(a[1])} Q{f(b[0])} {f(b[1])} {f(c[0])} {f(c[1])} L{f(d[0])} {f(d[1])} Q{f(e[0])} {f(e[1])} {f(g[0])} {f(g[1])}Z", fill=hr, stroke=lc, sw=1.8)
            (out_back if cs(H) > -.2 else out).append(mass)
            (out_back if cs(H) > -.2 else out).append(streaked(mass_streaks(H, greying)))
        case "wavy":
            edge = wavy_mass(H)
            mass = P(f"M{f(edge[0][0][0])} {f(edge[0][0][1])} " + " ".join(wave(*stretch) for stretch in edge) + "Z", fill=hr, stroke=lc, sw=1.8)
            (out_back if cs(H) > -.2 else out).append(mass)
            (out_back if cs(H) > -.2 else out).append(streaked(mass_streaks(H, greying)))
    if p.get("headphones"):   # over the hair, whichever way the head faces
        out.append(headphones_drawn(p, H, pf))
    if face_vis:
        out.append(face_marks(p, H, pf=pf))
    if p["sweat"]:
        sx = R*1.05*(-1 if sn(H) > 0 else 1)
        out.append(P(f"M{f(sx)} {f(-R*.5)} q5 9 0 13 q-5 -4 0 -13Z", fill="#BFE0F2", stroke=lc, sw=1.4))
    if (t := thinking_checked(p.get("thinking"))) is not None:   # round the head, behind it and over it
        behind, over = ring(t, R, H, pf if cs(H) >= 0 else -pf)   # its near side, which past profile goes up as the face goes down
        out_back.insert(0, behind)
        out.append(over)
    if es := emit_checked(p.get("emit")):   # round the head: a glow behind it, hearts and clouds over it
        behind, over = emanations(es, R, R, H)
        out_back.insert(0, fade(behind, keep(.05, .4)))
        out.append(fade(over, keep(.05, .4)))
    return "".join(out_back), "".join(out)

def unlit(p: Params) -> Point | None:
    """The way a shadow falls across a figure on the page, away from its light, or None without one: under
    `shadow: solid`, and under `line: hatched`, which draws its shadow in strokes. With no `light`, the light is
    on the side the head faces, so the face is the lit part."""
    if p.get("shadow") != "solid" and p.get("line") != "hatched":
        return None
    H = p["hyaw"] if p.get("hyaw") is not None else p["yaw"]
    lx, ly = LIGHTS[p.get("light") or ("right" if sn(H) > 0 else "left")]
    return (-lx, -ly)


def enlargement(p: Params) -> float:
    """How many times its own size a figure is drawn, if larger: its `s` above 1, else 1. A large figure's ink is
    drawn this much finer, so that it is as wide on the page as at `s` 1; a small one's shrinks with it, since ink
    at its full width would clog it. An `s` that is no finite number is left for the drawing, and counts as 1."""
    s = p.get("s", 1)
    ok = isinstance(s, (int, float)) and not isinstance(s, bool) and 1 < s <= sys.float_info.max
    return s if ok else 1


HATCH_GAP, HATCH_W, HATCH_RAG, HATCH_DEEP = 3.2, .9, 5, .25
HATCH_MOST = 8   # the largest `s` hatching is drawn closer for: past it a panel holds only a piece of the figure, and its strokes number as `s`
SQUARE = ((-200, -200), (200, -200), (200, 200), (-200, 200))   # wider than any figure: a half-plane, once `halved`


@dataclass(frozen=True)
class Hatch:
    """How `line: hatched` shades a figure: the line's colour, the seed its strokes come from, and whether
    `shadow: solid` lays flat ink over the deep part of the shadow, leaving the hatching as its edge. `k` is how
    many times its own size the figure is drawn (`enlargement`): its strokes are that much closer and less ragged,
    so on the page they lie as they do at its own size."""
    lc: str
    seed: int
    solid: bool
    k: float = 1


def hatching(p: Params, size: float = 1) -> Hatch | None:
    """A hatched figure's hatching, or None for any other line; for a part drawn `size` times over, as a head is by
    `head_size`, spaced so that it lies on the page as the body's does."""
    return Hatch(p["lc"], p["seed"], p.get("shadow") == "solid", min(enlargement(p), HATCH_MOST)*size) if p.get("line") == "hatched" else None


def hatch_d(box: Box, dark: Point, at_x: float, rnd: random.Random, cross: bool = False, gap: float = HATCH_GAP,
            k: float = 1) -> str:
    """Path data for hatching over `box` (x0, y0, x1, y1) on the side of x = `at_x` away from the light: strokes
    at 45 degrees about `gap` apart, each ending at its own length near that line, as a pen's do. `cross`
    is the set that crosses them. `k` times closer and finer, for a figure drawn `k` times its size. Empty when
    the box has no such side."""
    x0, y0, x1, y1 = box
    out, step, s = [], gap/k*math.sqrt(2), (1 if cross else -1)   # each stroke lies on y = s*x + c
    rag, places = HATCH_RAG/k, 0 if k == 1 else 1   # whole units: a ragged stroke needs no finer, and a figure has hundreds; drawn large, tenths
    if not all(math.isfinite(v) for v in (*box, gap)) or gap <= 0:   # no stroke would end the loop below
        return ""
    corners = [y0 - s*x0, y0 - s*x1, y1 - s*x0, y1 - s*x1]
    c, hi = min(corners) + rnd.uniform(0, step), max(corners)
    while c < hi:
        xa, xb = sorted(((y0 - c)/s, (y1 - c)/s))
        xa, xb = max(x0, xa), min(x1, xb)
        edge = at_x + rnd.uniform(-rag, rag)
        if dark[0] > 0: xa = max(xa, edge)
        else: xb = min(xb, edge)
        if xb - xa > 1.5/k:
            ax, ay, bx, by = (f"{settled(v):.{places}f}" for v in (xa, s*xa + c, xb, s*xb + c))
            out.append(f"M{ax} {ay} L{bx} {by}")
        c += step*rnd.uniform(.85, 1.15)
    return " ".join(out)


def hatched(box: Box, dark: Point, at_x: float, h: Hatch, key: str, cross: bool = True, gap: float = HATCH_GAP) -> Markup:
    """The hatching of one part's shadow, to be clipped or masked to the part: strokes over `box` past x = `at_x`,
    and a set crossing them over the deep part, a quarter of the box's width further from the light. Under
    `shadow: solid` flat ink takes the deep part, so the crossing set is left out; so it is without `cross` (a
    limb, hatched from edge to edge, keeps one set). `key` names the part, so each part's strokes are its own
    and the same on every render."""
    rnd = random.Random(f"{h.seed}|{key}")
    deep = at_x + (1 if dark[0] > 0 else -1)*HATCH_DEEP*(box[2] - box[0])
    d = hatch_d(box, dark, at_x, rnd, gap=gap, k=h.k)
    if cross and not h.solid:
        d = f"{d} {hatch_d(box, dark, deep, rnd, cross=True, gap=gap, k=h.k)}".strip()
    return P(d, stroke=h.lc, sw=HATCH_W) if d else ""


def stroked(pts: Sequence[Point], w: float, outer: float, col: str, lc: str, dark: Point | None = None,
            hatch: Hatch | None = None, join: Markup = "", over: Markup = "") -> Markup:
    """A line through `pts` drawn as a limb is: an outline `outer` wide with its colour, `w` wide, over it. With
    `dark`, the way a shadow falls, the line is ink and each stretch keeps its colour along the edge towards the
    light: half its width where the light meets it square on, all of it where the light runs along it. With
    `hatch` and no solid shadow, the ink is hatching, masked to the line. `join` lies over its outline and
    under its shadow, and `over` on top of both."""
    d = "M" + " L".join(f"{f(x)} {f(y)}" for x, y in pts)
    if dark is None:
        return P(d, stroke=lc, sw=outer) + P(d, stroke=col, sw=w) + join + over
    if hatch is None or hatch.solid:
        s = P(d, stroke=lc, sw=outer) + P(d, stroke=INK, sw=w) + join
    else:   # a mask, since a clip can't follow a stroke; `white` by name, so no palette recolours it
        xs, ys = [x for x, _ in pts], [y for _, y in pts]
        box = (min(xs) - w, min(ys) - w, max(xs) + w, max(ys) + w)
        mid = "hm" + hashlib.md5(f"{d}{w}".encode(), usedforsecurity=False).hexdigest()[:10]
        lines = hatched(box, dark, -1e6 if dark[0] > 0 else 1e6, hatch, d, cross=False)
        s = (P(d, stroke=lc, sw=outer) + P(d, stroke=col, sw=w) + join
             + markup(t'<mask id="{mid}" maskUnits="userSpaceOnUse" x="{f(box[0])}" y="{f(box[1])}" width="{f(box[2] - box[0])}" height="{f(box[3] - box[1])}">{P(d, stroke="white", sw=w)}</mask>')
             + markup(t'<g mask="url(#{mid})">{lines}</g>'))
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        n = math.hypot(bx - ax, by - ay) or 1
        nx, ny = (by - ay)/n, -(bx - ax)/n               # across the stretch
        across = -(dark[0]*nx + dark[1]*ny)              # how squarely the light meets it, signed towards the light
        shift = across*w*(1 - LIT)/2                     # the lit band's centre line, moved towards the light
        s += P(f"M{f(ax + nx*shift)} {f(ay + ny*shift)} L{f(bx + nx*shift)} {f(by + ny*shift)}", stroke=col,
               sw=round(settled(w*(1 - (1 - LIT)*abs(across))), 2))
    return s + over


def jointed(a: Point, A1: float, A2: float, L1: float, L2: float) -> tuple[Point, Point]:
    """Where the joint and the end of a two-bone limb from `a` are."""
    x1, y1 = a[0] + L1*sn(A1), a[1] + L1*cs(A1)
    return (x1, y1), (x1 + L2*sn(A1+A2), y1 + L2*cs(A1+A2))


def limb(a: Point, A1: float, A2: float, L1: float, L2: float, w: float, col: str, lc: str,
         dark: Point | None = None, hatch: Hatch | None = None) -> tuple[Markup, Point]:
    """A two-bone limb from `a`, an outline with a fill over it, and where it ends: the hand or the foot. `dark`
    is the way a shadow falls across it, and `hatch` draws that shadow in strokes (`stroked`)."""
    joint, end = jointed(a, A1, A2, L1, L2)
    return stroked([a, joint, end], w, w+3.6, col, lc, dark, hatch), end


def inked(d: str, dark: Point, at: Point, box: Box | None = None, hatch: Hatch | None = None) -> Markup:
    """Flat ink over the part of a closed path `d` that lies away from the light, past the line through `at`.
    With `hatch`, that part is hatched over `box`, which holds the path, and flat ink covers only its deep part,
    and only under `shadow: solid`."""
    line = [(settled(x), settled(y)) for x, y in (dark, at)]
    cid = "sd" + hashlib.md5(f"{d}{line[0]}{line[1]}".encode(), usedforsecurity=False).hexdigest()[:10]
    clip = markup(t'<clipPath id="{cid}"><path d="{d}"></path></clipPath>')
    ink = lambda x: P(poly(halved([(x + a, at[1] + b) for a, b in SQUARE], (x, at[1]), dark)), fill=INK, stroke="none", sw=0)
    if hatch is None or box is None:
        return clip + markup(t'<g clip-path="url(#{cid})">{ink(at[0])}</g>')
    deep = at[0] + (1 if dark[0] > 0 else -1)*HATCH_DEEP*(box[2] - box[0])
    return clip + markup(t'<g clip-path="url(#{cid})">{hatched(box, dark, at[0], hatch, d)}{ink(deep) if hatch.solid else ""}</g>')


def boxed(pts: Sequence[Point]) -> Box:
    """The box round some points."""
    xs, ys = [x for x, _ in pts], [y for _, y in pts]
    return (min(xs), min(ys), max(xs), max(ys))

# A leg posed in the body (`legA: {forward: 90, knee: 90}`): each key's range in degrees, all defaulting to 0
LEG_KEYS: frozendict[str, tuple[float, float]] = frozendict(forward=(-45, 140), knee=(0, 160), out=(-20, 80), turn=(-45, 90))
LEG_SEG = 46     # thigh and shin length
KNEE_SHOWS = .4  # how far a thigh must be foreshortened before its knee is drawn round over the shin
SHOE_TURNS = .7  # how much of a foot must show on the page before its shoe turns to point along it
LAP_OUT = 20     # how far out both thighs swing, folded back, before the lap between them is filled
SITS = 45        # how far forward a posed thigh comes before the figure sits on its seat
SEAT_UNDER = 8   # how far below the hips a sitter's seat rests: the thigh's underside, outline included
SAT = 3          # how far a sitter's seat stands out at the back with no `seat` of its own, in profile
ELEV = 30        # degrees we look down on a posed leg from, so a thigh coming towards the reader shows as a lap

type Vec = tuple[float, float, float]


def leg_checked(key: str, v: object) -> object:
    """A leg as given, refused unless it is a list of two numbers (screen angles) or a mapping of `LEG_KEYS`."""
    if isinstance(v, Mapping):
        refuse_unknown(key, v, LEG_KEYS)
        for k, (lo, hi) in LEG_KEYS.items():
            x = v.get(k)
            if x is not None and (isinstance(x, bool) or not isinstance(x, (int, float)) or not lo <= x <= hi):   # refuses nan and inf too
                raise ValueError(f"{key}: {k} must be a number of degrees from {lo:g} to {hi:g}, not {x!r}")
        return v
    if (not isinstance(v, Sequence) or len(v) != 2
            or any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in v)):
        raise ValueError(f"{key} must be [upper, bend] in screen degrees or a mapping of {', '.join(LEG_KEYS)}, not {v!r}")
    return v


def leg_vectors(leg: Mapping[str, float | None], side: int) -> tuple[Vec, Vec, Vec]:
    """A posed leg's thigh, shin and foot as unit vectors in the body: x to the reader's right at yaw 0, y down,
    z the way the figure faces. `side` is the leg's side in x (-1 for leg A, 1 for B), which `out` swings it
    towards and `turn` turns its knee towards, so a turned, bent leg brings its shin across the front."""
    g = lambda k: math.radians(leg.get(k) or 0)
    fw, kn, u, t = g("forward"), g("knee"), g("out"), side*g("turn")
    def place(v: Vec) -> Vec:
        x, y, z = v
        x, z = x*math.cos(t) + z*math.sin(t), -x*math.sin(t) + z*math.cos(t)    # turned about the thigh
        x, y = x*math.cos(u) + y*side*math.sin(u), -x*side*math.sin(u) + y*math.cos(u)   # swung out
        return x, y*math.cos(fw) - z*math.sin(fw), y*math.sin(fw) + z*math.cos(fw)     # swung forward
    return (place((0, 1, 0)), place((0, math.cos(kn), -math.sin(kn))), place((0, math.sin(kn), math.cos(kn))))


def projected(v: Vec, yaw: float) -> tuple[float, float, float]:
    """A body vector as (screen x, screen y, depth towards the reader) for a figure at `yaw`, seen from ELEV
    above: nearer is lower on the page."""
    x, y, z = v
    depth = z*cs(yaw) - x*sn(yaw)
    return x*cs(yaw) + z*sn(yaw), y + depth*sn(ELEV), depth


def posed_leg(root: Point, root_depth: float, leg: Mapping[str, float | None], side: int, yaw: float) -> tuple[Point, Point, float, Point]:
    """Where a posed leg's knee and foot fall on the page from its hip `root`, how near the knee is (the hip's
    depth plus the thigh's), and the way the foot points on the page."""
    th, sh, ft = (projected(v, yaw) for v in leg_vectors(leg, side))
    knee = (root[0] + LEG_SEG*th[0], root[1] + LEG_SEG*th[1])
    return knee, (knee[0] + LEG_SEG*sh[0], knee[1] + LEG_SEG*sh[1]), root_depth + LEG_SEG*th[2], (ft[0], ft[1])


def solid_dark(p: Params) -> Point | None:
    """The way a figure's flat black shadow falls, or None without one."""
    return unlit(p) if p.get("shadow") == "solid" else None


def trouser_stripes(p: Params, pts: Sequence[Point], w: float) -> Markup:
    """A striped suit's stripes along a trouser leg, when its trousers are of the suit's own cloth."""
    if p["coat"] != "suit" or str(p["bottom"]).lower() != coat_colour(p).lower():
        return ""
    return suit.limb_stripes(pts, w, p["coat_stripe"], solid_dark(p))


def posed_leg_drawn(p: Params, root: Point, root_depth: float, leg: Mapping[str, float | None], side: int, w: float,
                    lc: str) -> tuple[float, Markup, Point]:
    """A posed leg drawn from its hip `root` (thigh, shin and shoe), how near its knee is, and where. With a
    skirt the thigh is the skirt's lap, in its colour, and the shin is bare."""
    knee, ft, depth, (fx, fy) = posed_leg(root, root_depth, leg, side, p["yaw"])
    fore = 1 - math.hypot(knee[0] - root[0], knee[1] - root[1])/LEG_SEG   # how far the thigh is foreshortened
    dark, hatch = unlit(p), hatching(p)
    if p["skirt"]:
        drawn = stroked([knee, ft], *bare_leg(p), p["skin"], lc, dark, hatch) + stroked([root, knee], w, w + 3.6, p["bottom"], lc, dark, hatch)
    elif fore > KNEE_SHOWS:   # coming at the reader: the thigh widens to a round knee over the shin
        rk = (w/2 + 1.8)*(1 + .3*fore)
        ring = lambda c, r: [(c[0] + r*math.cos(a*math.pi/12), c[1] + r*math.sin(a*math.pi/12)) for a in range(24)]
        round_knee = hull(ring(root, w/2 + 1.8) + ring(knee, rk))
        drawn = (stroked([knee, ft], w, w + 3.6, p["bottom"], lc, dark, hatch, over=trouser_stripes(p, [knee, ft], w))
                 + P(poly(round_knee), fill=p["bottom"], stroke=lc, sw=1.8))
        if dark:
            mid = ((root[0] + knee[0])/2, (root[1] + knee[1])/2)
            drawn += ((inked(poly(round_knee), dark, mid, boxed(round_knee), hatch) if hatch else
                       P(poly(halved(round_knee, mid, dark)), fill=INK, stroke="none", sw=0)) + P(poly(round_knee), stroke=lc, sw=1.8))
    else:
        drawn = stroked([root, knee, ft], w, w + 3.6, p["bottom"], lc, dark, hatch, over=trouser_stripes(p, [root, knee, ft], w))
    if (n := math.hypot(fx, fy)) > SHOE_TURNS and abs(fy) > abs(fx):   # toes up or down the page: the shoe turns
        cx, cy = ft[0] + 5*fx/n, ft[1] + 5*fy/n
        shoe = E("ellipse", cx=f(cx), cy=f(cy), rx=f"{9 + SOLE*p["build"]:g}", ry=f"{5 + SOLE*p["build"]:g}", transform=f"rotate({f(math.degrees(math.atan2(fy, fx)))} {f(cx)} {f(cy)})",
                 fill=p["shoes"], stroke=lc, stroke_width=1.6)
    else:
        shoe = E("ellipse", cx=f(ft[0] + 5*fx), cy=f(ft[1] + 2), rx=f"{9 + SOLE*p["build"]:g}", ry=f"{5 + SOLE*p["build"]:g}", fill=p["shoes"], stroke=lc, stroke_width=1.6)
    return depth, drawn + shoe, knee


def lap(p: Params, roots: Sequence[Point], knees: Sequence[Point]) -> Markup:
    """The lap between two thighs spread out and folded back, as sitting cross-legged: the hips and knees
    filled in the trousers' or skirt's colour, under the legs, so no ground shows between the thighs. Nothing
    unless both legs are posed that way."""
    if not all(isinstance(leg, Mapping) and (leg.get("out") or 0) >= LAP_OUT and (leg.get("knee") or 0) > 90
               for leg in (p["legA"], p["legB"])):
        return ""
    return P(poly(hull([*roots, *knees])), fill=p["bottom"], stroke="none")


def reach(sh: Point, target: Point, L1: float = 34, L2: float = 32, out: int = -1) -> tuple[float, float]:
    """Two-bone IK: (upper, bend) screen angles that put the hand of an arm from shoulder `sh` on `target`,
    with the elbow bowing towards x-direction `out` (-1 left, 1 right). Out-of-reach targets get a straight arm."""
    dx, dy = target[0] - sh[0], target[1] - sh[1]
    d = min(math.hypot(dx, dy), L1 + L2 - 1e-6)
    base = math.degrees(math.atan2(dx, dy))
    alpha = math.degrees(math.acos(max(-1, min(1, (L1*L1 + d*d - L2*L2) / (2*L1*d)))))
    best: tuple[float, float, float] | None = None
    for upper in (base - alpha, base + alpha):
        ex, ey = sh[0] + L1*sn(upper), sh[1] + L1*cs(upper)
        fore = math.degrees(math.atan2(target[0] - ex, target[1] - ey))
        cand = (ex*out, upper, fore - upper)
        best = cand if best is None or cand[0] > best[0] else best
    assert best is not None   # the loop above runs twice
    return best[1], best[2]


# Wobble varies an outline and its fill together (`geometry.PAIR`), and any other stroke alone.
_WOBBLE = re.compile(PAIR + r'|stroke-width="([\d.]+)"')


def wobble(svg: Markup, seed: int) -> Markup:
    """Hand-made line: vary each stroke width by up to about two fifths, repeatably for a given seed. An outline
    and the fill drawn over it along the same path vary together, so the outline always shows round the fill."""
    rnd = random.Random(seed)
    def one(m: re.Match[str]) -> str:
        if m.group(1) is None:
            return f'stroke-width="{float(m.group(6))*rnd.uniform(.6, 1.45):.2f}"'
        out, fill = float(m.group(3)), float(m.group(5))
        fill2 = fill*rnd.uniform(.75, 1.3)
        out2 = fill2 + (out - fill)*rnd.uniform(.5, 1.6)
        return f"{m.group(1)}{out2:.2f}{m.group(4)}{fill2:.2f}"
    return _WOBBLE.sub(one, svg)


_CLEAR = re.compile(PAIR + r'|<[a-z]+ [^>]*>')
_STROKE, _WIDTH = re.compile(r' stroke="([^"]*)"'), re.compile(r' stroke-width="([\d.]+)"')


def clear(svg: Markup, lc: str, w: float = CLAIRE) -> Markup:
    """Ligne claire: every ink line one width. An outline with a fill stroked over it along the same path (a limb,
    a fringe) shows `w` of outline each side of the fill. Where the stroke on top is itself a thin ink line (a brow
    over the band of skin that parts a fringe), it is drawn `w` wide and its band keeps its margin. Any other
    stroke in the line colour `lc` that is thin (3 or less; thicker ones are limbs) is drawn `w` wide. Strokes in
    other colours keep their widths."""
    def one(m: re.Match[str]) -> str:
        if m.group(1) is not None:
            out, fill = float(m.group(3)), float(m.group(5))
            top = _STROKE.search(m.group(4).split("</path>", 1)[1])
            if top is not None and top.group(1) == lc and 0 < fill <= 3:
                return f"{m.group(1)}{w + out - fill:.2f}{m.group(4)}{w:.2f}"
            return f"{m.group(1)}{fill + 2*w:.2f}{m.group(4)}{m.group(5)}"
        tag = m.group(0)
        s, sw = _STROKE.search(tag), _WIDTH.search(tag)
        if s is None or sw is None or s.group(1) != lc or not 0 < float(sw.group(1)) <= 3:
            return tag
        return tag[:sw.start()] + f' stroke-width="{w:.2f}"' + tag[sw.end():]
    return _CLEAR.sub(one, svg)


def degraded_lc(lc: str, d: float) -> str:
    """A degraded figure's line colour: a copy of a copy draws in a softer grey-brown."""
    return mix(lc, "#8A7E74", .6*d)


def drift(p: Params) -> tuple[float, float, float]:
    """Degraded proportions: (head scale, head x offset, extra head tilt). The drift's direction comes from
    `seed` and its size grows with `degrade`, so a strip of rising degrade drifts one way, panel after panel."""
    d = p.get("degrade", 0)
    if not d:
        return 1.0, 0.0, 0.0
    rnd = random.Random(p["seed"])
    return 1 + .3*d, 5*d*rnd.uniform(-1, 1), 8*d*rnd.uniform(-1, 1)


NECK, HEAD_UP = -82, 22   # the point of the neck a head turns about, and how far above it a head of size 1 is centred
HEAD_TOP = 50             # how far above that point the hair of a head of size 1 reaches, near enough to frame it


def head_at(p: Params) -> tuple[float, float, float, float]:
    """How a head is put on its body: (scale, x offset, y of its centre, extra tilt). `head_size` sizes it about the
    neck, so a small head sits on the shoulders as the usual one does; `drift` then swells a degraded one about its own
    centre."""
    hs, dx, tilt = drift(p)
    size = p["head_size"]
    return hs*size, dx, NECK - HEAD_UP*size, tilt


def flatten(svg: Markup, d: float, to: float = 1.8) -> Markup:
    """Degraded line: pull every thin stroke (3 or less; thicker ones are limbs) towards one width."""
    def one(m: re.Match[str]) -> str:
        w = float(m.group(1))
        return m.group(0) if w > 3 else f'stroke-width="{w + (to - w)*d:.2f}"'
    return re.sub(r'stroke-width="([\d.]+)"', one, svg)


def shaped(kw: Params) -> dict[str, Any]:
    """A figure's keys with its `shape` preset expanded under the keys it sets itself. `shape` stays, for what
    the preset draws beyond its keys (`DRAWN`)."""
    shape = kw.get("shape")
    if shape is not None and (not isinstance(shape, str) or shape not in SHAPES):
        *rest, last = SHAPES
        raise ValueError(f"shape must be {', '.join(rest)} or {last}, not {shape!r}")
    return {**SHAPES[shape], **kw} if shape else dict(kw)


def widths(p: Params) -> tuple[float, float, float, float]:
    """The torso's half-widths at the shoulders, waist and hips for its yaw, degrade and body shape, and the
    factor the shoulders are broadened by, which the arms' roots follow. `build` broadens all three, over what the
    shape keys do."""
    cY, dg = abs(cs(p["yaw"])), p["degrade"]
    stout = lambda part: 1 + STOUT[part]*p["build"]
    k = (1 + .25*p["shoulders"])*stout("shoulders")
    return (max(21*cY, 11)*(1 + .2*dg)*k, max(14*cY, 10)*(1 + .35*dg)*(1 - .3*p["waist"])*stout("waist"),
            max(16*cY, 11)*(1 + .3*dg)*(1 + .3*p["hips"])*stout("hips"), k)


SOLE = 1.5   # how much further `build: 1` takes a seat's underside and a shoe's edge: half what it adds to a leg (`girths`)


def girths(p: Params) -> tuple[float, float, float, float]:
    """How thick an arm and a leg are, how far each leg's root stands from the middle of the hips, and half the neck's
    width: thicker and wider with `build`, and the limbs thicker with `degrade`."""
    b, dg = p["build"] or 0, p["degrade"]   # 0.0 as 0, so the two write the same numbers
    return 11 + 4*b + 5*dg, 14 + 3*b + 5*dg, 10 + 3*b, 5 + 2*b


def bare_leg(p: Params) -> tuple[float, float]:
    """How wide a bare leg is under a skirt, and that with its outline: thicker with `build`."""
    more = 2.5*p["build"] if p["build"] else 0
    return 6.5 + more, 10 + more


HIVIS, REFLECTIVE = "#DCEB2C", "#C9CDD2"


def hivis(d: str, lc: str) -> Markup:
    """A high-visibility vest over the torso outline `d`: fluorescent yellow with two reflective bands round it,
    the sleeves left in the top's colour."""
    clip = "hv" + hashlib.md5(d.encode(), usedforsecurity=False).hexdigest()[:10]   # one id per outline
    bands = "".join(E("rect", x=-60, y=y, width=120, height=7, fill=REFLECTIVE, stroke=lc, stroke_width=1.2)
                    for y in (-46, -24))
    return (markup(t'<clipPath id="{clip}"><path d="{d}"></path></clipPath>') + P(d, fill=HIVIS, stroke=lc, sw=2)
            + markup(t'<g clip-path="url(#{clip})">') + bands + "</g>" + P(d, stroke=lc, sw=2))


def torso_d(p: Params) -> str:
    """The torso's outline as a path: shoulders curving in to the waist, straight down to the hips, and with a
    `bust`, a curve out at the chest on the side the figure faces, as deep as the figure is turned from the
    reader; the `hourglass` preset lowers it to about halfway from shoulder to waist, and with a `seat` and no
    skirt curves the back edge in below the waist and out to the seat's fullest point at the hem, where
    `seat_d` carries the curve on. Silhouette only."""
    sY = sn(p["yaw"])
    sw_, ww, hw, _ = widths(p)
    chest = 3*sY
    left = f"Q{f(-sw_-2+chest)} -45 {f(-ww)} -30"     # shoulder down to the waist
    right = f"Q{f(sw_+2+chest)} -45 {f(sw_+chest)} -68"   # waist up to the shoulder
    bump = _depth(p, "bust", BUST_DEPTH)
    if bump >= .5:
        s = 1 if sY > 0 else -1
        xs = sw_ + s*chest   # the shoulder's distance from the centre line on the side the figure faces
        pt = lambda x, y: f"{f(s*x)} {f(y)}"
        # up from the waist to a crease under the bust, round out to its fullest, then a straight slope up to
        # just under the shoulder
        d = DRAWN.get(p["shape"], {}).get("bust_drop", 0)
        c1, u, t = pt(xs + 1.5, -36 + .6*d), pt(xs + 1, -42 + d), pt(xs + 1, -64)
        c2, c3, a = pt(xs + 1 + 1.2*bump, -42.5 + d), pt(xs + 1 + 1.1*bump, -52 + d), pt(xs + 1 + .95*bump, -55 + d)
        c4 = pt(xs + 1 + .55*bump, -60 + .5*d)
        if s > 0:
            right = f"Q{c1} {u} C{c2} {c3} {a} Q{c4} {t} L{pt(xs, -68)}"
        else:
            left = f"L{t} Q{c4} {a} C{c3} {c2} {u} Q{c1} {f(-ww)} -30"
    down, hem, up = f"L{f(-hw)} 2", f"H{f(hw)}", f"L{f(ww)} -30"
    if out := _round_seat(p):   # the back edge: in at the lower back, then out to the seat's fullest point
        dip = DRAWN[p["shape"]]["lower_back"]
        if sY > 0:
            down = f"C{f(-ww + dip)} -18 {f(-hw - out)} -12 {f(-hw - out)} 2"
        else:
            hem, up = f"H{f(hw + out)}", f"C{f(hw + out)} -12 {f(ww - dip)} -18 {f(ww)} -30"
    return (f"M{f(-sw_+chest)} -68 {left} {down} {hem} {up} {right} "
            f"Q{f(chest)} -78 {f(-sw_+chest)} -68Z")


def _depth(p: Params, key: str, depth: float) -> float:
    """How far a curve of the body (`bust`, `seat`) stands out, from 0 facing the reader to its full depth in
    profile."""
    return depth*p[key]*abs(sn(p["yaw"]))**BUST_TURN


def _round_seat(p: Params) -> float:
    """How far a round seat (`DRAWN`) stands out past the hips at the top's hem: 0 unless the preset draws one,
    and 0 with a skirt, sitting, or with too little seat to draw."""
    bump = _depth(p, "seat", SEAT_DEPTH)*DRAWN.get(p["shape"], {}).get("seat_out", 0)
    return 0 if p["skirt"] or sitting(p) or bump < .5 else bump


def sitting(p: Params) -> bool:
    """Whether a posed leg's thigh comes forward far enough (past `SITS`) for the figure to sit on its seat."""
    return any(isinstance(leg, Mapping) and (leg.get("forward") or 0) > SITS for leg in (p["legA"], p["legB"]))


def _back(p: Params) -> int:
    """-1 if the figure's back is to the left of the screen (it faces right), 1 if to the right."""
    return -1 if sn(p["yaw"]) > 0 else 1


def seat_d(p: Params) -> tuple[str, str] | None:
    """The seat with trousers on: a round curve out at the back, from the torso's edge below the waistband down
    into the back of the leg on that side, in the trousers' colour; a round seat (`_round_seat`) instead runs
    from its fullest point at the top's hem, round under, to fold level into the thigh. (fill, outline): a closed path to fill without a
    stroke, which merges with the leg, and the open curve to stroke. None with a skirt (the skirt
    curves over it, see `skirt_d`), facing the reader or away, or at `seat` 0. Sitting, the seat runs round
    under to the thigh's underside instead, in the skirt's colour or the trousers', and shows a little even at
    `seat` 0, closing the corner between the torso's back and the thigh."""
    if sitting(p):
        bump = _depth(p, "seat", SEAT_DEPTH) + SAT*abs(sn(p["yaw"]))**BUST_TURN
        if bump < .5:
            return None
        _, ww, hw, _ = widths(p)
        b, under = _back(p), SEAT_UNDER + SOLE*p["build"] - 1   # the thigh's underside, its outline's middle
        pt = lambda x, y: f"{f(b*x)} {f(y)}"
        x0 = ww + (hw - ww)*24/32                                  # the torso's back edge at y -6
        curve = f"M{pt(x0, -6)} C{pt(hw + 1.1*bump, -4)} {pt(hw + 1.1*bump, under)} {pt(0, under)}"
        return f"{curve} L{pt(0, -6)}Z", curve
    bump = _depth(p, "seat", SEAT_DEPTH)
    if p["skirt"] or bump < .5:
        return None
    _, ww, hw, _ = widths(p)
    b = _back(p)
    _, lw, root, _ = girths(p)
    xl = root*abs(cs(p["yaw"])) + lw/2 - .5       # the back of the leg on that side
    pt = lambda x, y: f"{f(b*x)} {f(y)}"
    if out := _round_seat(p):
        x0, c = hw + out, DRAWN[p["shape"]]["crease"]               # its fullest point at the hem; the fold
        curve = f"M{pt(x0, 2)} C{pt(x0, 2 + .55*(c - 2))} {pt(xl + .45*(x0 - xl), c)} {pt(xl, c)}"
        inner = max(xl - 9, 0)
        return f"{curve} L{pt(inner, c)} L{pt(inner, 2)} L{pt(inner, -10)}Z", curve
    x0 = ww + (hw - ww)*24/32                                      # the torso's back edge at y -6
    curve = f"M{pt(x0, -6)} C{pt(hw + 1.35*bump, -3)} {pt(hw + 1.2*bump, 24)} {pt(xl, 34)}"
    return f"{curve} L{pt(max(xl - 9, 0), 34)} L{pt(max(x0 - 9, 0), -6)}Z", curve


def skirt_d(p: Params) -> str:
    """A skirt flaring from the hips, its back edge curving out over the `seat` as the figure turns."""
    _, _, hw, _ = widths(p)
    left, right = f"L{f(-hw-10)} 34", f"L{f(hw)} -6"
    bump = _depth(p, "seat", SEAT_DEPTH)
    if bump >= .5:
        b = _back(p)
        c = f"{f(b*(hw + 4 + 2*bump))} 8"
        if b < 0:
            left = f"Q{c} {f(-hw-10)} 34"
        else:
            right = f"Q{c} {f(hw)} -6"
    return f"M{f(-hw)} -6 {left} H{f(hw+10)} {right}Z"


COATS = ("long", "mac", "suit")
COAT_COLOURS = frozendict(long="#6E6253", mac="#DCEFF5", suit="#3E4660")   # a taupe overcoat, a clear raincoat's pale blue and a navy suit
COAT_HEM, COAT_FLARE, COAT_TOP = 58, 7, -12   # the hem, at mid-shin; how far it flares past the hips; where the skirt leaves the torso
OPAQUE = ("long", "suit")   # the coats that hide what is under them
SUIT_KEYS = ("coat_stripe", "tie")   # what only a suit takes
MAC_FILL, MAC_LINE = ".34", 1.4     # how much of a clear raincoat's colour lies over what is under it, and its finer outline


def coat_colour(p: Params) -> str:
    """The coat's colour: its own, or its kind's."""
    return p["coat_colour"] or COAT_COLOURS[p["coat"]]


def _coat_paint(p: Params, lc: str) -> dict[str, Any]:
    """How a coat's shapes are painted: a long coat solid, a mac as a film of its colour with a finer outline."""
    if p["coat"] == "mac":
        return dict(fill=coat_colour(p), stroke=lc, sw=MAC_LINE, fill_opacity=MAC_FILL)
    return dict(fill=coat_colour(p), stroke=lc, sw=2)


def suited(p: Params, lc: str) -> suit.Suit:
    """A figure's suit, measured on its body."""
    sY, cY = sn(p["yaw"]), cs(p["yaw"])
    sw_, ww, hw, k = widths(p)
    aw, lw, root, nw = girths(p)
    chest = 3*sY
    return suit.Suit(cloth=coat_colour(p), shirt=p["top"], tie=p["tie"], stripe=p["coat_stripe"], lc=lc, yaw=p["yaw"],
                     chest=chest, shoulder=sw_, waist=ww, hip=hw, hem=max(hw, root*abs(cY) + lw/2 + 2.6), neck=nw, r=aw/2,
                     roots=((-21*cY*k + chest, -66), (21*cY*k + chest, -66)))


def suit_upper(p: Params, s: suit.Suit, dark: Point | None, hatch: Hatch | None) -> Markup:
    """A suit's jacket over the torso, its shoulders joined to the sleeves, shaded as the torso would be."""
    d = torso_d({**p, "seat": 0})
    art = P(d, fill=s.cloth, stroke=s.lc, sw=2) + P(poly(suit.yoke(s)), fill=s.cloth, stroke="none", sw=0)
    art += suit.body_stripes(s, d)
    if dark:
        art += inked(suit.cloth_d(s, d), dark, (s.chest, -33), (-46, -80, 46, 6), hatch)
    return art + suit.front(s) + suit.seam(s)


def coat_upper(p: Params, lc: str, dark: Point | None = None, hatch: Hatch | None = None, chest: float = 0) -> Markup:
    """A coat over the torso: the torso's own outline in the coat's colour and, seen from the front, a long coat
    open in a V at the neck with the top showing in it, a lapel down each side of the V and its closing edge
    running down to the hem; a mac shows the clothes through itself, with a streak of light down its front. A
    long coat is inked or hatched on the side away from the light, as the torso under it would be."""
    sY, cY = sn(p["yaw"]), cs(p["yaw"])
    d = torso_d({**p, "seat": 0})
    art = P(d, **_coat_paint(p, lc))
    if dark and p["coat"] == "long":
        art += inked(d, dark, (chest, -33), (-42, -76, 42, 6), hatch) + P(d, stroke=lc, sw=2)
    xc = 12*sY + 3*sY
    if p["coat"] == "mac":
        if cY > .2:   # a streak of light, a third of the way in from the torso's left edge at any turn
            art += P(f"M{f(3*sY - 7*cY)} -60 V-14", stroke="#FFFFFF", sw=2.2, opacity=".75")
        return art
    if cY > .2:
        art += P(f"M{f(xc - 9*cY)} -71 L{f(xc)} -42 L{f(xc + 9*cY)} -71Z", fill=p["top"], stroke=lc, sw=1.6)
        art += P(f"M{f(xc - 9*cY)} -71 L{f(xc - 13*cY)} -56 L{f(xc)} -42 L{f(xc + 13*cY)} -56 L{f(xc + 9*cY)} -71", stroke=lc, sw=1.6)
        art += P(f"M{f(xc)} -42 V2", stroke=lc, sw=1.6)
    return art


def suit_skirt(p: Params, s: suit.Suit, dark: Point | None, hatch: Hatch | None) -> Markup:
    """A suit's jacket below the waist, shaded as the torso is."""
    pts = suit.skirt_pts(s)
    shaded = inked(poly(pts), dark, (s.chest, 0), (-46, suit.SKIRT, 46, suit.HEM), hatch) if dark else ""
    return suit.skirt(s, shaded, p["bottom"])


def coat_collar(p: Params, lc: str, chest: float) -> Markup:
    """What a coat does at the neck: a long coat's collar turned up, a wing either side of the neck from the
    front and, from behind, a band rising from the shoulders to the nape; a mac's hood lying down its back, behind the
    neck from the front."""
    cY, x = cs(p["yaw"]), chest*.5
    wide = girths(p)[3] - 5   # a thick neck's collar stands this much further out
    paint = _coat_paint(p, lc)
    if p["coat"] == "mac":
        bx = x + _back(p)*8*abs(sn(p["yaw"]))
        return P(f"M{f(bx - 13)} -67 Q{f(bx - 14)} -80 {f(bx)} -81 Q{f(bx + 14)} -80 {f(bx + 13)} -67 Q{f(bx)} -60 {f(bx - 13)} -67Z", **paint)
    if cY < -.2:
        foot = max(.62*widths(p)[0], 10 + wide)   # its foot lies along the shoulders, short of the arms
        top = 8.5 + wide
        return P(f"M{f(chest - foot)} -69.5 Q{f(x - top - .5)} -73 {f(x - top)} -83 H{f(x + top)} "
                 f"Q{f(x + top + .5)} -73 {f(chest + foot)} -69.5 Q{f(chest)} -63 {f(chest - foot)} -69.5Z", **paint)
    return "".join(P(f"M{f(x + k*(4 + wide))} -67 L{f(x + k*(6 + wide))} -84 L{f(x + k*(13 + wide))} -71Z", **paint) for k in (-1, 1))


def coat_skirt(p: Params, lc: str, dark: Point | None = None, hatch: Hatch | None = None, chest: float = 0) -> Markup:
    """A coat below the waist: from the torso's sides down to its hem at mid-shin, flaring a little, over the
    legs; its closing edge down the front, or a vent up the back. Its top leans with the torso and its hem stays
    over the legs, so it is drawn outside the figure's `lean`. A long coat is inked or hatched away from the
    light. Nothing when the figure sits, which leaves the coat ending at the seat."""
    if sitting(p):
        return ""
    sY, cY = sn(p["yaw"]), cs(p["yaw"])
    _, ww, hw, _ = widths(p)
    _, lw, root, _ = girths(p)
    top = COAT_TOP - SOLE*p["build"]   # over the round top of a leg
    x0 = ww + (hw - ww)*(top + 30)/32   # the torso's edge at the skirt's top, so the two edges run on
    hip = max(hw, root*abs(cY) + lw/2 + 2.6)   # out over the tops of the legs, which lie under it
    if p["skirt"] and p["coat"] == "mac":
        hip = max(hip, hw + 9)   # and over a skirt's flare, which shows through it
    lo, back = hip + COAT_FLARE - 2, _back(p)*3*abs(sY)   # the hem swings a little to the back as the figure turns
    sl, cl = sn(p["lean"]), cs(p["lean"])
    leant = lambda x, y: (x*cl - y*sl, x*sl + y*cl)   # a point of the torso's, where `lean` puts it
    at = lambda pt: f"{f(pt[0])} {f(pt[1])}"
    pts = [leant(-x0, top), leant(-hip, 1), (-lo + back, COAT_HEM), (lo + back, COAT_HEM), leant(hip, 1), leant(x0, top)]
    paint = _coat_paint(p, lc)
    sides = "M" + " L".join(at(pt) for pt in pts)
    art = P(sides + "Z", **{**paint, "stroke": "none", "sw": 0})
    if dark and p["coat"] == "long":
        art += inked(sides + "Z", dark, (chest, 20), boxed(pts), hatch)
    art += P(sides, stroke=lc, sw=paint["sw"])
    xc = 15*sY
    if p["coat"] == "mac":
        if cY > .2:
            art += P(f"M{at(leant(3*sY - 7*cY, 2))} L{f(3*sY - 9*cY)} 44", stroke="#FFFFFF", sw=2.2, opacity=".75")
    elif cY > .2:
        art += P(f"M{at(leant(xc, top))} L{f(xc)} {COAT_HEM}", stroke=lc, sw=1.6)
    elif cY < -.2:
        art += P(f"M{f(-xc)} 24 V{COAT_HEM}", stroke=lc, sw=1.6)
    return art


def a_colour(v: object) -> bool:
    """Whether v is a colour a new key takes: a hex colour, or a screentone's `url(#...)`."""
    return isinstance(v, str) and bool(HEX.fullmatch(v) or re.fullmatch(r"url\(#[\w-]+\)", v))


def checked[T: Params](p: T) -> T:
    """Refuse values the figure would draw wrongly or silently ignore."""
    for k in SHAPE_KEYS:
        v = p.get(k, 0)
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not 0 <= v <= 1:
            raise ValueError(f"{k} must be a number from 0 to 1, not {v!r}")
    bd = p.get("build", 0)
    if not isinstance(bd, (int, float)) or isinstance(bd, bool) or not 0 <= bd <= 1:
        raise ValueError(f"build must be a number from 0 (as usual) to 1 (thickset), not {bd!r}")
    hz = p.get("head_size", 1)
    if not isinstance(hz, (int, float)) or isinstance(hz, bool) or not HEAD_SIZES[0] <= hz <= HEAD_SIZES[1]:
        raise ValueError(f"head_size must be a number from {HEAD_SIZES[0]} to {HEAD_SIZES[1]}, 1 as usual, not {hz!r}")
    d = p.get("degrade", 0)
    if not isinstance(d, (int, float)) or isinstance(d, bool) or not 0 <= d <= 1:
        raise ValueError(f"degrade must be a number from 0 to 1, not {d!r}")
    pt = p.get("pitch", 0)
    if not isinstance(pt, (int, float)) or isinstance(pt, bool) or not -PITCH_MAX <= pt <= PITCH_MAX:
        raise ValueError(f"pitch must be a number of degrees from -{PITCH_MAX} (looking up) to {PITCH_MAX} (looking "
                         f"down), not {pt!r}")
    hs = p.get("hairstyle", "short")
    if not isinstance(hs, str) or hs not in HAIRSTYLES:
        raise ValueError(f"hairstyle: no {hs!r}; use one of {', '.join(HAIRSTYLES)}")
    hd = p.get("head")
    if hd is not None and (not isinstance(hd, str) or hd not in HEADS):
        raise ValueError(f"head: no {hd!r}; use one of {', '.join(k for k in HEADS if k)}")
    g = p.get("greying", 0)
    if not isinstance(g, (int, float)) or isinstance(g, bool) or not 0 <= g <= 1:
        raise ValueError(f"greying must be a number from 0 (none) to 1, not {g!r}")
    b = p.get("beard")
    if b is not None and (not isinstance(b, str) or b not in BEARDS):
        raise ValueError(f"beard: no {b!r}; use one of {', '.join(BEARDS)}")
    bc = p.get("beard_colour")
    if bc is not None and not a_colour(bc):
        raise ValueError(f"beard_colour must be a hex colour or a screentone (url(#t1)), not {bc!r}")
    bs = p.get("brow_size", 1)
    if not isinstance(bs, (int, float)) or isinstance(bs, bool) or not .5 <= bs <= 2:
        raise ValueError(f"brow_size must be a number from 0.5 to 2, not {bs!r}")
    if not isinstance(p.get("freckles", False), bool):
        raise ValueError(f"freckles must be true or false, not {p['freckles']!r}")
    hp = p.get("headphones", False)
    if not isinstance(hp, bool) and not a_colour(hp):
        raise ValueError(f"headphones must be true, false, a hex colour or a screentone (url(#t1)), not {hp!r}")
    if not isinstance(p.get("hivis", False), bool):
        raise ValueError(f"hivis must be true or false, not {p['hivis']!r}")
    ct = p.get("coat")
    if ct is not None and (not isinstance(ct, str) or ct not in COATS):
        raise ValueError(f"coat: no {ct!r}; use one of {', '.join(COATS)}")
    cc = p.get("coat_colour")
    if cc is not None and (not isinstance(cc, str) or not HEX.fullmatch(cc)):
        raise ValueError(f"coat_colour must be a hex colour, not {cc!r}")
    if cc is not None and ct is None:
        raise ValueError("coat_colour: the figure wears no coat; give it `coat: long`, `coat: mac` or `coat: suit`")
    for key in SUIT_KEYS:
        v = p.get(key)
        if v is not None and (not isinstance(v, str) or not HEX.fullmatch(v)):
            raise ValueError(f"{key} must be a hex colour, or null for none, not {v!r}")
        if v is not None and ct != "suit":
            raise ValueError(f"{key}: only a suit has one; give the figure `coat: suit`")
    if ct in OPAQUE and p.get("hivis"):
        raise ValueError(f"coat: a {'suit' if ct == 'suit' else 'long coat'} would cover the hivis vest; wear one or the other, or `coat: mac` over it")
    if p.get("pocket") not in (None, "A", "B", "both"):
        raise ValueError(f"pocket must be A, B or both, not {p['pocket']!r}")
    pocketed = {"A", "B"} if p.get("pocket") == "both" else {p.get("pocket")}
    for key in HAND_KEYS:
        if (v := p.get(key)) is not None and (not isinstance(v, str) or v not in HAND_SHAPES):
            raise ValueError(f"{key}: no {v!r}; use one of {', '.join(HAND_SHAPES)}")
    for w in ("A", "B"):   # `hands` may still set the hand that isn't in a pocket
        if p.get("hand" + w) is not None and w in pocketed:
            raise ValueError(f"hand{w}: hand {w} is in a pocket, so it has no shape")
    expression_checked(p)
    thinking_checked(p.get("thinking"))
    emit_checked(p.get("emit"))
    outline_checked(p.get("outline"))
    seed_checked(p.get("seed", 1))
    dissolve_checked(p.get("dissolve"))
    double_checked(p.get("double"))
    for key in ("legA", "legB"):
        leg_checked(key, p.get(key, DEF[key]))
    for obj, hand in pairs(p.get("hold")):
        if hand in pocketed or (hand == "both" and p.get("pocket")):
            raise ValueError(f"hold: the {obj} is in hand {hand}, but hand {p['pocket']} is in a pocket")
    return p


def rested(p: dict[str, Any]) -> dict[str, Any]:
    """Degraded limbs drift back to rest: from degrade .3 to .9 the arms and legs straighten. p itself is unchanged."""
    k = ramp(p.get("degrade", 0), .3, .9)
    if not k:
        return p
    rest = (("armA", (8, 0)), ("armB", (-8, 0)), ("legA", (4, 0)), ("legB", (-4, 0)))
    return dict(p, **{w: tuple(a + (r - a)*k for a, r in zip(p[w], r0)) for w, r0 in rest
                      if not isinstance(p[w], Mapping)})   # a leg posed in the body stays posed: a seated copy sits


def grounded(p: dict[str, Any]) -> dict[str, Any]:
    """With `ground` set, place the figure so its lower shoe rests on that line whatever its scale `s`;
    otherwise return p unchanged. Straight legs at s=1 put the hips 95 above the ground (y=330 on y=425)."""
    if p.get("ground") is None:
        return p
    def foot(leg: Sequence[float] | Mapping[str, float | None], side: int) -> float:
        if isinstance(leg, Mapping):   # the foot's true height, not where looking down from ELEV draws it
            th, sh, _ = leg_vectors(leg, side)
            return -2 + LEG_SEG*(th[1] + sh[1])
        a, b = leg
        return -2 + 46*cs(a) + 46*cs(a + b)
    legs = rested(p)   # place the feet where they end up after degrade has straightened them
    thick = SOLE*(p.get("build") or 0)   # a sheet may hand it null, which `checked` refuses by name
    low = max(foot(legs["legA"], -1) + 5, foot(legs["legB"], 1) + 5, SEAT_UNDER if sitting(legs) else -math.inf) + thick
    return dict(p, y=p["ground"] - low*p["s"])

def tapped(th: Params, p: Params, arms: Mapping[str, tuple[Markup, Point, Point, float]], face_at: Point,
           pockets: set[str | None], facing: float) -> tuple[Markup, Markup]:
    """Arms A and B, one of them tapping: the near arm, else the far one, if it is free. An arm is not free with
    its hand in a pocket or holding something; drawn in front, it isn't free either with its hand by the face,
    where a tap would cross it (the near/far rule)."""
    holding = {h for _, which, _ in entries(p["hold"]) for h in (("A", "B") if which == "both" else (which,))}
    near = "A" if facing >= 0 else "B"
    for w in (near, "B" if near == "A" else "A"):
        drawn, sh, hand, z = arms[w]
        if w in pockets or w in holding or (z >= -2 and math.dist(hand, face_at) < 1.6*R*p["head_size"]):
            continue
        moving = markup(t'<g>{drawn}{tap(th, sh, hand, facing)}</g>')
        return (moving, arms["B"][0]) if w == "A" else (arms["A"][0], moving)
    return arms["A"][0], arms["B"][0]


def figure(**kw: Any) -> Markup:
    p = dict(DEF); p.update(shaped(null_default(colour_spelled("a figure", kw, DEF), DEF)))
    p = grounded(checked(p))
    if p["coat"] == "suit" and kw.get("bottom") is None:   # a suit's trousers are its own cloth unless the figure says
        p["bottom"] = coat_colour(p)
    if p.get("line") == "ligne-claire" and "eyes" not in kw:   # the clear line's eyes are dots unless the figure says; `null` says the default, open
        p["eyes"] = "dot"
    Y, lc = p["yaw"], p["lc"]
    match p["cutout"]:
        case "edge":   # paper-thin profile
            q = dict(p); q.update(cutout=None, yaw=90 if Y > 0 else -90, hyaw=90 if Y > 0 else -90)
            inner = figure(**dict(q, x=0, y=0, s=1, ground=None, zoom=p.get("zoom", 1)*p["s"]))
            return (markup(t'<g transform="translate({f(p["x"])} {f(p["y"])}) scale({p["s"]})">'
                           t'<g transform="scale(.07 1)">{inner}</g>')
                    + P("M0 -140 V92", stroke="#B08A5A", sw=2.5) + "</g>")
        case "back":   # flat cardboard back with a strut
            card = "#C8A878"
            q = dict(p); q.update(cutout=None, yaw=0, hyaw=0, skin=card, hair=card, top=card, bottom=card, shoes=card, hivis=False,
                                 coat=None, coat_colour=None, coat_stripe=None, tie=None,
                                 blank=True, lc="#6B4A2E", hairstyle={"long": "long", "wavy": "long", "bald": "bald"}.get(p["hairstyle"], "short"), greying=0, headphones=False)
            inner = figure(**dict(q, x=0, y=0, s=1, ground=None, zoom=1))   # its line thickens with it, and would clog fingers
            return (markup(t'<g transform="translate({f(p["x"])} {f(p["y"])}) scale({p["s"]})">')
                    + P("M-6 -50 L-46 92 M-6 -50 L-30 92", stroke="#6B4A2E", sw=4)
                    + inner
                    + P("M-6 -50 L-46 92", stroke="#8A6A4A", sw=6) + E("rect", x=-14, y=-56, width=16, height=12, fill="#8A6A4A", stroke="#4A3220", stroke_width=1.5)
                    + "</g>")
    dg = p["degrade"]
    hs, hdx, hy, htilt = head_at(p)
    if dg:   # a copy of a copy: softer line colour, limbs drifting back to rest
        lc = p["lc"] = degraded_lc(lc, dg)
        p = rested(p)
    sY, cY = sn(Y), cs(Y)
    sw_, ww, hw, k = widths(p)
    chest = 3*sY
    shA, shB = (-21*cY*k + chest, -66), (21*cY*k + chest, -66)
    zA, zB = 21*sY*k, -21*sY*k
    aw, lw, root, nw = girths(p)   # thicker once degraded, as the arms grow shorter
    hpA, hpB = (-root*cY, -2), (root*cY, -2)
    coat = p["coat"]
    under = {**p, "seat": 0} if coat and not sitting(p) else p   # a standing coat hangs straight: no seat's curve past it
    td = torso_d(under)
    torso = P(td, fill=p["top"], stroke=lc, sw=2)
    worn = suited(p, lc) if coat == "suit" else None
    dark, hatch = unlit(p), hatching(p)
    if dark and coat not in OPAQUE:   # the torso's own shape, inked on the side away from the light, its outline drawn again over the ink; an opaque coat is inked in its place
        torso += inked(td, dark, (chest, -33), (-42, -76, 42, 6), hatch) + P(td, stroke=lc, sw=2)
    if p["hivis"]:
        torso += hivis(td, lc)
    if p["skirt"] and not sitting(p) and coat != "long":   # sitting, the skirt is the lap and the seat; a long coat hides it
        sk = skirt_d(under)
        torso += P(sk, fill=p["bottom"], stroke=lc, sw=2)
        if dark:
            torso += inked(sk, dark, (chest, 10), (-48, -6, 48, 46), hatch) + P(sk, stroke=lc, sw=2)
    hood = coat_collar(p, lc, chest) if coat == "mac" else ""
    if worn:
        torso += suit_upper(p, worn, dark, hatch)
    elif coat:
        torso += coat_upper(p, lc, dark, hatch, chest)
        if hood and cY >= -.2:   # from the front the hood lies behind the neck
            torso += hood
    if cY > .2 and not p["blank"] and not worn:
        xc = 12*sY + chest
        torso += P(f"M{f(xc-7*cY)} -71 L{f(xc)} -58 L{f(xc+7*cY)} -71", stroke=lc, sw=1.6)
    nape = -84 if cs(p["hyaw"] if p["hyaw"] is not None else Y) <= -.25 else -80   # from behind, up under the back of the head
    neck = P(f"M{f(-nw+chest*.5)} -66 V{nape} H{f(nw+chest*.5)} V-66Z", fill=p["skin"], stroke=lc, sw=1.6)
    if dark:
        nk = [(-nw + chest*.5, -66), (-nw + chest*.5, nape), (nw + chest*.5, nape), (nw + chest*.5, -66)]
        if hatch:
            neck += inked(poly(nk), dark, (chest*.5, -73), boxed(nk), hatch) + P(poly(nk), stroke=lc, sw=1.6)
        else:
            neck += P(poly(halved(nk, (chest*.5, -73), dark)), fill=INK, stroke="none", sw=0)
    if cY < -.2:   # from behind, the top and its collar come up over the neck, and a hood lies over both
        torso, neck = neck + torso, ""
    if worn:
        neck += suit.collar(worn)
    elif coat == "long":
        neck += coat_collar(p, lc, chest)
    elif hood and cY < -.2:
        neck += hood
    hd_back, hd = head(p) if not p["blank"] else head(dict(p, eyes="none", mouth="none", blush=False, glasses=False, sweat=False, marks=None, gaze=None, freckles=False, beard=None))
    if p["head_size"] != 1:   # its ink as wide as the body's, though the head is drawn smaller or larger
        hd_back, hd = (even_lines(art, p["head_size"], {lc}) for art in (hd_back, hd))
    hx = chest*.5 + hdx
    sc = f" scale({hs:.2f})" if hs != 1 else ""
    _, nodding = pitched(p, p["hyaw"] if p["hyaw"] is not None else Y)   # a profile nods in the picture plane
    turn = p["tilt"] + nodding if nodding else p["tilt"]   # written as before when the head doesn't nod
    hd_g = markup(t'<g transform="rotate({f(turn + htilt) if htilt else f(turn) if nodding else turn} {f(hx)} {NECK}) translate({f(hx)} {round(hy, 1):g}){sc}">')
    th = thinking_checked(p["thinking"])
    moves = th["move"] if th is not None else ()
    if th is not None and "tilt" in moves:   # about the neck, in the head's own coordinates: (hx, -82) there
        a, pivot = TILT*(1 if sn(p["hyaw"] if p["hyaw"] is not None else Y) >= 0 else -1), f" 0 {f((NECK - hy)/hs)}"
        hd_g += motion.transform("rotate", ("0" + pivot, f"{a:g}" + pivot, "0" + pivot), run(th), add=True)
    la = 1 - .35*dg   # degraded: shorter arms
    def leg(a: Point, ang: Sequence[float]) -> tuple[Markup, Point]:
        knee, ft = jointed(a, ang[0], ang[1], 46, 46)
        return stroked([a, knee, ft], lw, lw + 3.6, p["bottom"] if not p["skirt"] else p["skin"], lc, dark, hatch,
                       over=trouser_stripes(p, [a, knee, ft], lw)), ft
    pockets = {"A", "B"} if p["pocket"] == "both" else {p["pocket"]}
    for w, sh in (("A", shA), ("B", shB)):
        if w in pockets:  # hand on the hip on the shoulder's side, elbow bowed outwards
            side = 1 if sh[0] >= 0 else -1
            p["arm" + w] = reach(sh, (side*(hw - 1), -10), L1=34*la, L2=32*la, out=side)
    shapes = hand_shapes(p)
    sleeve = coat_colour(p) if coat in OPAQUE else p["top"]   # an opaque coat's sleeves are the coat's
    def arm(a: Point, ang: Sequence[float], w: str) -> tuple[Markup, Point]:
        if worn:
            elbow, end = jointed(a, ang[0], ang[1], 34*la, 32*la)
            wrist = jointed(a, ang[0], ang[1], 34*la, 32*la - (0 if w in pockets else 10))[1]
            bones = [a, elbow, wrist]
            near = ((zA if w == "A" else zB) < -2) == (cY < -.2)   # drawn over the body, not behind it
            hair = cY < -.2 and p["hairstyle"] in ("long", "wavy")   # hangs over the back, and a near arm lies over it
            s = stroked(bones, aw, aw + 3.6, sleeve, lc, dark, hatch,
                        "" if hair else suit.joined(worn, a, dark, p["shadow"] == "solid"),
                        suit.limb_stripes(bones, aw, worn.stripe, solid_dark(p))
                        + (suit.collar_over(worn, a, ang[0]) if near and not hair else ""))
            if w not in pockets:
                s += suit.cuff(worn, elbow, end)
        else:
            s, end = limb(a, ang[0], ang[1], 34*la, 32*la, aw, sleeve, lc, dark, hatch)
        if coat == "mac":   # the sleeve of a clear raincoat, a little wider than the arm in it
            over, _ = limb(a, ang[0], ang[1], 34*la, 32*la, aw + 3, coat_colour(p), lc)
            s += markup(t'<g opacity="{MAC_FILL}">{over}</g>')
        if w in pockets:
            return s, end
        thumb = thumb_side(sY, a[0])
        size, fore = p.get("zoom", 1)*p["s"], ang[0] + ang[1]   # `zoom` is the camera's, which `spec._shot` gives
        if abs(sY) <= .3 and (shapes[w] == "throw" or shapes[w] == "open" and size >= FINGERS_AT and cs(fore) < 0):
            thumb = -thumb   # let go, or raised with its fingers showing, the palm goes the way the figure faces
        shade = (lambda d, box: inked(d, dark, ((box[0] + box[2])/2, (box[1] + box[3])/2), box, hatch)) if dark else None
        return s + hand_drawn(shapes[w], end, fore, thumb, p["skin"], lc, dg, knuckle_side(sY, a[0]),
                              palm_out(w, thumb), size, shade), end
    aA, hA = arm(shA, p["armA"], "A"); aB, hB = arm(shB, p["armB"], "B")
    if th is not None and "tap" in moves:
        aA, aB = tapped(th, p, {"A": (aA, shA, hA, zA), "B": (aB, shB, hB, zB)}, (hx, hy), pockets, sY)
    toe = 5*(1 if sY > .3 else -1 if sY < -.3 else 0)
    shoe = lambda ft: E("ellipse", cx=f(ft[0] + toe), cy=f(ft[1]+2), rx=f"{9 + SOLE*p["build"]:g}", ry=f"{5 + SOLE*p["build"]:g}",
                        fill=p["shoes"], stroke=lc, stroke_width=1.6)
    bare, edged = bare_leg(p)
    skirt_leg = lambda hp, ft: (stroked([(hp[0], 30), ft], bare, edged, p["skin"], lc, dark, hatch) if dark else
                                P(f"M{f(hp[0])} 30 L{f(ft[0])} {f(ft[1])}", stroke=lc, sw=edged)
                                + P(f"M{f(hp[0])} 30 L{f(ft[0])} {f(ft[1])}", stroke=p["skin"], sw=bare))
    posed = isinstance(p["legA"], Mapping) or isinstance(p["legB"], Mapping)
    if posed:   # legs posed in the body: each goes behind the torso or over it by how near its knee is
        legs = []
        for hp, ang, side in ((hpA, p["legA"], -1), (hpB, p["legB"], 1)):
            near = -side*10*sY   # the hip's own depth
            if isinstance(ang, Mapping):
                legs.append(posed_leg_drawn(p, hp, near, ang, side, lw, lc))
            else:
                l, ft = leg(hp, ang)
                legs.append((near, (skirt_leg(hp, ft) if p["skirt"] else l) + shoe(ft), ft))
        held_lap = lap(p, (hpA, hpB), [k for _, _, k in legs])
        legs.sort(key=lambda d: d[0])
        farL = "".join(m for d, m, _ in legs if d <= .5)
        nearL = "".join(m for d, m, _ in legs if d > .5)
        nearL, farL = (held_lap + nearL, farL) if nearL else (nearL, held_lap + farL)
    else:
        lA, fA = leg(hpA, p["legA"]); lB, fB = leg(hpB, p["legB"])
        if p["skirt"]:
            lA, lB = skirt_leg(hpA, fA), skirt_leg(hpB, fB)
        farL, nearL = (lA + shoe(fA), lB + shoe(fB)) if sY > 0 else (lB + shoe(fB), lA + shoe(fA))
        if abs(sY) < .3: farL, nearL = lA + shoe(fA) + lB + shoe(fB), ""
    far = (lambda c: c) if p["line"] == "ligne-claire" or worn else shade   # a suit's sleeves are joined to it, so as light as it is; ligne claire: flat colour, no darker far limb
    darkA = aA.replace(sleeve, far(sleeve)) if zA < 0 else aA
    darkB = aB.replace(sleeve, far(sleeve)) if zB < 0 else aB
    far_arms = (darkA if zA < -2 else "") + (darkB if zB < -2 else "")
    near_arms = (aA if zA >= -2 else "") + (aB if zB >= -2 else "")
    if cY < -.2: far_arms, near_arms = near_arms.replace(sleeve, far(sleeve)), far_arms  # back view: swap
    hold, low, bag, straps = "", "", "", ""
    for kind, which, deg in entries(p["hold"]):
        if which == "back":
            bag, straps = WORN[kind](chest, sY, cY, sw_, ww, lc)
            continue
        hx2, hy2 = ((hA[0] + hB[0])/2, (hA[1] + hB[1])/2) if which == "both" else hA if which == "A" else hB
        d = 1 if sY >= 0 else -1
        drawn = turned(kind, hx2, hy2, deg, d, lc, p.get("screen_mark"))
        if kind in HANGS: low += drawn
        else: hold += drawn
    behind, before = ("", bag) if cY < -.2 else (bag, "")   # back view: the bag on the back faces the reader
    seat = (P(sd[0], fill=p["bottom"], stroke="none") + P(sd[1], stroke=lc, sw=2)) if (sd := seat_d(p)) else ""
    if coat and not sitting(p):   # a coat hangs straight over the seat
        seat = ""
    rot = markup(t'<g transform="rotate({p["lean"]} 0 0)">')
    jacket = suit_skirt(p, worn, dark, hatch) if worn and not sitting(p) else ""
    far_arms = (suit.shoulder_line(worn) if worn else "") + far_arms   # behind both arms, which a raised one then covers
    trunk = rot + (far_arms + behind if abs(sY) > .5 else behind + far_arms) + seat + torso + before + straps + neck + hd_g + hd + "</g>"
    if posed or coat:   # the legs in front go over the torso and under the near arms, so hands lie on a lap; a
        # coat's skirt goes over the legs and under those arms
        upper = trunk + "</g>" + nearL + (coat_skirt(p, lc, dark, hatch, chest) if coat and not worn else "") + rot + jacket + near_arms + hold + "</g>"
        nearL = ""
    else:
        upper = trunk + near_arms + hold + "</g>"
    back = markup(t'<g transform="rotate({p["lean"]} 0 0)">{hd_g}{hd_back}</g></g>')
    body = back + farL + upper + nearL + (markup(t'<g transform="rotate({p["lean"]} 0 0)">{low}</g>') if low else "")
    if p["line"] == "ligne-claire":
        body = clear(body, lc)
    if p["line"] == "wobbly":
        body = markup(t'<g filter="url(#wobble)">{wobble(body, p["seed"])}</g>')
    body = outlined(body, p["outline"])
    if dg:
        body = markup(t'<g filter="url(#{degrade_id("fig", dg)})">{flatten(body, dg)}</g>')
    body = doubled(body, p["double"], p["seed"]) + dissolved(body, p["dissolve"], p["seed"])
    return markup(t'<g transform="translate({f(p["x"])} {f(p["y"])}) scale({p["s"]})">') + body + "</g>"


def portrait(**kw: Any) -> Markup:
    """A person's head alone, hair and face, centred on the origin as `head` draws it: about 2.2R (51) across at
    the hair cap, with long hair hanging lower. An avatar beside the person's lines on a screen, so it is drawn
    plainly: no body, no tilt, drift, wobble, degrade, thinking ring or emanations, though it keeps the head's turn (`yaw`,
    `hyaw`)."""
    p = checked({**DEF, **shaped(kw), "degrade": 0, "head_size": 1, "thinking": None, "emit": None})
    back, front = head(p)
    return back + front


PORTRAIT_W = 2*R*1.07   # a portrait's width at the hair cap


def hand_shapes(p: Params) -> dict[str, str]:
    """Each hand's shape: its own `handA` or `handB`, else `hands`, else `hold` for a hand holding something and
    `open` for one that isn't."""
    holding = {h for _, which, _ in entries(p.get("hold")) for h in (("A", "B") if which == "both" else (which,))}
    return {w: p.get("hand" + w) or p.get("hands") or ("hold" if w in holding else "open") for w in ("A", "B")}


def held(p: Params) -> Point:
    """approximate screen position of the screen of a phone in hand (for aiming tails at an AI on it)."""
    q = grounded(checked({**DEF, **shaped(p)}))
    if q["degrade"]:
        q = rested(q)
    which = phone_hand(q["hold"])
    if which is None:
        raise ValueError("held: the figure holds no phone")
    sY, cY = sn(q["yaw"]), cs(q["yaw"])
    chest, la = 3*sY, 1 - .35*q["degrade"]
    sx = (-21 if which == "A" else 21)*cY*widths(q)[3] + chest
    a1, a2 = q["arm" + which]
    x = sx + 34*la*sn(a1) + 32*la*sn(a1 + a2)
    y = -66 + 34*la*cs(a1) + 32*la*cs(a1 + a2) - 11
    a = math.radians(q["lean"])
    return (q["x"] + q["s"]*(x*math.cos(a) - y*math.sin(a)), q["y"] + q["s"]*(x*math.sin(a) + y*math.cos(a)))


def arm_points(p: Params, which: str) -> tuple[Point, Point, Point]:
    """Arm `which`'s shoulder, elbow and hand in scene coordinates, after degrade, `lean` and `s`; a hand in a
    pocket rests on the hip, as the figure draws it."""
    q = grounded(checked({**DEF, **shaped(p)}))
    if q["degrade"]:
        q = rested(q)
    sY, cY = sn(q["yaw"]), cs(q["yaw"])
    chest, la = 3*sY, 1 - .35*q["degrade"]
    _, _, hw, k = widths(q)
    sh = ((-21 if which == "A" else 21)*cY*k + chest, -66.0)
    a1, a2 = q["arm" + which]
    if q["pocket"] in (which, "both"):
        side = 1 if sh[0] >= 0 else -1
        a1, a2 = reach(sh, (side*(hw - 1), -10), L1=34*la, L2=32*la, out=side)
    el = (sh[0] + 34*la*sn(a1), sh[1] + 34*la*cs(a1))
    hd = (el[0] + 32*la*sn(a1 + a2), el[1] + 32*la*cs(a1 + a2))
    a = math.radians(q["lean"])
    def scene(pt: Point) -> Point:
        x, y = pt
        return (q["x"] + q["s"]*(x*math.cos(a) - y*math.sin(a)), q["y"] + q["s"]*(x*math.sin(a) + y*math.cos(a)))
    return scene(sh), scene(el), scene(hd)


def mouth(p: Params) -> Point:
    """approximate screen position of a figure's mouth (for aiming tails)."""
    q = dict(DEF); q.update(shaped(p))
    q = grounded(checked(q))
    match q["cutout"]:
        case "edge":
            return (q["x"], q["y"] + (NECK - 6*q["head_size"]) * q["s"])
        case "back":
            return (q["x"], q["y"] + (NECK - HEAD_UP*q["head_size"]) * q["s"])
    H = q["hyaw"] if q["hyaw"] is not None else q["yaw"]
    s = q["s"]; chest = 3*sn(q["yaw"])
    hs, hdx, hy, _ = head_at(q)
    pf, turn = pitched(q, H)
    x, y, _ = _mouth_at(q["mouth"], H, pf, hull(face_points(H, pf, q["head"])) if cs(H) > -.25 else None)   # from behind, it is hidden
    mx, my = chest*.5 + hdx + hs*x, hy + hs*y
    if turn:   # a profile's nod turns the head round the neck
        hx, t = chest*.5 + hdx, math.radians(turn)
        mx, my = hx + (mx - hx)*math.cos(t) - (my - NECK)*math.sin(t), NECK + (mx - hx)*math.sin(t) + (my - NECK)*math.cos(t)
    a = math.radians(q["lean"]); x2 = mx*math.cos(a) - my*math.sin(a); y2 = mx*math.sin(a) + my*math.cos(a)
    return (q["x"] + s*x2, q["y"] + s*y2)



def head_outline(p: Params) -> list[Point]:
    """Points round a figure's head (a circle as wide as the hair cap) in scene coordinates, after drift, `tilt`,
    `lean` and `s`: what a balloon's tail must not end on."""
    q = grounded(checked({**DEF, **shaped(p)}))
    s, n = q["s"], 36
    if q["cutout"]:   # a cardboard figure's head sits where an upright person's does; edge on, it is 7% as wide
        w = .07*1.1 if q["cutout"] == "edge" else 1.07   # edge on, the nose is its widest point
        size = q["head_size"]
        return [(q["x"] + s*size*R*w*cs(a), q["y"] + s*(NECK - HEAD_UP*size + size*R*1.07*sn(a))) for a in range(0, 360, 360//n)]
    hs, hdx, hy, htilt = head_at(q)
    hx = 3*sn(q["yaw"])*.5 + hdx
    t = math.radians(q["tilt"] + htilt + pitched(q, q["hyaw"] if q["hyaw"] is not None else q["yaw"])[1])   # about the neck, (hx, -82)
    cx, cy = hx + (NECK - hy)*math.sin(t), NECK - (NECK - hy)*math.cos(t)
    a = math.radians(q["lean"])
    out = []
    for d in range(0, 360, 360//n):
        x, y = cx + hs*R*1.07*cs(d), cy + hs*R*1.07*sn(d)
        out.append((q["x"] + s*(x*math.cos(a) - y*math.sin(a)), q["y"] + s*(x*math.sin(a) + y*math.cos(a))))
    return out


INK_PAD = 1.0   # half the widest stroke round a head's outline (1.9, round at the joins), at s=1 and above


def _quad(p0: Point, c: Point, p1: Point, n: int = 16) -> list[Point]:
    """n+1 points along a quadratic curve."""
    return [((1-t)**2*p0[0] + 2*(1-t)*t*c[0] + t*t*p1[0], (1-t)**2*p0[1] + 2*(1-t)*t*c[1] + t*t*p1[1])
            for t in (i/n for i in range(n + 1))]


def head_drawn(q: Params) -> list[Point]:
    """The hull round a head as `head` draws it, in its own coordinates (centred, radius R, before drift's scale):
    the hair cap or a bald skull and its ears, the bangs' roots, the face's chin, jaw and nose, spikes, a ponytail or long hair, and their
    outline's ink, wavy hair to its ripples. Not sweat, shock lines, emanations or a thinking ring, which stand off the head."""
    H = q["hyaw"] if q["hyaw"] is not None else q["yaw"]
    pf, _ = pitched(q, H)
    cut = lat(-.34*R, pf) - 2   # where the bangs root, as wide as .97 of the cap: past its round at the sides
    crown = crown_radius(q)
    pts = [(crown*cs(a), crown*sn(a)) for a in range(0, 360, 5)] + face_points(H, pf, q.get("head"))
    if q["hairstyle"] == "bald":   # no bangs, but ears that stand out
        ear = ear_height(pf)
        pts += [(x + rx*cs(a), ear + 6*sn(a)) for x, rx in bald_ears(H) for a in range(0, 360, 20)]
    elif cs(H) > -0.25:   # from behind, the hair is one round
        pts += [(-.97*RH, cut), (.97*RH, cut)]
    if q["hairstyle"] in ("pony", "long"):
        pts += [c for curve in hair_mass(q["hairstyle"], H) for c in _quad(*curve)]
    if q.get("headphones"):
        band, cups = headphone_parts(H, pf, crown)
        # the band's outline is wider than a head's, and a cup's rim is round: both a little proud of their points
        pts += outset(band, 1.8) + [(x + (rx + .5)*cs(a), y + (ry + .5)*sn(a)) for x, y, rx, ry in cups for a in range(0, 360, 20)]
    if q["hairstyle"] == "wavy":   # each ripple stays within its bulge of the straight stretch
        pts += outset([pt for a, b, _, _ in wavy_mass(H) for pt in (a, b)], WAVE)
    spike = .38*(1 - ramp(q.get("degrade", 0), 0, .45))   # as `head` shrinks them
    if q["hairstyle"] == "spiky" and spike > .02:
        pts += [tip for _, tip, _ in spikes(H, spike)]
    if q["hairstyle"] == "quiff" and spike > .02:
        a, b, c, d, e = quiff(H, QUIFF*spike/.38)
        pts += _quad(a, b, c) + _quad(c, d, e)
    return outset(pts, INK_PAD/enlargement(q)/q.get("head_size", 1))


def head_silhouette(p: Params) -> list[Point]:
    """Points round a figure's head as drawn, hair and outline included, in scene coordinates after drift,
    `tilt`, `lean` and `s`: what a balloon's tail stops short of, and the lint measures to. A cutout's is its
    `head_outline` and the ink round it."""
    q = grounded(checked({**DEF, **shaped(p)}))
    if q["cutout"]:
        even = 1 if q["cutout"] == "back" else enlargement(q)   # a cardboard back's line is brown, not ink, so it grows with `s`
        return outset(head_outline(p), INK_PAD*q["s"]/even)
    s = q["s"]
    hs, hdx, hy, htilt = head_at(q)
    hx = 3*sn(q["yaw"])*.5 + hdx
    t = math.radians(q["tilt"] + htilt + pitched(q, q["hyaw"] if q["hyaw"] is not None else q["yaw"])[1])   # about the neck, (hx, -82)
    a = math.radians(q["lean"])
    out = []
    for lx, ly in head_drawn(q):
        dx, dy = hs*lx, hy - NECK + hs*ly   # from the neck
        x, y = hx + dx*math.cos(t) - dy*math.sin(t), NECK + dx*math.sin(t) + dy*math.cos(t)
        out.append((q["x"] + s*(x*math.cos(a) - y*math.sin(a)), q["y"] + s*(x*math.sin(a) + y*math.cos(a))))
    return out


HAIR = frozendict(spiky=(11.0, 6.0), quiff=(13.0, 4.0))   # how far a hairstyle reaches above and beside the head's outline, at s=1
HAIR_REST = (2.0, 0.0)   # every other hairstyle's
PHONES = (5.0, 7.0)   # and how far headphones do: their band above, a cup beside
SHOE = (15, 6, 8)   # how far a shoe reaches beyond its foot point: sideways, up and down, outline included
CUTOUT_BOX = frozendict(edge=(-3, -142, 3, 100), back=(-50, -132, 30, 100))   # a cutout's box about (x, y), at s=1


def extent(p: Params, shot: str = "wide") -> Box:
    """The box (x0, y0, x1, y1) in scene coordinates a camera frames a person by: the top of the hair, the hands
    and the shoes for a `wide` shot; down to the hips (with any hand above them) for `medium`; the head and
    shoulders to mid-chest for `close`. Held objects and what the figure gives off aren't counted."""
    q = grounded(checked({**DEF, **shaped(p)}))
    s = q["s"]
    head = head_outline(p)
    up, out = HAIR.get(q["hairstyle"], HAIR_REST)
    if q.get("headphones"):
        up, out = max(up, PHONES[0]), max(out, PHONES[1])
    up, out = up*q["head_size"], out*q["head_size"]
    top = min(y for _, y in head) - s*up
    hx0, hx1 = min(x for x, _ in head) - s*out, max(x for x, _ in head) + s*out
    if q["cutout"]:
        bx0, by0, bx1, by1 = CUTOUT_BOX[q["cutout"]]
        taller, wider = HEAD_TOP*(q["head_size"] - 1), (0 if q["cutout"] == "edge" else 13*q["build"])   # beyond a usual head and body
        box = (q["x"] + s*(bx0 - wider), q["y"] + s*(by0 - taller), q["x"] + s*(bx1 + wider), q["y"] + s*by1)
        return box if shot == "wide" else (box[0], box[1], box[2], q["y"] + s*(-47 if shot == "close" else 10))
    arms = [pt for w in ("A", "B") for pt in arm_points(p, w)]
    half, root = 8 + 2*q["build"], girths(q)[2]   # half an arm's thickness, outline included, and where the legs root
    if shot == "close":
        xs = [hx0, hx1, arms[0][0] - half*s, arms[3][0] + half*s, arms[0][0] + half*s, arms[3][0] - half*s]   # head, shoulders
        return (min(xs), top, max(xs), q["y"] - 47*s)
    hands = [arms[2], arms[5]]
    if q["degrade"]:
        q = rested(q)
    cY = cs(q["yaw"])
    feet: list[Point] = []
    thick = SOLE*q["build"]
    for hip, leg, side in (((-root*cY, -2), q["legA"], -1), ((root*cY, -2), q["legB"], 1)):
        if isinstance(leg, Mapping):
            knee, ft, _, _ = posed_leg(hip, -side*10*sn(q["yaw"]), leg, side, q["yaw"])
        else:
            a, b = leg
            knee = (hip[0] + 46*sn(a), hip[1] + 46*cs(a))
            ft = (knee[0] + 46*sn(a + b), knee[1] + 46*cs(a + b))
        feet += [(q["x"] + s*knee[0], q["y"] + s*knee[1]), (q["x"] + s*(ft[0] - SHOE[0] - thick), q["y"] + s*(ft[1] - SHOE[1] - thick)),
                 (q["x"] + s*(ft[0] + SHOE[0] + thick), q["y"] + s*(ft[1] + SHOE[2] + thick))]
    shapes, pocketed = hand_shapes(q), {"A", "B"} if q["pocket"] == "both" else {q["pocket"]}
    reach = [12 if w in pocketed else REACH.get(shapes[w], 12) for w in ("A", "B")]
    pad = [(x + d, y + e) for (x, y), r in zip(hands, reach) for d in (-r*s, r*s) for e in (-r*s, r*s)]   # the hand's shape
    sleeves = [(x + d, y) for x, y in arms for d in (-half*s, half*s)]
    pts = head + [(hx0, top), (hx1, top)] + arms + sleeves + pad + feet
    if shot == "medium":
        waist = q["y"] + 10*s
        xs = [x for x, y in pts if y <= waist]
        return (min(xs), top, max(xs), waist)
    xs, ys = [x for x, _ in pts], [y for _, y in pts]
    return (min(xs), min(top, min(ys)), max(xs), max(ys))
