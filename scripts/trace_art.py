"""Trace a public-domain artwork to vector paths, for a source such as `greatwave`'s `source: trace`.

A woodblock print is laid down block by block, so it is traced block by block: the scan is smoothed and mapped to
the print's own few colours, each colour's area is outlined in cubic Béziers, and the key block (the line) is found
apart, as the pixels darker than their neighbourhood, and laid on top. The result is a JSON file of named layers in
`src/comicspec/art/`, which the renderer reads; nothing is traced when a strip renders.

    .venv/bin/python scripts/trace_art.py great-wave            # download the original, trace, write the JSON
    .venv/bin/python scripts/trace_art.py great-wave --source ~/Downloads/DP130155.jpg
    .venv/bin/python scripts/trace_art.py great-wave --check    # trace again and compare with the committed files
    .venv/bin/python scripts/trace_art.py great-wave --budget 200 -o /tmp/wave.json   # the finest under 200 KB

An artwork is traced at three levels of detail, `low`, `medium` and `high`, a file each
(`great-wave.low.trace.json`), which a spec picks between with `detail`.

It needs ImageMagick 7 (`magick`) for the smoothing and the colour mapping; the tracing is plain Python. The
original is refused unless its SHA-256 is the one its entry below names.
"""
import argparse
import dataclasses
import hashlib
import json
import math
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ART = ROOT / "src" / "comicspec" / "art"

type Point = tuple[float, float]
type Corner = tuple[int, int]                     # a pixel's corner, on the pixel grid
type Cubic = tuple[Point, Point, Point, Point]
type Box = tuple[float, float, float, float]      # x0, y0, x1, y1, in the artwork's frame
type Rows = Sequence[bytes | bytearray]           # one value per pixel, a row at a time


@dataclass(frozen=True)
class Artwork:
    """What to trace and how. Sizes named `*_width` are the widths the original is worked at, in pixels; boxes
    are in the frame the paths are written in."""
    name: str
    url: str
    sha256: str
    frame: tuple[int, int]                        # the size the renderer draws it at; boxes are in this frame
    palette: tuple[tuple[str, str], ...]          # the blocks' names and colours; the first is the paper
    line: str | None = None                       # the key block's colour; None for a work with no line
    corners: tuple[Point, Point, Point, Point] | None = None   # a photograph taken at an angle: the picture's
    #                                               corners in it, clockwise from the top left
    levelled: tuple[float, float] | None = None   # a photograph through glass: its black and white points, in percent
    saturation: float = 100                       # and its colour brought back up, in percent
    spray: str | None = None                      # the colour of the light flecks laid over the dark blocks
    spray_over: tuple[str, ...] = ()              # the blocks a fleck may lie on
    levels: Mapping[str, Mapping[str, float]] = field(default_factory=dict)   # each level of detail's settings
    only: Mapping[str, tuple[Box, ...]] = field(default_factory=dict)   # a block kept to these boxes
    fills_width: int = 1200
    key_width: int = 2400
    median: int = 7                               # the smoothing before the colours are mapped, in pixels
    mode: int = 7                                 # and after, on the mapped colours, to clear fringes
    key_smooth: int = 0                           # a smoothing before the line is looked for: a painting's cracks
    key_window: int = 25                          # the neighbourhood a line is darker than
    key_threshold: float = 9                      # by this much, in percent of full scale
    spray_threshold: float = 9
    tolerance: float = 1.5                        # how far a curve may stray from the pixels' edge, in pixels
    key_tolerance: float = 1.5
    min_area: float = 12                          # a block's patch smaller than this is dropped, in pixels
    key_min_area: float = 24
    spray_min_area: float = 24
    grid: int = 2                                 # path units to one unit of the frame: whole numbers, half a
    decimals: int = 0                             # unit fine, are shorter than tenths


ARTWORKS = {a.name: a for a in (
    Artwork(
        name="great-wave",
        url="https://images.metmuseum.org/CRDImages/as/original/DP130155.jpg",
        sha256="cbb9988f2f18b9180a1cc0cf5dbb0e3bbf8f2e85d17930cf6ca9ab36fac36303",
        frame=(800, 538),
        palette=(("paper", "#F8F1DE"), ("sky", "#F3E3C4"), ("pale", "#D6DED1"), ("wood", "#E1B597"),
                 ("haze", "#C4C2B4"), ("dusk", "#A3A59E"), ("dark", "#828787"), ("mid", "#436A88"),
                 ("deep", "#284462")),
        line="#26324A",
        spray="#F8F1DE",
        spray_over=("mid", "deep"),
        # the sheet's top left corner is stained: no boat's wood up there, and no haze
        only={"wood": ((0, 230, 800, 538),), "haze": ((130, 0, 800, 538), (0, 200, 130, 538))},
        spray_threshold=12,
        levels={
            "low": dict(grid=1, tolerance=3.5, min_area=120, key_tolerance=5, key_min_area=160, spray_min_area=200),
            "medium": dict(tolerance=2.5, min_area=60, key_tolerance=3.5, key_min_area=90, spray_min_area=90),
            "high": dict(tolerance=1.5, min_area=30, key_tolerance=2.5, key_min_area=50, spray_min_area=40),
        },
    ),
    Artwork(
        name="mona-lisa",
        # Wikimedia Commons' 1,920 px rendering of the C2RMF reproduction; the original is 90 MB
        url="https://upload.wikimedia.org/wikipedia/commons/thumb/e/ec/"
            "Mona_Lisa%2C_by_Leonardo_da_Vinci%2C_from_C2RMF_retouched.jpg/"
            "1920px-Mona_Lisa%2C_by_Leonardo_da_Vinci%2C_from_C2RMF_retouched.jpg",
        sha256="276868845c54914913c965b208eec75db55c1675489e563852f155c5db58b536",
        frame=(400, 596),
        # a painting has no blocks: these are ten of its tones, and each layer is a tone and all the darker ones.
        # The line is what a woodblock's key block would carry: the eyes, the nose, the mouth, the fingers
        palette=(("light", "#DBB75C"), ("flesh", "#A79B5C"), ("ochre", "#9A7033"), ("sage", "#818956"),
                 ("moss", "#677249"), ("umber", "#744A29"), ("olive", "#4F533E"), ("earth", "#4E332A"),
                 ("shadow", "#322028"), ("dark", "#191021")),
        line="#191021",
        fills_width=1200, median=5, mode=3,
        key_width=1600, key_smooth=5, key_window=31, key_threshold=6,   # smoothed first: the varnish is cracked
        levels={
            "low": dict(grid=1, tolerance=3.5, min_area=160, key_tolerance=5, key_min_area=160),
            "medium": dict(tolerance=2.5, min_area=80, key_tolerance=3.5, key_min_area=100),
            "high": dict(tolerance=1.5, min_area=30, key_tolerance=2.5, key_min_area=70),
        },
    ),
    Artwork(
        name="pop-mona",
        # a photograph of a framed print behind glass, which isn't published: there is nothing to download
        url="",
        sha256="f853146df19f1cf656dacfea0743bac6f48bf25d7563b9c62125609aa45c3252",
        frame=(400, 510),
        corners=((198, 301), (971, 292), (976, 1285), (200, 1287)),
        levelled=(14, 90), saturation=135,   # the glass lays a haze over the print's blacks
        # a print in flat colours over a collage: fourteen of its inks, and the black line on top
        palette=(("paper", "#E8CFA8"), ("pale", "#C9C6BC"), ("yellow", "#F2C81E"), ("ochre", "#C99A4A"),
                 ("sky", "#6FB4D6"), ("orange", "#E08A2A"), ("grey", "#8A857C"), ("green", "#5E9A58"),
                 ("red", "#C8372D"), ("blue", "#2E6FA8"), ("brown", "#7A4A2A"), ("slate", "#55504A"),
                 ("umber", "#4A2418"), ("black", "#1A1410")),
        line="#1A1410",
        fills_width=800, median=5, mode=5,
        key_width=800, key_smooth=3, key_window=25, key_threshold=10,
        levels={
            "low": dict(grid=1, tolerance=3.5, min_area=120, key_tolerance=4, key_min_area=120),
            "medium": dict(tolerance=2.5, min_area=50, key_tolerance=2.5, key_min_area=60),
            "high": dict(tolerance=1.5, min_area=20, key_tolerance=1.5, key_min_area=30),
        },
    ),
)}
LEVELS = ("low", "medium", "high")


def at_level(art: Artwork, level: str) -> Artwork:
    """The artwork with a level of detail's settings."""
    return dataclasses.replace(art, **art.levels[level])   # type: ignore[arg-type]


def coarser(art: Artwork, by: float) -> Artwork:
    """The artwork traced `by` times as loosely: curves may stray that much further, and patches must be that
    much bigger each way to be kept."""
    return dataclasses.replace(
        art, tolerance=art.tolerance*by, key_tolerance=art.key_tolerance*by, min_area=art.min_area*by*by,
        key_min_area=art.key_min_area*by*by, spray_min_area=art.spray_min_area*by*by)


# ---------------- outlines: the boundary of a set of pixels ----------------

def loops(rows: Rows, level: int) -> list[list[Corner]]:
    """The closed boundaries of the pixels valued `level` or more, each a list of pixel corners with those pixels
    on its right: clockwise round a patch, anticlockwise round a hole. Patches that touch only at a corner come
    out as separate loops, and holes that touch only at a corner as one."""
    h, w = len(rows), len(rows[0]) if rows else 0
    after: dict[Corner, list[Corner]] = {}
    blank = bytes(w)
    for y in range(h):
        row, up, down = rows[y], rows[y - 1] if y else blank, rows[y + 1] if y < h - 1 else blank
        for x in range(w):
            if row[x] < level:
                continue
            if up[x] < level:
                after.setdefault((x, y), []).append((x + 1, y))
            if down[x] < level:
                after.setdefault((x + 1, y + 1), []).append((x, y + 1))
            if x == 0 or row[x - 1] < level:
                after.setdefault((x, y + 1), []).append((x, y))
            if x == w - 1 or row[x + 1] < level:
                after.setdefault((x + 1, y), []).append((x + 1, y + 1))
    out = []
    while after:
        start = next(iter(after))
        ends = after[start]
        a, b = start, ends.pop()
        if not ends:
            del after[start]
        loop = [a]
        while b != start:
            loop.append(b)
            ends = after[b]
            if len(ends) == 1:
                c = ends[0]
                del after[b]
            else:   # two patches meet at this corner: turn right, back round the patch this loop is on
                dx, dy = b[0] - a[0], b[1] - a[1]
                c = max(ends, key=lambda e: dx*(e[1] - b[1]) - dy*(e[0] - b[0]))
                ends.remove(c)
            a, b = b, c
        out.append(loop)
    return out


def area(loop: Sequence[Point] | Sequence[Corner]) -> float:
    """A closed polygon's signed area: positive when it runs clockwise on the page, y down."""
    return sum(a[0]*b[1] - b[0]*a[1] for a, b in zip(loop, [*loop[1:], loop[0]]))/2


def midpoints(loop: Sequence[Corner]) -> list[Point]:
    """The middle of each edge of a loop: the staircase of pixel edges becomes a run of diagonals."""
    return [((a[0] + b[0])/2, (a[1] + b[1])/2) for a, b in zip(loop, [*loop[1:], loop[0]])]


def _simplify(pts: Sequence[Point], lo: int, hi: int, eps: float, keep: set[int]) -> None:
    """Douglas-Peucker on pts[lo..hi]: add to `keep` the points further than eps from the line kept so far."""
    stack = [(lo, hi)]
    while stack:
        lo, hi = stack.pop()
        (ax, ay), (bx, by) = pts[lo], pts[hi]
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy) or 1
        worst, at = eps, -1
        for i in range(lo + 1, hi):
            d = abs((pts[i][0] - ax)*dy - (pts[i][1] - ay)*dx)/length
            if d > worst:
                worst, at = d, i
        if at >= 0:
            keep.add(at)
            stack += [(lo, at), (at, hi)]


def corners(pts: Sequence[Point], eps: float = 1.3, angle: float = 55) -> list[int]:
    """The indices at which a closed outline turns by more than `angle` degrees, judged on its Douglas-Peucker
    skeleton so that the pixels' own steps don't count."""
    n = len(pts)
    far = max(range(n), key=lambda i: math.dist(pts[i], pts[0]))
    keep = {0, far}
    _simplify(pts, 0, far, eps, keep)
    _simplify([*pts, pts[0]], far, n, eps, keep)
    kept = sorted(k % n for k in keep)
    out = []
    for j, k in enumerate(kept):
        a, b, c = pts[kept[j - 1]], pts[k], pts[kept[(j + 1) % len(kept)]]
        ux, uy, vx, vy = b[0] - a[0], b[1] - a[1], c[0] - b[0], c[1] - b[1]
        lu, lv = math.hypot(ux, uy), math.hypot(vx, vy)
        if lu and lv and math.degrees(math.acos(max(-1.0, min(1.0, (ux*vx + uy*vy)/(lu*lv))))) > angle:
            out.append(k)
    return out


# ---------------- curves: Schneider's fit of cubic Béziers to points (Graphics Gems, 1990) ----------------

TANGENT = 5   # a run's direction at a point is taken to the point this many along: nearer ones follow the pixels' steps

def _unit(x: float, y: float) -> Point:
    length = math.hypot(x, y) or 1
    return x/length, y/length


def bezier(c: Cubic, t: float) -> Point:
    s = 1 - t
    a, b, d, e = s*s*s, 3*s*s*t, 3*s*t*t, t*t*t
    return (a*c[0][0] + b*c[1][0] + d*c[2][0] + e*c[3][0], a*c[0][1] + b*c[1][1] + d*c[2][1] + e*c[3][1])


def _least_squares(pts: Sequence[Point], u: Sequence[float], t1: Point, t2: Point) -> Cubic:
    """The cubic from the first point to the last, leaving along t1 and arriving against t2, that best fits the
    points at parameters u."""
    p0, p3 = pts[0], pts[-1]
    c00 = c01 = c11 = x0 = x1 = 0.0
    for p, t in zip(pts, u):
        s = 1 - t
        b0, b1, b2, b3 = s*s*s, 3*s*s*t, 3*s*t*t, t*t*t
        a1x, a1y, a2x, a2y = t1[0]*b1, t1[1]*b1, t2[0]*b2, t2[1]*b2
        c00 += a1x*a1x + a1y*a1y
        c01 += a1x*a2x + a1y*a2y
        c11 += a2x*a2x + a2y*a2y
        tx = p[0] - (p0[0]*(b0 + b1) + p3[0]*(b2 + b3))
        ty = p[1] - (p0[1]*(b0 + b1) + p3[1]*(b2 + b3))
        x0 += a1x*tx + a1y*ty
        x1 += a2x*tx + a2y*ty
    det = c00*c11 - c01*c01
    chord = math.dist(p0, p3)
    left = right = 0.0
    if abs(det) > 1e-12:
        left, right = (x0*c11 - x1*c01)/det, (c00*x1 - c01*x0)/det
    if left < 1e-6*chord or right < 1e-6*chord or left > 4*chord or right > 4*chord:
        left = right = chord/3   # the fit ran away (a near-straight or looping run): fall back to an even curve
    return p0, (p0[0] + t1[0]*left, p0[1] + t1[1]*left), (p3[0] + t2[0]*right, p3[1] + t2[1]*right), p3


def _by_chord(pts: Sequence[Point]) -> list[float]:
    u = [0.0]
    for a, b in zip(pts, pts[1:]):
        u.append(u[-1] + math.dist(a, b))
    return [x/(u[-1] or 1) for x in u]


def _worst(pts: Sequence[Point], c: Cubic, u: Sequence[float]) -> tuple[float, int]:
    """The largest squared distance from a point to the curve at its parameter, and that point's index."""
    worst, at = 0.0, len(pts)//2
    for i, (p, t) in enumerate(zip(pts, u)):
        q = bezier(c, t)
        d = (q[0] - p[0])**2 + (q[1] - p[1])**2
        if d > worst:
            worst, at = d, i
    return worst, at


def _reparameterise(pts: Sequence[Point], c: Cubic, u: Sequence[float]) -> list[float]:
    """Each parameter moved one Newton step towards its point's nearest place on the curve."""
    d1 = [(3*(c[i + 1][0] - c[i][0]), 3*(c[i + 1][1] - c[i][1])) for i in range(3)]
    d2 = [(2*(d1[i + 1][0] - d1[i][0]), 2*(d1[i + 1][1] - d1[i][1])) for i in range(2)]
    out = []
    for p, t in zip(pts, u):
        q, s = bezier(c, t), 1 - t
        q1 = (s*s*d1[0][0] + 2*s*t*d1[1][0] + t*t*d1[2][0], s*s*d1[0][1] + 2*s*t*d1[1][1] + t*t*d1[2][1])
        q2 = (s*d2[0][0] + t*d2[1][0], s*d2[0][1] + t*d2[1][1])
        num = (q[0] - p[0])*q1[0] + (q[1] - p[1])*q1[1]
        den = q1[0]**2 + q1[1]**2 + (q[0] - p[0])*q2[0] + (q[1] - p[1])*q2[1]
        out.append(min(1.0, max(0.0, t - num/den)) if abs(den) > 1e-12 else t)
    return out


def fit(pts: Sequence[Point], t1: Point, t2: Point, tolerance: float) -> list[Cubic]:
    """Cubics through a run of points, from its first to its last, leaving along t1 and arriving against t2,
    none straying more than `tolerance` from the points."""
    out: list[Cubic] = []
    err = tolerance*tolerance
    stack = [(list(pts), t1, t2)]
    while stack:
        run, a, b = stack.pop()
        if len(run) == 2:
            d = math.dist(run[0], run[1])/3
            out.append((run[0], (run[0][0] + a[0]*d, run[0][1] + a[1]*d),
                        (run[1][0] + b[0]*d, run[1][1] + b[1]*d), run[1]))
            continue
        u = _by_chord(run)
        c = _least_squares(run, u, a, b)
        e, at = _worst(run, c, u)
        tries = 4 if e < err*16 else 0
        while e >= err and tries:
            u = _reparameterise(run, c, u)
            c = _least_squares(run, u, a, b)
            e, at = _worst(run, c, u)
            tries -= 1
        if e < err:
            out.append(c)
            continue
        at = max(1, min(len(run) - 2, at))
        k = min(TANGENT, at, len(run) - 1 - at)
        tc = _unit(run[at - k][0] - run[at + k][0], run[at - k][1] - run[at + k][1])
        stack.append((run[at:], (-tc[0], -tc[1]), b))   # pushed first, so the earlier half comes out first
        stack.append((run[:at + 1], a, tc))
    return out


def _end_tangent(pts: Sequence[Point], last: bool = False) -> Point:
    k = min(TANGENT, len(pts) - 1)
    a, b = (pts[-1], pts[-1 - k]) if last else (pts[0], pts[k])
    return _unit(b[0] - a[0], b[1] - a[1])


def outline(loop: Sequence[Corner], tolerance: float) -> list[Cubic]:
    """A closed loop of pixel corners as cubics, end to end: sharp where the loop turns a corner, smooth between."""
    pts = midpoints(loop)
    n = len(pts)
    if n <= 2*TANGENT:
        return [(p, p, q, q) for p, q in zip(pts, [*pts[1:], pts[0]])]
    at = corners(pts)
    if not at:   # smooth all the way round: one run from the first point back to it, with one tangent there
        t = _unit(pts[TANGENT][0] - pts[-TANGENT][0], pts[TANGENT][1] - pts[-TANGENT][1])
        return fit([*pts, pts[0]], t, (-t[0], -t[1]), tolerance)
    out = []
    for a, b in zip(at, [*at[1:], at[0] + n]):
        run = [pts[i % n] for i in range(a, b + 1)]
        out += fit(run, _end_tangent(run), _end_tangent(run, last=True), tolerance)
    return out


# ---------------- path data ----------------

def _number(units: int, decimals: int) -> str:
    """A whole number of 10**-decimals as the shortest SVG number: `-.5`, `12`, `3.2`."""
    if not decimals or not units:
        return str(units)
    s = f"{abs(units)/10**decimals:.{decimals}f}".rstrip("0").rstrip(".")
    return ("-" if units < 0 else "") + (s[1:] if s.startswith("0.") else s)


def _joined(numbers: Sequence[str]) -> str:
    """Numbers set side by side, a space only where the next has no minus sign to part them."""
    return "".join(n if i == 0 or n.startswith("-") else " " + n for i, n in enumerate(numbers))


def path_data(curves: Sequence[Cubic], sx: float = 1, sy: float = 1, decimals: int = 1) -> str:
    """One closed subpath, `M` then relative `c` segments then `z`, scaled by (sx, sy) and rounded to
    `decimals` places. Each segment starts where the last one's rounded end fell, so rounding doesn't drift."""
    k = 10**decimals
    snap = lambda p: (round(p[0]*sx*k), round(p[1]*sy*k))
    x, y = snap(curves[0][0])
    out = ["M" + _joined([_number(x, decimals), _number(y, decimals)])]
    for c in curves:
        nums = []
        for p in c[1:]:
            px, py = snap(p)
            nums += [_number(px - x, decimals), _number(py - y, decimals)]
        x, y = snap(c[3])
        out.append("c" + _joined(nums))
    return "".join(out) + "z"


def trace(rows: Rows, level: int, tolerance: float, min_area: float, sx: float = 1, sy: float = 1,
          decimals: int = 1) -> str:
    """The path data of the pixels valued `level` or more: a subpath per patch and per hole, patches and holes
    under `min_area` pixels left out. Fill it with `fill-rule="evenodd"`."""
    return "".join(path_data(outline(loop, tolerance), sx, sy, decimals)
                   for loop in loops(rows, level) if abs(area(loop)) >= min_area)


# ---------------- pixels: ImageMagick's part ----------------

def read_ppm(data: bytes) -> tuple[int, int, bytes]:
    """A binary PPM's width, height and pixels, three bytes each."""
    parts: list[bytes] = []
    i = 0
    while len(parts) < 4:
        while data[i:i + 1].isspace() or data[i:i + 1] == b"#":   # a comment runs to the end of its line
            i = data.find(b"\n", i) + 1 or len(data) if data[i:i + 1] == b"#" else i + 1
        j = i
        while j < len(data) and not data[j:j + 1].isspace():
            j += 1
        if j == len(data):
            raise ValueError("truncated PPM header")
        parts.append(data[i:j])
        i = j
    if parts[0] != b"P6" or parts[3] != b"255":
        raise ValueError(f"not an 8-bit binary PPM: {parts[0]!r}, depth {parts[3]!r}")
    w, h = int(parts[1]), int(parts[2])
    return w, h, data[i + 1:i + 1 + w*h*3]


def magick(*args: str) -> bytes:
    """Run ImageMagick and return what it writes to standard output."""
    exe = shutil.which("magick")
    if exe is None:
        raise SystemExit("trace_art needs ImageMagick 7 (`magick`): brew install imagemagick")
    return subprocess.run([exe, *args], check=True, capture_output=True).stdout


def _hex(c: str) -> bytes:
    return bytes.fromhex(c[1:])


def labels(w: int, h: int, pixels: bytes, colours: Sequence[str]) -> list[bytearray]:
    """Each pixel as the index of its colour in `colours`, a row at a time."""
    index = {_hex(c): i for i, c in enumerate(colours)}
    try:
        flat = bytes(index[pixels[k:k + 3]] for k in range(0, w*h*3, 3))
    except KeyError as e:
        raise ValueError(f"a pixel of colour #{e.args[0].hex()} isn't in the palette") from None
    return [bytearray(flat[y*w:(y + 1)*w]) for y in range(h)]


def by_darkness(palette: Sequence[tuple[str, str]]) -> list[tuple[str, str]]:
    """The palette with the paper first and the other blocks from lightest to darkest, the order they are laid."""
    luma = lambda c: .2126*int(c[1:3], 16) + .7152*int(c[3:5], 16) + .0722*int(c[5:7], 16)
    return [palette[0], *sorted(palette[1:], key=lambda nc: -luma(nc[1]))]


def flat(art: Artwork, source: Path) -> list[str]:
    """ImageMagick's arguments that read the original as the flat picture: a photograph's `corners` pulled square
    and cropped to them, its haze levelled out and its colour brought back."""
    args = [str(source)]
    if art.corners is not None:
        (x0, y0), (x1, y1), *_ = art.corners
        w = round(math.hypot(x1 - x0, y1 - y0))
        h = round(w*art.frame[1]/art.frame[0])
        to = ((0, 0), (w, 0), (w, h), (0, h))
        pairs = "  ".join(f"{a:g},{b:g} {c},{d}" for (a, b), (c, d) in zip(art.corners, to))
        args += ["-virtual-pixel", "edge", "-distort", "Perspective", pairs, "-crop", f"{w}x{h}+0+0", "+repage"]
    if art.levelled is not None:
        args += ["-level", f"{art.levelled[0]:g}%,{art.levelled[1]:g}%"]
    if art.saturation != 100:
        args += ["-modulate", f"100,{art.saturation:g}"]
    return args


def _mapped(art: Artwork, source: Path, size: tuple[int, int], colours: Sequence[str]) -> list[bytearray]:
    """The original at `size`, smoothed and mapped to `colours`, as labels."""
    swatches = [f"xc:{c}" for c in colours]
    remap = ["+dither", "-remap", "mpr:palette"]
    data = magick("(", *swatches, "+append", "-write", "mpr:palette", "+delete", ")",
                  *flat(art, source), "-resize", f"{size[0]}x{size[1]}!",
                  "-statistic", "median", f"{art.median}x{art.median}",
                  *remap, "-statistic", "mode", f"{art.mode}x{art.mode}", *remap, "-depth", "8", "ppm:-")
    w, h, pixels = read_ppm(data)
    return labels(w, h, pixels, colours)


def fills(art: Artwork, source: Path) -> tuple[list[tuple[str, str]], list[bytearray]]:
    """The blocks in the order they are laid, and each pixel's block as its index in that order. A block kept
    to boxes (`only`) gives up its pixels outside them to whichever block that isn't so kept is nearest in colour."""
    order = by_darkness(art.palette)
    w = art.fills_width
    h = round(w*art.frame[1]/art.frame[0])
    grid = _mapped(art, source, (w, h), [c for _, c in order])
    if art.only:
        free = [nc for nc in order if nc[0] not in art.only]
        other = _mapped(art, source, (w, h), [c for _, c in free])
        back = [order.index(nc) for nc in free]   # an index in `free` as one in `order`
        kept = {[n for n, _ in order].index(name): boxes for name, boxes in art.only.items()}
        sx, sy = art.frame[0]/w, art.frame[1]/h
        for y, row in enumerate(grid):
            for x in range(w):
                boxes = kept.get(row[x])
                if boxes is not None and not any(x0 <= x*sx < x1 and y0 <= y*sy < y1 for x0, y0, x1, y1 in boxes):
                    row[x] = back[other[y][x]]
    return order, grid


def key(art: Artwork, source: Path, light: bool = False) -> list[bytearray]:
    """The pixels darker than their neighbourhood (the key block's line), or with `light` the lighter ones,
    as rows of 0 and 1."""
    w = art.key_width
    h = round(w*art.frame[1]/art.frame[0])
    threshold = art.spray_threshold if light else art.key_threshold
    smooth = ["-statistic", "median", f"{art.key_smooth}x{art.key_smooth}"] if art.key_smooth else []
    grey = [*flat(art, source), "-resize", f"{w}x{h}!", "-colorspace", "Gray", *smooth]
    around = ["(", "+clone", "-statistic", "median", f"{art.key_window}x{art.key_window}", ")"]
    # MinusSrc takes the second image from the first: the neighbourhood less the pixel for a dark line
    order = [] if light else ["+swap"]
    data = magick(*grey, *around, *order, "-compose", "MinusSrc", "-composite",
                  "-threshold", f"{threshold}%", "-type", "TrueColor", "-depth", "8", "ppm:-")
    pw, ph, pixels = read_ppm(data)
    return [bytearray(1 if pixels[(y*pw + x)*3] else 0 for x in range(pw)) for y in range(ph)]


def kept_over(mask: list[bytearray], grid: Rows, allowed: set[int]) -> list[bytearray]:
    """The mask where the block under it, in a grid that may be coarser, is one of `allowed`."""
    h, w, gh, gw = len(mask), len(mask[0]), len(grid), len(grid[0])
    return [bytearray(1 if v and grid[y*gh//h][x*gw//w] in allowed else 0 for x, v in enumerate(row))
            for y, row in enumerate(mask)]


# ---------------- the whole artwork ----------------

@dataclass(frozen=True)
class Pixels:
    """An artwork's pixels sorted into blocks, line and flecks: ImageMagick's part, the same at every level of
    detail."""
    order: tuple[tuple[str, str], ...]            # the blocks in the order they are laid
    blocks: tuple[bytes, ...]                     # each pixel's block, as its index in `order`
    line: tuple[bytes, ...] | None                # the key block's pixels, 0 or 1
    flecks: tuple[bytes, ...] | None


def pixels(art: Artwork, source: Path) -> Pixels:
    order, grid = fills(art, source)
    names = [n for n, _ in order]
    line = key(art, source) if art.line else None
    flecks = (kept_over(key(art, source, light=True), grid, {names.index(n) for n in art.spray_over})
              if art.spray else None)
    frozen = lambda rows: tuple(bytes(r) for r in rows)
    return Pixels(tuple(order), frozen(grid), frozen(line) if line else None, frozen(flecks) if flecks else None)


def layers(art: Artwork, px: Pixels) -> list[dict[str, str]]:
    """The artwork's layers from the bottom up, each a name, a fill and its path data, in the frame times `grid`:
    the paper, each block (covering every darker block too, so no gap opens between two fitted edges), then the
    key block's line and the spray if the work has them."""
    fw, fh = art.frame[0]*art.grid, art.frame[1]*art.grid
    out = [{"name": px.order[0][0], "fill": px.order[0][1], "d": f"M0 0h{fw}v{fh}h-{fw}z"}]
    sx, sy = fw/len(px.blocks[0]), fh/len(px.blocks)
    for level in range(1, len(px.order)):
        name, colour = px.order[level]
        out.append({"name": name, "fill": colour,
                    "d": trace(px.blocks, level, art.tolerance, art.min_area, sx, sy, art.decimals)})
    for over, ink, mask, least in (("line", art.line, px.line, art.key_min_area),
                                   ("spray", art.spray, px.flecks, art.spray_min_area)):
        if ink and mask:
            kx, ky = fw/len(mask[0]), fh/len(mask)
            out.append({"name": over, "fill": ink,
                        "d": trace(mask, 1, art.key_tolerance, least, kx, ky, art.decimals)})
    return out


def document(art: Artwork, px: Pixels) -> str:
    """The traced artwork as the JSON text the renderer reads."""
    data = {"width": art.frame[0]*art.grid, "height": art.frame[1]*art.grid, "layers": layers(art, px)}
    return json.dumps(data, separators=(",", ":")) + "\n"


def within(art: Artwork, px: Pixels, budget: int, steps: int = 7) -> tuple[str, float]:
    """The finest trace of at most `budget` bytes, and how many times coarser than the artwork's own settings it
    is: found by halving the range from as fine as those settings to eight times coarser."""
    lo, hi = 1.0, 8.0
    best = document(coarser(art, hi), px)
    if len(best) > budget:
        raise SystemExit(f"{art.name} can't be traced in {budget} bytes: the coarsest trace is {len(best)}")
    text = document(art, px)
    if len(text) <= budget:
        return text, lo
    by = hi
    for _ in range(steps):
        mid = (lo*hi)**.5
        text = document(coarser(art, mid), px)
        if len(text) <= budget:
            best, by, hi = text, mid, mid
        else:
            lo = mid
    return best, by


def target(art: Artwork, level: str) -> Path:
    return ART / f"{art.name}.{level}.trace.json"


def report(path: Path, text: str) -> str:
    digest = hashlib.sha256(text.encode()).hexdigest()
    return f"{path.name}: {len(text):,} bytes, SHA-256 `{digest}`"


def original(art: Artwork, given: Path | None, cache: Path) -> Path:
    """The original's file, the one given or one downloaded into `cache`, refused unless its SHA-256 matches."""
    path = given
    if path is None and not art.url:
        raise SystemExit(f"{art.name}'s original isn't published: give its file with --source")
    if path is None:
        path = cache / art.url.rsplit("/", 1)[1]
        if not path.exists():
            print(f"downloading {art.url}", file=sys.stderr)
            request = urllib.request.Request(art.url, headers={"User-Agent": "comicspec-trace-art"})
            with urllib.request.urlopen(request, timeout=120) as response:
                path.write_bytes(response.read())
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != art.sha256:
        raise SystemExit(f"{path} isn't {art.name}'s original: its SHA-256 is {digest}, not {art.sha256}")
    return path


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Trace an artwork in the public domain to vector paths.")
    parser.add_argument("name", choices=sorted(ARTWORKS))
    parser.add_argument("--source", type=Path, help="the original's file; downloaded if not given")
    parser.add_argument("--check", action="store_true", help="compare with the committed files; write nothing")
    parser.add_argument("--budget", type=float, help="trace once, as fine as fits this many kilobytes; needs -o")
    parser.add_argument("-o", "--output", type=Path, help="where --budget writes its trace")
    args = parser.parse_args(argv)
    art = ARTWORKS[args.name]
    if (args.budget is None) != (args.output is None):
        parser.error("--budget and -o go together")
    with tempfile.TemporaryDirectory() as tmp:
        px = pixels(art, original(art, args.source, Path(tmp)))
    if args.budget is not None:
        text, by = within(at_level(art, "high"), px, round(args.budget*1000))
        args.output.write_text(text)
        print(f"{report(args.output, text)}, {by:.2f} times as coarse as high")
        return 0
    stale = 0
    for level in LEVELS:
        text, path = document(at_level(art, level), px), target(art, level)
        if args.check:
            same = path.exists() and path.read_text() == text
            stale += not same
            print(f"{path.name}: {'up to date' if same else 'differs from a fresh trace'}")
        else:
            path.write_text(text)
            print(report(path, text))
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
