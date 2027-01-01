"""`hand`: a page's, a panel's or an item's lines redrawn as a pen draws them (`handline.py`)."""
import math
import random
import re
import sys
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

import pytest

from comicspec import handline
from comicspec.geometry import INK
from comicspec.spec import load, to_svg

ROOT = Path(__file__).parent.parent
TABLE = {"type": "table", "x": 330}


def spec(page=None, style=None, **panel):
    return {"title": "t", "alt": "t", "page": {"width": 600, "tiers": [{"h": 400, "panels": [{"w": 1}]}], **(page or {})},
            "cast": {"ana": {"top": "#D9A441", "mouth": "open"}},
            "panels": [{"camera": [310, 230, 1], "background": "office", "under": [dict(TABLE)],
                        "figures": [{"who": "ana", "x": 200, "y": 330}],
                        "balloons": [{"text": "HI.", "speaker": "ana", "at": [400, 60]}],
                        "captions": [{"text": "Later", "at": "top-left"}], **({"style": style} if style else {}), **panel}]}


def item(given, where):
    """A spec with `given` keys on its table, its figure, its figure's cast entry or its background."""
    s = spec()
    p = s["panels"][0]
    if where == "background":
        p["background"] = {"type": "office", **given}
    else:
        {"prop": p["under"][0], "figure": p["figures"][0], "cast": s["cast"]["ana"]}[where].update(given)
    return s


def line(el, hand=1.0, k=1.0):
    return handline.drawn(el, hand, k)


def points(d):
    """Where a redrawn path goes: the ends of its relative steps, from each `M`, and the curves' own points."""
    out, here = [], (0.0, 0.0)
    for c, args in re.findall(r"([MLlqA])([^MLlqAZ]*)", d):
        v = [float(n) for n in re.findall(handline.NUMBER, args)]
        if c in "ML":
            here = (v[0], v[1])
        elif c == "A":
            here = (v[-2], v[-1])
        else:
            out += [(here[0] + v[i], here[1] + v[i + 1]) for i in range(0, len(v) - 2, 2)]
            here = (here[0] + v[-2], here[1] + v[-1])
        out.append(here)
    return out


def spread(svg):
    p = [q for d in re.findall(r' d="([^"]*)"', svg) for q in points(d)]
    xs, ys = zip(*p)
    return min(xs), min(ys), max(xs), max(ys)


STROKE = f'<path d="M0 50L300 50" fill="none" stroke="{INK}" stroke-width="2"></path>'


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), True, "loose", -.1, 1.1, 10**400, [1]])
@pytest.mark.parametrize("build, names", [
    (lambda v: spec(page={"hand": v}), "page: hand"), (lambda v: spec(hand=v), "panel 1: hand"),
    (lambda v: item({"hand": v}, "prop"), "panel 1, table: hand"), (lambda v: item({"hand": v}, "background"), "panel 1, office: hand"),
    (lambda v: item({"hand": v}, "figure"), "panel 1, ana: hand"), (lambda v: item({"hand": v}, "cast"), "panel 1, ana: hand")])
def test_a_hand_that_is_no_number_from_0_to_1_is_refused_by_name(build, names, bad):
    with pytest.raises(ValueError, match=f"^{names} must be a number from 0"):
        to_svg(build(bad))


@pytest.mark.parametrize("v", [None, 0, 0.0])
def test_no_hand_draws_as_before(v):
    plain = to_svg(spec())
    assert all(to_svg(s) == plain for s in (spec(page={"hand": v}), spec(hand=v),
                                            *(item({"hand": v}, w) for w in ("prop", "figure", "cast", "background"))))


def test_the_page_sets_the_hand_a_panel_overrides_it_and_an_item_overrides_both():
    page = to_svg(spec(page={"hand": .5}))
    assert page != to_svg(spec()) and page == to_svg(spec(hand=.5))
    assert to_svg(spec(page={"hand": .5}, hand=0)) == to_svg(spec())
    steady = item({"hand": 0}, "prop")
    steady["panels"][0]["hand"] = .5
    table = re.search(r"<ellipse[^>]*>", to_svg({**spec(), "panels": [{**spec()["panels"][0], "background": None, "figures": [], "balloons": []}]}))
    assert table and table[0] in to_svg(steady) and table[0] not in page


def test_a_figure_takes_its_own_hand_before_its_cast_entrys():
    both = item({"hand": 1}, "cast")
    both["panels"][0]["figures"][0]["hand"] = .5
    assert to_svg(both) == to_svg(item({"hand": .5}, "figure")) != to_svg(item({"hand": 1}, "cast"))


def test_an_inset_takes_its_panels_hand():
    inset = {"camera": [200, 200, 1], "figures": [{"who": "ana", "x": 200, "y": 330}]}
    svg = to_svg(spec(hand=.6, inset=inset))
    assert svg.count(f'stroke="{INK}"') < to_svg(spec(inset=inset)).count(f'stroke="{INK}"')/3


def test_a_placed_and_a_scattered_group_pass_their_hand_to_their_items():
    groups = {"groups": {"set": {"items": [dict(TABLE)]}}}
    for place in ({"type": "group", "name": "set"}, {"type": "scatter", "name": "set", "count": 2, "along": [[0, 0], [90, 0]]}):
        build = lambda **k: to_svg(spec(page=groups, under=[{**place, **k}]))
        assert build(hand=.5) != build()
        assert to_svg(spec(page={**groups, "hand": .5}, under=[{**place, "hand": 0}])) != to_svg(spec(page={**groups, "hand": .5}, under=[place]))


def test_lettering_borders_and_ids_are_kept_and_no_mark_is_left():
    s = spec(light="left", line="hatched")
    plain, drawn = to_svg(s), to_svg({**s, "page": {**s["page"], "hand": 1}})
    after = lambda svg: svg[svg.index("<text") - 900:]
    assert re.findall(r"<text.*?</text>", plain) == re.findall(r"<text.*?</text>", drawn) and after(plain)[900:] == after(drawn)[900:]
    assert handline.MARK not in drawn
    root = ET.fromstring(drawn)
    assert set(re.findall(r"url\(#([^)]+)\)", drawn)) <= {e.get("id") for e in root.iter()}


def test_an_ai_on_its_device_a_quoted_artwork_and_a_light_take_no_hand():
    for it in ({"type": "painting", "work": "mona-lisa"}, {"type": "framed"},
               {"type": "lighting", "kind": "spot", "x": 200, "y": 40, "to": [200, 400]}):
        alone = {"background": None, "figures": [], "under": [it], "balloons": []}
        assert to_svg(spec(hand=1, **alone)) == to_svg(spec(**alone))
    wave = lambda source, **k: to_svg(spec(background={"type": "greatwave", "source": source}, figures=[], under=[], balloons=[], **k))
    assert all(wave(s, hand=1) == wave(s) for s in ("scan", "trace")) and wave("drawn", hand=1) != wave("drawn")
    ai = spec(background=None, under=[], balloons=[])
    ai["cast"]["ana"] = {"kind": "ai"}
    assert to_svg({**ai, "page": {**ai["page"], "hand": 1}}) == to_svg(ai)


def test_the_same_line_is_drawn_the_same_each_time_and_another_differently():
    first = line(STROKE)
    handline._redrawn.cache_clear()
    assert line(STROKE) == first
    here, below = (points(re.search(r'd="([^"]*)"', line(s))[1]) for s in (STROKE, STROKE.replace("50", "90")))
    assert [round(y - 50, 1) for _, y in here] != [round(y - 90, 1) for _, y in below]


@pytest.mark.parametrize("k", [.5, 1, 1.85, 6])
def test_a_line_strays_and_overshoots_as_far_on_the_page_at_any_zoom(k):
    # a stroke 300 page pixels long whatever the zoom: within a pen's width of its place, and no more than 5 px past an end
    el = f'<path d="M0 50L{300/k} 50" fill="none" stroke="{INK}" stroke-width="{2/k}"></path>'
    x0, y0, x1, y1 = (v*k for v in spread(line(el, 1, k)))
    assert -5 <= x0 <= 2.1 and 297.9 <= x1 <= 305
    assert 1 < y1 - y0 < 8 and abs((y0 + y1)/2 - 50*k) < 3


def test_more_of_a_hand_strays_further():
    sways = [spread(line(STROKE, h)) for h in (.1, .5, 1)]
    heights = [b[3] - b[1] for b in sways]
    assert heights == sorted(heights) and heights[0] < 2.6 < heights[2]


def test_a_shape_keeps_its_fill_and_what_it_carries():
    el = (f'<rect x="10" y="10" width="200" height="90" fill="#AABBCC" stroke="{INK}" stroke-width="2" opacity="0.5" '
          'clip-path="url(#c)" stroke-opacity="0.4"></rect>')
    both, = ET.fromstring(f"<g>{line(el)}</g>")
    fill, ink = both
    assert both.attrib == {"opacity": "0.5"}   # the two fade as one, so the fill doesn't show through its line
    assert fill.tag == "rect" and fill.get("fill") == "#AABBCC" and not [k for k in fill.attrib if k.startswith("stroke")]
    assert ink.get("fill") == INK and ink.get("fill-opacity") == "0.4"
    assert all(e.get("opacity") is None and e.get("clip-path") == "url(#c)" for e in (fill, ink))
    assert ink.get("d").count("M") == 4   # a stroke a side, lifted at each corner


def area(d):
    p = points(d)
    return abs(sum(a[0]*b[1] - b[0]*a[1] for a, b in zip(p, p[1:] + p[:1])))/2


def inked(d, x, y):
    """Whether the filled path `d` covers a point, by how often it winds round it."""
    p, turns = points(d), 0
    for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
        if (ay <= y) != (by <= y) and (x < ax + (y - ay)*(bx - ax)/(by - ay)):
            turns += 1 if by > ay else -1
    return turns != 0


@pytest.mark.parametrize("d", ["M100 50q20 -24 40 0t40 0t40 0t40 0", "M100 50q20 -24 40 0T180 50T220 50T260 50",
                               "M100 50c10 -16 30 -16 40 0s30 16 40 0s30 -16 40 0s30 16 40 0"])
@pytest.mark.parametrize("hand", [.1, 1])
def test_a_wave_still_swings_both_ways_all_along(d, hand):
    went = points(re.search(r' d="([^"]*)"', line(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="2"></path>', hand))[1])
    for i, x in enumerate((100, 140, 180, 220)):   # an arch and a trough by turns, each 12 from its line
        reach = [(50 - y)*(-1)**i for px, y in went if x + 10 < px < x + 30]
        assert max(reach) > 8 and min(reach) > 2


@pytest.mark.parametrize("short, full", [
    ("M0 0Q10 -20 20 0T40 0T60 0", "M0 0Q10 -20 20 0Q30 20 40 0Q50 -20 60 0"), ("M0 0q10 -20 20 0t20 0 20 0", "M0 0Q10 -20 20 0Q30 20 40 0Q50 -20 60 0"),
    ("M0 0C5 -20 15 -20 20 0S35 20 40 0", "M0 0C5 -20 15 -20 20 0C25 20 35 20 40 0"), ("M0 0c5 -20 15 -20 20 0s15 20 20 0", "M0 0C5 -20 15 -20 20 0C25 20 35 20 40 0"),
    # after anything but a curve of its own kind, a T or an S has nothing to mirror
    ("M0 0Q10 -20 20 0L30 0T40 9", "M0 0Q10 -20 20 0L30 0Q30 0 40 9"), ("M0 0C5 -20 15 -20 20 0L30 0S35 20 40 0", "M0 0C5 -20 15 -20 20 0L30 0C30 0 35 20 40 0"),
    ("M0 0C5 -20 15 -20 20 0T40 9", "M0 0C5 -20 15 -20 20 0Q20 0 40 9"), ("M0 0Q10 -20 20 0S35 20 40 0", "M0 0Q10 -20 20 0C20 0 35 20 40 0")])
def test_a_smooth_curves_first_handle_mirrors_the_last_ones(short, full):
    a, b = (handline.outline("path", {"d": d}) for d in (short, full))
    assert [len(line) for line in a] == [len(line) for line in b]
    assert [q for line in a for p in line for q in p] == pytest.approx([q for line in b for p in line for q in p])


def test_a_line_strays_the_same_in_light_and_in_shade():
    shelf = '<rect x="10" y="10" width="200" height="90" fill="{}" stroke="{}" stroke-width="2"></rect>'
    lit, dark = (re.search(r' d="([^"]*)"', line(shelf.format(*c)))[1] for c in (("#DDDDDD", INK), ("#444444", "#000000")))
    assert lit == dark
    # a noir room in low key is drawn twice: each of its lines once more in the same place
    room = to_svg(spec(hand=1, style="noir", light="left", figures=[], under=[], balloons=[], captions=[]))
    dark, lit = (re.findall(r'<path d="([^"]*q[^"]*)" fill="#[^"]*"></path>', part) for part in re.split("<mask.*?</mask>", room, maxsplit=1))
    assert len(lit) > 9 and lit == dark


@pytest.mark.parametrize("k", [.3, .6, 1, 2])
def test_dots_drawn_as_round_ends_stay_dots(k):
    d = "".join(f"M{x} {y}h.1" for x in range(0, 200, 20) for y in range(0, 200, 20))
    el = f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="4" stroke-linecap="round"></path>'
    dots = re.search(r' d="([^"]*)"', line(el, 1, k))[1].split("Z")[:-1]
    assert len(dots) == 100
    for dot in dots:
        (x0, _), (x1, _), _ = points(dot)
        assert x1 - x0 == pytest.approx(4, abs=.2/k)   # each as wide as the line


@pytest.mark.parametrize("hand", [.5, 1])
def test_a_dot_over_a_stroke_of_the_same_path_leaves_no_hole(hand):
    # a fill is hollow where one outline goes round clockwise and another the other way
    el = f'<path d="M0 50H300M150 50h.1" fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round"></path>'
    rings = handline.outline("path", {"d": re.search(r' d="([^"]*)"', line(el, hand))[1]})
    ways = [sum(a[0]*b[1] - b[0]*a[1] for a, b in zip(r, r[1:])) for r in rings]
    assert len(ways) == 2 and ways[0]*ways[1] > 0


def test_hatching_tapers_to_a_point_and_other_sets_of_lines_keep_their_ends():
    def ends(d):   # how many points each stroke has, and how wide its start is
        p = [points(s) for s in re.search(r' d="([^"]*)"', line(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="2"></path>'))[1].split("Z")[:-1]]
        return [(len(s), math.dist(s[0], s[-1])) for s in p]
    hatching = ends(" ".join(f"M{x} 50 L{x + 41} {9 + x % 2}" for x in range(0, 60, 6)))
    assert all(n == 4 and wide > 1 for n, wide in hatching)   # a sliver's corners
    for d in ("".join(f"M{x} 0V200" for x in range(0, 200, 40)) + "".join(f"M0 {y}H200" for y in range(0, 200, 40)),
              "".join(f"M0 0l{90*math.cos(a)} {90*math.sin(a)}" for a in range(6))):
        assert all(n > 12 for n, _ in ends(d))   # drawn as strokes of the pen, with more points than a sliver


def test_a_line_enlarged_past_all_sense_takes_a_bounded_number_of_turns(monkeypatch):
    drawn = []
    class Counted(random.Random):
        def uniform(self, a, b):
            drawn.append(1)
            return super().uniform(a, b)
    monkeypatch.setattr(handline.random, "Random", Counted)
    handline._redrawn.cache_clear()
    line(STROKE.replace('"2"', '"2e-6"'), .5, 1e6)
    assert 0 < len(drawn) < 4*handline.TURNS


def moves(svg):
    """Each animation in `svg`, in order: what it says, when a click starts it included, and the element it moves."""
    return [(a.tag, a.attrib, el.tag, {k: v for k, v in el.attrib.items()}) for el in ET.fromstring(svg).iter()
            for a in el if a.tag.split("}")[1].startswith("animate")]


@pytest.mark.parametrize("keys", [{"emit": "love"}, {"thinking": True}, {"dissolve": {"amount": .5}}, {"double": True}, {"outline": "wavering"}])
@pytest.mark.parametrize("where", ["page", "table"])
def test_what_moves_still_moves_alone_and_again_on_a_click(keys, where):
    # a hand on one item alone goes over its whole panel too
    s = item(keys, "figure")
    s["panels"][0]["under"].append({"type": "launch_tower", "ship": "coming", "catch": True})
    with_hand = {**s, "page": {**s["page"], "hand": .6}} if where == "page" else \
        {**s, "panels": [{**s["panels"][0], "under": [{**TABLE, "hand": .6}, *s["panels"][0]["under"][1:]]}]}
    plain, drawn = to_svg(s), to_svg(with_hand)
    assert plain != drawn and moves(plain) == moves(drawn)
    assert len(moves(plain)) > 3 and all(".click" in a["begin"] for _, a, _, _ in moves(drawn))


@pytest.mark.parametrize("hand", [.5, 1])
def test_a_small_mouth_keeps_its_colour(hand):
    # an open mouth 5 px wide and 15 tall in a 2 px line, of which a ruled line leaves an oval 3 px by 13 in red
    kept = []
    for x in range(20, 120):
        el = f'<ellipse cx="{x}" cy="50" rx="2.5" ry="7.5" fill="#7A2A2A" stroke="{INK}" stroke-width="2"></ellipse>'
        d = re.search(r' d="([^"]*)"', line(el, hand))[1]
        red = [(u, v) for u in (-1, -.5, 0, .5, 1) for v in range(-5, 6) if (u/1.5)**2 + (v/6.5)**2 < .8]
        kept.append(sum(not inked(d, x + u, 50 + v) for u, v in red)/len(red))
    kept.sort()
    assert kept[10] > .8 and kept[0] > (.8 if hand < 1 else .5)   # at 1, one in ten may lose more of it


def test_a_brow_stays_firm_between_its_ends():
    for y in range(20, 120, 5):
        el = f'<path d="M100 {y}L118 {y - 2}" fill="none" stroke="{INK}" stroke-width="2"></path>'
        d = re.search(r' d="([^"]*)"', line(el))[1]
        assert area(d) > .6*2*18


def test_a_mark_too_small_to_show_it_is_left_alone():
    dot = f'<circle cx="50" cy="50" r="2" fill="#FFFFFF" stroke="{INK}" stroke-width="1"></circle>'
    assert line(dot) == dot and line(dot, 1, 4) != dot   # the same dot is large enough in a close-up


@pytest.mark.parametrize("el", [
    f'<path d="M0 0L90 0" fill="none" stroke="{INK}" stroke-width="2" stroke-dasharray="4 4"></path>',
    f'<path d="M0 0L90 0" fill="none" stroke="{INK}" stroke-width="2"><animate attributeName="d" dur="1s"></animate></path>',
    f'<clipPath id="c"><path d="M0 0L90 0L90 90Z" stroke="{INK}"></path></clipPath>',
    f'<text stroke="{INK}" x="9" y="9">SIGN</text>', '<path d="M0 0L90 0L90 90Z" fill="#AABBCC"></path>'])
def test_what_is_dashed_animated_lettered_or_has_no_line_is_left_alone(el):
    assert line(el) == el


def test_a_limbs_fill_is_left_and_its_outline_keeps_to_its_rim():
    for x in range(100, 400, 15):
        d = f"M{x} 100L{x} 400"
        arm = (f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="20" stroke-linecap="round"></path>'
               f'<path d="{d}" fill="none" stroke="#D9A441" stroke-width="16" stroke-linecap="round"></path>')
        under, over = ET.fromstring(f"<g>{line(arm)}</g>")
        assert over.get("stroke") == "#D9A441" and over.get("d") == d
        off = [abs(px - x) for px, py in points(under.get("d")) if 110 < py < 390]
        assert 7.9 < min(off) and max(off) < 12.1   # the fill's edge is 8 from the middle and the outline's 10


@pytest.mark.parametrize("style", ["noir", "manga-bw", "ukiyo-e", "cyberpunk", "grey"])
def test_a_palettes_colours_are_the_ones_it_had(style):
    inks = lambda svg: set(re.findall(r'(?:fill|stroke)="(#[0-9A-Fa-f]{6})"', svg))
    kw = dict(style=style, light="left", line="hatched")
    assert inks(to_svg(spec(hand=.6, **kw))) <= inks(to_svg(spec(**kw)))


@pytest.mark.parametrize("keys", [{"outline": "wavering"}, {"dissolve": {"amount": .5}}, {"double": True}, {"line": "wobbly"}])
def test_it_goes_with_a_figure_drawn_as_less_than_solid(keys):
    s = item({**keys, "hand": .6}, "figure")
    ET.fromstring(to_svg(s))


def test_a_hatched_page_stays_under_three_times_its_size():
    kw = dict(light="left", line="hatched")
    assert len(to_svg(spec(hand=1, **kw))) < 3*len(to_svg(spec(**kw)))


@pytest.mark.parametrize("view", ("desktop", "mobile"))
@pytest.mark.parametrize("seed", (1, 2, 3))
def test_a_page_is_drawn_the_same_where_sines_differ_in_their_last_bit(view, seed, monkeypatch):
    """Another computer's maths library rounds a sine or an arctangent its own way, and the page must not show it."""
    def forget():
        for name, module in list(sys.modules.items()):
            if name.startswith("comicspec"):
                for made in vars(module).values():
                    if hasattr(made, "cache_clear"):
                        made.cache_clear()

    def page():
        forget()
        return to_svg(load(ROOT / "specs" / "no-dar-de-comer.yaml"), view)

    def nudged(fn):
        def near(*args):
            v, way = fn(*args), zlib.crc32(f"{seed}{fn.__name__}{args}".encode()) % 3 - 1
            return math.nextafter(v, math.inf*way) if way and v not in (0, 1, -1) else v
        return near

    here = page()
    with monkeypatch.context() as m:
        for name in ("sin", "cos", "tan", "atan2", "dist", "hypot"):
            m.setattr(math, name, nudged(getattr(math, name)))
        there = page()
    forget()   # so no later test meets what the nudged maths drew
    assert there == here
