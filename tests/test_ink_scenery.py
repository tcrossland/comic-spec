"""A strip style's line on scenery (`ink.py`): ligne claire's even outlines, and hatching by tone."""
import re
from xml.dom import minidom

import pytest
import yaml

import comicspec.spec as spec_module
from comicspec import to_svg
import random

from comicspec.figure import CLAIRE, HATCH_W, clear, hatch_d
from comicspec.geometry import INK
from comicspec.ink import BIG, GAP, ZOOMS, hatch_defs, hatch_fills, kept, path_box, scenery, shape_box, tone
from comicspec.palette import PALETTES, luma
from comicspec.scenes import BACKGROUNDS

STROKES = r'<g clip-path="url\(#(hs\w+)\)"><path d="((?:M-?\d+ -?\d+ L-?\d+ -?\d+ ?)+)" fill="none" stroke="([^"]+)" stroke-width="([\d.]+)"'
rect = lambda fill, x=0, y=0, w=100, h=80, more="": (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{INK}" '
                                                     f'stroke-width="2"{more}></rect>')
GREY, CHARCOAL, CREAM, RED = "#999999", "#333333", "#F4EBD8", "#C0453A"


def segments(d):
    return [((float(a), float(b)), (float(c), float(e))) for a, b, c, e in re.findall(r"M(-?\d+) (-?\d+) L(-?\d+) (-?\d+)", d)]


def strokes(svg):
    (found,) = re.findall(STROKES, svg)
    return segments(found[1])


# ---------------- tone and boxes ----------------
def test_a_greys_tone_is_its_luma_and_a_strong_colour_reads_lighter_than_its_luma():
    for c in ("#000000", "#333333", "#999999", "#FFFFFF"):
        assert tone(c) == pytest.approx(luma(c))
    assert tone(RED) > luma(RED) + .1 and tone("#1C2340") < .45              # colour isn't shade; a night wall is
    assert all(0 <= tone(c) <= 1 for c in ("#FF0000", "#00F", "#abc", "#102030"))


@pytest.mark.parametrize("d, box", [
    ("M10 20 L50 60 L30 5Z", (10, 5, 50, 60)),
    ("M10 20 H80 V70 H10Z", (10, 20, 80, 70)),
    ("M10 20 l30 0 l0 40 h-10 v-5", (10, 20, 40, 60)),
    ("M0 0 C10 -20 40 -20 50 0", (0, -15, 50, 0)),                           # the curve itself, not its control points
    ("M0 0 A20 20 0 0 1 40 0", (0, -20, 40, 0)),                             # an arc's bulge: a semicircle has a height
    ("M0 0 q10 10 20 0", (0, 0, 20, 5)),
    ("M0 0 h50 50", (0, 0, 100, 0)),                                         # a repeated relative step starts where the last ended
    ("M0 0 l50 0 0 50 -50 0z", (0, 0, 50, 50)),
    ("M0 0 c10 0 20 10 30 30 10 0 20 10 30 30", (0, 0, 60, 60)),
    ("M200 200 L300 200 L300 300z m-190 -190 l20 0 l0 20z", (10, 10, 300, 300)),   # after z, from the subpath's start
    ("M.5 1e1 L-3.25 4", (-3.25, 4, .5, 10)),
])
def test_a_paths_box_holds_its_points(d, box):
    assert path_box(d) == pytest.approx(box)


def test_a_box_is_none_for_what_cant_be_placed():
    assert path_box("") is None and path_box("M0 0 B5 5") is None and path_box("L5 5") is None and path_box("M0") is None
    assert shape_box("rect", ' x="1" y="2" width="30" height="40" fill="#333"') == (1, 2, 31, 42)
    assert shape_box("circle", ' cx="10" cy="20" r="5"') == (5, 15, 15, 25)
    assert shape_box("ellipse", ' cx="10" cy="20" rx="5" ry="8"') == (5, 12, 15, 28)
    assert shape_box("rect", ' width="30" height="40"') == (0, 0, 30, 40)    # x and y left out are 0, as SVG reads them
    assert shape_box("rect", ' x="1" y="2" width="30" height="40" transform="rotate(20)"') is None
    assert shape_box("path", ' fill="#333"') is None


# ---------------- hatching fills ----------------
@pytest.mark.parametrize("shape", [
    rect(CREAM), rect(CHARCOAL, w=4, h=4), rect(GREY, w=30, h=30),           # light; under SMALL; small and only mid
    rect(INK), rect("#1e1a16", w=20, h=20),                                  # the ink itself: lines on it wouldn't show
    f'<pattern id="p">{rect(CHARCOAL)}</pattern>', f'<defs>{rect(CHARCOAL)}</defs>',
    rect(GREY, more=' opacity=".5"'), rect(GREY, more=' fill-opacity="0.4"'), rect(GREY, more=' transform="rotate(5)"'),
    f'<clipPath id="c">{rect(CHARCOAL)}</clipPath>', f'<mask id="m">{rect(CHARCOAL)}</mask>',
    '<rect width="90" height="90" fill="url(#t1)"></rect>', '<path d="M0 0 L90 90" fill="none" stroke="#333333"></path>',
    f'<text x="5" y="5" fill="{CHARCOAL}">HI</text>',
])
def test_what_isnt_a_solid_shape_of_a_tone_and_size_is_left_as_drawn(shape):
    assert hatch_fills(shape) == shape


@pytest.mark.parametrize("light, dark_right", [(None, True), ("left", True), ("right", False)])
def test_a_large_mid_shape_is_hatched_over_the_half_away_from_the_light(light, dark_right):
    svg = hatch_fills(rect(GREY), light=light)
    assert svg.startswith(rect(GREY)) and svg.count("<clipPath") == 1
    segs = strokes(svg)
    assert len(segs) > 8 and {b[1] > a[1] for a, b in segs} == {False}       # one set, no crossing
    if dark_right:
        assert min(a[0] for a, b in segs) >= 50 - 6 and max(b[0] for a, b in segs) <= 101
    else:
        assert max(b[0] for a, b in segs) <= 50 + 6 and min(a[0] for a, b in segs) >= -1
    clip = re.search(r'<clipPath id="(hs\w+)">(.*?)</clipPath>', svg)
    assert clip[2] == f'<rect x="0" y="0" width="100" height="80" fill="{GREY}"></rect>'   # the shape, without its line
    assert f'clip-path="url(#{clip[1]})"' in svg


def test_a_large_dark_shape_is_hatched_all_over_and_crossed():
    segs = strokes(hatch_fills(rect(CHARCOAL)))
    assert {b[1] > a[1] for a, b in segs} == {False, True}
    assert min(a[0] for a, b in segs if b[1] < a[1]) <= 3                    # the first set reaches the lit edge


def test_a_small_darker_shape_takes_the_line_pattern_crossed_when_near_black():
    small = dict(w=20, h=30)
    one, two = hatch_fills(rect("#555555", **small)), hatch_fills(rect("#1A1A1A", **small))
    assert one == rect("#555555", **small) + '<rect x="0" y="0" width="20" height="30" fill="url(#hh1-100-1E1A16)"></rect>'
    assert two.endswith('fill="url(#hh2-100-1E1A16)"></rect>') and "<clipPath" not in one + two
    assert 'url(#hh1-' in hatch_fills(rect("#808080", **small))              # tone .5: under FINE, well over DARK
    assert BIG > 30 and "url(#hh" not in hatch_fills(rect("#555555"))       # a large one takes strokes


def test_hatching_is_the_same_every_time_and_each_shapes_is_its_own():
    a, b = rect(GREY), rect(GREY, x=200)
    assert hatch_fills(a + b) == hatch_fills(a + b) == hatch_fills(a) + hatch_fills(b)
    (ia, da, _, _), (ib, db, _, _) = re.findall(STROKES, hatch_fills(a + b))
    assert ia != ib and len(segments(da)) > 5 and len(segments(db)) > 5
    assert hatch_fills(a, seed=2) != hatch_fills(a, seed=3)
    assert hatch_fills(a + a).count(f'<clipPath id="{ia}">') == 2            # the same shape twice: one id, one content


def test_hatching_keeps_its_spacing_on_the_page_between_two_zooms():
    n = lambda k: len(strokes(hatch_fills(rect(GREY, w=200, h=200), k)))
    assert n(.6) < n(1) < n(1.5) and n(1)/n(.6) == pytest.approx(1/.6, rel=.25)   # scene units: GAP/k apart
    assert kept(.1) == ZOOMS[0] and kept(9) == ZOOMS[1] and kept(1) == 1 and kept(.62) == .6
    assert hatch_fills(rect(GREY), .1) == hatch_fills(rect(GREY), ZOOMS[0])
    assert 'url(#hh1-60-1E1A16)' in hatch_fills(rect("#555555", w=20, h=30), .6)
    gap = sorted(a[1] + a[0] for a, b in strokes(hatch_fills(rect(GREY, w=300, h=300))))
    steps = [q - p for p, q in zip(gap, gap[1:])]
    assert sum(steps)/len(steps) == pytest.approx(GAP*2**.5, rel=.15)        # each stroke lies on x + y = c


def test_the_patterns_written_are_the_ones_used_at_the_spacing_of_their_zoom():
    assert hatch_defs("<rect></rect>") == "" and hatch_defs(hatch_fills(rect(GREY))) == ""
    svg = hatch_fills(rect("#555555", w=20, h=30), .6) + hatch_fills(rect("#1A1A1A", w=20, h=30), 1) * 2
    defs = hatch_defs(svg)
    assert re.findall(r'<pattern id="(hh\d-\d+-\w+)"', defs) == ["hh1-60-1E1A16", "hh2-100-1E1A16"]
    assert 'scale(1.667)' in defs and 'scale(1.000)' in defs and defs.count(f'stroke-width="{HATCH_W}"') == 2
    one, two = defs.split("</pattern>")[:2]
    assert f"V{GAP:g}" not in one and f"V{GAP:g}" in two and f'stroke="{INK}"' in one   # the second is the crossed one
    blue = hatch_defs(hatch_fills(rect("#555555", w=20, h=30), ink="#26324a"))
    assert 'id="hh1-100-26324A"' in blue and 'stroke="#26324A"' in blue
    minidom.parseString(f"<svg>{defs}</svg>")


@pytest.mark.parametrize("name", sorted(n for n in BACKGROUNDS if n not in ("none",)))
def test_every_background_hatches_to_well_formed_plain_svg_with_its_own_art_intact(name):
    art = BACKGROUNDS[name]()
    svg = hatch_fills(art, 1)
    minidom.parseString(f"<svg>{svg}</svg>")
    assert "foreignObject" not in svg and "<script" not in svg
    stripped = re.sub(r'<clipPath id="hs\w+">.*?</clipPath><g clip-path="url\(#hs\w+\)">.*?</g>', "", svg)
    stripped = re.sub(r'<(rect|path|circle|ellipse) [^>]*fill="url\(#hh\d-\d+-\w+\)"[^>]*></\1>', "", stripped)
    assert stripped == art                                                   # only added to, never changed


def test_hatching_adds_no_more_than_sixty_kilobytes_to_a_background():
    for name in ("office", "street", "cafe", "bedroom", "market", "foundry", "datacentre"):
        art = BACKGROUNDS[name]()
        assert len(hatch_fills(art, 1)) - len(art) < 60_000, name


# ---------------- the pass, and a strip under a style with a line ----------------
def test_scenery_takes_ligne_claire_and_hatched_and_no_other_line():
    art = BACKGROUNDS["office"]()
    assert scenery(art, None) == scenery(art, "clean") == scenery(art, "wobbly") == art
    assert scenery(art, "ligne-claire") == clear(art, INK) != art
    assert scenery(art, "hatched", 1.5, "right") == hatch_fills(art, 1.5, "right") != art


STRIP = """
page: {width: 400, tiers: [{h: 300, panels: [{w: 1}]}]}
panels:
  - camera: [310, 230, 1]
    background: street
    under: [{type: desk, x1: 100, x2: 300}]
    figures: [{x: 400, y: 330}]
"""


def drawn(monkeypatch, lines, edit=lambda s: None):
    monkeypatch.setattr(spec_module, "STYLE_LINES", frozendict(lines))
    strip = yaml.safe_load(STRIP)
    edit(strip)
    return to_svg(strip)


def test_no_style_has_a_line_so_scenery_is_drawn_as_it_was(monkeypatch):
    plain = to_svg(yaml.safe_load(STRIP))
    assert "hs" not in "".join(re.findall(r'clip-path="url\(#(\w+)\)"', plain)) and "url(#hh" not in plain
    assert drawn(monkeypatch, {"grey": "hatched"}) == plain                   # another style's line


def test_a_hatched_styles_scenery_is_hatched_with_its_patterns_in_the_pages_defs(monkeypatch):
    svg = drawn(monkeypatch, {"colour": "hatched"})
    assert len(re.findall(STROKES, svg)) > 5                                 # house fronts, the desk
    used = set(re.findall(r'fill="url\(#(hh\d-\d+-\w+)\)"', svg))
    assert used and used == set(re.findall(r'<pattern id="(hh\d-\d+-\w+)"', svg))
    assert svg.index("<pattern id=\"hh") < svg.index('fill="url(#hh')
    minidom.parseString(svg)


def test_a_hatched_styles_scenery_keeps_its_line_width_on_the_page_at_any_zoom(monkeypatch):
    for zoom in (.6, 1, 2):
        def cam(s, zoom=zoom): s["panels"][0]["camera"] = [310, 230, zoom]
        svg = drawn(monkeypatch, {"colour": "hatched"}, cam)
        assert {round(float(w)*zoom, 2) for _, _, _, w in re.findall(STROKES, svg)} == {HATCH_W}


def test_a_panels_light_then_the_pages_sets_the_side_scenery_is_hatched_on(monkeypatch):
    def only_desk(s): s["panels"][0].pop("background"); s["panels"][0].pop("figures")
    def side(edit):
        def both(s): only_desk(s); edit(s)
        (found,) = re.findall(STROKES, drawn(monkeypatch, {"colour": "hatched"}, both))
        xs = [x for seg in segments(found[1]) for x, _ in seg]
        return "right" if min(xs) > 150 else "left" if max(xs) < 250 else "both"
    assert side(lambda s: None) == "right"                                   # lit from the left unless told
    assert side(lambda s: s["page"].update(light="right")) == "left"
    assert side(lambda s: (s["page"].update(light="right"), s["panels"][0].update(light="left"))) == "right"


def test_a_ligne_claire_styles_scenery_has_its_ink_outlines_at_one_width(monkeypatch):
    def no_figure(s): s["panels"][0].pop("figures")
    widths = lambda svg: {float(w) for w in re.findall(rf'stroke="{INK}" stroke-width="([\d.]+)"', svg)}
    plain, claire = to_svg(no_figure_strip()), drawn(monkeypatch, {"colour": "ligne-claire"}, no_figure)
    assert len(widths(plain) - {3.0}) > 2 and {w for w in widths(claire) if w <= 3} <= {CLAIRE, 3.0}


def no_figure_strip():
    strip = yaml.safe_load(STRIP)
    strip["panels"][0].pop("figures")
    return strip


def test_the_figure_on_a_sheet_of_paper_takes_the_styles_line_unless_it_has_its_own(monkeypatch):
    def sheet(figure):
        def edit(s): s["panels"][0].update(background="none", under=[{"type": "page", "x": 300, "y": 200, "w": 120, "h": 160,
                                                                           "figure": figure}], figures=[])
        return edit
    figure_strokes = r'<path d="(?:M-?\d+ -?\d+ L-?\d+ -?\d+ ?)+" fill="none" stroke="[^"]+" stroke-width="[\d.]+"'
    plain = drawn(monkeypatch, {}, sheet({"yaw": 30}))
    assert not re.search(figure_strokes, plain)
    hatched = drawn(monkeypatch, {"colour": "hatched"}, sheet({"yaw": 30}))
    assert len(re.findall(figure_strokes, hatched)) >= 5 and "url(#hh" not in hatched   # its own hatching, and no more over it
    assert not re.search(figure_strokes, drawn(monkeypatch, {"colour": "hatched"}, sheet({"yaw": 30, "line": "clean"})))
    assert drawn(monkeypatch, {"grey": "hatched"}, sheet({"yaw": 30})) == plain


# ---------------- after the review ----------------
def test_a_shape_with_holes_is_clipped_by_its_clip_rule():
    ring = ('<path d="M0 0 H100 V100 H0Z M30 30 H70 V70 H30Z" fill="' + GREY + '" fill-rule="evenodd"></path>')
    svg = hatch_fills(ring)
    clip = re.search(r'<clipPath id="hs\w+">(.*?)</clipPath>', svg)[1]
    assert 'clip-rule="evenodd"' in clip and "fill-rule" not in clip and svg.startswith(ring)


def test_hatching_is_drawn_in_the_ink_it_is_given_at_the_width_it_is_given():
    (found,) = re.findall(STROKES, hatch_fills(rect(GREY), ink="#26324A", w=.45))
    assert found[2:] == ("#26324A", "0.45")
    (plain,) = re.findall(STROKES, hatch_fills(rect(GREY)))
    assert plain[2:] == (INK, str(HATCH_W)) and hatch_fills(rect("#26324A"), ink="#26324a") == rect("#26324A")


def test_strokes_need_a_gap_that_is_a_positive_number():
    box = (0, 0, 80, 80)
    assert len(hatch_d(box, (1, 0), 0, random.Random(1), gap=10)) < len(hatch_d(box, (1, 0), 0, random.Random(1), gap=4))
    for bad in (0, -3, float("nan"), float("inf")):
        assert hatch_d(box, (1, 0), 0, random.Random(1), gap=bad) == ""


def desk_only(s):
    s["panels"][0].pop("background"); s["panels"][0].pop("figures")


def test_an_item_with_a_style_of_its_own_takes_that_styles_line(monkeypatch):
    def own(style):
        def edit(s): desk_only(s); s["panels"][0]["under"][0]["style"] = style
        return edit
    assert re.findall(STROKES, drawn(monkeypatch, {"grey": "hatched"}, own("grey")))      # its own style's line
    assert not re.findall(STROKES, drawn(monkeypatch, {"colour": "hatched"}, own("grey")))   # not the panel's
    def layer(s): desk_only(s); s["panels"][0]["layers"] = {"back": {"z": 5, "style": "grey", "items": s["panels"][0].pop("under")}}
    assert re.findall(STROKES, drawn(monkeypatch, {"grey": "hatched"}, layer))            # nor the page's: its layer's
    assert not re.findall(STROKES, drawn(monkeypatch, {"colour": "hatched"}, layer))


def test_a_strips_scenery_is_spaced_for_its_panels_camera(monkeypatch):
    def at(zoom):
        def edit(s): desk_only(s); s["panels"][0]["camera"] = [200, 370, zoom]
        (found,) = re.findall(STROKES, drawn(monkeypatch, {"colour": "hatched"}, edit))
        return len(segments(found[1]))
    assert at(.6) < at(1) < at(1.5)


def test_a_styles_palette_inks_the_hatching_and_ink_fills_are_left(monkeypatch):
    ink = PALETTES["ukiyo-e"](INK, "stroke")
    assert ink != INK
    for zoom in (1, 2):
        def edit(s, zoom=zoom): desk_only(s); s["page"]["style"] = "ukiyo-e"; s["panels"][0]["camera"] = [200, 370, zoom]
        found = re.findall(STROKES, drawn(monkeypatch, {"ukiyo-e": "hatched"}, edit))
        assert found and {(c, round(float(w)*zoom, 2)) for _, _, c, w in found} == {(ink, HATCH_W)}
    def noir(s): s["page"]["style"] = "noir"; s["panels"][0].pop("figures")
    svg = drawn(monkeypatch, {"noir": "hatched"}, noir)
    clips = re.findall(r'<clipPath id="hs\w+"><\w+ [^>]*fill="(#\w+)"', svg)
    assert clips and PALETTES["noir"](INK, "stroke").upper() not in {c.upper() for c in clips}


@pytest.mark.parametrize("line", ["hatched", "ligne-claire"])
def test_a_quoted_artwork_and_a_sheet_of_paper_are_drawn_as_they_were(monkeypatch, line):
    def only(prop):
        def edit(s): s["panels"][0].update(under=[prop], figures=[]); s["panels"][0].pop("background")
        return edit
    for prop in ({"type": "painting"}, {"type": "framed"}, {"type": "page", "figure": {"yaw": 30, "line": "wobbly"}}):
        assert drawn(monkeypatch, {"colour": line}, only(prop)) == drawn(monkeypatch, {}, only(prop)), prop["type"]
    def wave(s): s["panels"][0].update(background="greatwave", under=[], figures=[])
    assert drawn(monkeypatch, {"colour": line}, wave) == drawn(monkeypatch, {}, wave)


def test_the_figure_on_a_sheet_is_lit_as_its_panel_is(monkeypatch):
    def sheet(light):
        def edit(s):
            s["panels"][0].update(under=[{"type": "page", "x": 300, "y": 200, "w": 120, "h": 160, "figure": {"yaw": 30}}], figures=[])
            s["panels"][0].pop("background")
            if light: s["panels"][0]["light"] = light
        return edit
    faces = drawn(monkeypatch, {"colour": "hatched"}, sheet(None))            # lit from the side it faces, the right
    assert drawn(monkeypatch, {"colour": "hatched"}, sheet("right")).replace(' light="right"', "") == faces
    assert drawn(monkeypatch, {"colour": "hatched"}, sheet("left")) != faces


def test_ligne_claire_evens_scenerys_outlines_in_the_ink_its_style_draws_them():
    ink = PALETTES["ukiyo-e"](INK, "stroke")
    art = spec_module._styled(BACKGROUNDS["street"](), "ukiyo-e")
    thin = lambda svg: {float(w) for w in re.findall(rf'stroke="{ink}" stroke-width="([\d.]+)"', svg) if float(w) <= 3}
    assert len(thin(art)) > 2 and thin(scenery(art, "ligne-claire", 1, None, ink)) == {CLAIRE}
    assert thin(scenery(art, "ligne-claire")) == thin(art)                   # the page's ink isn't this style's


def test_a_prop_that_isnt_a_mapping_is_refused_as_it_was_under_a_line(monkeypatch):
    def bare(s): s["panels"][0]["under"] = ["page"]
    with pytest.raises(ValueError) as plain:
        drawn(monkeypatch, {}, bare)
    with pytest.raises(ValueError) as lined:
        drawn(monkeypatch, {"colour": "hatched"}, bare)
    assert str(lined.value) == str(plain.value)
