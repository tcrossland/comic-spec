"""The documentation site's page generator, scripts/site_pages.py."""
import html
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("site_pages", ROOT / "scripts" / "site_pages.py")
site = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(site)


def test_svg_size_reads_the_root_elements_width_and_height():
    assert site.svg_size('<svg xmlns="x" viewBox="0 0 1216 622" width="1216" height="622"><g/></svg>') == ("1216", "622")


def test_a_strip_page_has_its_title_strip_description_and_spec_link():
    page = site.strip_page("raccord", {"title": "Raccord / Continuity", "alt": "Two friends at a café."}, ("1216", "622"))
    assert page.startswith("# Raccord / Continuity\n")
    assert '<object data="raccord.svg"' in page and 'aspect-ratio: 1216 / 622' in page
    assert '<img src="raccord.png" alt="Two friends at a café.">' in page
    assert "\n\nTwo friends at a café.\n\n" in page
    assert "(https://github.com/tcrossland/comic-spec/blob/main/specs/raccord.yaml)" in page


def test_alt_text_is_escaped_in_attributes():
    page = site.strip_page("x", {"title": "X", "alt": 'She says "more comic" & <laughs>'}, ("1", "1"))
    assert 'aria-label="She says &quot;more comic&quot; &amp; &lt;laughs&gt;"' in page


TRICKY = "# A *bold* claim_with_underscores, <b>tags</b> & [a link](x) `code` \\ done"


@pytest.mark.parametrize("page, shown", [
    (lambda: site.strip_page("x", {"title": "X", "alt": TRICKY}, ("1", "1")), "<p>{}</p>"),   # the description
    (lambda: site.index_page("Gallery", "Every strip.", [("x", "X", TRICKY)]), 'alt="{}"'),   # the thumbnail
])
def test_alt_text_reaches_the_page_as_written(page, shown):
    markdown = pytest.importorskip("markdown")
    assert shown.format(html.escape(TRICKY, quote=False)) in markdown.markdown(page())


def test_a_description_that_starts_like_a_list_stays_a_paragraph():
    markdown = pytest.importorskip("markdown")
    for start in ("- ", "+ ", "> ", "1. ", "12. "):
        out = markdown.markdown(site.strip_page("x", {"title": "X", "alt": start + "Two friends."}, ("1", "1")))
        assert f"<p>{start.strip()} Two friends.</p>" in out.replace("&gt;", ">"), start


def test_a_cast_page_uses_the_card_and_skips_a_missing_blurb():
    page = site.cast_page("lucia", {"card": {"name": "Lucía", "blurb": "Speaks Spanish."}}, ("10", "20"))
    assert page.startswith("# Lucía\n") and "Speaks Spanish." in page and "/cast/lucia.yaml)" in page
    assert "\n\n\n" not in site.cast_page("ren", {}, ("10", "20"))


def test_the_index_links_each_entry_to_its_page_over_its_picture():
    page = site.index_page("Gallery", "Every strip.", [("raccord", "Raccord", "Two [friends]")])
    assert "## [Raccord](raccord/index.md)" in page
    assert "[![Two \\[friends\\]](raccord/raccord.png)](raccord/index.md)" in page


def test_a_strips_index_entry_takes_its_title_and_alt_or_falls_back_to_its_name():
    assert site.strip_label("raccord", {"title": "Raccord", "alt": "Two friends."}) == ("Raccord", "Two friends.")
    assert site.strip_label("raccord", {"title": "Raccord"}) == ("Raccord", "Raccord")
    assert site.strip_label("raccord", {}) == ("raccord", "raccord")


@pytest.mark.parametrize("cast, label", [
    ({"card": {"name": "Lucía"}}, "Lucía"),
    ({"card": None}, "Ren"),
    ({}, "Ren"),
])
def test_a_characters_index_entry_takes_the_cards_name_and_the_sheets_alt(cast, label):
    from comicspec.sheet import sheet_spec
    assert site.cast_label("ren", cast) == (label, sheet_spec("ren", cast)["alt"])


@pytest.mark.parametrize("sources, rendered", [("specs", "examples"), ("cast", "examples/cast")])
def test_every_rendered_example_gets_a_page(sources, rendered):
    names = [n for n, *_ in site.collect(ROOT / sources, ROOT / rendered)]
    assert names == sorted(p.stem for p in (ROOT / rendered).glob("*.svg"))


@pytest.mark.parametrize("cast, says", [
    ({"kind": "ai", "card": {"name": "Claudia"}}, "an AI: a card, its mark in four states"),
    ({"kind": "cephalopod", "species": "squid", "card": {"name": "Décimo"}}, "a squid: a card, the squid turned"),
    ({"card": {"name": "Lucía"}}, "a card, the figure turned through six angles"),
])
def test_a_cast_page_describes_the_sheet_it_shows(cast, says):
    from comicspec.sheet import sheet_spec
    page = site.cast_page("x", cast, ("10", "20"))
    assert says in sheet_spec("x", cast)["alt"]
    assert f'aria-label="{site.html.escape(sheet_spec("x", cast)["alt"], quote=True)}"' in page
