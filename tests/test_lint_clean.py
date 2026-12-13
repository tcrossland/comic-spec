"""Every strip is lint-clean in each of its layouts, but for the three whose balloons run over a border on purpose,
which keep the warnings they were drawn with: a new tangent in a spec fails here instead of scrolling past in a
render's warnings."""
import pathlib

import pytest

from comicspec import spec as S

SPECS = pathlib.Path(__file__).resolve().parent.parent / "specs"
# balloons that break their panel's border as the gag or the lesson, and how many warnings that makes
INTENDED = {"comic": 5, "detras": 7, "raccord": 4}
# a balloon at a number of px whose last line is one word (`width: auto` has none): the count each strip had when
# the rule came in, in both layouts. A new one fails here; a strip that sets its balloon with `auto` or another width lowers it
WIDOWS = {"a-dormir": 2, "ambiente": 3, "autorretrato": 1, "bajo-la-ola": 5, "bici": 2, "bucle": 3, "cadena": 2,
          "comic": 3, "de-cerca": 4, "detras": 7, "diez": 4, "do-central": 8, "el-estilo-de": 2, "fantasma": 2,
          "frase-semilla": 4, "git-blame": 2, "gotera": 1, "la-captura": 4, "menos-poligonos": 2, "p-ph": 5,
          "portfolio": 4, "procedencia": 4, "prompts": 3, "putting-it-up": 2, "raccord": 3, "recortes": 4,
          "retirada": 2, "reunion": 5, "se-ve-todo": 2, "siete": 6, "siluetas": 6, "squeeze": 6,
          "stick-or-swallow": 1}
WIDOW = "is a line of its own at the end"


@pytest.mark.parametrize("path", sorted(SPECS.glob("*.yaml")), ids=lambda p: p.stem)
def test_a_strip_has_no_lettering_warnings(path):
    found = S.lint(S.load(str(path)))
    widows = [m for m in found if WIDOW in m]
    assert len(widows) == WIDOWS.get(path.stem, 0), widows
    rest = [m for m in found if WIDOW not in m]
    assert len(rest) == INTENDED.get(path.stem, 0), rest
