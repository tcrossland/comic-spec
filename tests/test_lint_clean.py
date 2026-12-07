"""Every strip is lint-clean in each of its layouts, but for the three whose balloons run over a border on purpose,
which keep the warnings they were drawn with: a new tangent in a spec fails here instead of scrolling past in a
render's warnings."""
import pathlib

import pytest

from comicspec import spec as S

SPECS = pathlib.Path(__file__).resolve().parent.parent / "specs"
# balloons that break their panel's border as the gag or the lesson, and how many warnings that makes
INTENDED = {"comic": 5, "detras": 7, "raccord": 4}


@pytest.mark.parametrize("path", sorted(SPECS.glob("*.yaml")), ids=lambda p: p.stem)
def test_a_strip_has_no_lettering_warnings(path):
    found = S.lint(S.load(str(path)))
    assert len(found) == INTENDED.get(path.stem, 0), found
