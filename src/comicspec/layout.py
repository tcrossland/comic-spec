"""Page layout: tiers of panels, gutters, slanted gutters, sloped tier edges, borderless panels,
and a camera per panel that frames a wider scene (so close-ups and wide shots share one drawing)."""
import re
lazy from collections.abc import Callable, Collection, Sequence
lazy from typing import Any

from . import motion
from .geometry import PAIR, Box, E, Markup, Params, Point, f, P, poly, markup


def layout(tiers: Sequence[Params], width: float = 1216, gx: float = 14,
           gy: float = 18) -> tuple[list[dict[str, Any]], float]:
    """tiers: [{h, dy=0, panels: [{w, slant=0, border=True}]}]

    h      tier height at its left edge
    dy     how far the tier's bottom edge drops across the full page width (negative rises)
    w      panel width as a fraction of the tier (fractions of a tier should sum to 1)
    slant  shifts the panel's right edge: top moves right by slant, bottom moves left by slant
    Returns (panels, page_height); each panel has poly (4 points), bbox (x, y, w, h), border.
    """
    out: list[dict[str, Any]] = []
    prev_bot: Callable[[float], float] = lambda x: -gy  # noqa: E731
    for t in tiers:
        top: Callable[[float], float] = (lambda pb: (lambda x: pb(x) + gy))(prev_bot)
        y0, dy, th = top(0), t.get("dy", 0), t["h"]
        bot: Callable[[float], float] = (lambda y0=y0, dy=dy, th=th: (lambda x: y0 + th + dy * x / width))()
        n = len(t["panels"])
        avail = width - gx * (n - 1)
        xl_t = xl_b = 0.0
        for i, pn in enumerate(t["panels"]):
            w = pn["w"] * avail
            if i == n - 1:
                xr_t = xr_b = width
            else:
                s = pn.get("slant", 0)
                xr_t, xr_b = xl_t + w + s, xl_b + w - s
            pts = [(xl_t, top(xl_t)), (xr_t, top(xr_t)), (xr_b, bot(xr_b)), (xl_b, bot(xl_b))]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            out.append(dict(poly=pts, bbox=(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)),
                            border=True if pn.get("border") is None else pn["border"]))
            xl_t, xl_b = xr_t + gx, xr_b + gx
        prev_bot = bot
    height = max(max(p[1] for p in o["poly"]) for o in out)
    return out, height


def camera(panel: Params, cam: Sequence[float]) -> tuple[Callable[[Point], Point], str]:
    """cam = (cx, cy, zoom): scene point (cx, cy) lands at the panel centre, scaled by zoom.
    Returns (map_point, svg_transform)."""
    bx, by, bw, bh = panel["bbox"]
    cx, cy, k = cam
    ox, oy = bx + bw / 2 - k * cx, by + bh / 2 - k * cy
    return (lambda pt: (ox + k * pt[0], oy + k * pt[1])), f"translate({f(ox)} {f(oy)}) scale({k})"


SHOTS = ("close", "medium", "wide")   # how much of each framed figure a `frame` camera shows


def framed(box: Box, panel: Params | None, margin: float = .1, zoom: float | None = None,
           headroom: float = 0) -> tuple[float, float, float]:
    """A camera (cx, cy, zoom) that fits the scene box (x0, y0, x1, y1) in `panel`, below `headroom` (a fraction
    of the panel's height kept clear above it, for lettering) and `margin` in from each side (a fraction of the
    panel's width or height), whichever way is tighter, centred in the room left. `zoom` replaces the fitted
    zoom. With no panel the camera is centred on the box at zoom 1, for a caller that needs only a centre."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1)/2, (y0 + y1)/2
    if not panel:
        return cx, cy, 1
    _, _, bw, bh = panel["bbox"]
    k = zoom if zoom is not None else min(bw*(1 - 2*margin)/max(x1 - x0, 1),
                                          bh*(1 - 2*margin - headroom)/max(y1 - y0, 1))
    return cx, cy - bh*headroom/(2*k), k


CORNER_X = frozendict(left=0, center=.5, right=1)
CORNER_Y = frozendict(top=0, middle=.5, bottom=1)


def anchor(panel: Params, at: str | Sequence[float]) -> Point:
    """at: [fx, fy] fractions of the panel bbox, or a corner name."""
    bx, by, bw, bh = panel["bbox"]
    match at:
        case str() if len(p := at.split("-")) == 2 and p[0] in CORNER_Y and p[1] in CORNER_X:
            fy, fx = CORNER_Y[p[0]], CORNER_X[p[1]]
        case [fx, fy, *_]:
            pass
        case _:
            raise ValueError(f"at takes a corner name such as top-left, or [x, y] fractions of the panel, not {at!r}")
    return bx + fx * bw, by + fy * bh


def inset_panel(panel: Params, at: object, w: object, h: object, margin: object = 10, border: object = True,
                where: str = "inset") -> dict[str, Any]:
    """A small rectangular panel inside `panel`'s bounding box, `margin` in from the corner `at` (a corner name such
    as top-right, as captions take): `w` and `h` are fractions of the panel up to 1, or px above it. Returns a
    panel as `layout` gives one: poly, bbox and border. `where` names it in an error."""
    bx, by, bw, bh = panel["bbox"]
    ok = isinstance(at, str) and len(p := at.split("-")) == 2 and p[0] in CORNER_Y and p[1] in CORNER_X
    if not ok:
        raise ValueError(f"{where}: at must be a corner such as top-right or bottom-left, not {at!r}")
    for name, v in (("w", w), ("h", h), ("margin", margin)):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not v >= (0 if name == "margin" else 1e-9):
            raise ValueError(f"{where}: {name} must be a number {'from 0' if name == 'margin' else 'above 0'}, not {v!r}")
    assert isinstance(w, (int, float)) and isinstance(h, (int, float)) and isinstance(margin, (int, float))
    iw, ih = (w*bw if w <= 1 else w), (h*bh if h <= 1 else h)
    if iw > bw - 2*margin or ih > bh - 2*margin:
        raise ValueError(f"{where}: {iw:g} x {ih:g} px with a margin of {margin:g} doesn't fit a panel "
                         f"{bw:g} x {bh:g} px")
    fy, fx = CORNER_Y[p[0]], CORNER_X[p[1]]
    x, y = bx + margin + fx*(bw - 2*margin - iw), by + margin + fy*(bh - 2*margin - ih)
    return dict(poly=[(x, y), (x + iw, y), (x + iw, y + ih), (x, y + ih)], bbox=(x, y, iw, ih), border=bool(border))


_EVEN = re.compile(PAIR + r'|(<[a-zA-Z]+ [^>]*?stroke-width=")([\d.]+)("[^>]*>)')


def _ink(tag: str, inks: Collection[str]) -> bool:
    """Whether an element's stroke is an ink line: in one of the ink colours, and not its own fill's colour, which
    makes the stroke part of the shape (hair fattened by a stroke of its own colour)."""
    stroke, fill = re.search(r'\bstroke="([^"]*)"', tag), re.search(r'\bfill="([^"]*)"', tag)
    return stroke is not None and stroke[1] in inks and (fill is None or fill[1] != stroke[1])


def even_lines(svg: Markup, k: float, inks: Collection[str]) -> Markup:
    """A scene's ink lines as wide on the page at zoom k as at zoom 1: each ink stroke's width divided by k. An
    outline with a fill stroked over it (a limb) keeps the fill's width, so the limb keeps its thickness, and only
    the outline's edge round it narrows. An ink line drawn over a band of another colour (a brow on skin, over a
    fringe) narrows with its band, which is its halo. A filled shape with an ink outline of its own over another of the
    same path (a coat over a torso) is no limb: both lines narrow. Other strokes and fills are unchanged."""
    if k == 1:
        return svg
    def one(m: re.Match[str]) -> str:
        if m[1] is None:
            return f"{m[6]}{float(m[7])/k:.2f}{m[8]}" if _ink(m[0], inks) else m[0]
        under, over = m[0].split("</path>", 1)
        fills = [re.search(r'\bfill="([^"]*)"', t) for t in (under, over)]
        apart = fills[0] and fills[1] and fills[0][1] != fills[1][1]   # a fringe's ink and its fill are one colour's shape
        if 'fill="none"' not in over and float(m[5]) and (_ink(over, inks) or _ink(under, inks) and (apart or m[3] == m[5])):
            # two filled shapes, each with its own outline, though the top one's may be its fill's colour (a black coat)
            return f"{m[1]}{float(m[3])/k:.2f}{m[4]}{float(m[5])/k:.2f}"
        if _ink(under, inks):
            out, fill = float(m[3]), float(m[5])
            return f"{m[1]}{fill + (out - fill)/k:.2f}{m[4]}{m[5]}"
        return f"{m[1]}{float(m[3])/k:.2f}{m[4]}{float(m[5])/k:.2f}" if _ink(over, inks) else m[0]
    return _EVEN.sub(one, svg)


def compose(panels: Sequence[Params], shots: Sequence[Params], border: str = "#F4F1EC",
            border_width: float = 3) -> Markup:
    """shots: [{scene: svg, cam: (cx, cy, k), ink: fn(map_point, panel) -> svg, clips: the clip paths its scene
    uses, in scene coordinates (optional), isolate: whether it draws a blended layer (optional)}]"""
    clips, art, ink = [], [], []
    for i, (pn, sh) in enumerate(zip(panels, shots)):
        mp, tf = camera(pn, sh["cam"])
        clips.append(markup(t'<clipPath id="cp{i}"><path d="{poly(pn["poly"])}"></path></clipPath>'))
        clips.append(sh.get("clips", ""))   # its layers' clip paths, named cp{i}-<layer>
        scene = markup(t'<g transform="{tf}">{sh["scene"]}</g>')
        style = "isolation:isolate" if sh.get("isolate") else None   # a blended layer mixes with its own panel, not
        # the page beneath (librsvg needs it)
        if "<animate" in scene:   # a panel that moves takes an id and replays its motion when clicked
            scene = motion.replay(scene, f"panel{i}")
            art.append(E("g", scene, clip_path=f"url(#cp{i})", id=f"panel{i}", cursor="pointer", style=style)
                       if style else E("g", scene, clip_path=f"url(#cp{i})", id=f"panel{i}", cursor="pointer"))
        elif style:
            art.append(markup(t'<g clip-path="url(#cp{i})" style="isolation:isolate">{scene}</g>'))
        else:
            art.append(markup(t'<g clip-path="url(#cp{i})">{scene}</g>'))
        if pn["border"]:
            art.append(P(poly(pn["poly"]), stroke=border, sw=border_width))
        ink.append(sh["ink"](mp, pn))
    return "<defs>" + "".join(clips) + "</defs>" + "".join(art) + "".join(ink)
