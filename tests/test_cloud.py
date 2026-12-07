"""A thought cloud's scallops are the same on every platform: a scallop's end that lands on one of the oval's
samples, to within a rounding error, takes that sample whichever side of it the arithmetic falls."""
import math
import re

from comicspec import lettering as L


def ends(path):
    """The points a cloud's scallops meet at: its path's start, then each curve's end."""
    nums = [float(v) for v in re.findall(r"-?\d+\.\d+", path)]
    return [(nums[0], nums[1])] + [(nums[i + 2], nums[i + 3]) for i in range(2, len(nums), 4)][:-1]


def lopsided(rx, ry):
    """Whether a cloud with an even count of scallops differs from itself turned half way round."""
    pts = ends(L._cloud(0, 0, rx, ry, 14)[0])
    half = len(pts)//2
    return len(pts) % 2 == 0 and any(abs(x0 + x1) > .11 or abs(y0 + y1) > .11   # the path is written to one decimal
                                     for (x0, y0), (x1, y1) in zip(pts, pts[half:]))


SIZES = [(rx, ry) for rx in range(40, 140) for ry in range(20, 80)]


def test_a_cloud_is_the_same_turned_half_way_round():
    assert [s for s in SIZES if lopsided(*s)] == []


class Nudged:
    """The maths module with cos, sin and hypot an ulp off, as another platform's library may round them."""
    def __init__(self, towards):
        self.towards = towards

    def __getattr__(self, name):
        real = getattr(math, name)
        if name not in ("cos", "sin", "hypot"):
            return real
        return lambda *a: math.nextafter(real(*a), self.towards)


def paths(monkeypatch, towards):
    """Each size's cloud, off the reader's origin so no coordinate is a signed zero, under nudged maths."""
    monkeypatch.setattr(L, "math", Nudged(towards) if towards else math)
    return [L._cloud(300.3, 200.7, rx, ry, 14)[0] for rx, ry in SIZES[::7]]


def test_a_cloud_is_the_same_whichever_way_the_maths_rounds(monkeypatch):
    plain = paths(monkeypatch, None)
    assert paths(monkeypatch, math.inf) == plain
    assert paths(monkeypatch, -math.inf) == plain


def test_without_the_slack_the_rounding_moves_a_scallop(monkeypatch):
    monkeypatch.setattr(L, "TIE", 0.0)
    plain = paths(monkeypatch, None)
    assert paths(monkeypatch, math.inf) != plain or paths(monkeypatch, -math.inf) != plain
