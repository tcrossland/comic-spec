"""Public-domain artworks a strip quotes, vendored in `art/` with their source and licence in its README: a scan,
embedded in the page as a data URI so the SVG stays one self-contained file (ADR 0001), or a trace of one, its
colour blocks as named layers of vector paths (ADR 0002; `scripts/trace_art.py` writes them)."""
import base64
import functools
import gzip
import hashlib
import json
import math
import re
import zlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

from . import motion
from .geometry import HEX, Markup, E, mix
from .keys import refuse_unknown

ART = Path(__file__).parent / "art"
TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}
TRACE = ".trace.json.gz"   # a trace is JSON, gzipped on disk to keep the checkout small
DETAILS = ("rough", "low", "medium", "high")   # the levels of detail a trace comes in, a file each
READS = 2   # the newest version of a trace's file this reads; a file that names none is version 1. Version 2
#             has graded layers: a `grade` where the others have a `fill`


def names() -> list[str]:
    """The scans there are."""
    return sorted(p.name for p in ART.iterdir() if p.suffix in TYPES)


def scan(name: str) -> str:
    """The data URI of the scan `name` in `art/`."""
    if not isinstance(name, str) or name not in names():
        raise ValueError(f"no artwork scan {name!r}; there are {', '.join(names())}")
    path = ART / name
    return f"data:{TYPES[path.suffix]};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


@dataclass(frozen=True)
class Grade:
    """A graded layer's gradient: its two ends in the trace's frame and its stops, each how far along (0 to 1)
    and the name of the layer whose colour it takes. It holds no colour of its own, so re-inking a block
    re-inks every stop that names it."""
    start: tuple[float, float]
    end: tuple[float, float]
    stops: tuple[tuple[float, str], ...]


@dataclass(frozen=True)
class Layer:
    """One block of a traced artwork: its name, the colour it is printed in and its path data. A graded layer
    has a `grade` and no colour (`fill` is empty)."""
    name: str
    fill: str
    d: str
    grade: Grade | None = None


@dataclass(frozen=True)
class Trace:
    """A traced artwork: its layers from the bottom up, in a frame `width` by `height`, and the version of the
    file it was read from."""
    width: int
    height: int
    layers: tuple[Layer, ...]
    version: int = 1


def trace_file(name: str, detail: str) -> Path:
    return ART / f"{name}.{detail}{TRACE}"


def traces() -> list[str]:
    """The traced artworks there are, by name: those with a file at every level of detail."""
    found = {p.name.removesuffix(TRACE).rsplit(".", 1)[0] for p in ART.iterdir() if p.name.endswith(TRACE)}
    return sorted(n for n in found if all(trace_file(n, d).exists() for d in DETAILS))


def trace_text(name: str, detail: str) -> str:
    """A trace's JSON, unpacked: what its size and its hash in the README are taken from, since the packed bytes
    vary with the zlib that wrote them."""
    path = trace_file(name, detail)
    try:
        if not (data := path.read_bytes()):
            raise EOFError("the file is empty")
        return gzip.decompress(data).decode()
    except (OSError, EOFError, zlib.error, UnicodeDecodeError) as e:
        raise ValueError(f"{path.name} is not a readable trace ({e}): trace it again with scripts/trace_art.py") from e


def version(file: str, data: object) -> int:
    """The version a trace's JSON says its file is, 1 if it says none. Refused, naming the file, if it isn't a
    whole number from 1, or is newer than this reads: a later tracer writes what this can't draw."""
    if not isinstance(data, Mapping):
        raise ValueError(f"{file} is not a trace (its JSON is not a mapping): trace it again with "
                         "scripts/trace_art.py")
    v = data.get("version", 1)
    if isinstance(v, bool) or not isinstance(v, int) or v < 1:
        raise ValueError(f"{file}: version must be a whole number from 1, or left out for 1, not {v!r}")
    if v > READS:
        raise ValueError(f"{file} is a version {v} trace, and this comicspec reads up to version {READS}: update "
                         "comicspec, or trace it again with this one's scripts/trace_art.py")
    return v


def _number(v: object) -> bool:
    try:
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    except OverflowError:   # a whole number too large to be a float
        return False


def _grade(file: str, layer: str, given: object, inked: Sequence[str]) -> Grade:
    """A graded layer's gradient as its file gives it, refused by the file's and the layer's names unless it is
    two points and two stops or more, each a share from 0 to 1, in order, and a layer that has a colour."""
    what = f"{file}: layer {layer}'s grade"
    if not isinstance(given, Mapping):
        raise ValueError(f"{what} must be a mapping of from, to and stops, not {given!r}")
    ends = []
    for key in ("from", "to"):
        point = given.get(key)
        if not isinstance(point, list) or len(point) != 2 or not all(_number(v) for v in point):
            raise ValueError(f"{what}: {key} must be two numbers, not {point!r}")
        ends.append((float(point[0]), float(point[1])))
    if ends[0] == ends[1]:
        raise ValueError(f"{what}: from and to must be two different points, not both {given['from']!r}")
    stops = given.get("stops")
    if not isinstance(stops, list) or len(stops) < 2:
        raise ValueError(f"{what}: stops must be two or more, each an offset and a layer's name, not {stops!r}")
    read: list[tuple[float, str]] = []
    for stop in stops:
        if (not isinstance(stop, list) or len(stop) != 2 or not _number(stop[0]) or not 0 <= stop[0] <= 1
                or (read and stop[0] < read[-1][0])):
            raise ValueError(f"{what}: a stop must be an offset from 0 to 1, no less than the one before, and a "
                             f"layer's name, not {stop!r}")
        if not isinstance(stop[1], str) or stop[1] not in inked:
            raise ValueError(f"{what}: a stop names a layer that has a colour ({', '.join(inked)}), not {stop[1]!r}")
        read.append((float(stop[0]), stop[1]))
    return Grade(ends[0], ends[1], tuple(read))


@functools.cache
def _read(name: str, detail: str) -> Trace:
    data = json.loads(trace_text(name, detail))
    file = trace_file(name, detail).name
    says = version(file, data)
    inked = [v["name"] for v in data["layers"] if "grade" not in v]
    if says < 2 and len(inked) < len(data["layers"]):
        raise ValueError(f"{file} has a graded layer and says it is a version {says} trace, which has none: trace "
                         "it again with scripts/trace_art.py")
    layers = tuple(Layer(v["name"], v["fill"], v["d"]) if "grade" not in v else
                   Layer(v["name"], "", v["d"], _grade(file, v["name"], v["grade"], inked)) for v in data["layers"])
    return Trace(data["width"], data["height"], layers, says)


# The width on the page, in its own pixels, under which a trace that a spec gives no `detail` is drawn at each
# level, and `high` from the last: the levels the strips chose by eye where its size was the reason, `low` for the
# Mona Lisa 104 pixels wide, `high` for a close-up 1,900 wide
SHOWN = (("rough", 100), ("low", 250), ("medium", 500))


def shown(width: float) -> str:
    """The level of detail a trace drawn `width` pixels wide on the page needs: finer path data is lost at that
    size, and coarser shows."""
    return next((level for level, under in SHOWN if width < under), "high")


def detailed(what: str, detail: object) -> str:
    """A level of detail a spec gives, `medium` if it gives none (`null`): a spec's renderer gives one by size
    (`shown`), so `medium` is for a drawer called by itself."""
    if detail is None:
        return "medium"
    if not isinstance(detail, str) or detail not in DETAILS:
        raise ValueError(f"{what}: detail must be one of {', '.join(DETAILS)}, not {detail!r}")
    return detail


STEP = .5   # seconds a frame of a stepped trace is shown for, if the spec gives none
QUICKEST = .1   # and the least a spec may give


def frames(what: str, detail: object) -> tuple[str, ...]:
    """The levels of detail a spec's `detail` asks for, in turn: one, as `detailed` reads it, or a list of two or
    more to step through, the first the still."""
    if not isinstance(detail, list):
        return (detailed(what, detail),)
    if len(detail) < 2 or any(not isinstance(v, str) or v not in DETAILS for v in detail):
        raise ValueError(f"{what}: detail as a list is the levels to step through, two or more of "
                         f"{', '.join(DETAILS)}, not {detail!r}")
    return tuple(detail)


def stepped(what: str, drawn: Mapping[str, Markup], order: Sequence[str], step: object = None) -> Markup:
    """A trace drawn at several levels of detail (`drawn`, each level's markup), shown one at a time in `order`,
    each for `step` seconds (half a second if `None`, a tenth at the least), the last one staying. The still, and a PNG, is the first.
    Each level is a group whose opacity an animation switches, so the page holds every level's paths; a run past
    5 s is refused, as all motion is. One level in `order` is drawn as it is."""
    if step is None:
        step = STEP
    if isinstance(step, bool) or not isinstance(step, (int, float)) or not QUICKEST <= step <= motion.LIMIT:
        # a comparison, which `nan` fails and no int is too big for; a shorter step would be written as 1e-05s
        raise ValueError(f"{what}: step must be a number of seconds from {QUICKEST} to {motion.LIMIT}, not {step!r}")
    levels = list(dict.fromkeys(order))
    if len(levels) == 1:
        return drawn[levels[0]]
    if step*len(order) > motion.LIMIT:
        raise ValueError(f"{what}: {len(order)} levels of detail at {step:g} s each run past {motion.LIMIT} s; "
                         f"give fewer, or a shorter step")
    out = ""
    for level in levels:
        shown = ["1" if v == level else "0" for v in order]
        out += (f'<g opacity="{shown[0]}">' + motion.animate("opacity", shown, step*len(order), hold=True,
                                                             mode="discrete") + drawn[level] + "</g>")
    return out


def traced(name: str, detail: str = "medium") -> Trace:
    """The traced artwork `name` in `art/`, at a level of detail."""
    if not isinstance(name, str) or name not in traces():
        raise ValueError(f"no traced artwork {name!r}; there are {', '.join(traces())}")
    return _read(name, detailed(f"traced artwork {name}", detail))


def _chosen(what: str, trace: Trace, layers: object) -> frozenset[str]:
    known = [v.name for v in trace.layers]
    if layers is None:
        return frozenset(known)
    if not isinstance(layers, list) or not layers or not all(isinstance(v, str) for v in layers):
        raise ValueError(f"{what}: layers must be a list of layer names ({', '.join(known)}), or left out, "
                         f"not {layers!r}")
    refuse_unknown(f"{what}: layers", layers, known)
    return frozenset(layers)


def _inks(what: str, trace: Trace, colours: object) -> dict[str, str]:
    known = [v.name for v in trace.layers]
    if colours is None:
        return {}
    if not isinstance(colours, Mapping) or not all(isinstance(k, str) for k in colours):
        raise ValueError(f"{what}: colours must map layer names ({', '.join(known)}) to hex colours, or be left "
                         f"out, not {colours!r}")
    refuse_unknown(f"{what}: colours", colours, known)
    for k, v in colours.items():
        if v is not None and (not isinstance(v, str) or not HEX.fullmatch(v)):
            raise ValueError(f"{what}: colours: {k} must be a hex colour such as #284462, or null for the "
                             f"artwork's own, not {v!r}")
    return {k: v for k, v in colours.items() if v is not None}


RAMPS = {"sepia": ("#3A2414", "#F3E7D0"), "grisaille": ("#1E1E22", "#ECECE8"),   # a ramp's darkest and lightest tone
         "blueprint": ("#12305C", "#E9F0F7"), "silhouette": ("#18181C", "#F1E9D8")}
CUT = frozenset({"silhouette"})   # the ramps of two tones and none between: the darker half of the inks, and the rest


def _lightness(c: str) -> float:
    """A hex colour's lightness from 0 to 1: the Rec. 709 luma of its sRGB values."""
    if len(c) == 4:
        c = "#" + "".join(ch*2 for ch in c[1:])
    r, g, b = (int(c[i:i + 2], 16)/255 for i in (1, 3, 5))
    return .2126*r + .7152*g + .0722*b


INKS = 64   # the most inks a trace may be asked to keep; none has as many


def _oklab(c: str) -> tuple[float, float, float]:
    """A hex colour in Oklab, where equal distances look equally far apart."""
    if len(c) == 4:
        c = "#" + "".join(ch*2 for ch in c[1:])
    r, g, b = ((v/12.92 if v <= .04045 else ((v + .055)/1.055)**2.4) for v in (int(c[i:i + 2], 16)/255 for i in (1, 3, 5)))
    l = (.4122214708*r + .5363325363*g + .0514459929*b)**(1/3)
    m = (.2119034982*r + .6806995451*g + .1073969566*b)**(1/3)
    s = (.0883024619*r + .2817188376*g + .6299787005*b)**(1/3)
    return (.2104542553*l + .7936177850*m - .0040720468*s, 1.9779984951*l - 2.4285922050*m + .4505937099*s,
            .0259040371*l + .7827717662*m - .8086757660*s)


def _hex(lab: tuple[float, float, float]) -> str:
    """An Oklab colour as hex, clipped to what a screen shows."""
    L, a, b = lab
    l, m, s = (L + .3963377774*a + .2158037573*b)**3, (L - .1055613458*a - .0638541728*b)**3, (L - .0894841775*a - 1.2914855480*b)**3
    linear = (4.0767416621*l - 3.3077115913*m + .2309699292*s, -1.2684380046*l + 2.6097574011*m - .3413193965*s,
              -.0041960863*l - .7034186147*m + 1.7076147010*s)
    return "#" + "".join(f"{round(min(1, max(0, 12.92*v if v <= .0031308 else 1.055*max(v, 0)**(1/2.4) - .055))*255):02X}"
                         for v in linear)


def fewer(what: str, trace: Trace, inks: object) -> dict[str, str]:
    """A trace's flat layers in `inks` colours, as a poster is printed in few: the two inks closest in colour
    (in Oklab) become one, their mean, again and again until `inks` are left, and each layer takes the colour
    its own ink ended in. Every ink counts the same however large its block, so the grouping is the same at
    every level of detail. Only the layers whose colour changes are named: nothing for no `inks`, or for as
    many as the trace has. A graded layer has no ink of its own; its gradient runs between its stops' new
    colours."""
    if inks is None:
        return {}
    if isinstance(inks, bool) or not isinstance(inks, int) or not 1 <= inks <= INKS:
        raise ValueError(f"{what}: inks must be a whole number from 1 to {INKS}, or left out, not {inks!r}")
    flat = [v for v in trace.layers if v.grade is None]
    groups = [([c], _oklab(c)) for c in dict.fromkeys(v.fill.upper() for v in flat)]
    while len(groups) > inks:
        i, j = min(((i, j) for i in range(len(groups)) for j in range(i + 1, len(groups))),
                   key=lambda ij: math.dist(groups[ij[0]][1], groups[ij[1]][1]))
        (a, at), (b, bt) = groups[i], groups[j]
        mean = (at[0]*len(a) + bt[0]*len(b), at[1]*len(a) + bt[1]*len(b), at[2]*len(a) + bt[2]*len(b))
        both = (a + b, (mean[0]/len(a + b), mean[1]/len(a + b), mean[2]/len(a + b)))
        groups = [g for n, g in enumerate(groups) if n not in (i, j)] + [both]
    to = {c: _hex(at) for members, at in groups if len(members) > 1 for c in members}
    return {v.name: to[v.fill.upper()] for v in flat if v.fill.upper() in to}


def tones(what: str, trace: Trace, ramp: object) -> dict[str, str]:
    """Each flat layer of a trace in a tone of the ramp named (`sepia`, `grisaille`, `blueprint` or
    `silhouette`): the trace as a drawing in one colour. A layer takes its place by its rank among the artwork's inks in order of lightness, not
    by the lightness itself, so the steps stay evenly apart on a dark picture and on a pale one; two layers of one
    lightness take one tone. A graded layer is left out: its gradient runs between the tones its stops name.
    `silhouette` has two tones and none between: the darker half of the inks take its ink (of an odd number, the
    middle one goes with the lighter half; a lone ink is dark) and the rest its paper, and a graded layer is drawn
    flat in the tone of its stops' mean lightness, since a gradient would be a third tone. Nothing for no ramp."""
    if ramp is None:
        return {}
    if not isinstance(ramp, str) or ramp not in RAMPS:
        raise ValueError(f"{what}: ramp must be one of {', '.join(RAMPS)}, or left out, not {ramp!r}")
    dark, light = RAMPS[ramp]
    flat = {v.name: _lightness(v.fill) for v in trace.layers if v.grade is None}
    steps = sorted(set(flat.values()))
    if ramp in CUT:
        split = steps[max(len(steps) // 2, 1):]   # the lightnesses that take the paper
        # a stop names a flat layer; one that named anything else would count as paper
        graded = {v.name: sum(flat.get(n, 1) for _, n in v.grade.stops) / len(v.grade.stops)
                  for v in trace.layers if v.grade is not None}
        return {k: (light if split and y >= split[0] else dark) for k, y in {**flat, **graded}.items()}
    return {k: mix(dark, light, steps.index(y)/max(len(steps) - 1, 1)).upper() for k, y in flat.items()}


LINE = "line"   # the layer a wash leaves alone and a cut leaves out: the key block's line, or the marks traced as one


def washed(what: str, trace: Trace, wash: object, given: Mapping[str, str]) -> dict[str, str]:
    """Each layer of a trace but its line lightened towards the paper by `wash`, from 0 (as it is) to 1 (all
    paper): the line over pale tints, as a drawing in line and wash is. `given` holds the colours the layers
    already take from `inks` and a `ramp`; the paper is the lightest of them, so it stays as it is. Only the
    layers whose colour changes are named: nothing for no `wash`, or for 0. A graded layer follows its stops
    unless `given` drew it flat."""
    if wash is None:
        return {}
    if isinstance(wash, bool) or not isinstance(wash, (int, float)) or not 0 <= wash <= 1:   # nan fails both
        raise ValueError(f"{what}: wash must be a number from 0 to 1, or left out, not {wash!r}")
    now = {v.name: given.get(v.name, v.fill) for v in trace.layers if v.name != LINE and (v.grade is None or v.name in given)}
    if not now or not wash:
        return {}
    paper = max(now.values(), key=_lightness)
    paler = {k: mix(c, paper, wash).upper() for k, c in now.items()}
    return {k: c for k, c in paler.items() if c != now[k].upper()}


FACET = .04   # how far a cut edge may stray from the points of the traced one at `cut: 1`, as a share of the longer side
ALONG = 6   # the points a cut takes along each curve of an outline
_STEP = re.compile(r"([A-DF-Za-df-z])|(-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)")
_TAKES = {"m": 2, "l": 2, "h": 1, "v": 1, "c": 6, "s": 4, "q": 4, "t": 2, "z": 0}   # the numbers a path command takes


def _rings(d: str) -> list[list[tuple[float, float]]]:
    """The points a path's outlines pass through, an outline a list: where each straight segment ends, and
    `ALONG` points along each curve, so a fit of them is a fit of the curve and not of its chord. A command
    after a `z` with no move between carries on the outline just closed; no trace writes one."""
    rings: list[list[tuple[float, float]]] = []
    x = y = 0.0
    hx = hy = 0.0   # the last curve's second handle, which `s` and `t` mirror
    cmd, last = "", ""
    nums: list[float] = []

    def walk() -> None:
        nonlocal x, y, hx, hy, last
        c, n = cmd, _TAKES[cmd.lower()]
        for i in range(0, len(nums) - n + 1, n or 1):
            a, rel, k = nums[i:i + n], c.islower(), c.lower()
            ox, oy = (x, y) if rel else (0.0, 0.0)
            if k in "csqt":
                at = [(a[j] + ox, a[j + 1] + oy) for j in range(0, n, 2)]
                mirrored = (2*x - hx, 2*y - hy) if last in ("cs" if k == "s" else "qt") else (x, y)
                if k == "c":
                    p1, p2, p3 = at
                elif k == "s":
                    p1, (p2, p3) = mirrored, at
                else:   # a quadratic, as the cubic that draws the same curve
                    q, p3 = (at[0], at[1]) if k == "q" else (mirrored, at[0])
                    p1 = (x + 2/3*(q[0] - x), y + 2/3*(q[1] - y))
                    p2 = (p3[0] + 2/3*(q[0] - p3[0]), p3[1] + 2/3*(q[1] - p3[1]))
                    hx, hy = q
                for step in range(1, ALONG + 1):
                    u = step/ALONG
                    b0, b1, b2, b3 = (1 - u)**3, 3*u*(1 - u)**2, 3*u*u*(1 - u), u**3
                    if rings:
                        rings[-1].append((b0*x + b1*p1[0] + b2*p2[0] + b3*p3[0], b0*y + b1*p1[1] + b2*p2[1] + b3*p3[1]))
                if k in "cs":
                    hx, hy = p2
                x, y = p3
                last = k
                continue
            if k == "h":
                x = a[0] + ox
            elif k == "v":
                y = a[0] + oy
            else:
                x, y = a[0] + ox, a[1] + oy
            last = k
            if k == "m":
                rings.append([(x, y)])
                c = "l" if rel else "L"   # more pairs after a move are lines
            elif rings:
                rings[-1].append((x, y))

    for m in _STEP.finditer(d):
        if m.group(2):
            nums.append(float(m.group(2)))
            continue
        if cmd and cmd not in "Zz":
            walk()
        cmd, nums = m.group(1), []
        if cmd.lower() not in _TAKES:
            raise ValueError(f"a trace's path has a command a cut can't follow: {cmd!r}")
        if cmd in "Zz" and rings:
            (x, y), last = rings[-1][0], "z"
    if cmd and cmd not in "Zz":
        walk()
    return rings


def _thinned(pts: Sequence[tuple[float, float]], within: float) -> list[tuple[float, float]]:
    """A run of points with those left out that lie `within` of the straight line between the ones kept each
    side of them (Douglas and Peucker's fit); its two ends always stay."""
    keep = {0, len(pts) - 1}
    spans = [(0, len(pts) - 1)]
    while spans:
        a, b = spans.pop()
        (ax, ay), (bx, by) = pts[a], pts[b]
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        far, at = 0.0, a
        for i in range(a + 1, b):
            px, py = pts[i]
            off = abs((px - ax)*dy - (py - ay)*dx)/length if length > 1e-9 else math.hypot(px - ax, py - ay)
            if off > far:
                far, at = off, i
        if far > within:
            keep.add(at)
            spans += [(a, at), (at, b)]
    return [pts[i] for i in sorted(keep)]


@functools.lru_cache(maxsize=256)
def _cut(d: str, within: float) -> str:
    """A path with each outline a polygon of straight edges no further than `within` from the points `_rings`
    takes along it: between two points of a long curve it may stray a little more. An outline is fitted
    as two runs, from where it starts to its furthest point and back, so a closed one keeps two corners at least;
    one left with fewer than three is too small to cut, and is dropped."""
    out = ""
    for pts in _rings(d):
        if len(pts) > 1 and pts[0] == pts[-1]:
            pts = pts[:-1]
        if len(pts) < 3:
            continue
        far = max(range(len(pts)), key=lambda i: math.hypot(pts[i][0] - pts[0][0], pts[i][1] - pts[0][1]))
        ring = _thinned(pts[:far + 1], within)[:-1] + _thinned(pts[far:] + pts[:1], within)[:-1]
        if len(ring) >= 3:
            out += "M" + "L".join(f"{px:.4g} {py:.4g}" for px, py in ring) + "Z"
    return out


def faceted(what: str, trace: Trace, cut: object) -> Trace:
    """A trace with every outline cut to straight edges, as shapes cut from paper are: `cut` runs from 0 (as it
    is) to 1, an edge straying from the points taken along the traced one by up to `FACET` of the picture's
    longer side. A shape too small for a cut to keep is dropped, and the line layer, if the trace has one, is
    left out whole: its thin marks would be cut to splinters, and paper has no line. Naming that layer in
    `layers` draws nothing of it. Nothing changes for no `cut`, or for 0."""
    if cut is None:
        return trace
    if isinstance(cut, bool) or not isinstance(cut, (int, float)) or not 0 <= cut <= 1:   # nan fails both
        raise ValueError(f"{what}: cut must be a number from 0 to 1, or left out, not {cut!r}")
    if not cut:
        return trace
    within = cut*FACET*max(trace.width, trace.height)
    return replace(trace, layers=tuple(replace(v, d="" if v.name == LINE else _cut(v.d, within))
                                       for v in trace.layers))


def reinked(what: str, trace: Trace, colours: object, ramp: object, inks: object = None,
            wash: object = None) -> dict[str, str | None]:
    """The colours a trace's layers are given: its inks grouped into `inks` (see `fewer`), then the ramp's tones,
    ranked among the inks that are left, then all but the line lightened by `wash` (see `washed`), with
    `colours` over them. A layer `colours` gives `null` keeps the artwork's own colour, under a ramp, among
    fewer inks or in a wash too."""
    _inks(what, trace, colours)
    few = fewer(what, trace, inks)
    left = replace(trace, layers=tuple(replace(v, fill=few.get(v.name, v.fill)) for v in trace.layers)) if few else trace
    inked = {**few, **tones(what, left, ramp)}
    toned: dict[str, str | None] = {**inked, **washed(what, trace, wash, inked)}
    if isinstance(colours, Mapping):
        toned.update(colours)
    return toned


def laid(what: str, trace: Trace, width: float, height: float, layers: Sequence[str] | None = None,
         colours: Mapping[str, str | None] | None = None, ramp: object = None, inks: object = None,
         wash: object = None, cut: object = None) -> Markup:
    """A traced artwork drawn `width` by `height` from the origin: the layers named in `layers` (all of them if
    it is left out), bottom up in the artwork's own order whatever order they are named in, each in its own
    colour, the one its ink takes among `inks` (see `fewer`), the tone `ramp` gives it (see `tones`), that
    lightened by `wash` (see `washed`) or the one `colours` gives it. A graded layer is a linear
    gradient between the colours of the layers its stops name, as `ramp` and `colours` re-ink them and whether or
    not those layers are drawn; `colours` naming the graded layer itself draws it flat in that colour. `cut`
    draws every outline in straight edges (see `faceted`). `what` names the item in an error."""
    trace = faceted(what, trace, cut)
    chosen, given = _chosen(what, trace, layers), _inks(what, trace, reinked(what, trace, colours, ramp, inks, wash))
    own = {v.name: given.get(v.name, v.fill) for v in trace.layers if v.grade is None}
    paths = ""
    for v in trace.layers:
        if v.name not in chosen or not v.d:   # a block too small for this detail is empty
            continue
        fill = given.get(v.name, v.fill)
        if v.grade is not None and v.name not in given:
            g = v.grade
            stops = "".join(E("stop", offset=f"{at:g}", stop_color=own[ink]) for at, ink in g.stops)
            # named by what it draws: the same gradient twice on a page is the same definition twice
            said = hashlib.sha256(f"{v.d}{g.start}{g.end}{stops}".encode()).hexdigest()[:12]
            paths += E("linearGradient", stops, id=f"grade{said}", gradientUnits="userSpaceOnUse",
                       x1=f"{g.start[0]:g}", y1=f"{g.start[1]:g}", x2=f"{g.end[0]:g}", y2=f"{g.end[1]:g}")
            fill = f"url(#grade{said})"
        paths += E("path", d=v.d, fill=fill, fill_rule="evenodd")
    # five significant figures: `f` keeps one decimal, which is too coarse for a scale
    return E("g", paths, transform=f"scale({width/trace.width:.5g} {height/trace.height:.5g})")
