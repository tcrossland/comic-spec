"""A person's mouth stays on their face as the head turns and nods."""
import importlib
import math
import re

import pytest

from comicspec.geometry import hull

F = importlib.import_module("comicspec.figure")   # the package exports a function of the same name
NUM = r"-?\d*\.?\d+"
STROKE = .75   # half a mouth's line: a mouth may sit this far under the head's own line, no further
YAWS = range(-104, 105, 4)   # every turn at which the face shows


def _along(d):
    """Points along path data written with M, L, H, V, Q, T and Z."""
    out, tokens, i, cmd = [], re.findall(rf"[A-Za-z]|{NUM}", d), 0, ""
    x = y = 0.0
    start = c = None
    while i < len(tokens):
        if tokens[i].isalpha():
            cmd, i = tokens[i], i + 1
        kind = cmd.upper()
        if kind == "Z":
            x, y = start
            continue
        n = {"M": 2, "L": 2, "T": 2, "H": 1, "V": 1, "Q": 4}[kind]
        v, i = [float(t) for t in tokens[i:i + n]], i + n
        ox, oy = (x, y) if cmd.islower() else (0, 0)
        if kind in "QT":
            c = (ox + v[0], oy + v[1]) if kind == "Q" else (2*x - c[0], 2*y - c[1])
            x1, y1 = ox + v[-2], oy + v[-1]
            out += [((1-t)**2*x + 2*t*(1-t)*c[0] + t*t*x1, (1-t)**2*y + 2*t*(1-t)*c[1] + t*t*y1)
                    for t in (k/20 for k in range(21))]
        else:
            x1, y1 = (ox + v[0], y) if kind == "H" else (x, oy + v[0]) if kind == "V" else (ox + v[0], oy + v[1])
            out += [(x1, y1)] if kind == "M" else [(x, y), (x1, y1)]
            start = (x1, y1) if kind == "M" else start
        x, y = x1, y1
    return out


def _points(svg):
    """Points on the edge of every path, ellipse and rect in a mouth, but for the symbols in a grawlix's band."""
    svg = svg.split("<g transform")[0]
    out = [q for d in re.findall(r' d="([^"]+)"', svg) for q in _along(d)]
    for m in re.findall(rf'<ellipse cx="({NUM})" cy="({NUM})" rx="({NUM})" ry="({NUM})"', svg):
        cx, cy, rx, ry = map(float, m)
        out += [(cx + rx*math.cos(a/10), cy + ry*math.sin(a/10)) for a in range(63)]
    for m in re.findall(rf'<rect x="({NUM})" y="({NUM})" width="({NUM})" height="({NUM})"', svg):
        x, y, w, h = map(float, m)
        out += [(x, y), (x + w, y), (x, y + h), (x + w, y + h)]
    return out


def _mouth(mouth, yaw, pitch=0, shape=None, kept=True):
    """The mouth of a head as drawn, and the head's outline; with kept=False, the mouth without the outline's limit."""
    p = F.checked({**F.DEF, "yaw": yaw, "pitch": pitch, "head": shape, "mouth": mouth, "blush": False})
    pf, _ = F.pitched(p, yaw)
    outline = hull(F.face_points(yaw, pf, shape))
    def drawn(m):
        return F.face({**p, "eyes": "none", "mouth": m}, yaw, nose=False, pf=pf, outline=outline if kept else None)
    rest = drawn("none")
    assert drawn(mouth).startswith(rest) and drawn(mouth) != rest
    return drawn(mouth)[len(rest):], outline


def _past(points, outline):
    """How far the furthest of `points` is outside a convex polygon; negative when all are inside."""
    cx, cy = (sum(q[i] for q in outline)/len(outline) for i in (0, 1))
    worst = -math.inf
    for a, b in zip(outline, [*outline[1:], outline[0]]):
        if (n := math.dist(a, b)) < 1e-6:
            continue
        nx, ny = (b[1] - a[1])/n, (a[0] - b[0])/n
        if nx*(cx - a[0]) + ny*(cy - a[1]) > 0:
            nx, ny = -nx, -ny
        worst = max(worst, *(nx*(x - a[0]) + ny*(y - a[1]) for x, y in points))
    return worst


def _middle(svg):
    xs = [x for x, _ in _points(svg)]
    return (min(xs) + max(xs))/2


def test_every_mouth_says_how_far_it_reaches():
    assert set(F.MOUTH_REACH) == set(F.MOUTHS)


@pytest.mark.parametrize("shape", F.HEADS)
@pytest.mark.parametrize("mouth", F.MOUTH_REACH)
def test_a_mouth_stays_inside_the_head(mouth, shape):
    pitches = (-40, -20, 0) if mouth in ("gritted", "grawlix") else (-40, -20, 0, 20)   # looking down, the chin cuts a bar
    for pitch in pitches:
        for yaw in YAWS:
            svg, outline = _mouth(mouth, yaw, pitch, shape)
            assert _past(_points(svg), outline) <= STROKE, (yaw, pitch)


@pytest.mark.parametrize("mouth", F.MOUTH_REACH)
def test_a_mouth_that_fits_is_left_where_it_was(mouth):
    for yaw in (0, 10, -10, 15, -15) if mouth == "grawlix" else (0, 15, -15, 25, -25):   # its bar is the widest
        assert _mouth(mouth, yaw)[0] == _mouth(mouth, yaw, kept=False)[0]


@pytest.mark.parametrize("mouth", F.MOUTH_REACH)
def test_a_mouth_in_profile_meets_the_edge(mouth):
    for yaw in (75, 90, -90):   # moved in as far as it must be, and no further
        svg, outline = _mouth(mouth, yaw)
        assert _past(_points(svg), outline) > -STROKE


@pytest.mark.parametrize("mouth", ["open", "o", "grin", "flat"])
def test_a_mouth_moves_alike_on_both_sides(mouth):
    for yaw in (50, 70, 90):
        for pitch in (-40, 0, 40):
            assert _middle(_mouth(mouth, yaw, pitch)[0]) == pytest.approx(-_middle(_mouth(mouth, -yaw, pitch)[0]), abs=.11)


@pytest.mark.parametrize("mouth", F.MOUTH_REACH)
def test_a_face_looking_steeply_down_keeps_its_mouth_on_the_middle_line(mouth):
    assert _mouth(mouth, 0, 40)[0] == _mouth(mouth, 0, 40, kept=False)[0]


@pytest.mark.parametrize("yaw", [60, -60, 90])
def test_a_figures_own_mouth_is_kept_in(yaw):
    ellipse = re.compile(r'<ellipse [^>]*fill="#7A2F2F"[^>]*>')
    drawn = ellipse.search(F.figure(x=300, y=330, yaw=yaw, mouth="o"))[0]
    assert drawn in _mouth("o", yaw)[0] and drawn not in _mouth("o", yaw, kept=False)[0]


@pytest.mark.parametrize("mouth", ["o", "open", "grawlix"])
@pytest.mark.parametrize("yaw", [0, 45, 75, 90, -60, -90])
@pytest.mark.parametrize("pitch", [0, 20, -30])
def test_a_tail_aims_at_the_mouth_as_drawn(mouth, yaw, pitch):
    svg, _ = _mouth(mouth, yaw, pitch)
    _, turn = F.pitched({"pitch": pitch}, yaw)
    pf, _ = F.pitched({"pitch": pitch}, yaw)
    x, y = _middle(svg), F.nod(.7*F.R, .86, pf)[0]   # on the head, before a profile's nod turns it round the neck
    neck, t = 1.5*math.sin(math.radians(yaw)), math.radians(turn)
    dx, dy = x, y - 22
    want = (300 + 2*(neck + dx*math.cos(t) - dy*math.sin(t)), 330 + 2*(-82 + dx*math.sin(t) + dy*math.cos(t)))
    assert F.mouth({"x": 300, "y": 330, "s": 2, "yaw": yaw, "pitch": pitch, "mouth": mouth}) == pytest.approx(want, abs=.25)


def test_a_thinkers_mouth_is_kept_in_while_its_eyes_move():
    pose = {**F.DEF, "yaw": 75, "mouth": "o", "thinking": {"move": ["eyes"]}}
    outline = hull(F.face_points(75))
    ellipse = re.compile(r'<ellipse [^>]*fill="#7A2F2F"[^>]*>')
    thinking, calm = F.face(pose, 75, outline=outline), F.face({**pose, "thinking": None}, 75, outline=outline)
    assert "<animate" in thinking and ellipse.findall(thinking) == ellipse.findall(calm) != []
