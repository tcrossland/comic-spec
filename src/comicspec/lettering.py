"""Lettering, following traditional comic-book grammar (see docs/lettering.md).

- Dialogue is upper-case; *word* marks emphasis: bold italic in a font that has one, and a size larger
  (EMPHASIS_LARGER) in Kalam, which has no italic and is already set bold.
- Balloons are ovals; tails aim at the speaker's mouth and stop ~55% of the way there.
- kinds: normal | small (sheepish: small text, roomy balloon) | burst (shouting) | dashed (whisper) | thought (a
  cloud, its tail a trail of shrinking circles) | chat (screen text).
- shapes: oval (default) | rounded (a rounded rectangle, which holds a long line in less room; normal, small and
  dashed only), its tail the oval's, leaving from the straight part of an edge.
- italic=True letters the whole balloon in italics (a thought, a whisper, a transmitted voice); *word* stays
  emphasised inside it.
- offpanel=(x, y): tail runs to the panel border and ends in a squink.
- letter() draws a group of balloons together so overlapping outlines merge cleanly.
- balloon() also returns its geometry for the lettering lint: `outline` (points round the balloon, its stroke
  excluded), the tail's `root` (the middle of its base) and `tip`, or None for both without a tail, and `offpanel` (the tail
  runs to the border: there is no target, which wins over `offpanel` when both are given).
- font: kalam (default) | comic, from LETTERING; each has its own average caps width for wrapping. A spec's
  default comes from its strip style (`spec.STYLE_FONTS`).
- A balloon's lines break by a count of characters; its outline follows the widest line's measured width
  (`measure`, from the advance widths in `widths.py`), never wider than the count gives (`_lines`).
"""
import math
import re
import html as _html
from dataclasses import dataclass
lazy from collections.abc import Callable, Iterable, Sequence
lazy from typing import Any

from .widths import ADVANCES, AVERAGE
from .geometry import INK, Markup, Params, Point, f, E, P, clearance, inside, poly, markup

@dataclass(frozen=True)
class Font:
    """A font a page may be lettered in: the name CSS calls it by, its Google Fonts fragment (what follows
    `family=`), the fragment to load instead when a page also sets its regular weight in italics, and whether
    every page loads it."""
    family: str
    css: str
    italic: str = ""
    always: bool = False


# every font the drawers name, in the order a page's Google Fonts URL lists them. The files for PNG renders are in
# fonts/; a font added here needs its files there too.
FONTS = frozendict({
    "fraunces": Font("Fraunces", "Fraunces:ital,opsz,wght@0,9..144,600;0,9..144,800;1,9..144,400;1,9..144,700",
                     always=True),                                # captions, titles, a serif in the art
    "kalam": Font("Kalam", "Kalam:wght@400;700", always=True),    # balloons, handwriting
    "bangers": Font("Bangers", "Bangers", always=True),           # sound effects, signs
    "comic": Font("Comic Neue", "Comic+Neue:ital,wght@0,700;1,700"),   # `font: comic`
    "atkinson": Font("Atkinson Hyperlegible Next", "Atkinson+Hyperlegible+Next:ital,wght@0,400;0,600;0,700;1,700",
                     italic="Atkinson+Hyperlegible+Next:ital,wght@0,400;0,600;0,700;1,400;1,700"),   # screen text
    "encode": Font("Encode Sans Expanded", "Encode+Sans+Expanded:wght@400;700"),   # a digital display's lettering
})
GOOGLE_FONTS = "https://fonts.googleapis.com/css2?"


def family(*names: str) -> str:
    """A `font-family` value: each name a key of FONTS, or a family the reader's system supplies (`Georgia`,
    `serif`), in order of preference; a family of several words is quoted."""
    stack = (FONTS[n].family if n in FONTS else n for n in names)
    return ", ".join(f"'{n}'" if " " in n else n for n in stack)


def fonts_url(used: Iterable[str] = (), italic: Iterable[str] = ()) -> str:
    """The Google Fonts URL for a page lettered in the fonts every page loads and those named in `used`; one named
    in `italic` is loaded with its regular italic as well."""
    italic = frozenset(italic)
    wanted = frozenset(used) | italic
    return GOOGLE_FONTS + "&".join(f"family={font.italic if name in italic and font.italic else font.css}"
                                   for name, font in FONTS.items() if font.always or name in wanted) + "&display=swap"


CW = 0.64  # wrap width per caps glyph, as a fraction of font size: tuned by eye; Kalam Bold averages about 0.53
# lettering fonts: name -> (family, avg caps width / font size). Comic Neue Bold's caps measure 0.99 of
# Kalam Bold's on dialogue text (advance widths from the fonts in fonts/).
LETTERING = frozendict({"kalam": (FONTS["kalam"].family, CW), "comic": (FONTS["comic"].family, 0.635)})
# chat balloons: screen text in sentence case. Atkinson Hyperlegible Next Regular measures 0.437 em per character on
# sentence-case dialogue; 0.48 leaves a margin.
CHAT = (FONTS["atkinson"].family, 0.48)
DISPLAY = family("bangers", "kalam", "cursive")   # sound effects and painted signs
SERIF = family("fraunces", "serif")
BALLOON_KINDS = ("normal", "small", "burst", "dashed", "thought", "chat")
BALLOON_SHAPES = ("oval", "rounded")
# the kinds that draw a shape of their own, and so take no `shape: rounded`, with the reason given in the error
OWN_SHAPE = frozendict({"burst": "a shout bursts", "thought": "a thought is a cloud",
                        "chat": "a chat balloon is already a rounded rectangle"})


def shape_refused(shape: object, kind: object) -> str | None:
    """Why a balloon can't take `shape` with `kind`, or None when it can. `None` for `shape` is an oval."""
    if shape is not None and (not isinstance(shape, str) or shape not in BALLOON_SHAPES):
        return f"shape must be one of {', '.join(BALLOON_SHAPES)}, not {shape!r}"
    if shape == "rounded" and isinstance(kind, str) and kind in OWN_SHAPE:
        return f"a {kind} balloon can't take shape: rounded; {OWN_SHAPE[kind]}"
    return None


def count(line: str, emph: float = 1.0) -> float:
    """A line's width in characters of its own lettering: each character of a closed `*run*` counts `emph`, and
    an asterisk counts nothing. A caption, a chat balloon and a balloon's line breaks go by this; `measure` is
    the width in px."""
    return sum(len(part[1:-1])*emph if len(part) > 2 and part[0] == part[-1] == "*" else len(part.replace("*", ""))
               for part in re.split(EMPHASISED, line))


def wrap(text: str, maxc: int, emph: float = 1.0) -> list[str]:
    """Text in lines at most maxc characters wide, broken greedily at spaces; a word wider than that keeps a line
    of its own. A newline in the text forces a break there, and each part between newlines wraps on its own. A
    character of *emphasis* is `emph` wide (`count`): 1 where the emphasis is no wider than the text round it
    or the line has room to spare, as a balloon's has."""
    lines: list[str] = []
    carried = False   # is emphasis open where the line being filled starts?
    for part in text.split("\n"):
        cur = ""
        for w in part.split():
            t = (cur + " " + w).strip()
            if _width(t, carried, emph) > maxc and cur:
                lines.append(cur)
                carried = emphasis_open("*" + cur if carried else cur)
                cur = w
            else: cur = t
        if cur:
            lines.append(cur)
            carried = emphasis_open("*" + cur if carried else cur)
    return _reopened(lines)


def _reopened(lines: Iterable[str]) -> list[str]:
    """`lines` with *emphasis* broken across a line end closed there and reopened on the next line."""
    out, open_ = [], False
    for l in lines:
        l = "*" + l if open_ else l
        open_ = emphasis_open(l)
        out.append(l + "*" if open_ else l)
    return out


def _width(line: str, carried: bool, emph: float) -> float:
    """`count` of a line still being filled: emphasis carried in from the line before is opened and emphasis
    left open is closed, as `wrap` will write them."""
    line = "*" + line if carried else line
    return count(line + "*" if emphasis_open(line) else line, emph)


EMPHASISED = r"(\*[^*]+\*)"   # a closed run of emphasis, as `wrap` leaves every one
EMPHASIS_OPENERS = "¡¿"       # an asterisk before these opens emphasis, as before a letter: `*¡NO!*`
EMPHASIS_CLOSERS = ".,;:!?…"   # and one after these closes it, as after a letter: `*BRISTOL.*`


def emphasis_open(line: str) -> bool:
    """Is *emphasis* still open at the end of `line`? An asterisk before a word (or `¡`, `¿`) opens it, and one
    after a word or the punctuation that ends one closes it; one between two other non-letters (the `*` of a
    `#@*%!` grawlix) is literal and changes nothing."""
    open_ = False
    for i, c in enumerate(line):
        if c != "*": continue
        b = line[i-1] if i > 0 else ""
        a = line[i+1] if i + 1 < len(line) else ""
        opens = bool(a) and (a.isalnum() or a in EMPHASIS_OPENERS) and not b.isalnum()
        closes = bool(b) and (b.isalnum() or b in EMPHASIS_CLOSERS) and not a.isalnum()
        if opens and not open_: open_ = True
        elif closes and open_: open_ = False
    return open_

# *emphasis* in a font with no italic of its own is lettered this many times the line's size. A balloon's lines
# are broken without counting the run wider, and its outline is never drawn wider than the count gives
# (`_lines`): a line is given CW of its size a character and the outline 1.2 times that, Kalam Bold's capitals
# average 0.534 (KALAM_CAPS), and at this scale they average 0.67, so a line that is all emphasis still sets
# inside the outline its plain count draws. A caption's box has no such room at its sides, so there the run is
# counted at this scale when the lines are broken
EMPHASIS_LARGER = 1.25
# each lettering font's average advance over the committed strips' dialogue in capitals, as a fraction of its
# size (`measure` over every balloon of specs/, 2026-12-13: 6,605 characters in Kalam, 183 in Comic Neue)
MEAN = frozendict({"kalam": 0.534, "comic": 0.532})
KALAM_CAPS = MEAN["kalam"]
NO_ITALIC = frozenset({"kalam"})   # the lettering fonts whose bold italic a renderer would have to fake


def emphasis_scale(font: str) -> float:
    """How many times its line's size `font` letters *emphasis*: EMPHASIS_LARGER for a font with no italic, which
    shows emphasis by size; 1 for one with a bold italic, which shows it by that."""
    return EMPHASIS_LARGER if font in NO_ITALIC else 1.0


# the face of `widths.ADVANCES` a lettering font sets (plain text, *emphasis*), and both in a balloon with
# `italic: true`. Kalam has one face: a renderer slants it, which doesn't change an advance
FACES = frozendict({"kalam": ("kalam", "kalam"), "comic": ("comic", "comic-italic")})
ITALIC_FACES = frozendict({"kalam": "kalam", "comic": "comic-italic"})


def measure(text: str, font: str = "kalam", size: float = 13, italic: bool = False) -> float:
    """The width in px of one line of `text` lettered in `font` at `size`, as a balloon letters it: the sum of
    its glyphs' advances (`widths.ADVANCES`, read from the files in `fonts/`; no kerning), a closed `*run*` in
    the face and at the scale its emphasis is drawn in (`emphasis_scale`), its two asterisks nothing, and a
    glyph the table lacks at the face's average. Any other asterisk is a glyph, as `tspans` draws it. The text
    is measured as given: a balloon's is already in capitals."""
    if font not in FACES:
        raise ValueError(f"unknown lettering font {font!r}: use one of {', '.join(FACES)}")
    plain, emphasised = (ITALIC_FACES[font],)*2 if italic else FACES[font]
    scale = emphasis_scale(font)
    def run(part: str, face: str) -> float:
        table, average = ADVANCES[face], AVERAGE[face]
        return sum(table.get(c, average) for c in part)
    em = sum(run(part[1:-1], emphasised)*scale if len(part) > 2 and part[0] == part[-1] == "*"
             else run(part, plain) for part in re.split(EMPHASISED, text))
    return em*size


AUTO_SHARE = (0.2, 0.7)   # `width: auto` sets a line no narrower than the first, no wider than the second, of its panel's width,
AUTO_FLOOR, AUTO_CEILING = 60, 220   # and between these in px, whatever the panel


def auto_range(panel_width: float) -> tuple[float, float]:
    """The narrowest and widest line `width: auto` may set in a panel `panel_width` px across."""
    lo = min(AUTO_CEILING, max(AUTO_FLOOR, AUTO_SHARE[0]*panel_width))
    return lo, max(lo, min(AUTO_CEILING, AUTO_SHARE[1]*panel_width))


def lone(text: str, lines: Sequence[str]) -> list[str]:
    """The words of `text` that `lines`, its wrapping, leave alone on a line, as written: a line of a forced break
    that holds only one word is left out, since nothing could keep it company."""
    parts = [len(p.split()) for p in text.split("\n")]
    ends = [sum(parts[:i + 1]) for i in range(len(parts))]   # the word each part ends at
    out, first = [], 0
    for l in lines:
        words = l.split()
        part = next(i for i, e in enumerate(ends) if first < e)
        if len(words) == 1 and parts[part] > 1:
            out.append(words[0].strip("*") or words[0])
        first += len(words)
    return out


LONE = 1e6   # what a line of one word costs `_split`, in squared px, where the part has other words to set with it


def _split(words: Sequence[str], opens: Sequence[bool], maxc: float, size: float, font: str, italic: bool) -> list[str]:
    """One part of a balloon's text, between forced breaks, in the fewest lines no wider than `maxc` characters
    (`count`; a longer word keeps a line of its own), the words shared out between them as evenly as `measure`
    draws them: the breaks that minimise the sum of the squares of the lines' widths, a line of one word costing
    more than any other. `opens[i]` says whether emphasis is open before word i, and `opens[-1]` after the last."""
    n = len(words)
    def line(i: int, j: int) -> str:
        t = " ".join(words[i:j])
        t = "*" + t if opens[i] else t
        return t + "*" if opens[j] else t
    fits = {(i, j): count(line(i, j)) <= maxc or j == i + 1 for i in range(n) for j in range(i + 1, n + 1)}
    cost = {(i, j): measure(line(i, j), font, size, italic)**2 + (LONE if j - i == 1 and n > 1 else 0)
            for (i, j), ok in fits.items() if ok}
    INF = float("inf")
    fewest = [0] + [INF]*n   # the fewest lines that set the first j words
    for j in range(1, n + 1):
        fewest[j] = min((fewest[i] + 1 for i in range(j) if fits[i, j]), default=INF)
    k = int(fewest[n])
    best = [[(INF, 0)]*(n + 1) for _ in range(k + 1)]   # best[m][j]: the least cost of m lines setting j words
    best[0][0] = (0.0, 0)
    for m in range(1, k + 1):
        for j in range(1, n + 1):
            for i in range(j):
                if fits[i, j] and best[m - 1][i][0] < INF and (c := best[m - 1][i][0] + cost[i, j]) < best[m][j][0]:
                    best[m][j] = (c, i)
    cuts, j = [], n
    for m in range(k, 0, -1):
        i = best[m][j][1]
        cuts.append((i, j))
        j = i
    return [" ".join(words[i:j]) for i, j in reversed(cuts)]


def balanced(text: str, lo: float, hi: float, size: float, font: str, italic: bool) -> list[str]:
    """`text` broken in lines for `width: auto`. Each width from `lo` to `hi` px, as a count of characters, sets
    every part of the text between forced breaks in the fewest lines it fits (`_split`); of those settings the
    one that leaves the fewest words alone on a line wins, then the fewest lines, then the least difference
    between the longest and the shortest line as `measure` draws them, and then the narrowest. Lines are
    counted as every balloon's are, so none runs wider than the count allows; `measure` decides between them,
    because it is what the reader sees."""
    cw = LETTERING[font][1]
    parts = [p.split() for p in text.split("\n")]
    words = [w for p in parts for w in p]
    opens, state = [False], False   # emphasis open before each word, as `wrap` carries it
    for w in words:
        state = emphasis_open("*" + w if state else w)
        opens.append(state)
    best: tuple[tuple[int, int, float], list[str]] | None = None
    for maxc in range(max(6, int(lo/(size*cw))), max(6, int(hi/(size*cw))) + 1):
        raw, at = [], 0
        for p in parts:
            if p:
                raw += _split(p, opens[at:at + len(p) + 1], maxc, size, font, italic)
            at += len(p)
        lines = _reopened(raw)
        widths = [measure(l, font, size, italic) for l in lines]
        key = (len(lone(text, lines)), len(lines), max(widths) - min(widths))
        if best is None or key < best[0]:
            best = key, lines
    assert best is not None
    return best[1]


def _lines(text: str, maxw: float | tuple[float, float], size: float, font: str, italic: bool) -> tuple[list[str], float]:
    """A balloon's lines, in capitals, and the width its outline is drawn round. The lines break by the count
    of their characters, at `cw` of the size each, at most `maxw` px wide, or, for a `maxw` that is a range
    (`width: auto`), as `balanced` has them. The width is the widest line's as `measure` has it, scaled
    so that a line of average letters is as wide as its count (`cw` over the font's MEAN), and never more than
    the count gives: a line of narrow letters draws a narrower balloon, and one of wide letters or of larger
    emphasis keeps the outline its count draws, which the strips were placed by."""
    cw = LETTERING[font][1]
    if isinstance(maxw, tuple):
        lines = balanced(text.upper(), maxw[0], maxw[1], size, font, italic)
    else:
        lines = wrap(text.upper(), max(6, int(maxw/(size*cw))))
    counted = max(len(l.replace("*", "")) for l in lines)*size*cw
    measured = max(measure(l, font, size, italic) for l in lines)*cw/MEAN[font]
    return lines, min(counted, measured)


def tspans(line: str, x: float, y: float, size: float, anchor: str = "middle", emph: float = 1.0) -> Markup:
    """A line of lettering as a <text>. A `*run*` is bold italic or, with `emph` other than 1, that many times
    the line's size instead (`emphasis_scale`)."""
    out, parts = [], re.split(EMPHASISED, line)
    for part in parts:
        if not part: continue
        if part.startswith("*") and emph != 1:
            out.append(markup(t'<tspan font-size="{round(size*emph, 2):g}">{part[1:-1]:text}</tspan>'))
        elif part.startswith("*"):
            out.append(markup(t'<tspan font-style="italic" font-weight="700">{part[1:-1]:text}</tspan>'))
        else: out.append(_html.escape(part))
    return markup(t'<text x="{f(x)}" y="{f(y)}" text-anchor="{anchor}" font-size="{size}">{"".join(out)}</text>')

HEAD_GAP = 8    # the least clear paper a tail leaves between its ink and its speaker's head, in page px
TAIL_INK = 2.5  # how far a tail's ink reaches past its tip: half its stroke, round at the point
MIN_TAIL = 10   # the shortest tail a balloon keeps, beyond its outline, however near the head it sits


def _tip(ex: float, ey: float, tx: float, ty: float, k: float, avoid: Sequence[Point] | None) -> Point:
    """Where a tail from (ex, ey) on the outline towards (tx, ty) ends: k of the way there, or nearer when that
    would leave less than HEAD_GAP of paper between the tail's ink and the polygon `avoid`, the outer edge of
    the speaker's head as drawn. A tail is never cut shorter than MIN_TAIL: when no tip that long is clear, the
    balloon sits too near the head for any tail to stop short, and the tip stays k of the way, for the lint to
    flag. Without `avoid` it is exactly k of the way."""
    at: Callable[[float], Point] = lambda t: (ex + (tx-ex)*t, ey + (ty-ey)*t)   # noqa: E731
    length = math.hypot(tx-ex, ty-ey)
    if avoid is None or not length:
        return at(k)

    def clear(pt: Point) -> bool:
        return not inside(pt, avoid) and clearance(pt, avoid) >= HEAD_GAP + TAIL_INK

    if clear(at(k)):
        return at(k)
    t, low, step = k, MIN_TAIL/length, .5/length
    while t >= low:
        if clear(at(t)):
            return at(t)
        t -= step
    return at(k)


def balloon(text: str, cx: float, cy: float, maxw: float | str = 150, target: Point | None = None, kind: str = "normal",
            size: float = 13, tail: float = .55, offpanel: Point | None = None, font: str = "kalam",
            avoid: Sequence[Point] | None = None, italic: bool = False, panel_w: float = 400,
            shape: str = "oval") -> dict[str, Any]:
    """A balloon centred on (cx, cy), its tail aimed at `target` (stopping `tail` of the way there, and short of
    the polygon `avoid`, the speaker's head, when given) or run to the border at `offpanel`. A thought balloon
    can't run off panel: a thought isn't heard from outside it. `maxw` is the width its lines wrap at in px, or
    "auto", which balances them between the least and most a panel `panel_w` px across allows (`auto_range`);
    a chat balloon takes no "auto". `shape` is `oval` or `rounded` (a rounded rectangle), which a burst, a
    thought and a chat balloon don't take."""
    if font not in LETTERING:
        raise ValueError(f"unknown lettering font {font!r}: use one of {', '.join(LETTERING)}")
    if (why := shape_refused(shape, kind)) is not None:
        raise ValueError(why)
    if kind == "thought" and offpanel is not None:
        raise ValueError("a thought balloon can't take offpanel: a thought isn't heard from outside the panel")
    chat = kind == "chat"
    wide: float | tuple[float, float]
    if maxw == "auto":
        if chat:
            raise ValueError("a chat balloon can't take width: auto; screen text wraps to a share of the screen")
        wide = auto_range(panel_w)
    elif isinstance(maxw, str):
        raise ValueError(f"width must be a number or auto, not {maxw!r}")
    else:
        wide = maxw
    family, cw = CHAT if chat else LETTERING[font]
    emph = emphasis_scale(font)
    if chat:
        assert not isinstance(wide, tuple)   # a chat balloon takes no auto
        return {**_chat(text, cx, cy, wide, target, size, tail, offpanel, family, cw, avoid), "italic": italic}
    if kind == "thought":
        return _thought(text, cx, cy, wide, target, size, tail, avoid, family, font, italic, emph)
    s = size*(.8 if kind == "small" else 1)
    lines, tw = _lines(text, wide, s, font, italic)
    th = len(lines)*s*1.18
    pad = 1.35 if kind == "small" else 1.0
    if shape == "rounded":
        return _rounded(lines, tw, th, s, cx, cy, kind, pad, target, tail, offpanel, avoid, family, italic, emph)
    rx, ry = tw/2*1.2*pad + 12, th/2*1.25*pad + 9
    shape = (f"M{f(cx-rx)} {f(cy)} A{f(rx)} {f(ry)} 0 1 0 {f(cx+rx)} {f(cy)} A{f(rx)} {f(ry)} 0 1 0 {f(cx-rx)} {f(cy)}Z")
    outline = [(cx + rx*math.cos(a*math.pi/36), cy + ry*math.sin(a*math.pi/36)) for a in range(72)]
    if kind == "burst":
        pts = []
        for i in range(28):
            a = i*2*math.pi/28; k = 1.32 if i % 2 else 1.0
            pts.append((cx + rx*1.08*k*math.cos(a), cy + ry*1.12*k*math.sin(a)))
        shape, outline = poly(pts), pts
    tails, root, tip = [], None, None
    if end := target or offpanel:
        tx, ty = end
        dx, dy = tx-cx, ty-cy; ang = math.atan2(dy/ry, dx/rx)
        ex, ey = cx + rx*math.cos(ang), cy + ry*math.sin(ang)
        tipx, tipy = _tip(ex, ey, tx, ty, tail if target else 1.0, avoid if target else None)
        # the base runs at right angles to the tail, as wide as the balloon allows in that direction, and is pulled
        # into the balloon until both ends are inside its fill. On a flat balloon a base taken along the outline
        # can lie almost along the tail, and then its edges cross. The direction is the centre's to e, which is the
        # tail's own for a target outside, and still points out of the balloon for one inside or on the outline
        ln = math.hypot(ex-cx, ey-cy)   # > 0: e is on the outline
        ux, uy = (ex-cx)/ln, (ey-cy)/ln
        nx, ny = -uy, ux
        hw = .2/math.hypot(nx/rx, ny/ry)   # half-width: what a base of ±0.2 rad on the outline spans this way
        in_fill: Callable[[float, float], bool] = lambda x, y: ((x-cx)/rx)**2 + ((y-cy)/ry)**2 <= .96   # noqa: E731
        d = 0.0
        while d < rx + ry and not (in_fill(ex + hw*nx - d*ux, ey + hw*ny - d*uy) and in_fill(ex - hw*nx - d*ux, ey - hw*ny - d*uy)):
            d += .5
        mx_, my_ = ex - d*ux, ey - d*uy
        b1, b2 = (mx_ + hw*nx, my_ + hw*ny), (mx_ - hw*nx, my_ - hw*ny)
        tails.append(_bowed(b1, b2, (mx_, my_), (tipx, tipy)))
        root, tip = (mx_, my_), (tipx, tipy)
        if offpanel:
            tails.append(_squink(tipx, tipy))
    y0 = cy - th/2 + s*.92
    txt = "".join(tspans(l, cx, y0 + i*s*1.18, s, emph=emph) for i, l in enumerate(lines))
    return dict(shapes=[shape] + tails, lines=lines, text=txt, kind=kind, size=s, family=family, italic=italic,
                outline=outline, root=root, tip=tip, offpanel=offpanel is not None and not target)


TAIL_BOW = .14   # the sideways offset of each of a tail's edges' control point, as a fraction of the tail's length


def _bowed(b1: Point, b2: Point, root: Point, tip: Point) -> str:
    """A speech balloon's tail from the base b1-b2, whose middle is `root`, to `tip`: each edge is the straight
    line from its base point to the tip, bowed sideways by the same amount, so the tail curves gently."""
    tipx, tipy = tip
    vx, vy = tipx - root[0], tipy - root[1]
    ox, oy = -vy*TAIL_BOW, vx*TAIL_BOW
    c1 = ((b1[0]+tipx)/2 + ox, (b1[1]+tipy)/2 + oy)
    c2 = ((b2[0]+tipx)/2 + ox, (b2[1]+tipy)/2 + oy)
    return f"M{f(b1[0])} {f(b1[1])} Q{f(c1[0])} {f(c1[1])} {f(tipx)} {f(tipy)} Q{f(c2[0])} {f(c2[1])} {f(b2[0])} {f(b2[1])}Z"


def _squink(x: float, y: float) -> str:
    """The star an off-panel tail ends in, at the border."""
    return poly([(x + 7*math.cos(a*math.pi/4)*(1 if a % 2 else .45), y + 7*math.sin(a*math.pi/4)*(1 if a % 2 else .45))
                 for a in range(8)])


ROUNDED_PAD = (14, 9)   # the paper round a rounded balloon's lettering, across and up and down, in px
ROUNDED_CORNER = 1.0    # a rounded balloon's corner radius, as a multiple of its lettering's size, at most its half-height
ROUNDED_BASE = .2       # a rounded balloon's tail base: half as wide as this much of the edge it leaves,
ROUNDED_BASE_MIN = 5    # and at least this many px
ROUNDED_SINK = 6        # how far inside the edge the base runs, under the fill
ROUNDED_ARC = 6         # the segments each corner is sampled in for the outline the lint reads


def rounded_box(cx: float, cy: float, hx: float, hy: float, r: float) -> tuple[str, list[Point]]:
    """A rounded rectangle centred on (cx, cy), hx by hy either way, with corners of radius r: its path, and
    points round it clockwise from the top edge's right end, each corner sampled along its arc."""
    x0, y0, x1, y1 = cx - hx, cy - hy, cx + hx, cy + hy
    d = (f"M{f(x0+r)} {f(y0)} H{f(x1-r)} A{f(r)} {f(r)} 0 0 1 {f(x1)} {f(y0+r)} V{f(y1-r)} "
         f"A{f(r)} {f(r)} 0 0 1 {f(x1-r)} {f(y1)} H{f(x0+r)} A{f(r)} {f(r)} 0 0 1 {f(x0)} {f(y1-r)} "
         f"V{f(y0+r)} A{f(r)} {f(r)} 0 0 1 {f(x0+r)} {f(y0)}Z")
    pts: list[Point] = []
    for (ox, oy), start in (((x1-r, y0+r), -90), ((x1-r, y1-r), 0), ((x0+r, y1-r), 90), ((x0+r, y0+r), 180)):
        pts += [(ox + r*math.cos(math.radians(start + 90*i/ROUNDED_ARC)),
                 oy + r*math.sin(math.radians(start + 90*i/ROUNDED_ARC))) for i in range(ROUNDED_ARC + 1)]
    return d, pts


def rounded_exit(cx: float, cy: float, hx: float, hy: float, r: float, aim: Point) -> tuple[Point, Point, float]:
    """Where a tail aimed at `aim` leaves a rounded box (`rounded_box`): the point on its outline, the outward
    normal of the edge it leaves, and the base's half-width. The edge is the one the line from the centre to
    `aim` crosses, and the point is moved along it, if need be, until the base lies on its straight part, clear
    of the corners. A side too short for the base gives the tail to the top or bottom edge on the aim's side."""
    dx, dy = aim[0] - cx, aim[1] - cy
    side_hw = max(ROUNDED_BASE_MIN, ROUNDED_BASE*hy)
    if dx and abs(dy)*hx < abs(dx)*hy and hy - r >= side_hw:   # through a side, which has room for the base
        sx = 1 if dx > 0 else -1
        lim = hy - r - side_hw
        return (cx + sx*hx, cy + min(max(dy*hx/abs(dx), -lim), lim)), (sx, 0), side_hw
    hw = min(max(ROUNDED_BASE_MIN, ROUNDED_BASE*hx), max(ROUNDED_BASE_MIN, hx - r))
    sy = 1 if dy >= 0 else -1   # an aim at the centre itself takes the bottom edge
    # below 0 only when the corners take nearly all of the top (a large size on a short line, r near hx): the base
    # then can't clear them, and the tail leaves the middle of the edge, its base still inside the corners' arcs
    lim = max(0.0, hx - r - hw)
    along = dx*hy/abs(dy) if dy else math.copysign(hx, dx)
    return (cx + min(max(along, -lim), lim), cy + sy*hy), (0, sy), hw


def _rounded(lines: list[str], tw: float, th: float, s: float, cx: float, cy: float, kind: str, pad: float,
             target: Point | None, tail: float, offpanel: Point | None, avoid: Sequence[Point] | None,
             family: str, italic: bool, emph: float) -> dict[str, Any]:
    """A speech balloon in a rounded rectangle round its lines (`_lines`): the oval's padding without the
    oval's 1.2 and 1.25, so a long line takes less room, and the oval's bowed tail from the straight part of the
    edge it leaves (`rounded_exit`), its base sunk under the fill."""
    hx, hy = tw/2*pad + ROUNDED_PAD[0], th/2*pad + ROUNDED_PAD[1]
    r = min(hy, hx, ROUNDED_CORNER*s)
    shape, outline = rounded_box(cx, cy, hx, hy, r)
    tails, root, tip = [], None, None
    if end := target or offpanel:
        (ex, ey), (ux, uy), hw = rounded_exit(cx, cy, hx, hy, r, end)
        tipx, tipy = _tip(ex, ey, end[0], end[1], tail if target else 1.0, avoid if target else None)
        mx_, my_ = ex - ROUNDED_SINK*ux, ey - ROUNDED_SINK*uy
        nx, ny = -uy, ux
        b1, b2 = (mx_ + hw*nx, my_ + hw*ny), (mx_ - hw*nx, my_ - hw*ny)
        tails.append(_bowed(b1, b2, (mx_, my_), (tipx, tipy)))
        root, tip = (mx_, my_), (tipx, tipy)
        if offpanel:
            tails.append(_squink(tipx, tipy))
    y0 = cy - th/2 + s*.92
    txt = "".join(tspans(l, cx, y0 + i*s*1.18, s, emph=emph) for i, l in enumerate(lines))
    return dict(shapes=[shape] + tails, lines=lines, text=txt, kind=kind, size=s, family=family, italic=italic,
                outline=outline, root=root, tip=tip, offpanel=offpanel is not None and not target)


SCALLOP = 26    # the length of each of a thought cloud's scallops along its oval, in px at size 14
TIE = 1e-9       # two lengths along a cloud's oval closer than this are the same point
TRAIL = (.4, .17)   # a thought's trail: its first and last circle's radius, as a fraction of the lettering's size
TRAIL_GAP = 2.5  # the clear space between a trail's circles, and between the first and the cloud, in px
TRAIL_SPREAD = .45   # the most clear space between a trail's circles, as a fraction of the lettering's size,
                     # before the trail takes another circle (three to six)


def _cloud(cx: float, cy: float, rx: float, ry: float, size: float) -> tuple[str, list[Point], float]:
    """A thought cloud round the oval (cx, cy, rx, ry): scallops of equal length along it, each bulging out a
    third of its length. Returns the path, points round its outer edge, and how far the scallops reach beyond
    the oval."""
    k = 360
    oval = [(cx + rx*math.cos(2*math.pi*i/k), cy + ry*math.sin(2*math.pi*i/k)) for i in range(k + 1)]
    run = [0.0]
    for (x0, y0), (x1, y1) in zip(oval, oval[1:]):
        run.append(run[-1] + math.hypot(x1 - x0, y1 - y0))
    n = max(8, round(run[-1]/(SCALLOP*size/14)))
    def at(d: float) -> Point:   # the point d along the oval from its rightmost point
        # a quarter or half way round lands on a sample to within a rounding error, on either side of it by the
        # platform's maths library, so TIE of slack takes that sample on every platform
        i = min(next(j for j, r in enumerate(run) if r >= d % run[-1] - TIE), k)
        return oval[i]
    def out(x: float, y: float) -> Point:   # the oval's outward normal at (x, y)
        nx, ny = (x - cx)/rx**2, (y - cy)/ry**2
        ln = math.hypot(nx, ny)
        return nx/ln, ny/ln
    ends = [at(run[-1]*i/n) for i in range(n)]
    chord = run[-1]/n
    reach = chord/3   # a quadratic's peak lies half way to its control point
    d, outline = f"M{f(ends[0][0])} {f(ends[0][1])}", []
    for i in range(n):
        (x0, y0), (x1, y1) = ends[i], ends[(i + 1) % n]
        mx, my = at(run[-1]*(i + .5)/n)
        ux, uy = out(mx, my)
        qx, qy = mx + ux*2*reach, my + uy*2*reach
        d += f" Q{f(qx)} {f(qy)} {f(x1)} {f(y1)}"
        outline += [((1-t)**2*x0 + 2*(1-t)*t*qx + t**2*x1, (1-t)**2*y0 + 2*(1-t)*t*qy + t**2*y1)
                    for t in (0, .25, .5, .75)]
    return d + "Z", outline, reach


def _trail(sx: float, sy: float, tx: float, ty: float, size: float,
           towards: Point = (0.0, 1.0)) -> list[tuple[float, float, float]]:
    """A thought's trail from (sx, sy), just clear of its cloud, to the tip (tx, ty): circles (x, y, r) shrinking
    towards the tip, spread so the first touches the start and the last the tip. A long trail takes more circles,
    up to six, so they stay close together. Where three don't fit, they shrink to half and then run on past the
    tip, TRAIL_GAP apart."""
    length = math.hypot(tx - sx, ty - sy)
    ux, uy = ((tx - sx)/length, (ty - sy)/length) if length else towards   # no length: the way it was aimed
    def radii(n: int) -> list[float]:
        return [size*(TRAIL[0] + (TRAIL[1] - TRAIL[0])*i/(n - 1)) for i in range(n)]
    n = 3
    while n < 6 and (length - 2*sum(radii(n)))/(n - 1) > TRAIL_SPREAD*size:
        n += 1
    rs = radii(n)
    fit = (length - TRAIL_GAP*(len(rs) - 1))/(2*sum(rs))
    rs = [r*min(1, max(.5, fit)) for r in rs]
    gap = max(TRAIL_GAP, (length - 2*sum(rs))/(len(rs) - 1))
    out, d = [], 0.0
    for r in rs:
        out.append((sx + ux*(d + r), sy + uy*(d + r), r))
        d += 2*r + gap
    return out


def _thought(text: str, cx: float, cy: float, maxw: float | tuple[float, float], target: Point | None, size: float, tail: float,
             avoid: Sequence[Point] | None, family: str, font: str, italic: bool,
             emph: float = 1.0) -> dict[str, Any]:
    """A thought balloon: the lettering of a normal balloon in a cloud, and for a tail at least three circles
    shrinking towards the thinker's head, the last stopping short of it as a tail does."""
    lines, tw = _lines(text, maxw, size, font, italic)
    th = len(lines)*size*1.18
    rx, ry = tw/2*1.2 + 14, th/2*1.25 + 11
    shape, outline, reach = _cloud(cx, cy, rx, ry, size)
    shapes, root, tip = [shape], None, None
    if target is not None and (target[0] != cx or target[1] != cy):
        tx, ty = target
        ang = math.atan2((ty - cy)/ry, (tx - cx)/rx)
        ex, ey = cx + rx*math.cos(ang), cy + ry*math.sin(ang)
        ln = math.hypot(tx - ex, ty - ey) or 1
        ux, uy = (tx - ex)/ln, (ty - ey)/ln
        sx, sy = ex + ux*(reach + TRAIL_GAP), ey + uy*(reach + TRAIL_GAP)
        tipx, tipy = _tip(ex, ey, tx, ty, tail, avoid)
        if (tipx - sx)*ux + (tipy - sy)*uy < 0:   # the tip falls inside the scallops: the trail starts at them
            tipx, tipy = sx, sy
        circles = _trail(sx, sy, tipx, tipy, size, (ux, uy))
        shapes += [f"M{f(x - r)} {f(y)} A{f(r)} {f(r)} 0 1 0 {f(x + r)} {f(y)} A{f(r)} {f(r)} 0 1 0 {f(x - r)} {f(y)}Z"
                   for x, y, r in circles]
        x, y, r = circles[-1]
        root, tip = (sx, sy), (x + ux*r, y + uy*r)
    y0 = cy - th/2 + size*.92
    txt = "".join(tspans(l, cx, y0 + i*size*1.18, size, emph=emph) for i, l in enumerate(lines))
    return dict(shapes=shapes, lines=lines, text=txt, kind="thought", size=size, family=family, italic=italic,
                outline=outline, root=root, tip=tip, offpanel=False)

def chat_box(text: str, maxw: float, size: float, cw: float = CHAT[1]) -> tuple[list[str], float, float]:
    """A chat balloon's lines and its half-width and half-height, before it is placed."""
    lines = wrap(text, max(6, int(maxw/(size*cw))))
    tw = max(len(l.replace("*", "")) for l in lines)*size*cw
    th = len(lines)*size*1.25
    return lines, tw/2 + 12, th/2 + 8


def _chat(text: str, cx: float, cy: float, maxw: float, target: Point | None, size: float, tail: float,
          offpanel: Point | None, family: str, cw: float, avoid: Sequence[Point] | None = None) -> dict[str, Any]:
    """A chat balloon: screen text, so sentence case in a sans, in a rounded rectangle with a short straight wedge
    for a tail (none without a target: a voice in the ether)."""
    lines, hx, hy = chat_box(text, maxw, size, cw)
    th, r = len(lines)*size*1.25, 10
    x0, y0, x1, y1 = cx - hx, cy - hy, cx + hx, cy + hy
    shape = (f"M{f(x0+r)} {f(y0)} H{f(x1-r)} A{r} {r} 0 0 1 {f(x1)} {f(y0+r)} V{f(y1-r)} A{r} {r} 0 0 1 {f(x1-r)} {f(y1)} "
             f"H{f(x0+r)} A{r} {r} 0 0 1 {f(x0)} {f(y1-r)} V{f(y0+r)} A{r} {r} 0 0 1 {f(x0+r)} {f(y0)}Z")
    tails, root, tip = [], None, None
    aim = target or offpanel
    if aim and (aim[0] != cx or aim[1] != cy):
        dx, dy = aim[0] - cx, aim[1] - cy
        # the tail leaves through the top or bottom edge for a target above or below the balloon, through a side
        # only for one level with it, and always from the straight part of that edge, clear of the rounded corners
        if not y0 <= aim[1] <= y1:
            sy = 1 if dy > 0 else -1
            ex = min(max(cx + dx*hy/abs(dy), x0 + r + 8), x1 - r - 8) if x1 - x0 > 2*r + 16 else cx
            ey = cy + sy*hy
            base = [(ex - 7, ey - 6*sy), (ex + 7, ey - 6*sy)]   # along the edge, just inside it, under the fill
        else:
            sx = 1 if dx > 0 else -1
            ex, ey = cx + sx*hx, cy
            w = min(7, max(hy - r - 1, 2))
            base = [(ex - 6*sx, ey - w), (ex - 6*sx, ey + w)]
        tipx, tipy = _tip(ex, ey, aim[0], aim[1], tail if target else 1.0, avoid if target else None)
        tails.append(poly([base[0], (tipx, tipy), base[1]]))
        root, tip = ((base[0][0] + base[1][0])/2, (base[0][1] + base[1][1])/2), (tipx, tipy)
    ytop = cy - th/2 + size*.95
    txt = "".join(tspans(l, cx, ytop + i*size*1.25, size) for i, l in enumerate(lines))
    return dict(shapes=[shape] + tails, text=txt, kind="chat", size=size, family=family, weight=400,
                outline=[(x0, y0), (x1, y0), (x1, y1), (x0, y1)], root=root, tip=tip, offpanel=offpanel is not None and not target)


def letter(*bs: Params, connectors: Iterable[tuple[float, float, float, float]] = (), fill: str = "#fff",
           lc: str = INK, font: str | None = None) -> Markup:
    """draw balloons together so outlines merge (strokes first, fills on top). Each balloon's text is in its
    own font's family; `font` (a family name) overrides them all."""
    solid = [b for b in bs if b["kind"] != "dashed"]
    out = []
    for b in solid:
        out += [E("path", d=d, fill=lc, stroke=lc, stroke_width=5, stroke_linejoin="round") for d in b["shapes"]]
    for (x1, y1, x2, y2) in connectors:
        out.append(P(f"M{f(x1)} {f(y1)} L{f(x2)} {f(y2)}", stroke=lc, sw=13))
    for b in solid:
        out += [E("path", d=d, fill=fill) for d in b["shapes"]]
    for (x1, y1, x2, y2) in connectors:
        out.append(P(f"M{f(x1)} {f(y1)} L{f(x2)} {f(y2)}", stroke=fill, sw=8))
    dashed = [b for b in bs if b["kind"] == "dashed"]   # dashed strokes first, then plain fills over them, so a
    for b in dashed:                                     # tail's base inside the balloon stays hidden
        out += [E("path", d=d, fill=fill, stroke=lc, stroke_width=4, stroke_dasharray="6 4") for d in b["shapes"]]
    for b in dashed:
        out += [E("path", d=d, fill=fill) for d in b["shapes"]]
    for b in bs:
        generic = "sans-serif" if b["kind"] == "chat" else "cursive"
        family, weight = f'{font or b.get("family", LETTERING["kalam"][0])}, {generic}', b.get("weight", 700)
        if b.get("italic"):
            out.append(markup(t'<g font-family="{family}" font-weight="{weight}" font-style="italic" fill="{lc}">{b["text"]}</g>'))
        else:
            out.append(markup(t'<g font-family="{family}" font-weight="{weight}" fill="{lc}">{b["text"]}</g>'))
    return "".join(out)

CAPTION_CW = 0.56  # avg glyph width / font size (Fraunces)
# a caption's lettering: (font-family, font-weight or None for the regular, average glyph width over size).
# Fraunces is the typeset default; kalam and comic letter it in the balloons' hand, as a narrator's caption was.
CAPTION_FONTS = frozendict({"fraunces": (family("fraunces", "serif"), None, CAPTION_CW),
                            "kalam": (family("kalam", "cursive"), "700", CW),
                            "comic": (family("comic", "cursive"), "700", LETTERING["comic"][1])})


def caption_font(font: object) -> tuple[str, str | None, float]:
    """A caption's `font`, checked: its family, weight and glyph width."""
    if not isinstance(font, str) or font not in CAPTION_FONTS:
        raise ValueError(f"caption: font must be one of {', '.join(CAPTION_FONTS)}, not {font!r}")
    return CAPTION_FONTS[font]


def caption_layout(text: str, w: float, size: float = 12, height: float | None = None,
                   fit: bool = False, font: str = "fraunces") -> tuple[float, list[str], float]:
    """(size, lines, box height) for a caption w wide. `height` is the box's maximum height: the box hugs
    its text up to that height. With fit, text that would be taller shrinks (down to size 5) until it fits.
    Text that still doesn't fit raises a ValueError rather than running out of the box."""
    if height is not None and height <= 0:
        raise ValueError(f"caption height must be more than 0, not {height!r}")
    cw, emph = caption_font(font)[2], emphasis_scale(font)
    def lay(s: float) -> tuple[list[str], float]:
        lines = wrap(text, max(8, int((w-16)/(s*cw))), emph)
        return lines, len(lines)*s*1.3 + 12
    lines, h = lay(size)
    while fit and height and h > height and size > 5:
        size = round(size - .25, 2)
        lines, h = lay(size)
    if height and h > height:
        how = "even at size 5" if fit else "add fit: true, more height or less text"
        raise ValueError(f"caption text needs {h:.0f} px but height is {height:.0f} px ({how}): {text[:40]!r}")
    return size, lines, h


def caption(text: str, x: float, y: float, w: float, italic: bool = True, fill: str = "#F3D9A4", size: float = 12,
            lc: str = INK, quote: bool = False, height: float | None = None, fit: bool = False,
            font: str = "fraunces") -> Markup:
    """Caption box with its top-left corner at (x, y). *word* is emphasised as in a balloon of its font. `font` is
    `fraunces` (typeset, the default), or `kalam` or `comic`, the balloons' hand."""
    family, weight, _ = caption_font(font)
    size, lines, h = caption_layout(text, w, size, height, fit, font)
    t = "".join(tspans(l, x+8, y+8+size+i*size*1.3, size, anchor="start", emph=emphasis_scale(font))
                for i, l in enumerate(lines))
    if weight:   # the balloons' hand, at the weight balloons are lettered in
        slant = "italic" if italic else "normal"
        g = markup(t'<g font-family="{family}" fill="{lc}" font-style="{slant}" font-weight="{weight}">{t}</g>')
    else:
        g = (markup(t'<g font-family="{family}" fill="{lc}" font-style="italic">{t}</g>') if italic
             else markup(t'<g font-family="{family}" fill="{lc}">{t}</g>'))
    return E("rect", x=f(x), y=f(y), width=f(w), height=f(h), fill=fill, stroke=lc, stroke_width=2.2) + g

BENEATH_MARGIN = 24   # the clear page a caption beneath the panels keeps at each side
BENEATH_LEAD = 1.35    # its line height, in sizes


def beneath(text: str, width: float, size: float = 22, font: str = "fraunces", italic: bool = True,
            fill: str = "#F4F1EC") -> tuple[Markup, float]:
    """A caption set beneath a page's panels, as a single-panel cartoon's is: `text` centred across `width`,
    with no box, in `fill` on the page's own colour. Returns its markup, drawn down from y = 0, and its height.
    *word* is emphasised as in a panel's caption of that font, and a newline breaks the line."""
    family, weight, cw = caption_font(font)
    emph = emphasis_scale(font)
    lines = wrap(text, max(8, int((width - 2*BENEATH_MARGIN)/(size*cw))), emph)
    t = "".join(tspans(l, width/2, size + i*size*BENEATH_LEAD, size, emph=emph) for i, l in enumerate(lines))
    slant = "italic" if italic else "normal"
    if weight:
        g = markup(t'<g font-family="{family}" fill="{fill}" font-style="{slant}" font-weight="{weight}">{t}</g>')
    else:
        g = markup(t'<g font-family="{family}" fill="{fill}" font-style="{slant}">{t}</g>')
    return g, len(lines)*size*BENEATH_LEAD + size*.35


def sfx(text: str, x: float, y: float, size: float = 30, rot: float = -8, fill: str = "#E0453A",
        lc: str = INK) -> Markup:
    return (markup(t'<text x="{x}" y="{y}" font-family="{DISPLAY}" font-size="{size}" letter-spacing="1" transform="rotate({rot} {x} {y})" '
                   t'fill="{fill}" stroke="{lc}" stroke-width="5" paint-order="stroke" stroke-linejoin="round">{text:text}</text>'))
