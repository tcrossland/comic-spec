"""The haunted machine room: the `ruin` background and the `skeleton` and `scroll` props."""
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from comicspec import load, to_svg
from comicspec.scenes import BACKGROUNDS, PROPS
from comicspec.spec import _props
from comicspec.spectre import BADGE, BONE, FAULT, STRAP, ruin, scroll, skeleton

BAD = [float("nan"), float("inf"), True, None, "1"]
ROOT = Path(__file__).resolve().parent.parent


def _parsed(svg):
    return ET.fromstring(f"<svg>{svg}</svg>")


def test_the_room_and_its_props_are_registered():
    assert BACKGROUNDS["ruin"] is ruin and PROPS["skeleton"] is skeleton and PROPS["scroll"] is scroll


@pytest.mark.parametrize("item", [
    {"type": "skeleton"}, {"type": "skeleton", "x": 300, "y": 200, "s": .4, "bone": "#DDDDCC", "lanyard": False},
    {"type": "scroll"}, {"type": "scroll", "x": 90, "y": 270, "w": 30, "length": 400, "paper": "#FFFFFF"},
])
@pytest.mark.parametrize("style", ["colour", "noir", "manga-bw", "ukiyo-e"])
def test_each_prop_draws_and_parses_in_every_style(item, style):
    _parsed(_props([item], style))


def test_the_ruin_is_wide_enough_for_three_panels_side_by_side():
    room = _parsed(ruin())
    wall = room[0]
    assert float(wall.get("x")) <= -200 and float(wall.get("x")) + float(wall.get("width")) >= 820
    assert ruin() == ruin()   # the torn blinds and the racks' lights are the same every time


def test_a_ruin_draws_its_racks_and_blinds_only_when_asked():
    whole, bare = ruin(), ruin(racks=False, blinds=False)
    assert FAULT in whole and FAULT not in bare          # each rack has one light still lit
    assert whole.count(FAULT) == 4
    assert "#112233" in ruin(blind="#112233") and "#112233" not in ruin(blind="#112233", blinds=False)
    assert ruin(wall="#445566").count('fill="#445566"') == 1


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"ruin: {key} must be a hex colour") for key in ("wall", "floor", "blind") for bad in (*BAD, "blue")],
    *[({key: bad}, f"ruin: {key} must be true or false") for key in ("racks", "blinds")
      for bad in (float("nan"), float("inf"), None, "yes", 1)],
])
def test_a_ruin_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=msg):
        ruin(**kw)


def test_a_skeleton_is_placed_by_its_skull_and_wears_its_pass_unless_told_not_to():
    assert skeleton(x=300, y=120, s=.5).startswith('<g transform="translate(300.0 120.0) scale(0.5)">')
    worn, bare = skeleton(), skeleton(lanyard=False)
    assert STRAP in worn and BADGE in worn and STRAP not in bare and BADGE not in bare
    assert BONE not in skeleton(bone="#CCCCBB") and "#CCCCBB" in skeleton(bone="#CCCCBB")


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"skeleton: {key} must be a number from ") for key in ("x", "y", "s") for bad in BAD],
    ({"s": 0}, "skeleton: s must be a number from 0.05 to 20, not 0"),
    *[({"bone": bad}, "skeleton: bone must be a hex colour") for bad in (*BAD, "white")],
    *[({"lanyard": bad}, "skeleton: lanyard must be true or false") for bad in (float("nan"), float("inf"), None, "yes", 1)],
])
def test_a_skeleton_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=msg):
        skeleton(**kw)


def test_a_longer_scroll_carries_more_lines_of_print():
    assert scroll(x=88, y=272).startswith('<g transform="translate(88.0 272.0)">')
    assert scroll(length=400).count("<circle") > scroll(length=100).count("<circle")
    assert "#FAFAFA" in scroll(paper="#FAFAFA")


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"scroll: {key} must be a number from ") for key in ("x", "y", "w", "length") for bad in BAD],
    ({"w": 2}, "scroll: w must be a number from 8 to 1000, not 2"),
    ({"length": 5}, "scroll: length must be a number from 20 to 5000, not 5"),
    *[({"paper": bad}, "scroll: paper must be a hex colour") for bad in (*BAD, "white")],
])
def test_a_scroll_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=msg):
        scroll(**kw)


def test_git_blame_frames_one_hall_in_three_panels():
    spec = load(ROOT / "specs" / "git-blame.yaml")
    cameras = [p["camera"] for p in spec["panels"]]
    assert len(cameras) == 3 and len({(cy, zoom) for _, cy, zoom in cameras}) == 1
    assert cameras[1][0] - cameras[0][0] == cameras[2][0] - cameras[1][0]   # one scene, stepped across the sheets
    assert all(p["background"] == {"type": "ruin"} and p["under"] == spec["panels"][0]["under"] for p in spec["panels"])
    ET.fromstring(to_svg(spec))
