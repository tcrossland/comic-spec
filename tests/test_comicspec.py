import math
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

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
