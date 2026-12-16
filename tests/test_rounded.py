"""`shape: rounded`: speech in a rounded rectangle, its tail leaving the straight part of an edge, and the key's
checks."""
import math
import re

import pytest

from comicspec import lettering as L, schema, spec as S, to_html, to_svg
from comicspec.geometry import inside
from comicspec.lint import border_gap

LONG = "Este finde fui a una expo de arte hecho con IA y nada encajaba."


def _box(b):
    xs, ys = [x for x, _ in b["outline"]], [y for _, y in b["outline"]]
    return min(xs), min(ys), max(xs), max(ys)


def _rounded(text=LONG, target=None, **k):
    return L.balloon(text, 200, 100, 180, target, shape="rounded", **k)


def _spec(balloon, cast=None):
    return {"page": {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "cast": cast or {"ana": {"x": 310, "y": 330}},
            "panels": [{"camera": [310, 200, 1], "figures": [{"who": "ana"}],
                        "balloons": [{"text": "Hola, ¿qué tal?", "at": [.5, .15], "width": 100, "speaker": "ana",
                                      **balloon}]}]}


def _drawn(spec):
    """The paths of the panel's one balloon and tail, from the page as drawn."""
    return [d for d in to_svg(spec).split('d="')[1:] if d.startswith("M")]


def test_a_rounded_balloon_holds_the_same_lines_in_less_room_than_an_oval():
    oval, box = L.balloon(LONG, 200, 100, 180), _rounded()
    assert box["lines"] == oval["lines"]
    (ox0, oy0, ox1, oy1), (bx0, by0, bx1, by1) = _box(oval), _box(box)
    assert bx1 - bx0 < ox1 - ox0 and by1 - by0 < oy1 - oy0


def test_its_outline_is_a_rounded_rectangle_round_its_lines():
    b = _rounded()
    x0, y0, x1, y1 = _box(b)
    assert (x0 + x1)/2 == pytest.approx(200) and (y0 + y1)/2 == pytest.approx(100)
    assert (x0, y0) not in b["outline"] and not inside((x0 + .5, y0 + .5), b["outline"])   # a corner is cut
    assert inside((200, y0 + .5), b["outline"])   # but the straight edge reaches the box


def test_a_corner_is_never_rounder_than_half_the_height_so_one_line_can_be_a_pill():
    b = L.balloon("Exacto.", 200, 100, 150, size=40, shape="rounded")
    x0 = _box(b)[0]
    side = [y for x, y in b["outline"] if abs(x - x0) < 1e-6]
    assert max(side) - min(side) < 1e-6   # no straight part left on the side


@pytest.mark.parametrize("target", [(150, 300), (330, 260), (40, -80), (420, 104), (-60, 96), (200, 100)])
def test_the_tail_leaves_the_straight_part_of_an_edge(target):
    b = _rounded(target=target)
    x0, y0, x1, y1 = _box(b)
    r = _r(b)
    rx, ry = b["root"]
    on_top_or_bottom = abs(ry - (y0 + L.ROUNDED_SINK)) < 1e-6 or abs(ry - (y1 - L.ROUNDED_SINK)) < 1e-6
    on_a_side = abs(rx - (x0 + L.ROUNDED_SINK)) < 1e-6 or abs(rx - (x1 - L.ROUNDED_SINK)) < 1e-6
    assert on_top_or_bottom or on_a_side
    # the base's two ends lie under the fill, clear of the corners
    nums = [float(n) for n in re.findall(r"-?[\d.]+", b["shapes"][1])]
    for x, y in (nums[:2], nums[-2:]):
        assert x0 + r - .06 <= x <= x1 - r + .06 or y0 + r - .06 <= y <= y1 - r + .06   # the path rounds to .1
        assert inside((x, y), b["outline"])


def test_the_tail_leaves_the_side_the_speaker_is_on():
    b = _rounded(target=(400, 100))
    assert b["root"][0] > 200 and b["tip"][0] > _box(b)[2]
    b = _rounded(target=(200, 300))
    assert b["root"][1] > 100 and b["tip"][1] > _box(b)[3]
    b = _rounded(target=(200, -100))
    assert b["root"][1] < 100 and b["tip"][1] < _box(b)[1]


def test_a_side_too_short_for_the_base_gives_the_tail_to_the_top_or_bottom():
    b = L.balloon("Exacto.", 200, 100, 150, (400, 110), shape="rounded")
    x0, y0, x1, y1 = _box(b)
    assert b["root"][1] == pytest.approx(y1 - L.ROUNDED_SINK)
    assert b["root"][0] > 200


def test_the_tip_stops_part_of_the_way_and_short_of_the_head():
    b = _rounded(target=(200, 300))
    (ex, ey), _, _ = L.rounded_exit(200, 100, *_half(b), _r(b), (200, 300))
    assert b["tip"] == pytest.approx((ex + (200 - ex)*.55, ey + (300 - ey)*.55))
    head = [(200 + 30*math.cos(a/10), 250 + 30*math.sin(a/10)) for a in range(63)]
    short = _rounded(target=(200, 260), avoid=head)
    assert not inside(short["tip"], head)


def _half(b):
    x0, y0, x1, y1 = _box(b)
    return (x1 - x0)/2, (y1 - y0)/2


def _r(b):
    return min(L.ROUNDED_CORNER*b["size"], _half(b)[1], _half(b)[0])


def test_offpanel_runs_to_the_border_and_ends_in_a_squink():
    b = _rounded(offpanel=(0, 0))
    assert b["offpanel"] and b["tip"] == pytest.approx((0, 0)) and len(b["shapes"]) == 3


@pytest.mark.parametrize("kind", ["small", "dashed", "normal"])
def test_small_and_dashed_take_the_shape(kind):
    b = L.balloon(LONG, 200, 100, 180, (200, 300), kind=kind, shape="rounded")
    assert b["kind"] == kind and " H" in b["shapes"][0]


def test_small_is_roomier_round_smaller_lettering():
    normal, small = _rounded(), L.balloon(LONG, 200, 100, 180, kind="small", shape="rounded")
    assert small["size"] < normal["size"]


@pytest.mark.parametrize("kind, why", [("burst", "a shout bursts"), ("thought", "a thought is a cloud"),
                                       ("chat", "already a rounded rectangle")])
def test_burst_thought_and_chat_refuse_it(kind, why):
    with pytest.raises(ValueError, match=f"a {kind} balloon can't take shape: rounded; .*{why}"):
        L.balloon("Hola.", 200, 100, 150, kind=kind, shape="rounded")
    with pytest.raises(ValueError, match=rf'^panel 1, balloon 1 "Hola.*": a {kind} balloon can\'t take shape'):
        to_svg(_spec({"kind": kind, "shape": "rounded"}))


def test_the_oval_is_the_default_and_unchanged():
    assert L.balloon(LONG, 200, 100, 180, (200, 300)) == L.balloon(LONG, 200, 100, 180, (200, 300), shape="oval")
    assert to_svg(_spec({})) == to_svg(_spec({"shape": "oval"})) == to_svg(_spec({"shape": None}))


def test_a_spec_draws_it():
    oval, box = _drawn(_spec({})), _drawn(_spec({"shape": "rounded"}))
    assert any(all(c in d for c in (" H", " V", " A")) for d in set(box) - set(oval))


def test_width_auto_works_on_a_rounded_balloon():
    to_svg(_spec({"shape": "rounded", "width": "auto"}))


@pytest.mark.parametrize("value", [float("nan"), float("inf"), True, "square", 1, ["rounded"]])
def test_a_shape_other_than_oval_or_rounded_is_refused(value):
    with pytest.raises(ValueError, match=r"shape must be one of oval, rounded, not"):
        to_svg(_spec({"shape": value}))
    with pytest.raises(ValueError, match=r"shape must be one of oval, rounded"):
        L.balloon("Hola.", 200, 100, 150, shape=value)


def test_a_cast_entry_can_speak_in_rounded_balloons_and_a_balloon_can_say_oval():
    cast = {"ana": {"x": 310, "y": 330, "balloon": {"shape": "rounded"}}}
    assert S.resolve_voices(_spec({}, cast))["panels"][0]["balloons"][0]["shape"] == "rounded"
    assert to_svg(_spec({}, cast)) == to_svg(_spec({"shape": "rounded"}))
    assert to_svg(_spec({"shape": "oval"}, cast)) == to_svg(_spec({}))


@pytest.mark.parametrize("value", [float("nan"), float("inf"), True, "square"])
def test_a_cast_default_shape_is_checked(value):
    cast = {"ana": {"x": 310, "y": 330, "balloon": {"shape": value}}}
    with pytest.raises(ValueError, match=r"cast entry 'ana': balloon: shape must be one of oval, rounded"):
        to_svg(_spec({}, cast))


def test_a_cast_default_of_a_chat_kind_refuses_rounded():
    cast = {"ana": {"x": 310, "y": 330, "balloon": {"kind": "chat", "shape": "rounded"}}}
    with pytest.raises(ValueError, match=r"cast entry 'ana': balloon: a chat balloon can't take shape: rounded"):
        to_svg(_spec({}, cast))


def test_mobile_overrides_take_no_shape():
    spec = {**_spec({}), "mobile": {"tiers": [{"h": 300, "panels": [{"w": 1}]}],
                                    "panels": {1: {"balloons": [{"shape": "rounded"}]}}}}
    with pytest.raises(ValueError, match="shape"):
        to_html(spec)


def test_the_lint_measures_the_border_gap_at_the_rounded_corner():
    """A rounded corner stands further from the panel's corner than a square one would: the lint reads the
    drawn shape, not its box."""
    b = _rounded()
    x0, y0, x1, y1 = _box(b)
    panel = [(x0 - 3, y0 - 3), (x0 + 1000, y0 - 3), (x0 + 1000, y0 + 1000), (x0 - 3, y0 + 1000)]
    assert border_gap(b, panel) == pytest.approx(3 - 2.5)
    corner = [(x0 - 3, y0 + 30), (x0 + 30, y0 - 3), (x0 + 1000, y0 + 1000)]   # a slanted edge across the corner
    square = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    assert border_gap(b, corner) > border_gap({**b, "outline": square}, corner)


@pytest.mark.parametrize("kind", ["burst", "thought", "chat"])
def test_a_cast_default_of_rounded_skips_a_kind_with_its_own_shape(kind):
    """A speaker who talks in rounded boxes still shouts in a burst, thinks in a cloud and types in chat."""
    cast = {"ana": {"x": 310, "y": 330, "balloon": {"shape": "rounded"}}}
    resolved = S.resolve_voices(_spec({"kind": kind}, cast))["panels"][0]["balloons"][0]
    assert "shape" not in resolved and resolved["kind"] == kind
    assert to_svg(_spec({"kind": kind}, cast)) == to_svg(_spec({"kind": kind}))


def test_a_cast_default_of_rounded_reaches_small_and_dashed():
    cast = {"ana": {"x": 310, "y": 330, "balloon": {"shape": "rounded"}}}
    for kind in ("small", "dashed"):
        assert S.resolve_voices(_spec({"kind": kind}, cast))["panels"][0]["balloons"][0]["shape"] == "rounded"


def test_a_cast_default_kind_with_its_own_shape_drops_a_default_shape_too():
    cast = {"ana": {"x": 310, "y": 330, "balloon": {"kind": "burst"}}}
    assert to_svg(_spec({"shape": "oval"}, cast)) == to_svg(_spec({}, cast))


def test_a_balloons_own_rounded_on_a_burst_is_still_refused_under_a_cast_default():
    cast = {"ana": {"x": 310, "y": 330, "balloon": {"shape": "rounded"}}}
    with pytest.raises(ValueError, match="a burst balloon can't take shape: rounded"):
        to_svg(_spec({"kind": "burst", "shape": "rounded"}, cast))


def test_a_cast_default_shape_of_null_is_an_oval_and_the_schema_takes_it():
    cast = {"ana": {"x": 310, "y": 330, "balloon": {"shape": None}}}
    assert to_svg(_spec({}, cast)) == to_svg(_spec({}))
    def shapes(node):   # every cast entry's balloon `shape` schema, wherever the cast schema nests it
        if isinstance(node, dict):
            if isinstance(node.get("balloon"), dict) and "shape" in node["balloon"].get("properties", {}):
                yield node["balloon"]["properties"]["shape"]
            for v in node.values():
                yield from shapes(v)
        elif isinstance(node, list):
            for v in node:
                yield from shapes(v)
    found = list(shapes(schema.build()[1]))
    assert found and all(None in s["enum"] for s in found)


def test_a_large_short_balloon_keeps_its_tail_base_inside_the_corners():
    b = L.balloon("A", 200, 100, 150, (400, 300), size=40, shape="rounded")
    nums = [float(n) for n in re.findall(r"-?[\d.]+", b["shapes"][1])]
    assert all(inside(p, b["outline"]) for p in (nums[:2], nums[-2:]))


@pytest.mark.parametrize("kind", [["burst"], {"burst": 1}])
def test_a_kind_that_isnt_text_doesnt_trip_the_cast_default(kind):
    """Merging a cast default looks the kind up only when it is text: a list or mapping isn't a crash there."""
    cast = {"ana": {"x": 310, "y": 330, "balloon": {"shape": "rounded"}}}
    try:
        to_svg(_spec({"kind": kind}, cast))
    except ValueError:
        pass   # a check on the kind itself may refuse it, naming the balloon
