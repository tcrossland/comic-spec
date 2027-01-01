"""A park in the morning: the `park` background, the `bench` and `tree` props, and tequeños with no plate."""
import re
import xml.etree.ElementTree as ET

import pytest

from comicspec import to_svg
from comicspec.figure import DEF, checked, grounded
from comicspec.ink import scenery
from comicspec.market import tequenos
from comicspec.park import EDGES, LAWN, LEAF, PATH, WOOD, _across, bench, park, tree
from comicspec.scenes import BACKGROUNDS, PROPS
from comicspec.spec import _props

BAD = [float("nan"), float("inf"), True, None, "1", 10**400]
SIT = {"forward": 90, "knee": 90}   # as `legs: sit` poses each leg
NOT_HEX = [float("nan"), float("inf"), True, None, "green", 3]


def _parsed(svg):
    return ET.fromstring(f"<svg>{svg}</svg>")


def _slats(svg):
    """(x, y, width) of each of a bench's slats, the back's from the bottom up and then the seat's."""
    return [(float(r.get("x")), float(r.get("y")), float(r.get("width"))) for r in _parsed(svg).iter("rect")]


def _points(d):
    """A path's own points: what each of its M, L and A commands ends on."""
    return [(float(a), float(b)) for a, b in re.findall(r"(-?[\d.]+) (-?[\d.]+)(?= ?[A-Z]|$)", d)]


def _strip(**panel):
    return {"title": "t", "alt": "t", "page": {"width": 620, "tiers": [{"h": 460, "panels": [{"w": 1}]}]},
            "cast": {"a": {}}, "panels": [{"camera": [310, 230, 1], **panel}]}


def test_the_park_and_its_props_are_registered():
    assert BACKGROUNDS["park"] is park and PROPS["bench"] is bench and PROPS["tree"] is tree


@pytest.mark.parametrize("item", [{"type": "bench"}, {"type": "bench", "w": 300, "s": 1.6, "color": "#5E7D8A"},
                                  {"type": "tree"}, {"type": "tree", "h": 120, "w": 90, "seed": 9, "color": "#B5803A"},
                                  {"type": "tequenos", "n": 1, "plate": False}])
@pytest.mark.parametrize("style", ["colour", "noir", "manga-bw"])
def test_each_prop_draws_and_parses_in_every_style(item, style):
    assert list(_parsed(_props([item], style)).iter("path"))


def test_a_strip_in_the_park_renders_as_plain_svg_the_same_each_time():
    spec = _strip(background={"type": "park"}, line="hatched", hand=.5, under=[{"type": "tree"}, {"type": "bench"}],
                  figures=[{"who": "a", "x": 310, "ground": 425, "legs": "sit"}])
    svg = to_svg(spec)
    ET.fromstring(svg)
    assert "<script" not in svg and "foreignObject" not in svg and svg == to_svg(spec)


# ---------------- park ----------------
@pytest.mark.parametrize("horizon", [120, 250, 400])
def test_the_lawn_and_both_lines_of_trees_meet_at_the_horizon(horizon):
    root = _parsed(park(horizon=horizon))
    sky, lawn = list(root.iter("rect"))
    assert float(lawn.get("y")) == horizon and float(sky.get("y")) + float(sky.get("height")) >= horizon
    for trees in list(root.iter("path"))[:2]:
        assert max(y for _, y in _points(trees.get("d").replace("V", "L0 "))) == pytest.approx(horizon + 2)


def test_the_path_starts_at_path_x_on_the_horizon_and_runs_off_the_bottom():
    d = next(p.get("d") for p in _parsed(park(horizon=200, path_x=500)).iter("path") if p.get("fill") == PATH)
    assert d.startswith("M497.0 200.0 ") and d.endswith(" 503.0 200.0Z") and " 1000 H" in d


def test_the_grit_lies_on_the_path_and_the_grass_grows_off_it():
    horizon, px = 200, 500
    paths = list(_parsed(park(horizon=horizon, path_x=px)).iter("path"))
    at = lambda path, ends: [(float(x) - px, (float(y) - horizon)/(500 - horizon))
                             for x, y in re.findall(r"M(-?[\d.]+) (-?[\d.]+) " + ends, path.get("d"))]
    grit, grass = at(paths[-1], "h"), at(paths[-3], "l")
    inside = lambda x, t: _across(EDGES[0], t) < x < _across(EDGES[1], t)
    assert len(grit) == 46 and all(inside(x, t) for x, t in grit)
    assert len(grass) > 100 and not any(inside(x, t) for x, t in grass)


def test_a_hatched_line_strokes_the_near_lawn_and_leaves_the_far_lawn_bare():
    lawn = park(horizon=100).split("</defs>")[0] + "</defs>" + next(
        r for r in re.findall(r"<rect [^>]*></rect>", park(horizon=100)) if 'y="100.0"' in r)
    strokes = [float(y) for y in re.findall(r"M-?[\d.]+ (-?[\d.]+)", scenery(lawn, "hatched"))]
    assert len(strokes) > 20 and min(strokes) > 250


@pytest.mark.parametrize("key", ["sky", "lawn", "path", "leaf"])
def test_a_park_takes_each_of_its_colours(key):
    assert park(**{key: "#AA3366"}) != park()


@pytest.mark.parametrize("key", ["sky", "lawn", "path", "leaf"])
@pytest.mark.parametrize("v", NOT_HEX)
def test_a_park_refuses_a_colour_that_isnt_one(key, v):
    with pytest.raises(ValueError, match=f"park: {key} must be a hex colour"):
        park(**{key: v})


@pytest.mark.parametrize("key, v", [(k, v) for k in ("horizon", "path_x") for v in BAD] + [("horizon", -1), ("horizon", 401)])
def test_a_park_refuses_a_place_that_isnt_a_number_in_range(key, v):
    with pytest.raises(ValueError, match=f"park: {key} must be a number from"):
        park(**{key: v})


# ---------------- tree ----------------
def test_a_tree_stands_on_its_point_as_high_and_as_wide_as_asked():
    trunk, crown = list(_parsed(tree(x=200, y=400, h=300, w=180)).iter("path"))[:2]
    assert max(y for _, y in _points(trunk.get("d"))) == 400
    xs, ys = zip(*_points(crown.get("d")))
    assert min(ys) == pytest.approx(100, abs=25) and (min(xs) + max(xs))/2 == pytest.approx(200, abs=10)
    assert max(xs) - min(xs) == pytest.approx(180, abs=25)


def test_a_seed_picks_a_trees_outline_and_keeps_it():
    assert tree(seed=2) == tree(seed=2) != tree(seed=3)


def test_no_two_clumps_of_a_trees_leaves_lie_on_each_other():
    size = 190/30
    leaves = [(float(x), float(y)) for x, y in re.findall(r"M(-?[\d.]+) (-?[\d.]+) q", list(_parsed(tree()).iter("path"))[2].get("d"))]
    assert len(leaves) > 5
    assert all(abs(a - c) > 3.4*size or abs(b - d) > 1.9*size
               for i, (a, b) in enumerate(leaves) for c, d in leaves[:i])


@pytest.mark.parametrize("key, v", [(k, v) for k in ("x", "y", "h", "w") for v in BAD] + [("h", 0), ("w", -5)])
def test_a_tree_refuses_a_measure_that_isnt_a_number_in_range(key, v):
    with pytest.raises(ValueError, match=f"tree: {key} must be a number from"):
        tree(**{key: v})


@pytest.mark.parametrize("v", [float("nan"), float("inf"), True, None, "1", 1.5])
def test_a_tree_refuses_a_seed_that_isnt_a_whole_number(v):
    with pytest.raises(ValueError, match="tree: seed must be a whole number"):
        tree(seed=v)


@pytest.mark.parametrize("draw", [tree, bench])
@pytest.mark.parametrize("v", NOT_HEX)
def test_a_tree_and_a_bench_refuse_a_colour_that_isnt_one(draw, v):
    with pytest.raises(ValueError, match=f"{draw.__name__}: color must be a hex colour"):
        draw(color=v)


def test_a_tree_and_a_bench_take_their_colour():
    assert LEAF in tree() and "#AA3366" in tree(color="#AA3366") and LEAF not in tree(color="#AA3366")
    assert WOOD in bench() and "#AA3366" in bench(color="#AA3366") and LAWN not in bench()


# ---------------- bench ----------------
def test_a_bench_has_three_slats_to_its_back_and_two_to_its_seat_as_wide_as_asked():
    slats = _slats(bench(x=300, y=425, w=200))
    assert len(slats) == 5 and min(y for _, y, _ in slats) == 425 - 92   # the top rail, for a percher
    assert all(x + w/2 == pytest.approx(300) and 200 <= w <= 212 for x, _, w in slats)


def test_a_bench_scales_about_its_feet_and_keeps_its_ink():
    big = bench(x=300, y=425, s=2)
    assert big.startswith('<g transform="translate(300.0 425.0) scale(2) translate(-300.0 -425.0)">')
    ink = lambda svg: float(next(_parsed(svg).iter("rect")).get("stroke-width"))
    assert ink(big)*2 == pytest.approx(ink(bench()), abs=.11)


@pytest.mark.parametrize("s", [1, 1.6])
def test_a_sitter_of_the_same_size_and_ground_rests_on_the_seat(s):
    hips = grounded(checked({**DEF, "legA": SIT, "legB": SIT, "yaw": 50, "ground": 425, "s": s}))["y"]
    assert 425 - 64*s < hips < 425 - 41*s   # above the seat's front edge, as a lap is, and under the lowest back slat


@pytest.mark.parametrize("key, v", [(k, v) for k in ("x", "y", "w") for v in BAD] + [("w", 79), ("w", 2001)])
def test_a_bench_refuses_a_measure_that_isnt_a_number_in_range(key, v):
    with pytest.raises(ValueError, match=f"bench: {key} must be a number from"):
        bench(**{key: v})


@pytest.mark.parametrize("v", [*BAD, 0, -1, 5])
def test_a_bench_refuses_a_scale_out_of_range(v):
    with pytest.raises(ValueError, match="bench: s must be a number above 0 and at most 4"):
        bench(s=v)


# ---------------- loose tequeños ----------------
def test_tequenos_with_no_plate_are_sticks_alone():
    loose = tequenos(n=3, plate=False)
    assert loose.count('fill="#E3A84A"') == 3 and "#F4F1EC" not in loose and "#F2B8A0" not in loose
    assert tequenos(n=3, plate=False, sauce=True) == loose   # a pot needs somewhere to stand


@pytest.mark.parametrize("v", [float("nan"), float("inf"), None, "no", 1, 0])
def test_tequenos_refuse_a_plate_that_isnt_true_or_false(v):
    with pytest.raises(ValueError, match="tequenos: plate must be true or false"):
        tequenos(plate=v)
