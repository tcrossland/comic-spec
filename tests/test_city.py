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


def test_the_city_is_wide_enough_for_the_panel_its_docs_name():
    assert LEFT <= 310 - 1216/.65/2 and RIGHT >= 310 + 1216/.65/2   # a page-wide panel at zoom 0.65, its camera at x 310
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
    {"type": "neon", "text": "24:00"},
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
    ("text", None, "text must be the sign's words"), ("text", "  ", "text must be"), ("text", True, "text must be"), ("text", 1440, "quote a number or a time"), ("text", float("nan"), "text must be"),
    ("text", ["A"], "text must be"), ("text", "X"*41, "at most 40 characters"), ("color", "pink", "color"),
    ("color", None, "color"), ("vertical", "yes", "vertical must be true or false"), ("frame", "no", "frame must be"),
    ("back", 1, "back must be"), ("size", 1000, "from 4 to 400")])
def test_a_bad_sign_value_is_refused(key, bad, msg):
    with pytest.raises(ValueError, match=f"neon.*{msg}"):
        _props([{"type": "neon", key: bad}])


# ---------------- origami and the flying car ----------------
from comicspec.city import FACETS, FOLDS, HULL, PAPER, origami, skycar  # noqa: E402
from comicspec.geometry import shade  # noqa: E402
from comicspec.street import LAMP  # noqa: E402


def _placing(svg):
    """The numbers in the transforms that place a prop: its translate, then its turn and scale."""
    return [float(v) for v in re.findall(r"-?[\d.]+", " ".join(re.findall(r'<g transform="([^"]+)">', svg)[:2]))]


def test_the_paper_animal_and_the_car_are_registered():
    assert PROPS["origami"] is origami and PROPS["skycar"] is skycar


@pytest.mark.parametrize("item", [
    {"type": "origami"}, {"type": "origami", "fold": "crane", "facing": "left", "s": 3, "color": "#F2C9D0"},
    {"type": "origami", "fold": "frog", "printed": True, "x": 10, "y": 20},
    {"type": "skycar"}, {"type": "skycar", "facing": "left", "tilt": 12, "s": .4, "color": "#7A2E2E", "lights": False},
])
@pytest.mark.parametrize("style", STYLES)
def test_each_draws_and_parses_in_every_style(item, style):
    _parsed(_props([item], style))


@pytest.mark.parametrize("fold", FOLDS)
def test_a_fold_is_flat_facets_in_the_paper_and_two_shades_of_it(fold):
    art = origami(fold=fold, color="#AABBCC")
    assert len(_parsed(art).findall(".//path")) == len(FACETS[fold])
    assert {m for m in re.findall(r'fill="(#\w+)"', art)} == {"#AABBCC", shade("#AABBCC", .86), shade("#AABBCC", .7)}
    assert PAPER in origami(fold=fold) and PAPER not in art


@pytest.mark.parametrize("fold", FOLDS)
def test_a_fold_stands_on_its_feet(fold):
    ys = [y for _, pts in FACETS[fold] for _, y in pts]
    assert max(ys) <= 1.5 and 0 in ys


def test_a_printed_sheet_shows_rows_of_print():
    plain, printed = origami(), origami(printed=True)
    assert len(_parsed(printed).findall(".//path")) == len(_parsed(plain).findall(".//path")) + 1


def test_a_fold_is_placed_scaled_and_turned_to_face():
    assert _placing(origami(x=100, y=300, s=2)) == [100, 300, 2, 2]
    assert _placing(origami(facing="left", s=.5)) == [310, 425, -.5, .5]


@pytest.mark.parametrize("key", ["x", "y", "s"])
@pytest.mark.parametrize("bad", BAD)
def test_a_folds_number_that_is_none_is_refused(key, bad):
    with pytest.raises(ValueError, match=f"origami: {key} must be a number from"):
        _props([{"type": "origami", key: bad}])


@pytest.mark.parametrize("key, bad", [("fold", "swan"), ("fold", None), ("fold", 3), ("facing", "up"), ("color", "white"),
                                      ("color", None), ("printed", "yes"), ("s", 0), ("s", 50)])
def test_a_bad_fold_value_is_refused(key, bad):
    with pytest.raises(ValueError, match=f"origami: {key} must be"):
        _props([{"type": "origami", key: bad}])


def test_the_car_is_placed_scaled_tilted_and_turned_to_face():
    assert _placing(skycar(x=100, y=300, s=.5, tilt=10)) == [100, 300, 10, .5, .5]
    assert _placing(skycar(facing="left", tilt=10)) == [310, 150, -10, -1, 1]   # nose down either way


def test_the_car_takes_a_colour_and_glows_cyan_under_two_fans():
    art = skycar(color="#7A2E2E")
    assert "#7A2E2E" in art and HULL not in art and HULL in skycar()
    assert len([e for e in _parsed(art).iter("ellipse") if e.get("fill") == CYAN]) == 2
    assert len(_parsed(art).findall(".//ellipse")) == 4*2 + 2   # four fans, each a mouth and a rotor, and the glows


def test_the_cars_headlamp_throws_a_beam_unless_its_lights_are_off():
    lit, dark = skycar(), skycar(lights=False)
    assert lit.count(LAMP) == 2 and dark.count(LAMP) == 1   # the lamp stays; the beam goes


def test_cyberpunk_keeps_the_cars_glow_and_lamp():
    art = _props([{"type": "skycar"}], "cyberpunk")
    assert f'fill="{CYAN}"' in art and f'stroke="{CYAN}"' in art and f'fill="{LAMP}"' in art


@pytest.mark.parametrize("key", ["x", "y", "s", "tilt"])
@pytest.mark.parametrize("bad", BAD)
def test_a_cars_number_that_is_none_is_refused(key, bad):
    with pytest.raises(ValueError, match=f"skycar: {key} must be a number from"):
        _props([{"type": "skycar", key: bad}])


@pytest.mark.parametrize("key, bad", [("facing", "up"), ("facing", None), ("color", "silver"), ("color", None),
                                      ("lights", "on"), ("s", 0), ("tilt", 200)])
def test_a_bad_car_value_is_refused(key, bad):
    with pytest.raises(ValueError, match=f"skycar: {key} must be"):
        _props([{"type": "skycar", key: bad}])


@pytest.mark.parametrize("prop", ["origami", "skycar"])
def test_a_props_scale_is_not_rounded(prop):
    from comicspec.scenes import PROPS
    assert "scale(0.25 0.25)" in PROPS[prop](s=.25) and "scale(-1.25 1.25)" in PROPS[prop](s=1.25, facing="left")


def test_a_roofs_mast_and_tank_legs_are_drawn_in_the_towers_colour():
    from comicspec.city import NEAR
    art = city(seed=4)
    assert f'stroke="{NEAR}"' in art
    assert all(f'stroke="{NEAR}"' in m for m in re.findall(r'<path d="M[^"]* v-(?:12|52)[^"]*"[^>]*>', art))
