"""`type: scatter`: one of the page's groups repeated along an arc or inside an outline, from a seed."""
import copy
import itertools
import math
import re

import pytest
from jsonschema import Draft202012Validator

from comicspec import schema as js
from comicspec import scatter as sc
from comicspec import to_svg
from comicspec.geometry import clearance, degrade_id, inside, saturate_id
from comicspec.lettering import FONTS
from comicspec.spec import PLACED_MAX, fonts_css

BAD = [float("nan"), float("inf"), True, None, "1"]
LEAF = {"items": [{"type": "shape", "points": [[0, -8], [4, 0], [0, 8], [-4, 0]], "fill": "#C8642B"}]}
ARC = [[80, 380], [300, 40], [560, 380]]
STAR = [[310, 60], [400, 380], [130, 170], [490, 170], [220, 380]]   # crosses itself
ELL = [[120, 80], [220, 80], [220, 300], [500, 300], [500, 390], [120, 390]]
BOX = [100, 50, 300, 200]
CORNERS = [[100, 50], [400, 50], [400, 250], [100, 250]]
PLACE = re.compile(r'translate\((\S+) (\S+)\)(?: rotate\((\S+)\))? scale\((\S+)\)"><g transform="translate\(0\.0 0\.0\)')


def _spec(*over, groups=None, **panel):
    return {"page": {"tiers": [{"h": 300, "panels": [{"w": 1}]}], "groups": {"leaf": LEAF, **(groups or {})}},
            "panels": [{"camera": [310, 230, 1], "over": list(over), **panel}]}


def _leaves(**kw):
    where = {} if "along" in kw or "inside" in kw else {"inside": BOX}
    return {"type": "scatter", "name": "leaf", "count": 20, **where, **kw}


def _copies(**kw):
    """Each drawn copy as (x, y, s, rot), in drawing order, read back from the page."""
    return [(float(x), float(y), float(s), float(rot or 0)) for x, y, rot, s in PLACE.findall(to_svg(_spec(_leaves(**kw))))]


def _off(p, arc):
    """How far a point is from an arc, measured to a fine polyline along it."""
    curve = [sc.on_arc(sc._arc("t", arc), i/2000) for i in range(2001)]
    return clearance(p, [*curve, *reversed(curve)])


@pytest.mark.parametrize("outline, corners", [(BOX, CORNERS), (STAR, STAR), (ELL, ELL)], ids=["box", "star", "ell"])
@pytest.mark.parametrize("seed", range(5))
def test_every_copy_in_an_outline_lies_inside_it(outline, corners, seed):
    placed = _copies(count=200, seed=seed, inside=outline)
    assert len(placed) == 200
    assert all(inside((x, y), corners) or clearance((x, y), corners) < .02 for x, y, *_ in placed)


def test_copies_reach_every_part_of_an_outline():
    parts = [(120, 80, 220, 190), (120, 190, 220, 300), (120, 300, 310, 390), (310, 300, 500, 390)]
    placed = _copies(count=60, inside=ELL)
    assert all(sum(a <= x <= c and b <= y <= d for x, y, *_ in placed) >= 6 for a, b, c, d in parts)


def test_copies_in_an_outline_keep_apart():
    nearest = min(math.dist(a[:2], b[:2]) for a, b in itertools.combinations(_copies(count=60), 2))
    assert nearest > 8   # sixty placed at random in that box nearly always leave some pair within 6


@pytest.mark.parametrize("arc", [ARC, [[80, 300], [560, 160]], [[300, 230], [300, 230]], [[100, 100], [90, 300], [100, 100]]])
@pytest.mark.parametrize("spread", [0, 12])
def test_every_copy_along_an_arc_lies_within_its_spread(arc, spread):
    placed = _copies(count=60, along=arc, spread=spread)
    off = [_off((x, y), arc) for x, y, *_ in placed]
    assert len(off) == 60 and max(off) <= spread + .05
    assert spread == 0 or max(off) > spread/3


def test_an_arc_passes_through_its_middle_point_halfway_along():
    arc = sc._arc("t", ARC)
    assert [sc.on_arc(arc, t) for t in (0, .5, 1)] == [(80, 380), (300, 40), (560, 380)]


def test_copies_leave_no_part_of_an_arc_bare():
    xs = sorted(x for x, *_ in _copies(count=20, along=[[0, 100], [200, 100]]))
    assert all(10*i <= x <= 10*(i + 1) for i, x in enumerate(xs))


def test_the_same_seed_draws_the_same_scatter_and_another_a_different_one():
    a = to_svg(_spec(_leaves(seed=3, rot=[0, 360])))
    assert a == to_svg(_spec(_leaves(seed=3, rot=[0, 360]))) != to_svg(_spec(_leaves(seed=4, rot=[0, 360])))
    assert _copies() == _copies(seed=1)


def test_a_seeds_places_stay_the_same_from_one_version_to_the_next():
    placed = sc.copies("t", {"count": 2, "seed": 1, "s": [.5, 1], "rot": [0, 90]}, [(0, 0), (100, 0), (100, 100), (0, 100)])
    assert placed == [sc.Copy(x=70.2, y=25.66, s=0.5307, rot=58.1),
                      sc.Copy(x=5.54, y=43.81, s=0.6855, rot=75.7)]


def test_a_larger_count_adds_copies_to_an_outline_and_moves_none():
    kw = {"s": [.5, 2], "rot": [0, 360]}
    assert set(_copies(count=20, **kw)) < set(_copies(count=30, **kw))


def test_a_change_of_scale_or_turn_moves_no_copy():
    where = lambda **kw: {c[:2] for c in _copies(**kw)}
    assert where() == where(s=[.5, 2]) == where(rot=[0, 360])
    turns = lambda **kw: {(c[0], c[3]) for c in _copies(rot=[0, 360], **kw)}
    assert turns() == turns(s=[.5, 2])


def test_scales_and_turns_keep_to_their_ranges_and_fill_them():
    placed = _copies(count=200, s=[.5, 2], rot=[-30, 60])
    for values, lo, hi in (([c[2] for c in placed], .5, 2), ([c[3] for c in placed], -30, 60)):
        assert lo <= min(values) < lo + .1*(hi - lo) and hi - .1*(hi - lo) < max(values) <= hi
    assert {c[2:] for c in _copies(s=1.5, rot=20)} == {(1.5, 20)}
    assert {c[2:] for c in _copies()} == {(1, 0)}


def test_a_scale_can_run_from_one_end_of_an_arc_to_the_other():
    line = [[0, 100], [200, 100]]
    for a, b in ((2, .5), (.5, 2)):
        for x, _, s, _ in _copies(along=line, s={"from": a, "to": b}):
            assert s == pytest.approx(a + (b - a)*x/200, abs=.001)


def test_the_nearer_copies_are_drawn_over_the_further():
    scales = [c[2] for c in _copies(along=ARC, s={"from": 2, "to": .5})]
    assert scales == sorted(scales)       # smallest first
    ys = [c[1] for c in _copies(s=[.5, 2])]
    assert ys == sorted(ys)               # highest first


def test_a_scatter_goes_in_a_group_and_a_group_of_groups_scatters():
    groups = {"drift": {"items": [_leaves(count=5), {"type": "group", "name": "leaf"}]}}
    svg = to_svg(_spec(_leaves(name="drift", count=4), groups=groups))
    assert svg.count('fill="#C8642B"') == 4*(5 + 1)


@pytest.mark.parametrize("groups, msg", [
    ({"a": {"items": [_leaves(name="a")]}}, "page: group a holds itself, through a, a"),
    ({"a": {"items": [_leaves(name="zz")]}}, r"page: group a, item 1: name must be one of the page's groups \(leaf, a\), not 'zz'"),
    ({"a": {"items": [_leaves(id="q")]}}, "page: group a, item 1: an item in a group takes no id"),
])
def test_a_group_that_scatters_itself_or_no_group_is_refused(groups, msg):
    with pytest.raises(ValueError, match=msg):
        to_svg(_spec(groups=groups))


def test_a_page_bounds_what_its_groups_draw_however_they_nest():
    many = {"many": {"items": [_leaves(count=200)]}}
    assert to_svg(_spec(_leaves(name="many", count=PLACED_MAX//200), groups=many)).count('fill="#C8642B"') == PLACED_MAX
    over = _leaves(name="many", count=PLACED_MAX//200)
    for spec in (_spec(over, _leaves(count=1), groups=many), _spec(over, groups=many, under=[{"type": "group", "name": "leaf"}]),
                 _spec(over, groups=many, inset={"at": "top-right", "camera": [300, 250, .5], "over": [_leaves(count=1)]})):
        with pytest.raises(ValueError, match=rf"^page: its groups and scatters draw {PLACED_MAX + 1} props"):
            to_svg(spec)


@pytest.mark.parametrize("leaf", [LEAF, {"items": []}], ids=["leaf", "empty"])
@pytest.mark.parametrize("item", [{"type": "group", "name": "g"}, _leaves(name="g", count=500)], ids=["group", "scatter"])
def test_deep_nesting_is_refused_at_once_and_not_drawn(item, leaf):
    groups = {"g0": leaf, **{f"g{i}": {"items": [{**item, "name": f"g{i - 1}"}]*10} for i in range(1, 40)}}
    with pytest.raises(ValueError, match="a page takes at most 20000"):
        to_svg(_spec({**item, "name": "g39"}, groups=groups))


def test_a_scatter_in_a_page_layer_takes_an_id_and_a_panels_patch_changes_it():
    spec = _spec()
    spec["page"]["layers"] = {"l": {"z": 35, "items": [_leaves(id="p1")]}}
    assert len(PLACE.findall(to_svg(spec))) == 20
    spec["panels"][0]["layers"] = {"l": {"items": {"p1": {"count": 7}}}}
    assert len(PLACE.findall(to_svg(spec))) == 7


def test_a_scatters_recolour_style_and_filters_reach_its_copies():
    svg = to_svg(_spec(_leaves(recolour={"#C8642B": "#00AA00"}, degrade=.4, saturate=.5)))
    assert svg.count('fill="#00AA00"') == 20 and "#C8642B" not in svg
    assert svg.count(f'<g filter="url(#{degrade_id("bg", .4)})">') == 1 and f'url(#{saturate_id(.5)})' in svg   # over them all, once
    assert "#C8642B" not in to_svg(_spec(_leaves(style="noir")))


def test_a_painting_scattered_is_traced_as_finely_as_its_largest_copy_needs():
    groups = {"art": {"items": [{"type": "painting", "w": 60}]}}
    many = to_svg(_spec(_leaves(name="art", count=2, along=[[0, 0], [600, 400]], s={"from": .5, "to": 14}), groups=groups))
    least, most = re.findall(r'<g transform="translate\(\S+ \S+\) scale\((\S+)\)"><rect', many)
    def drawn(svg, s):   # the start of what is drawn at that scale
        return svg.split(f'scale({s})">', 1)[1][:4000]
    alone = {s: drawn(to_svg(_spec({"type": "group", "name": "art", "s": float(s)}, groups=groups)), s) for s in (least, most)}
    assert float(least) < float(most) and alone[least] != alone[most]
    assert drawn(many, least) == drawn(many, most) == alone[most]


def test_a_gradient_in_a_scattered_group_is_defined_once():
    leaf = {"items": [{**LEAF["items"][0], "fill": {"linear": [0, -8, 0, 8], "stops": [[0, "#FFE68A"], [1, "#C8642B"]]}}]}
    assert to_svg(_spec(_leaves(), groups={"leaf": leaf})).count("<linearGradient") == 1


def test_a_watch_in_a_scattered_group_loads_its_lettering():
    assert FONTS["encode"].css in fonts_css(_spec(_leaves(name="w"), groups={"w": {"items": [{"type": "watch"}]}}))


REFUSED = [
    *[("count", v, "count must be a whole number from 1 to 500") for v in (*BAD, 0, -3, 501, 2.5, 10**400)],
    *[("seed", v, "seed must be a whole number") for v in (*BAD, 1.5, 10**400)],
    *[("s", v, "s must be a number from 0.01 to 100") for v in (*BAD, 0, 101, 10**400)],
    *[("s", [v, 2], "s must be a number from 0.01 to 100") for v in BAD],
    ("s", [2, .5], r"s as a range is \[low, high\], its low first"),
    ("s", [1, 2, 3], r"s as a range is \[low, high\], not"),
    ("s", {"from": 1, "to": 2}, "s runs {from, to} along an arc"),
    *[("rot", v, "rot must be a number from") for v in (*BAD, 2e6)],
    *[("rot", [0, v], "rot must be a number from") for v in BAD],
    ("rot", [], r"rot as a range is \[low, high\]"),
    *[("inside", v, r"inside must be a rectangle \[x, y, w, h\]") for v in (*BAD, [], [0, 0, 0, 5], [[0, 0], [1, 1]], [[0, 0], [1, float("nan")], [2, 0]])],
    ("inside", [[0, 0], [50, 50], [100, 100]], "inside must hold some area"),
    ("inside", [0, 0, 20000, 5], "inside must be a number from -10000 to 10000"),
    ("inside", [[i, i*i] for i in range(201)], "inside takes at most 200 points"),
    ("spread", 5, "spread is how far copies stray from an arc"),
    ("along", ARC, r"give along \(an arc\) or inside \(an outline\), one of them"),
    *[("name", v, "name must be one of the page's groups") for v in BAD],
    *[(k, v, f"{k} must be a number from 0 to 1") for k in ("degrade", "saturate") for v in (*BAD, 1.5)],
    *[("style", v, "no style") for v in BAD],
    *[(k, v, f"{k} must be a mapping of hex colours") for k in ("recolour", "recolor") for v in BAD],
    ("id", "p1", "scatter has no id"),   # outside a named layer, as for a prop
    ("cuont", 3, "scatter has no cuont; did you mean count"),
    ("x", 3, "scatter has no x"),
]


@pytest.mark.parametrize("key, v, msg", REFUSED)
def test_a_scatter_refuses_what_it_cant_draw(key, v, msg):
    with pytest.raises(ValueError, match=msg):
        to_svg(_spec({**_leaves(), key: v}))


@pytest.mark.parametrize("key, v, msg", [
    *[("along", v, r"along must be \[start, end\] or \[start, middle, end\]") for v in (*BAD, [], [[0, 0]], [[0, 0], 5], [[0, 0]]*4)],
    *[("along", [[0, 0], [v, 1]], "along must be a number from -10000 to 10000") for v in (*BAD, 20000)],
    *[("spread", v, "spread must be a number from 0 to 10000") for v in (*BAD, -1)],
    *[("s", {"from": v, "to": 1}, "s's from must be a number from 0.01 to 100") for v in BAD],
    *[("s", {"from": 1, "to": v}, "s's to must be a number from 0.01 to 100") for v in BAD],
    ("s", {"from": 1}, "with both given"),
    ("s", {"from": 1, "ot": 2}, "s has no ot"),
])
def test_an_arc_refuses_what_it_cant_draw(key, v, msg):
    with pytest.raises(ValueError, match=msg):
        to_svg(_spec({**_leaves(along=ARC), key: v}))


def test_a_scatter_needs_a_count_and_a_place():
    item = _leaves()
    for key, msg in (("count", "count must be a whole number"), ("inside", "give along"), ("name", "name must be one of")):
        with pytest.raises(ValueError, match=f"^panel 1, scatter.*{msg}"):
            to_svg(_spec({k: v for k, v in item.items() if k != key}))


def test_an_error_inside_a_scattered_group_names_its_panel_and_group():
    red = {"items": [{**LEAF["items"][0], "fill": "red"}]}
    with pytest.raises(ValueError, match=r"^panel 1, scatter leaf, shape: fill must be a hex colour"):
        to_svg(_spec(_leaves(), groups={"leaf": red}))


@pytest.mark.parametrize("item, ok", [
    (_leaves(), True), (_leaves(inside=STAR, s=[1, 2], rot=[0, 90], seed=4), True),
    (_leaves(along=ARC, spread=4, s={"from": 2, "to": 1}), True), (_leaves(along=ARC[:2], s=2, rot=5), True),
    (_leaves(along=ARC, inside=BOX), False), (_leaves(count=0), False), (_leaves(count=501), False), (_leaves(s=[1]), False),
    (_leaves(s={"from": 1}), False), (_leaves(cuont=3), False),
    (_leaves(inside=[[i, i*i/10] for i in range(200)]), True), (_leaves(inside=[[i, i*i/10] for i in range(201)]), False), ({"type": "scatter", "name": "leaf", "count": 3}, False),
])
def test_the_schema_takes_what_a_scatter_takes(item, ok):
    schema = Draft202012Validator(js.build()[0])
    spec = _spec(copy.deepcopy(item))
    assert schema.is_valid(spec) == ok
    if ok:
        to_svg(spec)
    else:
        with pytest.raises(ValueError):
            to_svg(spec)
