"""A person's proportions: `head_size` and `build`."""
import importlib
import re

import pytest

from comicspec.poses import with_pose
from comicspec.spec import to_svg

F = importlib.import_module("comicspec.figure")   # the package exports a function of the same name
YAWS = (0, 30, 60, 90, 120, 150, 180, -45, -90, -135)
SIZES = (.5, .7, 1.3, 1.5)
SKIN, COAT = "#F1D3B5", "#445566"


def _person(**keys):
    return F.checked({**F.DEF, **keys})


def _ys(points):
    return [y for _, y in points]


# --- as before

def test_the_usual_size_and_build_draw_as_if_not_given():
    for look in ({}, {"coat": "long", "yaw": 150}, {"line": "hatched", "yaw": 40}, {"degrade": .5}):
        assert F.figure(**look) == F.figure(**look, head_size=1, build=0) == F.figure(**look, head_size=1.0, build=0.0)
        assert F.figure(**look) == F.figure(**look, head_size=None, build=None)


# --- head_size

@pytest.mark.parametrize("yaw", YAWS)
@pytest.mark.parametrize("size", SIZES)
def test_a_head_is_sized_about_the_neck(size, yaw):
    """The head's outline is the usual one scaled about the point it turns on, whatever its tilt and nod."""
    pose = {"yaw": yaw, "tilt": 12, "pitch": 10}
    neck = (1.5*F.sn(yaw), F.NECK)
    for (x0, y0), (x, y) in zip(F.head_outline(pose), F.head_outline({**pose, "head_size": size})):
        assert (x - neck[0], y - neck[1]) == pytest.approx((size*(x0 - neck[0]), size*(y0 - neck[1])))


@pytest.mark.parametrize("size", SIZES)
def test_the_mouth_and_the_silhouette_go_with_the_head(size):
    pose = {"yaw": 40, "tilt": -8, "hairstyle": "wavy"}
    neck = (1.5*F.sn(40), F.NECK)
    (x0, y0), (x, y) = F.mouth(pose), F.mouth({**pose, "head_size": size})
    assert (x - neck[0], y - neck[1]) == pytest.approx((size*(x0 - neck[0]), size*(y0 - neck[1])))
    ink = F.INK_PAD   # the outline's ink stays as wide, so it is all that keeps the two from being in proportion
    usual, sized = (min(_ys(F.head_silhouette({**pose, "head_size": k}))) - F.NECK for k in (1, size))
    assert sized == pytest.approx(size*usual, abs=ink*abs(1 - size) + .05)


def _group(svg, start):
    """The markup of the group whose tag begins at `start`, to its close."""
    depth = 0
    for m in re.finditer(r"<g\b[^>]*>|</g>", svg[start:]):
        depth += 1 if m[0] != "</g>" else -1
        if not depth:
            return svg[start:start + m.end()]
    raise AssertionError("no close")


@pytest.mark.parametrize("size", SIZES)
def test_a_sized_heads_ink_is_as_wide_as_the_bodys(size):
    svg = F.figure(hairstyle="bald", skin=SKIN, head_size=size)
    m = re.search(rf"<g [^>]*scale\({size:.2f}\)[^>]*>(?=<ellipse)", svg)
    head = _group(svg, m.start())
    outline = re.search(rf'<path d="[^"]*" fill="{SKIN}"[^>]*stroke-width="([\d.]+)"', head)
    assert float(outline[1])*size == pytest.approx(1.9, abs=.01)


@pytest.mark.parametrize("size", SIZES)
def test_a_sized_heads_hatching_lies_as_the_bodys_does(size):
    """As many strokes to a length of the page: a head half the size takes about half as many."""
    def strokes(k):   # those of the one path that is many strokes
        svg = F.head(_person(line="hatched", hairstyle="bald", yaw=180, head_size=k))[1]
        return max(d.count("M") for d in re.findall(r' d="([^"]*)"', svg))
    assert strokes(1) > 20
    assert strokes(size)/strokes(1) == pytest.approx(size, rel=.25)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("yaw", [0, 45, 90, -60])
def test_a_facepalm_covers_the_face_at_any_size(size, yaw):
    q = with_pose("she", {}, {"pose": "facepalm"}, {"yaw": yaw, "pose": "facepalm", "head_size": size})
    near = "A" if yaw > 0 else "B"
    hand = F.arm_points(q, near)[2]
    outline = F.head_outline(q)
    assert min(x for x, _ in outline) < hand[0] < max(x for x, _ in outline)
    assert min(_ys(outline)) < hand[1] < max(_ys(outline))


def test_an_avatar_keeps_the_usual_head():
    assert F.portrait(head_size=.6) == F.portrait()


# --- build

@pytest.mark.parametrize("yaw", YAWS)
def test_a_build_broadens_the_body_from_every_side_and_no_higher(yaw):
    thin, stout = (F.widths(_person(yaw=yaw, build=b)) for b in (0, 1))
    assert all(b > 1.3*a for a, b in zip(thin, stout))
    assert all(b > a for a, b in zip(F.girths(_person()), F.girths(_person(build=1))))
    assert F.head_outline({"yaw": yaw, "build": 1}) == F.head_outline({"yaw": yaw})


@pytest.mark.parametrize("look", [{}, {"line": "hatched"}, {"legA": {"forward": 90, "knee": 90},
                                                           "legB": {"forward": 90, "knee": 90}, "yaw": 60}])
def test_a_build_thickens_bare_legs_under_a_skirt(look):
    def widths(build):   # of each leg's skin and of the outline under it
        svg = F.figure(skirt=True, skin=SKIN, build=build, **look)
        return re.findall(rf'stroke-width="([\d.]+)"[^>]*></path><path [^>]*stroke="{SKIN}" stroke-width="([\d.]+)"', svg)
    assert widths(0)[-2:] == [("10", "6.5")]*2
    assert widths(1)[-2:] == [("12.5", "9.0")]*2


def test_a_build_goes_over_the_shape_keys():
    plain, shaped = (F.widths(_person(build=.5, **k)) for k in ({}, {"waist": 1, "shoulders": 1, "hips": 1}))
    assert shaped[0] > plain[0] and shaped[1] < plain[1] and shaped[2] > plain[2]


def _sole(**keys):
    """The y of a figure's lowest shoe edge, on the ground at 425."""
    svg = F.figure(ground=425, shoes="#123456", **keys)
    drop = float(re.search(r'<g transform="translate\(\S+ (\S+)\)', svg)[1])
    return drop + max(float(cy) + float(ry) for cy, ry in
                      re.findall(r'cy="(\S+)" rx="\S+" ry="(\S+)" fill="#123456"', svg))


@pytest.mark.parametrize("build", [.4, 1])
@pytest.mark.parametrize("pose", [{}, {"legA": {"forward": 90, "knee": 90}, "legB": {"forward": 90, "knee": 90}, "yaw": 60}])
def test_a_stout_figure_stands_where_the_usual_one_does(pose, build):
    assert _sole(**pose, build=build) == pytest.approx(_sole(**pose), abs=.15)


@pytest.mark.parametrize("build", [0, .5, 1])
def test_a_coat_covers_the_tops_of_the_legs(build):
    """The legs' round tops, drawn over the torso, stay under the coat's skirt."""
    p = _person(coat="long", coat_colour=COAT, build=build, yaw=150)
    top = max(float(y) for y in re.findall(r"^<path d=\"M\S+ (\S+)", F.coat_skirt(p, F.INK)))
    _, leg, _, _ = F.girths(p)
    assert top < -2 - leg/2 - 1.8   # the hip, the leg's radius and its outline


@pytest.mark.parametrize("yaw", [130, 180, -120])
def test_a_long_coats_collar_goes_round_a_thick_neck(yaw):
    p = _person(coat="long", yaw=yaw, build=1)
    d = re.search(r'd="([^"]*)"', F.coat_collar(p, F.INK, 3*F.sn(yaw)))[1]
    x0, x1 = map(float, re.search(r"(\S+) -83 H(\S+)", d).groups())
    x, neck = 1.5*F.sn(yaw), F.girths(p)[3]
    assert x0 < x - neck and x1 > x + neck


# --- what frames them

@pytest.mark.parametrize("look", [{"head_size": 1.5, "hairstyle": "spiky"}, {"head_size": .5}, {"build": 1},
                                  {"head_size": 1.5, "headphones": True, "build": 1},
                                  {"cutout": "back", "head_size": 1.5, "build": 1}, {"cutout": "edge", "head_size": 1.5}])
def test_a_camera_frames_the_whole_of_them(look):
    x0, y0, x1, y1 = F.extent(look)
    head = F.head_silhouette(look)
    assert y0 <= min(_ys(head)) + 1 and x0 <= min(x for x, _ in head) + 1 and x1 >= max(x for x, _ in head) - 1
    if not look.get("cutout"):
        arm = F.girths(_person(**look))[0]/2 + 1.8   # and the outside of each sleeve
        shoulders = [F.arm_points(look, w)[0][0] for w in "AB"]
        assert x0 <= min(shoulders) - arm and x1 >= max(shoulders) + arm


def test_a_small_heads_top_is_framed_close():
    """The box follows the head down, or a close shot would leave a gap above it."""
    assert F.extent({"head_size": .5})[1] == pytest.approx(F.NECK + .5*(F.extent({})[1] - F.NECK))


@pytest.mark.parametrize("size", [1, 1.5])
def test_a_character_sheet_frames_a_large_head(size):
    from comicspec.sheet import _body_cam, _head_cam
    pose = {"ground": 425, "head_size": size, "hairstyle": "spiky"}
    top = min(_ys(F.head_silhouette(pose)))
    for cam, h in ((_body_cam(pose, 300), 300), (_head_cam(pose, 200), 200)):
        assert cam[1] - h/2/cam[2] < top


# --- what the keys take

@pytest.mark.parametrize("key, low, high", [("head_size", .5, 1.5), ("build", 0, 1)])
def test_the_keys_take_a_number_in_range(key, low, high):
    for ok in (low, high):
        F.figure(**{key: ok})
    for bad in (low - .01, high + .01, float("nan"), float("inf"), 10**400, True, "1", [1]):
        with pytest.raises(ValueError, match=rf"^{key} must be a number from "):
            F.figure(**{key: bad})


def _strip(**keys):
    return {"title": "t", "lang": "en", "page": {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "cast": {"kim": {"skin": SKIN}},
            "panels": [{"camera": {"frame": "kim"}, "figures": [{"who": "kim", "x": 300, "y": 330, **keys}],
                        "balloons": [{"text": "HELLO.", "at": [.3, .1], "speaker": "kim"}]}]}


def test_null_in_a_spec_is_the_usual_figure_tail_and_frame_included():
    assert to_svg(_strip(head_size=None, build=None)) == to_svg(_strip()) != to_svg(_strip(head_size=.7, build=1))


@pytest.mark.parametrize("key", ["head_size", "build"])
def test_null_in_a_cast_file_is_refused_by_name_on_its_sheet(key):
    from comicspec.sheet import sheet_spec
    with pytest.raises(ValueError, match=rf"{key} must be a number from "):
        to_svg(sheet_spec("kim", {"skin": SKIN, key: None}))


@pytest.mark.parametrize("key", ["head_size", "build"])
def test_a_cephalopod_takes_neither(key):
    spec = _strip()
    spec["cast"]["kim"] = {"kind": "cephalopod", key: .8}
    with pytest.raises(ValueError, match=key):
        to_svg(spec)
