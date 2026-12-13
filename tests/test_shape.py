"""The `shape` prop: a path or a polygon drawn from the spec."""
import xml.etree.ElementTree as ET

import pytest

from comicspec import to_html, to_svg
from comicspec.shape import PATH_MAX, shape
from comicspec.spec import _once

BAD = [float("nan"), float("inf"), True, None, "1"]
DOT = "M-6 0a6 6 0 1 0 12 0a6 6 0 1 0-12 0z"


def test_a_path_is_drawn_where_it_is_put():
    svg = shape(d=DOT, x=300, y=200, s=2, fill="#C0453A", stroke="none")
    g = ET.fromstring(svg)
    assert g.get("transform") == "translate(300.0 200.0) scale(2)"
    path = g[0]
    assert (path.get("d"), path.get("fill"), path.get("stroke")) == (DOT, "#C0453A", "none")
    assert path.get("fill-rule") == "evenodd" and path.get("opacity") is None


def test_points_close_into_a_polygon():
    path = ET.fromstring(shape(points=[[0, 0], [10, 0], [5, 8]], width=3, opacity=.5))[0]
    assert path.get("d") == "M0.0 0.0 L10.0 0.0 L5.0 8.0Z"
    assert (path.get("fill"), path.get("stroke-width"), path.get("opacity")) == ("none", "3.0", "0.5")


def test_a_shape_draws_in_a_spec_and_takes_a_style():
    spec = {"page": {"tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "panels": [{"camera": [310, 250, 1], "over": [{"type": "shape", "d": DOT, "fill": "#C0453A", "x": 300,
                                                            "y": 200, "recolour": {"#C0453A": "#00AA00"}}]}]}
    assert 'fill="#00AA00"' in to_svg(spec)
    spec["panels"][0]["over"][0]["style"] = "manga-bw"
    ET.fromstring(to_svg(spec))


@pytest.mark.parametrize("kw, msg", [
    ({}, "shape: give d .* or points"),
    ({"d": DOT, "points": [[0, 0], [1, 0], [0, 1]]}, "shape: give d or points, not both"),
    *[({"d": bad}, "shape: d must be SVG path data") for bad in (*BAD, "L0 0", "M0 0L1e999 0", "M0 0<script>", 'M0 0" x="')],
    ({"d": "M0 0" + "L1 1" * PATH_MAX}, "at most 20000 characters"),
    *[({"points": bad}, "shape: points must be") for bad in (*BAD, [[0, 0], [1, 1]], [[0, 0], [1, 1], [2]], [1, 2, 3])],
    *[({"points": [[0, 0], [1, 1], [bad, 0]]}, "shape: points must be a number from ") for bad in BAD],
    *[({"d": DOT, key: bad}, f"shape: {key} must be a number from ") for key in ("x", "y", "s", "width", "opacity")
      for bad in BAD],
    ({"d": DOT, "s": 0}, "shape: s must be a number from 0.01 to 100, not 0"),
    ({"d": DOT, "opacity": 1.5}, "shape: opacity must be a number from 0 to 1, not 1.5"),
    *[({"d": DOT, key: bad}, f"shape: {key} must be a hex colour") for key in ("fill", "stroke") for bad in (*BAD, "red")],
    ({"d": DOT, "stroke": "none"}, "shape: fill and stroke can't both be none"),
])
def test_a_shape_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=msg):
        shape(**kw)


def test_a_number_of_more_than_eight_digits_is_refused():
    from comicspec.shape import shape
    assert shape(d="M0 0L12345678 0")
    with pytest.raises(ValueError, match="eight digits"):
        shape(d="M0 0L" + "9"*400 + " 0")


# ---------------- gradient fills ----------------
import re  # noqa: E402

from comicspec.ink import scenery  # noqa: E402
from comicspec.palette import PALETTES, recoloured, swapped  # noqa: E402

GLOW = [[0, "#FFE8A0", .6], [1, "#FFE8A0", 0]]
LINEAR = {"linear": [0, 0, 0, 40], "stops": GLOW}
RADIAL = {"radial": [5, 6, 30], "stops": [[0, "#FCD6EA"], [.4, "#F49AC8", .5], [1, "#F49AC8", 0]]}
BOX = "M0 0h40v40h-40z"


def _grade(svg):
    """The one gradient in `svg`: its tag, id, attributes and stops, and the fill that paints with it."""
    root = ET.fromstring(svg)
    g = next(e for e in root.iter() if e.tag.endswith("Gradient"))
    fill = next(e for e in root.iter() if e.tag == "path").get("fill")
    return g, [(s.get("offset"), s.get("stop-color"), s.get("stop-opacity")) for s in g], fill


def test_a_linear_gradient_is_written_beside_its_path_in_the_shapes_own_coordinates():
    svg = shape(d=BOX, x=300, y=200, s=2, fill=LINEAR, stroke="none")
    g, stops, fill = _grade(svg)
    assert g.tag == "linearGradient" and g.get("gradientUnits") == "userSpaceOnUse"
    assert [g.get(k) for k in ("x1", "y1", "x2", "y2")] == ["0", "0", "0", "40"]
    assert stops == [("0", "#FFE8A0", "0.6"), ("1", "#FFE8A0", "0")]
    assert fill == f"url(#{g.get('id')})" and re.fullmatch(r"fill[0-9a-f]{12}", g.get("id"))
    assert svg.index("<linearGradient") < svg.index("<path")


def test_a_radial_gradient_takes_a_centre_and_a_radius_and_an_opacity_only_where_given():
    g, stops, _ = _grade(shape(points=[[0, 0], [40, 0], [20, 30]], fill=RADIAL))
    assert g.tag == "radialGradient" and [g.get(k) for k in ("cx", "cy", "r")] == ["5", "6", "30"]
    assert stops == [("0", "#FCD6EA", None), ("0.4", "#F49AC8", "0.5"), ("1", "#F49AC8", "0")]


def test_one_gradient_on_two_shapes_has_one_id_and_two_gradients_never_share_one():
    one, two = (_grade(shape(d=d, fill=LINEAR))[0] for d in (BOX, DOT))
    assert one.get("id") == two.get("id") and ET.tostring(one) == ET.tostring(two)
    other = {**LINEAR, "stops": [[0, "#FFE8A0", .6], [1, "#FFE8A0", .1]]}
    assert _grade(shape(d=BOX, fill=other))[0].get("id") != one.get("id")
    assert _grade(shape(d=BOX, fill=RADIAL))[0].get("id") != one.get("id")


STOP_BAD = [float("nan"), float("inf"), True, None, "1"]


@pytest.mark.parametrize("fill, msg", [
    *[({"linear": bad, "stops": GLOW}, r"shape: fill's linear must be \[x1, y1, x2, y2\]")
      for bad in (*STOP_BAD, [0, 0, 1], [0, 0, 1, 1, 1])],
    *[({"linear": [0, 0, bad, 1], "stops": GLOW}, "shape: fill's linear must be a number from ") for bad in STOP_BAD],
    *[({"radial": bad, "stops": GLOW}, r"shape: fill's radial must be \[cx, cy, r\]") for bad in (*STOP_BAD, [0, 0])],
    *[({"radial": [0, 0, bad], "stops": GLOW}, "shape: fill's radial must be a number from ") for bad in STOP_BAD],
    ({"radial": [0, 0, 0], "stops": GLOW}, "shape: fill's radial needs a radius above 0"),
    ({"radial": [0, 0, -5], "stops": GLOW}, "shape: fill's radial needs a radius above 0"),
    ({"linear": [3, 4, 3, 4], "stops": GLOW}, "shape: fill's linear must run between two points"),
    *[({"linear": [0, 0, 1, 1], "stops": bad}, "shape: fill's stops must be two or more")
      for bad in (*STOP_BAD, [], [[0, "#FFFFFF"]])],
    *[({"linear": [0, 0, 1, 1], "stops": [bad, [1, "#FFFFFF"]]}, r"shape: fill's stop must be \[offset, colour\]")
      for bad in (*STOP_BAD, [0], [0, "#FFFFFF", 1, 1])],
    *[({"linear": [0, 0, 1, 1], "stops": [[bad, "#FFFFFF"], [1, "#FFFFFF"]]},
       "shape: fill's stop offset must be a number from 0 to 1") for bad in (*STOP_BAD, -.1, 1.5)],
    *[({"linear": [0, 0, 1, 1], "stops": [[0, bad], [1, "#FFFFFF"]]}, "shape: fill's stop colour must be a hex colour")
      for bad in (*STOP_BAD, "red", "none")],
    *[({"linear": [0, 0, 1, 1], "stops": [[0, "#FFFFFF", bad], [1, "#FFFFFF"]]},
       "shape: fill's stop opacity must be a number from 0 to 1") for bad in (*STOP_BAD, 1.5)],
    ({"linear": [0, 0, 1, 1], "stops": [[.5, "#FFFFFF"], [.5, "#000000"]]}, "offsets must rise"),
    ({"linear": [0, 0, 1, 1], "stops": [[.6, "#FFFFFF"], [.2, "#000000"]]}, "offsets must rise"),
    ({"stops": GLOW}, "takes linear: .* or radial: .*, one of them"),
    ({"linear": [0, 0, 1, 1], "radial": [0, 0, 1], "stops": GLOW}, "one of them"),
    ({"linear": [0, 0, 1, 1]}, "shape: fill's stops must be two or more"),
    ({"lienar": [0, 0, 1, 1], "stops": GLOW}, "shape: fill has no lienar; did you mean linear"),
    ({}, "one of them"),
])
def test_a_gradient_refuses_what_it_cant_draw(fill, msg):
    with pytest.raises(ValueError, match=msg):
        shape(d=BOX, fill=fill)


def test_a_gradient_fill_with_no_stroke_is_drawn():
    assert _grade(shape(d=BOX, fill=LINEAR, stroke="none"))[2].startswith("url(#fill")


@pytest.mark.parametrize("style", sorted(PALETTES))
def test_a_strip_style_maps_each_stop_keeps_its_opacity_and_renames_the_gradient(style):
    for fill in (LINEAR, RADIAL):
        svg = shape(d=BOX, fill=fill, stroke="none")
        styled = recoloured(svg, PALETTES[style])
        g, stops, url = _grade(styled)
        old = _grade(svg)[0]
        assert g.tag == old.tag and url == f"url(#{g.get('id')})" and g.get("id") != old.get("id")
        assert all(c == PALETTES[style](c, "fill") or c.startswith("#") for _, c, _ in stops)
        assert [o for _, _, o in stops if o] and {o for _, _, o in stops} >= {"0"}   # the fade is kept
        assert recoloured(styled, PALETTES[style]) == styled                         # twice is once


def test_a_stepped_style_holds_each_stop_flat_with_its_opacity():
    _, stops, _ = _grade(recoloured(shape(d=BOX, fill=LINEAR), PALETTES["noir"]))
    assert stops == [("0", "#D9D7D2", "0.6"), ("0.5", "#D9D7D2", "0.6"), ("0.5", "#D9D7D2", "0"),
                     ("1", "#D9D7D2", "0")]


def test_recolour_swaps_a_stop_and_renames_the_gradient_so_ids_never_collide():
    svg = shape(d=BOX, fill=LINEAR)
    swapped_ = swapped(svg, {"#FFE8A0": "#00AA00"})
    g, stops, url = _grade(swapped_)
    assert [c for _, c, _ in stops] == ["#00AA00", "#00AA00"] and url == f"url(#{g.get('id')})"
    assert g.get("id") != _grade(svg)[0].get("id")
    assert swapped(svg, {"#123456": "#00AA00"}) == svg                              # nothing swapped, nothing renamed


def test_two_gradients_that_trade_ids_keep_their_own_paths():
    red_blue = {"linear": [0, 0, 0, 40], "stops": [[0, "#FF0000"], [1, "#0000FF"]]}
    blue_red = {**red_blue, "stops": [[0, "#0000FF"], [1, "#FF0000"]]}
    both = shape(d=BOX, fill=red_blue) + shape(d=DOT, fill=blue_red)
    traded = swapped(both, {"#FF0000": "#0000FF", "#0000FF": "#FF0000"})
    ids = re.findall(r'Gradient id="(fill\w+)"', traded)
    assert re.findall(r'fill="url\(#(fill\w+)\)"', traded) == ids and ids == re.findall(r'Gradient id="(fill\w+)"', both)[::-1]


def _page(items, style=None):
    panel = {"camera": [310, 250, 1], "over": items}
    if style:
        panel["style"] = style
    return {"page": {"tiers": [{"h": 300, "panels": [{"w": .5}, {"w": .5}]}]}, "panels": [panel, dict(panel)]}


def _defined(svg):
    """Each gradient id the page defines, with every markup defined under it."""
    out = {}
    for tag, gid, rest in re.findall(r'<((?:linear|radial)Gradient) id="([^"]+)"(.*?</\1>)', svg, re.S):
        out.setdefault(gid, set()).add(rest)
    return out


def test_a_page_of_gradients_in_every_style_and_treatment_is_plain_svg_with_no_id_reused_for_another():
    items = [{"type": "shape", "d": BOX, "fill": LINEAR, "x": 200, "y": 200},
             {"type": "shape", "d": BOX, "fill": RADIAL, "x": 300, "y": 200, "stroke": "none"},
             {"type": "shape", "d": BOX, "fill": LINEAR, "x": 400, "y": 200, "recolour": {"#FFE8A0": "#00AA00"}},
             {"type": "shape", "d": BOX, "fill": RADIAL, "x": 300, "y": 300, "degrade": .5, "saturate": .3}]
    spec = _page(items)
    spec["panels"][1]["style"] = "noir"
    spec["panels"].append({**spec["panels"][0], "style": "manga-bw"})
    spec["panels"].append({**spec["panels"][0], "style": "ukiyo-e"})
    spec["page"]["tiers"].append({"h": 300, "panels": [{"w": .5}, {"w": .5}]})
    svg = to_svg(spec)
    ET.fromstring(svg)
    assert "<foreignObject" not in svg and "<script" not in svg and "<image" not in svg
    drawn = re.sub(r"<style>.*?</style>", "", svg, flags=re.S)                   # the fonts' one import aside
    assert not re.search(r'url\((?!#)', drawn) and "http" not in drawn.replace('xmlns="http://www.w3.org/2000/svg"', "")
    defined = _defined(svg)
    assert len(defined) >= 10 and all(len(v) == 1 for v in defined.values())   # one markup an id
    assert set(re.findall(r'fill="url\(#(fill\w+)\)"', svg)) == set(defined)


def test_one_gradient_drawn_in_two_panels_is_defined_once_and_both_panels_fill_from_it():
    spec = _page([{"type": "shape", "d": BOX, "fill": RADIAL, "x": 300, "y": 200, "stroke": "none"}])
    svg = to_svg(spec)
    ids = re.findall(r'Gradient id="(fill\w+)"', svg)
    assert len(ids) == 1 and re.findall(r'fill="url\(#(fill\w+)\)"', svg) == ids * 2
    spec["mobile"] = {"tiers": [{"h": 300, "panels": [{"w": 1}]}, {"h": 300, "panels": [{"w": 1}]}]}
    page = to_html(spec)                                     # each layout keeps one, the mobile one's prefixed
    ids = re.findall(r'Gradient id="([\w-]+)"', page)
    assert len(ids) == 2 and len(set(ids)) == 2 and set(re.findall(r'url\(#((?:m-)?fill\w+)\)', page)) == set(ids)


def test_a_self_closing_gradient_is_never_taken_for_the_start_of_a_repeated_one():
    lone = '<linearGradient id="g"/><path d="M0 0"></path><linearGradient id="h"></linearGradient>'
    assert _once(lone + lone) == lone + '<linearGradient id="g"/><path d="M0 0"></path>'


def test_a_hatched_or_ligne_claire_line_leaves_a_gradient_as_it_is():
    svg = shape(d=BOX, fill=LINEAR, stroke="none")
    assert scenery(svg, "hatched", 1, "right") == svg == scenery(svg, "ligne-claire")


def test_a_gradient_fill_in_a_spec_is_checked_like_any_key():
    with pytest.raises(ValueError, match="shape: fill's stop offset"):
        to_svg(_page([{"type": "shape", "d": BOX, "fill": {"linear": [0, 0, 1, 1], "stops": [[float("nan"), "#FFFFFF"],
                                                                                          [1, "#FFFFFF"]]}}]))


def _schema_errors(fill):
    import json
    from pathlib import Path
    from jsonschema import Draft202012Validator
    schema = json.loads((Path(__file__).parent.parent / "schema" / "spec.schema.json").read_text())
    return list(Draft202012Validator(schema).iter_errors(_page([{"type": "shape", "d": BOX, "fill": fill}])))


@pytest.mark.parametrize("fill", ["#FFE8A0", "none", LINEAR, RADIAL])
def test_the_schema_takes_a_colour_or_a_gradient(fill):
    assert _schema_errors(fill) == []


@pytest.mark.parametrize("fill", [{"linear": [0, 0, 1, 1], "radial": [0, 0, 1], "stops": GLOW},
                                  {"linear": [0, 0, 1], "stops": GLOW}, {"radial": [0, 0, 1], "stops": GLOW[:1]},
                                  {"radial": [0, 0, 1], "stops": [[2, "#FFFFFF"], [1, "#FFFFFF"]]},
                                  {"radial": [0, 0, 0], "stops": GLOW}, {"linear": [0, 0, 1, 20_000], "stops": GLOW},
                                  {"radial": [0, 0, 1]}, {"lienar": [0, 0, 1, 1], "stops": GLOW}, 3])
def test_the_schema_flags_a_gradient_the_render_refuses(fill):
    assert _schema_errors(fill)
    with pytest.raises(ValueError):
        shape(d=BOX, fill=fill)
