"""The launch site's prop, `launch_tower`: its arms, the rocket they catch, and the catch's motion."""
import re
import xml.etree.ElementTree as ET

import pytest

from comicspec import to_svg
from comicspec.launch import HULL, OUT_BY, TOWER, launch_tower
from comicspec.motion import LIMIT
from comicspec.scenes import PROPS
from comicspec.spec import _props

BAD = [float("nan"), float("inf"), True, None, "1"]


def _parsed(svg):
    return ET.fromstring(f"<svg>{svg}</svg>")


def _placing(svg):
    """The numbers in the transform of the group that places the tower."""
    return [float(v) for v in re.findall(r"-?[\d.]+", re.match(r'<g transform="([^"]+)">', svg)[1])]


def _turns(svg):
    """The angle each arm is drawn at, far arm first."""
    return [float(a) for a in re.findall(r'<g transform="rotate\((-?[\d.]+) ', svg)]


def _animations(svg):
    return [e for e in _parsed(svg).iter() if e.tag in ("animate", "animateTransform")]


def test_the_tower_is_registered():
    assert PROPS["launch_tower"] is launch_tower


@pytest.mark.parametrize("item", [
    {"type": "launch_tower"}, {"type": "launch_tower", "ship": "coming", "drop": 0, "side": "left"},
    {"type": "launch_tower", "ship": "coming", "catch": True, "h": 120, "color": "#7A2E2E", "hull": "#DDE3E8"},
    {"type": "launch_tower", "ship": "caught", "x": 100, "y": 300},
])
@pytest.mark.parametrize("style", ["colour", "noir", "manga-bw"])
def test_the_tower_draws_and_parses_in_every_style(item, style):
    _parsed(_props([item], style))


def test_a_strip_with_a_catch_renders_as_plain_svg():
    spec = {"page": {"width": 600, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "panels": [{"camera": [310, 230, 1], "background": "beach",
                        "under": [{"type": "launch_tower", "ship": "coming", "catch": True}]}]}
    svg = to_svg(spec)
    ET.fromstring(svg)
    assert "<image" not in svg and "foreignObject" not in svg and "<script" not in svg
    assert "panel0.click" in svg   # a click on the panel runs the catch again


def test_the_tower_stands_on_y_at_its_height_and_turns_to_its_side():
    assert _placing(launch_tower(x=100, y=300, h=165)) == [100, 300, .5, .5]
    assert _placing(launch_tower(side="left")) == [310, 425, -1, 1]
    assert TOWER in launch_tower() and "#7A2E2E" in launch_tower(color="#7A2E2E")
    assert TOWER not in launch_tower(color="#7A2E2E")


def test_the_arms_are_open_until_they_hold_a_rocket():
    assert _turns(launch_tower()) == [-22, 22] == _turns(launch_tower(ship="coming"))
    assert _turns(launch_tower(ship="caught")) == [-7, 7]


def test_a_rocket_is_drawn_only_when_there_is_one_and_lit_only_when_coming():
    assert HULL not in launch_tower() and HULL in launch_tower(ship="coming") and HULL in launch_tower(ship="caught")
    assert "#DDE3E8" in launch_tower(ship="caught", hull="#DDE3E8")
    assert "#F2A03A" in launch_tower(ship="coming") and "#F2A03A" not in launch_tower(ship="caught")


def test_a_coming_rocket_is_drop_above_where_the_arms_hold_it():
    assert 'transform="translate(0 -110.0)"' in launch_tower(ship="coming")
    assert 'transform="translate(0 -40.0)"' in launch_tower(ship="coming", drop=40)
    assert 'transform="translate(0 0.0)"' in launch_tower(ship="caught", drop=40)


def test_nothing_moves_without_catch():
    for ship in ("none", "coming", "caught"):
        assert not _animations(launch_tower(ship=ship))


def test_a_catch_starts_at_the_still_ends_caught_and_stops_within_the_limit():
    art = launch_tower(ship="coming", drop=90, catch=True)
    moves = _animations(art)
    assert len(moves) == 4 and all(m.get("fill") == "freeze" and "begin" not in m.attrib for m in moves)
    assert max(float(m.get("dur").rstrip("s")) for m in moves) == OUT_BY < LIMIT
    values = [m.get("values").split(";") for m in moves]
    far, fall, flame, near = sorted(values, key=lambda v: v[0])
    assert (far[0], far[-1], near[0], near[-1]) == ("-22.0 24 -205", "-7.0 24 -205", "22.0 24 -205", "7.0 24 -205")
    assert (fall[0], fall[-1]) == ("0 -90.0", "0 0") and (flame[0], flame[-1]) == ("1", "0")
    # the still is what a PNG shows: the rocket coming, as with no catch, once the animations are taken out
    assert re.sub(r"<animate[^>]*/>", "", art) == launch_tower(ship="coming", drop=90)


@pytest.mark.parametrize("ship", ["none", "caught"])
def test_a_catch_needs_a_rocket_that_is_coming(ship):
    with pytest.raises(ValueError, match="launch_tower: catch needs ship: coming"):
        launch_tower(ship=ship, catch=True)


@pytest.mark.parametrize("key", ["x", "y", "h", "drop"])
@pytest.mark.parametrize("bad", BAD)
def test_a_number_that_isnt_one_is_refused_by_name(key, bad):
    with pytest.raises(ValueError, match=f"launch_tower.*{key}"):
        _props([{"type": "launch_tower", "ship": "coming", key: bad}])


@pytest.mark.parametrize("key, bad", [("h", 0), ("h", -5), ("h", 5000), ("drop", -1), ("drop", 5000), ("x", 1e9)])
def test_a_number_out_of_range_is_refused(key, bad):
    with pytest.raises(ValueError, match=f"launch_tower: {key} must be a number from"):
        launch_tower(**{key: bad})


@pytest.mark.parametrize("key, options", [("ship", "none, coming, caught"), ("side", "right, left")])
@pytest.mark.parametrize("bad", [*BAD, "landed"])
def test_a_choice_that_isnt_one_is_refused_with_the_choices(key, options, bad):
    with pytest.raises(ValueError, match=f"launch_tower.*{key}") as e:
        _props([{"type": "launch_tower", key: bad}])
    if bad is not None:
        assert options in str(e.value)


@pytest.mark.parametrize("key", ["color", "hull"])
@pytest.mark.parametrize("bad", [*BAD, "red", "#12"])
def test_a_colour_that_isnt_hex_is_refused(key, bad):
    with pytest.raises(ValueError, match=f"launch_tower.*{key}"):
        _props([{"type": "launch_tower", "ship": "caught", key: bad}])


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), "yes", 1])
def test_catch_is_true_or_false(bad):
    with pytest.raises(ValueError, match="launch_tower: catch must be true or false"):
        launch_tower(ship="coming", catch=bad)


def test_a_null_catch_is_no_catch():
    assert _props([{"type": "launch_tower", "ship": "coming", "catch": None}]) == _props([{"type": "launch_tower", "ship": "coming"}])
