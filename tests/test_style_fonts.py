"""A strip style's lettering font (`spec.STYLE_FONTS`): what a balloon is lettered in when nothing nearer says."""
import re

import pytest
import yaml

import comicspec.spec as spec_module
from comicspec import to_html, to_svg
from comicspec.lettering import FONTS, LETTERING
from comicspec.spec import STYLE_FONTS, STYLES, _font, fonts_css

STRIP = """
page: {width: 600, tiers: [{h: 300, panels: [{w: .5}, {w: .5}]}]}
panels:
  - camera: [310, 230, 1]
    figures: [{x: 300, y: 330}]
    balloons: [{text: UNO, at: [.5, .2]}]
  - camera: [310, 230, 1]
    figures: [{x: 300, y: 330}]
    balloons: [{text: DOS, at: [.5, .2]}]
"""
COMIC, KALAM = FONTS["comic"].family, FONTS["kalam"].family


def strip(edit=lambda s: None):
    s = yaml.safe_load(STRIP)
    edit(s)
    return s


def lettered(svg):
    """Each balloon's text and the first family it is lettered in."""
    return dict((text, fam) for fam, text in re.findall(r'<g font-family="([^",]+)[^>]*><text [^>]*>(UNO|DOS)</text>', svg))


def loads_comic(spec):
    return f"family={FONTS['comic'].css}" in fonts_css(spec)


def test_a_styles_font_is_one_a_balloon_can_be_lettered_in_and_its_style_exists():
    assert STYLE_FONTS == {"manga-bw": "comic"}
    assert set(STYLE_FONTS) <= set(STYLES) and set(STYLE_FONTS.values()) <= set(LETTERING)


@pytest.mark.parametrize("page, panel, balloon, font", [
    ({}, {}, {}, "kalam"),
    ({"style": "manga-bw"}, {}, {}, "comic"),
    ({}, {"style": "manga-bw"}, {}, "comic"),
    ({"style": "manga-bw"}, {"style": "colour"}, {}, "kalam"),               # the panel's style, over the page's
    ({"style": "noir"}, {}, {}, "kalam"), ({"style": "grey"}, {}, {}, "kalam"), ({"style": "ukiyo-e"}, {}, {}, "kalam"),
    ({"style": "manga-bw", "font": "kalam"}, {}, {}, "kalam"),               # a font nearer than the style wins
    ({"style": "manga-bw"}, {"font": "kalam"}, {}, "kalam"),
    ({"style": "manga-bw"}, {}, {"font": "kalam"}, "kalam"),
    ({"font": "kalam"}, {"style": "manga-bw"}, {}, "kalam"),                 # even the page's, over a panel's style
    ({"font": "comic"}, {}, {}, "comic"), ({}, {"font": "comic"}, {"font": "kalam"}, "kalam"),
    ({"style": "no-such"}, {}, {}, "kalam"), ({"style": ["manga-bw"]}, {}, {}, "kalam"), ({"style": None}, {}, {}, "kalam"),
])
def test_a_balloons_font_is_its_own_then_its_panels_the_pages_its_styles_then_kalam(page, panel, balloon, font):
    assert _font(page, panel, balloon) == font


def test_a_manga_bw_page_is_lettered_in_comic_neue_and_loads_it():
    def manga(s): s["page"]["style"] = "manga-bw"
    assert lettered(to_svg(strip())) == {"UNO": KALAM, "DOS": KALAM} and not loads_comic(strip())
    svg = to_svg(strip(manga))
    assert lettered(svg) == {"UNO": COMIC, "DOS": COMIC} and loads_comic(strip(manga))
    assert f"family={FONTS['comic'].css}" in svg.replace("&amp;", "&") and "Comic+Neue" in to_html(strip(manga))


def test_one_manga_bw_panel_is_lettered_in_comic_neue_and_the_other_isnt():
    def one(s): s["panels"][1]["style"] = "manga-bw"
    assert lettered(to_svg(strip(one))) == {"UNO": KALAM, "DOS": COMIC} and loads_comic(strip(one))
    def other(s): s["page"]["style"] = "manga-bw"; s["panels"][0]["style"] = "colour"
    assert lettered(to_svg(strip(other))) == {"UNO": KALAM, "DOS": COMIC}


@pytest.mark.parametrize("where", ["page", "panel", "balloon"])
def test_a_strips_own_font_wins_over_its_styles(where):
    def edit(s):
        s["page"]["style"] = "manga-bw"
        {"page": s["page"], "panel": s["panels"][0], "balloon": s["panels"][0]["balloons"][0]}[where]["font"] = "kalam"
    svg = to_svg(strip(edit))
    assert lettered(svg)["UNO"] == KALAM and lettered(svg)["DOS"] == (KALAM if where == "page" else COMIC)
    assert loads_comic(strip(edit)) == (where != "page")                     # loaded only where a balloon still takes it


def test_a_figures_or_an_items_style_changes_no_lettering():
    def figure(s): s["panels"][0]["figures"][0]["style"] = "manga-bw"
    def item(s): s["panels"][0]["under"] = [{"type": "desk", "style": "manga-bw"}]
    for edit in (figure, item):
        assert lettered(to_svg(strip(edit))) == {"UNO": KALAM, "DOS": KALAM} and not loads_comic(strip(edit))


def test_a_chat_balloon_and_a_caption_keep_their_own_fonts_under_a_styles():
    def edit(s):
        s["page"]["style"] = "manga-bw"
        s["panels"][0]["balloons"] = [{"text": "Uno", "at": [.5, .2], "kind": "chat"}]
        s["panels"][0]["captions"] = [{"text": "LATER", "at": [.3, .9]}]
    svg = to_svg(strip(edit))
    assert FONTS["atkinson"].family in svg
    assert FONTS["fraunces"].family in re.search(r'<g font-family="([^"]+)"[^>]*>(?:(?!</g>).)*LATER', svg)[1]
    assert lettered(svg) == {"DOS": COMIC}


def test_another_styles_font_is_followed_when_the_table_names_one(monkeypatch):
    monkeypatch.setattr(spec_module, "STYLE_FONTS", type(STYLE_FONTS)({"noir": "comic"}))
    def noir(s): s["page"]["style"] = "noir"
    def manga(s): s["page"]["style"] = "manga-bw"
    assert lettered(to_svg(strip(noir))) == {"UNO": COMIC, "DOS": COMIC} and loads_comic(strip(noir))
    assert lettered(to_svg(strip(manga))) == {"UNO": KALAM, "DOS": KALAM} and not loads_comic(strip(manga))
