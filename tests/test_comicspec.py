import math
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import yaml

from comicspec import figure, mouth, balloon, layout, load, to_svg
from comicspec.lettering import wrap

SPECS = sorted(Path(__file__).parent.parent.joinpath("specs").glob("*.yaml"))


@pytest.mark.parametrize("path", SPECS, ids=lambda p: p.stem)
def test_specs_render_to_well_formed_svg(path):
    svg = to_svg(load(path))
    ET.fromstring(svg)  # raises on malformed XML
    assert "NaN" not in svg and "inf" not in svg.replace("infinite", "")


@pytest.mark.parametrize("yaw", [0, 45, 90, 135, 180, -45, -90])
def test_figure_renders_at_every_yaw(yaw):
    ET.fromstring(f"<svg>{figure(yaw=yaw, style='long', glasses=True, fringe=True)}</svg>")


@pytest.mark.parametrize("cutout", ["edge", "back"])
def test_cutouts_render(cutout):
    ET.fromstring(f"<svg>{figure(cutout=cutout)}</svg>")


def test_face_features_hidden_from_behind():
    front, back = figure(yaw=0, eyes="open"), figure(yaw=180, eyes="open")
    assert "#2A1E18" in front          # pupil colour present facing the reader
    assert "#2A1E18" not in back       # and absent from behind


def test_layout_fills_page_width_with_gutters():
    panels, h = layout([{"h": 300, "panels": [{"w": .5}, {"w": .5}]}], width=1000, gx=20, gy=10)
    (a, b) = panels
    assert a["bbox"][0] == 0 and b["bbox"][0] + b["bbox"][2] == 1000
    assert math.isclose(b["bbox"][0] - (a["bbox"][0] + a["bbox"][2]), 20)
    assert h == 300


def test_slant_and_slope_make_irregular_panels():
    panels, _ = layout([{"h": 200, "dy": 40, "panels": [{"w": .5, "slant": 15}, {"w": .5}]}], width=800)
    pts = panels[0]["poly"]
    assert pts[1][0] != pts[2][0]      # right edge is slanted
    assert pts[2][1] != pts[3][1]      # bottom edge slopes


def test_tail_stops_partway_to_the_mouth():
    b = balloon("hola", 100, 50, 120, target=(100, 250))
    tail = b["shapes"][1]
    tip_y = float(tail.split("Q")[1].split()[3])
    assert 100 < tip_y < 200           # ends between the balloon and the mouth, not on it


def test_wrap_respects_width():
    for line in wrap("Muy bonita...pero nada encajaba de un cuadro a otro", 14):
        assert len(line) <= 14 or " " not in line


def test_mouth_follows_head_yaw():
    left = mouth(dict(x=0, y=0, yaw=-60))
    right = mouth(dict(x=0, y=0, yaw=60))
    assert left[0] < 0 < right[0]


@pytest.mark.parametrize("yaw", [60, -60])
@pytest.mark.parametrize("hand", ["A", "B"])
def test_cigarette_renders_with_ember_in_either_hand(yaw, hand):
    svg = figure(yaw=yaw, hold=["cigarette", hand])
    ET.fromstring(f"<svg>{svg}</svg>")
    assert "#E0503A" in svg            # ember colour


def test_cigarette_points_the_way_the_figure_faces():
    def stick_dx(yaw):
        root = ET.fromstring(f"<svg>{figure(yaw=yaw, hold=['cigarette', 'A'])}</svg>")
        d = next(e.get("d") for e in root.iter("path") if e.get("stroke") == "#F4F1EC")
        x0, x1 = (float(t.split()[0]) for t in d[1:].split(" L"))
        return x1 - x0
    assert stick_dx(60) > 0            # facing right: the lit end points right
    assert stick_dx(-60) < 0           # facing left: it points left


def _spec_with_cast(folder, cast):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "strip.yaml"
    path.write_text(yaml.safe_dump({"cast": cast}), encoding="utf-8")
    return path


def test_cast_from_reads_the_character_file_and_entry_keys_override_it(tmp_path):
    (tmp_path / "cast").mkdir()
    (tmp_path / "cast" / "ana.yaml").write_text("style: long\nhair: '#111'\nx: 100\n", encoding="utf-8")
    spec = load(_spec_with_cast(tmp_path / "specs", {"ana": {"from": "ana", "x": 300}}))
    assert spec["cast"]["ana"] == {"style": "long", "hair": "#111", "x": 300}


def test_nearest_cast_folder_wins(tmp_path):
    (tmp_path / "cast").mkdir()
    (tmp_path / "cast" / "ana.yaml").write_text("hair: public\n", encoding="utf-8")
    (tmp_path / "private" / "cast").mkdir(parents=True)
    (tmp_path / "private" / "cast" / "ana.yaml").write_text("hair: private\n", encoding="utf-8")
    nested = load(_spec_with_cast(tmp_path / "private" / "specs", {"ana": {"from": "ana"}}))
    outer = load(_spec_with_cast(tmp_path / "specs", {"ana": {"from": "ana"}}))
    assert nested["cast"]["ana"]["hair"] == "private"
    assert outer["cast"]["ana"]["hair"] == "public"


def test_nested_spec_still_finds_outer_characters(tmp_path):
    (tmp_path / "cast").mkdir()
    (tmp_path / "cast" / "tom.yaml").write_text("style: short\n", encoding="utf-8")
    (tmp_path / "private" / "cast").mkdir(parents=True)
    spec = load(_spec_with_cast(tmp_path / "private" / "specs", {"tom": {"from": "tom"}}))
    assert spec["cast"]["tom"] == {"style": "short"}


def test_missing_character_file_names_the_entry(tmp_path):
    with pytest.raises(ValueError, match="'ana'.*nobody.yaml"):
        load(_spec_with_cast(tmp_path / "specs", {"ana": {"from": "nobody"}}))


def test_inline_cast_entries_are_left_alone(tmp_path):
    spec = load(_spec_with_cast(tmp_path / "specs", {"ana": {"style": "pony"}}))
    assert spec["cast"]["ana"] == {"style": "pony"}
