"""A home at Christmas: the `living_room` background, and the `fir_tree`, `cat` and `sofa` props."""
import re
import xml.etree.ElementTree as ET

import pytest

from comicspec import to_svg
from comicspec.home import (BAUBLES, COAT, EYE, FIR, HALL, NET, NIGHT, POT, SOFA, STAR, WALL, cat, fir_tree,
                            living_room, sofa)
from comicspec.scenes import BACKGROUNDS, PROPS
from comicspec.spec import _props

BAD = [float("nan"), float("inf"), True, None, "1"]
NOT_BOOL = [float("nan"), float("inf"), None, "yes", 1]
NOT_HEX = [float("nan"), True, None, "white"]


def _parsed(svg):
    return ET.fromstring(f"<svg>{svg}</svg>")


def _placing(svg):
    """The numbers in the transform of the group that places a prop."""
    return [float(v) for v in re.findall(r"-?[\d.]+", re.match(r'<g transform="([^"]+)">', svg)[1])]


def test_the_room_and_its_props_are_registered():
    assert BACKGROUNDS["living_room"] is living_room and PROPS["fir_tree"] is fir_tree and PROPS["cat"] is cat
    assert PROPS["sofa"] is sofa


@pytest.mark.parametrize("item", [
    {"type": "fir_tree"}, {"type": "fir_tree", "state": "bare", "s": .5, "color": "#3E6E8E"},
    {"type": "fir_tree", "state": "netted", "rot": -76}, {"type": "fir_tree", "state": "fallen"},
    {"type": "cat"}, {"type": "cat", "pose": "crouch", "facing": "left", "s": 2},
    {"type": "cat", "pose": "wash", "color": "#3A3A44"},
    {"type": "sofa"}, {"type": "sofa", "w": 200, "cushions": 3, "seat": 370, "back": 300, "color": "#5E7D8A"},
])
@pytest.mark.parametrize("style", ["colour", "noir", "manga-bw"])
def test_each_prop_draws_and_parses_in_every_style(item, style):
    _parsed(_props([item], style))


def test_a_strip_in_the_living_room_renders_as_plain_svg():
    spec = {"page": {"width": 600, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "panels": [{"camera": [310, 260, 1], "background": {"type": "living_room", "door_x": 520, "window_x": 90},
                        "under": [{"type": "fir_tree", "x": 200, "state": "fallen"}],
                        "over": [{"type": "cat", "x": 330, "y": 398, "pose": "wash"}]}]}
    svg = to_svg(spec)
    ET.fromstring(svg)
    assert "<image" not in svg and "foreignObject" not in svg and "<script" not in svg


# ---------------- living room ----------------
def test_a_living_room_has_a_door_onto_the_hall_and_a_window_onto_the_night():
    room = living_room()
    _parsed(room)
    assert WALL in room and HALL in room and NIGHT in room


def test_door_and_window_false_leave_each_off():
    assert HALL not in living_room(door=False) and NIGHT in living_room(door=False)
    assert NIGHT not in living_room(window=False) and HALL in living_room(window=False)


def test_door_x_and_window_x_move_each_along_the_wall():
    def shifts(room):
        return sorted(float(v) for v in re.findall(r'translate\((-?[\d.]+) 0\)', room))

    assert shifts(living_room()) == [0, 0]
    assert shifts(living_room(door_x=520, window_x=90)) == [-400, 424]


def test_a_living_room_takes_its_wall_and_floor_colours():
    room = living_room(wall="#C9D3BF", floor="#8A6A4A")
    assert "#C9D3BF" in room and "#8A6A4A" in room and WALL not in room


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"{key} must be a number from") for key in ("door_x", "window_x") for bad in BAD],
    *[({key: bad}, f"{key} must be true or false, not {bad!r}") for key in ("door", "window") for bad in NOT_BOOL],
    *[({key: bad}, f"{key} must be a hex colour") for key in ("wall", "floor") for bad in NOT_HEX],
])
def test_a_living_room_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^living_room: {re.escape(msg)}"):
        living_room(**kw)


# ---------------- fir tree ----------------
def test_a_dressed_tree_has_baubles_tinsel_and_a_star_and_a_bare_one_none():
    dressed, bare = fir_tree(), fir_tree(state="bare")
    assert all(c in dressed for c in BAUBLES) and STAR in dressed
    assert STAR not in bare and BAUBLES[2] not in bare and POT in bare and FIR not in bare   # its tiers are shades of FIR
    assert len(list(_parsed(dressed).iter("circle"))) == 16   # eight baubles, each with a highlight


def test_a_netted_tree_is_bound_in_a_net_with_no_pot():
    netted = fir_tree(state="netted")
    assert NET in netted and POT not in netted and STAR not in netted


def test_a_fallen_tree_lies_on_its_side_with_five_baubles_rolled_off_and_its_star_on_the_floor():
    fallen = fir_tree(state="fallen")
    assert "rotate(86)" in fallen and POT in fallen
    assert len(list(_parsed(fallen).iter("circle"))) == 16 + 10
    assert fallen.count('rotate(24)') == 1   # the star, off the tip and on the floor


def test_a_tree_stands_on_its_point_turned_and_scaled():
    assert _placing(fir_tree(x=100, y=400, rot=-76, s=2)) == [100, 400, -76, 2]


def test_a_tree_takes_its_colour():
    assert "#3E6E8E" not in fir_tree() and fir_tree(color="#3E6E8E") != fir_tree()


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"{key} must be a number from") for key in ("x", "y", "s", "rot") for bad in BAD],
    ({"s": 0}, "s must be a number from"),
    *[({"state": bad}, "state must be one of bare, dressed, netted, fallen") for bad in (*BAD, "felled")],
    *[({"color": bad}, "color must be a hex colour") for bad in NOT_HEX],
])
def test_a_tree_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^fir_tree: {re.escape(msg)}"):
        fir_tree(**kw)


# ---------------- cat ----------------
def test_each_pose_draws_a_different_cat():
    sit, crouch, wash = (cat(pose=p) for p in ("sit", "crouch", "wash"))
    assert len({sit, crouch, wash}) == 3
    for svg in (sit, crouch, wash):
        _parsed(svg)


def test_a_washing_cat_shuts_its_eyes_and_the_others_keep_them_open():
    def eyes(svg):
        return sum(e.get("fill") == EYE for e in _parsed(svg).iter("ellipse"))

    assert eyes(cat()) == 2 and eyes(cat(pose="crouch")) == 2 and eyes(cat(pose="wash")) == 0


def test_facing_left_mirrors_the_cat():
    assert _placing(cat(x=100, y=400, s=2)) == [100, 400, 2, 2]
    assert _placing(cat(x=100, y=400, s=2, facing="left")) == [100, 400, -2, 2]


def test_a_cat_takes_its_coat():
    assert COAT in cat() and "#3A3A44" in cat(color="#3A3A44") and COAT not in cat(color="#3A3A44")


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"{key} must be a number from") for key in ("x", "y", "s") for bad in BAD],
    ({"s": 0}, "s must be a number from"),
    *[({"pose": bad}, "pose must be one of sit, crouch, wash") for bad in (*BAD, "pounce")],
    *[({"facing": bad}, "facing must be one of right, left") for bad in (*BAD, "up")],
    *[({"color": bad}, "color must be a hex colour") for bad in NOT_HEX],
])
def test_a_cat_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^cat: {re.escape(msg)}"):
        cat(**kw)


# ---------------- sofa ----------------
def _rects(svg):
    return [{k: float(r.get(k)) for k in ("x", "y", "width", "height")} for r in _parsed(svg).iter("rect")]


def test_a_sofa_has_as_many_cushions_on_its_seat_as_on_its_back():
    for n in (1, 2, 4):
        assert sum(r["height"] == 22 for r in _rects(sofa(cushions=n))) == n   # the seat cushions
        assert len(_rects(sofa(cushions=n))) == 2 + 2 + 2*n + 2   # feet, frame and base, cushions, arms


def test_a_sofa_is_w_wide_centred_on_x():
    rects = _rects(sofa(x=200, w=260))
    assert min(r["x"] for r in rects) == 70 and max(r["x"] + r["width"] for r in rects) == 330


def test_its_seat_and_back_sit_where_they_are_asked():
    rects = _rects(sofa(seat=370, back=300))
    assert any(r["y"] == 366 and r["height"] == 22 for r in rects)   # a seat cushion, its top 4 above the seat
    assert any(r["y"] == 300 for r in rects)   # a back cushion


def test_a_sofa_takes_its_colour():
    assert SOFA in sofa() and "#5E7D8A" in sofa(color="#5E7D8A") and SOFA not in sofa(color="#5E7D8A")


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"{key} must be a number from") for key in ("x", "w", "seat", "back") for bad in BAD],
    ({"w": 100}, "w must be a number from 120 to 2000"),
    ({"seat": 390}, "seat must be a number from"),
    ({"seat": 384, "back": 360}, "back must be at least 30 above the seat (seat 384), not 360"),
    *[({"cushions": bad}, "cushions must be a whole number from 1 to 4") for bad in (*BAD, 0, 5, 2.5)],
    *[({"color": bad}, "color must be a hex colour") for bad in NOT_HEX],
])
def test_a_sofa_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^sofa: {re.escape(msg)}"):
        sofa(**kw)
