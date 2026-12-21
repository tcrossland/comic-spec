"""Quoted artworks: a public-domain scan vendored with its source and licence and embedded as a data URI (ADR 0001),
or traced to layers of vector paths (ADR 0002), and nothing a page draws reaching outside itself."""
import base64
import gzip
import hashlib
import json
import re
from pathlib import Path

import pytest

from comicspec import art, palette, to_svg
from comicspec.geometry import HEX, mix
from comicspec.greatwave import greatwave
from comicspec.painting import GAP, _picture, painting, widest
from comicspec.palette import PALETTES, recoloured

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
    *[({"source": bad}, f"source must be one of drawn, scan, trace, not {bad!r}") for bad in BAD],
    ({"source": "scan", "fuji": False}, "fuji can't change a scan; use source: drawn"),
    ({"source": "scan", "boats": False, "seed": 3}, "boats, seed can't change a scan; use source: drawn"),
    ({"source": "trace", "fuji": False}, "fuji can't change a trace; use source: drawn"),
    ({"source": "trace", "seed": 8}, "seed can't change a trace; use source: drawn"),
    ({"layers": ["line"]}, "layers only shape a trace; use source: trace"),
    ({"detail": "low"}, "detail only shape a trace; use source: trace"),
    ({"step": 1}, "step only shape a trace; use source: trace"),
    ({"ramp": "sepia"}, "ramp only shape a trace; use source: trace"),
    ({"inks": 4}, "inks only shape a trace; use source: trace"),
    ({"wash": .5}, "wash only shape a trace; use source: trace"),
    ({"cut": .5}, "cut only shape a trace; use source: trace"),
    ({"source": "scan", "detail": ["low", "high"], "step": 1}, "detail, step only shape a trace; use source: trace"),
    ({"source": "scan", "layers": ["line"], "colours": {}}, "layers, colours only shape a trace; use source: trace"),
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


# ---------------- traces ----------------

BUDGET = 300_000   # bytes of JSON: a traced artwork is in every page that draws it
FOLDER = 4_500_000   # bytes on disk: the whole art folder, traces gzipped, in every checkout and install
NUMBER = r"-?(?:\d++\.?\d*+|\.\d++)"   # possessive, so path data that doesn't match is refused at once
SUBPATH = rf"M{NUMBER} ?{NUMBER}(?:[chvl](?: ?{NUMBER})++)+z"
WAVE = ["paper", "sky", "pale", "haze", "wood", "dusk", "dark", "mid", "deep", "line", "spray"]
MONA = ["light", "gold", "flesh", "amber", "sage", "ochre", "moss", "sienna", "olive", "umber", "earth", "shadow",
        "dark", "line"]
SHEETS = {"left": ["paper", "red", "bone", "peach", "straw", "gold", "rust", "shade", "mist", "ash", "grey", "black", "dusk", "blue", "deep", "sky"],
          "centre": ["sky", "peach", "straw", "paper", "bone", "mist", "gold", "shade", "ash", "grey", "dusk", "black", "rust", "red", "blue", "deep"],
          "right": ["sky", "red", "rust", "gold", "straw", "peach", "mist", "bone", "paper", "black", "dusk", "shade", "grey", "ash"]}
EMPTY = {("takiyasha-left", "rough"): {"sky"},
         ("great-wave", "rough"): {"spray"}, ("glittering-sea", "rough"): {"spray"},
         ("yomei-gate", "rough"): {"line"}, ("hirosaki-castle", "rough"): {"line"}}   # blocks with no patch big enough at that level of detail
POP = ["paper", "pale", "yellow", "sky", "ochre", "orange", "green", "grey", "blue", "red", "brown", "slate", "umber",
       "black", "line"]
FUJI = ["paper", "pale", "haze", "rose", "red", "teal", "blue", "peak", "forest", "deep", "line"]
WOMAN = ["light", "silk", "flesh", "clay", "fold", "tan", "grey", "hazel", "brown", "slate", "bark", "umber", "dark",
         "black", "line"]
WHEAT = ["cream", "cloud", "mint", "sky", "haze", "straw", "blue", "teal", "gold", "leaf", "ochre", "deep", "cypress",
         "dark"]
JATTE = ["cream", "grey", "sand", "lime", "grass", "leaf", "moss", "water", "rose", "green", "red", "olive", "mauve",
         "pine", "dark"]
RHINO = ["paper", "tone", "ink"]
MADAME = ["light", "pearl", "flesh", "shade", "russet", "taupe", "table", "wall", "rust", "umber", "sheen", "hair",
          "black", "line"]
SHOWER = ["paper", "tan", "water", "wood", "brown", "red", "slate", "grey", "deep", "black", "line"]
HARVEST = ["sky", "haze", "grey", "wheat", "gold", "straw", "tan", "sage", "ochre", "olive", "brown", "umber", "dark",
           "line"]
MADA = ["white", "pale", "cream", "skin", "mint", "blush", "pink", "lilac", "green", "violet", "rose", "brown", "blue",
        "hair", "line"]
SEA = ["paper", "glint", "blush", "mint", "sand", "haze", "grey", "sea", "hull", "teal", "slate", "dusk", "blue", "sail",
       "deep", "black", "line", "spray"]
# Yoshida's prints from the Minneapolis Institute of Art
EVENING = ["glow", "blush", "peach", "rose", "mauve", "lilac", "dusk", "wood", "slate", "hull", "shadow", "dark", "line"]
NIGHT = ["sail", "glow", "jade", "sea", "night", "hull", "dark", "line", "spray"]
MIST = ["paper", "haze", "grey", "sail", "shade", "hull", "dark", "line"]
TAJ = ["paper", "sand", "haze", "mist", "marble", "terrace", "stone", "gold", "shade", "pink", "orange", "coat", "rust",
       "slate", "maroon", "dark", "line"]
SHRINE = ["sky", "sand", "mist", "stone", "gold", "taupe", "blue", "bark", "red", "moss", "pine", "rust", "slate", "dark",
          "line"]
CASTLE = ["sky", "cream", "ochre", "moss", "peach", "sage", "amber", "slate", "rust", "brown", "line"]
GATE = ["sky", "sand", "stone", "gold", "tan", "sage", "wood", "orange", "moss", "amber", "clay", "green", "rust", "slate",
        "brown", "dark", "line"]
DANCE = ["white", "tulle", "skin", "floor", "wall", "tan", "wood", "sage", "red", "brown", "umber", "dark", "line"]
# the three works in copyright, traced for the strip Caldo (ADR 0005)
CAN = ["paper", "canvas", "gold", "red", "black", "line"]
CARTON = ["paper", "pale", "light", "bright", "mid", "deep", "shade", "dark", "line"]
CUBES = ["paper", "steam", "pale", "yellow", "crust", "haze", "sky", "roast", "band", "sauce", "navy", "red", "line"]
LAYERS = {"aneto-caldo": CARTON, "avecrem": CUBES, "dance-class": DANCE, "glittering-sea": SEA, "grande-jatte-study": JATTE,
          "great-wave": WAVE, "harvesters": HARVEST, "hirosaki-castle": CASTLE,
          "mada-primavesi": MADA, "madame-x": MADAME, "mona-lisa": MONA, "pop-mona": POP,
          "red-fuji": FUJI, "rhinoceros": RHINO, "sailing-boats-evening": EVENING, "sailing-boats-mist": MIST,
          "sailing-boats-night": NIGHT, "soup-can": CAN, "sudden-shower": SHOWER, "taj-mahal-mist": TAJ,
          **{f"takiyasha-{sheet}": [*SHEETS[sheet], "line"] for sheet in sorted(SHEETS)},
          "toshogu-shrine": SHRINE, "wheat-field": WHEAT, "yomei-gate": GATE, "young-woman": WOMAN}
BUDGETS = {name: 450_000 for name in LAYERS if name.startswith("takiyasha-")}   # a sheet of sixteen inks
EVERY = [(name, detail) for name in LAYERS for detail in art.DETAILS]


def test_every_trace_names_its_source_licence_and_hash():
    readme = (art.ART / "README.md").read_text()
    assert art.traces() == list(LAYERS)
    files = sorted(p.name for p in art.ART.iterdir() if p.name.endswith(art.TRACE))
    assert files == sorted(art.trace_file(name, detail).name for name, detail in EVERY)
    for name in art.traces():
        entry = readme.split(f"## {name}.*{art.TRACE}\n", 1)
        assert len(entry) == 2, f"{name}'s traces have no entry in art/README.md"
        body = entry[1].split("\n## ", 1)[0]
        assert "**Source:**" in body and "**Licence:**" in body and "**Traced:**" in body
        for detail in art.DETAILS:
            path = art.trace_file(name, detail)
            text = art.trace_text(name, detail).encode()   # the README's figures are the unpacked JSON's
            assert f"`{path.name}`: {len(text):,} bytes, SHA-256 `{hashlib.sha256(text).hexdigest()}`" in body, path.name


def test_the_art_folder_stays_within_its_size_on_disk():
    assert sum(p.stat().st_size for p in art.ART.iterdir() if p.is_file()) <= FOLDER


@pytest.mark.parametrize("name, detail", EVERY)
def test_a_trace_is_named_layers_of_closed_paths_in_hex_colours_within_its_budget(name, detail):
    text = art.trace_text(name, detail)
    assert len(text.encode()) <= BUDGETS.get(name, BUDGET)
    data = json.loads(text)
    assert set(data) == {"width", "height", "layers"} and data["width"] > 0 and data["height"] > 0
    assert [v["name"] for v in data["layers"]] == LAYERS[name]
    for v in data["layers"]:
        assert set(v) == {"name", "fill", "d"} and HEX.fullmatch(v["fill"])
        assert re.fullmatch(rf"(?:{SUBPATH})*", v["d"]), v["name"]
    assert {v["name"] for v in data["layers"] if not v["d"]} == EMPTY.get((name, detail), set())
    trace = art.traced(name, detail)
    assert (trace.width, trace.height) == (data["width"], data["height"])
    assert [(v.name, v.fill, v.d) for v in trace.layers] == [(v["name"], v["fill"], v["d"]) for v in data["layers"]]
    for v in trace.layers:
        for x, y in re.findall(rf"M({NUMBER}) ?({NUMBER})", v.d):
            assert 0 <= float(x) <= trace.width and 0 <= float(y) <= trace.height, v.name


@pytest.mark.parametrize("name", list(LAYERS))
def test_more_detail_is_more_path_data_in_the_same_colours(name):
    rough, low, medium, high = (art.traced(name, d) for d in art.DETAILS)
    size = lambda trace: sum(len(v.d) for v in trace.layers)
    assert size(rough) < size(low) < size(medium) < size(high)
    assert [(v.name, v.fill) for v in rough.layers] == [(v.name, v.fill) for v in high.layers]
    assert [(v.name, v.fill) for v in low.layers] == [(v.name, v.fill) for v in high.layers]
    assert low.width/low.height == pytest.approx(high.width/high.height, rel=.01)
    assert art.traced(name) is medium


@pytest.mark.parametrize("name", ["nope", "great-wave.trace.json", "great-wave.low", "../art", "great-wave.jpg", None, 1])
def test_only_a_vendored_trace_can_be_drawn(name):
    with pytest.raises(ValueError, match=rf"^no traced artwork .*; there are {', '.join(LAYERS)}$"):
        art.traced(name)


def test_the_great_wave_trace_is_paths_in_the_print_frame_and_no_image():
    page = greatwave(source="trace")
    assert page.startswith('<g transform="translate(-90.0 -37.5)"><g transform="scale(0.5 0.5)"><path ')
    assert "<image" not in page and "data:" not in page and "stroke" not in page
    assert re.findall(r'<path d="[^"]+" fill="(#[0-9A-F]{6})" fill-rule="evenodd"></path>', page) == [
        v.fill for v in art.traced("great-wave").layers]
    titled = greatwave(source="trace", title="BAJO")
    assert titled.rindex("<path") < titled.index("<text")   # the cartouche over the print's own


def test_detail_picks_how_finely_the_great_wave_is_traced():
    rough, low, medium, high = (greatwave(source="trace", detail=d) for d in art.DETAILS)
    assert len(rough) < len(low) < len(medium) < len(high)
    assert greatwave(source="trace") == greatwave(source="trace", detail=None) == medium
    assert low.startswith('<g transform="translate(-90.0 -37.5)"><g transform="scale(1 1)">')


def test_layers_picks_a_traces_layers_and_keeps_the_prints_order():
    trace = art.traced("great-wave")
    fills = {v.name: v.fill for v in trace.layers}
    page = greatwave(source="trace", layers=["line", "paper"])
    assert re.findall(r'fill="(#[0-9A-F]{6})"', page) == [fills["paper"], fills["line"]]
    assert greatwave(source="trace", layers=list(reversed(WAVE))) == greatwave(source="trace")


def test_colours_gives_a_layer_another_colour():
    deep = next(v.fill for v in art.traced("great-wave").layers if v.name == "deep")
    page = greatwave(source="trace", colours={"deep": "#7A1F1F", "mid": None})
    assert 'fill="#7A1F1F"' in page and f'fill="{deep}"' not in page
    assert greatwave(source="trace", colours={}) == greatwave(source="trace", colours={"mid": None}) == greatwave(source="trace")


def test_a_list_of_details_steps_through_them_and_the_first_is_the_still():
    low, medium = (greatwave(source="trace", detail=d) for d in ("low", "medium"))
    inner = lambda page: page[len('<g transform="translate(-90.0 -37.5)">'):-len("</g>")]
    page = greatwave(source="trace", detail=["medium", "low", "medium"])
    first = '<animate attributeName="opacity" values="1;0;1" dur="1.5s" fill="freeze" calcMode="discrete"/>'
    second = '<animate attributeName="opacity" values="0;1;0" dur="1.5s" fill="freeze" calcMode="discrete"/>'
    assert inner(page) == f'<g opacity="1">{first}{inner(medium)}</g><g opacity="0">{second}{inner(low)}</g>'
    quick = greatwave(source="trace", detail=["low", "medium"], step=.25)            # two values: from and to
    assert '<g opacity="0"><animate attributeName="opacity" from="0" to="1" dur="0.5s" fill="freeze"' in quick
    assert greatwave(source="trace", detail=["low", "low"]) == low                   # one level: nothing to step
    assert greatwave(source="trace", detail=["low"]*10, step=.5) == low              # 5 s is within the limit
    titled = greatwave(source="trace", detail=["medium", "low"], title="BAJO")
    assert titled.count("<text") == 4 and titled.index("<text") > titled.rindex("<animate")   # one cartouche, on top
    recoloured = greatwave(source="trace", detail=["medium", "low"], layers=["line", "paper"], colours={"line": "#7A1F1F"})
    assert recoloured.count('fill="#7A1F1F"') == 2 and "#284462" not in recoloured   # every level, the same layers


@pytest.mark.parametrize("kw, msg", [
    *[({"layers": bad}, "layers must be a list of layer names (paper, sky, ") for bad in (*BAD[:3], "line", [], [1], [None], {"line": 1})],
    ({"layers": ["lime"]}, "layers has no lime; did you mean line?"),
    *[({"colours": bad}, "colours must map layer names (paper, sky, ") for bad in (*BAD[:3], "deep", ["deep"], {1: "#000000"})],
    ({"colours": {"dep": "#000000"}}, "colours has no dep; did you mean deep?"),
    *[({"colours": {"deep": bad}}, "colours: deep must be a hex colour such as #284462, or null for the artwork's own, not ")
      for bad in (*BAD[:3], "red", "#12345", ["#000000"])],
    *[({"detail": bad}, f"detail must be one of rough, low, medium, high, not {bad!r}") for bad in (*BAD[:3], "fine", 2)],
    *[({"detail": bad}, f"detail as a list is the levels to step through, two or more of rough, low, medium, high, not {bad!r}")
      for bad in ([], ["low"], ["low", "fine"], ["low", None], ["low", 2], ["low", ["high"]])],
    *[({"detail": ["low", "high"], "step": bad}, f"step must be a number of seconds from 0.1 to 5, not {bad!r}")
      for bad in (True, "1", "0:30", 0, -1, .05, 1e-9, 5.5, 10**400, float("nan"), float("inf"), [1])],
    ({"detail": ["low", "high"], "step": 3}, "2 levels of detail at 3 s each run past 5 s; give fewer, or a shorter step"),
    ({"detail": "low", "step": 1}, "step only times a list of details; give detail two or more levels"),
    *[({"ramp": bad}, f"ramp must be one of sepia, grisaille, blueprint, silhouette, or left out, not {bad!r}")
      for bad in (float("nan"), float("inf"), True, 3, "sepi", ["sepia"])],
    ({"step": 1}, "step only times a list of details; give detail two or more levels"),
])
def test_a_trace_refuses_layers_colours_and_detail_it_cant_read(kw, msg):
    with pytest.raises(ValueError, match=rf"^greatwave: {re.escape(msg)}"):
        greatwave(source="trace", **kw)


@pytest.mark.parametrize("style", ["manga-bw", "noir"])
def test_a_palette_style_recolours_every_layer_of_a_trace(style):
    page = greatwave(source="trace")
    restyled = recoloured(page, PALETTES[style])
    assert restyled != page
    own = {v.fill for v in art.traced("great-wave").layers}
    assert not own & set(re.findall(r'fill="(#[0-9A-Fa-f]{6})"', restyled)) - {"#FFFFFF"}


# ---------------- the painting prop ----------------

def rects(markup: str) -> list[tuple[float, ...]]:
    return [tuple(float(v) for v in m) for m in re.findall(r'<rect x="([\d.-]+)" y="([\d.-]+)" width="([\d.]+)" height="([\d.]+)"', markup)]


def test_a_painting_is_a_traced_work_in_a_frame_as_tall_as_its_shape():
    art_ = painting(x=300, y=200, w=100)
    frame, inner, edge = rects(art_)
    assert frame[:3] == (250, pytest.approx(200 - frame[3]/2, abs=.1), 100)
    trace = art.traced("mona-lisa")
    assert edge[2] == pytest.approx(86) and edge[3] == pytest.approx(86*trace.height/trace.width, abs=.1)
    assert frame[3] == pytest.approx(edge[3] + 14, abs=.1)
    assert f'<g transform="translate({edge[0]:.1f} {edge[1]:.1f})"><g transform="scale({86/trace.width:.5g} ' in art_
    assert art_.count("<path") == len(trace.layers) and "<image" not in art_
    assert 'fill="#8A6A3A"' in art_


def test_a_mount_is_a_card_between_the_picture_and_the_frame():
    plain = rects(painting(x=300, y=200, w=100))
    frame, inner, card, edge = rects(painting(x=300, y=200, w=100, mount=.1))
    assert frame[2] == 100 and card[2] == pytest.approx(86) and edge[2] == pytest.approx(66)
    assert edge[0] - card[0] == pytest.approx(10) and edge[1] - card[1] == pytest.approx(10)
    assert frame[3] < plain[0][3]   # a narrower picture is a shorter one, and the frame with it
    assert 'fill="#F1ECE0"' in painting(mount=.1) and 'fill="#F1ECE0"' not in painting()
    card, edge = rects(painting(x=300, y=200, w=100, frame=None, mount=.1))
    assert card[2] == 100 and edge[2] == pytest.approx(80)
    assert painting(mount=0) == painting()


def test_a_painting_with_no_frame_is_the_bare_picture_at_full_width():
    (edge,) = rects(painting(x=300, y=200, w=100, frame=None))
    assert edge[0] == 250 and edge[2] == 100


def test_a_painting_hangs_either_work_and_takes_a_traces_keys():
    wave = painting(work="great-wave", w=200, detail="low", layers=["paper", "line"], colours={"line": "#112233"})
    assert wave.count("<path") == 2 and 'fill="#112233"' in wave
    frame = rects(wave)[0]
    assert frame[2] > frame[3]   # a landscape print
    assert len(painting(detail="rough")) < len(painting(detail="low")) < len(painting()) < len(painting(detail="high"))
    assert painting(frame="#222222").count("#222222") == 1


TRIPTYCH = ["takiyasha-left", "takiyasha-centre", "takiyasha-right"]


def test_a_painting_of_several_works_hangs_them_side_by_side_in_one_frame():
    art_ = painting(x=300, y=200, w=300, work=TRIPTYCH, detail="rough")
    frame, inner, *edges = rects(art_)
    assert frame[:3] == (150, pytest.approx(200 - frame[3]/2, abs=.1), 300) and len(edges) == 3
    pw = 300 - 2*21
    gap = edges[1][0] - (edges[0][0] + edges[0][2])
    assert gap == pytest.approx(.012*pw, abs=.11) and gap == pytest.approx(edges[2][0] - (edges[1][0] + edges[1][2]), abs=.11)
    assert edges[0][0] == pytest.approx(150 + 21, abs=.1) and edges[2][0] + edges[2][2] == pytest.approx(450 - 21, abs=.1)
    assert len({e[1] for e in edges}) == 1 and len({e[3] for e in edges}) == 1   # one height, one top
    for e in edges:                                                              # each sheet keeps its 2:3 shape
        assert e[3] == pytest.approx(e[2]*1.5, abs=.3)
    assert frame[3] == pytest.approx(edges[0][3] + 42, abs=.1)
    sheets = [art.traced(v, "rough") for v in TRIPTYCH]
    assert art_.count("<path") == sum(1 for s in sheets for v in s.layers if v.d) and art_.count("<g transform=\"translate(") == 3


def test_sheets_of_different_shapes_share_a_height_and_keep_their_proportions():
    (a, b) = rects(painting(w=400, work=["mona-lisa", "great-wave"], detail="rough", frame=None))
    mona, wave = art.traced("mona-lisa", "rough"), art.traced("great-wave", "rough")
    assert a[3] == b[3] and a[0] == 310 - 200 and b[0] + b[2] == pytest.approx(310 + 200, abs=.1)
    assert a[2]/a[3] == pytest.approx(mona.width/mona.height, abs=.01)
    assert b[2]/b[3] == pytest.approx(wave.width/wave.height, abs=.01)


def test_a_frame_holds_twelve_works_and_the_same_one_twice():
    twelve = rects(painting(w=600, work=["mona-lisa"]*12, detail="rough"))[2:]
    assert len(twelve) == 12 and all(e[2] > 0 and e[3] > 0 for e in twelve)
    a, b = rects(painting(work=["mona-lisa", "mona-lisa"], detail="rough", frame=None))
    assert a[2] == pytest.approx(b[2], abs=.11) and b[0] > a[0] + a[2]


def test_a_list_of_one_work_draws_as_its_name_does():
    for kw in ({}, {"frame": None}, {"detail": "low", "layers": ["line"]}):
        assert painting(work=["great-wave"], **kw) == painting(work="great-wave", **kw)


def test_each_sheet_takes_the_layers_and_colours_it_has():
    left, right = art.traced("takiyasha-left", "rough"), art.traced("takiyasha-right", "rough")
    assert "blue" in {v.name for v in left.layers} and "blue" not in {v.name for v in right.layers}
    pair = ["takiyasha-left", "takiyasha-right"]
    both = painting(work=pair, detail="rough", layers=["line", "blue"], colours={"blue": "#112233", "line": "#445566"})
    assert both.count("<path") == 3 and both.count('fill="#112233"') == 1 and both.count('fill="#445566"') == 2
    only = painting(work=pair, detail="rough", layers=["blue"])   # the right sheet has no blue block: an empty sheet
    assert only.count("<path") == 1 and len(rects(only)) == 4


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"{key} must be a number from ") for key in ("x", "y", "w") for bad in (*BAD, "12")],
    ({"w": 0}, "w must be a number from 1 to 10000, not 0"),
    *[({"mount": bad}, "mount must be a number from ") for bad in (*BAD, "0.1", .31, -.1)],
    *[({"work": bad}, f"work must be one of {', '.join(LAYERS)}, or a list of them, not {bad!r}")
      for bad in (*BAD, "mona lisa", [], ["mona-lisa", "mona lisa"], ["mona-lisa", 3], ["mona-lisa", None], [["mona-lisa"]])],
    ({"work": ["takiyasha-left", "takiyasha-right"], "layers": ["lien"]}, "layers has no lien"),
    ({"work": ["takiyasha-left", "takiyasha-right"], "layers": []}, "layers must be a list of layer names"),
    ({"work": ["takiyasha-left", "takiyasha-right"], "colours": {"blue": "navy"}}, "colours: blue must be a hex colour"),
    ({"work": ["takiyasha-left", "takiyasha-right"], "colours": {"bleu": "#112233"}}, "colours has no bleu"),
    *[({"work": ["takiyasha-left", "takiyasha-right"], "layers": bad}, "layers must be a list of layer names")
      for bad in ([True], [["line"]], "line", [None])],
    *[({"work": ["takiyasha-left", "takiyasha-right"], "colours": {"blue": bad}}, "colours: blue must be a hex colour")
      for bad in (True, 3, float("nan"))],
    ({"work": ["takiyasha-left", "takiyasha-right"], "colours": ["blue"]}, "colours must map layer names"),
    ({"work": ["mona-lisa"]*13}, "work lists at most 12 works, not 13"),
    ({"work": ["mona-lisa"]*200}, "work lists at most 12 works, not 200"),
    *[({"detail": bad}, f"detail must be one of rough, low, medium, high, not {bad!r}") for bad in (*BAD[:3], "fine")],
    *[({"frame": bad}, f"frame must be a hex colour such as #E9DFC9, not {bad!r}") for bad in (*BAD[:3], "wood")],
    ({"layers": ["lien"]}, "layers has no lien"),
    ({"work": "great-wave", "colours": {"deep": "blue"}}, "colours: deep must be a hex colour"),
    *[({"work": work, "ramp": bad}, f"ramp must be one of sepia, grisaille, blueprint, silhouette, or left out, not {bad!r}")
      for work in ("mona-lisa", ["takiyasha-left", "takiyasha-right"])
      for bad in (float("nan"), float("inf"), True, 3, "sepi", "Sepia", ["sepia"], {"sepia": 1})],
])
def test_a_painting_refuses_what_it_cant_read(kw, msg):
    with pytest.raises(ValueError, match=rf"^painting: {re.escape(msg)}"):
        painting(**kw)


# ---------------- the ukiyo-e style: a traced print's inks ----------------

def test_ukiyo_e_prints_fills_in_the_great_waves_blocks_and_lines_in_its_key_block():
    from comicspec.palette import PRINT, PRINT_BLOCKS, PRINT_LINE, PRINT_PAPER, ukiyo_e
    wave = {v.name: v.fill for v in art.traced("great-wave").layers}
    assert PRINT == wave and PRINT_LINE == wave["line"] and PRINT_PAPER == wave["paper"]
    assert set(PRINT_BLOCKS) == set(wave.values()) - {wave["line"]}
    for ink in PRINT_BLOCKS:
        assert ukiyo_e(ink, "fill") == ink   # the print's own colours stay as they are
    assert ukiyo_e("#FFFFFF", "fill") == wave["paper"] and ukiyo_e("#1E1A16", "fill") == wave["deep"]
    assert ukiyo_e("#1F3A6E", "fill") == wave["deep"] and ukiyo_e("#E2B48C", "fill") == wave["wood"]
    assert ukiyo_e("#3E7D3A", "fill") in PRINT_BLOCKS and ukiyo_e("#F2C230", "fill") in PRINT_BLOCKS
    assert ukiyo_e(wave["line"], "fill") == wave["line"]   # a fill already in the key block's ink keeps it
    assert ukiyo_e("#1E1A16", "stroke") == ukiyo_e("#B8282A", "stroke") == wave["line"]
    assert ukiyo_e("#FFFFFF", "stroke") == wave["paper"]


def test_ukiyo_e_leaves_the_traced_wave_as_it_is_and_reinks_everything_else():
    page = greatwave(source="trace")
    assert recoloured(page, PALETTES["ukiyo-e"]) == page
    inks = set(v.fill for v in art.traced("great-wave").layers)
    drawn = recoloured(greatwave(), PALETTES["ukiyo-e"])
    assert set(re.findall(r'(?:fill|stroke)="(#[0-9A-Fa-f]{6})"', drawn)) <= inks
    mona = recoloured(painting(), PALETTES["ukiyo-e"])
    assert set(re.findall(r'(?:fill|stroke)="(#[0-9A-Fa-f]{6})"', mona)) <= inks


def test_ukiyo_e_inks_a_limb_as_a_fill_not_as_a_line():
    from comicspec.palette import PRINT
    limb = ('<path d="M0 0 L9 9" fill="none" stroke="#1E1A16" stroke-width="13.4"></path>'
            '<path d="M0 0 L9 9" fill="none" stroke="#C0453A" stroke-width="11"></path>')
    out = recoloured(limb, PALETTES["ukiyo-e"])
    assert re.findall(r'stroke="(#\w+)"', out) == [PRINT["line"], PALETTES["ukiyo-e"]("#C0453A", "fill")]
    assert PALETTES["ukiyo-e"]("#C0453A", "fill") != PRINT["line"]
    assert recoloured(out, PALETTES["ukiyo-e"]) == out


def test_ukiyo_e_outlines_a_dark_shape_in_mid_blue_so_it_reads_on_dark():
    from comicspec.palette import KEYLINES, PRINT
    shape = '<path d="M0 0h9v9z" fill="#1E1A16" stroke="#1E1A16" stroke-width="2"></path>'
    out = recoloured(shape, PALETTES["ukiyo-e"], KEYLINES["ukiyo-e"])
    assert f'fill="{PRINT["deep"]}"' in out and f'stroke="{PRINT["mid"]}"' in out
    light = recoloured(shape.replace('fill="#1E1A16"', 'fill="#FFFFFF"'), PALETTES["ukiyo-e"], KEYLINES["ukiyo-e"])
    assert f'stroke="{PRINT["line"]}"' in light
    kept = recoloured(shape, PALETTES["ukiyo-e"], KEYLINES["ukiyo-e"], keep=frozenset({"#1E1A16"}))
    assert f'stroke="{PRINT["line"]}"' in kept
    for style in ("manga-bw", "noir"):   # the styles before it keyline as they did
        assert f'stroke="{KEYLINES[style]}"' in recoloured(shape, PALETTES[style], KEYLINES[style])


def test_an_empty_layer_is_left_out_of_the_drawing():
    trace = art.Trace(10, 10, (art.Layer("paper", "#FFFFFF", "M0 0h10v10h-10z"), art.Layer("sky", "#7C9BA6", ""),
                               art.Layer("line", "#000000", "M1 1h2v2h-2z")))
    drawn = art.laid("painting", trace, 10, 10)
    assert drawn.count("<path") == 2 and "#7C9BA6" not in drawn
    assert art.laid("painting", trace, 10, 10, layers=["sky"]).count("<path") == 0
    assert [v.name for v in art.traced("takiyasha-left", "rough").layers if not v.d] == ["sky"]


@pytest.mark.parametrize("damage", [lambda b: b[:-9], lambda b: b"not gzip", lambda b: b""], ids=["cut short", "not gzip", "empty"])
def test_a_damaged_trace_is_refused_by_name(tmp_path, monkeypatch, damage):
    good = art.trace_file("great-wave", "rough").read_bytes()
    monkeypatch.setattr(art, "ART", tmp_path)
    (tmp_path / "great-wave.rough.trace.json.gz").write_bytes(damage(good))
    with pytest.raises(ValueError, match=r"great-wave\.rough\.trace\.json\.gz is not a readable trace"):
        art.trace_text("great-wave", "rough")


def versioned(tmp_path, monkeypatch, version: str | None) -> tuple[art.Layer, ...]:
    """Put a copy of a committed trace in a folder of its own, saying it is `version` (JSON, or None for nothing),
    and give the committed trace's layers."""
    text = art.trace_text("great-wave", "rough")
    layers = art.traced("great-wave", "rough").layers
    monkeypatch.setattr(art, "ART", tmp_path)
    said = text if version is None else '{"version":' + version + "," + text[1:]
    (tmp_path / "great-wave.rough.trace.json.gz").write_bytes(gzip.compress(said.encode()))
    return layers


@pytest.mark.parametrize("version", [None, "1"])
def test_a_trace_that_says_no_version_or_version_1_is_read(tmp_path, monkeypatch, version):
    committed = versioned(tmp_path, monkeypatch, version)
    read = art._read.__wrapped__("great-wave", "rough")   # past the cache, which holds the committed file's
    assert read.version == 1 and read.layers == committed


def test_a_trace_newer_than_this_reads_is_refused_by_name_and_version(tmp_path, monkeypatch):
    versioned(tmp_path, monkeypatch, str(art.READS + 1))
    with pytest.raises(ValueError, match=rf"great-wave\.rough\.trace\.json\.gz is a version {art.READS + 1} trace, and this "
                                         rf"comicspec reads up to version {art.READS}"):
        art._read.__wrapped__("great-wave", "rough")


@pytest.mark.parametrize("version", ["0", "-1", "1.0", "2.5", "true", "null", '"1"', "[1]", "1e999"])
def test_a_version_that_is_not_a_whole_number_from_1_is_refused(tmp_path, monkeypatch, version):
    versioned(tmp_path, monkeypatch, version)
    with pytest.raises(ValueError, match=r"great-wave\.rough\.trace\.json\.gz: version must be a whole number from 1"):
        art._read.__wrapped__("great-wave", "rough")


@pytest.mark.parametrize("text", ["[1, 2]", '"a trace"', "3", "null"])
def test_a_file_whose_json_is_not_a_mapping_is_not_a_trace(text):
    with pytest.raises(ValueError, match=r"x\.trace\.json\.gz is not a trace"):
        art.version("x.trace.json.gz", json.loads(text))


def test_every_committed_trace_is_version_1():
    assert {art.traced(name, detail).version for name in art.traces() for detail in art.DETAILS} == {1}


# ---------------- graded layers ----------------

GRADED = art.Trace(10, 10, (
    art.Layer("paper", "#FFFFFF", "M0 0h10v10h-10z"), art.Layer("light", "#AAAAAA", "M0 0h10v6h-10z"),
    art.Layer("sky", "", "M0 0h10v6h-10z", art.Grade((0, 1), (0, 5), ((0, "dark"), (1, "light")))),
    art.Layer("dark", "#555555", "M0 0h10v1h-10z")), 2)


def stops_of(drawn: str) -> list[tuple[str, str]]:
    return re.findall(r'<stop offset="([^"]+)" stop-color="([^"]+)"></stop>', drawn)


def test_a_graded_layer_is_a_linear_gradient_between_the_colours_of_the_layers_its_stops_name():
    drawn = art.laid("painting", GRADED, 10, 10)
    assert drawn.count("<linearGradient") == 1 and drawn.count("<path") == 4
    assert 'gradientUnits="userSpaceOnUse" x1="0" y1="1" x2="0" y2="5"' in drawn
    assert stops_of(drawn) == [("0", "#555555"), ("1", "#AAAAAA")]
    (name,) = re.findall(r'<linearGradient id="([^"]+)"', drawn)
    assert f'fill="url(#{name})"' in drawn and "<foreignObject" not in drawn and "<script" not in drawn
    assert drawn.index("<linearGradient") < drawn.index(f"url(#{name})")
    assert art.laid("painting", GRADED, 10, 10) == drawn                # the same picture is named the same


def test_colours_on_a_block_reach_every_stop_that_names_it():
    drawn = art.laid("painting", GRADED, 10, 10, colours={"dark": "#3B1F4F"})
    assert stops_of(drawn) == [("0", "#3B1F4F"), ("1", "#AAAAAA")] and 'fill="#3B1F4F"' in drawn
    plain = re.findall(r'<linearGradient id="([^"]+)"', art.laid("painting", GRADED, 10, 10))
    assert re.findall(r'<linearGradient id="([^"]+)"', drawn) != plain   # another gradient, another name


def test_colours_on_the_graded_layer_itself_paint_it_flat():
    drawn = art.laid("painting", GRADED, 10, 10, colours={"sky": "#284462"})
    assert "<linearGradient" not in drawn and drawn.count('fill="#284462"') == 1 and drawn.count("<path") == 4


def test_a_graded_layer_drawn_alone_still_takes_its_stops_inks():
    drawn = art.laid("painting", GRADED, 10, 10, layers=["sky"], colours={"light": "#E8B98A"})
    assert drawn.count("<path") == 1 and stops_of(drawn) == [("0", "#555555"), ("1", "#E8B98A")]
    assert art.laid("painting", GRADED, 10, 10, layers=["paper", "dark"]).count("<linearGradient") == 0


def fills_of(drawn: str) -> list[str]:
    return re.findall(r'<path d="[^"]*" fill="([^"]+)"', drawn)


def test_a_ramp_tones_each_flat_layer_by_its_rank_in_lightness():
    dark, light = art.RAMPS["sepia"]
    assert art.tones("painting", GRADED, "sepia") == {"paper": light, "light": mix(dark, light, .5), "dark": dark}
    assert art.tones("painting", GRADED, None) == {}
    drawn = art.laid("painting", GRADED, 10, 10, ramp="sepia")
    assert stops_of(drawn) == [("0", dark), ("1", mix(dark, light, .5))]             # the gradient runs between tones
    assert [v for v in fills_of(drawn) if v.startswith("#")] == [light, mix(dark, light, .5), dark]
    two = art.Trace(10, 10, (art.Layer("a", "#808080", "M0 0h1v1z"), art.Layer("b", "#808080", "M0 0h2v2z"),
                             art.Layer("c", "#101010", "M0 0h3v3z"), art.Layer("d", "#fff", "M0 0h4v4z")), 2)
    assert art.tones("painting", two, "grisaille") == {
        "a": mix(*art.RAMPS["grisaille"], .5), "b": mix(*art.RAMPS["grisaille"], .5),     # one lightness, one tone
        "c": art.RAMPS["grisaille"][0], "d": art.RAMPS["grisaille"][1]}
    one = art.Trace(10, 10, (art.Layer("a", "#808080", "M0 0h1v1z"),), 2)
    assert art.tones("painting", one, "blueprint") == {"a": art.RAMPS["blueprint"][0]}   # one ink: the darkest tone


def test_the_silhouette_ramp_has_two_tones_and_draws_a_graded_layer_flat():
    ink, paper = art.RAMPS["silhouette"]
    four = art.Trace(10, 10, tuple(art.Layer(n, c, "M0 0h1v1z") for n, c in (
        ("a", "#101010"), ("b", "#404040"), ("c", "#404040"), ("d", "#a0a0a0"), ("e", "#ffffff"))), 2)
    assert art.tones("painting", four, "silhouette") == {"a": ink, "b": ink, "c": ink, "d": paper, "e": paper}
    three = art.Trace(10, 10, four.layers[:1] + four.layers[2:4], 2)   # an odd number: the middle goes with the light
    assert art.tones("painting", three, "silhouette") == {"a": ink, "c": paper, "d": paper}
    assert art.tones("painting", art.Trace(10, 10, four.layers[3:4], 2), "silhouette") == {"d": ink}   # a lone ink
    toned = art.tones("painting", GRADED, "silhouette")
    assert set(toned.values()) <= {ink, paper} and len(toned) == len(GRADED.layers)   # the graded layer too
    drawn = art.laid("painting", GRADED, 10, 10, ramp="silhouette")
    assert "Gradient" not in drawn and set(fills_of(drawn)) == {ink, paper}


@pytest.mark.parametrize("work", sorted(art.traces()))
def test_every_traced_work_is_two_tones_as_a_silhouette(work):
    drawn = art.laid("painting", art.traced(work, "rough"), 100, 100, ramp="silhouette")
    assert set(re.findall(r'(?:fill|stop-color)="(#[0-9A-Fa-f]+)"', drawn)) == set(art.RAMPS["silhouette"])


def test_colours_go_over_a_ramp_and_null_keeps_the_artworks_own():
    dark, light = art.RAMPS["blueprint"]
    drawn = art.laid("painting", GRADED, 10, 10, ramp="blueprint", colours={"paper": "#112233", "dark": None})
    assert fills_of(drawn)[0] == "#112233" and fills_of(drawn)[-1] == "#555555"
    assert stops_of(drawn) == [("0", "#555555"), ("1", mix(dark, light, .5))]
    flat = art.laid("painting", GRADED, 10, 10, ramp="blueprint", colours={"sky": "#284462"})
    assert "<linearGradient" not in flat and fills_of(flat)[2] == "#284462"


@pytest.mark.parametrize("ramp", sorted(art.RAMPS))
def test_a_painting_and_the_wave_take_a_ramp(ramp):
    dark, light = art.RAMPS[ramp]
    own = {v.fill.upper() for v in art.traced("mona-lisa", "rough").layers}
    hung = painting(work="mona-lisa", detail="rough", ramp=ramp)
    inks = set(fills_of(hung))
    assert dark in inks and light in inks and not inks & own
    assert hung != painting(work="mona-lisa", detail="rough") and hung.count("<path") == len(fills_of(hung))
    assert painting(work="mona-lisa", detail="rough", ramp=None) == painting(work="mona-lisa", detail="rough")
    wave = greatwave(source="trace", detail="rough", ramp=ramp)
    assert dark in fills_of(wave) and light in fills_of(wave)
    line = greatwave(source="trace", detail="rough", ramp=ramp, layers=["line"])   # ranked among all its inks
    assert fills_of(line) == [dark]
    stepped = greatwave(source="trace", detail=["rough", "low"], ramp=ramp)
    one = wave.count(f'fill="{dark}"')                                               # 1, or several in two tones
    assert stepped.count(f'fill="{dark}"') == 2 * one and (one == 1 or ramp in art.CUT)   # every level, the same tones


FOUR = art.Trace(10, 10, tuple(art.Layer(n, c, "M0 0h1v1z") for n, c in (
    ("paper", "#F0E8D8"), ("cream", "#E8E0D0"), ("red", "#C03020"), ("rust", "#B83828"), ("blue", "#203060"))), 2)


def test_fewer_inks_merge_the_closest_in_colour_and_leave_the_rest_their_own():
    assert art.fewer("painting", FOUR, None) == {} == art.fewer("painting", FOUR, 5) == art.fewer("painting", FOUR, 64)
    four = art.fewer("painting", FOUR, 4)
    assert set(four) in ({"paper", "cream"}, {"red", "rust"}) and len(set(four.values())) == 1   # one pair, one colour
    three = art.fewer("painting", FOUR, 3)
    assert set(three) == {"paper", "cream", "red", "rust"} and three["paper"] == three["cream"] != three["red"] == three["rust"]
    assert "blue" not in three                                    # an ink left alone keeps its own colour, unnamed
    one = art.fewer("painting", FOUR, 1)
    assert len(one) == 5 and len(set(one.values())) == 1
    assert three["red"] not in ("#C03020", "#B83828")              # their mean, neither's own
    assert all(art.HEX.fullmatch(c) for c in one.values())


def test_a_mean_of_two_inks_lies_between_them_and_one_ink_comes_back_as_itself():
    for c in ("#000000", "#FFFFFF", "#C03020", "#203060", "#7F7F7F"):
        assert art._hex(art._oklab(c)) == c
    assert art._oklab("#fff") == art._oklab("#FFFFFF")
    two = art.Trace(10, 10, (art.Layer("a", "#000000", "M0 0h1v1z"), art.Layer("b", "#ffffff", "M0 0h1v1z")), 2)
    grey = art.fewer("painting", two, 1)["a"]
    assert grey[1:3] == grey[3:5] == grey[5:7] and 0 < int(grey[1:3], 16) < 255


@pytest.mark.parametrize("bad", [0, -1, 65, 2.0, 2.5, float("nan"), float("inf"), True, False, "4", [4], {"n": 4}])
def test_inks_must_be_a_whole_number_in_range(bad):
    for draw in (lambda: art.fewer("painting", FOUR, bad), lambda: painting(inks=bad),
                 lambda: greatwave(source="trace", inks=bad)):
        with pytest.raises(ValueError, match=r"inks must be a whole number from 1 to 64, or left out, not "):
            draw()


def test_a_ramp_ranks_the_inks_that_are_left_and_colours_go_over_both():
    dark, light = art.RAMPS["sepia"]
    toned = art.reinked("painting", FOUR, None, "sepia", 3)
    assert toned["paper"] == toned["cream"] == light and toned["blue"] == dark and toned["red"] == toned["rust"]
    assert toned["red"] == mix(dark, light, .5).upper()                              # three inks, three tones
    over = art.reinked("painting", FOUR, {"rust": "#112233", "cream": None}, None, 3)
    assert over["rust"] == "#112233" and over["cream"] is None and over["red"] != "#C03020"
    drawn = art.laid("painting", FOUR, 10, 10, colours={"cream": None}, inks=3)
    assert fills_of(drawn)[1] == "#E8E0D0" and fills_of(drawn)[0] != "#F0E8D8"       # null keeps the artwork's own


LINED = art.Trace(10, 10, tuple(art.Layer(n, c, "M0 0h1v1z") for n, c in (
    ("paper", "#F0E8D8"), ("sky", "#203060"), ("red", "#C03020"), ("line", "#101010"))), 2)


def test_a_wash_lightens_every_layer_but_the_line_towards_the_paper():
    assert art.washed("painting", LINED, None, {}) == {} == art.washed("painting", LINED, 0, {})
    half = art.washed("painting", LINED, .5, {})
    assert half == {"sky": mix("#203060", "#F0E8D8", .5).upper(), "red": mix("#C03020", "#F0E8D8", .5).upper()}
    assert art.washed("painting", LINED, 1, {}) == {"sky": "#F0E8D8", "red": "#F0E8D8"}   # all paper, and the line
    drawn = fills_of(art.laid("painting", LINED, 10, 10, wash=.5))
    assert drawn == ["#F0E8D8", half["sky"], half["red"], "#101010"]
    assert art.laid("painting", LINED, 10, 10, wash=0) == art.laid("painting", LINED, 10, 10)


def test_a_wash_goes_over_fewer_inks_and_a_ramp_and_under_colours():
    dark, light = art.RAMPS["sepia"]
    toned = art.reinked("painting", LINED, None, "sepia", None, .5)
    assert toned["paper"] == light and toned["line"] == dark                         # the ramp's paper and its line
    assert toned["sky"] == mix(art.reinked("painting", LINED, None, "sepia")["sky"], light, .5).upper()
    few = art.reinked("painting", LINED, None, None, 3, .5)
    assert few["sky"] == mix(art.fewer("painting", LINED, 3).get("sky", "#203060"), few.get("paper", "#F0E8D8"), .5).upper()
    over = art.reinked("painting", LINED, {"red": "#112233", "sky": None}, None, None, .5)
    assert over["red"] == "#112233" and over["sky"] is None
    graded = art.laid("painting", GRADED, 10, 10, wash=.5)                            # a gradient follows its stops
    assert stops_of(graded) != stops_of(art.laid("painting", GRADED, 10, 10))


@pytest.mark.parametrize("bad", [-.1, 1.1, float("nan"), float("inf"), True, False, "0.5", [.5], {"n": .5}])
def test_a_wash_must_be_a_number_from_0_to_1(bad):
    for draw in (lambda: art.washed("painting", LINED, bad, {}), lambda: painting(wash=bad),
                 lambda: greatwave(source="trace", wash=bad)):
        with pytest.raises(ValueError, match=r"wash must be a number from 0 to 1, or left out, not "):
            draw()


def test_a_painting_and_the_wave_take_a_wash_and_keep_their_line():
    plain, pale = painting(work="sudden-shower", detail="rough"), painting(work="sudden-shower", detail="rough", wash=.6)
    assert fills_of(plain)[-1] == fills_of(pale)[-1] and fills_of(plain)[1:-1] != fills_of(pale)[1:-1]
    assert plain.count("<path") == pale.count("<path")                               # no other trace, no more paths
    wave = greatwave(source="trace", detail="rough", wash=.6)
    assert fills_of(greatwave(source="trace", detail="rough", layers=["line"])) == fills_of(
        greatwave(source="trace", detail="rough", layers=["line"], wash=.6))
    assert fills_of(wave) != fills_of(greatwave(source="trace", detail="rough"))
    three = painting(work=["takiyasha-left", "takiyasha-centre", "takiyasha-right"], detail="rough", wash=.5)
    assert three.count("<path") == painting(work=["takiyasha-left", "takiyasha-centre", "takiyasha-right"], detail="rough").count("<path")


def test_a_wash_under_silhouette_makes_a_third_tone_and_draws_a_gradient_flat():
    dark, light = art.RAMPS["silhouette"]
    between = mix(dark, light, .5).upper()
    cut = art.reinked("painting", LINED, None, "silhouette", None, .5)
    assert cut == {"paper": light, "red": light, "sky": between, "line": dark}        # the line keeps the ramp's ink
    flat = art.reinked("painting", GRADED, None, "silhouette", None, .5)
    assert flat["sky"] == flat["dark"] == between                                     # no line layer: its dark pales
    drawn = art.laid("painting", GRADED, 10, 10, ramp="silhouette", wash=.5)
    assert stops_of(drawn) == [] and fills_of(drawn) == [light, light, between, between]


def test_a_trace_with_no_line_layer_pales_all_over():
    pale = art.washed("painting", FOUR, .5, {})
    assert set(pale) == {"cream", "red", "rust", "blue"}                              # all but the paper itself
    assert pale["blue"] == mix("#203060", "#F0E8D8", .5).upper()                      # its darkest ink too
    assert "line" not in {v.name for v in art.traced("wheat-field", "rough").layers}
    plain, washed = painting(work="wheat-field", detail="rough"), painting(work="wheat-field", detail="rough", wash=.5)
    assert fills_of(plain)[-1] != fills_of(washed)[-1]


@pytest.mark.parametrize("key", ["wash", "inks", "cut"])
def test_a_null_wash_inks_or_cut_is_the_key_left_out(key):
    assert painting(work="sudden-shower", detail="rough", **{key: None}) == painting(work="sudden-shower", detail="rough")
    assert greatwave(source="trace", detail="rough", **{key: None}) == greatwave(source="trace", detail="rough")


def test_sheets_in_one_frame_wash_towards_the_palest_ink_of_them_all():
    def sheet(*inks): return art.Trace(10, 10, tuple(art.Layer(n, c, "M0 0h1v1z") for n, c in inks), 2)
    left, right = sheet(("paper", "#F0E8D8"), ("sky", "#203060")), sheet(("ground", "#C0C0C0"), ("sea", "#204060"))
    (_, _, one), (_, _, two) = _picture([left, right], 21, 10, 1, None, None, None, None, .5)
    assert fills_of(one) == ["#F0E8D8", mix("#203060", "#F0E8D8", .5).upper()]
    assert fills_of(two) == [mix("#C0C0C0", "#F0E8D8", .5).upper(), mix("#204060", "#F0E8D8", .5).upper()]
    alone = fills_of(art.laid("painting", right, 10, 10, wash=.5))                    # by itself, its ground is its paper
    assert alone[0] == "#C0C0C0" and alone != fills_of(two)


def test_a_cut_draws_an_outline_in_straight_edges_no_further_from_it_than_asked():
    assert art._cut("M0 0h10v10h-10z", 1) == "M0 0L10 0L10 10L0 10Z"                  # a square is its own cut
    wobbly = "M0 0l5 .4 5-.4c2 3 2 7 0 10l-5 .4-5-.4z"            # two sides stray by 0.4, and a curve bulges by 1.5
    assert art._cut(wobbly, 2) == "M0 0L10 0L10 10L0 10Z"
    assert art._cut(wobbly, .5) == "M0 0L10 0L11.5 5L10 10L0 10Z"                     # the curve's bulge, not its chord
    assert art._cut(wobbly, .3) == "M0 0L5 0.4L10 0L10.83 1.574L11.5 5L10.83 8.426L10 10L5 10.4L0 10Z"
    smooth = "M0 0C0 5 10 5 10 0S20-5 20 0V10H0Z"                                     # `s` mirrors the handle before it
    assert art._cut(smooth, 1) == art._cut("M0 0C0 5 10 5 10 0C10-5 20-5 20 0V10H0Z", 1)
    assert "L12.59 -3.333L" in art._cut(smooth, 1)
    assert art._cut("M0 0q5 4 10 0t10 0v10h-20z", 1) == art._cut("M0 0q5 4 10 0q5-4 10 0v10h-20z", 1)
    assert art._rings("M1e+1 0h1E1v10z") == [[(10, 0), (20, 0), (20, 10)]]            # an exponent is a number
    for short, spelled in (("M0 0l5 5s2 4 6 0", "M0 0L5 5C5 5 7 9 11 5"),             # no handle to mirror after a line
                           ("M0 0q5 4 10 0s5 4 10 0", "M0 0Q5 4 10 0C10 0 15 4 20 0"),    # nor after a quadratic
                           ("M0 0h9v9zs2 4 6 0", "M0 0H9V9ZC0 0 2 4 6 0"),               # nor after a close
                           ("M0 0c1 2 3 2 4 0 1-2 3-2 4 0s3 2 4 0", "M0 0C1 2 3 2 4 0C5-2 7-2 8 0C9 2 11 2 12 0"),
                           ("M0 0q2 3 4 0t4 0t4 0", "M0 0Q2 3 4 0Q6-3 8 0Q10 3 12 0")):
        (a,), (b,) = art._rings(short), art._rings(spelled)
        assert len(a) == len(b) and all(p == pytest.approx(q) for p, q in zip(a, b))
    assert art._cut("M0 0h10v10h-10zM20 20h.2v.2z", 1) == "M0 0L10 0L10 10L0 10Z"     # a speck is dropped
    assert art._cut("M0 0H10V10H0ZM20 0L30 0 30 10Z", 1) == "M0 0L10 0L10 10L0 10ZM20 0L30 0L30 10Z"
    with pytest.raises(ValueError, match="a command a cut can't follow: 'a'"):
        art._cut("M0 0a5 5 0 0 1 10 0z", 1)


def test_a_cut_leaves_the_line_out_and_nothing_changes_at_0():
    plain = art.laid("painting", LINED, 10, 10)
    assert art.laid("painting", LINED, 10, 10, cut=0) == plain == art.laid("painting", LINED, 10, 10, cut=None)
    assert art.faceted("painting", LINED, None) is LINED is art.faceted("painting", LINED, 0)
    assert fills_of(art.laid("painting", LINED, 10, 10, cut=.5)) == ["#F0E8D8", "#203060", "#C03020"]
    few = art.laid("painting", LINED, 10, 10, cut=.5, inks=2, wash=.5)                # under the other keys too
    assert len(fills_of(few)) == 3 and "#101010" not in fills_of(few)
    graded = art.laid("painting", GRADED, 10, 10, cut=.5)                             # a gradient keeps its stops
    assert stops_of(graded) == stops_of(art.laid("painting", GRADED, 10, 10))


@pytest.mark.parametrize("bad", [-.1, 1.1, float("nan"), float("inf"), True, False, "0.5", [.5], {"n": .5}])
def test_a_cut_must_be_a_number_from_0_to_1(bad):
    for draw in (lambda: art.faceted("painting", LINED, bad), lambda: painting(cut=bad),
                 lambda: greatwave(source="trace", cut=bad)):
        with pytest.raises(ValueError, match=r"cut must be a number from 0 to 1, or left out, not "):
            draw()


def test_a_painting_and_the_wave_are_cut_to_polygons_a_fraction_of_the_size():
    edges = re.compile(r"(M[-\d. ]+(L[-\d. ]+){2,}Z)+")
    for plain, cut in ((painting(work="wheat-field", detail="rough", frame=None),
                        painting(work="wheat-field", detail="rough", frame=None, cut=.5)),
                       (greatwave(source="trace", detail="rough"), greatwave(source="trace", detail="rough", cut=.5))):
        drawn = re.findall(r'<path d="([^"]*)" fill="#', cut)
        assert drawn and all(edges.fullmatch(d) for d in drawn)
        assert len(cut) < len(plain)/4
    line = next(v.fill for v in art.traced("great-wave", "rough").layers if v.name == "line")
    assert line in fills_of(greatwave(source="trace", detail="rough"))                # the wave has a line layer
    assert line not in fills_of(greatwave(source="trace", detail="rough", cut=.5))
    finer, coarser = (painting(work="wheat-field", detail="rough", cut=v) for v in (.2, .8))
    assert len(coarser) < len(finer)
    names = ["takiyasha-left", "takiyasha-centre", "takiyasha-right"]
    assert len(painting(work=names, detail="rough", cut=.5)) < len(painting(work=names, detail="rough"))/4


def test_a_gradient_runs_between_its_stops_new_colours():
    plain, few = art.laid("painting", GRADED, 10, 10), art.laid("painting", GRADED, 10, 10, inks=2)
    merged = art.fewer("painting", GRADED, 2)
    assert set(merged) == {"paper", "light"}   # white and the light grey are the closer pair in Oklab
    assert stops_of(few) == [("0", "#555555"), ("1", merged["light"])]
    assert stops_of(plain) != stops_of(few)


@pytest.mark.parametrize("work", sorted(art.traces()))
def test_every_traced_work_prints_in_as_many_inks_as_asked(work):
    trace = art.traced(work, "rough")
    own = len({v.fill.upper() for v in trace.layers if v.grade is None})
    for n in (1, 2, 4):
        drawn = art.laid("painting", trace, 100, 100, inks=n)
        assert len(set(re.findall(r'(?:fill|stop-color)="(#[0-9A-Fa-f]+)"', drawn))) == min(n, own)
    assert art.laid("painting", trace, 100, 100, inks=own) == art.laid("painting", trace, 100, 100)


def test_a_painting_and_the_wave_print_in_fewer_inks_and_several_sheets_share_them():
    assert painting(work="wheat-field", detail="rough", inks=4) != painting(work="wheat-field", detail="rough")
    assert len(set(fills_of(painting(work="wheat-field", detail="rough", inks=4, frame=None)))) == 4
    pair = ["takiyasha-left", "takiyasha-right"]
    assert len(set(fills_of(painting(work=pair, detail="rough", inks=3, frame=None)))) == 3   # among both, not each
    wave = greatwave(source="trace", detail="rough", inks=3)
    assert len(set(fills_of(wave))) == 3
    stepped = greatwave(source="trace", detail=["rough", "low"], inks=3)
    assert set(fills_of(stepped)) == set(fills_of(wave))                              # every level, the same inks
    assert set(fills_of(greatwave(source="trace", detail="rough", inks=3, ramp="silhouette"))) == set(art.RAMPS["silhouette"])


def test_a_silhouette_over_several_sheets_is_two_tones_across_them_all():
    pair = ["takiyasha-left", "takiyasha-right"]
    hung = painting(work=pair, detail="rough", ramp="silhouette", frame=None)
    assert set(fills_of(hung)) == set(art.RAMPS["silhouette"])   # no third tone where the sheets' inks differ


def test_a_ramp_over_several_sheets_gives_a_shared_ink_one_tone():
    pair = ["takiyasha-left", "takiyasha-right"]
    left, right = (art.traced(v, "rough") for v in pair)
    shared = [v.name for v in left.layers if v.name in {w.name for w in right.layers} and v.d
              and next(w for w in right.layers if w.name == v.name).d]
    assert shared
    hung = painting(work=pair, detail="rough", ramp="sepia", frame=None)
    a, b = hung.split("</g></g>")[:2]
    every = art.Trace(left.width, left.height, tuple({v.name: v for s in (left, right) for v in s.layers}.values()), 2)
    want = art.tones("painting", every, "sepia")
    for sheet, part in ((left, a), (right, b)):
        drawn = [v.name for v in sheet.layers if v.d]
        assert fills_of(part) == [want[k] for k in drawn]
    assert painting(work=pair, detail="rough", ramp="sepia", colours={"blue": "#112233"}).count('fill="#112233"') >= 1
    own = next(v.fill for v in left.layers if v.name == shared[0])                   # null keeps the artwork's own
    assert f'fill="{own}"' in painting(work=pair, detail="rough", ramp="sepia", colours={shared[0]: None})
    assert f'fill="{own}"' not in hung


def test_a_print_palette_keeps_a_gradient_smooth_and_a_palette_of_flat_tones_steps_it():
    drawn = art.laid("painting", GRADED, 10, 10)
    printed = stops_of(recoloured(drawn, PALETTES["ukiyo-e"]))
    assert [at for at, _ in printed] == ["0", "1"] and all(c in palette.PRINT_INKS for _, c in printed)
    stepped = stops_of(recoloured(drawn, PALETTES["noir"]))
    assert [at for at, _ in stepped] == ["0", "0.5", "0.5", "1"]        # each tone flat, changing halfway
    assert [c for _, c in stepped] == ["#45454A", "#45454A", "#8A8A8E", "#8A8A8E"]


def test_a_screentone_in_a_gradient_is_the_grey_its_dots_average_to():
    drawn = recoloured(art.laid("painting", GRADED, 10, 10), PALETTES["manga-bw"])
    assert [c for _, c in stops_of(drawn)] == [palette.TONE_GREYS[palette.T2]]*2 + [palette.TONE_GREYS[palette.T1]]*2
    assert "url(#t" not in "".join(c for _, c in stops_of(drawn))
    light, dark = (palette.luma(palette.TONE_GREYS[t]) for t in (palette.T1, palette.T2))
    assert .2 < dark < light < 1


@pytest.mark.parametrize("style", sorted(PALETTES))
def test_a_palette_applied_twice_to_a_gradient_is_applied_once(style):
    once = recoloured(art.laid("painting", GRADED, 10, 10), PALETTES[style])
    assert recoloured(once, PALETTES[style]) == once


def test_a_swap_reaches_a_gradients_stops():
    drawn = palette.swapped(art.laid("painting", GRADED, 10, 10), {"#555555": "#102030"})
    assert stops_of(drawn) == [("0", "#102030"), ("1", "#AAAAAA")]


def graded_file(tmp_path, monkeypatch, grade: object, version: int = 2) -> None:
    """A trace in a folder of its own with one graded layer, its `grade` as given."""
    monkeypatch.setattr(art, "ART", tmp_path)
    layers = [{"name": "paper", "fill": "#FFFFFF", "d": "M0 0h10v10h-10z"}, {"name": "light", "fill": "#AAAAAA", "d": "M0 0h10v6h-10z"},
              {"name": "sky", "d": "M0 0h10v6h-10z", "grade": grade}, {"name": "dark", "fill": "#555555", "d": ""}]
    text = json.dumps({"version": version, "width": 10, "height": 10, "layers": layers})
    (tmp_path / "great-wave.rough.trace.json.gz").write_bytes(gzip.compress(text.encode()))


def test_a_version_2_trace_is_read_with_its_graded_layer(tmp_path, monkeypatch):
    graded_file(tmp_path, monkeypatch, {"from": [0, 1], "to": [0, 5], "stops": [[0, "dark"], [0.5, "light"], [1, "paper"]]})
    read = art._read.__wrapped__("great-wave", "rough")
    assert read.version == 2 == art.READS and [v.name for v in read.layers] == ["paper", "light", "sky", "dark"]
    sky = read.layers[2]
    assert sky.fill == "" and sky.grade == art.Grade((0, 1), (0, 5), ((0, "dark"), (.5, "light"), (1, "paper")))
    assert all(v.grade is None for v in read.layers if v.name != "sky")


@pytest.mark.parametrize("grade, msg", [
    (None, "must be a mapping"), ([1, 2], "must be a mapping"), ("sky", "must be a mapping"),
    ({"to": [0, 5], "stops": [[0, "dark"], [1, "light"]]}, "from must be two numbers"),
    ({"from": [0, True], "to": [0, 5], "stops": [[0, "dark"], [1, "light"]]}, "from must be two numbers"),
    ({"from": [0, 1], "to": [0, "5"], "stops": [[0, "dark"], [1, "light"]]}, "to must be two numbers"),
    ({"from": [0, 1], "to": [0, 1e999], "stops": [[0, "dark"], [1, "light"]]}, "to must be two numbers"),
    ({"from": [0, 1], "to": [0, 5, 9], "stops": [[0, "dark"], [1, "light"]]}, "to must be two numbers"),
    ({"from": [0, 10**400], "to": [0, 5], "stops": [[0, "dark"], [1, "light"]]}, "from must be two numbers"),
    ({"from": [0, 1], "to": [0, 5], "stops": [[0, "dark"], [10**400, "light"]]}, "a stop must be an offset"),
    ({"from": [0, 5], "to": [0, 5.0], "stops": [[0, "dark"], [1, "light"]]}, "from and to must be two different points"),
    ({"from": [0, 1], "to": [0, 5]}, "stops must be two or more"),
    ({"from": [0, 1], "to": [0, 5], "stops": [[0, "dark"]]}, "stops must be two or more"),
    ({"from": [0, 1], "to": [0, 5], "stops": [[0, "dark"], [1.5, "light"]]}, "a stop must be an offset from 0 to 1"),
    ({"from": [0, 1], "to": [0, 5], "stops": [[.6, "dark"], [.4, "light"]]}, "no less than the one before"),
    ({"from": [0, 1], "to": [0, 5], "stops": [[0, "dark"], [None, "light"]]}, "a stop must be an offset"),
    ({"from": [0, 1], "to": [0, 5], "stops": [[0, "dark"], [True, "light"]]}, "a stop must be an offset"),
    ({"from": [0, 1], "to": [0, 5], "stops": [[0, "dark"], "light"]}, "a stop must be an offset"),
    ({"from": [0, 1], "to": [0, 5], "stops": [[0, "dark"], [1, "sea"]]}, "names a layer that has a colour"),
    ({"from": [0, 1], "to": [0, 5], "stops": [[0, "dark"], [1, "sky"]]}, "names a layer that has a colour"),
    ({"from": [0, 1], "to": [0, 5], "stops": [[0, "dark"], [1, None]]}, "names a layer that has a colour"),
])
def test_a_grade_a_trace_cant_draw_is_refused_by_file_and_layer(tmp_path, monkeypatch, grade, msg):
    graded_file(tmp_path, monkeypatch, grade)
    with pytest.raises(ValueError, match=rf"great-wave\.rough\.trace\.json\.gz: layer sky's grade.*{msg}"):
        art._read.__wrapped__("great-wave", "rough")


def test_a_graded_layer_in_a_file_that_says_version_1_is_refused(tmp_path, monkeypatch):
    graded_file(tmp_path, monkeypatch, {"from": [0, 1], "to": [0, 5], "stops": [[0, "dark"], [1, "light"]]}, version=1)
    with pytest.raises(ValueError, match=r"great-wave\.rough\.trace\.json\.gz has a graded layer and says it is a version 1"):
        art._read.__wrapped__("great-wave", "rough")


def test_a_gradient_whose_stops_are_written_another_way_is_left_as_it_is():
    other = ('<linearGradient id="g"><stop offset="0" style="stop-color: #555555"></stop>'
             '<stop offset="1" stop-color="#AAAAAA"></stop></linearGradient>')
    assert palette.regraded(other, PALETTES["noir"]) == other


def test_a_stops_opacity_is_read_and_kept():
    faded = ('<linearGradient id="g"><stop offset="0" stop-color="#555555" stop-opacity=".5"></stop>'
             '<stop offset="1" stop-color="#AAAAAA"></stop></linearGradient>')
    assert palette.regraded(faded, PALETTES["noir"]) == (
        '<linearGradient id="g"><stop offset="0" stop-color="#45454A" stop-opacity=".5"></stop>'
        '<stop offset="0.5" stop-color="#45454A" stop-opacity=".5"></stop><stop offset="0.5" stop-color="#8A8A8E"></stop>'
        '<stop offset="1" stop-color="#8A8A8E"></stop></linearGradient>')


def test_a_strip_with_a_graded_painting_keeps_the_output_plain(monkeypatch):
    monkeypatch.setattr(art, "traced", lambda name, detail="medium": GRADED)
    monkeypatch.setattr("comicspec.painting.traced", lambda name, detail="medium": GRADED)
    drawn = painting(work="great-wave")
    assert drawn.count("<linearGradient") == 1 and "http" not in drawn and "<image" not in drawn


# ---------------- the level a spec's size on the page needs ----------------

def test_the_level_shown_is_the_coarsest_whose_detail_the_size_on_the_page_keeps():
    assert [art.shown(w) for w in (1, 99.9, 100, 249.9, 250, 499.9, 500, 1e9)] == [
        "rough", "rough", "low", "low", "medium", "medium", "high", "high"]


def _hung(item, zoom=1, group=None):
    """A one-panel page hanging `item`, under a camera at `zoom`; with `group`, inside a group placed at that scale."""
    over = [item] if group is None else [{"type": "group", "name": "g", "x": 0, "y": 0, "s": group}]
    page = {"tiers": [{"h": 400, "panels": [{"w": 1}]}]}
    if group is not None:
        page["groups"] = {"g": {"items": [item]}}
    return to_svg({"page": page, "panels": [{"camera": [310, 230, zoom], "over": over}]})


@pytest.mark.parametrize("w, zoom, group, level", [
    (80, 1, None, "rough"),       # 80 px on the page
    (120, 1, None, "low"),        # a painting's own width, 120
    (300, 1, None, "medium"),
    (300, 2, None, "high"),       # the camera's zoom counts
    (300, 1, .5, "low"),          # and so does a group's scale: 150 px
    (300, 2, .5, "medium"),
])
def test_a_painting_with_no_detail_takes_the_level_its_width_on_the_page_needs(w, zoom, group, level):
    item = {"type": "painting", "work": "mona-lisa", "w": w, "frame": None}   # the picture is all of `w`
    given = _hung({**item, "detail": level}, zoom, group)
    assert _hung(item, zoom, group) == given == _hung({**item, "detail": None}, zoom, group)
    others = {_hung({**item, "detail": v}, zoom, group) for v in art.DETAILS if v != level}
    assert given not in others


def test_a_painting_that_gives_no_w_is_sized_at_its_default_width():
    item = {"type": "painting", "work": "mona-lisa", "frame": None}
    assert _hung(item) == _hung({**item, "w": 120, "detail": art.shown(120)})


@pytest.mark.parametrize("item, level", [
    ({"w": 112}, "rough"),                          # a frame 7% a side leaves 96 of 112
    ({"w": 112, "frame": None}, "low"),             # with none the picture is 112
    ({"w": 300, "frame": None, "mount": .3}, "rough"),   # a card 30% a side leaves 120 of 300: 60 at zoom .5
    ({"w": 520, "work": ["takiyasha-left", "takiyasha-centre", "takiyasha-right"]}, "low"),   # each sheet ~145
])
def test_a_painting_is_sized_by_its_widest_sheet_inside_the_frame_and_mount(item, level):
    item = {"type": "painting", "work": "mona-lisa", **item}
    zoom = .5 if item.get("mount") else 1
    assert _hung(item, zoom) == _hung({**item, "detail": level}, zoom)


def test_the_widest_sheet_is_the_picture_less_its_frame_mount_and_gaps():
    triptych = ["takiyasha-left", "takiyasha-centre", "takiyasha-right"]
    assert widest(120, frame=None) == 120 and widest(120) == pytest.approx(120*.86)
    assert widest(120, frame=None, mount=.25) == pytest.approx(60)
    assert widest(520, triptych) == pytest.approx(520*.86*(1 - 2*GAP)/3)   # three sheets the same shape


@pytest.mark.parametrize("name", art.traces())
def test_a_trace_has_the_same_shape_at_every_level(name):   # `widest` reads it at `rough`, whatever level is drawn
    shapes = {d: (t := art.traced(name, d)).width/t.height for d in art.DETAILS}
    assert shapes == {d: pytest.approx(shapes["rough"], rel=.01) for d in art.DETAILS}   # but for rounding to a pixel


@pytest.mark.parametrize("detail", [["low", "medium"], []])
def test_a_great_wave_given_a_list_of_details_keeps_it(detail):
    bg = {"type": "greatwave", "source": "trace", "detail": detail}
    hung = lambda b: to_svg({"page": {"tiers": [{"h": 400, "panels": [{"w": 1}]}]},
                             "panels": [{"camera": [310, 230, 1], "background": b}]})
    if detail:
        assert hung(bg) != hung({**bg, "detail": None})
    else:
        with pytest.raises(ValueError, match="detail as a list"):
            hung(bg)


def test_a_detail_given_is_kept_whatever_the_size():
    item = {"type": "painting", "work": "mona-lisa", "w": 40, "detail": "high"}
    assert _hung(item) != _hung({**item, "detail": "rough"})


def test_a_traced_great_wave_with_no_detail_takes_the_level_the_prints_width_needs():
    bg = {"type": "greatwave", "source": "trace"}
    hung = lambda b, zoom: to_svg({"page": {"tiers": [{"h": 400, "panels": [{"w": 1}]}]},
                                   "panels": [{"camera": [310, 230, zoom], "background": b}]})
    for zoom in (.1, .25, .5, 1):   # the print is 800 wide: 80, 200, 400 and 800 px
        assert hung(bg, zoom) == hung({**bg, "detail": art.shown(800*zoom)}, zoom)
    assert [art.shown(800*z) for z in (.1, .25, .5, 1)] == ["rough", "low", "medium", "high"]


@pytest.mark.parametrize("w", ["wide", True, None, float("nan"), float("inf"), -5])
def test_a_painting_whose_width_isnt_a_size_is_refused_by_its_own_check(w):
    with pytest.raises(ValueError, match="painting"):
        _hung({"type": "painting", "work": "mona-lisa", "w": w})
