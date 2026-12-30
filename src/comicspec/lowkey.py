"""A `noir` room in low key: its background drawn a tone darker than the style draws it, but for the light a window
blind throws across the wall from the side the panel is lit from, where it keeps the style's own tones."""
import hashlib

from .geometry import Box, E, Markup, Point, f, poly

ROOMS = ("office", "cafe", "bedroom", "living_room")   # the backgrounds with a wall for the light to fall on
SLATS = 9              # bars of light, one over the other
LIT = .58              # how much of a bar's pitch is light
NEAR, FAR = .30, .86   # where the light starts and ends across the panel, from the lit side
TOP, DEEP = .06, .60   # where its first bar starts down the panel's near edge, and how deep the bars run
FALL, LEAN = .16, .07  # how far a bar drops across the panel's width, and how far its foot leans away, as shares of it
SASH = .035            # the gap the window's middle bar leaves, as a share of the panel's width


def slats(view: Box, light: str) -> list[list[Point]]:
    """The bars of light on the wall, in two panes, for a panel that shows `view` of the scene (its left, top, right
    and bottom) and is lit from `light`."""
    x0, y0, x1, y1 = view
    w, h = x1 - x0, y1 - y0
    pitch, mid = DEEP*h/SLATS, (NEAR + FAR)/2

    def at(across: float, y: float) -> Point:   # `across`: how far over from the lit side, as a share of the width
        u = across + LEAN*(y - y0)/h
        return (x0 + u*w if light == "left" else x1 - u*w), y + FALL*w*(u - NEAR)
    bars = [(y0 + TOP*h + i*pitch, y0 + TOP*h + (i + LIT)*pitch) for i in range(SLATS)]
    return [[at(a, top), at(b, top), at(b, foot), at(a, foot)]
            for top, foot in bars for a, b in ((NEAR, mid - SASH/2), (mid + SASH/2, FAR))]


def lowkey(dark: Markup, lit: Markup, view: Box, light: str) -> Markup:
    """The room `dark`, and the same room `lit` where the bars of light fall on it. A mask lets the light through, not
    a clip: a clip cuts each shape on its own, and its soft edges let the wall show through a picture hung on it."""
    x0, y0, x1, y1 = view
    bars = (f'maskUnits="userSpaceOnUse" x="{f(x0)}" y="{f(y0)}" width="{f(x1 - x0)}" height="{f(y1 - y0)}">'
            f'<path d="{" ".join(poly(b) for b in slats(view, light))}" fill="#FFFFFF"></path></mask>')
    mid = "slats" + hashlib.sha256(bars.encode()).hexdigest()[:12]   # named by what it draws, for `spec._once`
    return f'{dark}<mask id="{mid}" {bars}' + E("g", lit, mask=f"url(#{mid})")
