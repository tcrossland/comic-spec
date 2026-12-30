"""A head from behind (no chin in front of the neck, and the neck inside the collar)."""
import math
import re

import pytest

from comicspec.figure import DEF, RH, figure, head

BASE = {"x": 300, "y": 330}
SKIN, HAIR, TOP = "#F0C8A0", "#A05010", "#207050"
BEHIND = [110, 135, 180, -150, -110]


def drawn(**keys):
    return figure(**{**BASE, "skin": SKIN, "hair": HAIR, "top": TOP, **keys})


def at(svg, what):
    """Where the only shape that `what` matches starts."""
    found = [m.start() for m in re.finditer(what, svg)]
    assert len(found) == 1, (what, len(found))
    return found[0]


NECK = r'<path d="M[-\d.]+ -66 V-8[04] H[-\d.]+ V-66Z"'
TORSO = rf'<path d="M[-\d.]+ -68 [^"]+" fill="{TOP}"'
BACK_OF_HAIR = rf'<circle cx="0" cy="0" r="{RH:.1f}" fill="{HAIR}"'


# ---- from behind ----

@pytest.mark.parametrize("yaw", BEHIND)
def test_from_behind_the_neck_is_over_the_jaw_and_under_the_top_and_the_hair(yaw):
    svg = drawn(yaw=yaw)
    behind, front = head({**DEF, "skin": SKIN, "hair": HAIR, "yaw": yaw})
    assert SKIN in behind and SKIN not in front                       # the jaw goes with what is behind the body
    jaw = svg.index(behind)
    assert jaw < at(svg, NECK) < at(svg, TORSO) < at(svg, BACK_OF_HAIR)


@pytest.mark.parametrize("yaw", [0, 45, -45, 90, -90])
def test_from_the_front_the_neck_is_over_the_top_and_under_the_face(yaw):
    svg = drawn(yaw=yaw)
    behind, front = head({**DEF, "skin": SKIN, "hair": HAIR, "yaw": yaw})
    assert SKIN not in behind and SKIN in front
    assert at(svg, TORSO) < at(svg, NECK) < svg.index(front)


def test_the_neck_follows_the_body_and_the_jaw_follows_the_head():
    looking_back = drawn(yaw=60, hyaw=130)                            # the body in front view, the head from behind
    assert at(looking_back, TORSO) < at(looking_back, NECK) < at(looking_back, BACK_OF_HAIR)
    over_the_shoulder = drawn(yaw=150, hyaw=80)                       # the body from behind, the face in view
    assert at(over_the_shoulder, NECK) < at(over_the_shoulder, TORSO)
    assert not re.search(BACK_OF_HAIR, over_the_shoulder)


@pytest.mark.parametrize("coat, piece", [("long", "-83 H"), ("mac", "-67 Q")])
def test_from_behind_a_coats_collar_or_hood_is_over_the_neck(coat, piece):
    svg = drawn(yaw=180, coat=coat)
    assert at(svg, NECK) < svg.index(piece, at(svg, NECK)) < at(svg, BACK_OF_HAIR)


@pytest.mark.parametrize("yaw", BEHIND)
@pytest.mark.parametrize("pitch", [-40, 0, 40])
def test_from_behind_short_hair_is_one_round_with_no_lock_or_ear_past_its_edge(yaw, pitch):
    _, front = head({**DEF, "hair": HAIR, "yaw": yaw, "pitch": pitch})
    assert "<ellipse" not in front
    xy = [(float(x), float(y)) for d in re.findall(r' d="([^"]+)"', front)
          for x, y in re.findall(r"(-?[\d.]+) (-?[\d.]+)", re.sub(r"A\S+ \S+ 0 [01] [01]", "", d))]
    assert all(math.hypot(x, y) <= RH + .1 for x, y in xy)


@pytest.mark.parametrize("keys", [{"line": "hatched"}, {"shadow": "solid"}, {"line": "hatched", "shadow": "solid"}])
@pytest.mark.parametrize("yaw", [0, 90, 135, 180])
def test_a_shaded_head_defines_the_clips_it_uses_once_each(keys, yaw):
    svg = drawn(yaw=yaw, light="left", **keys)
    ids = re.findall(r'<clipPath id="(\w+)"', svg)
    assert len(ids) == len(set(ids)) and set(re.findall(r'clip-path="url\(#(\w+)\)"', svg)) <= set(ids)


def test_from_behind_the_shading_of_the_hair_leaves_the_neck_alone():
    """The jaw is shaded where it is drawn; the clip of what goes over the neck is the round of hair and no more."""
    behind, front = head({**DEF, "yaw": 180, "shadow": "solid", "light": "left"})
    (clip,), (jaw,) = (re.findall(r'<clipPath id="sh\w+">(.*?)</clipPath>', part) for part in (front, behind))
    assert clip == f'<circle cx="0" cy="0" r="{RH:.1f}"></circle>' and jaw.startswith("<path")
