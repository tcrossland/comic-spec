"""A figure's line, and the line a strip style gives its figures."""
import pytest
import yaml

from comicspec import figure, to_svg
from comicspec import spec as spec_module
from comicspec.cephalopod import cephalopod
from comicspec.figure import FRINGE, LINES
from comicspec.schema import build


@pytest.mark.parametrize("bad", ["sketchy", "Wobbly", "", float("nan"), float("inf"), True, False, 1, ["wobbly"]])
def test_a_line_a_figure_cannot_draw_is_refused(bad):
    for draw in (figure, cephalopod):
        with pytest.raises(ValueError, match=r"line: no .*; use one of clean, wobbly, ligne-claire, hatched"):
            draw(line=bad)


def test_a_null_line_is_the_default():
    assert figure(line=None) == figure() == figure(line="clean")
    assert cephalopod(line=None) == cephalopod()


def test_the_schema_names_the_lines_a_figure_checks():
    assert '"line": {"enum": ' + __import__("json").dumps([*LINES, None]) in __import__("json").dumps(build()[0])


STRIP = """
page: {width: 400, tiers: [{h: 300, panels: [{w: 1}]}]}
cast:
  ana: {x: 150, y: 330}
  bea: {x: 300, y: 330, line: clean}
  mark: {kind: ai, x: 450, y: 300}
  pip: {kind: cephalopod, x: 520, y: 330}
panels:
  - camera: [310, 230, 1]
    figures: [{who: ana}, {who: bea}, {who: mark}]
"""


def drawn(monkeypatch, lines, **page):
    monkeypatch.setattr(spec_module, "STYLE_LINES", frozendict(lines))
    strip = yaml.safe_load(STRIP)
    strip["page"].update(page)
    return to_svg(strip)


def test_a_style_gives_its_figures_a_line_unless_they_say(monkeypatch):
    plain = drawn(monkeypatch, {})
    assert plain.count('filter="url(#wobble)"') == 0
    assert drawn(monkeypatch, {"grey": "wobbly"}) == plain                     # another style's line
    grey = drawn(monkeypatch, {}, style="grey")
    styled = drawn(monkeypatch, {"grey": "wobbly"}, style="grey")
    assert styled != grey and styled.count('filter="url(#wobble)"') == 1       # ana takes it; bea's cast entry said clean
    # the AI takes none: its drawer refuses a `line`, so a style's reaching it would raise here


def test_a_figures_own_line_wins_and_a_cephalopod_takes_the_styles(monkeypatch):
    def wobbles(*figures):
        monkeypatch.setattr(spec_module, "STYLE_LINES", frozendict(grey="wobbly"))
        strip = yaml.safe_load(STRIP)
        strip["page"]["style"] = "grey"
        strip["panels"][0]["figures"] = list(figures)
        return to_svg(strip).count('filter="url(#wobble)"')
    assert wobbles({"who": "ana"}) == 1 and wobbles({"who": "ana", "line": "clean"}) == 0
    assert wobbles({"who": "bea"}) == 0 and wobbles({"who": "bea", "line": "wobbly"}) == 1
    assert wobbles({"who": "ana", "line": None}) == 0          # null on a panel is the default, clean: over the style's
    assert wobbles({"who": "pip"}) == 1 and wobbles({"who": "pip", "line": "clean"}) == 0


def test_a_styles_line_is_one_a_figure_draws():
    assert not spec_module.STYLE_LINES                         # none yet: no style built so far has a line of its own
    for table in (spec_module.STYLE_LINES, {"grey": "wobbly"}):
        assert all(k in spec_module.STYLES and v in LINES for k, v in table.items())


# ---------------- solid shadow and its light ----------------
import json  # noqa: E402
import re  # noqa: E402

from comicspec.figure import INK, LIT, stroked, unlit  # noqa: E402
from comicspec.geometry import above, halved  # noqa: E402
from comicspec.spec import _pose  # noqa: E402

BLACK = f'fill="{INK}" stroke="none"'   # the flat ink a solid shadow lays


def test_halved_keeps_the_side_of_a_polygon_it_is_pointed_at():
    square = [(0, 0), (10, 0), (10, 10), (0, 10)]
    assert sorted(halved(square, (4, 0), (1, 0))) == [(4, 0), (4, 10), (10, 0), (10, 10)]
    assert sorted(halved(square, (4, 0), (-1, 0))) == [(0, 0), (0, 10), (4, 0), (4, 10)]
    assert halved(square, (5, 3), (0, -1)) == above(square, 3)
    assert halved(square, (20, 0), (1, 0)) == []


@pytest.mark.parametrize("bad", ["Solid", "heavy", "", float("nan"), float("inf"), 1, 0, ["solid"]])
def test_a_shadow_a_figure_cannot_draw_is_refused(bad):
    for draw in (figure, cephalopod):
        with pytest.raises(ValueError, match="shadow must be true, false or solid"):
            draw(shadow=bad)


@pytest.mark.parametrize("bad", ["above", "Left", "", float("nan"), float("inf"), True, 1, ["left"]])
def test_a_light_a_figure_cannot_stand_in_is_refused(bad):
    for draw in (figure, cephalopod):
        with pytest.raises(ValueError, match=r"light: no .*; use one of left, right"):
            draw(shadow="solid", light=bad)


def test_a_null_shadow_or_light_is_the_default():
    assert figure(shadow=None) == figure() and figure(shadow="solid", light=None) == figure(shadow="solid")
    assert cephalopod(shadow=None) == cephalopod()


def test_a_light_alone_draws_nothing_and_true_keeps_the_face_shadow():
    assert figure(light="left") == figure() and cephalopod(light="right") == cephalopod()
    assert 'opacity="0.38"' in figure(shadow=True) and 'opacity="0.38"' in cephalopod(shadow=True)
    assert '<clipPath id="sh' not in figure(shadow=True)
    assert figure(shadow=True, light="left") == figure(shadow=True)


@pytest.mark.parametrize("draw", [figure, cephalopod])
def test_a_solid_shadow_lays_flat_ink_on_the_side_away_from_the_light(draw):
    left, right = draw(shadow="solid", light="left"), draw(shadow="solid", light="right")
    assert BLACK in left and BLACK in right and left != right
    assert 'opacity="0.38"' not in left          # not the face shadow as well


@pytest.mark.parametrize("draw", [figure, cephalopod])
def test_with_no_light_the_side_a_head_faces_is_lit(draw):
    for yaw, side in ((40, "right"), (-40, "left"), (150, "right"), (0, "left")):
        assert draw(yaw=yaw, shadow="solid") == draw(yaw=yaw, shadow="solid", light=side)
    assert figure(yaw=40, hyaw=-30, shadow="solid") == figure(yaw=40, hyaw=-30, shadow="solid", light="left")
    assert unlit({"shadow": "solid", "yaw": 40, "hyaw": None}) == (-1, 0) and unlit({"shadow": True, "yaw": 40}) is None


def _strokes(svg):
    return [(m[1], float(m[2])) for m in re.finditer(r'stroke="([^"]+)" stroke-width="([\d.]+)"', svg)]


def test_a_shaded_line_keeps_its_colour_on_the_lit_edge():
    upright, flat = [(0, 0), (0, 40)], [(0, 0), (40, 0)]
    plain = stroked(upright, 10, 13.6, "#C8553D", INK)
    assert _strokes(plain) == [(INK, 13.6), ("#C8553D", 10)]
    lit_from_left = stroked(upright, 10, 13.6, "#C8553D", INK, (1, 0))
    assert _strokes(lit_from_left) == [(INK, 13.6), (INK, 10), ("#C8553D", 10*LIT)]
    assert 'd="M-2.5 0.0 L-2.5 40.0"' in lit_from_left                         # the band moved towards the light
    assert 'd="M2.5 0.0 L2.5 40.0"' in stroked(upright, 10, 13.6, "#C8553D", INK, (-1, 0))
    assert _strokes(stroked(flat, 10, 13.6, "#C8553D", INK, (1, 0)))[-1] == ("#C8553D", 10)   # light along it: all lit


@pytest.mark.parametrize("extra", [{"skirt": True}, {"legs": "sit"}, {"legs": "sit", "skirt": True}, {"legs": "cross-legged"},
                                   {"hairstyle": "long", "yaw": 150}, {"pitch": 20}, {"degrade": .3}, {"line": "wobbly"}])
def test_a_solid_shadow_draws_on_every_kind_of_figure(extra):
    shaded, plain = _pose({}, {"shadow": "solid", **extra}), _pose({}, extra)
    assert BLACK in figure(**shaded) and figure(**shaded) != figure(**plain)


LIT_STRIP = """
page: {width: 400, tiers: [{h: 300, panels: [{w: 1}]}]}
cast:
  ana: {x: 150, y: 330, yaw: 40, shadow: solid}
  mark: {kind: ai, x: 450, y: 300}
  pip: {kind: cephalopod, x: 520, y: 330, shadow: solid}
panels:
  - camera: [310, 230, 1]
    figures: [{who: ana}, {who: mark}, {who: pip}]
"""


def lit(page=None, panel=None, **ana):
    strip = yaml.safe_load(LIT_STRIP)
    strip["page"].update(page or {})
    strip["panels"][0].update(panel or {})
    strip["panels"][0]["figures"][0].update(ana)
    return to_svg(strip)


def test_a_panels_light_then_the_pages_reaches_its_figures():
    facing = lit()
    assert lit(panel={"light": "left"}) != facing and lit(page={"light": "left"}) == lit(panel={"light": "left"})
    assert lit(page={"light": "left"}, panel={"light": "right"}) == lit(panel={"light": "right"})
    both_right = lit(panel={"light": "right"})
    assert lit(panel={"light": "left"}, light="right") != lit(panel={"light": "left"})      # ana's own light wins
    assert lit(panel={"light": None}, page={"light": "right"}) == both_right                # null is left out
    assert both_right != facing                                                             # pip faced left


@pytest.mark.parametrize("where", ["page", "panel"])
@pytest.mark.parametrize("bad", ["above", "", float("nan"), float("inf"), True, 3])
def test_a_panels_or_pages_light_is_checked(where, bad):
    with pytest.raises(ValueError, match=rf"{where}.*light: no .*; use one of left, right"):
        lit(**{where: {"light": bad}})


def test_the_schema_names_the_shadows_and_lights():
    spec = json.dumps(build()[0])
    assert spec.count('"light": {"anyOf": [{"enum": ["left", "right"]}') >= 3     # a figure's, a panel's, the page's
    assert '"shadow": {"anyOf": [{"type": ["boolean", "null"]}, {"enum": ["solid"]}]}' in spec


def test_an_insets_figures_take_their_panels_light():
    def inset(panel=None, page=None):
        strip = yaml.safe_load(LIT_STRIP)
        strip["page"].update(page or {})
        strip["panels"][0] = {"camera": [310, 230, 1], **(panel or {}),
                              "inset": {"at": "top-right", "w": .4, "h": .5, "camera": [150, 250, 1.5], "figures": [{"who": "ana"}]}}
        return to_svg(strip)
    assert inset({"light": "left"}) != inset() and inset({"light": "right"}) == inset()   # ana faces right
    assert inset({"light": "left"}, {"light": "right"}) == inset({"light": "left"})      # the panel's over the page's
    assert inset(page={"light": "left"}) == inset({"light": "left"})


def test_a_solid_shadow_does_not_fade_as_a_figure_degrades():
    inks = lambda **kw: re.findall(rf'<path d="[^"]*" {BLACK}[^>]*>', figure(shadow="solid", **kw))
    assert len(inks(degrade=.6)) == len(inks()) == 3 and not any("opacity" in i for i in inks(degrade=.6))   # head, neck, torso


# ---------------- ligne claire ----------------
from comicspec.figure import CLAIRE, clear  # noqa: E402
from comicspec.geometry import INK, PAIR, shade  # noqa: E402

CLAIRE_POSES = [{}, {"yaw": 55}, {"yaw": -90}, {"yaw": 180}, {"skirt": True, "yaw": 30}, {"hairstyle": "spiky", "glasses": True},
                {"hairstyle": "wavy", "beard": "short"}, {"pose": "wave", "eyes": "happy", "mouth": "open"},
                {"legs": "sit", "hold": ["mug", "A"]}, {"shadow": "solid", "yaw": 30}, {"pitch": 20, "sweat": True},
                {"fringe": True}, {"fringe": True, "glasses": True, "yaw": 40, "brows": "angry"},
                {"fringe": True, "hair": INK, "hairstyle": "long"}]   # hair in the line's own colour


def widths(svg, colour=INK):
    """The widths of the strokes drawn in `colour`, element by element."""
    return [float(w) for tag in re.findall(r"<[a-z]+ [^>]*>", svg) if f' stroke="{colour}"' in tag
            for w in re.findall(r' stroke-width="([\d.]+)"', tag)]


@pytest.mark.parametrize("pose", CLAIRE_POSES)
def test_ligne_claire_draws_every_thin_ink_line_one_width(pose):
    clean, claire = figure(**pose), figure(line="ligne-claire", **pose)
    assert len({w for w in widths(clean) if 0 < w <= 3}) > 2                 # clean draws several
    assert {w for w in widths(claire) if 0 < w <= 3} == {CLAIRE}


@pytest.mark.parametrize("pose", CLAIRE_POSES)
def test_ligne_claire_shows_the_same_outline_round_every_fill(pose):
    pairs = [m for m in re.findall(PAIR, figure(line="ligne-claire", **pose)) if float(m[4]) != CLAIRE]   # not a brow on its band
    assert pairs and all(float(out) == pytest.approx(float(fill) + 2*CLAIRE) for _, _, out, _, fill in pairs)


def test_ligne_claire_follows_the_figures_own_line_colour():
    claire = figure(line="ligne-claire", lc="#336699")
    assert {w for w in widths(claire, "#336699") if 0 < w <= 3} == {CLAIRE} and len(widths(claire, "#336699")) > 15
    squid = widths(cephalopod(species="squid", line="ligne-claire", lc="#336699"), "#336699")
    assert squid and {w for w in squid if 0 < w <= 3} == {CLAIRE}
    from comicspec.figure import degraded_lc
    worn = widths(figure(line="ligne-claire", degrade=.5), degraded_lc(INK, .5))   # evened, then flattened together
    assert len(worn) > 10 and len({w for w in worn if 0 < w <= 3}) == 1
    assert len({w for w in widths(figure(degrade=.5), degraded_lc(INK, .5)) if 0 < w <= 3}) > 2


def test_ligne_claire_thins_a_brow_over_a_fringe_and_keeps_its_band():
    brow = r'<path d="([^"]+)"[^>]*stroke="#[0-9A-Fa-f]+" stroke-width="([\d.]+)"[^>]*></path><path d="\1"[^>]*stroke="' + INK + r'" stroke-width="([\d.]+)"'
    clean, claire = re.findall(brow, figure(fringe=True)), re.findall(brow, figure(fringe=True, line="ligne-claire"))
    assert clean and len(clean) == len(claire)
    for (_, band, line), (_, band2, line2) in zip(clean, claire):
        assert float(line2) == CLAIRE and float(band2) - float(line2) == pytest.approx(float(band) - float(line))


def test_a_ligne_claire_cephalopod_keeps_its_far_arms_the_mantles_colour():
    col = "#D96A4E"
    assert shade(col) in cephalopod(skin=col, yaw=30) and shade(col) not in cephalopod(skin=col, yaw=30, line="ligne-claire")


def test_ligne_claire_leaves_other_colours_and_thick_lines_alone():
    svg = ('<path d="M0 0" stroke="#1E1A16" stroke-width="2.8"></path><path d="M1 1" stroke="#ffffff" stroke-width="0.8"></path>'
           '<path d="M2 2" stroke="#1E1A16" stroke-width="6"></path><ellipse cx="0" stroke="#1E1A16" stroke-width="1.6"></ellipse>'
           '<path d="M3 3" fill="#1E1A16" stroke="none" stroke-width="0"></path>')
    out = clear(svg, "#1E1A16")
    assert widths(out, "#1E1A16") == [CLAIRE, 6, CLAIRE] and widths(out, "#ffffff") == [.8] and 'stroke-width="0"' in out
    assert clear(svg, "#000000") == svg                                      # another figure's line colour


def test_ligne_claire_is_flat_no_blush_blush_lines_or_darker_far_arm():
    for line, there in (("clean", True), ("ligne-claire", False)):
        face_on = figure(line=line, marks=["blush-lines", "gloom"])
        assert ("#E88A7A" in face_on) is there and ("#D0574A" in face_on) is there
        assert "#2E2A4A" in face_on                                          # the other marks stay
        assert (shade("#C0453A") in figure(line=line, yaw=180, top="#C0453A")) is there


def test_ligne_claire_inks_the_fringe_as_one_shape_inside_the_head():
    fringe = lambda **kw: re.findall(r'<g clip-path="url\(#fr\w+\)"><path d="([^"]+)"[^>]*stroke="([^"]+)" stroke-width="([\d.]+)"', figure(**kw))
    (d, stroke, w), = fringe(line="ligne-claire")
    assert stroke == INK and float(w) == pytest.approx(1 + 2*CLAIRE) and d.count("Z") >= 5   # the cap and its bangs
    (d2, stroke, w), = fringe()                                              # the clean line closes it too, in a wider line
    assert d2 == d and stroke == INK and float(w) == pytest.approx(1 + 2*FRINGE)
    assert not fringe(line="ligne-claire", yaw=180) and not fringe(yaw=180)   # the back of the head has none


def test_ligne_claire_keeps_clean_and_wobbly_as_they_were_and_reaches_a_cephalopod():
    assert figure(line="clean") == figure() == figure(line=None)
    plain, claire = cephalopod(), cephalopod(line="ligne-claire")
    assert plain != claire and {w for w in widths(claire) if 0 < w <= 3} == {CLAIRE}


def test_a_strip_draws_a_ligne_claire_figure_at_any_zoom():
    strip = yaml.safe_load(STRIP)
    strip["panels"][0]["figures"] = [{"who": "ana", "line": "ligne-claire"}]
    for zoom in (.6, 1, 1.8):
        strip["panels"][0]["camera"] = [310, 250, zoom]
        assert "<svg" in to_svg(strip)


@pytest.mark.parametrize("style", ["noir", "manga-bw", "ukiyo-e"])
@pytest.mark.parametrize("line", ["clean", "ligne-claire"])
def test_a_style_keeps_hair_in_ink_whether_its_colour_is_given_or_the_default(style, line):
    from comicspec.figure import DEF
    def drawn(**ana):
        strip = yaml.safe_load(STRIP)
        strip["page"]["style"] = style
        strip["panels"][0]["figures"] = [{"who": "ana", "line": line, **ana}]
        return to_svg(strip)
    assert drawn() == drawn(hair=DEF["hair"])        # no keyline round a default fringe, as round a given one


# ---------------- hatched ----------------
import random  # noqa: E402

from comicspec.figure import HATCH_GAP, HATCH_RAG, HATCH_W, Hatch, hatch_d, hatched, inked  # noqa: E402

STROKES = r'<path d="((?:M-?\d+ -?\d+ L-?\d+ -?\d+ ?)+)" fill="none" stroke="([^"]+)" stroke-width="([\d.]+)"'
FLAT = r'<path d="[^"]*" ' + BLACK                                           # a shadow's flat ink


def segments(d):
    """A hatching path's strokes as ((x0, y0), (x1, y1))."""
    return [((float(a), float(b)), (float(c), float(e))) for a, b, c, e in re.findall(r"M(-?\d+) (-?\d+) L(-?\d+) (-?\d+)", d)]


@pytest.mark.parametrize("dark, at_x", [((1, 0), 0), ((-1, 0), 0), ((1, 0), 12), ((-1, 0), -20)])
@pytest.mark.parametrize("cross", [False, True])
def test_hatching_lies_at_45_degrees_in_its_box_on_the_side_away_from_the_light(dark, at_x, cross):
    box = (-40, -70, 40, 10)
    segs = segments(hatch_d(box, dark, at_x, random.Random(1), cross))
    assert len(segs) > 10
    for (x0, y0), (x1, y1) in segs:
        assert x1 > x0 and abs(abs(y1 - y0) - (x1 - x0)) <= 1 and (y1 > y0) is cross   # whole units, so within one
        assert box[0] - 1 <= x0 and x1 <= box[2] + 1 and box[1] - 1 <= min(y0, y1) and max(y0, y1) <= box[3] + 1
        assert (x0 >= at_x - HATCH_RAG - 1) if dark[0] > 0 else (x1 <= at_x + HATCH_RAG + 1)
    ends = {x0 if dark[0] > 0 else x1 for (x0, _), (x1, _) in segs}
    assert len(ends) > 5                                                     # ragged: each stroke its own length


def test_hatching_is_about_a_gap_apart_and_none_where_the_box_is_all_lit():
    box = (-40, -70, 40, 10)
    n = len(segments(hatch_d(box, (1, 0), -1e6, random.Random(3))))
    assert .8 < n/((80 + 80)/(HATCH_GAP*2**.5)) < 1.2                        # strokes cross the box's two sides
    assert hatch_d(box, (1, 0), 60, random.Random(3)) == "" and hatch_d(box, (-1, 0), -60, random.Random(3)) == ""
    assert hatched(box, (1, 0), 60, Hatch(INK, 1, False), "k") == ""


def test_a_parts_hatching_is_its_own_and_the_same_every_time():
    h, box = Hatch(INK, 7, False), (-40, -70, 40, 10)
    one = hatched(box, (1, 0), 0, h, "torso")
    assert one == hatched(box, (1, 0), 0, h, "torso")
    assert one != hatched(box, (1, 0), 0, h, "head") and one != hatched(box, (1, 0), 0, Hatch(INK, 8, False), "torso")
    assert figure(line="hatched", seed=3) == figure(line="hatched", seed=3) != figure(line="hatched", seed=4)


def test_hatching_crosses_only_the_deep_part_and_solid_shadow_inks_it():
    box = (-40, -70, 40, 10)
    slopes = lambda m: {y1 > y0 for (_, y0), (_, y1) in segments(m)}
    assert slopes(hatched(box, (1, 0), 0, Hatch(INK, 1, False), "k")) == {False, True}
    assert slopes(hatched(box, (1, 0), 0, Hatch(INK, 1, True), "k")) == {False}          # ink takes the deep part
    crossing = [s for s in segments(hatched(box, (1, 0), 0, Hatch(INK, 1, False), "k")) if s[1][1] > s[0][1]]
    assert min(x0 for (x0, _), _ in crossing) >= 20 - HATCH_RAG - 1         # a quarter of the box past the line
    d = "M-30 -60 L30 -60 L30 0 L-30 0Z"
    plain, both = inked(d, (1, 0), (0, -30), box, Hatch(INK, 1, False)), inked(d, (1, 0), (0, -30), box, Hatch(INK, 1, True))
    assert not re.search(FLAT, plain) and len(re.findall(FLAT, both)) == 1 and re.search(STROKES, both)
    assert inked(d, (1, 0), (0, -30)) == inked(d, (1, 0), (0, -30), box, None)            # no hatch: flat ink, as it was


@pytest.mark.parametrize("pose", [{}, {"yaw": 40}, {"yaw": -60, "skirt": True}, {"yaw": 180}, {"legs": "sit"},
                                  {"light": "left", "yaw": 40}, {"pitch": 20}, {"degrade": .3}, {"hairstyle": "long", "yaw": 150}])
def test_a_hatched_figure_is_shaded_in_strokes_with_no_flat_ink(pose):
    svg = figure(line="hatched", **pose)
    drawn = re.findall(STROKES, svg)
    assert len(drawn) >= 5 and sum(d.count("M") for d, _, _ in drawn) > 80   # head, neck, torso and limbs
    assert len(re.findall(FLAT, svg)) == len(re.findall(FLAT, figure(**pose)))             # no more flat ink than clean
    assert unlit({**pose, "line": "hatched", "yaw": pose.get("yaw", 0), "hyaw": None}) is not None
    assert "foreignObject" not in svg and "<script" not in svg


def test_a_hatched_figures_strokes_take_its_line_colour_and_one_width():
    assert {(c, float(w)) for _, c, w in re.findall(STROKES, figure(line="hatched"))} == {(INK, HATCH_W)}
    assert {c for _, c, _ in re.findall(STROKES, figure(line="hatched", lc="#336699"))} == {"#336699"}


def test_hatched_with_solid_shadow_keeps_the_ink_and_hatches_its_edge():
    solid, both = figure(shadow="solid", yaw=30), figure(shadow="solid", yaw=30, line="hatched")
    assert len(re.findall(FLAT, both)) == len(re.findall(FLAT, solid)) and re.search(STROKES, both)
    assert both.count("<mask") == 0 and figure(yaw=30, line="hatched").count("<mask") >= 4   # limbs: ink, or masked strokes


def test_a_hatched_limbs_mask_is_white_by_name_so_no_style_recolours_it():
    strip = yaml.safe_load(STRIP)
    strip["panels"][0]["figures"] = [{"who": "ana", "line": "hatched"}]
    for style in ("colour", "noir", "manga-bw", "ukiyo-e"):
        strip["page"]["style"] = style
        masks = re.findall(r"<mask [^>]*>(.*?)</mask>", to_svg(strip))
        assert len(masks) >= 4 and all('stroke="white"' in m and "#" not in m for m in masks)


def test_a_hatched_figures_strokes_keep_their_width_on_the_page_at_any_zoom():
    strip = yaml.safe_load(STRIP)
    strip["panels"][0]["figures"] = [{"who": "ana", "line": "hatched"}]
    for zoom in (.6, 1, 2):
        strip["panels"][0]["camera"] = [310, 230, zoom]
        assert {round(float(w)*zoom, 2) for _, _, w in re.findall(STROKES, to_svg(strip))} == {HATCH_W}


def test_a_cephalopod_hatches_its_mantle_and_a_strip_style_can_take_the_line(monkeypatch):
    plain, hatch = cephalopod(yaw=25), cephalopod(yaw=25, line="hatched")
    assert not re.search(STROKES, plain) and re.search(STROKES, hatch) and not re.search(FLAT, hatch)
    assert len(re.findall(FLAT, cephalopod(yaw=25, line="hatched", shadow="solid"))) == 1
    assert re.search(STROKES, drawn(monkeypatch, {"grey": "hatched"}, style="grey"))


def test_hatching_adds_no_more_than_nine_kilobytes_to_a_figure():
    for pose in ({}, {"yaw": 40, "skirt": True}, {"legs": "sit"}):
        assert len(figure(line="hatched", **pose)) - len(figure(**pose)) < 9000


HEAD_HATCH = r'<g clip-path="url\(#sh\w+\)"><path d="((?:M-?\d+ -?\d+ L-?\d+ -?\d+ ?)+)"'
HEAD_INK = r'<g clip-path="url\(#sh\w+\)">(?:<path d="[M\dL -]+"[^>]*></path>)?<path d="M(-?[\d.]+) [^"]*" ' + BLACK
PART_HATCH = r'<g clip-path="url\(#sd\w+\)"><path d="(?:M-?\d+ -?\d+ L-?\d+ -?\d+ ?)+"'


@pytest.mark.parametrize("pose", [{}, {"yaw": 40}, {"yaw": -60}, {"yaw": 180}, {"pitch": 20}])
def test_a_hatched_head_is_hatched_inside_its_own_clip(pose):
    found = re.findall(HEAD_HATCH, figure(line="hatched", **pose))
    assert len(found) == (2 if pose.get("yaw") == 180 else 1)   # from behind, the jaw's own and the hair's, drawn apart
    d, = set(found)
    assert d.count("M") > 15 and not re.search(HEAD_HATCH, figure(shadow="solid", **pose))


@pytest.mark.parametrize("pose, parts, masks", [
    ({}, 2, 4),                                                              # neck and torso; two arms, two legs
    ({"skirt": True}, 3, 4),                                                 # and the skirt; bare legs under it
    ({"legA": {"forward": 90, "knee": 90}, "legB": {"forward": 90, "knee": 90}}, 4, 4),   # and two round knees; two shins
    ({"legs": "sit"}, 2, 4),                                                 # legs posed in the body, hatched as limbs
    ({"legs": "sit", "skirt": True}, 3, 4),
    ({"legA": {"forward": 20, "knee": 30}, "legB": {"forward": 90, "knee": 90}}, 3, 4),   # a posed leg drawn as one limb
    ({"legA": {"forward": 20, "knee": 30}, "legB": {"forward": 0, "knee": 20}, "skirt": True}, 3, 6),   # thigh and shin apart
])
def test_every_part_of_a_hatched_figure_is_hatched_posed_legs_included(pose, parts, masks):
    svg = figure(line="hatched", yaw=20, **pose)
    assert len(re.findall(PART_HATCH, svg)) == parts and svg.count('<mask id="hm') == masks
    assert all(re.search(STROKES, g) for g in re.findall(r'<g mask="url\(#hm\w+\)">(.*?)</g>', svg))


def test_solid_shadow_under_hatching_starts_a_quarter_in_and_shows_the_eyes():
    from comicspec.figure import HATCH_DEEP, RH
    box, d = (-40, -70, 40, 10), "M-30 -60 L30 -60 L30 0 L-30 0Z"
    edge = lambda svg: min(float(x) for x in re.findall(r"[ML](-?[\d.]+) ", re.search(r'<path d="([^"]*)" ' + BLACK, svg)[1]))
    assert edge(inked(d, (1, 0), (0, -30))) == 0 and edge(inked(d, (1, 0), (0, -30), box, Hatch(INK, 1, True))) == HATCH_DEEP*80
    eyes = r'<clipPath id="sh\w+e"><path d="M(-?[\d.]+) [^"]*"></path></clipPath>'   # the eyes' clip; the head's has a circle too
    shift = lambda svg: re.search(eyes, svg)[1]
    for yaw, side in ((-30, 1), (30, -1)):                                   # lit from the side the head faces: dark to the right, then the left
        both, solid, alone = figure(shadow="solid", line="hatched", yaw=yaw), figure(shadow="solid", yaw=yaw), figure(line="hatched", yaw=yaw)
        (x,), (x0,) = re.findall(HEAD_INK, both), re.findall(HEAD_INK, solid)   # one ink each, the hatched one's over its strokes
        assert not re.findall(HEAD_INK, alone)
        assert (float(x) - float(x0))*side == pytest.approx(HATCH_DEEP*2*RH, abs=.1)   # further from the light, not nearer
        assert re.search(eyes, both) and re.search(eyes, solid) and not re.search(eyes, alone)
        assert (float(shift(both)) - float(shift(solid)))*side == pytest.approx(HATCH_DEEP*2*RH, abs=.1)   # the eyes' clip goes with it


def test_a_hatched_limbs_mask_covers_the_limb():
    pts, w = [(0, 0), (10, 40), (-25, 80)], 11
    svg = stroked(pts, w, w + 3.6, "#C0453A", INK, (1, 0), Hatch(INK, 1, False))
    m = re.search(r'<mask id="hm\w+" maskUnits="userSpaceOnUse" x="(-?[\d.]+)" y="(-?[\d.]+)" width="([\d.]+)" height="([\d.]+)">', svg)
    x, y, wd, ht = map(float, m.groups())
    assert x <= -25 - w/2 and y <= -w/2 and x + wd >= 10 + w/2 and y + ht >= 80 + w/2
    lines = segments(re.search(r'<g mask="url\(#hm\w+\)"><path d="([^"]+)"', svg)[1])
    assert min(min(a[1], b[1]) for a, b in lines) < 10 and max(max(a[1], b[1]) for a, b in lines) > 70   # both bones
    assert {b[1] > a[1] for a, b in lines} == {False}                        # one set: a limb isn't crossed


def test_hatching_gives_up_on_a_box_that_isnt_finite():
    for bad in (float("inf"), float("nan")):
        assert hatch_d((-40, -70, bad, 10), (1, 0), 0, random.Random(1)) == ""
