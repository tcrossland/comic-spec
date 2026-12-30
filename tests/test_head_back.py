"""A head from behind (no chin in front of the neck, and the neck inside the collar), and `hairstyle: bald`."""
import math
import re
import xml.etree.ElementTree as ET

import pytest

from comicspec.figure import DEF, HEADS, R, RH, checked, face_points, figure, grounded, head, head_drawn, headphone_parts, mouth, pitched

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


@pytest.mark.parametrize("shape", HEADS)
@pytest.mark.parametrize("yaw", [150, 165, 180, -165, -150])
def test_from_behind_the_chin_shows_only_where_it_is_clear_of_the_neck(shape, yaw):
    down, _, drop = HEADS[shape]
    low = max(y for _, y in face_points(yaw, shape=shape))
    if yaw == 180:                                                    # beyond the neck: no lower than the jaw or the skull
        assert low == pytest.approx(max(drop*R, R), abs=.1)
    elif abs(yaw) == 165:
        assert max(drop*R, R) - .1 <= low < down*R
    else:
        assert low == pytest.approx(down*R)


def past_the_hair(yaw, pitch, shape):
    """How far the jaw's points stand out past the round of short hair, to the left and to the right."""
    pts = face_points(yaw, pitched({"pitch": pitch}, yaw)[0], shape)
    return tuple(max(math.hypot(x, y) - RH for x, y in pts if x*side > 0) for side in (-1, 1))


@pytest.mark.parametrize("shape", [None, "round", "long"])            # a square jaw's corners stand well out, as its shape
@pytest.mark.parametrize("pitch", [-40, -20, 0, 20, 40])
def test_from_directly_behind_no_corner_of_the_jaw_shows_past_short_hair(shape, pitch):
    assert max(past_the_hair(180, pitch, shape)) < 0


@pytest.mark.parametrize("shape", [None, "round", "long"])
@pytest.mark.parametrize("pitch", [-40, -20, 0, 20, 40])
@pytest.mark.parametrize("yaw", [110, 135, 150, 165])
def test_part_way_round_the_jaw_shows_only_on_the_side_the_head_faces(shape, pitch, yaw):
    away, towards = past_the_hair(yaw, pitch, shape)
    assert away < 0 < towards
    assert past_the_hair(-yaw, pitch, shape) == pytest.approx((towards, away))


@pytest.mark.parametrize("shape", HEADS)
@pytest.mark.parametrize("yaw", BEHIND)
def test_from_behind_the_jaw_keeps_its_shape_as_the_head_nods(shape, yaw):
    level = face_points(yaw, shape=shape)
    assert all(face_points(yaw, pitched({"pitch": pitch}, yaw)[0], shape) == level for pitch in (-40, 40))


@pytest.mark.parametrize("yaw", [0, 45, 90])
def test_a_long_jaws_corners_are_lifted_only_from_behind(yaw):
    drop = HEADS["long"][2]
    assert any(y == pytest.approx(drop*R) for _, y in face_points(yaw, shape="long"))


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
@pytest.mark.parametrize("hairstyle", ["short", "bald"])
@pytest.mark.parametrize("yaw", [0, 90, 135, 180])
def test_a_shaded_head_defines_the_clips_it_uses_once_each(keys, hairstyle, yaw):
    svg = drawn(yaw=yaw, light="left", hairstyle=hairstyle, **keys)
    ids = re.findall(r'<clipPath id="(\w+)"', svg)
    assert len(ids) == len(set(ids)) and set(re.findall(r'clip-path="url\(#(\w+)\)"', svg)) <= set(ids)


def test_from_behind_the_shading_of_the_hair_leaves_the_neck_alone():
    """The jaw is shaded where it is drawn; the clip of what goes over the neck is the round of hair and no more."""
    behind, front = head({**DEF, "yaw": 180, "shadow": "solid", "light": "left"})
    (clip,), (jaw,) = (re.findall(r'<clipPath id="sh\w+">(.*?)</clipPath>', part) for part in (front, behind))
    assert clip == f'<circle cx="0" cy="0" r="{RH:.1f}"></circle>' and jaw.startswith("<path")


# ---- bald ----

@pytest.mark.parametrize("yaw", [0, 45, -90, 135, 180])
@pytest.mark.parametrize("line", ["clean", "hatched", "ligne-claire", "wobbly"])
def test_a_bald_head_draws_no_hair_at_any_turn(yaw, line):
    svg = drawn(hairstyle="bald", yaw=yaw, line=line)
    ET.fromstring(svg)
    assert HAIR not in svg and f'r="{RH:.1f}"' not in svg and 'id="fr' not in svg


def test_what_only_hair_shows_does_nothing_on_a_bald_head():
    assert drawn(hairstyle="bald", fringe=True, greying=1) == drawn(hairstyle="bald")


def ear_heights(yaw, pitch):
    svg = "".join(head({**DEF, "hairstyle": "bald", "yaw": yaw, "pitch": pitch}))
    return {float(y) for y in re.findall(r'<ellipse cx="[^"]+" cy="([^"]+)" rx="[^"]+" ry="6"', svg)}


@pytest.mark.parametrize("yaw", [0, 45, -45, 75, 100, -100, 104, 105, *BEHIND])
def test_a_bald_heads_ears_go_down_as_it_looks_down_and_up_as_it_looks_up(yaw):
    (up,), (level,), (down,) = (ear_heights(yaw, pitch) for pitch in (-40, 0, 40))
    assert up < level - .5 and level + .5 < down


@pytest.mark.parametrize("pitch", [-40, 40])
def test_a_bald_heads_ears_never_jump_as_it_turns(pitch):
    heights = [y for yaw in range(181) for y in ear_heights(yaw, pitch)]
    assert len(heights) == 181 and all(abs(a - b) < .3 for a, b in zip(heights, heights[1:]))


@pytest.mark.parametrize("yaw", [0, 100, *BEHIND])
@pytest.mark.parametrize("hairstyle", ["short", "bald"])
def test_headphones_cups_go_down_as_the_head_looks_down(hairstyle, yaw):
    def cups(pitch):
        svg = "".join(head({**DEF, "hairstyle": hairstyle, "headphones": "#123456", "yaw": yaw, "pitch": pitch}))
        return [float(y) for y in re.findall(r'<ellipse cx="[^"]+" cy="([^"]+)"[^>]* fill="#123456"', svg)]
    up, down = cups(-40), cups(40)
    assert up and len(up) == len(down) and max(up) < min(down)


def test_a_nod_moves_a_bald_heads_ears_as_far_from_behind_as_from_the_front():
    for pitch in (-40, -15, 0, 15, 40):
        assert ear_heights(180, pitch) == ear_heights(0, pitch)


@pytest.mark.parametrize("yaw", [0, 45, 90, 100, *BEHIND])
@pytest.mark.parametrize("pitch", [-40, 0, 40])
def test_headphones_cups_go_where_a_bald_heads_ears_do(yaw, pitch):
    (ear,) = ear_heights(yaw, pitch)
    _, cups = headphone_parts(yaw, pitched({"pitch": pitch}, yaw)[0])
    assert {round(y, 1) for _, y, _, _ in cups} == {ear}


@pytest.mark.parametrize("pitch", [-40, 0, 40])
def test_a_tail_keeps_clear_of_a_bald_heads_ears_from_behind_as_it_nods(pitch):
    (ear,) = ear_heights(180, pitch)
    widest = max(head_drawn({**DEF, "hairstyle": "bald", "yaw": 180, "pitch": pitch}))
    assert widest[0] > R + 4 and widest[1] == pytest.approx(ear, abs=1.5)


@pytest.mark.parametrize("pitch", [-40, 0, 40])
def test_the_shadow_on_a_bald_head_comes_as_far_down_from_behind_as_on_the_face(pitch):
    """So its ears, which are shaded, are in the shade when it looks down."""
    def edge(yaw):
        parts = head({**DEF, "hairstyle": "bald", "yaw": yaw, "pitch": pitch, "shadow": True})
        d = re.search(r'<path d="([^"]+)" fill="[^"]+" stroke="none"[^>]* opacity="0.38"', parts[1])[1]
        return max(float(y) for _, y in re.findall(r"(-?[\d.]+) (-?[\d.]+)", d))
    assert edge(180) == edge(0)


def eye_heights(yaw, pitch):
    """How far down each eye in view is, by its glint."""
    svg = "".join(head({**DEF, "yaw": yaw, "pitch": pitch}))
    return sorted(float(y) for y in re.findall(r'<(?:ellipse|circle) cx="[^"]+" cy="([^"]+)"[^>]* fill="#(?:fff|FFFFFF)"', svg))


@pytest.mark.parametrize("yaw", [80, 100, -100, 104])
def test_a_faces_eyes_go_down_as_it_looks_down_on_either_side_of_profile(yaw):
    up, level, down = (eye_heights(yaw, pitch) for pitch in (-40, 0, 40))
    assert up and max(up) < min(level) and max(level) < min(down)


@pytest.mark.parametrize("pitch", [-40, 40])
@pytest.mark.parametrize("past", [4, 10, 14])
def test_a_face_nods_as_far_past_profile_as_short_of_it(past, pitch):
    assert eye_heights(90 + past, pitch)[0] == pytest.approx(eye_heights(90 - past, pitch)[0], abs=.11)


@pytest.mark.parametrize("pitch", [-40, -15, 0, 15, 40])
def test_a_tail_aims_as_high_at_a_mouth_from_behind_as_from_the_front(pitch):
    behind, front = (mouth({**BASE, "yaw": yaw, "pitch": pitch})[1] for yaw in (180, 0))
    assert behind == pytest.approx(front)


@pytest.mark.parametrize("pitch", [-40, 40])
@pytest.mark.parametrize("past", [4, 10, 14])
def test_a_shaded_ear_is_as_far_into_the_shade_past_profile_as_short_of_it(past, pitch):
    def into(yaw):                                                    # how far the ear's middle is above the shade's edge
        svg = "".join(head({**DEF, "hairstyle": "bald", "yaw": yaw, "pitch": pitch, "shadow": True}))
        d = re.search(r'<path d="([^"]+)" fill="[^"]+" stroke="none"[^>]* opacity="0.38"', svg)[1]
        (ear,) = ear_heights(yaw, pitch)
        return max(float(y) for _, y in re.findall(r"(-?[\d.]+) (-?[\d.]+)", d)) - ear
    assert into(90 + past) == pytest.approx(into(90 - past), abs=.21)


@pytest.mark.parametrize("yaw", BEHIND)
@pytest.mark.parametrize("pitch", [-40, 0, 40])
def test_from_behind_a_tail_stops_at_the_round_of_short_hair_however_it_nods(yaw, pitch):
    away = [math.hypot(x, y) for x, y in head_drawn({**DEF, "yaw": yaw, "pitch": pitch}) if y < 0]
    assert max(away) == pytest.approx(RH + 1, abs=.15)


@pytest.mark.parametrize("yaw, side", [(0, 1), (100, -1), (180, -1)])
def test_a_thinking_rings_near_side_goes_up_past_profile_as_the_head_looks_down(yaw, side):
    q = {**DEF, "yaw": yaw, "thinking": True}
    def near(pitch):                                                  # the dots drawn over the head
        svg = head({**q, "pitch": pitch})[1]
        dots = [float(y) for y in re.findall(r'<circle cx="[^"]+" cy="([^"]+)" r="[^"]+" fill="[^"]+" opacity=', svg)]
        return sum(dots)/len(dots)
    assert (near(40) - near(-40))*side > 0


def test_a_bald_heads_beard_still_takes_the_hair_colour():
    assert HAIR in drawn(hairstyle="bald", beard="short")


def ears(svg):
    return [float(x) for x in re.findall(r'<ellipse cx="(-?[\d.]+)" cy="[-\d.]+" rx="[\d.]+" ry="6" fill', svg)]


@pytest.mark.parametrize("yaw, sides", [(0, (-1, 1)), (180, (-1, 1)), (45, (-1,)), (-45, (1,)), (135, (1,)), (-135, (-1,))])
def test_a_bald_heads_ears_show_from_the_front_and_the_back(yaw, sides):
    found = sorted(ears("".join(head({**DEF, "hairstyle": "bald", "yaw": yaw}))))
    assert [math.copysign(1, x) for x in found] == list(sides)


@pytest.mark.parametrize("yaw", range(-180, 181, 15))
def test_a_bald_head_never_loses_or_doubles_an_ear_as_it_turns(yaw):
    assert 1 <= len(set(ears("".join(head({**DEF, "hairstyle": "bald", "yaw": yaw}))))) <= 2


@pytest.mark.parametrize("yaw", [0, 60, 90, 135, 180])
@pytest.mark.parametrize("pitch", [-40, 0, 40])
def test_a_bald_heads_outline_holds_the_skull_and_the_ears_and_is_no_taller_than_the_skull(yaw, pitch):
    q = grounded(checked({**DEF, **BASE, "hairstyle": "bald", "yaw": yaw, "hyaw": yaw, "pitch": pitch}))
    pts = head_drawn(q)
    assert min(y for _, y in pts) == pytest.approx(-R - 1, abs=.2)
    for tag in re.findall(r'<ellipse cx="(-?[\d.]+)" cy="[-\d.]+" rx="([\d.]+)" ry="6" fill', "".join(head(q))):
        x, rx = map(float, tag)
        assert min(px for px, _ in pts) <= x - rx + .1 and x + rx - .1 <= max(px for px, _ in pts)


def test_headphones_sit_on_a_bald_skull_not_on_the_hair_that_isnt_there():
    band, _ = headphone_parts(0, crown=R)
    svg = "".join(head({**DEF, "hairstyle": "bald", "headphones": True}))
    assert f"{band[14][0]:.1f} {band[14][1]:.1f}" in svg
    assert min(y for _, y in band) == pytest.approx(-(R + 2.6), abs=.1)


def test_a_bald_cardboard_back_is_bald():
    bald, short = drawn(cutout="back", hairstyle="bald"), drawn(cutout="back")
    assert 'id="fr' in short and 'id="fr' not in bald


def test_a_bald_head_degrades():
    for d in (.2, .5, 1):
        ET.fromstring(drawn(hairstyle="bald", degrade=d))
        ET.fromstring(drawn(hairstyle="bald", degrade=d, yaw=180))


@pytest.mark.parametrize("keys", [{"line": "hatched"}, {"shadow": "solid"}])
@pytest.mark.parametrize("yaw", [0, 90, 135, 180])
def test_heads_shaded_differently_never_share_a_clips_id(keys, yaw):
    """Figures on one page: with hair, bald, and bald with the ears faded away."""
    page = "".join(drawn(yaw=yaw, light="left", hairstyle=style, degrade=worn, **keys)
                   for style, worn in [("short", 0), ("bald", 0), ("short", .8), ("bald", .8)])
    clips = {}
    for name, shapes in re.findall(r'<clipPath id="(sh\w+)">(.*?)</clipPath>', page):
        assert clips.setdefault(name, shapes) == shapes


@pytest.mark.parametrize("yaw", [0, 45, 90, 135, 180])
@pytest.mark.parametrize("keys", [{"marks": "flush"}, {"shadow": True}])
def test_a_bald_heads_ears_and_skull_are_toned_as_the_face_is(keys, yaw):
    parts = head(checked({**DEF, **BASE, "hairstyle": "bald", "skin": SKIN, "yaw": yaw, **keys}))
    fills = re.findall(r'<ellipse [^>]*ry="6" fill="(#\w+)"', "".join(parts))
    assert fills and SKIN not in fills and len(set(fills)) == 1
    over = r'fill="#\w+" stroke="none"[^>]* opacity=|<g opacity='         # the flush, or the shadow's ink, over the skin
    assert re.search(over, parts[1])


def test_a_bald_heads_ears_leave_no_shading_behind_once_they_have_faded():
    for yaw in (0, 180):
        svg = drawn(hairstyle="bald", yaw=yaw, degrade=.8, shadow="solid", light="left")
        assert ' ry="6"' in drawn(hairstyle="bald", yaw=yaw, shadow="solid", light="left") and ' ry="6"' not in svg
