"""Embedded artwork scans (ADR 0001): a public-domain scan vendored with its source and licence, embedded as a data
URI, and nothing a page draws reaching outside itself."""
import base64
import re
from pathlib import Path

import pytest

from comicspec import art
from comicspec.greatwave import greatwave

ROOT = Path(__file__).resolve().parents[1]
BAD = (float("nan"), float("inf"), True, None, "print")


def test_a_scan_is_embedded_as_a_data_uri():
    uri = art.scan("great-wave.jpg")
    assert uri.startswith("data:image/jpeg;base64,")
    assert base64.b64decode(uri.split(",", 1)[1]) == (art.ART / "great-wave.jpg").read_bytes()


@pytest.mark.parametrize("name", ["nope.jpg", "../art.py", "art/great-wave.jpg", "README.md", None, 1])
def test_only_a_vendored_scan_can_be_embedded(name):
    with pytest.raises(ValueError, match=r"^no artwork scan .*; there are great-wave\.jpg"):
        art.scan(name)


def test_every_scan_names_its_source_and_licence():
    readme = (art.ART / "README.md").read_text()
    for name in art.names():
        entry = readme.split(f"## {name}\n", 1)
        assert len(entry) == 2, f"{name} has no entry in art/README.md"
        body = entry[1].split("\n## ", 1)[0]
        assert "**Source:**" in body and "**Licence:**" in body and "**File:**" in body


def test_the_great_wave_scan_fills_the_print_frame():
    page = greatwave(source="scan")
    image = re.search(r'<image href="data:image/jpeg;base64,[^"]+" x="0" y="0" width="800" height="538"', page)
    assert image and page.startswith('<g transform="translate(-90.0 -37.5)">')
    assert "<path" not in page   # no redraw under it
    titled = greatwave(source="scan", title="BAJO")
    assert titled.index("<image") < titled.index("<text")   # the cartouche over the print's own


def test_the_drawn_wave_is_the_default():
    assert greatwave() == greatwave(source="drawn")
    assert "<image" not in greatwave()


@pytest.mark.parametrize("kw, msg", [
    *[({"source": bad}, f"source must be one of drawn, scan, not {bad!r}") for bad in BAD],
    ({"source": "scan", "fuji": False}, "fuji can't change a scan; use source: drawn"),
    ({"source": "scan", "boats": False, "seed": 3}, "boats, seed can't change a scan; use source: drawn"),
])
def test_the_great_wave_refuses_a_source_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^greatwave: {re.escape(msg)}"):
        greatwave(**kw)


@pytest.mark.parametrize("path", sorted((ROOT / "examples").glob("**/*.svg")) + sorted((ROOT / "examples").glob("*.html")),
                         ids=lambda p: p.name)
def test_no_example_reaches_outside_itself(path):
    page = path.read_text()
    assert not re.search(r'<image[^>]*href="(?!data:)', page)   # images only as data URIs
    assert "<foreignObject" not in page and "<script" not in page
