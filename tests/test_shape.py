"""The `shape` prop: a path or a polygon drawn from the spec."""
import xml.etree.ElementTree as ET

import pytest

from comicspec import to_svg
from comicspec.shape import PATH_MAX, shape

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
