"""Every SVG and HTML file in examples/ is what the renderer draws today from its spec or cast file.

examples/<name>.svg and .html come from specs/<name>.yaml, and examples/cast/<name>.svg from the sheet of
cast/<name>.yaml. PNGs aren't compared: rsvg-convert and cairo draw them differently from one version to the next."""
from pathlib import Path

import pytest

from comicspec import load, to_html, to_svg
from comicspec.sheet import sheet_spec
from comicspec.spec import _read

ROOT = Path(__file__).parent.parent
EXAMPLES = sorted(p for p in (ROOT / "examples").rglob("*") if p.suffix in (".svg", ".html"))


def source(example):
    """The spec or cast file an example is drawn from, and the command that draws it."""
    rel = example.relative_to(ROOT)
    if example.parent.name == "cast":
        src = ROOT / "cast" / f"{example.stem}.yaml"
        return src, f".venv/bin/comicspec sheet {src.relative_to(ROOT)} -o {rel}"
    src = ROOT / "specs" / f"{example.stem}.yaml"
    return src, f".venv/bin/comicspec render {src.relative_to(ROOT)} -o {rel}"


def drawn(example):
    src, _ = source(example)
    spec = sheet_spec(src.stem, _read(src) or {}) if example.parent.name == "cast" else load(src)
    return to_svg(spec) if example.suffix == ".svg" else to_html(spec)


def test_there_are_examples_to_check():
    assert any(p.parent.name == "cast" for p in EXAMPLES) and any(p.suffix == ".html" for p in EXAMPLES)


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda p: str(p.relative_to(ROOT / "examples")))
def test_example_is_current(example):
    src, command = source(example)
    assert src.is_file(), f"{example.relative_to(ROOT)} has no source: expected {src.relative_to(ROOT)}"
    new, old = drawn(example), example.read_text(encoding="utf-8")
    if new != old:   # a whole page is too long for pytest's diff: say where it first differs
        at = next((i for i, (a, b) in enumerate(zip(new, old)) if a != b), min(len(new), len(old)))
        pytest.fail(f"{example.relative_to(ROOT)} is stale from character {at} ({old[at:at + 40]!r} is now "
                    f"{new[at:at + 40]!r}); re-render it, and its PNG, with: {command}", pytrace=False)
