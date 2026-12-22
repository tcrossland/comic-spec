"""The city at night: the `city` background and the `neon` prop."""
import re
import xml.etree.ElementTree as ET

import pytest

from comicspec import to_svg
from comicspec.city import ACID, AMBER, CYAN, GLOW, LEFT, MAGENTA, NEONS, RIGHT, city, neon
from comicspec.palette import CYBER_INK, PALETTES, recoloured
from comicspec.scenes import BACKGROUNDS, PROPS
from comicspec.spec import _props
from comicspec.street import LIT

BAD = [float("nan"), float("inf"), True, None, "1"]
STYLES = ["colour", "noir", "manga-bw", "ukiyo-e", "cyberpunk"]


def _parsed(svg):
    return ET.fromstring(f"<svg>{svg}</svg>")


def test_the_city_and_its_sign_are_registered():
    assert BACKGROUNDS["city"] is city and PROPS["neon"] is neon


@pytest.mark.parametrize("style", STYLES)
def test_the_city_draws_and_parses_in_every_style(style):
    spec = {"page": {"width": 600, "style": style, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "panels": [{"camera": [310, 230, 1], "background": {"type": "city", "seed": 3},
                        "under": [{"type": "neon", "text": "TESTS 24H"}]}]}
    svg = to_svg(spec)
    ET.fromstring(svg)
    assert "<image" not in svg and "foreignObject" not in svg and "<script" not in svg


def test_the_city_is_wide_enough_for_a_camera_at_half_zoom():
    xs = [float(e.get("x")) for e in _parsed(city()).findall("rect")]
    assert min(xs) <= LEFT and max(xs) > RIGHT - 200


def test_a_seed_builds_one_skyline_and_another_seed_another():
    assert city(seed=2) == city(seed=2) != city(seed=3)


def test_a_dry_street_smears_no_lights():
    wet, dry = city(), city(wet=False)
    assert len(_parsed(wet).findall("ellipse")) > len(_parsed(dry).findall("ellipse")) == 0
    assert len(wet) > len(dry)


def test_the_citys_glow_takes_its_colour():
    assert GLOW in city() and "#553322" in city(glow="#553322") and GLOW not in city(glow="#553322")


def test_cyberpunk_keeps_the_citys_lights_and_draws_its_sky_blue_black():
    art = recoloured(city(), PALETTES["cyberpunk"])
    for c in (LIT, CYAN, MAGENTA, AMBER):
        assert f'fill="{c}"' in art
    assert art.startswith(f'<rect x="{LEFT}"') and f'fill="{CYBER_INK}"' in art[:120]


@pytest.mark.parametrize("key, bad", [("seed", b) for b in BAD] + [("wet", b) for b in (None, 1, "yes")]
                         + [("glow", b) for b in (None, 3, "glow")])
def test_a_bad_city_value_is_refused(key, bad):
    with pytest.raises(ValueError, match=f"city.*{key}"):
        BACKGROUNDS["city"](**{key: bad})


@pytest.mark.parametrize("item", [
    {"type": "neon"}, {"type": "neon", "text": "FIDEOS", "color": "cyan", "vertical": True, "size": 20},
    {"type": "neon", "text": "A & B <3", "color": "#FF8800", "frame": False, "back": False, "x": 10, "y": 20},
    {"type": "neon", "text": 24},
])
@pytest.mark.parametrize("style", STYLES)
def test_a_sign_draws_and_parses_in_every_style(item, style):
    _parsed(_props([item], style))


@pytest.mark.parametrize("name, ink", [("magenta", MAGENTA), ("cyan", CYAN), ("amber", AMBER), ("acid", ACID)])
def test_a_sign_is_lit_in_a_named_ink_which_cyberpunk_keeps(name, ink):
    assert ink in NEONS and f'stroke="{ink}"' in neon(color=name)
    assert f'stroke="{ink}"' in _props([{"type": "neon", "color": name}], "cyberpunk")


def test_a_signs_words_are_escaped_and_lettered_three_times_for_the_glow():
    art = neon(text="A & B", frame=False, back=False)
    assert art.count("A &amp; B") == 3 and "<rect" not in art


def test_a_vertical_sign_stacks_its_letters():
    ys = [float(y) for y in re.findall(r'<text x="[^"]+" y="([^"]+)"[^>]*>[A-Z]</text>', neon(text="BAR", vertical=True, frame=False))]
    assert len(ys) == 9 and len(set(ys)) == 3


def test_a_frame_and_a_back_are_drawn_unless_turned_off():
    assert len(_parsed(neon()).findall("rect")) == 4 and len(_parsed(neon(frame=False)).findall("rect")) == 1
    assert len(_parsed(neon(back=False)).findall("rect")) == 3


@pytest.mark.parametrize("key", ["x", "y", "size"])
@pytest.mark.parametrize("bad", BAD)
def test_a_signs_number_that_is_none_is_refused(key, bad):
    with pytest.raises(ValueError, match=f"neon: {key} must be a number from"):
        _props([{"type": "neon", key: bad}])


@pytest.mark.parametrize("key, bad, msg", [
    ("text", None, "text must be the sign's words"), ("text", "  ", "text must be"), ("text", True, "text must be"),
    ("text", ["A"], "text must be"), ("text", "X"*41, "at most 40 characters"), ("color", "pink", "color"),
    ("color", None, "color"), ("vertical", "yes", "vertical must be true or false"), ("frame", "no", "frame must be"),
    ("back", 1, "back must be"), ("size", 1000, "from 4 to 400")])
def test_a_bad_sign_value_is_refused(key, bad, msg):
    with pytest.raises(ValueError, match=f"neon.*{msg}"):
        _props([{"type": "neon", key: bad}])
