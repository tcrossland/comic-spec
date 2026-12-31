"""`coat: suit`: its cloth, shirt, tie and stripes, the join of a sleeve and its shoulder, and what it refuses."""
import math
import re
import xml.etree.ElementTree as ET

import pytest

from comicspec import to_svg
from comicspec import suit
from comicspec.figure import COAT_COLOURS, DEF, INK, checked, figure, suited
from comicspec.geometry import cs, inside
from comicspec.sheet import sheet_spec
from comicspec.spec import resolve_cast

YAWS = [0, 45, -45, 90, -90, 150, 180]
CLOTH, SHIRT, TIE, STRIPE = "#345678", "#FEDCBA", "#A01020", "#99AABB"
WORN = dict(coat="suit", coat_colour=CLOTH, top=SHIRT, tie=TIE, coat_stripe=STRIPE)
NAVY = COAT_COLOURS["suit"]


def _spec(cast, **panel):
    return {"page": {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "cast": {"ana": {"x": 300, "y": 330, **cast}},
            "panels": [{"camera": [300, 300, 1], "figures": [{"who": "ana", **panel}]}]}


def _suited(**kw):
    return suited(checked({**DEF, **WORN, **kw}), INK)


def _lines(art, colour):
    """The points of each straight line stroked in `colour`."""
    return [[tuple(float(v) for v in q.split()) for q in part.split(" L")]
            for d in re.findall(rf'<path d="([^"]+)" fill="none" stroke="{colour}"', art) for part in d.lstrip("M").split(" M")
            if "Q" not in part and "V" not in part]


@pytest.mark.parametrize("yaw", YAWS)
@pytest.mark.parametrize("kw", [{}, {"build": 1}, {"shadow": "solid"}, {"line": "hatched"}, {"line": "wobbly"}, {"degrade": .6},
                                {"skirt": True}, {"pocket": "both"}, {"armA": (-150, 20), "armB": (150, -20)}, {"hairstyle": "long"},
                                {"legA": {"forward": 90, "knee": 90}, "legB": {"forward": 90, "knee": 90}}])
def test_a_suit_draws_at_every_turn_with_no_id_twice(yaw, kw):
    art = figure(yaw=yaw, **WORN, **kw)
    ET.fromstring(f"<svg>{art}</svg>")
    assert CLOTH in art and STRIPE in art
    ids = re.findall(r'<(?:clipPath|mask) id="([^"]+)"', art)
    assert len(ids) == len(set(ids))


def test_the_front_shows_the_shirt_and_tie_and_the_back_only_the_shirts_collar():
    front, back = figure(yaw=20, **WORN), figure(yaw=180, **WORN)
    assert TIE in front and TIE not in back
    assert f'fill="{SHIRT}"' in back
    assert TIE not in figure(yaw=20, **{**WORN, "tie": None}) and SHIRT in figure(yaw=20, **{**WORN, "tie": None})


def test_the_trousers_are_the_suits_cloth_unless_bottom_is_given():
    assert DEF["bottom"] not in figure(coat="suit") and NAVY in figure(coat="suit")
    assert figure(coat="suit", bottom=None) == figure(coat="suit") == figure(coat="suit", bottom=NAVY)
    art = figure(**WORN, bottom="#8A7A5A")
    assert 'stroke="#8A7A5A"' in art
    assert len(_lines(art, STRIPE)) < len(_lines(figure(**WORN), STRIPE))   # none on legs of another cloth


def test_a_null_bottom_wears_the_whole_suit_from_a_spec_a_cast_file_and_a_sheet(tmp_path):
    worn, own = to_svg(_spec(WORN)), {**WORN, "bottom": "#8A7A5A"}
    assert to_svg(_spec(own)) != worn
    assert to_svg(_spec({**WORN, "bottom": None})) == worn
    assert to_svg(_spec(own, bottom=None)) == worn   # a panel over its cast entry
    (tmp_path / "ana.yaml").write_text('bottom: "#8A7A5A"\n')
    filed = _spec({"from": "ana", **WORN, "bottom": None})
    filed["cast"] = resolve_cast(filed["cast"], [tmp_path])
    assert to_svg(filed) == worn
    assert to_svg(sheet_spec("kim", {**WORN, "bottom": None})) == to_svg(sheet_spec("kim", WORN))
    assert to_svg(_spec({"bottom": None})) == to_svg(_spec({}))   # and the default trousers without a suit


def test_the_suits_cloth_is_the_same_colour_in_either_case():
    assert len(_lines(figure(**{**WORN, "coat_colour": "#AABBCC"}, bottom="#aabbcc"), STRIPE)) == len(_lines(figure(**WORN), STRIPE))


@pytest.mark.parametrize("yaw", YAWS)
def test_a_skirt_has_no_stripes_standing_or_sitting(yaw):
    striped = lambda **kw: len(_lines(figure(yaw=yaw, **WORN, **kw), STRIPE))
    plain = lambda **kw: striped(**kw, bottom="#8A7A5A")   # the jacket's and sleeves' alone
    sat = {"legA": {"forward": 90, "knee": 90}, "legB": {"forward": 90, "knee": 90}}
    out = {"legA": {"forward": 60, "knee": 60, "out": 50}, "legB": {"forward": 60, "knee": 60, "out": 50}}
    for legs in ({}, sat, out):
        assert striped(skirt=True, **legs) == plain(skirt=True, **legs)


@pytest.mark.parametrize("bend", [-120, -60, 0, 60, 120])
def test_a_sleeves_stripes_run_along_each_part_of_a_bent_arm(bend):
    a, elbow = (0, 0), (0, 30)
    hand = (30*math.sin(math.radians(bend)), 30 + 30*math.cos(math.radians(bend)))
    lines = _lines(suit.limb_stripes([a, elbow, hand], 12, STRIPE), STRIPE)
    assert len(lines) == 6
    for i, ((x0, y0), (x1, y1)) in enumerate(lines):
        want = 0 if i < 3 else bend
        got = math.degrees(math.atan2(x1 - x0, y1 - y0))
        assert abs((got - want + 180) % 360 - 180) < (1 if abs(bend) <= 60 else 13)   # a sharp bend draws its ends in
    for upper, fore in zip(lines[:3], lines[3:]):
        assert upper[1] == fore[0]   # the stripe turns at the elbow, unbroken
        assert math.dist(upper[1], elbow) <= 6   # and inside the sleeve


def test_a_solid_shadow_covers_the_stripes_on_its_side():
    pts = [(0, 0), (0, 30)]
    lit = _lines(suit.limb_stripes(pts, 12, STRIPE, (1, 0)), STRIPE)
    assert 0 < len(lit) < 3 and all(x <= 0 for line in lit for x, _ in line)
    other = _lines(suit.limb_stripes(pts, 12, STRIPE, (-1, 0)), STRIPE)
    assert all(x >= 0 for line in other for x, _ in line)


@pytest.mark.parametrize("yaw", YAWS)
@pytest.mark.parametrize("build", [0, .5, 1])
def test_a_sleeve_is_joined_to_its_shoulder(yaw, build):
    s = _suited(yaw=yaw, build=build)
    for root in s.roots:
        patch = suit.join(s, root)
        assert inside(root, patch)
        inner = 1 if root[0] < s.chest else -1   # the side of the sleeve that lies on the body
        assert inside((root[0] + inner*(s.r + suit.LINE), root[1]), patch) or abs(cs(yaw)) < .5   # its outline there is covered
        assert all(y <= suit.SEAM + s.r + 1 for _, y in patch)   # and stays, down the arm


def test_only_a_suits_sleeve_is_joined():
    assert figure(coat="long").count(f'fill="{COAT_COLOURS["long"]}" stroke="none"') == figure(coat="long", armA=(0, 0)).count(
        f'fill="{COAT_COLOURS["long"]}" stroke="none"')
    s = _suited()
    patch = suit.joined(s, s.roots[0], None, False)
    assert patch in figure(**WORN) and patch not in figure(coat="long", coat_colour=CLOTH)


def test_a_cuff_ends_each_sleeve_but_one_in_a_pocket():
    cuffs = lambda **kw: figure(yaw=180, **WORN, **kw).count(f'fill="{SHIRT}"')
    assert cuffs() == cuffs(pocket="A") + 1 == cuffs(pocket="both") + 2


def test_a_raised_arm_passes_in_front_of_the_collar():
    s = _suited(yaw=45)
    assert suit.collar_over(s, s.roots[0], 10) and not suit.collar_over(s, s.roots[0], 150)


def test_sitting_ends_the_jacket_at_the_seat():
    hem = f" {suit.HEM}.0 L"
    assert hem in figure(**WORN)
    assert hem not in figure(**WORN, legA={"forward": 90, "knee": 90}, legB={"forward": 90, "knee": 90})


def test_a_cardboard_back_wears_no_suit():
    art = figure(**WORN, cutout="back")
    assert not any(c in art for c in (CLOTH, TIE, STRIPE))


@pytest.mark.parametrize("key", ["coat_stripe", "tie"])
@pytest.mark.parametrize("bad", [float("nan"), float("inf"), True, 3, "red", "url(#t1)", ["#112233"]])
def test_a_stripe_or_a_tie_that_is_no_colour_is_refused(key, bad):
    for draw in (lambda: figure(coat="suit", **{key: bad}), lambda: to_svg(_spec({"coat": "suit", key: bad})),
                 lambda: to_svg(sheet_spec("kim", {"coat": "suit", key: bad}))):
        with pytest.raises(ValueError, match=f"{key} must be a hex colour, or null for none"):
            draw()


@pytest.mark.parametrize("key", ["coat_stripe", "tie"])
def test_null_is_no_stripe_and_no_tie(key):
    assert figure(coat="suit", **{key: None}) == figure(coat="suit")
    assert to_svg(_spec({"coat": "suit", key: None})) == to_svg(_spec({"coat": "suit"}))
    to_svg(sheet_spec("kim", {"coat": "suit", key: None}))


@pytest.mark.parametrize("key", ["coat_stripe", "tie"])
@pytest.mark.parametrize("coat", [None, "long", "mac"])
def test_only_a_suit_has_stripes_or_a_tie(key, coat):
    with pytest.raises(ValueError, match=f"{key}: only a suit has one"):
        figure(coat=coat, **{key: "#112233"})


def test_a_suit_over_a_vest_is_refused():
    with pytest.raises(ValueError, match="a suit would cover the hivis vest"):
        figure(coat="suit", hivis=True)


@pytest.mark.parametrize("coat", [None, "long", "mac"])
def test_a_panels_other_coat_takes_the_suits_stripes_and_tie_off(coat):
    worn = {k: v for k, v in WORN.items() if k != "coat_colour"}
    assert to_svg(_spec(worn, coat=coat)) == to_svg(_spec({"coat": coat, "top": SHIRT}))
    with pytest.raises(ValueError, match="tie: only a suit has one"):   # a tie given beside it is still refused
        to_svg(_spec(worn, coat=coat, tie=TIE))


@pytest.mark.parametrize("coat", [None, "long"])
def test_a_cast_entrys_other_coat_takes_its_files_stripes_and_tie_off(tmp_path, coat):
    (tmp_path / "ana.yaml").write_text(f'coat: suit\ntie: "{TIE}"\ncoat_stripe: "{STRIPE}"\n')
    cast = resolve_cast({"ana": {"from": "ana", "coat": coat}, "eva": {"from": "ana", "top": SHIRT}}, [tmp_path])
    assert not {"tie", "coat_stripe"} & set(cast["ana"]) and cast["eva"]["tie"] == TIE
