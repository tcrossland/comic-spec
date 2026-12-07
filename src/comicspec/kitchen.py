"""An office kitchen's props: a `fridge` that opens on lit shelves, a sticky `note` with handwritten text, and a
`lunchbox` with a clip-down lid that a figure can sit inside. Scene space is ~620 x 460, ground at y=425."""
import html as _html
import math
lazy from collections.abc import Callable

from .collage import _hex, _number
from .geometry import INK, Markup, E, P, f, poly, shade
from .lettering import family
from .street import LAMP

GROUND = 425
PARTS = ("whole", "back", "front")

# the fridge's own colours: its enamel by default, the lit liner (the streetlamp's warm white, so `noir` keeps it
# lit), the door's liner and gasket, the glass shelves and the kick plate
FRIDGE, LINER, DOOR_LINER, GASKET, GLASS, PLINTH = "#E4E2DC", LAMP, "#EEF0EC", "#9AA2A6", "#CFE3EA", "#3A3F47"
# a sticky note's paper and ink: the ink a red that `noir` keeps as its one red
PAPER, RED_INK = "#F6E27A", "#D8262B"
# the lunchbox's plastic tub, and its lid and clips by default; the label's marker
TUB, LID, MARKER = "#EEF1F3", "#3E8ED0", "#2A2A30"
KALAM = family("kalam", "cursive")
KALAM_CW = .6   # Kalam Bold's caps run about .53 of the size wide; a little more keeps a handwritten line inside


def _bool(name: str, key: str, v: object) -> bool:
    if not isinstance(v, bool):
        raise ValueError(f"{name}: {key} must be true or false, not {v!r}")
    return v


def _part(name: str, part: object) -> str:
    if not isinstance(part, str) or part not in PARTS:
        raise ValueError(f"{name}: part must be one of {', '.join(PARTS)}, not {part!r}")
    return part


def _words(v: object) -> str:
    """A spec's text as text: `null` is none, and a number or true letters as YAML read it."""
    return "" if v is None else str(v)


def _hand(lines: list[str], size: float, ink: str, cy: float = 0) -> Markup:
    """Lines of handwriting centred on (0, cy), in Kalam Bold at `size`."""
    top = cy - size*1.1*(len(lines) - 1)/2 + size*.36
    return "".join(E("text", _html.escape(line), x=0, y=f(top + size*1.1*i), fill=ink, font_size=f(size),
                     font_family=KALAM, font_weight=700, text_anchor="middle") for i, line in enumerate(lines))


def _fitted(lines: list[str], width: float, height: float, most: float) -> float:
    """The largest size up to `most` at which `lines` fit `width` across and `height` down, rounded down to the tenth
    the SVG writes it to, so the written size fits too."""
    longest = max((len(line) for line in lines), default=1) or 1
    return math.floor(10*min(most, width/(KALAM_CW*longest), height/(1.1*len(lines))))/10


# ---------------- fridge ----------------
# the fridge standing on its floor at y = 0, centred on x = 0: 120 wide and 300 tall, a freezer over the fridge,
# both doors hinged on the right and their handles on the left
W, H = 120, 300
SPLIT = -196   # the gap between the freezer's door and the fridge's
TOP, BOTTOM = SPLIT + 2, -12   # the fridge's opening, between the gap and the kick plate
SHELVES = (-150, -105, -62)


def _cabinet(color: str) -> Markup:
    """The cabinet: its body, a side face turned a little to the right, and the kick plate."""
    side = P(poly([(W/2, -H), (W/2 + 12, -H + 6), (W/2 + 12, -4), (W/2, 0)]), fill=shade(color, .78), sw=2.2)
    body = E("rect", x=-W/2, y=-H, width=W, height=H, rx=8, fill=color, stroke=INK, stroke_width=2.4)
    plinth = E("rect", x=-W/2 + 4, y=-10, width=W - 8, height=8, rx=2, fill=PLINTH, stroke=INK, stroke_width=1.6)
    return side + body + plinth


def _door(y0: float, y1: float, color: str, handle: tuple[float, float]) -> Markup:
    """A closed door from y0 to y1, with its handle running from handle[0] to handle[1] near its left edge."""
    door = E("rect", x=-W/2 + 2, y=f(y0), width=W - 4, height=f(y1 - y0), rx=6, fill=color, stroke=INK,
             stroke_width=2)
    shine = P(f"M{W/2 - 12} {f(y0 + 10)} V{f(y1 - 10)}", stroke="#FFFFFF", sw=3, opacity=".55")
    grip = P(f"M{-W/2 + 12} {f(handle[0])} V{f(handle[1])}", stroke=shade(color, .55), sw=5)
    return door + shine + grip


def _inside() -> Markup:
    """The fridge's opening, lit: the liner, its walls in shade, glass shelves, a crisper drawer and the lamp."""
    x0, x1 = -W/2 + 4, W/2 - 4
    liner = E("rect", x=x0, y=TOP, width=x1 - x0, height=BOTTOM - TOP, fill=LINER, stroke=INK, stroke_width=2)
    walls = (P(poly([(x0, TOP), (x0 + 12, TOP + 10), (x0 + 12, BOTTOM - 8), (x0, BOTTOM)]), fill=shade(LINER, .86),
               sw=1.2)
             + P(poly([(x1, TOP), (x1 - 12, TOP + 10), (x1 - 12, BOTTOM - 8), (x1, BOTTOM)]), fill=shade(LINER, .86),
                 sw=1.2)
             + P(f"M{x0 + 12} {TOP + 10} H{x1 - 12}", stroke=shade(LINER, .7), sw=1.2))
    shelves = "".join(E("rect", x=x0 + 3, y=y, width=x1 - x0 - 6, height=4, fill=GLASS, stroke=INK,
                        stroke_width=1.2, opacity=".85") for y in SHELVES)
    crisper = (E("rect", x=x0 + 6, y=-50, width=x1 - x0 - 12, height=34, rx=3, fill=GLASS, stroke=INK,
                 stroke_width=1.4, opacity=".6")
               + P(f"M{-14} -42 H14", stroke=INK, sw=2))
    lamp = (E("ellipse", cx=-30, cy=TOP + 14, rx=26, ry=10, fill="#FFFFFF", opacity=".7")
            + E("rect", x=-38, y=TOP + 9, width=16, height=8, rx=2, fill="#FFFFFF", stroke=INK, stroke_width=1.2))
    return liner + walls + shelves + crisper + lamp


def _open_door(color: str) -> Markup:
    """The fridge's door swung open on its right-hand hinge, seen nearly edge on: its liner and gasket, two door
    shelves with a carton of milk on the lower one, and its own thickness on the far edge."""
    near, far = W/2, W/2 + 40
    face = P(poly([(near, TOP), (far, TOP - 10), (far, 8), (near, BOTTOM)]), fill=DOOR_LINER, sw=2.2)
    gasket = P(poly([(near + 4, TOP + 6), (far - 4, TOP - 3), (far - 4, 1), (near + 4, BOTTOM - 5)]),
               stroke=GASKET, sw=2.4)
    ledges = "".join(P(poly([(near + 4, y), (far - 4, y - 6), (far - 4, y + 6), (near + 4, y + 9)]), fill=GLASS,
                       sw=1.2, opacity=".9") for y in (-140, -62))
    milk = (E("rect", x=near + 14, y=-96, width=14, height=34, fill="#FAFAF6", stroke=INK, stroke_width=1.4)
            + P(f"M{near + 14} -96 L{near + 21} -104 L{near + 28} -96Z", fill="#4A7CC2", sw=1.4))
    edge = P(poly([(far, TOP - 10), (far + 6, TOP - 8), (far + 6, 10), (far, 8)]), fill=color, sw=2)
    return face + gasket + milk + ledges + edge


def fridge(x: float = 310, y: float = GROUND, s: float = 1, open: bool = False, color: str = FRIDGE) -> Markup:
    """An office fridge-freezer seen from the front, a little turned so its right side shows, standing on the floor
    at `y` and centred on x, `s` its scale: the freezer's door on top and the fridge's below it, both hinged on the
    right. `open: true` swings the fridge's door aside on lit, nearly bare shelves, the light spilling onto the
    floor; the freezer stays shut. Notes stuck on a door are `note` props drawn over it."""
    x, y = _number("fridge", "x", x, -10000, 10000), _number("fridge", "y", y, -10000, 10000)
    k = _number("fridge", "s", s, .05, 10)
    opened = _bool("fridge", "open", open)
    color = _hex("fridge", "color", color)
    spill = P(poly([(-W/2, 0), (W/2, 0), (W, 46), (-W, 46)]), fill=LAMP, stroke="none", sw=0, opacity=".3") \
        if opened else ""
    art = spill + _cabinet(color) + _door(-H + 2, SPLIT, color, (SPLIT - 46, SPLIT - 10))
    art += _inside() + _open_door(color) if opened else _door(TOP, BOTTOM, color, (TOP + 10, TOP + 56))
    return f'<g transform="translate({f(x)} {f(y)}) scale({f(k)})">{art}</g>'


# ---------------- sticky note ----------------
def note(x: float = 310, y: float = 250, w: float = 36, rot: float = 0, text: str | None = "", ink: str = RED_INK,
         color: str = PAPER) -> Markup:
    """A square sticky note `w` wide, centred on (x, y) and turned by `rot` degrees, its bottom corner curling
    away: `text` handwritten on it in Kalam, in `ink`, sized to fit and broken onto a new line at each `\\n`."""
    x, y = _number("note", "x", x, -10000, 10000), _number("note", "y", y, -10000, 10000)
    w = _number("note", "w", w, 4, 2000)
    rot = _number("note", "rot", rot, -360, 360)
    ink, color = _hex("note", "ink", ink), _hex("note", "color", color)
    h, c = w/2, w*.16   # the half side, and how far up the curled corner reaches
    shadow = P(poly([(-h + 1.5, -h + 2), (h + 1.5, -h + 2), (h + 1.5, h + 2 - c), (h + 1.5 - c, h + 2),
                     (-h + 1.5, h + 2)]), fill="#000000", stroke="none", sw=0, opacity=".18")
    paper = P(f"M{f(-h)} {f(-h)} H{f(h)} V{f(h - c)} Q{f(h - c*.4)} {f(h - c*.2)} {f(h - c)} {f(h)} H{f(-h)}Z",
              fill=color, sw=max(.6, w/40))
    curl = P(f"M{f(h)} {f(h - c)} Q{f(h - c*.8)} {f(h - c*.75)} {f(h - c)} {f(h)} Q{f(h - c*.4)} {f(h - c*.2)} "
             f"{f(h)} {f(h - c)}Z", fill=shade(color, .82), sw=max(.6, w/50))
    lines = _words(text).split("\n")
    words = _hand(lines, _fitted(lines, w*.84, w*.8, w*.42), ink) if any(lines) else ""
    return f'<g transform="translate({f(x)} {f(y)}) rotate({f(rot)})">{shadow}{paper}{curl}{words}</g>'


# ---------------- lunchbox ----------------
# the tub standing on y = 0, centred on x = 0, 100 wide: its front face 40 high and its rim seen from a little above,
# the back edge 22 higher and narrower
FRONT, BACK = -40, -62
RIM = [(-50, FRONT), (50, FRONT), (44, BACK), (-44, BACK)]


def _label(label: str, cx: float, cy: float, width: float, squash: float = 1) -> Markup:
    """The name on the lid in marker, centred on (cx, cy), `squash` flattening it onto a lid seen from above."""
    if not label:
        return ""
    lines = [label]
    words = _hand(lines, _fitted(lines, width, 24, 18), MARKER)
    return f'<g transform="translate({f(cx)} {f(cy)}) scale(1 {f(squash)})">{words}</g>'


def _tub_back(lid: str, label: str) -> Markup:
    """What a figure sitting in the open tub is drawn over: the lid lifted off and leaning behind it, its clips
    standing out, then the tub's dark inside and its back and side rim."""
    clips = "".join(E("rect", x=f(cx), y=f(cy), width=f(w), height=f(h), rx=2, fill=lid, stroke=INK, stroke_width=1.6)
                    for cx, cy, w, h in ((-57, -100, 9, 16), (48, -100, 9, 16), (-12, -127, 24, 9)))
    cover = (E("rect", x=-48, y=-120, width=96, height=62, rx=10, fill=lid, stroke=INK, stroke_width=2.2)
             + E("rect", x=-41, y=-113, width=82, height=48, rx=7, fill="none", stroke=shade(lid, .7), stroke_width=1.6)
             + _label(label, 0, -89, 70))
    lifted = f'<g transform="rotate(-6 0 -62)">{clips}{cover}</g>'
    inside = (P(poly(RIM), fill=shade(TUB, .62), sw=0, stroke="none")
              + P(poly([(-44, BACK), (44, BACK), (41, BACK + 11), (-41, BACK + 11)]), fill=shade(TUB, .8), sw=0,
                  stroke="none")
              + P(f"M-50 {FRONT} L-44 {BACK} H44 L50 {FRONT}", sw=2.2))
    return lifted + inside


def _tub_front() -> Markup:
    """The tub's front face and the lip round its rim, which a figure sitting in it is hidden behind."""
    face = P(f"M-50 {FRONT} H50 V-8 Q50 0 42 0 H-42 Q-50 0 -50 -8Z", fill=TUB, sw=2.4)
    lip = E("rect", x=-52, y=FRONT - 3, width=104, height=6, rx=2, fill=TUB, stroke=INK, stroke_width=1.8)
    shine = P(f"M-40 {FRONT + 10} V-10", stroke="#FFFFFF", sw=3, opacity=".8")
    return face + shine + lip


def _shut(lid: str, label: str) -> Markup:
    """The lid clipped down on the tub: its top seen from a little above with the label on it, its front band, and
    four clips folded down over the lip, two in front and one at each end."""
    top = P(poly([(-51, FRONT - 8), (51, FRONT - 8), (45, BACK - 8), (-45, BACK - 8)]), fill=lid, sw=2.2)
    band = E("rect", x=-52, y=FRONT - 9, width=104, height=9, rx=2, fill=shade(lid, .85), stroke=INK, stroke_width=2)
    clips = "".join(E("rect", x=cx, y=FRONT - 7, width=12, height=18, rx=2, fill=lid, stroke=INK, stroke_width=1.6)
                    + P(f"M{cx + 3} {FRONT + 6} H{cx + 9}", stroke=shade(lid, .6), sw=1.4) for cx in (-34, 22))
    ends = "".join(E("rect", x=cx, y=FRONT - 8, width=5, height=16, rx=1.5, fill=lid, stroke=INK, stroke_width=1.4)
                   for cx in (-57, 52))
    return top + _label(label, 0, (FRONT + BACK)/2 - 8, 76, .6) + band + ends + clips


def lunchbox(x: float = 310, y: float = 330, w: float = 60, open: bool = False, label: str | None = "",
             color: str = LID, part: str = "whole") -> Markup:
    """A plastic lunchbox `w` wide, standing on y and centred on x, seen from the front and a little above: a pale
    tub with a lid of `color` clipped down on it, `label` written on the lid in marker. `open: true` lifts the lid off
    and leans it behind the tub, its clips standing out. `part: back` draws what lies behind a figure sitting in the
    open tub (the lid, the tub's inside and its back rim) and `part: front` what hides it (the tub's front and lip):
    put `back` in `under` and `front` in `over` with the same keys, and a figure between them sits in the box."""
    x, y = _number("lunchbox", "x", x, -10000, 10000), _number("lunchbox", "y", y, -10000, 10000)
    w = _number("lunchbox", "w", w, 4, 4000)
    opened = _bool("lunchbox", "open", open)
    lid, which = _hex("lunchbox", "color", color), _part("lunchbox", part)
    name = _words(label)
    back = _tub_back(lid, name) if opened else ""
    front = _tub_front() + ("" if opened else _shut(lid, name))
    art = (back if which != "front" else "") + (front if which != "back" else "")
    return f'<g transform="translate({f(x)} {f(y)}) scale({f(w/100)})">{art}</g>'


KITCHEN_PROPS: frozendict[str, Callable[..., Markup]] = frozendict(fridge=fridge, note=note, lunchbox=lunchbox)
