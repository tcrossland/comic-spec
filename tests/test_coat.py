"""A figure's coat: `coat: long`, an overcoat to mid-shin, and `coat: mac`, a clear raincoat over the clothes."""
import xml.etree.ElementTree as ET

import pytest

from comicspec import to_svg
from comicspec.figure import COAT_COLOURS, COAT_HEM, COATS, MAC_FILL, figure

YAWS = [0, 45, -45, 90, -90, 180]
TOP, BOTTOM = "#C0453A", "#2E3A6B"


def _parsed(svg):
    return ET.fromstring(f"<svg>{svg}</svg>")


def _spec(fig, style="colour"):
    return {"page": {"width": 400, "style": style, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "cast": {"ana": {"x": 300, "y": 330, **fig}},
            "panels": [{"camera": [300, 300, 1], "figures": [{"who": "ana"}]}]}


def test_no_coat_draws_the_figure_as_before():
    for yaw in YAWS:
        assert figure(yaw=yaw, coat=None) == figure(yaw=yaw)
    assert all(c not in figure() for c in COAT_COLOURS.values())


@pytest.mark.parametrize("coat", COATS)
@pytest.mark.parametrize("yaw", YAWS)
@pytest.mark.parametrize("pitch", [-40, 0, 40])
def test_a_coat_draws_and_parses_at_every_turn(coat, yaw, pitch):
    art = figure(yaw=yaw, pitch=pitch, coat=coat)
    _parsed(art)
    assert COAT_COLOURS[coat] in art and f" {COAT_HEM} " in art + " "


@pytest.mark.parametrize("coat", COATS)
@pytest.mark.parametrize("style", ["colour", "noir", "manga-bw", "ukiyo-e", "cyberpunk"])
@pytest.mark.parametrize("line", ["clean", "wobbly", "ligne-claire", "hatched"])
def test_a_coat_renders_in_every_style_and_line(coat, style, line):
    svg = to_svg(_spec({"coat": coat, "line": line, "yaw": 40}, style))
    ET.fromstring(svg)
    assert "foreignObject" not in svg and "<script" not in svg and "<image" not in svg


def test_a_long_coats_sleeves_are_the_coats_and_its_front_shows_the_top():
    art = figure(yaw=30, coat="long", top=TOP)
    plain = figure(yaw=30, top=TOP)
    assert art.count(f'stroke="{TOP}"') == 0 < plain.count(f'stroke="{TOP}"')   # the arms' fill strokes
    assert art.count(f'fill="{TOP}"') == 2   # the torso under the coat, and the V at the neck
    assert figure(yaw=180, coat="long", top=TOP).count(f'fill="{TOP}"') == 1   # no V from behind


def test_a_coat_takes_its_own_colour_in_either_spelling():
    assert "#2B2F36" in figure(coat="long", coat_colour="#2B2F36") and COAT_COLOURS["long"] not in figure(coat="long", coat_colour="#2B2F36")
    svg = to_svg(_spec({"coat": "mac", "coat_color": "#AACCEE"}))
    assert "#AACCEE" in svg and COAT_COLOURS["mac"] not in svg
    with pytest.raises(ValueError, match="coat_colour and coat_color are one key"):
        to_svg(_spec({"coat": "mac", "coat_color": "#AACCEE", "coat_colour": "#AACCEE"}))


def test_a_mac_is_a_film_over_the_clothes_which_keep_their_colours():
    art = figure(yaw=30, coat="mac", top=TOP, bottom=BOTTOM)
    assert f'fill-opacity="{MAC_FILL}"' in art and f'<g opacity="{MAC_FILL}">' in art
    plain = figure(yaw=30, top=TOP, bottom=BOTTOM)
    assert art.count(f'stroke="{TOP}"') == plain.count(f'stroke="{TOP}"') > 0   # the sleeves under it
    assert "fill-opacity" not in figure(yaw=30, coat="long")


def test_a_coats_skirt_goes_over_both_legs_and_under_the_near_arm():
    art = figure(yaw=40, coat="long", top=TOP, bottom=BOTTOM)
    skirt = art.index(f" {COAT_HEM} H")
    assert art.rindex(f'stroke="{BOTTOM}"') < skirt   # the last leg is drawn before it
    assert art.index(f'stroke="{COAT_COLOURS["long"]}"', skirt) > skirt   # and a sleeve after it


def test_sitting_ends_the_coat_at_the_seat():
    sat = figure(yaw=-60, coat="long", legA={"forward": 90, "knee": 90}, legB={"forward": 90, "knee": 90})
    _parsed(sat)
    assert f" {COAT_HEM} H" not in sat and COAT_COLOURS["long"] in sat


def test_a_coat_goes_over_a_skirt_and_a_mac_over_a_vest():
    _parsed(figure(coat="long", skirt=True))
    assert "#DCEB2C" in figure(coat="mac", hivis=True)


def test_a_cardboard_back_wears_no_coat():
    assert COAT_COLOURS["long"] not in figure(coat="long", cutout="back")
    _parsed(figure(coat="mac", cutout="edge", yaw=30))


@pytest.mark.parametrize("bad", ["short", "trench", 1, True, ["long"], float("nan")])
def test_a_coat_that_is_none_is_refused(bad):
    with pytest.raises(ValueError, match="coat: no .*; use one of long, mac"):
        figure(coat=bad)


@pytest.mark.parametrize("bad", ["brown", 3, True, "url(#t1)", float("inf")])
def test_a_coats_colour_that_is_none_is_refused(bad):
    with pytest.raises(ValueError, match="coat_colour must be a hex colour"):
        figure(coat="long", coat_colour=bad)


def test_a_colour_with_no_coat_and_a_long_coat_over_a_vest_are_refused():
    with pytest.raises(ValueError, match="coat_colour: the figure wears no coat"):
        figure(coat_colour="#112233")
    with pytest.raises(ValueError, match="a long coat would cover the hivis vest"):
        figure(coat="long", hivis=True)


def test_null_means_no_coat_and_the_kinds_own_colour():
    assert to_svg(_spec({"coat": None})) == to_svg(_spec({}))
    assert to_svg(_spec({"coat": "long", "coat_colour": None})) == to_svg(_spec({"coat": "long"}))
