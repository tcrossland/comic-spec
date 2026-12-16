"""Groups: a named set of props defined once on the page (`page.groups`) and placed as one item (`type: group`)."""
import copy
import shutil

import pytest
from jsonschema import Draft202012Validator

from comicspec import to_svg
from comicspec import schema as js
from comicspec.geometry import degrade_id, saturate_id
from comicspec.lettering import FONTS
from comicspec.png import write_png
from comicspec.spec import fonts_css

BAD = [float("nan"), float("inf"), True, None, "1"]
DOT = "M-6 0a6 6 0 1 0 12 0a6 6 0 1 0-12 0z"
SHAPE = {"type": "shape", "d": DOT, "x": 10, "y": 20, "s": 2, "fill": "#C0453A", "stroke": "none"}
PIP = {"items": [SHAPE, {"type": "shape", "points": [[0, 0], [20, 0], [10, -30]], "fill": "#3E8A3A"}]}


def _spec(over, groups=None, **panel):
    page = {"tiers": [{"h": 300, "panels": [{"w": 1}]}]}
    if groups is not None:
        page["groups"] = groups
    return {"page": page, "panels": [{"camera": [310, 230, 1], "over": over, **panel}]}


def _placed(**kw):
    return {"type": "group", "name": "pip", **kw}


def test_a_placed_group_draws_its_items_inside_one_transform():
    svg = to_svg(_spec([_placed(x=300, y=200, s=.5, rot=30)], {"pip": PIP}))
    # the group's transform, then the item's own x, y and s inside it, as SVG composes nested groups
    assert '<g transform="translate(300 200) rotate(30) scale(0.5)"><g transform="translate(10.0 20.0) scale(2)">' in svg
    assert svg.count('fill="#C0453A"') == 1 and svg.count('fill="#3E8A3A"') == 1


def test_a_group_with_no_turn_writes_no_rotate_and_its_defaults_leave_the_items_where_they_are():
    svg = to_svg(_spec([_placed()], {"pip": PIP}))
    assert '<g transform="translate(0 0) scale(1)"><g transform="translate(10.0 20.0) scale(2)">' in svg


@pytest.mark.skipif(shutil.which("rsvg-convert") is None, reason="needs rsvg-convert")
def test_a_group_draws_the_same_pixels_as_its_items_written_out(tmp_path):
    moved = [{**it, "x": 300 + .5 * it.get("x", 0), "y": 200 + .5 * it.get("y", 0), "s": .5 * it.get("s", 1)}
             for it in PIP["items"]]
    write_png(to_svg(_spec([_placed(x=300, y=200, s=.5)], {"pip": PIP})), tmp_path / "group.png")
    write_png(to_svg(_spec(moved)), tmp_path / "items.png")
    assert (tmp_path / "group.png").read_bytes() == (tmp_path / "items.png").read_bytes()


def test_a_group_can_hold_another_group():
    groups = {"pip": PIP, "pair": {"items": [_placed(x=-40), _placed(x=40, rot=-10)]}}
    svg = to_svg(_spec([{"type": "group", "name": "pair", "x": 300, "y": 300, "s": 1.5}], groups))
    assert '<g transform="translate(300 300) scale(1.5)"><g transform="translate(-40 0) scale(1)">' in svg
    assert '<g transform="translate(40 0) rotate(-10) scale(1)">' in svg
    assert svg.count('fill="#C0453A"') == 2


@pytest.mark.parametrize("groups, msg", [
    ({"a": {"items": [{"type": "group", "name": "a"}]}}, "page: group a holds itself, through a, a"),
    ({"a": {"items": [{"type": "group", "name": "b"}]}, "b": {"items": [{"type": "group", "name": "a"}]}},
     "page: group a holds itself, through a, b, a"),
    ({"a": {"items": [{"type": "group", "name": "zz"}]}},
     r"page: group a, item 1: name must be one of the page's groups \(a\), not 'zz'"),
])
def test_a_group_that_holds_itself_or_names_no_group_is_refused(groups, msg):
    with pytest.raises(ValueError, match=msg):
        to_svg(_spec([], groups))


def test_a_placement_naming_no_group_lists_the_pages_groups():
    with pytest.raises(ValueError, match=r"^panel 1, group: name must be one of the page's groups \(pip\), not 'pop'"):
        to_svg(_spec([{"type": "group", "name": "pop"}], {"pip": PIP}))
    with pytest.raises(ValueError, match=r"the page's groups \(none: the page defines no groups\)"):
        to_svg(_spec([_placed()]))


def test_a_group_in_a_page_layer_takes_an_id_and_a_panels_patch_moves_it():
    spec = _spec([], {"pip": PIP})
    spec["page"]["layers"] = {"l": {"z": 35, "items": [_placed(id="p1", x=100)]}}
    assert '<g transform="translate(100 0) scale(1)">' in to_svg(spec)
    spec["panels"][0]["layers"] = {"l": {"items": {"p1": {"x": 200, "rot": 90}}}}
    assert '<g transform="translate(200 0) rotate(90) scale(1)">' in to_svg(spec)


def test_a_layers_treatment_and_a_placements_recolour_style_and_filters_reach_its_items():
    spec = _spec([], {"pip": PIP})
    spec["panels"][0]["layers"] = {"l": {"z": 35, "opacity": .5, "recolour": {"#3E8A3A": "#0000AA"},
                                         "items": [_placed(recolour={"#C0453A": "#00AA00"})]}}
    svg = to_svg(spec)
    assert 'fill="#00AA00"' in svg and 'fill="#0000AA"' in svg and '<g opacity="0.5">' in svg
    grey = to_svg(_spec([_placed(style="grey", degrade=.4, saturate=.5)], {"pip": PIP}))
    assert f'url(#{saturate_id(0)})' in grey   # each item in the group's style
    assert f'url(#{degrade_id("bg", .4)})' in grey and f'url(#{saturate_id(.5)})' in grey   # the group as one


def test_a_group_draws_in_an_inset_too():
    spec = _spec([], {"pip": PIP}, inset={"at": "top-right", "camera": [300, 250, .5], "over": [_placed(x=7)]})
    assert '<g transform="translate(7 0) scale(1)">' in to_svg(spec)


def test_a_watch_inside_a_group_loads_its_lettering():
    spec = _spec([_placed()], {"pip": {"items": [{"type": "watch", "x": 300, "y": 200}]}})
    assert FONTS["encode"].css in fonts_css(spec)


def test_an_error_inside_a_group_names_its_panel_and_group():
    spec = _spec([_placed()], {"pip": {"items": [{**SHAPE, "fill": "red"}]}})
    with pytest.raises(ValueError, match=r"^panel 1, group pip, shape: fill must be a hex colour"):
        to_svg(spec)


@pytest.mark.parametrize("key", ["x", "y", "s", "rot"])
@pytest.mark.parametrize("bad", BAD)
def test_a_placements_numbers_refuse_what_isnt_a_number(key, bad):
    with pytest.raises(ValueError, match=rf"^panel 1, group pip: {key} must be a number"):
        to_svg(_spec([_placed(**{key: bad})], {"pip": PIP}))


@pytest.mark.parametrize("key, v, msg", [
    ("s", 0, "s must be a number from 0.01 to 100, not 0"),
    ("x", 20000, "x must be a number from -10000 to 10000, not 20000"),
    ("rot", 2e6, "rot must be a number of degrees from -1000000 to 1000000, not 2000000.0"),
    *[(k, bad, f"{k} must be a number from 0 to 1") for k in ("degrade", "saturate") for bad in (*BAD, 1.5)],
    *[("name", bad, "name must be one of the page's groups") for bad in BAD],
    *[("style", bad, "no style") for bad in BAD],
    *[(k, bad, f"{k} must be a mapping of hex colours") for k in ("recolour", "recolor")
      for bad in (*BAD, {"#C0453A": "red"})],
    ("id", "p1", "group has no id"),   # outside a named layer, as for a prop
    ("nmae", "pip", "group has no nmae; did you mean name"),
])
def test_a_placement_refuses_what_it_cant_draw(key, v, msg):
    with pytest.raises(ValueError, match=msg):
        to_svg(_spec([{**_placed(), key: v}], {"pip": PIP}))


@pytest.mark.parametrize("groups, msg", [
    *[(bad, "page: groups must be a mapping of group names") for bad in BAD if bad is not None],
    *[({"pip": {"items": bad}}, "page: group pip: items must be a list") for bad in BAD],
    ({"pip": None}, "page: group pip: a group is a mapping with items, not None"),
    ({"pip": {"itmes": []}}, "page: group pip has no itmes; did you mean items"),
    ({"a b": PIP}, "page: a group's name is letters, digits, _ and -, not 'a b'"),
    ({"pip": {"items": [{"who": "ana"}]}}, "page: group pip, item 1: a group holds props and other groups, not a figure"),
    ({"pip": {"items": [{"type": "cafe"}]}}, r"not a background \(cafe\)"),
    ({"pip": {"items": [{"type": "nothing"}]}}, "page: group pip, item 1: an item is a prop or a placed group"),
    ({"pip": {"items": [{**SHAPE, "id": "dot"}]}}, "page: group pip, item 1: an item in a group takes no id"),
])
def test_a_page_group_is_checked_even_where_nothing_places_it(groups, msg):
    with pytest.raises(ValueError, match=msg):
        to_svg(_spec([], groups))


def test_groups_null_is_no_groups():
    spec = _spec([])
    spec["page"]["groups"] = None
    assert to_svg(spec) == to_svg(_spec([]))


def test_the_schema_takes_a_group_and_flags_a_misspelt_key():
    spec_schema, _ = js.build()
    good = _spec([_placed(x=1, rot=2, id="p")], {"pip": PIP})
    assert list(Draft202012Validator(spec_schema).iter_errors(good)) == []
    bad = copy.deepcopy(good)
    bad["panels"][0]["over"][0]["nmae"] = "pip"
    bad["page"]["groups"]["pip"]["itmes"] = []
    paths = sorted(list(e.absolute_path) for e in Draft202012Validator(spec_schema).iter_errors(bad))
    assert paths == [["page", "groups", "pip"], ["panels", 0, "over", 0]]


def test_the_schema_refuses_an_id_inside_a_group_as_the_render_does():
    spec_schema, _ = js.build()
    spec = _spec([_placed()], {"pip": {"items": [{**SHAPE, "id": "dot"}]}})
    assert [list(e.absolute_path) for e in Draft202012Validator(spec_schema).iter_errors(spec)] == \
        [["page", "groups", "pip", "items", 0]]
    with pytest.raises(ValueError, match="an item in a group takes no id"):
        to_svg(spec)
