"""The `lighting` prop: its four kinds, how it mixes with what is under it, and the keys each kind takes."""
import re
import xml.etree.ElementTree as ET

import pytest

from comicspec import to_svg
from comicspec.lighting import BOTTOM, KINDS, LEFT, NIGHT, OWN, RIGHT, TOP, lighting
from comicspec.scenes import PROPS
from comicspec.spec import _props

PLAIN = {"background": "plain", "camera": [310, 230, 1]}
BAD = [float("nan"), float("inf"), 10**400, True, "1"]
STYLES = ["colour", "grey", "noir", "manga-bw", "ukiyo-e", "cyberpunk"]


def _parsed(svg):
    return ET.fromstring(f"<svg>{svg}</svg>")


def _modes(svg):
    return re.findall(r"mix-blend-mode:(\w+)", svg)


def _gradients(svg):
    """Each gradient's stops, as (offset, colour, opacity)."""
    return [[(float(s.get("offset")), s.get("stop-color"), float(s.get("stop-opacity", 1))) for s in e]
            for e in _parsed(svg).iter() if e.tag.endswith("Gradient")]


def _dots(svg):
    """The radius of each screentone's dot, in the order drawn."""
    return [float(e.find("circle").get("r")) for e in _parsed(svg).iter("pattern")]


def _page(panel, **page):
    return to_svg({"page": {"width": 600, "tiers": [{"h": 300, "panels": [{"w": 1}]}], **page}, "panels": [panel]})


def test_lighting_is_registered():
    assert PROPS["lighting"] is lighting


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("style", STYLES)
def test_a_light_draws_and_parses_in_every_style(kind, style):
    _parsed(_props([{"type": "lighting", "kind": kind}], style))


@pytest.mark.parametrize("kind", KINDS)
def test_the_defaults_of_a_kind_are_what_it_draws_when_a_key_is_left_out_or_null(kind):
    written = {k: list(v) if isinstance(v, tuple) else v for k, v in OWN[kind].items()}
    assert lighting(kind) == lighting(kind, **written) == lighting(kind, **dict.fromkeys([*written, "shade"]))


def test_a_light_with_no_kind_or_a_null_one_glows_from_below():
    assert lighting() == lighting(None) == lighting("below") == _props([{"type": "lighting", "kind": None, "shade": None}])


@pytest.mark.parametrize("kind, modes", [("below", ["multiply"]), ("spot", ["multiply"]), ("wash", ["multiply"]),
                                         ("beams", ["multiply", "screen"])])
def test_darkness_is_multiplied_and_beams_are_screened(kind, modes):
    assert _modes(lighting(kind)) == modes


@pytest.mark.parametrize("panel", [
    {"over": [{"type": "lighting"}]}, {"under": [{"type": "lighting", "kind": "beams"}]},
    {"layers": {"light": {"z": 25, "items": [{"type": "lighting", "kind": "wash"}]}}}])
def test_a_light_mixes_with_its_own_panel_only(panel):
    assert "isolation:isolate" in _page({**PLAIN, **panel})
    assert "isolation:isolate" not in _page(PLAIN)


def test_a_light_in_an_inset_mixes_with_the_inset_only():
    inset = {"at": "top-right", "w": .3, "h": .5, **PLAIN, "over": [{"type": "lighting"}]}
    svg = _page({**PLAIN, "inset": inset})
    assert svg.count("isolation:isolate") == 1 and _modes(svg) == ["multiply"]


@pytest.mark.parametrize("keys", [{"style": "grey"}, {"saturate": .5}, {"degrade": .4}])
@pytest.mark.parametrize("kind", KINDS)
def test_a_lights_own_filters_go_inside_its_mixing(kind, keys):
    """A filter round it would keep it from the scene, and lay the light over the ink."""
    art = _parsed(_props([{"type": "lighting", "kind": kind, **keys}]))
    assert all("mix-blend-mode" in (g.get("style") or "") and g[0].get("filter") for g in art) and len(art) == len(_modes(lighting(kind)))


def test_a_light_in_a_clipped_layer_keeps_to_it_in_a_browser_and_a_png_alike():
    layer = {"z": 25, "clip": [0, 0, 300, 400], "items": [{"type": "lighting"}]}
    assert re.search(r'<g clip-path="url\(#cp0-l\)" style="isolation:isolate">', _page({**PLAIN, "layers": {"l": layer}}))
    bare = {**layer, "items": [{"type": "table"}]}
    assert "isolation" not in _page({**PLAIN, "layers": {"l": bare}})


def test_a_light_in_a_placed_group_mixes_with_its_panel():
    group = {"groups": {"lamp": {"items": [{"type": "lighting", "kind": "spot"}]}}}
    placed = {**PLAIN, "over": [{"type": "group", "name": "lamp", "x": 40, "s": .5}]}
    svg = _page(placed, **group)
    assert _modes(svg) == ["multiply"] and "isolation:isolate" in svg
    dotted = '<pattern id="fill'                                           # the panel's style reaches it, dots and all
    assert dotted in _page({**placed, "style": "manga-bw"}, **group) and dotted not in svg


def test_one_page_layer_lights_the_panels_it_names():
    svg = to_svg({"page": {"width": 600, "tiers": [{"h": 200, "panels": [{"w": .5}, {"w": .5}]}],
                           "layers": {"light": {"z": 25, "panels": [2], "items": [{"type": "lighting", "kind": "spot"}]}}},
                  "panels": [PLAIN, PLAIN]})
    assert _modes(svg) == ["multiply"]


def test_a_glow_from_below_goes_from_its_colour_to_the_dark():
    (stops,) = _gradients(lighting("below", color="#FF8800", strength=.4, dark=.9, shade="#101020"))
    assert stops[0] == (0, "#FF8800", .4) and stops[-1] == (1, "#101020", .9)


@pytest.mark.parametrize("side, ends", [("left", [0, 230, 620, 230]), ("right", [620, 230, 0, 230]),
                                        ("top", [310, -80, 310, 540]), ("bottom", [310, 540, 310, -80])])
def test_a_wash_runs_from_its_side_to_the_far_one(side, ends):
    g = next(_parsed(lighting("wash", side=side)).iter("linearGradient"))
    assert [float(g.get(k)) for k in ("x1", "y1", "x2", "y2")] == ends


def test_a_spot_lights_its_pool_and_darkens_the_rest():
    first = next(_parsed(lighting("spot", x=100, y=-50, to=[200, 400], w=100, dark=.7)).iter("path"))
    assert first.get("fill") == NIGHT and first.get("fill-rule") == "evenodd" and float(first.get("opacity")) == .7
    hole = first.get("d").split("Z")[1]
    assert hole.startswith("M91.0 -50.0") and "142.0 400.0" in hole and "258.0 400.0" in hole   # the pool with its half-lit rim


def test_a_spot_falls_on_the_floor_under_its_lamp_unless_it_is_aimed():
    assert lighting("spot", x=150) == lighting("spot", x=150, to=[150, 425])


@pytest.mark.parametrize("colours", [["#FF0000"], ["#FF0000", "#00FF00"], ["#FF0000", "#00FF00", "#0000FF", "#FFFFFF"]])
def test_a_fan_has_a_beam_for_each_colour(colours):
    assert [stops[0][1] for stops in _gradients(lighting("beams", colours=colours))] == colours


def test_a_manga_spots_dark_is_dotted_unless_the_spec_says():
    spot = {"type": "lighting", "kind": "spot"}
    dotted = _props([spot], "manga-bw")
    assert _dots(dotted) == [1.35, .95]                                # the dark tone round it, and the light one on its rim
    assert _props([{**spot, "dots": True}], "manga-bw") == _props([{**spot, "dots": None}], "manga-bw") == dotted
    assert _props([{**spot, "style": "manga-bw"}], "colour") == dotted
    assert _dots(_props([{**spot, "dots": False}], "manga-bw")) == []
    assert _dots(_props([spot], "noir")) == [] and _dots(_props([{**spot, "dots": True}], "noir")) == [1.35, .95]


@pytest.mark.parametrize("dark, tones", [(0, []), (.3, [.95]), (.5, [1.35, .95]), (1, [1.35, .95])])
def test_a_dotted_spots_dark_picks_its_screentone(dark, tones):
    assert _dots(lighting("spot", dots=True, dark=dark)) == tones


def test_a_dotted_spots_dots_have_no_paper_behind_them():
    """Drawn without mixing (under a filter), paper would hide the scene."""
    assert all([e.tag for e in p] == ["circle"] for p in _parsed(lighting("spot", dots=True)).iter("pattern"))


def test_a_light_is_not_hatched():
    panel = {**PLAIN, "line": "hatched", "over": [{"type": "lighting", "kind": k} for k in KINDS]}
    svg = _page(panel)
    assert "url(#hh" not in svg and 'id="hs' not in svg


@pytest.mark.parametrize("kind", KINDS)
def test_a_light_covers_the_widest_panel(kind):
    assert LEFT <= 310 - 1240/.25/2 and RIGHT >= 310 + 1240/.25/2
    assert TOP <= 230 - 380/.25/2 and BOTTOM >= 230 + 380/.25/2                 # a tier 380 high
    assert f"M{LEFT} " in lighting(kind) and f"H{RIGHT}" in lighting(kind)


@pytest.mark.parametrize("kind, key", [(kind, key) for kind in KINDS for key in OWN[kind] if key not in ("to", "side", "color", "colours", "dots")])
@pytest.mark.parametrize("v", BAD)
def test_a_number_refuses_what_is_not_one(kind, key, v):
    with pytest.raises(ValueError, match=f"lighting: {key} must be a number"):
        lighting(kind, **{key: v})


@pytest.mark.parametrize("kind, key, v, says", [
    ("glow", None, None, "kind must be one of below, spot, beams, wash"),
    (5, None, None, "kind must be one of"),
    ("spot", "to", 5, r"to must be \[x, y\]"), ("spot", "to", [1], r"to must be \[x, y\]"), ("spot", "to", "ab", r"to must be \[x, y\]"),
    ("spot", "to", [1, float("nan")], "to must be a number"), ("spot", "to", [True, 1], "to must be a number"),
    ("spot", "to", [310, -60], "to must be away from the lamp"), ("spot", "y", 425, "a spot whose lamp is on the floor, at y 425, needs a to"),
    ("spot", "dots", 1, "dots must be true or false"), ("spot", "w", 0, "w must be a number from 10"),
    ("wash", "side", "up", "side must be one of left, right, top, bottom"),
    ("beams", "colours", [], "colours must be a list of 1 to 12"), ("beams", "colours", "#FF0000", "colours must be a list"),
    ("beams", "colours", ["#FF0000"]*13, "colours must be a list of 1 to 12"), ("beams", "colours", ["red"], "colours must be a hex"),
    ("below", "color", "red", "color must be a hex"), ("below", "shade", "dark", "shade must be a hex"),
    ("below", "strength", 1.1, "strength must be a number from 0 to 1"), ("below", "reach", 0, "reach must be a number from 10")])
def test_a_bad_value_is_refused_by_name(kind, key, v, says):
    with pytest.raises(ValueError, match=f"lighting: {says}"):
        lighting(kind, **({key: v} if key else {}))


@pytest.mark.parametrize("kind, key, v", [("beams", "color", "#FFFFFF"), ("below", "to", [1, 2]), ("wash", "dots", True), ("spot", "reach", 100)])
def test_a_key_its_kind_does_not_take_is_refused(kind, key, v):
    with pytest.raises(ValueError, match=f"lighting: kind {kind} takes no {key}: use x, y"):
        lighting(kind, **{key: v})
