"""The `painting` prop: a traced public-domain artwork hung on a wall in a plain wooden frame (ADR 0002). The works
are the traces in `art/`: Leonardo's *Mona Lisa* (c. 1503-19), Hokusai's *Under the Wave off Kanagawa* (c. 1831)
an AI-generated pop-art print after the *Mona Lisa*, dedicated to the public domain (ADR 0003), and the three
sheets of Kuniyoshi's triptych *Takiyasha the Witch and the Skeleton Spectre* (c. 1844). Three are works in
copyright, traced for the one strip that parodies them (ADR 0005)."""
from dataclasses import replace
from typing import Literal

from .art import Trace, _chosen, detailed, laid, reinked, traced, traces
from .collage import _hex, _number
from .geometry import INK, Markup, E, f, shade

FRAME = "#8A6A3A"
MOUNT = "#F1ECE0"   # the card between a picture and its frame
GAP = .012   # between two sheets in one frame, as a share of the picture's width
WIDTH = 120   # a painting's width overall, in scene units, if the spec gives none
SHEETS = 12   # the most works one frame holds: the gaps of many more would leave no room for the sheets


def _sheets(work: object) -> list[str]:
    """The works a painting hangs: one name, or a list of them for a print in several sheets."""
    given: list[object] = work if isinstance(work, list) else [work]
    names = [v for v in given if isinstance(v, str) and v in traces()]
    if not names or len(names) < len(given):
        raise ValueError(f"painting: work must be one of {', '.join(traces())}, or a list of them, not {work!r}")
    if len(names) > SHEETS:
        raise ValueError(f"painting: work lists at most {SHEETS} works, not {len(names)}")
    return names


def _picture(sheets: list[Trace], pw: float, ph: float, gap: float, layers: list[str] | None,
             colours: dict[str, str | None] | None, ramp: object,
             count: object = None, wash: object = None, cut: object = None) -> list[tuple[float, float, Markup]]:
    """Each sheet's left edge, width and markup, side by side from the origin at one height. `layers` and
    `colours` may name any layer a sheet has; each sheet takes the ones it has. A `ramp` is laid over the inks
    of all the sheets together, so an ink two sheets share takes one tone, and `count` inks are kept among them
    all, not by each sheet; a `wash` runs to the palest ink of them all, and a `cut` is each sheet's own."""
    if len(sheets) == 1:   # one sheet names its own layers in an error; several are checked against them all
        return [(0, pw, laid("painting", sheets[0], pw, ph, layers, colours, ramp, count, wash, cut))]
    every = replace(sheets[0], layers=tuple({v.name: v for s in sheets for v in s.layers}.values()))
    _chosen("painting", every, layers)
    if ramp is not None or colours is not None or count is not None or wash is not None:
        colours = reinked("painting", every, colours, ramp, count, wash)
    out: list[tuple[float, float, Markup]] = []
    x = 0.0
    for i, s in enumerate(sheets):
        sw = pw - x if i == len(sheets) - 1 else ph*s.width/s.height   # the last takes what is left, to the edge
        has = {v.name for v in s.layers}
        mine = None if layers is None else [v for v in layers if v in has]
        inks = None if colours is None else {k: v for k, v in colours.items() if k in has}
        out.append((x, sw, "" if mine == [] else laid("painting", s, sw, ph, mine, inks, cut=cut)))
        x += sw + gap
    return out


def _laid_out(w: float, aspects: list[float], framed: bool, mount: float) -> tuple[float, float, float, float, float]:
    """Where a painting `w` wide puts its sheets, each `aspects` wide for its height: the frame's border, the
    mount's card, the picture's width, the gap between sheets and their height."""
    border = .07*w if framed else 0
    card = mount*w
    pw = w - 2*(border + card)
    gap = GAP*pw if len(aspects) > 1 else 0
    ph = (pw - gap*(len(aspects) - 1))/sum(aspects)   # the sheets' widths at this height add up to the picture's
    return border, card, pw, gap, ph


def widest(w: object = WIDTH, work: object = "mona-lisa", frame: object = FRAME, mount: object = 0) -> float:
    """The widest sheet a painting hangs, in its own units: what `art.shown` sizes its level by, the frame, mount
    and gaps taken off. Refuses what `painting` would, by name."""
    w = _number("painting", "w", w, 1, 10000)
    mount = _number("painting", "mount", mount, 0, .3)
    aspects = [s.width/s.height for s in (traced(v, "rough") for v in _sheets(work))]   # the same at every level
    *_, ph = _laid_out(w, aspects, bool(frame), mount)
    return ph*max(aspects)


def painting(x: float = 310, y: float = 170, w: float = WIDTH, work: str | list[str] = "mona-lisa",
             detail: Literal["rough", "low", "medium", "high"] | None = None, frame: str | None = FRAME,
             layers: list[str] | None = None, colours: dict[str, str | None] | None = None,
             ramp: Literal["sepia", "grisaille", "blueprint", "silhouette"] | None = None,
             inks: int | None = None, mount: float = 0, wash: float | None = None,
             cut: float | None = None) -> Markup:
    """A traced artwork hung on a wall, centred on (x, y) and `w` wide overall, as tall as the work's shape makes
    it. `work` names the trace (`mona-lisa`, `great-wave`, `pop-mona`, `takiyasha-left`, `-centre` or `-right`, or
    another of `art.traces()`), or lists several to hang side by side in one frame, as a triptych's sheets are
    mounted: at one height, with a thin gap between them. `detail` (`rough`, `low`, `medium` or `high`) picks how
    finely it is traced; with none, a spec draws the level the widest sheet's width on the page needs (`widest`,
    `art.shown`); `frame` is the wooden frame's colour, or `null` for the bare picture.
    `layers` names the trace's layers to draw and `colours` gives a layer another colour, as `greatwave`'s do; with
    several sheets each takes the ones it has. `ramp` (`sepia`, `grisaille`, `blueprint` or `silhouette`) draws
    the work in the tones of one colour, each ink by its rank in lightness; `colours` goes over it. `inks`
    prints it in that many colours, as a poster is: the inks closest in colour become one. `mount` is the width
    of a pale card mount round the picture, inside the frame, as a share of `w` from 0, the default, to 0.3.
    `wash`, from 0 to 1, lightens every layer but the line towards the paper: line and wash. `cut`, from 0 to 1,
    draws every outline in straight edges, as shapes cut from paper, and leaves the line out."""
    x, y = _number("painting", "x", x, -10000, 10000), _number("painting", "y", y, -10000, 10000)
    w = _number("painting", "w", w, 1, 10000)
    level = detailed("painting", detail)
    sheets = [traced(v, level) for v in _sheets(work)]
    if frame is not None:
        frame = _hex("painting", "frame", frame)
    border, card, pw, gap, ph = _laid_out(w, [s.width/s.height for s in sheets], bool(frame),
                                          _number("painting", "mount", mount, 0, .3))
    pad = border + card   # from the outside edge in to the picture
    h = ph + 2*pad
    x0, y0 = x - w/2, y - h/2
    picture = edge = ""
    for sx, sw, drawn in _picture(sheets, pw, ph, gap, layers, colours, ramp, inks, wash, cut):
        picture += E("g", drawn, transform=f"translate({f(x0 + pad + sx)} {f(y0 + pad)})")
        edge += E("rect", x=f(x0 + pad + sx), y=f(y0 + pad), width=f(sw), height=f(ph), fill="none",
                  stroke=INK, stroke_width=1)
    mounted = E("rect", x=f(x0 + border), y=f(y0 + border), width=f(w - 2*border), height=f(h - 2*border),
                fill=MOUNT, stroke=INK, stroke_width=1) if card else ""
    if not frame:
        return mounted + picture + edge
    inner = border*.45
    return (E("rect", x=f(x0), y=f(y0), width=f(w), height=f(h), fill=frame, stroke=INK, stroke_width=1.6)
            + E("rect", x=f(x0 + inner), y=f(y0 + inner), width=f(w - 2*inner), height=f(h - 2*inner),
                fill=shade(frame), stroke="none")
            + mounted + picture + edge)
