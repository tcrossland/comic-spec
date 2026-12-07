"""A wristwatch seen head-on. The default `digital` face is a 1980s alarm chronograph: a resin case with the stubs
of its strap and side buttons, a black face with a coloured line round it, and a grey LCD showing the time in
seven-segment digits. The `roman` and `arabic` faces are older analogue watches: a round metal case with a crown, and
a dial with hands, numbered in Roman or Arabic numerals. It draws no maker's name, model number or badge; any label
across the face is the strip's own."""
import html as _html
import math
import re
from collections.abc import Callable, Sequence
from typing import Literal

from .geometry import INK, Markup, Point, E, P, f, poly, shade, sn, cs
from . import segments
from .lettering import family
from .segments import WATCH_FONT

TIME = re.compile(r"(\d{1,2}):(\d{2})")
FACES = ("digital", "roman", "arabic")
DIGITAL_ONLY = ("day", "date", "pm", "legends", "bezel", "trim", "lcd", "digits")
ROMAN = ("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI")   # IIII, as watch dials have it
# per face: the numerals' font, size (in hundredths of the watch's width), weight and radius; and the default colours
NUMERALS = {"roman": (family("fraunces", "Georgia", "serif"), 5.6, 600, 23), "arabic": (WATCH_FONT, 5.4, 400, 24)}
ANALOGUE = {"roman": {"case": "#C9A84A", "strap": "#6B4428", "dial": "#F3EBD3"},
            "arabic": {"case": "#B4B8BE", "strap": "#2A2A2A", "dial": "#FAFAF6"}}
SECONDS_HAND = "#B83A2E"


def _whole(v: object, lo: int, hi: int, what: str) -> int:
    """`v`, refused unless it is a whole number from lo to hi."""
    if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
        raise ValueError(f"watch: {what} must be a whole number from {lo} to {hi}, not {v!r}")
    return v


def _amount(v: object, lo: float, hi: float, what: str) -> float:
    """`v`, refused unless it is a number from lo to hi (so not a bool, nan or inf)."""
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
        raise ValueError(f"watch: {what} must be a number from {lo:g} to {hi:g}, not {v!r}")
    return float(v)


Bend = Callable[[Point], Point]
DRIPS = ((-.34, 1.0, .2), (.3, .55, .15))   # each drip: where it hangs (in radii from the centre), how long, how wide


def _melting(melt: float, x: float, y: float, r: float, over: float | None, drip: bool = True) -> Bend:
    """The map a melting watch is drawn through, for a case of radius r centred on (x, y). Its top third stays as
    it is; below that a point sinks further the lower it is, the case bellying out as it pools, and under each of
    `DRIPS` it runs on down (not with `drip` off, as a strap is drawn). Across an edge at `over` the part above
    lies on a top, seen from the side and so squeezed towards the edge, and the part below hangs, with a swell
    where it turns the edge."""
    def bend(p: Point) -> Point:
        v = max(0.0, (p[1] - (y - .35*r))/(1.35*r))   # 0 down to where the melt starts, 1 at the case's foot
        dy = melt*r*(.22*v*v + .3*v**3)
        if drip:
            dy += sum(melt*r*long*math.exp(-(((p[0] - x)/r - at)/wide)**2)*min(v, 1.25)**3 for at, long, wide in DRIPS)
        bx, by = x + (p[0] - x)*(1 + .2*melt*math.sin(math.pi*min(v, 1))), p[1] + dy
        if over is None:
            return bx, by
        if by < over:   # drawn in a little as it recedes, by a quarter at most however far the edge is
            return x + (bx - x)*(1 - .0012*min(over - by, 200)), over - .34*(over - by)
        k = (by - over)/(.25*r)   # the swell starts from nothing at the edge, so the outline doesn't step there
        return x + (bx - x)*(1 + .1*k*math.exp(1 - k)), by
    return bend


def _run(pts: Sequence[Point], bend: Bend, n: int = 10, closed: bool = True) -> list[Point]:
    """A polygon's points through `bend`, each side cut into n so that a straight side can curve."""
    ends = list(pts) + ([pts[0]] if closed else [])
    cut = [(a[0] + (b[0] - a[0])*k/n, a[1] + (b[1] - a[1])*k/n) for a, b in zip(ends, ends[1:]) for k in range(n)]
    return [bend(v) for v in (cut if closed else cut + [ends[-1]])]


def _ring(x: float, y: float, r: float, bend: Bend, a0: int = 0, a1: int = 360) -> list[Point]:
    """A circle's points through `bend`, or its arc from a0 to a1 degrees clockwise from twelve."""
    return [bend((x + r*sn(a), y - r*cs(a))) for a in range(a0, a1, 2)]


def _line(pts: Sequence[Point]) -> str:
    return "M" + " L".join(f"{f(px)} {f(py)}" for px, py in pts)


def _set(text: str, at: Point, bend: Bend, slip: Point = (0, 0), turn: float = 0, **a: object) -> Markup:
    """A line of text set at `at` and carried through `bend`: moved, turned and stretched as the surface is there,
    by the map's slope at that point; then slid by `slip` and turned `turn` degrees where it has come loose."""
    e = .5
    (bx, by), (xa, ya), (xb, yb) = bend(at), bend((at[0] + e, at[1])), bend((at[0], at[1] + e))
    (a1, b1), (c1, d1) = ((xa - bx)/e, (ya - by)/e), ((xb - bx)/e, (yb - by)/e)   # where the map sends each axis
    c, s = cs(turn), sn(turn)
    m = " ".join(f"{v:.4f}".rstrip("0").rstrip(".") for v in (a1*c + c1*s, b1*c + d1*s, c1*c - a1*s, d1*c - b1*s))
    return E("text", text, transform=f"matrix({m} {f(bx + slip[0])} {f(by + slip[1])})", **a)


def _limp(root: Point, a: float, length: float, half: float, droop: float, tail: float) -> tuple[list[Point], list[Point]]:
    """A hand from `root` pointing `a` degrees clockwise from twelve whose outer two fifths turn towards straight
    down, by `droop` (0 for a straight hand, 1 for a tip turned a right angle at most): its outline, widest at .28
    of its length as `_hand`'s is with `tail` behind the centre, and the line down its middle. The inner part stays
    straight, so the hand still points at the time."""
    turn = (180 - a) % 360 - (360 if (180 - a) % 360 > 180 else 0)   # the short way round to six o'clock
    turn = max(-90.0, min(90.0, turn))   # a hand at twelve turns to the right, as one just past it does
    n, pos = 16, root
    mid: list[tuple[Point, float, float]] = []
    for k in range(n + 1):
        s = k/n
        at = a + turn*droop*max(0.0, (s - .6)/.4)**1.5
        mid.append((pos, at, half*(s/.28 if s < .28 else (1 - s)/.72)))
        pos = (pos[0] + length/n*sn(at), pos[1] - length/n*cs(at))
    back = (root[0] - tail*sn(a), root[1] + tail*cs(a))
    left = [(q[0] + wide*cs(at), q[1] + wide*sn(at)) for q, at, wide in mid]
    right = [(q[0] - wide*cs(at), q[1] - wide*sn(at)) for q, at, wide in mid]
    return [back] + left + right[::-1], [back] + [q for q, _, _ in mid]


def _soft(x: float, y: float, w: float, hh: int, mm: int, ss: int | None, label: str, face: str, case: str,
          strap_c: str, dial: str, bare: bool, melt: float, over: float | None, limp: bool = True) -> Markup:
    """The analogue watch `_analogue` draws, melted by `melt`: its case, dial and ticks carried through
    `_melting`'s map as sampled outlines, with the case's side showing under it and light along its rim; a strap,
    if it has one, sagging without running; the numerals as text turned to the surface, the lower ones sliding
    loose; and the hands reaching to where the dial has carried their marks, their ends gone limp unless `limp` is
    off, the minute hand's more than the hour hand's. With `melt` 0 it is the rigid watch, part for part, which a
    test holds it to."""
    u = w/100
    r, rd = 42*u, 35*u
    bend, calm = _melting(melt, x, y, r, over), _melting(melt, x, y, r, over, drip=False)
    box = lambda x0, y0, bw, bh: [(x0, y0), (x0 + bw, y0), (x0 + bw, y0 + bh), (x0, y0 + bh)]
    rim = _ring(x, y, r, bend)
    hung = [(px + 7*u, py + 5*u) for px, py in rim if over is not None and py >= over]
    shadow = P(poly(hung), fill="#000000", stroke="none", opacity=".2") if len(hung) > 2 else ""   # on the front it hangs down
    strap = lugs = crown = ""
    if not bare:
        strap = "".join(P(poly(_run([(x - 17*u, y + d*30*u), (x - 16*u, y + d*(r + 20*u)), (x + 16*u, y + d*(r + 20*u)),
                                     (x + 17*u, y + d*30*u)], calm)), fill=strap_c, sw=2) for d in (-1, 1))
        lugs = "".join(P(poly(_run(box(x + sx*19.5*u - 2.5*u, y + d*42*u - 8*u, 5*u, 16*u), calm)), fill=case, sw=1.4)
                       for sx in (-1, 1) for d in (-1, 1))
        crown = P(poly(_run(box(x + r - u, y - 5*u, 7*u, 10*u), calm)), fill=case, sw=1.4)
    side = light = pooled = ""
    if melt:   # the case's side, a little lower and in shade; light on its upper left; shade pooled in the dial's foot
        side = P(poly([(px + 1.2*u*melt, py + 7*u*melt) for px, py in rim]), fill=shade(shade(case)), sw=2)
        light = P(_line(_ring(x, y, r - 3.2*u, bend, 285, 345)), stroke="#FFFFFF", sw=round(1.6*u, 2), opacity=".5")
        pooled = P(poly(_ring(x, y, rd, bend, 110, 252) + _ring(x, y, rd - 7*u, bend, 110, 252)[::-1]),
                   fill="#000000", stroke="none", opacity=f"{.1*melt:.2f}")
    body = (P(poly(rim), fill=case, sw=2.4)
            + P(poly(_ring(x, y, rd + 1.5*u, bend)), sw=1, opacity=".35")
            + P(poly(_ring(x, y, rd, bend)), fill=dial, sw=1.2))
    def tick(a: int) -> Markup:
        deep = 4 if a % 30 == 0 else 3
        return P(_line([bend((x + q*sn(a), y - q*cs(a))) for q in (rd - 1.5*u, rd - deep*u)]),
                 sw=round(.9*u if a % 30 == 0 else .35*u, 2))
    ticks = "".join(tick(a) for a in range(0, 360, 6))
    font, size, weight, rn = NUMERALS[face]
    names = ROMAN if face == "roman" else tuple(str(n or 12) for n in range(12))
    def numeral(i: int, t: str) -> Markup:
        low = max(0.0, -cs(30*i))   # how far below the centre it sits: the lower numerals slide, turning as they go
        return _set(t, (x + rn*u*sn(30*i), y - rn*u*cs(30*i) + .36*size*u), bend,
                    (melt*r*.08*sn(30*i)*low, melt*r*.2*low**1.5), melt*34*sn(30*i + 20)*low, fill=INK,
                    font_size=f(size*u), font_weight=weight, font_family=font, text_anchor="middle",
                    letter_spacing="-.02em" if face == "roman" else "0")
    numerals = "".join(numeral(i, t) for i, t in enumerate(names))
    letters = (_set(_html.escape(label), (x, y - 11*u), bend, fill=INK,
                    font_size=f(min(3.4*u, 30*u/(.7*len(label)))), font_family=font, text_anchor="middle",
                    letter_spacing=".08em") if label else "")
    sec, root = ss or 0, bend((x, y))
    def hand(a: float, length: float, half: float, droop: float, tail: float) -> tuple[list[Point], list[Point]]:
        tx, ty = bend((x + length*sn(a), y - length*cs(a)))   # where the dial has carried the hand's mark
        return _limp(root, math.degrees(math.atan2(tx - root[0], root[1] - ty)), math.hypot(tx - root[0], ty - root[1]),
                     half, droop*melt if limp else 0, tail)
    hands = (P(poly(hand((hh % 12)*30 + mm*.5 + sec/120, 17*u, 1.6*u, .4, .14*17*u)[0]), fill=INK, sw=.6)
             + P(poly(hand(mm*6 + sec*.1, 27*u, 1.2*u, .8, .14*27*u)[0]), fill=INK, sw=.6))
    if ss is not None:
        hands += P(_line(hand(ss*6, 30*u, 0, 1, 6*u)[1]), stroke=SECONDS_HAND, sw=round(.5*u, 2))
    cap = P(poly(_ring(x, y, 1.4*u, bend)), fill=SECONDS_HAND if ss is not None else INK, sw=.6)
    on = sorted(px for px, py in rim if over is not None and abs(py - over) < 3*u)
    crease = (P(f"M{f(on[0] + 2*u)} {f(over)} Q{f((on[0] + on[-1])/2)} {f(over + 2.5*u)} {f(on[-1] - 2*u)} {f(over)}",
                sw=1, opacity=".45") if on and over is not None and on[-1] - on[0] > 4*u else "")   # where it turns the edge
    return (shadow + strap + lugs + crown + side + body + light + pooled + ticks + numerals + letters + hands + cap
            + crease)


def watch(x: float = 310, y: float = 230, w: float = 220, time: str = "10:58", seconds: int | None = None,
          day: str | None = None, date: int | None = None, pm: bool | None = None, label: object = "",
          legends: bool | None = None, face: str = "digital", case: str | None = None,
          strap: str | bool | None = None,
          dial: str | None = None, bezel: str | None = None, trim: str | None = None, lcd: str | None = None,
          digits: str | None = None, melt: float | None = None, over: float | None = None,
          hands: Literal["limp", "straight"] | None = None) -> Markup:
    """A watch `w` wide centred on (x, y), showing `time` (H:MM or HH:MM, 24 hours at most) and, if given, `seconds`
    (0 to 59), with `label` across its face. `face` is `digital` (the default), `roman` or `arabic`; `case` and
    `strap` colour any of them, and `dial` an analogue one's dial.

    A digital face shows the time in large seven-segment digits, the seconds smaller beside them, and `day` (up to
    two seven-segment characters, such as SA) and `date` (1 to 31) along the LCD's top; `pm` adds a PM mark, the
    label runs above the LCD in `trim`, and `legends` (on by default) puts LIGHT and MODE by the buttons. `bezel` is
    the line round its face, `lcd` and `digits` its display's colours. These keys are for a digital face only.

    An analogue face shows the time with an hour and a minute hand, and the seconds, if given, with a red seconds
    hand; the label sits under the twelve.

    `strap: false` leaves an analogue watch's strap, lugs and crown off: a bare case, as a wall clock is.

    `melt`, from 0 to 1, softens an analogue watch: its top third holds, and below that it sags, bellies out and
    runs down in drips, its side showing under it; the lower numerals slide loose and the hands' ends go limp
    (`hands: straight` keeps them straight). `over`, a
    scene y, is an edge it lies across: above it the watch lies on a top, seen from the side, and below it hangs
    down."""
    m = TIME.fullmatch(str(time))
    if not m or not 0 <= int(m[1]) <= 23 or not 0 <= int(m[2]) <= 59:
        hint = "" if isinstance(time, str) else '; quote it in YAML, as time: "3:45"'   # YAML reads 3:45 as 225
        raise ValueError(f"watch: time must be H:MM or HH:MM, from 0:00 to 23:59, not {time!r}{hint}")
    if isinstance(w, bool) or not isinstance(w, (int, float)) or not 0 < w < math.inf:
        raise ValueError(f"watch: w must be a number above 0, not {w!r}")
    label = "" if label is None else str(label)   # null draws no label, not the word None
    if face not in FACES:
        raise ValueError(f"watch: face must be digital, roman or arabic, not {face!r}")
    if seconds is not None:
        _whole(seconds, 0, 59, "seconds")
    if strap is not None and not isinstance(strap, (str, bool)):
        raise ValueError(f"watch: strap must be a colour, or false for no strap, not {strap!r}")
    soft = 0.0 if melt is None else _amount(melt, 0, 1, "melt")
    edge = None if over is None else _amount(over, -10000, 10000, "over")
    if soft and face == "digital":
        raise ValueError("watch: melt is for a roman or arabic face only, not a digital one")
    if edge is not None and not soft:
        raise ValueError("watch: over is the edge a melting watch lies across; give a melt above 0 too")
    if hands is not None and (not isinstance(hands, str) or hands not in ("limp", "straight")):
        raise ValueError(f"watch: hands must be limp or straight, not {hands!r}")
    if hands is not None and not soft:
        raise ValueError("watch: hands is how a melting watch's hands are drawn; give a melt above 0 too")
    if face != "digital":
        given = [k for k, v in (("day", day), ("date", date), ("pm", pm), ("legends", legends), ("bezel", bezel),
                                ("trim", trim), ("lcd", lcd), ("digits", digits)) if v is not None]
        if given:
            raise ValueError(f"watch: {given[0]} is for a digital face only, not a {face} one")
        colours = ANALOGUE[face]
        parts = (x, y, w, int(m[1]), int(m[2]), seconds, label, face, case or colours["case"],
                 strap if isinstance(strap, str) and strap else colours["strap"], dial or colours["dial"],
                 strap is False)
        return _soft(*parts, soft, edge, hands != "straight") if soft else _analogue(*parts)
    if dial is not None:
        raise ValueError("watch: dial is for a roman or arabic face only; a digital face takes lcd")
    if strap is False:
        raise ValueError("watch: strap: false is for a roman or arabic face only; a digital face keeps its strap")
    return _digital(x, y, w, m, seconds, day, date, bool(pm), label, True if legends is None else legends,
                    case or "#1E1E1E", strap if isinstance(strap, str) and strap else "#141414", bezel or "#2F5FB0", trim or "#C9A84A", lcd or "#B4B8B0",
                    digits or "#1E1E1E")


def _digital(x: float, y: float, w: float, m: re.Match[str], seconds: int | None, day: str | None,
             date: int | None, pm: bool, label: str, legends: bool, case: str, strap_c: str, bezel: str, trim: str,
             lcd: str, digits: str) -> Markup:
    """The digital face, its arguments checked and its colours resolved by `watch`."""
    u = w/100   # one hundredth of the watch's width
    h = 88*u
    top, bot, x0, x1 = y - h/2, y + h/2, x - w/2, x + w/2
    strap = "".join(P(f"M{f(x - 31*u)} {f(e)} L{f(x - 29*u)} {f(e + d*20*u)} H{f(x + 29*u)} L{f(x + 31*u)} {f(e)}Z",
                      fill=strap_c, sw=2) for e, d in ((top, -1), (bot, 1)))
    buttons = "".join(E("rect", x=f(bx), y=f(by - 4*u), width=f(7*u), height=f(8*u), rx=f(2*u), fill="#A8A8A8",
                        stroke=INK, stroke_width=1.4)
                      for bx, by in ((x0 - 6*u, y - 16*u), (x0 - 6*u, y + 18*u), (x1 - u, y + 18*u)))
    c = 9*u   # the case's chamfered corners
    body = P(f"M{f(x0 + c)} {f(top)} H{f(x1 - c)} L{f(x1)} {f(top + c)} V{f(bot - c)} L{f(x1 - c)} {f(bot)} "
             f"H{f(x0 + c)} L{f(x0)} {f(bot - c)} V{f(top + c)}Z", fill=case, sw=2.4)
    face = (E("rect", x=f(x0 + 7*u), y=f(top + 7*u), width=f(86*u), height=f(74*u), rx=f(5*u), fill="#0B0B0D",
              stroke="#3A3A3E", stroke_width=1)
            + E("rect", x=f(x0 + 9.5*u), y=f(top + 9.5*u), width=f(81*u), height=f(69*u), rx=f(4*u), fill="none",
                stroke=bezel, stroke_width=f(1.6*u)))
    lx0, ly0, lw, lh = x - 37*u, y - 14*u, 74*u, 38*u
    screen = E("rect", x=f(lx0), y=f(ly0), width=f(lw), height=f(lh), rx=f(4*u), fill=lcd, stroke=INK,
               stroke_width=1.2)
    letters = ""
    if label:
        size = min(5.6*u, 72*u/(.84*len(label)))   # shrunk to fit across the face: a wide face's letters run ~.8em
        letters += E("text", _html.escape(label), x=f(x), y=f(top + 21*u), fill=trim, font_size=f(size),
                     font_weight=700, text_anchor="middle", font_family=WATCH_FONT, letter_spacing=".04em")
    if legends:
        letters += "".join(E("text", t, x=f(x0 + 12*u), y=f(by), fill="#E8E8E8", font_size=f(4.2*u),
                             font_family=WATCH_FONT, letter_spacing=".04em")
                           for t, by in (("LIGHT", ly0 - 6*u), ("MODE", ly0 + lh + 8*u)))
    BW, BG, SW, SG = 8.5*u, 2.6*u, 5.6*u, 2*u   # large and small characters' widths and gaps
    def big(text: str, cx: float, top: float, where: str) -> Markup:
        return segments.digits(text, cx, top, digits, where, w=BW, h=17*u, t=2.2*u, slant=0, gap=BG, unlit=".07")
    def small(text: str, cx: float, top: float, where: str) -> Markup:
        return segments.digits(text, cx, top, digits, where, w=SW, h=11*u, t=1.6*u, slant=0, gap=SG, unlit=".07")
    hh, mm = int(m[1]), m[2]
    pair_w, small_w = segments.width("88", BW, BG), segments.width("88", SW, SG)
    row_w = 2*pair_w + 4.5*u + (3*u + small_w if seconds is not None else 0)
    hx = x - row_w/2 + pair_w/2
    mx = hx + pair_w + 4.5*u
    btop = ly0 + lh - 21*u
    shown = (big(f"{hh:>2}", hx, btop, "watch: time")
             + "".join(E("circle", cx=f(hx + pair_w/2 + 2.25*u), cy=f(btop + 17*u*k), r=f(1.2*u), fill=digits)
                       for k in (.3, .7))
             + big(mm, mx, btop, "watch: time"))
    if seconds is not None:
        shown += small(f"{seconds:02}", mx + pair_w/2 + 3*u + small_w/2, btop + 6*u,
                       "watch: seconds")
    stop = ly0 + 3.5*u
    if day is not None:
        if len(str(day)) > 2:
            raise ValueError(f"watch: day must be at most two characters, such as SA, not {day!r}")
        shown += small(str(day).rjust(2), x - 4*u, stop, "watch: day")
    if date is not None:
        shown += small(f"{_whole(date, 1, 31, 'date'):>2}", lx0 + lw - 11*u, stop, "watch: date")
    if pm:
        shown += E("text", "PM", x=f(lx0 + 4*u), y=f(stop + 9*u), fill=digits, font_size=f(5.4*u), font_weight=700,
                   font_family=WATCH_FONT)
    return strap + buttons + body + face + screen + letters + shown


def _hand(x: float, y: float, a: float, length: float, half: float, colour: str) -> Markup:
    """A sword-shaped hand from (x, y) pointing `a` degrees clockwise from twelve, `length` long and `half` wide at
    its widest, with a short tail behind the centre."""
    at = lambda d, s: (x + d*sn(a) + s*cs(a), y - d*cs(a) + s*sn(a))
    return P(poly([at(-.14*length, 0), at(.28*length, -half), at(length, 0), at(.28*length, half)]), fill=colour,
             stroke=INK, sw=.6)


def _analogue(x: float, y: float, w: float, hh: int, mm: int, ss: int | None, label: str, face: str, case: str,
              strap_c: str, dial: str, bare: bool = False) -> Markup:
    """A round analogue watch `w` wide (the case's diameter is 84 hundredths of it, the crown sticking out to the
    right) centred on (x, y), its hands at hh:mm and, if given, ss."""
    u = w/100
    r, rd = 42*u, 35*u   # the case's radius and the dial's
    strap = "".join(P(f"M{f(x - 17*u)} {f(y + d*30*u)} L{f(x - 16*u)} {f(y + d*(r + 20*u))} H{f(x + 16*u)} "
                      f"L{f(x + 17*u)} {f(y + d*30*u)}Z", fill=strap_c, sw=2) for d in (-1, 1))
    lugs = "".join(E("rect", x=f(x + sx*19.5*u - 2.5*u), y=f(y + d*42*u - 8*u), width=f(5*u), height=f(16*u),
                     rx=f(1.5*u), fill=case, stroke=INK, stroke_width=1.4)   # horns from under the case
                   for sx in (-1, 1) for d in (-1, 1))
    crown = E("rect", x=f(x + r - u), y=f(y - 5*u), width=f(7*u), height=f(10*u), rx=f(2*u), fill=case, stroke=INK,
              stroke_width=1.4)
    body = (E("circle", cx=f(x), cy=f(y), r=f(r), fill=case, stroke=INK, stroke_width=2.4)
            + E("circle", cx=f(x), cy=f(y), r=f(rd + 1.5*u), fill="none", stroke=INK, stroke_width=1, opacity=".35")
            + E("circle", cx=f(x), cy=f(y), r=f(rd), fill=dial, stroke=INK, stroke_width=1.2))
    ticks = "".join(P(f"M{f(x + (rd - 1.5*u)*sn(a))} {f(y - (rd - 1.5*u)*cs(a))} "
                      f"L{f(x + (rd - (4 if a % 30 == 0 else 3)*u)*sn(a))} "
                      f"{f(y - (rd - (4 if a % 30 == 0 else 3)*u)*cs(a))}", sw=round(.9*u if a % 30 == 0 else .35*u, 2))
                    for a in range(0, 360, 6))
    font, size, weight, rn = NUMERALS[face]
    names = ROMAN if face == "roman" else tuple(str(n or 12) for n in range(12))
    numerals = "".join(E("text", t, x=f(x + rn*u*sn(30*i)), y=f(y - rn*u*cs(30*i) + .36*size*u), fill=INK,
                         font_size=f(size*u), font_weight=weight, font_family=font, text_anchor="middle",
                         letter_spacing="-.02em" if face == "roman" else "0")
                       for i, t in enumerate(names))
    letters = (E("text", _html.escape(label), x=f(x), y=f(y - 11*u), fill=INK,
                 font_size=f(min(3.4*u, 30*u/(.7*len(label)))), font_family=font, text_anchor="middle",
                 letter_spacing=".08em") if label else "")
    sec = ss or 0
    hands = (_hand(x, y, (hh % 12)*30 + mm*.5 + sec/120, 17*u, 1.6*u, INK)
             + _hand(x, y, mm*6 + sec*.1, 27*u, 1.2*u, INK))
    if ss is not None:
        a = ss*6
        hands += P(f"M{f(x - 6*u*sn(a))} {f(y + 6*u*cs(a))} L{f(x + 30*u*sn(a))} {f(y - 30*u*cs(a))}",
                   stroke=SECONDS_HAND, sw=round(.5*u, 2))
    cap = E("circle", cx=f(x), cy=f(y), r=f(1.4*u), fill=SECONDS_HAND if ss is not None else INK, stroke=INK,
            stroke_width=.6)
    if bare:
        strap = lugs = crown = ""
    return strap + lugs + crown + body + ticks + numerals + letters + hands + cap
