"""A figure's line, and the line a strip style gives its figures."""
import pytest
import yaml

from comicspec import figure, to_svg
from comicspec import spec as spec_module
from comicspec.cephalopod import cephalopod
from comicspec.figure import LINES
from comicspec.schema import build


@pytest.mark.parametrize("bad", ["sketchy", "Wobbly", "", float("nan"), float("inf"), True, False, 1, ["wobbly"]])
def test_a_line_a_figure_cannot_draw_is_refused(bad):
    for draw in (figure, cephalopod):
        with pytest.raises(ValueError, match=r"line: no .*; use one of clean, wobbly"):
            draw(line=bad)


def test_a_null_line_is_one_left_out():
    assert figure(line=None) == figure() == figure(line="clean")
    assert cephalopod(line=None) == cephalopod()


def test_the_schema_names_the_lines_a_figure_checks():
    assert '"line": {"enum": ' + __import__("json").dumps([*LINES, None]) in __import__("json").dumps(build()[0])


STRIP = """
page: {width: 400, tiers: [{h: 300, panels: [{w: 1}]}]}
cast:
  ana: {x: 150, y: 330}
  bea: {x: 300, y: 330, line: clean}
  mark: {kind: ai, x: 450, y: 300}
panels:
  - camera: [310, 230, 1]
    figures: [{who: ana}, {who: bea}, {who: mark}]
"""


def drawn(monkeypatch, lines, **page):
    monkeypatch.setattr(spec_module, "STYLE_LINES", frozendict(lines))
    strip = yaml.safe_load(STRIP)
    strip["page"].update(page)
    return to_svg(strip)


def test_a_style_gives_its_figures_a_line_unless_they_say(monkeypatch):
    plain = drawn(monkeypatch, {})
    assert plain.count('filter="url(#wobble)"') == 0
    assert drawn(monkeypatch, {"grey": "wobbly"}) == plain                     # another style's line
    grey = drawn(monkeypatch, {}, style="grey")
    styled = drawn(monkeypatch, {"grey": "wobbly"}, style="grey")
    assert styled != grey and styled.count('filter="url(#wobble)"') == 1       # ana takes it; bea said clean; not the AI


def test_no_style_sets_a_line_yet():
    assert not spec_module.STYLE_LINES and set(spec_module.STYLE_LINES) <= set(spec_module.STYLES)
