"""A figure's line, and the line a strip style gives its figures."""
import pytest
import yaml

from comicspec import figure, to_svg
from comicspec import spec as spec_module
from comicspec.cephalopod import cephalopod
from comicspec.figure import LINES
from comicspec.schema import build


@pytest.mark.parametrize("bad", ["sketchy", "Wobbly", "", float("nan"), float("inf"), True, False, 1, ["wobbly"]])
def test_a_line_a_figure_cannot_draw_is_refused(bad):
    for draw in (figure, cephalopod):
        with pytest.raises(ValueError, match=r"line: no .*; use one of clean, wobbly"):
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
    assert not spec_module.STYLE_LINES                         # none yet: Stage 3 of the plan adds the first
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
    assert "clipPath" not in figure(shadow=True)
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
