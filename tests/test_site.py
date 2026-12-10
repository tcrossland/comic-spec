"""The documentation site's page generator, scripts/site_pages.py."""
import html
import importlib.util
import os
import re
import shutil
import struct
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("site_pages", ROOT / "scripts" / "site_pages.py")
os.environ.pop("SITE_REF", None)   # links at main, whatever the shell exports
site = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(site)
needs_rsvg = pytest.mark.skipif(shutil.which("rsvg-convert") is None, reason="rsvg-convert isn't installed")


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
    out = _zensical().convert(site.index_page("Gallery", "Every strip.", [("x", "X", text, (400, 200))]))
    assert f'alt="{html.escape(" ".join(text.split()))}"' in out


def _heading(out, tag):
    """The text a reader sees in the first <tag> of rendered HTML, without the table of contents' permalink. A tag
    left in it, other than the index's link to the page, means the Markdown formatted the text."""
    inner = re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", out, re.S).group(1)
    inner = re.sub(r'<a class="headerlink".*?</a>', "", inner)
    inner = re.sub(r'^<a href="x/index\.md">(.*)</a>$', r"\1", inner)   # the index's link round a heading
    assert "<" not in inner, inner
    return html.unescape(inner)


@pytest.mark.parametrize("text", TRICKY)
@pytest.mark.parametrize("page, tag", [
    (lambda t: site.strip_page("x", {"title": t, "alt": "X"}, ("1", "1")), "h1"),          # a strip's title
    (lambda t: site.cast_page("x", {"card": {"name": t}}, ("1", "1")), "h1"),               # a card's name
    (lambda t: site.index_page("Gallery", "Every strip.", [("x", t, "X", (400, 200))]), "strong"),   # a card's title
])
def test_a_heading_reaches_the_page_as_written_on_one_line(page, tag, text):
    assert _heading(_zensical().convert(page(text)), tag) == " ".join(text.split())


def test_a_cast_page_uses_the_card_and_skips_a_missing_blurb():
    page = site.cast_page("lucia", {"card": {"name": "Lucía", "blurb": "Speaks Spanish."}}, ("10", "20"))
    assert page.startswith("# Lucía\n") and "Speaks Spanish." in page and "/cast/lucia.yaml)" in page
    for card in ({}, {"card": {"blurb": " \n "}}):   # no blurb, or one of only spaces: no paragraph, no gap
        page = site.cast_page("ren", card, ("10", "20"))
        assert "<p>" not in page and "\n\n\n" not in page, card


def test_the_index_is_a_grid_of_cards_each_linking_its_page_over_its_thumbnail():
    page = site.index_page("Gallery", "Every strip.", [("raccord", "Raccord", "Two [friends]", (400, 163)),
                                                       ("bucle", "Bucle", "A loop.", (400, 345))])
    out = _zensical().convert(page)
    cards = re.search(r'<div class="grid cards">\s*<ul>(.*)</ul>\s*</div>', out, re.S).group(1)
    items = re.findall(r"<li>(.*?)</li>", cards, re.S)
    assert len(items) == 2
    raccord = items[0]
    assert '<a href="raccord/index.md"><strong>Raccord</strong></a>' in raccord
    img = re.search(r"<img [^>]*>", raccord).group(0)
    assert 'src="raccord/thumb.png"' in img and 'alt="Two [friends]"' in img
    assert 'loading="lazy"' in img and 'width="400"' in img and 'height="163"' in img
    assert re.search(r'<a href="raccord/index.md"><img ', raccord)   # the thumbnail links the page too
    assert 'src="bucle/thumb.png"' in items[1] and 'height="345"' in items[1]


def test_the_first_panels_box_comes_from_its_clip_path():
    svg = ('<svg width="1216" height="622"><defs><clipPath id="cp0"><path d="M10.0 0.0 L738.0 0.0 L702.5 300.0 '
           'L10.0 300.0Z"></path></clipPath><clipPath id="cp1"><path d="M754.0 0.0 L1216.0 0.0 L1216.0 300.0Z">'
           '</path></clipPath></defs></svg>')
    assert site.first_panel(svg) == (10.0, 0.0, 728.0, 300.0)
    assert site.first_panel('<svg width="10" height="10"><rect/></svg>') is None


@pytest.mark.parametrize("svg", [p for p in sorted((ROOT / "examples").glob("*.svg"))   # a mobile copy has no thumbnail
                                 if not p.stem.endswith(".mobile")] + sorted((ROOT / "examples" / "cast").glob("*.svg")),
                         ids=lambda p: p.stem)
def test_every_example_has_a_first_panel_to_thumbnail(svg):
    x, y, w, h = site.first_panel(svg.read_text())   # None would fall back to the whole page, illegible at 400 px
    assert w > 0 and h > 0


def test_a_thumbnail_draws_its_box_at_the_thumbnails_width():
    options, height = site.thumb_options((100.0, 50.0, 800.0, 300.0), 400)
    assert height == 150
    assert options == ["-z", "0.500000", "--left=-50.000", "--top=-25.000", "--page-width", "400", "--page-height", "150"]


def _png_size(path):
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", data[16:24])


@needs_rsvg
def test_a_page_without_panels_is_thumbnailed_whole(tmp_path):
    svg = tmp_path / "x.svg"
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="800" height="200"><rect width="800" height="200" '
                   'fill="#c33"/></svg>')
    assert site.write_thumb(svg, tmp_path / "thumb.png") == (400, 100)
    assert _png_size(tmp_path / "thumb.png") == (400, 100)


@needs_rsvg
def test_a_section_writes_each_pages_thumbnail_and_its_index_uses_it(tmp_path):
    import yaml
    item = ("raccord", yaml.safe_load((ROOT / "specs" / "raccord.yaml").read_text()),
            ROOT / "examples" / "raccord.svg", ROOT / "examples" / "raccord.png")
    assert site.write_section(tmp_path / "gallery", [item], site.strip_page, "Gallery", "Every strip.",
                              site.strip_label) == 1
    x, y, w, h = site.first_panel(item[2].read_text())
    size = (400, round(h * 400 / w))
    thumb = tmp_path / "gallery" / "raccord" / "thumb.png"
    assert _png_size(thumb) == size
    assert thumb.stat().st_size < (ROOT / "examples" / "raccord.png").stat().st_size / 4
    title, alt = site.strip_label("raccord", item[1])
    index = (tmp_path / "gallery" / "index.md").read_text()
    assert index == site.index_page("Gallery", "Every strip.", [("raccord", title, alt, size)])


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
    assert names == sorted(p.stem for p in (ROOT / rendered).glob("*.svg") if not p.stem.endswith(".mobile"))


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


def test_the_site_makes_no_page_for_a_caricature():
    """`cast/public/` holds caricatures of real people (ADR 0004): they are published inside a strip, never alone."""
    public = sorted(p.stem for p in (ROOT / "cast" / "public").glob("*.yaml"))
    assert public
    listed = [name for name, *_ in site.collect(ROOT / "cast", ROOT / "examples" / "cast")]
    assert not set(public) & set(listed) and all((ROOT / "cast" / f"{name}.yaml").is_file() for name in listed)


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


def test_a_strip_with_a_mobile_layout_shows_both_copies_switched_by_class():
    page = site.strip_page("bucle", {"title": "Bucle", "alt": "Nine panels."}, ("1216", "1052"), ("360", "2886"))
    desktop, mobile = re.findall(r"<object[^>]*>", page)
    assert 'class="strip-desktop"' in desktop and 'data="bucle.svg"' in desktop
    assert 'class="strip-mobile"' in mobile and 'data="bucle.mobile.svg"' in mobile
    assert "aspect-ratio: 360 / 2886; max-width: 360px" in mobile
    assert '<img src="bucle.mobile.png" alt="Nine panels.">' in page
    assert "[Mobile SVG](bucle.mobile.svg)" in page


def test_a_strip_without_a_mobile_layout_has_one_unclassed_copy():
    page = site.strip_page("x", {"title": "X", "alt": "X."}, ("1", "1"))
    assert page.count("<object") == 1 and "class=" not in page and "Mobile" not in page


def test_the_site_stylesheet_switches_the_copies():
    css = (ROOT / "docs" / "stylesheets" / "comicspec.css").read_text()
    assert ".strip-mobile { display: none;" in css and "@media (max-width: 720px)" in css and "calc(100% + 16px)" in css
    assert 'extra_css = ["stylesheets/comicspec.css"]' in (ROOT / "zensical.toml").read_text()


@needs_rsvg
def test_a_section_copies_a_strips_mobile_layout_beside_it(tmp_path):
    import yaml
    item = ("bucle", yaml.safe_load((ROOT / "specs" / "bucle.yaml").read_text()),
            ROOT / "examples" / "bucle.svg", ROOT / "examples" / "bucle.png")
    site.write_section(tmp_path / "gallery", [item], site.strip_page, "Gallery", "Every strip.", site.strip_label)
    here = tmp_path / "gallery" / "bucle"
    assert (here / "bucle.mobile.svg").is_file() and (here / "bucle.mobile.png").is_file()
    assert 'data="bucle.mobile.svg"' in (here / "index.md").read_text()


def _steps(out):
    """The step links in rendered HTML, each (rel, href, the text a reader sees), in the order they come."""
    para = re.search(r'<p class="steps">(.*?)</p>', out, re.S).group(1)
    return [(rel, href, html.unescape(text)) for href, rel, text in
            re.findall(r'<a href="([^"]*)" rel="(\w+)">([^<]*)</a>', para)]


def test_a_page_steps_back_and_forward_to_its_neighbours():
    out = _zensical().convert(site.steps(("bucle", "Bucle"), ("raccord", "Raccord")))
    assert _steps(out) == [("prev", "../bucle/index.md", "← Bucle"), ("next", "../raccord/index.md", "Raccord →")]


def test_the_first_and_last_pages_step_one_way_and_a_lone_page_not_at_all():
    assert [s[0] for s in _steps(_zensical().convert(site.steps(None, ("b", "B"))))] == ["next"]
    assert [s[0] for s in _steps(_zensical().convert(site.steps(("a", "A"), None)))] == ["prev"]
    assert site.steps(None, None) == ""


@pytest.mark.parametrize("text", TRICKY)
def test_a_neighbours_title_reaches_its_step_link_as_written_on_one_line(text):
    out = _zensical().convert(site.steps(("x", text), None))
    assert _steps(out) == [("prev", "../x/index.md", "← " + " ".join(text.split()))]


@needs_rsvg
def test_each_page_in_a_section_steps_to_its_neighbours_in_the_index(tmp_path):
    import yaml
    items = [(n, yaml.safe_load((ROOT / "specs" / f"{n}.yaml").read_text()),
              ROOT / "examples" / f"{n}.svg", ROOT / "examples" / f"{n}.png") for n in ("raccord", "bucle", "cargando")]
    site.write_section(tmp_path / "gallery", items, site.strip_page, "Gallery", "Every strip.", site.strip_label)
    title = {n: site.strip_label(n, data)[0] for n, data, _, _ in items}
    page = {n: (tmp_path / "gallery" / n / "index.md").read_text() for n in title}
    assert page["raccord"].endswith("\n" + site.steps(None, ("bucle", title["bucle"])))
    assert page["bucle"].endswith("\n" + site.steps(("raccord", title["raccord"]), ("cargando", title["cargando"])))
    assert page["cargando"].endswith("\n" + site.steps(("bucle", title["bucle"]), None))


def test_the_site_loads_the_arrow_key_script_and_it_is_wired_to_the_step_links_and_the_strips():
    """Only the wiring: what the keys do, and the modifier and field guards, are checked by hand in a browser."""
    assert 'extra_javascript = ["javascripts/steps.js"]' in (ROOT / "zensical.toml").read_text()
    js = (ROOT / "docs" / "javascripts" / "steps.js").read_text()
    assert 'ArrowLeft: "prev", ArrowRight: "next"' in js and '.steps a[rel="${rel}"]' in js
    assert 'querySelectorAll("object")' in js and "contentDocument" in js


def test_every_traced_artwork_has_a_row_and_so_a_page_but_a_work_in_copyright():
    assert set(site.traces()) == set(site.WORKS) | site.STRIP_ONLY and not set(site.WORKS) & site.STRIP_ONLY


def test_a_work_in_copyright_has_no_page_no_link_and_no_place_in_a_strips_list():
    hung = {"type": "painting", "work": "soup-can"}
    assert site.works_shown({"panels": [{"under": [hung, {"type": "painting", "work": "mona-lisa"}]}]}) == ["mona-lisa"]
    spec = site.yaml.safe_load((ROOT / "specs" / "caldo.yaml").read_text())
    assert site.works_shown(spec) == []
    assert site.STRIP_ONLY <= set(site.traces())


def test_a_traces_picture_is_an_svg_of_its_own_in_the_artworks_shape():
    svg = site.trace_svg("young-woman", "rough")
    trace = site.traced("young-woman", "rough")
    w, h = site.svg_size(svg)   # a portrait: its height is the longer side
    assert h == "640" and int(w) == round(640 * trace.width / trace.height)
    assert site.svg_size(site.trace_svg("red-fuji", "rough"))[0] == "640"
    assert svg.startswith('<svg xmlns="http://www.w3.org/2000/svg"') and "<path" in svg
    assert not re.search(r"<script|<foreignObject|href=", svg)


def test_an_artwork_has_a_picture_at_each_level_and_the_great_wave_has_more():
    assert [stem for stem, *_ in site.levels("young-woman")] == [f"young-woman.{d}" for d in site.DETAILS]
    assert all(re.fullmatch(r"\d+ KB of paths\.", line) for _, _, line, _ in site.levels("young-woman"))
    stems = [stem for stem, *_ in site.wave_extras()]
    assert stems == [f"great-wave.{n}" for n in ("manga-bw", "noir", "line", "red", "stepped", "drawn", "scan")]


def test_the_mona_lisa_and_the_pop_print_are_shown_in_other_inks_and_no_other_work_is():
    stems = lambda name: [stem for stem, *_ in site.art_pictures(name)][len(site.DETAILS):]
    assert stems("mona-lisa") == ["mona-lisa.ukiyo-e"] + [f"mona-lisa.{r}" for r in site.RAMPS]
    assert stems("pop-mona") == ["pop-mona.ukiyo-e"] and stems("young-woman") == []
    plain = site.trace_svg("young-woman", "rough")
    fills = lambda svg: set(re.findall(r'fill="(#[0-9A-Fa-f]{6})"', svg))
    assert fills(site.trace_svg("young-woman", "rough", ramp="sepia")) != fills(plain)
    assert fills(site.trace_svg("young-woman", "rough", palette="ukiyo-e")) != fills(plain)


def test_the_stepping_wave_stops_within_the_limit_and_the_scan_is_embedded():
    extras = {stem: svg for stem, _, _, svg in site.wave_extras()}
    durs = [float(d) for d in re.findall(r'dur="([\d.]+)s"', extras["great-wave.stepped"])]
    assert durs and max(durs) <= 5 and "indefinite" not in extras["great-wave.stepped"]
    assert 'href="data:image/' in extras["great-wave.scan"] and 'href="http' not in extras["great-wave.scan"]


def test_an_artworks_page_names_it_and_loads_all_but_its_first_picture_lazily():
    page = site.art_page("mona-lisa", [("mona-lisa.rough", "Rough", "109 KB of paths.", ("537", "800")),
                                       ("mona-lisa.low", "Low", "129 KB of paths.", ("800", "538"))])
    assert page.startswith("# Mona Lisa\n") and "<p>Leonardo da Vinci, c. 1503–19." in page
    first, second = re.findall(r"<img[^>]*>", page)
    assert 'src="mona-lisa.rough.svg"' in first and "loading" not in first and 'alt="Mona Lisa: rough"' in first
    assert 'loading="lazy"' in second and 'width="640" height="430"' in second   # the wave's frame, drawn larger
    assert 'width="430" height="640" class="artwork" style="max-width: 430px"' in first
    assert "## Low" in page and "129 KB of paths. [SVG](mona-lisa.low.svg)" in page
    assert "/blob/main/src/comicspec/art/README.md)" in page and "(../../tracing.md)" in page


def test_every_panels_box_comes_from_its_clip_path_in_order():
    svg = ('<svg><defs><clipPath id="cp1"><path d="M754.0 0.0 L1216.0 0.0 L1216.0 300.0 L718.5 300.0Z"></path>'
           '</clipPath><clipPath id="cp0"><path d="M10.0 0.0 L738.0 0.0 L702.5 300.0 L10.0 300.0Z"></path></clipPath>'
           '</defs></svg>')
    assert site.panel_boxes(svg) == [(10.0, 0.0, 728.0, 300.0), (718.5, 0.0, 497.5, 300.0)]
    assert site.panel_boxes("<svg><rect/></svg>") == []


@pytest.mark.parametrize("part, works", [
    ({"over": [{"type": "painting", "work": "red-fuji"}]}, ["red-fuji"]),
    ({"over": [{"type": "painting"}]}, ["mona-lisa"]),   # the prop's default
    ({"over": [{"type": "painting", "work": ["takiyasha-left", "takiyasha-centre", "takiyasha-right"]}]},
     ["takiyasha-left", "takiyasha-centre", "takiyasha-right"]),
    ({"background": {"type": "greatwave", "source": "trace"}}, ["great-wave"]),
    ({"background": {"type": "greatwave", "source": "scan"}}, ["great-wave"]),
    ({"background": {"type": "greatwave"}}, []),   # redrawn by hand: no trace of it in the panel
    ({"background": {"type": "greatwave", "source": "drawn"}}, []),
    ({"over": [{"type": "painting", "work": "no-such-work"}, {"type": "painting", "work": 7}]}, []),
    ({"over": [{"type": "painting", "work": "rhinoceros"}, {"type": "painting", "work": "rhinoceros"}]}, ["rhinoceros"]),
    ({"over": [{"type": "plant"}]}, []),
    ("painting", []), (None, []),
])
def test_the_traced_works_a_part_of_a_spec_draws(part, works):
    assert site.works_shown(part) == works


def _clips(n: int) -> str:
    return "<svg>" + "".join(f'<clipPath id="cp{i}"><path d="M{100 * i}.0 0.0 L{100 * i + 90}.0 0.0 '
                             f'L{100 * i + 90}.0 50.0 L{100 * i}.0 50.0Z"></path></clipPath>' for i in range(n)) + "</svg>"


def test_only_a_panel_of_an_artwork_alone_and_still_links_its_page():
    hung = {"over": [{"type": "painting", "work": "rhinoceros"}]}
    spec = {"panels": [
        hung,
        {**hung, "figures": [{"who": "a"}]},
        {**hung, "balloons": [{"text": "OH."}]},
        {**hung, "inset": {"camera": [0, 0, 1]}},
        {"background": {"type": "greatwave"}},
        {"over": [{"type": "painting", "work": ["takiyasha-left", "takiyasha-centre", "takiyasha-right"]}]},
        {"background": {"type": "greatwave", "source": "trace"}},
        {**hung, "captions": [{"text": "DÜRER"}], "background": {"type": "plain", "color": "#B9A98F"}},
        {**hung, "layers": {"front": {"z": 40, "items": [{"type": "figure", "who": "a"}]}}},
        {**hung, "background": {"type": "gallery"}},
        {**hung, "background": "street"},
        {"over": [{"type": "painting", "work": ["takiyasha-left", "takiyasha-right"]}], "background": "none"},
        {**hung, "under": [{"type": "figure", "who": "a"}]},
        {"over": hung["over"] + [{"type": "plant"}]},
        {"over": hung["over"] + [{"type": "painting", "work": "red-fuji"}]},   # two works: which would it open?
        {"background": {"type": "greatwave", "source": "trace"}, "over": hung["over"]},
        {"background": {"type": "greatwave"}, "over": hung["over"]},   # a painting on the wave redrawn by hand
        {**hung, "over": {"type": "painting", "work": "rhinoceros"}},   # not a list
        {**hung, "style": "noir", "font": "hand", "camera": [310, 230, 1]},
    ]}
    svg = _clips(19).replace("</svg>", '<animate begin="0s;panel6.click"/></svg>')   # the seventh panel replays
    assert site.panel_links(spec, svg) == [((0.0, 0.0, 90.0, 50.0), "rhinoceros"),
                                           ((500.0, 0.0, 90.0, 50.0), "takiyasha-centre"),
                                           ((700.0, 0.0, 90.0, 50.0), "rhinoceros"),
                                           ((1100.0, 0.0, 90.0, 50.0), "takiyasha-left"),   # the earlier of two
                                           ((1800.0, 0.0, 90.0, 50.0), "rhinoceros")]
    layered = {"page": {"layers": {"front": {"z": 40, "items": [{"type": "figure", "who": "a"}]}}}, "panels": [hung]}
    assert site.panel_links(layered, _clips(1)) == []   # the page's layers draw in every panel
    assert site.panel_links({"page": None, "panels": [hung]}, _clips(1)) == [((0.0, 0.0, 90.0, 50.0), "rhinoceros")]
    assert site.panel_links(spec, "") == [] and site.panel_links({}, _clips(2)) == []
    assert site.panel_links({"panels": [None, "x"]}, _clips(2)) == []


def test_a_strips_page_lays_a_link_over_each_such_panel_and_lists_the_works_it_hangs():
    spec = {"title": "Sheet", "alt": "Two.", "panels": [
        {"over": [{"type": "painting", "work": "rhinoceros"}]},
        {"over": [{"type": "painting", "work": "grande-jatte-study"}], "figures": [{"who": "a"}]}]}
    page = site.strip_page("sheet", spec, ("200", "50"), svg=_clips(2))
    assert ('<div class="strip-links"><object data="sheet.svg"' in page and page.count("<a href=") == 1
            and '<a href="../../art/rhinoceros/" aria-label="The Rhinoceros" '
                'style="left: 0.000%; top: 0.000%; width: 45.000%; height: 100.000%"></a></div>' in page)
    assert ("\n\nTraced here: [The Rhinoceros](../../art/rhinoceros/index.md) · [Study for “A Sunday on La Grande "
            "Jatte”](../../art/grande-jatte-study/index.md)\n\n") in page


def test_a_mobile_copy_has_no_links_and_a_strip_without_artworks_has_neither():
    spec = {"title": "Sheet", "alt": "One.", "panels": [{"over": [{"type": "painting", "work": "rhinoceros"}]}]}
    page = site.strip_page("sheet", spec, ("100", "50"), ("36", "80"), _clips(1))
    assert '<div class="strip-links strip-desktop"><object data="sheet.svg" type' in page
    assert page.count("<a href=") == 1 and page.index("<a href=") < page.index("sheet.mobile.svg")
    plain = site.strip_page("x", {"title": "X", "alt": "X.", "panels": [{"figures": []}]}, ("1", "1"), svg=_clips(1))
    assert "strip-links" not in plain and "Traced here" not in plain


def test_the_site_stylesheet_places_the_links_and_hides_them_with_the_desktop_copy():
    css = (ROOT / "docs" / "stylesheets" / "comicspec.css").read_text()
    assert ".md-typeset img.artwork { display: block; width: 100%; height: auto; margin: 0 auto; }" in css
    assert ".strip-links { position: relative; }" in css and ".strip-links > a { position: absolute;" in css
    assert ".strip-links > a:hover, .strip-links > a:focus-visible { outline:" in css
    assert "@media (max-width: 720px) { .strip-links.strip-desktop { display: none; } }" in css


@needs_rsvg
def test_the_artworks_section_writes_a_page_and_pictures_for_each_and_an_index(tmp_path, monkeypatch):
    monkeypatch.setattr(site, "WORKS", {n: site.WORKS[n] for n in ("young-woman", "red-fuji")})
    assert site.write_art(tmp_path / "art") == 2
    here = tmp_path / "art" / "young-woman"
    assert sorted(p.name for p in here.iterdir()) == sorted(
        ["index.md", site.THUMB] + [f"young-woman.{d}.svg" for d in site.DETAILS])
    assert "](../red-fuji/index.md){ rel=next }" in (here / "index.md").read_text()
    index = (tmp_path / "art" / "index.md").read_text()
    assert index.startswith("# Artworks\n") and "young-woman/index.md" in index and "red-fuji/index.md" in index


def test_the_nav_lists_the_artworks_between_the_gallery_and_the_cast():
    nav = (ROOT / "zensical.toml").read_text()
    assert nav.index('"Gallery" = "gallery/index.md"') < nav.index('"Artworks" = "art/index.md"') < nav.index('"Cast"')


# ---- a strip's copies drawn by AI models ----

def _with_copies(tmp_path, root='<svg xmlns="http://www.w3.org/2000/svg"\n     viewBox="0 0 80 40" width="80" height="40">'):
    """A folder of rendered strips holding `x` and one model-drawn copy of it, with its notes."""
    plain = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 40" width="80" height="40"><rect width="80" height="40"/></svg>'
    (tmp_path / "x.svg").write_text(plain)
    shutil.copyfile(ROOT / "examples" / "raccord.png", tmp_path / "x.png")
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "one.svg").write_text(root + '<rect width="80" height="40" fill="#c33"/></svg>')
    (tmp_path / "x" / "copies.yaml").write_text(
        'intro: "Drawn by <models> & kept."\ncopies:\n  - {file: one, by: Model One, note: "Kept the *joke*."}\n')
    return ("x", {"title": "X", "alt": "X."}, tmp_path / "x.svg", tmp_path / "x.png")


def test_a_strips_copies_are_read_from_its_folder_and_a_strip_without_one_has_none(tmp_path):
    _with_copies(tmp_path)
    assert site.copies(tmp_path / "x") == ("Drawn by <models> & kept.", [("one", "Model One", "Kept the *joke*.")])
    assert site.copies(tmp_path / "y") == ("", []) and site.copies_section("y", tmp_path / "y", 1) == ""


def test_a_copys_size_is_read_from_a_root_tag_written_by_hand():
    assert site.copy_size('<?xml version="1.0"?>\n<svg viewBox="0 0 1216 1060"\n  height="1060px" xmlns="x"\n  width="1216">') == ("1216", "1060")
    with pytest.raises(SystemExit, match="no width and height"):
        site.copy_size('<svg viewBox="0 0 1 1" width="100%">')


def test_the_copies_part_of_a_page_labels_each_copy_and_gives_the_sizes(tmp_path):
    _with_copies(tmp_path)
    part = site.copies_section("x", tmp_path / "x", 166_203)
    assert part.startswith("## ") and "### Model One" in part and "&lt;models&gt; &amp; kept." in part
    assert "/examples/x/brief.md)" in part and "166 kB" in part and "[SVG](one.svg) · 0 kB" in part
    assert 'data="one.svg"' in part and "aspect-ratio: 80 / 40" in part and '<img src="one.png"' in part
    assert 'aria-label="The strip as drawn by Model One. Kept the *joke*."' in part


@needs_rsvg
def test_a_section_puts_a_strips_copies_under_it_with_a_png_of_each(tmp_path):
    item = _with_copies(tmp_path)
    site.write_section(tmp_path / "gallery", [item], site.strip_page, "Gallery", "Every strip.", site.strip_label)
    here = tmp_path / "gallery" / "x"
    assert (here / "one.svg").read_text() == (tmp_path / "x" / "one.svg").read_text()
    assert _png_size(here / "one.png") == (80, 40)
    page = (here / "index.md").read_text()
    assert page.index("[SVG](x.svg)") < page.index("## The same strip") < page.index("### Model One")


def test_the_real_strips_page_shows_its_four_copies_in_the_lists_order():
    part = site.copies_section("el-estilo-de", ROOT / "examples" / "el-estilo-de", 1)
    assert re.findall(r"^### (.+)$", part, re.M) == ["Claude Fable", "Claude Opus", "Claude Sonnet", "Claude Haiku"]
