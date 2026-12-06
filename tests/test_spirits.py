"""Spirits: `outline: wavering` on a person and a cephalopod."""
import re

import pytest
import yaml

from comicspec import to_svg
from comicspec.cephalopod import cephalopod
from comicspec.figure import figure
from comicspec.spirits import WAVER_FRAMES

from test_motion import problems

DRAWERS = {"person": figure, "cephalopod": lambda **kw: cephalopod(species="octopus", **kw)}
GHOST = """page: {width: 800, tiers: [{h: 300, panels: [{w: .5}, {w: .5}]}]}
mobile: {tiers: [{h: 300, panels: [{w: 1}]}, {h: 300, panels: [{w: 1}]}]}
cast:
  boo: {x: 300, y: 330, outline: wavering}
  olga: {kind: cephalopod, species: octopus, x: 310, y: 330, outline: wavering, line: wobbly}
panels:
  - {camera: [310, 250, 1], background: office,
     layers: {ghost: {z: 20, opacity: .5, items: [{who: boo}]}}}
  - {camera: [310, 250, 1], figures: [{who: olga}]}
"""


@pytest.mark.parametrize("kind", DRAWERS)
@pytest.mark.parametrize("bad", [float("nan"), float("inf"), True, "wobbly", 3, ["wavering"]])
def test_outline_refuses_what_it_doesnt_draw(kind, bad):
    with pytest.raises(ValueError, match="outline must be wavering, or null"):
        DRAWERS[kind](outline=bad)


@pytest.mark.parametrize("kind", DRAWERS)
def test_a_null_outline_is_the_steady_line(kind):
    assert DRAWERS[kind](outline=None) == DRAWERS[kind]()
    assert "waver" not in DRAWERS[kind]()


@pytest.mark.parametrize("kind", DRAWERS)
def test_a_wavering_outline_steps_through_the_filters_from_the_still(kind):
    steady, wavering = DRAWERS[kind](), DRAWERS[kind](outline="wavering")
    frames = ";".join(f"url(#waver-{i})" for i in range(WAVER_FRAMES))
    m = re.search(r'<g filter="url\(#waver-0\)"><animate attributeName="filter" values="([^"]+)"[^>]*'
                  r'calcMode="discrete"/>', wavering)
    assert m and m.group(1) == frames
    inner = wavering[wavering.index(m.group(0)) + len(m.group(0)):]
    assert steady.split(">", 1)[1] in inner   # the figure inside is drawn as it is with a steady line


def test_a_wavering_line_can_also_wobble():
    svg = figure(outline="wavering", line="wobbly")
    assert svg.index("url(#waver-0)") < svg.index("url(#wobble)")


def test_the_page_writes_the_ripples_filters_once_and_only_when_used():
    svg = to_svg(yaml.safe_load(GHOST))
    for i in range(WAVER_FRAMES):
        assert svg.count(f'<filter id="waver-{i}"') == 1
    assert problems(svg) == []
    assert 'id="panel0" cursor="pointer"' in svg and 'id="panel1" cursor="pointer"' in svg
    plain = yaml.safe_load(GHOST)
    del plain["cast"]["boo"]["outline"], plain["cast"]["olga"]["outline"]
    assert 'id="waver-' not in to_svg(plain)


def test_the_mobile_copy_refers_to_its_own_ripple_filters():
    svg = to_svg(yaml.safe_load(GHOST), "mobile")
    ids = set(re.findall(r'\sid="([^"]+)"', svg))
    refs = set(re.findall(r"url\(#([^)]+)\)", svg))
    assert {f"m-waver-{i}" for i in range(WAVER_FRAMES)} <= refs <= ids
    assert problems(svg) == []


# ---------------- dissolve ----------------
from comicspec.spirits import DOTS, DISSOLVE_RUN, dissolve_checked, edge_points  # noqa: E402


@pytest.mark.parametrize("kind", DRAWERS)
@pytest.mark.parametrize("bad, says", [
    ("yes", "dissolve takes true, false or a mapping"), (.5, "dissolve takes true, false or a mapping"),
    ({"amount": float("nan")}, "amount must be a number from 0 up to 1"),
    ({"amount": float("inf")}, "amount must be a number from 0 up to 1"),
    ({"amount": True}, "amount must be a number from 0 up to 1"), ({"amount": 1}, "amount must be a number from 0 up to 1"),
    ({"amount": -.1}, "amount must be a number from 0 up to 1"), ({"amount": ".5"}, "amount must be a number from 0 up to 1"),
    ({"towards": "north"}, "towards must be down, right, up, left or screen degrees"),
    ({"towards": float("nan")}, "towards must be down, right, up, left or screen degrees"),
    ({"towards": float("inf")}, "towards must be down, right, up, left or screen degrees"),
    ({"towards": True}, "towards must be down, right, up, left or screen degrees"),
    ({"amout": .3}, "dissolve has no amout"),
])
def test_dissolve_refuses_what_it_doesnt_draw(kind, bad, says):
    with pytest.raises(ValueError, match=says):
        DRAWERS[kind](dissolve=bad)


def test_dissolve_takes_true_for_the_defaults_and_null_for_each_default():
    assert dissolve_checked(True) == dissolve_checked({}) == dissolve_checked({"amount": None, "towards": None}) \
        == {"amount": .3, "angle": 180}
    assert dissolve_checked({"towards": "right"})["angle"] == 90 and dissolve_checked({"towards": -45})["angle"] == -45


@pytest.mark.parametrize("kind", DRAWERS)
@pytest.mark.parametrize("off", [None, False])
def test_no_dissolve_draws_the_figure_as_it_is(kind, off):
    assert DRAWERS[kind](dissolve=off) == DRAWERS[kind]()


@pytest.mark.parametrize("kind", DRAWERS)
def test_a_dissolving_figure_fades_from_the_amount_and_breaks_into_dots_from_its_edges(kind):
    whole = DRAWERS[kind]()
    svg = DRAWERS[kind](dissolve={"amount": .4})
    assert whole.split(">", 1)[1].removesuffix("</g>") in svg   # the figure itself, drawn as it is
    assert re.search(r'<g opacity="0.60"><animate attributeName="opacity" values="0.60;[^"]*;0.00"[^>]*'
                     r'fill="freeze"/>', svg)
    dots = re.findall(r'<circle cx="([-\d.]+)" cy="([-\d.]+)" r="[\d.]+" fill="(#[0-9A-Fa-f]{3,6})" opacity="([\d.]+)">'
                      r'<animateTransform attributeName="transform" type="translate" additive="sum"', svg)
    assert len(dots) == DOTS
    edge = edge_points(whole.split(">", 1)[1].removesuffix("</g>"))
    colours = {c for _, c in edge}
    assert {c for *_, c, _ in dots} <= colours
    assert any(float(o) > 0 for *_, o in dots) and any(float(o) == 0 for *_, o in dots)   # some left, some not yet


def test_a_dissolve_is_repeatable_for_a_seed_and_varies_with_it():
    assert figure(dissolve=True, seed=4) == figure(dissolve=True, seed=4) != figure(dissolve=True, seed=5)


def test_the_dots_drift_towards_their_side():
    def drift(towards):
        svg = figure(dissolve={"amount": 0, "towards": towards})
        moves = re.findall(r'type="translate" additive="sum" values="0 0;[^"]*;([-\d.]+) ([-\d.]+)"', svg)
        return [(float(x), float(y)) for x, y in moves]
    assert all(y < 0 for _, y in drift("up")) and all(x > 0 for x, _ in drift("right"))
    assert all(y > 0 for _, y in drift("down")) and all(x < 0 for x, _ in drift("left"))


def test_a_dissolve_stops_within_5_s_and_starts_at_the_still():
    assert DISSOLVE_RUN <= 5
    spec = yaml.safe_load(GHOST)
    spec["cast"]["boo"]["dissolve"] = {"amount": .5, "towards": 30}
    spec["cast"]["olga"]["dissolve"] = True
    for view in ("desktop", "mobile"):
        assert problems(to_svg(spec, view)) == []


def test_the_edges_follow_transforms_arcs_and_curves():
    square = edge_points('<g transform="translate(10 20) scale(2)"><rect x="0" y="0" width="3" height="3" '
                         'fill="#112233"></rect></g>')
    xs, ys = [p[0] for p, _ in square], [p[1] for p, _ in square]
    assert (min(xs), max(xs), min(ys), max(ys)) == (10, 16, 20, 26)
    arc = edge_points('<path d="M0 0 A10 10 0 0 1 20 0" stroke="#000000" fill="none"></path>')
    assert min(p[1] for p, _ in arc) == pytest.approx(-10, abs=.5)   # a half circle above the line, sweep 1
    rot = edge_points('<g transform="rotate(90 0 0)"><path d="M10 0 l0 0" stroke="#000000"></path></g>')
    assert rot[0][0] == pytest.approx((0, 10))
    assert edge_points('<path d="M0 0 L5 0" fill="none" stroke="none"></path>') == []


# ---------------- double ----------------
from comicspec.spirits import DOUBLE_COLOUR, SPARKS, double_checked  # noqa: E402


@pytest.mark.parametrize("kind", DRAWERS)
@pytest.mark.parametrize("bad, says", [
    ("yes", "double takes true, false or a mapping"), (60, "double takes true, false or a mapping"),
    ({"rise": float("nan")}, "rise must be a number from 0"), ({"rise": float("inf")}, "rise must be a number from 0"),
    ({"rise": True}, "rise must be a number from 0"), ({"rise": -5}, "rise must be a number from 0"),
    ({"rise": "60"}, "rise must be a number from 0"),
    ({"colour": "blue"}, "colour must be a hex colour"), ({"colour": True}, "colour must be a hex colour"),
    ({"colour": float("nan")}, "colour must be a hex colour"),
    ({"colour": "#fff", "color": "#000"}, "colour and color are one key"), ({"raise": 5}, "double has no raise"),
])
def test_double_refuses_what_it_doesnt_draw(kind, bad, says):
    with pytest.raises(ValueError, match=says):
        DRAWERS[kind](double=bad)


def test_double_takes_true_for_the_defaults_null_for_each_and_either_spelling():
    assert double_checked(True) == double_checked({"rise": None, "colour": None}) == {"rise": 70, "colour": DOUBLE_COLOUR}
    assert double_checked({"color": "#F2C94C"})["colour"] == "#F2C94C"


@pytest.mark.parametrize("kind", DRAWERS)
@pytest.mark.parametrize("off", [None, False])
def test_no_double_draws_the_figure_as_it_is(kind, off):
    assert DRAWERS[kind](double=off) == DRAWERS[kind]()


@pytest.mark.parametrize("kind", DRAWERS)
def test_a_double_is_a_tinted_wavering_copy_risen_behind_the_body_with_sparks(kind):
    whole = DRAWERS[kind]()
    inner = whole.split(">", 1)[1].removesuffix("</g>")
    svg = DRAWERS[kind](double={"rise": 50, "colour": "#FFD700"})
    assert svg.endswith(inner + "</g>")   # the body itself, drawn as it is, last: over its double
    double = svg[:svg.rindex(inner)]
    assert re.search(r'<g transform="translate\(0 -50(\.0)?\)"><animateTransform attributeName="transform" '
                     r'type="translate" from="0 -50(\.0)?" to="0 -62(\.0)?"', double)
    assert 'url(#waver-0)' in double and '<g opacity="0.55">' in double
    assert len(re.findall(r'<g opacity="1"><animate attributeName="opacity" values="1;.2;1"', double)) == SPARKS
    colours = set(re.findall(r'(?:fill|stroke)="(#[0-9A-Fa-f]{6})"', double))
    assert colours and not colours & set(re.findall(r'(?:fill|stroke)="(#[0-9A-Fa-f]{6})"', inner)) - {"#FFD700"}


def test_a_double_stops_within_5_s_and_starts_at_the_still():
    spec = yaml.safe_load(GHOST)
    spec["cast"]["boo"]["double"] = True
    spec["cast"]["olga"]["double"] = {"rise": 40, "color": "#F2C94C"}
    for view in ("desktop", "mobile"):
        assert problems(to_svg(spec, view)) == []


# ---------------- what the review found ----------------
from comicspec.hands import HAND_SHAPES  # noqa: E402
from comicspec.held import HELD  # noqa: E402


@pytest.mark.parametrize("kind", DRAWERS)
@pytest.mark.parametrize("bad", [float("nan"), float("inf"), True, "a", [1], 1.5])
def test_seed_must_be_a_whole_number(kind, bad):
    with pytest.raises(ValueError, match="seed must be a whole number"):
        DRAWERS[kind](seed=bad, double=True)


@pytest.mark.parametrize("kind", DRAWERS)
def test_a_null_seed_is_the_default(kind):
    assert DRAWERS[kind](seed=None, dissolve=True) == DRAWERS[kind](dissolve=True)


def test_the_edges_refuse_a_shape_they_cant_follow():
    for tag in ('<line x1="0" y1="0" x2="5" y2="5" stroke="#000000"></line>',
                '<polygon points="0 0 5 0 5 5" fill="#000000"></polygon>', '<text fill="#000000">A</text>'):
        with pytest.raises(ValueError, match="can't sample the edge of a <"):
            edge_points(tag)


@pytest.mark.parametrize("obj", sorted(HELD))
def test_every_held_object_dissolves_and_doubles(obj):
    for hand in ("A", "B", "both"):
        try:
            figure(hold=[obj, hand])
        except ValueError:
            continue
        assert figure(hold=[obj, hand], dissolve=True, double=True)
        return
    pytest.fail(f"no hand holds a {obj}")


@pytest.mark.parametrize("shape", HAND_SHAPES)
def test_every_hand_shape_dissolves_and_doubles(shape):
    assert figure(hands=shape, armA=(100, 40), dissolve=True, double=True)


def test_framing_reaches_up_over_a_double():
    def scale(double):
        spec = {"page": {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
                "cast": {"ana": {"x": 300, "y": 330, **({"double": {"rise": 80}} if double else {})}},
                "panels": [{"camera": {"frame": "ana", "shot": "close"}, "figures": [{"who": "ana"}]}]}
        svg = to_svg(spec)
        k = float(re.search(r'<g transform="translate\([-\d. ]+\) scale\(([\d.]+)\)">', svg).group(1))
        return k
    assert scale(True) < scale(False)
