"""A covered food market: the `market` background (the hall, a row of stalls at the back and a crowd of shoppers)
and the props for a stall in front of it: the counter and awning, produce in crates, meat, hanging hams, a plate of
tequeños, the queue-number display, a ticket and a hanging clock. Scene space is ~620 x 460, ground at y=425."""
import html as _html
import math
import random
lazy from collections.abc import Callable, Mapping, Sequence

from .geometry import HEX, INK, Markup, E, P, cs, f, markup, mix, sn
from .layout import even_lines
from .lettering import DISPLAY, SERIF
from . import segments
from .segments import WATCH_FONT

# a stall board's name: painted in a quiet serif and a softer ink, so the boards sit back behind the lettering
BOARD_INK = mix(INK, "#F4F1EC", .3)

SW, GROUND = 620, 425
LEFT, RIGHT = -400, 1020   # wide enough for very wide panels
BACK = 340                 # where the floor meets the back row of stalls

# a stall's produce: (fill, line, radius, kind of shape)
PRODUCE: frozendict[str, tuple[str, str, float, str]] = frozendict({
    "oranges": ("#F29A2E", "#B8661A", 5.2, "round"), "lemons": ("#F4D84A", "#B89A1E", 4.6, "oval"),
    "apples": ("#D8393A", "#8E2020", 5, "round"), "tomatoes": ("#E24A32", "#9A2A1A", 4.8, "round"),
    "peppers": ("#3E9A3A", "#22621F", 5.2, "oval"), "lettuce": ("#8CC152", "#4E7E2A", 8.5, "leafy"),
    "aubergines": ("#5A2D6E", "#2E1440", 5.4, "oval"), "bananas": ("#F2CF3A", "#A8861A", 6, "bunch"),
    "grapes": ("#7A3E8C", "#4A1E5A", 2.4, "cluster"), "avocados": ("#3F5A2A", "#222F14", 5, "oval"),
    "potatoes": ("#C9A26A", "#86683C", 5, "oval"), "onions": ("#B8724A", "#7A4426", 5, "round"),
})
STALL_SIGNS = ("FRUTAS", "VERDURAS", "CARNICERÍA", "PESCADERÍA", "PANADERÍA", "CHARCUTERÍA", "ULTRAMARINOS")
AWNINGS = ("#C0453A", "#3C8A5A", "#3C6FB0", "#E0A23A", "#7A3E8C", "#2E7F8A")
NAME_FITS = 14             # characters a back-row stall's name board holds
CROWD = ("#6B5A8E", "#8A5A4A", "#4A6E8A", "#7E8A4A", "#9A6A7E", "#5A7A6E", "#A8784A", "#5E5E6E")


def _scallops(x1: float, x2: float, y: float, colours: Sequence[str], n: int, depth: float) -> Markup:
    """A striped awning's lower edge: n scallops from x1 to x2 hanging below y, alternating colours."""
    w = (x2 - x1)/n
    return "".join(P(f"M{f(x1 + i*w)} {f(y - 2*depth)} V{f(y)} q{f(w/2)} {f(depth)} {f(w)} 0 V{f(y - 2*depth)}Z",
                     fill=colours[i % len(colours)], sw=1.6) for i in range(n))


def _heap(x: float, y: float, w: float, kind: str, rng: random.Random, scale: float = 1) -> Markup:
    """Produce heaped in a row about w wide, resting on y."""
    if kind not in PRODUCE:
        raise ValueError(f"produce: kinds must be one of {', '.join(PRODUCE)}, not {kind!r}")
    fill, line, r, shape = PRODUCE[kind]
    r *= scale
    out = []
    rows = [(0, w/2 - r), (-1.45*r, w/2 - 1.8*r), (-2.7*r, w/2 - 3.4*r)]
    for dy, half in rows:
        if half <= 0:
            break
        count = max(1, int(2*half/(1.75*r)) + 1)
        for i in range(count):
            cx = x - half + (2*half*i/(count - 1) if count > 1 else half) + rng.uniform(-.6, .6)*scale
            cy = y - r + dy + rng.uniform(-.6, .6)*scale
            out.append(_piece(cx, cy, r, fill, line, shape, rng))
    return "".join(out)


def _piece(cx: float, cy: float, r: float, fill: str, line: str, shape: str, rng: random.Random) -> Markup:
    match shape:
        case "round":
            return E("circle", cx=f(cx), cy=f(cy), r=f(r), fill=fill, stroke=line, stroke_width=1)
        case "oval":
            a = rng.uniform(-35, 35)
            return E("ellipse", cx=f(cx), cy=f(cy), rx=f(r*1.25), ry=f(r*.8), fill=fill, stroke=line, stroke_width=1,
                     transform=f"rotate({f(a)} {f(cx)} {f(cy)})")
        case "leafy":
            return (E("circle", cx=f(cx), cy=f(cy), r=f(r), fill=fill, stroke=line, stroke_width=1)
                    + P(f"M{f(cx - r*.6)} {f(cy)} q{f(r*.6)} {f(-r*.7)} {f(r*1.2)} 0", stroke=line, sw=.9))
        case "bunch":
            return "".join(P(f"M{f(cx - r)} {f(cy - r*.2 + k*2.2)} q{f(r)} {f(r*1.1)} {f(r*2)} 0",
                             stroke=line, sw=4.2) + P(f"M{f(cx - r)} {f(cy - r*.2 + k*2.2)} q{f(r)} {f(r*1.1)} "
                                                      f"{f(r*2)} 0", stroke=fill, sw=2.6) for k in range(2))
        case _:   # a cluster of grapes
            return "".join(E("circle", cx=f(cx + dx*r), cy=f(cy + dy*r), r=f(r), fill=fill, stroke=line,
                             stroke_width=.8) for dx, dy in ((-1, -1), (1, -1), (0, 0), (-1.8, 0), (1.8, 0), (0, -1.8)))


def _shopper(x: float, feet: float, s: float, colour: str, wall: str, rng: random.Random) -> Markup:
    """A shopper in the crowd, drawn simply and faded towards the wall so the cast stand out in front."""
    c = mix(colour, wall, .35)
    skin = mix(rng.choice(("#E8C4A0", "#C99A72", "#9A6A48", "#F0D2B4")), wall, .35)
    hair = mix(rng.choice(("#3A2A20", "#6B4A2E", "#1E1A16", "#B0A090", "#8A5A2A")), wall, .35)
    lc = mix(INK, wall, .45)
    w, h = 17*s, 92*s   # shoulders' half-width, and feet to the top of the head
    body = (P(f"M{f(x - w)} {f(feet)} L{f(x - w*.95)} {f(feet - h*.66)} Q{f(x - w)} {f(feet - h*.78)} {f(x)} "
              f"{f(feet - h*.78)} Q{f(x + w)} {f(feet - h*.78)} {f(x + w*.95)} {f(feet - h*.66)} L{f(x + w)} {f(feet)}Z",
              fill=c, stroke=lc, sw=1.2))
    head = (E("circle", cx=f(x), cy=f(feet - h*.88), r=f(10*s), fill=skin, stroke=lc, stroke_width=1.2)
            + P(f"M{f(x - 10*s)} {f(feet - h*.88)} Q{f(x - 10*s)} {f(feet - h - 1*s)} {f(x)} {f(feet - h - 1*s)} "
                f"Q{f(x + 10*s)} {f(feet - h - 1*s)} {f(x + 10*s)} {f(feet - h*.88)}Z", fill=hair, stroke=lc, sw=1.2))
    bag = ""
    if rng.random() < .45:
        side = rng.choice((-1, 1))
        bx = x + side*(w + 3*s)
        bag = (P(f"M{f(bx - 5*s)} {f(feet - h*.42)} q{f(5*s)} {f(-8*s)} {f(10*s)} 0", stroke=lc, sw=1.2)
               + E("rect", x=f(bx - 7*s), y=f(feet - h*.42), width=f(14*s), height=f(16*s), rx=f(2*s),
                   fill=mix(rng.choice(("#F4F1EC", "#E8D8B0", "#C8D8C0")), wall, .3), stroke=lc, stroke_width=1))
    return body + head + bag


def _floor_line(x: float, far: float) -> str:
    """A tile line running from (x, BACK) towards the reader, splayed from the middle, cut where it leaves the hall."""
    ex = x + (x - 310)*1.4
    t = 1.0
    if ex > RIGHT:
        t = (RIGHT - x)/(ex - x)
    elif ex < LEFT:
        t = (LEFT - x)/(ex - x)
    return f"M{f(x)} {BACK} L{f(x + (ex - x)*t)} {f(BACK + (far - BACK)*t)}"


def market(crowd: int = 16, seed: int = 3, wall: str = "#EFE4CC", floor: str = "#B9AE98", lamps: bool = True,
           signs: str | float | Sequence[str] = STALL_SIGNS, awnings: bool = True) -> Markup:
    """A covered food market, busy: an iron-and-glass roof, a row of stalls at the back under striped awnings,
    their name boards from `signs` in turn, and `crowd` shoppers between them and the reader, placed by `seed`.
    `crowd: 0` empties the hall; `signs: []` leaves the boards off; `awnings: false` the stalls' awnings. `wall`
    and `floor` are hex colours, since the shoppers are faded towards the wall's."""
    if not isinstance(crowd, int) or isinstance(crowd, bool) or not 0 <= crowd <= 40:
        raise ValueError(f"market: crowd must be a whole number from 0 to 40, not {crowd!r}")
    for key, colour in (("wall", wall), ("floor", floor)):
        if not isinstance(colour, str) or not HEX.fullmatch(colour):
            raise ValueError(f"market: {key} must be a hex colour such as #EFE4CC, not {colour!r}")
    if not isinstance(awnings, bool):
        raise ValueError(f"market: awnings must be true or false, not {awnings!r}")
    if signs is None or isinstance(signs, Mapping):
        raise ValueError(f"market: signs must be a name or a list of names, not {signs!r}")
    names = [str(n) for n in ([signs] if isinstance(signs, (str, int, float)) else signs)]
    for name in names:
        if len(name) > NAME_FITS:
            raise ValueError(f"market: a stall's name fits {NAME_FITS} characters, and {name!r} has {len(name)}")
    rng = random.Random(seed)
    s = [E("rect", x=LEFT, y=-200, width=RIGHT - LEFT, height=BACK + 200, fill=wall)]
    # the roof: a skylight between iron trusses
    s.append(E("rect", x=LEFT, y=-200, width=RIGHT - LEFT, height=262, fill="#CFE0E2")
             + P(f"M{LEFT} 62 H{RIGHT}", stroke="#3E5A50", sw=5)
             + P(f"M{LEFT} 30 H{RIGHT}", stroke="#3E5A50", sw=3)
             + "".join(P(f"M{x} 62 L{x + 30} 30 L{x + 60} 62", stroke="#3E5A50", sw=2) for x in range(LEFT, RIGHT, 60))
             + "".join(P(f"M{x} -200 V{BACK}", stroke="#3E5A50", sw=6) for x in range(LEFT + 70, RIGHT, 280)))
    if lamps:
        for x in range(LEFT + 210, RIGHT, 280):
            s.append(P(f"M{x} 62 V96", stroke="#3E5A50", sw=1.6)
                     + P(f"M{x - 16} 108 Q{x - 14} 94 {x} 94 Q{x + 14} 94 {x + 16} 108Z", fill="#3E5A50", sw=1.4)
                     + E("ellipse", cx=x, cy=109, rx=9, ry=3, fill="#FFE7A8", stroke=INK, stroke_width=1))
    # the back row of stalls
    for i, x in enumerate(range(LEFT + 10, RIGHT - 159, 170)):   # each stall's awning stays inside the hall
        awn = AWNINGS[(i + seed) % len(AWNINGS)]
        name = names[(i + seed) % len(names)] if names else ""
        shelves = "".join(E("rect", x=f(x + 14 + 22*k), y=f(212 + 22*row), width=18, height=14, rx=2,
                            fill=rng.choice(("#E24A32", "#F29A2E", "#8CC152", "#F4D84A", "#C9A26A", "#7A3E8C",
                                             "#F4F1EC")), stroke=INK, stroke_width=.8)
                          for row in range(3) for k in range(6))
        s.append(E("rect", x=x, y=196, width=150, height=BACK - 196, fill="#E3D2B0", stroke=INK, stroke_width=1.6)
                 + shelves
                 + E("rect", x=x - 4, y=286, width=158, height=BACK - 286, fill="#9A7A52", stroke=INK, stroke_width=1.6)
                 + "".join(E("circle", cx=f(x + 8 + 9*k), cy=281, r=4.2,
                             fill=rng.choice(("#E24A32", "#F29A2E", "#8CC152", "#F4D84A")), stroke=INK,
                             stroke_width=.8) for k in range(16))
                 + (E("rect", x=x - 6, y=168, width=162, height=12, fill=awn, stroke=INK, stroke_width=1.6)
                    + _scallops(x - 6, x + 156, 196, (awn, "#F4F1EC"), 9, 8) if awnings else ""))
        if name:
            bw = max(80, 24 + 8.5*len(name))   # 14 characters fill the stall's width
            s.append(E("rect", x=f(x + 75 - bw/2), y=138, width=f(bw), height=24, rx=3, fill="#F4F1EC", stroke=INK,
                       stroke_width=1.6)
                     + P(f"M{f(x + 75 - bw/2 + 20)} 138 V128 M{f(x + 75 + bw/2 - 20)} 138 V128", sw=1.2)
                     + E("text", _html.escape(name), x=x + 75, y=155, fill=BOARD_INK, font_size=11, font_weight=600,
                         text_anchor="middle", font_family=SERIF, letter_spacing=".08em"))
    # the floor, tiled towards the reader
    s.append(E("rect", x=LEFT, y=BACK, width=RIGHT - LEFT, height=GROUND + 300 - BACK, fill=floor)
             + "".join(P(_floor_line(x, GROUND + 120), stroke=mix(floor, INK, .18), sw=1)
                       for x in range(LEFT, RIGHT + 1, 50))
             + "".join(P(f"M{LEFT} {y} H{RIGHT}", stroke=mix(floor, INK, .18), sw=1) for y in (356, 378, 408, 448))
             + P(f"M{LEFT} {BACK} H{RIGHT}", sw=1.8))
    # the crowd, back to front so nearer shoppers overlap those behind
    # most of them in the usual frame (x -150 to 770), a few further out for wide panels
    people = sorted(((rng.uniform(-150, 770) if rng.random() < .75 else rng.uniform(LEFT + 60, RIGHT - 60),
                      rng.uniform(BACK + 8, 384)) for _ in range(crowd)),
                    key=lambda q: q[1])
    s += [_shopper(x, y, .75 + .55*(y - BACK)/(GROUND - BACK), rng.choice(CROWD), wall, rng) for x, y in people]
    return "".join(s)


# ---------------- props ----------------
def stall(x1: float = 300, x2: float = 640, top: float = 300, awning: str | bool = "#3C8A5A", sign: str | None = None,
          color: str = "#9A7A52", roof: float = 60) -> Markup:
    """A market stall seen from the front: a counter at `top` with a striped awning above at `roof` and, if given,
    its name on a board over the awning. `awning: false` leaves the awning and its posts off. Put produce or meat on
    the counter with props drawn after it."""
    if awning is not False and not isinstance(awning, str):
        raise ValueError(f"stall: awning must be a colour or false, not {awning!r}")
    front = (E("rect", x=f(x1), y=f(top + 10), width=f(x2 - x1), height=f(GROUND - top - 10), fill=color, stroke=INK,
               stroke_width=2.2)
             + E("rect", x=f(x1 - 8), y=f(top), width=f(x2 - x1 + 16), height=10, fill=mix(color, "#fff", .25),
                 stroke=INK, stroke_width=2.2)
             + "".join(P(f"M{f(x)} {f(top + 12)} V{GROUND - 2}", stroke=mix(color, INK, .25), sw=1.2)
                       for x in range(int(x1) + 30, int(x2), 30)))
    posts = shade = ""
    if awning is not False:
        posts = P(f"M{f(x1 + 4)} {f(top)} V{f(roof)} M{f(x2 - 4)} {f(top)} V{f(roof)}", stroke="#5A4630", sw=4)
        n = max(3, round((x2 - x1 + 24)/34))
        shade = (E("rect", x=f(x1 - 12), y=f(roof - 14), width=f(x2 - x1 + 24), height=14, fill=awning, stroke=INK,
                   stroke_width=2)
                 + _scallops(x1 - 12, x2 + 12, roof + 14, (awning, "#F4F1EC"), n, 10))
    board = ""
    if sign is not None and str(sign):
        sign = str(sign)
        w = max(90, 24 + 11*len(sign))
        board = (E("rect", x=f((x1 + x2)/2 - w/2), y=f(roof - 44), width=f(w), height=26, rx=3, fill="#F4F1EC",
                   stroke=INK, stroke_width=1.8)
                 + E("text", _html.escape(sign), x=f((x1 + x2)/2), y=f(roof - 25), fill=INK, font_size=16,
                     text_anchor="middle", font_family=DISPLAY, letter_spacing="1"))
    return posts + shade + board + front


def _scaled(svg: Markup, s: float, x: float, y: float, name: str) -> Markup:
    """`svg` drawn `s` times its size about (x, y), its ink lines kept at their width as a camera's zoom keeps them."""
    if isinstance(s, bool) or not isinstance(s, (int, float)) or not 0 < s <= 4:
        raise ValueError(f"{name}: s must be a number above 0 and at most 4, not {s!r}")
    if s == 1:
        return svg
    return markup(t'<g transform="translate({f(x)} {f(y)}) scale({s:g}) translate({f(-x)} {f(-y)})">'
                  t'{even_lines(svg, s, {INK})}</g>')


def produce(x: float = 400, y: float = 300, kinds: Sequence[str] = ("oranges", "lettuce", "tomatoes"),
            crate: float = 50, seed: int = 1, s: float = 1) -> Markup:
    """Wooden crates side by side from `x`, standing on `y` (a counter's top), each heaped with one of `kinds`,
    drawn `s` times their size."""
    if isinstance(kinds, str):
        kinds = [kinds]
    rng = random.Random(seed)
    out = []
    for i, kind in enumerate(kinds):
        cx = x + crate*(i + .5)
        heap = _heap(cx, y - 14, crate - 8, kind, rng)
        box = (E("rect", x=f(cx - crate/2 + 2), y=f(y - 18), width=f(crate - 4), height=18, fill="#C99A62", stroke=INK,
                 stroke_width=1.6)
               + P(f"M{f(cx - crate/2 + 2)} {f(y - 9)} H{f(cx + crate/2 - 2)}", stroke="#8A6A3E", sw=1.1))
        out.append(heap + box)
    return _scaled("".join(out), s, x, y, "produce")


def meat(x: float = 470, y: float = 300, w: float = 150, s: float = 1) -> Markup:
    """A refrigerated glass case standing on `y` (a counter's top), centred on `x`: steaks, chops, a string of
    sausages and a sprig of parsley on white trays, drawn `s` times its size."""
    x0, h = x - w/2, 48
    case = (E("rect", x=f(x0), y=f(y - h), width=f(w), height=f(h), fill="#E6F2F4", stroke=INK, stroke_width=1.8,
              opacity=".95")
            + P(f"M{f(x0)} {f(y - h)} L{f(x0 + 12)} {f(y - h - 10)} H{f(x0 + w - 12)} L{f(x0 + w)} {f(y - h)}",
                fill="#D4E8EC", sw=1.6))
    trays, k = [], max(2, int(w//48))
    tw = (w - 12)/k
    for i in range(k):
        tx = x0 + 6 + tw*i
        trays.append(E("rect", x=f(tx + 2), y=f(y - 14), width=f(tw - 4), height=8, rx=2, fill="#fff", stroke=INK,
                       stroke_width=1.1))
        cx = tx + tw/2
        match i % 3:
            case 0:   # steaks: red with a rim of fat
                trays.append(E("ellipse", cx=f(cx), cy=f(y - 18), rx=f(tw/2 - 6), ry=7, fill="#F4E8DC", stroke=INK,
                               stroke_width=1)
                             + E("ellipse", cx=f(cx + 1), cy=f(y - 18.5), rx=f(tw/2 - 9), ry=5.2, fill="#C2373A"))
            case 1:   # sausages
                trays.append("".join(P(f"M{f(cx - tw/2 + 8)} {f(y - 16 - 5*j)} q{f(tw/4 - 4)} -4 {f(tw/2 - 8)} 0 "
                                       f"t{f(tw/2 - 8)} 0", stroke="#7A2A22", sw=6.2)
                                     + P(f"M{f(cx - tw/2 + 8)} {f(y - 16 - 5*j)} q{f(tw/4 - 4)} -4 {f(tw/2 - 8)} 0 "
                                         f"t{f(tw/2 - 8)} 0", stroke="#B8443A", sw=4) for j in range(2)))
            case _:   # chops, with their bones
                trays.append("".join(E("ellipse", cx=f(cx + dx), cy=f(y - 18), rx=8, ry=6, fill="#E08A7A", stroke=INK,
                                       stroke_width=1)
                                     + P(f"M{f(cx + dx + 5)} {f(y - 20)} l8 -6", stroke="#F4F1EC", sw=2.4)
                                     for dx in (-tw/4 + 2, tw/4 - 6)))
        trays.append(E("circle", cx=f(tx + tw - 8), cy=f(y - 15), r=2.6, fill="#4E9A3A"))
    glint = P(f"M{f(x0 + 10)} {f(y - h + 6)} l14 30 M{f(x0 + 22)} {f(y - h + 6)} l8 18", stroke="#fff", sw=2, opacity=".8")
    return _scaled(case + "".join(trays) + glint, s, x, y, "meat")


def hams(x1: float = 330, x2: float = 610, y: float = 80, n: int = 4) -> Markup:
    """`n` cured hams hanging by their hooves from a rail at `y`, with strings of chorizo between them."""
    if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= 12:
        raise ValueError(f"hams: n must be a whole number from 1 to 12, not {n!r}")
    out = [P(f"M{f(x1)} {f(y)} H{f(x2)}", stroke="#5A4630", sw=4)]
    step = (x2 - x1)/n
    for i in range(n):
        cx = x1 + step*(i + .5)
        out.append(P(f"M{f(cx)} {f(y)} V{f(y + 12)}", sw=1.4)
                   + P(f"M{f(cx - 3)} {f(y + 12)} h6 l-1 12 h-4Z", fill="#3A2A20", sw=1.2)
                   + P(f"M{f(cx - 4)} {f(y + 24)} C{f(cx - 22)} {f(y + 46)} {f(cx - 24)} {f(y + 84)} {f(cx - 6)} "
                       f"{f(y + 96)} C{f(cx + 12)} {f(y + 104)} {f(cx + 22)} {f(y + 78)} {f(cx + 14)} {f(y + 54)} "
                       f"C{f(cx + 8)} {f(y + 38)} {f(cx + 4)} {f(y + 30)} {f(cx + 4)} {f(y + 24)}Z",
                       fill="#9A4A32", sw=1.8)
                   + P(f"M{f(cx - 14)} {f(y + 60)} C{f(cx - 16)} {f(y + 80)} {f(cx - 6)} {f(y + 92)} {f(cx + 4)} "
                       f"{f(y + 90)}", stroke="#F2DCC0", sw=3, opacity=".7"))
        if i < n - 1:
            mx = cx + step/2
            out.append("".join(P(f"M{f(mx + d)} {f(y)} q4 14 0 26 q-4 12 0 26", stroke="#7A2A22", sw=5.4)
                               + P(f"M{f(mx + d)} {f(y)} q4 14 0 26 q-4 12 0 26", stroke="#B8443A", sw=3.4)
                               for d in (-5, 5)))
    return "".join(out)


def hook(x1: float = 330, x2: float = 610, y: float = 80, drop: float = 18) -> Markup:
    """A rail at `y` from x1 to x2, as the hams hang from, with one S-hook at its middle reaching `drop` below it:
    hang a cephalopod or anything else from the bottom of its lower curl, at ((x1 + x2)/2, y + drop)."""
    for key, v in (("x1", x1), ("x2", x2), ("y", y), ("drop", drop)):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError(f"hook: {key} must be a number, not {v!r}")
    if not x1 < x2:
        raise ValueError(f"hook: x2 must be right of x1, not {x2!r} against {x1!r}")
    if not 0 < drop <= 100:
        raise ValueError(f"hook: drop must be above 0 and at most 100, not {drop!r}")
    cx, r = (x1 + x2)/2, min(5, drop/4)
    return (P(f"M{f(x1)} {f(y)} H{f(x2)}", stroke="#5A4630", sw=4)
            + P(f"M{f(cx - r)} {f(y - r)} a{f(r)} {f(r)} 0 1 1 0 {f(2*r)} V{f(y + drop - r)} a{f(r)} {f(r)} 0 1 1 {f(2*r)} 0",
                stroke="#6E6E6E", sw=2.2))


def tequenos(x: float = 520, y: float = 300, n: int = 7, s: float = 1, sauce: bool = True,
             plate: bool = True) -> Markup:
    """A plate of tequeños standing on `y` (a counter's top), centred on `x`: `n` golden sticks of pastry wound round
    white cheese, piled in rows with the cheese showing at their ends, and a pot of sauce beside them, drawn `s`
    times their size. sauce: False leaves the pot off, for a plate held in a hand, where it would float,
    and plate: False the plate and the pot, for sticks on the ground or in the air."""
    if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= 20:
        raise ValueError(f"tequenos: n must be a whole number from 1 to 20, not {n!r}")
    if not isinstance(plate, bool):
        raise ValueError(f"tequenos: plate must be true or false, not {plate!r}")
    row = max(1, math.ceil(math.sqrt(2*n)))   # sticks in the bottom row; each row above holds one fewer
    L, H = 34, 8.5                             # a stick's length and thickness
    w = row*(H + 1) + L*.55
    x0 = x - w/2
    dish = E("ellipse", cx=f(x), cy=f(y - 3), rx=f(w/2 + 10), ry=4.5, fill="#F4F1EC", stroke=INK, stroke_width=1.6) if plate else ""
    sticks, left, r = [], n, 0
    while left > 0:
        k = min(left, row - r)
        for i in range(k):
            sx = x0 + (H + 1)*(i + r*.5) + (r % 2)*3
            sy = y - 6 - H*(r + 1) + 1.5*r
            st = (E("rect", x=f(sx), y=f(sy), width=L, height=H, rx=f(H/2), fill="#E3A84A", stroke=INK,
                    stroke_width=1.2)
                  + "".join(P(f"M{f(sx + 7 + 7*j)} {f(sy + .6)} l-4 {f(H - 1.2)}", stroke="#B0702A", sw=1)
                            for j in range(4))
                  + E("ellipse", cx=f(sx + L - 1.6), cy=f(sy + H/2), rx=1.8, ry=f(H/2 - 1), fill="#FBF6E8",
                      stroke=INK, stroke_width=.8))
            sticks.append(_rotate(st, -8 + 4*((i + r) % 3), sx + L/2, sy + H/2))
        left, r = left - k, r + 1
    px = x + w/2 + 22
    pot = (E("rect", x=f(px - 10), y=f(y - 16), width=20, height=14, rx=3, fill="#F4F1EC", stroke=INK,
             stroke_width=1.4)
           + E("ellipse", cx=f(px), cy=f(y - 16), rx=10, ry=3, fill="#F2B8A0", stroke=INK, stroke_width=1.1)
           if sauce and plate else "")
    return _scaled(dish + "".join(sticks) + pot, s, x, y, "tequenos")


def _rotate(svg: Markup, a: float, cx: float, cy: float) -> Markup:
    """`svg` turned `a` degrees about (cx, cy)."""
    return markup(t'<g transform="rotate({f(a)} {f(cx)} {f(cy)})">{svg}</g>') if a else svg


def turno(x: float = 420, y: float = 200, number: int | str = 413, label: object = "TURNO", color: str = "#1E1A16",
          digits: str = "#F2A03A") -> Markup:
    """The queue-number display over a counter, centred on (x, y): `label` above `number`, its characters in seven
    lit segments, as a digital watch's display draws them, with the unlit segments faint behind them."""
    text = segments.checked(str(number), "turno: number")
    label = "" if label is None else str(label)   # null draws no label, not the word None
    w = max(84, 24 + segments.width(text), 24 + 12*len(label))
    return (E("rect", x=f(x - w/2), y=f(y - 32), width=f(w), height=64, rx=5, fill=color, stroke=INK, stroke_width=2.4)
            + (E("text", _html.escape(label), x=f(x), y=f(y - 11), fill=digits, font_size=13, font_weight=700,
                 text_anchor="middle", font_family=WATCH_FONT, letter_spacing=".06em") if label else "")
            + segments.digits(text, x, y + 1, digits, "turno: number"))


def ticket(x: float = 250, y: float = 266, number: int | str = 525, rot: float = 0) -> Markup:
    """A paper queue ticket centred on (x, y), its number printed large."""
    text = str(number)
    w = max(26, 10 + 8*len(text))
    card = (E("rect", x=f(x - w/2), y=f(y - 10), width=f(w), height=20, rx=1.5, fill="#FBF8F0", stroke=INK,
              stroke_width=1.4)
            + P(f"M{f(x - w/2 + 3)} {f(y - 6)} H{f(x + w/2 - 3)}", stroke="#B8B0A0", sw=.8)
            + E("text", _html.escape(text), x=f(x), y=f(y + 6.5), fill=INK, font_size=11, text_anchor="middle",
                font_family=DISPLAY, letter_spacing="1"))
    return _rotate(card, rot, x, y)


def clock(x: float = 160, y: float = 120, hour: float = 4, minute: float = 0, r: float = 24, drop: float = 60) -> Markup:
    """A round clock of radius `r` centred on (x, y), hanging from the roof on a rod `drop` long, showing
    hour:minute."""
    ha, ma = (hour % 12)*30 + minute*.5, minute*6
    ticks = "".join(P(f"M{f(x + (r - 3)*sn(a))} {f(y - (r - 3)*cs(a))} L{f(x + (r - 7)*sn(a))} {f(y - (r - 7)*cs(a))}",
                      sw=1.4) for a in range(0, 360, 30))
    return (P(f"M{f(x)} {f(y - r - drop)} V{f(y - r)}", stroke="#3E5A50", sw=2.4)
            + E("circle", cx=f(x), cy=f(y), r=f(r + 3), fill="#3E5A50", stroke=INK, stroke_width=2)
            + E("circle", cx=f(x), cy=f(y), r=f(r), fill="#fff", stroke=INK, stroke_width=1.4) + ticks
            + P(f"M{f(x)} {f(y)} L{f(x + r*.5*sn(ha))} {f(y - r*.5*cs(ha))} "
                f"M{f(x)} {f(y)} L{f(x + r*.75*sn(ma))} {f(y - r*.75*cs(ma))}", sw=2.2)
            + E("circle", cx=f(x), cy=f(y), r=1.8, fill=INK))


MARKET_PROPS: frozendict[str, Callable[..., Markup]] = frozendict(stall=stall, produce=produce, meat=meat, hams=hams, hook=hook, tequenos=tequenos, turno=turno,
                          ticket=ticket, clock=clock)
