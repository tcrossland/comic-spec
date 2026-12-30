"""Light over a scene. `lighting`: a glow from below, a spot, coloured beams in haze or a wash from one side, each with
the darkness round it. It mixes itself with what is drawn under it: darkness and tint are multiplied, so ink stays
black, and beams screened, as haze glows. In a panel's `over`, or a page layer above the figures, it falls on them; in
`under` it stays behind them. Scene space is ~620 x 460, ground at y=425."""
import math
import re
lazy from collections.abc import Callable, Mapping, Sequence
from typing import Literal, get_args

from .collage import _hex, _number
from .geometry import INK, Markup, E, P, Point, f
from .shape import _gradient, _said
from .shore import choice, flag

Kind = Literal["below", "spot", "beams", "wash"]
Side = Literal["left", "right", "top", "bottom"]
KINDS: tuple[str, ...] = get_args(Kind)
SIDES: tuple[str, ...] = get_args(Side)
# the keys only some kinds take, and what each kind reads for one left out; `to` left out is the floor under the lamp
OWN: frozendict[str, frozendict[str, object]] = frozendict(
    below=frozendict(x=310, y=440, reach=380, color="#FFD98A", strength=.5, dark=.8),
    spot=frozendict(x=310, y=-60, to=None, w=260, color="#FFD98A", strength=.5, dark=.6, dots=False),
    beams=frozendict(x=310, y=-60, spread=70, reach=640, colours=("#E0453A", "#F6EBC8", "#3C6FD8"), strength=.7, dark=.4),
    wash=frozendict(x=310, y=230, side="left", reach=620, color="#FFD98A", strength=.5, dark=.6))
NIGHT = "#17142E"      # the unlit scene's tint: near ink, so lines stay the darkest thing in it
GROUND = 425
LEFT, TOP, RIGHT, BOTTOM = -2200, -1300, 2820, 1760   # what a page-wide panel can see at zoom .25 with its camera near (310, 230)
WHOLE = f"M{LEFT} {TOP}H{RIGHT}V{BOTTOM}H{LEFT}Z"
FAR = 5000             # how far from the scene's origin a light may stand or aim, and how far it may reach
MOST = 12              # beams in one fan
FLAT = .24             # a pool's depth on the floor, as a share of its width
RIM = 1.16             # the half-lit rim round a spot, as a share of its width
LENS = 9               # half the width of a lamp's mouth
BEAM = 7               # half a beam's angle, in degrees
MIXED = re.compile(r'(<g style="mix-blend-mode:\w+">)(.*?)(</g>)', re.S)   # a group `_mixed` writes: it holds no other
LIGHT_DOTS, DARK_DOTS = (5, .95), (4, 1.35)   # a tile's side and its dot's radius, as `scenes.PATTERNS` draws its tones


def _sheet(fill: str, d: str = WHOLE, opacity: float = 1) -> Markup:
    """A fill over the whole scene, or inside `d`."""
    return P(d, fill=fill, stroke="none", fill_rule="evenodd", opacity=f"{opacity:.3g}")


def _graded(at: Mapping[str, Sequence[float]], stops: Sequence[tuple[float, str, float]], d: str = WHOLE) -> Markup:
    """A see-through gradient over the whole scene, or inside `d`: each stop's place, colour and opacity. A light and
    its darkness share one, since two laid over each other round to stripes."""
    grade, url = _gradient({**at, "stops": [list(s) for s in stops]})
    return grade + _sheet(url, d)


def _dotted(tone: tuple[float, float], d: str) -> Markup:
    """`d` filled with a screentone's dots alone, no paper behind them, so what is under it shows between them."""
    side, r = tone
    rest = E("pattern", E("circle", cx=f"{side/2:g}", cy=f"{side/2:g}", r=f"{r:g}", fill=INK), width=f"{side:g}",
             height=f"{side:g}", patternUnits="userSpaceOnUse").removeprefix("<pattern")
    said = _said("pattern", rest)
    return f'<pattern id="{said}"{rest}' + _sheet(f"url(#{said})", d)


def _mixed(mode: str, svg: Markup) -> Markup:
    return E("g", svg, style=f"mix-blend-mode:{mode}")


def within(svg: Markup, drawn: Callable[[Markup], Markup]) -> Markup:
    """A light's art with `drawn` done to what each of its groups holds: a filter round a group would stop it mixing
    with the scene."""
    return MIXED.sub(lambda m: m[1] + drawn(m[2]) + m[3], svg)


def _cone(lamp: Point, to: Point, w: float) -> str:
    """A spot's outline: from the lamp's mouth to the two ends of its pool, and round the pool's near side."""
    (x, y), (tx, ty) = lamp, to
    return (f"M{f(x - LENS)} {f(y)}L{f(tx - w/2)} {f(ty)}A{f(w/2)} {f(w*FLAT/2)} 0 0 0 {f(tx + w/2)} {f(ty)}"
            f"L{f(x + LENS)} {f(y)}Z")


def _pool(to: Point, w: float) -> str:
    (tx, ty), r = to, w/2
    return f"M{f(tx - r)} {f(ty)}a{f(r)} {f(r*FLAT)} 0 1 0 {f(w)} 0a{f(r)} {f(r*FLAT)} 0 1 0 {f(-w)} 0Z"


def _below(at: Point, reach: float, color: str, strength: float, shade: str, dark: float) -> Markup:
    return _mixed("multiply", _graded({"radial": [*at, reach]}, [
        (0, color, strength), (.3, color, strength*.7), (.75, shade, dark*.8), (1, shade, dark)]))


def _round(rim: str, lit: str, shade: str, dark: float, dots: bool) -> Markup:
    """The darkness round a spot, and its half-lit rim: flat, or in a screentone's dots, the dark tone with a rim of
    the light one for a `dark` from .5, and under that the light tone alone."""
    if not dots:
        return _sheet(shade, WHOLE + rim, dark) + _sheet(shade, rim + lit, dark/2)
    if dark >= .5:
        return _dotted(DARK_DOTS, WHOLE + rim) + _dotted(LIGHT_DOTS, rim + lit)
    return _dotted(LIGHT_DOTS, WHOLE + rim) if dark > 0 else ""


def _spot(lamp: Point, to: Point, w: float, color: str, strength: float, shade: str, dark: float, dots: bool) -> Markup:
    lit = _cone(lamp, to, w)
    return _mixed("multiply", _round(_cone(lamp, to, w*RIM), lit, shade, dark, dots)
                  + _graded({"linear": [*lamp, *to]}, [(0, color, strength), (1, color, strength*.25)], lit)
                  + _sheet(color, _pool(to, w), strength*.45))


def _beams(lamp: Point, spread: float, reach: float, colours: Sequence[str], strength: float, shade: str, dark: float) -> Markup:
    n = len(colours)

    def end(a: float) -> Point:
        return lamp[0] + reach*math.sin(math.radians(a)), lamp[1] + reach*math.cos(math.radians(a))

    def beam(a: float, c: str) -> Markup:
        (x0, y0), (x1, y1) = end(a - BEAM), end(a + BEAM)
        return _graded({"linear": [*lamp, *end(a)]}, [(0, c, strength), (.6, c, strength*.6), (1, c, 0)],
                       f"M{f(lamp[0])} {f(lamp[1])}L{f(x0)} {f(y0)}L{f(x1)} {f(y1)}Z")
    turns = [spread*(i/(n - 1) - .5) if n > 1 else 0.0 for i in range(n)]
    return (_mixed("multiply", _sheet(shade, opacity=dark))
            + _mixed("screen", "".join(beam(a, c) for a, c in zip(turns, colours))))


def _wash(mid: Point, side: str, reach: float, color: str, strength: float, shade: str, dark: float) -> Markup:
    (x, y), h = mid, reach/2
    dx, dy = {"left": (-h, 0), "right": (h, 0), "top": (0, -h), "bottom": (0, h)}[side]
    return _mixed("multiply", _graded({"linear": [x + dx, y + dy, x - dx, y - dy]}, [
        (0, color, strength), (.4, color, strength*.7), (1, shade, dark)]))


def _aim(to: object, lamp: Point) -> Point:
    """Where a spot falls: `to`, or the floor under the lamp."""
    if to is None:
        if lamp[1] == GROUND:
            raise ValueError(f"lighting: a spot whose lamp is on the floor, at y {GROUND}, needs a to: [x, y] to fall on")
        to = (lamp[0], GROUND)
    if not isinstance(to, (list, tuple)) or len(to) != 2:
        raise ValueError(f"lighting: to must be [x, y], where the spot falls, not {to!r}")
    x, y = (_number("lighting", "to", v, -FAR, FAR) for v in to)
    if (x, y) == lamp:
        raise ValueError(f"lighting: to must be away from the lamp at x, y, not on it at [{x:g}, {y:g}]")
    return x, y


def _colours(given: object) -> list[str]:
    if not isinstance(given, (list, tuple)) or not 1 <= len(given) <= MOST:
        raise ValueError(f"lighting: colours must be a list of 1 to {MOST} hex colours, a beam each, not {given!r}")
    return [_hex("lighting", "colours", c) for c in given]


def lighting(kind: Kind | None = "below", x: float | None = None, y: float | None = None, to: list[float] | None = None,
             w: float | None = None, side: Side | None = None, spread: float | None = None, reach: float | None = None,
             color: str | None = None, colours: list[str] | None = None, strength: float | None = None,
             dark: float | None = None, shade: str | None = None, dots: bool | None = None) -> Markup:
    """A light and the darkness round it, over a panel as wide as the page down to zoom .25. `below` glows up from (x, y), dark from
    `reach` away. `spot` falls from a lamp at (x, y) to a pool `w` wide at `to`; `dots` draws its darkness in a
    screentone's dots. `beams` fans one beam for each of `colours` down from (x, y), over `spread` degrees, fading out
    at `reach`. `wash` crosses the scene from `side`, `reach` from its light edge to its dark one, about (x, y).
    `color` is the light's and `strength` how much of it falls; `shade` is the dark's, `NIGHT` unless given, and `dark`
    how deep. A key left out takes its kind's value in `OWN`, and one its kind doesn't take is refused."""
    kind = "below" if kind is None else kind
    choice("lighting", "kind", kind, KINDS)
    own = OWN[kind]
    given = {k: v for k, v in dict(x=x, y=y, to=to, w=w, side=side, spread=spread, reach=reach, color=color, colours=colours,
                                   strength=strength, dark=dark, dots=dots).items() if v is not None}
    if stray := [k for k in given if k not in own]:
        raise ValueError(f"lighting: kind {kind} takes no {', '.join(stray)}: use {', '.join(own)}, shade")
    v = {**own, **given}

    def num(key: str, lo: float, hi: float) -> float:
        return _number("lighting", key, v[key], lo, hi)
    at, strength, dark = (num("x", -FAR, FAR), num("y", -FAR, FAR)), num("strength", 0, 1), num("dark", 0, 1)
    shade = _hex("lighting", "shade", NIGHT if shade is None else shade)
    if kind == "beams":
        return _beams(at, num("spread", 0, 180), num("reach", 10, FAR), _colours(v["colours"]), strength, shade, dark)
    lamp = _hex("lighting", "color", v["color"])
    if kind == "spot":
        return _spot(at, _aim(v["to"], at), num("w", 10, 2000), lamp, strength, shade, dark, flag("lighting", "dots", v["dots"]))
    if kind == "below":
        return _below(at, num("reach", 10, FAR), lamp, strength, shade, dark)
    return _wash(at, choice("lighting", "side", v["side"], SIDES), num("reach", 10, FAR), lamp, strength, shade, dark)


LIGHTING_PROPS: frozendict[str, Callable[..., Markup]] = frozendict(lighting=lighting)
