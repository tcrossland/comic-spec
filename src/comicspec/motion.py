"""SMIL motion: the one place that writes `<animate>` and `<animateTransform>`, so every animation in a render
stops within WCAG 2.2.2's 5 s. The still is what an element draws with no animation, and what a PNG shows. An
animation's first value is that still, so its first frame matches it: the caller draws the element at the first
value it passes here (a transform's first value is the identity unless the element is drawn with that
transform). `replay` makes a panel's motion run again when the panel is clicked, each run within the 5 s."""
import math
import re
from html import escape, unescape
lazy from collections.abc import Sequence

from .geometry import Markup

LIMIT = 5   # seconds of motion WCAG 2.2.2 allows without a way to pause it
TRANSFORMS = ("translate", "rotate", "scale")
MODES = ("linear", "discrete")


TAG = re.compile(r'<(/?)([a-zA-Z][\w:-]*)((?:\s+[\w:-]+="[^"]*")*)\s*(/?)>')   # a tag: its closing slash, name, attributes and self-closing slash
ATTR = re.compile(r'([\w:-]+)="([^"]*)"')
ANIMATION = re.compile(r'<animate(?:Transform)? [^>]*>')   # self-closing as written here, or not once `handline` has been over it
BEGIN = re.compile(r' begin="([\d.]+)s"')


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
              hold: bool = False, mode: str | None = None, add: bool = False) -> Markup:
    """An `<animateTransform>` of kind `translate`, `rotate` or `scale`, as `animate`. It replaces the element's
    own `transform` while it runs, so `values[0]` is that transform's arguments, or the identity when the
    element has none. With `add` it is applied after the element's own transform instead (SMIL's
    `additive="sum"`), in the element's own coordinates, so `values[0]` is the identity."""
    if kind not in TRANSFORMS:
        raise ValueError(f"motion: a transform is one of {', '.join(TRANSFORMS)}, not {kind!r}")
    head = {"attributeName": "transform", "type": kind} | ({"additive": "sum"} if add else {})
    return _element("animateTransform", head, values, period, count, begin, hold, mode)


def tween(frames: Sequence[Markup], period: float, count: int = 1, *, begin: float = 0, hold: bool = False,
          attrs: Sequence[str] = ("cx", "cy", "d")) -> Markup:
    """The first frame, with an `<animate>` in each element whose `attrs` differ from frame to frame, running
    through each frame's value in turn, as `animate`. The frames are the same markup drawn with other values:
    the same elements in the same order, differing in `attrs` alone, else it's an error. One frame, or frames
    that don't differ, come back as they are."""
    if not frames:
        raise ValueError("motion: tween needs one or more frames")
    def pieces(fr: Markup) -> list[str | re.Match[str]]:   # text and tags in turn, text first and last
        out: list[str | re.Match[str]] = []
        at = 0
        for m in TAG.finditer(fr):
            out += [fr[at:m.start()], m]
            at = m.end()
        return out + [fr[at:]]
    split = [pieces(fr) for fr in frames]
    if any(len(sp) != len(split[0]) for sp in split):
        raise ValueError("motion: tween's frames must hold the same elements")
    out: list[str] = []
    for i, first in enumerate(split[0]):
        if isinstance(first, str):
            if any(sp[i] != first for sp in split):
                raise ValueError(f"motion: tween's frames differ in more than {', '.join(attrs)} in text")
            out.append(first)
            continue
        tags = [sp[i] for sp in split]
        seen = [dict(ATTR.findall(t.group(3))) for t in tags if isinstance(t, re.Match)]
        same = (len(seen) == len(tags) and all(t.group(1, 2, 4) == first.group(1, 2, 4) for t in tags
                                                if isinstance(t, re.Match)))
        if not same or any(a.keys() != seen[0].keys() or any(a[k] != seen[0][k] for k in a if k not in attrs)
                           for a in seen):
            raise ValueError(f"motion: tween's frames differ in more than {', '.join(attrs)} at <{first.group(2)}>")
        moves = "".join(animate(k, [unescape(a[k]) for a in seen], period, count, begin=begin, hold=hold)
                        for k in seen[0] if k in attrs and len({a[k] for a in seen}) > 1)
        name, raw = first.group(2), first.group(3)
        if not moves:
            out.append(first.group(0))
        elif first.group(4):
            out.append(f"<{name}{raw}>{moves}</{name}>")
        else:
            out.append(f"<{name}{raw}>{moves}")
    return "".join(out)


def replay(svg: Markup, on: str) -> Markup:
    """svg with each animation in it also starting when the element with id `on` is clicked, at its own offset
    after the click, as it starts after the page loads. Clicking again, mid-run or after, starts it over."""
    def again(m: re.Match[str]) -> str:
        el = m.group(0)
        b = BEGIN.search(el)
        offset = b.group(1) if b else "0"
        click = f"{on}.click" + (f"+{offset}s" if b else "")
        if b:
            return el.replace(b.group(0), f' begin="{offset}s;{click}"')
        return el.replace(' dur="', f' begin="0s;{click}" dur="', 1)
    return ANIMATION.sub(again, svg)
