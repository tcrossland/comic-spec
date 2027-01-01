"""Backgrounds and props, addressed by name from specs. Scene space is ~620 x 460, ground at y=425.

Add a background or prop by writing a function and registering it in BACKGROUNDS / PROPS.
All functions take keyword arguments straight from the spec."""
import math
import html as _html
lazy from collections.abc import Callable, Iterable, Sequence
lazy from typing import Any

from . import motion as smil
from .ai import MONITOR_SCREEN, _device
from .geometry import INK, Markup, Params, Point, sn, cs, f, E, P, poly, markup, shade
from .held import keyboard as _held_keyboard
from .city import CITY_PROPS, city
from .collage import _hex, _number, collage, framed
from .foundry import foundry, molten
from . import shore as _shore
from .greatwave import greatwave
from .shore import surfboard, surfers, wave
from .street import bicycle, car, street
from .market import MARKET_PROPS, market
from .home import HOME_PROPS, living_room
from .hovercraft import HOVERCRAFT_PROPS
from .kitchen import KITCHEN_PROPS
from .launch import LAUNCH_PROPS
from .lighting import LIGHTING_PROPS
from .lottery import LOTTERY_PROPS
from .painting import painting
from .park import PARK_PROPS, park
from .piano import PIANO_PROPS
from .shape import shape
from .spectre import SPECTRE_PROPS, ruin
from .vectors import VECTOR_PROPS
from .watch import watch
from .weather import WEATHER_PROPS
from .lettering import DISPLAY, FONTS, family, sfx as _sfx
from .figure import figure as _figure
from .poses import with_legs, with_pose

SW = 620
GROUND = 425

PATTERNS = (
    '<pattern id="t1" width="5" height="5" patternUnits="userSpaceOnUse"><rect width="5" height="5" fill="#fff"></rect>'
    '<circle cx="2.5" cy="2.5" r=".95" fill="#1E1A16"></circle></pattern>'
    '<pattern id="t2" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="#fff"></rect>'
    '<circle cx="2" cy="2" r="1.35" fill="#1E1A16"></circle></pattern>'
    '<pattern id="tn" width="6" height="6" patternUnits="userSpaceOnUse">'
    '<circle cx="3" cy="3" r="1.1" fill="#1E1A16" fill-opacity=".3"></circle></pattern>'
    # line: wobbly — displace every stroke by a little low-frequency noise, like a hand-drawn line
    '<filter id="wobble" x="-15%" y="-15%" width="130%" height="130%">'
    '<feTurbulence type="fractalNoise" baseFrequency=".035" numOctaves="2" seed="7" result="noise"></feTurbulence>'
    '<feDisplacementMap in="SourceGraphic" in2="noise" scale="6" xChannelSelector="R" yChannelSelector="G">'
    '</feDisplacementMap></filter>')


# ---------------- backgrounds ----------------
def cafe(stripes: int = 12, hour: float | None = None, minute: float | None = None, plant: str | None = None,
         wall: str | None = None, awning: str | bool | None = None, mono: bool = False,
         clock: bool = True) -> Markup:
    """A café wall with a striped awning, a window, a clock and a potted plant. mono: black and white with
    screentone, for manga strips; it sets every colour, so plant, wall and an awning colour are refused alongside it.
    awning: false leaves the awning off, for a panel whose balloons need the top of the wall. clock: false leaves
    the clock off the wall, for a panel where it would sit on someone's head; hour and minute are refused alongside
    it."""
    if not clock and (hour is not None or minute is not None):
        raise ValueError("a café without a clock takes no hour or minute")
    if awning is True:
        raise ValueError("a café's awning takes a colour, or false to leave it off")
    hour, minute = 4 if hour is None else hour, 0 if minute is None else minute
    given = [k for k, v in (("plant", plant), ("wall", wall), ("awning", awning)) if isinstance(v, str)]
    if mono and given:
        raise ValueError(f"a mono café sets its own colours: drop {', '.join(given)}")
    if mono:
        plant, wall, awning = INK, "#fff", "url(#t2)" if awning is None else awning
        glass, floor, pot, leaves, stripe = "url(#t1)", "#fff", "url(#t2)", "#fff", "#fff"
    else:
        plant = "#E0453A" if plant is None else plant
        wall = "#F3E3C8" if wall is None else wall
        awning = "#C0453A" if awning is None else awning
        glass, floor, pot, leaves, stripe = "#CFE6F2", "#C9B08A", "#B9653A", "#7E9A5C", "#FBF6EC"
    s = [E("rect", x=-200, y=-100, width=SW + 400, height=700, fill=wall)]
    if awning is not False:
        w = (SW + 200) / stripes
        s += [E("rect", x=f(-100 + i * w), y=-100, width=f(w), height=226, fill=awning if i % 2 else stripe)
              for i in range(stripes)]
        s.append(P("M-100 126 " + " ".join(f"Q{f(-100 + i * w + w / 2)} 140 {f(-100 + (i + 1) * w)} 126"
                                            for i in range(stripes)), sw=2))
    s.append(E("rect", x=40, y=170, width=130, height=150, fill=glass, stroke=INK, stroke_width=2.2)
             + P("M105 170 V320 M40 245 H170", sw=1.8))
    if clock:
        s.append(E("circle", cx=520, cy=190, r=22, fill="#fff", stroke=INK, stroke_width=2.2))
        ha, ma = (hour % 12) * 30 + minute * .5, minute * 6
        s.append(P(f"M520 190 L{f(520 + 12 * sn(ha))} {f(190 - 12 * cs(ha))} "
                   f"M520 190 L{f(520 + 17 * sn(ma))} {f(190 - 17 * cs(ma))}", sw=2))
    s.append(E("rect", x=-200, y=GROUND, width=SW + 400, height=200, fill=floor)
             + E("rect", x=-200, y=GROUND, width=SW + 400, height=200, fill="url(#tn)")
             + P(f"M-200 {GROUND} H{SW + 200}", sw=2.2))
    s.append(P("M552 425 l-6 -26 h28 l-6 26Z", fill=pot, sw=2)
             + E("circle", cx=560, cy=386, r=12, fill=leaves, stroke=INK, stroke_width=1.8)
             + E("circle", cx=554, cy=380, r=4, fill=plant) + E("circle", cx=566, cy=384, r=4, fill=plant))
    return "".join(s)


def stage(spot_x: float = 310, wall: bool = True) -> Markup:
    """Manga backstage: screentone wall, spotlight cone, sandbags, floorboards. wall=False: spotlight only."""
    s = []
    if wall:
        s.append(E("rect", x=-200, y=-100, width=SW + 400, height=700, fill="url(#t2)"))
    s.append(P(f"M{spot_x - 40} -100 L{spot_x + 40} -100 L{spot_x + 220} {GROUND} L{spot_x - 220} {GROUND}Z",
               fill="#fff", stroke="none", opacity=".96" if wall else ".12"))
    if wall:
        s.append(P("M70 -100 V300 M560 -100 V250", sw=2)
                 + E("ellipse", cx=70, cy=310, rx=10, ry=13, fill="url(#t1)", stroke=INK, stroke_width=2)
                 + E("ellipse", cx=560, cy=262, rx=10, ry=13, fill="url(#t1)", stroke=INK, stroke_width=2))
        s.append(E("rect", x=-200, y=GROUND, width=SW + 400, height=200, fill="#fff")
                 + P(f"M-200 425 H{SW + 200} M-200 442 H{SW + 200} M90 425 V460 M260 442 V480 M420 425 V442", sw=1.6))
    return "".join(s)


def plain(color: str = "#fff") -> Markup:
    return E("rect", x=-200, y=-100, width=SW + 400, height=700, fill=color)


def beach(sun_x: float = 430, horizon: float = 290, shore: float = 365, sky: str = "#F7CF92", glow: str = "#F29A6A",
          sun: str = "#FCE7A8", sea: str = "#3F7FA6", sand: str = "#E9CB91", overcast: bool = False,
          headland: str = "none", headland_x: float = 380, surf: bool = False, wet: bool = False) -> Markup:
    """Sunset beach: banded sky, a low sun half-set on the horizon, sea with a glitter path, sand from the
    shoreline down. `overcast: true` hides the sun behind banks of cloud instead; `headland: left` or `right`
    lays a headland with a lighthouse on the horizon, its cliff end at `headland_x`; `surf: true` rolls lines of
    white water in; `wet: true` lays the sky's light on the sand. Drawn from x=-800 to 1400 so very wide panels
    stay covered."""
    for key, v in (("horizon", horizon), ("shore", shore)):   # checked, but drawn as given, so old renders stay the same
        _number("beach", key, v, -10000, 10000)
    overcast, surf, wet = (_shore.flag("beach", k, v) for k, v in (("overcast", overcast), ("surf", surf), ("wet", wet)))
    headland = _shore.choice("beach", "headland", headland, _shore.SIDES)
    headland_x = _number("beach", "headland_x", headland_x, -10000, 10000)
    x0, w = -800, 2200
    if overcast:
        s = [_shore.sky_overcast(horizon, sky)]
    else:
        s = [E("rect", x=x0, y=-200, width=w, height=horizon + 200, fill=sky)]
        s += [E("rect", x=x0, y=f(horizon - h), width=w, height=f(h), fill=glow, opacity=f(o))
              for h, o in ((110, .25), (70, .35), (35, .5))]
        s.append(E("circle", cx=sun_x, cy=horizon, r=46, fill=sun, stroke=INK, stroke_width=2.2))
    if headland != "none":
        s.append(_shore.headland(headland, headland_x, horizon))
    s.append(E("rect", x=x0, y=horizon, width=w, height=shore - horizon, fill=sea)
             + P(f"M{x0} {horizon} H{x0 + w}", sw=2.2))
    if not overcast:
        s.append("".join(P(f"M{f(sun_x - 40 + 9*i)} {f(horizon + 10 + 11*i)} h{f(80 - 18*i)}", stroke=sun, sw=2.4)
                         for i in range(4)))
    s.append("".join(P(f"M{f(x)} {f(y)} q10 -5 20 0 q10 5 20 0", stroke="#D8EAF2", sw=1.6)
                     for x, y in ((-150, 318), (60, 340), (250, 326), (560, 344), (760, 318), (980, 338))))
    if surf:
        s.append(_shore.surf(horizon, shore))
    s.append(E("rect", x=x0, y=shore, width=w, height=600, fill=sand)
             + E("rect", x=x0, y=shore, width=w, height=600, fill="url(#tn)")
             + (_shore.wet(shore, sand, sky) if wet else "")
             + P(f"M{x0} {shore} q100 -8 200 0 q100 8 200 0 q100 -8 200 0 q100 8 200 0 q100 -8 200 0 "
                 f"q100 8 200 0 q100 -8 200 0 q100 8 200 0 q100 -8 200 0 q100 8 200 0 q100 -8 200 0", sw=2))
    return "".join(s)


def office(wall: str = "#E6E2D8", floor: str = "#B9B3A6",
           print_colors: Sequence[str] = ("#3C6FB0", "#E0453A", "#E8C04A"), print: bool = True,
           window: bool = True) -> Markup:
    """Interview room: plain wall, a window with blinds, a framed abstract print, skirting and floor. `print: false`
    leaves the print off, for a panel that hangs its own picture (a `framed` prop) or needs the wall; `window: false`
    leaves the window off."""
    for key, v in (("print", print), ("window", window)):
        if not isinstance(v, bool):
            raise ValueError(f"office: {key} must be true or false, not {v!r}")
    s = [E("rect", x=-400, y=-200, width=SW + 800, height=GROUND + 200, fill=wall)]
    if window:
        s.append(E("rect", x=40, y=110, width=150, height=170, fill="#D6E7F0", stroke=INK, stroke_width=2.2)
                 + "".join(P(f"M40 {y} H190", sw=1.2, stroke="#8C9AA2") for y in range(122, 280, 12))
                 + P("M115 110 V280", sw=1.4))
    a, b, c = print_colors
    if print:
        s.append(E("rect", x=420, y=130, width=120, height=90, fill="#FBF8F0", stroke=INK, stroke_width=2.6)
                 + E("circle", cx=460, cy=168, r=20, fill=a) + E("rect", x=482, y=150, width=40, height=40, fill=b)
                 + P("M432 205 Q470 185 528 205", stroke=c, sw=6))
    s.append(E("rect", x=-400, y=GROUND - 10, width=SW + 800, height=10, fill="#FBF8F0", stroke=INK, stroke_width=1.6)
             + E("rect", x=-400, y=GROUND, width=SW + 800, height=300, fill=floor)
             + P(f"M-400 {GROUND} H{SW + 400}", sw=2.2))
    return "".join(s)


def airport(wall: str = "#DDE3E8", floor: str = "#B8BEC4", sky: str = "#BFDDF0",
            title: str = "SALIDAS · DEPARTURES") -> Markup:
    """Departures hall: a long window onto the apron with a plane passing, a departures board, a tiled floor."""
    s = [E("rect", x=-400, y=-200, width=SW + 800, height=GROUND + 200, fill=wall)]
    s.append(E("rect", x=-400, y=70, width=SW + 800, height=220, fill=sky, stroke=INK, stroke_width=2.2)
             + "".join(P(f"M{x} 70 V290", sw=2.2) for x in range(-280, SW + 400, 130)))
    s.append(P("M380 150 l120 -14 q14 -1 16 6 l-4 6 l-120 14Z M450 141 l-26 -30 h14 l38 28 M444 150 l-18 26 h12 l30 -24",
               fill="#F4F1EC", sw=1.8))   # a plane climbing past the window
    s.append(E("rect", x=40, y=150, width=200, height=110, rx=4, fill="#22262C", stroke=INK, stroke_width=2.4)
             + E("text", _html.escape(title), x=140, y=170, fill="#F2C84B", font_size=11, text_anchor="middle",
                 font_family=DISPLAY, letter_spacing="1")
             + "".join(E("rect", x=54, y=180 + 14*i, width=w, height=6, fill="#F2C84B", opacity=".85")
                       + E("rect", x=54 + w + 10, y=180 + 14*i, width=40, height=6, fill="#8FD18A", opacity=".85")
                       for i, w in enumerate((90, 70, 110, 80, 60))))
    s.append(E("rect", x=-400, y=GROUND - 40, width=SW + 800, height=340, fill=floor)
             + "".join(P(f"M{x} {GROUND - 40} L{x + (x - 310)*.6} {GROUND + 120}", stroke="#9AA0A6", sw=1.2)
                       for x in range(-380, SW + 400, 70))
             + P(f"M-400 {GROUND - 40} H{SW + 400}", sw=2.2))
    return "".join(s)


def bedroom(night: bool = True, wall: str | None = None, bed_x: float = 310, bed_w: float = 260,
            pillow_y: float = 300) -> Markup:
    """Bedroom with the bed seen from its foot: a window, a headboard and pillow centred on bed_x, a bedside
    table with a lamp. Put a `duvet` prop in `over` to tuck a figure in; a figure with its hips about 100 below
    pillow_y and a strong `tilt` lays its head on the pillow. night: a dark room and a moon in the window."""
    wall = wall or ("#2E3452" if night else "#F1E6D6")
    x1, x2 = bed_x - bed_w/2, bed_x + bed_w/2
    s = [E("rect", x=-400, y=-200, width=SW + 800, height=GROUND + 200, fill=wall)]
    s.append(E("rect", x=-10, y=110, width=130, height=150, fill="#1C2340" if night else "#CFE6F2", stroke=INK,
               stroke_width=2.4) + P("M55 110 V260 M-10 185 H120", sw=2)
             + (E("circle", cx=88, cy=145, r=14, fill="#F4EBC8") if night else ""))
    s.append(E("rect", x=-400, y=GROUND - 20, width=SW + 800, height=320, fill="#5A4A3E" if night else "#B08A62")
             + P(f"M-400 {GROUND - 20} H{SW + 400}", sw=2.2))
    s.append(E("rect", x=f(x1 - 12), y=f(pillow_y - 70), width=f(bed_w + 24), height=f(GROUND - pillow_y + 50), rx=14,
               fill="#6B4A3A" if night else "#9A6A4A", stroke=INK, stroke_width=2.4))
    s.append(E("ellipse", cx=f(bed_x), cy=f(pillow_y), rx=f(bed_w*.32), ry=24, fill="#C9CEDF" if night else "#FBF8F0",
               stroke=INK, stroke_width=2.2))
    tx = x2 + 30
    s.append(E("rect", x=f(tx), y=330, width=70, height=GROUND - 330, fill="#7A5A44", stroke=INK, stroke_width=2.2)
             + P(f"M{f(tx + 35)} 330 V300", sw=2.4)
             + P(f"M{f(tx + 18)} 300 h34 l-8 -26 h-18Z", fill="#E8C07A" if night else "#F4E1B8", sw=2))
    return "".join(s)


def port(horizon: float = 250, quay_y: float = 345, sky: str = "#9CC8E4", sea: str = "#3F7FA6",
         quay: str = "#A39B92") -> Markup:
    """Harbour seen from the quay: sky, a far headland with a lighthouse, sea, and the quay's stone edge with
    bollards in the foreground (figures stand on it at the usual ground)."""
    s = [E("rect", x=-400, y=-200, width=SW + 800, height=horizon + 200, fill=sky)]
    s.append(P(f"M-400 {horizon} L-60 {horizon - 30} L120 {horizon - 18} L260 {horizon} Z", fill="#7E9A7A", sw=1.8)
             + E("rect", x=60, y=horizon - 66, width=12, height=42, fill="#F4F1EC", stroke=INK, stroke_width=1.6)
             + P(f"M60 {horizon - 54} h12 M60 {horizon - 40} h12", stroke="#E0453A", sw=4))
    s.append(E("rect", x=-400, y=horizon, width=SW + 800, height=quay_y - horizon, fill=sea)
             + P(f"M-400 {horizon} H{SW + 400}", sw=2)
             + "".join(P(f"M{x} {y} q10 -5 20 0 q10 5 20 0", stroke="#D8EAF2", sw=1.6)
                       for x, y in ((40, 280), (260, 300), (480, 275), (640, 315), (120, 325))))
    s.append(E("rect", x=-400, y=quay_y, width=SW + 800, height=400, fill=quay)
             + P(f"M-400 {quay_y} H{SW + 400}", sw=2.6)
             + P(f"M-400 {quay_y + 8} H{SW + 400}", stroke="#8A827A", sw=1.4)
             + "".join(E("rect", x=x - 9, y=quay_y + 2, width=18, height=22, rx=5, fill="#3A3E48", stroke=INK,
                         stroke_width=2) for x in (60, 560)))
    return "".join(s)


VIEWS = ("inside", "outside")
VAULTS = ("none", "closed", "open")
LIGHTS = ("#5BE37D", "#5BE37D", "#5BE37D", "#5AA8F0", "#5BE37D", "#F2B544", "#5BE37D", "#5AA8F0")


def datacentre(view: str = "inside", vault: str = "none", miasma: float = 0) -> Markup:
    """A datacentre. `view: inside` (default) looks down its cold aisle: rows of racks facing each other, each unit
    with a status light, perforated blue floor tiles, cable trays and a light strip overhead. At the aisle's end,
    `vault: closed` draws a round vault door in the wall and `vault: open` swings it open on an empty vault; `none`
    (default) is a plain wall. `view: outside` is the hall from its car park at night, where no vault can be seen.
    `miasma` (0 to 1) seeps a dark violet smoke from under the racks, or from the chillers and the loading bay outside;
    it drifts for 4 s and stops."""
    if not isinstance(view, str) or view not in VIEWS:
        raise ValueError(f"view must be one of {', '.join(VIEWS)}, not {view!r}")
    if not isinstance(vault, str) or vault not in VAULTS:
        raise ValueError(f"vault must be one of {', '.join(VAULTS)}, not {vault!r}")
    if not isinstance(miasma, (int, float)) or isinstance(miasma, bool) or not 0 <= miasma <= 1:
        raise ValueError(f"miasma must be a number from 0 to 1, not {miasma!r}")
    if view == "outside":
        if vault != "none":
            raise ValueError(f"vault: {vault} can't be seen with view: outside")
        return _outside(miasma)
    vx, vy, F = 310, 230, 420   # vanishing point and focal length: the floor meets the ground line two units in
    half, top, ceil, near, depth, racks = 1.2, -1.15, -1.6, 1.2, .95, 6   # aisle half-width, rack top, ceiling
    far = near + racks*depth   # the end wall, just behind the last rack

    def pt(X: float, Y: float, Z: float) -> Point:   # aisle space (X across, Y down, Z away; the floor at Y = 1) to scene space
        return vx + F*X/Z, vy + F*Y/Z

    def quad(*pts: Point, **k: Any) -> Markup:
        return P("M" + " L".join(f"{f(x)} {f(y)}" for x, y in pts) + "Z", **k)
    s = [E("rect", x=-400, y=-200, width=SW + 800, height=800, fill="#1E2228")]
    # the floor: perforated tiles in the cold aisle, running out under the racks
    floor = quad(pt(-4, 1, near), pt(4, 1, near), pt(4, 1, far), pt(-4, 1, far), fill="#9FB6C8", sw=0, stroke="none")
    s.append(floor + quad(pt(-half, 1, near), pt(half, 1, near), pt(half, 1, far), pt(-half, 1, far), fill="url(#tn)",
                          sw=0, stroke="none"))
    for X in (-1.2, -.6, 0, .6, 1.2):
        a, b = pt(X, 1, near), pt(X, 1, far)
        s.append(P(f"M{f(a[0])} {f(a[1])} L{f(b[0])} {f(b[1])}", stroke="#7E95A8", sw=1.2))
    z = near
    while z < far:
        a, b = pt(-half, 1, z), pt(half, 1, z)
        s.append(P(f"M{f(a[0])} {f(a[1])} L{f(b[0])} {f(b[1])}", stroke="#7E95A8", sw=1.2))
        z += .6
    # overhead: cable trays and light strips running down the aisle
    for X in (-.7, .7):
        Y = ceil + .12
        s.append(quad(pt(X - .15, Y, near), pt(X + .15, Y, near), pt(X + .15, Y, far), pt(X - .15, Y, far),
                      fill="#3A404A", stroke=INK, sw=1.4))
    s.append(quad(pt(-.12, ceil, near), pt(.12, ceil, near), pt(.12, ceil, far), pt(-.12, ceil, far),
                  fill="#DCEBF5", stroke="none", sw=0))
    # the end wall, and the vault in it
    wl, wr = pt(-half, top - .5, far), pt(half, 1, far)
    s.append(E("rect", x=f(wl[0]), y=f(wl[1]), width=f(wr[0] - wl[0]), height=f(wr[1] - wl[1]), fill="#3A404A",
               stroke=INK, stroke_width=2))
    cx, cy = vx, pt(0, -.15, far)[1]
    r = F*.95/far
    match vault:
        case "none":
            s.append("".join(P(f"M{f(cx - 22)} {f(cy - 30 + 8*i)} h44", stroke="#2A2E34", sw=2.4) for i in range(5)))
        case "closed":
            s.append(_vault_door(cx, cy, r))
        case _:
            s.append(E("circle", cx=f(cx), cy=f(cy), r=f(r), fill="#15171B", stroke=INK, stroke_width=2.4)
                     + "".join(P(f"M{f(cx - r*.75)} {f(cy - r*.35 + r*.38*i)} H{f(cx + r*.75)}", stroke="#4A515C", sw=2)
                               for i in range(3)))   # empty shelves
            door = _vault_door(0, 0, r)   # swung open on its hinge, seen nearly edge-on
            s.append(markup(t'<g transform="translate({f(cx + r*1.08)} {f(cy)}) scale(.3 1)">{door}</g>'))
    # the racks: each a face on the aisle, its servers in rows and their lights
    for side in (-1, 1):
        for n in range(racks):
            z = near + n*depth
            z1, X = z + depth, side*half
            a, b, c, d = pt(X, top, z), pt(X, top, z1), pt(X, 1, z1), pt(X, 1, z)
            s.append(quad(a, b, c, d, fill="#2B3038", stroke=INK, sw=2))
            for i in range(1, 12):   # the units, and a light at the aisle end of each
                Y = top + i*(1 - top)/12
                p0, p1 = pt(X, Y, z + .05), pt(X, Y, z1 - .05)
                s.append(P(f"M{f(p0[0])} {f(p0[1])} L{f(p1[0])} {f(p1[1])}", stroke="#454C57", sw=1))
                lx, ly = pt(X, Y - .05, z + .18 + .1*((i + n) % 3))
                s.append(E("circle", cx=f(lx), cy=f(ly), r=f(max(.8, F*.022/z)),
                           fill=LIGHTS[(3*i + 5*n + (side > 0)) % len(LIGHTS)]))
    if miasma:
        s.append(_miasma(pt, F, half, near, far, miasma))
    return "".join(s)


def _vault_door(cx: float, cy: float, r: float) -> Markup:
    """A round steel vault door: a rim of bolts, a wheel of spokes at its centre."""
    bolts = "".join(E("circle", cx=f(cx + r*.86*cs(a)), cy=f(cy + r*.86*sn(a)), r=f(r*.05), fill="#5A6270")
                    for a in range(0, 360, 30))
    spokes = "".join(P(f"M{f(cx)} {f(cy)} L{f(cx + r*.42*cs(a))} {f(cy + r*.42*sn(a))}", stroke=INK, sw=2.4)
                     for a in range(0, 360, 60))
    return (E("circle", cx=f(cx), cy=f(cy), r=f(r), fill="#9AA3AE", stroke=INK, stroke_width=2.4)
            + E("circle", cx=f(cx), cy=f(cy), r=f(r*.72), fill="#B4BCC6", stroke=INK, stroke_width=1.6) + bolts
            + spokes + E("circle", cx=f(cx), cy=f(cy), r=f(r*.42), fill="none", stroke=INK, stroke_width=3)
            + E("circle", cx=f(cx), cy=f(cy), r=f(r*.1), fill="#5A6270", stroke=INK, stroke_width=1.6))


MIASMA = ("#2A1633", "#4A2659", "#6E3A80")   # deep to light: the smoke's body, its folds, its glowing edge


def _op(v: float) -> str:
    """An opacity to two places and never below .01, so even the faintest miasma draws every layer."""
    return f"{max(v, .01):.2f}"


def _blob(cx: float, cy: float, rx: float, ry: float, seed: float) -> str:
    """A lumpy closed cloud round (cx, cy): an ellipse whose radius swells and dips with seed."""
    n, pts = 10, []
    for i in range(n):
        a = 360*i/n
        k = 1 + .18*sn(a*3 + seed*47) + .1*cs(a*5 + seed*31)
        pts.append((cx + rx*k*cs(a), cy + ry*k*sn(a)))
    mids = [((p[0] + q[0])/2, (p[1] + q[1])/2) for p, q in zip(pts, pts[1:] + pts[:1])]
    d = f"M{f(mids[-1][0])} {f(mids[-1][1])}"
    for p, q in zip(pts, mids):
        d += f" Q{f(p[0])} {f(p[1])} {f(q[0])} {f(q[1])}"
    return d + "Z"


def _miasma(pt: Callable[[float, float, float], Point], F: float, half: float, near: float, far: float,
            amount: float) -> Markup:
    """Smoke from under both rows of racks, pooled in the aisle, with puffs rising and thinning up the rack faces.
    Each puff drifts a few pixels and back over 4 s, then holds (SMIL, frozen: WCAG 2.2.2)."""
    out, i = [], 0
    for side in (-1, 1):
        z = near + .3
        while z < far:
            x, y = pt(side*(half - .15), 1, z)
            r = min(F*.5/z, 60)
            dx, dy = -side*r*.12, -r*.18
            puff = "".join(P(_blob(x - side*r*.2*k, y - r*.12*k, r*(1.3 - .3*k), r*(.32 - .06*k), i + k),
                             fill=MIASMA[k], stroke="none", sw=0, opacity=_op(amount*(.7 - .15*k))) for k in range(3))
            rise = "".join(P(_blob(*pt(side*(half - .05), .75 - .35*j - .12*(i % 3), z + .35 + .1*j), r*(.32 - .07*j),
                                   r*(.22 - .05*j), i*7 + j), fill=MIASMA[1 + j % 2], stroke="none", sw=0,
                             opacity=_op(amount*(.6 - .17*j))) for j in range(3)) if i % 2 == 0 else ""
            drift = smil.transform("translate", ("0 0", f"{f(dx)} {f(dy)}", "0 0"), 4, hold=True)
            out.append(markup(t'<g>{puff}{rise}{drift}</g>'))
            z, i = z + .7, i + 1
    x0, y0 = pt(0, 1, near + .9)
    out.insert(0, P(_blob(x0, y0, 150*amount + 60, 26*amount + 12, 0), fill=MIASMA[0], stroke="none", sw=0,
                    opacity=_op(amount*.75)))   # the pool in the aisle
    return "".join(out)


def _outside(miasma: float) -> Markup:
    """The datacentre from its car park at night: a long hall with a few lit windows running out of frame to the
    right, chillers on the roof, a lit entrance and a loading bay, behind a security fence under floodlights."""
    s = [E("rect", x=-400, y=-200, width=SW + 800, height=GROUND + 200, fill="#151C27")]
    s += [E("circle", cx=x, cy=y, r=1.1, fill="#C9D3E0") for x, y in
          ((-40, 40), (30, 120), (95, 22), (170, 80), (240, 30), (330, 110), (395, 55), (470, 18), (540, 95),
           (610, 45), (680, 130))]
    hills = "M-400 330 Q-200 300 0 318 T420 306 T900 322 V430 H-400Z"
    s.append(P(hills, fill="#222C3A", stroke="none", sw=0))
    x0, x1, top, base = 40, SW + 400, 222, 372
    # the roof: chillers in a row, with exhaust stacks
    for i, x in enumerate(range(x0 + 30, x1, 74)):
        s.append(E("rect", x=x, y=top - 24, width=58, height=24, fill="#3E4652", stroke=INK, stroke_width=1.8)
                 + "".join(P(f"M{x + 6 + 9*k} {top - 20} v16", stroke="#2B313A", sw=1.6) for k in range(6)))
        if i % 3 == 1:
            s.append(E("rect", x=x + 62, y=top - 46, width=8, height=46, fill="#4E5763", stroke=INK, stroke_width=1.6))
    rise, seep = _outside_miasma(x0, x1, top, base, miasma) if miasma else ("", "")
    # the hall: cladding panels, a louvre band, an entrance, a loading bay and a few lit windows
    s.append(E("rect", x=x0, y=top, width=x1 - x0, height=base - top, fill="#4E5763", stroke=INK, stroke_width=2.4))
    s.append("".join(P(f"M{x} {top + 44} V{base}", stroke="#434B56", sw=1.4) for x in range(x0 + 46, x1, 46)))
    s.append(E("rect", x=x0, y=top + 10, width=x1 - x0, height=26, fill="#3A414C", stroke=INK, stroke_width=1.6)
             + "".join(P(f"M{x0} {top + 15 + 5*k} H{x1}", stroke="#2B313A", sw=1.2) for k in range(4)))
    s.append(E("rect", x=96, y=base - 66, width=44, height=66, fill="#F2D27A", stroke=INK, stroke_width=2)
             + P(f"M118 {base - 66} V{base}", stroke=INK, sw=1.6)
             + P(f"M84 {base - 74} h68 l-6 8 h-56z", fill="#3A414C", sw=1.8))   # the lit entrance under its canopy
    s.append(E("rect", x=300, y=base - 78, width=96, height=78, fill="#6B7380", stroke=INK, stroke_width=2)
             + "".join(P(f"M300 {base - 78 + 7*k} h96", stroke="#5A626E", sw=1.2) for k in range(1, 11)))
    s.append("".join(E("rect", x=x, y=top + 52, width=10, height=10, fill="#F2D27A", stroke=INK, stroke_width=1.2)
                     for x in (168, 192, 470)))
    # the car park, and the fence in front of the hall
    s.append(E("rect", x=-400, y=base, width=SW + 800, height=600, fill="#2E3238")
             + P(f"M-400 {base} H{SW + 400}", sw=2.4)
             + "".join(P(f"M{x} 452 L{x + 40} 470", stroke="#A9A48F", sw=2) for x in range(-60, SW + 80, 90)))
    s.append(seep)   # between the hall and the fence
    fy, fh = 398, 64
    mesh = "".join(P(f"M{x} {fy - fh} l{fh} {fh} M{x + fh} {fy - fh} l{-fh} {fh}", stroke="#7A828C", sw=.9)
                   for x in range(-400, SW + 400, 18))
    s.append(markup(t'<g opacity=".55">{mesh}</g>')
             + P(f"M-400 {fy - fh} H{SW + 400}", stroke="#8A929C", sw=2.4)
             + "".join(P(f"M{x} {fy - fh - 10} V{fy}", stroke="#8A929C", sw=3.2) for x in range(-380, SW + 400, 110))
             + P(" ".join(f"M{x} {fy - fh - 6} a5 5 0 1 1 10 0" for x in range(-400, SW + 400, 10)),
                 stroke="#8A929C", sw=1.1))   # razor wire
    # floodlights on poles, each throwing a pale cone onto the car park
    for x in (10, 560):
        s.append(P(f"M{x} {GROUND + 10} L{x - 90} {GROUND + 10} L{x - 6} 150 L{x + 6} 150 L{x + 90} {GROUND + 10}Z",
                   fill="#F6E7B0", stroke="none", sw=0, opacity=".05")
                 + P(f"M{x} {GROUND} V146", stroke="#6F7782", sw=4)
                 + E("rect", x=x - 12, y=140, width=24, height=10, rx=2, fill="#F6E7B0", stroke=INK, stroke_width=1.8))
    s.append(rise)
    return "".join(s)


def _outside_miasma(x0: int, x1: int, top: float, base: float, amount: float) -> tuple[Markup, Markup]:
    """Smoke rising from the chillers, and smoke seeping out under the loading bay door into the car park:
    returned apart, since the fence stands between them."""
    out = []
    for i, x in enumerate(range(x0 + 59, x1, 148)):
        puffs = "".join(P(_blob(x + 6*j*(-1)**i, top - 34 - 26*j, 30 - 5*j, 16 - 3*j, i*5 + j), fill=MIASMA[2 - j],
                          stroke="none", sw=0, opacity=_op(amount*(.8 - .15*j))) for j in range(3))
        drift = smil.transform("translate", ("0 0", f"{f(4 - 8*(i % 2))} -8", "0 0"), 4, hold=True)
        out.append(markup(t'<g>{puffs}{drift}</g>'))
    seep = "".join(P(_blob(348 + 40*k, base + 6 + 8*abs(k), 60 - 10*abs(k), 10, 40 + k), fill=MIASMA[abs(k) % 2],
                     stroke="none", sw=0, opacity=_op(amount*.7)) for k in (-2, -1, 0, 1, 2))
    drift = smil.transform("translate", ("0 0", "0 4", "0 0"), 4, hold=True)
    return "".join(out), markup(t'<g>{seep}{drift}</g>')


BACKGROUNDS: frozendict[str, Callable[..., Markup]] = frozendict(ruin=ruin, cafe=cafe, stage=stage, plain=plain, beach=beach, office=office, airport=airport,
                         bedroom=bedroom, port=port, datacentre=datacentre, market=market, foundry=foundry, collage=collage,
                         street=street, greatwave=greatwave, living_room=living_room, city=city,
                         park=park, none=lambda: "")


# ---------------- props ----------------
def table(x: float = 310, top: float = 331) -> Markup:
    return (E("rect", x=x - 4, y=top + 1, width=8, height=GROUND - top - 3, fill="#6B4A2E", stroke=INK, stroke_width=1.8)
            + E("ellipse", cx=x, cy=GROUND - 2, rx=24, ry=5, fill="#6B4A2E", stroke=INK, stroke_width=1.8)
            + E("ellipse", cx=x, cy=top, rx=46, ry=9, fill="#8A6A4A", stroke=INK, stroke_width=2.2))


def focus(cx: float = 310, cy: float = 230, color: str = INK, opacity: float = .2) -> Markup:
    """Manga focus (speed) lines radiating from a point."""
    d = []
    for i in range(90):
        a = i * 2 * math.pi / 90
        r0, da = 120 + (i * 37 % 70), .01
        d.append(f"M{cx + r0 * math.cos(a):.0f} {cy + r0 * math.sin(a):.0f}"
                 f"L{cx + 700 * math.cos(a - da):.0f} {cy + 700 * math.sin(a - da):.0f}"
                 f"L{cx + 700 * math.cos(a + da):.0f} {cy + 700 * math.sin(a + da):.0f}Z")
    return E("path", d="".join(d), fill=color, opacity=opacity)


def floor_glow(x: float = 310, rx: float = 200, color: str = "#F4F1EC", opacity: float = .15) -> Markup:
    return E("ellipse", cx=x, cy=GROUND + 3, rx=rx, ry=10, fill=color, opacity=opacity)


def strut(x1: float, y1: float, x2: float, y2: float = GROUND - 1) -> Markup:
    """The wooden stand behind a cardboard character."""
    d = f"M{x1} {y1} L{x2} {y2}"
    return P(d, stroke="#8A6A4A", sw=7) + P(d, stroke="#4A3220", sw=1.5, opacity=".6")


def gloom(xs: Iterable[float], y: float = 60, length: float = 90, color: str = INK) -> Markup:
    """Vertical 'gloom' lines above a shocked character."""
    return P(" ".join(f"M{x} {y + (i % 3) * 6} V{y + length - (i % 2) * 10}" for i, x in enumerate(xs)),
             stroke=color, sw=1.6, opacity=".7")


def motion(d: str, color: str = INK, width: float = 2.4) -> Markup:
    """Free-form motion/emanata strokes as an SVG path string."""
    return P(d, stroke=color, sw=width)


def text(x: float, y: float, lines: Iterable[str], size: float = 10, color: str = "#6B4A2E",
         font: str = FONTS["bangers"].family) -> Markup:
    return "".join(markup(t'<text x="{x}" y="{y + i * size * 1.2}" text-anchor="middle" font-family="{font}, cursive" '
                          t'font-size="{size}" fill="{color}" letter-spacing="1">{t:text}</text>')
                   for i, t in enumerate(lines))


def sfx(text: str, x: float, y: float, size: float = 30, rot: float = -8, fill: str = "#E0453A") -> Markup:
    return _sfx(text, x, y, size, rot, fill)


def desk(x1: float = 140, x2: float = 480, top: float = 318, color: str = "#8C6A4A") -> Markup:
    """A long desk seen from the front: a top slab at `top` and a front panel down to the floor."""
    return (E("rect", x=f(x1), y=f(top + 10), width=f(x2 - x1), height=f(GROUND - top - 10), fill=color, stroke=INK, stroke_width=2.2)
            + E("rect", x=f(x1 - 8), y=f(top), width=f(x2 - x1 + 16), height=10, fill="#B08A62", stroke=INK, stroke_width=2.2)
            + P(f"M{f(x1 + 12)} {f(top + 24)} H{f(x2 - 12)}", stroke="#6B4E34", sw=1.4))


def chair(x: float = 310, seat: float = 384, back: float = 294, facing: str = "right", color: str = "#3A3F47") -> Markup:
    """An office chair standing on the floor: a seat whose top is at `seat` on a gas column, a five-star base on
    castors, and a backrest whose top is at `back`. `facing` is the way the seat faces, so a figure sitting on
    it faces the same way, its back to the backrest: `right` or `left` seen side on, `front` towards the
    reader, the backrest behind the seat. The default seat takes a figure at s 1 with `legs: sit` on the
    ground at 425, its hips at x."""
    x = _number("chair", "x", x, -10000, 10000)
    seat, back = _number("chair", "seat", seat, -10000, GROUND - 40), _number("chair", "back", back, -10000, 10000)
    if back > seat - 30:
        raise ValueError(f"chair: back must be at least 30 above the seat (seat {seat:g}), not {back:g}")
    if facing not in ("right", "left", "front"):
        raise ValueError(f"chair: facing must be right, left or front, not {facing!r}")
    color = _hex("chair", "color", color)
    d = -1 if facing == "right" else 1   # towards the backrest
    rear = x + d*30
    if facing == "front":   # the backrest behind the seat, as wide; its post hidden behind them
        rest = E("rect", x=f(x - 28), y=f(back), width=56, height=f(seat + 6 - back), rx=10, fill=shade(color, .85),
                 stroke=INK, stroke_width=2)
    else:
        rest = (P(f"M{f(x + d*8)} {f(seat + 8)} L{f(rear)} {f(seat - 6)} L{f(rear)} {f((seat + back)/2)}", stroke=INK, sw=5)
                + P(f"M{f(x + d*8)} {f(seat + 8)} L{f(rear)} {f(seat - 6)} L{f(rear)} {f((seat + back)/2)}", stroke="#8A8F98",
                    sw=2.6)   # the backrest's post
                + E("rect", x=f(rear - 7), y=f(back), width=14, height=f(seat - 18 - back), rx=7, fill=color, stroke=INK,
                    stroke_width=2))   # the backrest
    out = (E("rect", x=f(x - 4), y=f(seat + 10), width=8, height=f(GROUND - 18 - seat), fill="#8A8F98", stroke=INK,
             stroke_width=1.6)   # the gas column
           + P(f"M{f(x - 34)} {f(GROUND - 12)} L{f(x)} {f(GROUND - 18)} L{f(x + 34)} {f(GROUND - 12)}", stroke=INK, sw=6)
           + P(f"M{f(x - 34)} {f(GROUND - 12)} L{f(x)} {f(GROUND - 18)} L{f(x + 34)} {f(GROUND - 12)}", stroke=color, sw=3.4)
           + "".join(E("circle", cx=f(cx), cy=f(GROUND - 5), r=5, fill=INK) for cx in (x - 34, x, x + 34))   # castors
           + rest
           + E("rect", x=f(x - 32), y=f(seat), width=64, height=12, rx=6, fill=color, stroke=INK, stroke_width=2))
    return markup(t'<g>{out}</g>')


def page(x: float = 310, y: float = 300, w: float = 60, h: float = 80, rot: float = 0, figure: Params | None = None,
         pencil: bool = False, paper: str = "#FBF8F0") -> Markup:
    """A sheet of paper centred on (x, y), turned by `rot` degrees, with a small figure drawn on it from the
    `figure` dict (any figure keys; it is scaled to fit and stood on the bottom margin). pencil: light
    construction lines (centre line, head oval, shoulder line) left visible, as in a rough."""
    top, bottom = y - h / 2, y + h / 2
    s = [E("rect", x=f(x - w / 2), y=f(top), width=f(w), height=f(h), fill=paper, stroke=INK, stroke_width=1.4)]
    if pencil:
        g: dict[str, Any] = dict(stroke="#8E8E9A", sw=.8, opacity=".8")
        s.append(P(f"M{f(x)} {f(top + 4)} V{f(bottom - 4)}", **g)
                 + E("ellipse", cx=f(x), cy=f(top + h * .2), rx=f(w * .16), ry=f(h * .12), fill="none",
                     stroke="#8E8E9A", stroke_width=.8, opacity=".8")
                 + P(f"M{f(x - w * .3)} {f(top + h * .36)} H{f(x + w * .3)}", **g))
    if figure:
        fig = dict(figure)
        fig.setdefault("x", x)
        fig["s"] = fig.get("s", 1) * .8 * h / 235
        fig["ground"] = bottom - h * .05
        s.append(_figure(**with_legs("page", {}, fig, with_pose("page", {}, fig, fig))))
    return markup(t'<g transform="rotate({f(rot)} {f(x)} {f(y)})">') + "".join(s) + "</g>"


def duvet(x: float = 310, w: float = 280, top: float = 318, color: str = "#E8B4C8", hem: str = "#F4F1EC") -> Markup:
    """A duvet over a bed seen from its foot: a soft mound from `top` down past the floor, with a turned-down hem.
    In `over`, it tucks in a figure drawn in the bed."""
    x1, x2 = x - w/2, x + w/2
    return (P(f"M{f(x1)} {GROUND + 60} L{f(x1)} {f(top + 18)} Q{f(x1)} {f(top)} {f(x1 + 30)} {f(top)} "
              f"Q{f(x)} {f(top - 10)} {f(x2 - 30)} {f(top)} Q{f(x2)} {f(top)} {f(x2)} {f(top + 18)} L{f(x2)} {GROUND + 60}Z",
              fill=color, sw=2.4)
            + P(f"M{f(x1 + 2)} {f(top + 16)} Q{f(x)} {f(top + 6)} {f(x2 - 2)} {f(top + 16)}", stroke=hem, sw=7)
            + P(f"M{f(x - w*.2)} {f(top + 50)} q20 30 0 70 M{f(x + w*.25)} {f(top + 40)} q-16 40 4 80", sw=1.4, opacity=".5"))


def phone(x: float = 310, y: float = 330, glow: bool = False, rot: float = 0) -> Markup:
    """A phone lying on a surface, seen side-on; glow: the screen is lit and it buzzes."""
    s = E("rect", x=f(x - 12), y=f(y - 4), width=24, height=5, rx=2, fill="#22262C", stroke=INK, stroke_width=1.4)
    if glow:
        s = (E("ellipse", cx=f(x), cy=f(y - 8), rx=22, ry=10, fill="#9FD3F0", opacity=".35") + s
             + "".join(P(f"M{f(x + d*18)} {f(y - 10)} q{d*4} -4 0 -9", sw=1.6) for d in (-1, 1)))
    return markup(t'<g transform="rotate({f(rot)} {f(x)} {f(y)})">{s}</g>')


def suitcase(x: float = 310, color: str = "#3C6FB0", handle: bool = True) -> Markup:
    """A wheeled suitcase standing on the ground at x, its handle pulled up when `handle` is true."""
    top = GROUND - 56
    s = (E("rect", x=f(x - 18), y=top, width=36, height=50, rx=5, fill=color, stroke=INK, stroke_width=2.2)
         + P(f"M{f(x - 8)} {top + 6} V{top + 44} M{f(x + 8)} {top + 6} V{top + 44}", sw=1.4, opacity=".6")
         + "".join(E("circle", cx=f(x + d), cy=GROUND - 3, r=3.5, fill=INK) for d in (-11, 11)))
    if handle:
        s = P(f"M{f(x - 6)} {top} V{top - 34} H{f(x + 6)} V{top}", sw=2.6) + s
    return s


# a sign's lettering: (font-family, font-weight, letter-spacing, average glyph width as a fraction of its size)
SIGN_FONTS = {"bangers": (DISPLAY, "400", "1", .62),
              "atkinson": (family("atkinson", "sans-serif"), "600", "0", .58),   # screen text
              "encode": (family("encode", "sans-serif"), "700", "0", .78)}       # a departures board


def sign(x: float = 310, y: float = 250, lines: str | Sequence[str] = ("SIGN",), w: float = 130, h: float | None = None,
         post: bool = True, color: str = "#F4F1EC", ink: str = INK, size: float = 13, font: str = "bangers") -> Markup:
    """A sign board centred on (x, y) with one or more lines of text, on a post down to the ground. The board
    widens past `w` to fit its longest line. `font` letters it in Bangers (the default), `atkinson` (the chat
    sans, for a screen) or `encode` (Encode Sans Expanded, for a departures board)."""
    if not isinstance(font, str) or font not in SIGN_FONTS:
        raise ValueError(f"sign: font must be one of {', '.join(SIGN_FONTS)}, not {font!r}")
    family, weight, spacing, cw = SIGN_FONTS[font]
    lines = [lines] if isinstance(lines, str) else list(lines)
    w = max(w, 20 + size*cw*max(len(l) for l in lines))   # never narrower than its longest line
    h = h or 14 + size*1.25*len(lines)
    s = P(f"M{f(x)} {f(y + h/2)} V{GROUND}", sw=5) if post else ""
    s += E("rect", x=f(x - w/2), y=f(y - h/2), width=f(w), height=f(h), rx=4, fill=color, stroke=INK, stroke_width=2.4)
    top = y - size*1.25*len(lines)/2
    s += "".join(E("text", _html.escape(l), x=f(x), y=f(top + size*(1.25*i + 1)), fill=ink, font_size=size,
                   text_anchor="middle", font_family=family, letter_spacing=spacing,
                   **({"font_weight": weight} if font != "bangers" else {}))
                 for i, l in enumerate(lines))
    return s


GOLD, GOLD_LIT, GOLD_DARK, COPPER = "#D4A23A", "#F2CF6A", "#A87A22", "#C7803A"


def quantum(x: float = 310, y: float = 60, plates: int = 5, glow: bool = True) -> Markup:
    """A quantum computer's cryostat with its can off: stacked gold plates hung from a frame at `y`, narrowing
    downwards, joined by rods and coiled cables, with the chip at the bottom; `glow` lights it with the cold."""
    if not isinstance(plates, int) or isinstance(plates, bool) or not 2 <= plates <= 7:
        raise ValueError(f"quantum: plates must be a whole number from 2 to 7, not {plates!r}")
    gap, s = 44, []
    radii = [74 - 10*i for i in range(plates)]
    ys = [y + 20 + gap*i for i in range(plates)]
    s.append(E("rect", x=f(x - 96), y=f(y - 10), width=192, height=12, rx=2, fill="#5A6270", stroke=INK,
               stroke_width=2)
             + "".join(P(f"M{f(x + k)} {f(y + 2)} V{f(ys[0])}", stroke="#8A929C", sw=3) for k in (-50, 50)))
    for i in range(plates - 1):   # rods and coiled cables between each plate and the next
        r0, r1, y0, y1 = radii[i], radii[i + 1], ys[i], ys[i + 1]
        s.append("".join(P(f"M{f(x + k*r0*.6)} {f(y0)} L{f(x + k*r1*.6)} {f(y1)}", stroke=GOLD_DARK, sw=2.4)
                         for k in (-1, 1)))
        for k in (-1, 1):
            cx = x + k*r1*.25
            d = f"M{f(cx)} {f(y0 + 4)}" + "".join(f" q{f(k*7)} 4 0 8" if j % 2 == 0 else f" q{f(-k*7)} 4 0 8"
                                                 for j in range(int((y1 - y0 - 8)/8)))
            s.append(P(d, stroke=COPPER, sw=1.8))
    for r, py in zip(radii, ys):   # each plate: a gold disc seen a little from below
        s.append(P(f"M{f(x - r)} {f(py)} V{f(py + 7)} A{f(r)} {f(r*.18)} 0 0 0 {f(x + r)} {f(py + 7)} V{f(py)}Z",
                   fill=GOLD_DARK, sw=2)
                 + E("ellipse", cx=f(x), cy=f(py), rx=f(r), ry=f(r*.18), fill=GOLD, stroke=INK, stroke_width=2)
                 + P(f"M{f(x - r*.7)} {f(py - r*.08)} A{f(r*.7)} {f(r*.1)} 0 0 1 {f(x + r*.2)} {f(py - r*.15)}",
                     stroke=GOLD_LIT, sw=2))
    cy = ys[-1] + 10   # the mixing chamber, and the chip under it
    out = (E("rect", x=f(x - 12), y=f(cy), width=24, height=26, rx=3, fill=GOLD, stroke=INK, stroke_width=2)
           + E("rect", x=f(x - 9), y=f(cy + 28), width=18, height=6, fill="#3A404A", stroke=INK, stroke_width=1.6))
    if glow:
        out = E("ellipse", cx=f(x), cy=f(cy + 24), rx=34, ry=20, fill="#BFE6FF", opacity=".45") + out
    return "".join(s) + out


def qubit(x: float = 310, y: float = 200, r: float = 30, theta: float = 45, phi: float = 30,
          color: str = "#4F7FD9") -> Markup:
    """A qubit drawn as a sphere with its state as an arrow: `theta` degrees down from the top (0 is one pole,
    180 the other), `phi` degrees round the equator."""
    ex, ey = r*sn(theta)*cs(phi), -r*cs(theta) + .3*r*sn(theta)*sn(phi)
    tx, ty = x + ex, y + ey
    ang = math.atan2(ey, ex)
    hl = min(9, .3*r)   # the arrowhead, in scale with the sphere
    head = [(tx, ty), (tx - hl*math.cos(ang - .45), ty - hl*math.sin(ang - .45)),
            (tx - hl*math.cos(ang + .45), ty - hl*math.sin(ang + .45))]
    return (E("circle", cx=f(x), cy=f(y), r=f(r), fill="#F4F7FB", stroke=INK, stroke_width=2)
            + P(f"M{f(x - r)} {f(y)} A{f(r)} {f(.3*r)} 0 0 1 {f(x + r)} {f(y)}", stroke="#9AA3AE", sw=1.2,
                stroke_dasharray="3 3")
            + P(f"M{f(x - r)} {f(y)} A{f(r)} {f(.3*r)} 0 0 0 {f(x + r)} {f(y)}", stroke="#6F7782", sw=1.4)
            + P(f"M{f(x)} {f(y - r)} V{f(y + r)}", stroke="#9AA3AE", sw=1.2)
            + (P(f"M{f(x)} {f(y)} L{f(tx)} {f(ty)}", stroke=color, sw=3) if math.hypot(ex, ey) > hl else "")
            + P(poly(head), fill=color, stroke=color, sw=1.4)
            + E("circle", cx=f(x), cy=f(y), r=2.4, fill=INK))


HASHES = ("#E0453A", "#F2B544", "#5BE37D", "#5AA8F0", "#B57AE0", "#F28FB0", "#5ECFC4")


def chain(x: float = 310, y: float = 200, blocks: int = 4, w: float = 64, broken: int = 0) -> Markup:
    """A blockchain: `blocks` blocks in a row centred on x, each carrying the hash of the block before it (a
    coloured tab matching its neighbour's) and joined by a chain link; `broken: n` snaps the link after block n."""
    for k, v in (("blocks", blocks), ("broken", broken)):
        if not isinstance(v, int) or isinstance(v, bool):
            raise ValueError(f"chain: {k} must be a whole number, not {v!r}")
    if not 1 <= blocks <= 7:
        raise ValueError(f"chain: blocks must be from 1 to 7, not {blocks}")
    if blocks == 1 and broken:
        raise ValueError(f"chain: a single block has no link to break; broken must be 0, not {broken}")
    if not 0 <= broken < blocks:
        raise ValueError(f"chain: broken must name a link between two blocks, from 1 to {blocks - 1}, or 0 for none,"
                         f" not {broken}")
    gap, h = w*.55, w*.8
    x0 = x - (blocks*w + (blocks - 1)*gap)/2
    s = []
    for i in range(blocks - 1):   # the links first, so the blocks sit over their ends
        a, b = x0 + i*(w + gap) + w, x0 + (i + 1)*(w + gap)
        if broken == i + 1:
            s.append(P(f"M{f(a - 4)} {f(y)} h{f(gap*.32)} m{f(-gap*.1)} -6 l5 6 l-5 6", stroke="#8A929C", sw=3.4)
                     + P(f"M{f(b + 4)} {f(y + 3)} h{f(-gap*.32)} m{f(gap*.1)} -6 l-5 6 l5 6", stroke="#8A929C",
                         sw=3.4)
                     + P(f"M{f((a + b)/2 - 3)} {f(y - 14)} l3 6 l3 -6 M{f((a + b)/2)} {f(y + 9)} v7", sw=1.6))
        else:
            s.append(E("ellipse", cx=f((a + b)/2 - gap*.18), cy=f(y), rx=f(gap*.36), ry=7, fill="none",
                       stroke="#8A929C", stroke_width=3.4)
                     + E("ellipse", cx=f((a + b)/2 + gap*.18), cy=f(y), rx=f(gap*.36), ry=7, fill="none",
                         stroke="#6F7782", stroke_width=3.4))
    for i in range(blocks):
        bx = x0 + i*(w + gap)
        s.append(E("rect", x=f(bx), y=f(y - h/2), width=f(w), height=f(h), rx=5, fill="#F4F1EC", stroke=INK,
                   stroke_width=2.2)
                 + P(f"M{f(bx + 8)} {f(y - h/2 + 10)} h{f(w*.35)}", stroke=INK, sw=2.4)   # its header
                 + "".join(P(f"M{f(bx + 8)} {f(y - h/2 + 20 + 7*k)} h{f(w*(.75 - .12*(k % 2)))}", stroke="#9AA3AE",
                             sw=1.6) for k in range(int((h - 30)/7))))
        own = E("rect", x=f(bx + w - 12), y=f(y + h/2 - 14), width=9, height=9, rx=1.5,
                fill=HASHES[i % len(HASHES)], stroke=INK, stroke_width=1.4)
        prev = E("rect", x=f(bx + 3), y=f(y + h/2 - 14), width=9, height=9, rx=1.5,
                 fill=HASHES[(i - 1) % len(HASHES)], stroke=INK, stroke_width=1.4) if i else ""
        s.append(own + prev)
    return "".join(s)


def padlock(x: float = 310, y: float = 300, s: float = 1, broken: bool = False, color: str = GOLD) -> Markup:
    """A padlock standing with its base at (x, y); `broken` snaps the shackle and springs one side free."""
    body = (E("rect", x=-22, y=-34, width=44, height=34, rx=5, fill=color, stroke=INK, stroke_width=2.4)
            + E("circle", cx=0, cy=-20, r=4.5, fill=INK) + P("M0 -18 V-9", stroke=INK, sw=4)
            + P("M-17 -29 h12", stroke="#FBF0C8", sw=2.4))
    if broken:
        shackle = (P("M-14 -34 V-50 A14 14 0 0 1 -4 -63", stroke="#9AA3AE", sw=6)
                   + P("M8 -68 A14 14 0 0 1 22 -54 V-44", stroke="#9AA3AE", sw=6)
                   + P("M-2 -72 l3 6 l-4 3 l3 6 M18 -40 l6 4 M20 -34 l8 -1", sw=1.6))
        body = markup(t'<g transform="rotate(8 0 0)">{body}</g>')
    else:
        shackle = P("M-14 -34 V-48 A14 14 0 0 1 14 -48 V-34", stroke="#9AA3AE", sw=6)
    return markup(t'<g transform="translate({f(x)} {f(y)}) scale({f(s)})">{shackle}{body}</g>')


def keyboard(x: float = 310, y: float = 318, s: float = 2) -> Markup:
    """A keyboard lying on a desk with its back edge at `y`: the keyboard figures hold, so a cephalopod's free arm
    can type on one it isn't holding."""
    return markup(t'<g transform="translate({f(x)} {f(y)}) scale({f(s)})">{_held_keyboard(-17, 6, 1, INK, None)}</g>')


TRENDS = ("up", "down")


def screen(x: float = 310, y: float = 318, s: float = 1, show: str = "code", trend: str | None = None) -> Markup:
    """A monitor standing on a surface at (x, y), showing `code`, a `chart` (`trend: up` or `down`), an `alert`,
    a `blueprint` or `dials`. Not the figure key `screen:`, which puts an AI on a held phone."""
    if not isinstance(show, str) or show not in SHOWS:
        raise ValueError(f"screen: show must be one of {', '.join(SHOWS)}, not {show!r}")
    if trend is not None and show != "chart":
        raise ValueError(f"screen: trend goes with show: chart, not show: {show}")
    trend = "up" if trend is None else trend
    if not isinstance(trend, str) or trend not in TRENDS:
        raise ValueError(f"screen: trend must be up or down, not {trend!r}")
    x0, y0, w, h = MONITOR_SCREEN
    inner = _SHOWS[show](x0, y0, w, h, trend)
    return (markup(t'<g transform="translate({f(x)} {f(y)}) scale({f(s)})">{_device("monitor", INK)}'
                   t'{inner}</g>'))


def _code(x0: float, y0: float, w: int, h: int, trend: str) -> Markup:
    colours = ("#8AB4F8", "#F2B544", "#7FD1B9", "#E06C75", "#C9D1D9")
    rows = ((0, .5), (1, .35), (1, .6), (2, .45), (2, .3), (1, .55), (0, .25), (0, .6), (1, .4), (1, .5))
    out = E("rect", x=x0, y=y0, width=w, height=h, rx=2, fill="#1E2430")
    for i, (ind, ln) in enumerate(rows):
        yy, xx = y0 + 10 + 9*i, x0 + 8 + 10*ind
        out += P(f"M{f(xx)} {f(yy)} h{f(w*ln*.45)}", stroke=colours[i % 5], sw=3)
        out += P(f"M{f(xx + w*ln*.45 + 5)} {f(yy)} h{f(w*ln*.4)}", stroke=colours[(i + 2) % 5], sw=3)
    return out


def _chart(x0: float, y0: float, w: int, h: int, trend: str) -> Markup:
    up = trend == "up"
    colour = "#2E9E5B" if up else "#D6453A"
    ys = (.75, .7, .78, .6, .64, .48, .52, .34, .38, .2) if up else (.2, .28, .22, .4, .36, .52, .46, .66, .62, .8)
    pts = [(x0 + 12 + (w - 24)*i/(len(ys) - 1), y0 + h*v) for i, v in enumerate(ys)]
    ex, ey = pts[-1]
    sign = -1 if up else 1
    return (P(f"M{x0 + 10} {y0 + 8} V{y0 + h - 8} H{x0 + w - 6}", stroke="#6F7782", sw=1.6)
            + "".join(P(f"M{x0 + 10} {f(y0 + h*k)} H{x0 + w - 6}", stroke="#D5DCE3", sw=1) for k in (.3, .55))
            + P("M" + " L".join(f"{f(px)} {f(py)}" for px, py in pts), stroke=colour, sw=3)
            + P(f"M{f(ex - 8)} {f(ey - sign*2)} L{f(ex + 2)} {f(ey + sign*6)} L{f(ex - 2)} {f(ey - sign*6)}Z",
                fill=colour, stroke=colour, sw=1.4))


def _alert(x0: float, y0: float, w: int, h: int, trend: str) -> Markup:
    cx, cy = x0 + w/2, y0 + h/2 - 4
    return (E("rect", x=x0, y=y0, width=w, height=h, rx=2, fill="#F7D9D5")
            + E("rect", x=x0, y=y0, width=w, height=14, fill="#D6453A")
            + P(f"M{f(cx)} {f(cy - 26)} L{f(cx + 30)} {f(cy + 24)} L{f(cx - 30)} {f(cy + 24)}Z", fill="#F2B544",
                stroke=INK, sw=2.4)
            + P(f"M{f(cx)} {f(cy - 10)} V{f(cy + 8)}", sw=4.4) + E("circle", cx=f(cx), cy=f(cy + 16), r=2.6, fill=INK)
            + P(f"M{f(x0 + 30)} {f(y0 + h - 10)} h{f(w - 60)}", stroke="#D6453A", sw=3))


def _blueprint(x0: float, y0: float, w: int, h: int, trend: str) -> Markup:
    grid = "".join(P(f"M{f(x0 + gx)} {y0} V{y0 + h}", stroke="#3B6CB0", sw=.8) for gx in range(10, w, 10))
    grid += "".join(P(f"M{x0} {f(y0 + gy)} H{x0 + w}", stroke="#3B6CB0", sw=.8) for gy in range(10, h, 10))
    cx, cy = x0 + w*.42, y0 + h*.5
    line: dict[str, Any] = dict(stroke="#EAF4FB", sw=1.8)
    return (E("rect", x=x0, y=y0, width=w, height=h, rx=2, fill="#1F4E8C") + grid
            + E("circle", cx=f(cx), cy=f(cy), r=22, fill="none", stroke="#EAF4FB", stroke_width=1.8)
            + E("circle", cx=f(cx), cy=f(cy), r=8, fill="none", stroke="#EAF4FB", stroke_width=1.8)
            + P(f"M{f(cx + 22)} {f(cy - 12)} h30 v24 h-30", **line)
            + P(f"M{f(cx - 22)} {f(cy + 32)} h44 M{f(cx - 22)} {f(cy + 28)} v8 M{f(cx + 22)} {f(cy + 28)} v8",
                stroke="#EAF4FB", sw=1.2)
            + P(f"M{f(cx + 60)} {f(cy - 12)} v24 M{f(cx + 56)} {f(cy - 12)} h8 M{f(cx + 56)} {f(cy + 12)} h8",
                stroke="#EAF4FB", sw=1.2))


def _dials(x0: float, y0: float, w: int, h: int, trend: str) -> Markup:
    out = E("rect", x=x0, y=y0, width=w, height=h, rx=2, fill="#22303C")
    for i, needle in enumerate((-50, 20, 65)):
        cx, cy = x0 + 26 + 44*i, y0 + 40
        out += (E("circle", cx=f(cx), cy=f(cy), r=18, fill="#EAF4FB", stroke="#6F7782", stroke_width=1.6)
                + P(f"M{f(cx - 14)} {f(cy + 4)} A14 14 0 0 1 {f(cx + 14)} {f(cy + 4)}", stroke="#2E9E5B", sw=3)
                + P(f"M{f(cx)} {f(cy)} L{f(cx + 14*sn(needle))} {f(cy - 14*cs(needle))}", stroke="#D6453A", sw=2)
                + E("circle", cx=f(cx), cy=f(cy), r=2.2, fill=INK))
    bars = (.6, .35, .8, .5, .7, .45, .9)
    for i, b in enumerate(bars):
        bx = x0 + 12 + 17*i
        out += E("rect", x=f(bx), y=f(y0 + h - 8 - 28*b), width=10, height=f(28*b),
                 fill=("#5BE37D", "#F2B544")[b > .75])
    return out


_SHOWS: frozendict[str, Callable[[float, float, int, int, str], Markup]] = frozendict(code=_code, chart=_chart, alert=_alert, blueprint=_blueprint, dials=_dials)
SHOWS = tuple(_SHOWS)   # what a screen can show, in the order the docs give


PROPS: frozendict[str, Callable[..., Markup]] = frozendict(shape=shape, table=table, focus=focus, floor_glow=floor_glow, strut=strut, gloom=gloom,
                   motion=motion, text=text, sfx=sfx, desk=desk, chair=chair, page=page, duvet=duvet, phone=phone,
                   suitcase=suitcase, sign=sign, quantum=quantum, qubit=qubit, chain=chain, padlock=padlock,
                   keyboard=keyboard, screen=screen, molten=molten, watch=watch, framed=framed, painting=painting, car=car,
                   bicycle=bicycle, wave=wave, surfboard=surfboard, surfers=surfers, **MARKET_PROPS, **KITCHEN_PROPS, **SPECTRE_PROPS, **LOTTERY_PROPS,
                   **LAUNCH_PROPS, **PIANO_PROPS, **VECTOR_PROPS, **HOME_PROPS, **HOVERCRAFT_PROPS, **WEATHER_PROPS, **LIGHTING_PROPS, **CITY_PROPS,
                   **PARK_PROPS)
