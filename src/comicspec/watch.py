"""A digital watch seen head-on, in the style of a 1980s alarm chronograph: a resin case with the stubs of its strap
and side buttons, a black face with a coloured line round it, and a grey LCD showing the time in seven-segment
digits. It draws no maker's name, model number or badge; any label across the face is the strip's own."""
import html as _html
import re

from .geometry import INK, Markup, E, P, f
from . import segments
from .segments import WATCH_FONT

TIME = re.compile(r"(\d{1,2}):(\d{2})")


def _whole(v: object, lo: int, hi: int, what: str) -> int:
    """`v`, refused unless it is a whole number from lo to hi."""
    if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
        raise ValueError(f"watch: {what} must be a whole number from {lo} to {hi}, not {v!r}")
    return v


def watch(x: float = 310, y: float = 230, w: float = 220, time: str = "10:58", seconds: int | None = None,
          day: str | None = None, date: int | None = None, pm: bool = False, label: str = "", legends: bool = True,
          case: str = "#1E1E1E", bezel: str = "#2F5FB0", trim: str = "#C9A84A", lcd: str = "#B4B8B0",
          digits: str = "#1E1E1E") -> Markup:
    """A digital watch `w` wide centred on (x, y). The LCD shows `time` (H:MM or HH:MM, 24 hours at most) in large
    digits, `seconds` (0 to 59) smaller beside them, and `day` (up to two seven-segment characters, such as SA) and
    `date` (1 to 31) along its top; `pm` adds a PM mark. `label` runs across the face above the LCD in `trim`, and
    `legends` puts LIGHT and MODE by the buttons. Colours: `case`, `bezel` (the line round the face), `lcd`, `digits`."""
    m = TIME.fullmatch(str(time))
    if not m or not 0 <= int(m[1]) <= 23 or not 0 <= int(m[2]) <= 59:
        raise ValueError(f"watch: time must be H:MM or HH:MM, from 0:00 to 23:59, not {time!r}")
    if not w > 0:
        raise ValueError(f"watch: w must be above 0, not {w!r}")
    u = w/100   # one hundredth of the watch's width
    h = 88*u
    top, bot, x0, x1 = y - h/2, y + h/2, x - w/2, x + w/2
    strap = "".join(P(f"M{f(x - 31*u)} {f(e)} L{f(x - 29*u)} {f(e + d*20*u)} H{f(x + 29*u)} L{f(x + 31*u)} {f(e)}Z",
                      fill="#141414", sw=2) for e, d in ((top, -1), (bot, 1)))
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
        shown += small(f"{_whole(seconds, 0, 59, 'seconds'):02}", mx + pair_w/2 + 3*u + small_w/2, btop + 6*u,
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
