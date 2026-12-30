"""A lit `noir` room in low key: which panels go dark, what stays light, and where the bars of light fall."""
import re

import pytest

from comicspec import to_svg
from comicspec.geometry import INK
from comicspec.lowkey import NEAR, ROOMS, slats
from comicspec.palette import KEYLINES, LAMP, LIT, NOIR_PANE, NOIR_RED, luma, noir, noir_dark, recoloured
from comicspec.scenes import BACKGROUNDS

VIEW = (10, 5, 610, 455)   # what a 600 x 450 panel shows of the scene at zoom 1 round (310, 230)


def _page(*panels, **page):
    tiers = [{"h": 450, "panels": [{"w": 1}]} for _ in panels]
    return to_svg({"page": {"width": 600, "style": "noir", "tiers": tiers, **page}, "cast": {},
                   "panels": [{"camera": [310, 230, 1], **p} for p in panels]})


def _masks(svg):
    return re.findall(r'<mask id="(slats\w+)"[^>]*><path d="([^"]*)"', svg)


def _lit(svg):
    """Whether a room is drawn in low key."""
    return bool(_masks(svg))


def _points(d):
    return [(float(x), float(y)) for x, y in re.findall(r"(-?[\d.]+)[ ,](-?[\d.]+)", d)]


@pytest.mark.parametrize("room", ROOMS)
def test_a_lit_noir_room_goes_dark_but_where_the_light_falls(room):
    svg = _page({"background": room, "light": "left"})
    (mid, _), = _masks(svg)
    assert svg.count(f'mask="url(#{mid})"') == 1
    dark, lit = svg.split("<mask ", 1)
    wall = lambda s: re.search(r'<rect [^>]*fill="(#\w{6})"', s[s.index("<g transform"):] if "<g transform" in s else s)[1]
    assert luma(wall(dark)) < luma(re.search(r'<g mask=[^>]*><rect [^>]*fill="(#\w{6})"', lit)[1])


def test_a_room_with_no_light_or_another_style_or_no_wall_is_drawn_as_before():
    assert not _lit(_page({"background": "office"}))
    for style in ("colour", "grey", "manga-bw", "cyberpunk", "ukiyo-e"):
        assert not _lit(_page({"background": "office", "light": "left", "style": style}))
    for bg in sorted(set(BACKGROUNDS) - set(ROOMS)):
        assert not _lit(_page({"background": bg, "light": "left"})), bg
    assert not _lit(_page({"background": {"type": "office", "style": "grey"}, "light": "left"}))
    assert _lit(_page({"background": {"type": "office", "style": "noir"}, "light": "left", "style": "colour"}))


def test_low_key_false_draws_the_room_as_the_style_does():
    off = _page({"background": "office", "light": "left", "low_key": False})
    assert off == _page({"background": "office"})
    assert _page({"background": "office"}, light="left", low_key=False) == off


@pytest.mark.parametrize("page, panel, dark", [(False, True, True), (True, False, False), (False, None, False),
                                               (None, None, True), (None, False, False)])
def test_a_panels_low_key_wins_over_the_pages_and_null_is_the_key_left_out(page, panel, dark):
    assert _lit(_page({"background": "office", "low_key": panel}, light="left", low_key=page)) == dark


@pytest.mark.parametrize("bad", [0, 1, float("nan"), float("inf"), "false", "off", []])
def test_a_low_key_that_is_not_true_or_false_is_refused(bad):
    with pytest.raises(ValueError, match=r"^panel 1: low_key must be true or false, not "):
        _page({"background": "office", "low_key": bad})
    with pytest.raises(ValueError, match=r"^page: low_key must be true or false, not "):
        _page({"background": "office"}, low_key=bad)


def test_an_inset_takes_its_panels_low_key():
    inset = {"at": "top-right", "w": .4, "h": .4, "camera": [310, 230, .5], "background": "office"}
    panel = {"background": "plain", "light": "left", "inset": inset}
    assert _lit(_page(panel)) and not _lit(_page({**panel, "low_key": False}))


def test_the_light_comes_from_the_side_the_panel_is_lit_from():
    left, right = slats(VIEW, "left"), slats(VIEW, "right")
    mirrored = [[(VIEW[0] + VIEW[2] - x, y) for x, y in bar] for bar in left]
    assert [p for bar in right for p in bar] == [pytest.approx(p) for bar in mirrored for p in bar]
    assert left[0][0][0] == pytest.approx(VIEW[0] + NEAR*600, abs=5)
    assert all(bar[1][1] > bar[0][1] for bar in left)   # each falls away from the window


@pytest.mark.parametrize("light", ["left", "right"])
@pytest.mark.parametrize("view", [VIEW, (-930, -720, 1550, 1180), (300, 200, 320, 215), (0, 0, 200, 900)])
def test_the_bars_stay_inside_the_panel_at_any_zoom(view, light):
    for bar in slats(view, light):
        for x, y in bar:
            assert view[0] < x < view[2] and view[1] < y < view[3]


def test_a_layer_moved_by_parallax_keeps_the_light_in_its_panel():
    layer = {"far": {"z": 5, "parallax": .5, "anchor": [110, 230], "items": [{"type": "office"}]}}
    still = _page({"background": "office", "light": "left"})
    moved = _page({"layers": layer, "light": "left"})
    dx = float(re.search(r'translate\((-?[\d.]+) -?[\d.]+\)"><rect', moved)[1])
    assert dx == 100
    a, b = _points(_masks(still)[0][1]), _points(_masks(moved)[0][1])
    assert [(x + dx, y) for x, y in b] == [pytest.approx(p, abs=.02) for p in a]


def test_two_panels_alike_share_one_mask():
    p = {"background": "office", "light": "left"}
    assert len(_masks(_page(p))) == 1
    svg = _page({**p}, {**p})
    assert len(_masks(svg)) == len({m for m, _ in _masks(svg)}) == 1 and svg.count('mask="url(#slats') == 2
    assert len(_masks(_page(p, {**p, "light": "right"}))) == 2


def test_hatching_leaves_the_mask_alone():
    svg = _page({"background": "office", "light": "left", "line": "hatched"})
    mask = re.search(r"<mask .*?</mask>", svg)[0]
    assert re.fullmatch(r'<mask [^>]*><path d="[^"]*" fill="#FFFFFF"></path></mask>', mask)
    assert svg != _page({"background": "office", "light": "left"})


def test_the_dark_greys_are_a_tone_below_noirs():
    for v in range(0, 256, 5):
        c = f"#{v:02X}{v:02X}{v:02X}"
        assert luma(noir_dark(c, "fill")) <= luma(noir(c, "fill"))
    assert noir_dark("#E6E2D8", "fill") == noir("#A29C92", "fill")   # the office's wall


def test_glass_lamplight_and_the_one_red_keep_their_light_in_the_dark():
    assert noir_dark("#D6E7F0", "fill") == noir_dark("#CFE6F2", "fill") == NOIR_PANE == noir("#D6E7F0", "fill")
    assert noir_dark("#C9CEDF", "fill") != NOIR_PANE   # a pillow at night is no window
    assert noir_dark("#D6E7F0", "stroke") != NOIR_PANE
    assert noir_dark(LIT, "fill") == LIT and noir_dark(LAMP.lower(), "fill") == LAMP.lower()
    assert noir_dark("#E0453A", "fill") == NOIR_RED


def test_a_rooms_recolour_shows_in_the_dark_too():
    bg = {"type": "office", "recolour": {"#E6E2D8": "#E0453A"}}
    svg = _page({"background": bg, "light": "left"})
    dark, lit = svg.split("<mask ", 1)
    assert NOIR_RED in dark and NOIR_RED in lit


@pytest.mark.parametrize("zoom, box", [(1, "10.0 5.0 600.0 450.0"), (2, "160.0 117.5 300.0 225.0"),
                                       (.5, "-290.0 -220.0 1200.0 900.0")])
def test_the_light_is_placed_by_what_the_panel_shows_at_its_zoom(zoom, box):
    svg = _page({"background": "office", "light": "left", "camera": [310, 230, zoom]})
    mask = re.search(r'<mask [^>]*x="([^"]*)" y="([^"]*)" width="([^"]*)" height="([^"]*)"', svg)
    assert [float(v) for v in mask.groups()] == [float(v) for v in box.split()]


@pytest.mark.parametrize("line", ["hatched", "ligne-claire"])
def test_the_dark_room_is_drawn_in_the_panels_line_too(line):
    room = {"background": "office", "light": "left"}
    (plain, _), (lined, _) = (_page({**room, **k}).split("<mask ", 1) for k in ({}, {"line": line}))
    body = lambda s: s[s.index("</defs>"):]
    assert body(plain) != body(lined)


def test_an_ink_shape_keeps_one_outline_in_the_dark_and_in_the_light():
    dark, lit = _page({"background": {"type": "bedroom", "night": True}, "light": "left"}).split("<mask ", 1)
    window = rf'<rect x="-10" y="110" [^>]*fill="{INK}" stroke="{KEYLINES["noir"]}"'   # a night sky's black, in its frame
    assert re.search(window, dark) and re.search(window, lit)


def test_a_gradient_is_stepped_in_the_dark_as_noir_steps_it():
    sky = '<linearGradient id="g"><stop offset="0" stop-color="#FFFFFF"></stop><stop offset="1" stop-color="#000000"></stop></linearGradient>'
    offsets = lambda palette: re.findall(r'offset="([^"]+)"', recoloured(sky, palette))
    assert offsets(noir_dark) == offsets(noir) == ["0", "0.5", "0.5", "1"]
