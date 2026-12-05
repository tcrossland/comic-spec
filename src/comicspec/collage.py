"""A pop-art street collage: the `collage` background (torn blocks of flat colour, paint drips and rows of scrawled
letters that spell nothing) and the `framed` prop, a print of one hung on a wall. Everything is generated from a
seed, never copied from a work. Scene space is ~620 x 460, ground at y=425."""
import math
import random
lazy from collections.abc import Sequence

from .geometry import HEX, INK, Markup, E, P, f, markup, poly

LEFT, TOP, RIGHT, BOTTOM = -400, -200, 1020, 700   # wide enough for very wide panels
PALETTE = ("#E24A32", "#3C9AD6", "#F4D84A", "#E0A23A", "#8A8682", "#F2EBDD", "#C23B6A")
Box = tuple[float, float, float, float]   # x0, y0, x1, y1


def _hex(name: str, key: str, v: object) -> str:
    if not isinstance(v, str) or not HEX.fullmatch(v):
        raise ValueError(f"{name}: {key} must be a hex colour such as #E9DFC9, not {v!r}")
    return v


def _palette(name: str, palette: object) -> tuple[str, ...]:
    if palette is None:
        return PALETTE
    if not isinstance(palette, list) or not palette or not all(isinstance(c, str) and HEX.fullmatch(c) for c in palette):
        raise ValueError(f"{name}: palette must be a list of hex colours such as #E24A32, or left out, not {palette!r}")
    return tuple(palette)


def _seed(name: str, seed: object) -> int:
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError(f"{name}: seed must be a whole number, not {seed!r}")
    return seed


def _inside(box: Box, x: float, y: float, pad: float = 0) -> tuple[float, float]:
    """(x, y) moved into the box, `pad` in from its edges: the half-width of a line or the radius of a dot."""
    x0, y0, x1, y1 = box
    return min(max(x, x0 + pad), x1 - pad), min(max(y, y0 + pad), y1 - pad)


def _torn(box: Box, rng: random.Random, x: float, y: float, w: float, h: float) -> list[tuple[float, float]]:
    """A block's outline: a rectangle whose edges are torn, a few points along each pulled in or out."""
    def edge(ax: float, ay: float, bx: float, by: float, n: int) -> list[tuple[float, float]]:
        nx, ny = (by - ay), -(bx - ax)
        norm = math.hypot(nx, ny) or 1
        return [_inside(box, ax + (bx - ax)*i/n + nx/norm*rng.uniform(-4, 4), ay + (by - ay)*i/n + ny/norm*rng.uniform(-4, 4))
                for i in range(n)]
    corners = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    return [pt for (a, b) in zip(corners, corners[1:] + corners[:1]) for pt in edge(*a, *b, 4)]


# the strokes a scrawled glyph is built from, in a unit box (0..1 across, 0..1 down)
STROKES = ((.1, 0, .1, 1), (.9, 0, .9, 1), (.1, 0, .9, 0), (.1, 1, .9, 1), (.1, .5, .9, .5), (.1, 1, .5, 0),
           (.5, 0, .9, 1), (.1, 0, .9, 1), (.9, 0, .1, 1), (.5, 0, .5, 1))


def _glyph(box: Box, rng: random.Random, x: float, y: float, h: float, ink: str, s: float) -> Markup:
    """A letter that isn't one: two to four strokes picked from STROKES, wobbled, in a box h tall."""
    w = h*rng.uniform(.5, .8)
    out = []
    for sx1, sy1, sx2, sy2 in rng.sample(STROKES, rng.randint(2, 4)):
        a = _inside(box, x + w*sx1 + rng.uniform(-1.5, 1.5)*s, y + h*sy1 + rng.uniform(-1.5, 1.5)*s, 1.3*s)
        b = _inside(box, x + w*sx2 + rng.uniform(-1.5, 1.5)*s, y + h*sy2 + rng.uniform(-1.5, 1.5)*s, 1.3*s)
        out.append(f"M{f(a[0])} {f(a[1])} L{f(b[0])} {f(b[1])}")
    return P(" ".join(out), stroke=ink, sw=round(2.6*s, 2))


def _drip(box: Box, rng: random.Random, x: float, y: float, colour: str, s: float) -> Markup:
    """A run of paint from (x, y) straight down, ending in a round drop; it stops at the box's bottom."""
    w, length = rng.uniform(3, 8)*s, rng.uniform(20, 90)*s
    x, y = _inside(box, x, y, .75*w)   # the drop is .75 w across either way, the run's round cap w/2
    end = min(y + length, box[3] - .75*w)
    if end <= y:
        return ""
    return (P(f"M{f(x)} {f(y)} V{f(end)}", stroke=colour, sw=round(w, 2))
            + E("circle", cx=f(x), cy=f(end), r=f(w*.75), fill=colour))


def _collage(box: Box, rng: random.Random, palette: Sequence[str], base: str, letters: bool, s: float = 1) -> Markup:
    """A collage filling `box`, built at scale `s`: a base coat, torn blocks of flat colour, drips running off
    some of them and, with `letters`, rows of scrawled glyphs. Nothing leaves the box, so it needs no clip."""
    x0, y0, x1, y1 = box
    out = [E("rect", x=f(x0), y=f(y0), width=f(x1 - x0), height=f(y1 - y0), fill=base)]
    n = max(4, round((x1 - x0)*(y1 - y0)/(70*70*s*s)))
    for _ in range(n):
        w, h = rng.uniform(40, 140)*s, rng.uniform(30, 120)*s
        x, y = rng.uniform(x0 - w/3, x1 - w*2/3), rng.uniform(y0 - h/3, y1 - h*2/3)
        colour = rng.choice(palette)
        out.append(P(poly(_torn(box, rng, x, y, w, h)), fill=colour, stroke="none", sw=0,
                     opacity=f"{rng.uniform(.7, 1):.2f}"))
        if rng.random() < .55:
            out.append(_drip(box, rng, rng.uniform(max(x, x0), min(x + w, x1)), min(max(y + h, y0), y1), colour, s))
    for _ in range(max(1, n//3)):   # splatter: a cluster of small dots of one colour
        cx, cy, colour = rng.uniform(x0, x1), rng.uniform(y0, y1), rng.choice(palette)
        for _ in range(rng.randint(5, 12)):
            r = rng.uniform(1, 4)*s
            px, py = _inside(box, cx + rng.gauss(0, 14*s), cy + rng.gauss(0, 14*s), r)
            out.append(E("circle", cx=f(px), cy=f(py), r=f(r), fill=colour))
    if letters:
        for _ in range(max(1, round((y1 - y0)/(70*s)))):
            y, x = rng.uniform(y0, y1 - 40*s), rng.uniform(x0, max(x0, x1 - 200*s))
            h = rng.uniform(18, 34)*s
            for _ in range(rng.randint(4, 9)):
                if x + h > x1:
                    break
                out.append(_glyph(box, rng, x, y, h, INK, s))
                x += h*rng.uniform(.7, 1.0)
    return markup(t'<g>{"".join(out)}</g>')


def collage(seed: int = 1, palette: list[str] | None = None, base: str = "#E9DFC9", letters: bool = True) -> Markup:
    """A pop-art street collage over the whole scene: torn blocks of flat colour from `palette`, paint drips and,
    with `letters`, rows of scrawled glyphs that spell nothing, laid out by `seed`."""
    rng = random.Random(_seed("collage", seed))
    if not isinstance(letters, bool):
        raise ValueError(f"collage: letters must be true or false, not {letters!r}")
    return _collage((LEFT, TOP, RIGHT, BOTTOM), rng, _palette("collage", palette), _hex("collage", "base", base), letters)
