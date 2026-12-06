"""The `painting` prop: a traced public-domain artwork hung on a wall in a plain wooden frame (ADR 0002). The works
are the traces in `art/`: Leonardo's *Mona Lisa* (c. 1503-19), Hokusai's *Under the Wave off Kanagawa* (c. 1831)
an AI-generated pop-art print after the *Mona Lisa*, dedicated to the public domain (ADR 0003), and the three
sheets of Kuniyoshi's triptych *Takiyasha the Witch and the Skeleton Spectre* (c. 1844)."""
from typing import Literal

from .art import detailed, laid, traced, traces
from .collage import _hex, _number
from .geometry import INK, Markup, E, f, shade

FRAME = "#8A6A3A"


def painting(x: float = 310, y: float = 170, w: float = 120, work: str = "mona-lisa",
             detail: Literal["rough", "low", "medium", "high"] | None = None, frame: str | None = FRAME,
             layers: list[str] | None = None, colours: dict[str, str | None] | None = None) -> Markup:
    """A traced artwork hung on a wall, centred on (x, y) and `w` wide overall, as tall as the work's shape makes
    it. `work` names the trace (`mona-lisa`, `great-wave`, `pop-mona`, `takiyasha-left`, `-centre` or `-right`, or another
    of `art.traces()`); `detail` (`rough`, `low`,
    `medium`, the default, or `high`) picks how finely it is traced; `frame` is the wooden frame's colour, or `null` for the bare picture. `layers`
    names the trace's layers to draw and `colours` gives a layer another colour, as `greatwave`'s do."""
    x, y = _number("painting", "x", x, -10000, 10000), _number("painting", "y", y, -10000, 10000)
    w = _number("painting", "w", w, 1, 10000)
    if not isinstance(work, str) or work not in traces():
        raise ValueError(f"painting: work must be one of {', '.join(traces())}, not {work!r}")
    trace = traced(work, detailed("painting", detail))
    if frame is not None:
        frame = _hex("painting", "frame", frame)
    border = .07*w if frame else 0
    pw = w - 2*border
    ph = pw*trace.height/trace.width
    h = ph + 2*border
    x0, y0 = x - w/2, y - h/2
    picture = E("g", laid("painting", trace, pw, ph, layers, colours),
                transform=f"translate({f(x0 + border)} {f(y0 + border)})")
    edge = E("rect", x=f(x0 + border), y=f(y0 + border), width=f(pw), height=f(ph), fill="none", stroke=INK,
             stroke_width=1)
    if not frame:
        return picture + edge
    inner = border*.45
    return (E("rect", x=f(x0), y=f(y0), width=f(w), height=f(h), fill=frame, stroke=INK, stroke_width=1.6)
            + E("rect", x=f(x0 + inner), y=f(y0 + inner), width=f(w - 2*inner), height=f(h - 2*inner),
                fill=shade(frame), stroke="none")
            + picture + edge)
