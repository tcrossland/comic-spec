"""Lettering lint: geometry checks on a panel's balloons, in page coordinates (see docs/lettering.md).

- A tail that ends on a head: its ink on the head as drawn. A tail that stops short of a head but within
  HEAD_GAP of it: a tangent.
- A tail that crosses another balloon: drawn under that balloon's fill, it vanishes into it.
- A balloon that touches its panel border: a tangent, or a balloon that runs over the border.
- A balloon that lies over a caption, or comes within CAPTION_GAP of one: a tangent.

Each check is a pure function of points and polygons. A balloon is the dict `lettering.balloon` returns."""
import math
lazy from collections.abc import Iterable, Sequence

from .geometry import Box, Params, Point, clearance, inside
from .lettering import HEAD_GAP, TAIL_INK

type Head = tuple[str | None, Sequence[Point]]   # a figure's name, or None, and the outer edge of its head as drawn

STROKE = 2.5   # half a balloon's outline stroke, which lies outside its `outline` points
BORDER_GAP = 8   # the least clear space between a balloon's stroke and its panel's border (its edge, if borderless)
CAPTION_GAP = 8   # and between a balloon's stroke and a caption's
CAPTION_STROKE = 1.1   # half a caption box's stroke, which lies outside its box


def head_gap(b: Params, head: Sequence[Point]) -> float:
    """The clear paper, in px, between the tail's ink (TAIL_INK past its tip) and the head's outline `head`:
    negative when the ink lands on the head."""
    tip = b["tip"]
    return (-clearance(tip, head) if inside(tip, head) else clearance(tip, head)) - TAIL_INK


def tail_on_head(b: Params, heads: Iterable[Head]) -> Head | None:
    """The first of `heads`, [(name, outline)], that the tail's ink lands on, or None. The name may itself be
    None, for a figure with neither `who` nor `id`. An off-panel tail ends on the border, not on anyone."""
    if b["tip"] is None or b["offpanel"]:
        return None
    return next((h for h in heads if head_gap(b, h[1]) < 0), None)


def tail_near_head(b: Params, heads: Iterable[Head]) -> tuple[Head, float] | None:
    """The first of `heads` that the tail stops short of by less than HEAD_GAP, and the gap, or None."""
    if b["tip"] is None or b["offpanel"]:
        return None
    return next(((h, g) for h in heads if 0 <= (g := head_gap(b, h[1])) < HEAD_GAP), None)


def tail_crosses(b: Params, others: Iterable[Params], step: float = 2.0) -> Params | None:
    """The first of `others` (balloons) that the tail's centre line, from its root to its tip, passes through
    outside its own balloon, or None."""
    if b["tip"] is None:
        return None
    (x0, y0), (x1, y1) = b["root"], b["tip"]
    n = max(1, int(math.hypot(x1 - x0, y1 - y0)/step))
    pts = [(x0 + (x1 - x0)*i/n, y0 + (y1 - y0)*i/n) for i in range(n + 1)]
    pts = [p for p in pts if not inside(p, b["outline"])]
    return next((o for o in others if any(inside(p, o["outline"]) for p in pts)), None)


def border_gap(b: Params, panel: list[Point], border: float = 0) -> float:
    """The least clear space, in px, between the balloon's stroke and the edges of the panel polygon `panel`,
    whose border is drawn `border` px wide, centred on its edges: negative when the balloon runs over one."""
    n = len(panel)
    area = sum(x1*y2 - x2*y1 for (x1, y1), (x2, y2) in zip(panel, panel[1:] + panel[:1]))
    turn = 1 if area > 0 else -1   # keeps the inside of the panel on the positive side of each edge
    gap = math.inf
    for i in range(n):
        (x1, y1), (x2, y2) = panel[i], panel[(i + 1) % n]
        ln = math.hypot(x2 - x1, y2 - y1)
        for x, y in b["outline"]:
            gap = min(gap, turn*((x2 - x1)*(y - y1) - (y2 - y1)*(x - x1))/ln)
    return gap - STROKE - border/2


def _cross(a: Point, b: Point, c: Point, d: Point) -> bool:
    """Whether the segments a-b and c-d cross."""
    def side(p: Point, q: Point, r: Point) -> float:
        return (q[0] - p[0])*(r[1] - p[1]) - (q[1] - p[1])*(r[0] - p[0])
    return side(a, b, c)*side(a, b, d) < 0 and side(c, d, a)*side(c, d, b) < 0


def caption_gap(b: Params, box: Box) -> float:
    """The least clear space, in px, between the balloon's stroke and the stroke of the caption whose box is
    `box` (x0, y0, x1, y1): negative when one lies over the other."""
    x0, y0, x1, y1 = box
    rect = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    pts = b["outline"]
    edges = list(zip(rect, rect[1:] + rect[:1]))
    crossing = any(_cross(p, q, c, d) for p, q in zip(pts, [*pts[1:], *pts[:1]]) for c, d in edges)
    if crossing or any(x0 <= px <= x1 and y0 <= py <= y1 for px, py in pts) or any(inside(c, pts) for c in rect):
        return -STROKE - CAPTION_STROKE
    apart = min(min(clearance(p, rect) for p in pts), min(clearance(c, pts) for c in rect))
    return apart - STROKE - CAPTION_STROKE


def problems(balloons: Sequence[Params], heads: Sequence[Head], panel: list[Point],
             border: float = 0, captions: Sequence[Box] = ()) -> list[tuple[int, str]]:
    """The lint's findings for one panel: [(balloon index, message)], in balloon order. `border` is the width
    the panel's border is drawn at, 0 for a borderless panel; `captions` are the panel's caption boxes."""
    out = []
    for i, b in enumerate(balloons):
        head = tail_on_head(b, heads)
        if head is not None:
            out.append((i, f"tail ends on {head[0]}'s head" if head[0] is not None else "tail ends on a head"))
        elif (near := tail_near_head(b, heads)) is not None:
            (name, _), gap = near
            whose = f"{name}'s head" if name is not None else "a head"
            out.append((i, f"tail stops {gap:.1f} px from {whose} (leave {HEAD_GAP})"))
        others = [o for o in balloons if o is not b]
        other = tail_crosses(b, others)
        if other is not None:
            j = next(j for j, o in enumerate(balloons) if o is other)
            out.append((i, f"tail crosses balloon {j + 1}"))
        gap = border_gap(b, panel, border)
        if gap < BORDER_GAP:
            out.append((i, "balloon runs over the panel border" if gap < 0 else
                        f"balloon touches the panel border ({gap:.1f} px clear; leave {BORDER_GAP})"))
        for j, box in enumerate(captions, 1):
            if (gap := caption_gap(b, box)) < CAPTION_GAP:
                out.append((i, f"balloon lies over caption {j}" if gap < 0 else
                            f"balloon touches caption {j} ({gap:.1f} px clear; leave {CAPTION_GAP})"))
    return out
