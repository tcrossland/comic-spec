"""The trial of a moving strip, `scripts/motion_test.py`: its poses run smoothly and end on the printed panel."""
import importlib.util
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from comicspec.figure import DEF
from comicspec.spec import _pose, load, to_svg

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "motion_test.py"
source = importlib.util.spec_from_file_location("motion_test", SCRIPT)
M = importlib.util.module_from_spec(source)
source.loader.exec_module(M)
SPEC = load(M.SPEC)
TIMES = [i/M.FPS for i in range(M.SECONDS*M.FPS)]


def _posed(t):
    return [{**DEF, **_pose(SPEC["cast"], fig)} for fig in M.panel_at(SPEC, t)["figures"]]


def test_the_last_frame_is_the_printed_panel():
    printed = SPEC["panels"][M.PANEL - 1]
    assert M.frame(SPEC, TIMES[-1]) == to_svg(M.alone(SPEC, printed))


def test_nothing_jumps_from_one_frame_to_the_next():
    """Each angle moves by less than a quick gesture does in 1/24 s, the settling on the printed pose included."""
    frames = [_posed(t) for t in TIMES]
    for a, b in zip(frames, frames[1:]):
        for was, now in zip(a, b):
            for k in ("yaw", "hyaw", "pitch", "lean"):
                assert abs(now[k] - was[k]) < 15, k
            for k in ("armA", "armB"):
                assert max(abs(x - y) for x, y in zip(was[k], now[k])) < 35, k


def test_the_balloon_comes_with_the_words():
    before, after = (M.frame(SPEC, M.SHE_SPEAKS + d) for d in (-.01, .01))
    assert "TOM!" not in before and "TOM!" in after


@pytest.mark.parametrize("t", [0, 1.7, 2.65, 3.3, 4.6])
def test_a_frame_is_well_formed(t):
    ET.fromstring(M.frame(SPEC, t))
