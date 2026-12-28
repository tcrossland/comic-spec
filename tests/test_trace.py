"""The artwork tracer, scripts/trace_art.py: an original sorted into blocks and layers, which kento traces."""
import collections
import concurrent.futures
import dataclasses
import functools
import hashlib
import importlib.util
import json
import math
import multiprocessing
import os
import pickle
import re
import struct
import sys
import tomllib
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


def test_a_ppm_is_read_and_anything_else_refused():
    assert tracer.read_ppm(b"P6\n2 1\n255\n" + bytes(range(6))) == (2, 1, bytes(range(6)))
    assert tracer.read_ppm(b"P6\n#\n# a comment\n2 1\n255\n" + bytes(range(6))) == (2, 1, bytes(range(6)))
    for cut in (b"", b"P6 2 1", b"P6 2 1 255", b"P6\n#c", b"P6\n# c\n2"):
        with pytest.raises(ValueError, match="truncated netpbm header"):
            tracer.read_ppm(cut)
    with pytest.raises(ValueError, match="not an 8-bit binary PPM"):
        tracer.read_ppm(b"P3\n2 1\n255\n0 0 0 0 0 0")


def test_the_python_choices_oklab_is_where_that_space_puts_a_colour():
    assert oklab("#FFFFFF") == pytest.approx((1, 0, 0), abs=1e-3) and oklab("#000000") == pytest.approx((0, 0, 0))
    assert oklab("#FF0000") == pytest.approx((.628, .225, .126), abs=2e-3)


def test_blocks_are_laid_paper_first_then_light_to_dark():
    order = tracer.by_darkness((("paper", "#808080"), ("deep", "#000000"), ("pale", "#EEEEEE"), ("mid", "#555555")))
    assert [name for name, _ in order] == ["paper", "pale", "mid", "deep"]


def test_an_original_with_the_wrong_hash_is_refused(tmp_path):
    fake = tmp_path / "DP130155.jpg"
    fake.write_bytes(b"not the print")
    with pytest.raises(SystemExit, match="isn't great-wave's original: its SHA-256 is"):
        tracer.source(tracer.ARTWORKS["great-wave"], fake, tmp_path)


def test_each_artworks_original_is_the_one_its_readme_entry_names():
    readme = (tracer.ART / "README.md").read_text()
    for art in tracer.ARTWORKS.values():
        assert art.url in readme and art.sha256 and all(v in readme for v in art.sha256)
        names = [name for name, _ in art.palette]
        assert len(set(names)) == len(names) and not {"line", "spray"} & set(names)
        assert set(art.only) <= set(names) and set(art.spray_over) <= set(names)


def small(**kw):
    """A small artwork worked at 1,000 pixels, where a thousandth of the width is a pixel: its sizes read as pixels."""
    return tracer.Artwork(name="disc", kind="print", url="", sha256=(), frame=(120, 120), palette=(("paper", "#FFFFFF"), ("ink", "#000000")),
                          **{"grid": 1, "fills_width": 1000, "key_width": 1000, **kw})


def gridded(art: "tracer.Artwork", px: "tracer.Pixels", folder: Path) -> "tracer.Pixels":
    """`px` as kento traces them: their grids written into `folder` as kento's pixels would be, with the settings
    `kento curves` reads (the frame, the inks and the grids' own sizes), for `art`, which needs an ink for each
    mask. What only sorts pixels is left at nothing, since kento checks that too."""
    folder.mkdir(parents=True, exist_ok=True)
    settings = tracer.pixel_settings(art)
    del settings["rectify"]
    settings["blocks"] = {"width": len(px.blocks[0]), "height": len(px.blocks), "median": 0, "mode": 0, "only": []}
    if "key" in settings:
        settings["key"] |= {"smooth": 0, "window": 1}
    if "line" in settings:
        settings["line"] = {"threshold": 0}
    if "spray" in settings:
        settings["spray"] = {"threshold": 0, "over": []}
    (folder / "blocks.pgm").write_bytes(tracer.pgm(px.blocks, max(1, len(px.order) - 1)))
    for name, rows in px.masks:
        settings["key"] |= {"width": len(rows[0]), "height": len(rows)}
        (folder / f"{name}.pgm").write_bytes(tracer.pgm(rows, 1))
    (folder / tracer.PIXEL_SETTINGS).write_text(json.dumps(settings))
    return dataclasses.replace(px, grids=folder)


def wobbly(folder: Path | None = None) -> "tracer.Pixels":
    """A disc with a rippled edge, as blocks of paper and ink; with a folder, its grids written there for kento."""
    rows = tuple(bytes(1 if math.hypot(x - 60, y - 60) < 45 + 5*math.sin(math.atan2(y - 60, x - 60)*9) else 0
                       for x in range(120)) for y in range(120))
    px = tracer.Pixels((("paper", "#FFFFFF"), ("ink", "#000000")), rows)
    return px if folder is None else gridded(small(), px, folder)


def layers(art: "tracer.Artwork", px: "tracer.Pixels") -> list[dict]:
    """The layers of a trace kento makes of `px`."""
    return json.loads(tracer.document(art, px))["layers"]


@needs_kento
def test_layers_are_the_paper_then_each_block_and_a_line_only_if_the_work_has_one(tmp_path):
    plain = layers(small(), wobbly(tmp_path / "plain"))
    assert [v["name"] for v in plain] == ["paper", "ink"] and plain[0]["d"] == "M0 0h120v120h-120z"
    px = wobbly()
    masked = gridded(small(line="#111111"), tracer.Pixels(px.order, px.blocks, (("line", px.blocks),)),
                     tmp_path / "masked")
    lined = layers(small(line="#111111"), masked)
    assert [(v["name"], v["fill"]) for v in lined] == [("paper", "#FFFFFF"), ("ink", "#000000"), ("line", "#111111")]
    assert [v["name"] for v in layers(small(), masked)] == ["paper", "ink"]   # a mask with no ink draws nothing


@needs_kento
def test_layers_over_the_blocks_are_laid_in_the_lists_order_whatever_order_their_masks_come_in(tmp_path):
    art, px = small(line="#111111", spray="#EEEEEE"), wobbly()
    both = gridded(art, tracer.Pixels(px.order, px.blocks, (("spray", px.blocks), ("line", px.blocks))), tmp_path)
    assert [v["name"] for v in layers(art, both)][2:] == [over.name for over in tracer.OVERS] == ["line", "spray"]


def test_each_layer_over_the_blocks_names_settings_and_sizes_there_are():
    settings = {f.name for f in dataclasses.fields(tracer.Artwork)}
    for over in tracer.OVERS:
        assert over.ink in settings and {over.tolerance, over.min_area} <= tracer.SIZED, over.name
        assert over.picture.endswith(".ppm")
    assert len({over.name for over in tracer.OVERS}) == len(tracer.OVERS)
    assert len({over.picture for over in tracer.OVERS}) == len(tracer.OVERS)


def test_a_level_of_detail_is_the_artwork_with_that_levels_settings():
    art = small(levels={"low": dict(tolerance=4, grid=1), "high": dict(tolerance=1, grid=2)})
    assert tracer.at_level(art, "low").tolerance == 4 and tracer.at_level(art, "high").grid == 2
    assert tracer.at_level(art, "high").min_area == art.min_area
    for work in tracer.ARTWORKS.values():
        assert tuple(work.levels) == tracer.LEVELS


@needs_kento
def test_coarser_loosens_curves_and_drops_bigger_patches(tmp_path):
    art = tracer.coarser(small(tolerance=1, min_area=10), 2)
    assert art.coarseness == 2 and (art.tolerance, art.min_area) == (1, 10)   # the settings stay; what comes of them loosens
    assert (tracer.sizes(art).tolerance, tracer.sizes(art).min_area) == (2, 40)
    assert tracer.sizes(tracer.coarser(art, 1.5)).tolerance == 3              # and again, on top
    px = wobbly(tmp_path)
    assert len(tracer.document(art, px)) < len(tracer.document(small(tolerance=1, min_area=10), px))


@needs_kento
def test_a_budget_gets_the_finest_trace_that_fits_it(tmp_path):
    art, px = small(tolerance=.5), wobbly(tmp_path)
    full = tracer.document(art, px)
    assert tracer.within(art, px, len(full)) == (full, 1.0)
    text, by = tracer.within(art, px, len(full)*2//3)
    assert len(text) <= len(full)*2//3 and 1 < by <= 8
    assert len(tracer.document(tracer.coarser(art, by/1.4), px)) > len(full)*2//3 or by < 1.4
    with pytest.raises(SystemExit, match="can't be traced in 40 bytes"):
        tracer.within(art, px, 40)


def bisected(art: "tracer.Artwork", px: "tracer.Pixels", budget: int, finest: float = 1.0) -> tuple[str, float]:
    """The search `within` made in Python before kento made it: eight times coarser, then `finest`, then seven
    halvings by the geometric mean, a trace at each try."""
    lo, hi = finest, 8.0
    best = tracer.document(tracer.coarser(art, hi), px)
    assert len(best) <= budget
    text = tracer.document(tracer.coarser(art, lo), px) if lo != 1 else tracer.document(art, px)
    if len(text) <= budget:
        return text, lo
    by = hi
    for _ in range(7):
        mid = math.sqrt(lo*hi)
        text = tracer.document(tracer.coarser(art, mid), px)
        if len(text) <= budget:
            best, by, hi = text, mid, mid
        else:
            lo = mid
    return best, by


@needs_kento
@pytest.mark.parametrize("focus", [(), ((20, 20, 70, 70),)], ids=["plain", "focus"])
@pytest.mark.parametrize("share, finest", [(1, 1), (.97, 1), (.93, 1), (.88, 1), (1.6, .25), (1.2, .25), (1, .25), (.93, .25)])
def test_kentos_search_finds_the_trace_and_coarseness_the_python_bisection_found(tmp_path, share, finest, focus):
    # in a focus the line's least area changes with each try's coarseness, as `bisected` found it try by try
    art, px = small(tolerance=.5, line="#111111", coarseness=1.3, focus=focus, focus_detail=3), wobbly(tmp_path)
    px = gridded(art, tracer.Pixels(px.order, px.blocks, (("line", px.blocks),)), tmp_path / "lined")
    budget = round(len(tracer.document(art, px))*share)
    text, by = tracer.within(art, px, budget, finest=finest)
    assert (text, by) == bisected(art, px, budget, finest)   # the same text, and `by` to the bit


def with_specks(px: "tracer.Pixels") -> "tracer.Pixels":
    """`px` with a line: its blocks, with square specks 3 to 7 pixels a side in a row near the top, where a focus
    keeps the specks a level drops, down to a least area that grows with the coarseness."""
    rows = [bytearray(r) for r in px.blocks]
    for k, side in enumerate((3, 4, 5, 6, 7)):
        for y in range(25, 25 + side):
            for x in range(22 + 10*k, 22 + 10*k + side):
                rows[y][x] = 0 if rows[y][x] else 1
    return tracer.Pixels(px.order, px.blocks, (("line", tuple(bytes(r) for r in rows)),))


@needs_kento
@pytest.mark.parametrize("share", [.9, .7, .6, .5])
def test_a_search_returns_the_trace_a_fresh_one_at_the_coarseness_it_chose_is(tmp_path, share):
    # past three times coarser the focus's least area for the line is over its speck, and specks drop out try by
    # try: a search given the least area worked out once kept them
    art = small(tolerance=.5, line="#111111", coarseness=1.3, focus=((20, 20, 75, 40),), focus_detail=3)
    px = gridded(art, with_specks(wobbly()), tmp_path)
    budget = round(len(tracer.document(art, px))*share)
    text, by = tracer.within(art, px, budget)
    assert (text, by) == bisected(art, px, budget)
    assert text == tracer.document(tracer.coarser(art, by), px)


def test_a_search_asks_kento_for_the_budget_and_a_finest_only_when_it_isnt_1(tmp_path, monkeypatch):
    seen = []
    def stand_in(art, args, work, original=None):
        seen.append([str(a) for a in args[5:]])
        (work / tracer.TRACED).write_text("{}\n")
        return b'{"by": 2.5}\n'
    monkeypatch.setattr(tracer, "run_kento", stand_in)
    px = gridded(small(), wobbly(), tmp_path)
    assert tracer.within(small(), px, 500) == ("{}\n", 2.5)
    assert tracer.within(small(), px, 500, finest=.25) == ("{}\n", 2.5)
    assert seen == [["--budget", "500"], ["--budget", "500", "--finest", "0.25"]]


@pytest.mark.parametrize("said", [b"", b"not json\n", b'{"by": "far"}\n', b'{"coarseness": 2}\n', b"[2]\n"])
def test_a_search_kento_says_nothing_readable_of_is_refused(tmp_path, monkeypatch, said):
    def stand_in(art, args, work, original=None):
        (work / tracer.TRACED).write_text("{}\n")
        return said
    monkeypatch.setattr(tracer, "run_kento", stand_in)
    with pytest.raises(tracer.KentoRefused, match="disc: kento curves --budget wrote .*, not the coarseness it chose"):
        tracer.within(small(), gridded(small(), wobbly(), tmp_path), 500)


def test_only_a_budget_kento_cant_meet_is_said_as_the_tracer_says_it(tmp_path, monkeypatch):
    px = gridded(small(), wobbly(), tmp_path)
    def refusing(why, **refusal):
        def stand_in(art, args, work, original=None):
            raise tracer.KentoRefused(f"disc: kento failed: kento: {why}", refusal)
        return stand_in
    budget = "budget: the coarsest trace, 8 times as coarse, is 352 bytes, over the budget of 40"
    monkeypatch.setattr(tracer, "run_kento", refusing(budget, refused="budget", message=budget, coarsest=352,
                                                      budget=40))
    with pytest.raises(SystemExit, match="^disc can't be traced in 40 bytes: the coarsest trace is 352$") as e:
        tracer.within(small(), px, 40)
    assert type(e.value) is SystemExit                     # a size not met, which a bench doesn't treat as refused
    # told by its kind, not its words: the same words with another kind, or none, are kento refusing the entry
    for refusal in ({"refused": "work", "message": budget, "coarsest": 352, "budget": 40}, {}, {"refused": "budget", "coarsest": "352"},
                    {"refused": "budget", "coarsest": True}):
        monkeypatch.setattr(tracer, "run_kento", refusing(budget, **refusal))
        with pytest.raises(tracer.KentoRefused, match="coarsest trace"):
            tracer.within(small(), px, 40)
    monkeypatch.setattr(tracer, "run_kento", refusing("curves.grid is 0: it must be 1 to 256", refused="settings"))
    with pytest.raises(tracer.KentoRefused, match="curves.grid is 0"):
        tracer.within(small(), px, 40)


@needs_kento
def test_kento_says_why_it_refuses_as_a_line_of_json_read_back_into_its_words(tmp_path):
    px = gridded(small(), wobbly(), tmp_path)
    with pytest.raises(SystemExit) as e:
        tracer.within(small(), px, 40)
    assert type(e.value) is SystemExit and re.fullmatch(r"disc can't be traced in 40 bytes: the coarsest trace is \d+",
                                                        str(e.value))
    (tmp_path / tracer.PIXEL_SETTINGS).write_text("{}")
    with pytest.raises(tracer.KentoRefused) as refused:
        tracer.document(small(), px)
    assert refused.value.refusal["refused"] == "settings"
    assert str(refused.value) == f"disc: kento failed: kento: {refused.value.refusal['message']}"


def test_a_refusal_is_read_from_kentos_last_line_only_when_it_is_one():
    line = json.dumps({"refused": "work", "message": "curves: too many points", "limit": "points", "most": 9})
    assert tracer.refused(f"warming up\n{line}\n") == ("warming up\nkento: curves: too many points",
                                                        json.loads(line))
    for said in ("", "kento: the original is a truncated JPEG", "thread 'main' panicked\n", '{"refused": 1}',
                 '{"message": "no kind"}', "[1, 2]", '"text"'):
        assert tracer.refused(said) == (said.strip(), {})


def test_a_refusal_keeps_kentos_account_across_processes():
    import pickle
    e = pickle.loads(pickle.dumps(tracer.KentoRefused("disc: kento failed", {"refused": "budget", "coarsest": 5})))
    assert type(e) is tracer.KentoRefused and str(e) == "disc: kento failed" and e.refusal["coarsest"] == 5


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


@needs_kento
def test_levels_found_step_down_from_high_which_stays_where_it_is_when_finer_gains_nothing(tmp_path):
    art, px = small(tolerance=.5), wobbly(tmp_path)
    found = tracer.found_levels(art, px, lambda text: .1)   # every trace scores the same: finer isn't better
    assert [f.level for f in found] == list(tracer.LEVELS)
    assert [f.coarseness for f in found] == [4.2, 2, 1.4, 1] and [f.grid for f in found] == [1, 1, 2, 2]
    assert found[-1].size == len(tracer.document(dataclasses.replace(art, grid=2), px))
    assert found[-1].structure == .1 and all(f.structure is None for f in found[:-1])


@needs_kento
def test_high_goes_finer_only_when_the_finer_trace_is_better_by_more_than_the_bar(tmp_path):
    art, px = small(tolerance=2), wobbly(tmp_path)
    worse = lambda gain: lambda text: gain*len(text)**-1   # a longer trace scores lower, which is better
    longest = len(tracer.document(tracer.coarser(dataclasses.replace(art, grid=2), .25), px))
    shortest = len(tracer.document(dataclasses.replace(art, grid=2), px))
    assert longest > shortest
    gain = 1/(1/shortest - 1/longest)   # the score falls by `gain` times this from coarseness 1 to .25
    assert levels_found(art, px, worse(gain*tracer.STRUCTURE_BAR*.9))["high"].coarseness == 1
    finer = levels_found(art, px, worse(gain*tracer.STRUCTURE_BAR*1.1))
    assert finer["high"].coarseness == .25 and finer["high"].size == longest
    assert [finer[level].coarseness for level in ("rough", "low", "medium")] == [1.05, .5, .35]   # each its step from it


@needs_kento
def test_a_level_over_its_budget_is_coarsened_until_it_fits(tmp_path):
    px = wobbly(tmp_path)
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


@needs_kento
def test_a_level_whose_rounded_coarseness_is_over_its_budget_is_stepped_up_until_it_fits(tmp_path, monkeypatch):
    px = wobbly(tmp_path)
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
    block = tracer.levels_block("wave", found)
    assert block == ('[wave.levels]\n'
                     'low = { grid = 1, coarseness = 2.86 }   # 129,871 bytes\n'
                     'high = { grid = 2, coarseness = 1.24 }   # 276,004 bytes, structure 0.1051')
    assert tomllib.loads(block) == {"wave": {"levels": {"low": {"grid": 1, "coarseness": 2.86},
                                                        "high": {"grid": 2, "coarseness": 1.24}}}}


def test_an_original_that_isnt_published_must_be_given(tmp_path):
    with pytest.raises(SystemExit, match="pop-mona's original isn't published: give its file with --source"):
        tracer.source(tracer.ARTWORKS["pop-mona"], None, tmp_path)


def shares(pixels: bytes) -> dict[str, float]:
    """Each colour among RGB pixels, with its share of them."""
    found = collections.Counter("#" + pixels[k:k + 3].hex().upper() for k in range(0, len(pixels) - 2, 3))
    return {c: n/len(pixels)*3 for c, n in found.items()}


@needs_kento
def test_a_survey_is_each_colour_with_its_share_from_light_to_dark(tmp_path):
    art, path = flat(tmp_path, "#00C080")
    assert tracer.kento_survey(art, path, 4) == [("#00C080", 1.0)]                     # one colour, all of it
    toy = tmp_path / "toy.png"
    toy.write_bytes(png(toy_picture()))
    found = tracer.kento_survey(dataclasses.replace(art, frame=(240, 160)), toy, 4)
    assert len(found) == 4 and sum(share for _, share in found) == pytest.approx(1)
    lightness = [.2126*r + .7152*g + .0722*b for r, g, b in (tracer._hex(c) for c, _ in found)]
    assert lightness == sorted(lightness, reverse=True)
    assert all(any(near(c, ink) for ink in (*(c for _, c in TOY_INKS), "#141210")) for c, _ in found)   # its inks and line


@needs_kento
def test_a_survey_kento_cant_read_says_what_kento_wrote(tmp_path, monkeypatch):
    art, path = flat(tmp_path, "#00C080")
    monkeypatch.setattr(tracer, "run_kento", lambda *a, **kw: b'{"pixels": 4}\n')
    with pytest.raises(tracer.KentoRefused, match='flat: kento survey wrote {"pixels": 4}, not a survey'):
        tracer.surveyed(art, path, 3)
    monkeypatch.setattr(tracer, "run_kento", lambda *a, **kw: b'{"colour": 0.1}\n')
    with pytest.raises(tracer.KentoRefused, match='flat: kento measure wrote {"colour": 0.1}, not its measures'):
        tracer.measured(art, path)


def test_a_source_is_a_path_and_one_a_program_could_misread_is_copied_under_a_plain_name(tmp_path):
    art = dataclasses.replace(small(), sha256=(hashlib.sha256(b"a print").hexdigest(),))
    cache = tmp_path / "cache"
    cache.mkdir()
    plain = tmp_path / "print.jpg"
    plain.write_bytes(b"a print")
    assert tracer.source(art, plain, cache) == plain.resolve() or not set(str(plain.resolve())) <= tracer.PLAIN
    for name in ("msl:print.jpg", "print[0].jpg", "print%d.jpg", "@print.jpg"):
        odd = tmp_path / name
        odd.write_bytes(b"a print")
        copy = tracer.source(art, odd, cache)
        assert copy.parent == cache and copy.name == art.sha256[0][:16] + ".jpg" and copy.read_bytes() == b"a print"
    with pytest.raises(SystemExit, match="isn't a file: --source takes the original's path"):
        tracer.source(art, tmp_path / "msl:nothing.jpg", cache)
    with pytest.raises(SystemExit, match="isn't a file"):
        tracer.source(art, tmp_path, cache)


def test_rows_of_colour_indices_are_written_as_a_ppm_that_reads_back():
    data = tracer.ppm([bytes([0, 1]), bytes([1, 0])], ["#FFFFFF", "#102030"])
    assert tracer.read_ppm(data) == (2, 2, bytes.fromhex("FFFFFF" "102030" "102030" "FFFFFF"))


@needs_kento
def test_a_trace_is_drawn_as_a_standalone_svg_of_its_layers(tmp_path):
    text = tracer.document(small(), wobbly(tmp_path))
    drawn = tracer.svg(text)
    assert drawn.startswith('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120"><path d="M0 0h120v120h-120z"')
    assert drawn.count("<path") == 2 and drawn.count('fill-rule="evenodd"') == 2 and "<script" not in drawn


@needs_kento
def test_the_stages_pictures_are_the_blocks_the_line_and_each_level_there_is(tmp_path):
    px = wobbly(tmp_path / "plain")
    art = small(levels={"rough": dict(tolerance=6), "high": dict(tolerance=1)})
    plain = tracer.pictures(art, px)
    assert list(plain) == ["2-quantise.ppm", "4-rough.svg", "4-high.svg"]
    assert tracer.read_ppm(plain["2-quantise.ppm"])[:2] == (120, 120)
    assert len(plain["4-rough.svg"]) < len(plain["4-high.svg"])
    over = dataclasses.replace(art, line="#111111", spray="#FFFFFF")
    lined = tracer.pictures(over, gridded(over, tracer.Pixels(px.order, px.blocks, (("line", px.blocks),
                                                                                    ("spray", px.blocks))),
                                          tmp_path / "lined"))
    assert list(lined) == ["2-quantise.ppm", "3-key.ppm", "3-spray.ppm", "4-rough.svg", "4-high.svg"]
    assert set(tracer.read_ppm(lined["3-key.ppm"])[2]) == {0, 255}


@needs_kento
def test_a_check_says_which_committed_files_a_fresh_trace_matches(tmp_path, monkeypatch):
    monkeypatch.setattr(tracer, "ART", tmp_path)
    art = small(levels={level: dict(tolerance=1 + i) for i, level in enumerate(tracer.LEVELS)})
    px = wobbly(tmp_path / "grids")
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
DRAWN_PAPER = "M0 0h100v80h-100z"       # the paper and a 10-unit square as kento writes path data, which `kento
DRAWN_SQUARE = "M10 10h10v10h-10z"      # draw` reads and no other: relative commands after the first move
PATCH = "M0 0L9 0L9 9Z"      # one sub-path, 13 characters
SEA = PATCH*40


def test_a_trace_is_no_distance_from_itself_and_some_from_any_other_text():
    old = trace_text(("paper", "#FFFFFF", PAPER), ("sea", "#224466", SEA))
    assert tracer.apart(old, old) == 0
    moved = trace_text(("paper", "#FFFFFF", PAPER), ("sea", "#224466", SEA.replace("9 9", "8 8")))
    assert 0 < tracer.apart(old, moved) < 1e-9   # the same sizes and counts, but not the same text
    assert tracer.verdict(tracer.apart(old, moved)) == ("differs from a fresh trace: the same sizes, other coordinates, "
                                                         "where kento's pixels give the same text")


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
    assert tracer.verdict(.0042) == "differs from a fresh trace: 0.42% apart, where kento's pixels give the same text"
    assert tracer.verdict(0.0) == "up to date"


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


@needs_kento
def test_a_fresh_trace_says_no_version_so_it_is_version_1(tmp_path):
    assert set(json.loads(tracer.document(small(), wobbly(tmp_path)))) == {"width", "height", "layers"}


@needs_kento
def test_with_kentos_pixels_a_check_passes_only_the_same_text(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(tracer, "ART", tmp_path)
    art = small(levels={level: dict(tolerance=1 + i) for i, level in enumerate(tracer.LEVELS)})
    px = wobbly(tmp_path / "grids")
    monkeypatch.setitem(tracer.ARTWORKS, art.name, art)
    monkeypatch.setattr(tracer, "source", lambda *a: tmp_path)
    monkeypatch.setattr(tracer, "pixels", lambda *a, **kw: px)
    for level in tracer.LEVELS:
        tracer.write(tracer.target(art, level), tracer.document(tracer.at_level(art, level), px))
    assert tracer.main([art.name, "--check"]) == 0
    assert capsys.readouterr().out.count("up to date") == 4
    # a little more path data in one layer: a failure, however small
    high = json.loads(tracer.document(tracer.at_level(art, "high"), px))
    high["layers"][-1]["d"] += "L1 1"
    tracer.write(tracer.target(art, "high"), json.dumps(high) + "\n")
    assert tracer.main([art.name, "--check"]) == 1
    out = capsys.readouterr().out
    assert re.search(r"disc\.high\.trace\.json\.gz: differs from a fresh trace: \d\.\d\d% apart, where "
                     r"kento's pixels give the same text", out)
    assert out.count("up to date") == 3


@pytest.mark.parametrize("far, passes", [(0.0, True), (sys.float_info.min, False), (.01, False), (None, False)])
def test_a_level_passes_only_when_it_is_the_same_text(far, passes):
    assert tracer.passed(far) is passes


@needs_kento
def test_a_level_traced_at_the_next_levels_settings_is_one_picture_and_some_distance_off(tmp_path):
    art, px = small(), wobbly(tmp_path)
    texts = [tracer.document(dataclasses.replace(art, tolerance=t), px) for t in (1, 3)]
    far = tracer.apart(*texts)
    assert far is not None and far > 0 and not tracer.passed(far)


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
    art = tracer.Artwork(name="x", url="", sha256=(), frame=(10, 10),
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


# ---------------- the stages run on a small picture the tests paint themselves ----------------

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
    """A binary PPM as an 8-bit RGB PNG, which kento reads."""
    w, h, pixels = tracer.read_ppm(ppm)
    rows = b"".join(b"\0" + pixels[y*w*3:(y + 1)*w*3] for y in range(h))
    chunk = lambda kind, data: (struct.pack(">I", len(data)) + kind + data
                                + struct.pack(">I", zlib.crc32(kind + data)))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def read_png(data: bytes) -> tuple[int, int, int, bytes]:
    """A PNG `tracer.png` wrote (8 bits a channel, grey or RGB, no filter): its width, height, channels and pixels."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    chunks, i = {}, 8
    while i < len(data):
        n = struct.unpack(">I", data[i:i + 4])[0]
        chunks[data[i + 4:i + 8]] = data[i + 8:i + 8 + n]
        i += 12 + n
    w, h, depth, kind = struct.unpack(">IIBB", chunks[b"IHDR"][:10])
    channels = {0: 1, 2: 3}[kind]
    rows = zlib.decompress(chunks[b"IDAT"])
    stride = w*channels + 1
    assert depth == 8 and all(rows[y*stride] == 0 for y in range(h))
    return w, h, channels, b"".join(rows[y*stride + 1:(y + 1)*stride] for y in range(h))


@pytest.fixture
def toy(tmp_path, monkeypatch):
    """The toy picture as a PNG file, and an artwork entered in the tracer for it under the name `toy`."""
    data = png(toy_picture())
    path = tmp_path / "toy.png"
    path.write_bytes(data)
    # at 240 and 480 pixels: tolerances of 4 and 1.5 pixels, least areas of 40 and 8, windows of 3, 3 and 15
    levels = {"rough": dict(tolerance=16.667, min_area=694.444, key_tolerance=8.333, key_min_area=173.611),
              "low": dict(tolerance=6.25, min_area=138.889, key_tolerance=3.125, key_min_area=34.722)}
    art = tracer.Artwork(name="toy", kind="print", url="", sha256=(hashlib.sha256(data).hexdigest(),), frame=(120, 80),
                         palette=TOY_INKS, line="#141210", levels=levels, fills_width=240, key_width=480,
                         median=12.5, mode=12.5, key_window=31.25)
    monkeypatch.setitem(tracer.ARTWORKS, "toy", art)
    return path


@needs_kento
def test_set_line_none_traces_an_artwork_without_its_line(toy, tmp_path, capsys):
    out = tmp_path / "stages"
    assert tracer.main(["toy", "--source", str(toy), "--stages", str(out), "--set", "line=none"]) == 0
    names = {Path(line).name for line in capsys.readouterr().out.split()}
    assert "3-key.png" not in names and {"2-quantise.png", "4-low.svg"} <= names
    assert "#141210" not in (out / "4-low.svg").read_text()   # the line's own layer is gone; the blocks are still drawn
    assert tracer.ARTWORKS["toy"].line == "#141210"           # for the run only


def near(a: str, b: str, by: int = 24) -> bool:
    return all(abs(int(a[k:k + 2], 16) - int(b[k:k + 2], 16)) <= by for k in (1, 3, 5))


@needs_kento
def test_stages_writes_a_picture_of_each_stage(toy, tmp_path, capsys):
    out = tmp_path / "stages"
    assert tracer.main(["toy", "--source", str(toy), "--stages", str(out)]) == 0
    written = [Path(line) for line in capsys.readouterr().out.split()]
    names = {p.name for p in written}
    assert {"1-rectify.png", "2-quantise.png", "3-key.png", "4-rough.svg", "4-low.svg"} <= names
    assert "3-spray.png" not in names and "4-medium.svg" not in names   # no flecks, and only the levels it has
    assert all(p.is_file() and p.stat().st_size > 0 for p in written) and {p.parent for p in written} == {out}
    assert {"4-rough.png", "4-low.png"} <= names                        # each trace beside the rectified original
    assert read_png((out / "1-rectify.png").read_bytes())[:3] == (240, 160, 3)
    assert read_png((out / "4-low.png").read_bytes())[:3] == (480, 160, 3)
    w, h, _, px = read_png((out / "2-quantise.png").read_bytes())
    assert (w, h) == (240, 160)
    found = shares(px)
    assert set(found) == {c for _, c in TOY_INKS}                       # every pixel given to one of the blocks
    assert .33 < found["#2F5F9F"] < .43 and .08 < found["#D0402F"] < .16   # the band and the disc, the dark line shared out
    kw, kh, _, key = read_png((out / "3-key.png").read_bytes())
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
    return tracer.Artwork(name="flat", kind="print", url="", sha256=(hashlib.sha256(data).hexdigest(),), frame=(24, 16),
                          palette=(("paper", "#80FF00"), ("green", "#00C080")), fills_width=24, median=41.67, mode=41.67,   # a pixel each
                          **settings), path


def test_a_pixel_goes_to_the_ink_nearest_in_the_artworks_space(tmp_path):
    # a spring green: nearer the deeper green by sRGB's numbers, nearer the lime to the eye (Oklab)
    art, path = flat(tmp_path, "#00FF80")
    blocks = lambda a: {v for row in tracer.through_kento(a, path)[1] for v in row}
    assert blocks(art) == {1}                                                       # sRGB, as before: the green
    assert blocks(dataclasses.replace(art, space="Oklab")) == {0}                   # Oklab: the paper


@needs_kento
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


@needs_kento
def test_palette_with_a_range_scores_each_count_of_inks_and_lists_none(toy, capsys):
    assert tracer.main(["toy", "--source", str(toy), "--palette", "2-4"]) == 0
    *curve, own = capsys.readouterr().out.splitlines()
    assert len(curve) == 3 and own.startswith("the entry's 3 inks: colour ")
    read = [re.fullmatch(r"(\d) inks: colour ([\d.]+)%(?:, ([+-][\d.]+))?", line).groups() for line in curve]
    counts, colours = [int(r[0]) for r in read], [float(r[1]) for r in read]
    assert counts[0] == 2 and counts == sorted(counts)
    assert colours[-1] < colours[0]                              # two inks can't hold a picture of three colours
    assert read[0][2] is None and float(read[1][2]) == pytest.approx(colours[1] - colours[0], abs=.011)


@needs_kento
def test_a_picture_mapped_to_its_own_colours_scores_better_than_to_others(tmp_path):
    art, path = flat(tmp_path, "#00C080")                        # the picture is the green ink itself
    assert tracer.mapped(art, path) == (pytest.approx(0, abs=.01), None)                 # no focus, no focus score
    wrong = dataclasses.replace(art, palette=(("paper", "#80FF00"), ("red", "#C02020")))
    assert tracer.mapped(wrong, path)[0] > 10


@needs_kento
def test_a_palette_kento_cant_score_says_what_kento_wrote(tmp_path, monkeypatch):
    art, path = flat(tmp_path, "#00C080")
    monkeypatch.setattr(tracer, "run_kento", lambda *a, **kw: b'{"colour": "lots"}\n')
    with pytest.raises(tracer.KentoRefused, match='flat: kento score wrote {"colour": "lots"}, not a palette'):
        tracer.mapped(art, path)


def test_a_palette_is_scored_at_the_surveys_width(tmp_path, monkeypatch):
    art, path = flat(tmp_path, "#00C080")
    art = dataclasses.replace(art, fills_width=1600)
    given = []
    def stand_in(_art, args, work, original=None):
        given.append(json.loads(Path(args[1]).read_text()))
        return b'{"colour": 1.5}\n'
    monkeypatch.setattr(tracer, "run_kento", stand_in)
    assert tracer.mapped(art, path) == (1.5, None)
    (settings,) = given
    assert settings["blocks"]["width"] == tracer.SURVEY_WIDTH                          # drafted from 1,600
    tracer.mapped(dataclasses.replace(art, fills_width=200), path)
    assert given[-1]["blocks"]["width"] == 200                                         # never drafted up


def oklab(c: str) -> tuple[float, float, float]:
    """An sRGB colour in Oklab (Ottosson, 2020), as the tracer worked it out before kento chose its inks."""
    linear = lambda v: (u/12.92 if (u := v/255) <= .04045 else ((u + .055)/1.055)**2.4)
    r, g, b = (linear(v) for v in tracer._hex(c))
    l, m, s = ((.4122214708*r + .5363325363*g + .0514459929*b)**(1/3),
               (.2119034982*r + .6806995451*g + .1073969566*b)**(1/3),
               (.0883024619*r + .2817188376*g + .6299787005*b)**(1/3))
    return (.2104542553*l + .7936177850*m - .0040720468*s, 1.9779984951*l - 2.4285922050*m + .4505937099*s,
            .0259040371*l + .7827717662*m - .8086757660*s)


def chosen_in_python(found: list, inks: int, have: list | None = None) -> list:
    """The choice the tracer made in Python before kento made it (`far_apart`, or `further` given the inks it
    `have`): the commonest first, or after those had, then each time the colour whose share's square root times
    its squared distance in Oklab from the nearest chosen is greatest; under .2% a speck, left out unless every
    colour is one (and always, with inks had); the earlier wins a tie. Lightest first as given, or with inks had
    in the order chosen."""
    pool = [cs for cs in found if cs[1] >= .002 and (have is None or cs[0] not in have)]
    pool = pool or ([] if have is not None else list(found))
    far = lambda c, chosen: min(sum((a - b)**2 for a, b in zip(oklab(c), oklab(k))) for k in chosen)
    chosen = list(have) if have is not None else [max(pool, key=lambda cs: cs[1])[0]] if pool else []
    out: list = []
    while len(chosen) - len(have or []) < min(inks, len(pool)):
        best = max((cs for cs in pool if cs[0] not in chosen),
                   key=lambda cs: cs[1]**.5 * (far(cs[0], chosen) if chosen else 1.0))
        chosen.append(best[0])
        out.append(best)
    return out if have is not None else [cs for cs in pool if cs[0] in chosen]


def graded_disc(path: Path) -> Path:
    """A ground grading between four dull corners, and a red disc a two-hundredth of the picture, as a PNG."""
    corners = [tracer._hex(c) for c in ("#F0E8D8", "#A8B0A8", "#C8B090", "#605850")]   # top left, top right, then below
    red = tracer._hex("#C02020")
    def at(x: int, y: int) -> bytes:
        u, v = x/399, y/399
        ground = [(1 - u)*(1 - v)*a + u*(1 - v)*b + (1 - u)*v*c + u*v*d for a, b, c, d in zip(*corners)]
        # the disc's edge antialiased, sixteen samples a pixel: which inks the accents keep turns on those few pixels
        inside = sum(math.hypot(x + (i + .5)/4 - .5 - 300, y + (j + .5)/4 - .5 - 100) <= 16
                     for i in range(4) for j in range(4))/16
        return bytes(round(g + (k - g)*inside) for g, k in zip(ground, red))
    path.write_bytes(tracer.png(400, 400, b"".join(at(x, y) for y in range(400) for x in range(400))))
    return path


DISC_ART = tracer.Artwork(name="disc", url="", sha256=(), frame=(400, 400),
                          palette=(("paper", "#F0E8D8"), ("ink", "#A09888")))


@needs_kento
@pytest.mark.parametrize("inks", [1, 2, 3, 4, 6, 8, 12])
def test_kentos_accents_are_the_ones_the_python_chose(tmp_path, toy, inks):
    for art, path in ((DISC_ART, graded_disc(tmp_path / "disc.png")), (tracer.ARTWORKS["toy"], toy)):
        pool = tracer.kento_survey(art, path, max(tracer.POOL, inks))
        assert tracer.surveyed(art, path, inks, accents=True) == chosen_in_python(pool, inks)


def test_a_survey_with_accents_finds_the_small_red_disc_the_plain_one_loses(tmp_path):
    art, path = DISC_ART, graded_disc(tmp_path / "disc.png")
    red = lambda inks: [c for c, _ in inks if int(c[1:3], 16) > int(c[3:5], 16) + 80]
    plain, kept = tracer.surveyed(art, path, 4), tracer.surveyed(art, path, 4, accents=True)
    assert len(plain) == len(kept) == 4 and not red(plain) and len(red(kept)) == 1
    lightness = [.2126*r + .7152*g + .0722*b for r, g, b in (tracer._hex(c) for c, _ in kept)]
    assert lightness == sorted(lightness, reverse=True)                           # lightest first, the red among them
    tried = lambda inks: dataclasses.replace(art, palette=tuple((f"i{k}", c) for k, (c, _) in enumerate(inks)))
    # one ink of four given to the disc costs the ground: .83 on kento 0.2.0 and 0.3.0
    assert tracer.mapped(tried(kept), path)[0] < tracer.mapped(tried(plain), path)[0] + 1


@needs_kento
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


def test_order_suggests_how_to_lay_the_blocks_and_says_what_it_saves(toy, capsys):
    assert tracer.main(["toy", "--source", str(toy), "--order"]) == 0
    laid, said = capsys.readouterr().out.splitlines()
    assert sorted(tomllib.loads(laid)["laid"]) == ["paper", "sea", "sun"]
    now, then = (float(v) for v in re.fullmatch(r"an edge is drawn ([\d.]+) times as it is laid now, ([\d.]+) times in this order", said).groups())
    assert 1 <= then <= now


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
    assert tracer.pixel_settings(art) == {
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
    plain = tracer.pixel_settings(tall(median=0))
    assert not {"key", "line", "spray"} & set(plain)
    assert plain["blocks"] == {"width": 1000, "height": 1275, "median": 0, "mode": 5, "only": []}   # 5.83 of 1,000: the odd 5
    assert plain["rectify"] == {"saturation": 100}
    sprayed = tracer.pixel_settings(tall(spray="#EEEEEE", spray_over=("ink",)))
    assert sprayed["key"] == {"width": 1000, "height": 1275, "smooth": 0, "window": 11} and "line" not in sprayed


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
    work = tmp_path / "work"
    work.mkdir()
    px = tracer.pixels(art, tmp_path / "original.png", work, read=True)
    assert [name for name, _ in px.order] == ["paper", "red", "ink"]                  # laid light to dark
    assert px.blocks == (b"\x00\x01", b"\x02\x01")
    assert px.mask("line") == (b"\x01\x00\x00\x00", b"\x00" * 4, b"\x00" * 4, b"\x00\x00\x00\x01")
    assert px.mask("spray") == (b"\x00\x01\x00\x00", b"\x00" * 4, b"\x00" * 4, b"\x00" * 4)
    assert json.loads((tmp_path / "kento.seen" / "given.json").read_text()) == tracer.pixel_settings(art)
    assert (tmp_path / "kento.seen" / "original").read_text().strip() == str(tmp_path / "original.png")
    assert px.grids == work and (work / "blocks.pgm").is_file()                      # left there for kento curves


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
        tracer.pixels(small(fills_width=2, median=500, mode=500), tmp_path / "original.png", tmp_path,
                      read=True)


def test_a_mask_kento_writes_with_a_value_over_1_is_refused(tmp_path, monkeypatch):
    kento = stand_in(tmp_path, r'printf "P5\n2 2\n2\n\000\001\002\001" > "$5/blocks.pgm"' "\n"
                               r'printf "P5\n4 4\n2\n\002' + r"\000"*15 + '" > "$5/line.pgm"\n')
    monkeypatch.setenv("KENTO", str(kento))
    art = three(fills_width=2, key_width=4, median=500, mode=500, key_window=250, line="#111111")
    with pytest.raises(tracer.KentoRefused, match="line.pgm is 4 x 4 up to 2, where 4 x 4 up to 1"):
        tracer.pixels(art, tmp_path / "original.png", tmp_path, read=True)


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


FAILING_KENTO = 'touch "$0.ran"; echo "kento: a stand-in" >&2; exit 1\n'


@needs_kento
@pytest.mark.parametrize("flags", [["--score"], ["--stages", "STAGES"], ["--order"], ["--tune", "median=4.17,12.5"],
                                   ["--tune", "median=4.17,12.5", "--jobs", "2"]])
def test_kento_sorts_the_pixels_of_each_run_that_sorts_them(toy, tmp_path, monkeypatch, flags):
    monkeypatch.setenv("KENTO", str(stand_in(tmp_path, FAILING_KENTO)))
    flags = [str(tmp_path / "stages") if f == "STAGES" else f for f in flags]
    with pytest.raises(SystemExit, match="toy: kento failed: kento: a stand-in"):
        tracer.main(["toy", "--source", str(toy), *flags])
    assert (tmp_path / "kento.ran").exists()


@pytest.mark.parametrize("jobs", ["1", "2"])
def test_a_bench_through_kento_leaves_out_an_entry_kento_fails_on(kept, tmp_path, monkeypatch, capsys, jobs):
    monkeypatch.setenv("KENTO", str(stand_in(tmp_path, FAILING_KENTO)))
    out = tmp_path / "bench.csv"
    out.write_text("kept\n")
    args = ["toy", "--originals", str(kept), "--bench", "--jobs", jobs, "-o", str(out)]
    assert tracer.main(args) == 1
    said = capsys.readouterr()
    assert "toy: left out: toy: kento failed: kento: a stand-in" in said.err and "left out toy" in said.out
    assert f"{out} not written: nothing was benched" in said.err and out.read_text() == "kept\n"
    assert (tmp_path / "kento.ran").exists()


def test_a_bench_with_no_kento_to_run_stops_and_writes_no_table(kept, tmp_path, monkeypatch):
    monkeypatch.setenv("KENTO", str(tmp_path / "nowhere"))
    out = tmp_path / "bench.csv"
    out.write_text("kept\n")
    with pytest.raises(SystemExit, match="isn't a program: point it at kento's binary"):
        tracer.main(["toy", "--originals", str(kept), "--bench", "-o", str(out)])
    assert out.read_text() == "kept\n"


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
    # in pixels at 1,000 wide and at a coarseness of 1, with the coarseness beside them for kento to multiply in;
    # in the focus a patch of the line or the spray is kept down to the speck, the finest level's least area
    assert got["curves"] == {
        "grid": 4, "decimals": 1, "coarseness": 2, "tolerance": 1.5, "min_area": 40.0,
        "focus": {"boxes": [[10, 20, 50, 60.5]], "detail": 2.5},
        "line": {"fill": "#111111", "tolerance": .75, "min_area": 8.0, "speck": 8.0},
        "spray": {"fill": "#EEEEEE", "tolerance": .75, "min_area": 2.0, "speck": 2.0}}
    plain = tracer.curve_settings(small(focus=((10, 20, 50, 60),)), px, tracer.pixel_settings(small()))
    assert "focus" not in plain["curves"] and "line" not in plain["curves"]   # a focus no finer is no focus


def multiplied_out(art: "tracer.Artwork", settings: dict) -> dict:
    """`curve_settings` as they were before kento's search: each size at the artwork's coarseness, and in a focus a
    layer's least area worked out here, the larger of its area over the detail squared and its speck."""
    size, curves = tracer.sizes(art), dict(settings["curves"])
    del curves["coarseness"]
    curves |= {"tolerance": size.tolerance, "min_area": size.min_area}
    for over in tracer.OVERS:
        if over.name in curves:
            speck = curves[over.name]["speck"]
            area = getattr(size, over.min_area)
            curves[over.name] = {"fill": curves[over.name]["fill"], "tolerance": getattr(size, over.tolerance),
                                 "min_area": area, "least": max(area/(art.focus_detail*art.focus_detail), speck)}
    return {**settings, "curves": curves}


@needs_kento
@pytest.mark.parametrize("coarseness", [1, 1.7, 4])
def test_a_coarseness_and_a_speck_given_to_kento_trace_as_the_sizes_multiplied_out_did(tmp_path, coarseness):
    art = small(line="#111111", tolerance=.5, coarseness=coarseness, focus=((20, 20, 70, 70),), focus_detail=3)
    px = wobbly()
    px = gridded(art, tracer.Pixels(px.order, px.blocks, (("line", px.blocks),)), tmp_path)
    new = tracer.document(art, px)
    settings = json.loads((tmp_path / tracer.CURVE_SETTINGS).read_text())
    (tmp_path / tracer.CURVE_SETTINGS).write_text(json.dumps(multiplied_out(art, settings)))
    tracer.run_kento(art, ["curves", tmp_path / tracer.CURVE_SETTINGS, tmp_path, "-o", tmp_path / "old.json"],
                     tmp_path)
    assert (tmp_path / "old.json").read_text() == new


def test_a_layer_whose_pixels_were_sorted_without_it_isnt_asked_of_kento_curves():
    art = three(line="#111111")
    px = tracer.Pixels((("paper", "#FFFFFF"), ("ink", "#000000")), ())
    assert "line" not in tracer.curve_settings(art, px, tracer.pixel_settings(three()))["curves"]


def test_pixels_with_no_folder_of_grids_are_refused_a_trace():
    with pytest.raises(ValueError, match="kento traces the grids in a folder, and these pixels have none"):
        tracer.document(small(), wobbly())


def test_a_kento_that_cant_be_had_is_said_before_the_pixels_are_sorted(tmp_path, monkeypatch):
    monkeypatch.setenv("KENTO", str(tmp_path / "none"))
    with pytest.raises(SystemExit, match="which isn't a program"):
        tracer.pixels(small(), tmp_path / "unread.png", tmp_path)


CURVES_STAND_IN = ('if [ "$1" = pixels ]; then printf "P5\\n2 2\\n1\\n\\000\\001\\001\\000" > "$5/blocks.pgm"; exit 0; fi\n'
                   'cp "$2" "$0.curves.json"; echo "$3 $4 $5" > "$0.args"\n')


def test_kento_curves_traces_the_folder_kento_pixels_wrote_and_its_trace_is_read_back(tmp_path, monkeypatch):
    kento = stand_in(tmp_path, CURVES_STAND_IN + 'printf \'{"width":120}\\n\' > "$5"\n')
    monkeypatch.setenv("KENTO", str(kento))
    work = tmp_path / "grids"
    work.mkdir()
    art = small(fills_width=2, median=500, mode=500)
    px = tracer.pixels(art, tmp_path / "original.png", work)
    assert px.blocks == () and px.grids == work                  # left in the folder, and not read back
    assert tracer.document(art, px) == '{"width":120}\n'
    assert (tmp_path / "kento.args").read_text().split() == [str(work), "-o", str(work / tracer.TRACED)]
    given = json.loads((tmp_path / "kento.curves.json").read_text())
    assert given == tracer.curve_settings(art, px, tracer.pixel_settings(art))
    read = tracer.pixels(art, tmp_path / "original.png", work, read=True)
    assert read.blocks == (b"\x00\x01", b"\x01\x00")              # read too, for --stages and the scores


@pytest.mark.parametrize("script, said", [
    ('echo "kento: curves.grid is 0: it must be 1 to 256" >&2; exit 1', "kento failed: kento: curves.grid is 0"),
    ("exit 0", "kento wrote no trace.json"),
])
def test_kento_curves_failing_stops_the_run_saying_why(tmp_path, monkeypatch, script, said):
    monkeypatch.setenv("KENTO", str(stand_in(tmp_path, CURVES_STAND_IN + script + "\n")))
    work = tmp_path / "grids"
    work.mkdir()
    art = small(fills_width=2, median=500, mode=500)
    px = tracer.pixels(art, tmp_path / "original.png", work)
    with pytest.raises(tracer.KentoRefused, match=said):
        tracer.document(art, px)


def test_kento_wasm_is_kept_once_downloaded_and_refused_unless_it_is_the_releases(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    monkeypatch.setattr(tracer, "KENTO_SHA256", hashlib.sha256(b"a component").hexdigest())
    monkeypatch.setattr(tracer.urllib.request, "urlopen", lambda request, timeout: _Served(b"a page"))
    with pytest.raises(SystemExit, match=f"kento.wasm isn't kento {tracer.KENTO_VERSION}'s kento.wasm: its SHA-256 is"):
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
    said = (r"can't be downloaded from .*404.*gh release download v" + re.escape(tracer.KENTO_VERSION)
            + r" --repo tcrossland/kento --pattern kento\.wasm --output .*kento-" + tracer.KENTO_SHA256[:16] + r"\.wasm")
    with pytest.raises(SystemExit, match=said):
        tracer.kento_wasm()


@needs_kento_wasm
def test_kento_wasm_says_why_it_failed_from_its_stderr(tmp_path, monkeypatch):
    monkeypatch.delenv("KENTO", raising=False)
    (tmp_path / "settings.json").write_text(json.dumps(tracer.pixel_settings(small())))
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
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    assert (tracer.pixels(art, link, tmp_path / "a", read=True).blocks
            == tracer.pixels(art, toy, tmp_path / "b", read=True).blocks)


@needs_kento_wasm
def test_kento_wasm_may_read_the_originals_folder_and_not_write_in_it(toy, tmp_path, monkeypatch):
    monkeypatch.delenv("KENTO", raising=False)
    work = tmp_path / "work"
    work.mkdir()
    art = tracer.ARTWORKS["toy"]
    (work / "settings.json").write_text(json.dumps(tracer.pixel_settings(art)))
    before = sorted(p.name for p in toy.parent.iterdir())
    with pytest.raises(tracer.KentoRefused, match="os error 63"):
        tracer.run_kento(art, ["pixels", work / "settings.json", toy, "-o", "/original"], work, toy)
    assert sorted(p.name for p in toy.parent.iterdir()) == before


# The toy picture's trace by kento, pixels and curves both, as SHA-256 of each level's text. kento gives the same
# bytes on every platform, so these hold everywhere. After a change meant to move them (a new kento, another toy
# picture or other settings here), run this test and take the new hashes from its failure.
TOY_TRACES = {
    "rough": "22801b1ad793891b0a779f6fe0a0398137b49a40e6097225b1567d70c5229f31",
    "low": "828c0e5ea311f01c0fa72dd1a799bf840121524e54cc96d4df55924c47858984",
}


@needs_kento
def test_kento_traces_the_toy_picture_to_the_same_text_everywhere(toy, tmp_path):
    art = dataclasses.replace(tracer.ARTWORKS["toy"], spray="#F8F4E8", spray_over=("sea",), decimals=1,
                              focus=((60, 10, 110, 60),), focus_detail=2.5)
    px = tracer.pixels(art, toy, tmp_path)
    traced = {level: hashlib.sha256(tracer.document(tracer.at_level(art, level), px).encode()).hexdigest()
              for level in TOY_TRACES}
    assert traced == TOY_TRACES



# ---------------- kento's other commands, and the pictures they write ----------------

def test_a_png_holds_the_pixels_given_a_row_at_a_time_unfiltered():
    rgb = bytes(range(18))   # 3 x 2
    data = tracer.png(3, 2, rgb)
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    chunks, i = {}, 8
    while i < len(data):
        n = struct.unpack(">I", data[i:i + 4])[0]
        kind, body = data[i + 4:i + 8], data[i + 8:i + 8 + n]
        assert struct.unpack(">I", data[i + 8 + n:i + 12 + n])[0] == zlib.crc32(kind + body)
        chunks[kind] = body
        i += 12 + n
    assert list(chunks) == [b"IHDR", b"IDAT", b"IEND"]
    assert struct.unpack(">IIBBBBB", chunks[b"IHDR"]) == (3, 2, 8, 2, 0, 0, 0)
    assert zlib.decompress(chunks[b"IDAT"]) == b"\0" + rgb[:9] + b"\0" + rgb[9:]
    grey = tracer.png(2, 2, b"\x00\x40\x80\xff", channels=1)
    assert grey[16:29] == struct.pack(">IIBBBBB", 2, 2, 8, 0, 0, 0, 0)


@pytest.mark.parametrize("w, h, pixels, channels", [(2, 2, bytes(11), 3), (0, 1, b"", 3), (2, 1, bytes(2), 2)])
def test_a_png_of_the_wrong_size_or_channels_is_refused(w, h, pixels, channels):
    with pytest.raises(ValueError):
        tracer.png(w, h, pixels, channels)


def test_a_line_of_json_is_read_from_what_kento_writes_last(monkeypatch, tmp_path):
    art = small()
    monkeypatch.setattr(tracer, "run_kento", lambda *args, **kw: b'{"a":1}\n{"b":2}\n')
    assert tracer.kento_json(art, ["measure"], tmp_path) == {"b": 2}
    monkeypatch.setattr(tracer, "run_kento", lambda *args, **kw: b"not json\n")
    with pytest.raises(tracer.KentoRefused, match="kento measure wrote no line of JSON"):
        tracer.kento_json(art, ["measure"], tmp_path)


@needs_kento
def test_what_kento_writes_to_standard_output_is_returned(tmp_path):
    said = tracer.run_kento(small(), ["--version"], tmp_path)
    assert said.decode().strip() == f"kento {tracer.KENTO_VERSION}"


@needs_kento
def test_kento_rectifies_the_original_to_the_size_asked(toy):
    art = tracer.ARTWORKS["toy"]
    for w, h in ((240, 160), (60, 41)):
        pixels = tracer.rectified(art, toy, w, h)
        assert len(pixels) == w*h*3
        corner, foot = pixels[:3], pixels[((h - 1)*w + 2)*3:((h - 1)*w + 3)*3]
        assert max(abs(a - b) for a, b in zip(corner, bytes.fromhex("F0E8D0"))) <= 2   # the paper
        assert max(abs(a - b) for a, b in zip(foot, bytes.fromhex("2F5F9F"))) <= 2     # the sea


@needs_kento
def test_kento_draws_a_trace_at_exactly_the_size_asked_each_axis_on_its_own():
    text = json.dumps({"width": 10, "height": 10, "layers": [
        {"name": "paper", "fill": "#FFFFFF", "d": "M0 0h10v10h-10z"},
        {"name": "ink", "fill": "#000000", "d": "M0 0h5v10h-5z"}]}, separators=(",", ":"))
    pixels = tracer.drawn_trace(small(), text, 20, 4)
    assert len(pixels) == 20*4*3
    row = [pixels[x*3] for x in range(20)]
    assert row == [0]*10 + [255]*10


@needs_kento
def test_a_drawing_kento_refuses_stops_the_run_naming_the_artwork():
    with pytest.raises(tracer.KentoRefused, match="disc: kento failed"):
        tracer.drawn_trace(small(), "not a trace", 4, 4)

# ---------------- stage 9, score ----------------






def squares(tmp_path: Path, name: str, ground: str, square: str | None) -> Path:
    """A picture 200 square of one colour, with a square of another a hundredth of it in the middle."""
    g, q = bytes.fromhex(ground[1:]), bytes.fromhex((square or ground)[1:])
    rows = (b"".join(q if 90 <= x < 110 and 90 <= y < 110 else g for x in range(200)) for y in range(200))
    path = tmp_path / f"{name}.png"
    path.write_bytes(tracer.png(200, 200, b"".join(rows)))
    return path


def square_trace(ground: str, square: str | None) -> str:
    """A trace of `squares` in kento's form."""
    inner = [] if square is None else [{"name": "square", "fill": square, "d": "M90 90h20v20h-20z"}]
    return json.dumps({"width": 200, "height": 200,
                       "layers": [{"name": "ground", "fill": ground, "d": "M0 0h200v200h-200z"}, *inner]})


def square_scores(tmp_path: Path, original: Path, text: str, **kw) -> tuple:
    art = dataclasses.replace(small(**kw), frame=(200, 200), palette=(("ground", "#808080"), ("square", "#D02010")))
    grids = tmp_path / "grids"
    grids.mkdir(exist_ok=True)
    px = tracer.Pixels((("ground", "#808080"), ("square", "#D02010")), (), grids=grids)
    return tracer.scores(art, original, px, text)


@needs_kento
def test_a_trace_is_no_distance_from_the_picture_it_is_of(tmp_path):
    disc = squares(tmp_path, "disc", "#808080", "#D02010")
    s, line, focus = square_scores(tmp_path, disc, square_trace("#808080", "#D02010"))
    assert (s, line, focus) == (tracer.Score(0, 0, 0), None, None)


@needs_kento
def test_accents_sees_a_small_saturated_shape_lost_where_colour_barely_does(tmp_path):
    """A red square a hundredth of a grey picture: painted out, the mean over the frame moves a little and the
    score over the most saturated hundredth a lot; a ground a shade off moves both alike."""
    disc = squares(tmp_path, "disc", "#808080", "#D02010")
    lost = square_scores(tmp_path, disc, square_trace("#808080", None))[0]
    shaded = square_scores(tmp_path, disc, square_trace("#868686", "#D02010"))[0]
    assert lost.accents > 8*lost.colour and lost.accents > 15
    assert shaded.accents < 1 and shaded.accents < lost.accents/20


@needs_kento
def test_a_focus_is_scored_over_its_boxes_alone(tmp_path):
    disc = squares(tmp_path, "disc", "#808080", "#D02010")
    lost = square_trace("#808080", None)
    whole = square_scores(tmp_path, disc, lost)[0]
    here = square_scores(tmp_path, disc, lost, focus=((80, 80, 120, 120),))[2]       # round the square
    there = square_scores(tmp_path, disc, lost, focus=((0, 0, 40, 40),))[2]          # a corner of bare ground
    assert here.colour > 4*whole.colour and here.structure > whole.structure
    assert there == tracer.Focus(0, 0)


def test_a_focus_is_added_to_the_settings_scored_unless_the_trace_has_one():
    art = small(focus=((0, 0, 60, 60),))
    plain = tracer.pixel_settings(art)
    added = tracer.with_focus(art, plain)
    assert added["curves"]["focus"] == {"boxes": [[0, 0, 60, 60]], "detail": 1}       # scored, traced no finer
    assert added["names"] == ["paper", "ink"] and {k: added[k] for k in plain} == plain
    finer = {**plain, "curves": {"grid": 1, "focus": {"boxes": [[0, 0, 30, 30]], "detail": 3}}}
    assert tracer.with_focus(art, finer) == finer                                     # the trace's own boxes
    assert tracer.with_focus(small(), plain) == plain                                 # no focus, nothing added


@needs_kento
def test_scores_kento_cant_read_say_what_kento_wrote(tmp_path, monkeypatch):
    disc = squares(tmp_path, "disc", "#808080", "#D02010")
    monkeypatch.setattr(tracer, "run_kento", lambda *a, **kw: b'{"colour": 1}\n')
    with pytest.raises(tracer.KentoRefused, match='disc: kento score wrote {"colour": 1}, not a trace'):
        square_scores(tmp_path, disc, square_trace("#808080", None))


def test_pixels_with_no_grids_cant_be_scored(tmp_path):
    with pytest.raises(ValueError, match="beside its grids"):
        tracer.scores(small(), tmp_path / "x.png", tracer.Pixels((("paper", "#FFFFFF"),), ()), "{}")


@needs_kento
def test_score_says_how_far_each_level_is_from_the_original_and_writes_nothing(toy, tmp_path, capsys):
    before = sorted(tmp_path.iterdir())
    assert tracer.main(["toy", "--source", str(toy), "--score"]) == 0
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


@needs_kento
def test_levels_prints_each_levels_coarseness_for_the_entry_and_writes_nothing(toy, tmp_path, capsys):
    before = sorted(tmp_path.iterdir())
    assert tracer.main(["toy", "--source", str(toy), "--levels"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "[toy.levels]" and tomllib.loads("\n".join(lines))["toy"]["levels"].keys() == set(tracer.LEVELS)
    rows = [re.fullmatch(r'(\w+) = \{ grid = (\d), coarseness = ([\d.]+) \}   # ([\d,]+) bytes(, structure [\d.]+)?', v)
            for v in lines[1:]]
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


@pytest.mark.parametrize("other", [["--check"], ["--budget", "200", "-o", "x.json"], ["--stages", "x"], ["--kind"]])
def test_score_goes_one_at_a_time_with_the_other_modes(other, capsys):
    with pytest.raises(SystemExit):
        tracer.main(["great-wave", "--score", *other])
    assert "--stages, --score, --kind, --bench and --tune are one" in capsys.readouterr().err


# ---------------- kinds and treatment: what an original is, and how its trace looks ----------------

def entry(**kw) -> dict:
    return dict(name="new", url="", sha256=(), frame=(120, 120), palette=(("paper", "#FFFFFF"), ("ink", "#000000")), **kw)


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


def test_as_traces_an_artwork_as_another_kind_for_the_run_and_set_goes_over_it(toy, tmp_path, monkeypatch, capsys):
    seen = []
    monkeypatch.setattr(tracer, "pixels", lambda art, original, *more, **kw: seen.append(art) or (_ for _ in ()).throw(SystemExit("seen")))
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

# each artwork's measures as `--kind` printed them on 2026-12-17 (kento 0.2.0), with the kind its settings were
# written for and whether the call is close
MEASURED = {
    "great-wave": (.129, .091, .129, .008, .555, "print", False),
    "mona-lisa": (.122, .006, .027, .010, .330, "painting", False),
    "pop-mona": (.141, .042, .075, .010, .475, "print", True),
    "takiyasha-left": (.153, .114, .103, .022, .401, "print", False),
    "takiyasha-centre": (.137, .099, .099, .012, .465, "print", False),
    "takiyasha-right": (.133, .093, .103, .006, .570, "print", False),
    "red-fuji": (.259, .080, .116, .009, .541, "print", True),
    "young-woman": (.039, .001, .018, .006, .437, "painting", False),
    "wheat-field": (.137, .071, .057, .018, .330, "impasto", True),
    "grande-jatte-study": (.094, .010, .036, .014, .305, "impasto", True),
    "rhinoceros": (.035, .210, .117, .033, .341, "woodcut", False),
    "madame-x": (.090, .001, .011, .003, .515, "painting", False),
    "sudden-shower": (.094, .113, .064, .015, .375, "print", False),
    "glittering-sea": (.157, .020, .031, .007, .474, "painting", False),
    "sailing-boats-evening": (.125, .018, .025, .006, .497, "painting", False),
    "sailing-boats-night": (.122, .004, .014, .006, .351, "painting", False),
    "sailing-boats-mist": (.098, .012, .022, .008, .364, "painting", False),
    "taj-mahal-mist": (.063, .017, .032, .006, .534, "painting", False),
    "hirosaki-castle": (.267, .053, .058, .017, .330, "impasto", True),
    "yomei-gate": (.196, .036, .051, .010, .394, "painting", False),
    "toshogu-shrine": (.063, .018, .039, .009, .397, "painting", False),
    "harvesters": (.180, .067, .070, .015, .399, "painting", True),
    "mada-primavesi": (.114, .029, .039, .011, .389, "painting", True),
    "dance-class": (.102, .012, .033, .006, .475, "painting", False),
    "soup-can": (.059, .054, .118, .004, .782, "print", False),
    "aneto-caldo": (.188, .057, .117, .004, .720, "print", False),
    "avecrem": (.761, .046, .129, .002, .676, "print", False),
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





@needs_kento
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
    assert tracer.CAPTURED == {"corners", "levelled", "saturation"} and "saturation" in tracer.SETTABLE
    assert not tracer.CAPTURED & {f.name for f in dataclasses.fields(tracer.Artwork)}             # held once


@needs_kento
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
    assert (art.name, art.url, art.sha256, art.frame, art.kind) == ("sketch", "", ("ab"*32,), (120, 80), "woodcut")
    assert art.palette == (("paper", "#F0E8D0"), ("tone", "#808080"), ("ink", "#141210"))   # in the order written
    assert (art.median, art.mode, art.fills_width) == (5, .62, 1600)      # its own, then the kind's
    assert (art.capture.levelled, art.region, art.laid) == ((4, 90.5), (0, 0, 240, 160), ("paper", "ink", "tone"))
    assert art.capture == tracer.Capture(corners=((0, 0), (240, 0), (240, 160), (0, 160)), levelled=(4, 90.5))
    assert art.only == {"tone": ((0, 0, 60, 80),)}
    bare = entries_of(tmp_path, ENTRY[:ENTRY.index("[sketch.capture]")])["sketch"]
    assert bare.capture == tracer.Capture()
    assert tracer.pixel_settings(bare)["rectify"] == {"saturation": 100, "region": [0, 0, 240, 160]}   # a scan: only its region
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
    (("levelled = [4, 90.5]", "denoise = 2"), "sketch: capture: unknown key 'denoise'"),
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
    (("median = 5", "grid = 257"), "sketch: grid must be 256 or less, not 257"),
    (("median = 5", "decimals = 5"), "sketch: decimals must be 4 or less, not 5"),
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
    with pytest.raises(ValueError, match=re.escape(f"sketch: capture must be a table of corners, levelled, saturation, not {shown}")):
        entries_of(tmp_path, text)


@pytest.mark.parametrize("name", ["deep sea", "añil", "line", "spray", "a"*65])
def test_an_ink_name_a_trace_cant_hold_is_refused(tmp_path, name):
    with pytest.raises(ValueError, match="an ink's name is 1 to 64 letters, digits, - or _"):
        tracer.entered("sketch", {"sha256": "0"*64, "frame": [60, 40],
                                  "palette": {"paper": "#FFFFFF", name: "#000000"}}, tmp_path)


def test_an_entry_may_list_several_hashes_of_one_original(tmp_path):
    assert tracer.entered("sketch", {**ENTERED, "sha256": ["0"*64, "a"*64]}, tmp_path).sha256 == ("0"*64, "a"*64)
    assert tracer.entered("sketch", {**ENTERED, "sha256": ["a"*64]}, tmp_path).sha256 == ("a"*64,)


@pytest.mark.parametrize("given, said", [
    ([], "sketch: sha256 must be a SHA-256 or a list of them, not an empty list"),
    (["0"*64, 3], "sketch: sha256 must be text, not 3"),
    (["0"*64, True], "sketch: sha256 must be text, not True"),
    (["0"*64, ""], "sketch: sha256 must be the original's SHA-256, 64 characters of 0-9 and a-f, not ''"),
    (["0"*64, ["a"*64]], "sketch: sha256 must be text, not ['aaaa"),
    (["0"*64, "a"*64, "0"*64], f"sketch: sha256 lists {'0'*64} more than once"),
    (float("nan"), "sketch: sha256 must be text, not nan"),
])
def test_a_list_of_hashes_with_one_that_isnt_a_hash_is_refused(tmp_path, given, said):
    with pytest.raises(ValueError, match=re.escape(said)):
        tracer.entered("sketch", {**ENTERED, "sha256": given}, tmp_path)


def test_a_file_that_isnt_toml_or_isnt_there_is_refused(tmp_path):
    with pytest.raises(ValueError, match="can't be read as entries"):
        entries_of(tmp_path, "[sketch\n")
    with pytest.raises(ValueError, match="can't be read as entries"):
        tracer.entries(tmp_path / "missing.toml")
    with pytest.raises(ValueError, match="entries.toml: sketch must be a table of settings, not 3"):
        entries_of(tmp_path, "sketch = 3\n")


@pytest.fixture
def toy_entries(tmp_path):
    """The toy picture as a PNG file, and a file that enters it under the name `tried`, by its path."""
    data = png(toy_picture())
    (tmp_path / "toy.png").write_bytes(data)
    path = tmp_path / "entries.toml"
    path.write_text(f'''
[tried]
path = "toy.png"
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


@needs_kento
def test_an_entry_from_a_file_is_traced_from_the_file_it_names(toy_entries, tmp_path, capsys):
    out = tmp_path / "stages"
    assert tracer.main(["tried", "--config", str(toy_entries), "--stages", str(out)]) == 0
    assert {"1-rectify.png", "2-quantise.png", "4-low.svg"} <= {Path(v).name for v in capsys.readouterr().out.split()}
    assert tracer.main(["tried", "--config", str(toy_entries), "--kind"]) == 0
    assert "kind: print" in capsys.readouterr().out


@needs_kento
def test_an_entry_that_names_no_kind_is_traced_as_the_kind_its_measures_suggest_and_says_so(toy_entries, monkeypatch, capsys):
    seen = []
    monkeypatch.setattr(tracer, "pixels", lambda art, original, *more, **kw: seen.append(art) or (_ for _ in ()).throw(SystemExit("seen")))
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


@needs_kento
def test_a_kindless_entry_is_measured_for_bench_and_tune_and_not_for_a_suggestion(toy_entries, monkeypatch, capsys):
    seen = []
    monkeypatch.setattr(tracer, "bench_one", lambda art, cache, budget=None: seen.append(art) or "stopped")
    assert tracer.main(["tried", "--config", str(toy_entries), "--bench"]) == 1
    assert seen[0].kind == "print" and "tried names no kind: traced as a print" in capsys.readouterr().err
    monkeypatch.setattr(tracer, "tune_one", lambda art, original, budget: seen.append(art) or [])
    assert tracer.main(["tried", "--config", str(toy_entries), "--tune", "median=4.17,12.5"]) == 0
    assert [a.kind for a in seen[1:]] == ["print", "print"] and "traced as a print" in capsys.readouterr().err
    assert tracer.main(["tried", "--config", str(toy_entries), "--kind"]) == 0
    assert "names no kind" not in capsys.readouterr().err


@needs_kento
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
    (tmp_path / "toy.png").write_bytes(png(toy_picture()[:-3] + b"\x00\x00\x00"))
    with pytest.raises(SystemExit, match="isn't tried's original: its SHA-256 is"):
        tracer.main(["tried", "--config", str(toy_entries), "--stages", str(tmp_path / "s")])


def test_a_file_cant_enter_a_name_the_vendored_file_has_and_an_unknown_name_lists_them_all(toy_entries, capsys):
    toy_entries.write_text(toy_entries.read_text().replace("[tried", "[great-wave"))
    with pytest.raises(SystemExit):
        tracer.main(["great-wave", "--config", str(toy_entries), "--kind"])
    assert "entries.toml enters great-wave, which artworks.toml already has" in capsys.readouterr().err
    toy_entries.write_text(toy_entries.read_text().replace("[great-wave", "[tried"))
    with pytest.raises(SystemExit):
        tracer.main(["nothing", "--config", str(toy_entries), "--kind"])
    err = capsys.readouterr().err
    assert "no artwork 'nothing'; there are" in err and "tried" in err and "great-wave" in err



def vendored_entries(toy_entries: Path) -> Path:
    """The toy entry as a vendored file would enter it: every level of detail, so all four are traced."""
    levels = "".join(f"[tried.levels.{level}]\ngrid = 1\ncoarseness = {4 - i}\n" for i, level in enumerate(tracer.LEVELS))
    text = toy_entries.read_text()
    path = toy_entries.with_name("vendored.toml")
    path.write_text(text[:text.index("[tried.levels.low]")].replace("[tried]\n", '[tried]\nkind = "print"\n') + levels)
    return path


def test_the_vendored_artworks_are_the_files_entries():
    assert tracer.ARTWORKS == tracer.entries(tracer.ARTWORKS_FILE)


@needs_kento
def test_artworks_and_into_name_the_entries_and_the_folder_their_traces_are_written_to_and_checked_in(
        toy_entries, tmp_path, capsys):
    vendored, into = vendored_entries(toy_entries), tmp_path / "traces"
    into.mkdir()
    before = sorted(tracer.ART.iterdir())
    assert tracer.main(["tried", "--artworks", str(vendored), "--into", str(into)]) == 0
    assert sorted(p.name for p in into.iterdir()) == sorted(f"tried.{level}.trace.json.gz" for level in tracer.LEVELS)
    assert tracer.main(["tried", "--artworks", str(vendored), "--into", str(into), "--check"]) == 0
    assert capsys.readouterr().out.count("up to date") == 4
    (into / "tried.low.trace.json.gz").unlink()
    assert tracer.main(["tried", "--artworks", str(vendored), "--into", str(into), "--check"]) == 1
    assert sorted(tracer.ART.iterdir()) == before                     # the package's folder is left alone
    with pytest.raises(SystemExit):                                    # and its artworks aren't entered
        tracer.main(["great-wave", "--artworks", str(vendored), "--kind"])
    assert "no artwork 'great-wave'; there are tried" in capsys.readouterr().err


@pytest.mark.parametrize("flags, said", [
    (["--artworks", "missing.toml"], "missing.toml can't be read as entries"),
    (["--into", "missing"], "--into takes the folder the traces are in, and"),
    (["--into", "vendored.toml"], "--into takes the folder the traces are in, and"),
    (["--into", "~nobody-here-at-all/traces"], "--into: "),
])
def test_artworks_and_into_refuse_a_file_or_a_folder_that_isnt_one(toy_entries, monkeypatch, capsys, flags, said):
    vendored_entries(toy_entries)
    monkeypatch.chdir(toy_entries.parent)
    with pytest.raises(SystemExit):
        tracer.main(["tried", *flags])
    assert said in capsys.readouterr().err


def test_artworks_config_and_into_read_a_quoted_tilde_as_the_home_folder(toy_entries, tmp_path, monkeypatch, capsys):
    vendored = vendored_entries(toy_entries)
    monkeypatch.setenv("HOME", str(tmp_path))
    with pytest.raises(SystemExit):   # each read from the home folder: the clash is found, so both files were read
        tracer.main(["tried", "--artworks", "~/vendored.toml", "--config", "~/entries.toml", "--into", "~", "--kind"])
    assert "entries.toml enters tried, which vendored.toml already has" in capsys.readouterr().err
    assert vendored.parent == tmp_path


def test_a_tried_entry_cant_take_a_name_from_the_file_artworks_names(toy_entries, capsys):
    vendored = vendored_entries(toy_entries)
    with pytest.raises(SystemExit):
        tracer.main(["tried", "--artworks", str(vendored), "--config", str(toy_entries), "--kind"])
    assert "entries.toml enters tried, which vendored.toml already has" in capsys.readouterr().err

# ---------------- the bench: every entry traced and scored ----------------

BENCH_LINE = (r"(\w+) (\w+): ([\d,]+) bytes, ([\d,]+) gzipped, colour ([\d.]+)%, structure ([\d.]+), "
              r"accents [\d.]+%(?:, line [\d.]+ kept, [\d.]+ stray)?, [\d.]+ s")


@pytest.fixture
def kept(toy, tmp_path):
    """A folder of originals holding the toy picture under its hash's first sixteen characters."""
    folder = tmp_path / "originals"
    folder.mkdir()
    (folder / (tracer.ARTWORKS["toy"].sha256[0][:16] + ".ppm")).write_bytes(toy.read_bytes())
    return folder


@needs_kento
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


@needs_kento
def test_bench_with_no_name_takes_every_entry_and_leaves_out_one_with_no_original(kept, monkeypatch, capsys):
    toy = tracer.ARTWORKS["toy"]
    gone = dataclasses.replace(toy, name="gone", sha256=("0"*64,))
    monkeypatch.setattr(tracer, "ARTWORKS", {"toy": toy, "gone": gone})
    assert tracer.main(["--bench", "--originals", str(kept)]) == 1
    said = capsys.readouterr()
    assert "gone: left out: gone's original isn't published" in said.err
    assert said.out.splitlines()[-1].endswith("; left out gone") and "2 traces of 1 artworks" in said.out


@needs_kento
def test_bench_leaves_out_an_entry_kento_refuses_while_fitting_it_to_the_budget(kept, monkeypatch, capsys):
    run = tracer.run_kento
    def refusing(art, args, *rest, **kw):
        if "--budget" in args:
            raise tracer.KentoRefused(f"{art.name}: kento failed: kento: curves: a layer is past its work limit")
        return run(art, args, *rest, **kw)
    monkeypatch.setattr(tracer, "run_kento", refusing)
    assert tracer.main(["toy", "--bench", "--budget", "1", "--originals", str(kept)]) == 1
    said = capsys.readouterr()
    assert "toy: left out: toy: kento failed: kento: curves: a layer is past its work limit" in said.err
    assert said.out.splitlines()[-1].endswith("; left out toy")


@needs_kento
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
    (["great-wave", "--bench", "--set", "denoise=2"], "--set takes SETTING=VALUE, the setting one of "),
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


@needs_kento
def test_an_original_kept_in_a_folder_is_used_without_a_source(kept, capsys):
    assert tracer.main(["toy", "--originals", str(kept), "--kind"]) == 0
    assert "kind: print" in capsys.readouterr().out
    (kept / (tracer.ARTWORKS["toy"].sha256[0][:16] + ".ppm")).write_bytes(b"not it")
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


@needs_kento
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


@needs_kento
def test_tune_warns_that_the_scores_cant_judge_a_setting_of_the_line(toy, capsys):
    assert tracer.main(["toy", "--source", str(toy), "--tune", "key_threshold=7,11"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[-1].startswith("key_threshold sets the line, and both scores reward a line that is thinner or left out")
    assert "3-key.png" in out[-1]
    assert tracer.main(["toy", "--source", str(toy), "--tune", "median=4.17,20.83"]) == 0
    assert "sets the line" not in capsys.readouterr().out                     # a setting of the fills is judged
    assert tracer.LINE_SETTINGS <= tracer.SETTABLE


@needs_kento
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


@needs_kento
def test_set_changes_a_setting_for_the_run_and_for_every_artwork_benched(tmp_path, monkeypatch, capsys):
    art, path = flat(tmp_path, "#00FF80", levels={"low": dict(tolerance=1, min_area=1)})
    monkeypatch.setitem(tracer.ARTWORKS, "flat", art)
    said = lambda *more: (tracer.main(["flat", "--source", str(path), "--score", *more]), capsys.readouterr().out)[1]
    as_green, as_paper = said(), said("--set", "space=Oklab")
    assert as_green != as_paper and said("--set", "space=sRGB") == as_green
    assert monkeypatch is not None and tracer.ARTWORKS["flat"].space == "sRGB"    # the entry itself is as it was
    colour = lambda line: float(re.search(r"colour ([\d.]+)%", line).group(1))
    assert colour(as_paper) < colour(as_green)                                     # drawn lime, it is nearer the picture


@needs_kento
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
    assert read_png((out / "2-quantise.png").read_bytes())[:2] == (120, 80)  # half the toy's fills_width of 240


# ---------------- the headline: every picture's trace fitted to one size ----------------

@needs_kento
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


@needs_kento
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


@needs_kento
def test_an_artwork_too_big_for_the_budget_keeps_its_levels_and_has_no_fitted_row(kept, tmp_path, capsys):
    rows = tracer.benched(tracer.ARTWORKS["toy"], next(kept.iterdir()), tmp_path, budget=10)[1]
    assert [r.level for r in rows] == ["rough", "low"] and "can't be traced in 10 bytes" in capsys.readouterr().err


@needs_kento
def test_a_budget_is_fitted_from_finer_than_the_settings_when_told(tmp_path):
    art = small()
    px = wobbly(tmp_path)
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
    return dataclasses.replace(small(), name="print", url="https://example.org/print.jpg", sha256=(hashlib.sha256(data).hexdigest(),))


def test_a_kept_file_that_isnt_the_original_is_passed_over_and_replaced_by_the_download(tmp_path, monkeypatch, capsys):
    art = published(b"the print")
    bad = tmp_path / (art.sha256[0][:16] + ".jpg")
    bad.write_bytes(b"cut sho")                                            # a download cut short
    (tmp_path / (art.sha256[0][:16] + ".jpg.bak")).write_bytes(b"something else")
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


def test_an_original_served_in_two_files_is_taken_in_either_and_kept_under_its_own_hash(tmp_path, monkeypatch):
    bare, whole, other = b"the print", b"the print, with its metadata", b"another print"
    art = dataclasses.replace(published(bare), sha256=tuple(hashlib.sha256(v).hexdigest() for v in (bare, whole)))
    for i, data in enumerate((bare, whole)):
        cache, given = tmp_path / f"cache{i}", tmp_path / f"given{i}.jpg"
        cache.mkdir()
        given.write_bytes(data)
        monkeypatch.setattr(tracer.urllib.request, "urlopen", lambda request, timeout: _Served(data))
        path = tracer.source(art, None, cache)
        assert path == cache / f"{art.sha256[i][:16]}.jpg" and path.read_bytes() == data
        monkeypatch.setattr(tracer.urllib.request, "urlopen", lambda request, timeout: pytest.fail("fetched again"))
        assert tracer.source(art, None, cache) == path   # kept, and found under either's name
        assert tracer.source(art, given, cache).read_bytes() == data
        odd = tmp_path / f"msl:{i}.jpg"   # copied under a plain name, which is its own hash's too
        odd.write_bytes(data)
        assert tracer.source(art, odd, cache) == path and path.read_bytes() == data
    monkeypatch.setattr(tracer.urllib.request, "urlopen", lambda request, timeout: _Served(other))
    given.write_bytes(other)
    said = re.escape(f"not {art.sha256[0]} or {art.sha256[1]}")
    for path in (None, given):
        (tmp_path / "empty").mkdir(exist_ok=True)
        with pytest.raises(SystemExit, match=said):
            tracer.source(art, path, tmp_path / "empty")
    with pytest.raises(SystemExit, match=f"under a name that starts {art.sha256[0][:16]} or {art.sha256[1][:16]}$"):
        tracer.source(dataclasses.replace(art, url=""), None, tmp_path / "empty")


@pytest.mark.parametrize("data, kind, suffix", [
    (b"\xff\xd8\xff\xe0\x00\x10JFIF", "a JPEG", ".jpg"),
    (b"\x89PNG\r\n\x1a\n\x00", "a PNG", ".png"),
    (b"II*\x00\x08", "a TIFF", ".tif"), (b"MM\x00*\x00", "a TIFF", ".tif"),
    (b'\xef\xbb\xbf<!DOCTYPE html>\n<HTML lang="en">', "an HTML page", ".html"),
    (b"<!doctype html>\n<head><title>Blocked</title></head>", "an HTML page", ".html"),   # its <html> tag left out
    (b"", "of no type known here", ".bin"), (b"\xff\xd8", "of no type known here", ".bin"),
])
def test_a_file_is_typed_by_the_bytes_it_starts_with(data, kind, suffix):
    assert tracer.file_type(data) == (kind, suffix)


def test_a_refused_download_says_its_size_and_type_and_crosses_a_pool_whole(tmp_path, monkeypatch):
    art, page = published(b"the print"), b"<html>" + b"x"*1234 + b"</html>"
    monkeypatch.setattr(tracer.urllib.request, "urlopen", lambda request, timeout: _Served(page))
    with pytest.raises(tracer.RefusedDownload, match=r"not [0-9a-f]{64}\. It is 1,247 bytes, an HTML page$") as refused:
        tracer.source(art, None, tmp_path)
    crossed = pickle.loads(pickle.dumps(refused.value))
    assert (str(crossed), crossed.data) == (str(refused.value), page)


def refused_check(monkeypatch, *flags: str) -> str:
    """What `--check` says of an artwork whose address serves another JPEG than its original."""
    monkeypatch.setitem(tracer.ARTWORKS, "print", published(b"the print"))
    monkeypatch.setattr(tracer.urllib.request, "urlopen", lambda request, timeout: _Served(NEW_SCAN))
    monkeypatch.setattr(tracer, "pixels", lambda *a, **k: pytest.fail("traced a file that was refused"))
    with pytest.raises(SystemExit) as refused:
        tracer.main(["print", "--check", *flags])
    assert isinstance(refused.value.code, str)   # printed, and the run exits with 1
    return refused.value.code


NEW_SCAN = b"\xff\xd8\xff a new scan"


def test_a_check_keeps_a_refused_download_only_where_refused_says(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    said = refused_check(monkeypatch)
    assert said.endswith(f"It is {len(NEW_SCAN)} bytes, a JPEG") and list(tmp_path.iterdir()) == []
    kept = tmp_path / "a" / "refused" / f"print.{hashlib.sha256(NEW_SCAN).hexdigest()[:16]}.jpg"
    assert refused_check(monkeypatch, "--refused", str(kept.parent)) == f"{said}; kept as {kept}"
    assert kept.read_bytes() == NEW_SCAN and list(kept.parent.iterdir()) == [kept]


def test_refused_reads_a_tilde_as_home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    (tmp_path / "home").mkdir()
    monkeypatch.chdir(tmp_path)   # where a folder named ~ would be made
    refused_check(monkeypatch, "--refused", "~/kept")
    assert [p.name for p in tmp_path.iterdir()] == ["home"] and len(list((tmp_path / "home" / "kept").iterdir())) == 1


def test_a_refused_download_that_cant_be_kept_is_still_refused_for_its_hash(tmp_path, monkeypatch):
    def full(self, data): raise OSError("no space left on device")
    monkeypatch.setattr(Path, "write_bytes", full)
    said = refused_check(monkeypatch, "--refused", str(tmp_path / "refused"))
    assert "isn't print's original: its SHA-256 is" in said and said.endswith("; not kept: no space left on device")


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


# ---------------- a score for line ----------------

@needs_kento
def test_a_traces_line_is_scored_against_the_line_kento_found_and_an_artwork_with_none_has_no_score(tmp_path):
    art = lined()
    rows = tuple(specks())
    px = gridded(art, tracer.Pixels((("paper", "#FFFFFF"), ("ink", "#000000")), tuple(bytes(60) for _ in range(30)),
                                    (("line", rows),)), tmp_path / "grids")
    picture = b"".join(b"\0\0\0" if v else b"\xff\xff\xff" for row in rows for v in row)
    original = tmp_path / "specks.png"
    original.write_bytes(tracer.png(60, 30, picture))
    text = tracer.document(art, px)
    assert tracer.scores(art, original, px, text)[1] == tracer.Line(kept=1, stray=0)
    bare = json.dumps({**json.loads(text), "layers": [v for v in json.loads(text)["layers"] if v["name"] != "line"]})
    assert tracer.scores(art, original, px, bare)[1] == tracer.Line(kept=0, stray=0)
    assert tracer.scores(specked(), original, px, bare)[1] is None                   # no line to score


# ---------------- focus: the boxes that matter, scored on their own ----------------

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

def specks() -> list[bytes]:
    """Two 3 by 3 patches, one in the left half and one in the right."""
    return [bytes(1 if 10 <= y < 13 and (10 <= x < 13 or 40 <= x < 43) else 0 for x in range(60)) for y in range(30)]


LEFT = ((0, 0, 30, 30),)


def specked(**kw) -> "tracer.Artwork":
    """An artwork 60 by 30, its left half its focus."""
    return dataclasses.replace(small(focus=LEFT, **kw), frame=(60, 30))


@needs_kento
def test_a_patch_in_a_focus_is_kept_smaller_and_one_outside_is_not(tmp_path):
    px = gridded(specked(), tracer.Pixels((("paper", "#FFFFFF"), ("ink", "#000000")), tuple(specks())), tmp_path)
    ink = lambda art: layers(art, px)[1]["d"]                                        # each speck of 9 pixels
    assert ink(specked(min_area=16)) == ""
    kept = ink(specked(min_area=16, focus_detail=2))                                 # from 4 pixels in the box
    assert kept.count("M") == 1 and kept.startswith("M1")                            # the left one alone
    assert ink(specked(min_area=16, focus_detail=1.3)) == ""                         # from 9.5: still too small
    assert ink(specked(min_area=4, focus_detail=2)).count("M") == 2                  # one big enough anywhere stays


@needs_kento
def test_an_artworks_focus_is_traced_finer_only_with_a_focus_detail(tmp_path):
    px = wobbly(tmp_path)
    plain = tracer.document(small(tolerance=4), px)
    assert tracer.document(small(tolerance=4, focus=((0, 0, 120, 120),)), px) == plain
    assert tracer.document(small(tolerance=4, focus_detail=4), px) == plain          # nowhere to be finer
    finer = tracer.document(small(tolerance=4, focus=((0, 0, 120, 120),), focus_detail=4), px)
    assert finer == tracer.document(small(tolerance=1), px) != plain
    half = tracer.document(small(tolerance=4, focus=((0, 0, 30, 120),), focus_detail=4), px)
    assert len(plain) < len(half) < len(finer)                                       # only the edge in the box


def lined(**kw) -> "tracer.Artwork":
    """An artwork 60 by 30 whose line is the two specks, each of 9 pixels, the left one in its focus."""
    return specked(line="#000000", **kw)


def line_of(art: "tracer.Artwork", folder: Path) -> str:
    rows = tuple(specks())
    px = tracer.Pixels((("paper", "#FFFFFF"), ("ink", "#000000")), tuple(bytes(60) for _ in range(30)), (("line", rows),))
    return next(v["d"] for v in layers(art, gridded(art, px, folder)) if v["name"] == "line")


@needs_kento
def test_a_line_in_a_focus_keeps_a_patch_its_level_would_drop(tmp_path):
    coarse = dict(key_min_area=8, coarseness=2)                                      # 8 at its finest, 32 at this level
    assert line_of(lined(**coarse), tmp_path) == ""
    assert line_of(lined(**coarse, focus_detail=2), tmp_path).count("M") == 1        # from 8 in the box: the left one
    assert line_of(lined(**coarse, focus_detail=1.5), tmp_path) == ""                # from 14.2: still too small


@needs_kento
def test_a_line_in_a_focus_keeps_nothing_its_finest_trace_would_drop(tmp_path):
    coarse = dict(key_min_area=10, coarseness=2)                                     # 10 at its finest, 40 at this level
    assert line_of(lined(**coarse, focus_detail=4), tmp_path) == ""                  # 40/16 is 2.5, and the floor is 10
    assert line_of(lined(key_min_area=10, focus_detail=4), tmp_path) == ""           # at its finest: no smaller either
    assert line_of(lined(key_min_area=9, focus_detail=4), tmp_path).count("M") == 2  # what the level keeps anywhere
    assert tracer.FOCUS_SPECK == 1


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


@needs_kento
@pytest.mark.parametrize("inks", [1, 2, 3, 5])
@pytest.mark.parametrize("had", [2, 3])
def test_kentos_inks_to_add_are_the_ones_the_python_chose(toy, inks, had):
    art = dataclasses.replace(tracer.ARTWORKS["toy"], palette=TOY_INKS[:had], focus=DISC)
    pool = tracer.kento_survey(art, toy, tracer.POOL, focus=True)
    assert tracer.focus_surveyed(art, toy, inks) == chosen_in_python(pool, inks, [c for _, c in art.palette])


def test_a_survey_asks_kento_to_choose_only_for_accents_or_a_focus(monkeypatch, tmp_path):
    seen = []
    def stand_in(art, args, work, original=None):
        seen.append([str(a) for a in args[3:]])
        return {"pixels": 4, "colours": [{"colour": "#FFFFFF", "pixels": 4}]}
    monkeypatch.setattr(tracer, "kento_json", stand_in)
    art = dataclasses.replace(small(), focus=((0, 0, 10, 10),))
    tracer.surveyed(art, tmp_path, 5), tracer.surveyed(art, tmp_path, 5, accents=True)
    tracer.surveyed(art, tmp_path, 70, accents=True), tracer.focus_surveyed(art, tmp_path, 2)
    size = ["--size", f"{tracer.SURVEY_WIDTH}x{tracer.SURVEY_WIDTH}"]
    assert seen == [["--colours", "5", *size], ["--colours", "64", *size, "--accents", "5"],
                    ["--colours", "70", *size, "--accents", "70"], ["--colours", "64", *size, "--focus", "--more", "2"]]


def test_an_artwork_with_inks_added_keeps_its_own_first():
    art = tracer.with_inks(small(), ["#D0402F", "#2F5F9F"])
    assert art.palette == (("paper", "#FFFFFF"), ("ink", "#000000"), ("focus1", "#D0402F"), ("focus2", "#2F5F9F"))


@needs_kento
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


@needs_kento
def test_the_mapped_colour_over_a_focus_falls_when_its_ink_is_added(toy):
    art = dataclasses.replace(tracer.ARTWORKS["toy"], palette=TOY_INKS[:2], focus=DISC)
    (colour, without), (_, with_red) = tracer.mapped(art, toy), tracer.mapped(tracer.with_inks(art, ["#D0402F"]), toy)
    assert with_red < without/2 and without > 15
    assert without > colour                                                                # the disc is most of the box


@needs_kento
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


@needs_kento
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
    if not found_kento():
        pytest.skip("needs kento.wasm, kept as docs/tracing.md says, or $KENTO")
    monkeypatch.setattr(tracer, "ART", tmp_path)
    art = small(levels={level: dict(tolerance=1 + i) for i, level in enumerate(tracer.LEVELS)})
    px = wobbly(tmp_path / "grids")
    monkeypatch.setitem(tracer.ARTWORKS, art.name, art)
    monkeypatch.setattr(tracer, "source", lambda *a: tmp_path)
    monkeypatch.setattr(tracer, "pixels", lambda *a, **k: px)
    for level in tracer.LEVELS:
        tracer.write(tracer.target(art, level), tracer.document(tracer.at_level(art, level), px))
    return art, px


@needs_kento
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
    assert read_png((out / "disc.high.diff.png").read_bytes())[:2] == (768, 256)
    assert re.search(r"\n  \d+\.\d\d% of pixels differ: .*disc\.high\.diff\.png\n", said)
    assert "disc.medium.trace.json.gz: differs from a fresh trace: not the same version, frame and inks\n" \
           "  no picture: the committed file isn't a trace\n" in said


@needs_kento
def test_a_picture_that_cant_be_drawn_says_why_and_leaves_the_verdict_alone(checked_disc, tmp_path, capsys):
    art, px = checked_disc
    high = json.loads(tracer.document(tracer.at_level(art, "high"), px))
    high["layers"][-1]["d"] += "<"   # reads as a trace, but kento refuses to draw it
    tracer.write(tracer.target(art, "high"), json.dumps(high) + "\n")
    assert tracer.main([art.name, "--check", "--diffs", str(tmp_path / "diffs")]) == 1
    said = capsys.readouterr().out
    assert re.search(r"disc\.high\.trace\.json\.gz: differs from a fresh trace: .*\n  no picture: kento failed", said)
    assert not (tmp_path / "diffs" / "disc.high.diff.png").exists()


@needs_kento
def test_a_level_with_no_committed_file_gets_no_picture_and_no_word_of_one(checked_disc, tmp_path, capsys):
    art, _ = checked_disc
    tracer.target(art, "low").unlink()
    assert tracer.main([art.name, "--check", "--diffs", str(tmp_path / "diffs")]) == 1
    said = capsys.readouterr().out
    assert "disc.low.trace.json.gz: differs from a fresh trace: not the same version, frame and inks\n" in said
    assert "picture" not in said and not (tmp_path / "diffs").exists()


@needs_kento
def test_a_picture_that_cant_be_written_says_why(tmp_path):
    old = trace_text(("paper", "#FFFFFF", DRAWN_PAPER))
    new = trace_text(("paper", "#FFFFFF", DRAWN_PAPER), ("sea", "#224466", DRAWN_SQUARE))
    (tmp_path / "a-file").write_text("")
    said = tracer.pictured(small(), old, new, tmp_path / "a-file" / "x.png")
    assert said.startswith("no picture: ") and "a-file" in said


@pytest.mark.skipif(not hasattr(os, "geteuid") or os.geteuid() == 0, reason="root may write in any folder")
def test_diffs_into_a_folder_this_run_cant_write_in_is_refused_before_tracing(tmp_path, monkeypatch, capsys):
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
    with pytest.raises(SystemExit):   # a quoted ~ reaches the script unexpanded; it is the file in HOME
        tracer.main(["great-wave", "--check", "--diffs", "~/a-file"])
    assert f"--diffs takes a folder, and {tmp_path / 'a-file'} is a file" in capsys.readouterr().err


def test_a_trace_of_another_frame_gets_no_picture(tmp_path):
    old = trace_text(("paper", "#FFFFFF", PAPER), frame=(300, 100))
    new = trace_text(("paper", "#FFFFFF", PAPER))
    assert tracer.pictured(small(), old, new, tmp_path / "a.png") == "no picture: the committed trace has another frame"
    assert tracer.pictured(small(), "{}\n", new, tmp_path / "a.png") == "no picture: the committed file isn't a trace"
    assert not (tmp_path / "a.png").exists()


@needs_kento
def test_a_diff_picture_counts_the_pixels_that_differ(tmp_path):
    old = trace_text(("paper", "#FFFFFF", DRAWN_PAPER))
    new = trace_text(("paper", "#FFFFFF", DRAWN_PAPER), ("sea", "#224466", DRAWN_SQUARE))
    # a 10-unit square drawn at twice the size: 400 of the frame's 200 x 160 pixels, with no antialiased edge
    assert tracer.diff_picture(small(), old, new, tmp_path / "x" / "a.png") == pytest.approx(400/(200*160))
    assert tracer.diff_picture(small(), old, old, tmp_path / "x" / "b.png") == 0
    w, h, _, pixels = read_png((tmp_path / "x" / "a.png").read_bytes())
    assert (w, h) == (3*(200 + 16), 160 + 16) and pixels[:3] == b"\xff\xff\xff"   # three panes, each in a white border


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


@pytest.mark.parametrize("flag", ["--diffs", "--refused"])
def test_diffs_and_refused_go_with_check_into_a_folder(flag, tmp_path, capsys):
    under_a_file = Path(__file__) / "kept"
    for flags, msg in (([flag, str(tmp_path)], f"{flag} goes with --check"),
                       (["--check", flag, __file__], f"{flag} takes a folder, and {__file__} is a file"),
                       (["--check", flag, str(under_a_file)],
                        f"{flag} {under_a_file} can't be written: {Path(__file__).resolve()} isn't a folder")):
        with pytest.raises(SystemExit):
            tracer.main(["great-wave", *flags])
        assert msg in capsys.readouterr().err
