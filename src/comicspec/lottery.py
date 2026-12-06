"""A lottery's props, of our own design, with no lottery's name or logo: a `lottery_ticket` with its number, a street `kiosk`
with tickets in its window, and a `television` whose screen shows a draw. Scene space is ~620 x 460, ground at
y=425."""
import html as _html
import math
lazy from collections.abc import Callable

from .collage import _hex, _number
from .geometry import INK, Markup, E, P, f, poly, shade
from .held import TICKET, TICKET_BAND
from .kitchen import _words

GROUND = 425
GOLD, RULE = "#E2B33C", "#B9B2A0"   # a ticket's star, and its printed rules
SERIF, DISPLAY = "Fraunces, serif", "Bangers, Kalam, cursive"
DIGIT_W = .62   # a Fraunces digit's width against its size, a little over, so a number stays in its box
MOST_DIGITS = 5
# the kiosk's own colours: its body and its awning's stripe by default, its sign board, glass and hatch
KIOSK, AWNING, BOARD, GLASS, HATCH = "#A8433A", "#2F5F8A", "#F6EFD9", "#DCEBEC", "#23262B"
SIGN_MOST = 24   # the characters a sign board holds at a size that still reads
SIGN_W = .6   # a Bangers capital's width against its size, taken wide (a W) so any sign stays on its board
# the television's case and dark glass, and the draw on its screen: the studio's curtain and floor, a drum's
# brass and the pale balls
CASE, DARK, CURTAIN, FLOOR, BRASS, BALL = "#1B1D22", "#15171B", "#7A1F2B", "#3A2A22", "#C99A2E", "#F8F4E8"
SCREENS = ("draw", "off")


def _digits(name: str, v: object) -> str:
    """A ticket's or a draw's `number`: none for `null`, else a quoted string of one to five digits. A bare number is
    refused, since YAML reads `01230` as another number and drops a leading zero."""
    if v is None:
        return ""
    if not isinstance(v, str):
        raise ValueError(f'{name}: number must be digits in quotes, such as "01230" (YAML reads a bare number '
                         f"its own way and drops a leading zero), not {v!r}")
    if not (v.isascii() and v.isdigit() and len(v) <= MOST_DIGITS):
        raise ValueError(f"{name}: number must be one to {MOST_DIGITS} digits, not {v!r}")
    return v


def _star(cx: float, cy: float, r: float, fill: str) -> Markup:
    pts = [(cx + k*math.sin(math.pi*i/5), cy - k*math.cos(math.pi*i/5))
           for i in range(10) for k in (r if i % 2 == 0 else .42*r,)]
    return P(poly(pts), fill=fill, stroke="none", sw=0)


def _slip(number: str, band: str) -> Markup:
    """A ticket 100 wide and 46 high, centred on (0, 0): a coloured stub with a star, a perforation, and the number
    in a ruled box, or three rules where a number would be."""
    paper = E("rect", x=-50, y=-23, width=100, height=46, rx=2, fill=TICKET, stroke=INK, stroke_width=1.6)
    stub = (E("rect", x=-48.6, y=-21.6, width=24, height=43.2, fill=band) + _star(-36.6, -5, 8, GOLD)
            + P("M-43 9 H-30 M-43 14 H-33", stroke=TICKET, sw=1.4))
    tear = P("M-23 -22 V22", stroke=shade(TICKET, .68), sw=.9, stroke_dasharray="2 2")
    box = E("rect", x=-18, y=-18.5, width=63, height=37, fill="none", stroke=shade(TICKET, .72), stroke_width=.8)
    if number:
        size = math.floor(10*min(20, 55/(DIGIT_W*len(number))))/10
        words = E("text", _html.escape(number), x=13.5, y=f(-2 + size*.36), fill=INK, font_size=f(size),
                  font_family=SERIF, font_weight=600, text_anchor="middle", letter_spacing=".04em")
    else:
        words = P("M-10 -8 H37 M-10 -1 H37", stroke=RULE, sw=2.2)
    return paper + stub + tear + box + words + P("M-10 11 H37 M-10 15 H20", stroke=RULE, sw=.9)


def lottery_ticket(x: float = 310, y: float = 300, w: float = 90, number: str | None = None, rot: float = 0,
           color: str = TICKET_BAND) -> Markup:
    """A lottery ticket `w` wide, centred on (x, y) and turned `rot` degrees: a stub of `color` with a star, and
    its `number`, a quoted string of up to five digits (`"01230"`). The ticket a figure holds (`hold: [lottery_ticket, A]`)
    is this one, too small to read."""
    x, y = _number("lottery_ticket", "x", x, -10000, 10000), _number("lottery_ticket", "y", y, -10000, 10000)
    w, rot = _number("lottery_ticket", "w", w, 4, 4000), _number("lottery_ticket", "rot", rot, -360, 360)
    art = _slip(_digits("lottery_ticket", number), _hex("lottery_ticket", "color", color))
    return f'<g transform="translate({f(x)} {f(y)}) rotate({f(rot)}) scale({f(w/100)})">{art}</g>'


# ---------------- kiosk ----------------
# the kiosk standing on y = 0, centred on x = 0: a booth 180 wide and 250 high under a roof slab, a sign board
# standing on the roof and an awning hanging from it
def _awning(stripe: str) -> Markup:
    top, low, n = (-100, 100), (-110, 110), 10
    def at(edge: tuple[int, int], i: int) -> float:
        return edge[0] + (edge[1] - edge[0])*i/n
    stripes = "".join(P(poly([(at(top, i), -250), (at(top, i + 1), -250), (at(low, i + 1), -220), (at(low, i), -220)]),
                        fill=stripe if i % 2 == 0 else BOARD, stroke="none", sw=0) for i in range(n))
    hem = "".join(P(f"M{f(at(low, i))} -220 q{f((low[1] - low[0])/n/2)} 9 {f((low[1] - low[0])/n)} 0Z",
                    fill=stripe if i % 2 == 0 else BOARD, sw=1.4) for i in range(n))
    return hem + stripes + P(poly([(-100, -250), (100, -250), (110, -220), (-110, -220)]), sw=2.2)


def _sign(text: str) -> Markup:
    board = E("rect", x=-82, y=-302, width=164, height=40, rx=3, fill=BOARD, stroke=INK, stroke_width=2.2)
    if not text:
        return board
    size = math.floor(10*min(27, (150 - len(text))/(SIGN_W*len(text))))/10   # each letter is spaced 1 px on
    return board + E("text", _html.escape(text), x=0, y=f(-282 + size*.36), fill=INK, font_size=f(size),
                     font_family=DISPLAY, text_anchor="middle", letter_spacing="1")


def kiosk(x: float = 310, y: float = GROUND, w: float = 180, sign: str | None = "LOTERÍA", color: str = KIOSK,
          awning: str = AWNING) -> Markup:
    """A lottery kiosk standing on y and centred on x, its booth `w` wide (the awning and the sign's roof reach a
    little further): a booth of `color` with a striped `awning`, a board on the roof lettered with `sign` (the
    strip's own text, up to 24 characters; `null` leaves it blank, and a number or true letters as YAML read it), rows
    of tickets clipped up in the window and a hatch to buy at. The design is our own: it carries no lottery's name
    or logo."""
    x, y = _number("kiosk", "x", x, -10000, 10000), _number("kiosk", "y", y, -10000, 10000)
    w = _number("kiosk", "w", w, 8, 8000)
    body, stripe, text = _hex("kiosk", "color", color), _hex("kiosk", "awning", awning), _words(sign)
    if len(text) > SIGN_MOST:
        raise ValueError(f"kiosk: sign takes up to {SIGN_MOST} characters, not {len(text)}: {text[:20]!r}...")
    booth = (E("rect", x=-90, y=-250, width=180, height=250, fill=body, stroke=INK, stroke_width=2.4)
             + E("rect", x=-74, y=-84, width=148, height=58, rx=3, fill="none", stroke=shade(body, .7), stroke_width=2)
             + E("rect", x=-95, y=-14, width=190, height=14, fill=shade(body, .6), stroke=INK, stroke_width=2.2))
    glass = E("rect", x=-74, y=-212, width=148, height=110, fill=GLASS, stroke=INK, stroke_width=2.2)
    rows = "".join(f'<g transform="translate({cx} {cy}) scale(.3)">{_slip("", TICKET_BAND)}</g>'
                   for cy in (-196, -176, -156) for cx in (-52, -17.5, 17.5, 52))
    hatch = (E("rect", x=-30, y=-140, width=60, height=38, rx=2, fill=HATCH, stroke=INK, stroke_width=2)
             + E("rect", x=-22, y=-112, width=44, height=10, fill=shade(GLASS, .5), stroke="none"))
    shine = P("M-66 -150 L-40 -204 M-58 -150 L-38 -192", stroke="#FFFFFF", sw=2.4, opacity=".7")
    ledge = E("rect", x=-82, y=-104, width=164, height=9, rx=2, fill=shade(body, .8), stroke=INK, stroke_width=2)
    roof = E("rect", x=-100, y=-262, width=200, height=12, fill=shade(body, .7), stroke=INK, stroke_width=2.2)
    art = booth + glass + rows + shine + hatch + ledge + _awning(stripe) + roof + _sign(text)
    return f'<g transform="translate({f(x)} {f(y)}) scale({f(w/180)})">{art}</g>'


# ---------------- television ----------------
# the set standing on y = 0, centred on x = 0: a screen 160 wide and 90 high in a thin case, on a neck and a foot
def _drum(cx: float, cy: float, r: float, balls: int) -> Markup:
    """A lottery drum: a wire sphere on a stand, small balls lying in its bowl."""
    stand = P(f"M{f(cx - .5*r)} {f(cy + .9*r)} L{f(cx - .8*r)} {f(cy + 1.5*r)} M{f(cx + .5*r)} {f(cy + .9*r)} "
              f"L{f(cx + .8*r)} {f(cy + 1.5*r)} M{f(cx - r)} {f(cy + 1.5*r)} H{f(cx + r)}", stroke=BRASS, sw=2)
    cage = (E("circle", cx=f(cx), cy=f(cy), r=f(r), fill="#F3E7C0", stroke=BRASS, stroke_width=1.8)
            + "".join(E("ellipse", cx=f(cx), cy=f(cy), rx=f(r*k), ry=f(r), fill="none", stroke=BRASS, stroke_width=.8)
                      for k in (.36, .72))
            + P(f"M{f(cx - r)} {f(cy)} H{f(cx + r)}", stroke=BRASS, sw=.8))
    lying = "".join(E("circle", cx=f(cx + r*.62*math.cos(a)), cy=f(cy + r*.3 + r*.42*abs(math.sin(a))), r=f(r*.13),
                      fill=BALL, stroke=shade(BRASS, .6), stroke_width=.6)
                    for a in (math.pi*(i + .5)/balls for i in range(balls)))
    return stand + cage + lying


def _draw(number: str) -> Markup:
    """A draw on the screen: a curtain and a stage, a large drum and a small one, and the number drawn as a row of
    balls across the lower third."""
    studio = (E("rect", x=-80, y=-114, width=160, height=90, fill=CURTAIN)
              + "".join(P(f"M{cx} -114 V-52", stroke=shade(CURTAIN, .8), sw=1.6) for cx in range(-70, 80, 14))
              + E("rect", x=-80, y=-52, width=160, height=28, fill=FLOOR))
    drums = _drum(-34, -84, 22, 9) + _drum(40, -78, 14, 5)
    if not number:
        return studio + drums
    gap = 22
    first = -gap*(len(number) - 1)/2
    row = "".join(E("circle", cx=f(first + gap*i), cy=-38, r=9.5, fill=BALL, stroke=INK, stroke_width=1.4)
                  + E("text", _html.escape(d), x=f(first + gap*i), y=-33.4, fill=INK, font_size=13, font_family=SERIF,
                      font_weight=600, text_anchor="middle") for i, d in enumerate(number))
    return studio + drums + row


def television(x: float = 310, y: float = 330, w: float = 170, screen: str = "draw",
               number: str | None = None) -> Markup:
    """A flat television `w` wide, its foot standing on y and centred on x. `screen: draw` shows a lottery draw of
    our own drawing, no broadcast's: a curtain, two wire drums of small balls and, with a `number` (a quoted string of
    up to five digits), that number as a row of balls; `off` is dark glass."""
    x, y = _number("television", "x", x, -10000, 10000), _number("television", "y", y, -10000, 10000)
    w = _number("television", "w", w, 8, 8000)
    if not isinstance(screen, str) or screen not in SCREENS:
        quote = ' (quote "off": YAML reads a bare off as false)' if screen is False else ""
        raise ValueError(f"television: screen must be one of {', '.join(SCREENS)}, not {screen!r}{quote}")
    digits = _digits("television", number)
    foot = (E("rect", x=-7, y=-22, width=14, height=18, fill=CASE, stroke=INK, stroke_width=1.6)
            + E("rect", x=-36, y=-6, width=72, height=6, rx=2, fill=CASE, stroke=INK, stroke_width=1.6))
    case = E("rect", x=-84, y=-118, width=168, height=98, rx=3, fill=CASE, stroke=INK, stroke_width=2.2)
    if screen == "draw":
        picture = _draw(digits)
    else:
        picture = (E("rect", x=-80, y=-114, width=160, height=90, fill=DARK)
                   + P("M-70 -40 L-30 -106 M-58 -40 L-26 -94", stroke="#FFFFFF", sw=2.4, opacity=".12"))
    return f'<g transform="translate({f(x)} {f(y)}) scale({f(w/168)})">{foot}{case}{picture}</g>'


LOTTERY_PROPS: frozendict[str, Callable[..., Markup]] = frozendict(lottery_ticket=lottery_ticket, kiosk=kiosk,
                                                                  television=television)
