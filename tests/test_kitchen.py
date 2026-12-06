"""The office kitchen's props: `fridge`, `note` and `lunchbox`."""
import re
import xml.etree.ElementTree as ET

import pytest

from comicspec import to_svg
from comicspec.kitchen import FRIDGE, LID, LINER, PAPER, RED_INK, KALAM_CW, fridge, lunchbox, note
from comicspec.palette import NOIR_LIGHTS, strong_red
from comicspec.scenes import PROPS
from comicspec.spec import _props

BAD = [float("nan"), float("inf"), True, None, "1"]


def _parsed(svg):
    return ET.fromstring(f"<svg>{svg}</svg>")


def _texts(svg):
    return [e for e in _parsed(svg).iter("text")]


def _placing(svg):
    """The numbers in the transform of the group that places a prop."""
    return [float(v) for v in re.findall(r"-?[\d.]+", re.match(r'<g transform="([^"]+)">', svg)[1])]


def _inner(svg):
    """A prop's markup without the group that places it."""
    return re.sub(r"^<g [^>]*>|</g>$", "", svg)


def test_the_kitchen_props_are_registered():
    assert PROPS["fridge"] is fridge and PROPS["note"] is note and PROPS["lunchbox"] is lunchbox


@pytest.mark.parametrize("item", [
    {"type": "fridge"}, {"type": "fridge", "open": True, "s": .5, "color": "#C8D0D8"},
    {"type": "note"}, {"type": "note", "text": "GULA\nAVARICIA", "rot": -8, "w": 50},
    {"type": "lunchbox"}, {"type": "lunchbox", "open": True, "label": "TOM"},
    *[{"type": "lunchbox", "open": True, "part": p} for p in ("back", "front")],
])
@pytest.mark.parametrize("style", ["colour", "noir", "manga-bw"])
def test_each_kitchen_prop_draws_and_parses_in_every_style(item, style):
    _parsed(_props([item], style))


def test_a_strip_with_the_kitchen_props_renders():
    spec = {"page": {"width": 600, "style": "noir", "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "panels": [{"camera": [310, 260, 1], "background": {"type": "office"},
                        "under": [{"type": "fridge", "x": 250, "open": True},
                                  {"type": "lunchbox", "x": 420, "y": 330, "open": True, "part": "back"}],
                        "figures": [{"kind": "cephalopod", "x": 420, "y": 300, "s": .3}],
                        "over": [{"type": "note", "x": 250, "y": 190, "text": "GULA"},
                                 {"type": "lunchbox", "x": 420, "y": 330, "open": True, "part": "front"}]}]}
    ET.fromstring(to_svg(spec))


# ---------------- fridge ----------------
def test_a_fridge_opens_on_lit_shelves_and_spills_light_on_the_floor():
    shut, opened = fridge(), fridge(open=True)
    assert LINER not in shut and LINER in opened
    assert opened.count("<rect") > shut.count("<rect")   # glass shelves and the crisper


def test_the_freezer_stays_shut_when_the_fridge_opens():
    def freezer(svg):
        return [ET.tostring(e) for e in _parsed(svg).iter("rect") if float(e.get("y")) == -298]
    assert len(freezer(fridge())) == 1 and freezer(fridge(open=True)) == freezer(fridge())


def test_noir_keeps_an_open_fridge_lit():
    assert LINER in NOIR_LIGHTS
    assert LINER in _props([{"type": "fridge", "open": True}], "noir")


def test_a_fridge_stands_on_its_y_at_its_scale_and_takes_its_colour():
    assert _placing(fridge(x=100, y=400, s=2)) == [100, 400, 2]
    assert FRIDGE in fridge() and "#C8D0D8" in fridge(color="#C8D0D8") and FRIDGE not in fridge(color="#C8D0D8")


def test_a_null_open_draws_a_shut_fridge():
    assert _props([{"type": "fridge", "open": None}]) == _props([{"type": "fridge"}])


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"{key} must be a number from") for key in ("x", "y", "s") for bad in BAD],
    ({"s": 0}, "s must be a number from"),
    *[({"open": bad}, f"open must be true or false, not {bad!r}") for bad in (float("nan"), float("inf"), None, "yes", 1)],
    *[({"color": bad}, "color must be a hex colour") for bad in (float("nan"), True, None, "white")],
])
def test_a_fridge_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^fridge: {re.escape(msg)}"):
        fridge(**kw)


# ---------------- note ----------------
def test_a_note_is_handwritten_in_kalam_in_red_on_yellow():
    svg = note(text="GULA")
    (t,) = _texts(svg)
    assert t.text == "GULA" and t.get("font-family").startswith("Kalam") and t.get("fill") == RED_INK
    assert PAPER in svg


def test_a_notes_red_ink_is_the_red_noir_keeps():
    assert strong_red(RED_INK)


def test_a_note_breaks_its_text_at_each_newline_and_fits_it_inside():
    texts = _texts(note(w=40, text="Y CON\nESTO, SIETE"))
    assert [t.text for t in texts] == ["Y CON", "ESTO, SIETE"]
    size = float(texts[0].get("font-size"))
    assert size*KALAM_CW*len("ESTO, SIETE") <= 40*.84 + 1e-9


def test_a_note_turns_about_its_centre():
    assert _placing(note(x=100, y=200, rot=-12)) == [100, 200, -12]


def test_a_note_takes_its_own_ink_and_paper():
    svg = note(text="IRA", ink="#112233", color="#FF99CC")
    assert _texts(svg)[0].get("fill") == "#112233" and "#FF99CC" in svg and PAPER not in svg


@pytest.mark.parametrize("text", [None, ""])
def test_a_note_with_no_text_is_blank(text):
    assert _texts(note(text=text)) == []


@pytest.mark.parametrize("text, shown", [(float("nan"), "nan"), (float("inf"), "inf"), (True, "True"), (7, "7"),
                                         ("<GULA>", "<GULA>")])
def test_a_note_letters_any_other_text_as_text(text, shown):
    assert [t.text for t in _texts(note(text=text))] == [shown]


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"{key} must be a number from") for key in ("x", "y", "w", "rot") for bad in BAD],
    ({"w": 0}, "w must be a number from"), ({"rot": 400}, "rot must be a number from"),
    *[({key: bad}, f"{key} must be a hex colour") for key in ("ink", "color")
      for bad in (float("nan"), float("inf"), True, None, "red")],
])
def test_a_note_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^note: {re.escape(msg)}"):
        note(**kw)


# ---------------- lunchbox ----------------
def test_a_shut_lunchbox_has_its_lid_clipped_down_and_its_label_on_top():
    svg = lunchbox(label="TOM")
    assert LID in svg and [t.text for t in _texts(svg)] == ["TOM"]
    assert "scale(1 0.6)" in svg   # the label lies flat on the lid


def test_an_open_lunchbox_leans_its_lid_behind_the_tub_with_the_label_upright():
    svg = lunchbox(open=True, label="TOM")
    assert [t.text for t in _texts(svg)] == ["TOM"] and "rotate(-6 0 -62)" in svg and "scale(1 0.6)" not in svg


@pytest.mark.parametrize("opened", [False, True])
def test_a_lunchboxs_parts_split_it_in_two(opened):
    whole, back, front = (lunchbox(open=opened, label="TOM", part=p) for p in ("whole", "back", "front"))
    assert _inner(whole) == _inner(back) + _inner(front)


def test_a_figure_sits_between_an_open_lunchboxs_back_and_front():
    back, front = lunchbox(open=True, part="back"), lunchbox(open=True, part="front")
    assert LID in back and LID not in front   # the lid leans behind the figure
    assert "<path" in front                   # the tub's front hides it


def test_a_shut_lunchbox_has_nothing_behind_a_figure():
    assert _inner(lunchbox(part="back")) == ""


def test_a_lunchbox_is_drawn_w_wide_on_its_y():
    assert _placing(lunchbox(x=100, y=300, w=50)) == [100, 300, .5]
    assert "#CC3344" in lunchbox(color="#CC3344") and LID not in lunchbox(color="#CC3344")


@pytest.mark.parametrize("label", [None, ""])
@pytest.mark.parametrize("opened", [False, True])
def test_a_lunchbox_with_no_label_letters_nothing(label, opened):
    assert _texts(lunchbox(open=opened, label=label)) == []


@pytest.mark.parametrize("label, shown", [(float("nan"), "nan"), (float("inf"), "inf"), (True, "True"), (12, "12")])
def test_a_lunchbox_letters_any_other_label_as_text(label, shown):
    assert [t.text for t in _texts(lunchbox(label=label))] == [shown]


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"{key} must be a number from") for key in ("x", "y", "w") for bad in BAD],
    ({"w": 0}, "w must be a number from"),
    *[({"open": bad}, f"open must be true or false, not {bad!r}") for bad in (float("nan"), float("inf"), None, "yes", 1)],
    *[({"color": bad}, "color must be a hex colour") for bad in (float("nan"), float("inf"), True, None, "blue")],
    *[({"part": bad}, f"part must be one of whole, back, front, not {bad!r}")
      for bad in (float("nan"), float("inf"), True, None, "lid")],
])
def test_a_lunchbox_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^lunchbox: {re.escape(msg)}"):
        lunchbox(**kw)


@pytest.mark.parametrize("item, msg", [
    ({"type": "fridge", "x": None}, "fridge: x must be a number from"),
    ({"type": "note", "rot": float("nan")}, "note: rot must be a number from"),
    ({"type": "lunchbox", "part": "lid"}, "lunchbox: part must be one of"),
    ({"type": "lunchbox", "lid": "#000000"}, "lunchbox has no lid"),
])
def test_a_spec_gets_the_kitchen_props_errors(item, msg):
    with pytest.raises(ValueError, match=re.escape(msg)):
        _props([item])
