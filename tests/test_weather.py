"""The `rain` prop: its streaks and splashes, and one declaration in a page layer raining on the panels it names."""
import xml.etree.ElementTree as ET

import pytest

from comicspec import to_svg
from comicspec.scenes import PROPS
from comicspec.spec import _props
from comicspec.weather import RAIN, RINGS, STREAKS, rain

BAD = [float("nan"), float("inf"), True, None, "1"]


def _parsed(svg):
    return ET.fromstring(f"<svg>{svg}</svg>")


def _streaks(svg):
    return sum(e.get("d").count("M") for e in _parsed(svg).iter("path"))


def test_rain_is_registered():
    assert PROPS["rain"] is rain


@pytest.mark.parametrize("item", [{"type": "rain"}, {"type": "rain", "intensity": 1, "slant": -30, "seed": 7},
                                  {"type": "rain", "intensity": 0}, {"type": "rain", "splash": False, "color": "#9AB"}])
@pytest.mark.parametrize("style", ["colour", "noir", "manga-bw", "cyberpunk"])
def test_rain_draws_and_parses_in_every_style(item, style):
    _parsed(_props([item], style))


def test_intensity_sets_how_much_falls():
    assert _streaks(rain(intensity=1)) == STREAKS and _streaks(rain(intensity=.5)) == STREAKS//2
    assert rain(intensity=0) == ""
    assert len(_parsed(rain(intensity=1)).findall("ellipse")) == RINGS
    assert not _parsed(rain(splash=False)).findall("ellipse")


def test_rain_is_the_same_for_a_seed_and_differs_between_seeds():
    assert rain(seed=3) == rain(seed=3) != rain(seed=4)


def test_slant_leans_the_streaks_and_color_inks_them():
    assert " l0.0 " in rain(slant=0) and " l0.0 " not in rain(slant=20)
    assert RAIN in rain() and "#99AABB" in rain(color="#99AABB") and RAIN not in rain(color="#99AABB")


def test_splashes_land_on_the_ground_it_is_given():
    ys = [float(e.get("cy")) for e in _parsed(rain(ground=200)).findall("ellipse")]
    assert ys and all(198 <= y <= 230 for y in ys)


@pytest.mark.parametrize("key", ["intensity", "slant", "seed", "ground"])
@pytest.mark.parametrize("bad", BAD)
def test_a_number_that_is_none_is_refused(key, bad):
    with pytest.raises(ValueError, match=f"rain: {key} must be a number from"):
        _props([{"type": "rain", key: bad}])


@pytest.mark.parametrize("key, bad, msg", [("intensity", 1.5, "from 0 to 1"), ("slant", 80, "from -60 to 60"),
                                           ("splash", "yes", "splash must be true or false"), ("color", "rain", "color")])
def test_a_value_out_of_range_is_refused(key, bad, msg):
    with pytest.raises(ValueError, match=f"rain.*{msg}"):
        _props([{"type": "rain", key: bad}])


def test_one_page_layer_rains_on_the_panels_it_names_and_over_their_figures():
    spec = {"page": {"width": 600, "tiers": [{"h": 200, "panels": [{"w": .5}, {"w": .5}]}],
                     "layers": {"rain": {"z": 25, "panels": [2], "items": [{"type": "rain", "intensity": .2}]}}},
            "cast": {"ana": {"x": 300, "y": 330}},
            "panels": [{"camera": [310, 300, 1], "figures": [{"who": "ana"}]},
                       {"camera": [310, 300, 1], "figures": [{"who": "ana"}]}]}
    svg = to_svg(spec)
    ET.fromstring(svg)
    streak = rain(intensity=.2)[:60]
    assert svg.count(streak) == 1
    assert svg.index(streak) > svg.rindex("<circle")   # after the second panel's figure, whose head is a circle
    assert "foreignObject" not in svg and "<script" not in svg and "<image" not in svg


def test_rain_is_wide_enough_for_the_panel_its_docs_name():
    from comicspec.weather import LEFT, RIGHT
    assert LEFT <= 310 - 1216/.65/2 and RIGHT >= 310 + 1216/.65/2
