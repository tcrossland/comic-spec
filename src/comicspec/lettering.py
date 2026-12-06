"""Lettering, following traditional comic-book grammar (see docs/lettering.md).

- Dialogue is upper-case; *word* marks bold-italic emphasis.
- Balloons are ovals; tails aim at the speaker's mouth and stop ~55% of the way there.
- kinds: normal | small (sheepish: small text, roomy balloon) | burst (shouting) | dashed (whisper).
- offpanel=(x, y): tail runs to the panel border and ends in a squink.
- letter() draws a group of balloons together so overlapping outlines merge cleanly.
- balloon() also returns its geometry for the lettering lint: `outline` (points round the balloon, its stroke
  excluded), the tail's `root` (the middle of its base) and `tip`, or None for both without a tail, and `offpanel` (the tail
  runs to the border: there is no target, which wins over `offpanel` when both are given).
- font: kalam (default) | comic, from LETTERING; each has its own average caps width for wrapping.
"""
import math
import re
import html as _html
lazy from collections.abc import Callable, Iterable, Sequence
lazy from typing import Any

from .geometry import INK, Markup, Params, Point, f, E, P, clearance, inside, poly, markup

CW = 0.64  # wrap width per caps glyph, as a fraction of font size: tuned by eye; Kalam Bold averages about 0.53
# lettering fonts: name -> (family, avg caps width / font size). Comic Neue Bold's caps measure 0.99 of
# Kalam Bold's on dialogue text (advance widths from the fonts in fonts/).
LETTERING = frozendict({"kalam": ("Kalam", CW), "comic": ("Comic Neue", 0.635)})
# chat balloons: screen text in sentence case. Atkinson Hyperlegible Next Regular measures 0.437 em per character on
# sentence-case dialogue; 0.48 leaves a margin.
CHAT = ("Atkinson Hyperlegible Next", 0.48)
BALLOON_KINDS = ("normal", "small", "burst", "dashed", "chat")

def wrap(text: str, maxc: int) -> list[str]:
    """Text in lines of at most maxc characters, broken greedily at spaces; a word longer than that keeps a line of
    its own. A newline in the text forces a break there, and each part between newlines wraps on its own."""
    lines: list[str] = []
    for part in text.split("\n"):
        cur = ""
        for w in part.split():
            t = (cur + " " + w).strip()
            if len(t.replace("*", "")) > maxc and cur: lines.append(cur); cur = w
            else: cur = t
        if cur: lines.append(cur)
    out, open_ = [], False   # *emphasis* broken across a line end is closed there and reopened on the next line
    for l in lines:
        l = "*" + l if open_ else l
        open_ = emphasis_open(l)
        out.append(l + "*" if open_ else l)
    return out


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

def tspans(line: str, x: float, y: float, size: float, anchor: str = "middle") -> Markup:
    out, parts = [], re.split(r"(\*[^*]+\*)", line)
    for part in parts:
        if not part: continue
        if part.startswith("*"):
            out.append(markup(t'<tspan font-style="italic" font-weight="700">{part[1:-1]:text}</tspan>'))
        else: out.append(_html.escape(part))
    return markup(t'<text x="{f(x)}" y="{f(y)}" text-anchor="{anchor}" font-size="{size}">{"".join(out)}</text>')

HEAD_GAP = 4    # the least space a tail leaves between its tip and its speaker's head
MIN_TAIL = 10   # the shortest tail a balloon keeps, beyond its outline, however near the head it sits


def _tip(ex: float, ey: float, tx: float, ty: float, k: float, avoid: Sequence[Point] | None) -> Point:
    """Where a tail from (ex, ey) on the outline towards (tx, ty) ends: k of the way there, or nearer when that
    would put the tip on or within HEAD_GAP of the polygon `avoid` (the speaker's head). A tail is never cut
    shorter than MIN_TAIL: when no tip that long is clear, the balloon sits too near the head for any tail to
    stop short, and the tip stays k of the way, for the lint to flag. Without `avoid` it is exactly k of the way."""
    at: Callable[[float], Point] = lambda t: (ex + (tx-ex)*t, ey + (ty-ey)*t)   # noqa: E731
    length = math.hypot(tx-ex, ty-ey)
    if avoid is None or not length:
        return at(k)

    def clear(pt: Point) -> bool:
        return not inside(pt, avoid) and clearance(pt, avoid) >= HEAD_GAP

    if clear(at(k)):
        return at(k)
    t, low, step = k, MIN_TAIL/length, .5/length
    while t >= low:
        if clear(at(t)):
            return at(t)
        t -= step
    return at(k)


def balloon(text: str, cx: float, cy: float, maxw: float = 150, target: Point | None = None, kind: str = "normal",
            size: float = 13, tail: float = .55, offpanel: Point | None = None, font: str = "kalam",
            avoid: Sequence[Point] | None = None) -> dict[str, Any]:
    """A balloon centred on (cx, cy), its tail aimed at `target` (stopping `tail` of the way there, and short of
    the polygon `avoid`, the speaker's head, when given) or run to the border at `offpanel`."""
    if font not in LETTERING:
        raise ValueError(f"unknown lettering font {font!r}: use one of {', '.join(LETTERING)}")
    chat = kind == "chat"
    family, cw = CHAT if chat else LETTERING[font]
    if chat:
        return _chat(text, cx, cy, maxw, target, size, tail, offpanel, family, cw, avoid)
    s = size*(.8 if kind == "small" else 1)
    maxc = max(6, int(maxw/(s*cw)))
    lines = wrap(text.upper(), maxc)
    tw = max(len(l.replace("*", "")) for l in lines)*s*cw
    th = len(lines)*s*1.18
    pad = 1.35 if kind == "small" else 1.0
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
        # each edge is the straight line from its base point to the tip, bowed sideways by the same amount, so
        # the tail curves gently
        vx, vy = tipx - mx_, tipy - my_
        bow = .14  # sideways offset of each edge's control point, as a fraction of the tail's length
        ox, oy = -vy*bow, vx*bow
        c1 = ((b1[0]+tipx)/2 + ox, (b1[1]+tipy)/2 + oy)
        c2 = ((b2[0]+tipx)/2 + ox, (b2[1]+tipy)/2 + oy)
        tails.append(f"M{f(b1[0])} {f(b1[1])} Q{f(c1[0])} {f(c1[1])} {f(tipx)} {f(tipy)} Q{f(c2[0])} {f(c2[1])} {f(b2[0])} {f(b2[1])}Z")
        root, tip = (mx_, my_), (tipx, tipy)
        if offpanel:  # squink at the border
            tails.append(poly([(tipx + 7*math.cos(a*math.pi/4)*(1 if a % 2 else .45), tipy + 7*math.sin(a*math.pi/4)*(1 if a % 2 else .45)) for a in range(8)]))
    y0 = cy - th/2 + s*.92
    txt = "".join(tspans(l, cx, y0 + i*s*1.18, s) for i, l in enumerate(lines))
    return dict(shapes=[shape] + tails, text=txt, kind=kind, size=s, family=family,
                outline=outline, root=root, tip=tip, offpanel=offpanel is not None and not target)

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
        out.append(markup(t'<g font-family="{font or b.get("family", "Kalam")}, {generic}" font-weight="{b.get("weight", 700)}" fill="{lc}">{b["text"]}</g>'))
    return "".join(out)

CAPTION_CW = 0.56  # avg glyph width / font size (Fraunces)
# a caption's lettering: (font-family, font-weight or None for the regular, average glyph width over size).
# Fraunces is the typeset default; kalam and comic letter it in the balloons' hand, as a narrator's caption was.
CAPTION_FONTS = frozendict({"fraunces": ("Fraunces, serif", None, CAPTION_CW),
                            "kalam": ("Kalam, cursive", "700", CW),
                            "comic": ("'Comic Neue', cursive", "700", LETTERING["comic"][1])})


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
    cw = caption_font(font)[2]
    def lay(s: float) -> tuple[list[str], float]:
        lines = wrap(text, max(8, int((w-16)/(s*cw))))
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
    """Caption box with its top-left corner at (x, y). *word* is bold italic, as in balloons. `font` is
    `fraunces` (typeset, the default), or `kalam` or `comic`, the balloons' hand."""
    family, weight, _ = caption_font(font)
    size, lines, h = caption_layout(text, w, size, height, fit, font)
    t = "".join(tspans(l, x+8, y+8+size+i*size*1.3, size, anchor="start") for i, l in enumerate(lines))
    if weight:   # the balloons' hand, at the weight balloons are lettered in
        slant = "italic" if italic else "normal"
        g = markup(t'<g font-family="{family}" fill="{lc}" font-style="{slant}" font-weight="{weight}">{t}</g>')
    else:
        g = (markup(t'<g font-family="{family}" fill="{lc}" font-style="italic">{t}</g>') if italic
             else markup(t'<g font-family="{family}" fill="{lc}">{t}</g>'))
    return E("rect", x=f(x), y=f(y), width=f(w), height=f(h), fill=fill, stroke=lc, stroke_width=2.2) + g

def sfx(text: str, x: float, y: float, size: float = 30, rot: float = -8, fill: str = "#E0453A",
        lc: str = INK) -> Markup:
    return (markup(t'<text x="{x}" y="{y}" font-family="Bangers, Kalam, cursive" font-size="{size}" letter-spacing="1" transform="rotate({rot} {x} {y})" '
                   t'fill="{fill}" stroke="{lc}" stroke-width="5" paint-order="stroke" stroke-linejoin="round">{text:text}</text>'))
