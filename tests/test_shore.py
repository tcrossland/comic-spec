"""The sea from the shore: the beach's overcast sky, headland, surf and wet sand; the `wave`, `surfboard` and
`surfers` props; and the `greatwave` background."""
import re

import pytest
import yaml

from comicspec import to_svg
from comicspec.scenes import BACKGROUNDS, PROPS, beach
from comicspec.greatwave import greatwave
from comicspec.shore import CURL, surfboard, surfers, wave

BAD = (float("nan"), float("inf"), True, None, "1")


def test_the_shore_is_registered():
    assert BACKGROUNDS["greatwave"] is greatwave
    assert PROPS["wave"] is wave and PROPS["surfboard"] is surfboard and PROPS["surfers"] is surfers


def test_a_clear_beach_is_drawn_as_before():
    plain = beach()
    assert 'r="46"' in plain   # the sun
    assert plain == beach(overcast=False, headland="none", surf=False, wet=False)


def test_an_overcast_beach_hides_the_sun_behind_cloud():
    grey = beach(overcast=True, sky="#8E9AA8")
    assert 'r="46"' not in grey and "#FCE7A8" not in grey   # no sun, no glitter path
    assert grey.count("<path") > beach().count("<path")      # cloud banks


def test_a_headland_stands_on_the_horizon_with_its_lighthouse_on_the_side_it_runs_to():
    def lighthouse_x(side):
        m = re.search(r'<rect x="([-\d.]+)" y="[-\d.]+" width="6" height="19"', beach(headland=side, headland_x=300))
        return float(m.group(1)) + 3
    assert lighthouse_x("right") == 550 and lighthouse_x("left") == 50
    assert 'height="19"' not in beach()


def test_surf_and_wet_sand_add_to_the_beach():
    assert beach(surf=True).count("#F4F2EA") > 4
    assert len(beach(wet=True)) > len(beach())


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"{key} must be a number from") for key in ("horizon", "shore", "headland_x") for bad in BAD],
    *[({key: bad}, f"{key} must be true or false, not {bad!r}") for key in ("overcast", "surf", "wet")
      for bad in (float("nan"), float("inf"), None, "yes", 1)],
    *[({"headland": bad}, f"headland must be one of none, left, right, not {bad!r}") for bad in BAD],
])
def test_a_beach_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^beach: {re.escape(msg)}"):
        beach(**kw)


def test_null_on_a_beach_flag_keeps_its_default():
    spec = yaml.safe_load("""
page: {width: 400, tiers: [{h: 200, panels: [{w: 1}]}]}
panels: [{camera: [310, 260, 1], background: {type: beach, overcast: null, surf: null}}]
""")
    clear = yaml.safe_load("""
page: {width: 400, tiers: [{h: 200, panels: [{w: 1}]}]}
panels: [{camera: [310, 260, 1], background: {type: beach}}]
""")
    assert to_svg(spec) == to_svg(clear)


def _xs(svg):
    return [float(v) for v in re.findall(r'[MCLQ ](-?\d+(?:\.\d+)?) -?\d', svg)]


def test_a_rearing_wave_curls_over_the_way_it_faces():
    right, left = wave(stage="rear", x=300, w=200, h=100), wave(stage="rear", x=300, w=200, h=100, facing="left")
    assert max(_xs(right)) > 400 and min(_xs(left)) < 200   # the lip reaches past the front foot
    tip = CURL[1][3]   # the lip's tip, past the front of the unit box
    assert tip[0] > 1


def test_each_stage_draws_its_own_wave():
    lap, rear, brk = (wave(stage=s, h=60) for s in ("lap", "rear", "break"))
    assert len({lap, rear, brk}) == 3
    assert "<circle" in brk and "<ellipse" in lap


def test_a_wave_is_the_same_every_render_and_its_seed_changes_it():
    assert wave(stage="break") == wave(stage="break")
    assert wave(stage="break", seed=2) != wave(stage="break")


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"{key} must be a number from") for key in ("x", "y", "w", "h") for bad in BAD],
    ({"w": 0}, "w must be a number from 1"),
    *[({"stage": bad}, f"stage must be one of lap, rear, break, not {bad!r}") for bad in BAD],
    *[({"facing": bad}, f"facing must be one of right, left, not {bad!r}") for bad in BAD],
    ({"color": "blue"}, "color must be a hex colour"),
    ({"foam": None}, "foam must be a hex colour"),
    *[({"seed": bad}, f"seed must be a whole number, not {bad!r}") for bad in (*BAD, 1.5)],
])
def test_a_wave_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^wave: {re.escape(msg)}"):
        wave(**kw)


def test_a_surfboard_is_placed_and_turned():
    board = surfboard(x=100, y=200, rot=-30, length=200, color="#123456")
    assert re.search(r'transform="translate\(100(\.0)? 200(\.0)?\) rotate\(-30(\.0)?\)"', board)
    assert "#123456" in board and re.search(r'd="M-100(\.0)? ', board)   # its tail, half its length behind the centre


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"{key} must be a number from") for key in ("x", "y", "rot", "length") for bad in BAD],
    ({"length": 0}, "length must be a number from 1"),
    ({"color": True}, "color must be a hex colour"),
])
def test_a_surfboard_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^surfboard: {re.escape(msg)}"):
        surfboard(**kw)


def test_surfers_are_counted_and_spread_along_the_water():
    for n in (1, 5, 12):
        assert surfers(n=n).count('stroke="#') and surfers(n=n).count("q") >= n   # one ripple each
    assert surfers(seed=4) != surfers(seed=3)


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"{key} must be a number from") for key in ("x1", "x2", "y", "s") for bad in BAD],
    *[({"n": bad}, f"n must be a whole number from 1 to 30, not {bad!r}") for bad in (*BAD, 0, 31, 2.5)],
    ({"sea": "grey"}, "sea must be a hex colour"),
    ({"seed": None}, "seed must be a whole number, not None"),
])
def test_surfers_refuse_what_they_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^surfers: {re.escape(msg)}"):
        surfers(**kw)


def test_the_great_wave_letters_its_title_down_a_cartouche():
    art = greatwave(title="B<\nLA")
    letters = re.findall(r'<text x="([-\d.]+)" y="([-\d.]+)"[^>]*>([^<]+)</text>', art)
    assert [t for _, _, t in letters] == ["B", "&lt;", "L", "A"]
    (x1, y1, _), (x2, y2, _), (x3, _, _) = letters[:3]
    assert x1 == x2 and float(y2) > float(y1) and float(x3) > float(x1)   # a column per line, read left to right
    assert "<text" not in greatwave() and "<text" not in greatwave(title=None)


def test_the_great_wave_sits_in_the_print_frame():
    assert greatwave().startswith('<g transform="translate(-90.0 -37.5)">')


def test_the_great_wave_leaves_off_its_mountain_and_boats():
    whole, bare = greatwave(), greatwave(fuji=False, boats=False)
    assert "#C9A27E" in whole and "#C9A27E" not in bare   # the boats' decks
    assert whole.count("<path") > bare.count("<path") + 3
    assert greatwave(seed=8) != whole


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"{key} must be true or false, not {bad!r}") for key in ("fuji", "boats")
      for bad in (float("nan"), None, "no", 0)],
    ({"title": True}, "title must be text, not True"),
    ({"title": ["A"]}, "title must be text, not ['A']"),
    *[({"seed": bad}, f"seed must be a whole number, not {bad!r}") for bad in (*BAD, 1.5)],
])
def test_the_great_wave_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^greatwave: {re.escape(msg)}"):
        greatwave(**kw)
