"""The artwork tracer, scripts/trace_art.py: outlines of a pixel mask, fitted with cubic Béziers."""
import dataclasses
import hashlib
import importlib.util
import math
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("trace_art", ROOT / "scripts" / "trace_art.py")
tracer = importlib.util.module_from_spec(_spec)
sys.modules["trace_art"] = tracer   # the dataclass in it looks its module up by name
_spec.loader.exec_module(tracer)


def mask(*rows: str) -> list[bytes]:
    """Rows of pixels from rows of text, `#` for a set pixel."""
    return [bytes(1 if ch == "#" else 0 for ch in row) for row in rows]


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


def test_a_looser_tolerance_takes_fewer_curves():
    rows = [bytes(1 if math.hypot(x - 100, (y - 60)*2) < 80 + 6*math.sin(x/5) else 0 for x in range(200))
            for y in range(120)]
    assert tracer.trace(rows, 1, 4.0, 12).count("c") < tracer.trace(rows, 1, .7, 12).count("c")


def test_path_data_is_relative_scaled_and_rounded_without_drift():
    curves = [((0, 0), (1, 0), (2, 0), (3.3, 0)), ((3.3, 0), (3.3, 1), (3.3, 2), (3.3, 3.3)),
              ((3.3, 3.3), (2, 3.3), (1, 3.3), (0, 0))]
    assert tracer.path_data(curves, decimals=0) == "M0 0c1 0 2 0 3 0c0 1 0 2 0 3c-1 0-2 0-3-3z"
    assert tracer.path_data(curves, 2, 2, decimals=0) == "M0 0c2 0 4 0 7 0c0 2 0 4 0 7c-3 0-5 0-7-7z"
    assert tracer.path_data([((.26, -.5), (.5, 0), (10, 0), (12.5, .04))], decimals=1) == "M.3-.5c.2 .5 9.7 .5 12.2 .5z"


def test_path_data_is_valid_svg_path_syntax():
    d = tracer.trace(disc(60, 25, hole=8), 1, 1.0, 12, .5, .5, 1)
    number = r"-?(?:\d+\.?\d*|\.\d+)"
    assert re.fullmatch(rf"(?:M{number} ?{number}(?:c(?: ?{number}){{6}})+z)+", d)


def test_a_ppm_is_read_and_anything_else_refused():
    assert tracer.read_ppm(b"P6\n2 1\n255\n" + bytes(range(6))) == (2, 1, bytes(range(6)))
    assert tracer.read_ppm(b"P6\n#\n# made by magick\n2 1\n255\n" + bytes(range(6))) == (2, 1, bytes(range(6)))
    for cut in (b"", b"P6 2 1", b"P6 2 1 255", b"P6\n#c", b"P6\n# c\n2"):
        with pytest.raises(ValueError, match="truncated PPM header"):
            tracer.read_ppm(cut)
    with pytest.raises(ValueError, match="not an 8-bit binary PPM"):
        tracer.read_ppm(b"P3\n2 1\n255\n0 0 0 0 0 0")


def test_pixels_are_labelled_by_their_colour_and_a_stray_colour_refused():
    pixels = bytes.fromhex("FFFFFF" "000000" "000000" "FFFFFF")
    assert tracer.labels(2, 2, pixels, ["#FFFFFF", "#000000"]) == [bytearray([0, 1]), bytearray([1, 0])]
    with pytest.raises(ValueError, match="#000000 isn't in the palette"):
        tracer.labels(2, 2, pixels, ["#FFFFFF"])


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
    return tracer.Artwork(name="disc", url="", sha256="", frame=(120, 120), palette=(("paper", "#FFFFFF"), ("ink", "#000000")),
                          grid=1, **kw)


def wobbly() -> "tracer.Pixels":
    rows = tuple(bytes(1 if math.hypot(x - 60, y - 60) < 45 + 5*math.sin(math.atan2(y - 60, x - 60)*9) else 0
                       for x in range(120)) for y in range(120))
    return tracer.Pixels((("paper", "#FFFFFF"), ("ink", "#000000")), rows, None, None)


def test_layers_are_the_paper_then_each_block_and_a_line_only_if_the_work_has_one():
    px = wobbly()
    plain = tracer.layers(small(), px)
    assert [v["name"] for v in plain] == ["paper", "ink"] and plain[0]["d"] == "M0 0h120v120h-120z"
    lined = tracer.layers(small(line="#111111"), tracer.Pixels(px.order, px.blocks, px.blocks, None))
    assert [(v["name"], v["fill"]) for v in lined] == [("paper", "#FFFFFF"), ("ink", "#000000"), ("line", "#111111")]


def test_a_level_of_detail_is_the_artwork_with_that_levels_settings():
    art = small(levels={"low": dict(tolerance=4, grid=1), "high": dict(tolerance=1, grid=2)})
    assert tracer.at_level(art, "low").tolerance == 4 and tracer.at_level(art, "high").grid == 2
    assert tracer.at_level(art, "high").min_area == art.min_area
    for work in tracer.ARTWORKS.values():
        assert tuple(work.levels) == tracer.LEVELS


def test_coarser_loosens_curves_and_drops_bigger_patches():
    art = tracer.coarser(small(tolerance=1, min_area=10), 2)
    assert (art.tolerance, art.min_area) == (2, 40)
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


def test_an_original_that_isnt_published_must_be_given(tmp_path):
    with pytest.raises(SystemExit, match="pop-mona's original isn't published: give its file with --source"):
        tracer.source(tracer.ARTWORKS["pop-mona"], None, tmp_path)


def test_a_photograph_is_pulled_square_levelled_and_resaturated_before_it_is_traced(tmp_path):
    src = tmp_path / "photo.jpg"
    assert tracer.rectify(small(), src) == [str(src)]
    art = small(corners=((10, 20), (110, 20), (112, 140), (8, 142)), levelled=(14, 90), saturation=135)
    assert tracer.rectify(art, src) == [
        str(src), "-virtual-pixel", "edge", "-distort", "Perspective",
        "10,20 0,0  110,20 100,0  112,140 100,100  8,142 0,100", "-crop", "100x100+0+0", "+repage",
        "-level", "14%,90%", "-modulate", "100,135"]


def test_a_region_is_cropped_out_of_the_original_before_anything_else(tmp_path):
    src = tmp_path / "triptych.jpg"
    assert tracer.rectify(small(region=(100, 20, 400, 520)), src) == [str(src), "-crop", "300x500+100+20", "+repage"]
    art = small(region=(100, 20, 400, 520), corners=((0, 0), (100, 0), (100, 100), (0, 100)), levelled=(5, 95))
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
                            tracer.Pixels(px.order, px.blocks, px.blocks, px.blocks))
    assert list(lined) == ["2-quantise.ppm", "3-key.ppm", "3-spray.ppm", "4-rough.svg", "4-high.svg"]
    assert set(tracer.read_ppm(lined["3-key.ppm"])[2]) == {0, 255}


def test_a_check_says_which_committed_files_a_fresh_trace_matches(tmp_path, monkeypatch):
    monkeypatch.setattr(tracer, "ART", tmp_path)
    art = small(levels={level: dict(tolerance=1 + i) for i, level in enumerate(tracer.LEVELS)})
    px = wobbly()
    assert [same for _, same in tracer.check(art, px)] == [False]*4
    for level in tracer.LEVELS[:2]:
        assert tracer.write(tracer.target(art, level), tracer.document(tracer.at_level(art, level), px))
    assert tracer.write(tracer.target(art, "high"), "{}\n") and not tracer.write(tracer.target(art, "high"), "{}\n")
    assert [(path.name, same) for path, same in tracer.check(art, px)] == [
        ("disc.rough.trace.json.gz", True), ("disc.low.trace.json.gz", True), ("disc.medium.trace.json.gz", False),
        ("disc.high.trace.json.gz", False)]


def test_rough_is_looser_than_low_for_every_artwork():
    for work in tracer.ARTWORKS.values():
        rough, low = tracer.at_level(work, "rough"), tracer.at_level(work, "low")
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
