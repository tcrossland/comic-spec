"""A foundry: the `foundry` background (a dim hall with girders overhead, a ladle on a crane and a pool of molten
metal set into the floor) and the `molten` prop, the pool's surface for a panel's `over:`, which hides whatever is
drawn below it. Scene space is ~620 x 460, ground at y=425."""
from .geometry import INK, Markup, E, P, f, markup

GROUND = 425
LEFT, RIGHT = -400, 1020   # wide enough for very wide panels
BACK = 340                 # where the floor meets the back wall
# how far the pool and floor run down: past the bottom of a panel up to 400 high at zoom .2 with its camera on the
# ground, which shows the scene down to GROUND + 200/.2
BOTTOM = GROUND + 2000
STEEL, DARK_STEEL = "#4A4440", "#2E2A27"
# the metal: its body, the bright band under the surface, the hottest streak, and the crust that floats on it
METAL, BRIGHT, WHITE_HOT, CRUST = "#E8641E", "#FFB347", "#FFE9A8", "#A8401A"
GLOW = "#F2782A"


def _wave(x1: float, x2: float, y: float, depth: float) -> str:
    """Path commands for a low wave from (x1, y) to (x2, y): crests rising `depth` above y, troughs at y. Every
    point and control point lies at or above y, so the curve never dips below it."""
    n = max(2, round((x2 - x1)/45))
    seg = (x2 - x1)/n
    return " ".join(f"Q{f(x1 + (i + .5)*seg)} {f(y - 2*depth)} {f(x1 + (i + 1)*seg)} {f(y)}" for i in range(n))


def _surface(x: float, w: float, top: float) -> Markup:
    """The pool itself: a molten body from its surface at `top` down past the panel, a bright band and a hot
    streak just under the surface, and crust floating on it."""
    x1, x2 = x - w/2, x + w/2
    body = P(f"M{f(x1)} {BOTTOM} L{f(x1)} {f(top)} {_wave(x1, x2, top, 2.5)} L{f(x2)} {BOTTOM}Z", fill=METAL, sw=2.4)
    inset = min(10, w/4)
    b1, b2 = x1 + inset, x2 - inset
    band = (P(f"M{f(b1)} {f(top + 3)} {_wave(b1, b2, top + 3, 2)} L{f(b2)} {f(top + 15)} L{f(b1)} {f(top + 15)}Z",
              fill=BRIGHT, stroke="none", sw=0)
            + P(f"M{f(b1 + w*.08)} {f(top + 7)} H{f(b2 - w*.3)}", stroke=WHITE_HOT, sw=2.4))
    ripple = markup(t'<g>{band}<animateTransform attributeName="transform" type="translate" '
                    t'values="0 0;{f(inset/2)} 0;0 0;{f(-inset/2)} 0;0 0" dur="4s" fill="freeze"/></g>')
    crust = "".join(E("ellipse", cx=f(x1 + w*u), cy=f(top + d), rx=f(min(22, w*.07)), ry=f(3 + d/20), fill=CRUST,
                      opacity=".75") for u, d in ((.2, 26), (.47, 44), (.74, 30), (.9, 58), (.33, 70)))
    return body + ripple + crust


def _glow(x: float, w: float, top: float) -> Markup:
    """Heat over the surface: a glow that swells twice and settles, and shimmer rising from it. It is drawn over
    what stands in the pool, faintly, and stops within 4 s."""
    pulse = '<animate attributeName="opacity" values=".3;.5;.3;.5;.3" dur="4s" fill="freeze"/>'
    rx = w/2 + 24   # the upper half of an ellipse, so none of it falls beside the pool below its surface
    halo = E("path", pulse, d=f"M{f(x - rx)} {f(top)} A{f(rx)} 34 0 0 1 {f(x + rx)} {f(top)}Z", fill=BRIGHT,
             opacity=".3")
    shimmer = "".join(P(f"M{f(x - w/2 + w*u)} {f(top - 10)} q4 -9 0 -18 q-4 -9 0 -18", stroke=WHITE_HOT, sw=1.6,
                        opacity=".55") for u in (.15, .4, .65, .88))
    return halo + shimmer


def molten(x: float = 310, w: float = 360, top: float = 380, glow: bool = True) -> Markup:
    """A pool of molten metal seen from its side, for a panel's `over:`: its surface a low wave at `top`, from
    x - w/2 to x + w/2, the metal running down past the panel. A figure drawn behind it is hidden below `top`, so
    lowering the figure sinks it. glow: heat over the surface, a glow that pulses and settles within 4 s."""
    if not w > 0:
        raise ValueError(f"molten: w must be above 0, not {w}")
    return (_glow(x, w, top) if glow else "") + _surface(x, w, top)


def _girders() -> Markup:
    """A truss across the roof: two chords with braces zigzagging between them, from wall to wall."""
    chords = "".join(E("rect", x=LEFT, y=y, width=RIGHT - LEFT, height=9, fill=DARK_STEEL, stroke=INK, stroke_width=2)
                     for y in (28, 70))
    d = " ".join(f"M{x} 37 L{x + 40} 70 L{x + 80} 37" for x in range(LEFT, RIGHT - 79, 80))
    return P(d, stroke=DARK_STEEL, sw=5) + P(d, sw=1.2) + chords


def _hall() -> Markup:
    """The back wall: columns holding up the truss, and high, grimy windows between them."""
    cols = range(-300, RIGHT, 240)
    windows = "".join(E("rect", x=c + 50, y=100, width=140, height=70, fill="#3D3A44", stroke=INK, stroke_width=2)
                      + P(f"M{c + 50} 135 h140 M{c + 97} 100 v70 M{c + 143} 100 v70", stroke=DARK_STEEL, sw=2)
                      for c in cols if c + 190 <= RIGHT)
    columns = "".join(E("rect", x=c - 11, y=79, width=22, height=BACK - 79, fill=STEEL, stroke=INK, stroke_width=2)
                      + P(f"M{c - 11} 79 h22 M{c} 79 V{BACK}", stroke=DARK_STEEL, sw=1.4) for c in cols)
    return windows + columns


def _ladle(x: float, y: float) -> Markup:
    """A ladle hanging from the truss on a crane's hook, tipped a little, its rim aglow with metal."""
    cable = P(f"M{f(x - 6)} 70 V{f(y - 64)} M{f(x + 6)} 70 V{f(y - 64)}", stroke="#6A625A", sw=2)
    block = E("rect", x=f(x - 14), y=f(y - 70), width=28, height=20, rx=4, fill="#C9A23A", stroke=INK, stroke_width=2)
    hook = P(f"M{f(x)} {f(y - 50)} v12 q0 10 -9 10 q-7 0 -7 -7", sw=3)
    bail = P(f"M{f(x - 50)} {f(y + 14)} L{f(x - 30)} {f(y - 30)} H{f(x + 30)} L{f(x + 50)} {f(y + 14)}",
             stroke=DARK_STEEL, sw=6) + P(f"M{f(x - 30)} {f(y - 30)} H{f(x + 30)}", sw=1.4)
    bucket = (E("ellipse", cx=f(x), cy=f(y), rx=60, ry=26, fill=GLOW, opacity=".25")
              + P(f"M{f(x - 46)} {f(y)} L{f(x - 36)} {f(y + 80)} Q{f(x)} {f(y + 92)} {f(x + 36)} {f(y + 80)} "
                  f"L{f(x + 46)} {f(y)}Z", fill=STEEL, sw=2.4)
              + E("ellipse", cx=f(x), cy=f(y), rx=46, ry=9, fill=METAL, stroke=INK, stroke_width=2.2)
              + E("ellipse", cx=f(x - 6), cy=f(y - 1), rx=26, ry=4, fill=BRIGHT)
              + P(f"M{f(x - 42)} {f(y + 30)} L{f(x + 42)} {f(y + 30)} M{f(x - 39)} {f(y + 56)} L{f(x + 39)} {f(y + 56)}",
                  stroke=DARK_STEEL, sw=3)
              + "".join(E("circle", cx=f(x + d*48), cy=f(y + 14), r=6, fill=DARK_STEEL, stroke=INK, stroke_width=1.6)
                        for d in (-1, 1)))
    return cable + block + hook + markup(t'<g transform="rotate(-10 {f(x)} {f(y)})">{bail}{bucket}</g>')


def _floor_line(x: float, far: float) -> str:
    """A floor plate's seam from (x, BACK) towards the reader, splayed from the middle, cut where it leaves the hall."""
    ex = x + (x - 310)*.8
    t = (RIGHT - x)/(ex - x) if ex > RIGHT else (LEFT - x)/(ex - x) if ex < LEFT else 1.0
    return f"M{f(x)} {BACK} L{f(x + (ex - x)*t)} {f(BACK + (far - BACK)*t)}"


def foundry(pool: bool = True, pool_x: float = 310, pool_w: float = 360, pool_top: float = 380,
            ladle: bool = True) -> Markup:
    """A dim foundry: a truss overhead, columns and high windows on the back wall, a steel floor, and a pool of
    molten metal set into the floor whose glow lights the hall. The pool has its surface at pool_top across pool_x
    and pool_w; put a `molten` prop with the same x, w and top in `over` to sink a figure in it. ladle: a ladle
    hangs from the truss on a crane's hook, behind the pool."""
    if not pool_w > 0:
        raise ValueError(f"foundry: pool_w must be above 0, not {pool_w}")
    s = [E("rect", x=LEFT, y=-200, width=RIGHT - LEFT, height=BACK + 200, fill="#2B2422"), _hall(), _girders()]
    s.append(E("rect", x=LEFT, y=BACK, width=RIGHT - LEFT, height=BOTTOM - BACK, fill="#3A332E")
             + P(" ".join(_floor_line(x, GROUND + 100) for x in range(LEFT, RIGHT, 60)), stroke="#2B2624", sw=1.4)
             + P(" ".join(f"M{LEFT} {y} H{RIGHT}" for y in (362, 392, 430)), stroke="#2B2624", sw=1.4)
             + P(f"M{LEFT} {BACK} H{RIGHT}", sw=2.2))
    if ladle:
        s.append(_ladle(pool_x + pool_w*.42, 190))
    if pool:   # the glow it casts on the hall, then the pool with a kerb round it
        s.append("".join(E("ellipse", cx=f(pool_x), cy=f(pool_top), rx=f(pool_w*k), ry=f(240*k), fill=GLOW,
                           opacity=".05") for k in (1.3, 1.15, 1, .88, .76, .65, .55)))
        x1 = pool_x - pool_w/2
        s.append(E("rect", x=f(x1 - 12), y=f(pool_top - 12), width=f(pool_w + 24), height=f(BOTTOM - pool_top + 12),
                   fill=STEEL, stroke=INK, stroke_width=2.2)
                 + P(" ".join(f"M{f(x1 - 12 + 14*i)} {f(pool_top - 12)} l8 12" for i in range(int((pool_w + 24)/14))),
                     stroke="#C9A23A", sw=3)
                 + _surface(pool_x, pool_w, pool_top))
    return "".join(s)
