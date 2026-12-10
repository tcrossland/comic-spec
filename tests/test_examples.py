"""Every SVG and HTML file in examples/ is what the renderer draws today from its spec or cast file.

examples/<name>.svg and .html come from specs/<name>.yaml, examples/<name>.mobile.svg from its `mobile:` layout,
and examples/cast/<name>.svg from the sheet of cast/<name>.yaml. PNGs aren't compared: rsvg-convert and cairo draw them differently from one version to the next.

The SVG's numbers are rounded to 0.1, so a value that lands on a rounding boundary can print one digit apart on
another platform's maths library. A page whose text matches and whose numbers differ by at most that last digit
counts as current."""
import re
from pathlib import Path

import pytest

from comicspec import load, to_html, to_svg
from comicspec.sheet import sheet_spec
from comicspec.spec import _read

ROOT = Path(__file__).parent.parent
# what comicspec draws: a strip's folder of copies drawn by AI models (examples/<strip>/) has no spec to be
# current with, and tests/test_copies.py holds those files to the output rules
EXAMPLES = sorted(p for p in (ROOT / "examples").rglob("*") if p.suffix in (".svg", ".html")
                  and p.parent.name in ("examples", "cast"))


def source(example):
    """The spec or cast file an example is drawn from, and the command that draws it."""
    rel = example.relative_to(ROOT)
    if example.parent.name == "cast":
        src = ROOT / "cast" / f"{example.stem}.yaml"
        return src, f".venv/bin/comicspec sheet {src.relative_to(ROOT)} -o {rel}"
    name, mobile = example.stem.removesuffix(".mobile"), example.stem.endswith(".mobile")
    src = ROOT / "specs" / f"{name}.yaml"
    return src, f".venv/bin/comicspec render {src.relative_to(ROOT)}{' --layout mobile' * mobile} -o {rel}"


def drawn(example):
    src, _ = source(example)
    spec = sheet_spec(src.stem, _read(src) or {}) if example.parent.name == "cast" else load(src)
    view = "mobile" if example.stem.endswith(".mobile") else "desktop"
    return to_svg(spec, view) if example.suffix == ".svg" else to_html(spec)


NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
COORD = re.compile(r"-?\d+\.\d")   # a coordinate, printed by geometry.f to one decimal place


def same_page(new, old):
    """Equal, or equal but for one-decimal numbers that differ by one in that decimal. Any other number (an
    integer, or an opacity or a width printed to two places) must match exactly."""
    if new == old:
        return True
    if NUMBER.split(new) != NUMBER.split(old):
        return False
    a, b = NUMBER.findall(new), NUMBER.findall(old)
    return len(a) == len(b) and all(
        x == y or (COORD.fullmatch(x) and COORD.fullmatch(y) and abs(float(x) - float(y)) <= .1 + 1e-9)
        for x, y in zip(a, b))


def test_a_last_digit_rounding_flip_still_counts_as_current():
    assert same_page('<path d="M0.8 -3"/>', '<path d="M0.7 -3"/>')
    assert not same_page('<path d="M0.9 -3"/>', '<path d="M0.7 -3"/>')
    assert not same_page('<path d="M0.7 -3" fill="red"/>', '<path d="M0.7 -3"/>')
    assert not same_page('<g opacity="0.55">', '<g opacity="0.60">')   # two places: exact
    assert not same_page('scale(1.15)', 'scale(1.25)') and not same_page('width="3"', 'width="2"')


def test_there_are_examples_to_check():
    assert any(p.parent.name == "cast" for p in EXAMPLES) and any(p.suffix == ".html" for p in EXAMPLES)
    assert any(p.stem.endswith(".mobile") for p in EXAMPLES)


def test_each_strip_with_a_mobile_layout_has_its_mobile_example():
    for spec in (ROOT / "specs").glob("*.yaml"):
        if (ROOT / "examples" / f"{spec.stem}.svg").is_file() and load(spec).get("mobile") is not None:
            assert (ROOT / "examples" / f"{spec.stem}.mobile.svg").is_file(), f"{spec.stem} has no mobile example"


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda p: str(p.relative_to(ROOT / "examples")))
def test_example_is_current(example):
    src, command = source(example)
    assert src.is_file(), f"{example.relative_to(ROOT)} has no source: expected {src.relative_to(ROOT)}"
    new, old = drawn(example), example.read_text()
    if not same_page(new, old):   # a whole page is too long for pytest's diff: say where it first differs
        at = next((i for i, (a, b) in enumerate(zip(new, old)) if a != b), min(len(new), len(old)))
        pytest.fail(f"{example.relative_to(ROOT)} is stale from character {at} ({old[at:at + 40]!r} is now "
                    f"{new[at:at + 40]!r}); re-render it, and its PNG, with: {command}", pytrace=False)


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda p: str(p.relative_to(ROOT / "examples")))
def test_an_example_defines_each_id_once_and_uses_none_it_lacks(example):
    """A clip or pattern named by what it holds is written by every figure that needs it: a page keeps one
    (`spec._once`), and a page with both layouts prefixes the mobile one's."""
    page = example.read_text()
    ids = re.findall(r'\sid="([^"]+)"', page)
    assert len(ids) == len(set(ids)), f"repeated: {sorted({i for i in ids if ids.count(i) > 1})[:5]}"
    assert set(re.findall(r"url\(#([^)]+)\)", page)) <= set(ids)
