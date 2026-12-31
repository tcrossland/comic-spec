"""What is drawn on a person's cheeks, the blush, freckles and hatching, stays on their face as the head turns."""
import importlib
import re

import pytest

from comicspec.geometry import cs, hull, poly, sn

F = importlib.import_module("comicspec.figure")   # the package exports a function of the same name
YAWS = range(-104, 105, 4)   # every turn at which the face shows
NONE = {"blush": False}
KINDS = {"blush": {}, "freckles": {"blush": False, "freckles": True}, "blush-lines": {"blush": False, "marks": ["blush-lines"]}}
CLIPPED = re.compile(r'<g clip-path="url\(#(hd\w+)\)">(.*?)</g>', re.S)
SKIN = "#F1D3B5"


def _head(yaw, **look):
    return F.head({**F.DEF, "skin": SKIN, "mouth": "none", "yaw": yaw, **look})[1]


def _marks(svg):
    """Each mark on the cheeks as its centre's x and the points at its edges, a hatching stroke's ends rounded."""
    out = []
    for cx, cy, rx, ry in re.findall(r'<ellipse cx="([^"]+)" cy="([^"]+)" rx="([^"]+)" ry="([^"]+)" fill="#E88A7A"', svg):
        x, y, a, b = map(float, (cx, cy, rx, ry))
        out.append((x, [(x + a*sn(t), y + b*cs(t)) for t in range(0, 360, 10)]))
    tone = F.mix(SKIN, F.FRECKLE, .6)
    for cx, cy, r in re.findall(rf'<circle cx="([^"]+)" cy="([^"]+)" r="([^"]+)" fill="{tone}"', svg):
        x, y, a = map(float, (cx, cy, r))
        out.append((x, [(x + a*sn(t), y + a*cs(t)) for t in range(0, 360, 30)]))
    for d in re.findall(rf'<path d="([^"]+)"[^>]*stroke="{F.BLUSH_LINES}"', svg):
        ends = [tuple(map(float, e)) for e in re.findall(r"[ML](\S+) ([^\sML]+)", d)]
        out.append((sum(x for x, _ in ends)/len(ends), [(x + .55*sn(t), y + .55*cs(t)) for x, y in ends for t in range(0, 360, 30)]))
    return out


def _outside(point, outline):
    """How far a point is outside a convex polygon: 0 or less when it is in."""
    mx, my = (sum(q[i] for q in outline)/len(outline) for i in (0, 1))
    far = []
    for (ax, ay), (bx, by) in zip(outline, [*outline[1:], outline[0]]):
        length = ((bx - ax)**2 + (by - ay)**2)**.5
        if length:
            side = lambda x, y: ((bx - ax)*(y - ay) - (by - ay)*(x - ax))/length
            far.append(-side(*point) if side(mx, my) > 0 else side(*point))
    return max(far)


@pytest.mark.parametrize("shape", [None, "round", "square", "long"])
@pytest.mark.parametrize("kind", KINDS)
def test_a_cheeks_marks_stay_on_the_face(kind, shape):
    cut = 0
    for yaw in YAWS:
        svg = _head(yaw, head=shape, **KINDS[kind])
        outline = hull(F.face_points(yaw, 0, shape))
        for clip_id, inside in CLIPPED.findall(svg):
            assert f'<clipPath id="{clip_id}"><path d="{poly(outline)}"></path></clipPath>' in svg
            cut += len(_marks(inside))
        for _, edge in _marks(CLIPPED.sub("", svg)):   # the ones left whole
            assert max(_outside(q, outline) for q in edge) < .05, (kind, shape, yaw)
    assert cut


@pytest.mark.parametrize("kind", KINDS)
def test_a_cheeks_marks_are_cut_and_not_moved(kind, monkeypatch):
    drawn = {yaw: [x for x, _ in _marks(_head(yaw, **KINDS[kind]))] for yaw in YAWS}
    monkeypatch.setattr(F, "_on_cheek", lambda marks, *rest: marks)
    assert drawn == {yaw: [x for x, _ in _marks(_head(yaw, **KINDS[kind]))] for yaw in YAWS}


def test_only_marks_that_cross_the_edge_are_clipped():
    assert not CLIPPED.search(_head(0)) and not CLIPPED.search(_head(45, **NONE))
    for yaw in (45, -45):   # the far cheek alone
        (_, inside), = CLIPPED.findall(_head(yaw))
        (x, _), = _marks(inside)
        assert x*yaw > 0 and len(_marks(_head(yaw))) == 2


@pytest.mark.parametrize("pitch", [-30, 30])
def test_a_nodding_faces_cheeks_are_clipped_with_the_rest_of_it(pitch, monkeypatch):
    drawn = _head(45, pitch=pitch)
    monkeypatch.setattr(F, "_on_cheek", lambda marks, *rest: marks)
    assert drawn == _head(45, pitch=pitch)
