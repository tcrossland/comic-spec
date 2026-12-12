"""The `hovercraft` prop: its three builds, the blueprint, the plank's battery and its fall."""
import re
import xml.etree.ElementTree as ET

import pytest

from comicspec import to_svg
from comicspec.hovercraft import CELL, CHALK, DOWN, GLUE, HULL, LOW, PAPER, SKIRT, SPLASH_BY, WOOD, hovercraft
from comicspec.motion import LIMIT
from comicspec.scenes import PROPS
from comicspec.spec import _props

BAD = [float("nan"), float("inf"), True, None, "1"]


def _parsed(svg):
    return ET.fromstring(f"<svg>{svg}</svg>")


def _animations(svg):
    return [e for e in _parsed(svg).iter() if e.tag in ("animate", "animateTransform")]


def test_the_hovercraft_is_registered():
    assert PROPS["hovercraft"] is hovercraft


@pytest.mark.parametrize("item", [
    {"type": "hovercraft"}, {"type": "hovercraft", "build": "real", "spray": True, "facing": "left", "tilt": -5},
    {"type": "hovercraft", "build": "plank", "charge": 0, "fall": True, "drop": 80, "s": 1.3, "color": "#7A5A3A"},
    {"type": "hovercraft", "build": "boat", "blueprint": True, "x": 100, "y": 300},
])
@pytest.mark.parametrize("style", ["colour", "noir", "manga-bw"])
def test_each_build_draws_and_parses_in_every_style(item, style):
    _parsed(_props([item], style))


def test_a_strip_with_a_fall_renders_as_plain_svg():
    spec = {"page": {"width": 600, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "panels": [{"camera": [310, 230, 1], "background": "beach",
                        "under": [{"type": "hovercraft", "build": "plank", "y": 200, "fall": True}]}]}
    svg = to_svg(spec)
    ET.fromstring(svg)
    assert "<image" not in svg and "foreignObject" not in svg and "<script" not in svg
    assert "panel0.click" in svg   # a click on the panel drops the plank again


def test_it_sits_at_x_and_y_scaled_turned_and_facing():
    assert hovercraft(x=100, y=300).startswith('<g transform="translate(100.0 300.0)"><g transform="rotate(0.0) scale(1.0 1.0)">')
    assert 'rotate(10.0) scale(0.5 0.5)' in hovercraft(s=.5, tilt=10)
    assert 'rotate(-10.0) scale(-2.0 2.0)' in hovercraft(s=2, tilt=10, facing="left")   # bow down either way


def test_each_build_is_its_own_drawing_in_its_own_colour():
    real, plank, boat = (hovercraft(build=b) for b in ("real", "plank", "boat"))
    assert SKIRT in real and SKIRT not in plank and SKIRT not in boat
    assert GLUE in plank and GLUE not in real and GLUE not in boat
    assert HULL in real and HULL in boat and WOOD in plank and HULL not in plank
    assert "#7A2E2E" in hovercraft(color="#7A2E2E") and HULL not in hovercraft(color="#7A2E2E")
    assert "#7A2E2E" in hovercraft(build="plank", color="#7A2E2E") and WOOD not in hovercraft(build="plank", color="#7A2E2E")


def test_spray_is_drawn_only_when_asked_for():
    assert len(_parsed(hovercraft(spray=True)).findall(".//circle")) > len(_parsed(hovercraft()).findall(".//circle")) == 0


@pytest.mark.parametrize("charge, lit, low, slash", [(3, 3, 0, False), (2, 2, 0, False), (1, 0, 1, False), (0, 0, 0, True)])
def test_the_battery_shows_its_charge(charge, lit, low, slash):
    art = hovercraft(build="plank", charge=charge)
    assert art.count(f'fill="{CELL}"') == lit and art.count(f'fill="{LOW}"') == low
    assert (f'stroke="{LOW}"' in art) == slash


def test_the_fans_blow_only_with_charge_left():
    assert "v20" in hovercraft(build="plank", charge=1) and "v20" not in hovercraft(build="plank", charge=0)


@pytest.mark.parametrize("build", ["real", "plank", "boat"])
def test_a_blueprint_is_one_line_on_its_paper(build):
    art = hovercraft(build=build, blueprint=True)
    paints = set(re.findall(r'(?:fill|stroke)="([^"]+)"', art))
    assert paints == {PAPER, CHALK, "none"}


def test_nothing_moves_without_fall():
    for build in ("real", "plank", "boat"):
        assert not _animations(hovercraft(build=build))


def test_a_fall_starts_at_the_still_ends_under_a_splash_and_stops_within_the_limit():
    art = hovercraft(build="plank", charge=0, fall=True, drop=80, s=2)
    moves = _animations(art)
    assert len(moves) == 3 and all(m.get("fill") == "freeze" and "begin" not in m.attrib for m in moves)
    assert max(float(m.get("dur").rstrip("s")) for m in moves) == SPLASH_BY < LIMIT and DOWN < SPLASH_BY
    sink, gone, risen = (m.get("values").split(";") for m in moves)
    assert (sink[0], sink[-1]) == ("0 0", "0 80.0") and (gone[0], gone[-1]) == ("1", "0") and (risen[0], risen[-1]) == ("0", "1")
    assert '<g transform="translate(0 80.0) scale(2.0)" opacity="0">' in art   # the splash, where the plank goes in
    # the still is what a PNG shows: the plank in the air and no splash to see
    still = re.sub(r"<animate[^>]*/>", "", art)
    assert still.startswith('<g transform="translate(310.0 425.0)"><g><g transform="rotate(0.0) scale(2.0 2.0)">')
    assert "v-40" in art and "v-40" not in hovercraft(build="plank", charge=0)   # the streaks a fall leaves


@pytest.mark.parametrize("build", ["real", "boat"])
def test_a_fall_needs_a_plank(build):
    with pytest.raises(ValueError, match="hovercraft: fall needs build: plank"):
        hovercraft(build=build, fall=True)


@pytest.mark.parametrize("build", ["plank", "boat"])
def test_spray_needs_a_skirt(build):
    with pytest.raises(ValueError, match="hovercraft: spray needs build: real"):
        hovercraft(build=build, spray=True)


@pytest.mark.parametrize("key", ["x", "y", "s", "tilt", "drop", "charge"])
@pytest.mark.parametrize("bad", BAD)
def test_a_number_that_isnt_one_is_refused_by_name(key, bad):
    with pytest.raises(ValueError, match=f"hovercraft.*{key}"):
        _props([{"type": "hovercraft", "build": "plank", key: bad}])


@pytest.mark.parametrize("key, bad", [("s", 0), ("s", -1), ("s", 50), ("tilt", 200), ("drop", -1), ("drop", 5000), ("x", 1e9)])
def test_a_number_out_of_range_is_refused(key, bad):
    with pytest.raises(ValueError, match=f"hovercraft: {key} must be a number from"):
        hovercraft(build="plank", **{key: bad})


@pytest.mark.parametrize("bad", [-1, 4, 1.5])
def test_charge_is_a_whole_number_of_cells(bad):
    with pytest.raises(ValueError, match="hovercraft: charge must be a whole number from 0 to 3"):
        hovercraft(build="plank", charge=bad)


@pytest.mark.parametrize("key, options", [("build", "real, plank, boat"), ("facing", "right, left")])
@pytest.mark.parametrize("bad", [*BAD, "sideways"])
def test_a_choice_that_isnt_one_is_refused_with_the_choices(key, options, bad):
    with pytest.raises(ValueError, match=f"hovercraft.*{key}") as e:
        _props([{"type": "hovercraft", key: bad}])
    if bad is not None:
        assert options in str(e.value)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), True, 5, "red", "#12"])
def test_a_colour_that_isnt_hex_is_refused(bad):
    with pytest.raises(ValueError, match="hovercraft.*color"):
        _props([{"type": "hovercraft", "color": bad}])


def test_a_null_colour_is_the_builds_own():
    assert hovercraft(color=None) == hovercraft() and hovercraft(build="plank", color=None) == hovercraft(build="plank")


@pytest.mark.parametrize("key", ["spray", "fall", "blueprint"])
@pytest.mark.parametrize("bad", [float("nan"), float("inf"), "yes", 1])
def test_a_flag_is_true_or_false(key, bad):
    with pytest.raises(ValueError, match=f"hovercraft: {key} must be true or false"):
        hovercraft(build="plank" if key == "fall" else "real", **{key: bad})


def test_a_null_flag_is_off():
    assert _props([{"type": "hovercraft", "spray": None, "blueprint": None}]) == _props([{"type": "hovercraft"}])
