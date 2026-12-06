"""SMIL motion: the one place that writes `<animate>` and `<animateTransform>`, so every animation in a render
stops within WCAG 2.2.2's 5 s. The still is what an element draws with no animation, and what a PNG shows. An
animation's first value is that still, so its first frame matches it: the caller draws the element at the first
value it passes here (a transform's first value is the identity unless the element is drawn with that
transform)."""
import math
from html import escape
lazy from collections.abc import Sequence

from .geometry import Markup

LIMIT = 5   # seconds of motion WCAG 2.2.2 allows without a way to pause it
TRANSFORMS = ("translate", "rotate", "scale")
MODES = ("linear", "discrete")


def _element(tag: str, head: dict[str, str], values: Sequence[str], period: float, count: int, begin: float,
             hold: bool, mode: str | None) -> Markup:
    """The element, its attributes in one fixed order. Two values are written as `from` and `to`."""
    for what, v, ok in (("period", period, "above 0"), ("begin", begin, "from 0")):
        if (isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
                or (v <= 0 if what == "period" else v < 0)):
            raise ValueError(f"motion: {what} must be a number of seconds {ok}, not {v!r}")
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise ValueError(f"motion: count must be a whole number from 1, not {count!r}")
    if begin + period*count > LIMIT:
        raise ValueError(f"motion: {count} × {period:g} s from {begin:g} s runs past {LIMIT} s; WCAG 2.2.2 asks "
                         f"motion to stop within {LIMIT} s")
    if not values or any(not isinstance(v, str) or not v.strip() for v in values):
        raise ValueError(f"motion: values must be one or more strings, not {values!r}")
    if mode is not None and mode not in MODES:
        raise ValueError(f"motion: mode must be one of {', '.join(MODES)}, not {mode!r}")
    a = dict(head)
    if len(values) == 2:
        a |= {"from": values[0], "to": values[1]}
    else:
        a["values"] = ";".join(values)
    if begin:
        a["begin"] = f"{begin:g}s"
    a["dur"] = f"{period:g}s"
    if count != 1:
        a["repeatCount"] = str(count)
    if hold:
        a["fill"] = "freeze"
    if mode is not None:
        a["calcMode"] = mode
    return f"<{tag} " + " ".join(f'{k}="{escape(v)}"' for k, v in a.items()) + "/>"


def animate(attr: str, values: Sequence[str], period: float, count: int = 1, *, begin: float = 0,
            hold: bool = False, mode: str | None = None) -> Markup:
    """An `<animate>` of `attr` through `values` over `period` seconds, run `count` times after `begin` seconds;
    `hold` keeps the last value when it ends (SMIL's `fill="freeze"`), and `mode` is its `calcMode` (linear when
    not given). The element it goes in draws `attr` at `values[0]`. Motion past 5 s is refused."""
    return _element("animate", {"attributeName": attr}, values, period, count, begin, hold, mode)


def transform(kind: str, values: Sequence[str], period: float, count: int = 1, *, begin: float = 0,
              hold: bool = False, mode: str | None = None) -> Markup:
    """An `<animateTransform>` of kind `translate`, `rotate` or `scale`, as `animate`. It replaces the element's
    own `transform` while it runs, so `values[0]` is that transform's arguments, or the identity when the
    element has none."""
    if kind not in TRANSFORMS:
        raise ValueError(f"motion: a transform is one of {', '.join(TRANSFORMS)}, not {kind!r}")
    return _element("animateTransform", {"attributeName": "transform", "type": kind}, values, period, count, begin,
                    hold, mode)
