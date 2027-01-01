"""`line: hatched` over a shape's gradient fill (`ink.py`): stroked where its tone is dark, bare where it is light."""
import random
import re

import pytest

from comicspec import to_svg
from comicspec.figure import HATCH_RAG, HATCH_W
from comicspec.geometry import INK
from comicspec.ink import BIG, DARK, GAP, MID, RAG, STEPS, THIN, Grade, graded_d, grades, hatch_defs, hatch_fills, tone
from comicspec.palette import PALETTES, PRINT_LINE, recoloured
from comicspec.shape import shape

PAPER, STONE = "#FFFFFF", "#333333"
DOWN, ACROSS = [0, 0, 0, 400], [0, 0, 600, 0]
WALL = [[0, 0], [600, 0], [600, 400], [0, 400]]


def linear(ends, *stops):
    return {"linear": ends, "stops": [list(s) for s in stops]}


def radial(*stops, at=(300, 200, 360)):
    return {"radial": list(at), "stops": [list(s) for s in stops]}


def art(fill, points=WALL, **keys):
    return shape(points=points, fill=fill, stroke="none", **keys)


def segments(svg):
    """The strokes laid over a shape, those of the first set and those of the set that crosses it."""
    found = re.search(r'<g clip-path="url\(#hs\w+\)"><path d="([^"]*)"', svg)
    n = r"(-?[\d.]+)"
    lines = [tuple(map(float, s)) for s in re.findall(rf"M{n} {n} L{n} {n}", found[1])] if found else []
    return [s for s in lines if s[3] < s[1]], [s for s in lines if s[3] > s[1]]


def the(svg):
    (grade,) = grades(svg).values()
    return grade


def along(s, n=20):
    x0, y0, x1, y1 = s
    return [(x0 + (x1 - x0)*i/n, y0 + (y1 - y0)*i/n) for i in range(n + 1)]


FADES = {"down": linear(DOWN, (0, PAPER), (1, STONE)), "across": linear(ACROSS, (0, PAPER), (1, STONE)),
         "aslant": linear([0, 0, 600, 400], (0, STONE), (.5, PAPER), (1, STONE)),
         "radial": radial((0, PAPER), (1, STONE))}


@pytest.mark.parametrize("k", [.5, 1, 1.85])
@pytest.mark.parametrize("name", FADES)
def test_a_gradient_is_stroked_where_it_is_dark_and_crossed_where_it_is_darkest(name, k):
    svg = art(FADES[name])
    grade, (single, crossing) = the(svg), segments(hatch_fills(svg, k))
    assert len(single) > 20 and len(crossing) > 5
    ragged = .03                                                             # a ragged end's 2.5 units, as tone
    for lines, below in ((single, THIN), (crossing, DARK)):
        assert max(grade.at(x, y) for s in lines for x, y in along(s)) < below + RAG + ragged
    # and nothing dark is left bare: a stroke passes within two gaps of every place well under the threshold
    gap = GAP/min(k, 1.5)
    for lines, below, way in ((single, THIN, 1), (crossing, DARK, -1)):
        for x in range(20, 600, 60):
            for y in range(20, 400, 40):
                if grade.at(x, y) < below - RAG - ragged:
                    assert any(abs((x + way*y) - (s[0] + way*s[1])) < 2*gap*2**.5
                               and min(s[0], s[2]) - 2*gap <= x <= max(s[0], s[2]) + 2*gap for s in lines), (x, y)


def test_the_light_changes_nothing_since_a_gradients_own_shading_shows_it():
    svg = art(FADES["down"])
    assert hatch_fills(svg, light="left") == hatch_fills(svg, light="right") == hatch_fills(svg)


@pytest.mark.parametrize("colour", ["#999999", "#C0453A", "#333333", "#F4EBD8", INK])
@pytest.mark.parametrize("light", ["left", "right"])
def test_a_gradient_of_one_colour_hatches_as_its_flat_fill_does(colour, light):
    flat, one = hatch_fills(art(colour), light=light), hatch_fills(art(linear(DOWN, (0, colour), (1, colour))), light=light)
    assert segments(one) == segments(flat)
    assert ("<g clip-path" in one) == (tone(colour) < MID and colour != INK)


@pytest.mark.parametrize("one, same", [("#999", "#999999"), ("#aaaaaa", "#AAAAAA")])
def test_one_colour_spelled_two_ways_is_still_one(one, same):
    assert segments(hatch_fills(art(linear(DOWN, (0, one), (1, same))))) == segments(hatch_fills(art(one)))


def test_a_see_through_gradient_of_one_colour_is_hatched_by_its_tone_over_white():
    faint = art(linear(DOWN, (0, STONE, .3), (1, STONE, .3)))
    assert hatch_fills(faint) == faint and tone(STONE) < DARK


@pytest.mark.parametrize("quiet", ["limits", "ends"])
def test_a_smooth_fades_strokes_end_raggedly_by_their_limits_and_by_their_ends(quiet):
    """With either source of it silenced, the other still shows."""
    class Pen(random.Random):
        def uniform(self, a, b):
            silent = b <= RAG if quiet == "limits" else a == -HATCH_RAG
            return 0.0 if silent else super().uniform(a, b)
    lines = re.findall(r"M([\d.]+) ([\d.]+) L", graded_d((0, 0, 600, 400), the(art(FADES["across"])), THIN, Pen(1), False, GAP))
    ends = [float(x) for x, y in lines if float(x) > 0 and float(y) < 400]   # each stroke's light end, inside the wall
    assert len(ends) > 20 and max(ends) - min(ends) > (HATCH_RAG/2 if quiet == "limits" else 40)


@pytest.mark.parametrize("top, foot", [("#C8C8C8", "#9C9C9C"), ("#F0F0F0", "#9C9C9C"), ("#EDE5B9", "#E07B45")])
def test_a_gradient_that_never_gets_as_dark_as_the_threshold_is_bare(top, foot):
    """Whether or not it starts above a flat fill's own, and with no stray stroke where it comes near."""
    assert THIN < tone(foot) < MID
    svg = art(linear(DOWN, (0, top), (1, foot)))
    assert hatch_fills(svg) == svg


def test_a_gradient_a_little_under_the_threshold_is_stroked_only_at_its_dark_end():
    svg = art(linear(DOWN, (0, "#C8C8C8"), (1, "#949494")))
    least = the(svg).least((0, 0, 600, 400))
    single, crossing = segments(hatch_fills(svg))
    assert THIN - RAG < least < THIN and single and not crossing
    assert max(the(svg).at(x, y) for s in single for x, y in along(s)) < 2*THIN - least + .01


def test_a_see_through_stop_counts_as_its_tone_over_white():
    shadow = lambda o: art(linear(ACROSS, (0, "#1E1B2E", 0), (1, "#1E1B2E", o)))
    assert the(shadow(.5)).at(0, 0) == 1 and the(shadow(.5)).at(600, 0) == pytest.approx(1 - (1 - tone("#1E1B2E"))/2)
    single, _ = segments(hatch_fills(shadow(.9)))
    assert single and min(s[0] for s in single) > 200                        # bare where it has faded out
    assert hatch_fills(shadow(.4)) == shadow(.4)                             # and a faint one all over


@pytest.mark.parametrize("fill", [FADES["down"], radial((0, PAPER), (1, STONE))], ids=["linear", "radial"])
@pytest.mark.parametrize("k", [.5, 1, 1.85])
@pytest.mark.parametrize("style", ["manga-bw", "noir", "cyberpunk"])
def test_no_stroke_pokes_out_of_the_dark_band_a_palette_steps_a_gradient_into(style, k, fill):
    svg = recoloured(art(fill), PALETTES[style])
    grade, (single, crossing) = the(svg), segments(hatch_fills(svg, k))
    assert len(single) > 20
    half = HATCH_W/2/k                                                       # as wide in the scene as it is drawn
    for s in single + crossing:
        for x, y in (s[:2], s[2:]):
            if not (0 < x < 600 and 0 < y < 400):                            # ended by the wall's own side, under its clip
                continue
            around = [(x + dx*half, y + dy*half) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            assert all(grade.at(*p) < THIN for p in around), (x, y)


def test_a_dark_band_too_thin_for_a_sample_grid_is_still_found():
    svg = art(linear(DOWN, (0, PAPER), (.5, PAPER), (.505, "#000000"), (.51, PAPER), (1, PAPER)))
    assert the(svg).least((0, 0, 600, 400)) < .05
    inside = art(radial((0, "#000000"), (.05, PAPER), (1, PAPER), at=(311, 207, 200)))
    assert the(inside).least((0, 0, 600, 400)) < .05                         # the centre lies within, no corner near it
    away = art(radial((0, "#000000"), (.2, PAPER), (1, PAPER), at=(-100, 200, 200)))
    assert the(away).least((0, 0, 600, 400)) > .9                            # and here outside, its dark never seen


def test_a_small_shape_takes_the_pattern_its_average_tone_would():
    small = [[0, 0], [BIG - 10, 0], [BIG - 10, 30], [0, 30]]
    fade = lambda a, b: hatch_fills(art(linear([0, 0, 0, 30], (0, a), (1, b)), small))
    assert "url(#hh1-" in fade("#888888", "#444444") and "url(#hh2-" in fade("#333333", "#111111")
    assert "#hh" not in fade(PAPER, "#444444") and hatch_defs(fade("#888888", "#444444")).count("<pattern") == 1


def test_a_see_through_shape_and_a_pattern_fill_stay_as_drawn():
    faint = art(FADES["down"], opacity=.5)
    check = art({"pattern": "check", "colours": ["#333333", "#555555"], "size": 12})
    assert hatch_fills(faint) == faint and hatch_fills(check) == check


def test_a_gradient_written_with_its_ends_in_one_place_is_its_last_stop():
    """`shape` refuses that, but two ends close enough are written alike."""
    svg = art(linear([0, 0, 0, 1e-200], (0, PAPER), (1, STONE)))
    assert the(svg).at(50, 50) == pytest.approx(tone(STONE)) and segments(hatch_fills(svg))[1]


def test_a_huge_shapes_strokes_read_the_gradient_in_no_more_than_so_many_steps(monkeypatch):
    reads, at = [], Grade.at
    monkeypatch.setattr(Grade, "at", lambda self, x, y: reads.append(1) or at(self, x, y))
    far = [[-2000, -2000], [2000, -2000], [2000, 2000], [-2000, 2000]]
    laid = 2*2*4000/(GAP*2**.5)                                              # about as many strokes as two sets lay
    hatch_fills(art(FADES["down"], far))
    assert len(reads) < 1.3*STEPS*laid


def test_a_hatched_panel_strokes_a_gradient_and_every_id_it_uses_is_defined():
    wall = {"type": "shape", "points": [[0, 40], [620, 40], [620, 420], [0, 420]],
            "fill": linear([0, 40, 0, 420], (0, "#F2EBD8"), (1, "#3A3630"))}
    page = lambda **k: to_svg({"title": "t", "alt": "t", "page": {"tiers": [{"h": 300, "panels": [{"w": 1}]}]},
                               "panels": [{"camera": [310, 230, .6], "background": {"type": "plain"}, "under": [wall], **k}]})
    svg = page(line="hatched")
    assert svg == page(line="hatched") and 'clip-path="url(#hs' in svg and 'clip-path="url(#hs' not in page()
    for style in ("colour", *PALETTES):
        drawn = page(line="hatched", style=style)
        assert {"colour": f'stroke="{INK}"', "ukiyo-e": f'stroke="{PRINT_LINE}"'}.get(style, "") in re.search(r'<g clip-path="url\(#hs.*?</g>', drawn)[0]
        assert set(re.findall(r"url\(#([^)]+)\)", drawn)) <= set(re.findall(r'id="([^"]+)"', drawn))
