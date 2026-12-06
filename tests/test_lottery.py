"""The lottery's props, `lottery_ticket`, `kiosk` and `television`, and the ticket a figure holds."""
import re
import xml.etree.ElementTree as ET

import pytest

from comicspec import to_svg
from comicspec.cephalopod import cephalopod
from comicspec.figure import figure
from comicspec.held import HELD, TICKET, TICKET_BAND
from comicspec.lottery import AWNING, BALL, CURTAIN, DARK, KIOSK, kiosk, lottery_ticket, television
from comicspec.scenes import PROPS
from comicspec.spec import _props

BAD = [float("nan"), float("inf"), True, None, "1"]


def _parsed(svg):
    return ET.fromstring(f"<svg>{svg}</svg>")


def _texts(svg):
    return [e.text for e in _parsed(svg).iter("text")]


def _placing(svg):
    """The numbers in the transform of the group that places a prop."""
    return [float(v) for v in re.findall(r"-?[\d.]+", re.match(r'<g transform="([^"]+)">', svg)[1])]


def test_the_lottery_props_are_registered_beside_the_markets_queue_ticket():
    assert PROPS["lottery_ticket"] is lottery_ticket and PROPS["kiosk"] is kiosk and PROPS["television"] is television
    assert PROPS["ticket"] is not lottery_ticket


@pytest.mark.parametrize("item", [
    {"type": "lottery_ticket"}, {"type": "lottery_ticket", "number": "01230", "rot": -8, "w": 200, "color": "#2B4C7E"},
    {"type": "kiosk"}, {"type": "kiosk", "sign": None, "w": 90, "color": "#7A2E2E", "awning": "#3E8ED0"},
    {"type": "television"}, {"type": "television", "number": "7"}, {"type": "television", "screen": "off", "w": 60},
])
@pytest.mark.parametrize("style", ["colour", "noir", "manga-bw"])
def test_each_lottery_prop_draws_and_parses_in_every_style(item, style):
    _parsed(_props([item], style))


def test_a_strip_with_the_lottery_props_renders_as_plain_svg():
    hold = [["lottery_ticket", n] for n in range(1, 11)]
    spec = {"page": {"width": 600, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "panels": [{"camera": [310, 260, 1], "background": "street",
                        "under": [{"type": "kiosk", "x": 200}, {"type": "television", "x": 480, "number": "01230"}],
                        "figures": [{"kind": "cephalopod", "species": "squid", "x": 380, "y": 330, "hold": hold,
                                     "gaze": "reader"}],
                        "over": [{"type": "lottery_ticket", "x": 100, "y": 100, "number": "00009"}]}]}
    svg = to_svg(spec)
    ET.fromstring(svg)
    assert "<image" not in svg and "foreignObject" not in svg and "<script" not in svg


# ---------------- the ticket ----------------
def test_a_ticket_prints_its_number_and_keeps_its_leading_zeros():
    assert _texts(lottery_ticket(number="01230")) == ["01230"] and _texts(lottery_ticket()) == []
    assert _texts(lottery_ticket(number="7")) == ["7"]


def test_a_tickets_number_fits_its_box_at_any_length():
    for number in ("7", "42", "01230", "99999"):
        size = float(next(_parsed(lottery_ticket(number=number)).iter("text")).get("font-size"))
        assert size <= 20 and size*.62*len(number) <= 55


def test_a_ticket_is_centred_turned_and_scaled_and_takes_its_stubs_colour():
    assert _placing(lottery_ticket(x=100, y=200, w=50, rot=-8)) == [100, 200, -8, .5]
    assert TICKET in lottery_ticket() and TICKET_BAND in lottery_ticket()
    assert "#2B4C7E" in lottery_ticket(color="#2B4C7E") and TICKET_BAND not in lottery_ticket(color="#2B4C7E")


@pytest.mark.parametrize("bad, msg", [
    (1230, "number must be digits in quotes"), (664, "YAML reads a bare number"), (True, "number must be digits in quotes"),
    (float("nan"), "number must be digits in quotes"), (float("inf"), "number must be digits in quotes"),
    ("12a", "number must be one to 5 digits"), ("", "number must be one to 5 digits"),
    ("123456", "number must be one to 5 digits"), ("١٢٣", "number must be one to 5 digits"), ("3:45", "number must be one to 5 digits"),
])
@pytest.mark.parametrize("prop, name", [(lottery_ticket, "lottery_ticket"), (television, "television")])
def test_a_number_is_a_quoted_string_of_up_to_five_digits(prop, name, bad, msg):
    with pytest.raises(ValueError, match=rf"^{name}: .*{re.escape(msg)}"):
        prop(number=bad)


def test_a_null_number_is_no_number_and_never_the_word_none():
    assert lottery_ticket(number=None) == lottery_ticket() and "None" not in lottery_ticket(number=None)
    assert television(number=None) == television() and "None" not in kiosk(sign=None)


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"{key} must be a number from") for key in ("x", "y", "w", "rot") for bad in BAD],
    ({"w": 0}, "w must be a number from"),
    *[({"color": bad}, "color must be a hex colour") for bad in (float("nan"), True, None, "red")],
])
def test_a_ticket_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^lottery_ticket: {re.escape(msg)}"):
        lottery_ticket(**kw)


# ---------------- held ----------------
def test_a_person_holds_a_lottery_ticket_and_a_squid_one_in_each_of_ten_limbs():
    assert "lottery_ticket" in HELD
    assert TICKET_BAND in figure(hold=["lottery_ticket", "A"]) and TICKET_BAND not in figure()
    ten = cephalopod(species="squid", hold=[["lottery_ticket", n] for n in range(1, 11)])
    assert ten.count(TICKET_BAND) == 10
    with pytest.raises(ValueError, match="a cephalopod holds in an arm numbered 1 to 10"):
        cephalopod(species="squid", hold=[["lottery_ticket", 11]])


def test_a_held_ticket_follows_the_hand_and_turns_with_it():
    right, left = HELD["lottery_ticket"](100, 100, 1, "#111111", None), HELD["lottery_ticket"](100, 100, -1, "#111111", None)
    assert right != left and "#111111" in right and "<text" not in right
    assert figure(hold=["lottery_ticket", "A", 40]) != figure(hold=["lottery_ticket", "A"])


# ---------------- kiosk ----------------
def test_a_kiosk_letters_its_sign_with_the_strips_own_text_and_shows_tickets_in_its_window():
    assert _texts(kiosk()) == ["LOTERÍA"] and _texts(kiosk(sign="EL DÉCIMO & <CÍA>")) == ["EL DÉCIMO & <CÍA>"]
    assert _texts(kiosk(sign=None)) == [] and _texts(kiosk(sign=22)) == ["22"]
    assert kiosk().count(TICKET_BAND) == 12


def test_a_long_sign_shrinks_to_its_board():
    def size(s):
        return float(next(_parsed(kiosk(sign=s)).iter("text")).get("font-size"))
    assert size("LOTERÍA") == 27
    for n in (12, 20, 24):   # caps at .6 of the size, each spaced 1 px on, inside the 164 px board
        assert size("W"*n)*.6*n + n <= 150 and size("W"*n) >= 8
    with pytest.raises(ValueError, match=r"^kiosk: sign takes up to 24 characters, not 25"):
        kiosk(sign="L"*25)


def test_a_kiosk_stands_on_its_y_at_its_width_and_takes_its_colours():
    assert _placing(kiosk(x=100, y=400, w=90)) == [100, 400, .5]
    assert KIOSK in kiosk() and AWNING in kiosk()
    recoloured = kiosk(color="#7A2E2E", awning="#3E8ED0")
    assert "#7A2E2E" in recoloured and "#3E8ED0" in recoloured and KIOSK not in recoloured and AWNING not in recoloured


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"{key} must be a number from") for key in ("x", "y", "w") for bad in BAD],
    ({"w": 0}, "w must be a number from"),
    *[({key: bad}, f"{key} must be a hex colour") for key in ("color", "awning") for bad in (float("nan"), True, None, "red")],
])
def test_a_kiosk_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^kiosk: {re.escape(msg)}"):
        kiosk(**kw)


# ---------------- television ----------------
def test_a_television_shows_a_draw_with_its_number_as_balls_or_dark_glass():
    draw, drawn, off = television(), television(number="01230"), television(screen="off")
    assert CURTAIN in draw and DARK not in draw and _texts(draw) == []
    assert _texts(drawn) == list("01230") and drawn.count(f'fill="{BALL}"') == draw.count(f'fill="{BALL}"') + 5
    assert DARK in off and CURTAIN not in off and off == television(screen="off", number="01230")


def test_an_unquoted_off_is_refused_with_the_reason():
    with pytest.raises(ValueError, match=r'^television: screen must be one of draw, off, not False \(quote "off"'):
        television(screen=False)


def test_a_television_stands_on_its_y_at_its_width():
    assert _placing(television(x=100, y=300, w=84)) == [100, 300, .5]


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"{key} must be a number from") for key in ("x", "y", "w") for bad in BAD],
    *[({"screen": bad}, "screen must be one of draw, off") for bad in (float("nan"), float("inf"), True, None, "on", 1)],
])
def test_a_television_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^television: {re.escape(msg)}"):
        television(**kw)
