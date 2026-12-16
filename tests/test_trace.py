"""The artwork tracer, scripts/trace_art.py: outlines of a pixel mask, fitted with cubic Béziers."""
import concurrent.futures
import dataclasses
import functools
import hashlib
import importlib.util
import json
import math
import multiprocessing
import os
import random
import re
import shutil
import struct
import sys
import zlib
from pathlib import Path

import pytest

pytestmark = pytest.mark.slow   # the whole module: the tracer is a finished dev tool

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("trace_art", ROOT / "scripts" / "trace_art.py")
tracer = importlib.util.module_from_spec(_spec)
sys.modules["trace_art"] = tracer   # the dataclass in it looks its module up by name
_spec.loader.exec_module(tracer)


@pytest.fixture(autouse=True)
def fresh_workers(monkeypatch):
    """A run's workers start with the test's own environment. Linux's default, a fork server, keeps the one it
    was started with, so a later test's workers would run an earlier test's `$KENTO`."""
    spawned = functools.partial(concurrent.futures.ProcessPoolExecutor,
                                mp_context=multiprocessing.get_context("spawn"))
    monkeypatch.setattr(concurrent.futures, "ProcessPoolExecutor", spawned)


def mask(*rows: str) -> list[bytes]:
    """Rows of pixels from rows of text, `#` for a set pixel."""
    return [bytes(1 if ch == "#" else 0 for ch in row) for row in rows]


NUMBER = r"-?(?:\d++\.?\d*+|\.\d++)"   # possessive: no backtracking into a number


def disc(size: int, r: float, hole: float = 0) -> list[bytes]:
    c = size/2
    return [bytes(1 if hole <= math.hypot(x + .5 - c, y + .5 - c) <= r else 0 for x in range(size))
            for y in range(size)]


def flattened(curves, steps: int = 16) -> list[tuple[float, float]]:
    return [tracer.bezier(c, k/steps) for c in curves for k in range(steps)]


def test_a_pixel_square_is_one_clockwise_loop_round_its_corners():
    (loop,) = tracer.loops(mask("....", ".##.", ".##.", "...."), 1)
    assert set(loop) == {(1, 1), (2, 1), (3, 1), (3, 2), (3, 3), (2, 3), (1, 3), (1, 2)}
    assert tracer.area(loop) == 4   # clockwise on the page: the pixels are on its right


def test_a_patch_at_the_images_edge_is_closed_along_it():
    (loop,) = tracer.loops(mask("##", "##"), 1)
    assert tracer.area(loop) == 4


def test_a_hole_is_a_loop_of_its_own_running_the_other_way():
    patch, hole = sorted(tracer.loops(mask("#####", "#...#", "#...#", "#####"), 1), key=tracer.area, reverse=True)
    assert tracer.area(patch) == 20 and tracer.area(hole) == -6


def test_pixels_touching_at_a_corner_are_separate_loops():
    found = tracer.loops(mask("#.", ".#"), 1)
    assert sorted(tracer.area(loop) for loop in found) == [1, 1]


def test_holes_touching_at_a_corner_are_one_loop():
    found = tracer.loops(mask("####", "#.##", "##.#", "####"), 1)
    assert sorted(tracer.area(loop) for loop in found) == [-2, 16]


def test_loops_take_the_pixels_at_or_over_the_level():
    rows = [bytes([0, 1, 2]), bytes([0, 1, 2])]
    assert [tracer.area(loop) for loop in tracer.loops(rows, 1)] == [4]
    assert [tracer.area(loop) for loop in tracer.loops(rows, 2)] == [2]
    assert tracer.loops(rows, 3) == []


def loops_rescanning(rows, level: int) -> list[list[tuple[int, int]]]:
    """`loops` as it was, taking each loop's start by `next(iter(after))`: the reference for which loops it gives
    and in what order, on which every committed trace depends."""
    h, w = len(rows), len(rows[0]) if rows else 0
    after: dict[tuple[int, int], list[tuple[int, int]]] = {}
    blank = bytes(w)
    for y in range(h):
        row, up, down = rows[y], rows[y - 1] if y else blank, rows[y + 1] if y < h - 1 else blank
        for x in range(w):
            if row[x] < level:
                continue
            if up[x] < level:
                after.setdefault((x, y), []).append((x + 1, y))
            if down[x] < level:
                after.setdefault((x + 1, y + 1), []).append((x, y + 1))
            if x == 0 or row[x - 1] < level:
                after.setdefault((x, y + 1), []).append((x, y))
            if x == w - 1 or row[x + 1] < level:
                after.setdefault((x + 1, y), []).append((x + 1, y + 1))
    out = []
    while after:
        start = next(iter(after))
        ends = after[start]
        a, b = start, ends.pop()
        if not ends:
            del after[start]
        loop = [a]
        while b != start:
            loop.append(b)
            ends = after[b]
            if len(ends) == 1:
                c = ends[0]
                del after[b]
            else:
                dx, dy = b[0] - a[0], b[1] - a[1]
                c = max(ends, key=lambda e: dx*(e[1] - b[1]) - dy*(e[0] - b[0]))
                ends.remove(c)
            a, b = b, c
        out.append(loop)
    return out


def speckled(rng: random.Random, w: int, h: int) -> list[bytes]:
    """A grid of pixels valued 0 to 3, each at random."""
    return [bytes(rng.randrange(4) for _ in range(w)) for _ in range(h)]


@pytest.mark.parametrize("level", [1, 2, 3])
def test_loops_are_those_found_by_rescanning_the_corners_and_in_the_same_order(level):
    rng = random.Random(level)
    holes = meetings = 0
    for _ in range(500):
        rows = speckled(rng, rng.randint(1, 24), rng.randint(1, 24))
        found = tracer.loops(rows, level)
        assert found == loops_rescanning(rows, level)
        corners = [c for loop in found for c in loop]
        holes += any(tracer.area(loop) < 0 for loop in found)
        meetings += len(set(corners)) < len(corners)
    assert holes and meetings   # the grids do have holes, and patches that meet at a corner


def test_loops_are_those_found_by_rescanning_on_large_grids_of_many_loops():
    checks = [bytes(3*((x + y) % 2) for x in range(160)) for y in range(160)]   # every inner corner is a meeting
    for rows in (speckled(random.Random(0), 320, 240), checks):
        for level in (1, 2, 3):
            assert tracer.loops(rows, level) == loops_rescanning(rows, level)


def test_a_rectangle_keeps_its_four_corners():
    rows = mask(*["."*40] + ["....." + "#"*30 + "....."]*20 + ["."*40])
    (loop,) = tracer.loops(rows, 1)
    pts = tracer.midpoints(loop)
    at = [pts[i] for i in tracer.corners(pts)]
    assert len(at) == 4
    for corner in ((5, 1), (35, 1), (35, 21), (5, 21)):
        assert min(math.dist(corner, p) for p in at) <= 1
    curves = tracer.outline(loop, 1.0)
    assert tracer.area(flattened(curves)) == pytest.approx(600, rel=.02)


def test_a_disc_is_a_smooth_closed_path_of_few_curves():
    (loop,) = tracer.loops(disc(120, 50), 1)
    curves = tracer.outline(loop, 1.0)
    assert len(curves) <= 12
    assert all(a[3] == b[0] for a, b in zip(curves, [*curves[1:], curves[0]]))   # end to end, and closed
    assert tracer.area(flattened(curves)) == pytest.approx(math.pi*50**2, rel=.02)
    assert all(abs(math.hypot(x - 60, y - 60) - 50) < 1.5 for x, y in flattened(curves))


def test_a_ring_keeps_its_hole():
    d = tracer.trace(disc(120, 50, hole=20), 1, 1.0, 12)
    assert d.count("M") == 2 and d.count("z") == 2


def test_a_patch_under_the_least_area_is_left_out():
    rows = mask("##........", "##........", "..........", "....######", "....######", "....######")
    assert tracer.trace(rows, 1, 1.0, 4).count("M") == 2
    assert tracer.trace(rows, 1, 1.0, 5).count("M") == 1
    assert tracer.trace(rows, 1, 1.0, 19) == ""


def test_tracing_is_deterministic():
    rows = disc(90, 40, hole=12)
    assert tracer.trace(rows, 1, 1.5, 12) == tracer.trace(rows, 1, 1.5, 12)


def curves_in(d):
    """How many cubics a path draws: the numbers after each `c`, six to a curve."""
    return sum(len(re.findall(NUMBER, run))//6 for run in re.findall(r"c([^a-zA-Z]*)", d))


def test_a_looser_tolerance_takes_fewer_curves():
    rows = [bytes(1 if math.hypot(x - 100, (y - 60)*2) < 80 + 6*math.sin(x/5) else 0 for x in range(200))
            for y in range(120)]
    assert curves_in(tracer.trace(rows, 1, 4.0, 12)) < curves_in(tracer.trace(rows, 1, .7, 12))


def test_a_number_is_written_from_its_whole_units_exactly_however_large():
    assert [tracer._number(u, 1) for u in (0, 5, -5, 120, 123, -10)] == ["0", ".5", "-.5", "12", "12.3", "-1"]
    assert tracer._number(-123, 2) == "-1.23" and tracer._number(1, 3) == ".001" and tracer._number(12, 0) == "12"
    # past 2**53 a float can't hold a tenth: the units are worked in integers, as kento does
    assert tracer._number(10**17 + 1, 1) == "10000000000000000.1"
    assert tracer._number(-(2**60 + 7), 4) == "-115292150460684.6983"


def test_path_data_is_relative_scaled_and_rounded_without_drift():
    curves = [((0, 0), (1, 1), (2, 0), (3.3, 0)), ((3.3, 0), (4, 1), (3.3, 2), (3.3, 3.3)),
              ((3.3, 3.3), (2, 3.3), (1, 2), (0, 0))]
    assert tracer.path_data(curves, decimals=0) == "M0 0c1 1 2 0 3 0 1 1 0 2 0 3-1 0-2-1-3-3z"
    assert tracer.path_data(curves, 2, 2, decimals=0) == "M0 0c2 2 4 0 7 0 1 2 0 4 0 7-3 0-5-3-7-7z"
    assert tracer.path_data([((.26, -.5), (.5, 0), (10, 0), (12.5, .04))], decimals=1) == "M.3-.5c.2 .5 9.7 .5 12.2 .5z"


def test_a_segment_that_is_a_line_once_rounded_is_written_as_one():
    square = [((0, 0), (1, 0), (2, 0), (3, 0)), ((3, 0), (3, 0), (3, 4), (3, 4)), ((3, 4), (2, 4), (1, 4), (0, 4)),
              ((0, 4), (0, 3), (0, 1), (0, 0))]
    assert tracer.path_data(square, decimals=0) == "M0 0h3v4h-3v-4z"
    slanted = [((0, 0), (1, 2), (2, 4), (3, 6)), ((3, 6), (3, 6), (5, 5), (5, 5)), ((5, 5), (5, 5), (0, 0), (0, 0))]
    assert tracer.path_data(slanted, decimals=0) == "M0 0l3 6 2-1-5-5z"   # the letter once for the run
    # a control point off the chord by less than the rounding is on it once rounded
    assert tracer.path_data([((0, 0), (1, .04), (2, -.04), (3, 0)), ((3, 0), (2, 3), (1, 3), (0, 0))],
                            decimals=1) == "M0 0h3c-1 3-2 3-3 0z"


@pytest.mark.parametrize("cubic", [
    ((0, 0), (1, 1), (2, 0), (3, 0)),      # a control point off the chord
    ((0, 0), (-1, 0), (2, 0), (3, 0)),     # on its line, but behind the start: the curve doubles back
    ((0, 0), (2, 0), (1, 0), (3, 0)),      # on the chord, out of order
    ((0, 0), (1, 0), (4, 0), (3, 0)),      # past the end
    ((0, 0), (3, 1), (3, -1), (0, 0)),     # a loop back to its start
], ids=["off the chord", "behind the start", "out of order", "past the end", "a loop"])
def test_a_curve_that_only_looks_like_a_line_stays_a_curve(cubic):
    d = tracer.path_data([cubic, (cubic[3], (5, 5), (5, 6), cubic[0])], decimals=0)
    assert d.startswith("M0 0c") and curves_in(d) == 2


def test_a_segment_that_goes_nowhere_is_left_out_and_so_is_a_subpath_of_them():
    still = ((3, 0), (3, 0), (3, 0), (3, 0))
    assert tracer.path_data([((0, 0), (1, 1), (2, 0), (3, 0)), still, ((3, 0), (2, 3), (1, 3), (0, 0))],
                            decimals=0) == "M0 0c1 1 2 0 3 0-1 3-2 3-3 0z"
    assert tracer.path_data([((.1, .1), (.1, .1), (.2, .2), (.2, .2)), ((.2, .2), (.2, .2), (.1, .1), (.1, .1))],
                            decimals=0) == ""


def test_path_data_is_valid_svg_path_syntax():
    d = tracer.trace(disc(60, 25, hole=8), 1, 1.0, 12, .5, .5, 1)
    more = rf"(?: ?{NUMBER})"
    segments = rf"(?:c{more}{{6}}(?:{more}{{6}})*|l{more}{{2}}(?:{more}{{2}})*|[hv]{more}+)"
    assert re.fullmatch(rf"(?:M{NUMBER} ?{NUMBER}{segments}+z)+", d)
    assert not re.search(r"([clhv])[^a-zA-Z]*\1", d)   # no letter twice running


def test_a_ppm_is_read_and_anything_else_refused():
    assert tracer.read_ppm(b"P6\n2 1\n255\n" + bytes(range(6))) == (2, 1, bytes(range(6)))
    assert tracer.read_ppm(b"P6\n#\n# made by magick\n2 1\n255\n" + bytes(range(6))) == (2, 1, bytes(range(6)))
    for cut in (b"", b"P6 2 1", b"P6 2 1 255", b"P6\n#c", b"P6\n# c\n2"):
        with pytest.raises(ValueError, match="truncated netpbm header"):
            tracer.read_ppm(cut)
    with pytest.raises(ValueError, match="not an 8-bit binary PPM"):
        tracer.read_ppm(b"P3\n2 1\n255\n0 0 0 0 0 0")


def test_pixels_are_labelled_by_their_colour_and_a_stray_colour_refused():
    pixels = bytes.fromhex("FFFFFF" "000000" "000000" "FFFFFF")
    assert tracer.labels(2, 2, pixels, ["#FFFFFF", "#000000"]) == [bytearray([0, 1]), bytearray([1, 0])]
    with pytest.raises(ValueError, match="#000000 isn't in the palette"):
        tracer.labels(2, 2, pixels, ["#FFFFFF"])


def test_a_colour_in_oklab_is_where_that_space_puts_it():
    white, black = bytes.fromhex("FFFFFF"), bytes.fromhex("000000")
    assert tracer.in_oklab(white) == pytest.approx((1, 0, 0), abs=1e-3) and tracer.in_oklab(black) == pytest.approx((0, 0, 0))
    assert tracer.in_oklab(bytes.fromhex("FF0000")) == pytest.approx((.628, .225, .126), abs=2e-3)


def test_the_nearest_ink_is_found_exactly_in_oklab():
    # a spring green between a lime and a deeper green: nearer the deeper by sRGB's numbers (63 against 181),
    # nearer the lime in Oklab (0.074 against 0.181)
    spring, inks = bytes.fromhex("00FF80"), ["#80FF00", "#00C080"]
    pixels = spring + bytes.fromhex("00C080") + bytes.fromhex("80FF00") + spring
    assert tracer.nearest(2, 2, pixels, inks) == [bytearray([0, 1]), bytearray([0, 0])]
    assert tracer.nearest(1, 1, bytes.fromhex("808080"), ["#808080", "#808080"]) == [bytearray([0])]   # a tie


def test_blocks_are_laid_paper_first_then_light_to_dark():
    order = tracer.by_darkness((("paper", "#808080"), ("deep", "#000000"), ("pale", "#EEEEEE"), ("mid", "#555555")))
    assert [name for name, _ in order] == ["paper", "pale", "mid", "deep"]


def test_a_mask_is_kept_only_over_the_blocks_allowed_under_it():
    flecks = [bytearray([1, 1, 1, 1]), bytearray([1, 1, 1, 1])]
    under = [bytes([0, 2])]   # half the resolution: one block per two pixels
    assert tracer.kept_over(flecks, under, {2}) == [bytearray([0, 0, 1, 1]), bytearray([0, 0, 1, 1])]


def test_an_original_with_the_wrong_hash_is_refused(tmp_path):
    fake = tmp_path / "DP130155.jpg"
    fake.write_bytes(b"not the print")
    with pytest.raises(SystemExit, match="isn't great-wave's original: its SHA-256 is"):
        tracer.source(tracer.ARTWORKS["great-wave"], fake, tmp_path)


def test_each_artworks_original_is_the_one_its_readme_entry_names():
    readme = (tracer.ART / "README.md").read_text()
    for art in tracer.ARTWORKS.values():
        assert art.url in readme and art.sha256 in readme
        names = [name for name, _ in art.palette]
        assert len(set(names)) == len(names) and not {"line", "spray"} & set(names)
        assert set(art.only) <= set(names) and set(art.spray_over) <= set(names)


def small(**kw):
    """A small artwork worked at 1,000 pixels, where a thousandth of the width is a pixel: its sizes read as pixels."""
    return tracer.Artwork(name="disc", kind="print", url="", sha256="", frame=(120, 120), palette=(("paper", "#FFFFFF"), ("ink", "#000000")),
                          **{"grid": 1, "fills_width": 1000, "key_width": 1000, **kw})


def wobbly() -> "tracer.Pixels":
    rows = tuple(bytes(1 if math.hypot(x - 60, y - 60) < 45 + 5*math.sin(math.atan2(y - 60, x - 60)*9) else 0
                       for x in range(120)) for y in range(120))
    return tracer.Pixels((("paper", "#FFFFFF"), ("ink", "#000000")), rows)


def test_layers_are_the_paper_then_each_block_and_a_line_only_if_the_work_has_one():
    px = wobbly()
    plain = tracer.layers(small(), px)
    assert [v["name"] for v in plain] == ["paper", "ink"] and plain[0]["d"] == "M0 0h120v120h-120z"
    masked = tracer.Pixels(px.order, px.blocks, (("line", px.blocks),))
    lined = tracer.layers(small(line="#111111"), masked)
    assert [(v["name"], v["fill"]) for v in lined] == [("paper", "#FFFFFF"), ("ink", "#000000"), ("line", "#111111")]
    assert [v["name"] for v in tracer.layers(small(), masked)] == ["paper", "ink"]   # a mask with no ink draws nothing


def test_layers_over_the_blocks_are_laid_in_the_lists_order_whatever_order_their_masks_come_in():
    px = wobbly()
    both = tracer.Pixels(px.order, px.blocks, (("spray", px.blocks), ("line", px.blocks)))
    drawn = tracer.layers(small(line="#111111", spray="#EEEEEE"), both)
    assert [v["name"] for v in drawn][2:] == [over.name for over in tracer.OVERS] == ["line", "spray"]


def test_each_layer_over_the_blocks_names_settings_and_sizes_there_are():
    settings = {f.name for f in dataclasses.fields(tracer.Artwork)}
    for over in tracer.OVERS:
        assert over.ink in settings and {over.tolerance, over.min_area} <= tracer.SIZED, over.name
        assert over.picture.endswith(".ppm")
    assert len({over.name for over in tracer.OVERS}) == len(tracer.OVERS)
    assert len({over.picture for over in tracer.OVERS}) == len(tracer.OVERS)


def test_pixels_hold_a_mask_only_for_a_layer_the_artwork_has_an_ink_for(monkeypatch):
    grid = [bytearray([0, 1]), bytearray([1, 0])]
    order = [("paper", "#FFFFFF"), ("ink", "#000000")]
    monkeypatch.setattr(tracer, "quantise", lambda art, source: (order, grid))
    monkeypatch.setattr(tracer, "key", lambda art, source, light=False: [bytearray([1, 1]), bytearray([int(light), 0])])
    here = Path("unread")
    assert tracer.pixels(small(), here).masks == ()
    lined = tracer.pixels(small(line="#111111"), here)
    assert lined.masks == (("line", (b"\x01\x01", b"\x00\x00")),) and lined.mask("spray") is None
    sprayed = tracer.pixels(small(line="#111111", spray="#EEEEEE", spray_over=("ink",)), here)
    assert [name for name, _ in sprayed.masks] == ["line", "spray"]
    assert sprayed.mask("spray") == (b"\x00\x01", b"\x01\x00")   # the light pixels, kept where the ink is under them


def test_a_level_of_detail_is_the_artwork_with_that_levels_settings():
    art = small(levels={"low": dict(tolerance=4, grid=1), "high": dict(tolerance=1, grid=2)})
    assert tracer.at_level(art, "low").tolerance == 4 and tracer.at_level(art, "high").grid == 2
    assert tracer.at_level(art, "high").min_area == art.min_area
    for work in tracer.ARTWORKS.values():
        assert tuple(work.levels) == tracer.LEVELS


def test_coarser_loosens_curves_and_drops_bigger_patches():
    art = tracer.coarser(small(tolerance=1, min_area=10), 2)
    assert art.coarseness == 2 and (art.tolerance, art.min_area) == (1, 10)   # the settings stay; what comes of them loosens
    assert (tracer.sizes(art).tolerance, tracer.sizes(art).min_area) == (2, 40)
    assert tracer.sizes(tracer.coarser(art, 1.5)).tolerance == 3              # and again, on top
    assert len(tracer.document(art, wobbly())) < len(tracer.document(small(tolerance=1, min_area=10), wobbly()))


def test_a_budget_gets_the_finest_trace_that_fits_it():
    art, px = small(tolerance=.5), wobbly()
    full = tracer.document(art, px)
    assert tracer.within(art, px, len(full)) == (full, 1.0)
    text, by = tracer.within(art, px, len(full)*2//3)
    assert len(text) <= len(full)*2//3 and 1 < by <= 8
    assert len(tracer.document(tracer.coarser(art, by/1.4), px)) > len(full)*2//3 or by < 1.4
    with pytest.raises(SystemExit, match="can't be traced in 40 bytes"):
        tracer.within(art, px, 40)


def test_a_level_may_weigh_what_every_artwork_may_or_what_its_entry_says():
    assert [tracer.budget(small(), level) for level in tracer.LEVELS] == [110_000, 130_000, 200_000, 280_000]
    own = small(budgets={"high": 330.5})
    assert (tracer.budget(own, "high"), tracer.budget(own, "low")) == (330_500, 130_000)
    for art in tracer.ARTWORKS.values():   # and the levels of the artworks traced are in step, coarser as they get rougher
        by = [tracer.at_level(art, level).coarseness for level in tracer.LEVELS]
        assert by == sorted(by, reverse=True) and len(set(by)) == 4
        assert [tracer.at_level(art, level).grid for level in tracer.LEVELS] == [1, 1, 2, 2]


def levels_found(art, px, structure=len):
    return {f.level: f for f in tracer.found_levels(art, px, structure)}


def test_levels_found_step_down_from_high_which_stays_where_it_is_when_finer_gains_nothing():
    art, px = small(tolerance=.5), wobbly()
    found = tracer.found_levels(art, px, lambda text: .1)   # every trace scores the same: finer isn't better
    assert [f.level for f in found] == list(tracer.LEVELS)
    assert [f.coarseness for f in found] == [4.2, 2, 1.4, 1] and [f.grid for f in found] == [1, 1, 2, 2]
    assert found[-1].size == len(tracer.document(dataclasses.replace(art, grid=2), px))
    assert found[-1].structure == .1 and all(f.structure is None for f in found[:-1])


def test_high_goes_finer_only_when_the_finer_trace_is_better_by_more_than_the_bar():
    art, px = small(tolerance=2), wobbly()
    worse = lambda gain: lambda text: gain*len(text)**-1   # a longer trace scores lower, which is better
    longest = len(tracer.document(tracer.coarser(dataclasses.replace(art, grid=2), .25), px))
    shortest = len(tracer.document(dataclasses.replace(art, grid=2), px))
    assert longest > shortest
    gain = 1/(1/shortest - 1/longest)   # the score falls by `gain` times this from coarseness 1 to .25
    assert levels_found(art, px, worse(gain*tracer.STRUCTURE_BAR*.9))["high"].coarseness == 1
    finer = levels_found(art, px, worse(gain*tracer.STRUCTURE_BAR*1.1))
    assert finer["high"].coarseness == .25 and finer["high"].size == longest
    assert [finer[level].coarseness for level in ("rough", "low", "medium")] == [1.05, .5, .35]   # each its step from it


def test_a_level_over_its_budget_is_coarsened_until_it_fits():
    px = wobbly()
    plain = small(tolerance=.5)
    full = {f.level: f.size for f in tracer.found_levels(plain, px, lambda text: .1)}
    tight = dataclasses.replace(plain, budgets={"high": full["high"]*.8/1000, "low": full["low"]*.8/1000})
    found = levels_found(tight, px, lambda text: .1)
    assert found["high"].coarseness > 1 and found["high"].size <= tracer.budget(tight, "high")
    assert found["medium"].coarseness == tracer._up(1.4*found["high"].coarseness)   # in step with the `high` found
    assert found["low"].size <= tracer.budget(tight, "low")
    assert found["low"].coarseness >= tracer._up(2*found["high"].coarseness)
    with pytest.raises(SystemExit, match="can't be traced in"):
        tracer.found_levels(dataclasses.replace(plain, budgets={"rough": .04}), px, lambda text: .1)


def test_a_level_whose_rounded_coarseness_is_over_its_budget_is_stepped_up_until_it_fits(monkeypatch):
    px = wobbly()
    plain = small(tolerance=.5)
    full = {f.level: f.size for f in tracer.found_levels(plain, px, lambda text: .1)}
    tight = dataclasses.replace(plain, budgets={"low": full["low"]*.8/1000})
    fair = levels_found(tight, px, lambda text: .1)["low"]
    size = lambda by: len(tracer.document(dataclasses.replace(tight, grid=1, coarseness=by), px))
    over = next(by for by in (round(fair.coarseness - n/100, 2) for n in range(1, 90)) if size(by) > tracer.budget(tight, "low"))
    monkeypatch.setattr(tracer, "within", lambda art, px, budget, **kw: ("", over/2))   # a fit a little too fine
    found = levels_found(tight, px, lambda text: .1)["low"]
    assert found.size <= tracer.budget(tight, "low") and over < found.coarseness <= fair.coarseness
    # with `within` still the stand-in, this is the stepping itself giving up after a hundred steps
    with pytest.raises(SystemExit, match="disc's low can't be traced in 40 bytes: at .* times as coarse it is still"):
        tracer.found_levels(dataclasses.replace(plain, budgets={"low": .04}), px, lambda text: .1)


def test_every_committed_trace_weighs_what_its_level_may():
    for art in tracer.ARTWORKS.values():
        for level in tracer.LEVELS:
            text = tracer.committed(tracer.target(art, level))
            assert text is not None and len(text.encode()) <= tracer.budget(art, level), f"{art.name} {level}: run --levels"


def test_a_coarseness_found_is_rounded_up_so_the_trace_still_fits():
    assert [tracer._up(v) for v in (1, 1.234, 1.2301, 2.3, .92)] == [1, 1.24, 1.24, 2.3, .92]


def test_the_levels_found_are_written_as_an_entry_writes_them():
    found = [tracer.Found("low", 2.86, 1, 129_871), tracer.Found("high", 1.24, 2, 276_004, .1051)]
    assert tracer.levels_block(found) == ('levels={\n'
                                          '    "low": dict(grid=1, coarseness=2.86),   # 129,871 bytes\n'
                                          '    "high": dict(grid=2, coarseness=1.24),   # 276,004 bytes, structure 0.1051\n'
                                          '},')


def test_an_original_that_isnt_published_must_be_given(tmp_path):
    with pytest.raises(SystemExit, match="pop-mona's original isn't published: give its file with --source"):
        tracer.source(tracer.ARTWORKS["pop-mona"], None, tmp_path)


def test_a_photograph_is_pulled_square_levelled_and_resaturated_before_it_is_traced(tmp_path):
    src = tmp_path / "photo.jpg"
    assert tracer.rectify(small(), src) == [str(src)]
    art = small(capture=tracer.Capture(corners=((10, 20), (110, 20), (112, 140), (8, 142)), levelled=(14, 90),
                                       saturation=135))
    assert tracer.rectify(art, src) == [
        str(src), "-virtual-pixel", "edge", "-distort", "Perspective",
        "10,20 0,0  110,20 100,0  112,140 100,100  8,142 0,100", "-crop", "100x100+0+0", "+repage",
        "-level", "14%,90%", "-modulate", "100,135"]


def test_a_photographs_noise_is_taken_out_before_it_is_lifted_and_left_in_what_a_trace_is_scored_against(tmp_path, monkeypatch):
    src = tmp_path / "photo.jpg"
    art = small(capture=tracer.Capture(levelled=(2, 80), saturation=140, denoise=2.5))
    assert tracer.rectify(art, src) == [str(src), "-wavelet-denoise", "2.5%", "-level", "2%,80%", "-modulate", "100,140"]
    assert "-wavelet-denoise" not in tracer.rectify(small(capture=tracer.Capture(levelled=(2, 80))), src)   # 0 is none
    ran = []
    monkeypatch.setattr(tracer, "magick", lambda *args, **kw: ran.append(args) or b"")
    tracer.reference(art, src, tmp_path / "reference.png")
    assert "-wavelet-denoise" not in ran[0] and "-level" in ran[0]   # scored against the picture, noise and all


def test_a_region_is_cropped_out_of_the_original_before_anything_else(tmp_path):
    src = tmp_path / "triptych.jpg"
    assert tracer.rectify(small(region=(100, 20, 400, 520)), src) == [str(src), "-crop", "300x500+100+20", "+repage"]
    art = small(region=(100, 20, 400, 520),
                capture=tracer.Capture(corners=((0, 0), (100, 0), (100, 100), (0, 100)), levelled=(5, 95)))
    assert tracer.rectify(art, src)[:5] == [str(src), "-crop", "300x500+100+20", "+repage", "-virtual-pixel"]
    assert tracer.rectify(art, src)[-2:] == ["-level", "5%,95%"]


def test_a_survey_is_each_colour_with_its_share_from_light_to_dark():
    pixels = bytes.fromhex("102030" "FFFFFF" "808080" "FFFFFF")
    assert tracer.survey(pixels) == [("#FFFFFF", .5), ("#808080", .25), ("#102030", .25)]
    assert tracer.survey(b"") == []


def test_a_source_is_a_path_and_one_magick_could_misread_is_copied_under_a_plain_name(tmp_path):
    art = dataclasses.replace(small(), sha256=hashlib.sha256(b"a print").hexdigest())
    cache = tmp_path / "cache"
    cache.mkdir()
    plain = tmp_path / "print.jpg"
    plain.write_bytes(b"a print")
    assert tracer.source(art, plain, cache) == plain.resolve() or not set(str(plain.resolve())) <= tracer.PLAIN
    for name in ("msl:print.jpg", "print[0].jpg", "print%d.jpg", "@print.jpg"):
        odd = tmp_path / name
        odd.write_bytes(b"a print")
        copy = tracer.source(art, odd, cache)
        assert copy.parent == cache and copy.name == art.sha256[:16] + ".jpg" and copy.read_bytes() == b"a print"
    with pytest.raises(SystemExit, match="isn't a file: --source takes the original's path"):
        tracer.source(art, tmp_path / "msl:nothing.jpg", cache)
    with pytest.raises(SystemExit, match="isn't a file"):
        tracer.source(art, tmp_path, cache)


def test_rows_of_colour_indices_are_written_as_a_ppm_that_reads_back():
    data = tracer.ppm([bytes([0, 1]), bytes([1, 0])], ["#FFFFFF", "#102030"])
    assert tracer.read_ppm(data) == (2, 2, bytes.fromhex("FFFFFF" "102030" "102030" "FFFFFF"))


def test_a_trace_is_drawn_as_a_standalone_svg_of_its_layers():
    text = tracer.document(small(), wobbly())
    drawn = tracer.svg(text)
    assert drawn.startswith('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120"><path d="M0 0h120v120h-120z"')
    assert drawn.count("<path") == 2 and drawn.count('fill-rule="evenodd"') == 2 and "<script" not in drawn


def test_the_stages_pictures_are_the_blocks_the_line_and_each_level_there_is():
    px = wobbly()
    art = small(levels={"rough": dict(tolerance=6), "high": dict(tolerance=1)})
    plain = tracer.pictures(art, px)
    assert list(plain) == ["2-quantise.ppm", "4-rough.svg", "4-high.svg"]
    assert tracer.read_ppm(plain["2-quantise.ppm"])[:2] == (120, 120)
    assert len(plain["4-rough.svg"]) < len(plain["4-high.svg"])
    lined = tracer.pictures(dataclasses.replace(art, line="#111111", spray="#FFFFFF"),
                            tracer.Pixels(px.order, px.blocks, (("line", px.blocks), ("spray", px.blocks))))
    assert list(lined) == ["2-quantise.ppm", "3-key.ppm", "3-spray.ppm", "4-rough.svg", "4-high.svg"]
    assert set(tracer.read_ppm(lined["3-key.ppm"])[2]) == {0, 255}


def test_a_check_says_which_committed_files_a_fresh_trace_matches(tmp_path, monkeypatch):
    monkeypatch.setattr(tracer, "ART", tmp_path)
    art = small(levels={level: dict(tolerance=1 + i) for i, level in enumerate(tracer.LEVELS)})
    px = wobbly()
    assert [far for _, far in tracer.check(art, px)] == [None]*4
    for level in tracer.LEVELS[:2]:
        assert tracer.write(tracer.target(art, level), tracer.document(tracer.at_level(art, level), px))
    assert tracer.write(tracer.target(art, "high"), "{}\n") and not tracer.write(tracer.target(art, "high"), "{}\n")
    assert [(path.name, far) for path, far in tracer.check(art, px)] == [
        ("disc.rough.trace.json.gz", 0), ("disc.low.trace.json.gz", 0), ("disc.medium.trace.json.gz", None),
        ("disc.high.trace.json.gz", None)]


def trace_text(*layers, frame=(100, 80)):
    """A trace's JSON text with these (name, fill, path data) layers."""
    return json.dumps({"width": frame[0], "height": frame[1],
                       "layers": [dict(name=n, fill=c, d=d) for n, c, d in layers]}) + "\n"


PAPER = "M0 0H100V80H0Z"     # one sub-path, 14 characters
PATCH = "M0 0L9 0L9 9Z"      # one sub-path, 13 characters
SEA = PATCH*40


def test_a_trace_is_no_distance_from_itself_and_some_from_any_other_text():
    old = trace_text(("paper", "#FFFFFF", PAPER), ("sea", "#224466", SEA))
    assert tracer.apart(old, old) == 0
    moved = trace_text(("paper", "#FFFFFF", PAPER), ("sea", "#224466", SEA.replace("9 9", "8 8")))
    assert 0 < tracer.apart(old, moved) < 1e-9   # the same sizes and counts, but not the same text
    assert tracer.verdict(tracer.apart(old, moved)) == "close to a fresh trace: the same sizes, other coordinates"


def test_how_far_apart_two_traces_are_is_the_larger_share_of_path_data_or_sub_paths_that_differs():
    size, paths = len(PAPER) + len(SEA), 41
    old = trace_text(("paper", "#FFFFFF", PAPER), ("sea", "#224466", SEA))
    # a patch dropped: one sub-path of 41 is a larger share than its 13 characters
    lost = trace_text(("paper", "#FFFFFF", PAPER), ("sea", "#224466", SEA[len(PATCH):]))
    assert tracer.apart(old, lost) == pytest.approx(1/paths) and 1/paths > len(PATCH)/size
    # an edge that takes more points: no sub-path more, so the characters are the share
    longer = trace_text(("paper", "#FFFFFF", PAPER), ("sea", "#224466", SEA + "L5 5"*10))
    assert tracer.apart(old, longer) == pytest.approx(40/size)
    # layers that differ in opposite directions don't cancel
    both = trace_text(("paper", "#FFFFFF", PAPER[:-1] + "L5 5"*10 + "Z"), ("sea", "#224466", SEA[:-41] + "Z"))
    assert tracer.apart(old, both) == pytest.approx(80/size)
    assert tracer.verdict(.0042) == "close to a fresh trace: 0.42% apart"
    assert tracer.verdict(.031) == "differs from a fresh trace: 3.10% apart"


@pytest.mark.parametrize("other", [
    trace_text(("paper", "#FFFFFF", PAPER), ("sea", "#224466", SEA), frame=(100, 81)),
    trace_text(("paper", "#FFFFFF", PAPER), ("sea", "#224467", SEA)),
    trace_text(("paper", "#FFFFFF", PAPER), ("sky", "#224466", SEA)),
    trace_text(("sea", "#224466", SEA), ("paper", "#FFFFFF", PAPER)),
    trace_text(("paper", "#FFFFFF", PAPER)),
    '{"version":2,' + trace_text(("paper", "#FFFFFF", PAPER), ("sea", "#224466", SEA))[1:],   # a later file's layers
    "{}\n", "[1, 2]\n", "not json", '{"width": 100, "height": 80, "layers": [3]}\n', None,
])
def test_traces_of_another_frame_or_other_inks_and_files_that_arent_traces_have_no_distance(other):
    old = trace_text(("paper", "#FFFFFF", PAPER), ("sea", "#224466", SEA))
    assert tracer.apart(other, old) is None
    assert tracer.verdict(None) == "differs from a fresh trace: not the same version, frame and inks"


def test_a_file_that_says_it_is_version_1_is_as_far_as_one_that_says_nothing():
    old = trace_text(("paper", "#FFFFFF", PAPER), ("sea", "#224466", SEA))
    assert 0 < tracer.apart('{"version":1,' + old[1:], old) < 1e-9   # other text, the same layers


def test_a_fresh_trace_says_no_version_so_it_is_version_1():
    assert set(json.loads(tracer.document(small(), wobbly()))) == {"width", "height", "layers"}


def test_a_check_passes_a_trace_that_is_close_and_fails_one_that_isnt(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(tracer, "ART", tmp_path)
    art = small(levels={level: dict(tolerance=1 + i) for i, level in enumerate(tracer.LEVELS)})
    px = wobbly()
    monkeypatch.setitem(tracer.ARTWORKS, art.name, art)
    monkeypatch.setattr(tracer, "source", lambda *a: tmp_path)
    monkeypatch.setattr(tracer, "pixels", lambda *a, **kw: px)
    for level in tracer.LEVELS:
        tracer.write(tracer.target(art, level), tracer.document(tracer.at_level(art, level), px))
    assert tracer.main([art.name, "--check"]) == 0
    assert capsys.readouterr().out.count("up to date") == 4
    # another build's trace: the same layers, a little more path data in one of them
    high = json.loads(tracer.document(tracer.at_level(art, "high"), px))
    size = sum(len(layer["d"]) for layer in high["layers"])
    high["layers"][-1]["d"] += "L1 1"*max(1, round(.01*size/4))
    tracer.write(tracer.target(art, "high"), json.dumps(high) + "\n")
    assert tracer.main([art.name, "--check"]) == 0
    assert re.search(r"disc\.high\.trace\.json\.gz: close to a fresh trace: [01]\.\d\d% apart", capsys.readouterr().out)
    high["layers"][-1]["d"] += "L1 1"*round(.05*size/4)
    tracer.write(tracer.target(art, "high"), json.dumps(high) + "\n")
    assert tracer.main([art.name, "--check"]) == 1
    assert "disc.high.trace.json.gz: differs from a fresh trace: " in capsys.readouterr().out


def test_with_kentos_pixels_a_check_passes_only_the_same_text(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(tracer, "ART", tmp_path)
    art = small(levels={level: dict(tolerance=1 + i) for i, level in enumerate(tracer.LEVELS)})
    px = wobbly()
    monkeypatch.setitem(tracer.ARTWORKS, art.name, art)
    monkeypatch.setattr(tracer, "source", lambda *a: tmp_path)
    monkeypatch.setattr(tracer, "pixels", lambda *a, **kw: px)
    for level in tracer.LEVELS:
        tracer.write(tracer.target(art, level), tracer.document(tracer.at_level(art, level), px))
    assert tracer.main([art.name, "--check", "--pixels", "kento"]) == 0
    assert capsys.readouterr().out.count("up to date") == 4
    # a little more path data in one layer: close with ImageMagick's pixels, a failure with kento's
    high = json.loads(tracer.document(tracer.at_level(art, "high"), px))
    high["layers"][-1]["d"] += "L1 1"
    tracer.write(tracer.target(art, "high"), json.dumps(high) + "\n")
    assert tracer.main([art.name, "--check"]) == 0
    assert "disc.high.trace.json.gz: close to a fresh trace: " in capsys.readouterr().out
    assert tracer.main([art.name, "--check", "--pixels", "kento"]) == 1
    out = capsys.readouterr().out
    assert re.search(r"disc\.high\.trace\.json\.gz: differs from a fresh trace: \d\.\d\d% apart, where kento's "
                     r"pixels give the same text", out)
    assert out.count("up to date") == 3


@pytest.mark.parametrize("far, close, exact", [(0.0, True, True), (sys.float_info.min, True, False),
                                               (tracer.CLOSE, True, False), (tracer.CLOSE*1.01, False, False),
                                               (None, False, False)])
def test_a_level_passes_close_with_imagemagicks_pixels_and_only_the_same_with_kentos(far, close, exact):
    assert tracer.passed(far) is close
    assert tracer.passed(far, exact=True) is exact


def test_with_kentos_pixels_the_same_sizes_are_no_longer_close():
    tiny = sys.float_info.min
    assert tracer.verdict(tiny) == "close to a fresh trace: the same sizes, other coordinates"
    assert tracer.verdict(tiny, exact=True) == ("differs from a fresh trace: the same sizes, other coordinates, "
                                                "where kento's pixels give the same text")
    assert tracer.verdict(0.0, exact=True) == "up to date"
    assert tracer.verdict(None, exact=True) == tracer.verdict(None)


def test_a_level_traced_at_the_next_levels_settings_is_too_far_to_pass():
    art, px = small(), wobbly()
    texts = [tracer.document(dataclasses.replace(art, tolerance=t), px) for t in (1, 3)]
    assert tracer.apart(*texts) > tracer.CLOSE


def test_rough_is_looser_than_low_for_every_artwork():
    for work in tracer.ARTWORKS.values():
        rough, low = (tracer.sizes(tracer.at_level(work, level)) for level in ("rough", "low"))
        assert rough.tolerance > low.tolerance and rough.min_area > low.min_area
        if work.line:   # a work with no line has no settings for one
            assert rough.key_tolerance > low.key_tolerance and rough.key_min_area > low.key_min_area


@pytest.mark.parametrize("flags", [["--check", "--palette", "8"], ["--stages", "x", "--check"], ["--palette", "1"],
                                   ["--budget", "100"]])
def test_the_command_refuses_flags_that_dont_go_together(flags, capsys):
    with pytest.raises(SystemExit):
        tracer.main(["great-wave", *flags])
    assert "error" in capsys.readouterr().err


def test_blocks_are_laid_light_to_dark_unless_the_artwork_names_its_own_order():
    art = tracer.Artwork(name="x", url="", sha256="", frame=(10, 10),
                         palette=(("paper", "#FFFFFF"), ("red", "#CC0000"), ("black", "#000000"), ("grey", "#888888")))
    assert [n for n, _ in tracer.laying(art)] == ["paper", "grey", "red", "black"]
    own = dataclasses.replace(art, laid=("red", "paper", "black", "grey"))
    assert tracer.laying(own) == [("red", "#CC0000"), ("paper", "#FFFFFF"), ("black", "#000000"), ("grey", "#888888")]
    for bad in (("paper", "red", "black"), ("paper", "red", "black", "blue"), ("paper", "paper", "red", "black")):
        with pytest.raises(ValueError, match="x: laid must name each of the palette's blocks once"):
            tracer.laying(dataclasses.replace(art, laid=bad))
    for work in tracer.ARTWORKS.values():
        assert len(tracer.laying(work)) == len(work.palette)


def test_shared_edges_are_counted_between_each_pair_of_blocks():
    rows = [bytes([0, 0, 2]), bytes([1, 1, 2])]
    assert tracer.edges(rows, 3) == [[0, 2, 1], [2, 0, 1], [1, 1, 0]]
    assert tracer.edges([], 2) == [[0, 0], [0, 0]]


def test_an_edge_is_redrawn_once_for_every_place_between_its_blocks():
    shared = [[0, 0, 9], [0, 0, 1], [9, 1, 0]]   # block 0 meets block 2 often, block 1 meets it once
    assert tracer.redrawn(shared, [0, 1, 2]) == 9*2 + 1 and tracer.redrawn(shared, [0, 2, 1]) == 9 + 1


def test_blocks_are_arranged_so_that_few_edges_are_redrawn():
    shared = [[0, 0, 9], [0, 0, 1], [9, 1, 0]]
    assert tracer.arrange(shared) == [0, 2, 1]
    line = [[0, 5, 0, 0], [5, 0, 5, 0], [0, 5, 0, 5], [0, 0, 5, 0]]   # already a chain: nothing to gain
    assert tracer.arrange(line) == [0, 1, 2, 3]
    far = [[0, 0, 0, 7], [0, 0, 7, 0], [0, 7, 0, 7], [7, 0, 7, 0]]    # a chain 0-3-2-1
    best = tracer.arrange(far)
    assert tracer.redrawn(far, best) == 21 and best.index(0) <= 1
    assert tracer.arrange(far) == best


def test_a_trace_packs_alike_each_time_and_unpacks_to_its_text(tmp_path):
    text = '{"width": 1, "height": 1, "layers": []}\n'
    assert tracer.packed(text) == tracer.packed(text)
    assert tracer.packed(text)[4:8] == b"\0\0\0\0"   # no timestamp in the gzip header
    path = tmp_path / "x.trace.json.gz"
    assert tracer.committed(path) is None and tracer.write(path, text) and tracer.committed(path) == text
    before = path.read_bytes()
    path.write_bytes(__import__("gzip").compress(text.encode(), compresslevel=1))   # as another zlib might pack it
    assert not tracer.write(path, text) and path.read_bytes() != before


def test_a_damaged_trace_file_counts_as_missing_and_is_written_again(tmp_path):
    text = '{"width": 1, "height": 1, "layers": []}\n'
    path = tmp_path / "x.trace.json.gz"
    for bad in (tracer.packed(text)[:-9], b"not gzip", b""):
        path.write_bytes(bad)
        assert tracer.committed(path) is None
        assert tracer.write(path, text) and tracer.committed(path) == text
    assert [p.name for p in tmp_path.iterdir()] == [path.name]   # no part file left behind


# ---------------- the stages ImageMagick runs: a small picture the tests paint themselves ----------------

needs_magick = pytest.mark.skipif(shutil.which("magick") is None, reason="needs ImageMagick 7 (magick)")
TOY_INKS = (("paper", "#F0E8D0"), ("sea", "#2F5F9F"), ("sun", "#D0402F"))


def toy_picture() -> bytes:
    """A 240 x 160 PPM: a blue band along the foot, a red disc above it, each with a dark line round it."""
    paper, sea, sun, ink = (bytes.fromhex(c[1:]) for c in ("#F0E8D0", "#2F5F9F", "#D0402F", "#141210"))
    def at(x: int, y: int) -> bytes:
        r = math.hypot(x - 150, y - 60)
        if 100 <= y < 104 or 36 <= r < 40:
            return ink
        return sea if y >= 104 else sun if r < 36 else paper
    return b"P6\n240 160\n255\n" + b"".join(at(x, y) for y in range(160) for x in range(240))


def png(ppm: bytes) -> bytes:
    """A binary PPM as an 8-bit RGB PNG, which ImageMagick and kento both read."""
    w, h, pixels = tracer.read_ppm(ppm)
    rows = b"".join(b"\0" + pixels[y*w*3:(y + 1)*w*3] for y in range(h))
    chunk = lambda kind, data: (struct.pack(">I", len(data)) + kind + data
                                + struct.pack(">I", zlib.crc32(kind + data)))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def found_kento_wasm() -> bool:
    """kento.wasm kept where the tracer keeps it, and wasmtime to run it: a test downloads nothing."""
    path = tracer.kento_wasm_path()
    return (importlib.util.find_spec("wasmtime") is not None and path.is_file()
            and hashlib.sha256(path.read_bytes()).hexdigest() == tracer.KENTO_SHA256)


def found_kento() -> bool:
    """kento to run: the native one `$KENTO` names, or kento.wasm."""
    given = os.environ.get("KENTO")
    if given:
        path = Path(given).expanduser()
        return path.is_file() and os.access(path, os.X_OK)
    return found_kento_wasm()


needs_kento_wasm = pytest.mark.skipif(not found_kento_wasm(), reason="needs kento.wasm, kept as docs/tracing.md says")
needs_kento = pytest.mark.skipif(not found_kento(), reason="needs kento.wasm, kept as docs/tracing.md says, or $KENTO")
# each engine that sorts pixels: kento's runs still need ImageMagick for the rectified picture and the scores
EACH_ENGINE = pytest.mark.parametrize("engine", ["magick", pytest.param("kento", marks=needs_kento)])
# each fitter that traces the grids as curves
EACH_FITTER = pytest.mark.parametrize("fitter", ["python", pytest.param("kento", marks=needs_kento)])


@pytest.fixture
def toy(tmp_path, monkeypatch):
    """The toy picture as a PNG file, and an artwork entered in the tracer for it under the name `toy`."""
    data = png(toy_picture())
    path = tmp_path / "toy.png"
    path.write_bytes(data)
    # at 240 and 480 pixels: tolerances of 4 and 1.5 pixels, least areas of 40 and 8, windows of 3, 3 and 15
    levels = {"rough": dict(tolerance=16.667, min_area=694.444, key_tolerance=8.333, key_min_area=173.611),
              "low": dict(tolerance=6.25, min_area=138.889, key_tolerance=3.125, key_min_area=34.722)}
    art = tracer.Artwork(name="toy", kind="print", url="", sha256=hashlib.sha256(data).hexdigest(), frame=(120, 80),
                         palette=TOY_INKS, line="#141210", levels=levels, fills_width=240, key_width=480,
                         median=12.5, mode=12.5, key_window=31.25)
    monkeypatch.setitem(tracer.ARTWORKS, "toy", art)
    return path


@needs_magick
@EACH_ENGINE
def test_set_line_none_traces_an_artwork_without_its_line(toy, tmp_path, capsys, engine):
    out = tmp_path / "stages"
    assert tracer.main(["toy", "--source", str(toy), "--stages", str(out), "--set", "line=none", "--pixels", engine]) == 0
    names = {Path(line).name for line in capsys.readouterr().out.split()}
    assert "3-key.png" not in names and {"2-quantise.png", "4-low.svg"} <= names
    assert "#141210" not in (out / "4-low.svg").read_text()   # the line's own layer is gone; the blocks are still drawn
    assert tracer.ARTWORKS["toy"].line == "#141210"           # for the run only


def near(a: str, b: str, by: int = 24) -> bool:
    return all(abs(int(a[k:k + 2], 16) - int(b[k:k + 2], 16)) <= by for k in (1, 3, 5))


@needs_magick
@EACH_ENGINE
@EACH_FITTER
def test_stages_writes_a_picture_of_each_stage(toy, tmp_path, capsys, engine, fitter):
    out = tmp_path / "stages"
    assert tracer.main(["toy", "--source", str(toy), "--stages", str(out), "--pixels", engine, "--curves", fitter]) == 0
    written = [Path(line) for line in capsys.readouterr().out.split()]
    names = {p.name for p in written}
    assert {"1-rectify.png", "2-quantise.png", "3-key.png", "4-rough.svg", "4-low.svg"} <= names
    assert "3-spray.png" not in names and "4-medium.svg" not in names   # no flecks, and only the levels it has
    assert all(p.is_file() and p.stat().st_size > 0 for p in written) and {p.parent for p in written} == {out}
    if shutil.which("rsvg-convert"):
        assert {"4-rough.png", "4-low.png"} <= names                    # each trace beside the rectified original
    w, h, px = tracer.read_ppm(tracer.magick(str(out / "2-quantise.png"), "-depth", "8", "ppm:-"))
    assert (w, h) == (240, 160)
    found = dict(tracer.survey(px))
    assert set(found) == {c for _, c in TOY_INKS}                       # every pixel given to one of the blocks
    assert .33 < found["#2F5F9F"] < .43 and .08 < found["#D0402F"] < .16   # the band and the disc, the dark line shared out
    kw, kh, key = tracer.read_ppm(tracer.magick(str(out / "3-key.png"), "-depth", "8", "ppm:-"))
    dark = sum(1 for k in range(0, len(key), 3) if key[k] < 128)/(kw*kh)
    assert (kw, kh) == (480, 320) and .02 < dark < .12                  # the line, and little else
    low = (out / "4-low.svg").read_text()
    assert re.findall(r'fill="(#[0-9A-Fa-f]{6})"', low) == ["#F0E8D0", "#D0402F", "#2F5F9F", "#141210"]   # light to dark, then the line
    assert len((out / "4-rough.svg").read_text()) < len(low)


def flat(tmp_path, colour: str, **settings) -> tuple["tracer.Artwork", Path]:
    """A picture of one colour, and an artwork of two inks to map it to: a lime paper and a deeper green."""
    data = png(b"P6\n24 16\n255\n" + bytes.fromhex(colour[1:])*(24*16))
    path = tmp_path / "flat.png"
    path.write_bytes(data)
    return tracer.Artwork(name="flat", kind="print", url="", sha256=hashlib.sha256(data).hexdigest(), frame=(24, 16),
                          palette=(("paper", "#80FF00"), ("green", "#00C080")), fills_width=24, median=41.67, mode=41.67,   # a pixel each
                          **settings), path


@needs_magick
@EACH_ENGINE
def test_a_pixel_goes_to_the_ink_nearest_in_the_artworks_space(tmp_path, engine):
    # a spring green: nearer the deeper green by sRGB's numbers, nearer the lime to the eye (Oklab)
    art, path = flat(tmp_path, "#00FF80")
    blocks = lambda a: {v for row in tracer.sorted_pixels(a, path, engine)[1] for v in row}
    assert blocks(art) == {1}                                                       # sRGB, as before: the green
    assert blocks(dataclasses.replace(art, space="Oklab")) == {0}                   # Oklab: the paper


@needs_magick
def test_srgb_is_mapped_as_it_was_before_there_were_other_spaces(toy, monkeypatch):
    calls = []
    real = tracer.magick
    monkeypatch.setattr(tracer, "magick", lambda *args, **kw: calls.append(args) or real(*args, **kw))
    tracer.quantise(tracer.ARTWORKS["toy"], toy)
    assert calls and not any("-colorspace" in args for args in calls)


@needs_magick
def test_palette_suggests_the_pictures_main_colours_and_writes_nothing(toy, tmp_path, capsys):
    before = sorted(tmp_path.iterdir())
    assert tracer.main(["toy", "--source", str(toy), "--palette", "4"]) == 0
    *inks, scored, own = capsys.readouterr().out.splitlines()
    rows = [line.split() for line in inks]
    assert 3 <= len(rows) <= 4 and sorted(tmp_path.iterdir()) == before
    # then what those inks would score, and what the entry's own do: the same picture, so much the same
    found, colour = re.fullmatch(r"(\d) inks: colour ([\d.]+)%", scored).groups()
    mine = re.fullmatch(r"the entry's 3 inks: colour ([\d.]+)%", own).group(1)
    assert int(found) == len(rows) and 0 < float(colour) < 12 and 0 < float(mine) < 12
    colours, shares = [r[0] for r in rows], [float(r[1].rstrip("%")) for r in rows]
    assert sum(shares) == pytest.approx(100, abs=.5)
    assert any(near(c, "#F0E8D0") for c in colours) and any(near(c, "#2F5F9F") for c in colours)
    red = [c for c in colours if int(c[1:3], 16) > int(c[3:5], 16) + 60 and int(c[1:3], 16) > int(c[5:7], 16) + 60]
    assert len(red) == 1                                           # the disc, darkened by the line round it
    lightness = [int(c[1:3], 16)*.2126 + int(c[3:5], 16)*.7152 + int(c[5:7], 16)*.0722 for c in colours]
    assert lightness == sorted(lightness, reverse=True) and near(colours[0], "#F0E8D0")   # lightest first: the paper


@needs_magick
def test_palette_with_a_range_scores_each_count_of_inks_and_lists_none(toy, capsys):
    assert tracer.main(["toy", "--source", str(toy), "--palette", "2-4"]) == 0
    *curve, own = capsys.readouterr().out.splitlines()
    assert len(curve) == 3 and own.startswith("the entry's 3 inks: colour ")
    read = [re.fullmatch(r"(\d) inks: colour ([\d.]+)%(?:, ([+-][\d.]+))?", line).groups() for line in curve]
    counts, colours = [int(r[0]) for r in read], [float(r[1]) for r in read]
    assert counts[0] == 2 and counts == sorted(counts)
    assert colours[-1] < colours[0]                              # two inks can't hold a picture of three colours
    assert read[0][2] is None and float(read[1][2]) == pytest.approx(colours[1] - colours[0], abs=.011)


@needs_magick
def test_a_picture_mapped_to_its_own_colours_scores_better_than_to_others(tmp_path):
    art, path = flat(tmp_path, "#00C080")                        # the picture is the green ink itself
    assert tracer.mapped_colour(art, path) == pytest.approx(0, abs=.01)
    wrong = dataclasses.replace(art, palette=(("paper", "#80FF00"), ("red", "#C02020")))
    assert tracer.mapped_colour(wrong, path) > 10


GROUND = [("#F0E8D8", .30), ("#E0D8C8", .25), ("#D0C8B8", .20), ("#C0B8A8", .15), ("#B0A898", .09)]

def test_inks_far_apart_keep_an_accent_a_graded_ground_would_take():
    found = [*GROUND[:2], ("#C02020", .008), *GROUND[2:], ("#101010", .001)]
    chosen = tracer.far_apart(found, 3)
    # the commonest, the red disc though it is under a hundredth of the picture, and the ground's other end
    assert chosen == [("#F0E8D8", .30), ("#C02020", .008), ("#B0A898", .09)]      # lightest first, shares kept
    assert ("#101010", .001) not in tracer.far_apart(found, 7)                    # a speck is no accent
    assert tracer.far_apart(found, 7) == found[:-1] and tracer.far_apart(found, 64) == found[:-1]
    assert tracer.far_apart(found, 1) == [("#F0E8D8", .30)]


def test_inks_far_apart_of_few_colours_or_none():
    assert tracer.far_apart([], 4) == []
    specks = [("#FFFFFF", .001), ("#000000", .001)]
    assert tracer.far_apart(specks, 4) == specks                                  # nothing but specks: all are kept
    level = [("#808080", .5), ("#C02020", .25), ("#2020C0", .25)]
    assert [c for c, _ in tracer.far_apart(level, 1)] == ["#808080"]
    tied = [("#404040", .5), ("#C0C0C0", .5)]
    assert tracer.far_apart(tied, 1) == [("#404040", .5)]                         # the earlier wins a tie


@needs_magick
def test_a_survey_with_accents_finds_the_small_red_disc_the_plain_one_loses(tmp_path):
    path = tmp_path / "disc.png"
    # a ground grading between four dull corners, and a disc a two-hundredth of the picture
    tracer.magick("-size", "400x400", "xc:", "-sparse-color", "Bilinear",
                  "0,0 #F0E8D8 399,0 #A8B0A8 0,399 #C8B090 399,399 #605850",
                  "-fill", "#C02020", "-draw", "circle 300,100 300,116", str(path))
    art = tracer.Artwork(name="disc", url="", sha256="", frame=(400, 400), palette=(("paper", "#F0E8D8"), ("ink", "#A09888")))
    red = lambda inks: [c for c, _ in inks if int(c[1:3], 16) > int(c[3:5], 16) + 80]
    plain, kept = tracer.surveyed(art, path, 5), tracer.surveyed(art, path, 5, accents=True)
    assert len(plain) == len(kept) == 5 and not red(plain) and len(red(kept)) == 1
    lightness = [.2126*r + .7152*g + .0722*b for r, g, b in (tracer._hex(c) for c, _ in kept)]
    assert lightness == sorted(lightness, reverse=True)                           # lightest first, the red among them
    tried = lambda inks: dataclasses.replace(art, palette=tuple((f"i{k}", c) for k, (c, _) in enumerate(inks)))
    assert tracer.mapped_colour(tried(kept), path) < tracer.mapped_colour(tried(plain), path) + .5


@needs_magick
def test_palette_with_accents_lists_and_scores_the_inks_far_apart(toy, capsys):
    assert tracer.main(["toy", "--source", str(toy), "--palette", "3", "--accents"]) == 0
    *inks, scored, own = capsys.readouterr().out.splitlines()
    assert len(inks) == 3 and scored.startswith("3 inks: colour ") and own.startswith("the entry's 3 inks: colour ")
    colours = [line.split()[0] for line in inks]
    assert any(near(c, "#F0E8D0") for c in colours) and any(near(c, "#2F5F9F") for c in colours)


def test_accents_goes_with_palette(capsys):
    with pytest.raises(SystemExit):
        tracer.main(["great-wave", "--accents"])
    assert "--accents goes with --palette" in capsys.readouterr().err


def test_the_counts_of_inks_a_palette_is_asked_for():
    assert tracer.ink_counts("12") == [12] and tracer.ink_counts("4-7") == [4, 5, 6, 7] and tracer.ink_counts("2-2") == [2]
    for bad in ("1", "65", "0", "8-4", "1-5", "4-65", "nan", "inf", "true", "", "4-", "-4", "4.5", "four", "4-6-8"):
        with pytest.raises(ValueError, match="--palette takes a count of inks from 2 to 64, or a range"):
            tracer.ink_counts(bad)


@needs_magick
@EACH_ENGINE
def test_order_suggests_how_to_lay_the_blocks_and_says_what_it_saves(toy, capsys, engine):
    assert tracer.main(["toy", "--source", str(toy), "--order", "--pixels", engine]) == 0
    laid, said = capsys.readouterr().out.splitlines()
    assert sorted(re.findall(r'"(\w+)"', laid)) == ["paper", "sea", "sun"] and laid.startswith("laid=(") and laid.endswith("),")
    now, then = (float(v) for v in re.fullmatch(r"an edge is drawn ([\d.]+) times as it is laid now, ([\d.]+) times in this order", said).groups())
    assert 1 <= then <= now


@needs_magick
def test_the_tracer_refuses_a_file_that_isnt_the_artworks_original(toy, tmp_path):
    other = tmp_path / "other.ppm"
    other.write_bytes(toy_picture()[:-3] + b"\x00\x00\x00")
    with pytest.raises(SystemExit, match="isn't toy's original: its SHA-256 is"):
        tracer.main(["toy", "--source", str(other), "--stages", str(tmp_path / "s")])
    assert not (tmp_path / "s").exists()


# ---------------- stages 4 and 5 by kento ----------------

def three(**kw):
    """`small`, with a red ink besides its paper and its black."""
    return dataclasses.replace(small(**kw), palette=(("paper", "#FFFFFF"), ("ink", "#000000"), ("red", "#D02010")))


def test_kento_is_given_each_setting_it_reads_in_pixels_its_inks_in_the_order_they_are_laid():
    art = three(laid=("paper", "red", "ink"), space="Oklab", region=(10, 20, 410, 420), only={"red": ((0, 0, 60, 120), (60, 60, 120, 120))},
                capture=tracer.Capture(corners=((5, 5), (305.5, 10), (300, 300), (0, 290)), levelled=(14, 90),
                                       saturation=160),
                line="#111111", spray="#EEEEEE", spray_over=("ink",), median=7, mode=5, key_width=600,
                key_smooth=5, key_window=25, key_threshold=8.25, spray_threshold=9)
    assert tracer.kento_settings(art) == {
        "version": 1, "frame": [120, 120], "inks": ["#FFFFFF", "#D02010", "#000000"], "space": "Oklab",
        "rectify": {"saturation": 160, "region": [10, 20, 410, 420], "levelled": [14, 90],
                    "corners": {"points": [[5, 5], [305.5, 10], [300, 300], [0, 290]], "size": [301, 301]}},
        "blocks": {"width": 1000, "height": 1000, "median": 7, "mode": 5,
                   "only": [{"ink": 1, "boxes": [[0, 0, 60, 120], [60, 60, 120, 120]]}]},
        "key": {"width": 600, "height": 600, "smooth": 3, "window": 15},   # thousandths of 600, odd
        "line": {"threshold": 8.25}, "spray": {"threshold": 9, "over": [2]}}
    assert tracer.squared(art, art.capture.corners) == (301, 301)   # the size `rectify` pulls them to as well


def test_kento_is_asked_for_a_key_only_for_a_line_or_a_spray_and_heights_follow_the_frame():
    tall = lambda **kw: dataclasses.replace(small(**kw), frame=(400, 510))
    plain = tracer.kento_settings(tall(median=0))
    assert not {"key", "line", "spray"} & set(plain)
    assert plain["blocks"] == {"width": 1000, "height": 1275, "median": 0, "mode": 5, "only": []}   # 5.83 of 1,000: the odd 5
    assert plain["rectify"] == {"saturation": 100}
    sprayed = tracer.kento_settings(tall(spray="#EEEEEE", spray_over=("ink",)))
    assert sprayed["key"] == {"width": 1000, "height": 1275, "smooth": 0, "window": 11} and "line" not in sprayed


@pytest.mark.parametrize("change", [dict(capture=tracer.Capture(denoise=3)), dict(grade=5)])
def test_kento_refuses_what_it_has_no_step_for_yet(change):
    with pytest.raises(tracer.KentoRefused, match="kento has no (denoise|grade) yet; trace it with --pixels magick"):
        tracer.kento_settings(small(**change))


def test_a_pgm_is_read_and_anything_else_refused():
    assert tracer.read_pgm(b"P5\n3 1\n1\n\x00\x01\x00") == (3, 1, b"\x00\x01\x00")
    assert tracer.read_pgm(b"P5 2 2 255 \x00\x80\xff\x07") == (2, 2, b"\x00\x80\xff\x07")
    for wrong, said in ((b"P6\n1 1\n255\n\x00\x00\x00", "not an 8-bit binary PGM"), (b"P5\n1 1\n0\n\x00", "not an 8-bit"),
                        (b"P5\n1 1\n256\n\x00", "not an 8-bit"), (b"P5\n1 1\n-1\n\x00", "not an 8-bit"),
                        (b"P5\n2 1\n1\n\x00", "holds 2 bytes of pixels, not 1"), (b"P5\n1 1\n1\n\x00\x00", "not 2"),
                        (b"P5\n2 1\n1\n\x00\x02", "pixel is 2, over its largest value 1"), (b"P5 1", "truncated"),
                        (b"P5\n-1 -1\n1\n\x01", "size is b'-1' x b'-1'"),
                        (b"P5\n1_0 1\n1\n" + b"\x00"*10, "size is b'1_0' x b'1'")):
        with pytest.raises(ValueError, match=said):
            tracer.read_pgm(wrong)


def stand_in(tmp_path, script: str) -> Path:
    """A program in kento's place: it is run as `kento pixels SETTINGS ORIGINAL -o DIR`, here `$2 $3 $4 $5`."""
    path = tmp_path / "kento"
    path.write_text("#!/bin/sh\n" + script)
    path.chmod(0o755)
    return path


def test_kento_is_run_on_the_original_and_its_blocks_and_masks_read_back(tmp_path, monkeypatch):
    # blocks 2 x 2 at fills_width 2; the line and the spray 4 x 4 at key_width 4
    kento = stand_in(tmp_path, 'cp "$2" "$5/given.json"; echo "$3" > "$5/original"\n'
                               r'printf "P5\n2 2\n2\n\000\001\002\001" > "$5/blocks.pgm"' "\n"
                               r'printf "P5\n4 4\n1\n\001\000\000\000\000\000\000\000\000\000\000\000\000\000\000\001" > "$5/line.pgm"' "\n"
                               r'printf "P5\n4 4\n1\n\000\001\000\000\000\000\000\000\000\000\000\000\000\000\000\000" > "$5/spray.pgm"' "\n"
                               'cp "$5"/given.json "$5"/original "$0.seen/"\n')
    (tmp_path / "kento.seen").mkdir()
    monkeypatch.setenv("KENTO", str(kento))
    art = three(fills_width=2, key_width=4, median=500, mode=500, key_window=250, line="#111111", spray="#EEEEEE", spray_over=("red",))
    px = tracer.pixels(art, tmp_path / "original.png", "kento")
    assert [name for name, _ in px.order] == ["paper", "red", "ink"]                  # laid light to dark
    assert px.blocks == (b"\x00\x01", b"\x02\x01")
    assert px.mask("line") == (b"\x01\x00\x00\x00", b"\x00" * 4, b"\x00" * 4, b"\x00\x00\x00\x01")
    assert px.mask("spray") == (b"\x00\x01\x00\x00", b"\x00" * 4, b"\x00" * 4, b"\x00" * 4)
    assert json.loads((tmp_path / "kento.seen" / "given.json").read_text()) == tracer.kento_settings(art)
    assert (tmp_path / "kento.seen" / "original").read_text().strip() == str(tmp_path / "original.png")


@pytest.mark.parametrize("script, said", [
    ('echo "kento: the original is a truncated JPEG" >&2; exit 1', "kento failed: kento: the original is a truncated JPEG"),
    ("exit 3", "kento failed: exit 3"),
    (r'printf "P5\n3 2\n1\n\000\000\000\000\000\000" > "$5/blocks.pgm"', r"blocks.pgm is 3 x 2 up to 0, where 2 x 2 up to 1"),
    (r'printf "P5\n2 2\n9\n\000\000\000\011" > "$5/blocks.pgm"', r"blocks.pgm is 2 x 2 up to 9, where 2 x 2 up to 1"),
    ("exit 0", "disc: kento wrote no blocks.pgm"),
    (r'printf "P5\n2 2\n1\n\000\000\000" > "$5/blocks.pgm"',
     "disc: kento's blocks.pgm isn't a PGM this reads: a 2 x 2 PGM holds 4 bytes of pixels, not 3"),
])
def test_kento_failing_or_writing_the_wrong_size_stops_the_run_saying_why(tmp_path, monkeypatch, script, said):
    monkeypatch.setenv("KENTO", str(stand_in(tmp_path, script)))
    with pytest.raises(tracer.KentoRefused, match=said):
        tracer.pixels(small(fills_width=2, median=500, mode=500), tmp_path / "original.png", "kento")


def test_a_mask_kento_writes_with_a_value_over_1_is_refused(tmp_path, monkeypatch):
    kento = stand_in(tmp_path, r'printf "P5\n2 2\n2\n\000\001\002\001" > "$5/blocks.pgm"' "\n"
                               r'printf "P5\n4 4\n2\n\002' + r"\000"*15 + '" > "$5/line.pgm"\n')
    monkeypatch.setenv("KENTO", str(kento))
    art = three(fills_width=2, key_width=4, median=500, mode=500, key_window=250, line="#111111")
    with pytest.raises(tracer.KentoRefused, match="line.pgm is 4 x 4 up to 2, where 4 x 4 up to 1"):
        tracer.pixels(art, tmp_path / "original.png", "kento")


def test_a_native_kento_is_the_program_kento_names_and_nothing_else(tmp_path, monkeypatch):
    monkeypatch.setenv("KENTO", str(tmp_path / "nowhere"))
    with pytest.raises(SystemExit, match="isn't a program: point it at kento's binary, or unset it to run kento.wasm"):
        tracer.kento_exe()
    plain = tmp_path / "plain"
    plain.write_text("not run")
    monkeypatch.setenv("KENTO", str(plain))   # there, but not a program
    with pytest.raises(SystemExit, match="isn't a program"):
        tracer.kento_exe()
    found = stand_in(tmp_path, "exit 0")
    monkeypatch.setenv("KENTO", str(found))
    assert tracer.kento_exe() == str(found)


def test_a_kento_on_the_path_isnt_run_in_place_of_kento_wasm(tmp_path, monkeypatch):
    stand_in(tmp_path, 'touch "$0.ran"; exit 1\n')
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.delenv("KENTO", raising=False)
    class Wasm(Exception): pass
    def compiled(): raise Wasm
    monkeypatch.setattr(tracer, "kento_component", compiled)
    with pytest.raises(Wasm):                                     # kento.wasm is what runs
        tracer.run_kento(small(), ["--version"], tmp_path)
    assert not (tmp_path / "kento.ran").exists()


def test_an_engine_there_isnt_is_refused(capsys):
    with pytest.raises(ValueError, match="no engine 'gimp'; there are magick, kento"):
        tracer.sorted_pixels(small(), Path("unread"), "gimp")
    with pytest.raises(SystemExit):
        tracer.main(["great-wave", "--score", "--pixels", "gimp"])
    assert "invalid choice: 'gimp'" in capsys.readouterr().err


@pytest.mark.parametrize("flags", [["--palette", "4"], ["--kind"]])
def test_pixels_kento_goes_with_a_run_that_sorts_pixels(flags, capsys):
    with pytest.raises(SystemExit):
        tracer.main(["great-wave", "--pixels", "kento", *flags])
    assert "--palette and --kind trace nothing: run them without it" in capsys.readouterr().err


FAILING_KENTO = 'touch "$0.ran"; echo "kento: a stand-in" >&2; exit 1\n'


@needs_magick
@pytest.mark.parametrize("flags", [["--score"], ["--stages", "STAGES"], ["--order"], ["--tune", "median=4.17,12.5"],
                                   ["--tune", "median=4.17,12.5", "--jobs", "2"]])
def test_pixels_kento_runs_kento_for_each_run_that_sorts_pixels(toy, tmp_path, monkeypatch, flags):
    monkeypatch.setenv("KENTO", str(stand_in(tmp_path, FAILING_KENTO)))
    flags = [str(tmp_path / "stages") if f == "STAGES" else f for f in flags]
    with pytest.raises(SystemExit, match="toy: kento failed: kento: a stand-in"):
        tracer.main(["toy", "--source", str(toy), *flags, "--pixels", "kento"])
    assert (tmp_path / "kento.ran").exists()


@needs_magick
@pytest.mark.parametrize("jobs", ["1", "2"])
def test_a_bench_through_kento_leaves_out_an_entry_kento_fails_on(kept, tmp_path, monkeypatch, capsys, jobs):
    monkeypatch.setenv("KENTO", str(stand_in(tmp_path, FAILING_KENTO)))
    out = tmp_path / "bench.csv"
    out.write_text("kept\n")
    args = ["toy", "--originals", str(kept), "--bench", "--jobs", jobs, "--pixels", "kento", "-o", str(out)]
    assert tracer.main(args) == 1
    said = capsys.readouterr()
    assert "toy: left out: toy: kento failed: kento: a stand-in" in said.err and "left out toy" in said.out
    assert f"{out} not written: nothing was benched" in said.err and out.read_text() == "kept\n"
    assert (tmp_path / "kento.ran").exists()


@needs_magick
def test_a_bench_with_no_kento_to_run_stops_and_writes_no_table(kept, tmp_path, monkeypatch):
    monkeypatch.setenv("KENTO", str(tmp_path / "nowhere"))
    out = tmp_path / "bench.csv"
    out.write_text("kept\n")
    with pytest.raises(SystemExit, match="isn't a program: point it at kento's binary"):
        tracer.main(["toy", "--originals", str(kept), "--bench", "--pixels", "kento", "-o", str(out)])
    assert out.read_text() == "kept\n"


@needs_magick
@needs_kento
def test_kento_and_imagemagick_sort_the_toys_pixels_almost_alike(toy):
    art = tracer.ARTWORKS["toy"]
    (order, grid, masks), (k_order, k_grid, k_masks) = (tracer.sorted_pixels(art, toy, e) for e in ("magick", "kento"))
    assert order == k_order and set(masks) == set(k_masks) == {"line"}
    apart = lambda a, b: sum(x != y for ra, rb in zip(a, b) for x, y in zip(ra, rb))/(len(a)*len(a[0]))
    assert apart(grid, k_grid) < .02 and apart(masks["line"], k_masks["line"]) < .02


# ---------------- stage 6 by kento: its curves, and kento.wasm ----------------

def test_kento_curves_is_given_the_sizes_the_focus_and_each_layers_ink_with_the_pixels_settings():
    art = three(line="#111111", spray="#EEEEEE", spray_over=("ink",), grid=4, decimals=1, coarseness=2,
                tolerance=1.5, min_area=40, key_tolerance=.75, key_min_area=8, spray_min_area=2,
                focus=((10, 20, 50, 60.5),), focus_detail=2.5)
    px = tracer.Pixels((("paper", "#FFFFFF"), ("red", "#D02010"), ("ink", "#000000")), ())
    pixel = tracer.pixel_settings(art)
    got = tracer.curve_settings(art, px, pixel)
    assert {k: v for k, v in got.items() if k not in ("names", "curves")} == pixel
    assert got["names"] == ["paper", "red", "ink"]
    # in pixels at 1,000 wide, twice as coarse: a length doubled, an area four times; the least area in the focus
    # is the larger of the level's over the detail squared and the finest level's
    assert got["curves"] == {
        "grid": 4, "decimals": 1, "tolerance": 3.0, "min_area": 160.0,
        "focus": {"boxes": [[10, 20, 50, 60.5]], "detail": 2.5},
        "line": {"fill": "#111111", "tolerance": 1.5, "min_area": 32.0, "least": max(32/6.25, 8.0)},
        "spray": {"fill": "#EEEEEE", "tolerance": 1.5, "min_area": 8.0, "least": max(8/6.25, 2.0)}}
    plain = tracer.curve_settings(small(focus=((10, 20, 50, 60),)), px, tracer.pixel_settings(small()))
    assert "focus" not in plain["curves"] and "line" not in plain["curves"]   # a focus no finer is no focus


def test_a_layers_least_area_in_a_focus_is_the_levels_over_the_detail_squared_where_that_is_larger():
    art = three(line="#111111", fills_width=1000, key_width=1000, coarseness=4, key_min_area=8,
                focus=((10, 20, 50, 60),), focus_detail=1.25)
    px = tracer.Pixels((("paper", "#FFFFFF"), ("red", "#D02010"), ("ink", "#000000")), ())
    line = tracer.curve_settings(art, px, tracer.pixel_settings(art))["curves"]["line"]
    finest = tracer.sizes(dataclasses.replace(art, coarseness=1)).key_min_area*tracer.FOCUS_SPECK
    assert line["least"] == line["min_area"]/(1.25*1.25) > finest


def test_a_layer_whose_pixels_were_sorted_without_it_isnt_asked_of_kento_curves():
    art = three(line="#111111")
    px = tracer.Pixels((("paper", "#FFFFFF"), ("ink", "#000000")), ())
    assert "line" not in tracer.curve_settings(art, px, tracer.pixel_settings(three()))["curves"]


@pytest.mark.parametrize("change", [dict(key_stroke=40), dict(grade=5)])
def test_kento_curves_refuses_what_it_has_no_step_for_yet(change, tmp_path):
    with pytest.raises(tracer.KentoRefused, match="kento has no (key_stroke|grade) yet; trace it with --curves python"):
        tracer.pixels(small(**change), tmp_path / "unread.png", "magick", "kento", tmp_path)


def test_a_fitter_there_isnt_or_kento_without_a_folder_is_refused(tmp_path):
    with pytest.raises(ValueError, match="no fitter 'potrace'; there are python, kento"):
        tracer.pixels(small(), tmp_path / "unread.png", "magick", "potrace")
    with pytest.raises(ValueError, match="kento's fitter traces the grids in a folder"):
        tracer.pixels(small(), tmp_path / "unread.png", "magick", "kento")


def test_grids_imagemagick_sorted_are_written_as_kento_writes_them_sized_as_they_are(tmp_path):
    art = three(line="#111111", fills_width=1000, key_width=1000)
    order = [("paper", "#FFFFFF"), ("red", "#D02010"), ("ink", "#000000")]
    tracer.kept_grids(art, tmp_path, order, [b"\x00\x01\x02", b"\x02\x01\x00"], {"line": [b"\x00\x01", b"\x01\x00"]})
    assert tracer.read_pgm((tmp_path / "blocks.pgm").read_bytes()) == (3, 2, b"\x00\x01\x02\x02\x01\x00")
    assert (tmp_path / "blocks.pgm").read_bytes().startswith(b"P5\n3 2\n2\n")
    assert tracer.read_pgm((tmp_path / "line.pgm").read_bytes()) == (2, 2, b"\x00\x01\x01\x00")
    settings = json.loads((tmp_path / tracer.PIXEL_SETTINGS).read_text())
    assert settings["blocks"]["width"] == 3 and settings["blocks"]["height"] == 2
    assert settings["key"]["width"] == settings["key"]["height"] == 2
    assert settings["inks"] == ["#FFFFFF", "#D02010", "#000000"]


CURVES_STAND_IN = ('if [ "$1" = pixels ]; then printf "P5\\n2 2\\n1\\n\\000\\001\\001\\000" > "$5/blocks.pgm"; exit 0; fi\n'
                   'cp "$2" "$0.curves.json"; echo "$3 $4 $5" > "$0.args"\n')


def test_kento_curves_traces_the_folder_kento_pixels_wrote_and_its_trace_is_read_back(tmp_path, monkeypatch):
    kento = stand_in(tmp_path, CURVES_STAND_IN + 'printf \'{"width":120}\\n\' > "$5"\n')
    monkeypatch.setenv("KENTO", str(kento))
    work = tmp_path / "grids"
    work.mkdir()
    art = small(fills_width=2, median=500, mode=500)
    px = tracer.pixels(art, tmp_path / "original.png", "kento", "kento", work)
    assert px.blocks == () and px.grids == work                  # left in the folder: Python's fitter isn't run
    assert tracer.document(art, px) == '{"width":120}\n'
    assert (tmp_path / "kento.args").read_text().split() == [str(work), "-o", str(work / tracer.TRACED)]
    given = json.loads((tmp_path / "kento.curves.json").read_text())
    assert given == tracer.curve_settings(art, px, tracer.kento_settings(art))
    read = tracer.pixels(art, tmp_path / "original.png", "kento", "kento", work, read=True)
    assert read.blocks == (b"\x00\x01", b"\x01\x00")              # read too, for a step Python still does


@pytest.mark.parametrize("script, said", [
    ('echo "kento: curves.grid is 0: it must be 1 to 256" >&2; exit 1', "kento failed: kento: curves.grid is 0"),
    ("exit 0", "kento wrote no trace.json"),
])
def test_kento_curves_failing_stops_the_run_saying_why(tmp_path, monkeypatch, script, said):
    monkeypatch.setenv("KENTO", str(stand_in(tmp_path, CURVES_STAND_IN + script + "\n")))
    work = tmp_path / "grids"
    work.mkdir()
    art = small(fills_width=2, median=500, mode=500)
    px = tracer.pixels(art, tmp_path / "original.png", "kento", "kento", work)
    with pytest.raises(tracer.KentoRefused, match=said):
        tracer.document(art, px)


@pytest.mark.parametrize("flags", [["--palette", "4"], ["--kind"], ["--order"]])
def test_curves_kento_goes_with_a_run_that_fits_curves(flags, capsys):
    with pytest.raises(SystemExit):
        tracer.main(["great-wave", "--curves", "kento", *flags])
    assert "--palette, --kind and --order fit none: run them without it" in capsys.readouterr().err


def test_kento_wasm_is_kept_once_downloaded_and_refused_unless_it_is_the_releases(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    monkeypatch.setattr(tracer, "KENTO_SHA256", hashlib.sha256(b"a component").hexdigest())
    monkeypatch.setattr(tracer.urllib.request, "urlopen", lambda request, timeout: _Served(b"a page"))
    with pytest.raises(SystemExit, match="kento.wasm isn't kento 0.1.0's kento.wasm: its SHA-256 is"):
        tracer.kento_wasm()
    assert list((tmp_path / "comicspec").iterdir()) == []         # a wrong file never lands
    monkeypatch.setattr(tracer.urllib.request, "urlopen", lambda request, timeout: _Served(b"a component"))
    path = tracer.kento_wasm()
    assert path.parent == tmp_path / "comicspec" and path.read_bytes() == b"a component"
    assert "downloading" in capsys.readouterr().err
    monkeypatch.setattr(tracer.urllib.request, "urlopen", lambda request, timeout: pytest.fail("fetched again"))
    assert tracer.kento_wasm() == path


def test_a_kept_kento_wasm_that_isnt_the_releases_is_never_run_and_is_downloaded_again(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    monkeypatch.setattr(tracer, "KENTO_SHA256", hashlib.sha256(b"a component").hexdigest())
    path = tracer.kento_wasm_path()
    path.parent.mkdir(parents=True)
    path.write_bytes(b"swapped")
    def private(request, timeout):
        raise tracer.urllib.error.HTTPError(request.full_url, 404, "Not Found", None, None)  # type: ignore[arg-type]
    monkeypatch.setattr(tracer.urllib.request, "urlopen", private)
    with pytest.raises(SystemExit, match="can't be downloaded"):   # rather than hand back the file that's there
        tracer.kento_wasm()
    monkeypatch.setattr(tracer.urllib.request, "urlopen", lambda request, timeout: _Served(b"a component"))
    assert tracer.kento_wasm() == path and path.read_bytes() == b"a component"


def test_without_wasmtime_kento_wasm_says_how_to_install_it(tmp_path, monkeypatch):
    monkeypatch.delenv("KENTO", raising=False)
    monkeypatch.setitem(sys.modules, "wasmtime", None)   # an import of it fails
    tracer.kento_component.cache_clear()
    try:
        with pytest.raises(SystemExit, match="kento runs under the wasmtime package, which isn't installed: run `uv sync`"):
            tracer.run_kento(small(), ["pixels"], tmp_path)
    finally:
        tracer.kento_component.cache_clear()


def test_a_wasm_error_with_no_message_is_named_by_its_type(tmp_path, monkeypatch):
    wasmtime = pytest.importorskip("wasmtime")
    component = pytest.importorskip("wasmtime.component")
    monkeypatch.delenv("KENTO", raising=False)
    monkeypatch.setattr(tracer, "kento_component", lambda: (wasmtime.Engine(), None))
    class Failing:
        def __init__(self, engine): pass
        def add_wasip2(self): pass
        def instantiate(self, store, compiled): raise wasmtime.WasmtimeError("")
    monkeypatch.setattr(component, "Linker", Failing)
    with pytest.raises(tracer.KentoRefused, match=r"^disc: kento failed: WasmtimeError$"):
        tracer.run_kento(small(), ["pixels"], tmp_path)


def test_a_kento_wasm_that_cant_be_downloaded_says_how_to_fetch_it(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    def private(request, timeout):
        raise tracer.urllib.error.HTTPError(request.full_url, 404, "Not Found", None, None)  # type: ignore[arg-type]
    monkeypatch.setattr(tracer.urllib.request, "urlopen", private)
    with pytest.raises(SystemExit, match=r"can't be downloaded from .*404.*gh release download v0\.1\.0 --repo "
                                         r"tcrossland/kento --pattern kento\.wasm --output .*kento-0a70312341d6f558\.wasm"):
        tracer.kento_wasm()


@needs_kento_wasm
def test_kento_wasm_says_why_it_failed_from_its_stderr(tmp_path, monkeypatch):
    monkeypatch.delenv("KENTO", raising=False)
    (tmp_path / "settings.json").write_text(json.dumps(tracer.kento_settings(small())))
    elsewhere = tmp_path / "originals"
    elsewhere.mkdir()
    with pytest.raises(tracer.KentoRefused, match=r"disc: kento failed: kento: /original/gone\.png: .*os error 44"):
        tracer.run_kento(small(), ["pixels", tmp_path / "settings.json", elsewhere / "gone.png", "-o", tmp_path],
                         tmp_path, elsewhere / "gone.png")
    # granted the two folders and nothing else: a path outside them isn't there for it
    with pytest.raises(tracer.KentoRefused, match="os error 44"):
        tracer.run_kento(small(), ["pixels", tmp_path / "settings.json", "/etc/hosts", "-o", tmp_path], tmp_path)


@needs_kento_wasm
def test_kento_wasm_reads_an_original_given_as_a_link_to_a_file_of_another_name_elsewhere(toy, tmp_path, monkeypatch):
    monkeypatch.delenv("KENTO", raising=False)
    links = tmp_path / "originals"
    links.mkdir()
    link = links / "original.png"
    link.symlink_to(toy)
    art = tracer.ARTWORKS["toy"]
    assert tracer.pixels(art, link, "kento").blocks == tracer.pixels(art, toy, "kento").blocks


@needs_kento_wasm
def test_kento_wasm_may_read_the_originals_folder_and_not_write_in_it(toy, tmp_path, monkeypatch):
    monkeypatch.delenv("KENTO", raising=False)
    work = tmp_path / "work"
    work.mkdir()
    art = tracer.ARTWORKS["toy"]
    (work / "settings.json").write_text(json.dumps(tracer.kento_settings(art)))
    before = sorted(p.name for p in toy.parent.iterdir())
    with pytest.raises(tracer.KentoRefused, match="os error 63"):
        tracer.run_kento(art, ["pixels", work / "settings.json", toy, "-o", "/original"], work, toy)
    assert sorted(p.name for p in toy.parent.iterdir()) == before


@needs_magick
@needs_kento
@EACH_ENGINE
def test_kentos_curves_are_pythons_text_from_either_pixels(toy, tmp_path, engine):
    art = dataclasses.replace(tracer.ARTWORKS["toy"], spray="#F8F4E8", spray_over=("sea",), decimals=1,
                              focus=((60, 10, 110, 60),), focus_detail=2.5)
    python = tracer.pixels(art, toy, engine)
    kento = tracer.pixels(art, toy, engine, "kento", tmp_path)
    for level in ("rough", "low"):
        at = tracer.at_level(art, level)
        assert tracer.document(at, kento) == tracer.document(at, python), level
    # and as `within` tries it: coarser, on another grid
    tried = dataclasses.replace(tracer.coarser(tracer.at_level(art, "low"), 1.7), grid=3, decimals=0)
    assert tracer.document(tried, kento) == tracer.document(tried, python)


# ---------------- stage 9, score ----------------

needs_rsvg = pytest.mark.skipif(shutil.which("rsvg-convert") is None, reason="needs rsvg-convert")


@needs_magick
def test_a_picture_is_no_distance_from_itself(toy):
    assert tracer.difference(toy, toy) == tracer.Score(colour=0, structure=0, accents=0)


def test_the_most_saturated_pixels_are_a_share_of_the_picture_the_earlier_first_among_equals():
    grey, red, pink = bytes([128, 128, 128]), bytes([255, 0, 0]), bytes([230, 180, 180])
    px = grey*5 + pink + grey*3 + red                       # ten pixels: one saturated, one a little
    assert tracer.most_saturated(10, 1, px, .1) == bytes([0]*9 + [255])
    assert tracer.most_saturated(10, 1, px, .2) == bytes([0]*5 + [255] + [0]*3 + [255])
    assert tracer.most_saturated(10, 1, px, .01) == bytes([0]*9 + [255])   # never none: a pixel at least
    assert tracer.most_saturated(5, 2, grey*10, .2) == bytes([255, 255] + [0]*8)   # no colour: the first ones


@needs_magick
def test_accents_sees_a_small_saturated_shape_lost_where_colour_barely_does(tmp_path):
    """A red disc a hundredth of a grey picture: painted out, the mean over the frame moves a little and the
    score over the most saturated hundredth a lot; a ground a shade off moves both alike."""
    disc, bare, dull = tmp_path / "disc.png", tmp_path / "bare.png", tmp_path / "dull.png"
    tracer.magick("-size", "200x200", "xc:#808080", "-fill", "#D02010", "-draw", "circle 100,100 100,111", str(disc))
    tracer.magick("-size", "200x200", "xc:#808080", str(bare))
    tracer.magick("-size", "200x200", "xc:#868686", "-fill", "#D02010", "-draw", "circle 100,100 100,111", str(dull))
    lost, shaded = tracer.difference(disc, bare), tracer.difference(disc, dull)
    assert lost.accents > 8*lost.colour and lost.accents > 15
    assert shaded.accents < 1 and shaded.accents < lost.accents/20
    assert (tmp_path / "disc.accents.png").is_file()        # the mask, kept beside the picture it is of
    assert tracer.difference(disc, bare) == lost             # and used again


@needs_magick
@needs_rsvg
@EACH_ENGINE
@EACH_FITTER
def test_score_says_how_far_each_level_is_from_the_original_and_writes_nothing(toy, tmp_path, capsys, engine, fitter):
    before = sorted(tmp_path.iterdir())
    assert tracer.main(["toy", "--source", str(toy), "--score", "--pixels", engine, "--curves", fitter]) == 0
    lines = capsys.readouterr().out.splitlines()
    found = [re.fullmatch(r"toy\.(\w+)\.trace\.json\.gz: ([\d,]+) bytes, colour ([\d.]+)%, structure ([\d.]+), "
                          r"accents [\d.]+%, line ([\d.]+) kept, ([\d.]+) stray", v)
             for v in lines]
    assert all(found) and [m.group(1) for m in found] == ["rough", "low"]   # only the levels it has
    assert 0 < float(found[0].group(5)) <= float(found[1].group(5)) <= 1    # the finer level keeps as much line
    (rough_size, rough_colour, rough_structure), (low_size, low_colour, low_structure) = (
        (int(m.group(2).replace(",", "")), float(m.group(3)), float(m.group(4))) for m in found)
    assert rough_size < low_size and 0 < low_structure < rough_structure and 0 < low_colour < rough_colour
    assert low_colour < 15 and low_structure < .2                           # flat inks, closely traced
    assert sorted(tmp_path.iterdir()) == before and not tracer.target(tracer.ARTWORKS["toy"], "low").exists()


@needs_magick
@needs_rsvg
@EACH_ENGINE
@EACH_FITTER
def test_levels_prints_each_levels_coarseness_for_the_entry_and_writes_nothing(toy, tmp_path, capsys, engine, fitter):
    before = sorted(tmp_path.iterdir())
    assert tracer.main(["toy", "--source", str(toy), "--levels", "--pixels", engine, "--curves", fitter]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "levels={" and lines[-1] == "},"
    rows = [re.fullmatch(r'    "(\w+)": dict\(grid=(\d), coarseness=([\d.]+)\),   # ([\d,]+) bytes(, structure [\d.]+)?', v)
            for v in lines[1:-1]]
    assert all(rows) and [m.group(1) for m in rows] == list(tracer.LEVELS)   # all four, whichever the entry has
    assert [bool(m.group(5)) for m in rows] == [False, False, False, True]   # the finest is the one scored
    by = [float(m.group(3)) for m in rows]
    assert by == sorted(by, reverse=True) and by[-1] <= 1                    # a small picture is never over a budget
    assert sorted(tmp_path.iterdir()) == before and not tracer.target(tracer.ARTWORKS["toy"], "low").exists()
    for other in (["--score"], ["--check"], ["--budget", "200"], ["-o", str(tmp_path / "x")]):
        with pytest.raises(SystemExit):
            tracer.main(["toy", "--source", str(toy), "--levels", *other])
        assert "error" in capsys.readouterr().err


def test_a_score_is_reported_with_the_traces_size():
    line = tracer.scored(Path("art/disc.low.trace.json.gz"), "x"*1234, tracer.Score(colour=7.9386, structure=.29056, accents=12.345))
    assert line == "disc.low.trace.json.gz: 1,234 bytes, colour 7.94%, structure 0.2906, accents 12.35%"
    with_line = tracer.scored(Path("art/disc.low.trace.json.gz"), "x"*1234, tracer.Score(7.9386, .29056, 12.345),
                              tracer.Line(kept=.5, stray=.125))
    assert with_line == line + ", line 0.500 kept, 0.125 stray"


def test_scoring_without_rsvg_convert_says_what_to_install(tmp_path, monkeypatch):
    monkeypatch.setattr(tracer.shutil, "which", lambda name: None)
    with pytest.raises(SystemExit, match="--score needs rsvg-convert, from librsvg"):
        tracer.drawn(small(), tracer.document(small(), wobbly()), tmp_path / "a.png")


@pytest.mark.parametrize("other", [["--check"], ["--budget", "200", "-o", "x.json"], ["--stages", "x"], ["--kind"]])
def test_score_goes_one_at_a_time_with_the_other_modes(other, capsys):
    with pytest.raises(SystemExit):
        tracer.main(["great-wave", "--score", *other])
    assert "--stages, --score, --kind, --bench and --tune are one" in capsys.readouterr().err


# ---------------- kinds and treatment: what an original is, and how its trace looks ----------------

def entry(**kw) -> dict:
    return dict(name="new", url="", sha256="", frame=(120, 120), palette=(("paper", "#FFFFFF"), ("ink", "#000000")), **kw)


@pytest.mark.parametrize("kind, space", [("print", "sRGB"), ("painting", "Oklab"), ("impasto", "Oklab"), ("woodcut", "sRGB")])
def test_a_painting_maps_its_inks_in_oklab_and_a_print_in_srgb(kind, space):
    assert tracer.entry(kind, **entry()).space == space
    assert tracer.entry(kind, **entry(space="sRGB")).space == "sRGB"   # the entry's own goes over the kind's


@pytest.mark.parametrize("kind", ["print", "painting", "impasto", "woodcut"])
def test_a_kind_sets_what_it_names_and_nothing_else(kind):
    art, plain = tracer.entry(kind, **entry()), tracer.Artwork(**entry())
    assert all(getattr(art, k) == v for k, v in tracer.KINDS[kind].items())
    untouched = {f.name for f in dataclasses.fields(tracer.Artwork)} - set(tracer.KINDS[kind]) - {"kind"}
    assert all(getattr(art, k) == getattr(plain, k) for k in untouched)
    assert set(art.levels) == set(tracer.LEVELS) and (art.kind, art.treatment) == (kind, None)


def test_an_entrys_own_settings_go_over_its_kinds_and_the_kind_is_kept():
    art = tracer.entry("painting", **entry(key_threshold=6, median=9, line="#101010"))
    assert (art.key_threshold, art.median, art.line, art.kind) == (6, 9, "#101010", "painting")
    assert (art.mode, art.key_window) == (2.5, 19.38)                      # the rest are still the kind's
    assert tracer.at_level(art, "high").tolerance == 1.25 and tracer.Artwork(**entry()).kind is None


def test_no_kind_sets_an_ink_an_identity_or_anything_of_the_capture():
    theirs = {"name", "url", "sha256", "frame", "palette", "line", "laid", "region", "capture", "spray",
              "spray_over", "only", "path", "kind", "treatment"} | tracer.CAPTURED
    assert not any(theirs & set(v) for v in tracer.KINDS.values())
    assert tracer.entry("impasto", **entry(capture=tracer.Capture(saturation=130))).capture.saturation == 130


@pytest.mark.parametrize("kind", ["etching", "", None, 3, True])
def test_a_kind_or_a_treatment_there_isnt_is_refused_with_the_ones_there_are(kind):
    with pytest.raises(ValueError, match="no kind .*; there are print, painting, impasto, woodcut"):
        tracer.entry(kind, **entry())
    if kind is not None:   # no treatment is a faithful trace
        with pytest.raises(ValueError, match="no treatment .*; there are print, painting, impasto, woodcut"):
            tracer.entry("print", kind, **entry())


def test_settings_are_laid_defaults_then_kind_then_treatment_then_the_entrys_own():
    art = tracer.entry("painting", "woodcut", **entry(mode=9))
    assert (art.kind, art.treatment) == ("painting", "woodcut")
    assert art.key_window == 19.38                                 # the kind's, which the treatment doesn't name
    assert (art.median, art.fills_width) == (1.88, 1600)           # the treatment's, over the kind's
    assert art.levels == tracer.KINDS["woodcut"]["levels"]
    assert art.mode == 9 and art.space == "Oklab"                  # the entry's own, over both; and the kind's
    assert art.spray_threshold == tracer.Artwork(**entry()).spray_threshold   # a default neither names


@pytest.mark.parametrize("treatment, line", [("woodcut", None), ("impasto", None), ("print", "#101010"), ("painting", "#101010")])
def test_a_treatment_meant_without_a_line_takes_the_entrys_line_away(treatment, line):
    assert tracer.entry("painting", treatment, **entry(line="#101010")).line == line
    assert tracer.entry("woodcut", **entry(line="#101010")).line == "#101010"   # a kind takes no line away


def test_every_artwork_traced_names_its_kind_and_is_traced_as_that_kind():
    assert all(art.kind in tracer.KINDS and art.treatment is None for art in tracer.ARTWORKS.values())
    assert {name: art.kind for name, art in tracer.ARTWORKS.items() if art.kind != "painting"} == {
        "great-wave": "print", "pop-mona": "print", "takiyasha-left": "print", "takiyasha-centre": "print",
        "takiyasha-right": "print", "red-fuji": "print", "sudden-shower": "print", "wheat-field": "impasto",
        "grande-jatte-study": "impasto", "hirosaki-castle": "impasto", "rhinoceros": "woodcut", "soup-can": "print", "aneto-caldo": "print",
        "avecrem": "print"}
    assert tracer.own(tracer.ARTWORKS["rhinoceros"]).keys() == {"name", "url", "sha256", "frame", "region", "palette",
                                                               "levels", "focus", "focus_detail"}


def test_an_artwork_is_recast_with_its_own_settings_over_the_new_start():
    art = tracer.ARTWORKS["madame-x"]
    assert tracer.recast(art) == art and all(tracer.recast(a) == a for a in tracer.ARTWORKS.values())
    cut = tracer.recast(art, treatment="woodcut")
    assert (cut.kind, cut.treatment, cut.line, cut.median, cut.mode) == ("painting", "woodcut", None, 1.88, .62)
    assert (tracer.sizes(cut).median, tracer.sizes(cut).mode) == (3, 1)
    assert (cut.space, cut.key_threshold, cut.palette) == ("sRGB", 6, art.palette)       # its own stay
    printed = tracer.recast(art, "print")
    assert (printed.kind, printed.line, printed.median, printed.key_window) == ("print", art.line, 5.83, 10.42)
    bare = tracer.recast(tracer.Artwork(**entry(line="#101010", mode=9)), treatment="woodcut")
    assert (bare.kind, bare.treatment, bare.line, bare.median, bare.mode) == (None, "woodcut", None, 1.88, 9)


@pytest.mark.parametrize("flags, said", [
    (["--kind", "woodcut"], "--kind KIND and --as go with --bench, --score, --stages or --tune"),
    (["--as", "woodcut"], "--kind KIND and --as go with --bench, --score, --stages or --tune"),
    (["--check", "--as", "woodcut"], "--kind KIND and --as go with --bench, --score, --stages or --tune"),
    (["--palette", "8", "--kind", "print"], "--kind KIND and --as go with --bench, --score, --stages or --tune"),
    (["--score", "--kind", "etching"], "no kind 'etching'; there are print, painting, impasto, woodcut"),
    (["--score", "--as", "etching"], "no kind 'etching'; there are print, painting, impasto, woodcut"),
    (["--score", "--as", "nan"], "no kind 'nan'; there are print, painting, impasto, woodcut"),
    (["--score", "--as", ""], "no kind ''; there are print, painting, impasto, woodcut"),
])
def test_a_kind_or_a_treatment_on_the_command_line_is_for_a_run_that_keeps_nothing(flags, said, capsys):
    before = sorted(tracer.ART.iterdir())
    with pytest.raises(SystemExit):
        tracer.main(["great-wave", *flags])
    assert said in capsys.readouterr().err and sorted(tracer.ART.iterdir()) == before


@needs_magick
def test_as_traces_an_artwork_as_another_kind_for_the_run_and_set_goes_over_it(toy, tmp_path, monkeypatch, capsys):
    seen = []
    monkeypatch.setattr(tracer, "pixels", lambda art, original, engine, *more, **kw: seen.append(art) or (_ for _ in ()).throw(SystemExit("seen")))
    for flags in (["--as", "woodcut"], ["--kind", "woodcut"], ["--as", "woodcut", "--set", "median=5"]):
        with pytest.raises(SystemExit, match="seen"):
            tracer.main(["toy", "--source", str(toy), "--score", *flags])
    cut, kind, both = seen
    toy_art = tracer.ARTWORKS["toy"]
    assert (cut.treatment, cut.line) == ("woodcut", None)
    assert (cut.fills_width, cut.mode, cut.levels) == (240, 12.5, toy_art.levels)    # the entry's own stay over it
    assert (kind.kind, kind.treatment, kind.line) == ("woodcut", None, toy_art.line)  # a kind takes no line away
    assert (both.treatment, both.median, both.line) == ("woodcut", 5, None)


# ---------------- which kind: a picture measured ----------------

# each artwork's measures as `--kind` printed them on 2026-12-07 (ImageMagick 7.1.2-36), with the kind its
# settings were written for and whether the call is close
MEASURED = {
    "great-wave": (.129, .090, .129, .008, .555, "print", False),
    "mona-lisa": (.121, .006, .027, .010, .330, "painting", False),
    "pop-mona": (.140, .044, .077, .010, .479, "print", True),
    "takiyasha-left": (.155, .111, .103, .022, .401, "print", False),
    "takiyasha-centre": (.137, .098, .099, .012, .465, "print", False),
    "takiyasha-right": (.133, .092, .103, .006, .570, "print", False),
    "red-fuji": (.258, .079, .116, .009, .541, "print", True),
    "young-woman": (.038, .001, .018, .006, .436, "painting", False),
    "wheat-field": (.135, .068, .057, .018, .330, "impasto", True),
    "grande-jatte-study": (.096, .010, .036, .014, .305, "impasto", True),
    "rhinoceros": (.036, .208, .117, .033, .341, "woodcut", False),
    "madame-x": (.091, .001, .011, .003, .518, "painting", False),
    "sudden-shower": (.096, .110, .064, .015, .376, "print", False),
    "harvesters": (.180, .065, .069, .015, .399, "painting", True),
    "mada-primavesi": (.115, .028, .039, .011, .389, "painting", True),
    "dance-class": (.103, .011, .033, .006, .476, "painting", False),
    # measured 2026-12-08
    "soup-can": (.058, .054, .118, .004, .783, "print", False),
    "aneto-caldo": (.188, .057, .117, .003, .722, "print", False),
    "avecrem": (.761, .045, .129, .002, .677, "print", False),
    # measured 2026-12-09
    "glittering-sea": (.155, .020, .031, .007, .475, "painting", False),
    "sailing-boats-evening": (.125, .018, .025, .006, .498, "painting", False),
    "sailing-boats-night": (.123, .004, .014, .006, .352, "painting", False),
    "sailing-boats-mist": (.098, .012, .022, .008, .366, "painting", False),
    "taj-mahal-mist": (.065, .016, .032, .006, .535, "painting", False),
    "hirosaki-castle": (.266, .050, .058, .017, .330, "impasto", True),
    "yomei-gate": (.196, .034, .051, .010, .395, "painting", False),
    "toshogu-shrine": (.062, .016, .039, .009, .398, "painting", False),
}


def test_every_artwork_has_its_measures_here():
    assert set(MEASURED) == set(tracer.ARTWORKS)


@pytest.mark.parametrize("name", sorted(MEASURED))
def test_an_artworks_measures_suggest_the_kind_its_settings_were_written_for(name):
    *measures, kind, close = MEASURED[name]
    assert tracer.suggested(tracer.Measures(*measures)) == (kind, close)
    assert kind in tracer.KINDS


def test_a_suggestion_gives_the_measures_and_says_when_the_call_is_close():
    assert tracer.suggestion(tracer.Measures(.129, .090, .129, .008, .555)) == (
        "colour 0.129, line 0.090, edge 0.129, texture 0.008, spread 0.555\nkind: print")
    assert tracer.suggestion(tracer.Measures(.180, .065, .069, .015, .399)).endswith(
        "kind: painting, a close call: look at --stages before keeping it")


def test_a_flat_picture_has_no_gradient_and_a_hard_edge_has_all_of_it_in_few_pixels():
    assert tracer.gradient(8, 8, bytes(64)) == (0, 0, 0)
    assert tracer.gradient(2, 2, bytes(4)) == (0, 0, 0)            # too small to have an inner pixel
    w = 40
    halves = bytes(255 if x >= w//2 else 0 for _ in range(w) for x in range(w))
    edge, texture, spread = tracer.gradient(w, w, halves)
    assert (edge, texture, spread) == (0, 0, 1)                    # two columns in forty: under one pixel in ten
    ramp = bytes(x*6 for _ in range(w) for x in range(w))
    edge, texture, spread = tracer.gradient(w, w, ramp)
    assert edge == texture == pytest.approx(12/510) and spread == pytest.approx(.1, abs=.01)   # the same all over


@needs_magick
def test_kind_measures_the_original_and_suggests_a_print_for_flat_inks_with_a_line(toy, tmp_path, capsys):
    before = sorted(tmp_path.iterdir())
    assert tracer.main(["toy", "--source", str(toy), "--kind"]) == 0
    measures, kind = capsys.readouterr().out.splitlines()
    found = re.fullmatch(r"colour ([\d.]+), line ([\d.]+), edge ([\d.]+), texture ([\d.]+), spread ([\d.]+)", measures)
    colour, line, edge, texture, spread = map(float, found.groups())
    assert kind.startswith("kind: print") and texture == 0 and spread > .9 and 0 < line < .2 and colour < 1
    assert sorted(tmp_path.iterdir()) == before


def test_a_setting_is_read_and_changed_in_the_record_that_holds_it():
    art = small(median=5, capture=tracer.Capture(levelled=(4, 90), saturation=120))
    assert (tracer.held(art, "median"), tracer.held(art, "saturation")) == (5, 120)
    changed = tracer.altered(art, median=3, saturation=140)
    assert (changed.median, changed.capture) == (3, tracer.Capture(levelled=(4, 90), saturation=140))
    assert tracer.altered(art, median=3).capture is art.capture and art.capture.saturation == 120   # the entry as it was
    assert tracer.CAPTURED == {"corners", "levelled", "saturation", "denoise"} and {"saturation", "denoise"} <= tracer.SETTABLE
    assert not tracer.CAPTURED & {f.name for f in dataclasses.fields(tracer.Artwork)}             # held once


@needs_magick
def test_measures_are_taken_before_an_entrys_levelling_and_resaturation(toy):
    art = tracer.ARTWORKS["toy"]
    lifted = tracer.altered(art, levelled=(10, 70), saturation=160)
    assert tracer.measured(lifted, toy) == tracer.measured(art, toy)


# ---------------- entries from a file ----------------

ENTRY = '''
[sketch]
kind = "woodcut"
path = "sketch.ppm"
sha256 = "abababababababababababababababababababababababababababababababab"
frame = [120, 80]
median = 5
region = [0, 0, 240, 160]
laid = ["paper", "ink", "tone"]
[sketch.palette]
paper = "#F0E8D0"
tone = "#808080"
ink = "#141210"
[sketch.only]
tone = [[0, 0, 60, 80]]
[sketch.levels.high]
tolerance = 1.2
[sketch.capture]
levelled = [4, 90.5]
corners = [[0, 0], [240, 0], [240, 160], [0, 160]]
'''


def entries_of(tmp_path, text: str):
    path = tmp_path / "entries.toml"
    path.write_text(text)
    return tracer.entries(path)


def test_the_number_settings_are_the_artworks_number_fields():
    assert {"median", "mode", "saturation", "tolerance", "min_area", "key_threshold", "fills_width", "grid"} <= tracer.NUMBERS
    assert not {"name", "palette", "line", "levels", "frame", "path", "kind", "treatment"} & tracer.NUMBERS


def test_a_file_enters_artworks_with_their_settings_inks_and_kind(tmp_path):
    (art,) = entries_of(tmp_path, ENTRY).values()
    assert (art.name, art.url, art.sha256, art.frame, art.kind) == ("sketch", "", "abababababababababababababababababababababababababababababababab", (120, 80), "woodcut")
    assert art.palette == (("paper", "#F0E8D0"), ("tone", "#808080"), ("ink", "#141210"))   # in the order written
    assert (art.median, art.mode, art.fills_width) == (5, .62, 1600)      # its own, then the kind's
    assert (art.capture.levelled, art.region, art.laid) == ((4, 90.5), (0, 0, 240, 160), ("paper", "ink", "tone"))
    assert art.capture == tracer.Capture(corners=((0, 0), (240, 0), (240, 160), (0, 160)), levelled=(4, 90.5))
    assert art.only == {"tone": ((0, 0, 60, 80),)}
    bare = entries_of(tmp_path, ENTRY[:ENTRY.index("[sketch.capture]")])["sketch"]
    assert bare.capture == tracer.Capture() and tracer.rectify(bare, Path("x"))[1:2] == ["-crop"]   # a scan: only its region
    assert art.levels == {"high": {"tolerance": 1.2}}                     # its own levels go over the kind's whole
    assert art.path == str(tmp_path.resolve() / "sketch.ppm")             # beside the file that names it


@pytest.mark.parametrize("change, said", [
    (("median = 5", "median = nan"), "sketch: median must be a number, not nan"),
    (("median = 5", "median = inf"), "sketch: median must be a number, not inf"),
    (("median = 5", "median = true"), "sketch: median must be a number, not True"),
    (("median = 5", 'median = "5"'), "sketch: median must be a number, not '5'"),
    (("median = 5", "medain = 5"), "sketch: unknown key 'medain'; did you mean 'median'?"),
    (("frame = [120, 80]", "frame = [120]"), "sketch: frame must be 2 whole numbers"),
    (("frame = [120, 80]", "frame = [120, 0]"), "sketch: frame must be a width and a height over 0"),
    (("frame = [120, 80]\n", ""), "sketch: frame is missing"),
    (('sha256 = "abababababababababababababababababababababababababababababababab"', "sha256 = 3"), "sketch: sha256 must be text, not 3"),
    (('sha256 = "abababababababababababababababababababababababababababababababab"', 'sha256 = "9f2c"'), "sketch: sha256 must be the original's SHA-256, 64 characters"),
    (('sha256 = "abababababababababababababababababababababababababababababababab"', 'sha256 = "ABABABABABABABABABABABABABABABABABABABABABABABABABABABABABABABAB"'), "sketch: sha256 must be the original's SHA-256, 64 characters"),
    (("frame = [120, 80]", "frame = [120.7, 80]"), "sketch: frame must be a whole number, not 120.7"),
    (("frame = [120, 80]", "frame = [120, true]"), "sketch: frame must be a number, not True"),
    (("median = 5", "fills_width = 240.5"), "sketch: fills_width must be a whole number, not 240.5"),
    (("median = 5", "coarseness = 0"), "sketch: coarseness must be 0.01 or more, not 0"),
    (("median = 5", "coarseness = nan"), "sketch: coarseness must be a number, not nan"),
    (("median = 5", "coarseness = true"), "sketch: coarseness must be a number, not True"),
    (("median = 5", 'coarseness = "2"'), "sketch: coarseness must be a number, not '2'"),
    (("region = [0, 0, 240, 160]", "region = [0, 0, 10.5, 10]"), "sketch: region must be a whole number, not 10.5"),
    (("region = [0, 0, 240, 160]", "region = [10, 0, 10, 10]"), "sketch: region must be a box in the original's pixels"),
    (("region = [0, 0, 240, 160]", "region = [-1, 0, 10, 10]"), "sketch: region must be a box in the original's pixels"),
    (("region = [0, 0, 240, 160]", "region = [0, 0, nan, 10]"), "sketch: region must be a number, not nan"),
    (('ink = "#141210"', 'ink = "black"'), "sketch: palette: ink must be a hex colour"),
    (('laid = ["paper", "ink", "tone"]', 'laid = ["paper", "sky"]'), "sketch: laid names sky, which the palette doesn't have"),
    (("tolerance = 1.2", "tolerance = nan"), "sketch: levels: high: tolerance must be a number, not nan"),
    (("tolerance = 1.2", "median = 3"), "sketch: levels: high: unknown key 'median'"),
    (("[sketch.levels.high]", "[sketch.levels.fine]"), "sketch: levels: unknown key 'fine'"),
    (('kind = "woodcut"', 'kind = "etching"'), "sketch: no kind 'etching'; there are print, painting, impasto, woodcut"),
    (('kind = "woodcut"', 'kind = 3'), "sketch: no kind 3; there are print, painting, impasto, woodcut"),
    (('kind = "woodcut"', 'kind = true'), "sketch: no kind True; there are print, painting, impasto, woodcut"),
    (('kind = "woodcut"', 'kind = nan'), "sketch: no kind nan; there are print, painting, impasto, woodcut"),
    (('kind = "woodcut"', 'kind = "woodcut"\ntreatment = "etching"'), "sketch: no treatment 'etching'; there are print, painting, impasto, woodcut"),
    (('kind = "woodcut"', 'kind = "woodcut"\ntreatment = inf'), "sketch: no treatment inf; there are print, painting, impasto, woodcut"),
    (('kind = "woodcut"', 'treatment = "woodcut"'), "sketch: treatment needs a kind, what the original is"),
    (('kind = "woodcut"', 'style = "woodcut"'), "sketch: unknown key 'style'"),
    (("levelled = [4, 90.5]", "levelled = [4, inf]"), "sketch: capture: levelled must be a number, not inf"),
    (("levelled = [4, 90.5]", "levelled = [4, nan]"), "sketch: capture: levelled must be a number, not nan"),
    (("levelled = [4, 90.5]", "levelled = [4, true]"), "sketch: capture: levelled must be a number, not True"),
    (("levelled = [4, 90.5]", 'levelled = "4"'), "sketch: capture: levelled must be 2 numbers, not '4'"),
    (("levelled = [4, 90.5]", "saturation = -1.5"), "sketch: capture: saturation must be 0 or more, not -1.5"),
    (("levelled = [4, 90.5]", "saturation = nan"), "sketch: capture: saturation must be a number, not nan"),
    (("levelled = [4, 90.5]", "denoise = -1"), "sketch: capture: denoise must be 0 or more, not -1"),
    (("levelled = [4, 90.5]", "denoise = 100.5"), "sketch: capture: denoise must be 100 or less, not 100.5"),
    (("levelled = [4, 90.5]", "denoise = nan"), "sketch: capture: denoise must be a number, not nan"),
    (("levelled = [4, 90.5]", "denoise = inf"), "sketch: capture: denoise must be a number, not inf"),
    (("levelled = [4, 90.5]", "denoise = true"), "sketch: capture: denoise must be a number, not True"),
    (("levelled = [4, 90.5]", 'denoise = "2"'), "sketch: capture: denoise must be a number, not '2'"),
    (("median = 5", "denoise = 2"), "sketch: denoise goes in the table [sketch.capture]"),
    (("levelled = [4, 90.5]", "saturation = inf"), "sketch: capture: saturation must be a number, not inf"),
    (("levelled = [4, 90.5]", "saturation = true"), "sketch: capture: saturation must be a number, not True"),
    (("levelled = [4, 90.5]", 'saturation = "140"'), "sketch: capture: saturation must be a number, not '140'"),
    (("levelled = [4, 90.5]", "level = [4, 90]"), "sketch: capture: unknown key 'level'; did you mean 'levelled'?"),
    (("levelled = [4, 90.5]", "median = 3"), "sketch: capture: unknown key 'median'"),
    (("corners = [[0, 0], [240, 0], [240, 160], [0, 160]]", "corners = [[0, 0], [240, 0]]"),
     "sketch: capture: corners must be four points, clockwise from the top left"),
    (("median = 5", "levelled = [4, 90]"), "sketch: levelled goes in the table [sketch.capture]"),
    (("median = 5", 'space = "oklab"'), "sketch: space must be one of sRGB, Oklab, not 'oklab'"),
    (("median = 5", "space = nan"), "sketch: space must be one of sRGB, Oklab, not nan"),
    (("median = 5", "median = -5"), "sketch: median must be 0 or more, not -5"),
    (("median = 5", "grid = 0"), "sketch: grid must be 1 or more, not 0"),
    (("tolerance = 1.2", "tolerance = -2"), "sketch: levels: high: tolerance must be 0 or more, not -2"),
    (("tolerance = 1.2", "grid = 0"), "sketch: levels: high: grid must be 1 or more, not 0"),
    (("tolerance = 1.2", "grid = 1.5"), "sketch: levels: high: grid must be a whole number, not 1.5"),
    (("tolerance = 1.2", "min_area = nan"), "sketch: levels: high: min_area must be a number, not nan"),
    (("tolerance = 1.2", "min_area = true"), "sketch: levels: high: min_area must be a number, not True"),
    (("tolerance = 1.2", 'min_area = "9"'), "sketch: levels: high: min_area must be a number, not '9'"),
    (("tolerance = 1.2", "coarseness = nan"), "sketch: levels: high: coarseness must be a number, not nan"),
    (("tolerance = 1.2", "coarseness = 0"), "sketch: levels: high: coarseness must be 0.01 or more, not 0"),
    (("median = 5", "budgets = {high = nan}"), "sketch: budgets: high must be a number, not nan"),
    (("median = 5", "budgets = {high = inf}"), "sketch: budgets: high must be a number, not inf"),
    (("median = 5", "budgets = {high = true}"), "sketch: budgets: high must be a number, not True"),
    (("median = 5", 'budgets = {high = "300"}'), "sketch: budgets: high must be a number, not '300'"),
    (("median = 5", "budgets = {high = 0}"), "sketch: budgets: high must be from 1 to 100000 kilobytes, not 0"),
    (("median = 5", "budgets = {high = 1e6}"), "sketch: budgets: high must be from 1 to 100000 kilobytes, not 1000000.0"),
    (("median = 5", "budgets = {fine = 300}"), "sketch: budgets: unknown key 'fine'"),
    (("median = 5", "budgets = 300"),
     "sketch: budgets must be a table of levels and what each may weigh, in kilobytes, not 300"),
    (("median = 5", "fills_width = 0"), "sketch: fills_width must be 1 or more, not 0"),
    (("median = 5", "saturation = 140"), "sketch: saturation goes in the table [sketch.capture]"),
    (("median = 5", "key_threshold = 1e300"), "sketch: key_threshold must be a number, not 1e+300"),
    (("median = 5", "space = inf"), "sketch: space must be one of sRGB, Oklab, not inf"),
    (("median = 5", "space = true"), "sketch: space must be one of sRGB, Oklab, not True"),
    (("median = 5", "space = 3"), "sketch: space must be one of sRGB, Oklab, not 3"),
])
def test_an_entry_that_is_wrong_is_refused_by_file_name_and_key(tmp_path, change, said):
    assert change[0] in ENTRY
    with pytest.raises(ValueError, match=re.escape("entries.toml: " + said)):
        entries_of(tmp_path, ENTRY.replace(*change))


@pytest.mark.parametrize("given, shown", [("3", "3"), ("true", "True"), ('"photo"', "'photo'"), ("[4, 90]", "[4, 90]")])
def test_a_capture_that_isnt_a_table_is_refused(tmp_path, given, shown):
    text = ENTRY[:ENTRY.index("[sketch.capture]")].replace("median = 5", f"median = 5\ncapture = {given}")
    with pytest.raises(ValueError, match=re.escape(f"sketch: capture must be a table of corners, denoise, levelled, saturation, not {shown}")):
        entries_of(tmp_path, text)


def test_a_file_that_isnt_toml_or_isnt_there_is_refused(tmp_path):
    with pytest.raises(ValueError, match="can't be read as entries"):
        entries_of(tmp_path, "[sketch\n")
    with pytest.raises(ValueError, match="can't be read as entries"):
        tracer.entries(tmp_path / "missing.toml")
    with pytest.raises(ValueError, match="entries.toml: sketch must be a table of settings, not 3"):
        entries_of(tmp_path, "sketch = 3\n")


@pytest.fixture
def toy_entries(tmp_path):
    """The toy picture as a file, and a file that enters it under the name `tried`, by its path."""
    data = toy_picture()
    (tmp_path / "toy.ppm").write_bytes(data)
    path = tmp_path / "entries.toml"
    path.write_text(f'''
[tried]
path = "toy.ppm"
sha256 = "{hashlib.sha256(data).hexdigest()}"
frame = [120, 80]
line = "#141210"
fills_width = 240
key_width = 480
median = 12.5
mode = 12.5
key_window = 31.25
[tried.palette]
paper = "#F0E8D0"
sea = "#2F5F9F"
sun = "#D0402F"
[tried.levels.low]
tolerance = 6.25
min_area = 138.889
key_tolerance = 3.125
key_min_area = 34.722
''')
    return path


@needs_magick
def test_an_entry_from_a_file_is_traced_from_the_file_it_names(toy_entries, tmp_path, capsys):
    out = tmp_path / "stages"
    assert tracer.main(["tried", "--config", str(toy_entries), "--stages", str(out)]) == 0
    assert {"1-rectify.png", "2-quantise.png", "4-low.svg"} <= {Path(v).name for v in capsys.readouterr().out.split()}
    assert tracer.main(["tried", "--config", str(toy_entries), "--kind"]) == 0
    assert "kind: print" in capsys.readouterr().out


@needs_magick
def test_an_entry_that_names_no_kind_is_traced_as_the_kind_its_measures_suggest_and_says_so(toy_entries, monkeypatch, capsys):
    seen = []
    monkeypatch.setattr(tracer, "pixels", lambda art, original, engine, *more, **kw: seen.append(art) or (_ for _ in ()).throw(SystemExit("seen")))
    def run(*flags):
        with pytest.raises(SystemExit, match="seen"):
            tracer.main(["tried", "--config", str(toy_entries), "--score", *flags])
        return seen[-1], capsys.readouterr().err
    art, err = run()
    assert "tried names no kind: traced as a print, which its measures suggest" in err
    assert (art.kind, art.median, set(art.levels)) == ("print", 12.5, {"low"})   # its own stay over the kind's
    art, err = run("--set", "median=5", "--draft", "0.5")   # and a run's changes over those
    assert (art.kind, art.fills_width) == ("print", 120) and "traced as a print" in err
    assert run("--set", "median=5")[0].median == 5
    art, err = run("--kind", "woodcut")                       # a kind on the command line goes over the measures
    assert art.kind == "woodcut" and "names no kind" not in err
    art, err = run("--as", "woodcut")                         # a treatment doesn't: what it is still has to be found
    assert (art.kind, art.treatment, art.line) == ("print", "woodcut", None) and "traced as a print" in err
    toy_entries.write_text(toy_entries.read_text().replace("[tried]", '[tried]\nkind = "painting"'))
    art, err = run()
    assert (art.kind, art.space) == ("painting", "Oklab") and "names no kind" not in err


@needs_magick
def test_a_kindless_entry_is_measured_for_bench_and_tune_and_not_for_a_suggestion(toy_entries, monkeypatch, capsys):
    seen = []
    monkeypatch.setattr(tracer, "bench_one", lambda art, cache, budget=None, engine="magick", fitter="python": seen.append(art) or "stopped")
    assert tracer.main(["tried", "--config", str(toy_entries), "--bench"]) == 1
    assert seen[0].kind == "print" and "tried names no kind: traced as a print" in capsys.readouterr().err
    monkeypatch.setattr(tracer, "tune_one", lambda art, original, budget, engine="magick", fitter="python": seen.append(art) or [])
    assert tracer.main(["tried", "--config", str(toy_entries), "--tune", "median=4.17,12.5"]) == 0
    assert [a.kind for a in seen[1:]] == ["print", "print"] and "traced as a print" in capsys.readouterr().err
    assert tracer.main(["tried", "--config", str(toy_entries), "--kind"]) == 0
    assert "names no kind" not in capsys.readouterr().err


@needs_magick
def test_a_trace_that_is_kept_is_refused_until_its_entry_names_a_kind(toy_entries, toy, tmp_path, monkeypatch, capsys):
    out = tmp_path / "kept.json"
    with pytest.raises(SystemExit):
        tracer.main(["tried", "--config", str(toy_entries), "--budget", "50", "-o", str(out)])
    assert ("tried names no kind, and a trace that is kept is made from its entry: write its kind there. It looks "
            "like a print, which its measures suggest") in capsys.readouterr().err and not out.exists()
    monkeypatch.setitem(tracer.ARTWORKS, "toy", dataclasses.replace(tracer.ARTWORKS["toy"], kind=None))
    before = sorted(tracer.ART.iterdir())
    for flags in ([], ["--check"]):   # with no original to measure, it points at --kind
        with pytest.raises(SystemExit):
            tracer.main(["toy", *flags])
        assert "toy names no kind" in (err := capsys.readouterr().err) and "--kind suggests one" in err
    with pytest.raises(SystemExit):
        tracer.main(["toy", "--source", str(toy)])
    assert "It looks like a print" in capsys.readouterr().err and sorted(tracer.ART.iterdir()) == before


@pytest.mark.parametrize("mode", [[], ["--check"]])
def test_no_trace_of_an_entry_from_a_file_is_written_to_the_package_or_checked(toy_entries, mode, capsys):
    before = sorted(tracer.ART.iterdir())
    with pytest.raises(SystemExit):
        tracer.main(["tried", "--config", str(toy_entries), *mode])
    assert "tried is entered in entries.toml, not vendored" in capsys.readouterr().err
    assert sorted(tracer.ART.iterdir()) == before


def test_an_entrys_file_must_be_the_one_its_hash_names(toy_entries, tmp_path):
    (tmp_path / "toy.ppm").write_bytes(toy_picture()[:-3] + b"\x00\x00\x00")
    with pytest.raises(SystemExit, match="isn't tried's original: its SHA-256 is"):
        tracer.main(["tried", "--config", str(toy_entries), "--stages", str(tmp_path / "s")])


def test_a_file_cant_enter_a_name_the_script_has_and_an_unknown_name_lists_them_all(toy_entries, capsys):
    toy_entries.write_text(toy_entries.read_text().replace("[tried", "[great-wave"))
    with pytest.raises(SystemExit):
        tracer.main(["great-wave", "--config", str(toy_entries), "--kind"])
    assert "entries.toml enters great-wave, which this script already has" in capsys.readouterr().err
    toy_entries.write_text(toy_entries.read_text().replace("[great-wave", "[tried"))
    with pytest.raises(SystemExit):
        tracer.main(["nothing", "--config", str(toy_entries), "--kind"])
    err = capsys.readouterr().err
    assert "no artwork 'nothing'; there are" in err and "tried" in err and "great-wave" in err


# ---------------- the bench: every entry traced and scored ----------------

BENCH_LINE = (r"(\w+) (\w+): ([\d,]+) bytes, ([\d,]+) gzipped, colour ([\d.]+)%, structure ([\d.]+), "
              r"accents [\d.]+%(?:, line [\d.]+ kept, [\d.]+ stray)?, [\d.]+ s")


@pytest.fixture
def kept(toy, tmp_path):
    """A folder of originals holding the toy picture under its hash's first sixteen characters."""
    folder = tmp_path / "originals"
    folder.mkdir()
    (folder / (tracer.ARTWORKS["toy"].sha256[:16] + ".ppm")).write_bytes(toy.read_bytes())
    return folder


@needs_magick
@needs_rsvg
def test_bench_traces_and_scores_each_artwork_named_and_writes_its_table(kept, toy_entries, tmp_path, capsys):
    out = tmp_path / "bench.csv"
    before = sorted(tracer.ART.iterdir())
    args = ["toy", "tried", "--config", str(toy_entries), "--originals", str(kept), "--bench", "-o", str(out)]
    assert tracer.main(args) == 0
    lines = capsys.readouterr().out.splitlines()
    assert re.fullmatch(r"toy: pixels sorted in [\d.]+ s", lines[0])
    found = [m.groups() for m in map(re.compile(BENCH_LINE).fullmatch, lines) if m]
    assert [v[:2] for v in found] == [("toy", "rough"), ("toy", "low"), ("tried", "low")]   # the levels each has
    assert re.fullmatch(r"3 traces of 2 artworks in \d+ s", lines[-1])
    table = out.read_text().splitlines()
    assert table[0] == "artwork,level,bytes,gzipped,colour,structure,accents,coarser,kept,stray,focus_colour,focus_structure" and len(table) == 4
    rough, low = (v.split(",") for v in table[1:3])
    assert 0 < float(rough[8]) <= float(low[8]) <= 1 and 0 <= float(low[9]) < .5   # the toy's line, mostly kept
    assert int(rough[2]) < int(low[2]) and 0 < int(low[3]) < int(low[2])       # gzipped is the smaller
    assert 0 < float(low[5]) < float(rough[5])                                # the finer level is nearer
    assert table[2].split(",")[2:] == table[3].split(",")[2:]                 # one picture, entered twice alike
    assert sorted(tracer.ART.iterdir()) == before                             # no trace is written
    first = out.read_text()
    assert tracer.main(args) == 0 and out.read_text() == first                # a second run writes the same table


@needs_magick
@needs_rsvg
def test_bench_with_no_name_takes_every_entry_and_leaves_out_one_with_no_original(kept, monkeypatch, capsys):
    toy = tracer.ARTWORKS["toy"]
    gone = dataclasses.replace(toy, name="gone", sha256="0"*64)
    monkeypatch.setattr(tracer, "ARTWORKS", {"toy": toy, "gone": gone})
    assert tracer.main(["--bench", "--originals", str(kept)]) == 1
    said = capsys.readouterr()
    assert "gone: left out: gone's original isn't published" in said.err
    assert said.out.splitlines()[-1].endswith("; left out gone") and "2 traces of 1 artworks" in said.out


@needs_magick
@needs_rsvg
def test_bench_writes_the_same_table_with_several_artworks_at_once(kept, toy_entries, tmp_path, capsys):
    one, two = tmp_path / "one.csv", tmp_path / "two.csv"
    args = ["toy", "tried", "--config", str(toy_entries), "--originals", str(kept), "--bench"]
    assert tracer.main([*args, "-o", str(one)]) == 0
    alone = capsys.readouterr().out.splitlines()
    assert tracer.main([*args, "--jobs", "2", "-o", str(two)]) == 0
    together = capsys.readouterr().out.splitlines()
    assert two.read_text() == one.read_text() and len(one.read_text().splitlines()) == 4
    names = lambda lines: [v.split(":")[0] for v in lines[:-1]]
    assert names(together) == names(alone)                                    # printed in the order named


def test_a_benchs_table_leaves_out_the_seconds():
    rows = [tracer.Benched("disc", "low", 1234, 321, 7.9386, .29056, 12.3456, 1.5)]
    assert tracer.bench_csv(rows) == ("artwork,level,bytes,gzipped,colour,structure,accents,coarser,kept,stray,focus_colour,focus_structure\n"
                                      "disc,low,1234,321,7.939,0.29056,12.346,,,,,\n")
    assert tracer.bench_line(rows[0]) == ("disc low: 1,234 bytes, 321 gzipped, colour 7.94%, structure 0.2906, "
                                          "accents 12.35%, 1.5 s")


def test_a_benchs_table_has_the_line_kept_and_stray_where_the_artwork_has_a_line():
    row = tracer.Benched("disc", "fit", 1234, 321, 7.9386, .29056, 12.3456, 1.5, 2.25, tracer.Line(kept=.81234, stray=.00456))
    assert tracer.bench_csv([row]).splitlines()[1] == "disc,fit,1234,321,7.939,0.29056,12.346,2.250,0.8123,0.0046,,"
    assert tracer.bench_line(row) == ("disc fit: 1,234 bytes, 321 gzipped, colour 7.94%, structure 0.2906, accents 12.35%, "
                                      "line 0.812 kept, 0.005 stray, 2.25 times as coarse as its finest level, 1.5 s")


@pytest.mark.parametrize("args, said", [
    ([], "name one artwork; only --bench takes several"),
    (["great-wave", "mona-lisa", "--score"], "name one artwork; only --bench takes several"),
    (["great-wave", "nothing", "--bench"], "no artwork 'nothing'"),
    (["great-wave", "--bench", "--source", "x.jpg"], "--source is one artwork's original"),
    (["great-wave", "--score", "-o", "x.csv"], "-o goes with --budget or --bench"),
    (["great-wave", "--budget", "200"], "--budget needs -o"),
    (["great-wave", "--bench", "--budget", "0"], "--budget takes kilobytes, from 1 to 100000"),
    (["great-wave", "--bench", "--budget", "nan"], "--budget takes kilobytes, from 1 to 100000"),
    (["great-wave", "--score", "--jobs", "2"], "--jobs takes 1 or more, and goes with --bench"),
    (["great-wave", "--bench", "--jobs", "0"], "--jobs takes 1 or more, and goes with --bench"),
    (["great-wave", "--bench", "--draft", "0"], "--draft takes from 0.1 to 1"),
    (["great-wave", "--bench", "--draft", "1.5"], "--draft takes from 0.1 to 1"),
    (["great-wave", "--bench", "--draft", "nan"], "--draft takes from 0.1 to 1"),
    (["great-wave", "--draft", "0.5"], "--draft goes with --bench, --score, --stages or --tune"),
    (["great-wave", "--set", "space=Oklab"], "--set goes with --bench, --score, --stages or --tune"),
    (["great-wave", "--check", "--set", "space=Oklab"], "--set goes with --bench, --score, --stages or --tune"),
    (["great-wave", "--bench", "--set", "space"], "--set takes SETTING=VALUE, the setting one of "),
    (["great-wave", "--bench", "--set", "palette=3"], "--set takes SETTING=VALUE, the setting one of "),
    (["great-wave", "--bench", "--set", "tolerance=3"], "--set takes SETTING=VALUE, the setting one of "),
    (["great-wave", "--bench", "--set", "space=oklab"], "--set space must be one of sRGB, Oklab, not 'oklab'"),
    (["great-wave", "--bench", "--set", "line"], "--set takes SETTING=VALUE, the setting one of "),
    (["great-wave", "--bench", "--set", "line="], "--set line takes none, to trace an artwork without its line, not ''"),
    (["great-wave", "--bench", "--set", "line=None"], "--set line takes none, to trace an artwork without its line, not 'None'"),
    (["great-wave", "--bench", "--set", "line=#000000"], "--set line takes none, to trace an artwork without its line, not '#000000'"),
    (["great-wave", "--bench", "--set", "line=true"], "--set line takes none, to trace an artwork without its line, not 'true'"),
    (["great-wave", "--bench", "--set", "line=nan"], "--set line takes none, to trace an artwork without its line, not 'nan'"),
    (["great-wave", "--tune", "line"], "--tune takes one of "),
    (["great-wave", "--bench", "--set", "space="], "--set space must be one of sRGB, Oklab, not ''"),
    (["great-wave", "--bench", "--set", "median=nan"], "--set median must be a number, not nan"),
    (["great-wave", "--bench", "--set", "median=inf"], "--set median must be a number, not inf"),
    (["great-wave", "--bench", "--set", "median=true"], "--set median must be a number, not 'true'"),
    (["great-wave", "--bench", "--set", "median="], "--set median must be a number, not ''"),
    (["great-wave", "--bench", "--set", "fills_width=5.5"], "--set fills_width must be a whole number, not 5.5"),
    (["great-wave", "--bench", "--set", "median=-5"], "--set median must be 0 or more, not -5"),
    (["great-wave", "--bench", "--set", "denoise=101"], "--set denoise must be 100 or less, not 101"),
    (["great-wave", "--bench", "--set", "denoise=-2"], "--set denoise must be 0 or more, not -2"),
    (["great-wave", "--bench", "--set", "key_threshold=-0.5"], "--set key_threshold must be 0 or more, not -0.5"),
    (["great-wave", "--bench", "--set", "fills_width=0"], "--set fills_width must be 1 or more, not 0"),
    (["great-wave", "--bench", "--set", "key_width=-2400"], "--set key_width must be 1 or more, not -2400"),
    (["great-wave", "--bench", "--set", "median=" + "9"*400], "--set median must be a number, not 9999999999999999999999999999999999999..."),
    (["great-wave", "--bench", "--set", "median=1e12"], "--set median must be a number, not 1000000000000.0"),
    (["great-wave", "--tune", "median=-3,5"], "--tune median must be 0 or more, not -3"),
    (["great-wave", "--tune", "median=" + "9"*400], "--tune median must be a number, not 9999999999999999999999999999999999999..."),
    (["great-wave", "--check", "--draft", "0.5"], "--draft goes with --bench, --score, --stages or --tune"),
    (["great-wave", "--tune", "palette"], "--tune takes one of "),
    (["great-wave", "--tune", "tolerance"], "--tune takes one of "),
    (["great-wave", "--tune", ""], "--tune takes one of "),
    (["great-wave", "--tune", "median=3,nan"], "--tune median must be a number, not nan"),
    (["great-wave", "--tune", "median=inf"], "--tune median must be a number, not inf"),
    (["great-wave", "--tune", "median=true"], "--tune median must be a number, not 'true'"),
    (["great-wave", "--tune", "median="], "--tune median must be a number, not ''"),
    (["great-wave", "--tune", "fills_width=5.5"], "--tune fills_width must be a whole number, not 5.5"),
    (["great-wave", "--tune", "space=lab"], "--tune space must be one of sRGB, Oklab, not 'lab'"),
    (["great-wave", "--tune", "median=5.83"], "--tune median: nothing either side of 5.83 to try; give values, median=A,B"),
    (["great-wave", "--tune", "decimals"], "--tune decimals: nothing either side of 0 to try"),
    (["great-wave", "--tune", "median", "--check"], "--bench and --tune are one"),
    (["great-wave", "--tune", "median", "--bench"], "--bench and --tune are one"),
    (["great-wave", "--tune", "median", "-o", "x.csv"], "-o goes with --budget or --bench"),
    (["great-wave", "mona-lisa", "--tune", "median"], "name one artwork"),
])
def test_bench_and_the_names_it_takes_are_refused_where_they_dont_fit(args, said, capsys):
    with pytest.raises(SystemExit):
        tracer.main(args)
    assert said in capsys.readouterr().err


@needs_magick
def test_an_original_kept_in_a_folder_is_used_without_a_source(kept, capsys):
    assert tracer.main(["toy", "--originals", str(kept), "--kind"]) == 0
    assert "kind: print" in capsys.readouterr().out
    (kept / (tracer.ARTWORKS["toy"].sha256[:16] + ".ppm")).write_bytes(b"not it")
    with pytest.raises(SystemExit, match="isn't toy's original"):
        tracer.main(["toy", "--originals", str(kept), "--kind"])


# ---------------- a draft: the same trace from fewer pixels ----------------

def test_a_draft_scales_the_two_widths_and_every_size_follows_them():
    art = dataclasses.replace(small(), fills_width=1200, key_width=1600, median=5.83, mode=4.17, key_smooth=0,
                              key_window=19.38, tolerance=1.667, key_tolerance=1.875, min_area=27.778,
                              key_min_area=31.25, spray_min_area=9.375,
                              levels={"low": dict(grid=1, tolerance=3.333, min_area=111.111, key_min_area=78.125)})
    full = tracer.sizes(art)
    assert (full.median, full.mode, full.key_smooth, full.key_window) == (7, 5, 0, 31)
    assert (full.tolerance, full.key_tolerance, full.min_area, full.key_min_area, full.spray_min_area) == (2, 3, 40, 80, 24)
    half = tracer.drafted(art, .5)
    assert (half.fills_width, half.key_width) == (600, 800)
    assert dataclasses.replace(half, fills_width=1200, key_width=1600) == art   # nothing else is touched, its levels neither
    sized = tracer.sizes(half)
    assert (sized.median, sized.mode, sized.key_window) == (3, 3, 15)           # odd windows, the nearest
    assert sized.key_smooth == 0                                               # no smoothing stays none
    assert (sized.tolerance, sized.key_tolerance) == (1, 1.5)
    assert (sized.min_area, sized.key_min_area, sized.spray_min_area) == (10, 20, 6)   # areas go by the square
    low = tracer.sizes(tracer.at_level(half, "low"))
    assert (low.tolerance, low.min_area, low.key_min_area) == (2, 40, 50)
    assert tracer.drafted(art, 1) == art
    tenth = tracer.sizes(tracer.drafted(art, .1))
    assert tenth.median == 1 and tenth.key_window == 3                          # never under 1


def test_a_size_is_a_share_of_the_width_it_is_worked_at_and_comes_to_pixels_in_one_place():
    art = tracer.ARTWORKS["great-wave"]
    high = tracer.sizes(tracer.at_level(art, "high"))
    assert (high.median, high.mode, high.key_smooth, high.key_window) == (7, 7, 0, 25)
    assert (high.tolerance, high.key_tolerance, high.min_area, high.key_min_area, high.spray_min_area) == (1.5, 2.5, 30, 50, 40)
    assert type(high.median) is int and tracer.SIZED == {f.name for f in dataclasses.fields(tracer.Sizes)}
    # the line and the spray are found at the key's width, the rest at the fills'
    assert {k for k in tracer.SIZED if tracer.width_of(art, k) == art.key_width} == {
        "key_smooth", "key_window", "key_tolerance", "key_min_area", "spray_min_area"}
    wide = tracer.sizes(dataclasses.replace(tracer.at_level(art, "high"), fills_width=2400))
    assert (wide.median, wide.tolerance, wide.key_window) == (13, 3, 25)   # the same picture from more pixels; the key's stay
    assert tracer.sizes(small(min_area=8.333, fills_width=1200)).min_area == 12   # rounded: not 11.99952


@pytest.mark.parametrize("size, odd", [(.2, 1), (1, 1), (1.9, 1), (2.1, 3), (3.5, 3), (4.1, 5), (15.5, 15), (16.5, 17)])
def test_a_window_is_the_nearest_odd_number(size, odd):
    assert tracer._odd(size) == odd


def test_the_values_tried_either_side_of_a_setting_are_steps_that_suit_it():
    assert tracer.either_side("median", 7) == [3, 5, 7, 9, 11]
    assert tracer.either_side("median", 3) == [1, 3, 5, 7]                 # never under one pixel, always odd
    assert tracer.either_side("key_window", 25) == [13, 19, 25, 31, 37]    # a wide window takes wider steps
    assert tracer.either_side("key_smooth", 0) == [0, 3, 5]                # none, then the smallest two
    assert tracer.either_side("key_threshold", 9) == [4.5, 6.75, 9, 11.25, 13.5]
    assert tracer.either_side("fills_width", 1200) == [600, 900, 1200, 1500, 1800]
    assert tracer.either_side("space", "sRGB") == ["sRGB", "Oklab"]
    assert tracer.either_side("decimals", 0) == [0]


def test_tuning_takes_a_setting_alone_or_with_values_and_always_tries_the_entrys_own():
    art = tracer.ARTWORKS["great-wave"]
    # a window is stepped in pixels, 3 to 11 round its 7, and each written as a share of the width
    assert tracer.tuning(art, "median") == ("median", [2.5, 4.17, art.median, 7.5, 9.17])
    assert [tracer.sizes(tracer.altered(art, median=v)).median for v in tracer.tuning(art, "median")[1]] == [3, 5, 7, 9, 11]
    assert tracer.tuning(art, "key_threshold") == ("key_threshold", tracer.either_side("key_threshold", art.key_threshold))
    key, values = tracer.tuning(art, "median=11,3")
    assert key == "median" and values == sorted({3, 11, art.median})
    assert tracer.tuning(art, "space=Oklab") == ("space", ["Oklab", "sRGB"])


def row(level: str, colour: float, structure: float) -> "tracer.Benched":
    return tracer.Benched("x", level, 1000, 300, colour, structure, 2*colour, 1.0, 1.5 if level == "fit" else None)


def test_a_tuned_value_is_suggested_only_when_it_beats_the_entrys_by_more_than_noise():
    as_entered = [row("high", 5.0, .200), row("fit", 5.0, .210)]
    def verdict(*others, fitted=True):
        results = [(5, as_entered), *[(v, [row("high", c, s), row("fit", c, s)]) for v, c, s in others]]
        return tracer.tuned_verdict("median", 5, results, fitted)
    assert verdict((3, 5.0, .206), (7, 5.1, .212)).startswith("none of these beats median 5, as entered")   # 0.004 is noise
    assert verdict((3, 5.0, .200)).startswith("median 3 does better than 5, as entered, fitted to one size: "
                                              "structure 0.2000 against 0.2100, colour 5.00% against 5.00%")
    assert verdict((3, 4.7, .212)).startswith("median 3 does better")       # colour alone, by over 0.2
    assert verdict((3, 5.3, .190)).startswith("none of these beats")        # better structure, colour worse by over 0.2
    assert verdict((3, 4.7, .220)).startswith("none of these beats")        # and the other way round
    assert verdict((3, 5.0, .200), (7, 5.0, .190)).startswith("median 7 does better")    # of two, the better
    # with no fitted traces the finest level's are compared, and it says sizes differ
    assert "at the finest level, where sizes differ" in verdict((3, 5.0, .180), fitted=False)
    assert tracer.tuned_verdict("median", 5, [(3, as_entered)], True) == "median 5, as entered, has no trace to compare with"


def test_a_tuned_values_line_gives_its_finest_level_and_its_fit():
    line = tracer.tuned_line("median", 5, [row("low", 6.0, .3), row("high", 5.0, .2), row("fit", 5.5, .25)], own=True)
    assert line == ("median 5: high 1,000 bytes, colour 5.00%, structure 0.2000, accents 10.00%; "
                    "fit colour 5.50%, structure 0.2500, accents 11.00%, 1.50 times as coarse (as entered)")
    assert tracer.tuned_line("median", 3, [], own=False) == "median 3: no trace"


@needs_magick
@needs_rsvg
def test_tune_traces_each_value_scores_it_and_says_which_to_prefer(toy, tmp_path, capsys):
    before = sorted(tmp_path.iterdir())
    assert tracer.main(["toy", "--source", str(toy), "--tune", "median=4.17,20.83"]) == 0
    *lines, said = capsys.readouterr().out.splitlines()
    assert [line.split(":")[0] for line in lines] == ["median 4.17", "median 12.5", "median 20.83"]     # the entry's among them
    assert lines[1].endswith("(as entered)") and all(re.search(r": low [\d,]+ bytes, colour [\d.]+%, structure [\d.]+", v) for v in lines)
    assert "median" in said and "as entered" in said and sorted(tmp_path.iterdir()) == before   # nothing written
    assert tracer.main(["toy", "--source", str(toy), "--tune", "median=4.17,20.83", "--budget", "1.5", "--jobs", "2"]) == 0
    *fitted, said = capsys.readouterr().out.splitlines()
    assert all("; fit colour " in v and v.split(";")[0] == w.split(";")[0].removesuffix(" (as entered)")
               for v, w in zip(fitted, lines))                                                 # the same levels, and a fit each
    assert "fitted to one size" in said


@needs_magick
@needs_rsvg
def test_tune_warns_that_the_scores_cant_judge_a_setting_of_the_line(toy, capsys):
    assert tracer.main(["toy", "--source", str(toy), "--tune", "key_threshold=7,11"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[-1].startswith("key_threshold sets the line, and both scores reward a line that is thinner or left out")
    assert "3-key.png" in out[-1]
    assert tracer.main(["toy", "--source", str(toy), "--tune", "median=4.17,20.83"]) == 0
    assert "sets the line" not in capsys.readouterr().out                     # a setting of the fills is judged
    assert tracer.LINE_SETTINGS <= tracer.SETTABLE


@needs_magick
@needs_rsvg
def test_tune_says_when_a_draft_makes_two_values_one_setting(toy, capsys):
    assert tracer.main(["toy", "--source", str(toy), "--tune", "median=4.17,20.83", "--draft", "0.5"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[-1] == "at this width 4.17 and 12.5 are one setting, the same window in pixels: tune median at full size"


def test_a_setting_given_on_the_command_line_is_read_as_an_entries_would_be():
    assert tracer.setting("space=Oklab") == ("space", "Oklab")
    assert tracer.setting("median=5") == ("median", 5) and tracer.setting("median=5.0") == ("median", 5)
    assert tracer.setting("key_threshold=7.5") == ("key_threshold", 7.5)
    assert "tolerance" not in tracer.SETTABLE and "space" in tracer.SETTABLE      # a level sets its own tolerance
    assert tracer.setting("line=none") == ("line", None)                           # taken away, never recoloured


@needs_magick
@needs_rsvg
def test_set_changes_a_setting_for_the_run_and_for_every_artwork_benched(tmp_path, monkeypatch, capsys):
    art, path = flat(tmp_path, "#00FF80", levels={"low": dict(tolerance=1, min_area=1)})
    monkeypatch.setitem(tracer.ARTWORKS, "flat", art)
    said = lambda *more: (tracer.main(["flat", "--source", str(path), "--score", *more]), capsys.readouterr().out)[1]
    as_green, as_paper = said(), said("--set", "space=Oklab")
    assert as_green != as_paper and said("--set", "space=sRGB") == as_green
    assert monkeypatch is not None and tracer.ARTWORKS["flat"].space == "sRGB"    # the entry itself is as it was
    colour = lambda line: float(re.search(r"colour ([\d.]+)%", line).group(1))
    assert colour(as_paper) < colour(as_green)                                     # drawn lime, it is nearer the picture


@needs_magick
@needs_rsvg
def test_a_draft_is_scored_in_the_same_frame_from_fewer_pixels(toy, tmp_path, capsys):
    assert tracer.main(["toy", "--source", str(toy), "--score"]) == 0
    full = capsys.readouterr().out.splitlines()
    assert tracer.main(["toy", "--source", str(toy), "--score", "--draft", "0.5"]) == 0
    draft = capsys.readouterr().out.splitlines()
    structure = lambda line: float(re.search(r"structure ([\d.]+)", line).group(1))
    assert len(draft) == len(full) == 2
    assert all(0 < structure(d) < 2.5*structure(f) + .1 for d, f in zip(draft, full))   # rougher, the same picture
    out = tmp_path / "stages"
    assert tracer.main(["toy", "--source", str(toy), "--stages", str(out), "--draft", "0.5"]) == 0
    size = tracer.magick(str(out / "2-quantise.png"), "-format", "%w %h", "info:").decode()
    assert size == "120 80"                                                   # half the toy's fills_width of 240


# ---------------- the headline: every picture's trace fitted to one size ----------------

@needs_magick
@needs_rsvg
def test_bench_with_a_budget_adds_a_trace_fitted_to_it(kept, tmp_path, capsys):
    out = tmp_path / "bench.csv"
    assert tracer.main(["toy", "--originals", str(kept), "--bench", "--budget", "1.5", "-o", str(out)]) == 0
    lines = capsys.readouterr().out.splitlines()
    fitted = [v for v in lines if v.startswith("toy fit:")]
    assert len(fitted) == 1 and re.search(r", [\d.]+ times as coarse as its finest level, [\d.]+ s$", fitted[0])
    rows = [v.split(",") for v in out.read_text().splitlines()[1:]]
    assert [r[1] for r in rows] == ["rough", "low", "fit"]
    rough, low, fit = rows
    assert rough[7] == low[7] == "" and .25 <= float(fit[7]) <= 8          # only the fitted row says how coarse
    assert int(fit[2]) <= 1500                                             # it fits the budget,
    assert 0 < float(fit[5]) < 1                                           # and is scored like the levels


@needs_magick
@needs_rsvg
def test_a_fitted_trace_spends_a_larger_budget_on_detail_finer_than_the_finest_level(kept, tmp_path, capsys):
    small_, large = tmp_path / "small.csv", tmp_path / "large.csv"
    assert tracer.main(["toy", "--originals", str(kept), "--bench", "--budget", "1.5", "-o", str(small_)]) == 0
    assert tracer.main(["toy", "--originals", str(kept), "--bench", "--budget", "500", "-o", str(large)]) == 0
    capsys.readouterr()
    last = lambda path: path.read_text().splitlines()[-1].split(",")
    low = large.read_text().splitlines()[2].split(",")
    assert float(last(large)[7]) == .25 and int(last(large)[2]) >= int(low[2])     # as fine as it may go
    assert float(last(small_)[7]) > 1 and int(last(small_)[2]) < int(low[2])       # coarser than its finest level
    assert float(last(large)[5]) <= float(last(small_)[5])                         # and the finer is nearer


@needs_magick
@needs_rsvg
def test_an_artwork_too_big_for_the_budget_keeps_its_levels_and_has_no_fitted_row(kept, tmp_path, capsys):
    rows = tracer.benched(tracer.ARTWORKS["toy"], next(kept.iterdir()), tmp_path, budget=10)[1]
    assert [r.level for r in rows] == ["rough", "low"] and "can't be traced in 10 bytes" in capsys.readouterr().err


def test_a_budget_is_fitted_from_finer_than_the_settings_when_told():
    art = small()
    px = wobbly()
    text, by = tracer.within(art, px, 10**9)
    assert by == 1 and text == tracer.document(art, px)                    # as before: no finer than the settings
    finer, by = tracer.within(art, px, 10**9, finest=.25)
    assert by == .25 and finer == tracer.document(tracer.coarser(art, .25), px)


# ---------------- the baseline: the vendored artworks' bench, committed ----------------

BASELINE = ROOT / "scripts" / "trace_art.baseline.csv"


def test_the_baseline_has_each_artworks_levels_and_a_fit_and_matches_the_committed_traces():
    """`scripts/trace_art.py --bench --budget 200 -o scripts/trace_art.baseline.csv` writes it. After an artwork is
    traced again or added, write it again: a level's bytes here are its committed file's."""
    lines = BASELINE.read_text().splitlines()
    assert lines[0] == tracer.bench_csv([]).strip()
    rows = [v.split(",") for v in lines[1:]]
    assert [(r[0], r[1]) for r in rows] == [(a.name, level) for a in tracer.ARTWORKS.values()
                                           for level in (*(v for v in tracer.LEVELS if v in a.levels), tracer.FIT)]
    for name, level, size, packed, colour, structure, accents, coarser, kept, stray, near, shape in rows:
        if tracer.ARTWORKS[name].focus:
            assert 0 < float(near) < 100 and 0 < float(shape) < 1
        else:
            assert near == shape == "", f"{name} has no focus to score"
        assert 0 < int(packed) < int(size) and 0 < float(colour) < 100 and 0 < float(structure) < 1
        assert 0 < float(accents) < 100
        if tracer.ARTWORKS[name].line is None:
            assert kept == stray == "", f"{name} has no line to score"
        else:
            assert 0 <= float(kept) <= 1 and 0 <= float(stray) < 1   # a level may draw no line at all
        if level == tracer.FIT:
            assert int(size) <= 200_000 and tracer.FINER <= float(coarser) <= 8
        else:
            text = tracer.committed(tracer.target(tracer.ARTWORKS[name], level))
            assert coarser == "" and text is not None and len(text) == int(size), f"{name} {level}: write the baseline again"


# ---------------- originals kept in a folder: a bad file doesn't stick ----------------

class _Served:
    """What `urlopen` hands back: the bytes of a download."""
    def __init__(self, data: bytes): self.data = data
    def __enter__(self): return self
    def __exit__(self, *exc): return False
    def read(self) -> bytes: return self.data


def published(data: bytes) -> "tracer.Artwork":
    return dataclasses.replace(small(), name="print", url="https://example.org/print.jpg", sha256=hashlib.sha256(data).hexdigest())


def test_a_kept_file_that_isnt_the_original_is_passed_over_and_replaced_by_the_download(tmp_path, monkeypatch, capsys):
    art = published(b"the print")
    bad = tmp_path / (art.sha256[:16] + ".jpg")
    bad.write_bytes(b"cut sho")                                            # a download cut short
    (tmp_path / (art.sha256[:16] + ".jpg.bak")).write_bytes(b"something else")
    monkeypatch.setattr(tracer.urllib.request, "urlopen", lambda request, timeout: _Served(b"the print"))
    assert tracer.source(art, None, tmp_path) == bad and bad.read_bytes() == b"the print"
    assert "downloading" in capsys.readouterr().err
    monkeypatch.setattr(tracer.urllib.request, "urlopen", lambda request, timeout: pytest.fail("fetched again"))
    assert tracer.source(art, None, tmp_path) == bad                       # now it is kept, and used
    assert sorted(p.name for p in tmp_path.iterdir()) == [bad.name, bad.name + ".bak"]   # and no part file is left


def test_a_download_that_isnt_the_original_is_refused_and_nothing_is_kept(tmp_path, monkeypatch):
    art = published(b"the print")
    monkeypatch.setattr(tracer.urllib.request, "urlopen", lambda request, timeout: _Served(b"<html>not found</html>"))
    with pytest.raises(SystemExit, match="https://example.org/print.jpg isn't print's original: its SHA-256 is"):
        tracer.source(art, None, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_a_download_that_cant_be_moved_into_place_leaves_no_part_file(tmp_path, monkeypatch):
    art = published(b"the print")
    monkeypatch.setattr(tracer.urllib.request, "urlopen", lambda request, timeout: _Served(b"the print"))
    def full(self, target): raise OSError("no space left on device")
    monkeypatch.setattr(Path, "replace", full)
    with pytest.raises(OSError, match="no space left"):
        tracer.source(art, None, tmp_path)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("where", ["missing/bench.csv", ".", "locked.csv"])
def test_bench_refuses_a_table_it_couldnt_write_before_it_traces_anything(where, tmp_path, monkeypatch, capsys):
    (tmp_path / "locked.csv").write_text("an earlier table")
    (tmp_path / "locked.csv").chmod(0o444)
    monkeypatch.setattr(tracer, "bench_one", lambda *a: pytest.fail("traced before the path was checked"))
    with pytest.raises(SystemExit):
        tracer.main(["great-wave", "--bench", "-o", str(tmp_path / where)])
    assert "can't be written: it must be a file in a folder that is there" in capsys.readouterr().err


# ---------------- graded tone ----------------

GRADED_ORDER = (("paper", "#FFFFFF"), ("light", "#AAAAAA"), ("dark", "#555555"))


def banded_sky(ramp: bool, size: int = 60) -> tuple[list[bytearray], bytes]:
    """Two bands, dark over light, and the original they were mapped from: a tone grading evenly down the
    picture (`ramp`), or the two flat inks meeting at an edge."""
    grid = [bytearray([2 if y < size//2 else 1]*size) for y in range(size)]
    grey = (lambda y: round(64 + 128*y/(size - 1))) if ramp else (lambda y: 0x55 if y < size//2 else 0xAA)
    return grid, b"".join(bytes([grey(y)]*3)*size for y in range(size))


def test_patches_are_connected_areas_of_one_ink():
    grid = [bytearray([1, 1, 2, 1]), bytearray([1, 2, 2, 1]), bytearray([2, 2, 1, 1])]
    label, ink, area = tracer.patches(grid)
    assert sorted((ink[r], n) for r, n in area.items()) == [(1, 3), (1, 4), (2, 5)]   # the two 1s don't touch
    assert label[0][0] == label[1][0] != label[0][3] == label[2][2] and len({v for row in label for v in row}) == 3


def test_bands_over_a_tone_that_grades_are_one_region_and_two_inks_at_an_edge_are_none():
    inks = [(255, 255, 255), (170, 170, 170), (85, 85, 85)]
    grid, tone = banded_sky(ramp=True)
    member, count = tracer.soft_regions(grid, tone, inks, reach=4, shared=2, least=.05)
    assert count == 1 and {v for row in member for v in row} == {0}
    grid, tone = banded_sky(ramp=False)
    assert tracer.soft_regions(grid, tone, inks, reach=4, shared=2, least=.05)[1] == 0


def test_a_region_smaller_than_the_least_share_or_of_one_ink_is_no_region():
    inks = [(255, 255, 255), (170, 170, 170), (85, 85, 85)]
    grid, tone = banded_sky(ramp=True)
    assert tracer.soft_regions(grid, tone, inks, reach=4, shared=2, least=1.01)[1] == 0   # more than the picture
    flat = [bytearray([1]*60) for _ in range(60)]
    assert tracer.soft_regions(flat, tone, inks, reach=4, shared=2, least=.05)[1] == 0


def test_a_fitted_gradient_runs_down_a_tone_that_grades_down_and_is_nearer_it_than_the_bands():
    inks = [(255, 255, 255), (170, 170, 170), (85, 85, 85)]
    grid, tone = banded_sky(ramp=True)
    points = [(x, y, grid[y][x], tuple(tone[3*(y*60 + x):3*(y*60 + x) + 3])) for y in range(60) for x in range(0, 60, 3)]
    (dx, dy), stops, banded, graded = tracer.fitted_grade(points, inks)
    assert abs(dx) < 1e-6 and dy == pytest.approx(1)                 # lighter down the picture
    assert [k for _, k in stops] == [2, 1] and stops[0][0] < stops[1][0]
    assert 5 < stops[0][0] < 15 and 44 < stops[1][0] < 54            # where the tone is each ink's, not the bands' middles
    assert graded < banded/2


def test_graded_gives_a_region_its_lightest_ink_and_a_gradient_between_its_inks():
    grid, tone = banded_sky(ramp=True)
    out, grades = tracer.graded(GRADED_ORDER, grid, tone, least=.05)
    assert {v for row in out for v in row} == {1}                    # the dark band is traced no more
    (g,) = grades
    assert g.name == "dark-light" and g.over == 1 and g.stops == ((0, "dark"), (1, "light"))
    assert g.start[1] < g.end[1] and g.start[0] == pytest.approx(0) and {v for row in g.mask for v in row} == {1}
    assert grid[0][0] == 2                                           # the grid given is left as it was


def test_graded_leaves_an_edge_and_a_region_a_gradient_fits_badly_as_bands():
    grid, tone = banded_sky(ramp=False)
    out, grades = tracer.graded(GRADED_ORDER, grid, tone, least=.05)
    assert grades == () and out == grid
    # soft boundaries, but the tone runs across the bands: no gradient through these inks is near it
    grid, _ = banded_sky(ramp=True)
    across = b"".join(bytes([round(64 + 128*x/59)]*3) for _ in range(60) for x in range(60))
    assert tracer.graded(GRADED_ORDER, grid, across, least=.05)[1] == ()


def graded_pixels() -> "tracer.Pixels":
    grid, tone = banded_sky(ramp=True)
    out, grades = tracer.graded(GRADED_ORDER, grid, tone, least=.05)
    return tracer.Pixels(GRADED_ORDER, tuple(bytes(r) for r in out), (), grades)


def test_a_graded_layer_follows_the_block_it_is_laid_over_and_has_a_grade_and_no_fill():
    laid = tracer.layers(dataclasses.replace(small(), frame=(60, 60)), graded_pixels())
    assert [v["name"] for v in laid] == ["paper", "light", "dark-light", "dark"]
    graded = laid[2]
    assert "fill" not in graded and graded["d"].startswith("M")
    assert graded["grade"]["stops"] == [[0, "dark"], [1, "light"]]
    (x1, y1), (x2, y2) = graded["grade"]["from"], graded["grade"]["to"]
    assert x1 == x2 == 0 and 5 < y1 < 15 and 44 < y2 < 54            # in the frame's units, which here are pixels
    assert laid[3]["d"] == ""                                        # the dark block has nothing left to draw


def test_a_trace_with_a_graded_layer_says_it_is_version_2_and_draws_a_gradient():
    text = tracer.document(dataclasses.replace(small(), frame=(60, 60)), graded_pixels())
    data = json.loads(text)
    assert list(data) == ["version", "width", "height", "layers"] and data["version"] == 2
    drawn = tracer.svg(text)
    assert drawn.count("<linearGradient") == 1 and 'gradientUnits="userSpaceOnUse"' in drawn
    assert '<stop offset="0" stop-color="#555555"/><stop offset="1" stop-color="#AAAAAA"/>' in drawn
    assert re.search(r'fill="url\(#g\d+\)"', drawn) and "<script" not in drawn


def test_two_traces_with_the_same_gradient_are_no_distance_apart_and_other_inks_in_it_are_another_picture():
    text = tracer.document(dataclasses.replace(small(), frame=(60, 60)), graded_pixels())
    assert tracer.apart(text, text) == 0
    assert 0 < tracer.apart(text.replace('"d":"M', '"d":"M ', 1), text) < .01
    assert tracer.apart(text.replace('[0,"dark"]', '[0,"paper"]'), text) is None


def test_pixels_grade_nothing_unless_the_artwork_asks(monkeypatch):
    grid, tone = banded_sky(ramp=True)
    monkeypatch.setattr(tracer, "quantise", lambda art, source: (list(GRADED_ORDER), [bytearray(r) for r in grid]))
    monkeypatch.setattr(tracer, "toned", lambda art, source, w, h: tone)
    plain = tracer.pixels(small(), Path("unread"))
    assert plain.grades == () and plain.blocks == tuple(bytes(r) for r in grid)
    asked = tracer.pixels(small(grade=5), Path("unread"))
    assert [g.name for g in asked.grades] == ["dark-light"] and {v for row in asked.blocks for v in row} == {1}


@pytest.mark.parametrize("value, msg", [
    (-1, "must be 0 or more"), (101, "must be 100 or less"), (float("nan"), "must be a number"),
    (float("inf"), "must be a number"), (True, "must be a number"), (None, "must be a number"), ("5", "must be a number"),
])
def test_a_grade_that_is_not_a_share_in_percent_is_refused(value, msg):
    with pytest.raises(ValueError, match=f"sky's grade {msg}"):
        tracer._setting("sky's grade", "grade", value)


def test_no_vendored_artwork_is_graded_yet():
    assert {a.name for a in tracer.ARTWORKS.values() if a.grade} == set()


def test_a_gradients_colour_is_between_its_stops_inks_and_flat_past_its_ends():
    inks = [(0, 0, 0), (100, 200, 40)]
    stops = [(10, 0), (20, 1)]
    assert tracer.shaded(inks, stops, 5) == (0, 0, 0) and tracer.shaded(inks, stops, 99) == (100, 200, 40)
    assert tracer.shaded(inks, stops, 15) == (50, 100, 20)
    assert tracer.shaded(inks, [(10, 0), (10, 1)], 10) == (0, 0, 0)     # two stops at one place: no division by zero


@pytest.mark.parametrize("degrees, axis", [(0, None), (5, (0, 1)), (-9, (0, 1)), (11, None), (45, None),
                                           (85, (1, 0)), (90, None), (175, (0, -1)), (-95, (-1, 0))])
def test_a_direction_nearly_on_an_axis_has_that_axis_to_be_drawn_along(degrees, axis):
    direction = (math.sin(math.radians(degrees)), math.cos(math.radians(degrees)))   # 0 is straight down
    found = tracer.upright(direction)
    assert found == axis if axis is None or found is None else found == pytest.approx(axis)


def test_a_fitted_gradient_takes_a_direction_it_is_given():
    inks = [(255, 255, 255), (170, 170, 170), (85, 85, 85)]
    grid, tone = banded_sky(ramp=True)
    points = [(x, y, grid[y][x], tuple(tone[3*(y*60 + x):3*(y*60 + x) + 3])) for y in range(60) for x in range(0, 60, 3)]
    free = tracer.fitted_grade(points, inks)
    across = tracer.fitted_grade(points, inks, (1.0, 0.0))
    assert across[0] == (1.0, 0.0) and across[2] == free[2] and across[3] > 4*free[3]   # the same bands, a worse fit


def tilted_sky(tilt: float) -> tuple[list[bytearray], bytes]:
    """`banded_sky`'s bands over a tone that grades down the picture and, by `tilt` of that, across it."""
    grid, _ = banded_sky(ramp=True)
    return grid, b"".join(bytes([round(64 + 118*(y + tilt*x)/(59*(1 + tilt)))]*3) for y in range(60) for x in range(60))


def test_a_gradient_nearly_straight_down_is_drawn_straight_only_if_that_fits_as_well(monkeypatch):
    grid, tone = tilted_sky(.1)                                        # about six degrees off straight down
    (g,) = tracer.graded(GRADED_ORDER, grid, tone, least=.05)[1]
    assert g.end[0] - g.start[0] > 1                                   # the tilt is the picture's: kept
    monkeypatch.setattr(tracer, "GRADE_SNAP", 100)
    (g,) = tracer.graded(GRADED_ORDER, grid, tone, least=.05)[1]
    assert g.start[0] == g.end[0] == 0 and g.start[1] < g.end[1]


def test_a_shape_the_gradient_would_lose_stays_a_band():
    grid, tone = banded_sky(ramp=True)
    faint = bytearray(tone)
    for y in range(34, 40):                 # a faint dark shape in the light band: soft at its edge, so it joins
        for x in range(20, 26):             # the region, and nearer its own ink than the gradient there
            grid[y][x] = 2
            faint[3*(y*60 + x):3*(y*60 + x) + 3] = bytes([105]*3)
    out, (g,) = tracer.graded(GRADED_ORDER, grid, bytes(faint), least=.05)
    inside = {(x, y) for y in range(34, 40) for x in range(20, 26)}
    assert all(out[y][x] == (2 if (x, y) in inside else 1) for y in range(60) for x in range(60))
    # the gradient's shape reaches a pixel under the darker ink, which is laid over it, and no further
    assert not any(g.mask[y][x] for y in range(35, 39) for x in range(21, 25)) and g.mask[0][0] == g.mask[59][59] == 1
    assert g.stops == ((0, "dark"), (1, "light"))                      # the sky round it is graded all the same


def test_a_region_is_judged_whole_before_a_shape_is_left_out_of_it(monkeypatch):
    grid, tone = banded_sky(ramp=True)
    cloud = bytearray(tone)
    inside = lambda x, y: 10 <= x < 50 and 34 <= y < 50                # a soft shape wide enough to spoil the fit
    for y in range(60):
        for x in range(60):
            if inside(x, y):
                grid[y][x] = 2
                cloud[3*(y*60 + x):3*(y*60 + x) + 3] = bytes([tone[3*(y*60 + x)] - 40]*3)
    inks = [(255, 255, 255), (170, 170, 170), (85, 85, 85)]
    points = [(x, y, grid[y][x], tuple(cloud[3*(y*60 + x):3*(y*60 + x) + 3])) for y in range(0, 60, 2) for x in range(0, 60, 2)]
    _, _, banded, fit = tracer.fitted_grade(points, inks)
    _, _, banded_rest, fit_rest = tracer.fitted_grade([p for p in points if not inside(p[0], p[1])], inks)
    assert fit_rest/banded_rest < .5 < fit/banded                      # the sky alone fits; with its cloud it doesn't
    monkeypatch.setattr(tracer, "GRADE_LOST", .9)                      # the cloud is the one patch left out
    monkeypatch.setattr(tracer, "GRADE_SLACK", .5)
    out, grades = tracer.graded(GRADED_ORDER, grid, bytes(cloud), least=.05)
    assert grades == () and out == grid                                # so nothing is graded, and the cloud stays
    monkeypatch.setattr(tracer, "GRADE_SLACK", 1.1)                    # where the whole does fit, the cloud is left
    out, (g,) = tracer.graded(GRADED_ORDER, grid, bytes(cloud), least=.05)   # out of it and the rest is graded
    assert out[40][30] == 2 and not g.mask[40][30] and out[55][30] == 1


def test_a_graded_layers_name_is_no_block_or_overlays():
    grid, tone = banded_sky(ramp=True)
    order = (("dark-light", "#FFFFFF"), ("light", "#AAAAAA"), ("dark", "#555555"))
    (g,) = tracer.graded(order, grid, tone, least=.05)[1]
    assert g.name == "dark-light-2"
    order += (("dark-light-2", "#000000"), ("dark-light-3", "#000000"), ("dark-light-4", "#000000"))
    (g,) = tracer.graded(order, grid, tone, least=.05)[1]
    assert g.name == "dark-light-5"                                    # past every name taken, however many


def test_a_committed_graded_trace_whose_gradient_another_build_moved_is_close_not_another_picture():
    text = tracer.document(small(), graded_pixels())
    data = json.loads(text)
    sky = next(v for v in data["layers"] if "grade" in v)
    sky["grade"]["from"][1] += 1
    sky["grade"]["stops"][0][0] = .05
    assert tracer.apart(json.dumps(data), text) == sys.float_info.min
    sky["grade"]["stops"][0][1] = "light"                              # another ink in a stop is another picture
    assert tracer.apart(json.dumps(data), text) is None


# ---------------- a score for line ----------------

def line_picture(path: Path, strokes: list[tuple[int, int, int, int]], size: int = 40) -> Path:
    """A picture `size` square, black, with each stroke (x0, y0, x1, y1, ends included) in white."""
    rows = [bytearray(size) for _ in range(size)]
    for x0, y0, x1, y1 in strokes:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                rows[y][x] = 255
    path.write_bytes(b"P5\n%d %d\n255\n" % (size, size) + b"".join(bytes(r) for r in rows))
    return path


def test_a_line_drawn_where_it_was_is_all_kept_and_none_of_it_stray(tmp_path):
    line = line_picture(tmp_path / "a.pgm", [(5, 10, 34, 11), (20, 15, 21, 35)])
    assert tracer.line_difference(line, line) == tracer.Line(kept=1, stray=0)


def test_a_line_a_pixel_off_is_kept_and_one_further_off_is_not(tmp_path):
    line = line_picture(tmp_path / "a.pgm", [(5, 10, 34, 10)])                     # a stroke one pixel wide
    near = tracer.line_difference(line, line_picture(tmp_path / "b.pgm", [(5, 11, 34, 11)]))
    assert near == tracer.Line(kept=1, stray=0)                                     # within the reach
    far = tracer.line_difference(line, line_picture(tmp_path / "c.pgm", [(5, 14, 34, 14)]))
    assert far == tracer.Line(kept=0, stray=1)                                      # not the stroke at all


def test_a_stroke_left_out_is_not_kept_and_a_stroke_added_is_stray(tmp_path):
    both = line_picture(tmp_path / "a.pgm", [(5, 10, 34, 10), (5, 30, 34, 30)])
    one = line_picture(tmp_path / "b.pgm", [(5, 10, 34, 10)])
    lost = tracer.line_difference(both, one)
    assert lost.kept == pytest.approx(.5) and lost.stray == 0                       # what is drawn is the original's
    added = tracer.line_difference(one, both)
    assert added.kept == 1 and added.stray == pytest.approx(.5)                     # all of it there, and as much again


def test_no_line_in_the_original_is_all_kept_and_no_line_in_the_trace_is_none_stray(tmp_path):
    none = line_picture(tmp_path / "a.pgm", [])
    some = line_picture(tmp_path / "b.pgm", [(5, 10, 34, 10)])
    assert tracer.line_difference(none, some) == tracer.Line(kept=1, stray=1)
    assert tracer.line_difference(some, none) == tracer.Line(kept=0, stray=0)


def test_a_traces_line_is_drawn_alone_white_on_black():
    text = json.dumps({"width": 10, "height": 10, "layers": [
        {"name": "paper", "fill": "#FFFFFF", "d": "M0 0h10v10h-10z"}, {"name": "line", "fill": "#111111", "d": "M2 2h3v1h-3z"}]})
    drawn = tracer.line_svg(text)
    assert drawn.count("<path") == 1 and 'd="M2 2h3v1h-3z" fill="#FFF"' in drawn and 'fill="#000"' in drawn
    assert 'd=""' in tracer.line_svg(text.replace('"line"', '"spray"'))            # a trace with no line draws none


def line_pixels(with_line: bool) -> "tracer.Pixels":
    grid = [bytes([0]*8) for _ in range(8)]
    mask = tuple(bytes([1 if y == 3 else 0]*8) for y in range(8))
    return tracer.Pixels((("paper", "#FFFFFF"),), tuple(grid), (("line", mask),) if with_line else (), ())


def test_the_line_a_trace_is_scored_against_is_the_key_blocks_mask_and_an_artwork_with_none_has_no_score(tmp_path):
    against = tmp_path / "reference.png"
    mask = tmp_path / "reference.line.png"
    text = json.dumps({"width": 8, "height": 8, "layers": [{"name": "line", "fill": "#111111", "d": "M0 3h8v1h-8z"}]})
    assert tracer.line_reference(line_pixels(False), mask) is False and not mask.exists()
    assert tracer.line_score(small(), text, against, tmp_path) is None
    assert tracer.line_reference(line_pixels(True), mask) is True
    w, h, data = tracer.read_ppm(tracer.magick(str(mask), "-type", "TrueColor", "-depth", "8", "ppm:-"))
    assert (w, h) == (8, 8) and [data[3*(y*8)] for y in range(8)] == [0, 0, 0, 255, 0, 0, 0, 0]
    assert tracer.line_score(small(), text, against, tmp_path) == tracer.Line(kept=1, stray=0)
    gone = text.replace("M0 3h8v1h-8z", "")
    assert tracer.line_score(small(), gone, against, tmp_path) == tracer.Line(kept=0, stray=0)


# ---------------- thin line: a stroke drawn along its middle ----------------

def bars(*boxes: tuple[int, int, int, int], size: tuple[int, int] = (1000, 100)) -> list[bytes]:
    """A mask of filled boxes, each x0, y0, x1, y1 with the far edges left out, 1,000 pixels wide so that a
    thousandth of the width is a pixel."""
    w, h = size
    return [bytes(1 if any(x0 <= x < x1 and y0 <= y < y1 for x0, y0, x1, y1 in boxes) else 0 for x in range(w))
            for y in range(h)]


def along(x0: int, y0: int, x1: int, y1: int) -> list[tuple[int, int]]:
    """A run of pixels straight across or straight down, ends included."""
    n = max(abs(x1 - x0), abs(y1 - y0))
    return [(x0 + (x1 - x0)*k//n, y0 + (y1 - y0)*k//n) for k in range(n + 1)]


STROKE = (100, 20, 200, 22)   # 100 long and 2 wide, free at both ends
BAR = (100, 40, 300, 50)      # too wide
DASH = (100, 70, 130, 72)     # too short
ELBOW = ((400, 80, 480, 82), (478, 20, 480, 82))   # long and thin, but bent


def test_a_bar_is_thinned_to_a_line_a_pixel_wide_along_its_middle():
    thin = tracer.thinned(bars((10, 10, 60, 15), size=(80, 30)))
    on = [(x, y) for y, row in enumerate(thin) for x, v in enumerate(row) if v]
    assert {y for _, y in on} == {12} and 40 <= len(on) <= 50
    assert len({x for x, _ in on}) == len(on)                       # a pixel wide: one to a column
    assert not any(map(any, tracer.thinned(bars(size=(8, 8)))))     # nothing from nothing


def test_a_pixels_distance_to_the_edge_counts_up_from_the_masks_edge_and_the_pictures():
    d = tracer.to_edge(bars((0, 2, 9, 7), size=(9, 9)))
    assert [d[y][4] for y in range(9)] == [0, 0, 1, 2, 3, 2, 1, 0, 0]
    assert [d[4][x] for x in range(9)] == [1, 2, 3, 3, 3, 3, 3, 2, 1]   # past the picture's edge is outside


def test_a_thinned_cross_is_four_runs_from_its_join_and_followed_it_is_two_strokes_that_cross():
    skeleton = [bytearray(1 if x == 10 or y == 10 else 0 for x in range(21)) for y in range(21)]
    runs = tracer.branches(skeleton)
    assert sorted(len(r) for r in runs) == [11, 11, 11, 11] and all((10, 10) in (r[0], r[-1]) for r in runs)
    paths = tracer.followed(runs)
    assert sorted(len(p) for p, _ in paths) == [21, 21] and not any(met for _, met in paths)
    assert all(p[0][0] == p[-1][0] or p[0][1] == p[-1][1] for p, _ in paths)   # each straight on, not round the corner


def test_a_ring_with_no_end_is_one_run_back_to_its_start():
    skeleton = [bytearray(1 if max(abs(x - 5), abs(y - 5)) == 3 else 0 for x in range(11)) for y in range(11)]
    (ring,) = tracer.branches(skeleton)
    assert ring[0] == ring[-1] and len(set(ring)) == 24


def test_a_line_others_end_on_in_two_places_holds_them_together_and_a_fork_or_a_spur_does_not():
    rail = [along(0, 0, 10, 0), along(10, 0, 20, 0), along(20, 0, 30, 0)]
    posts = [along(10, 0, 10, 10), along(20, 0, 20, 10)]
    held = {len(path): met for path, met in tracer.followed(rail + posts, spur=3)}
    assert held == {31: True, 11: False}                                      # the rail, and each post
    forked = {len(path): met for path, met in tracer.followed(rail + posts[:1], spur=3)}
    assert forked == {31: False, 11: False}
    spurs = [along(10, 0, 10, 1), along(20, 0, 20, 1)]
    assert {len(path): met for path, met in tracer.followed(rail + spurs, spur=3)} == {31: False, 2: False}
    assert {len(path): met for path, met in tracer.followed(rail + spurs)}[31] is True   # with no spur's length given


def test_runs_that_meet_at_a_corner_are_not_one_stroke():
    paths = tracer.followed([along(0, 0, 10, 0), along(10, 0, 10, 10)])
    assert sorted(len(p) for p, _ in paths) == [11, 11]


def test_each_pixel_of_a_mask_goes_to_the_run_nearest_it_through_the_mask():
    rows = bars((0, 0, 9, 3), (0, 5, 9, 8), size=(9, 8))
    own = tracer.nearest_run(rows, [along(0, 1, 8, 1), along(0, 6, 8, 6)])
    assert [own[y][4] for y in range(8)] == [0, 0, 0, -1, -1, 1, 1, 1]


def test_a_long_thin_straight_stroke_is_taken_out_of_the_mask_and_nothing_else_is():
    rows = bars(STROKE, BAR, DASH, *ELBOW)
    taken = tracer.strokes(small(key_stroke=50), rows)
    (stroke,) = taken.found
    (ax, ay), (bx, by) = sorted([stroke.a, stroke.b])
    assert 100 <= ax <= 104 and 196 <= bx <= 200 and 20 <= ay <= 22 and ay == by
    assert stroke.width == pytest.approx(2, abs=.3)                  # its pixels over its length
    assert not any(any(row[100:200]) for row in taken.rest[20:22])   # the stroke's pixels are gone
    assert [taken.rest[y] for y in range(30, 100)] == [rows[y] for y in range(30, 100)]
    assert [row[400:] for row in taken.rest] == [row[400:] for row in rows]


def test_no_strokes_are_looked_for_unless_the_artwork_asks_and_none_found_is_none():
    rows = bars(STROKE, BAR)
    assert tracer.strokes(small(), rows) is None
    assert tracer.strokes(small(key_stroke=150), rows) is None       # nothing that long
    assert tracer.strokes(small(key_stroke=50), bars(BAR, DASH)) is None


def test_a_stroke_that_holds_other_line_together_stays_an_outline():
    rail = (100, 20, 300, 22)
    posts = [(150, 22, 152, 60), (250, 22, 252, 60)]
    taken = tracer.strokes(small(key_stroke=50), bars(rail, *posts))
    assert taken is None or all(s.a[1] != s.b[1] for s in taken.found)   # no lens along the rail
    assert len(tracer.strokes(small(key_stroke=50), bars(rail)).found) == 1


def test_two_strokes_cross_or_touch_only_where_their_middles_do():
    across = tracer.Stroke((0, 10), (100, 10), 2)
    assert tracer.crossing(across, tracer.Stroke((50, 0), (50, 20), 2))
    assert tracer.crossing(across, tracer.Stroke((50, 10), (50, 40), 2))        # one ends on the other
    assert not tracer.crossing(across, tracer.Stroke((50, 11), (50, 40), 2))
    assert not tracer.crossing(across, tracer.Stroke((0, 14), (100, 14), 2))    # side by side
    assert not tracer.crossing(across, tracer.Stroke((150, 0), (150, 20), 2))


def test_of_two_strokes_that_cross_the_longer_is_a_lens_and_the_other_stays_an_outline():
    longer, shorter = (100, 40, 300, 42), (199, 0, 201, 100)
    taken = tracer.strokes(small(key_stroke=50), bars(longer, shorter))
    (stroke,) = taken.found                                          # two lenses would cut a hole where they cross
    assert stroke.a[1] == stroke.b[1] == 40.5 and abs(stroke.a[0] - stroke.b[0]) > 190
    assert any(taken.rest[10][199:201]) and any(taken.rest[90][199:201])   # the shorter is still in the mask
    assert not any(taken.rest[40][100:190])
    assert len(tracer.strokes(small(key_stroke=50), bars(shorter)).found) == 1   # alone, it is a stroke


def test_a_stroke_whose_width_changes_along_it_stays_an_outline(monkeypatch):
    swelling = bars((100, 20, 160, 21), (160, 19, 200, 22))          # a pixel wide, then three
    assert tracer.strokes(small(key_stroke=50), swelling) is None
    monkeypatch.setattr(tracer, "STROKE_STEADY", 5)
    assert len(tracer.strokes(small(key_stroke=50), swelling).found) == 1   # its width was all that refused it


def test_a_stroke_at_the_pictures_edge_is_taken():
    taken = tracer.strokes(small(key_stroke=50), bars((0, 0, 150, 2)))
    (stroke,) = taken.found
    assert min(stroke.a[0], stroke.b[0]) < 4 and stroke.a[1] == stroke.b[1] <= 1.5
    assert not any(map(any, taken.rest))


def test_a_mask_too_narrow_for_a_stroke_two_pixels_wide_takes_none():
    bar = lambda w: bars((20, 10, w - 20, 12), size=(w, 40))
    assert tracer.strokes(small(key_stroke=100), bar(400)) is None   # 3 thousandths of 400 is under a stroke's width
    assert len(tracer.strokes(small(key_stroke=100), bar(600)).found) == 1


def test_tuning_the_least_stroke_length_carries_the_lines_caveat():
    assert "key_stroke" in tracer.LINE_SETTINGS and "key_stroke" in tracer.SETTABLE


def test_a_lens_is_two_curves_from_end_to_end_as_wide_as_the_stroke_on_average():
    stroke = tracer.Stroke((0, 10), (100, 10), 4)
    assert tracer.lens(stroke, decimals=0) == "M0 10q50 6 100 0-50-6-100 0z"   # 6 wide at the middle: 4 on average
    assert tracer.lens(stroke, 2, 2, 0) == "M0 20q100 12 200 0-100-12-200 0z"
    assert tracer.lens(tracer.Stroke((0, 0), (0, 40), 2), decimals=0) == "M0 0q-3 20 0 40 3-20 0-40z"
    assert tracer.lens(tracer.Stroke((0, 10), (100, 10), .1), decimals=0) == ""   # no width left once rounded
    assert tracer.lens(tracer.Stroke((3.1, 10), (3.2, 10), 4), decimals=0) == ""  # nor length


def stroked_pixels() -> "tracer.Pixels":
    rows = tuple(bars(STROKE, BAR))
    blank = tuple(bytes(1000) for _ in range(100))
    taken = tracer.strokes(small(key_stroke=50), rows)
    return tracer.Pixels((("paper", "#FFFFFF"),), blank, (("line", rows),), (), (("line", taken),))


def test_a_lines_strokes_are_lenses_after_its_outlines_and_the_same_at_every_level():
    art = dataclasses.replace(small(line="#111111", key_stroke=50), frame=(1000, 100))
    px = stroked_pixels()
    fine = tracer.layers(art, px)[-1]
    coarse = tracer.layers(tracer.coarser(art, 4), px)[-1]
    lens = re.compile(rf"M{NUMBER} ?{NUMBER}q[^zMcl]*z$")
    assert fine["name"] == "line" and lens.search(fine["d"]) and fine["d"].count("q") == 1
    assert lens.search(fine["d"])[0] == lens.search(coarse["d"])[0]
    assert fine["d"].count("M") == 2                                 # the bar's outline, then the stroke
    plain = tracer.layers(art, dataclasses.replace(px, strokes=()))[-1]
    assert "q" not in plain["d"] and plain["d"].count("M") == 2      # both outlined
    assert "version" not in json.loads(tracer.document(art, px))     # filled paths still: a version 1 file


def test_the_stages_show_what_is_still_outlined_once_the_strokes_are_out():
    art = dataclasses.replace(small(line="#111111", key_stroke=50), frame=(1000, 100))
    shown = tracer.pictures(art, stroked_pixels())
    assert list(shown) == ["2-quantise.ppm", "3-key.ppm", "3-key-outlined.ppm"]
    w, h, data = tracer.read_ppm(shown["3-key-outlined.ppm"])
    assert (w, h) == (1000, 100) and data[3*(21*1000 + 150)] == 255 and data[3*(45*1000 + 150)] == 0


def test_pixels_look_for_strokes_only_if_the_artwork_asks(monkeypatch):
    rows = bars(STROKE, BAR)
    monkeypatch.setattr(tracer, "quantise", lambda art, source: ([("paper", "#FFFFFF")], [bytearray(1000) for _ in range(100)]))
    monkeypatch.setattr(tracer, "key", lambda art, source, light=False: [bytearray(r) for r in rows])
    plain = tracer.pixels(small(line="#111111"), Path("unread"))
    assert plain.strokes == () and plain.stroked("line") is None
    asked = tracer.pixels(small(line="#111111", key_stroke=50), Path("unread"))
    assert len(asked.stroked("line").found) == 1 and asked.mask("line") == tuple(rows)   # the mask itself is whole


@pytest.mark.parametrize("value, msg", [
    (-1, "must be 0 or more"), (float("nan"), "must be a number"), (float("inf"), "must be a number"),
    (True, "must be a number"), (None, "must be a number"), ("8", "must be a number"),
])
def test_a_least_stroke_length_that_is_not_a_length_is_refused(value, msg):
    with pytest.raises(ValueError, match=f"rain's key_stroke {msg}"):
        tracer._setting("rain's key_stroke", "key_stroke", value)
    assert tracer.setting("key_stroke=8") == ("key_stroke", 8)


def test_no_vendored_artwork_has_its_strokes_drawn_as_lenses_yet():
    assert {a.name for a in tracer.ARTWORKS.values() if a.key_stroke} == set()


# ---------------- focus: the boxes that matter, scored on their own ----------------

def flat_picture(path: Path, *patches: tuple[int, int, int, int, str], size: int = 40) -> Path:
    """A grey picture with flat patches on it, each x0, y0, x1, y1 and a colour."""
    drawn = [arg for x0, y0, x1, y1, colour in patches
             for arg in ("-fill", colour, "-draw", f"rectangle {x0},{y0} {x1 - 1},{y1 - 1}")]
    tracer.magick("-size", f"{size}x{size}", "xc:#808080", *drawn, str(path))
    return path


@needs_magick
def test_a_focus_score_is_over_its_boxes_alone(tmp_path):
    a = flat_picture(tmp_path / "a.png")
    b = flat_picture(tmp_path / "b.png", (4, 4, 12, 12, "#FFFFFF"))            # changed inside the first box only
    here, there = (0, 0, 20, 20), (20, 20, 40, 40)
    changed = tracer.focus_difference(a, b, [here])
    assert changed.colour > 5 and changed.structure > .01
    assert tracer.focus_difference(a, b, [there]) == tracer.Focus(0, 0)        # a change outside leaves it alone
    assert tracer.focus_difference(a, a, [here]) == tracer.Focus(0, 0)
    whole = tracer.focus_difference(a, b, [(0, 0, 40, 40)])
    assert whole.colour == pytest.approx(changed.colour/2, rel=.01)            # a quarter of the area: half the root


@needs_magick
def test_several_boxes_are_put_together_by_their_areas(tmp_path):
    a = flat_picture(tmp_path / "a.png")
    b = flat_picture(tmp_path / "b.png", (4, 4, 12, 12, "#FFFFFF"))
    here, there = (0, 0, 20, 20), (20, 20, 40, 40)
    one, both = tracer.focus_difference(a, b, [here]), tracer.focus_difference(a, b, [here, there])
    assert both.colour == pytest.approx(one.colour/math.sqrt(2), rel=1e-6)
    assert both.structure == pytest.approx(one.structure/2, rel=1e-6)
    small_box = (20, 20, 30, 40)                                               # half the area of the other
    mixed = tracer.focus_difference(a, b, [here, small_box])
    assert mixed.structure == pytest.approx(one.structure*2/3, rel=1e-6)


def test_a_box_is_whole_pixels_and_never_empty():
    assert tracer.box_pixels((10.4, 20.6, 30.5, 40)) == (10, 21, 20, 19)
    assert tracer.box_pixels((10, 20, 10.2, 20.2)) == (10, 20, 1, 1)


@needs_magick
def test_a_trace_is_scored_over_its_focus_only_if_the_artwork_has_one(tmp_path):
    against = flat_picture(tmp_path / "reference.png", size=120)
    text = tracer.document(small(), wobbly())
    assert tracer.focus_score(small(), text, against, tmp_path) is None
    centre = tracer.focus_score(small(focus=((40, 40, 80, 80),)), text, against, tmp_path)   # all ink, on a grey ground
    corner = tracer.focus_score(small(focus=((0, 0, 10, 10),)), text, against, tmp_path)     # all paper
    assert centre.colour > corner.colour > 0 and centre.structure >= 0


ENTERED = {"sha256": "0"*64, "frame": [400, 300], "palette": {"paper": "#FFFFFF", "ink": "#000000"}}


def test_an_entrys_inks_are_kept_in_capitals_as_kento_writes_them():
    art = tracer.entered("face", {**ENTERED, "palette": {"paper": "#fffdf0", "ink": "#1a1A1a"}, "line": "#aabbcc",
                                  "spray": "#f8F4e8"}, Path("."))
    assert art.palette == (("paper", "#FFFDF0"), ("ink", "#1A1A1A"))
    assert (art.line, art.spray) == ("#AABBCC", "#F8F4E8")


def test_an_entry_names_its_focus_as_boxes_in_the_frame():
    art = tracer.entered("face", {**ENTERED, "focus": [[100, 50, 200, 150], [0, 0, 400, 300]]}, Path("."))
    assert art.focus == ((100, 50, 200, 150), (0, 0, 400, 300))
    assert tracer.entered("face", ENTERED, Path(".")).focus == ()


@pytest.mark.parametrize("focus, msg", [
    ([[100, 50, 200]], "must be 4 numbers"), ([[100, 50, 200, float("nan")]], "must be a number"),
    ([[100, 50, 200, float("inf")]], "must be a number"), ([[100, 50, True, 150]], "must be a number"),
    ([[100, 50, None, 150]], "must be a number"), ([[100, 50, "200", 150]], "must be a number"),
    ([[200, 50, 100, 150]], "must be boxes in the frame, 400 by 300"),         # back to front
    ([[100, 50, 401, 150]], "must be boxes in the frame, 400 by 300"),         # past the frame
    ([[-1, 50, 200, 150]], "must be boxes in the frame, 400 by 300"),
    ([[100, 50, 100, 150]], "must be boxes in the frame, 400 by 300"),         # no width
    ([100, 50, 200, 150], "must be 4 numbers"), ("face", "must be a list of boxes"), (None, "must be a list of boxes"),
    (True, "must be a list of boxes"),
])
def test_a_focus_that_is_not_boxes_in_the_frame_is_refused(focus, msg):
    with pytest.raises(ValueError, match=f"face: focus {msg}"):
        tracer.entered("face", {**ENTERED, "focus": focus}, Path("."))


def test_a_benchs_table_has_the_focus_scores_where_the_artwork_has_a_focus():
    row = tracer.Benched("face", "high", 1234, 321, 7.9386, .29056, 12.3456, 1.5, focus=tracer.Focus(4.19876, .146234))
    assert tracer.bench_csv([row]).splitlines()[1] == "face,high,1234,321,7.939,0.29056,12.346,,,,4.199,0.14623"
    assert tracer.bench_line(row) == ("face high: 1,234 bytes, 321 gzipped, colour 7.94%, structure 0.2906, accents 12.35%, "
                                      "focus colour 4.20%, structure 0.1462, 1.5 s")
    assert tracer.scored(Path("face.high.trace.json.gz"), "x"*10, tracer.Score(7.9386, .29056, 12.3456),
                         focus=tracer.Focus(4.19876, .146234)).endswith(", focus colour 4.20%, structure 0.1462")


def test_the_vendored_artworks_with_a_focus_have_it_inside_their_frames():
    focused = {a.name: a for a in tracer.ARTWORKS.values() if a.focus}
    assert set(focused) == {"mona-lisa", "young-woman", "madame-x", "mada-primavesi", "takiyasha-left",
                            "takiyasha-centre", "rhinoceros", "harvesters"}
    for a in focused.values():
        assert all(0 <= x0 < x1 <= a.frame[0] and 0 <= y0 < y1 <= a.frame[1] for x0, y0, x1, y1 in a.focus)


# ---------------- focus_detail: the boxes that matter, traced finer ----------------

def wavy() -> list[bytes]:
    """A disc with a rippled edge and no corners sharp enough to pin a curve: a tolerance shows in its curves."""
    return list(wobbly().blocks)


def specks() -> list[bytes]:
    """Two 3 by 3 patches, one in the left half and one in the right."""
    return [bytes(1 if 10 <= y < 13 and (10 <= x < 13 or 40 <= x < 43) else 0 for x in range(60)) for y in range(30)]


LEFT = ((0, 0, 30, 30),)


def test_a_trace_with_no_boxes_or_no_finer_is_the_trace_it_was():
    rows, box = wavy(), ((0, 0, 60, 120),)
    plain = tracer.trace(rows, 1, 4.0, 12)
    assert tracer.trace(rows, 1, 4.0, 12, boxes=box, detail=1) == plain
    assert tracer.trace(rows, 1, 4.0, 12, boxes=(), detail=4) == plain
    assert tracer.trace(rows, 1, 4.0, 12, boxes=((0, 0, 5, 5),), detail=4) == plain   # a box the shape isn't in


def test_an_edge_in_a_box_is_fitted_closer():
    rows = wavy()
    plain, fine = tracer.trace(rows, 1, 4.0, 12), tracer.trace(rows, 1, 1.0, 12)
    boxed = tracer.trace(rows, 1, 4.0, 12, boxes=((0, 0, 120, 120),), detail=4)
    assert boxed == fine                                                    # the whole shape in a box: four times finer
    assert curves_in(plain) < curves_in(boxed)
    loop = max(tracer.loops(rows, 1), key=lambda found: abs(tracer.area(found)))
    assert tracer.outline(loop, 4.0, ((0, 0, 120, 120),), 4) == tracer.outline(loop, 1.0)


def test_a_patch_in_a_box_is_kept_smaller_and_one_outside_is_not():
    rows = specks()                                                         # each of 9 pixels
    assert tracer.trace(rows, 1, 1.0, 16) == ""
    kept = tracer.trace(rows, 1, 1.0, 16, boxes=LEFT, detail=2)             # from 4 pixels in the box
    assert kept.count("M") == 1 and kept.startswith("M1")                   # the left one alone
    assert tracer.trace(rows, 1, 1.0, 16, boxes=LEFT, detail=1.3) == ""     # from 9.5: still too small
    assert tracer.trace(rows, 1, 1.0, 16, boxes=LEFT, detail=2, least=10) == ""          # a least area given: 9 is under it
    assert tracer.trace(rows, 1, 1.0, 16, boxes=LEFT, detail=2, least=9).count("M") == 1
    assert tracer.trace(rows, 1, 1.0, 4, boxes=LEFT, detail=2, least=99).count("M") == 2   # never above the picture's own
    assert tracer.trace(rows, 1, 1.0, 4, boxes=LEFT, detail=2).count("M") == 2   # one big enough anywhere stays


def test_a_point_on_a_boxs_edge_is_in_it():
    assert tracer.boxed([(5, 5)], [(5, 0, 9, 9)]) and tracer.boxed([(0, 0), (9, 9)], [(5, 0, 9, 9)])
    assert not tracer.boxed([(4.9, 5)], [(5, 0, 9, 9)]) and not tracer.boxed([(5, 5)], [])


def test_an_artworks_focus_is_traced_finer_only_with_a_focus_detail():
    px = wobbly()
    plain = tracer.document(small(tolerance=4), px)
    assert tracer.document(small(tolerance=4, focus=((0, 0, 120, 120),)), px) == plain
    assert tracer.document(small(tolerance=4, focus_detail=4), px) == plain          # nowhere to be finer
    finer = tracer.document(small(tolerance=4, focus=((0, 0, 120, 120),), focus_detail=4), px)
    assert finer == tracer.document(small(tolerance=1), px) != plain
    half = tracer.document(small(tolerance=4, focus=((0, 0, 30, 120),), focus_detail=4), px)
    assert len(plain) < len(half) < len(finer)                                       # only the edge in the box


def test_a_focus_is_scaled_from_the_frame_to_the_pixels_it_is_traced_in():
    art = small(focus=((30, 60, 60, 120),), focus_detail=2)                          # a frame of 120 by 120
    assert tracer.focused(art, [bytes(240)]*480) == [(60, 240, 120, 480)]
    assert tracer.focused(small(focus=((30, 60, 60, 120),)), [bytes(240)]*480) == []


def lined(**kw) -> "tracer.Artwork":
    """An artwork 60 by 30 whose line is the two specks, each of 9 pixels, the left one in its focus."""
    return dataclasses.replace(small(line="#000000", focus=LEFT, **kw), frame=(60, 30))


def line_of(art: "tracer.Artwork") -> str:
    rows = tuple(specks())
    px = tracer.Pixels((("paper", "#FFFFFF"), ("ink", "#000000")), tuple(bytes(60) for _ in range(30)), (("line", rows),))
    return next(v["d"] for v in tracer.layers(art, px) if v["name"] == "line")


def test_a_line_in_a_focus_keeps_a_patch_its_level_would_drop():
    coarse = dict(key_min_area=8, coarseness=2)                                      # 8 at its finest, 32 at this level
    assert line_of(lined(**coarse)) == ""
    assert line_of(lined(**coarse, focus_detail=2)).count("M") == 1                  # from 8 in the box: the left one
    assert line_of(lined(**coarse, focus_detail=1.5)) == ""                          # from 14.2: still too small


def test_a_line_in_a_focus_keeps_nothing_its_finest_trace_would_drop():
    coarse = dict(key_min_area=10, coarseness=2)                                     # 10 at its finest, 40 at this level
    assert line_of(lined(**coarse, focus_detail=4)) == ""                            # 40/16 is 2.5, and the floor is 10
    assert line_of(lined(key_min_area=10, focus_detail=4)) == ""                     # at its finest: no smaller either
    assert line_of(lined(key_min_area=9, focus_detail=4)).count("M") == 2            # what the level keeps anywhere
    assert tracer.FOCUS_SPECK == 1


def test_a_graded_regions_patch_in_a_focus_is_kept_smaller():
    art = dataclasses.replace(small(focus=LEFT, focus_detail=2), frame=(60, 30))
    assert tracer.filled(art, specks(), 1.0, 16).count("M") == 1                     # from 4, as a block's is
    assert tracer.filled(art, specks(), 1.0, 16, 10) == ""
    assert all(over.traced is tracer.filled for over in tracer.OVERS)


def test_an_entry_and_set_take_a_focus_detail_of_one_or_more():
    assert tracer.entered("face", {**ENTERED, "focus_detail": 2}, Path(".")).focus_detail == 2
    assert tracer.entered("face", ENTERED, Path(".")).focus_detail == 1
    assert tracer.setting("focus_detail=2.5") == ("focus_detail", 2.5)
    assert tracer.either_side("focus_detail", 1) == [1, 1.25, 1.5]                   # nothing under no finer
    assert tracer.either_side("focus_detail", 2) == [1, 1.5, 2, 2.5, 3]


@pytest.mark.parametrize("value, msg", [
    (float("nan"), "must be a number"), (float("inf"), "must be a number"), (True, "must be a number"),
    (None, "must be a number"), ("2", "must be a number"), (.5, "must be 1 or more"), (0, "must be 1 or more"),
    (17, "must be 16 or less"),
])
def test_a_focus_detail_that_is_not_a_number_from_1_to_16_is_refused(value, msg):
    with pytest.raises(ValueError, match=f"face: focus_detail {msg}"):
        tracer.entered("face", {**ENTERED, "focus_detail": value}, Path("."))


def test_the_vendored_artworks_traced_finer_are_the_ones_with_a_focus():
    finer = {a.name: a.focus_detail for a in tracer.ARTWORKS.values() if a.focus_detail != 1}
    assert finer == {"mona-lisa": 3, "young-woman": 2, "madame-x": 3, "mada-primavesi": 3, "takiyasha-left": 3,
                     "takiyasha-centre": 2, "rhinoceros": 3, "harvesters": 3}
    assert all(tracer.ARTWORKS[name].focus for name in finer)
    with pytest.raises(ValueError, match="--set focus_detail must be 1 or more"):
        tracer.setting("focus_detail=0.5")


# ---------------- --palette N --focus: the inks a focus is short of ----------------

DISC = ((55, 10, 95, 50),)   # round the toy's red disc, in its frame of 120 by 80


def test_the_colours_added_are_the_ones_furthest_from_those_had():
    pool = [("#F0E8D0", .5), ("#EEE6CE", .2), ("#D0402F", .2), ("#2F5F9F", .099), ("#00FF00", .001)]
    assert tracer.further(pool, ["#F0E8D0"], 2) == [("#2F5F9F", .099), ("#D0402F", .2)]    # the near cream last of all
    assert tracer.further(pool, ["#F0E8D0"], 9) == [("#2F5F9F", .099), ("#D0402F", .2), ("#EEE6CE", .2)]
    assert tracer.further(pool, ["#F0E8D0", "#D0402F"], 1) == [("#2F5F9F", .099)]          # one it has is not offered
    assert tracer.further(pool, [], 1)[0][0] in {c for c, _ in pool}
    assert tracer.further([], ["#F0E8D0"], 3) == [] and tracer.further(pool, ["#F0E8D0"], 0) == []
    assert "#00FF00" not in [c for c, _ in tracer.further(pool, ["#F0E8D0"], 9)]           # a speck is no ink


def test_an_artwork_with_inks_added_keeps_its_own_first():
    art = tracer.with_inks(small(), ["#D0402F", "#2F5F9F"])
    assert art.palette == (("paper", "#FFFFFF"), ("ink", "#000000"), ("focus1", "#D0402F"), ("focus2", "#2F5F9F"))


@needs_magick
def test_a_focus_survey_finds_the_ink_the_palette_has_none_for(toy):
    art = dataclasses.replace(tracer.ARTWORKS["toy"], palette=TOY_INKS[:2], focus=DISC)   # paper and sea: no red
    found = tracer.focus_surveyed(art, toy, 2)
    assert len(found) == 2 and near(found[0][0], "#D0402F") and found[0][1] > .3          # the disc, most of the box
    assert all(0 < share <= 1 for _, share in found)
    whole = dataclasses.replace(art, palette=TOY_INKS)
    first = tracer.focus_surveyed(whole, toy, 1)[0][0]
    assert not near(first, "#D0402F") and int(first[1:3], 16) < 80                         # with the red had: the dark line
    away = dataclasses.replace(art, focus=((0, 0, 30, 20),))                               # a corner of bare paper
    assert all(share < .5 for _, share in tracer.focus_surveyed(away, toy, 3))


@needs_magick
def test_the_mapped_colour_over_a_focus_falls_when_its_ink_is_added(toy):
    art = dataclasses.replace(tracer.ARTWORKS["toy"], palette=TOY_INKS[:2], focus=DISC)
    without, with_red = tracer.mapped_focus(art, toy), tracer.mapped_focus(tracer.with_inks(art, ["#D0402F"]), toy)
    assert with_red < without/2 and without > 15
    assert tracer.mapped_focus(art, toy) > tracer.mapped_colour(art, toy)                  # the disc is most of the box


@needs_magick
def test_palette_with_focus_lists_more_inks_and_what_they_would_score(toy, monkeypatch, capsys):
    art = dataclasses.replace(tracer.ARTWORKS["toy"], palette=TOY_INKS[:2], focus=DISC)
    monkeypatch.setitem(tracer.ARTWORKS, "toy", art)
    assert tracer.main(["toy", "--source", str(toy), "--palette", "2", "--focus"]) == 0
    *inks, more, own = capsys.readouterr().out.splitlines()
    assert len(inks) == 2 and all(re.fullmatch(r"#[0-9A-F]{6} +[\d.]+% of the focus", line) for line in inks)
    assert near(inks[0].split()[0], "#D0402F")
    scored = re.fullmatch(r"with 2 more inks: colour ([\d.]+)%, focus colour ([\d.]+)%", more).groups()
    mine = re.fullmatch(r"the entry's 2 inks: colour ([\d.]+)%, focus colour ([\d.]+)%", own).groups()
    assert float(scored[0]) < float(mine[0]) and float(scored[1]) < float(mine[1])/2


@pytest.mark.parametrize("flags, msg", [
    (["--focus"], "--focus goes with --palette, and not with --accents"),
    (["--palette", "3", "--accents", "--focus"], "--focus goes with --palette, and not with --accents"),
])
def test_focus_goes_with_palette_alone(flags, msg, capsys):
    with pytest.raises(SystemExit):
        tracer.main(["mona-lisa", *flags])
    assert msg in capsys.readouterr().err


@needs_magick
def test_palette_with_focus_needs_boxes_and_one_count(toy, monkeypatch, capsys):
    with pytest.raises(SystemExit):
        tracer.main(["toy", "--source", str(toy), "--palette", "3", "--focus"])
    assert "--focus surveys an entry's focus boxes, and toy has none" in capsys.readouterr().err
    monkeypatch.setitem(tracer.ARTWORKS, "toy", dataclasses.replace(tracer.ARTWORKS["toy"], focus=DISC))
    with pytest.raises(SystemExit):
        tracer.main(["toy", "--source", str(toy), "--palette", "2-4", "--focus"])
    assert "--focus takes one count of inks, --palette 3, not a range" in capsys.readouterr().err


# ---------------- --check --diffs: a picture of each level that differs ----------------

@pytest.fixture
def checked_disc(tmp_path, monkeypatch):
    """The small disc entered as an artwork whose committed files are in `tmp_path`, all four up to date."""
    monkeypatch.setattr(tracer, "ART", tmp_path)
    art = small(levels={level: dict(tolerance=1 + i) for i, level in enumerate(tracer.LEVELS)})
    px = wobbly()
    monkeypatch.setitem(tracer.ARTWORKS, art.name, art)
    monkeypatch.setattr(tracer, "source", lambda *a: tmp_path)
    monkeypatch.setattr(tracer, "pixels", lambda *a, **k: px)
    for level in tracer.LEVELS:
        tracer.write(tracer.target(art, level), tracer.document(tracer.at_level(art, level), px))
    return art, px


@needs_magick
@needs_rsvg
def test_a_check_with_diffs_pictures_each_level_that_isnt_up_to_date(checked_disc, tmp_path, capsys):
    art, px = checked_disc
    out = tmp_path / "diffs"
    tracer.write(tracer.target(art, "high"),
                 tracer.document(dataclasses.replace(tracer.at_level(art, "high"), tolerance=3), px))
    tracer.write(tracer.target(art, "medium"), "{}\n")
    assert tracer.main([art.name, "--check"]) == 1
    assert not out.exists()   # without --diffs a check writes nothing
    capsys.readouterr()
    assert tracer.main([art.name, "--check", "--diffs", str(out)]) == 1
    said = capsys.readouterr().out
    assert sorted(p.name for p in out.iterdir()) == ["disc.high.diff.png"]
    # three panes of the 120-unit frame at twice its size, each in an 8-pixel white border
    assert tracer.magick(str(out / "disc.high.diff.png"), "-format", "%w %h", "info:") == b"768 256"
    assert re.search(r"\n  \d+\.\d\d% of pixels differ: .*disc\.high\.diff\.png\n", said)
    assert "disc.medium.trace.json.gz: differs from a fresh trace: not the same version, frame and inks\n" \
           "  no picture: the committed file isn't a trace\n" in said


@needs_magick
@needs_rsvg
def test_a_picture_that_cant_be_drawn_says_why_and_leaves_the_verdict_alone(checked_disc, tmp_path, capsys):
    art, px = checked_disc
    high = json.loads(tracer.document(tracer.at_level(art, "high"), px))
    high["layers"][-1]["d"] += "<"   # reads as a trace, but rsvg-convert refuses the SVG it makes
    tracer.write(tracer.target(art, "high"), json.dumps(high) + "\n")
    assert tracer.main([art.name, "--check", "--diffs", str(tmp_path / "diffs")]) == 0   # close, so it passes
    said = capsys.readouterr().out
    assert re.search(r"disc\.high\.trace\.json\.gz: close to a fresh trace: .*\n  no picture: rsvg-convert failed", said)
    assert not (tmp_path / "diffs" / "disc.high.diff.png").exists()


@needs_magick
@needs_rsvg
def test_a_level_with_no_committed_file_gets_no_picture_and_no_word_of_one(checked_disc, tmp_path, capsys):
    art, _ = checked_disc
    tracer.target(art, "low").unlink()
    assert tracer.main([art.name, "--check", "--diffs", str(tmp_path / "diffs")]) == 1
    said = capsys.readouterr().out
    assert "disc.low.trace.json.gz: differs from a fresh trace: not the same version, frame and inks\n" in said
    assert "picture" not in said and not (tmp_path / "diffs").exists()


@needs_magick
@needs_rsvg
def test_a_picture_that_cant_be_written_says_why(tmp_path):
    old = trace_text(("paper", "#FFFFFF", PAPER))
    new = trace_text(("paper", "#FFFFFF", PAPER), ("sea", "#224466", "M10 10H20V20H10Z"))
    (tmp_path / "a-file").write_text("")
    said = tracer.pictured(old, new, tmp_path / "a-file" / "x.png")
    assert said.startswith("no picture: ") and "a-file" in said


@pytest.mark.skipif(not hasattr(os, "geteuid") or os.geteuid() == 0, reason="root may write in any folder")
def test_diffs_into_a_folder_this_run_cant_write_in_is_refused_before_tracing(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(tracer.shutil, "which", lambda name: "/usr/bin/" + name)
    shut = tmp_path / "shut"
    shut.mkdir()
    shut.chmod(0o555)
    try:
        with pytest.raises(SystemExit):
            tracer.main(["great-wave", "--check", "--diffs", str(shut / "diffs")])
    finally:
        shut.chmod(0o755)
    assert f"--diffs {shut / 'diffs'} can't be written: {shut.resolve()} isn't a folder" in capsys.readouterr().err


def test_diffs_reads_a_tilde_as_home_for_the_check_and_the_pictures(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "a-file").write_text("")
    monkeypatch.setattr(tracer.shutil, "which", lambda name: "/usr/bin/" + name)
    with pytest.raises(SystemExit):   # a quoted ~ reaches the script unexpanded; it is the file in HOME
        tracer.main(["great-wave", "--check", "--diffs", "~/a-file"])
    assert f"--diffs takes a folder, and {tmp_path / 'a-file'} is a file" in capsys.readouterr().err


def test_a_trace_of_another_frame_gets_no_picture(tmp_path):
    old = trace_text(("paper", "#FFFFFF", PAPER), frame=(300, 100))
    new = trace_text(("paper", "#FFFFFF", PAPER))
    assert tracer.pictured(old, new, tmp_path / "a.png") == "no picture: the committed trace has another frame"
    assert tracer.pictured("{}\n", new, tmp_path / "a.png") == "no picture: the committed file isn't a trace"
    assert not (tmp_path / "a.png").exists()


@needs_magick
@needs_rsvg
def test_a_diff_picture_counts_the_pixels_that_differ(tmp_path):
    old = trace_text(("paper", "#FFFFFF", PAPER))
    new = trace_text(("paper", "#FFFFFF", PAPER), ("sea", "#224466", "M10 10H20V20H10Z"))
    # a 10-unit square drawn at twice the size: 400 of the frame's 200 x 160 pixels, with no antialiased edge
    assert tracer.diff_picture(old, new, tmp_path / "x" / "a.png") == pytest.approx(400/(200*160))
    assert tracer.diff_picture(old, old, tmp_path / "x" / "b.png") == 0


def test_the_difference_pane_fades_what_is_the_same_and_marks_what_isnt():
    # black and white the same, faded to grey and kept white; a third pixel one step off, marked
    pane, changed = tracer.difference_pixels(b"\x00\x00\x00\xff\xff\xff\x10\x20\x30", b"\x00\x00\x00\xff\xff\xff\x10\x20\x31")
    assert pane == b"\xb2\xb2\xb2\xff\xff\xff" + tracer.DIFF_MARK and changed == 1


@pytest.mark.parametrize("text, drawable", [
    (trace_text(("paper", "#FFFFFF", PAPER)), True),
    ("{}\n", False), ("not json", False), ("[1, 2]\n", False),
    ('{"width": "wide", "height": 80, "layers": []}\n', False),
    ('{"width": NaN, "height": 80, "layers": []}\n', False),
    ('{"width": 1e400, "height": 80, "layers": []}\n', False),
    ('{"width": 0, "height": 80, "layers": []}\n', False),
    ('{"width": 100, "height": 80, "layers": [3]}\n', False),
])
def test_only_a_committed_file_that_is_a_trace_is_drawn(text, drawable):
    assert tracer.drawable(text) is drawable


def test_a_diff_picture_is_named_after_its_trace():
    assert tracer.diff_name(Path("art/great-wave.high.trace.json.gz")) == "great-wave.high.diff.png"


def test_diffs_go_with_check_into_a_folder_and_need_rsvg_convert(tmp_path, monkeypatch, capsys):
    under_a_file = Path(__file__) / "diffs"
    for flags, msg in ((["--diffs", str(tmp_path)], "--diffs goes with --check"),
                       (["--check", "--diffs", __file__], f"--diffs takes a folder, and {__file__} is a file"),
                       (["--check", "--diffs", str(under_a_file)],
                        f"--diffs {under_a_file} can't be written: {Path(__file__).resolve()} isn't a folder")):
        with pytest.raises(SystemExit):
            tracer.main(["great-wave", *flags])
        assert msg in capsys.readouterr().err
    monkeypatch.setattr(tracer.shutil, "which", lambda name: None if name == "rsvg-convert" else "/bin/" + name)
    with pytest.raises(SystemExit):
        tracer.main(["great-wave", "--check", "--diffs", str(tmp_path)])
    assert "--diffs needs rsvg-convert, from librsvg" in capsys.readouterr().err
