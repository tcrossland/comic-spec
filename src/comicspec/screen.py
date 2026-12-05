"""Screen close-ups: a panel that shows a device's screen head-on, filling the frame, with a chat inside.

`screen_art` draws the device in page coordinates, its bezel running off the panel's edges for the panel's clip
to trim. `chat_rows` lays a panel's chat lines out on the screen, top to bottom in order: the AI's on the left
beside its mark, everyone else's on the right in a tinted bubble. Neither side is styled as a mistake: an AI's
blunders look like its answers here too."""
lazy from collections.abc import Iterable, Sequence
from html import escape
lazy from typing import Any

from .ai import BEZEL, SCREEN
from .geometry import INK, E, Markup, P, Params, f, markup
from .lettering import CHAT, balloon, chat_box, letter

SCREEN_DEVICES = ("phone", "tablet", "laptop")
# the bezel's width inside the panel, left, top, right, bottom; and the screen's corner radius
BEZELS = frozendict({"phone": ((12, 34, 12, 30), 14), "tablet": ((26, 26, 26, 26), 8), "laptop": ((18, 18, 18, 40), 3)})
SENT = "#DCEBFA"     # a person's bubble; an AI's is white
DETAIL = "#3A3F47"   # the camera and the speaker slot, a shade off the bezel
PAD, GAP = 14, 10    # the rows' margin inside the screen, and the space between rows
# a desktop window's title bar on a laptop screen: its height, its three buttons (close, minimise, zoom), and for
# each theme the bar, the window's body, the title and the icons
BAR = 28
BUTTONS = ("#E5534B", "#E8B23A", "#57B85A")
WINDOW = frozendict({"light": ("#E4E7EB", SCREEN, INK, "#6B7078"), "dark": ("#2B2E33", "#1E2125", "#E8EAED", "#A0A5AD")})
WINDOW_KEYS = ("title", "theme")
# the title is centred on the bar; the buttons end 58 px in (the icons start 52 px from the right, so the buttons
# bind), and the title keeps 8 px clear of them. Its width is estimated at TITLE_CW per character at 13 px, the
# widest that sentence-case titles measured in the 600 weight (0.44 to 0.52); capitals run to about 0.6
TITLE_SIZE, TITLE_CW, TITLE_INSET = 13, .52, 58 + 8
# a usage meter: a track and its percentage, METER_W wide in all; in a title bar it sits just left of the icons,
# otherwise in a strip METER_H high across the top of the screen. Its fill goes amber past 70 and red past 90
METER_W, METER_H, METER_TRACK = 72, 22, 38
METER_FILLS = ((90, "#D6453A"), (70, "#F2B544"), (-1, "#2E9E5B"))
# a battery takes the meter's place, a charge left rather than a share used: green, amber at 40 and red at 20 or less
BATTERY_FILLS = ((40, "#2E9E5B"), (20, "#F2B544"), (-1, "#D6453A"))
# a limit banner: a strip across the top of the screen, red dark enough for white text at 5.4:1 (WCAG asks 4.5)
BANNER, BANNER_RED, BANNER_SIZE = 26, "#C0392B", 12

MARK_W = 30   # an AI's mark is 30 across; a row's avatar scale is its size over this

type Box = tuple[float, float, float, float]   # a panel's bounding box: x, y, width, height
type ChatRow = tuple[str, bool, float | None, float]   # text, from the AI, width, size
type LaidRow = tuple[dict[str, Any], str, tuple[float, float, float] | None]   # balloon, side, avatar


def window_checked(w: Any, device: str) -> dict[str, Any] | None:
    """A screen's `window` as {title, theme}, or None for none; an error for one it can't draw."""
    if w is None or w is False:
        return None
    if device != "laptop":
        raise ValueError(f"screen: window draws a desktop app's title bar, so it needs device: laptop, not {device}")
    if w is True:
        w = {}
    if not isinstance(w, dict):
        raise ValueError(f"screen: window must be true or a mapping with {' and '.join(WINDOW_KEYS)}, not {w!r}")
    unknown = sorted(set(w) - set(WINDOW_KEYS))
    if unknown:
        raise ValueError(f"window has no {', '.join(unknown)}: use {', '.join(WINDOW_KEYS)}")
    title, theme = w.get("title"), w.get("theme", "light")
    if title is not None and not isinstance(title, str):
        raise ValueError(f"window: title must be text, not {title!r}")
    if theme not in WINDOW:
        raise ValueError(f"window: theme must be light or dark, not {theme!r}")
    return {"title": title, "theme": theme}


def top_of_chat(y0: float, window: Params | None = None, banner: str | None = None,
                meter: float | None = None) -> float:
    """Where the chat starts below the screen's top edge y0: under the title bar, the banner, and the meter's
    strip when there is no title bar to hold it."""
    return y0 + (BAR if window else 0) + (BANNER if banner else 0) + (METER_H if meter is not None and not window else 0)


def _meter(x: float, cy: float, pct: float, track: str, ink: str, lc: str, battery: bool = False) -> Markup:
    """A usage meter METER_W wide from x, centred on cy: a rounded track filled to pct, and pct written after it.
    As a battery, the track is squarer with a nub at its right end, its fill reddens as the charge runs low, and
    any charge above 0 shows at least 3 px."""
    fill = next(c for limit, c in (BATTERY_FILLS if battery else METER_FILLS) if pct > limit)
    w, r = METER_TRACK*pct/100, (1.5 if battery else 4)
    if battery and pct > 0:
        w = max(w, 3)   # a low charge still shows, as a phone's does
    out = E("rect", x=f(x), y=f(cy - 4), width=METER_TRACK, height=8, rx=r, fill="none", stroke=track, stroke_width=1.2)
    if battery:
        out += E("rect", x=f(x + METER_TRACK + .6), y=f(cy - 2), width=2.4, height=4, rx=.8, fill=track)
    if w > 0:
        out += E("rect", x=f(x), y=f(cy - 4), width=f(w), height=8, rx=f(min(r, w/2)), fill=fill, stroke=lc,
                 stroke_width=.8)
    return out + E("text", f"{pct:.0f}%", x=f(x + METER_W), y=f(cy + 4), text_anchor="end",
                   font_family=f"{CHAT[0]}, sans-serif", font_size=11, font_weight=600, fill=ink)


def _banner(x0: float, y: float, x1: float, text: str, rx: float = 0) -> Markup:
    """A limit banner BANNER high across the screen from y, its text centred in white; rx rounds its top corners
    to the screen's when it sits at the screen's top edge."""
    if len(text)*BANNER_SIZE*TITLE_CW > x1 - x0 - 2*PAD:
        raise ValueError(f'banner "{text[:30]}": it doesn\'t fit across the screen; shorten it or give the panel more '
                         'room')
    y1 = y + BANNER
    return (P(f"M{f(x0)} {f(y1)} L{f(x0)} {f(y + rx)} Q{f(x0)} {f(y)} {f(x0 + rx)} {f(y)} L{f(x1 - rx)} {f(y)} "
              f"Q{f(x1)} {f(y)} {f(x1)} {f(y + rx)} L{f(x1)} {f(y1)}Z", fill=BANNER_RED, stroke="none")
            + E("text", escape(text), x=f((x0 + x1)/2), y=f(y + BANNER/2 + 4), text_anchor="middle",
                font_family=f"{CHAT[0]}, sans-serif", font_size=BANNER_SIZE, font_weight=600, fill="#FFFFFF"))


def screen_rect(bbox: Box, device: str) -> tuple[float, float, float, float]:
    """(x0, y0, x1, y1) of the screen inside a panel's bounding box (x, y, width, height)."""
    (l, t, r, b), _ = BEZELS[device]
    bx, by, bw, bh = bbox
    return bx + l, by + t, bx + bw - r, by + bh - b


def _title_bar(x0: float, y0: float, x1: float, rx: float, window: Params, lc: str, meter: float | None = None,
               battery: bool = False) -> Markup:
    """A desktop window's title bar across the top of the screen: three buttons at the left, the title in the
    middle, and two generic icons at the right (a sidebar and a plus), with a usage meter just left of them."""
    bar, _, ink, icon = WINDOW[window["theme"]]
    y1 = y0 + BAR
    out = P(f"M{f(x0)} {f(y1)} L{f(x0)} {f(y0 + rx)} Q{f(x0)} {f(y0)} {f(x0 + rx)} {f(y0)} L{f(x1 - rx)} {f(y0)} "
            f"Q{f(x1)} {f(y0)} {f(x1)} {f(y0 + rx)} L{f(x1)} {f(y1)}Z", fill=bar, stroke="none")
    out += P(f"M{f(x0)} {f(y1)} L{f(x1)} {f(y1)}", stroke=icon, sw=1)
    cy = y0 + BAR/2
    out += "".join(E("circle", cx=f(x0 + 16 + 18*i), cy=f(cy), r=6, fill=c, stroke=lc, stroke_width=.8)
                   for i, c in enumerate(BUTTONS))
    if window["title"]:
        inset = TITLE_INSET if meter is None else max(TITLE_INSET, 60 + METER_W + 8)   # the meter ends 60 px in
        if len(window["title"])*TITLE_SIZE*TITLE_CW/2 > (x1 - x0)/2 - inset:
            raise ValueError(f'window title "{window["title"]}": it doesn\'t fit between the title bar\'s buttons and '
                             'icons; shorten it or give the panel more room')
        out += E("text", escape(window["title"]), x=f((x0 + x1)/2), y=f(cy + 4.5), text_anchor="middle",
                 font_family=f"{CHAT[0]}, sans-serif", font_size=TITLE_SIZE, font_weight=600, fill=ink)
    sx = x1 - 52   # a sidebar: a box with a bar down its left
    out += (E("rect", x=f(sx), y=f(cy - 6), width=16, height=12, rx=2, fill="none", stroke=icon, stroke_width=1.5)
            + P(f"M{f(sx + 5)} {f(cy - 6)} L{f(sx + 5)} {f(cy + 6)}", stroke=icon, sw=1.5)
            + P(f"M{f(x1 - 20)} {f(cy)} l12 0 M{f(x1 - 14)} {f(cy - 6)} l0 12", stroke=icon, sw=1.5))
    if meter is not None:
        out += _meter(x1 - 60 - METER_W, cy, meter, icon, ink, lc, battery)
    return out


def screen_art(bbox: Box, device: str, lc: str = INK, window: Params | None = None, banner: str | None = None,
               meter: float | None = None, battery: bool = False) -> Markup:
    """The device head-on: a bezel past the panel's edges, the lit screen, and the device's camera; with a
    `window` (see `window_checked`), a desktop app's title bar across the top of the screen. A `banner` runs
    across the screen under the title bar, and a `meter` (a percentage) sits in the title bar, or without one in
    a strip at the top right of the screen, under any banner; `battery` draws the meter as a battery's charge."""
    bx, by, bw, bh = bbox
    x0, y0, x1, y1 = screen_rect(bbox, device)
    rx = BEZELS[device][1]
    body = WINDOW[window["theme"]][1] if window else SCREEN
    out = (E("rect", x=f(bx - 30), y=f(by - 30), width=f(bw + 60), height=f(bh + 60), fill=BEZEL)
           + E("rect", x=f(x0), y=f(y0), width=f(x1 - x0), height=f(y1 - y0), rx=rx, fill=body, stroke=lc,
               stroke_width=1.5))
    if window:
        out += _title_bar(x0, y0, x1, rx, window, lc, meter, battery)
    if banner:
        out += _banner(x0, y0 + BAR, x1, banner) if window else _banner(x0, y0, x1, banner, rx)
    if meter is not None and not window:
        cy = y0 + (BANNER if banner else 0) + METER_H/2 + 3
        out += _meter(x1 - PAD - METER_W, cy, meter, WINDOW["light"][3], INK, lc, battery)
    if window or banner:
        out += E("rect", x=f(x0), y=f(y0), width=f(x1 - x0), height=f(y1 - y0), rx=rx, fill="none", stroke=lc,
                 stroke_width=1.5)
    cx = (x0 + x1)/2
    if device == "phone":   # a speaker slot with the camera beside it
        out += (E("rect", x=f(cx - 20), y=f(y0 - 19), width=40, height=6, rx=3, fill=DETAIL)
                + E("circle", cx=f(cx + 30), cy=f(y0 - 16), r=3.5, fill=DETAIL))
    else:
        out += E("circle", cx=f(cx), cy=f(y0 - (13 if device == "tablet" else 9)), r=3.5, fill=DETAIL)
    return out


def chat_rows(rows: Iterable[ChatRow], bbox: Box, device: str, window: Params | None = None, banner: str | None = None,
              meter: float | None = None, scroll: bool = False) -> list[LaidRow]:
    """Lay chat lines out on the screen: rows of (text, from_ai, width, size), with width in px, a fraction of
    the screen's width when 1 or less, or None for 62% of it. Returns [(balloon, side, avatar)], where avatar is
    (x, y, scale) for the mark beside an AI's line and None for anyone else's. A line too long for the screen is
    an error naming it. The rows start below any title bar, banner and meter strip; too many to fit is an error,
    unless `scroll`, which stacks them up from the bottom of the screen and leaves the earliest above the top of
    the chat, for `chat_clip` to hide."""
    x0, y0, x1, y1 = screen_rect(bbox, device)
    y0 = top_of_chat(y0, window, banner, meter)
    sw = x1 - x0
    sized = []
    for text, ai, width, size in rows:
        av = 2.2*size if ai else 0   # the avatar's size, beside an AI's line
        room = sw - 2*PAD - (av + 8 if ai else 0)
        maxw = .62*sw if width is None else width*sw if width <= 1 else width
        maxw = min(maxw, room - 24)   # chat_box adds 12 px of padding either side of the text
        _, hx, hy = chat_box(text, maxw, size)
        if 2*hx > room:
            raise ValueError(f'chat line "{text[:30]}": it doesn\'t fit on the screen; shorten it or give the panel '
                             'more room')
        sized.append((text, ai, maxw, size, av, hx, hy, max(2*hy, av)))
    tops: list[float] = []
    if scroll:   # the latest line sits at the bottom, and each earlier one above it
        y = y1 - PAD
        for *_, h in reversed(sized):
            tops.insert(0, y - h)
            y -= h + GAP
    else:
        y = y0 + PAD
        for text, *_, h in sized:
            if y + h > y1 - PAD:
                raise ValueError(f'chat line "{text[:30]}": it doesn\'t fit on the screen; shorten the chat, give the '
                                 'panel more room, or scroll it')
            tops.append(y)
            y += h + GAP
    out: list[LaidRow] = []
    for (text, ai, maxw, size, av, hx, hy, h), y in zip(sized, tops):
        left = x0 + PAD + av + 8 if ai else x1 - PAD - 2*hx
        b = balloon(text, left + hx, y + hy, maxw, kind="chat", size=size)
        out.append((b, "left" if ai else "right", (x0 + PAD + av/2, y + av/2, av/MARK_W) if ai else None))
    return out


def chat_clip(bbox: Box, device: str, window: Params | None = None, banner: str | None = None,
              meter: float | None = None) -> tuple[float, float, float, float]:
    """(x, y, width, height) of the part of the screen the chat shows in: below any title bar, banner and meter
    strip, down to the screen's bottom edge. A scrolled chat is clipped to it."""
    x0, y0, x1, y1 = screen_rect(bbox, device)
    top = top_of_chat(y0, window, banner, meter)
    return x0, top, x1 - x0, y1 - top


def draw_rows(laid: Sequence[LaidRow], face: Markup, width: float = MARK_W, lc: str = INK) -> Markup:
    """The laid-out rows: the answering side's bubbles (the screen's `who`) in white, everyone else's tinted, and
    `face` beside each answering line: an AI's mark (`ai.mark`) or a person's head (`figure.portrait`), drawn
    centred on the origin and `width` across, scaled to the avatar's size."""
    ai = [b for b, side, _ in laid if side == "left"]
    sent = [b for b, side, _ in laid if side == "right"]
    avatars = "".join(markup(t'<g transform="translate({f(x)} {f(y)}) scale({f(k*MARK_W/width)})">{face}</g>')
                      for _, _, a in laid if a for x, y, k in (a,))
    return (letter(*ai, lc=lc) if ai else "") + (letter(*sent, fill=SENT, lc=lc) if sent else "") + avatars
