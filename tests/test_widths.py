"""The table of advance widths (`src/comicspec/widths.py`), the script that writes it from `fonts/`
(`scripts/font_widths.py`), and `lettering.measure`, which reads it."""
import importlib.util
import pathlib
import shutil
import struct
import subprocess

import pytest

from comicspec import lettering, widths

ROOT = pathlib.Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("font_widths", ROOT / "scripts" / "font_widths.py")
font_widths = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(font_widths)


def test_the_committed_table_is_what_the_script_writes_from_the_fonts():
    assert font_widths.OUT.read_text() == font_widths.table(), "run scripts/font_widths.py"
    assert font_widths.main(["--check"]) == 0


def test_check_fails_on_a_stale_table(tmp_path, monkeypatch, capsys):
    stale = tmp_path / "widths.py"
    stale.write_text(font_widths.table().replace("0.309", "0.31", 1))
    monkeypatch.setattr(font_widths, "OUT", stale)
    monkeypatch.setattr(font_widths, "ROOT", tmp_path)
    assert font_widths.main(["--check"]) == 1 and "stale" in capsys.readouterr().err


def test_every_face_has_the_letters_a_balloon_is_set_in():
    assert set(widths.ADVANCES) == set(widths.AVERAGE) == set(font_widths.FACES)
    for face, table in widths.ADVANCES.items():
        missing = [c for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,;:!?¡¿'\"-…ÁÉÍÓÚÜÑ#@$%&*" if c not in table]
        assert not missing, (face, missing)
        assert all(0 < w < 2 for w in table.values()), face
        assert table["I"] < widths.AVERAGE[face] < table["W"]


def test_a_face_named_for_a_lettering_font_is_in_the_table():
    for plain, emphasised in lettering.FACES.values():
        assert plain in widths.ADVANCES and emphasised in widths.ADVANCES
    assert set(lettering.FACES) == set(lettering.ITALIC_FACES) == set(lettering.LETTERING)
    assert all(face in widths.ADVANCES for face in lettering.ITALIC_FACES.values())


@pytest.mark.skipif(shutil.which("hb-shape") is None, reason="needs HarfBuzz's hb-shape")
@pytest.mark.parametrize("face", sorted(font_widths.FACES))
def test_the_readers_advances_are_harfbuzzs_unkerned(face):
    """The hand reader of `cmap` and `hmtx` against a shaper, on dialogue with accents and punctuation."""
    text = "¿QUÉ? WAIT, I'M *NOT* ILL… ÑU #42: «AVE» — Ø & Ž!"
    path = ROOT / "fonts" / font_widths.FACES[face]
    out = subprocess.run(["hb-shape", "--no-glyph-names", "--no-clusters", "--features=-kern,-liga,-calt",
                          str(path), text], capture_output=True, text=True, check=True).stdout
    (upem,) = struct.unpack_from(">H", font_widths.tables(path.read_bytes())["head"], 18)
    shaped = [int(g.split("+")[1].split("@")[0].split(",")[0]) for g in out.strip("[]\n").split("|")]
    table = font_widths.advances(path)
    assert len(shaped) == len(text)
    assert [round(a/upem, 4) for a in shaped] == [table[c] for c in text]


def test_the_reader_refuses_a_file_that_is_not_a_truetype_font(tmp_path):
    bad = tmp_path / "x.ttf"
    bad.write_bytes(b"OTTO" + bytes(64))
    with pytest.raises(ValueError, match="not a TrueType"):
        font_widths.advances(bad)
    bad.write_bytes(b"\x00\x01\x00\x00\x00\x01" + bytes(6) + b"head" + struct.pack(">III", 0, 10_000, 54))
    with pytest.raises(ValueError, match="x.ttf: .*past the end"):
        font_widths.advances(bad)
    bad.write_bytes(b"\x00\x01\x00\x00\x00\x00" + bytes(6))   # no tables at all
    with pytest.raises(ValueError, match="x.ttf: no 'head' table"):
        font_widths.advances(bad)
    bad.write_bytes(b"\x00\x01\x00\x00\x00\x09")   # a directory cut short
    with pytest.raises(ValueError, match="x.ttf: "):
        font_widths.advances(bad)


def test_the_soft_hyphen_which_a_renderer_gives_no_width_is_not_in_the_table():
    assert all("\xad" not in table for table in widths.ADVANCES.values())


# ---------------- lettering.measure ----------------

def test_measure_is_the_sum_of_the_advances_at_the_size():
    k = widths.ADVANCES["kalam"]
    assert lettering.measure("WII", "kalam", 10) == pytest.approx((k["W"] + 2*k["I"])*10)
    assert lettering.measure("", "kalam", 13) == 0
    assert lettering.measure("IIII", "kalam", 13) < lettering.measure("WWWW", "kalam", 13)/2


def test_measure_counts_kalams_emphasis_at_its_scale_and_no_asterisk():
    plain = lettering.measure("NO", "kalam", 13)
    assert lettering.measure("*NO*", "kalam", 13) == pytest.approx(plain*lettering.EMPHASIS_LARGER)
    assert lettering.measure("A *NO* B", "kalam", 13) == pytest.approx(
        lettering.measure("A  B", "kalam", 13) + plain*lettering.EMPHASIS_LARGER)


def test_measure_counts_comics_emphasis_in_its_bold_italic_and_an_italic_balloon_whole():
    bold, slanted = widths.ADVANCES["comic"], widths.ADVANCES["comic-italic"]
    c = next(c for c in bold if c in slanted and bold[c] != slanted[c])
    assert lettering.measure(f"*{c}{c}*", "comic", 10) == pytest.approx(2*slanted[c]*10)
    assert lettering.measure(f"{c}{c}", "comic", 10) == pytest.approx(2*bold[c]*10)
    assert lettering.measure(f"{c}{c}", "comic", 10, italic=True) == pytest.approx(2*slanted[c]*10)
    assert lettering.measure("NO", "kalam", 10, italic=True) == lettering.measure("NO", "kalam", 10)


def test_a_grawlixs_asterisk_is_measured_as_a_glyph():
    k = widths.ADVANCES["kalam"]
    assert lettering.measure("#@*%!", "kalam", 10) == pytest.approx(sum(k[c] for c in "#@*%!")*10)


def test_a_glyph_missing_from_the_table_is_measured_at_the_faces_average():
    assert "好" not in widths.ADVANCES["kalam"]
    assert lettering.measure("好好", "kalam", 10) == pytest.approx(2*widths.AVERAGE["kalam"]*10)


def test_measure_refuses_a_font_that_letters_no_balloon():
    with pytest.raises(ValueError, match="unknown lettering font 'fraunces'"):
        lettering.measure("NO", "fraunces", 13)


# ---------------- a balloon's outline follows its measured width, capped at its count ----------------

SPECS = ROOT / "specs"


def _half_width(text, **kw):
    b = lettering.balloon(text, 0, 0, 400, **kw)
    return max(x for x, _ in b["outline"])


def test_a_line_of_narrow_letters_draws_a_narrower_balloon_than_one_of_wide_letters():
    assert _half_width("ILLICIT LILI") < _half_width("MAMMOTH WOWS") - 10   # twelve characters each


def test_no_balloon_is_wider_than_its_count_of_characters_gives():
    for text in ("MAMMOTH WOWS", "*MAMMOTH WOWS*", "WWWW MMMM"):
        chars = len(text.replace("*", ""))
        assert _half_width(text) == pytest.approx(chars*13*lettering.CW/2*1.2 + 12)


def test_an_outline_clears_its_widest_line_by_the_same_margin_whatever_its_narrow_letters():
    """Up to the cap: the oval's half-width is the same multiple of the line's measured half-width, plus 12."""
    k = 1.2*lettering.CW/lettering.MEAN["kalam"]
    for text in ("ILLICIT LILI", "IT IS I, ELI.", "...", "TILT IT A LITTLE, JILL"):
        assert _half_width(text) == pytest.approx(lettering.measure(text, "kalam", 13)/2*k + 12), text


def test_the_widest_measured_line_sets_the_outline_not_the_one_with_most_characters():
    lines, width = lettering._lines("IIII LILI II\nMAMMOTH", 400, 13, "kalam", False)
    assert lines == ["IIII LILI II", "MAMMOTH"]   # twelve characters, then seven
    assert width == pytest.approx(lettering.measure("MAMMOTH", "kalam", 13)*lettering.CW/lettering.MEAN["kalam"])


@pytest.mark.parametrize("kind", ["normal", "small", "burst", "dashed", "thought"])
@pytest.mark.parametrize("font", ["kalam", "comic"])
def test_every_kind_of_balloon_narrows_for_narrow_letters_and_breaks_its_lines_by_count(kind, font):
    narrow = lettering.balloon("ILLICIT LILI ILLICIT LILI", 0, 0, 110, kind=kind, font=font)
    wide = lettering.balloon("MAMMOTH WOWS MAMMOTH WOWS", 0, 0, 110, kind=kind, font=font)
    assert narrow["text"].count("<text") == wide["text"].count("<text") == 2
    assert max(x for x, _ in narrow["outline"]) < max(x for x, _ in wide["outline"]) - 5


def test_an_italic_comic_balloon_is_measured_in_the_bold_italic():
    text = "ILLICIT LILI…"   # the ellipsis is wider in the bold italic
    upright = lettering.measure(text, "comic", 13)
    slanted = lettering.measure(text, "comic", 13, italic=True)
    assert upright != slanted
    k = 1.2*lettering.LETTERING["comic"][1]/lettering.MEAN["comic"]
    assert _half_width(text, font="comic", italic=True) == pytest.approx(slanted/2*k + 12)


def test_a_chat_balloon_still_goes_by_its_count():
    a = lettering.balloon("illicit lili", 0, 0, 400, kind="chat")
    b = lettering.balloon("mammoth wows", 0, 0, 400, kind="chat")
    assert a["outline"] == b["outline"]


def test_each_fonts_mean_is_its_average_over_the_committed_dialogue():
    """MEAN scales a measured width to the count's units: the mean over the balloons' lines as they break."""
    from comicspec import spec as S
    total, chars = {}, {}
    real = S.balloon

    def recorded(text, cx, cy, maxw=150, target=None, kind="normal", **kw):
        if kind != "chat":
            font = kw.get("font", "kalam")
            size = kw.get("size", 13)*(.8 if kind == "small" else 1)
            for line in lettering._lines(str(text), maxw, size, font, kw.get("italic", False))[0]:   # as it breaks
                plain = line.replace("*", "")
                total[font] = total.get(font, 0) + lettering.measure(plain, font, 1)
                chars[font] = chars.get(font, 0) + len(plain)
        return real(text, cx, cy, maxw, target, kind=kind, **kw)

    S.balloon = recorded
    try:
        for path in sorted(SPECS.glob("*.yaml")):
            S._lint(S.load(str(path)))
    finally:
        S.balloon = real
    assert set(total) == set(lettering.MEAN)
    for font, mean in lettering.MEAN.items():
        assert total[font]/chars[font] == pytest.approx(mean, abs=0.003), font
