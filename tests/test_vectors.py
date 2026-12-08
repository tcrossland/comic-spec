"""A vector diagram's props: `lattice`, `arrow` and `span`."""
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import yaml

from comicspec import to_svg
from comicspec.scenes import PROPS
from comicspec.spec import _props
from comicspec.vectors import PURPLE, RULE, arrow, lattice, span

BAD = [float("nan"), float("inf"), True, None, "1"]


def _parsed(svg):
    return ET.fromstring(f"<svg>{svg}</svg>")


def _points(path):
    """The points of a path that `poly` wrote."""
    return [(float(x), float(y)) for x, y in re.findall(r"(-?[\d.]+) (-?[\d.]+)", path.get("d"))]


def test_the_vector_props_are_registered():
    assert PROPS["lattice"] is lattice and PROPS["arrow"] is arrow and PROPS["span"] is span


@pytest.mark.parametrize("item", [
    {"type": "lattice"}, {"type": "lattice", "dots": True, "step": 70, "color": "#CCCCCC", "dot": "#333333"},
    {"type": "arrow"}, {"type": "arrow", "to": [300, 300], "eyes": "wide", "mouth": "open", "arms": ["up", "none"]},
    {"type": "arrow", "face": False, "dot": False},
    {"type": "span"}, {"type": "span", "dash": True, "fill": "none"}, {"type": "span", "stroke": "none"},
])
@pytest.mark.parametrize("style", ["colour", "noir", "manga-bw"])
def test_each_vector_prop_draws_and_parses_in_every_style(item, style):
    _parsed(_props([item], style))


def test_a_strip_with_the_vector_props_renders():
    spec = {"page": {"width": 400, "tiers": [{"h": 360, "panels": [{"w": 1}]}]},
            "panels": [{"camera": [330, 240, 1], "background": {"type": "plain", "color": "#FAF6EC"},
                        "under": [{"type": "lattice", "dots": True}, {"type": "span"}],
                        "over": [{"type": "arrow"}, {"type": "arrow", "to": [400, 380]}],
                        "balloons": [{"text": "HELLO.", "at": [.6, .3], "tail_to": [160, 284]}]}]}
    ET.fromstring(to_svg(spec))


# ---------------- lattice ----------------
def test_a_lattice_rules_a_line_each_way_through_its_point():
    d = _parsed(lattice(x=163, y=377, step=40)).find("path").get("d")
    assert "M163.0 -100 V560" in d and "M-200 377.0 H820" in d
    assert _parsed(lattice()).find("path").get("stroke") == RULE


def test_a_lattice_with_dots_puts_one_on_each_crossing():
    plain, dotted = _parsed(lattice(step=100)), _parsed(lattice(step=100, dots=True, dot="#123456"))
    assert len(plain.findall("path")) == 1
    rules, dots = dotted.findall("path")
    assert dots.get("stroke") == "#123456" and dots.get("stroke-linecap") == "round"
    assert dots.get("d").count("M") == rules.get("d").count("V")*rules.get("d").count("H")
    assert "M160.0 380.0 h.1" in dots.get("d")


@pytest.mark.parametrize("kw, msg", [
    *[({k: bad}, f"{k} must be a number from") for k in ("x", "y", "step", "width") for bad in BAD],
    ({"step": 5}, "step must be a number from 10 to 500"),
    *[({"dots": bad}, f"dots must be true or false, not {bad!r}") for bad in (float("nan"), None, "yes", 1)],
    *[({k: bad}, f"{k} must be a hex colour") for k in ("color", "dot") for bad in (float("nan"), True, None, "grey")],
])
def test_a_lattice_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^lattice: {re.escape(msg)}"):
        lattice(**kw)


# ---------------- span ----------------
def test_a_span_is_the_parallelogram_of_its_two_arrows():
    path = _parsed(span(x=100, y=300, a=(300, 300), b=(150, 200))).find("path")
    assert _points(path) == [(100, 300), (300, 300), (350, 200), (150, 200)]
    assert path.get("fill") == PURPLE and path.get("fill-opacity") == "0.35"
    assert path.get("stroke-dasharray") is None


def test_a_dashed_span_dashes_its_outline_and_may_be_empty():
    path = _parsed(span(dash=True, fill="none")).find("path")
    assert path.get("stroke-dasharray") and path.get("fill") == "none"


@pytest.mark.parametrize("kw, ends", [
    ({"x": 100, "y": 200, "a": (500, 200), "b": (100, 200)}, "M100.0 200.0 L500.0 200.0"),
    ({"x": 100, "y": 200, "a": (300, 100), "b": (0, 250)}, "M0.0 250.0 L300.0 100.0"),
    ({"x": 100, "y": 200, "a": (100, 300), "b": (100, 350)}, "M100.0 200.0 L100.0 450.0"),
    # a hair off the line is still the line, and an arrow of no length leaves the other's
    ({"x": 160, "y": 380, "a": (400, 380 + 1e-10), "b": (200, 380)}, "M160.0 380.0 L440.0 380.0"),
    ({"x": 100, "y": 200, "a": (100, 200), "b": (300, 100)}, "M100.0 200.0 L300.0 100.0"),
])
def test_a_span_with_no_area_is_one_line_between_its_far_ends(kw, ends):
    path = _parsed(span(dash=True, fill="none", **kw)).find("path")
    assert path.get("d") == ends and path.get("stroke-dasharray")


def test_a_thin_span_far_from_one_line_keeps_its_four_corners():
    # an area of 1e-10, but the arrows are at right angles: a tolerance on the area alone would call it a line
    path = _parsed(span(x=0, y=0, a=(1e-5, 0), b=(0, 1e-5), width=.01)).find("path")
    assert path.get("d").count("L") == 3 and path.get("d").endswith("Z")


def test_a_span_shows_by_its_outline_or_its_fill_alone():
    _parsed(span(fill="none", width=.5))
    _parsed(span(width=0))
    _parsed(span(stroke="none", opacity=.1))


@pytest.mark.parametrize("kw, msg", [
    *[({k: bad}, f"{k} must be a number from") for k in ("x", "y", "opacity", "width") for bad in BAD],
    *[({k: bad}, f"{k} must be a point [x, y]") for k in ("a", "b") for bad in (float("nan"), True, None, "1", [1], [1, 2, 3])],
    *[({"a": [1, bad]}, "a must be a number from") for bad in BAD],
    *[({"dash": bad}, f"dash must be true or false, not {bad!r}") for bad in (float("inf"), None, "yes", 0)],
    *[({k: bad}, f"{k} must be a hex colour") for k in ("fill", "stroke") for bad in (float("nan"), True, None, "red")],
    ({"fill": "none", "stroke": "none"}, "fill and stroke can't both be none"),
    ({"opacity": 1.5}, "opacity must be a number from 0 to 1"),
    ({"fill": "none", "width": 0}, "fill: none with width: 0 draws nothing"),
    ({"opacity": 0, "width": 0}, "opacity: 0 with width: 0 draws nothing"),
    ({"opacity": 0, "stroke": "none"}, "opacity: 0 with stroke: none draws nothing"),
    ({"x": 5, "y": 5, "a": [5, 5], "b": [5, 5]}, "a and b can't both lie on (5, 5)"),
    ({"a": [400, 380], "b": [200, 380], "stroke": "none"}, "a and b lie on one line through (x, y)"),
    ({"a": [400, 380], "b": [200, 380], "width": 0}, "a and b lie on one line through (x, y)"),
])
def test_a_span_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^span: {re.escape(msg)}"):
        span(**kw)


# ---------------- arrow ----------------
def test_an_arrows_tip_is_where_it_points_and_its_tail_carries_a_dot():
    drawn = _parsed(arrow(x=100, y=300, to=(300, 300), width=10))
    body = drawn.find("path")
    pts = _points(body)
    assert (300, 300) in pts and max(x for x, _ in pts) == 300
    assert (100, 305) in pts and (100, 295) in pts
    assert body.get("fill") == PURPLE
    tail = drawn.find("circle")
    assert (tail.get("cx"), tail.get("cy")) == ("100.0", "300.0")


def test_an_arrows_face_sits_along_it_and_stays_upright():
    def face(**kw):
        return next(c for c in _parsed(arrow(x=100, y=300, r=13, dot=False, **kw)).findall("circle")
                    if c.get("r") == "13.0")
    flat, steep = face(to=(300, 300), at=.5), face(to=(100, 100), at=.25)
    assert (flat.get("cx"), flat.get("cy")) == ("200.0", "300.0")
    assert (steep.get("cx"), steep.get("cy")) == ("100.0", "250.0")
    # the eyes lie level on a vertical arrow as on a flat one
    eyes = [c for c in _parsed(arrow(x=100, y=300, to=(100, 100), dot=False)).findall("circle")
            if float(c.get("r")) < 3 and float(c.get("cy")) < 180]
    assert len(eyes) == 2 and eyes[0].get("cy") == eyes[1].get("cy")


def test_a_bare_arrow_has_no_face_and_no_dot():
    drawn = _parsed(arrow(face=False, dot=False))
    assert len(drawn.findall("path")) == 1 and not drawn.findall("circle")


def test_arms_are_one_pose_for_both_or_a_pair():
    count = lambda **kw: len(_parsed(arrow(mouth="open", **kw)).findall("path"))
    assert count(arms="none") == 1 and count(arms=["up", "none"]) == 2 and count(arms="out") == 3


def test_a_short_arrows_head_shrinks_to_fit_it():
    xs = [x for x, _ in _points(_parsed(arrow(x=0, y=0, to=(10, 0), face=False, dot=False)).find("path"))]
    assert min(xs) == 0 and max(xs) == 10 and 5.0 in xs


@pytest.mark.parametrize("kw, msg", [
    *[({k: bad}, f"{k} must be a number from") for k in ("x", "y", "width", "r", "at") for bad in BAD],
    *[({"to": bad}, "to must be a point [x, y]") for bad in (float("nan"), True, None, "1", [1])],
    *[({"to": [bad, 1]}, "to must be a number from") for bad in BAD],
    ({"x": 5, "y": 5, "to": [5, 5.5]}, "to must lie at least 1 from the tail"),
    *[({"color": bad}, "color must be a hex colour") for bad in (float("nan"), True, None, "teal")],
    *[({k: bad}, f"{k} must be one of") for k in ("eyes", "mouth") for bad in (float("nan"), True, None, "happy")],
    *[({"arms": bad}, "arms must be one of down, up, out, none") for bad in (float("inf"), True, None, "wave", ["up"], ["up", 1])],
    *[({k: bad}, f"{k} must be true or false, not {bad!r}") for k in ("face", "dot") for bad in (float("nan"), None, "no", 1)],
    ({"at": 1.2}, "at must be a number from 0 to 1"),
])
def test_an_arrow_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^arrow: {re.escape(msg)}"):
        arrow(**kw)


@pytest.mark.parametrize("item, msg", [
    ({"type": "lattice", "step": None}, "lattice: step must be a number from"),
    ({"type": "span", "a": float("nan")}, "span: a must be a point"),
    ({"type": "arrow", "arms": "akimbo"}, "arrow: arms must be one of"),
    ({"type": "arrow", "tip": [1, 2]}, "arrow has no tip"),
])
def test_a_spec_gets_the_vector_props_errors(item, msg):
    with pytest.raises(ValueError, match=re.escape(msg)):
        _props([item])


# ---------------- The Squeeze's sums, read from its spec ----------------
SQUEEZE = yaml.safe_load((Path(__file__).parent.parent / "specs" / "squeeze.yaml").read_text())


def _arrows(panel):
    """A panel's two arrows as vectors from their tails, y up: Purple's and Teal's."""
    drawn = [i for i in SQUEEZE["panels"][panel - 1]["over"] if i["type"] == "arrow"]
    assert len(drawn) == 2 and len({(i["x"], i["y"]) for i in drawn}) == 1
    return [(i["to"][0] - i["x"], i["y"] - i["to"][1]) for i in drawn]


def _between(a, b):
    """The angle between two vectors, in degrees."""
    return math.degrees(math.atan2(abs(a[0]*b[1] - a[1]*b[0]), a[0]*b[0] + a[1]*b[1]))


def _steps(panel):
    """A panel's arrows in steps of its lattice, which starts at their tails."""
    items = SQUEEZE["panels"][panel - 1]
    grid = next(i for i in items["under"] if i["type"] == "lattice")
    tail = next(i for i in items["over"] if i["type"] == "arrow")
    assert (grid["x"], grid["y"]) == (tail["x"], tail["y"])
    return [(x/grid["step"], y/grid["step"]) for x, y in _arrows(panel)], grid["step"]


def test_the_squeeze_leans_twenty_degrees_in_panel_3_and_keeps_its_lengths():
    upright, leaning = _arrows(2), _arrows(3)
    assert _between(*upright) == pytest.approx(90) and _between(*leaning) == pytest.approx(20, abs=.05)
    assert [math.hypot(*v) for v in leaning] == pytest.approx([math.hypot(*v) for v in upright], abs=.05)


def test_the_squeezes_bar_splits_at_the_cosine_squared_of_its_panels_lean():
    assert _arrows(4) == _arrows(3)
    overlap, area = (i["points"] for i in SQUEEZE["panels"][3]["under"] if i["type"] == "shape")
    left, split, right = overlap[0][0], overlap[1][0], area[1][0]
    assert area[0][0] == split
    assert (split - left)/(right - left) == pytest.approx(math.cos(math.radians(_between(*_arrows(4))))**2, abs=.002)


@pytest.mark.parametrize("panel", [5, 6])
def test_the_squeezes_tips_are_lattice_points_spanning_one_cell(panel):
    (a, b), _ = _steps(panel)
    assert all(v == round(v) for v in (*a, *b))
    assert abs(a[0]*b[1] - a[1]*b[0]) == 1


def test_the_squeezes_ceiling_is_hadamards_bound_for_panel_6():
    (a, b), step = _steps(6)
    items = SQUEEZE["panels"][5]
    base = next(i for i in items["over"] if i["type"] == "arrow")["y"]
    ceiling = next(i for i in items["under"] if i["type"] == "span" and i.get("dash"))
    assert ceiling["y"] == ceiling["a"][1] == ceiling["b"][1]
    # the bound, |a| |b|, over the base's length |a|: how high the parallelogram could stand
    assert (a[0], a[1]) == (1, 0) and (base - ceiling["y"])/step == pytest.approx(math.hypot(*b), abs=.01)


@pytest.mark.parametrize("panel", [1, 2, 3, 5, 6])
def test_each_of_the_squeezes_filled_spans_is_its_panels_two_arrows(panel):
    items = SQUEEZE["panels"][panel - 1]
    tips = sorted(tuple(i["to"]) for i in items["over"] if i["type"] == "arrow")
    filled = [i for i in items["under"] if i["type"] == "span" and i.get("fill") != "none"]
    assert len(filled) == 1 and sorted((tuple(filled[0]["a"]), tuple(filled[0]["b"]))) == tips
