"""Hands with fingers: `throw`, `grasp`, and an `open` hand drawn large; their shadow, their palms and their size."""
import math
import re
import xml.etree.ElementTree as ET

import pytest

from comicspec import to_svg
from comicspec.figure import arm_points, extent, figure
from comicspec.geometry import INK, inside
from comicspec.hands import _CREASES, _KNUCKLES, BEHIND, DETAIL, FINGERED, FINGERS_AT, HAND_SHAPES, OUTLINES, R_HAND, REACH, hand, palm_out
from comicspec.sheet import sheet_spec

SKIN = "#D9B08C"
ANGLES = range(-180, 180, 30)
BIG = FINGERS_AT


def _flat(d, n=8):
    """The points along each closed path of a hand, its curves cut into `n` straight pieces."""
    out = []
    for c, nums in re.findall(r"([MLQ])([^MLQZ]*)", d):
        v = [float(x) for x in re.findall(r"-?[\d.]+", nums)]
        if c == "Q":
            (x0, y0), (x1, y1, x2, y2) = out[-1], v
            out += [((1-t)**2*x0 + 2*t*(1-t)*x1 + t*t*x2, (1-t)**2*y0 + 2*t*(1-t)*y1 + t*t*y2) for t in (i/n for i in range(1, n + 1))]
        else:
            out.append((v[0], v[1]))
    return out


def _outlines(svg):
    return [_flat(d) for d in re.findall(rf'<path d="([^"]+)" fill="{SKIN}"', svg)]


def _crossings(pts):
    """How many times a closed outline crosses itself."""
    side = lambda a, b, c: (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
    segs = [(a, b) for a, b in zip(pts, [*pts[1:], pts[0]]) if a != b]
    return sum(side(*p, q[0])*side(*p, q[1]) < -1e-9 and side(*q, p[0])*side(*q, p[1]) < -1e-9
               for i, p in enumerate(segs) for q in segs[i + 2:])


def _tips(pts, at=(0, 0), beyond=8.5):
    """How many separate fingers stick out past a circle round the wrist."""
    out = [math.dist(q, at) > beyond for q in pts]
    return sum(a and not b for a, b in zip(out, [*out[1:], out[0]]))


def _page(zoom=1, view="desktop", **fig):
    return to_svg({"page": {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
                   "panels": [{"camera": [300, 300, zoom], "background": "plain", "figures": [{"x": 300, "y": 330, "skin": SKIN, **fig}]}]}, view)


@pytest.mark.parametrize("fore", ANGLES)
@pytest.mark.parametrize("thumb", [1, -1])
@pytest.mark.parametrize("shape", ["open", "throw", "grasp"])
def test_the_fingers_stay_on_the_hand_at_every_angle(shape, thumb, fore):
    drawn = _outlines(hand(shape, (40, -30), fore, thumb, SKIN, INK, size=BIG))
    assert len(drawn) == (1 + len(BEHIND) if shape == "grasp" else 1)
    r = math.radians(fore)
    for pts in drawn:
        assert _crossings(pts) == 0   # no finger cut off from the palm by a loop
        assert all(math.dist(q, (40, -30)) <= REACH.get(shape, 15) for q in pts)
    front = drawn[-1]
    assert inside((40, -30), front)
    if shape != "grasp":
        assert _tips(front, (40, -30)) == 5
    far = max(front, key=lambda q: (q[0] - 40)*math.sin(r) + (q[1] + 30)*math.cos(r))
    assert (far[0] - 40)*math.sin(r) + (far[1] + 30)*math.cos(r) > 13   # they point along the forearm


def test_a_throws_fingers_spread_and_a_grasps_come_round_to_the_thumb():
    throw, = _outlines(hand("throw", (0, 0), 0, 1, SKIN, INK))
    grasp, = _outlines(hand("grasp", (0, 0), 0, 1, SKIN, INK))
    width = lambda pts: max(x for x, _ in pts) - min(x for x, _ in pts)
    assert width(throw) > 1.3*width(grasp)
    assert inside((5.5, 12.3), grasp) and not inside((6, 9.5), grasp) and inside((9, 5), grasp)   # the finger, a gap for what is held, the thumb


@pytest.mark.parametrize("shape, lines", [("open", _KNUCKLES), ("open", _CREASES), ("throw", _KNUCKLES), ("throw", _CREASES)])
def test_the_lines_on_a_large_hand_lie_on_it(shape, lines):
    path = (FINGERED if shape in FINGERED else OUTLINES)[shape]
    outline = _flat("".join(c + " ".join(f"{a} {b}" for a, b in pts) for c, pts in path))
    assert all(inside(q, outline) for line in lines for _, pts in line for q in pts)


def test_an_open_hand_has_fingers_only_once_it_is_drawn_large():
    small, below, large = (hand("open", (0, 0), 0, 1, SKIN, INK, size=k) for k in (1, BIG - .01, BIG))
    assert small == below != large
    assert _tips(_outlines(small)[0]) == 2 and _tips(_outlines(large)[0]) == 5   # a mitten and its thumb, then five


@pytest.mark.parametrize("shape", HAND_SHAPES)
def test_a_large_hand_is_its_small_one_but_for_the_shapes_with_fingers(shape):
    small, large = (hand(shape, (0, 0), 30, 1, SKIN, INK, size=k) for k in (1, 3))
    assert (small == large) == (shape not in ("open", "throw", "grasp"))


def test_the_size_that_counts_is_the_one_on_the_page():
    fingers = lambda svg: any(_tips(pts, pts[0], 9) > 2 for pts in _outlines(svg))
    hands = {"armA": [-90, 0], "armB": [90, 0]}
    mitten, zoomed, scaled, both = (_page(**hands), _page(zoom=2, **hands), _page(s=2, **hands), _page(zoom=.5, s=2, **hands))
    count = lambda svg: max(len(p) for p in _outlines(svg))
    assert count(mitten) == count(both) < count(zoomed) == count(scaled)
    assert not fingers(mitten)


def test_a_large_cardboard_back_keeps_the_plain_hand():   # its brown line thickens with it, and would clog fingers
    card = lambda k: re.findall(r'<path d="([^"]+)" fill="#C8A878"', figure(cutout="back", s=k))
    assert card(3) == card(1)


@pytest.mark.parametrize("which, thumb, palm", [("A", 1, False), ("A", -1, True), ("B", 1, True), ("B", -1, False)])
def test_which_side_of_a_hand_shows(which, thumb, palm):
    assert palm_out(which, thumb) is palm


def _seen(yaw, shape, up=True, zoom=3):
    """The (thumb side, palm) of hand A as a figure draws it, its arm up or down."""
    pose = {"yaw": yaw, "armA": (170, 0) if up else (10, 0)}
    art = figure(**pose, handA=shape, skin=SKIN, zoom=zoom)
    at, fore = arm_points({**pose, "x": 0, "y": 0, "s": 1}, "A")[2], 170 if up else 10
    found = [(t, p) for t in (1, -1) for p in (True, False) if hand(shape, at, fore, t, SKIN, INK, palm=p, size=zoom) in art]
    assert len(found) == 1
    return found[0]


@pytest.mark.parametrize("shape", ["throw", "open"])
def test_a_raised_palm_goes_the_way_the_figure_faces(shape):
    assert _seen(0, shape)[1] and not _seen(180, shape)[1]


def test_a_hanging_open_hand_keeps_its_thumb_by_the_body_and_a_small_one_isnt_turned():
    assert _seen(0, "open", up=False) == (1, False)
    pose = {"armA": (170, 0), "skin": SKIN}
    at = arm_points({**pose, "x": 0, "y": 0, "s": 1}, "A")[2]
    assert hand("open", at, 170, 1, SKIN, INK) in figure(**pose)


def test_a_turned_figures_thumb_still_points_the_way_it_faces():
    assert _seen(60, "throw")[0] == _seen(60, "open")[0] == 1 and _seen(-60, "throw")[0] == -1


@pytest.mark.parametrize("shape", HAND_SHAPES)
@pytest.mark.parametrize("keys", [{"line": "hatched"}, {"shadow": "solid"}, {"line": "hatched", "shadow": "solid"}])
def test_a_large_hand_takes_the_figures_shadow_and_a_small_one_doesnt(shape, keys):
    clips = lambda zoom, **kw: figure(armA=(-150, 0), armB=(150, 0), zoom=zoom, **keys, **kw).count("<clipPath")
    parts = 1 + len(BEHIND) if shape == "grasp" else 1
    assert clips(2, hands=shape) == clips(1, hands=shape) + 2*parts
    art = figure(armA=(-150, 0), armB=(150, 0), zoom=2, hands=shape, **keys)
    ET.fromstring(f"<svg>{art}</svg>")
    ids = re.findall(r'<(?:clipPath|mask) id="([^"]+)"', art)
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("shape", ["open", "throw", "grasp"])
def test_a_degraded_large_hand_softens_to_the_circle(shape):
    drawn = hand(shape, (0, 0), 0, 1, SKIN, INK, dg=1, size=3)
    assert drawn.count("<path") == 1   # no crease, and no finger behind
    v = [float(x) for x in re.findall(r"-?[\d.]+", re.search(r' d="([^"]+)"', drawn)[1])]
    assert all(math.hypot(a, b) == pytest.approx(R_HAND, abs=.08) for a, b in zip(v[::2], v[1::2]))
    assert hand(shape, (0, 0), 0, 1, SKIN, INK, dg=.4, size=3).count("<path") > 1


@pytest.mark.parametrize("shape", ["throw", "grasp"])
@pytest.mark.parametrize("keys", [{"dissolve": True}, {"double": True}, {"outline": "wavering"}, {"line": "wobbly"}, {"line": "ligne-claire"},
                                  {"style": "noir"}, {"cutout": "edge"}, {"coat": "suit"}, {"hold": ["mug", "A"]}])
@pytest.mark.parametrize("zoom", [1, 2.5])
def test_the_new_shapes_draw_with_everything_a_figure_does(shape, keys, zoom):
    ET.fromstring(_page(zoom=zoom, handB=shape, **keys))


@pytest.mark.parametrize("shape", ["throw", "grasp"])
@pytest.mark.parametrize("fore", [0, 45, 90, 180, -135])
def test_a_camera_that_frames_a_figure_takes_in_the_whole_hand(shape, fore):
    pose = {"x": 0, "y": 0, "s": 1, "armA": (fore, 0), "handA": shape}
    x0, y0, x1, y1 = extent(pose)
    drawn = _outlines(hand(shape, arm_points(pose, "A")[2], fore, -1, SKIN, INK, size=3))
    assert all(x0 <= x <= x1 and y0 <= y <= y1 for pts in drawn for x, y in pts)


def test_a_camera_leaves_no_more_room_for_a_hand_in_a_pocket():
    assert extent({"pocket": "both", "hands": "throw"}) == extent({"pocket": "both"})


def test_the_cameras_zoom_is_no_key_of_a_figure():
    with pytest.raises(ValueError, match="zoom"):
        to_svg({"page": {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
                "panels": [{"camera": [300, 300, 1], "figures": [{"x": 300, "y": 330, "zoom": 3}]}]})


@pytest.mark.parametrize("key", ["hands", "handA", "handB"])
@pytest.mark.parametrize("bad", [float("nan"), float("inf"), True, 3, "wave", ["throw"]])
def test_a_shape_that_is_none_is_refused_from_a_figure_a_strip_and_a_sheet(key, bad):
    for draw in (lambda: figure(**{key: bad}), lambda: _page(**{key: bad}), lambda: to_svg(sheet_spec("kim", {key: bad}))):
        with pytest.raises(ValueError, match=f"{key}: no .*; use one of .*throw, grasp"):
            draw()


@pytest.mark.parametrize("key", ["hands", "handA", "handB"])
def test_a_null_shape_is_the_default(key):
    assert figure(**{key: None}) == figure() and _page(**{key: None}) == _page()


def test_every_line_table_names_a_shape():
    assert {*DETAIL, *FINGERED, *REACH} <= set(HAND_SHAPES)
