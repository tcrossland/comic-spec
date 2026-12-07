"""Seven-segment characters, as a digital watch's or a queue board's display draws them: the bars of one character,
and a string of them laid out with the unlit bars faint behind the lit ones."""
from .geometry import Markup, P, poly
from .lettering import family

WATCH_FONT = family("encode", "bangers", "cursive")   # the lettering beside a digital display

# which of the seven bars each character lights: `a` the top bar, then clockwise `b` to `f`, and `g` the middle bar
SEGMENTS: frozendict[str, str] = frozendict({
    "0": "abcdef", "1": "bc", "2": "abdeg", "3": "abcdg", "4": "bcfg", "5": "acdfg", "6": "acdefg", "7": "abc",
    "8": "abcdefg", "9": "abcdfg", "-": "g", " ": "", "A": "abcefg", "b": "cdefg", "C": "adef", "d": "bcdeg",
    "E": "adefg", "F": "aefg", "H": "bcefg", "J": "bcde", "L": "def", "P": "abefg", "S": "acdfg", "U": "bcdef"})


def segments(cx: float, top: float, w: float = 14, h: float = 26, t: float = 3.6,
             slant: float = .14) -> dict[str, list[tuple[float, float]]]:
    """The seven bars of a character `w` wide and `h` tall, its box centred on cx from `top` down, leaning right by
    `slant` per unit of height: each bar a hexagon `t` thick with pointed ends, a little short of its neighbours."""
    g = .7*t/3.6
    x0, x1, ym = cx - w/2, cx + w/2, top + h/2
    def bar(a: tuple[float, float], b: tuple[float, float]) -> list[tuple[float, float]]:
        (ax, ay), (bx, by) = a, b
        if ay == by:   # across
            ax, bx = ax + g, bx - g
            pts = [(ax, ay), (ax + t/2, ay - t/2), (bx - t/2, by - t/2), (bx, by), (bx - t/2, by + t/2), (ax + t/2, ay + t/2)]
        else:          # down
            ay, by = ay + g, by - g
            pts = [(ax, ay), (ax + t/2, ay + t/2), (bx + t/2, by - t/2), (bx, by), (bx - t/2, by - t/2), (ax - t/2, ay + t/2)]
        return [(px + (ym - py)*slant, py) for px, py in pts]
    tl, tr, ml, mr, bl, br = (x0, top), (x1, top), (x0, ym), (x1, ym), (x0, top + h), (x1, top + h)
    return {"a": bar(tl, tr), "b": bar(tr, mr), "c": bar(mr, br), "d": bar(bl, br), "e": bar(ml, bl), "f": bar(tl, ml),
            "g": bar(ml, mr)}


def checked(text: str, where: str) -> str:
    """`text`, refused with an error naming `where` if it holds a character seven segments can't show."""
    bad = sorted({c for c in text if c not in SEGMENTS})
    if bad:
        raise ValueError(f"{where} can't show {''.join(bad)!r} in seven segments; use digits, spaces, -, "
                         f"or {' '.join(c for c in SEGMENTS if c.isalpha())}")
    return text


def width(text: str, w: float = 14, gap: float = 6) -> float:
    """How wide `text` is laid out by `digits`."""
    return (w + gap)*len(text) - gap


def digits(text: str, x: float, top: float, colour: str, where: str, w: float = 14, h: float = 26, t: float = 3.6,
           slant: float = .14, gap: float = 6, unlit: str = ".14") -> Markup:
    """`text` in seven-segment characters centred on x from `top` down, `gap` apart: lit bars in `colour`, the
    unlit ones at opacity `unlit`. A character seven segments can't show is an error naming `where`."""
    checked(text, where)
    x0 = x - width(text, w, gap)/2 + w/2
    return "".join(P(poly(pts), fill=colour, stroke="none", sw=0, opacity=unlit if k not in SEGMENTS[c] else "1")
                   for i, c in enumerate(text)
                   for k, pts in segments(x0 + i*(w + gap), top, w, h, t, slant).items())
