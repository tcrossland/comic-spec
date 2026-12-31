"""A figure drawn large (`s` above 1): its ink, its hatching and the margin round its head as wide on the page as at
its own size, as the camera's zoom keeps them."""
import math
import re

import pytest

from comicspec.figure import HATCH_GAP, HATCH_MOST, RH, enlargement, head_silhouette
from comicspec.spec import OUTLINES, PALETTES, to_svg

CAST = {"m": {"hair": "#D8B070"}, "o": {"kind": "cephalopod"}, "a": {"kind": "ai"}}


def page(pose, zoom=1, **panel):
    return to_svg({"title": "t", "alt": "t", "page": {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
                   "cast": CAST, "panels": [{"camera": [300, 250, zoom], "background": "plain", "figures": [pose], **panel}]})


def body(svg, x=300, y=330):
    """What a figure's own transform holds, to the end of the page."""
    _, found, rest = svg.partition(f'<g transform="translate({x}.0 {y}.0) scale(')
    assert found and f'translate({x}.0 {y}.0) scale(' not in rest
    return rest.split(')">', 1)[1]


def posed(who="m", **keys):
    return {"who": who, "x": 300, "y": 330, **keys}


KINDS = [("m", {}), ("m", {"yaw": 60, "fringe": True, "glasses": True, "headphones": True}), ("m", {"yaw": 180}),
         ("m", {"line": "ligne-claire"}), ("m", {"line": "wobbly"}), ("m", {"degrade": .4}), ("m", {"lc": "#7A2020"}),
         ("m", {"shadow": "solid", "hold": ["mug", "B"]}), ("m", {"cutout": "edge"}), ("m", {"style": "noir"}),
         ("m", {"style": "cyberpunk"}), ("o", {}), ("o", {"shadow": "solid"}), ("a", {})]


@pytest.mark.parametrize("who, keys", KINDS)
@pytest.mark.parametrize("s", [1.16, 2.6])
def test_a_figure_drawn_large_is_inked_as_the_zoom_would_ink_it(who, keys, s):
    large, near = body(page(posed(who, s=s, **keys))), body(page(posed(who, **keys), zoom=s))
    assert large == near != body(page(posed(who, **keys)))


def test_a_cardboard_backs_brown_line_is_no_ink_and_grows_with_it():
    assert body(page(posed(s=2.6, cutout="back"))) == body(page(posed(cutout="back")))


def test_zoom_and_size_even_the_ink_together():
    assert body(page(posed(s=2), zoom=1.5)) == body(page(posed(), zoom=3))


@pytest.mark.parametrize("who, keys", [*KINDS, ("m", {"line": "hatched"}), ("o", {"line": "hatched"})])
@pytest.mark.parametrize("s", [.16, .6, 1])
def test_a_small_figures_ink_shrinks_with_it(who, keys, s):
    assert body(page(posed(who, s=s, **keys))) == body(page(posed(who, **keys)))


def test_a_large_figure_in_an_inset_is_evened_too():
    def drawn(zoom, s):
        return body(page(posed(), inset={"at": "top-right", "w": .4, "h": .4, "camera": [300, 250, zoom], "figures": [posed(x=310, s=s)]}), x=310)
    assert drawn(1, 2) == drawn(2, 1) != drawn(1, 1)


@pytest.mark.parametrize("s, k", [(1.16, 1.16), (2, 2), (1e6, 1e6), (1, 1), (.5, 1), (0, 1), (-3, 1), (None, 1), (True, 1),
                                  ("2", 1), (float("nan"), 1), (float("inf"), 1), (10**400, 1)])
def test_enlargement_is_a_finite_size_above_one(s, k):
    assert enlargement({"s": s}) == k and enlargement({}) == 1


def strokes(svg):
    """The head's first set of hatching, or a mantle's, as each stroke's (x + y), which numbers the lines it lies on."""
    d = re.search(r'<g clip-path="url\(#s[hd]\w+\)"><path d="([^"]+)" fill="none"[^>]* stroke-width="([\d.]+)"', svg)
    ends = [tuple(map(float, m)) for m in re.findall(r"M(-?[\d.]+) (-?[\d.]+) L(-?[\d.]+) (-?[\d.]+)", d[1])]
    return [x + y for x, y, x2, y2 in ends if x2 > x and y2 < y], float(d[2]), ends


def first_part(who, s, **keys):
    """The hatching of the head, the last part of a figure drawn, or of a mantle."""
    svg = body(page(posed(who, s=s, line="hatched", light="left", **keys)))
    start = svg.rfind('<clipPath id="sh') if who == "m" else svg.find('<clipPath id="sd')
    return strokes(svg[start:])


@pytest.mark.parametrize("who", ["m", "o"])
@pytest.mark.parametrize("s", [1, 1.3, 2.6, HATCH_MOST])
def test_hatching_is_as_close_and_as_wide_on_the_page_at_any_size(who, s):
    lines, width, _ = first_part(who, s)
    gap = s*(max(lines) - min(lines))/(len(lines) - 1)/math.sqrt(2)
    assert gap == pytest.approx(HATCH_GAP, rel=.12)
    assert s*width == pytest.approx(.9, abs=.005*s)


def test_hatching_grows_no_closer_past_its_most():
    most, _, _ = first_part("m", HATCH_MOST)
    for s in (HATCH_MOST*2, 1e6):
        assert first_part("m", s)[0] == most


def test_hatching_ends_as_raggedly_on_the_page_at_any_size():
    """Lit from the left, the strokes start up to 5 px on the page past the middle of the head."""
    reach = [-s*min(x for x, *_ in first_part("m", s)[2]) for s in (1, 2.6, HATCH_MOST)]
    assert all(3.5 < r < 5.6 for r in reach)


@pytest.mark.parametrize("s", [.5, 1, 1.5, 3])
@pytest.mark.parametrize("cutout, ink", [(None, 1), ("edge", 1), ("back", 1e9)])   # a cardboard back's outline grows with it
def test_the_ink_round_a_head_is_as_wide_for_a_tail_at_any_larger_size(s, cutout, ink):
    top = min(y for _, y in head_silhouette({"x": 300, "y": 330, "s": s, "yaw": 0, "cutout": cutout}))
    assert 330 - top == pytest.approx(s*(104 + RH) + min(s, ink), abs=.02*s)


@pytest.mark.parametrize("s", [.5, 1, 3])
def test_the_ink_round_a_mantle_is_as_wide_for_a_tail_at_any_larger_size(s):
    from comicspec.cephalopod import mantle_outline
    p = {"kind": "cephalopod", "x": 300, "y": 330, "s": s, "ground": None}
    drawn, bare = (min(y for _, y in pts) for pts in (OUTLINES["cephalopod"](p), mantle_outline(p)))
    assert bare - drawn == pytest.approx(min(s, 1), abs=.02)


def torso_lines(svg):
    """The widths of every line drawn along the outline of a torso with a coat over it: the torso's, the coat's and,
    where shading covers them, the outline drawn again."""
    path = re.compile(r'<path d="([^"]+)"[^>]*? stroke-width="([\d.]+)"[^>]*></path>')
    drawn = path.findall(svg)
    d = next(a for (a, _), (b, _) in zip(drawn, drawn[1:]) if a == b and a.endswith("Z") and "Q" in a)
    return [float(w) for a, w in drawn if a == d and float(w)]


@pytest.mark.parametrize("keys", [{"coat": "long"}, {"coat": "suit"}, {"coat": "long", "shadow": "solid"}, {"coat": "long", "yaw": 60},
                                  {"coat": "long", "bust": .6, "waist": .5}, {"coat": "mac"},
                                  {"coat": "long", "coat_colour": "#1E1A16"}, {"coat": "mac", "coat_colour": "#1E1A16"},
                                  {"coat": "mac", "coat_colour": "#000000", "style": "noir"}])
@pytest.mark.parametrize("line", ["clean", "wobbly", "ligne-claire", "hatched"])
def test_a_coats_outline_narrows_with_every_other_line(keys, line):
    keys = {**keys, "line": line, "hands": "round"}   # a hand whose lines are as many at any size, so a wobble goes the same way
    at_one = torso_lines(body(page(posed(**keys))))
    assert len(at_one) >= 2 and max(at_one) < 4
    for large in (body(page(posed(**keys), zoom=2.5)), body(page(posed(s=2.5, **keys)))):
        assert torso_lines(large) == pytest.approx([w/2.5 for w in at_one], abs=.011)


def test_a_limb_keeps_its_thickness_while_its_outline_narrows():
    from comicspec.layout import even_lines
    ink, d = "#1E1A16", "M0 0 L0 30"
    def limb(outline, fill, colour="#345678", inside="none"):
        return (f'<path d="{d}" fill="none" stroke="{ink}" stroke-width="{outline}"></path>'
                f'<path d="{d}" fill="{inside}" stroke="{colour}" stroke-width="{fill}"></path>')
    assert even_lines(limb("14", "10"), 2, {ink}) == limb("12.00", "10")
    assert even_lines(limb("14", "10", ink), 2, {ink}) == limb("12.00", "10", ink)   # a sleeve as dark as its line
    assert even_lines(limb("2", "2", ink, "#345678"), 2, {ink}) == limb("1.00", "1.00", ink, "#345678")
    assert even_lines(limb("2", "2", ink, ink), 2, {ink}) == limb("1.00", "1.00", ink, ink)   # a black coat


@pytest.mark.parametrize("style", ["noir", "manga-bw", "cyberpunk", "ukiyo-e"])
@pytest.mark.parametrize("coat", [{"coat": "long"}, {"coat": "mac"}])
def test_a_coats_outline_is_the_styles_ink(style, coat):
    """A palette draws a coat over a torso as two shapes, each outlined in ink, and not as a limb, whose fill's
    stroke takes a fill's colour."""
    art = body(page(posed(style=style, **coat)))
    path = re.compile(r'<path d="([^"]+)"[^>]*? stroke="([^"]+)"')
    drawn = path.findall(art)
    d = next(a for (a, _), (b, _) in zip(drawn, drawn[1:]) if a == b and a.endswith("Z") and "Q" in a)
    ink = PALETTES[style]("#1E1A16", "stroke")
    assert [c for a, c in drawn if a == d] == [ink, ink]
    at_one, near = torso_lines(art), torso_lines(body(page(posed(style=style, **coat), zoom=2.5)))
    assert near == pytest.approx([w/2.5 for w in at_one], abs=.011)


def test_a_fringe_is_an_outline_and_its_fill():
    """A fringe is two filled shapes on one path too, but the top one's stroke is its own fill's colour: hair over
    its ink, and not a second outline."""
    from comicspec.layout import even_lines
    from comicspec.palette import recoloured
    ink, hair, d = "#1E1A16", "#C9A26B", "M0 0 L9 0 L4 9Z"
    def fringe(ink, hair, outline, over):
        return (f'<path d="{d}" fill="{hair}" stroke="{ink}" stroke-width="{outline}"></path>'
                f'<path d="{d}" fill="{hair}" stroke="{hair}" stroke-width="{over}"></path>')
    assert even_lines(fringe(ink, hair, "5", "1"), 2, {ink}) == fringe(ink, hair, "3.00", "1")
    for pal in PALETTES.values():
        assert recoloured(fringe(ink, hair, "5", "1"), pal) == fringe(pal(ink, "stroke"), pal(hair, "fill"), "5", "1")
