"""The documentation site's page generator, scripts/site_pages.py."""
import html
import importlib.util
import os
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("site_pages", ROOT / "scripts" / "site_pages.py")
os.environ.pop("SITE_REF", None)   # links at main, whatever the shell exports
site = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(site)


def test_svg_size_reads_the_root_elements_width_and_height():
    assert site.svg_size('<svg xmlns="x" viewBox="0 0 1216 622" width="1216" height="622"><g/></svg>') == ("1216", "622")


def test_a_strip_page_has_its_title_strip_description_and_spec_link():
    page = site.strip_page("raccord", {"title": "Raccord / Continuity", "alt": "Two friends at a café."}, ("1216", "622"))
    assert page.startswith("# Raccord / Continuity\n")
    assert '<object data="raccord.svg"' in page and 'aspect-ratio: 1216 / 622' in page
    assert '<img src="raccord.png" alt="Two friends at a café.">' in page
    assert "\n\n<p>Two friends at a café.</p>\n\n" in page
    assert "(https://github.com/tcrossland/comic-spec/blob/main/specs/raccord.yaml)" in page


def test_pages_link_their_sources_at_the_ref_the_site_is_built_from(monkeypatch):
    monkeypatch.setenv("SITE_REF", "v0.5.1")
    tagged = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(tagged)
    assert "(https://github.com/tcrossland/comic-spec/blob/v0.5.1/specs/x.yaml)" in tagged.strip_page("x", {}, ("1", "1"))
    assert "(https://github.com/tcrossland/comic-spec/blob/v0.5.1/cast/x.yaml)" in tagged.cast_page("x", {}, ("1", "1"))


def test_alt_text_is_escaped_in_attributes():
    page = site.strip_page("x", {"title": "X", "alt": 'She says "more comic" & <laughs>'}, ("1", "1"))
    assert 'aria-label="She says &quot;more comic&quot; &amp; &lt;laughs&gt;"' in page


def _zensical():
    """Markdown as the site builds it: Zensical's default extensions, which zensical.toml leaves in place."""
    defaults = pytest.importorskip("zensical.config").DEFAULT_MARKDOWN_EXTENSIONS   # skips where the docs extra
    markdown = pytest.importorskip("markdown")                                       # isn't installed, as in CI's tests
    return markdown.Markdown(extensions=list(defaults), extension_configs={k: v for k, v in defaults.items() if v})


# each would format, or start a block, if it reached the page as Markdown
TRICKY = ["# A *bold* claim_with_underscores, <b>tags</b> & [a link](x) `code` \\ done",
          "[x]", "H~2~O and x^2^", "~~gone~~ ==marked==", ":smile:", "++ctrl+c++", "(c) 1/2 +/- (tm)", "$x$",
          "!!! note", "??? note", "- a list", "+ a list", "> a quote", "12. a list", "    indented",
          "Line one\n===", "Term\n: definition", "Two  \nlines", "One\n\nTwo", "2nd place, c/o x, 1st and 3rd",
          "A {: .red } x", "--> <-- =/= c/o", "_c/o", "(C) 2ND C/O"]


@pytest.mark.parametrize("text", TRICKY)
@pytest.mark.parametrize("page", [
    lambda t: site.strip_page("x", {"title": "X", "alt": t}, ("1", "1")),             # the description
    lambda t: site.cast_page("x", {"card": {"name": "X", "blurb": t}}, ("1", "1")),   # the blurb
])
def test_a_description_reaches_the_page_as_written_on_one_line(page, text):
    shown = html.escape(" ".join(text.split()), quote=False)
    assert f"<p>{shown}</p>" in _zensical().convert(page(text))


@pytest.mark.parametrize("text", TRICKY)
def test_a_thumbnails_alt_reaches_the_index_as_written_on_one_line(text):
    out = _zensical().convert(site.index_page("Gallery", "Every strip.", [("x", "X", text)]))
    assert f'alt="{html.escape(" ".join(text.split()))}"' in out


def _heading(out, tag):
    """The text a reader sees in the first <tag> of rendered HTML, without the table of contents' permalink. A tag
    left in it, other than the index's link to the page, means the Markdown formatted the text."""
    inner = re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", out, re.S).group(1)
    inner = re.sub(r'<a class="headerlink".*?</a>', "", inner)
    inner = re.sub(r'^<a href="x/index\.md">(.*)</a>$', r"\1", inner)
    assert "<" not in inner, inner
    return html.unescape(inner)


@pytest.mark.parametrize("text", TRICKY)
@pytest.mark.parametrize("page, tag", [
    (lambda t: site.strip_page("x", {"title": t, "alt": "X"}, ("1", "1")), "h1"),          # a strip's title
    (lambda t: site.cast_page("x", {"card": {"name": t}}, ("1", "1")), "h1"),               # a card's name
    (lambda t: site.index_page("Gallery", "Every strip.", [("x", t, "X")]), "h2"),          # an index entry
])
def test_a_heading_reaches_the_page_as_written_on_one_line(page, tag, text):
    assert _heading(_zensical().convert(page(text)), tag) == " ".join(text.split())


def test_a_cast_page_uses_the_card_and_skips_a_missing_blurb():
    page = site.cast_page("lucia", {"card": {"name": "Lucía", "blurb": "Speaks Spanish."}}, ("10", "20"))
    assert page.startswith("# Lucía\n") and "Speaks Spanish." in page and "/cast/lucia.yaml)" in page
    for card in ({}, {"card": {"blurb": " \n "}}):   # no blurb, or one of only spaces: no paragraph, no gap
        page = site.cast_page("ren", card, ("10", "20"))
        assert "<p>" not in page and "\n\n\n" not in page, card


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


def _titles():
    """Every strip title and character name the site shows today."""
    import yaml
    strips = [site.strip_label(p.stem, yaml.safe_load(p.read_text()))[0] for p in sorted((ROOT / "specs").glob("*.yaml"))]
    names = [site.cast_label(p.stem, yaml.safe_load(p.read_text()))[0] for p in sorted((ROOT / "cast").glob("*.yaml"))]
    return strips + names


@pytest.mark.parametrize("title", _titles())
def test_todays_titles_and_names_need_no_entity_so_the_search_shows_them_cleanly(title):
    assert "&#" not in site.heading_text(title)


@pytest.mark.parametrize("bad", ["A </title><script>alert(1)</script>", "x</TITLE >"])
def test_a_title_or_name_that_would_end_the_pages_title_element_is_refused(bad):
    with pytest.raises(ValueError, match="</title"):
        site.heading_text(bad)
