"""A strip's copies drawn by AI models (examples/<strip>/): files comicspec did not draw, held to its output
rules and to the brief they were drawn from."""
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).parent.parent
FOLDERS = sorted(p.parent for p in (ROOT / "examples").glob("*/copies.yaml"))
COPIES = sorted(p for folder in FOLDERS for p in folder.glob("*.svg"))
SVG = "{http://www.w3.org/2000/svg}"
REFUSED = {"foreignObject", "script", "image", "a", "animate", "animateTransform", "animateMotion", "animateColor",
           "set"}
FETCH = re.compile(r"(?:url|src|image-set|image)\(\s*['\"]?(?!#)([^'\")\s]+)", re.I)   # what CSS can fetch with
FONTS = {"Kalam", "Comic Neue", "Bangers", "Fraunces", "Atkinson Hyperlegible Next"}   # the brief's list
SIZE = re.compile(r'`viewBox="0 0 (\d+) (\d+)"`, `width="\1"` and `height="\2"`')   # the brief's page size, as it says it


def page_size(brief: str) -> tuple[str, str]:
    """The width and height a brief's output rules give the page, as written there."""
    found = SIZE.search(brief)
    assert found, "the brief names no page size"
    return found[1], found[2]


def broken(svg: str, size: tuple[str, str]) -> list[str]:
    """What in `svg` breaks the brief's output rules, in words, for a page `size` (width, height) wide and high;
    empty for a file that keeps them."""
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as e:
        return [f"doesn't parse: {e}"]
    out = []
    if root.tag != f"{SVG}svg":
        return [f"its root is {root.tag}, not an SVG"]
    if (root.get("viewBox"), root.get("width"), root.get("height")) != (f"0 0 {size[0]} {size[1]}", *size):
        out.append("not the brief's page size")
    for el in root.iter():
        name = el.tag.removeprefix(SVG) if isinstance(el.tag, str) else "?"
        if name in REFUSED:
            out.append(f"a <{name}>")
        for key, value in el.attrib.items():
            key = key.rpartition("}")[2]
            if key.startswith("on"):
                out.append(f"an event handler, {key}")
            if key == "href" and not value.startswith("#"):
                out.append(f"a link to {value[:40]}")
            if key != "href" and (FETCH.search(value) or "\\" in value):   # a backslash can spell `url` in escapes
                out.append(f"{key} fetches {value[:40]}")
    styles = "".join("".join(el.itertext()) for el in root.iter(f"{SVG}style"))
    imports = re.findall(r"@import\s+(?:url\()?\s*['\"]?([^'\")\s]+)", styles, re.I)
    if len(imports) > 1 or set(FETCH.findall(styles)) - set(imports):
        out.append("more than one thing fetched in its styles")
    if "\\" in styles:
        out.append("a CSS escape in its styles")
    for url in imports:
        if not url.startswith("https://fonts.googleapis.com/"):
            out.append(f"an import from {url[:40]}")
        families = {f.split(":")[0].replace("+", " ") for f in re.findall(r"family=([^&]+)", url)}
        if families - FONTS:
            out.append(f"fonts outside the brief's list: {sorted(families - FONTS)}")
    if root.find(f"{SVG}title") is None or root.find(f"{SVG}desc") is None:
        out.append("no <title> or no <desc>")
    return out


PAGE = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1216 1060" width="1216" height="1060">'
        '<title>T</title><desc>D</desc>{}</svg>')
PAGE_SIZE = ("1216", "1060")   # PAGE's width and height


@pytest.mark.parametrize("inside, says", [
    ("<foreignObject/>", "a <foreignObject>"),
    ("<script>1</script>", "a <script>"),
    ('<image href="data:image/png;base64,AAAA"/>', "a <image>"),
    ('<a href="https://example.org"><rect/></a>', "a <a>"),
    ('<rect><animate attributeName="x" to="1" dur="1s"/></rect>', "a <animate>"),
    ('<rect onclick="x()"/>', "an event handler, onclick"),
    ('<rect fill="url(https://example.org/p.svg#a)"/>', "fill fetches"),
    ('<rect style="fill: url(\'https://example.org/p.svg#a\')"/>', "style fetches"),
    ('<rect style="fill: URL(https://example.org/p.svg#a)"/>', "style fetches"),
    ('<rect style="fill:u\\72l(https://x.org/a)"/>', "style fetches"),
    ('<rect style="background: image-set(\'https://example.org/a.png\' 1x)"/>', "style fetches"),
    ('<rect><animateColor attributeName="fill" to="red" dur="1s"/></rect>', "a <animateColor>"),
    ('<style>@IMPORT URL("https://example.org/a.css");</style>', "an import from"),
    ('<style>.a { background: image-set("https://example.org/a.png" 1x) }</style>', "more than one thing fetched"),
    ('<style>.a { fill: u\\72l(https://x.org/a) }</style>', "a CSS escape"),
    ('<style>@import url("https://example.org/a.css");</style>', "an import from"),
    ('<style>@import url("https://fonts.googleapis.com/css2?family=Lobster&amp;family=Kalam");</style>', "['Lobster']"),
    ('<style>@import url("https://fonts.googleapis.com/css2?family=Kalam"); @font-face { src: url(https://x.org/f.woff) }'
     '</style>', "more than one thing fetched"),
])
def test_the_check_names_each_way_a_copy_can_break_the_rules(inside, says):
    assert any(says in fault for fault in broken(PAGE.format(inside), PAGE_SIZE)), broken(PAGE.format(inside), PAGE_SIZE)


def test_the_check_passes_a_plain_page_and_refuses_one_that_is_not_a_page():
    fine = ('<style>@import url("https://fonts.googleapis.com/css2?family=Comic+Neue:ital,wght@0,700;1,700&amp;'
            'family=Kalam:wght@400;700&amp;display=swap");</style><defs><pattern id="p"/><clipPath id="c"/></defs>'
            '<rect fill="url(#p)" clip-path="url(#c)"/><use href="#p"/>')
    assert broken(PAGE.format(fine), PAGE_SIZE) == []
    assert broken("<svg", PAGE_SIZE) and broken("<html/>", PAGE_SIZE)
    assert "not the brief's page size" in broken(PAGE.format("").replace('width="1216"', 'width="800"'), PAGE_SIZE)
    assert "no <title> or no <desc>" in broken(PAGE.format("").replace("<desc>D</desc>", ""), PAGE_SIZE)


def test_there_are_copies_to_check():
    assert COPIES


@pytest.mark.parametrize("folder", FOLDERS, ids=lambda p: p.name)
def test_a_strips_copies_are_the_ones_its_list_names_beside_its_brief(folder):
    listed = yaml.safe_load((folder / "copies.yaml").read_text())
    assert sorted(c["file"] for c in listed["copies"]) == sorted(p.stem for p in folder.glob("*.svg"))
    assert all(str(c["by"]).strip() and str(c["note"]).strip() for c in listed["copies"]) and str(listed["intro"]).strip()
    assert (folder / "brief.md").is_file() and (ROOT / "specs" / f"{folder.name}.yaml").is_file()
    assert sorted(p.name for p in folder.iterdir()) == sorted(
        ["README.md", "brief.md", "copies.yaml"] + [f"{c['file']}.svg" for c in listed["copies"]])


def test_a_briefs_page_size_is_read_from_its_output_rules():
    assert page_size('- One standalone SVG file, with `viewBox="0 0 1216 1330"`, `width="1216"` and '
                     '`height="1330"`.') == ("1216", "1330")
    with pytest.raises(AssertionError, match="no page size"):
        page_size('`viewBox="0 0 1216 1330"`, `width="1216"` and `height="1060"`')


def test_the_check_holds_a_copy_to_the_size_it_is_given():
    tall = PAGE.format("").replace("0 0 1216 1060", "0 0 1216 1330").replace('height="1060"', 'height="1330"')
    assert broken(tall, ("1216", "1330")) == []
    assert "not the brief's page size" in broken(tall, PAGE_SIZE)


@pytest.mark.parametrize("copy", COPIES, ids=lambda p: str(p.relative_to(ROOT / "examples")))
def test_a_copy_keeps_the_output_rules(copy):
    assert broken(copy.read_text(), page_size((copy.parent / "brief.md").read_text())) == []
