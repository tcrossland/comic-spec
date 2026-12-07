"""The stage piano's props: `stage_piano`, `pedals` and `stage_panel`."""
import re
import xml.etree.ElementTree as ET

import pytest

from comicspec import to_svg
from comicspec.piano import ACCENT, BRASS, CASE, PEDAL_AT, SCREEN, TILES, pedals, stage_panel, stage_piano
from comicspec.scenes import PROPS
from comicspec.spec import _props

BAD = [float("nan"), float("inf"), True, None, "1"]


def _parsed(svg):
    return ET.fromstring(f"<svg>{svg}</svg>")


def _placing(svg):
    """The numbers in the transform of the group that places a prop."""
    return [float(v) for v in re.findall(r"-?[\d.]+", re.match(r'<g transform="([^"]+)">', svg)[1])]


def test_the_piano_props_are_registered():
    assert PROPS["stage_piano"] is stage_piano and PROPS["pedals"] is pedals and PROPS["stage_panel"] is stage_panel


@pytest.mark.parametrize("item", [
    {"type": "stage_piano"}, {"type": "stage_piano", "x": 200, "s": .6, "color": "#5A2A2A", "stand": False},
    {"type": "pedals"}, {"type": "pedals", "s": 1.4, "metal": "#C0C4CC"},
    {"type": "stage_panel"}, {"type": "stage_panel", "w": 200, "tile": 8},
])
@pytest.mark.parametrize("style", ["colour", "noir", "manga-bw"])
def test_each_piano_prop_draws_and_parses_in_every_style(item, style):
    _parsed(_props([item], style))


def test_a_strip_with_the_piano_props_renders():
    spec = {"page": {"width": 600, "tiers": [{"h": 300, "panels": [{"w": .5}, {"w": .5}]}]},
            "panels": [{"camera": [310, 300, 1], "background": {"type": "plain"},
                        "under": [{"type": "chair", "x": 250}, {"type": "stage_piano"}, {"type": "pedals"}],
                        "figures": [{"x": 250, "ground": 425, "legs": "sit", "yaw": 70}]},
                       {"camera": [310, 250, 1], "under": [{"type": "stage_panel", "tile": 3}]}]}
    ET.fromstring(to_svg(spec))


# ---------------- stage piano ----------------
def test_a_stage_piano_stands_where_it_is_put_at_its_scale():
    assert _placing(stage_piano(x=200, y=400, s=.5)) == [200, 400, .5]


def test_a_stage_piano_without_its_stand_draws_less_and_keeps_its_case():
    whole, bare = stage_piano(), stage_piano(stand=False)
    assert len(bare) < len(whole) and whole.endswith(bare[bare.index(">") + 1:])


def test_a_stage_piano_takes_its_cases_colour():
    assert CASE in stage_piano() and "#5A2A2A" in stage_piano(color="#5A2A2A")
    assert CASE not in stage_piano(color="#5A2A2A")


def test_a_stage_piano_has_a_lit_screen_and_one_lit_button():
    art = stage_piano()
    assert art.count(f'fill="{SCREEN}"') == 1 and art.count(f'fill="{ACCENT}"') == 2   # the title bar and a button


@pytest.mark.parametrize("kw, msg", [
    *[({"x": bad}, "x must be a number from") for bad in BAD],
    *[({"y": bad}, "y must be a number from") for bad in BAD],
    *[({"s": bad}, "s must be a number from") for bad in [*BAD, 0, -1]],
    *[({"color": bad}, "color must be a hex colour") for bad in [*BAD, "black"]],
    *[({"stand": bad}, f"stand must be true or false, not {bad!r}") for bad in (float("nan"), float("inf"), None, "no", 0)],
])
def test_a_stage_piano_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^stage_piano: {re.escape(msg)}"):
        stage_piano(**kw)


# ---------------- pedals ----------------
def test_a_pedal_unit_has_three_pedals_in_its_metal():
    assert len(PEDAL_AT) == 3
    assert pedals().count(f'fill="{BRASS}"') == 3 and pedals(metal="#C0C4CC").count('fill="#C0C4CC"') == 3


def test_a_pedal_unit_lies_where_it_is_put_at_its_scale():
    assert _placing(pedals(x=100, y=410, s=2)) == [100, 410, 2]


@pytest.mark.parametrize("kw, msg", [
    *[({"x": bad}, "x must be a number from") for bad in BAD],
    *[({"y": bad}, "y must be a number from") for bad in BAD],
    *[({"s": bad}, "s must be a number from") for bad in [*BAD, 0]],
    *[({"color": bad}, "color must be a hex colour") for bad in [*BAD, "black"]],
    *[({"metal": bad}, "metal must be a hex colour") for bad in [*BAD, "gold"]],
])
def test_a_pedal_unit_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^pedals: {re.escape(msg)}"):
        pedals(**kw)


# ---------------- the control panel ----------------
def test_a_panel_is_scaled_to_its_width_about_its_centre():
    assert _placing(stage_panel(x=300, y=50, w=210)) == [300, 50, .5]


@pytest.mark.parametrize("tile", range(1, TILES + 1))
def test_a_panel_picks_out_one_tile_of_its_eight(tile):
    tiles = [e for e in _parsed(stage_panel(tile=tile)).iter("rect") if e.get("width") == "33"]
    assert len(tiles) == TILES
    assert [i + 1 for i, e in enumerate(tiles) if e.get("fill") == SCREEN] == [tile]


def test_a_panel_takes_a_whole_tile_given_as_a_float():
    assert stage_panel(tile=3.0) == stage_panel(tile=3)


@pytest.mark.parametrize("kw, msg", [
    *[({"x": bad}, "x must be a number from") for bad in BAD],
    *[({"y": bad}, "y must be a number from") for bad in BAD],
    *[({"w": bad}, "w must be a number from") for bad in [*BAD, 0, 5]],
    *[({"color": bad}, "color must be a hex colour") for bad in [*BAD, "black"]],
    *[({"tile": bad}, "tile must be a number from 1 to 8") for bad in [*BAD, 0, 9]],
    ({"tile": 2.5}, "tile must be a whole number from 1 to 8, not 2.5"),
])
def test_a_panel_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^stage_panel: {re.escape(msg)}"):
        stage_panel(**kw)


@pytest.mark.parametrize("item, msg", [
    ({"type": "stage_piano", "x": None}, "stage_piano: x must be a number from"),
    ({"type": "pedals", "s": float("nan")}, "pedals: s must be a number from"),
    ({"type": "stage_panel", "tile": "3"}, "stage_panel: tile must be a number from"),
    ({"type": "stage_piano", "keys": 88}, "stage_piano has no keys"),
])
def test_a_spec_gets_the_piano_props_errors(item, msg):
    with pytest.raises(ValueError, match=re.escape(msg)):
        _props([item])
