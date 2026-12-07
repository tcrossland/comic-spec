"""The font table in `lettering.FONTS`: one place for each font's family and its Google Fonts fragment."""
import pathlib
import re

import pytest

from comicspec import spec as S
from comicspec.lettering import FONTS, family, fonts_url

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "comicspec"


def test_every_page_loads_the_fonts_marked_always():
    url = fonts_url()
    assert url == S.FONTS_CSS
    for name, font in FONTS.items():
        assert (f"family={font.css}" in url) == font.always, name
    assert url.endswith("&display=swap")


def test_a_used_font_is_added_in_table_order():
    url = fonts_url({"encode", "comic"})
    assert url == S.FONTS_CSS.replace("&display=swap", S.COMIC_CSS + S.WATCH_CSS + "&display=swap")


def test_an_italic_font_takes_its_wider_fragment_once():
    url = fonts_url({"atkinson"}, italic={"atkinson"})
    assert url == S.FONTS_CSS.replace("&display=swap", S.CHAT_ITALIC_CSS + "&display=swap")
    assert fonts_url(italic={"atkinson"}) == url
    assert fonts_url({"comic"}, italic={"comic"}) == fonts_url({"comic"})   # no italic fragment of its own


def test_a_fragment_names_its_family():
    for name, font in FONTS.items():
        assert font.css.split(":")[0] == font.family.replace(" ", "+"), name
        assert not font.italic or font.italic.split(":")[0] == font.css.split(":")[0], name


def test_family_quotes_a_name_of_several_words():
    assert family("fraunces", "serif") == "Fraunces, serif"
    assert family("encode", "bangers", "cursive") == "'Encode Sans Expanded', Bangers, cursive"
    assert family("fraunces", "Georgia", "serif") == "Fraunces, Georgia, serif"


def test_each_font_has_its_files_for_png_renders():
    names = " ".join(p.name for p in (ROOT / "fonts").rglob("*.ttf"))
    for name, font in FONTS.items():
        assert font.family.replace(" ", "") in names.replace("-", "").replace("_", ""), name


@pytest.mark.parametrize("path", sorted(p for p in SRC.glob("*.py") if p.name != "lettering.py"), ids=lambda p: p.name)
def test_no_other_module_spells_a_family_in_markup(path):
    """A family string outside the table is how the fonts drifted apart: drawers take theirs from `family`."""
    code = "\n".join(line.split("#")[0] for line in path.read_text().splitlines())
    code = re.sub(r'""".*?"""', "", code, flags=re.S)
    for font in FONTS.values():
        assert f'"{font.family}' not in code and f"'{font.family}'" not in code and f"{font.family}," not in code, font.family
