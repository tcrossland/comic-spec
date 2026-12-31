"""A suit: `coat: suit` on a person, a jacket to the hip over the `top`, which is its shirt, and trousers of the same
cloth. `figure` measures the body and says where its arms start; each part here is drawn from those numbers.

A sleeve is joined to its shoulder. One line, the yoke's, runs from the neck over the end of each shoulder and round
the top of the sleeve. It is drawn under the arms, so a raised arm covers it, and the cloth inside it is drawn over
the lines that the body and the sleeves would each have there."""
from dataclasses import dataclass
import hashlib
import math
lazy from collections.abc import Sequence

from .geometry import INK, Markup, P, Point, cs, f, halved, hull, markup, poly, sn

LINE = 1.8              # how far a limb's outline stands out from its fill
COLLAR = -78.5          # where the jacket meets the neck
SEAM = -58              # how far down the join of a sleeve and the body goes
SKIRT, HEM = -16, 13    # where the jacket's skirt leaves the body, over the tops of the legs, and its hem
BUTTON = -34            # where the jacket closes, and the point of the V its shirt shows in
CUFF = (9.5, 3)         # a shirt cuff's two edges, back from the middle of the hand
TURN = 14               # degrees round the body between two stripes
STRIPE_W = .8


@dataclass(frozen=True)
class Suit:
    """A suit on a body: its colours, the way the body is turned, and its measures (half-widths, and `r`, half a
    sleeve's width). `roots` are the arms' two shoulders."""
    cloth: str
    shirt: str
    tie: str | None
    stripe: str | None
    lc: str
    yaw: float
    chest: float
    shoulder: float
    waist: float
    hip: float
    hem: float
    neck: float
    r: float
    roots: tuple[Point, Point]

    @property
    def neck_x(self) -> float:
        return self.chest*.5

    @property
    def front_x(self) -> float:
        """Where the middle of the chest is, as the body turns."""
        return 15*sn(self.yaw)

    @property
    def throat_x(self) -> float:
        """Where the middle of the front is at the neck, which stands further back than the chest."""
        return self.neck_x + 5*sn(self.yaw)


def _ring(c: Point, r: float) -> list[Point]:
    return [(c[0] + r*sn(a), c[1] + r*cs(a)) for a in range(0, 360, 12)]


def yoke(s: Suit) -> list[Point]:
    """The cloth over the shoulders: from the neck to the rounded top of each sleeve, or to the body's own corner
    where a turned body's arm starts inside it."""
    at = lambda k: [(s.neck_x + k*(s.neck + 1.5), COLLAR), (s.chest + k*s.shoulder, -68),
                    (s.chest + k*max(s.shoulder - s.r, 2), SEAM)]
    return hull(_ring(s.roots[0], s.r) + _ring(s.roots[1], s.r) + at(-1) + at(1))


def _over(shape: Sequence[Point], x: float) -> float:
    """The top of a convex shape at `x`, or of its nearer end past it."""
    xs = [q[0] for q in shape]
    x = min(max(x, min(xs)), max(xs))
    return min(a[1] + (b[1] - a[1])*((x - a[0])/(b[0] - a[0]) if b[0] != a[0] else 0)
               for a, b in zip(shape, [*shape[1:], shape[0]]) if min(a[0], b[0]) <= x <= max(a[0], b[0]))


def shoulder_line(s: Suit) -> Markup:
    """The yoke's outline, to go under both arms and the body, so that only its outer edge shows."""
    return P(poly(yoke(s)), fill=s.cloth, stroke=s.lc, sw=2*LINE)


def cloth_d(s: Suit, torso: str) -> str:
    """The body's outline and the yoke's as one path, wound the same way, so that a clip takes in both."""
    return torso + " " + poly(yoke(s)[::-1])


def join(s: Suit, root: Point) -> list[Point]:
    """The cloth that covers a sleeve's outline where it lies on the body: the yoke, a little wider than the sleeve."""
    reach = s.r + LINE + .6
    part: Sequence[Point] = yoke(s)
    for at, towards in (((root[0] - reach, 0), (1, 0)), ((root[0] + reach, 0), (-1, 0)), ((0, root[1] - reach), (0, 1))):
        part = halved(part, at, towards)
    return list(part)


def _within(d: str, art: Markup) -> Markup:
    """`art` clipped to the path `d`."""
    cid = "su" + hashlib.md5(f"{d}{art}".encode(), usedforsecurity=False).hexdigest()[:10]
    return (markup(t'<clipPath id="{cid}"><path d="{d}"></path></clipPath>')
            + markup(t'<g clip-path="url(#{cid})">{art}</g>'))


def _round(s: Suit) -> list[float]:
    """Where each stripe is across the body, from -1 to 1 of its half-width, those facing the reader. None runs down
    the middle, where the jacket's own line is."""
    turns = [TURN*(i + .5) for i in range(-13, 13)]
    return [sn(a + s.yaw) for a in turns if cs(a + s.yaw) > .12]


def body_stripes(s: Suit, torso: str) -> Markup:
    """Stripes from the shoulders to the hips, closer together towards the sides as they go round the body."""
    if s.stripe is None:
        return ""
    d = " ".join(f"M{f(s.chest + u*s.shoulder)} -80 V-68 Q{f(s.chest + u*(s.shoulder + 2))} -45 {f(u*s.waist)} -30 "
                 f"L{f(u*s.hip)} .4" for u in _round(s))
    cloth = cloth_d(s, torso)
    return _within(cloth, P(d, stroke=s.stripe, sw=STRIPE_W))


def limb_stripes(pts: Sequence[Point], w: float, stripe: str | None, dark: Point | None = None, n: int = 3) -> Markup:
    """`n` stripes along a sleeve or a trouser leg `w` wide, turning with it at the joint. With `dark`, the way a solid
    shadow falls across it, a stretch keeps only the stripes on its lit side."""
    if stripe is None:
        return ""
    normals = []
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        long = math.hypot(bx - ax, by - ay) or 1
        normals.append(((by - ay)/long, -(bx - ax)/long))
    d = []
    for i, (nx, ny) in enumerate(normals):
        across = -(dark[0]*nx + dark[1]*ny) if dark else 0   # as `figure.stroked` lights it: 1 with the light square on this side
        def end(j: int, off: float) -> str:   # of this stretch, at joint `j`: where the next one's stripe meets it
            mx, my = nx, ny
            if 0 < j < len(normals):
                (ax, ay), (bx, by) = normals[j - 1], normals[j]
                turn = max(1 + ax*bx + ay*by, .01)
                mx, my = (ax + bx)/turn, (ay + by)/turn
                far = max(math.hypot(mx, my)*abs(off)/(.45*w), 1)   # a sharp bend's corner, kept inside the rounded joint
                mx, my = mx/far, my/far
            return f"{f(pts[j][0] + off*mx)} {f(pts[j][1] + off*my)}"
        d += [f"M{end(i, off)} L{end(i + 1, off)}" for off in (w*((k + .5)/n - .5) for k in range(n))
              if off*across >= -w*(1 - abs(across))/2]
    return P(" ".join(d), stroke=stripe, sw=STRIPE_W) if d else ""


def cuff(s: Suit, elbow: Point, hand: Point) -> Markup:
    """The end of the shirt's sleeve, showing past the jacket's."""
    long = math.dist(elbow, hand) or 1
    ux, uy = (hand[0] - elbow[0])/long, (hand[1] - elbow[1])/long
    half = s.r + 1.1   # as wide as the sleeve with its outline, whose round end it covers
    corner = lambda back, k: (hand[0] - ux*back - uy*k*half, hand[1] - uy*back + ux*k*half)
    return P(poly([corner(CUFF[0], -1), corner(CUFF[1], -1), corner(CUFF[1], 1), corner(CUFF[0], 1)]),
             fill=s.shirt, stroke=s.lc, sw=1.5)


def front(s: Suit) -> Markup:
    """The jacket open in a V over the shirt, a lapel down each side of it, and its button. Nothing from behind or
    side on."""
    cY = cs(s.yaw)
    if cY <= .2:
        return ""
    x, top = s.front_x, yoke(s)
    def at(k: int, a: float, y: float) -> Point:   # `a` out from the middle, which leans from the throat to the button
        px = x + (s.throat_x - x)*min((y - BUTTON)/(COLLAR - BUTTON), 1) + k*a*cY
        return px, max(y, _over(top, px) + .4)
    art = P(poly([at(-1, 9, -77), at(0, 0, BUTTON), at(1, 9, -77)]), fill=s.shirt, stroke=s.lc, sw=1.4)
    if s.tie:
        art += P(poly([at(-1, 1.7, -66), at(-1, 3, -50), at(0, 0, BUTTON - 1), at(1, 3, -50), at(1, 1.7, -66)]), fill=s.tie, stroke=s.lc, sw=1.3)
    for k in (-1, 1):
        art += P(poly([at(k, 7, -78), at(k, 12.5, -68.5), at(k, 9.6, -66), at(k, 14, -63.5), at(0, 0, BUTTON)]),
                 fill=s.cloth, stroke=s.lc, sw=1.5)
    return art + P(f"M{f(x + 2.6*cY)} {BUTTON + 5}v.1", stroke=s.lc, sw=2.4)


def seam(s: Suit) -> Markup:
    """The jacket's centre seam from behind, from its collar down to where `skirt` takes it on to the vent."""
    if cs(s.yaw) >= -.2:
        return ""
    x = -s.front_x
    return P(f"M{f(s.neck_x - 5*sn(s.yaw))} -70 Q{f(x)} -55 {f(x)} {SKIRT}", stroke=s.lc, sw=1)


def collar(s: Suit) -> Markup:
    """What shows round the neck, drawn over it: from the front the shirt's collar and the tie's knot; from behind and
    side on a band of shirt over the jacket's collar."""
    cY, x, n = cs(s.yaw), s.neck_x, s.neck
    if cY > .2:
        mid = s.throat_x
        art = "" if s.tie else P(poly([(mid - 5*cY, -69.5), (mid + 5*cY, -69.5), (mid + 3*cY, -60), (mid - 3*cY, -60)]), fill=s.shirt, stroke="none", sw=0)
        art += "".join(P(poly([(x + k*(n + .6), -79), (mid + k*.8, -69), (mid + k*(1 + 5.5*cY), -62.5), (x + k*(n + 3), -73)]),
                        fill=s.shirt, stroke=s.lc, sw=1.4) for k in (-1, 1))
        if s.tie:
            art += P(poly([(mid - 2.6, -70.5), (mid + 2.6, -70.5), (mid + 1.6, -64), (mid - 1.6, -64)]), fill=s.tie, stroke=s.lc, sw=1.3)
        return art
    back = -1 if sn(s.yaw) > 0 else 1
    if cY >= -.2:   # side on: high at the nape, low at the throat
        band = [(x + back*(n + 1), -82), (x - back*(n + .8), -77), (x - back*(n + 1), -70), (x + back*(n + 1), -75)]
        fold = [(x + back*(n + 1.6), -78), (x - back*(n + 1.5), -72.5), (x - back*(n + 3), -66), (x + back*(n + 5), -69)]
        return P(poly(band), fill=s.shirt, stroke=s.lc, sw=1.4) + P(poly(fold), fill=s.cloth, stroke=s.lc, sw=1.6)
    band_d = f"M{f(x - n - 1.4)} -83 V-74 H{f(x + n + 1.4)} V-83Z"
    fold_d = (f"M{f(x - n - 2)} -78 Q{f(x)} -73 {f(x + n + 2)} -78 L{f(x + n + 6)} -71.5 "
              f"Q{f(x)} -63.5 {f(x - n - 6)} -71.5Z")
    return P(band_d, fill=s.shirt, stroke=s.lc, sw=1.4) + P(fold_d, fill=s.cloth, stroke=s.lc, sw=1.7)


def skirt_pts(s: Suit) -> list[Point]:
    """The jacket below the waist: over the hips to its hem, swinging a little to the back as the body turns."""
    side = s.waist + (s.hip - s.waist)*(SKIRT + 30)/32
    back = (-1.5 if sn(s.yaw) > 0 else 1.5)*abs(sn(s.yaw))
    return [(-side, SKIRT), (-s.hem, 2), (-s.hem - 1.2 + back, HEM), (s.hem + 1.2 + back, HEM), (s.hem, 2), (side, SKIRT)]


def skirt(s: Suit, shaded: Markup, trousers: str) -> Markup:
    """The jacket's skirt over the tops of the legs, with `shaded`, its shadow; from the front its edges part below
    the button over the `trousers`, and from behind a vent opens at the middle."""
    pts, cY = skirt_pts(s), cs(s.yaw)
    top, hip, foot = pts[5][0], pts[4][0], pts[3][0]
    swing = (pts[2][0] + pts[3][0])/2
    edge = "M" + " L".join(f"{f(x)} {f(y)}" for x, y in pts)
    under = [(-top, SKIRT + .5), *pts[1:5], (top, SKIRT + .5)]   # just inside the edge, so no line of cloth shows along it in shadow
    art = P(poly(under), fill=s.cloth, stroke="none", sw=0)
    if s.stripe:
        art += P(" ".join(f"M{f(u*top)} {SKIRT + .9:g} L{f(u*hip)} 2 L{f(u*(foot - swing) + swing)} {HEM - 1}" for u in _round(s)), stroke=s.stripe, sw=STRIPE_W)
    art += shaded + P(edge, stroke=s.lc, sw=2)
    if cY > .2:
        x, w = s.front_x, 5*cY
        part = f"M{f(x - w)} {HEM} Q{f(x - .5)} 9 {f(x)} 0 Q{f(x + .5)} 9 {f(x + w)} {HEM}"
        art += P(part + "Z", fill=trousers, stroke="none", sw=0) + P(part, stroke=s.lc, sw=1.6) + P(f"M{f(x)} {SKIRT} V0", stroke=s.lc, sw=1.6)
    elif cY < -.2:
        x = -s.front_x
        art += P(f"M{f(x)} {SKIRT} V-2", stroke=s.lc, sw=1) + P(f"M{f(x)} -2 L{f(x - 1)} {HEM} M{f(x)} -2 L{f(x + 1.6)} {HEM}", stroke=s.lc, sw=1.5)
    return art


def joined(s: Suit, root: Point, dark: Point | None, solid: bool) -> Markup:
    """`join` painted: the cloth, or ink on the side `dark` points to under a solid shadow."""
    inky = solid and dark is not None and (root[0] - s.chest)*dark[0] > 0
    return P(poly(join(s, root)), fill=INK if inky else s.cloth, stroke="none", sw=0)


def collar_over(s: Suit, root: Point, upper: float) -> Markup:
    """The part of the collar that a near sleeve covers, drawn again over it. Nothing when the arm, its `upper` part at
    that angle, is raised: it passes in front of the neck."""
    return _within(poly(join(s, root)), collar(s)) if cs(upper) > 0 else ""
