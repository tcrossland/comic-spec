"""A panel's `line`: the line its figures and its scenery are drawn in, unless a figure names its own."""
import re

import pytest
import yaml

from comicspec import to_svg
from comicspec.figure import LINES
from comicspec.schema import build

STRIP = """
page: {width: 600, tiers: [{h: 300, panels: [{w: .5}, {w: .5}]}]}
panels:
  - camera: [310, 230, 1]
    background: {type: office}
    figures: [{x: 300, y: 330}]
    over: [{type: desk, x1: 150, x2: 440}]
  - camera: [310, 230, 1]
    background: {type: office}
    figures: [{x: 300, y: 330}]
    over: [{type: desk, x1: 150, x2: 440}]
"""


def strip(edit=lambda s: None):
    s = yaml.safe_load(STRIP)
    edit(s)
    return s


def one(svg, n):
    """Panel `n`'s markup: the page's panels are drawn in order, each in its own clipped group."""
    parts = svg.split('<g clip-path="url(#cp')
    assert len(parts) == 3, len(parts)
    # without a head's clip definitions: a page holds each once, in the first panel that draws that head
    return re.sub(r'<clipPath id="fr\w+">.*?</clipPath>', "", parts[n + 1])


def lined(line, **figure):
    def edit(s):
        s["panels"][0]["line"] = line
        s["panels"][0]["figures"][0].update(figure)
    return edit


def bare(line):
    """The first panel with its figure in `line` and its scenery left alone."""
    def edit(s): s["panels"][0]["figures"][0]["line"] = line
    return edit


def test_the_page_splits_into_its_panels():
    assert one(to_svg(strip()), 0) != "" and one(to_svg(strip()), 1) != ""


@pytest.mark.parametrize("line", ["ligne-claire", "hatched", "wobbly"])
def test_a_panels_line_draws_its_figures_in_it(line):
    plain, own = to_svg(strip()), to_svg(strip(bare(line)))
    assert own != plain
    scene_off = lambda s: (s["panels"][0].pop("background"), s["panels"][0].pop("over"))
    def panel(s): scene_off(s); s["panels"][0]["line"] = line
    def figure(s): scene_off(s); s["panels"][0]["figures"][0]["line"] = line
    assert to_svg(strip(panel)) == to_svg(strip(figure))     # with no scenery, the panel's line is the figure's own


@pytest.mark.parametrize("line", ["ligne-claire", "hatched"])
def test_a_panels_line_draws_its_scenery_in_it_and_the_next_panel_is_left(line):
    plain, both, figure = to_svg(strip()), to_svg(strip(lined(line))), to_svg(strip(bare(line)))
    assert one(both, 0) != one(figure, 0)                    # the scenery changed too
    assert one(both, 1) == one(plain, 1)


def test_hatched_scenery_under_a_panels_line_takes_the_panels_light():
    def lit(side):
        def edit(s): s["panels"][0].update(line="hatched", light=side)
        return edit
    assert to_svg(strip(lit("left"))) != to_svg(strip(lit("right")))


def test_a_figures_own_line_wins_over_its_panels():
    def scene_off(s): s["panels"][0].pop("background"); s["panels"][0].pop("over")
    def mixed(s): scene_off(s); s["panels"][0]["line"] = "hatched"; s["panels"][0]["figures"][0]["line"] = "clean"
    def clean(s): scene_off(s); s["panels"][0]["figures"][0]["line"] = "clean"
    assert to_svg(strip(mixed)) == to_svg(strip(clean))


def test_clean_and_null_on_a_panel_draw_as_no_line_does():
    plain = to_svg(strip())
    for line in ("clean", None):
        def edit(s): s["panels"][0]["line"] = line
        assert to_svg(strip(edit)) == plain


def test_an_ai_on_a_device_takes_no_line_from_its_panel():
    def cast(s): s["cast"] = {"c": {"kind": "ai", "device": "laptop", "x": 300, "y": 318}}; s["panels"][0]["figures"] = [{"who": "c"}]
    def lined_(s): cast(s); s["panels"][0]["line"] = "hatched"
    assert "hatched" not in to_svg(strip(lined_))            # drawn, not refused: an AI has no `line` key of its own


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), True, "sketchy", 3, ["hatched"]])
def test_a_panels_line_is_checked(bad):
    def edit(s): s["panels"][1]["line"] = bad
    with pytest.raises(ValueError, match=r"panel 2: line: no .*use one of clean, wobbly, ligne-claire, hatched"):
        to_svg(strip(edit))


def test_the_page_and_an_inset_take_no_line():
    def page(s): s["page"]["line"] = "hatched"
    def inset(s): s["panels"][0]["inset"] = {"at": "top-right", "w": .3, "h": .3, "camera": [310, 230, 1], "line": "hatched"}
    for edit in (page, inset):
        with pytest.raises(ValueError, match="line"):
            to_svg(strip(edit))


def test_the_schema_lists_a_panels_line():
    panel = build()[0]["properties"]["panels"]["items"]["properties"]
    assert all(repr(line) in str(panel["line"]) for line in LINES) and "null" in str(panel["line"])
