"""A top-level `caption`: set beneath the page's panels, as a single-panel cartoon's is."""
import re
import xml.etree.ElementTree as ET

import pytest

from comicspec import to_html, to_svg
from comicspec.spec import BENEATH_GAP, fonts_css, render

BAD = [float("nan"), float("inf"), True, None, "22"]


def _spec(caption=None, mobile=None):
    spec = {"page": {"width": 800, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "panels": [{"camera": [310, 250, 1], "background": "beach"}]}
    if caption is not None:
        spec["caption"] = caption
    if mobile is not None:
        spec["mobile"] = {"tiers": [{"h": 250, "panels": [{"w": 1}]}], **mobile}
    return spec


def test_a_page_without_a_caption_is_as_tall_as_its_tiers():
    assert render(_spec())[2] == 300
    assert to_svg(_spec()) == to_svg({**_spec(), "caption": None})   # null is none


def test_a_caption_grows_the_page_and_sits_beneath_the_panels():
    inner, w, h = render(_spec("The catalogue lists *eight* works."))
    assert w == 800 and h == pytest.approx(300 + BENEATH_GAP + 22*1.35 + 22*.35)
    svg = to_svg(_spec("The catalogue lists *eight* works."))
    root = ET.fromstring(svg)
    assert root.get("viewBox") == f"0 0 800 {h:.0f}"
    g = next(e for e in root.iter("{http://www.w3.org/2000/svg}g") if e.get("transform") == f"translate(0 {300 + BENEATH_GAP}.0)")
    text = g.find(".//{http://www.w3.org/2000/svg}text")
    assert (text.get("x"), text.get("text-anchor"), text.get("font-size")) == ("400.0", "middle", "22")
    assert "".join(text.itertext()) == "The catalogue lists eight works."
    assert text[0].get("font-weight") == "700"                           # *eight*
    assert g[0].get("fill") == "#F4F1EC" and g[0].get("font-style") == "italic"
    assert not list(g.iter("{http://www.w3.org/2000/svg}rect"))          # no box


def test_a_newline_and_a_long_line_each_break_the_caption():
    one = render(_spec("Ocho obras."))[2]
    two = render(_spec("Ocho obras.\nEight works."))[2]
    assert two == pytest.approx(one + 22*1.35)
    assert render(_spec("word " * 60))[2] > two


def test_a_mapping_sets_size_font_slant_and_colour():
    svg = to_svg(_spec({"text": "x", "size": 30, "font": "comic", "italic": False, "fill": "#abc"}))
    assert 'font-family="&#x27;Comic Neue&#x27;, cursive" fill="#abc" font-style="normal" font-weight="700"' in svg \
        or "Comic Neue" in svg and 'fill="#abc" font-style="normal" font-weight="700"' in svg
    assert 'font-size="30"' in svg
    assert "Comic+Neue" in fonts_css(_spec({"text": "x", "font": "comic"}))
    assert "Comic+Neue" not in fonts_css(_spec("x"))


def test_italic_null_keeps_the_slant():
    assert to_svg(_spec({"text": "x", "italic": None})) == to_svg(_spec("x"))


def test_the_html_page_and_the_mobile_layout_carry_the_caption():
    spec = _spec("Eight works.", {"caption": {"size": 14}})
    html = to_html(spec)
    assert html.count("Eight works.") == 2                               # the desktop copy and the mobile one
    assert re.search(r'font-size="14">Eight works\.', to_svg(spec, "mobile"))
    assert re.search(r'font-size="22">Eight works\.', to_svg(spec))
    plain = _spec("Eight works.", {})
    assert re.search(r'font-size="22">Eight works\.', to_svg(plain, "mobile"))   # the desktop size unless resized
    assert render(plain, "mobile")[2] > 250


@pytest.mark.parametrize("caption, msg", [
    *[(bad, "caption must be its text, or a mapping") for bad in (3, True, ["x"], float("nan"))],
    *[({"text": bad}, "caption: text must be the caption's words") for bad in (None, True, 3, "", "  ", ["x"])],
    ({"size": 20}, "caption: text must be the caption's words"),
    *[({"text": "x", "size": bad}, "caption: size must be a number from 6 to 96") for bad in (*BAD, 5, 200)],
    *[({"text": "x", "fill": bad}, "caption: fill must be a hex colour") for bad in (*BAD, "white")],
    *[({"text": "x", "font": bad}, "caption: font must be one of") for bad in (*BAD, "bangers")],
    *[({"text": "x", "italic": bad}, "caption: italic must be true or false") for bad in (float("nan"), 1, "yes")],
    ({"text": "x", "at": "top-left"}, "caption has no at"),
])
def test_a_caption_refuses_what_it_cant_set(caption, msg):
    with pytest.raises(ValueError, match=msg):
        to_svg(_spec(caption))


@pytest.mark.parametrize("mobile, msg", [
    *[({"size": bad}, "caption: size must be a number from 6 to 96") for bad in BAD],
    ({"text": "y"}, "mobile: caption has no text"),
    ("small", "mobile: caption must be a mapping of size"),
    (14, "mobile: caption must be a mapping of size"),
])
def test_a_mobile_caption_refuses_what_it_cant_set(mobile, msg):
    with pytest.raises(ValueError, match=msg):
        to_svg(_spec("x", {"caption": mobile}), "mobile")


def test_a_mobile_caption_needs_a_caption_to_resize():
    with pytest.raises(ValueError, match="mobile: caption: the spec has no caption to resize"):
        to_svg(_spec(mobile={"caption": {"size": 14}}), "mobile")
    to_svg(_spec("x", {"caption": None}), "mobile")   # null changes nothing
