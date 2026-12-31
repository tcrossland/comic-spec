"""A figure's coat: `coat: long`, an overcoat to mid-shin, and `coat: mac`, a clear raincoat over the clothes. What only
`coat: suit` does is in `test_suit.py`."""
import xml.etree.ElementTree as ET

import pytest

from comicspec import to_svg
import re

from comicspec.figure import COAT_COLOURS, COAT_HEM, COATS, DEF, INK, MAC_FILL, checked, coat_collar, figure, widths
from comicspec.geometry import sn

YAWS = [0, 45, -45, 90, -90, 180]
HEM = f" {COAT_HEM}.0 L"   # the hem's first corner in the skirt's path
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
    assert COAT_COLOURS[coat] in art and (HEM in art) == (coat != "suit")   # a suit's jacket ends at the hip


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
    skirt = art.index(HEM)
    assert art.rindex(f'stroke="{BOTTOM}"') < skirt   # the last leg is drawn before it
    assert art.index(f'stroke="{COAT_COLOURS["long"]}"', skirt) > skirt   # and a sleeve after it


def test_sitting_ends_the_coat_at_the_seat():
    sat = figure(yaw=-60, coat="long", legA={"forward": 90, "knee": 90}, legB={"forward": 90, "knee": 90})
    _parsed(sat)
    assert HEM not in sat and COAT_COLOURS["long"] in sat


def test_a_coat_goes_over_a_skirt_and_a_mac_over_a_vest():
    _parsed(figure(coat="long", skirt=True))
    assert "#DCEB2C" in figure(coat="mac", hivis=True)


def test_a_cardboard_back_wears_no_coat():
    assert COAT_COLOURS["long"] not in figure(coat="long", cutout="back")
    _parsed(figure(coat="mac", cutout="edge", yaw=30))


@pytest.mark.parametrize("bad", ["short", "trench", 1, True, ["long"], float("nan")])
def test_a_coat_that_is_none_is_refused(bad):
    with pytest.raises(ValueError, match="coat: no .*; use one of long, mac, suit"):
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


def _hem(art):
    """The x of the two ends of the coat's hem, from its filled shape."""
    d = re.search(rf'd="(M[^"]* {COAT_HEM}\.0 L[^"]*Z)"', art)[1]
    return sorted(float(x) for x, y in re.findall(r"(-?[\d.]+) (-?[\d.]+)", d) if float(y) == COAT_HEM)


@pytest.mark.parametrize("coat", ["long", "mac"])
@pytest.mark.parametrize("lean", [20, 34, -34])
def test_a_leaning_figures_hem_stays_over_its_legs(coat, lean):
    upright, leant = figure(yaw=60, coat=coat), figure(yaw=60, coat=coat, lean=lean)
    assert _hem(leant) == _hem(upright)   # the hem is where the legs are, whatever the torso does
    skirt = leant.index(HEM)
    assert leant.rindex("<g", 0, skirt) < leant.rindex("</g>", 0, skirt)   # and it is drawn outside the lean's group
    start = lambda a: re.search(rf'd="M([^"L]*) L[^"]* {COAT_HEM}\.0 L', a)[1]
    assert start(leant) != start(upright)   # while its top goes with the torso


def test_a_long_coat_is_shaded_as_the_torso_would_be():
    plain = figure(yaw=30, coat="long")
    solid = figure(yaw=30, coat="long", shadow="solid", light="left")
    hatched = figure(yaw=30, coat="long", line="hatched", light="left")
    for lit in (solid, hatched):
        _parsed(lit)
        assert lit.count("<clipPath") >= plain.count("<clipPath") + 2   # the coat over the torso, and its skirt
    for kw in (dict(shadow="solid", light="left"), dict(line="hatched", light="left")):   # one more shape than the figure with no coat: its skirt
        assert figure(yaw=30, coat="long", **kw).count("<clipPath") == figure(yaw=30, **kw).count("<clipPath") + 1
        ids = re.findall(r'<clipPath id="([^"]+)"', lit)
        assert len(ids) == len(set(ids))


def test_a_long_coat_hides_a_skirt_and_the_seat_and_a_mac_covers_the_skirts_flare():
    bottom = "#123456"
    assert f'fill="{bottom}"' in figure(yaw=45, skirt=True, bottom=bottom)
    assert f'fill="{bottom}"' not in figure(yaw=45, skirt=True, bottom=bottom, coat="long")
    assert figure(yaw=90, coat="long", seat=1) == figure(yaw=90, coat="long", seat=0)   # no seat's curve past the coat
    assert figure(yaw=90, coat="long", shape="hourglass") == figure(yaw=90, coat="long", shape="hourglass", seat=0)
    mac = figure(yaw=0, skirt=True, bottom=bottom, coat="mac")
    assert f'fill="{bottom}"' in mac
    flare = max(abs(float(x)) for x in re.findall(r"L(-?[\d.]+) 34", mac))
    assert max(abs(x) for x in _hem(mac)) > flare


def test_a_panel_takes_off_the_coat_its_cast_entry_gives_colour_and_all():
    spec = _spec({"coat": "long", "coat_colour": "#7A4A3A"})
    spec["panels"][0]["figures"][0]["coat"] = None
    assert to_svg(spec) == to_svg(_spec({}))
    spec["panels"][0]["figures"][0]["coat_colour"] = "#112233"   # a colour given beside it is still refused
    with pytest.raises(ValueError, match="coat_colour: the figure wears no coat"):
        to_svg(spec)


@pytest.mark.parametrize("key", ["coat_colour", "coat_color"])
def test_a_cast_entry_takes_off_the_coat_its_cast_file_gives_colour_and_all(tmp_path, key):
    from comicspec.spec import resolve_cast
    (tmp_path / "ana.yaml").write_text(f'coat: long\n{key}: "#7A4A3A"\ntop: "#112233"\n')
    cast = resolve_cast({"ana": {"from": "ana", "x": 300, "y": 330, "coat": None}}, [tmp_path])
    assert key not in cast["ana"] and cast["ana"]["top"] == "#112233"
    spec = _spec({})
    spec["cast"] = cast
    assert to_svg(spec) == to_svg(_spec({"top": "#112233"}))
    kept = resolve_cast({"ana": {"from": "ana", "coat": "mac"}}, [tmp_path])   # another coat keeps the file's colour
    assert kept["ana"][key] == "#7A4A3A"


@pytest.mark.parametrize("yaw", [110, 130, 150, 180, -160, -120])
def test_a_long_coats_collar_rises_from_the_shoulders_to_the_nape(yaw):
    p = checked({**DEF, "coat": "long", "yaw": yaw})
    chest, shoulder = 3*sn(yaw), widths(p)[0]
    d = re.search(r'd="([^"]*)"', coat_collar(p, INK, chest))[1]
    fx0, fy0, *_, x0, y0, x1, _, _, fx1, fy1, _, by, _, _ = (float(v) for v in re.findall(r"-?[\d.]+", d))
    assert fx0 < x0 < x1 < fx1   # wider at its foot than at the nape
    assert chest - shoulder <= fx0 and fx1 <= chest + shoulder   # and no wider than the shoulders
    assert fy0 == fy1 < by and y0 < fy0 - 10   # its foot curves down the back; its top is up at the nape
    assert x0 < chest*.5 - 5 and x1 > chest*.5 + 5   # round the neck
