"""`width: auto`: balloon lines set for the fewest lines, no word alone, shared evenly; and the key's checks."""
import math

import pytest

from comicspec import lettering as L, spec as S, to_svg

PIP = "THE GUARDIAN SAYS HELLO.\nWE'LL TELL YOU EVERYTHING TOMORROW.\nBUT ONLY IF YOU SLEEP."


def _spec(balloon, mobile=None):
    spec = {"page": {"tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "panels": [{"camera": [300, 236, 1.2], "balloons": [{"at": [.5, .3], **balloon}]}]}
    if mobile is not None:
        spec["mobile"] = {"tiers": [{"h": 300, "panels": [{"w": 1}]}], "panels": {1: {"balloons": [mobile]}}}
    return spec


def _lines(text, pw=296, **k):
    return L.balloon(text, 150, 100, "auto", panel_w=pw, **k)["lines"]


def test_pips_balloon_sets_in_four_lines_with_no_word_alone():
    lines = _lines(PIP)
    assert len(lines) == 4 and L.lone(PIP, lines) == []


def test_a_forced_break_is_kept_and_each_part_is_balanced_alone():
    lines = _lines("AB CD\nEF GH IJ KL MN OP QR ST", pw=200)
    assert lines[0] == "AB CD" and len(lines) >= 2 and L.lone("AB CD\nEF GH IJ KL MN OP QR ST", lines) == []


def test_a_part_of_one_word_is_not_a_word_alone():
    text = "HOLA.\nESTO ES UNA FRASE LARGA PARA PROBAR."
    assert "HOLA." in _lines(text, pw=200) and L.lone(text, _lines(text, pw=200)) == []


def test_lines_are_never_wider_by_count_than_the_ceiling():
    cw = L.LETTERING["kalam"][1]
    for pw in (200, 296, 360, 600):
        lo, hi = L.auto_range(pw)
        assert lo <= hi <= L.AUTO_CEILING or hi == lo
        for line in _lines("WHY DOES A BIKE HAVE SO MANY CORNERS? I SAID, SO MANY CORNERS.", pw):
            words = line.split()
            assert len(words) == 1 or L.count(line) <= int(hi/(14*cw)) + 1


def test_the_range_never_passes_the_ceiling_however_wide_the_panel():
    for pw in (1100, 1216, 10**6):
        assert L.auto_range(pw) == (L.AUTO_CEILING, L.AUTO_CEILING)
    assert L.auto_range(10) == (L.AUTO_FLOOR, L.AUTO_FLOOR)


def test_emphasis_across_a_line_end_closes_and_reopens():
    lines = _lines("THIS IS *A RUN OF EMPHASIS THAT GOES ON AND ON* AND THEN STOPS", pw=200)
    assert len(lines) > 1
    for line in lines:
        assert line.count("*") % 2 == 0, lines


def test_the_same_spec_renders_the_same_bytes_twice():
    spec = _spec({"text": PIP, "width": "auto", "tail_to": [300, 300], "italic": True})
    assert to_svg(spec) == to_svg(spec)


def test_a_balloon_with_no_width_or_a_number_wraps_as_before():
    assert L.balloon(PIP, 150, 100)["lines"] == L.wrap(PIP.upper(), int(150/(13*.64)))
    assert L.balloon(PIP, 150, 100, 160)["lines"] == L.wrap(PIP.upper(), int(160/(13*.64)))


def test_a_thought_balloon_takes_auto():
    assert L.lone(PIP, L.balloon(PIP, 150, 100, "auto", kind="thought", panel_w=296)["lines"]) == []


@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf, True, False, None, "nope", "AUTO", " auto", 0, -3, [1], {}])
def test_a_width_that_is_neither_a_number_nor_auto_names_the_balloon(bad):
    with pytest.raises(ValueError, match=r'panel 1, balloon 1 "HOLA\.?.*": width'):
        to_svg(_spec({"text": "HOLA.", "width": bad}))


def test_a_chat_balloon_refuses_auto_by_name():
    with pytest.raises(ValueError, match=r'balloon 1 "HOLA\.?.*": a chat balloon can\'t take width: auto'):
        to_svg(_spec({"text": "HOLA.", "kind": "chat", "width": "auto"}))


def test_a_mobile_balloon_override_takes_auto_but_a_bad_one_is_named():
    spec = _spec({"text": PIP, "width": 120}, mobile={"width": "auto"})
    assert S._mobile(spec)["panels"][0]["balloons"][0]["width"] == "auto"
    with pytest.raises(ValueError, match="mobile: panel 1, balloon 1.*width must be a number above 0 or auto"):
        S.lint(_spec({"text": "HOLA."}, mobile={"width": "nope"}))


def _widows(spec):
    return [m for m in S.lint(spec) if "line of its own" in m]


def test_the_lint_warns_of_a_last_line_of_one_word_at_a_number_but_not_at_auto_or_none():
    text = "ALPHA BETA GAMMA DELTA EPSILON"
    found = _widows(_spec({"text": text, "width": 90}))
    assert len(found) == 1 and "EPSILON is a line of its own at the end of a balloon of 4 lines; try width: auto" in found[0]
    assert _widows(_spec({"text": text, "width": "auto"})) == []
    assert _widows(_spec({"text": text})) == []
