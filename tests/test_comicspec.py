import copy
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import yaml

from comicspec import figure, mouth, balloon, layout, load, to_svg, to_html
from comicspec import lettering
from comicspec.geometry import markup
from comicspec.lettering import letter, tspans, wrap

SPECS = sorted(Path(__file__).parent.parent.joinpath("specs").glob("*.yaml"))
CAST = sorted(Path(__file__).parent.parent.joinpath("cast").glob("*.yaml"))


@pytest.mark.parametrize("path", SPECS, ids=lambda p: p.stem)
def test_specs_render_to_well_formed_svg(path):
    svg = to_svg(load(path))
    ET.fromstring(svg)  # raises on malformed XML
    drawn = re.sub(r'"data:[^"]*"', '""', svg)   # an embedded scan's base64 may spell anything
    assert "NaN" not in drawn and "inf" not in drawn.replace("infinite", "")


@pytest.mark.parametrize("yaw", [0, 45, 90, 135, 180, -45, -90])
def test_figure_renders_at_every_yaw(yaw):
    ET.fromstring(f"<svg>{figure(yaw=yaw, hairstyle='long', glasses=True, fringe=True)}</svg>")


@pytest.mark.parametrize("cutout", ["edge", "back"])
def test_cutouts_render(cutout):
    ET.fromstring(f"<svg>{figure(cutout=cutout)}</svg>")


def test_face_features_hidden_from_behind():
    front, back = figure(yaw=0, eyes="open"), figure(yaw=180, eyes="open")
    assert "#2A1E18" in front          # pupil colour present facing the reader
    assert "#2A1E18" not in back       # and absent from behind


def test_layout_fills_page_width_with_gutters():
    panels, h = layout([{"h": 300, "panels": [{"w": .5}, {"w": .5}]}], width=1000, gx=20, gy=10)
    (a, b) = panels
    assert a["bbox"][0] == 0 and b["bbox"][0] + b["bbox"][2] == 1000
    assert math.isclose(b["bbox"][0] - (a["bbox"][0] + a["bbox"][2]), 20)
    assert h == 300


def test_slant_and_slope_make_irregular_panels():
    panels, _ = layout([{"h": 200, "dy": 40, "panels": [{"w": .5, "slant": 15}, {"w": .5}]}], width=800)
    pts = panels[0]["poly"]
    assert pts[1][0] != pts[2][0]      # right edge is slanted
    assert pts[2][1] != pts[3][1]      # bottom edge slopes


def test_tail_stops_partway_to_the_mouth():
    b = balloon("hola", 100, 50, 120, target=(100, 250))
    tail = b["shapes"][1]
    tip_y = float(tail.split("Q")[1].split()[3])
    assert 100 < tip_y < 200           # ends between the balloon and the mouth, not on it


def test_wrap_respects_width():
    for line in wrap("Muy bonita...pero nada encajaba de un cuadro a otro", 14):
        assert len(line) <= 14 or " " not in line


def test_a_newline_forces_a_line_break_and_each_part_wraps_on_its_own():
    assert wrap("...Wow. ¡La hostia!", 30) == ["...Wow. ¡La hostia!"]
    assert wrap("...Wow.\n¡La hostia!", 30) == ["...Wow.", "¡La hostia!"]
    assert wrap("one two three\nfour", 8) == ["one two", "three", "four"]
    assert wrap("a \n  b", 30) == ["a", "b"]


def test_emphasis_stays_open_across_a_forced_break():
    assert wrap("*very\nmuch* so", 30) == ["*very*", "*much* so"]


def test_a_forced_break_makes_a_balloon_taller_and_narrower():
    one, two = balloon("...Wow. ¡La hostia!", 100, 100, 300), balloon("...Wow.\n¡La hostia!", 100, 100, 300)
    width = lambda b: max(x for x, _ in b["outline"]) - min(x for x, _ in b["outline"])   # noqa: E731
    height = lambda b: max(y for _, y in b["outline"]) - min(y for _, y in b["outline"])  # noqa: E731
    assert width(two) < width(one) and height(two) > height(one)
    assert one["text"].count("<text") == 1 and two["text"].count("<text") == 2


def test_mouth_follows_head_yaw():
    left = mouth(dict(x=0, y=0, yaw=-60))
    right = mouth(dict(x=0, y=0, yaw=60))
    assert left[0] < 0 < right[0]


@pytest.mark.parametrize("yaw", [60, -60])
@pytest.mark.parametrize("hand", ["A", "B"])
def test_cigarette_renders_with_ember_in_either_hand(yaw, hand):
    svg = figure(yaw=yaw, hold=["cigarette", hand])
    ET.fromstring(f"<svg>{svg}</svg>")
    assert "#E0503A" in svg            # ember colour


def test_cigarette_points_the_way_the_figure_faces():
    def stick_dx(yaw):
        root = ET.fromstring(f"<svg>{figure(yaw=yaw, hold=['cigarette', 'A'])}</svg>")
        d = next(e.get("d") for e in root.iter("path") if e.get("stroke") == "#F4F1EC")
        x0, x1 = (float(t.split()[0]) for t in d[1:].split(" L"))
        return x1 - x0
    assert stick_dx(60) > 0            # facing right: the lit end points right
    assert stick_dx(-60) < 0           # facing left: it points left


def _spec_with_cast(folder, cast):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "strip.yaml"
    path.write_text(yaml.safe_dump({"cast": cast}))
    return path


def test_cast_from_reads_a_file_in_a_folder_below_cast(tmp_path):
    (tmp_path / "cast" / "public").mkdir(parents=True)
    (tmp_path / "cast" / "public" / "billy.yaml").write_text("beard: short\n")
    spec = load(_spec_with_cast(tmp_path / "specs", {"billy": {"from": "public/billy", "x": 300}}))
    assert spec["cast"]["billy"] == {"beard": "short", "x": 300}


@pytest.mark.parametrize("bad", ["../secret", "public/../../secret", "/etc/passwd", "..", "", 3, True, ["ana"], "public\\billy"])
def test_cast_from_never_climbs_out_of_cast(tmp_path, bad):
    (tmp_path / "cast").mkdir()
    (tmp_path / "secret.yaml").write_text("hair: '#111'\n")
    with pytest.raises(ValueError, match=r"cast entry 'ana': from takes a file's name in cast/, or a path below it \(public/billy\), not "):
        load(_spec_with_cast(tmp_path / "specs", {"ana": {"from": bad}}))


@pytest.mark.parametrize("who", ["elizabeth", "billy", "nathan"])
def test_a_public_figure_is_drawn_from_its_cast_file_and_names_its_rule(who):
    path = ROOT / "cast" / "public" / f"{who}.yaml"
    text, look = path.read_text(), _read(path)
    assert "ADR 0004" in text.split("speaks:")[0] and "card" not in look and look["speaks"] == "en"
    ET.fromstring(f"<svg>{figure(**{k: v for k, v in look.items() if k != 'speaks'})}</svg>")


def test_the_three_public_figures_differ_in_hair_head_and_face():
    looks = [_read(ROOT / "cast" / "public" / f"{who}.yaml") for who in ("elizabeth", "billy", "nathan")]
    for key in ("hair", "iris"):
        assert len({look[key] for look in looks} | {None}) >= 3
    assert len({(look["hairstyle"], look["head"], look.get("beard")) for look in looks}) == 3


def test_no_public_figure_has_a_character_sheet_among_the_examples():
    names = {p.stem for p in (ROOT / "cast" / "public").glob("*.yaml")}
    assert names and not names & {p.stem.removesuffix(".mobile") for p in (ROOT / "examples" / "cast").iterdir()}
    assert not (ROOT / "examples" / "cast" / "public").exists()


def test_cast_from_reads_the_character_file_and_entry_keys_override_it(tmp_path):
    (tmp_path / "cast").mkdir()
    (tmp_path / "cast" / "ana.yaml").write_text("hairstyle: long\nhair: '#111'\nx: 100\n")
    spec = load(_spec_with_cast(tmp_path / "specs", {"ana": {"from": "ana", "x": 300}}))
    assert spec["cast"]["ana"] == {"hairstyle": "long", "hair": "#111", "x": 300}


def test_nearest_cast_folder_wins(tmp_path):
    (tmp_path / "cast").mkdir()
    (tmp_path / "cast" / "ana.yaml").write_text("hair: public\n")
    (tmp_path / "private" / "cast").mkdir(parents=True)
    (tmp_path / "private" / "cast" / "ana.yaml").write_text("hair: private\n")
    nested = load(_spec_with_cast(tmp_path / "private" / "specs", {"ana": {"from": "ana"}}))
    outer = load(_spec_with_cast(tmp_path / "specs", {"ana": {"from": "ana"}}))
    assert nested["cast"]["ana"]["hair"] == "private"
    assert outer["cast"]["ana"]["hair"] == "public"


def test_nested_spec_still_finds_outer_characters(tmp_path):
    (tmp_path / "cast").mkdir()
    (tmp_path / "cast" / "tom.yaml").write_text("hairstyle: short\n")
    (tmp_path / "private" / "cast").mkdir(parents=True)
    spec = load(_spec_with_cast(tmp_path / "private" / "specs", {"tom": {"from": "tom"}}))
    assert spec["cast"]["tom"] == {"hairstyle": "short"}


def test_missing_character_file_names_the_entry(tmp_path):
    with pytest.raises(ValueError, match="'ana'.*nobody.yaml"):
        load(_spec_with_cast(tmp_path / "specs", {"ana": {"from": "nobody"}}))


def test_inline_cast_entries_are_left_alone(tmp_path):
    spec = load(_spec_with_cast(tmp_path / "specs", {"ana": {"hairstyle": "pony"}}))
    assert spec["cast"]["ana"] == {"hairstyle": "pony"}


def _shoe_bottoms(svg):
    root = ET.fromstring(f"<svg>{svg}</svg>")
    g = next(g for g in root.iter("g") if g.get("transform", "").startswith("translate"))  # translate(x y) scale(s)
    tx, ty, s = (float(v) for v in re.findall(r"[-\d.]+", g.get("transform")))
    shoes = [e for e in root.iter("ellipse") if e.get("rx") == "9"]
    return [ty + s * (float(e.get("cy")) + float(e.get("ry"))) for e in shoes]


@pytest.mark.parametrize("s", [1.0, 0.6, 0.25])
def test_ground_keeps_the_feet_on_the_line_at_any_scale(s):
    bottoms = _shoe_bottoms(figure(x=300, s=s, ground=425))
    assert all(abs(b - 427) <= 3 for b in bottoms)  # shoe soles on the ground, as at y=330, s=1


def test_ground_matches_the_usual_standing_height():
    assert _shoe_bottoms(figure(x=300, ground=425)) == pytest.approx(_shoe_bottoms(figure(x=300, y=330)), abs=.5)


def test_mouth_follows_ground():
    assert mouth(dict(x=300, s=.5, ground=425))[1] > mouth(dict(x=300, s=.5, y=330))[1]


def test_fit_shrinks_caption_text_into_its_box():
    from comicspec.lettering import caption_layout
    long = "word " * 120
    size, lines, h = caption_layout(long, 300, size=14, height=120, fit=True)
    assert size < 14 and 100 < h <= 120     # shrunk just enough to fill most of the box
    assert len(lines) * size * 1.3 + 12 == pytest.approx(h)


def test_short_caption_box_hugs_its_text_below_the_maximum():
    from comicspec.lettering import caption_layout
    size, lines, h = caption_layout("A woman on a beach.", 300, size=14, height=200, fit=True)
    assert size == 14 and h == pytest.approx(len(lines) * 14 * 1.3 + 12) and h < 200


def test_unfitted_caption_keeps_its_size():
    from comicspec.lettering import caption_layout
    size, _, h = caption_layout("A woman on a beach.", 300, size=14)
    assert size == 14 and h == 14 * 1.3 + 12


def test_caption_emphasis_is_bold_italic():
    from comicspec.lettering import caption
    svg = caption("not *that* happy", 0, 0, 200)
    assert '<tspan font-style="italic" font-weight="700">that</tspan>' in svg and "*" not in svg


@pytest.mark.parametrize("font, family", [("fraunces", "Fraunces"), ("kalam", "Kalam"), ("comic", "Comic Neue")])
def test_a_caption_is_lettered_in_the_font_it_names(font, family):
    from comicspec.lettering import caption
    g = next(e for e in ET.fromstring(f"<svg>{caption('LA NOCHE ANTES.', 0, 0, 200, font=font)}</svg>").iter("g"))
    assert family in g.get("font-family") and g.get("font-style") == "italic"
    assert (g.get("font-weight") == "700") == (font != "fraunces")   # the balloons' hand at the balloons' weight


def test_a_caption_in_the_balloons_hand_wraps_by_its_own_width():
    from comicspec.lettering import caption_layout
    text = "EL BARCO NO ESPERA A NADIE, Y EL AÑO TAMPOCO."
    assert len(caption_layout(text, 200, font="kalam")[1]) > len(caption_layout(text, 200)[1])   # Kalam is wider


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), True, None, "bangers"])
def test_a_caption_refuses_a_font_it_has_not(bad):
    with pytest.raises(ValueError, match=f"caption: font must be one of fraunces, kalam, comic, not {re.escape(repr(bad))}"):
        to_svg(_one_panel_spec(font=bad))


def test_a_page_loads_comic_neue_for_a_caption_lettered_in_it():
    from comicspec.spec import COMIC_CSS, fonts_css
    assert COMIC_CSS in fonts_css(_one_panel_spec(font="comic")) and COMIC_CSS not in fonts_css(_one_panel_spec())


def _one_panel_spec(**cap):
    return {"page": {"width": 1000, "tiers": [{"h": 200, "panels": [{"w": 1}]}]},
            "panels": [{"camera": [310, 230, 1], "background": "beach", "captions": [dict(text="x", **cap)]}]}


def test_caption_width_and_height_can_be_panel_fractions():
    spec = _one_panel_spec(width=.5, height=.5, fit=True)
    spec["panels"][0]["captions"][0]["text"] = "word " * 200
    root = ET.fromstring(to_svg(spec))
    box = next(r for r in root.iter("{http://www.w3.org/2000/svg}rect") if r.get("fill") == "#FBF6EC")
    assert float(box.get("width")) == pytest.approx(500, rel=.02)
    assert 85 < float(box.get("height")) <= 100


def test_mismatched_eyes_go_left_then_right_as_the_reader_sees_them():
    iris = "#ABCDEF"
    def iris_x(eyes):
        return [float(e.get("cx")) for e in ET.fromstring(f"<svg>{figure(eyes=eyes, iris=iris)}</svg>").iter("ellipse")
                if e.get("fill") == iris]
    assert [x < 0 for x in iris_x(["open", "closed"])] == [True]
    assert [x > 0 for x in iris_x(["closed", "open"])] == [True]


def test_each_eye_can_have_its_own_expression():
    iris = "#ABCDEF"
    assert figure(eyes="open", iris=iris).count(iris) == 2
    assert figure(eyes=["open", "closed"], iris=iris).count(iris) == 1


def _hands(svg):
    return [c for c in ET.fromstring(f"<svg>{svg}</svg>").iter("circle") if c.get("r") == "5.5"]


@pytest.mark.parametrize("pocket, hands", [(None, 2), ("A", 1), ("B", 1), ("both", 0)])
def test_a_hand_in_a_pocket_is_not_drawn(pocket, hands):
    assert len(_hands(figure(pocket=pocket, hands="round"))) == hands
    shaped = figure(pocket=pocket, hands="point")   # a shaped hand isn't drawn in a pocket either
    assert (shaped == figure(pocket=pocket, hands="round")) == (hands == 0)


@pytest.mark.parametrize("target", [(12, 50), (-20, 55), (30, 30)])
def test_reach_puts_the_hand_on_the_target(target):
    from comicspec.figure import reach
    from comicspec.geometry import sn, cs
    upper, bend = reach((0, 0), target, out=1)
    hx = 34 * sn(upper) + 32 * sn(upper + bend)
    hy = 34 * cs(upper) + 32 * cs(upper + bend)
    assert hx == pytest.approx(target[0], abs=.01) and hy == pytest.approx(target[1], abs=.01)


def test_reach_bows_the_elbow_outwards():
    from comicspec.figure import reach
    from comicspec.geometry import sn
    for out in (1, -1):
        upper, _ = reach((0, 0), (0, 50), out=out)
        assert 34 * sn(upper) * out > 0


def _widths(svg):
    return re.findall(r'stroke-width="([\d.]+)"', svg)


def test_wobbly_line_filters_the_figure_and_varies_its_strokes_repeatably():
    clean, wob = figure(), figure(line="wobbly", seed=3)
    assert 'filter="url(#wobble)"' in wob and "filter=" not in clean
    assert _widths(wob) != _widths(clean)
    assert wob == figure(line="wobbly", seed=3)          # same seed, same drawing
    assert wob != figure(line="wobbly", seed=4)


def test_rendered_pages_define_the_wobble_filter():
    root = ET.fromstring(to_svg(_one_panel_spec()))
    assert any(e.get("id") == "wobble" for e in root.iter("{http://www.w3.org/2000/svg}filter"))


def test_page_prop_draws_a_small_figure_and_optional_pencil_lines():
    from comicspec.scenes import PROPS
    plain = PROPS["page"](x=100, y=100, w=60, h=80, rot=-6, figure={"eyes": "open"})
    rough = PROPS["page"](x=100, y=100, w=60, h=80, figure={"eyes": "open"}, pencil=True)
    ET.fromstring(f"<svg>{plain}{rough}</svg>")
    assert "rotate(-6.0 100.0 100.0)" in plain
    assert "#2A1E18" in plain                          # the figure's pupils
    assert "#8E8E9A" in rough and "#8E8E9A" not in plain


def test_page_figure_stands_inside_the_page():
    from comicspec.scenes import PROPS
    svg = PROPS["page"](x=100, y=100, w=60, h=80, figure={"yaw": 0})
    assert all(125 <= b <= 140 for b in _shoe_bottoms(svg))   # on the bottom margin of a page ending at 140


def test_office_and_desk_render():
    from comicspec.scenes import BACKGROUNDS, PROPS
    ET.fromstring(f"<svg>{BACKGROUNDS['office']()}{PROPS['desk']()}</svg>")


# ---------------- degrade ----------------
GOLDEN = json.loads((Path(__file__).parent / "fixtures" / "main-b0cd167.json").read_text())


def _tupled(pose):
    """A fixture's pose as `figure` takes it today: lists as tuples, and the hair's `style` as `hairstyle`."""
    return {("hairstyle" if k == "style" else k): tuple(v) if isinstance(v, list) else v for k, v in pose.items()}


def _as_fixed(pose):
    """The fixtures were drawn with angry and worried brows the wrong way round; the brows the fixed code draws
    for one are what the fixtures hold for the other."""
    swap = {"angry": "worried", "worried": "angry"}
    return {**pose, "brows": swap[pose["brows"]]} if pose.get("brows") in swap else pose


def _capless(svg):
    """A figure's markup without its hair cap, fringe and the cap's outline. The fixtures draw those the old way:
    each lock a shape of its own with no line round it, and the outline an arc over the crown alone. Today they are
    one inked shape, clipped to the head, and the outline runs from hairline to hairline (`tests/test_quiff.py`)."""
    svg = re.sub(r'<clipPath id="fr\w+">.*?</clipPath>', "", svg)
    svg = re.sub(r'<g clip-path="url\(#fr\w+\)">(?:<g opacity="[\d.]+">.*?</g>)?.*?</g>', "", svg)   # its ink fades when degraded
    lock = r'<path d="[^"]*"[^>]* fill="(#\w+)" stroke="\1" stroke-width="1(?:\.\d+)?"[^>]*></path>'   # 1.2 once degraded
    assert len(set(re.findall(lock, svg))) <= 1, "more than the hair's locks would go"   # one colour: the hair's
    svg = re.sub(lock, "", svg)
    svg = re.sub(r'<path d="M[-\d. ]+ A25\.7 25\.7 0 [01] 0 [^"]*" fill="none"[^>]*></path>', "", svg)
    return re.sub(r'<g opacity="[\d.]+"></g>', "", svg)   # what faded the outline, left empty


def _from_behind(pose):
    """Whether a pose shows the back of the head, where the fixtures draw the jaw over the neck and the neck over
    the top; `tests/test_head_back.py` holds how they are drawn now."""
    return math.cos(math.radians(pose.get("hyaw", pose.get("yaw", 0)))) <= -.25


def _shapes_from_behind(svg, jaw=True):
    """A figure's shapes in no order, for one seen from behind: the jaw, the neck and the top have changed places, the
    neck reaches further up under the hair, and the ears that the hair covers have gone. Nothing else has changed, but
    for the jaw within 30 degrees of the back, where the neck hides the chin: `jaw=False` leaves the jaw out."""
    shapes = re.findall(r"<(?:path|circle|ellipse|rect|line)\b[^>]*>", _capless(svg).replace(" V-84 ", " V-80 "))
    return sorted(s for s in shapes if not (s.startswith("<ellipse") and ' ry="6"' in s)
                  and (jaw or not (s.startswith("<path") and ' stroke-width="1.9"' in s)))


@pytest.fixture
def features_at_their_depth(monkeypatch):
    """Mouths and cheeks where the fixtures have them, off the edge of a turned head; `tests/test_mouth.py` and
    `tests/test_cheeks.py` hold where they are now."""
    monkeypatch.setattr(sys.modules["comicspec.figure"], "_on_cheek", lambda marks, *rest: marks)
    monkeypatch.setattr(sys.modules["comicspec.figure"], "_mouth_x", lambda m, mx, *rest: mx)


@pytest.mark.parametrize("case", GOLDEN["figures"], ids=lambda c: str(sorted(c["pose"])))
def test_figures_draw_as_on_main_with_the_new_keys_at_rest(case, features_at_their_depth):
    pose = _as_fixed(_tupled(case["pose"]))
    # with a fringe the brows have moved over the bangs, each on a band of skin: the same elements but those bands,
    # in another order
    def elements(svg):
        return sorted(re.findall(r"<[^>]+>", re.sub(r'<path [^>]*stroke-width="3\.4"[^>]*></path>', "", svg)))
    jaw = abs(math.sin(math.radians(pose.get("hyaw", pose.get("yaw", 0))))) >= .5
    same = ((lambda a, b: elements(_capless(a)) == elements(_capless(b))) if pose.get("fringe")
            else (lambda a, b: _shapes_from_behind(a, jaw) == _shapes_from_behind(b, jaw)) if _from_behind(pose) and not pose.get("cutout")
            else (lambda a, b: _capless(a) == _capless(b)))
    assert _capless(case["svg"]) != case["svg"] or pose.get("cutout") or abs(pose.get("hyaw", pose.get("yaw", 0))) > 100
    pose["hands"] = "round"   # the fixtures predate hand shapes: round hands draw them byte for byte
    assert same(figure(**pose), case["svg"])
    assert same(figure(**pose, degrade=0, line="clean", ground=None, pocket=None), case["svg"])
    assert same(figure(**pose, bust=0, waist=0, hips=0, shoulders=0, seat=0, shape=None), case["svg"])


DEGRADED = json.loads((Path(__file__).parent / "fixtures" / "degraded-a04b606.json").read_text())


@pytest.mark.parametrize("case", DEGRADED["figures"], ids=lambda c: f'{c["pose"]["degrade"]}-{c["pose"]["yaw"]}')
def test_degraded_figures_draw_as_before_the_face_moved_out_of_the_head(case, features_at_their_depth):
    same_as = _shapes_from_behind if _from_behind(case["pose"]) else _capless
    assert same_as(figure(**_as_fixed(_tupled(case["pose"])), hands="round")) == same_as(case["svg"])


@pytest.mark.parametrize("yaw, side", [(0, "back"), (10, "back"), (40, "back"), (-40, "back"), (75, "back"),
                                       (85, "front"), (90, "front"), (-90, "front"), (135, "front"), (180, "front")])
def test_pony_tie_shows_only_from_near_profile_round_to_the_back(yaw, side):
    # The tie sits on the back of the head; facing the reader it would land on the forehead.
    from comicspec.figure import head, DEF
    back, front = head({**DEF, "hairstyle": "pony", "yaw": yaw, "hyaw": yaw})
    assert ("#E0453A" in front, "#E0453A" in back) == (side == "front", side == "back")


def test_pony_tie_follows_the_head_not_the_body():
    from comicspec.figure import head, DEF
    back, front = head({**DEF, "hairstyle": "pony", "yaw": 90, "hyaw": 0})
    assert "#E0453A" in back and "#E0453A" not in front


def test_degrade_refers_to_a_figure_filter_by_value():
    assert 'filter="url(#degrade-fig-500)"' in figure(degrade=.5)


def test_degrade_fades_eyes_and_mouth_away():
    iris, lips = "#ABCDEF", "#7A2F2F"
    assert iris in figure(iris=iris, mouth="open")
    gone = figure(iris=iris, mouth="open", degrade=1)
    assert iris not in gone and lips not in gone
    assert iris not in figure(iris=iris, degrade=.5)      # past halfway, eyes are dots


def test_degraded_spiky_hair_loses_its_spikes():
    assert figure(hairstyle="spiky", degrade=.6) == figure(hairstyle="short", degrade=.6)
    assert figure(hairstyle="spiky", degrade=.2) != figure(hairstyle="short", degrade=.2)


def test_degrade_evens_out_line_weights():
    def thin(svg):
        return {float(w) for w in re.findall(r'stroke-width="([\d.]+)"', svg) if float(w) <= 3}
    assert len(thin(figure())) > 3
    assert thin(figure(degrade=1)) == {1.8}


def test_degrade_grows_the_head_and_the_mouth_follows():
    assert "scale(1.30)" in figure(degrade=1)
    assert mouth(dict(x=300, y=330, degrade=1))[1] > mouth(dict(x=300, y=330))[1]


def test_degrade_drift_is_repeatable_per_seed():
    assert figure(degrade=.5, seed=3) == figure(degrade=.5, seed=3)
    assert figure(degrade=.5, seed=3) != figure(degrade=.5, seed=4)


def _degraded_spec(**bg):
    return {"page": {"width": 600, "tiers": [{"h": 200, "panels": [{"w": .5}, {"w": .5}]}]},
            "panels": [{"camera": [310, 230, 1], "background": dict(type="cafe", **bg),
                        "figures": [{"x": 250, "y": 330, "degrade": .5}, {"x": 370, "y": 330, "degrade": .5}]},
                       {"camera": [310, 230, 1], "background": "cafe", "over": [{"type": "table", "degrade": .25}]}]}


def test_page_defines_each_degrade_filter_once():
    root = ET.fromstring(to_svg(_degraded_spec(degrade=.5)))
    ids = [e.get("id") for e in root.iter("{http://www.w3.org/2000/svg}filter") if e.get("id").startswith("degrade")]
    assert sorted(ids) == ["degrade-bg-250", "degrade-bg-500", "degrade-fig-500"]


def _saturated_spec():
    return {"page": {"width": 600, "tiers": [{"h": 200, "panels": [{"w": .5}, {"w": .5}]}]},
            "panels": [{"camera": [310, 230, 1], "background": {"type": "market", "crowd": 0, "saturate": 0},
                        "under": [{"type": "turno"}, {"type": "stall", "saturate": .3}],
                        "over": [{"type": "tequenos", "saturate": 0, "degrade": .5}],
                        "figures": [{"x": 250, "y": 330}]},
                       {"camera": [310, 230, 1], "background": {"type": "cafe", "saturate": .3},
                        "over": [{"type": "table", "saturate": 1}]}]}


def test_page_defines_each_saturate_filter_once_with_its_fraction():
    root = ET.fromstring(to_svg(_saturated_spec()))
    filters = {e.get("id"): e for e in root.iter("{http://www.w3.org/2000/svg}filter") if e.get("id").startswith("saturate")}
    assert sorted(filters) == ["saturate-0", "saturate-300"]
    matrix = lambda i: next(filters[i].iter("{http://www.w3.org/2000/svg}feColorMatrix")).attrib
    assert matrix("saturate-0") == {"type": "saturate", "values": "0.000"}
    assert matrix("saturate-300")["values"] == "0.300"


def test_saturate_takes_the_colour_out_of_only_what_sets_it():
    from comicspec.spec import _background, _props
    assert _props([{"type": "turno"}]) == _props([{"type": "turno", "saturate": 1}])
    assert _props([{"type": "turno", "saturate": .5}]) == f'<g filter="url(#saturate-500)">{_props([{"type": "turno"}])}</g>'
    grey = _background({"type": "market", "crowd": 0, "saturate": 0})
    assert grey.startswith('<g filter="url(#saturate-0)">') and grey.endswith("</g>")
    svg = to_svg(_saturated_spec())
    assert svg.count('filter="url(#saturate-0)"') == 2 and svg.count('filter="url(#saturate-300)"') == 2


def test_saturate_wraps_degrade_on_the_same_prop():
    from comicspec.spec import _props
    svg = _props([{"type": "table", "saturate": 0, "degrade": .5}])
    assert svg.startswith('<g filter="url(#saturate-0)"><g filter="url(#degrade-bg-500)">')


@pytest.mark.parametrize("v", [-.1, 1.5, True, "grey", None])
def test_saturate_out_of_range_is_refused(v):
    from comicspec.spec import _background, _props
    with pytest.raises(ValueError, match=r"table: saturate must be a number from 0 to 1"):
        _props([{"type": "table", "saturate": v}])
    with pytest.raises(ValueError, match=r"market: saturate must be a number from 0 to 1"):
        _background({"type": "market", "saturate": v})


def test_mono_cafe_uses_only_ink_white_and_screentone():
    from comicspec.scenes import cafe
    from comicspec.geometry import INK
    paints = set(re.findall(r'(?:fill|stroke)="([^"]+)"', cafe(mono=True)))
    assert paints <= {INK, "#fff", "none", "url(#t1)", "url(#t2)", "url(#tn)"}, paints
    assert "url(#t2)" in paints and INK in paints


def test_office_print_can_be_left_off():
    from comicspec.scenes import office
    print_frame = 'x="420" y="130" width="120" height="90"'
    assert print_frame in office() and print_frame not in office(print=False)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), 1, "no"])
def test_office_refuses_a_print_that_isnt_true_or_false(bad):
    from comicspec.scenes import office
    with pytest.raises(ValueError, match="office: print must be true or false"):
        office(print=bad)


def test_office_print_null_keeps_the_print():
    spec = {"page": {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "panels": [{"camera": [480, 175, 1], "background": {"type": "office", "print": None}}]}
    assert 'width="120" height="90"' in to_svg(spec)


def test_office_window_can_be_left_off():
    from comicspec.scenes import office
    window = 'x="40" y="110" width="150" height="170"', "M40 122 H190", "M115 110 V280"
    assert all(w in office() for w in window)
    assert not any(w in office(window=False) for w in window)
    assert 'width="120" height="90"' in office(window=False)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), 1, "no"])
def test_office_refuses_a_window_that_isnt_true_or_false(bad):
    from comicspec.scenes import office
    with pytest.raises(ValueError, match="office: window must be true or false"):
        office(window=bad)


def test_office_window_null_keeps_the_window():
    spec = {"page": {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "panels": [{"camera": [115, 195, 1], "background": {"type": "office", "window": None}}]}
    assert 'width="150" height="170"' in to_svg(spec)


def test_cafe_clock_can_be_left_off():
    from comicspec.scenes import cafe
    assert 'cx="520" cy="190"' in cafe()
    assert 'cx="520" cy="190"' not in cafe(clock=False) and "M520 190" not in cafe(clock=False)


@pytest.mark.parametrize("mono", [False, True])
def test_cafe_awning_can_be_left_off(mono):
    from comicspec.scenes import cafe
    awning = 'height="226"', "M-100 126"
    assert all(a in cafe(mono=mono) for a in awning)
    assert not any(a in cafe(mono=mono, awning=False) for a in awning)


def test_cafe_awning_takes_a_colour_or_false():
    from comicspec.scenes import cafe
    with pytest.raises(ValueError, match="a colour, or false"):
        cafe(awning=True)


@pytest.mark.parametrize("key", ["plant", "wall", "awning"])
def test_cafe_draws_an_empty_colour_as_given(key):
    from comicspec.scenes import cafe
    assert 'fill=""' in cafe(**{key: ""}) and 'fill=""' not in cafe()


@pytest.mark.parametrize("key", ["hour", "minute"])
def test_cafe_without_a_clock_refuses_a_time(key):
    from comicspec.scenes import cafe
    with pytest.raises(ValueError, match="hour or minute"):
        cafe(clock=False, **{key: 9})


@pytest.mark.parametrize("key", ["plant", "wall", "awning"])
def test_mono_cafe_refuses_a_colour_it_would_ignore(key):
    from comicspec.scenes import cafe
    with pytest.raises(ValueError, match=key):
        cafe(mono=True, **{key: "#C0453A"})


@pytest.mark.parametrize("name", sorted(GOLDEN["backgrounds"]))
def test_backgrounds_draw_as_on_main_at_degrade_zero(name):
    from comicspec.spec import _background
    assert _background({"type": name, "degrade": 0}) == _background(name) == GOLDEN["backgrounds"][name]


def test_props_draw_as_on_main_at_degrade_zero():
    from comicspec.spec import _props
    assert _props([{"type": "table", "degrade": 0}]) == GOLDEN["props"]["table"]


@pytest.mark.parametrize("seed", range(1, 21))
def test_wobbly_line_keeps_every_outline_round_its_fill(seed):
    from comicspec.geometry import PAIR as _PAIR
    for pose in (dict(yaw=30), dict(yaw=-40, skirt=True, hold=("cigarette", "A")), dict(pocket="both")):
        pairs = re.findall(_PAIR, figure(line="wobbly", seed=seed, **pose))
        assert pairs and all(float(p[2]) > float(p[4]) for p in pairs)


@pytest.mark.parametrize("pose", [dict(blank=True), dict(cutout="back")])
def test_degrade_gives_no_eyes_to_a_face_without_them(pose):
    assert "#2A1E18" not in figure(degrade=.5, **pose)


@pytest.mark.parametrize("bad", [-.3, 1.5, "half", True])
def test_degrade_outside_zero_to_one_is_refused(bad):
    with pytest.raises(ValueError, match="degrade"):
        figure(degrade=bad)
    with pytest.raises(ValueError, match="degrade"):
        to_svg(_degraded_spec(degrade=bad))


@pytest.mark.parametrize("bad", ["a", True, "left"])
def test_unknown_pocket_is_refused(bad):
    with pytest.raises(ValueError, match="pocket"):
        figure(pocket=bad)


@pytest.mark.parametrize("d", [0, .5, .9])
def test_ground_holds_while_degrade_straightens_the_legs(d):
    bottoms = _shoe_bottoms(figure(x=300, ground=425, legA=(70, -100), legB=(-30, 0), degrade=d))
    assert abs(max(bottoms) - 427) <= 3


@pytest.mark.parametrize("cut", ["edge", "back"])
def test_a_grounded_cutout_is_placed_once(cut):
    svg = figure(x=300, ground=425, cutout=cut)
    assert re.findall(r"translate\(([-\d.]+) ([-\d.]+)\)", svg)[1] == ("0.0", "0.0")


def test_glasses_fade_whole_with_degrade():
    strip = lambda svg: re.sub(r'<g opacity="[\d.]+">.*?</g>', "", svg)
    assert strip(figure(glasses=True, degrade=.4)) == strip(figure(glasses=False, degrade=.4))


@pytest.mark.parametrize("yaw", [0, 30, -45, 75])
def test_aviators_are_dark_lenses_over_the_eyes_with_a_brow_bar(yaw):
    from comicspec.figure import AVIATOR_LENS
    plain, aviators = figure(yaw=yaw, hyaw=yaw), figure(yaw=yaw, hyaw=yaw, glasses="aviator")
    lenses = aviators.count(f'fill="{AVIATOR_LENS}"')
    assert AVIATOR_LENS not in plain and AVIATOR_LENS not in figure(yaw=yaw, hyaw=yaw, glasses=True)
    assert lenses == (2 if abs(yaw) < 60 else 1)   # far eye's lens goes with the far eye
    # each lens is drawn after its own eye, so it hides it: the last eye comes before the last lens
    assert aviators.index("#2A1E18") < aviators.index(AVIATOR_LENS)
    assert aviators.rindex("#2A1E18") < aviators.rindex(AVIATOR_LENS)
    frame = figure(yaw=yaw, hyaw=yaw, glasses=True).count('stroke-width="1.4"')   # bridge and temple, if in view
    assert aviators.count('stroke-width="1.4"') == frame + (1 if frame else 0)  # plus the brow bar


def test_a_cephalopod_wears_aviators_too():
    from comicspec.cephalopod import cephalopod
    from comicspec.figure import AVIATOR_LENS
    assert cephalopod(glasses="aviator").count(f'fill="{AVIATOR_LENS}"') == 2


@pytest.mark.parametrize("bad", ["sun", 1, 0, float("nan"), float("inf"), "true"])
def test_glasses_refuse_a_style_they_dont_draw(bad):
    from comicspec.cephalopod import cephalopod
    with pytest.raises(ValueError, match="glasses: true, false or aviator"):
        figure(glasses=bad)
    with pytest.raises(ValueError, match="glasses: true, false or aviator"):
        cephalopod(glasses=bad)


def test_mix_leaves_colours_it_cannot_blend():
    from comicspec.geometry import mix
    assert mix("#11223344", "#FFFFFF", .5) == "#11223344"
    assert mix("url(#t1)", "#FFFFFF", .5) == "url(#t1)"
    assert mix("#000", "#FFFFFF", .5) == "#808080"


def test_caption_text_that_overflows_its_height_is_refused():
    from comicspec.lettering import caption_layout
    with pytest.raises(ValueError, match="fit: true"):
        caption_layout("word " * 100, 200, 12, height=50)
    with pytest.raises(ValueError, match="size 5"):
        caption_layout("word " * 100, 200, 12, height=50, fit=True)
    with pytest.raises(ValueError, match="more than 0"):
        caption_layout("word", 200, 12, height=-10)


def test_emphasis_survives_a_line_break_inside_it():
    assert wrap("aaaa *not that* bbbb", 9) == ["aaaa *not*", "*that* bbbb"]
    from comicspec.lettering import letter
    svg = letter(balloon("aaaa *not that* bbbb", 300, 100, maxw=60))
    assert "*" not in svg
    assert re.findall(r'<tspan font-size="16.25">([^<]+)</tspan>', svg) == ["NOT", "THAT"]


BOLD_ITALIC = '<tspan font-style="italic" font-weight="700">'


def test_emphasis_in_kalam_is_a_size_larger_and_never_a_faked_italic():
    svg = letter(balloon("not *that* happy", 300, 100, size=12))
    assert '<text x="300.0" y="104.0" text-anchor="middle" font-size="12">NOT <tspan font-size="15">THAT</tspan> HAPPY</text>' in svg
    assert BOLD_ITALIC not in svg and "font-style" not in svg


def test_emphasis_in_comic_neue_and_in_a_chat_balloon_stays_bold_italic():
    for b in (balloon("not *that* happy", 300, 100, font="comic"), balloon("not *that* happy", 300, 100, kind="chat")):
        svg = letter(b)
        assert BOLD_ITALIC in svg and "<tspan font-size" not in svg


@pytest.mark.parametrize("kind, size", [("normal", 16.25), ("burst", 16.25), ("dashed", 16.25), ("thought", 16.25),
                                        ("small", 13)])
def test_emphasis_is_larger_than_the_size_its_own_balloon_is_lettered_at(kind, size):
    b = balloon("not *that* happy", 300, 100, kind=kind)
    assert f'<tspan font-size="{size:g}">THAT</tspan>' in b["text"]
    assert b["size"]*lettering.EMPHASIS_LARGER == pytest.approx(size)


@pytest.mark.parametrize("kind", ["normal", "small", "burst", "thought"])
@pytest.mark.parametrize("text", ["not *that* happy", "*all of it*", "a long line that breaks *more than* once here"])
def test_emphasis_leaves_a_balloons_breaks_as_plain_text_has_them_and_widens_it_no_further_than_its_count(kind, text):
    """The larger run is measured, so the outline may be wider than the plain text's, up to the width a count of
    its characters gives: what a line of wide letters draws."""
    plain, loud, widest = (balloon(t, 300, 100, maxw=90, kind=kind)
                           for t in (text.replace("*", ""), text, re.sub(r"[^ *]", "W", text)))
    assert re.sub(r"</?tspan[^>]*>", "", loud["text"]) == plain["text"]
    right = lambda b: max(x for x, _ in b["outline"])   # noqa: E731
    assert right(plain) <= right(loud) + 1e-9 and right(loud) <= right(widest) + 1e-9
    assert [y for _, y in loud["outline"]] == pytest.approx([y for _, y in plain["outline"]]) or kind == "thought"


def test_emphasis_scale_is_larger_only_for_a_font_with_no_italic():
    assert lettering.emphasis_scale("kalam") == lettering.EMPHASIS_LARGER == 1.25
    assert {f: lettering.emphasis_scale(f) for f in ("comic", "fraunces", "atkinson")} == dict(comic=1, fraunces=1, atkinson=1)
    assert set(lettering.NO_ITALIC) <= set(lettering.LETTERING) and set(lettering.NO_ITALIC) <= set(lettering.CAPTION_FONTS)


def test_a_balloons_outline_has_room_for_a_line_that_is_all_emphasis():
    """A balloon's outline is never wider than its count of characters gives, emphasis or not, so this must
    hold: the larger capitals' real width is inside
    the 1.2 measures the outline spans, and near enough the measure itself that the oval's ends clear it."""
    real = lettering.EMPHASIS_LARGER*lettering.KALAM_CAPS
    assert real < 1.2*lettering.CW and real <= 1.05*lettering.CW


@pytest.mark.parametrize("line, emph, width", [("AB CD", 1.25, 5), ("*AB* CD", 1.25, 5.5), ("*AB CD*", 1.25, 6.25),
                                               ("*AB* CD", 1, 5), ("WHAT THE #@*%!", 1.25, 13), ("8 * 3", 1.25, 4)])
def test_measure_counts_emphasis_at_its_scale_and_no_asterisk(line, emph, width):
    assert lettering.count(line, emph) == width


def test_wrap_breaks_sooner_where_emphasis_is_measured_larger():
    assert wrap("A *BAR OF SOAP* HERE", 8) == ["A *BAR OF*", "*SOAP*", "HERE"]
    assert wrap("A *BAR OF SOAP* HERE", 8, 1.25) == ["A *BAR*", "*OF*", "*SOAP*", "HERE"]   # *OF SOAP* is 8.75 wide
    assert wrap("*BRISTOL. LA NOCHE*\nANTES", 12, 1.25) == ["*BRISTOL.*", "*LA NOCHE*", "ANTES"]
    assert all(lettering.count(l, 1.25) <= 12 for l in wrap("ONE *TWO THREE FOUR FIVE* SIX *SEVEN* EIGHT", 12, 1.25))


@pytest.mark.parametrize("font, mark", [("kalam", '<tspan font-size="15">that</tspan>'), ("fraunces", BOLD_ITALIC + "that</tspan>"),
                                        ("comic", BOLD_ITALIC + "that</tspan>")])
def test_a_captions_emphasis_follows_its_font(font, mark):
    from comicspec.lettering import beneath, caption
    boxed, under = caption("not *that* happy", 0, 0, 200, font=font), beneath("not *that* happy", 600, size=12, font=font)[0]
    for svg in (boxed, under):
        assert mark in svg and "*" not in svg
        assert (BOLD_ITALIC in svg) == (font != "kalam")


@pytest.mark.parametrize("lay", ["caption", "beneath"])
def test_a_kalam_captions_larger_emphasis_is_measured_when_its_lines_break(lay):
    """A caption's box has no room to spare at its sides, so a line of emphasis counts each character 1.25 wide
    in Kalam; in Fraunces, whose bold italic is counted as plain text, the breaks are those of the plain text."""
    from comicspec.lettering import BENEATH_MARGIN, beneath, caption_layout
    plain = "IT STEERS LIKE A BAR OF SOAP AND IT STOPS LIKE ONE TOO"
    text = f"*{plain}*"
    def lines(t, font):
        if lay == "caption":
            return len(caption_layout(t, 250, font=font)[1])
        return beneath(t, 234 + 2*BENEATH_MARGIN, size=12, font=font)[0].count("<text")
    assert lines(plain, "kalam") == 2 and lines(text, "kalam") == 3
    assert lines(text, "fraunces") == lines(plain, "fraunces")


def test_a_kalam_captions_emphasised_lines_stay_inside_the_measure():
    from comicspec.lettering import caption_layout
    for text in ("THE REAL ONE RIDES ON A CUSHION OF AIR. IT STEERS LIKE A *BAR OF SOAP*.", "*EVERY WORD OF THIS ONE IS LOUD*"):
        _, lines, _ = caption_layout(text, 250, font="kalam")
        assert all(lettering.count(l, lettering.EMPHASIS_LARGER) <= int(234/(12*lettering.CW)) for l in lines)


@pytest.mark.parametrize("text, maxc", [("WHAT THE #@*%!", 30), ("OH NO, WHAT THE #@*%! IS THAT", 12), ("8 * 3", 30)])
def test_a_lone_asterisk_is_literal(text, maxc):
    lines = wrap(text, maxc)
    assert " ".join(lines) == text


def test_emphasis_after_punctuation_survives_a_line_break():
    assert wrap("IT'S JUST A BIT...*VERY HUMAN*.", 16) == ["IT'S JUST A", "BIT...*VERY*", "*HUMAN*."]


@pytest.mark.parametrize("text, maxc, lines", [
    ("*BRISTOL. LA NOCHE ANTES.*\nEL COCHE, SIN CERRAR.", 40, ["*BRISTOL. LA NOCHE ANTES.*", "EL COCHE, SIN CERRAR."]),
    ("*WAIT FOR IT!* NOW", 13, ["*WAIT FOR IT!*", "NOW"]),
    ("*¡NO, NO!* VALE", 6, ["*¡NO,*", "*NO!*", "VALE"]),
])
def test_emphasis_ends_after_punctuation_and_starts_before_inverted_marks(text, maxc, lines):
    assert wrap(text, maxc) == lines
    svg = tspans(lines[-1], 0, 0, 12)
    assert ("font-weight" in svg) == lines[-1].startswith("*")


@pytest.mark.parametrize("name, kw", [("airport", {}), ("bedroom", {}), ("bedroom", {"night": False}), ("port", {})])
def test_new_backgrounds_render(name, kw):
    from comicspec.scenes import BACKGROUNDS
    ET.fromstring(f"<svg>{BACKGROUNDS[name](**kw)}</svg>")


@pytest.mark.parametrize("kw", [{}, {"crowd": 0}, {"crowd": 40, "seed": 9}, {"signs": []}, {"lamps": False}])
def test_market_renders(kw):
    from comicspec.scenes import BACKGROUNDS
    ET.fromstring(f"<svg>{BACKGROUNDS['market'](**kw)}</svg>")


def _shopper_heads(svg, wall="#EFE4CC"):
    """The radii of the market's shoppers' heads, in drawing order: circles outlined in the crowd's faded ink."""
    import re
    from comicspec.geometry import INK, mix
    lc = mix(INK, wall, .45)
    return [float(r) for r in re.findall(rf'<circle cx="[^"]+" cy="[^"]+" r="([\d.]+)" fill="[^"]+" stroke="{lc}"', svg)]


def _board_names(svg):
    import re
    return re.findall(r'<text [^>]*font-family="Fraunces, serif"[^>]*>([^<]*)</text>', svg)


@pytest.mark.parametrize("crowd, seed", [(0, 1), (7, 1), (40, 1), (7, 9), (40, 9)])
def test_the_market_draws_exactly_its_crowd(crowd, seed):
    from comicspec.market import market
    assert len(_shopper_heads(market(crowd=crowd, seed=seed))) == crowd
    assert market(crowd=crowd, seed=seed) == market(crowd=crowd, seed=seed)


def test_the_market_crowd_moves_with_seed_and_stands_back_to_front():
    from comicspec.market import market
    assert market(seed=1) != market(seed=2)
    heads = _shopper_heads(market(crowd=40, seed=5))
    assert heads == sorted(heads)   # nearer shoppers are larger, and drawn over those behind


def test_the_market_crowd_is_faded_towards_the_wall():
    from comicspec.geometry import mix
    from comicspec.market import CROWD, market
    svg = market(crowd=40, wall="#202020")
    assert not any(f'fill="{c}"' in svg for c in CROWD)
    assert any(f'fill="{mix(c, "#202020", .35)}"' in svg for c in CROWD)


def test_the_market_lamps_can_be_left_off():
    from comicspec.market import market
    assert "#FFE7A8" in market() and "#FFE7A8" not in market(lamps=False)


def test_the_market_awnings_can_be_left_off():
    from comicspec.market import market
    on, off = market(crowd=0, seed=0), market(crowd=0, seed=0, awnings=False)
    awning = 'y="168" width="162" height="12"'   # each stall's awning
    assert on.count(awning) == 8 and awning not in off and "FRUTAS" in off


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), None, "no", 1])
def test_the_market_refuses_awnings_that_arent_true_or_false(bad):
    from comicspec.market import market
    with pytest.raises(ValueError, match="market: awnings must be true or false"):
        market(awnings=bad)


def test_a_hook_hangs_from_the_middle_of_its_rail_to_its_drop():
    import re
    from comicspec.market import hook
    svg = hook(x1=500, x2=600, y=150, drop=20)
    assert 'M500.0 150.0 H600.0' in svg
    hook_path = re.findall(r'd="(M545.0 [^"]+)"', svg)   # the shank is one radius left of the middle...
    assert hook_path and "V165.0" in hook_path[0]   # down to the lower curl, which ends at y + drop - its radius
    assert hook_path[0].endswith("a5.0 5.0 0 1 1 10.0 0")   # ...so the lower curl bottoms out at (550, 170)
    short = re.findall(r'd="(M548.0 [^"]+)"', hook(x1=500, x2=600, y=150, drop=8))[0]
    assert short.startswith("M548.0 148.0") and "V156.0" in short   # a short drop curls tighter: radius drop/4


def test_a_hook_is_a_prop_a_spec_can_name():
    from comicspec.scenes import PROPS
    from comicspec.market import hook
    assert PROPS["hook"] is hook


@pytest.mark.parametrize("key", ["x1", "x2", "y", "drop"])
@pytest.mark.parametrize("bad", [float("nan"), float("inf"), True, None, "10"])
def test_a_hook_refuses_a_value_that_isnt_a_finite_number(key, bad):
    from comicspec.market import hook
    with pytest.raises(ValueError, match=f"hook: {key} must be a number"):
        hook(**{key: bad})


def test_a_hook_refuses_a_backwards_rail_and_a_drop_out_of_range():
    from comicspec.market import hook
    with pytest.raises(ValueError, match="hook: x2 must be right of x1"):
        hook(x1=600, x2=500)
    for drop in (0, -5, 101):
        with pytest.raises(ValueError, match="hook: drop must be above 0 and at most 100"):
            hook(drop=drop)


def test_a_stall_without_an_awning_drops_its_posts_too():
    from comicspec.market import stall
    on, off = stall(), stall(awning=False, sign="PAN")
    assert "#3C8A5A" in on and "#5A4630" in on
    assert "#3C8A5A" not in off and "#5A4630" not in off and "PAN" in off
    assert "#123456" in stall(awning="#123456")


@pytest.mark.parametrize("bad", [True, None, float("nan"), float("inf"), 1])
def test_a_stall_refuses_an_awning_that_isnt_a_colour_or_false(bad):
    from comicspec.market import stall
    with pytest.raises(ValueError, match="stall: awning must be a colour or false"):
        stall(awning=bad)


def test_the_market_boards_take_signs_in_turn_from_the_seed():
    from comicspec.market import STALL_SIGNS, market
    for seed in (0, 3):
        names = _board_names(market(seed=seed, crowd=0))
        assert names == [STALL_SIGNS[(i + seed) % len(STALL_SIGNS)] for i in range(len(names))]
    assert set(_board_names(market(signs="FRUTAS"))) == {"FRUTAS"}
    assert set(_board_names(market(signs=[7]))) == {"7"}
    assert set(_board_names(market(signs=7))) == {"7"}
    assert _board_names(market(signs=[])) == []


def test_the_market_boards_letter_quietly():
    """A board's name is a small upright serif in a softer ink than the outlines, so it sits behind the lettering."""
    import re
    from comicspec.market import market, BOARD_INK
    from comicspec.geometry import INK
    svg = market(signs=["FRUTAS"], crowd=0)
    board = re.search(r'<text [^>]*>FRUTAS</text>', svg)[0]
    assert 'font-family="Fraunces, serif"' in board and 'font-size="11"' in board and "Bangers" not in board
    assert f'fill="{BOARD_INK}"' in board and BOARD_INK != INK


def test_the_market_board_fits_its_name():
    import re
    from comicspec.market import market
    long, short = market(signs=["CHARCUTERÍA YA"], crowd=0), market(signs=["PAN"], crowd=0)
    width = lambda svg: float(re.search(r'<rect x="[^"]+" y="138" width="([\d.]+)"', svg)[1])
    assert width(short) == 80 and width(long) == 24 + 8.5*14 <= 150


def test_the_market_refuses_a_name_too_long_for_its_board():
    from comicspec.market import market
    with pytest.raises(ValueError, match="a stall's name fits 14 characters, and 'PESCADERÍA Y MARISQUERÍA' has 24"):
        market(signs=["FRUTAS", "PESCADERÍA Y MARISQUERÍA"])
    with pytest.raises(ValueError, match="fits 14 characters, and 'CHARCUTERÍA YAA' has 15"):
        market(signs=["CHARCUTERÍA YAA"])
    market(signs=["CHARCUTERÍA YA"])


@pytest.mark.parametrize("signs", [None, {"a": 1}])
def test_the_market_refuses_signs_that_name_nothing(signs):
    from comicspec.market import market
    with pytest.raises(ValueError, match="market: signs must be a name or a list of names"):
        market(signs=signs)


@pytest.mark.parametrize("key, colour", [("wall", "white"), ("floor", "#12345"), ("wall", "url(#tn)"), ("floor", 7)])
def test_the_market_refuses_a_colour_it_cannot_fade_towards(key, colour):
    from comicspec.market import market
    with pytest.raises(ValueError, match=f"market: {key} must be a hex colour"):
        market(**{key: colour})


def test_the_market_stays_inside_its_hall():
    import re
    from comicspec.market import LEFT, RIGHT, market
    svg = market(crowd=0)
    for x, w in re.findall(r'<rect x="(-?[\d.]+)" y="[^"]+" width="([\d.]+)"', svg):
        assert LEFT <= float(x) and float(x) + float(w) <= RIGHT
    for d in re.findall(r'<path d="M(-?[\d.]+) 340 L(-?[\d.]+) ', svg):
        assert all(LEFT <= float(v) <= RIGHT for v in d)


@pytest.mark.parametrize("crowd", [-1, 41, 2.5, True, "lots"])
def test_the_market_refuses_a_crowd_out_of_range(crowd):
    from comicspec.market import market
    with pytest.raises(ValueError, match="crowd must be a whole number from 0 to 40"):
        market(crowd=crowd)


@pytest.mark.parametrize("name, kw", [("stall", {}), ("stall", {"sign": "FRUTAS & CÍA"}), ("produce", {}),
                                      ("produce", {"kinds": "grapes"}), ("meat", {"w": 300}), ("hams", {"n": 1}),
                                      ("tequenos", {"n": 1}), ("tequenos", {"n": 20}), ("turno", {"number": "A-7"}), ("turno", {"number": 7}),
                                      ("ticket", {"rot": -8}), ("clock", {"hour": 2, "minute": 35})])
def test_market_props_render(name, kw):
    from comicspec.scenes import PROPS
    ET.fromstring(f"<svg>{PROPS[name](**kw)}</svg>")


def test_produce_draws_every_kind_and_refuses_an_unknown_one():
    from comicspec.market import PRODUCE, produce
    for kind in PRODUCE:
        assert PRODUCE[kind][0] in produce(kinds=[kind])
    with pytest.raises(ValueError, match="produce: kinds must be one of oranges, .*, not 'kiwis'"):
        produce(kinds=["oranges", "kiwis"])


@pytest.mark.parametrize("n", [0, 21, 3.0, False])
def test_tequenos_refuse_a_count_out_of_range(n):
    from comicspec.market import tequenos
    with pytest.raises(ValueError, match="n must be a whole number from 1 to 20"):
        tequenos(n=n)


@pytest.mark.parametrize("hour, minute, hands", [(3, 0, ("L172.0 120.0", "L160.0 102.0")),
                                                   (12, 15, ("L161.6 108.1", "L178.0 120.0")),
                                                   (15, 0, ("L172.0 120.0", "L160.0 102.0"))])
def test_the_market_clock_tells_the_time(hour, minute, hands):
    from comicspec.market import clock
    svg = clock(x=160, y=120, r=24, hour=hour, minute=minute)
    hour_hand, minute_hand = hands   # the hour hand half the radius long, the minute hand three quarters
    assert f"M160.0 120.0 {hour_hand} M160.0 120.0 {minute_hand}" in svg


@pytest.mark.parametrize("name, kw, text", [("turno", {"label": "A<B"}, "A&lt;B"),
                                            ("ticket", {"number": "<1"}, "&lt;1"), ("stall", {"sign": "A<B"}, "A&lt;B"),
                                            ("stall", {"sign": 42}, ">42<"), ("turno", {"label": 7}, ">7<")])
def test_market_props_print_their_text_escaped(name, kw, text):
    from comicspec.scenes import PROPS
    svg = PROPS[name](**kw)
    assert text in svg and "A<B" not in svg and "<1" not in svg
    ET.fromstring(f"<svg>{svg}</svg>")


def test_the_market_boards_print_their_names_escaped():
    from comicspec.market import market
    svg = market(signs=["A<B"], crowd=0)
    assert "A&lt;B" in svg and "A<B" not in svg


def _lit(svg, opacity):
    """The segments of a turno drawn at `opacity`, as their paths' `d`."""
    return re.findall(rf'<path d="([^"]+)" fill="#F2A03A" stroke="none"[^>]* opacity="{opacity}"', svg)


@pytest.mark.parametrize("c", list("0123456789-AbCdEFHJLPU "))
def test_turno_lights_each_characters_segments_and_shows_the_rest_faint(c):
    from comicspec.market import turno
    from comicspec.segments import SEGMENTS
    svg = turno(number=c)
    assert len(_lit(svg, "1")) == len(SEGMENTS[c]) and len(_lit(svg, ".14")) == 7 - len(SEGMENTS[c])


def test_turno_tells_its_digits_apart():
    from comicspec.market import turno
    shapes = {c: sorted(_lit(turno(number=c), "1")) for c in "0123456789"}
    assert len({tuple(v) for v in shapes.values()}) == 10
    assert set(shapes["1"]) < set(shapes["7"]) < set(shapes["3"]) < set(shapes["9"]) < set(shapes["8"])


@pytest.mark.parametrize("number, bad", [("<1", "'<'"), ("4X3", "'X'"), ("a.b", "'.a'")])
def test_turno_refuses_a_character_it_cant_draw_in_segments(number, bad):
    from comicspec.market import turno
    with pytest.raises(ValueError, match=f"turno: number can't show {re.escape(bad)} in seven segments"):
        turno(number=number)


def test_turno_centres_its_digits_on_x():
    from comicspec.market import turno
    xs = [float(v) for d in _lit(turno(x=300, number="888"), "1") for v in re.findall(r"[ML](-?[\d.]+) ", d)]
    assert (min(xs) + max(xs))/2 == pytest.approx(300, abs=.5)


def test_an_s_lights_the_bars_a_5_does():
    from comicspec.segments import digits
    assert digits("S", 0, 0, "#000", "x") == digits("5", 0, 0, "#000", "x")


def test_digits_name_where_they_are_refused():
    from comicspec.segments import digits
    with pytest.raises(ValueError, match=r"^watch: time can't show 'X' in seven segments"):
        digits("1X", 0, 0, "#000", "watch: time")


@pytest.mark.parametrize("text, w, gap", [("8", 14, 6), ("88", 14, 6), ("1234", 30, 4)])
def test_digits_are_laid_out_as_wide_as_width_says(text, w, gap):
    from comicspec.segments import digits, width
    svg = digits(text, 200, 0, "#000", "x", w=w, h=50, slant=0, gap=gap)
    xs = [float(v) for v in re.findall(r"[ML](-?[\d.]+) ", svg)]
    assert max(xs) - min(xs) == pytest.approx(width(text, w, gap) + 3.6, abs=.2)   # the bars stand out t/2 each side
    assert (min(xs) + max(xs))/2 == pytest.approx(200, abs=.2)


def test_turno_is_lettered_as_a_digital_watch():
    from comicspec.market import turno
    assert "font-family=\"&#x27;Encode Sans Expanded&#x27;, Bangers, cursive\"" in turno()


@pytest.mark.parametrize("where, wanted", [
    ({"over": [{"type": "turno"}]}, True), ({"under": [{"type": "turno"}]}, True),
    ({"over": [{"type": "watch"}]}, True), ({"inset": {"over": [{"type": "watch"}]}}, True),
    ({"background": "market", "over": [{"type": "ticket"}]}, False), ({}, False)])
def test_a_page_loads_the_watch_lettering_only_when_a_prop_uses_it(where, wanted):
    from comicspec.spec import fonts_css
    spec = {"page": {"tiers": [{"h": 200, "panels": [{"w": 1}]}]}, "panels": [{"camera": [310, 230, 1], **where}]}
    assert ("Encode+Sans+Expanded" in fonts_css(spec)) == wanted


def _watch_bars(svg, opacity=None):
    """The seven-segment bars a watch draws in its digits' colour, #123456, at `opacity` or any."""
    op = re.escape(opacity) if opacity else '[^"]+'
    return re.findall(rf'<path d="[^"]+" fill="#123456" stroke="none"[^>]* opacity="{op}"', svg)


@pytest.mark.parametrize("time, lit", [("10:58", 2 + 6 + 5 + 7), ("3:45", 5 + 4 + 5), ("0:00", 6*3), ("23:59", 5 + 5 + 5 + 6)])
def test_a_watch_shows_its_time_in_seven_segments(time, lit):
    from comicspec.watch import watch
    svg = watch(time=time, digits="#123456")
    assert len(_watch_bars(svg, "1")) == lit and len(_watch_bars(svg)) == 4*7   # an hour under 10 shows a blank
    ET.fromstring(f"<svg>{svg}</svg>")


@pytest.mark.parametrize("kw, extra", [({"seconds": 50}, 2), ({"day": "SA"}, 2), ({"date": 30}, 2),
                                       ({"seconds": 0, "day": "SU", "date": 1}, 6)])
def test_a_watch_shows_seconds_day_and_date_only_when_given(kw, extra):
    from comicspec.watch import watch
    assert len(_watch_bars(watch(digits="#123456", **kw))) == (4 + extra)*7


def test_a_watch_marks_pm_and_letters_its_label_and_legends_on_request():
    from comicspec.watch import watch
    plain = watch(legends=False)
    assert ">PM<" not in plain and ">LIGHT<" not in plain and "<text" not in plain
    svg = watch(pm=True, label="A<B")
    assert ">PM<" in svg and ">LIGHT<" in svg and ">MODE<" in svg and ">A&lt;B<" in svg
    assert "Encode Sans Expanded" in svg


@pytest.mark.parametrize("kw, msg", [
    ({"time": "24:00"}, "time must be H:MM"), ({"time": "3:7"}, "time must be H:MM"), ({"time": "noon"}, "time must be H:MM"),
    ({"seconds": 60}, "seconds must be a whole number from 0 to 59"), ({"seconds": True}, "seconds must be"),
    ({"seconds": 1.5}, "seconds must be"), ({"date": 0}, "date must be a whole number from 1 to 31"),
    ({"date": 32}, "date must be"), ({"day": "SAT"}, "day must be at most two characters"),
    ({"day": "Mo"}, "day can't show 'Mo' in seven segments"), ({"w": 0}, "w must be a number above 0"),
    ({"w": math.inf}, "w must be a number above 0"), ({"w": math.nan}, "w must be a number above 0"),
    ({"w": "3"}, "w must be a number above 0"), ({"w": True}, "w must be a number above 0"),
    ({"time": 225}, 'time must be H:MM or HH:MM, from 0:00 to 23:59, not 225; quote it in YAML, as time: "3:45"')])
def test_a_watch_refuses_what_it_cant_show(kw, msg):
    from comicspec.watch import watch
    with pytest.raises(ValueError, match=rf"^watch: {re.escape(msg)}"):
        watch(**kw)


@pytest.mark.parametrize("face", ["digital", "roman"])
def test_a_watch_letters_a_label_that_isnt_text_as_text(face):
    from comicspec.watch import watch
    assert ">5<" in watch(face=face, label=5)


@pytest.mark.parametrize("face", ["digital", "roman", "arabic"])
def test_a_watch_with_a_null_label_letters_nothing(face):
    from comicspec.watch import watch
    assert "None" not in watch(face=face, label=None) and watch(face=face, label=None) == watch(face=face)


@pytest.mark.parametrize("label, text", [(float("nan"), ">nan<"), (float("inf"), ">inf<"), (True, ">True<"),
                                         ("LIGHT", ">LIGHT<")])
def test_a_watch_letters_any_other_label_as_text(label, text):
    from comicspec.watch import watch
    assert text in watch(label=label)


def test_turno_with_a_null_label_letters_nothing():
    from comicspec.scenes import PROPS
    svg = PROPS["turno"](label=None)
    assert "None" not in svg and "<text" not in svg and svg == PROPS["turno"](label="")
    assert ">TURNO<" in PROPS["turno"]()


@pytest.mark.parametrize("label, text", [(float("nan"), ">nan<"), (float("inf"), ">inf<"), (True, ">True<"),
                                         ("SIGUIENTE", ">SIGUIENTE<")])
def test_turno_letters_any_other_label_as_text(label, text):
    from comicspec.scenes import PROPS
    assert text in PROPS["turno"](label=label)


def test_a_null_label_reaches_the_props_from_a_spec():
    from comicspec.spec import render
    spec = {"page": {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "panels": [{"camera": [310, 230, 1], "background": {"type": "plain"},
                        "under": [{"type": "watch", "label": None}, {"type": "turno", "label": None}]}]}
    assert "None" not in render(spec)[0]


def test_a_watch_hints_at_quoting_only_a_time_yaml_read_as_a_number():
    from comicspec.watch import watch
    with pytest.raises(ValueError) as e:
        watch(time="3:7")
    assert "quote" not in str(e.value)


def _numerals(svg):
    return re.findall(r'text-anchor="middle"[^>]*>([^<]+)</text>', svg)


@pytest.mark.parametrize("face, names, font", [
    ("roman", ["XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI"], "Fraunces"),
    ("arabic", ["12"] + [str(n) for n in range(1, 12)], "Encode Sans Expanded")])
def test_an_analogue_watch_numbers_its_dial_by_its_face(face, names, font):
    from comicspec.watch import watch
    svg = watch(face=face)
    assert _numerals(svg) == names and font in svg and "#123456" not in svg
    ET.fromstring(f"<svg>{svg}</svg>")


def _hand_tips(svg, x=310, y=230):
    """Where each sword hand points, as screen degrees clockwise from twelve, read from its tip (the third point)."""
    tips = re.findall(r'<path d="M[^ ]+ [^ ]+ L[^ ]+ [^ ]+ L([-\d.]+) ([-\d.]+) L[^"]+Z" fill="#', svg)
    return [math.degrees(math.atan2(float(tx) - x, y - float(ty))) % 360 for tx, ty in tips]


@pytest.mark.parametrize("time, seconds, hour, minute", [
    ("3:00", None, 90, 0), ("12:30", None, 15, 180), ("21:45", None, 292.5, 270), ("6:00", 30, 180.25, 3)])
def test_an_analogue_watch_points_its_hands_at_the_time(time, seconds, hour, minute):
    from comicspec.watch import watch
    assert _hand_tips(watch(face="arabic", time=time, seconds=seconds)) == pytest.approx([hour, minute], abs=.5)


def test_an_analogue_watch_draws_a_seconds_hand_only_when_given_seconds():
    from comicspec.watch import watch, SECONDS_HAND
    assert f'stroke="{SECONDS_HAND}"' not in watch(face="roman")
    assert all(f'stroke="{SECONDS_HAND}"' in watch(face="roman", seconds=s) for s in (0, 15))


def test_an_analogue_watch_takes_its_own_colours_and_letters_its_label():
    from comicspec.watch import watch
    svg = watch(face="roman", case="#111111", strap="#222222", dial="#333333", label="A<B")
    assert all(f'fill="{c}"' in svg for c in ("#111111", "#222222", "#333333")) and ">A&lt;B<" in svg


@pytest.mark.parametrize("kw, msg", [
    ({"face": "sundial"}, "face must be digital, roman or arabic"),
    ({"face": "roman", "day": "SA"}, "day is for a digital face only, not a roman one"),
    ({"face": "arabic", "pm": False}, "pm is for a digital face only"),
    ({"face": "arabic", "legends": True}, "legends is for a digital face only"),
    ({"face": "roman", "lcd": "#fff"}, "lcd is for a digital face only"),
    ({"face": "roman", "seconds": 60}, "seconds must be a whole number from 0 to 59"),
    ({"face": "roman", "time": "25:00"}, "time must be H:MM"),
    ({"dial": "#fff"}, "dial is for a roman or arabic face only")])
def test_a_watch_keeps_each_faces_keys_to_it(kw, msg):
    from comicspec.watch import watch
    with pytest.raises(ValueError, match=rf"^watch: {re.escape(msg)}"):
        watch(**kw)


def _ys(markup: str) -> list[float]:
    """Every y a watch's paths and text are drawn at."""
    paths = [float(y) for d in re.findall(r' d="([^"]+)"', markup) for y in re.findall(r"[ML]-?[\d.]+ (-?[\d.]+)", d)]
    return paths + [float(y) for y in re.findall(r'matrix\([^)]* (-?[\d.]+)\)', markup)]


@pytest.mark.parametrize("face", ["roman", "arabic"])
def test_a_watch_with_no_melt_draws_as_it_always_has(face):
    from comicspec.watch import watch
    rigid = watch(face=face, seconds=20, label="ACME")
    assert watch(face=face, seconds=20, label="ACME", melt=0) == rigid
    assert watch(face=face, seconds=20, label="ACME", melt=None) == rigid   # null is no melt
    assert watch(melt=0) == watch() and watch(melt=None) == watch()         # a digital face takes none, too
    assert "<circle" in rigid and "matrix(" not in rigid


def _parts(markup: str) -> list[tuple[tuple[str | None, ...], str | None, tuple[float, float, float, float]]]:
    """Each element a watch draws: its inks (fill, stroke, width, opacity), its text and its box."""
    import xml.etree.ElementTree as ET
    out = []
    for e in ET.fromstring(f"<svg>{markup}</svg>"):
        g = lambda k: float(e.get(k, 0))
        if e.tag == "rect":
            box = (g("x"), g("y"), g("x") + g("width"), g("y") + g("height"))
        elif e.tag == "circle":
            box = (g("cx") - g("r"), g("cy") - g("r"), g("cx") + g("r"), g("cy") + g("r"))
        elif e.tag == "text" and e.get("transform"):
            a, b, c, d, x, y = (float(v) for v in e.get("transform")[7:-1].split())
            assert (a, b, c, d) == pytest.approx((1, 0, 0, 1), abs=1e-6)   # an unbent surface turns no text
            box = (x, y, x, y)
        elif e.tag == "text":
            box = (g("x"), g("y"), g("x"), g("y"))
        else:
            steps = re.findall(r"([MLH]) ?(-?[\d.]+)(?: (-?[\d.]+))?", e.get("d"))
            xs = [float(v) for _, v, _ in steps]
            ys = [float(v) for cmd, _, v in steps if cmd != "H"]
            box = (min(xs), min(ys), max(xs), max(ys))
        inks = (e.get("fill"), e.get("stroke"), e.get("stroke-width"), e.get("opacity"))
        out.append((inks, e.text, box))
    return out


@pytest.mark.parametrize("bare", [False, True])
@pytest.mark.parametrize("face, seconds, label", [("roman", 35, "SOFT"), ("arabic", None, ""), ("arabic", 0, "A")])
def test_a_soft_watch_that_hasnt_melted_is_the_rigid_one_part_for_part(face, seconds, label, bare):
    from comicspec.watch import ANALOGUE, _analogue, _soft
    c = ANALOGUE[face]
    args = (300, 200, 200, 10, 10, seconds, label, face, c["case"], c["strap"], c["dial"], bare)
    rigid, soft = _parts(_analogue(*args)), _parts(_soft(*args, 0.0, None))
    assert len(rigid) == len(soft)
    for (inks, text, box), (inks2, text2, box2) in zip(rigid, soft):
        assert (inks[0] or "none", inks[1], float(inks[2] or 0), inks[3]) == (inks2[0] or "none", inks2[1], float(inks2[2] or 0), inks2[3])
        assert text == text2
        assert box2 == pytest.approx(box, abs=.35)   # a circle sampled every 2 degrees falls a hair short


@pytest.mark.parametrize("melt", [.01, .5, 1])
@pytest.mark.parametrize("over", [None, -10000, 80, 200, 330, 900, 2000, 10000])
def test_a_melting_watchs_text_is_never_flattened_or_turned_inside_out(melt, over):
    from comicspec.watch import watch
    soft = watch(y=200, w=200, face="roman", label="SOFT", melt=melt, over=over)
    assert "nan" not in soft and "inf" not in soft
    for m in re.findall(r"matrix\(([^)]*)\)", soft):
        a, b, c, d, _, _ = (float(v) for v in m.split())
        assert math.isfinite(a*d - b*c) and a*d - b*c > .15


@pytest.mark.parametrize("face", ["roman", "arabic"])
def test_a_melting_watch_runs_further_the_more_it_melts_and_its_top_holds(face):
    from comicspec.watch import watch
    foot = lambda melt: max(_ys(watch(y=200, w=200, face=face, strap=False, melt=melt)))
    assert 200 + 84 < foot(.3) < foot(.6) < foot(1)                # the rigid case's foot is at y + 84
    assert foot(1) > 200 + 84 + 100
    for strap in (None, False):                                    # the top stays where it hangs, strap or none
        top = lambda melt: min(_ys(watch(y=200, w=200, face=face, strap=strap, melt=melt)))
        assert top(1) == pytest.approx(top(.3), abs=.05) == pytest.approx(200 - (84 if strap is False else 124), abs=.2)


def test_the_top_third_of_a_melting_watch_is_as_the_rigid_one():
    from comicspec.watch import watch
    soft = watch(y=200, w=200, face="roman", melt=1)
    twelve = re.search(r'matrix\(([^)]*)\)[^>]*>XII<', soft)[1].split()
    assert [float(v) for v in twelve[:4]] == [1, 0, 0, 1]          # neither turned nor stretched
    rigid = re.search(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*>XII<', watch(y=200, w=200, face="roman"))
    assert twelve[4:] == [rigid[1], rigid[2]]


def test_a_melting_watch_bends_every_part_and_keeps_its_numerals_as_text():
    from comicspec.watch import watch
    soft = watch(face="roman", time="10:10", seconds=35, label="SOFT", melt=.6)
    assert "<circle" not in soft and "<rect" not in soft          # outlines, sampled and bent
    assert soft.count("<text") == 13 and soft.count("matrix(") == 13   # twelve numerals and the label
    for name in ("XII", "IIII", "SOFT"):
        assert f">{name}</text>" in soft
    assert soft.count('stroke="#B83A2E"') == 1                    # the seconds hand, a bent line
    assert "nan" not in soft and "inf" not in soft
    assert watch(face="roman", melt=.6).count("<path") == soft.count("<path") - 1   # and none without seconds


def test_a_melting_watch_shows_its_side_under_it_and_light_on_its_rim():
    from comicspec.geometry import shade
    from comicspec.watch import watch
    soft, rigid = watch(face="roman", melt=.6), watch(face="roman")
    assert f'fill="{shade(shade("#C9A84A"))}"' in soft and f'fill="{shade(shade("#C9A84A"))}"' not in rigid
    assert soft.count('stroke="#FFFFFF"') == 1 and 'opacity="0.06"' in soft   # the light, and the shade pooled below
    assert f'fill="{shade(shade("#112233"))}"' in watch(face="roman", melt=.6, case="#112233")   # in its own case's colour


def test_the_lower_numerals_slide_loose_and_turn():
    from comicspec.watch import watch
    six = lambda melt: [float(v) for v in re.search(r'matrix\(([^)]*)\)[^>]*>VI<', watch(y=200, w=200, face="roman", melt=melt))[1].split()]
    assert six(1)[5] > six(.6)[5] > six(.3)[5] > 200 + 46          # it starts 46 below the centre
    assert six(1)[1] != 0 and abs(six(1)[1]) > abs(six(.3)[1])     # turned, and more the further it has melted
    three = [float(v) for v in re.search(r'matrix\(([^)]*)\)[^>]*>III<', watch(y=200, w=200, face="roman", melt=1))[1].split()]
    assert three[1] == pytest.approx(0, abs=.02)                   # one level with the centre keeps its footing


def test_a_melting_watchs_hands_reach_their_marks_and_only_their_ends_go_limp():
    from comicspec.watch import _limp, watch
    _, mid = _limp((0, 0), 90, 100, 2, 1, 10)
    assert all(y == pytest.approx(0, abs=.01) for _, y in mid[:11])   # straight for three fifths of its length
    assert mid[-1][1] > 5                                             # and its end turned down
    limp, straight = (watch(face="roman", time="9:15", melt=1, hands=h) for h in ("limp", "straight"))
    assert limp != straight and watch(face="roman", time="9:15", melt=1) == limp   # limp unless told otherwise
    assert limp.count("<path") == straight.count("<path")
    long = watch(y=200, w=200, face="roman", time="6:30", melt=1, hands="straight")   # both hands hang to the six
    minute = re.findall(r' d="([^"]+)"', long.split("</text>")[-1])[1]                 # after the hour hand's path
    assert max(float(y) for y in re.findall(r"[ML]-?[\d.]+ (-?[\d.]+)", minute)) > 200 + 2*27 + 15   # past a rigid hand's 27 units


def test_a_limp_hand_droops_towards_six_from_either_side():
    from comicspec.watch import _limp
    tip = lambda droop: _limp((0, 0), 90, 100, 2, droop, 10)[1][-1]
    assert tip(0) == pytest.approx((100, 0), abs=.01)              # a straight hand at three o'clock
    assert 0 < tip(.45)[1] < tip(.9)[1] and tip(.9)[0] < tip(.45)[0] < 100   # drooping towards six
    assert _limp((0, 0), 270, 100, 2, .9, 10)[1][-1] == pytest.approx((-tip(.9)[0], tip(.9)[1]), abs=.01)   # and from nine, the other way round
    assert _limp((0, 0), 180, 100, 2, 1, 10)[1][-1] == pytest.approx((0, 100), abs=.01)   # one at six already hangs
    outline, _ = _limp((0, 0), 90, 100, 2, 0, 10)
    assert outline[0] == pytest.approx((-10, 0), abs=.01) and max(abs(y) for _, y in outline) == pytest.approx(2, abs=.2)


@pytest.mark.parametrize("face", ["roman", "arabic"])
def test_a_watch_with_no_strap_is_a_bare_case(face):
    from comicspec.watch import watch
    whole, bare = watch(face=face), watch(face=face, strap=False)
    assert whole.count("<rect") == 5 and "<rect" not in bare       # four lugs and a crown
    assert whole.count("<path") - bare.count("<path") == 2 and bare in whole   # the two halves of the strap
    assert watch(face=face, strap=True) == whole == watch(face=face, strap=None)
    soft = watch(face=face, strap=False, melt=.5)
    assert watch(face=face, melt=.5).count("<path") - soft.count("<path") == 7


def test_a_melting_watchs_outline_doesnt_step_where_it_turns_the_edge():
    from comicspec.watch import _melting
    bend = _melting(.8, 300, 200, 90, 245)
    for px in (215, 260, 340, 390):                               # either side of the edge, a hair apart
        ys = [200 + k*.01 for k in range(0, 12000)]
        pts = [bend((px, v)) for v in ys]
        assert max(abs(b[0] - a[0]) for a, b in zip(pts, pts[1:])) < .05
        assert all(b[1] >= a[1] for a, b in zip(pts, pts[1:]))    # and nothing folds back on itself


def test_a_melting_watch_lies_across_an_edge():
    from comicspec.watch import watch
    free = _ys(watch(y=200, w=200, face="arabic", strap=False, melt=1))
    over = watch(y=200, w=200, face="arabic", strap=False, melt=1, over=230)
    lain = _ys(over)[:-2]                                         # all but the crease's two ends
    assert min(lain) == pytest.approx(230 - .34*(230 - min(free)), abs=.2)   # on the top: squeezed towards the edge
    assert max(lain) == pytest.approx(max(free), abs=.2)          # what hangs, hangs as far as it would have
    assert 'opacity=".2"' in over and 'opacity=".45"' in over     # its shadow on the front, and the crease
    clear = watch(y=200, w=200, face="arabic", strap=False, melt=1, over=900)   # an edge below it all: the whole watch lies on the top, and nothing hangs
    assert 'opacity=".2"' not in clear and 'opacity=".45"' not in clear


@pytest.mark.parametrize("kw, msg", [
    *[({"face": "roman", "melt": bad}, f"melt must be a number from 0 to 1, not {bad!r}")
      for bad in (float("nan"), float("inf"), True, False, "0.5", -.1, 1.1, [1])],
    *[({"face": "roman", "melt": .5, "over": bad}, f"over must be a number from -10000 to 10000, not {bad!r}")
      for bad in (float("nan"), float("inf"), -float("inf"), True, "260", 1e9, [260])],
    ({"melt": .5}, "melt is for a roman or arabic face only, not a digital one"),
    ({"strap": False}, "strap: false is for a roman or arabic face only; a digital face keeps its strap"),
    *[({"face": "roman", "melt": .5, "hands": bad}, f"hands must be limp or straight, not {bad!r}")
      for bad in (float("nan"), float("inf"), True, 3, "bent", ["limp"])],
    ({"face": "roman", "hands": "straight"}, "hands is how a melting watch's hands are drawn; give a melt above 0 too"),
    ({"hands": "limp"}, "hands is how a melting watch's hands are drawn; give a melt above 0 too"),
    ({"strap": False, "melt": None}, "strap: false is for a roman or arabic face only"),
    *[({"face": face, "strap": bad}, f"strap must be a colour, or false for no strap, not {bad!r}")
      for face in ("digital", "roman") for bad in (float("nan"), float("inf"), 3, ["#222222"])],
    ({"face": "roman", "over": 260}, "over is the edge a melting watch lies across; give a melt above 0 too"),
    ({"face": "roman", "melt": 0, "over": 260}, "over is the edge a melting watch lies across; give a melt above 0 too"),
    ({"over": 260}, "over is the edge a melting watch lies across; give a melt above 0 too")])
def test_a_watch_refuses_a_melt_it_cant_draw(kw, msg):
    from comicspec.watch import watch
    with pytest.raises(ValueError, match=rf"^watch: {re.escape(msg)}"):
        watch(**kw)


def test_turno_widens_for_a_long_label():
    import re
    from comicspec.market import turno
    width = lambda svg: float(re.search(r'<rect x="[^"]+" y="[^"]+" width="([\d.]+)"', svg)[1])
    assert width(turno()) == 84 and width(turno(label="SIGUIENTE TURNO")) >= 24 + 12*15
    assert width(turno(number="0123456789")) >= 24 + 20*10 - 6


@pytest.mark.parametrize("n", [1, 4, 12])
def test_hams_hang_n_hams(n):
    from comicspec.market import hams
    assert hams(n=n).count('fill="#9A4A32"') == n


@pytest.mark.parametrize("n", [0, -1, 13, 2.5, True])
def test_hams_refuse_a_count_out_of_range(n):
    from comicspec.market import hams
    with pytest.raises(ValueError, match="hams: n must be a whole number from 1 to 12"):
        hams(n=n)


def test_a_ticket_turns_by_rot():
    from comicspec.market import ticket
    assert 'rotate(-8.0 250.0 266.0)' in ticket(rot=-8) and "<g" not in ticket(rot=0)


def test_a_stall_shows_its_sign_and_produce_and_meat_stand_where_told():
    from comicspec.market import meat, produce, stall
    assert ">FRUTAS<" in stall(sign="FRUTAS") and "<text" not in stall() and "<text" not in stall(sign="")
    assert '<rect x="102.0" y="282.0" width="46.0"' in produce(x=100, kinds=["oranges"])
    assert 'width="300.0" height="48.0"' in meat(w=300)


@pytest.mark.parametrize("name", ["produce", "meat", "tequenos"])
def test_a_scaled_stall_prop_grows_about_its_anchor_with_even_lines(name):
    import re
    from comicspec.scenes import PROPS
    plain, big = PROPS[name](), PROPS[name](s=2)
    assert PROPS[name](s=1) == plain
    x, y = {"produce": (400, 300), "meat": (470, 300), "tequenos": (520, 300)}[name]   # where each stands
    assert big.startswith(f'<g transform="translate({x}.0 {y}.0) scale(2) translate(-{x}.0 -{y}.0)">')
    assert PROPS[name](s=1.25).startswith(f'<g transform="translate({x}.0 {y}.0) scale(1.25) ')
    assert PROPS[name](s=.01).startswith(f'<g transform="translate({x}.0 {y}.0) scale(0.01) ')
    widths = lambda svg: [float(w) for w in re.findall(r'stroke="#1E1A16"[^>]*?stroke-width="([\d.]+)"', svg)]
    assert widths(big) and widths(big) == pytest.approx([w/2 for w in widths(plain)], abs=.01)


@pytest.mark.parametrize("s", [0, -1, 4.5, True, "big"])
def test_a_stall_prop_refuses_a_scale_out_of_range(s):
    from comicspec.market import tequenos
    with pytest.raises(ValueError, match="tequenos: s must be a number above 0 and at most 4"):
        tequenos(s=s)


def test_tequenos_leave_the_sauce_off_on_request():
    from comicspec.market import tequenos
    sauce = 'fill="#F2B8A0"'
    assert tequenos().count(sauce) == 1 and sauce not in tequenos(sauce=False)
    assert tequenos(sauce=False).count('fill="#E3A84A"') == 7   # the sticks and the plate stay
    assert tequenos(sauce=False).count('fill="#F4F1EC"') == 1


def test_tequenos_draw_one_stick_each():
    from comicspec.market import tequenos
    for n in (1, 7, 20):
        assert tequenos(n=n).count('fill="#E3A84A"') == n


def test_bedroom_night_and_day_differ():
    from comicspec.scenes import BACKGROUNDS
    assert BACKGROUNDS["bedroom"](night=True) != BACKGROUNDS["bedroom"](night=False)


@pytest.mark.parametrize("name, kw", [("duvet", {}), ("phone", {"glow": True}), ("suitcase", {"handle": False}),
                                      ("sign", {"lines": ["A & B", "2027"]})])
def test_new_props_render(name, kw):
    from comicspec.scenes import PROPS
    ET.fromstring(f"<svg>{PROPS[name](**kw)}</svg>")


def test_sign_widens_to_its_longest_line():
    from comicspec.scenes import PROPS
    board = lambda svg: next(r for r in ET.fromstring(f"<svg>{svg}</svg>").iter("rect"))
    assert float(board(PROPS["sign"](lines=["HI"], w=100)).get("width")) == 100
    assert float(board(PROPS["sign"](lines=["A MUCH LONGER LINE OF TEXT"], w=100)).get("width")) > 150


@pytest.mark.parametrize("font, family", [("bangers", "Bangers"), ("atkinson", "Atkinson Hyperlegible Next"),
                                          ("encode", "Encode Sans Expanded")])
def test_a_sign_is_lettered_in_the_font_it_names(font, family):
    from comicspec.scenes import PROPS
    text = next(ET.fromstring(f"<svg>{PROPS['sign'](lines=['Hi'], font=font)}</svg>").iter("text"))
    assert family in text.get("font-family")


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), True, None, "comic"])
def test_a_sign_refuses_a_font_it_has_not(bad):
    from comicspec.scenes import PROPS
    with pytest.raises(ValueError, match=f"sign: font must be one of bangers, atkinson, encode, not {re.escape(repr(bad))}"):
        PROPS["sign"](font=bad)


def test_a_page_loads_the_font_its_signs_are_lettered_in():
    from comicspec.spec import CHAT_CSS, WATCH_CSS, fonts_css
    page = lambda font: {"page": {"tiers": [{"h": 100, "panels": [{"w": 1}]}]},   # noqa: E731
                         "panels": [{"inset": {"over": [{"type": "sign", "font": font}]}}]}
    assert CHAT_CSS in fonts_css(page("atkinson")) and WATCH_CSS not in fonts_css(page("atkinson"))
    assert WATCH_CSS in fonts_css(page("encode")) and CHAT_CSS not in fonts_css(page("encode"))
    assert CHAT_CSS not in fonts_css(page("bangers")) and WATCH_CSS not in fonts_css(page("bangers"))
    layered = {"page": {"tiers": [{"h": 100, "panels": [{"w": 1}]}],
                        "layers": {"board": {"z": 5, "items": [{"type": "sign", "font": "encode"}]}}},
               "panels": [{}]}
    assert WATCH_CSS in fonts_css(layered)   # a sign in a page layer counts too


def test_suitcase_stands_on_the_ground():
    from comicspec.scenes import PROPS, GROUND
    wheels = [e for e in ET.fromstring(f"<svg>{PROPS['suitcase']()}</svg>").iter("circle")]
    assert all(float(c.get("cy")) + float(c.get("r")) == pytest.approx(GROUND, abs=1) for c in wheels)


@pytest.mark.parametrize("which", ["A", "B"])
def test_a_phone_is_held_in_the_named_hand(which):
    pose = dict(yaw=0, armA=(60, 60), armB=(-30, 0))  # arm A ends right of arm B
    hands = sorted(float(c.get("cx")) for c in ET.fromstring(f"<svg>{figure(**pose, hands='round')}</svg>").iter("circle")
                   if c.get("r") == "5.5")
    held = ET.fromstring(f"<svg>{figure(**pose, hold=('phone', which))}</svg>")
    screen = next(r for r in held.iter("rect") if r.get("fill") == "#9FD3F0")
    assert abs(float(screen.get("x")) + 3.2 - (hands[-1] if which == "A" else hands[0])) < 1


def test_every_font_the_pages_load_is_vendored_with_its_licence():
    from comicspec.spec import FONTS_CSS, COMIC_CSS, CHAT_CSS, WATCH_CSS
    fonts = Path(__file__).parent.parent / "fonts"
    vendored = {"bangers": ["Bangers-Regular.ttf"],
                "fraunces": ["Fraunces[SOFT,WONK,opsz,wght].ttf", "Fraunces-Italic[SOFT,WONK,opsz,wght].ttf"],
                "kalam": ["Kalam-Regular.ttf", "Kalam-Bold.ttf"],
                "comicneue": ["ComicNeue-Bold.ttf", "ComicNeue-BoldItalic.ttf"],
                "atkinsonhyperlegiblenext": ["AtkinsonHyperlegibleNext[wght].ttf", "AtkinsonHyperlegibleNext-Italic[wght].ttf"],
                "encodesansexpanded": ["EncodeSansExpanded-Regular.ttf", "EncodeSansExpanded-Bold.ttf"]}
    css = FONTS_CSS + COMIC_CSS + CHAT_CSS + WATCH_CSS
    families = re.findall(r"family=([A-Za-z+]+)", css)
    assert sorted(f.replace("+", "").lower() for f in families) == sorted(vendored), css
    for fam, files in vendored.items():
        for name in files:
            assert (fonts / fam / name).is_file(), f"{fam}: no {name}"
        assert (fonts / fam / "OFL.txt").read_text().startswith("Copyright"), f"no licence for {fam}"


def _comic_spec(page_font=None, panel_font=None, balloon_font=None):
    b = {"text": "hola", "at": [0.5, 0.3]}
    if balloon_font: b["font"] = balloon_font
    panel = {"camera": [310, 250, 1], "background": "none", "balloons": [b]}
    if panel_font: panel["font"] = panel_font
    page = {"width": 400, "tiers": [{"h": 200, "panels": [{"w": 1}]}]}
    if page_font: page["font"] = page_font
    return {"page": page, "panels": [panel]}


@pytest.mark.parametrize("fonts, family", [
    ({}, "Kalam"),
    ({"page_font": "comic"}, "Comic Neue"),
    ({"panel_font": "comic"}, "Comic Neue"),
    ({"page_font": "comic", "panel_font": "kalam"}, "Kalam"),
    ({"panel_font": "kalam", "balloon_font": "comic"}, "Comic Neue"),
])
def test_balloon_font_comes_from_balloon_then_panel_then_page(fonts, family):
    svg = to_svg(_comic_spec(**fonts))
    assert re.findall(r'font-family="([^,"]+), cursive" font-weight="700"', svg) == [family]


def test_comic_neue_is_loaded_only_by_pages_that_use_it():
    assert "Comic+Neue" not in to_svg(_comic_spec())
    assert "Comic+Neue" in to_svg(_comic_spec(balloon_font="comic"))
    assert "Comic+Neue" in to_html(_comic_spec(page_font="comic"))


def test_an_unknown_lettering_font_is_an_error():
    with pytest.raises(ValueError, match="kalam, comic"):
        to_svg(_comic_spec(page_font="papyrus"))


def _crosses(tail):
    """Do the two edges of a tail path (M b1 Q c1 tip Q c2 b2 Z) cross each other?"""
    v = [float(n) for n in re.findall(r"-?[\d.]+", tail)]
    b1, c1, tip, c2, b2 = v[0:2], v[2:4], v[4:6], v[6:8], v[8:10]
    def q(p0, c, p1, t): return [(1-t)**2*a + 2*(1-t)*t*b + t*t*e for a, b, e in zip(p0, c, p1)]
    def side(p, q_, r): return (q_[0]-p[0])*(r[1]-p[1]) - (q_[1]-p[1])*(r[0]-p[0])
    e1 = [q(b1, c1, tip, i/40) for i in range(41)]
    e2 = [q(tip, c2, b2, i/40) for i in range(41)]
    return any(side(e1[i], e1[i+1], e2[j]) * side(e1[i], e1[i+1], e2[j+1]) < 0
               and side(e2[j], e2[j+1], e1[i]) * side(e2[j], e2[j+1], e1[i+1]) < 0
               for i in range(40) for j in range(40))


@pytest.mark.parametrize("deg", range(0, 360, 15))
def test_a_tail_never_twists_whichever_way_it_points(deg):
    a = math.radians(deg)
    b = balloon("Did anything change?", 300, 200, 130, target=(300 + 160*math.cos(a), 200 + 160*math.sin(a)))
    assert not _crosses(b["shapes"][1])


WIDE = "Comic *Neue*. Open source, inspirada en Comic Sans."   # one line at 480 px: a flat balloon


@pytest.mark.parametrize("dist", [200, 260, 320])
@pytest.mark.parametrize("deg", [5, 8, 11, 14, 185, 188, 191, 194])
def test_a_wide_one_line_balloon_aimed_nearly_sideways_has_an_untwisted_tail(deg, dist):
    a = math.radians(deg)
    b = balloon(WIDE, 300, 200, 480, target=(300 + dist*math.cos(a), 200 + dist*math.sin(a)))
    assert not _crosses(b["shapes"][1])


def test_a_tail_base_sits_inside_its_balloon():
    for deg in range(0, 360, 10):
        a = math.radians(deg)
        b = balloon(WIDE, 300, 200, 480, target=(300 + 300*math.cos(a), 200 + 300*math.sin(a)))
        rx, ry = [float(n) for n in re.findall(r"A([\d.]+) ([\d.]+)", b["shapes"][0])[0]]
        v = [float(n) for n in re.findall(r"-?[\d.]+", b["shapes"][1])]
        for x, y in (v[0:2], v[8:10]):
            assert ((x-300)/rx)**2 + ((y-200)/ry)**2 < .97   # under the fill, clear of the outline


@pytest.mark.parametrize("target", [(300, 200), (310, 205), (250, 190)])
def test_a_tail_aimed_inside_its_balloon_stays_under_the_fill(target):
    b = balloon(WIDE, 300, 200, 480, target=target)
    rx, ry = [float(n) for n in re.findall(r"A([\d.]+) ([\d.]+)", b["shapes"][0])[0]]
    v = [float(n) for n in re.findall(r"-?[\d.]+", b["shapes"][1])]
    for x, y in (v[0:2], v[4:6], v[8:10]):   # base, tip, base
        assert ((x-300)/rx)**2 + ((y-200)/ry)**2 < 1


def test_a_tail_whose_tip_is_on_the_outline_is_drawn():
    assert len(balloon("Hola.", 300, 200, 130, target=(500, 260), tail=0)["shapes"]) == 2   # tip = the outline point


def test_a_dashed_balloon_draws_every_fill_over_every_stroke():
    out = letter(balloon("Pssst, over here.", 300, 200, 480, target=(560, 230), kind="dashed"))
    dashed = [m.start() for m in re.finditer(r"stroke-dasharray", out)]
    plain = [m.start() for m in re.finditer(r'<path d="[^"]*" fill="#fff"></path>', out)]
    assert len(dashed) == len(plain) == 2 and max(dashed) < min(plain)


# ---------------- character sheets ----------------
from comicspec.sheet import sheet_spec, TURNAROUND  # noqa: E402
from comicspec.moods import MOODS  # noqa: E402
from comicspec.cli import main as cli_main  # noqa: E402

LOOK = {"hairstyle": "long", "hair": "#6B3A22", "top": "#C0453A"}


def test_a_sheet_has_a_card_a_turnaround_and_a_row_of_expressions():
    spec = sheet_spec("ana", LOOK)
    tiers = spec["page"]["tiers"]
    assert [len(t["panels"]) for t in tiers] == [2, len(TURNAROUND), len(MOODS)]
    assert len(spec["panels"]) == 2 + len(TURNAROUND) + len(MOODS)
    turns = spec["panels"][2:2 + len(TURNAROUND)]
    assert [p["figures"][0]["yaw"] for p in turns] == [-90, -45, 0, 45, 90, 180]
    to_svg(spec)   # and it renders


def test_the_card_takes_its_name_and_pose_from_the_cast_file():
    spec = sheet_spec("lucia", {**LOOK, "card": {"name": "Lucía", "blurb": "Speaks Spanish.", "pose": {"yaw": -40, "eyes": "happy"}}})
    texts = [c["text"] for c in spec["panels"][1]["captions"]]
    assert texts == ["Lucía", "Speaks Spanish."]
    assert spec["cast"]["hero"]["yaw"] == -40 and spec["cast"]["hero"]["eyes"] == "happy"
    assert spec["cast"]["rest"].get("eyes") is None   # the pose is the card's only
    assert sheet_spec("lucia", LOOK)["title"] == "Lucia"


def test_an_unknown_card_key_is_refused():
    with pytest.raises(ValueError, match="card has no colour: use name, blurb"):
        sheet_spec("ana", {**LOOK, "card": {"colour": "red"}})


def test_a_child_is_framed_closer_than_an_adult():
    adult, child = sheet_spec("a", LOOK), sheet_spec("c", {**LOOK, "s": 0.72, "ground": 425})
    for i in (0, 2, 2 + len(TURNAROUND)):   # the card, a turnaround panel, an expression panel
        assert child["panels"][i]["camera"][2] > adult["panels"][i]["camera"][2] * 1.3


def test_a_card_block_does_not_change_a_strip_that_uses_the_cast_file(tmp_path):
    (tmp_path / "cast").mkdir()
    spec = ("page: {width: 400, tiers: [{h: 300, panels: [{w: 1}]}]}\n"
            "cast: {ana: {from: ana, x: 310, y: 330}}\n"
            "panels: [{camera: [310, 250, 1], figures: [{who: ana}]}]\n")
    (tmp_path / "strip.yaml").write_text(spec)
    (tmp_path / "cast" / "ana.yaml").write_text(yaml.safe_dump(LOOK))
    plain = to_svg(load(tmp_path / "strip.yaml"))
    (tmp_path / "cast" / "ana.yaml").write_text(yaml.safe_dump({**LOOK, "card": {"pose": {"yaw": 90, "s": 2}}}))
    assert to_svg(load(tmp_path / "strip.yaml")) == plain


def test_the_sheet_command_writes_one_page_per_cast_file(tmp_path, capsys):
    for n in ("ana", "bo"):
        (tmp_path / f"{n}.yaml").write_text(yaml.safe_dump(LOOK))
    cli_main(["sheet", str(tmp_path / "ana.yaml"), str(tmp_path / "bo.yaml"), "-o", str(tmp_path / "out"), "--format", "svg"])
    assert sorted(p.name for p in (tmp_path / "out").iterdir()) == ["ana.svg", "bo.svg"]
    assert "Ana" in (tmp_path / "out" / "ana.svg").read_text()


def test_a_figure_never_receives_its_cast_files_card():
    from comicspec.spec import _pose
    pose = _pose({"ana": {**LOOK, "card": {"name": "Ana"}}}, {"who": "ana", "yaw": 30})
    assert "card" not in pose and pose["yaw"] == 30 and pose["hair"] == LOOK["hair"]


# ---------------- AI cast members ----------------
from comicspec.ai import ai_figure, ai_voice, DEVICES, STATES  # noqa: E402
from comicspec.figure import held  # noqa: E402

AI_SPEC = """page: {width: 600, tiers: [{h: 300, panels: [{w: 1}]}]}
cast:
  claudia: {kind: ai, mark: "#4F7FD9"}
  ana: {x: 300, y: 330, yaw: 55, armA: [70, 60], hold: [phone, A], screen: claudia}
panels:
  - camera: [310, 250, 1]
    figures: %s
    balloons: [{text: "Hola.", at: [0.5, 0.1], width: 100, speaker: claudia}]
"""


def _tail_tip(svg):
    tail = re.findall(r'<path d="(M[^"]*Q[^"]*Z)"', svg)[-1]   # the balloons are drawn last
    v = [float(n) for n in re.findall(r"-?[\d.]+", tail)]
    return v[4], v[5]


def _aims_at(svg, scene_point):
    """Does the tail point from the balloon's centre straight at this scene point (camera [310, 250, 1])?"""
    tip = _tail_tip(svg)
    target = (scene_point[0] - 310 + 300, scene_point[1] - 250 + 150)
    centre = (300, 30)   # the balloon's `at: [0.5, 0.1]` on a 600 x 300 panel
    a = math.atan2(tip[1] - centre[1], tip[0] - centre[0]) - math.atan2(target[1] - centre[1], target[0] - centre[0])
    return abs(a) < math.radians(2) and math.dist(tip, target) < math.dist(centre, target)


@pytest.mark.parametrize("device", DEVICES)
@pytest.mark.parametrize("state", STATES)
def test_an_ai_draws_on_every_device_in_every_state(device, state):
    svg = ai_figure(device=device, state=state, mark="#123456")
    assert "#123456" in svg


@pytest.mark.parametrize("key, value, allowed", [("device", "fridge", "phone, tablet, laptop"), ("state", "wrong", "idle, thinking")])
def test_an_ai_refuses_a_device_or_state_it_cannot_draw(key, value, allowed):
    with pytest.raises(ValueError, match=allowed):
        ai_figure(**{key: value})


@pytest.mark.parametrize("device", ["laptop", "ether"])
def test_a_tail_for_an_ai_aims_at_its_mark(device):
    fig = '[{who: claudia, device: %s, x: 380, y: 300}]' % device
    svg = to_svg(yaml.safe_load(AI_SPEC % fig))
    assert 'fill="#4F7FD9"' in svg and "#F6DCC0" not in svg   # drawn as a mark, with no skin anywhere
    assert _aims_at(svg, ai_voice({"device": device, "x": 380, "y": 300}))


def test_an_ai_on_someones_phone_shows_its_mark_and_takes_the_tail():
    svg = to_svg(yaml.safe_load(AI_SPEC % "[{who: ana}]"))
    assert 'fill="#4F7FD9"' in svg   # the mark on the phone's screen
    pose = {"x": 300, "y": 330, "yaw": 55, "armA": (70, 60), "hold": ("phone", "A")}
    assert _aims_at(svg, held(pose)) and not _aims_at(svg, mouth(pose))


def test_held_follows_the_hand_holding_the_phone():
    a = held({"x": 300, "y": 330, "armA": (70, 60), "hold": ("phone", "A")})
    b = held({"x": 300, "y": 330, "armA": (70, 60), "hold": ("phone", "A"), "lean": 20})
    up = held({"x": 300, "y": 330, "armA": (150, 0), "hold": ("phone", "A")})
    assert a != b and up[1] < a[1] - 20


def test_a_speaker_neither_drawn_nor_on_a_phone_is_an_error():
    with pytest.raises(ValueError, match="not in this panel"):
        to_svg(yaml.safe_load(AI_SPEC % "[]"))


def test_screen_must_name_an_ai():
    spec = yaml.safe_load(AI_SPEC % "[{who: ana, screen: ana}]")
    with pytest.raises(ValueError, match="not an AI cast member"):
        to_svg(spec)


def test_an_unknown_kind_is_an_error():
    spec = yaml.safe_load(AI_SPEC % "[{who: claudia, kind: robot}]")
    with pytest.raises(ValueError, match="kind must be ai"):
        to_svg(spec)


def test_an_ais_voice_is_its_mark_on_the_screen_above_the_surface():
    assert ai_voice({"device": "ether", "x": 310, "y": 200}) == (310, 200)
    for device in ("phone", "laptop", "monitor"):   # the device stands on y, its screen above
        x, y = ai_voice({"device": device, "x": 310, "y": 330, "s": 2})
        assert x == 310 and y < 330 - 2*25


# ---------------- chat balloons ----------------
def test_a_chat_balloon_keeps_its_case_in_a_sans_and_a_rounded_rectangle():
    b = balloon("Of course. Here is *your* summary.", 300, 200, 200, target=(420, 330), kind="chat")
    assert "Of course." in b["text"] and "OF COURSE" not in b["text"]
    assert b["family"] == "Atkinson Hyperlegible Next" and b["weight"] == 400
    assert b["shapes"][0].count(" A10 10 ") == 4   # four rounded corners, no oval
    assert len(b["shapes"]) == 2
    out = letter(b)
    assert 'font-family="Atkinson Hyperlegible Next, sans-serif" font-weight="400"' in out
    assert '<tspan font-style="italic" font-weight="700">your</tspan>' in out


def test_a_chat_balloon_with_no_one_to_point_at_has_no_tail():
    assert len(balloon("I checked twice.", 300, 200, 200, kind="chat")["shapes"]) == 1


def test_a_chat_tail_is_a_short_wedge_toward_the_target():
    b = balloon("Hola.", 300, 200, 200, target=(300, 400), kind="chat")
    pts = [float(n) for n in re.findall(r"-?[\d.]+", b["shapes"][1])]
    tip = (pts[2], pts[3])
    assert tip[0] == 300 and 200 < tip[1] < 400   # straight down, stopping short of the target


def test_the_chat_font_is_loaded_only_when_a_page_has_a_chat_balloon():
    from comicspec.spec import fonts_css
    page = {"page": {"tiers": []}, "panels": [{"balloons": [{"text": "Hi."}]}]}
    assert "Atkinson" not in fonts_css(page)
    page["panels"][0]["balloons"][0]["kind"] = "chat"
    assert "Atkinson+Hyperlegible+Next" in fonts_css(page)


def test_an_ai_sheet_has_a_card_four_states_and_every_device():
    spec = sheet_spec("claudia", {"kind": "ai", "mark": "#4F7FD9", "card": {"pose": {"device": "phone"}}})
    assert [len(t["panels"]) for t in spec["page"]["tiers"]] == [2, 4, len(DEVICES)]
    figs = [p["figures"][0] for p in spec["panels"][2:]]
    assert [f["state"] for f in figs[:4]] == list(STATES) and {f["device"] for f in figs[:4]} == {"ether"}
    assert [f["device"] for f in figs[4:]] == list(DEVICES)
    assert spec["cast"]["hero"]["device"] == "phone"
    svg = to_svg(spec)
    assert "#4F7FD9" in svg and "#F6DCC0" not in svg   # marks only, no body anywhere


def test_a_thinking_ai_has_a_spinner_and_no_other_state_does():
    for st in STATES:
        svg = ai_figure(state=st, mark="#F08A3C")
        assert ('class="spinner"' in svg) == (st == "thinking")
    svg = ai_figure(state="thinking", mark="#F08A3C")
    spin = re.search(r'<g class="spinner">(.*?)</g>', svg).group(1)
    opacities = [float(o) for o in re.findall(r'opacity="([\d.]+)"', spin)]
    assert len(opacities) == 8 and opacities == sorted(opacities, reverse=True)   # fading round the ring
    assert 'type="rotate"' in spin and "<script" not in svg


def _in_rounded_rect(pt, shape):
    """Is pt inside the chat balloon's rounded rectangle (corner radius 10), parsed from its path?"""
    v = [float(n) for n in re.findall(r"-?[\d.]+", shape)]
    x0, y0, x1, y1, r = v[0] - 10, v[1], v[8], v[17], 10   # M x0+r y0 H x1-r A r r 0 0 1 x1 y0+r V y1-r A r r 0 0 1 x1-r y1
    x, y = pt
    if not (x0 <= x <= x1 and y0 <= y <= y1):
        return False
    cx_, cy_ = min(max(x, x0 + r), x1 - r), min(max(y, y0 + r), y1 - r)
    return math.dist((x, y), (cx_, cy_)) <= r


@pytest.mark.parametrize("text", ["Hola.", "Of course. Here is your summary, with every figure checked twice."])
def test_a_chat_tails_base_stays_inside_the_rounded_rectangle_whichever_way_it_points(text):
    for deg in range(0, 360, 3):
        for dist in (120, 260):
            a = math.radians(deg)
            b = balloon(text, 300, 200, 220, target=(300 + dist*math.cos(a), 200 + dist*math.sin(a)), kind="chat")
            v = [float(n) for n in re.findall(r"-?[\d.]+", b["shapes"][1])]
            for pt in ((v[0], v[1]), (v[4], v[5])):
                assert _in_rounded_rect(pt, b["shapes"][0]), (deg, dist, pt)


def test_the_spinner_stops_within_five_seconds():
    spin = re.search(r"<animateTransform[^>]*>", ai_figure(state="thinking")).group(0)
    dur = float(re.search(r'dur="([\d.]+)s"', spin).group(1))
    count = re.search(r'repeatCount="([^"]+)"', spin).group(1)
    assert count != "indefinite" and dur*float(count) < 5


def test_an_ai_refuses_a_persons_keys():
    for key, value in (("ground", 425), ("yaw", 90), ("degrade", .5)):
        with pytest.raises(ValueError, match=f"has no {key}"):
            ai_figure(**{key: value})


def test_screen_on_a_figure_without_a_phone_is_an_error():
    spec = yaml.safe_load(AI_SPEC % "[{who: ana, hold: null, screen: claudia}]")
    with pytest.raises(ValueError, match="needs the figure to hold a phone"):
        to_svg(spec)


@pytest.mark.parametrize("where", ["cast", "panel"])
def test_a_figures_hair_style_in_style_is_refused_naming_hairstyle(where):
    entry = {"style": "long"}
    spec = {"page": {"tiers": [{"h": 200, "panels": [{"w": 1}]}]}, "cast": {"ana": entry if where == "cast" else {}},
            "panels": [{"camera": [310, 230, 1], "figures": [{"who": "ana", **({} if where == "cast" else entry)}]}]}
    with pytest.raises(ValueError, match=r"ana: no style 'long'; use colour, grey, manga-bw, noir, ukiyo-e, cyberpunk; a hair style is `hairstyle`"):
        to_svg(spec)


# ---------------- strip styles ----------------
def _styled(page=None, panel=None, bg=None, prop=None, fig=None, entry=None, screen=False):
    """A one-panel spec with a market, a turno, a figure from the cast and a balloon; each argument, if given, is
    the `style` (or other keys, as a dict) of that part."""
    keys = lambda v: v if isinstance(v, dict) else ({} if v is None else {"style": v})
    panel_ = {"camera": [310, 230, 1], "background": {"type": "market", "crowd": 0, **keys(bg)},
              "under": [{"type": "turno", **keys(prop)}], "figures": [{"who": "ana", **keys(fig)}],
              "balloons": [{"text": "HOLA.", "speaker": "ana", "at": [.3, .2]}], **keys(panel)}
    return {"page": {"tiers": [{"h": 200, "panels": [{"w": 1}]}], **keys(page)},
            "cast": {"ana": {"x": 250, "y": 330, **keys(entry)}}, "panels": [panel_]}


def _grey_groups(svg):
    """The groups a page draws grey: each wraps one background, prop or figure."""
    root = ET.fromstring(svg)
    ns = "{http://www.w3.org/2000/svg}"
    return [g for g in root.iter(ns + "g") if g.get("filter") == "url(#saturate-0)"]


def test_no_style_is_drawn_as_colour_everywhere():
    plain = to_svg(_styled())
    assert plain == to_svg(_styled(page="colour", panel="colour", bg="colour", prop="colour", fig="colour"))
    assert "saturate-" not in plain


def test_a_grey_page_greys_the_background_each_prop_and_each_figure_but_not_the_lettering():
    svg = to_svg(_styled(page="grey"))
    greys = _grey_groups(svg)
    assert len(greys) == 3   # the market, the turno, the figure
    assert all("HOLA" not in ET.tostring(g, encoding="unicode") for g in greys)
    assert '<filter id="saturate-0"' in svg


@pytest.mark.parametrize("kw, greys", [({"page": "grey", "panel": "colour"}, 0),
                                       ({"page": "grey", "bg": "colour"}, 2), ({"page": "grey", "prop": "colour"}, 2),
                                       ({"page": "grey", "fig": "colour"}, 2), ({"page": "grey", "entry": "colour"}, 2),
                                       ({"page": "grey", "entry": "colour", "fig": "grey"}, 3),
                                       ({"panel": "grey", "fig": "colour", "prop": "colour"}, 1),
                                       ({"page": "grey", "prop": {"saturate": 1}}, 2),
                                       ({"prop": {"style": "grey", "saturate": .5}}, 0),
                                       ({"page": "grey", "bg": {"saturate": .5}}, 2)])
def test_the_most_specific_style_or_saturate_wins(kw, greys):
    assert len(_grey_groups(to_svg(_styled(**kw)))) == greys


def test_an_items_own_saturate_beats_its_style():
    svg = to_svg(_styled(prop={"style": "grey", "saturate": .5}))
    assert svg.count('filter="url(#saturate-500)"') == 1 and "saturate-0" not in svg


def test_a_cast_entrys_style_holds_in_every_panel():
    spec = _styled(entry="grey")
    spec["page"]["tiers"][0]["panels"] = [{"w": .5}, {"w": .5}]
    spec["panels"].append({**spec["panels"][0], "background": "cafe", "under": []})
    assert len(_grey_groups(to_svg(spec))) == 2   # the figure in each panel


def test_a_string_background_takes_the_panels_style():
    from comicspec.spec import _background
    from comicspec.scenes import BACKGROUNDS
    assert _background("cafe", "grey") == f'<g filter="url(#saturate-0)">{BACKGROUNDS["cafe"]()}</g>'
    assert _background("cafe") == BACKGROUNDS["cafe"]()


@pytest.mark.parametrize("kw, msg", [({"page": "pop-art"}, r"page: no style 'pop-art'; use colour, grey, manga-bw, noir, ukiyo-e, cyberpunk$"),
                                     ({"panel": "sepia"}, r"panel 1: no style 'sepia'; use colour, grey, manga-bw, noir, ukiyo-e, cyberpunk$"),
                                     ({"bg": "grey "}, r"panel 1, market: no style 'grey '; use colour, grey, manga-bw, noir, ukiyo-e, cyberpunk$"),
                                     ({"prop": 0}, r"panel 1, turno: no style 0; use colour, grey, manga-bw, noir, ukiyo-e, cyberpunk$"),
                                     ({"fig": "pony"}, r"ana: no style 'pony'; use colour, grey, manga-bw, noir, ukiyo-e, cyberpunk; a hair style is `hairstyle`"),
                                     ({"entry": ["grey"]}, r"ana: no style \['grey'\]; use colour, grey, manga-bw, noir, ukiyo-e, cyberpunk$")])
def test_an_unknown_style_is_refused_naming_where_it_was_set(kw, msg):
    with pytest.raises(ValueError, match=msg):
        to_svg(_styled(**kw))


@pytest.mark.parametrize("kw", [{"fig": {"saturate": 0}}, {"entry": {"saturate": 0}}])
def test_saturate_on_a_figure_is_refused_naming_style(kw):
    with pytest.raises(ValueError, match=r"ana: a figure takes `style` \(colour, grey, manga-bw, noir, ukiyo-e, cyberpunk\), not `saturate`"):
        to_svg(_styled(**kw))


def test_an_items_style_error_names_its_panel():
    spec = _styled()
    spec["page"]["tiers"][0]["panels"].append({"w": .5})
    spec["page"]["tiers"][0]["panels"][0]["w"] = .5
    spec["panels"].append({**spec["panels"][0], "over": [{"type": "turno", "style": "sepia"}]})
    with pytest.raises(ValueError, match=r"^panel 2, turno: no style 'sepia'"):
        to_svg(spec)


def test_a_screen_close_up_takes_its_panels_style():
    from comicspec.spec import render
    spec = yaml.safe_load(SCREEN_SPEC % ("{device: phone, who: claudia}", ROWS))
    colour = render(spec)[0]
    spec["panels"][0]["style"] = "grey"
    grey = render(spec)[0]
    assert "saturate-0" not in colour and grey.count('filter="url(#saturate-0)"') == 1
    assert "Of course." in colour and "Of course." in grey


def test_a_style_never_reaches_a_figures_drawer():
    from comicspec.spec import _pose
    assert "style" not in _pose({"ana": {"style": "grey"}}, {"who": "ana", "style": "colour"})


def test_a_cast_file_that_is_not_a_mapping_is_an_error():
    with pytest.raises(ValueError, match="mapping"):
        sheet_spec("x", ["style", "long"])


# ---------------- held objects ----------------
from comicspec.held import HELD, COFFEE, MATCHA, PACK, STRAP, TEA  # noqa: E402

NEW_HELD = ["keyboard", "laptop", "wand", "magnifier", "console", "keys", "handbag", "backpack", "rollup", "tea", "coffee", "matcha"]


@pytest.mark.parametrize("obj", NEW_HELD)
@pytest.mark.parametrize("yaw, hand", [(40, "A"), (-40, "B")])
def test_every_new_object_draws_in_either_hand(obj, yaw, hand):
    bare = figure(yaw=yaw)
    svg = figure(yaw=yaw, hold=(obj, hand))
    ET.fromstring(f"<svg>{svg}</svg>")
    assert len(svg) > len(bare) and obj in HELD


def test_tea_is_a_bigger_mug_with_milky_tea_in_it():
    def body(svg):   # the cup's top edge, its width there, and its height
        top, w, h = re.search(r'M-?[\d.]+ (-?[\d.]+) h([\d.]+) l-[\d.]+ ([\d.]+)', svg).groups()
        return float(top), float(w), float(h)
    tea, mug = HELD["tea"](0, 0, 1, "#111", None), HELD["mug"](0, 0, 1, "#111", None)
    (top, w, h), (_, mw, mh) = body(tea), body(mug)
    assert w/mw == pytest.approx(1.7, abs=.05) and h/mh == pytest.approx(1.7, abs=.05)   # two thirds larger each way
    rim = re.search(rf'<ellipse cx="-?[\d.]+" cy="(-?[\d.]+)" rx="12" ry="3.5" fill="{TEA}"', tea)
    assert rim and float(rim.group(1)) == top and TEA not in mug   # the tea at the rim
    assert tea.count("q-4 -6") == 2   # two wisps of steam


def test_coffee_is_a_small_cup_of_black_coffee():
    def height(svg):
        return float(re.search(r'M-?[\d.]+ -?[\d.]+ h[\d.]+ l-[\d.]+ ([\d.]+)', svg).group(1))
    coffee, mug = HELD["coffee"](0, 0, 1, "#111", None), HELD["mug"](0, 0, 1, "#111", None)
    assert height(coffee) < height(mug)
    assert f'fill="{COFFEE}"' in coffee and COFFEE not in mug and TEA not in coffee


def test_matcha_is_a_green_bowl_with_no_handle():
    matcha = HELD["matcha"](0, 0, 1, "#111", None)
    assert f'fill="{MATCHA}"' in matcha and MATCHA not in HELD["mug"](0, 0, 1, "#111", None)
    assert " q6 0 5 6" not in matcha and " q5 0 4 4" not in matcha and " q10 0" not in matcha   # no mug's, cup's or tea's handle
    assert 'fill="#fff"' not in matcha   # a glazed bowl, not a white mug
    paths = re.findall(r'<path d="([^"]*)"([^>]*)>', matcha)
    assert len(paths) == 2 and all(d.endswith("Z") and 'fill="#E9E1D2"' in rest for d, rest in paths)   # bowl and foot, closed and glazed


def test_a_rollup_is_not_a_cigarette():
    rollup, cig = figure(yaw=30, hold=("rollup", "A")), figure(yaw=30, hold=("cigarette", "A"))
    assert "#E8DCC0" in rollup and "#E8DCC0" not in cig and "#E0503A" in rollup   # its own paper, and lit


def test_the_held_laptop_is_the_ai_laptop():
    from comicspec.ai import _device
    assert _device("laptop", "#1E1A16") in figure(yaw=30, hold=("laptop", "A"))


def test_hold_takes_a_list_and_draws_each_object():
    svg = figure(yaw=30, hold=[["mug", "A"], ["glass", "B"]])
    assert svg.count('fill="#fff"') >= figure(yaw=30, hold=("mug", "A")).count('fill="#fff"')
    assert "#E9F2F5" in svg and "#E9F2F5" not in figure(yaw=30, hold=("mug", "A"))


def test_both_hands_hold_one_object_between_them():
    pose = dict(yaw=0, armA=(30, 0), armB=(-30, 0))   # symmetric, so the hands' midpoint is x = 0
    mug_x = lambda svg: float(re.search(r'd="M(-?[\d.]+) -?[\d.]+ h14 l-2 16 h-10Z"', svg).group(1))
    assert mug_x(figure(**pose, hold=("mug", "both"))) == -7
    assert abs(mug_x(figure(**pose, hold=("mug", "A"))) + 7) > 10


@pytest.mark.parametrize("yaw, behind", [(0, True), (40, True), (90, True), (-90, True), (180, False), (150, False)])
def test_a_backpack_on_the_back_sits_behind_the_torso_except_in_back_view(yaw, behind):
    svg = figure(yaw=yaw, top="#2E6B3A", hold=("backpack", "back"))
    bag, torso = svg.index(f'fill="{PACK}"'), svg.index('fill="#2E6B3A"')
    assert (bag < torso) == behind


@pytest.mark.parametrize("yaw, shown", [(0, True), (30, True), (90, False), (180, False)])
def test_backpack_straps_show_only_when_the_figure_faces_the_reader(yaw, shown):
    svg = figure(yaw=yaw, top="#2E6B3A", hold=("backpack", "back"))
    assert (STRAP in svg) == shown
    if shown:   # over the torso, not under it
        assert svg.index(STRAP) > svg.index('fill="#2E6B3A"')


@pytest.mark.parametrize("yaw", [90, -90])
def test_in_side_view_a_worn_backpack_covers_the_far_arm(yaw):
    from comicspec.geometry import shade
    svg = figure(yaw=yaw, top="#2E6B3A", armA=(40, 20), armB=(-40, -20), hold=("backpack", "back"))
    assert svg.index(f'fill="{PACK}"') > svg.index(shade("#2E6B3A"))


def test_both_hands_take_the_midpoint_in_height_too():
    pose = dict(yaw=0, armA=(30, 40), armB=(-30, 0))   # hand A higher than hand B
    path = re.search(r'd="M(-?[\d.]+) (-?[\d.]+) h14 l-2 16 h-10Z"', figure(**pose, hold=("mug", "both")))
    one = lambda w: re.search(r'd="M(-?[\d.]+) (-?[\d.]+) h14', figure(**pose, hold=("mug", w)))
    ya, yb = float(one("A").group(2)), float(one("B").group(2))
    assert abs(float(path.group(2)) - (ya + yb)/2) < .11 and abs(ya - yb) > 5


def test_hanging_objects_lean_with_the_body():
    svg = figure(yaw=30, lean=20, bottom="#123456", hold=("keys", "A"))
    assert svg[svg.rindex("#123456"):].count('<g transform="rotate(20 0 0)">') == 1


def test_a_hand_in_a_pocket_holds_nothing():
    for pocket, hold in (("A", ("mug", "A")), ("both", ("mug", "B")), ("B", ("laptop", "both"))):
        with pytest.raises(ValueError, match="in a pocket"):
            figure(pocket=pocket, hold=hold)
    with pytest.raises(ValueError, match="hand A is in a pocket"):   # names the pocketed hand, not `both`
        figure(pocket="A", hold=("laptop", "both"))
    figure(pocket="A", hold=("mug", "B"))   # the other hand is free
    figure(pocket="both", hold=("backpack", "back"))   # and a backpack is worn, not held


def test_one_phone_at_a_time():
    with pytest.raises(ValueError, match="one phone at a time"):
        figure(hold=[["phone", "A"], ["phone", "B"]])


def test_the_wand_tip_has_no_stroke_to_wobble():
    tip = [m for m in re.findall(r'<path [^>]*>', figure(yaw=30, hold=("wand", "A"))) if "#F4F1EC" in m]
    assert tip and all('stroke="none"' in m for m in tip)


@pytest.mark.parametrize("obj", ["keys", "handbag", "backpack"])
def test_things_hanging_from_a_hand_go_in_front_of_the_near_leg(obj):
    svg = figure(yaw=30, bottom="#123456", hold=(obj, "A"))
    assert svg.rindex("#123456") < svg.index("<g", svg.rindex("#123456"))   # a layer after the last leg


@pytest.mark.parametrize("hold, message", [
    (("tuba", "A"), "no object 'tuba'"),
    (("mug", "C"), "hand must be A, B, both or back"),
    (("mug", "back"), "only a backpack is worn"),
    (("phone", "both"), "a phone is held in hand A or B"),
    (("phone", "back"), "only a backpack is worn"),
    ("mug", "hold takes"),
    ([["mug", "A"], "glass"], "hold takes"),
])
def test_hold_refuses_what_it_cannot_draw(hold, message):
    with pytest.raises(ValueError, match=message):
        figure(hold=hold)


def test_screen_and_tails_find_the_phone_anywhere_in_the_list():
    fig = "[{who: ana, hold: [[keys, B], [phone, A]]}]"
    svg = to_svg(yaml.safe_load(AI_SPEC % fig))
    assert 'fill="#4F7FD9"' in svg
    one = {"x": 300, "y": 330, "yaw": 55, "armA": (70, 60), "hold": ("phone", "A")}
    two = dict(one, hold=(["keys", "B"], ["phone", "A"]))
    assert held(two) == held(one) and _aims_at(svg, held(two))


def test_held_refuses_a_figure_without_a_phone():
    with pytest.raises(ValueError, match="holds no phone"):
        held({"hold": ("mug", "A")})


# ---------------- turned held objects ----------------
from comicspec.held import SPILLS_AT, entries, pairs, spill  # noqa: E402

ROTATE = re.compile(r'<g transform="rotate\((-?(?:[1-9][\d.]*|0\.\d*[1-9][\d.]*)) (-?[\d.]+) (-?[\d.]+)\)">')   # turned, not the body's rotate(0 ...)


def test_a_third_value_turns_the_object_about_the_hand():
    upright, tipped = figure(yaw=40, hold=("mug", "A")), figure(yaw=40, hold=("mug", "A", 38))
    assert not ROTATE.search(upright)
    deg, x, y = map(float, ROTATE.search(tipped).groups())
    mug = HELD["mug"](x, y, 1, DEF["lc"], None)
    assert deg == 38 and mug in upright and f'{ROTATE.search(tipped).group(0)}{mug}</g>' in tipped   # the same mug, turned


@pytest.mark.parametrize("yaw, hand, sign", [(40, "A", 1), (-40, "B", -1)])
def test_a_positive_turn_tips_the_top_the_way_the_figure_faces(yaw, hand, sign):
    deg = float(ROTATE.search(figure(yaw=yaw, hold=("glass", hand, 30))).group(1))
    assert deg == 30 * sign


def test_a_turn_goes_to_its_own_hand_in_a_list():
    assert entries([["mug", "A", 38], ["glass", "B"]]) == (("mug", "A", 38), ("glass", "B", 0))
    assert pairs([["mug", "A", 38], ["glass", "B"]]) == (("mug", "A"), ("glass", "B"))
    assert len(ROTATE.findall(figure(yaw=40, hold=[["mug", "A", 38], ["glass", "B"]]))) == 1


@pytest.mark.parametrize("hold, message", [
    (("mug", "A", 181), "turn is degrees from -180 to 180"),
    (("mug", "A", "38"), "turn is degrees from -180 to 180"),
    (("mug", "A", True), "turn is degrees from -180 to 180"),
    (("phone", "A", 10), "a phone stays upright"),
    (("backpack", "back", 10), "takes no turn"),
    (("keys", "A", 10), "hangs straight down"),
    (("handbag", "B", -30), "hangs straight down"),
    (("mug", "A", 38, 1), "hold takes"),
])
def test_hold_refuses_a_turn_it_cannot_draw(hold, message):
    with pytest.raises(ValueError, match=message):
        figure(hold=hold)


def test_two_things_in_one_hand_each_keep_their_own_turn():
    angles = lambda hold: sorted(float(m[0]) for m in ROTATE.findall(figure(yaw=40, hold=hold)))
    assert angles([["mug", "A", 38], ["glass", "A"]]) == [38]
    assert angles([["mug", "A", 38], ["glass", "A", -20]]) == [-20, 38]


def test_a_cephalopod_turns_what_an_arm_holds():
    svg = cephalopod(hold=[["mug", 5, 45], ["glass", 2]])
    assert len(ROTATE.findall(svg)) == 1
    with pytest.raises(ValueError, match="a phone stays upright"):
        cephalopod(hold=["phone", 5, 10])


@pytest.mark.parametrize("drink", ["tea", "coffee", "matcha"])
def test_a_drink_spills_in_its_own_colour_once_turned_far_enough(drink):
    colour = dict(tea=TEA, coffee=COFFEE, matcha=MATCHA)[drink]
    drops = lambda turn: figure(yaw=40, hold=(drink, "A", turn)).count('<circle cx="')
    assert drops(SPILLS_AT - 1) == drops(0) and drops(SPILLS_AT) == drops(0) + 3 and drops(-SPILLS_AT) == drops(0) + 3
    assert f'stroke="{colour}"' in spill(drink, 0, 0, 40, 1, "#111")


@pytest.mark.parametrize("drink, rim", [("tea", 24), ("coffee", 11)])
@pytest.mark.parametrize("deg", [38, -60, 80])
def test_steam_rises_straight_up_from_wherever_the_rim_goes(drink, rim, deg):
    from comicspec.held import STEAM, turned
    svg = turned(drink, 0, 0, deg, 1, "#111", None)
    group = svg[:svg.index("</g>")]
    assert STEAM not in group   # steam is not turned with the cup
    upright = HELD[drink](0, 0, 1, "#111", None)
    a = math.radians(deg)
    first = lambda d: [float(v) for v in re.search(rf'd="M(-?[\d.]+) (-?[\d.]+) (q[^"]*)" fill="none" stroke="{STEAM}"', d).groups()[:2]]
    (ux, uy), (sx, sy) = first(upright), first(svg)
    assert sx == pytest.approx(ux + rim*math.sin(a), abs=.06) and sy == pytest.approx(uy + rim - rim*math.cos(a), abs=.06)
    curls = lambda d: re.findall(rf'd="M-?[\d.]+ -?[\d.]+ (q[^"]*)" fill="none" stroke="{STEAM}"', d)
    assert curls(svg) == curls(upright)   # the same wisps, unturned


@pytest.mark.parametrize("smoker", ["cigarette", "rollup"])
@pytest.mark.parametrize("deg, d", [(40, 1), (-70, 1), (40, -1), (150, -1)])
def test_smoke_rises_straight_up_from_wherever_the_ember_goes(smoker, deg, d):
    from comicspec.held import turned
    smoke = re.compile(r'<path d="M(-?[\d.]+) (-?[\d.]+) (q[^"]*)" fill="none" stroke="#9A9A9A"')
    svg = turned(smoker, 0, 0, deg, d, "#111", None)
    group = svg[:svg.index("</g>")]
    assert "#9A9A9A" not in group and svg.count("#9A9A9A") == 1   # the smoke is drawn once, outside the turn
    ux, uy, curls = smoke.search(HELD[smoker](0, 0, d, "#111", None)).groups()   # smoke starts 4 above the ember
    a, ux, uy = math.radians(deg * d), float(ux), float(uy) + 4   # the upright ember
    sx, sy, turned_curls = smoke.search(svg).groups()
    assert float(sx) == pytest.approx(ux*math.cos(a) - uy*math.sin(a), abs=.06)   # that ember, turned about the hand
    assert float(sy) + 4 == pytest.approx(ux*math.sin(a) + uy*math.cos(a), abs=.06) and turned_curls == curls


@pytest.mark.parametrize("deg, d", [(0, 1), (40, 1), (-70, -1), (150, -1)])
def test_a_tequenos_steam_rises_straight_up_from_its_cheese_end(deg, d):
    from comicspec.held import turned, TEQUENO_TIP, STEAM
    svg = turned("tequeno", 0, 0, deg, d, "#111", None)
    assert svg.count(f'stroke="{STEAM}"') == 2 and "#E3A84A" in svg and "#FBF6E8" in svg   # pastry, cheese, steam
    if deg:
        assert STEAM not in svg[:svg.index("</g>")]   # the steam is drawn outside the turn, so it rises upright
    a = math.radians(deg * d)
    tx, ty = TEQUENO_TIP[0]*d, TEQUENO_TIP[1]
    wisp = re.search(rf'd="M(-?[\d.]+) (-?[\d.]+) q[^"]*" fill="none" stroke="{STEAM}"', svg)
    assert float(wisp[1]) + 2 == pytest.approx(tx*math.cos(a) - ty*math.sin(a), abs=.06)   # the first wisp sits 2 left
    assert float(wisp[2]) + 5 == pytest.approx(tx*math.sin(a) + ty*math.cos(a), abs=.06)   # and 5 above the tip


@pytest.mark.parametrize("yaw, hand", [(40, "A"), (-40, "B")])
def test_a_tequeno_points_the_way_the_figure_faces(yaw, hand):
    root = ET.fromstring(f"<svg>{figure(yaw=yaw, hold=['tequeno', hand])}</svg>")
    d = next(e.get("d") for e in root.iter("path") if e.get("stroke") == "#E3A84A")
    x0, x1 = (float(t.split()[0]) for t in d[1:].split(" L"))
    assert (x1 - x0 > 0) == (yaw > 0)


def test_a_cephalopod_holds_a_tequeno():
    from comicspec.cephalopod import cephalopod
    assert "#E3A84A" in cephalopod(arms={5: [110, -40]}, hold=["tequeno", 5])


def test_everything_worn_on_the_back_hangs_and_takes_no_turn():
    from comicspec.held import HANGS, WORN
    assert set(WORN) <= HANGS


@pytest.mark.parametrize("drink", ["tea", "coffee"])
@pytest.mark.parametrize("deg, steams", [(89, True), (90, False), (-120, False), (180, False)])
def test_a_drink_turned_rim_down_has_no_steam(drink, deg, steams):
    from comicspec.held import STEAM, turned
    assert (STEAM in turned(drink, 0, 0, deg, 1, "#111", None)) == steams


@pytest.mark.parametrize("obj", ["mug", "glass", "keys"])
def test_what_shows_no_drink_never_spills(obj):
    assert spill(obj, 0, 0, 90, 1, "#111") == ""


@pytest.mark.parametrize("deg, d, side", [(40, 1, 1), (-40, 1, -1), (40, -1, -1), (-40, -1, 1)])
def test_a_spill_falls_from_the_lower_rim_on_the_side_it_tips_to(deg, d, side):
    svg = spill("tea", 0, 0, deg, d, "#111")
    sx, sy = map(float, re.search(r'd="M(-?[\d.]+) (-?[\d.]+) q', svg).groups())
    up = 24
    assert sx * side > 0   # on the side the top tips towards
    assert sy > -up * math.cos(math.radians(deg)) - 1e-6   # below the rim's middle: the lower edge
    drops = [(float(x), float(y)) for x, y in re.findall(r'<circle cx="(-?[\d.]+)" cy="(-?[\d.]+)"', svg)]
    assert all(y > sy for _, y in drops) and all((x - sx) * side > 0 for x, _ in drops)   # falling, just outside


# ---------------- cephalopods ----------------
from comicspec.cephalopod import CEPH_DEF, SPECIES, _arms, _roots, arm_count, bounds, ceph_checked, ceph_voice, cephalopod  # noqa: E402
from comicspec.figure import DEF, face, face_points, head  # noqa: E402
from comicspec.geometry import hull, shade  # noqa: E402

CEPH_SPEC = """page: {width: 600, tiers: [{h: 300, panels: [{w: 1}]}]}
cast:
  olga: {kind: cephalopod, species: octopus, x: 330, y: 330, yaw: 30}
  ana: {x: 300, y: 330, yaw: 55, armA: [70, 60], hold: [phone, A]}
panels:
  - camera: [310, 250, 1]
    figures: %s
    balloons: [{text: "Hola.", at: [0.5, 0.1], width: 100, speaker: olga}]
"""


def test_the_face_is_drawn_as_it_was_inside_the_head():
    # the golden fixture holds whole figures; this holds the face alone against the head it came out of
    for yaw in (0, 40, 90, -60):
        p = {**DEF, "yaw": yaw, "eyes": "wide", "mouth": "open", "glasses": True}
        assert face(p, yaw, outline=hull(face_points(yaw))) in head(p)[1]


def test_a_face_drawn_without_a_nose_has_none():
    p = {**DEF, "yaw": 20}
    with_nose, without = face(p, 20), face(p, 20, nose=False)
    assert "l1.5 3" in with_nose and "l1.5 3" not in without
    assert without == with_nose.replace(re.search(r'<path d="M[^"]*l1\.5 3"[^>]*></path>', with_nose).group(0), "")


@pytest.mark.parametrize("species", SPECIES)
@pytest.mark.parametrize("yaw", [0, 45, 90, 135, 180, -60])
def test_each_species_draws_its_arms_at_every_yaw(species, yaw):
    svg = cephalopod(species=species, yaw=yaw)
    ET.fromstring(f"<svg>{svg}</svg>")
    assert svg.count('stroke="none"') == arm_count(species)   # each arm is a fill with no stroke, then an outline
    assert arm_count(species) == (8 if species == "octopus" else 10)


def test_arms_behind_the_mantle_are_shaded_and_drawn_before_it():
    svg = cephalopod(species="octopus", skin="#D66A4E")
    mantle = svg.index('stroke-width="2"')   # the mantle's outline; arms are 1.8
    fills = [(m.start(), m.group(1)) for m in re.finditer(r'fill="(#[0-9A-Fa-f]{6})" stroke="none"', svg)]
    assert {c for i, c in fills if i < mantle} == {shade("#D66A4E")}
    assert {c for i, c in fills if i > mantle} == {"#D66A4E"}
    assert len([1 for a in _arms(ceph_checked(dict(CEPH_DEF))) if a["z"] < 0]) \
        == len([1 for i, _ in fills if i < mantle])



def test_the_face_turns_with_yaw_and_hides_from_behind():
    front, side, back = (cephalopod(yaw=y) for y in (0, 70, 150))
    on_mantle = 'translate(0 -52) scale(1.8)'   # the octopus's face group
    assert on_mantle in front and on_mantle in side and on_mantle not in back
    assert "#B8862B" in front and front != side


def test_posing_an_arm_moves_it_and_what_it_holds():
    def tip(arms):
        x, y = next(a for a in _arms(ceph_checked({**CEPH_DEF, "arms": arms})) if a["k"] == 5)["pts"][-2]
        return x, y, HELD["mug"](x, y, 1 if x >= 0 else -1, CEPH_DEF["lc"], None)
    _, ry, rest = tip({})
    _, uy, raised = tip({5: [150, 20]})
    assert rest in cephalopod(hold=["mug", 5]) and raised in cephalopod(hold=["mug", 5], arms={5: [150, 20]})
    assert uy < ry - 60   # up, with the arm


def test_arms_take_a_length_and_numbers_from_yaml_or_json():
    short, long = (bounds({"arms": {4: [0, 0, k], "5": [0, 0, k]}, "y": 0}) for k in (.5, 2))
    assert long[3] > short[3] + 100
    tip = lambda arms: next(a for a in _arms(ceph_checked({**CEPH_DEF, "arms": arms})) if a["k"] == 5)["pts"][-1]
    assert tip({"5": [150, 0]}) == tip({5: [150, 0]}) != tip({})   # "5" from JSON poses arm 5 itself
    with pytest.raises(ValueError, match="posed twice"):
        cephalopod(arms={5: [0, 0], "5": [10, 0]})


def test_arms_are_numbered_as_documented():
    arms = {a["k"]: a for a in _arms(ceph_checked(dict(CEPH_DEF, species="squid")))}
    root = lambda k: arms[k]["pts"][0]
    assert root(1)[0] < 0 and arms[1]["z"] < 0 and root(8)[0] > 0 and arms[8]["z"] < 0   # the back pair, reader's left first
    assert sorted(range(1, 9), key=lambda k: arms[k]["z"])[-2:] in ([4, 5], [5, 4])   # the front pair
    assert all(root(k)[0] < 0 for k in (1, 2, 3, 4)) and all(root(k)[0] > 0 for k in (5, 6, 7, 8))
    assert [arms[k]["z"] for k in (1, 2, 3, 4)] == sorted(arms[k]["z"] for k in (1, 2, 3, 4))   # back to front on the left
    assert [arms[k]["z"] for k in (5, 6, 7, 8)] == sorted((arms[k]["z"] for k in (5, 6, 7, 8)), reverse=True)
    phi = {k: a for k, a, _ in _roots("squid", 0)}
    assert phi[3] < phi[9] < phi[4] and phi[5] < phi[10] < phi[6]   # the tentacles between 3 and 4, and 5 and 6


def test_resting_arms_curl_outwards():
    for a in _arms(ceph_checked(dict(CEPH_DEF))):
        (x0, _), (xm, _), (xt, _) = a["pts"][0], a["pts"][len(a["pts"])//2], a["pts"][-1]
        if abs(x0) > 3:   # not the arms that leave straight down the middle
            assert abs(xt - xm) > 0 and (xt - xm)*x0 > 0   # the tip carries on away from the middle


def test_a_squid_and_a_cuttlefish_have_tentacles_nine_and_ten():
    for species in ("squid", "cuttlefish"):
        assert arm_count(species) == 10 and [k for k, _, t in _roots(species, 0) if t] == [9, 10]
        cephalopod(species=species, arms={9: [-120, 0], 10: [120, 0]}, hold=[["mug", 9], ["glass", 10]])
    with pytest.raises(ValueError, match="numbered 1 to 8"):
        cephalopod(species="octopus", arms={9: [0, 0]})


def test_ground_puts_the_lowest_arm_on_the_line():
    for species in SPECIES:
        for s in (.6, 1, 1.4):
            assert bounds({"species": species, "ground": 425, "s": s})[3] == pytest.approx(425)


@pytest.mark.parametrize("kw, message", [
    (dict(hyaw=20), "has no hyaw"),
    (dict(armA=(10, 0)), "has no armA"),
    (dict(degrade=.5), "has no degrade"),
    (dict(species="nautilus"), "species must be one of"),
    (dict(arms=[[0, 0]]), "mapping of arm number"),
    (dict(arms={0: [0, 0]}), "numbered 1 to 8"),
    (dict(arms={1: [0]}), r"\[angle, curl\]"),
    (dict(arms={1: [0, 0, 5]}), "length is a scale"),
    (dict(hold=["mug", "A"]), "arm numbered 1 to 8"),
    (dict(hold=["mug", True]), "arm numbered 1 to 8"),
    (dict(hold=[["mug", 3], ["glass", 3]]), "arm 3 already holds the mug"),
    (dict(hold=[["phone", 3], ["phone", 4]]), "one phone at a time"),
])
def test_a_cephalopod_refuses_what_it_cannot_draw(kw, message):
    with pytest.raises(ValueError, match=message):
        cephalopod(**kw)


def test_a_person_still_refuses_a_numbered_hand():
    with pytest.raises(ValueError, match="hand must be A, B, both or back"):
        figure(hold=["mug", 3])


@pytest.mark.parametrize("pose", [dict(), dict(yaw=60), dict(yaw=-45, tilt=15), dict(species="squid", s=.7)])
def test_a_tail_for_a_cephalopod_aims_at_its_mouth(pose):
    fig = "[{who: olga, %s}]" % ", ".join(f"{k}: {v}" for k, v in pose.items())
    svg = to_svg(yaml.safe_load(CEPH_SPEC % fig))
    assert _aims_at(svg, ceph_voice({"x": 330, "y": 330, "yaw": 30, **pose}))


def _drawn_mouth(**pose):
    """The centre of the smile drawn on the mantle, in scene coordinates, read from the SVG and its transforms."""
    svg = cephalopod(**{**pose, "mouth": "smile"})   # the smile is the mouth this reads
    x, y, s = map(float, re.prefixmatch(r'<g transform="translate\((-?[\d.]+) (-?[\d.]+)\) scale\(([\d.]+)\)">', svg).groups())
    tilt = float(re.search(r'<g transform="rotate\((-?[\d.]+) 0 0\)">', svg).group(1))
    fy, k = map(float, re.search(r'<g transform="translate\(0 (-?[\d.]+)\) scale\(([\d.]+)\)">', svg).groups())
    mx, my = map(float, re.search(r'Q(-?[\d.]+) (-?[\d.]+) -?[\d.]+ -?[\d.]+" fill="none" stroke="#1E1A16" stroke-width="1.7"', svg).groups())
    lx, ly = k*mx, fy + k*(my - 3)   # the smile's control point sits 3 below face()'s my, where ceph_voice aims
    a = math.radians(tilt)
    return x + s*(lx*math.cos(a) - ly*math.sin(a)), y + s*(lx*math.sin(a) + ly*math.cos(a))


@pytest.mark.parametrize("pose", [dict(), dict(tilt=20), dict(tilt=-20, yaw=60), dict(yaw=-60, s=1.3, tilt=12),
                                  dict(species="squid", tilt=-15), dict(species="cuttlefish", yaw=40, tilt=20),
                                  dict(ground=425, arms={k: [170, 0] for k in range(1, 9)}),
                                  dict(species="squid", ground=425, tilt=20, s=1.2), dict(mouth="frown", yaw=30)])
def test_the_voice_is_the_mouth_as_drawn(pose):
    assert ceph_voice(pose) == pytest.approx(_drawn_mouth(**pose), abs=.6)


def test_the_mouth_moves_with_yaw_and_tilt():
    assert ceph_voice({"yaw": 0})[0] == pytest.approx(310)
    assert ceph_voice({"yaw": 60})[0] > 330 and ceph_voice({"yaw": -60})[0] < 290
    assert ceph_voice({"tilt": 20}) != ceph_voice({})


def test_screen_is_refused_on_a_cephalopod():
    spec = yaml.safe_load(CEPH_SPEC % "[{who: olga, screen: olga, hold: [phone, 4]}]")
    with pytest.raises(ValueError, match="can't go on a cephalopod"):
        to_svg(spec)


def test_a_cephalopod_holds_a_phone_in_any_arm_but_shows_no_ai_on_it():
    svg = to_svg(yaml.safe_load(CEPH_SPEC % "[{who: olga, hold: [phone, 7]}]"))
    assert 'fill="#9FD3F0"' in svg   # the phone's lit screen
    assert 'width="5" height="5" rx="1.5"' not in svg   # with no AI's mark on it


def test_kind_names_cephalopod_among_the_kinds():
    for kind in ("robot", "[ai]"):
        with pytest.raises(ValueError, match="ai or cephalopod"):
            to_svg(yaml.safe_load(CEPH_SPEC % ("[{who: olga, kind: %s}]" % kind)))


@pytest.mark.parametrize("species", SPECIES)
def test_side_on_the_mantle_reaches_past_the_face(species):
    svg = cephalopod(species=species, yaw=90)
    body = re.findall(r'<path d="(M[^"]*Z)" fill="%s" stroke="#1E1A16" stroke-width="2"' % SPECIES[species]["skin"], svg)[-1]
    edge = max(float(x) for x in re.findall(r"(-?[\d.]+) -?[\d.]+", body))
    assert edge > ceph_voice({"species": species, "yaw": 90, "x": 0, "y": 0})[0] + 2   # the mouth sits inside


def test_an_object_in_a_far_arm_stays_behind_the_mantle():
    svg = cephalopod(arms={1: [165, 10, 1.1]}, hold=["phone", 1])
    assert svg.index('fill="#9FD3F0"') < svg.index('stroke-width="2"')   # the phone's screen, then the mantle
    near = cephalopod(hold=["phone", 4])
    assert near.index('fill="#9FD3F0"') > near.index('stroke-width="2"')


def test_bounds_hold_a_tilted_mantle():
    upright = bounds({"species": "squid"})
    right, left = bounds({"species": "squid", "tilt": 35}), bounds({"species": "squid", "tilt": -35})
    assert right[2] > upright[2] + 60 and left[0] < upright[0] - 60   # the tall mantle swings over to the side
    t = math.radians(35)   # and its top corner comes down, rolled as SVG's rotate rolls it
    assert right[1] == pytest.approx(upright[1] + 178 + min(46*math.sin(t) - 178*math.cos(t), -46*math.sin(t) - 178*math.cos(t)))


@pytest.mark.parametrize("species", SPECIES)
def test_a_cephalopod_sheet_has_a_card_a_turnaround_and_six_moods(species):
    look = {"kind": "cephalopod", "species": species, "card": {"pose": {"yaw": 20, "hold": ["mug", 5]}}}
    spec = sheet_spec("olga", look)
    assert [len(t["panels"]) for t in spec["page"]["tiers"]] == [2, 6, 6]
    assert [p["figures"][0].get("yaw") for p in spec["panels"][2:8]] == list(TURNAROUND)
    svg = to_svg(spec)
    ET.fromstring(svg)
    assert "#F6DCC0" not in svg and SPECIES[species]["skin"] in svg   # no person's skin; the species' own


@pytest.mark.parametrize("path", CAST, ids=lambda p: p.stem)
def test_every_cast_file_renders_as_a_sheet(path):
    from comicspec.spec import _read
    svg = to_svg(sheet_spec(path.stem, _read(path) or {}))
    ET.fromstring(svg)
    assert "NaN" not in svg


def test_a_cephalopods_moods_are_framed_for_its_scale():
    from comicspec.sheet import MOOD_H, _ceph_face_cam
    from comicspec.cephalopod import face_at
    for s in (1, 1.5):
        cx, cy, k = _ceph_face_cam({"species": "octopus", "x": 310, "ground": 425, "s": s}, MOOD_H)
        assert 135*s*k == pytest.approx(.9*MOOD_H, rel=.01)   # the same share of the panel whatever the scale
        fx, fy = face_at({"species": "octopus", "x": 310, "ground": 425, "s": s})
        assert abs(fy - cy)*k < MOOD_H/4


def test_a_cephalopod_sheet_keeps_the_cast_files_ground():
    spec = sheet_spec("olga", {"kind": "cephalopod", "ground": 400})
    assert spec["cast"]["rest"]["ground"] == 400 and spec["cast"]["hero"]["ground"] == 400


def test_a_cephalopod_sheet_frames_the_whole_animal():
    w, h = (1216 - 5*14)/6, 300
    for species in SPECIES:   # an octopus is wider than its panel allows, a squid taller
        spec = sheet_spec("olga", {"kind": "cephalopod", "species": species})
        for panel, yaw in zip(spec["panels"][2:8], TURNAROUND):
            cx, cy, k = panel["camera"]
            x0, y0, x1, y1 = bounds({**spec["cast"]["rest"], "yaw": yaw})
            assert (x1 - x0)*k <= w and (y1 - y0)*k <= h
            assert x0 <= cx <= x1 and y0 <= cy <= y1


# ---------------- the datacentre ----------------
def _dc(**kw):
    from comicspec.spec import _background
    return _background({"type": "datacentre", **kw})


DOOR, VAULT_DARK, GRILLE = 'fill="#9AA3AE"', 'fill="#15171B"', 'stroke="#2A2E34"'


@pytest.mark.parametrize("vault, door, dark, grille", [("none", 0, 0, 5), ("closed", 1, 0, 0), ("open", 1, 1, 0)])
def test_each_vault_state_draws_its_end_wall(vault, door, dark, grille):
    svg = _dc(vault=vault)
    ET.fromstring(f"<svg>{svg}</svg>")
    assert (svg.count(DOOR), svg.count(VAULT_DARK), svg.count(GRILLE)) == (door, dark, grille)


def test_the_open_door_swings_aside_from_an_empty_vault():
    svg = _dc(vault="open")
    door = re.search(r'<g transform="translate\(([-\d.]+) ([-\d.]+)\) scale\(\.3 1\)">', svg)
    vault = re.search(r'<circle cx="([-\d.]+)" cy="([-\d.]+)" r="([-\d.]+)" fill="#15171B"', svg)
    cx, cy, r = map(float, vault.groups())
    assert float(door[1]) > cx + r and float(door[2]) == cy   # hinged at the rim, its centre beside the opening
    assert svg.count('stroke="#4A515C"') == 3   # three bare shelves, and nothing on them


def test_vault_defaults_to_none_and_the_name_alone_draws_it():
    from comicspec.spec import _background
    assert _background("datacentre") == _dc() == _dc(vault="none") == _dc(miasma=0) == _dc(view="inside")


def test_the_outside_view_shows_the_hall_from_its_car_park():
    svg = _dc(view="outside")
    ET.fromstring(f"<svg>{svg}</svg>")
    assert svg != _dc()
    assert 'width="44" height="66" fill="#F2D27A"' in svg   # the lit entrance
    assert len(re.findall(r'width="58" height="24" fill="#3E4652"', svg)) >= 8   # chillers along the roof
    assert "a5 5 0 1 1 10 0" in svg   # razor wire along the fence
    assert len(re.findall(r'width="24" height="10" rx="2" fill="#F6E7B0"', svg)) == 2   # two floodlights
    assert not any(s in svg for s in (DOOR, VAULT_DARK, 'fill="url(#tn)"'))   # no vault, no aisle
    assert _dc(view="outside", vault="none") == _dc(view="outside", miasma=0) == svg


@pytest.mark.parametrize("vault", ["closed", "open"])
def test_a_vault_cannot_be_seen_from_outside(vault):
    with pytest.raises(ValueError, match=f"vault: {vault} can't be seen with view: outside"):
        _dc(view="outside", vault=vault)


@pytest.mark.parametrize("bad", ["front", "", None, True])
def test_an_unknown_view_is_refused(bad):
    with pytest.raises(ValueError, match="view must be one of inside, outside"):
        _dc(view=bad)


@pytest.mark.parametrize("bad", ["ajar", "", None, True])
def test_an_unknown_vault_state_is_refused(bad):
    with pytest.raises(ValueError, match="vault must be one of none, closed, open"):
        _dc(vault=bad)


def test_an_unknown_datacentre_key_is_refused():
    with pytest.raises(ValueError, match="^datacentre has no racks: use view, vault, miasma"):
        _dc(racks=4)


def test_racks_carry_a_status_light_per_unit_on_both_sides():
    from comicspec.scenes import LIGHTS
    svg = _dc()
    lights = re.findall(r'<circle cx="([-\d.]+)" cy="[-\d.]+" r="[-\d.]+" fill="(#[0-9A-F]{6})"', svg)
    lights = [(float(x), c) for x, c in lights if c in LIGHTS]
    assert len(lights) == 2 * 6 * 11   # two rows of six racks, eleven units each
    wall = re.search(r'<rect x="([-\d.]+)" y="[-\d.]+" width="([-\d.]+)" height="[-\d.]+" fill="#3A404A"', svg)
    x0, w = map(float, wall.groups())
    assert not any(x0 < x < x0 + w for x, _ in lights)   # every light on a rack, none on the end wall
    assert sum(x < 310 for x, _ in lights) == sum(x > 310 for x, _ in lights)
    assert {c for _, c in lights} == set(LIGHTS)
    assert 'fill="url(#tn)"' in svg   # the perforated tiles of the cold aisle


def test_the_seep_outside_is_drawn_behind_the_fence():
    from comicspec.scenes import MIASMA
    svg = _dc(view="outside", miasma=1)
    seep = max(svg.rfind(f'fill="{c}"', 0, svg.index("a5 5 0 1 1 10 0")) for c in MIASMA[:2])
    fence = svg.index('stroke="#7A828C"')
    assert -1 < seep < fence < svg.rindex(f'fill="{MIASMA[2]}"')   # the seep behind the mesh, the rising smoke over all
    assert svg.count('values="0 0;0 4;0 0"') == 1 and svg.index('values="0 0;0 4;0 0"') < fence   # drawn once


def test_the_end_wall_meets_the_last_racks():
    svg = _dc()
    wall = re.search(r'<rect x="([-\d.]+)" y="[-\d.]+" width="([-\d.]+)"[^>]*fill="#3A404A"', svg)
    racks = re.findall(r'd="M([-\d.]+) [-\d.]+ L([-\d.]+) [-\d.]+ L[^"]*Z" fill="#2B3038"', svg)
    far_left = max(float(b) for a, b in racks if float(a) < 310)   # the far edge of the deepest left rack
    assert float(wall[1]) == pytest.approx(far_left, abs=.1)


@pytest.mark.parametrize("view", ["inside", "outside"])
def test_miasma_thickens_with_its_amount(view):
    from comicspec.scenes import MIASMA
    opacities = lambda svg: [float(o) for o in re.findall(f'fill="(?:{"|".join(MIASMA)})"[^>]*opacity="([\\d.]+)"', svg)]
    thin, thick = _dc(view=view, miasma=.4), _dc(view=view, miasma=1)
    assert all(c in thick for c in MIASMA) and not any(c in _dc(view=view) for c in MIASMA)
    assert len(opacities(thin)) == len(opacities(thick))
    assert all(a < b for a, b in zip(opacities(thin), opacities(thick)))


@pytest.mark.parametrize("view", ["inside", "outside"])
def test_miasma_drifts_once_and_stops_within_five_seconds(view):
    svg = _dc(view=view, miasma=1)
    anims = re.findall(r"<animateTransform [^>]*/>", svg)
    assert anims and all('fill="freeze"' in a and "repeatCount" not in a for a in anims)
    assert max(float(d) for d in re.findall(r'dur="([\d.]+)s"', svg)) <= 5


@pytest.mark.parametrize("view", ["inside", "outside"])
@pytest.mark.parametrize("amount", [.001, .01, .05])
def test_a_faint_miasma_draws_every_layer(view, amount):
    from comicspec.scenes import MIASMA
    smoke = re.findall(f'fill="(?:{"|".join(MIASMA)})"[^>]*opacity="([\\d.]+)"', _dc(view=view, miasma=amount))
    assert len(smoke) == len(re.findall(f'fill="(?:{"|".join(MIASMA)})"', _dc(view=view, miasma=1)))
    assert all(float(o) > 0 for o in smoke)


@pytest.mark.parametrize("bad", [-.1, 1.5, "lots", True, None])
def test_miasma_outside_zero_to_one_is_refused(bad):
    with pytest.raises(ValueError, match="miasma must be a number from 0 to 1"):
        _dc(miasma=bad)


def test_a_strip_in_the_datacentre_renders():
    spec = {"page": {"width": 600, "tiers": [{"h": 200, "panels": [{"w": .5}, {"w": .5}]}]},
            "panels": [{"camera": [310, 260, 1], "background": {"type": "datacentre", "vault": "open", "miasma": .6,
                                                                  "degrade": .3},
                        "figures": [{"kind": "cephalopod", "x": 380, "y": 330}]},
                       {"camera": [310, 230, 2], "background": {"type": "datacentre", "view": "outside", "miasma": .4}}]}
    ET.fromstring(to_svg(spec))


# ---------------- the foundry ----------------
def _foundry(**kw):
    from comicspec.spec import _background
    return _background({"type": "foundry", **kw})


@pytest.mark.parametrize("kw", [{}, {"pool": False}, {"ladle": False}, {"pool_x": 200, "pool_w": 120, "pool_top": 400}])
def test_the_foundry_draws_and_parses(kw):
    ET.fromstring(f"<svg>{_foundry(**kw)}</svg>")


@pytest.mark.parametrize("kw", [{}, {"glow": False}, {"x": 100, "w": 40, "top": 300}])
def test_molten_draws_and_parses(kw):
    ET.fromstring(f"<svg>{_prop('molten', **kw)}</svg>")


@pytest.mark.parametrize("draw, key", [(lambda: _foundry(lava=True), "lava"), (lambda: _prop("molten", depth=3), "depth")])
def test_a_foundry_or_molten_key_they_dont_take_is_refused(draw, key):
    with pytest.raises(ValueError, match=f"has no {key}: use "):
        draw()


@pytest.mark.parametrize("draw, msg", [(lambda: _foundry(pool_w=0), "foundry: pool_w must be above 0"),
                                       (lambda: _prop("molten", w=-5), "molten: w must be above 0")])
def test_a_pool_with_no_width_is_refused(draw, msg):
    with pytest.raises(ValueError, match=msg):
        draw()


def _pool_body(svg):
    """The molten pool's body: the first path filled with the metal's colour, as the points its `d` passes through
    or curves towards, and its attributes."""
    from comicspec.foundry import METAL
    body = next(e for e in ET.fromstring(f"<svg>{svg}</svg>").iter("path") if e.get("fill") == METAL)
    nums = [float(v) for v in re.findall(r"-?[\d.]+", body.get("d"))]
    return list(zip(nums[::2], nums[1::2])), body.attrib


@pytest.mark.parametrize("x, w, top", [(310, 360, 380), (100, 40, 300), (500, 700, 420)])
def test_molten_covers_everything_below_its_surface_across_its_width(x, w, top):
    from comicspec.foundry import BOTTOM
    from comicspec.scenes import GROUND
    pts, attrs = _pool_body(_prop("molten", x=x, w=w, top=top))
    assert "opacity" not in attrs and "fill-opacity" not in attrs
    x1, x2 = x - w/2, x + w/2
    # a closed shape down the left side, along the wave and back down the right side: its corners below the surface
    # are its bottom ones, past the bottom of a 400-high panel at zoom .2 on the ground, and every other point (curves' controls included, so the
    # curves too) lies at or above the surface, with x running steadily from one side to the other
    assert pts[0] == (x1, BOTTOM) and pts[-1] == (x2, BOTTOM) and BOTTOM >= GROUND + 200/.2
    edge = pts[1:-1]
    assert edge[0] == pytest.approx((x1, top)) and edge[-1] == pytest.approx((x2, top))
    assert all(py <= top for _, py in edge)
    assert all(a[0] <= b[0] for a, b in zip(edge, edge[1:]))


def test_the_foundrys_pool_is_the_molten_prop_drawn_at_its_place():
    from comicspec.scenes import PROPS
    assert PROPS["molten"](x=200, w=120, top=400, glow=False) in _foundry(pool_x=200, pool_w=120, pool_top=400)
    assert PROPS["molten"](glow=False) in _foundry()
    assert PROPS["molten"](glow=False) not in _foundry(pool=False)


def test_the_foundry_hangs_its_ladle_over_the_pool_only_when_asked():
    hook = lambda svg: re.findall(r'<rect x="([-\d.]+)" y="[-\d.]+" width="28" height="20" rx="4"', svg)
    assert hook(_foundry(ladle=False)) == []
    assert [float(x) + 14 for x in hook(_foundry(pool_x=200, pool_w=100))] == [200 + 100*.42]


def test_the_foundry_carries_no_name_or_mark():
    assert "<text" not in _foundry()


@pytest.mark.parametrize("glow", [True, False])
def test_molten_moves_once_and_stops_within_five_seconds(glow):
    svg = _prop("molten", glow=glow)
    anims = re.findall(r"<animate(?:Transform)? [^>]*/>", svg)
    assert anims and all('fill="freeze"' in a and "repeatCount" not in a for a in anims)
    assert max(float(d) for d in re.findall(r'dur="([\d.]+)s"', svg)) <= 5
    assert ('attributeName="opacity"' in svg) == glow


@pytest.mark.parametrize("draw", [lambda: _prop("molten"), lambda: _prop("molten", w=30), _foundry])
def test_molten_ends_its_animation_on_its_first_frame(draw):
    """A PNG shows the first frame and the SVG freezes on the last: they must be the same."""
    assert re.findall(r'<animate[^>]* values="([^"]+)"', draw())
    for values in re.findall(r'<animate[^>]* values="([^"]+)"', draw()):
        steps = values.split(";")
        assert steps[0] == steps[-1]


@pytest.mark.parametrize("w", [360, 30, 8])
def test_moltens_ripple_keeps_its_bright_band_inside_the_pool(w):
    from comicspec.foundry import BRIGHT
    svg = _prop("molten", x=300, w=w, glow=False)
    ripple = re.search(r'<g><path d="([^"]+)" fill="' + BRIGHT + r'".*?values="([^"]+)"', svg)
    xs = [float(v) for v in re.findall(r"-?[\d.]+", ripple.group(1))[::2]]
    shifts = [float(step.split()[0]) for step in ripple.group(2).split(";")]
    assert 300 - w/2 <= min(xs) + min(shifts) and max(xs) + max(shifts) <= 300 + w/2


def test_moltens_glow_lies_above_its_surface_under_the_metal():
    from comicspec.foundry import BRIGHT, METAL
    els = list(ET.fromstring(f"<svg>{_prop('molten', x=300, w=200, top=380)}</svg>"))
    halo = next(i for i, e in enumerate(els) if e.tag == "path" and e.get("fill") == BRIGHT)
    assert halo < next(i for i, e in enumerate(els) if e.get("fill") == METAL)
    # the upper half of an ellipse: from its left end to its right end at the surface, swept over the top
    m = re.fullmatch(r"M([-\d.]+) ([-\d.]+) A([\d.]+) ([\d.]+) 0 0 1 ([-\d.]+) ([-\d.]+)Z", els[halo].get("d"))
    x1, y1, rx, _, x2, y2 = map(float, m.groups())
    assert y1 == y2 == 380 and x1 < x2 and x2 - x1 == pytest.approx(2*rx)


@pytest.mark.parametrize("pool_top", [380, 300])
def test_the_foundrys_floor_and_kerb_run_as_deep_as_its_pool(pool_top):
    from comicspec.foundry import BOTTOM, STEEL
    rects = [r for r in ET.fromstring(f"<svg>{_foundry(pool_top=pool_top)}</svg>").iter("rect")
             if r.get("fill") == "#3A332E" or (r.get("fill") == STEEL and r.get("stroke-width") == "2.2")]   # floor, kerb
    assert len(rects) == 2 and all(float(r.get("y")) + float(r.get("height")) == BOTTOM for r in rects)


def test_the_foundrys_floor_seams_run_towards_the_reader():
    from comicspec.scenes import GROUND
    seams = re.search(r'<path d="([^"]+)" fill="none" stroke="#2B2624"', _foundry()).group(1)
    ends = [float(y) for y in re.findall(r"L-?[\d.]+ (-?[\d.]+)", seams)]
    assert ends.count(GROUND + 100) >= 10


def test_the_foundry_keeps_its_windows_braces_and_seams_inside_the_hall():
    from comicspec.foundry import LEFT, RIGHT
    xs = [float(x) for d in re.findall(r' d="([^"]+)"', _foundry(pool=False, ladle=False))
          for x in re.findall(r"[ML](-?[\d.]+) ", d)]
    xs += [float(m[0]) + float(m[1]) for m in re.findall(r'<rect x="(-?[\d.]+)" y="[-\d.]+" width="([\d.]+)"',
                                                         _foundry(pool=False, ladle=False))]
    assert LEFT <= min(xs) and max(xs) <= RIGHT


# ---------------- quantum and blockchain props ----------------
def _prop(name, **kw):
    from comicspec.spec import _props
    return _props([{"type": name, **kw}])


@pytest.mark.parametrize("name, kw", [("quantum", {}), ("quantum", {"plates": 2, "glow": False}), ("qubit", {}),
                                      ("chain", {}), ("chain", {"blocks": 1}), ("chain", {"broken": 3}),
                                      ("padlock", {}), ("padlock", {"broken": True}), ("keyboard", {}),
                                      ("screen", {})])
def test_each_computing_prop_renders(name, kw):
    ET.fromstring(f"<svg>{_prop(name, **kw)}</svg>")


@pytest.mark.parametrize("plates", [2, 5, 7])
def test_the_cryostat_hangs_as_many_plates_as_asked(plates):
    from comicspec.scenes import GOLD
    assert len(re.findall(f'<ellipse [^>]*fill="{GOLD}"', _prop("quantum", plates=plates))) == plates


def test_a_qubits_arrow_drops_its_stem_only_when_too_short_for_one():
    stem = lambda **kw: re.search(r'L[-\d.]+ [-\d.]+" fill="none" stroke="#4F7FD9"', _prop("qubit", **kw))
    assert stem(r=40, theta=0) and not stem(r=20, theta=90, phi=90)


def test_the_cryostat_narrows_downwards_and_has_all_its_parts():
    from comicspec.scenes import COPPER, GOLD, GOLD_DARK
    svg = _prop("quantum")
    rx = [float(r) for r in re.findall(rf'<ellipse [^>]*rx="([\d.]+)" [^>]*fill="{GOLD}"', svg)]
    assert rx == sorted(rx, reverse=True) and len(set(rx)) == len(rx)
    assert f'stroke="{COPPER}"' in svg and f'stroke="{GOLD_DARK}"' in svg   # cables and rods
    assert 'width="18" height="6" fill="#3A404A"' in svg   # the chip


def test_the_qubit_and_the_chart_carry_their_arrowheads():
    assert re.search(r'Z" fill="#4F7FD9" stroke="#4F7FD9"', _prop("qubit"))
    assert re.search(r'Z" fill="#2E9E5B" stroke="#2E9E5B"', _prop("screen", show="chart"))


@pytest.mark.parametrize("name, s", [("screen", 1.5), ("keyboard", 3)])
def test_screen_and_keyboard_stand_where_and_as_large_as_asked(name, s):
    from comicspec.geometry import f
    assert _prop(name, x=123, y=234, s=s).startswith(f'<g transform="translate({f(123)} {f(234)}) scale({f(s)})">')


def test_the_screens_picture_fits_the_monitor_and_its_shows_are_listed_once():
    from comicspec.ai import MONITOR_SCREEN, _device
    from comicspec.scenes import INK, SHOWS, _SHOWS
    x, y, w, h = MONITOR_SCREEN
    assert f'x="{x}" y="{y}" width="{w}" height="{h}"' in _device("monitor", INK)
    assert SHOWS == tuple(_SHOWS) == ("code", "chart", "alert", "blueprint", "dials")


def test_the_cryostat_glows_only_when_asked():
    assert "#BFE6FF" in _prop("quantum") and "#BFE6FF" not in _prop("quantum", glow=False)


@pytest.mark.parametrize("bad", [1, 8, 2.5, True, "five"])
def test_a_cryostat_with_a_bad_number_of_plates_is_refused(bad):
    with pytest.raises(ValueError, match="plates must be a whole number from 2 to 7"):
        _prop("quantum", plates=bad)


def _arrow_tip(svg, color="#4F7FD9"):
    m = re.search(rf'd="M([-\d.]+) ([-\d.]+) L([-\d.]+) ([-\d.]+)" fill="none" stroke="{color}"', svg)
    return float(m[3]) - float(m[1]), float(m[4]) - float(m[2])


@pytest.mark.parametrize("theta, phi, sx, sy", [(0, 0, 0, -1), (180, 0, 0, 1), (90, 0, 1, 0), (90, 180, -1, 0),
                                                (90, 90, 0, .3), (90, 270, 0, -.3)])
def test_a_qubits_arrow_points_where_its_angles_say(theta, phi, sx, sy):
    dx, dy = _arrow_tip(_prop("qubit", x=100, y=100, r=40, theta=theta, phi=phi))
    assert (dx, dy) == (pytest.approx(40*sx, abs=.1), pytest.approx(40*sy, abs=.1))   # phi 90 comes towards us


def test_a_small_qubits_arrowhead_shrinks_with_it():
    head = lambda svg: re.search(r'd="M([-\d.]+) ([-\d.]+) L([-\d.]+) ([-\d.]+) L[^"]*Z" fill="#4F7FD9"', svg)
    for r in (12, 30):
        m = head(_prop("qubit", x=100, y=100, r=r, theta=0))
        assert math.dist(map(float, m.groups()[:2]), map(float, m.groups()[2:])) == pytest.approx(min(9, .3*r), abs=.1)


def _blocks(svg):
    return re.findall(r'<rect x="([-\d.]+)" [^>]*fill="#F4F1EC"', svg)


def _chips(svg):
    from comicspec.scenes import HASHES
    return re.findall(rf'<rect x="([-\d.]+)" [^>]*fill="({"|".join(HASHES)})"', svg)


@pytest.mark.parametrize("blocks", [1, 4, 7])
def test_each_block_carries_the_hash_of_the_one_before(blocks):
    svg = _prop("chain", blocks=blocks)
    assert len(_blocks(svg)) == blocks
    chips = [c for _, c in _chips(svg)]   # own, then (from the second block) the previous block's
    own, prev = chips[0::2][:1] + chips[1::2], chips[2::2]
    assert len(chips) == 2*blocks - 1 and prev == own[:-1]


def test_a_broken_chain_snaps_only_the_link_named():
    whole, broken = _prop("chain", blocks=4, w=64), _prop("chain", blocks=4, w=64, broken=2)
    link = re.compile(r'<ellipse cx="([-\d.]+)" [^>]*fill="none" stroke="#8A929C"')
    assert len(link.findall(whole)) == 3
    assert link.findall(broken) == [link.findall(whole)[0], link.findall(whole)[2]]   # links 1 and 3 stay whole
    right_of_block_2 = float(_blocks(broken)[1]) + 64
    assert f'd="M{right_of_block_2 - 4:.1f} ' in broken   # the snapped end starts at block 2
    assert _blocks(whole) == _blocks(broken) and _chips(whole) == _chips(broken)   # the blocks' hashes still match


@pytest.mark.parametrize("kw, msg", [({"blocks": 1, "broken": 1}, "a single block has no link to break"),
                                     ({"blocks": 0}, "blocks must be from 1 to 7"), ({"blocks": 8}, "from 1 to 7"),
                                     ({"blocks": 3, "broken": 3}, "from 1 to 2, or 0"), ({"broken": -1}, "or 0"),
                                     ({"blocks": 2.5}, "whole number"), ({"broken": True}, "whole number")])
def test_a_chain_with_bad_counts_is_refused(kw, msg):
    with pytest.raises(ValueError, match=msg):
        _prop("chain", **kw)


def test_a_broken_padlock_springs_its_shackle_and_tilts():
    whole, broken = _prop("padlock"), _prop("padlock", broken=True)
    assert "M-14 -34 V-48 A14 14 0 0 1 14 -48 V-34" in whole and "rotate" not in whole
    assert "M-14 -34 V-48 A14" not in broken and "rotate(8 0 0)" in broken


def test_the_desk_keyboard_is_the_one_figures_hold():
    from comicspec.held import keyboard as held
    from comicspec.scenes import INK
    assert held(-17, 6, 1, INK, None) in _prop("keyboard")


SHOW_MARKS = {"code": "#1E2430", "chart": "#D5DCE3", "alert": "#F7D9D5", "blueprint": "#1F4E8C", "dials": "#22303C"}


@pytest.mark.parametrize("show", sorted(SHOW_MARKS))
def test_each_screen_shows_its_own_picture_on_the_monitor(show):
    from comicspec.ai import _device
    from comicspec.scenes import INK
    svg = _prop("screen", show=show)
    assert _device("monitor", INK) in svg and SHOW_MARKS[show] in svg
    assert all(m not in svg for k, m in SHOW_MARKS.items() if k != show)


def test_a_chart_trends_up_in_green_or_down_in_red():
    def line(svg):
        m = re.search(r'd="M([-\d.]+) ([-\d.]+) (L[-\d. L]+)" fill="none" stroke="(#2E9E5B|#D6453A)"', svg)
        return float(m[2]), float(m[3].split()[-1]), m[4]
    y0, y1, up = line(_prop("screen", show="chart"))
    assert _prop("screen", show="chart") == _prop("screen", show="chart", trend="up")
    assert y1 < y0 and up == "#2E9E5B"
    y0, y1, down = line(_prop("screen", show="chart", trend="down"))
    assert y1 > y0 and down == "#D6453A"


@pytest.mark.parametrize("kw, msg", [({"show": "film"}, "show must be one of code, chart, alert, blueprint, dials"),
                                     ({"show": None}, "show must be one of"),
                                     ({"show": "chart", "trend": "sideways"}, "trend must be up or down"),
                                     ({"show": "code", "trend": "up"}, "trend goes with show: chart, not show: code")])
def test_a_screen_with_a_bad_show_or_trend_is_refused(kw, msg):
    with pytest.raises(ValueError, match=msg):
        _prop("screen", **kw)


def test_an_unknown_prop_key_is_refused():
    with pytest.raises(ValueError, match="^screen has no ai: use x, y, s"):
        _prop("screen", ai="claudia")


# ---------------- expressions ----------------
@pytest.mark.parametrize("kw, msg", [
    ({"mouth": "grinn"}, r"mouth: no 'grinn'; use one of smile, open, o, flat, frown, grin, gritted, wavy, pout"),
    ({"brows": "cross"}, r"brows: no 'cross'; use one of neutral, up, angry, worried"),
    ({"eyes": "sparkel"}, r"eyes: no 'sparkel'; use one of open, wide, happy, closed, narrow, dot, sparkle, tearful, half"),
    ({"eyes": ["open", "grni"]}, r"eyes: no 'grni'"),
    ({"eyes": ["open"]}, r"eyes takes one value or a \[left, right\] pair"),
    ({"brows": ["up", "angyr"]}, r"brows: no 'angyr'"),
    ({"brows": ["up"]}, r"brows takes one value or a \[left, right\] pair"),
    ({"mouth": "none"}, r"mouth: no 'none'"),
    ({"gaze": "sideways"}, r"gaze: no 'sideways'; use one of left, right, up, down, reader"),
    ({"marks": ["vien"]}, r"marks: no 'vien'; use one of vein, blush-lines, shock, gloom"),
    ({"marks": "gloomy"}, r"marks: no 'gloomy'"),
    ({"marks": {"vein": True}}, r"marks takes a list of vein, blush-lines, shock, gloom"),
])
def test_an_unknown_expression_is_refused(kw, msg):
    with pytest.raises(ValueError, match=msg):
        figure(**kw)
    with pytest.raises(ValueError, match=msg):
        cephalopod(**kw)


def test_an_unknown_expression_in_a_cast_file_fails_the_render(tmp_path):
    (tmp_path / "cast").mkdir()
    (tmp_path / "cast" / "ana.yaml").write_text("mouth: grinn\n")
    spec = tmp_path / "s.yaml"
    spec.write_text("page: {width: 400, tiers: [{h: 200, panels: [{w: 1}]}]}\ncast: {ana: {from: ana}}\n"
                    "panels: [{camera: [310, 250, 1], figures: [{who: ana}]}]\n")
    with pytest.raises(ValueError, match="mouth: no 'grinn'"):
        to_svg(load(spec))


def test_a_blank_figure_still_draws_without_a_face():
    assert "#2A1E18" not in figure(blank=True)


# ---------------- balloons ----------------
def _one_balloon(**b):
    return {"page": {"width": 400, "tiers": [{"h": 200, "panels": [{"w": 1}]}]},
            "cast": {"ana": {"x": 300, "y": 330}},
            "panels": [{"camera": [310, 250, 1], "figures": [{"who": "ana"}],
                        "balloons": [{"text": "Hola, qué tal.", "at": [.5, .2], **b}]}]}


def test_a_balloon_with_both_speaker_and_tail_to_is_refused():
    with pytest.raises(ValueError, match=r'balloon "Hola, qué tal.": speaker and tail_to both aim the tail; keep one'):
        to_svg(_one_balloon(speaker="ana", tail_to=[300, 200]))


@pytest.mark.parametrize("b", [{"speaker": "ana"}, {"tail_to": [300, 200]}, {}])
def test_a_balloon_with_one_aim_or_none_renders(b):
    ET.fromstring(to_svg(_one_balloon(**b)))


# ---------------- brows ----------------
def _brows(svg, yaw):
    """Each brow as ((x, y) of its inner end, (x, y) of its outer end), inner being the end nearer the nose."""
    nose, out = 24*math.sin(math.radians(yaw)), []
    for m in re.finditer(r'd="M([-\d.]+) ([-\d.]+) L([-\d.]+) ([-\d.]+)"[^>]*stroke-width="1.8"', svg):
        a, b = (float(m[1]), float(m[2])), (float(m[3]), float(m[4]))
        out.append((a, b) if abs(a[0] - nose) < abs(b[0] - nose) else (b, a))
    return out


@pytest.mark.parametrize("yaw", [0, 30, -30])
@pytest.mark.parametrize("brows, inner", [("angry", "lower"), ("worried", "higher")])
def test_angry_brows_lower_their_inner_ends_and_worried_ones_raise_them(yaw, brows, inner):
    bs = _brows(face({**DEF, "yaw": yaw, "brows": brows}, yaw), yaw)
    assert len(bs) == 2
    for (ix, iy), (ox, oy) in bs:   # screen y grows downwards
        assert (iy > oy) if inner == "lower" else (iy < oy)


@pytest.mark.parametrize("yaw", [0, 40, -40])
@pytest.mark.parametrize("brows", ["neutral", "angry", "worried", "up"])
def test_brows_are_drawn_over_a_fringe(yaw, brows):
    svg = head({**DEF, "yaw": yaw, "fringe": True, "brows": brows, "hair": "#123456"})[1]
    bangs = svg.rindex('fill="#123456" stroke="#123456"')
    at = [m.start() for m in re.finditer(r'<path d="M[-\d.]+ [-\d.]+ L[-\d.]+ [-\d.]+"[^>]*stroke-width="1.8"', svg)]
    assert len(at) == 2 and all(a > bangs for a in at)
    halos = re.findall(r'<path d="(M[^"]+)" fill="none" stroke="#F6DCC0" stroke-width="3.4"', svg)   # skin under each
    assert halos == re.findall(r'<path d="(M[^"]+)"[^>]*stroke-width="1.8"', svg[bangs:])


def test_brows_stay_under_the_bangs_without_a_fringe():
    svg = head({**DEF, "brows": "angry", "hair": "#123456"})[1]
    at = [m.start() for m in re.finditer(r'<path d="M[-\d.]+ [-\d.]+ L[-\d.]+ [-\d.]+"[^>]*stroke-width="1.8"', svg)]
    assert len(at) == 2 and all(a < svg.index('fill="#123456" stroke="#123456"') for a in at)


# ---------------- faces ----------------
from comicspec.figure import EYES, MOUTHS, MARKS, face_marks  # noqa: E402

NEW_EYES = ("sparkle", "tearful", "half", "glint")
NEW_MOUTHS = ("grin", "gritted", "wavy", "pout", "leer", "smirk")


@pytest.mark.parametrize("eyes", NEW_EYES)
def test_a_new_eye_draws_its_iris_on_each_side_and_alone_in_a_pair(eyes):
    iris = "#ABCDEF"
    assert figure(eyes=eyes, iris=iris).count(iris) == 2
    assert figure(eyes=[eyes, "closed"], iris=iris).count(iris) == 1


def test_every_eye_draws_differently():
    assert len({figure(eyes=e) for e in EYES}) == len(EYES)


def test_a_sparkling_eye_has_a_star_and_a_tearful_one_a_tear():
    assert figure(eyes="sparkle").count('fill="#fff"') > figure(eyes="open").count('fill="#fff"')
    assert "#8CC8EA" in figure(eyes="tearful") and "#8CC8EA" not in figure(eyes="open")


@pytest.mark.parametrize("eyes", NEW_EYES)
def test_a_new_eye_collapses_to_a_dot_when_degraded(eyes):
    assert figure(eyes=eyes, degrade=.5) == figure(eyes="open", degrade=.5)


def _pupils(svg, colour):
    return [(float(e.get("cx")), float(e.get("cy"))) for e in ET.fromstring(f"<svg>{svg}</svg>").iter()
            if e.tag in ("ellipse", "circle") and e.get("fill") == colour]


@pytest.mark.parametrize("eyes", ["open", "wide", "half", "sparkle", "tearful"])
@pytest.mark.parametrize("gaze, axis, sign", [("left", 0, -1), ("right", 0, 1), ("up", 1, -1), ("down", 1, 1)])
def test_gaze_moves_each_pupil_the_way_it_names(eyes, gaze, axis, sign):
    colour = "#ABCDEF"   # the iris, or for a wide eye the pupil, drawn in the line colour
    kw = {"lc": colour} if eyes == "wide" else {"iris": colour}
    ahead, moved = _pupils(figure(eyes=eyes, **kw), colour), _pupils(figure(eyes=eyes, gaze=gaze, **kw), colour)
    assert len(ahead) == len(moved) == 2
    if (eyes, gaze) == ("half", "up"):   # its iris already meets the lid, so it stays where it is
        assert moved == ahead
    else:
        assert all((m[axis] - a[axis])*sign > .5 for a, m in zip(ahead, moved))


@pytest.mark.parametrize("eyes", ["happy", "closed", "narrow", "dot"])
def test_gaze_leaves_an_eye_without_a_pupil_alone(eyes):
    assert figure(eyes=eyes, gaze="left") == figure(eyes=eyes)


def test_a_pair_of_brows_draws_each_side():
    left, right = sorted(_brows(face({**DEF, "brows": ["up", "neutral"]}, 0), 0), key=lambda b: b[0][0])
    assert left[0][1] < right[0][1]   # the reader's left brow is raised: higher on screen
    assert face({**DEF, "brows": ["angry", "angry"]}, 0) == face({**DEF, "brows": "angry"}, 0)


@pytest.mark.parametrize("brows", [["up", "neutral"], ["worried", "angry"]])
def test_a_pair_of_brows_is_drawn_over_a_fringe_too(brows):
    svg = head({**DEF, "fringe": True, "brows": brows, "hair": "#123456"})[1]
    bangs = svg.rindex('fill="#123456" stroke="#123456"')
    assert len(_brows(svg[bangs:], 0)) == 2


def test_every_mouth_draws_differently():
    assert len({figure(mouth=m) for m in MOUTHS}) == len(MOUTHS)


@pytest.mark.parametrize("mouth", ["grin", "gritted", "leer"])
def test_a_grin_and_gritted_teeth_show_teeth(mouth):
    assert 'fill="#fff"' in face({**DEF, "eyes": "closed", "mouth": mouth}, 0)
    assert 'fill="#fff"' not in face({**DEF, "eyes": "closed", "mouth": "smile"}, 0)


@pytest.mark.parametrize("mouth", NEW_MOUTHS)
def test_a_new_mouth_fades_with_the_mouth(mouth):
    assert figure(mouth=mouth, degrade=1) == figure(mouth="smile", degrade=1)


@pytest.mark.parametrize("mark", MARKS)
def test_each_mark_draws_and_a_single_name_is_a_list_of_one(mark):
    assert figure(marks=[mark]) != figure()
    assert figure(marks=mark) == figure(marks=[mark])


def test_marks_draw_together():
    one = {m: figure(marks=[m]) for m in MARKS}
    assert figure(marks=list(MARKS)) not in one.values()


def _mark_x(svg, colour):
    xs = [float(x) for x in re.findall(rf'd="M([-\d.]+) [-\d.]+[^"]*"[^>]*stroke="{re.escape(colour)}"', svg)]
    return sum(xs)/len(xs)


@pytest.mark.parametrize("mark, colour, draw", [("vein", "#C8302C", face_marks), ("gloom", "#2E2A4A", face_marks),
                                               ("blush-lines", "#D0574A", face)])
def test_a_mark_turns_with_the_head(mark, colour, draw):
    left = _mark_x(draw({**DEF, "eyes": "closed", "marks": [mark]}, -50), colour)
    right = _mark_x(draw({**DEF, "eyes": "closed", "marks": [mark]}, 50), colour)
    assert left < right


def test_vein_and_gloom_are_drawn_over_the_hair():
    svg = head({**DEF, "marks": ["vein", "gloom"], "hair": "#123456"})[1]
    assert svg.index("#C8302C") > svg.rindex("#123456") and svg.index("#2E2A4A") > svg.rindex("#123456")


def test_shock_lines_sit_outside_the_head_and_clear_of_spiky_hair():
    lines = re.findall(r'd="M([-\d.]+) ([-\d.]+) L([-\d.]+) ([-\d.]+)"[^>]*stroke-width="1.5"', face_marks({**DEF, "marks": ["shock"]}, 0))
    assert len(lines) == 8
    spike = 24*1.07*1.38   # the tip of a spike: the hair cap's radius, and the spike's length beyond it
    assert all(math.hypot(float(x), float(y)) > spike for line in lines for x, y in (line[:2], line[2:]))


@pytest.mark.parametrize("mark", MARKS)
def test_a_mark_fades_away_when_degraded(mark):
    assert figure(marks=[mark], degrade=1) == figure(degrade=1)


def test_a_cephalopod_takes_the_new_face():
    kw = dict(eyes="sparkle", brows=["up", "neutral"], mouth="grin", gaze="up", marks=["vein", "blush-lines"])
    ET.fromstring(f"<svg>{cephalopod(**kw)}</svg>")
    assert cephalopod(**kw) != cephalopod()
    assert "#C8302C" in cephalopod(marks=["vein"]) and "#2E2A4A" in cephalopod(marks=["gloom"])


@pytest.mark.parametrize("kw", [{"blank": True}, {"cutout": "back"}])
def test_a_face_without_features_draws_no_marks_and_no_gaze(kw):
    assert figure(**kw, marks=list(MARKS), gaze="left") == figure(**kw)


@pytest.mark.parametrize("yaw", [0, 30, 55, 62, 70, 80])
def test_gritted_teeth_keep_their_gaps_apart_as_the_head_turns(yaw):
    svg = face({**DEF, "eyes": "closed", "mouth": "gritted"}, yaw)
    gaps = [float(x) for x in re.findall(r" M([-\d.]+) [-\d.]+ V", svg)]
    assert 1 <= len(gaps) <= 5
    assert all(b - a >= 1.8 for a, b in zip(gaps, gaps[1:]))


def _whites(svg):
    """Each white catchlight's (x, y, r): a circle's centre and radius, or a star's centre and its tips' reach."""
    out = []
    for e in ET.fromstring(f"<svg>{svg}</svg>").iter():
        if e.get("fill") != "#fff" or e.tag not in ("circle", "path"):
            continue
        if e.tag == "circle":
            out.append((float(e.get("cx")), float(e.get("cy")), float(e.get("r"))))
        else:
            nums = [float(v) for v in re.findall(r"[-\d.]+", e.get("d"))]
            xs, ys = nums[0::2], nums[1::2]
            out.append(((max(xs) + min(xs))/2, (max(ys) + min(ys))/2, (max(xs) - min(xs))/2))
    return out


@pytest.mark.parametrize("yaw", [0, 40, -40, 54])
@pytest.mark.parametrize("gaze", [None, "left", "right", "up", "down", "reader"])
@pytest.mark.parametrize("eyes", ["open", "sparkle", "tearful", "half"])
def test_catchlights_stay_inside_the_eye_whatever_the_gaze(eyes, gaze, yaw):
    svg = face({**DEF, "eyes": eyes, "gaze": gaze, "mouth": "flat", "blush": False}, yaw)
    balls = [(float(e.get("cx")), float(e.get("cy")), float(e.get("rx")), float(e.get("ry")))
             for e in ET.fromstring(f"<svg>{face({**DEF, 'mouth': 'flat', 'blush': False}, yaw)}</svg>").iter("ellipse")
             if e.get("fill") == "#2A1E18"]   # the open eye's outline, which every one of these eyes shares
    slack = .15   # coordinates are written to one decimal place
    def inside(x: float, y: float, r: float) -> bool:
        ex, ey, rx, ry = min(balls, key=lambda b: abs(b[0] - x))
        return (all(((x + a - ex)/(rx + slack))**2 + ((y + b - ey)/(ry + slack))**2 <= 1
                    for a, b in ((r, 0), (-r, 0), (0, r), (0, -r)))
                and (eyes != "half" or y - r >= ey - slack))   # a half eye's sits in the lower half, under the lid
    still = _whites(face({**DEF, "eyes": eyes, "mouth": "flat", "blush": False}, yaw))
    moved = _whites(svg)
    assert len(moved) == len(still)
    for c, s in zip(moved, still):
        # A catchlight that fits its eye looking ahead stays inside it whatever the gaze. One that doesn't (the far
        # eye seen nearly side-on is narrower than the smallest catchlight) stays where it was before gaze existed.
        assert inside(*c) if inside(*s) else c == s, (c, s)


@pytest.mark.parametrize("yaw", [0, 40, -40])
@pytest.mark.parametrize("gaze", [None, "left", "right", "up", "down", "reader"])
@pytest.mark.parametrize("eyes", ["open", "sparkle", "tearful", "half"])
def test_the_iris_stays_inside_the_eye_whatever_the_gaze(eyes, gaze, yaw):
    iris = "#ABCDEF"
    root = ET.fromstring(f"<svg>{face({**DEF, 'mouth': 'flat', 'blush': False}, yaw)}</svg>")
    balls = [(float(e.get("cx")), float(e.get("cy")), float(e.get("rx")), float(e.get("ry")))
             for e in root.iter("ellipse") if e.get("fill") == "#2A1E18"]
    irises = [e for e in ET.fromstring(f"<svg>{face({**DEF, 'eyes': eyes, 'gaze': gaze, 'iris': iris}, yaw)}</svg>").iter("ellipse")
              if e.get("fill") == iris]
    assert len(irises) == len(balls) == 2
    for e in irises:
        cx, cy, rx, ry = (float(e.get(a)) for a in ("cx", "cy", "rx", "ry"))
        ex, ey, bx, by = min(balls, key=lambda b: abs(b[0] - cx))
        for t in range(0, 360, 15):   # points round the iris, each inside the eyeball
            x, y = cx + rx*math.cos(math.radians(t)), cy + ry*math.sin(math.radians(t))
            assert ((x - ex)/(bx + .15))**2 + ((y - ey)/(by + .15))**2 <= 1, (t, x, y)
            if eyes == "half":
                assert y >= ey - .15


def test_a_tear_drops_from_the_outer_corner_over_the_blush():
    svg = face({**DEF, "eyes": "tearful"}, 0)
    drops = [float(x) for x in re.findall(r'd="M([-\d.]+) [-\d.]+ q2 4', svg)]
    assert len(drops) == 2 and drops[0] < -10 and drops[1] > 10   # beyond each eye, away from the nose
    assert svg.index("#8CC8EA") > svg.index("#E88A7A") and svg.rindex("#8CC8EA") > svg.rindex("#E88A7A")   # each over its blush


@pytest.mark.parametrize("yaw", [50, -50])
def test_the_vein_is_on_the_temple_nearer_the_reader(yaw):
    xs = [float(x) for x in re.findall(r"M([-\d.]+) [-\d.]+ Q", face_marks({**DEF, "marks": ["vein"]}, yaw))]
    edge = 24*.8*math.sin(math.radians(abs(yaw)))   # where the far temple's vein would sit
    assert abs(sum(xs)/len(xs)) < edge - 4


@pytest.mark.parametrize("mark", MARKS)
def test_a_mark_is_gone_by_the_time_the_eyes_go(mark):
    assert figure(marks=[mark], degrade=.4) == figure(degrade=.4)


def _path_points(d):
    """The end points of an M/L/V/Q path, enough to tell where a mark lies."""
    pts, x, y = [], 0.0, 0.0
    for cmd, args in re.findall(r"([MLVQ])([^MLVQZ]*)", d):
        v = [float(n) for n in re.findall(r"[-\d.]+", args)]
        if cmd == "V":
            y = v[-1]
        else:
            x, y = v[-2], v[-1]
        pts.append((x, y))
    return pts


@pytest.mark.parametrize("species", list(SPECIES))
@pytest.mark.parametrize("yaw", [0, 30, -30, 60, -90])
def test_a_cephalopods_vein_and_gloom_stay_on_its_mantle(species, yaw):
    from comicspec.cephalopod import mantle_outline
    from comicspec.geometry import inside
    fy, k = SPECIES[species]["face"]
    svg = face_marks({**CEPH_DEF, "species": species, "marks": ["vein", "gloom"]}, yaw, wide=SPECIES[species]["marks"], shock=False)
    outline = mantle_outline({"species": species, "yaw": yaw, "x": 0, "y": 0})
    from comicspec.geometry import clearance
    pts = [(x*k, fy + y*k) for d in re.findall(r'd="([^"]+)"', svg) for x, y in _path_points(d)]
    assert pts and all(inside(pt, outline) and clearance(pt, outline) >= 1.6*k/2 for pt in pts)   # a stroke's width inside


@pytest.mark.parametrize("species", list(SPECIES))
@pytest.mark.parametrize("yaw", [0, 60, 75, 90, -90])
def test_a_cephalopods_shock_lines_radiate_round_its_whole_mantle(species, yaw):
    from comicspec.cephalopod import mantle_outline
    from comicspec.geometry import hull, inside
    svg = cephalopod(species=species, marks=["shock"], x=0, y=0, yaw=yaw)
    # every short two-point stroke but the brows (1.8): the mantle's shock lines, and no others round the face
    lines = re.findall(r'd="M([-\d.]+) ([-\d.]+) L([-\d.]+) ([-\d.]+)"[^>]*stroke-width="(?!1\.8")[\d.]+"', svg)
    assert len(lines) == 8
    s = abs(math.sin(math.radians(yaw)))
    extra = {"octopus": [], "squid": [(0, -178), (46*max(.3, abs(math.cos(math.radians(yaw)))), -126)],
             "cuttlefish": [(r*math.cos(math.radians(t)), -46 + 48.5*math.sin(math.radians(t)))
                            for t in range(0, 360, 10) for r in [40 + 12*s + 8.5]]}[species]
    extra += [(-x, y) for x, y in extra]
    body = hull(mantle_outline({"species": species, "yaw": yaw, "x": 0, "y": 0}) + extra)   # the mantle, fins and frill
    assert not any(inside((float(a), float(b)), body) or inside((float(c), float(e)), body) for a, b, c, e in lines)


# ---------------- PNG output ----------------
import shutil  # noqa: E402
import struct  # noqa: E402
from comicspec import png as _png  # noqa: E402

ROOT = Path(__file__).parent.parent
needs_rsvg = pytest.mark.skipif(shutil.which("rsvg-convert") is None, reason="rsvg-convert isn't installed")


def test_rsvg_runs_with_the_bundled_fonts():
    env = {"PATH": "/bin"}
    argv, run_env = _png.rsvg_command("a.svg", "b.png", ROOT / "fonts" / "fonts.conf", env)
    assert argv == ["rsvg-convert", "a.svg", "-o", "b.png"]
    assert run_env == {"PATH": "/bin", "PANGOCAIRO_BACKEND": "fc",
                       "FONTCONFIG_FILE": str((ROOT / "fonts" / "fonts.conf").resolve())}
    assert Path(run_env["FONTCONFIG_FILE"]).is_absolute() and env == {"PATH": "/bin"}


def test_rsvg_runs_with_the_system_fonts_when_the_bundled_ones_are_missing(tmp_path):
    assert _png.rsvg_command("a.svg", "b.png", tmp_path / "fonts.conf", {"PATH": "/bin"})[1] == {"PATH": "/bin"}


def test_png_output_without_rsvg_convert_says_what_to_install(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(_png.shutil, "which", lambda name: None)
    assert cli_main(["render", str(ROOT / "specs" / "bucle.yaml"), "-o", str(tmp_path / "x.png")]) == 1
    assert "librsvg" in capsys.readouterr().err and not (tmp_path / "x.png").exists()


def _png_size(path):
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", data[16:24])


@needs_rsvg
@pytest.mark.parametrize("args, name", [(["render", "specs/bucle.yaml"], "bucle"), (["sheet", "cast/tom.yaml"], "tom")])
def test_render_and_sheet_write_a_png_as_wide_as_the_page(args, name, tmp_path, capsys):
    out = tmp_path / f"{name}.png"
    assert cli_main([args[0], str(ROOT / args[1]), "-o", str(out)]) == 0
    assert _png_size(out)[0] == 1216 and "comicspec:" not in capsys.readouterr().err   # lint lines name the spec


@needs_rsvg
def test_png_format_names_files_in_an_output_folder(tmp_path):
    assert cli_main(["render", str(ROOT / "specs" / "bucle.yaml"), str(ROOT / "specs" / "comic.yaml"),
                     "-o", str(tmp_path), "--format", "png"]) == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == ["bucle.png", "comic.png"]


@needs_rsvg
def test_a_png_without_the_bundled_fonts_warns(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(_png, "FONTS_CONF", tmp_path / "nowhere" / "fonts.conf")
    assert cli_main(["render", str(ROOT / "specs" / "bucle.yaml"), "-o", str(tmp_path / "x.png")]) == 0
    assert "uses the system's fonts" in capsys.readouterr().err


# ---------------- lettering lint ----------------
from comicspec.lint import BORDER_GAP, CAPTION_GAP, border_gap, caption_gap, problems, tail_crosses, tail_on_head  # noqa: E402
from comicspec.geometry import clearance, inside  # noqa: E402
from comicspec.spec import lint  # noqa: E402
from comicspec.figure import head_outline  # noqa: E402
from comicspec.cephalopod import mantle_outline  # noqa: E402


def _lint_spec(balloons, figures=({"who": "ana"},), cast=None):
    """A 400 × 300 panel whose camera puts scene (310, 200) at its centre, (200, 150): ana's head (scene centre
    (310, 226), radius 25.7) lands at about (200, 176)."""
    return {"page": {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "cast": cast or {"ana": {"x": 310, "y": 330}},
            "panels": [{"camera": [310, 200, 1], "figures": list(figures), "balloons": balloons}]}


def test_well_placed_lettering_gives_no_warnings():
    assert lint(_lint_spec([{"text": "Hola.", "at": [.5, .15], "width": 100, "speaker": "ana"}])) == []


def test_a_tail_that_ends_on_a_head_is_flagged():
    # a speaker's tail stops short of their head, unless the balloon sits too near it for any tail to
    assert lint(_lint_spec([{"text": "Hola.", "at": [.5, .45], "width": 100, "speaker": "ana"}])) == \
        ['panel 1, "Hola.": tail ends on ana\'s head']


def test_a_tail_on_an_unnamed_figure_or_a_cephalopod_names_what_it_can():
    figs = [{"x": 310, "y": 330}]
    assert lint(_lint_spec([{"text": "Hola.", "at": [.5, .35], "width": 100, "tail_to": [310, 226]}], figs)) == \
        ['panel 1, "Hola.": tail ends on a head']
    cast = {"olga": {"kind": "cephalopod", "x": 310, "y": 330}}
    assert lint(_lint_spec([{"text": "Hola.", "at": [.5, .3], "width": 100, "tail_to": [310, 280]}], [{"who": "olga"}],
                           cast)) == ['panel 1, "Hola.": tail ends on olga\'s head']


def test_an_off_panel_tail_ends_on_the_border_not_on_a_head():
    b = {"outline": [(0, 0), (10, 0), (10, 10)], "root": (5, 5), "tip": (50, 50), "offpanel": True}
    head = ("ana", [(40, 40), (60, 40), (60, 60), (40, 60)])
    assert tail_on_head(b, [head]) is None and tail_on_head({**b, "offpanel": False}, [head]) == head


def test_a_tail_that_crosses_another_balloon_is_flagged():
    bs = [{"text": "Primero hablo yo, que llegué antes.", "at": [.15, .12], "width": 90, "tail_to": [450, 250]},
          {"text": "En medio.", "at": [.5, .4], "width": 80}]
    assert 'panel 1, "Primero hablo yo, que…": tail crosses balloon 2' in lint(_lint_spec(bs, figures=()))


def test_a_tail_inside_its_own_balloon_crosses_nothing():
    own = [(0, 0), (100, 0), (100, 100), (0, 100)]
    b = {"outline": own, "root": (50, 50), "tip": (90, 50), "offpanel": False}
    assert tail_crosses(b, [{"outline": [(60, 40), (200, 40), (200, 60), (60, 60)]}]) is None


def test_a_balloon_over_or_against_the_border_is_flagged():
    over = lint(_lint_spec([{"text": "Arriba.", "at": [.5, 0], "width": 100}], figures=()))
    assert over == ['panel 1, "Arriba.": balloon runs over the panel border']
    square = [(0, 0), (100, 0), (100, 100), (0, 100)]
    near = {"outline": [(50, 5), (50, 50)]}   # its stroke reaches to y = 2.5: 2.5 px clear of the top edge
    assert border_gap(near, square) == pytest.approx(2.5) and border_gap(near, square) < BORDER_GAP
    assert border_gap(near, square[::-1]) == pytest.approx(2.5)   # either winding


def test_a_balloon_within_8_px_of_the_border_is_a_tangent():
    square = [(0, 0), (100, 0), (100, 100), (0, 100)]
    b = {"outline": [(50, 9.5), (50, 50)], "root": (50, 50), "tip": None, "offpanel": False}   # 7 px clear
    assert BORDER_GAP == 8
    assert problems([b], [], square) == [(0, "balloon touches the panel border (7.0 px clear; leave 8)")]
    assert problems([{**b, "outline": [(50, 10.5), (50, 50)]}], [], square) == []


def test_a_balloon_over_or_near_a_caption_is_flagged():
    b = {"outline": [(40, 40), (60, 40), (60, 60), (40, 60)], "root": (50, 50), "tip": None, "offpanel": False}
    panel = [(0, 0), (300, 0), (300, 300), (0, 300)]
    far, near, over, round_it = (100, 40, 160, 60), (68, 40, 160, 60), (55, 45, 160, 60), (30, 30, 70, 70)
    assert caption_gap(b, far) == pytest.approx(40 - 2.5 - 1.1) and caption_gap(b, near) == pytest.approx(8 - 3.6)
    assert caption_gap(b, over) < 0 and caption_gap(b, round_it) < 0   # a corner inside, and the balloon inside
    assert caption_gap(b, (45, 45, 55, 55)) < 0   # the caption inside the balloon
    assert caption_gap(b, (70, 70, 90, 90)) == pytest.approx(math.hypot(10, 10) - 3.6)   # corner to corner
    assert caption_gap(b, (30, 49, 70, 51)) < 0   # a thin caption across it: no corner or outline point inside either
    assert problems([b], [], panel, captions=[far]) == []
    assert problems([b], [], panel, captions=[far, near]) == \
        [(0, f"balloon touches caption 2 (4.4 px clear; leave {CAPTION_GAP})")]
    assert problems([b], [], panel, captions=[over]) == [(0, "balloon lies over caption 1")]


def test_the_lint_reads_a_panels_captions_in_both_layouts():
    spec = _lint_spec([{"text": "Hola.", "at": [.3, .2], "width": 100}], figures=())
    spec["panels"][0]["captions"] = [{"text": "MIENTRAS TANTO", "at": [.02, .5], "width": 150}]
    assert lint(spec) == []
    spec["panels"][0]["captions"][0]["at"] = [.1, .16]
    assert lint(spec) == ['panel 1, "Hola.": balloon lies over caption 1']
    tiers = spec["page"]["tiers"]
    spec["mobile"] = {"tiers": tiers, "panels": {1: {"captions": [{"at": [.02, .7]}]}}}
    assert lint(spec) == ['panel 1, "Hola.": balloon lies over caption 1']
    spec["panels"][0]["captions"][0]["at"] = [.02, .7]
    spec["mobile"] = {"tiers": tiers, "panels": {1: {"captions": [{"at": [.1, .16]}]}}}
    assert [m for m in lint(spec) if "caption" in m] == ['mobile: panel 1, "Hola.": balloon lies over caption 1']


def test_the_border_gap_follows_a_slanted_edge():
    slanted = [(0, 0), (120, 0), (80, 100), (0, 100)]   # the right edge leans in towards the bottom
    b = {"outline": [(70, 80)]}
    edge = abs((80 - 120)*(80 - 0) - (100 - 0)*(70 - 120))/math.hypot(-40, 100)
    assert border_gap(b, slanted) == pytest.approx(min(edge, 20, 70) - 2.5)


def test_inside_a_polygon():
    tri = [(0, 0), (10, 0), (0, 10)]
    assert inside((2, 2), tri) and not inside((8, 8), tri) and not inside((-1, 1), tri)


@pytest.mark.parametrize("pose", [{}, {"tilt": 25, "lean": -10, "s": .7}, {"degrade": .6, "seed": 3}])
def test_the_head_outline_surrounds_the_mouth(pose):
    p = {"x": 300, "y": 330, **pose}
    assert inside(mouth(p), head_outline(p))


def test_an_edge_cutout_has_a_thin_head():
    xs = [x for x, _ in head_outline({"x": 300, "y": 330, "cutout": "edge"})]
    assert max(xs) - min(xs) < 5


@pytest.mark.parametrize("yaw", [0, 90, -90])
@pytest.mark.parametrize("species", SPECIES)
def test_the_mantle_outline_surrounds_the_mouth(species, yaw):
    # side-on, the mouth sits on the mantle's silhouette, as it is drawn: within 3 px of the outline's inside
    p = {"species": species, "x": 300, "y": 330, "tilt": 15, "yaw": yaw}
    outline, (mx, my) = mantle_outline(p), ceph_voice(p)
    cx, cy = sum(x for x, _ in outline)/len(outline), sum(y for _, y in outline)/len(outline)
    d = math.hypot(cx - mx, cy - my)
    assert inside((mx + 3*(cx - mx)/d, my + 3*(cy - my)/d), outline)
    if yaw:   # the face's bulge widens it towards the side it faces
        upright, front = mantle_outline({**p, "tilt": 0}), mantle_outline({**p, "tilt": 0, "yaw": 0})
        assert max(x*yaw/90 for x, _ in upright) > max(x*yaw/90 for x, _ in front)


def test_render_prints_lint_warnings_and_still_succeeds(tmp_path, capsys):
    spec = tmp_path / "s.yaml"
    spec.write_text(yaml.safe_dump(_lint_spec([{"text": "Arriba.", "at": [.5, 0], "width": 100}], figures=())))
    assert cli_main(["render", str(spec), "-o", str(tmp_path / "s.svg")]) == 0
    assert capsys.readouterr().err == f'{spec}: panel 1, "Arriba.": balloon runs over the panel border\n'


@pytest.mark.parametrize("yaw", [0, 40, -40])
def test_glasses_are_drawn_over_a_fringe_and_over_the_brows(yaw):
    svg = head({**DEF, "yaw": yaw, "fringe": True, "glasses": True, "brows": "angry", "hair": "#123456"})[1]
    bangs = svg.rindex('fill="#123456" stroke="#123456"')
    rims = [m.start() for m in re.finditer(r'<rect [^>]*stroke-width="1.6"', svg)]
    brows = [m.start() for m in re.finditer(r'<path d="M[-\d.]+ [-\d.]+ L[-\d.]+ [-\d.]+"[^>]*stroke-width="1.8"', svg)]
    assert len(rims) == 2 and min(rims) > max(brows) > bangs


@pytest.mark.parametrize("pose", [dict(blank=True), dict(cutout="back")])
def test_a_face_without_eyes_gets_no_brows_over_a_fringe(pose):
    svg = figure(fringe=True, brows="angry", **pose)
    assert 'stroke-width="3.4"' not in svg
    assert not re.search(r'<path d="M[-\d.]+ [-\d.]+ L[-\d.]+ [-\d.]+"[^>]*stroke-width="1.8"', svg)


def test_a_tail_with_a_target_and_offpanel_is_checked_against_heads():
    b = balloon("Hola.", 200, 100, 100, target=(200, 176), offpanel=(200, 300))
    assert b["offpanel"] is False and balloon("Hola.", 200, 100, 100, offpanel=(200, 300))["offpanel"] is True


def test_the_border_gap_is_measured_from_the_drawn_border():
    square = [(0, 0), (100, 0), (100, 100), (0, 100)]
    near = {"outline": [(50, 10), (50, 50)]}
    assert border_gap(near, square) == pytest.approx(7.5) and border_gap(near, square, 3) == pytest.approx(6)


# ---------------- tails stop short of the speaker's head ----------------
def _ring(cx, cy, r, n=36):
    return [(cx + r*math.cos(2*math.pi*i/n), cy + r*math.sin(2*math.pi*i/n)) for i in range(n)]


def _clear(pt, polygon):
    """How far pt lies outside the polygon's edges (negative inside)."""
    return -clearance(pt, polygon) if inside(pt, polygon) else clearance(pt, polygon)


@pytest.mark.parametrize("kind", ["normal", "burst", "small", "chat"])
def test_a_tail_stops_short_of_the_head_it_would_reach(kind):
    head = _ring(200, 176, 25.7)
    b = balloon("Hola.", 200, 105, 100, target=(200, 193), kind=kind, avoid=head)
    assert _clear(b["tip"], head) >= lettering.HEAD_GAP + lettering.TAIL_INK - 1e-6   # paper between the inks
    assert b["tip"][1] > b["root"][1] + 8   # still a tail, pointing down at the speaker


def test_a_tail_that_stops_short_anyway_is_drawn_as_before():
    head = _ring(200, 176, 25.7)
    far = dict(text="Hola.", cx=200, cy=45, maxw=100, target=(200, 193))
    assert balloon(**far, avoid=head) == balloon(**far)


def test_a_balloon_too_near_the_head_keeps_its_tail_for_the_lint_to_flag():
    head = _ring(200, 176, 25.7)
    near = dict(text="Hola.", cx=200, cy=140, maxw=100, target=(200, 193))
    assert balloon(**near, avoid=head) == balloon(**near)


def test_a_tail_is_never_cut_below_the_minimum_to_clear_the_head(monkeypatch):
    # the balloon's bottom sits about 17 px above the head: only a tail shorter than MIN_TAIL would leave it
    # HEAD_GAP of paper
    head = _ring(200, 176, 25.7)
    near = dict(text="Hola.", cx=200, cy=115, maxw=100, target=(200, 193))
    assert balloon(**near, avoid=head) == balloon(**near)
    monkeypatch.setattr(lettering, "MIN_TAIL", 0)
    assert balloon(**near, avoid=head) != balloon(**near)


def test_a_speakers_tail_stops_short_of_their_head_in_a_spec():
    spec = _lint_spec([{"text": "Hola.", "at": [.5, .35], "width": 100, "speaker": "ana"}])
    assert lint(spec) == []
    ET.fromstring(to_svg(spec))


# ---------------- the head as drawn, hair included ----------------
from comicspec.figure import INK_PAD, head_drawn, head_silhouette  # noqa: E402
from comicspec.lint import head_gap  # noqa: E402


def _drawn_through(svg):
    """The points the head's filled M, L and Q paths (the face, hair cap, bangs, spikes, a ponytail or long hair)
    are drawn through, curves sampled. Lines drawn on the face, and the cap's arcs, are left out."""
    pts = []
    for d in re.findall(r'<path d="([^"]+)" fill="(?!none")', svg):
        if re.search(r"[^MLQZ\d\s.\-e]", d):
            continue
        at = None
        for cmd, nums in re.findall(r"([MLQZ])([^MLQZ]*)", d):
            v = [float(n) for n in nums.split()]
            if cmd in "ML":
                at = (v[0], v[1]); pts.append(at)
            elif cmd == "Q":
                (cx, cy), end = (v[0], v[1]), (v[2], v[3])
                pts += [((1-t)**2*at[0] + 2*(1-t)*t*cx + t*t*end[0], (1-t)**2*at[1] + 2*(1-t)*t*cy + t*t*end[1])
                        for t in (i/16 for i in range(1, 17))]
                at = end
    return pts


@pytest.mark.parametrize("extra", [{}, {"pitch": 25}, {"degrade": .2, "seed": 3}, {"fringe": True}, {"greying": 1},
                                   {"head": "round"}, {"head": "long"}, {"head": "square"}])
@pytest.mark.parametrize("yaw", [0, 60, -60, 180])
@pytest.mark.parametrize("hairstyle", ["short", "spiky", "pony", "long", "wavy"])
def test_the_drawn_head_holds_every_line_of_hair_and_face(hairstyle, yaw, extra):
    q = {**DEF, "hairstyle": hairstyle, "yaw": yaw, **extra}
    outline = head_drawn(q)
    back, front = head(q)
    pts = _drawn_through(back + front)
    assert len(pts) > 20
    # each point on a line, and the half of the line's stroke beyond it
    assert all(inside(pt, outline) and clearance(pt, outline) >= INK_PAD - .15 for pt in pts)


def test_spiky_hair_stands_beyond_the_old_head_outline():
    p = {"x": 310, "y": 330, "hairstyle": "spiky"}
    assert min(y for _, y in head_silhouette(p)) < min(y for _, y in head_outline(p)) - 10
    card = {**p, "cutout": "edge"}   # a cutout's head is its card, and the card's ink
    assert all(inside(pt, head_silhouette(card)) and clearance(pt, head_silhouette(card)) > .9
               for pt in head_outline(card))


def _page(pts):   # _lint_spec's camera: scene to page
    return [(x - 110, y - 50) for x, y in pts]


def test_a_tail_stops_short_of_spiky_hair_where_the_old_outline_let_it_land_on_it():
    p = {"x": 310, "y": 330, "hairstyle": "spiky"}
    drawn, old = _page(head_silhouette(p)), _page(head_outline(p))
    target = _page([mouth(p)])[0]
    b = balloon("Hola.", 200, 80, 100, target=target, avoid=drawn)
    assert head_gap(b, drawn) >= lettering.HEAD_GAP - 1e-6
    assert b["tip"][1] > b["root"][1] + 8   # still a tail, pointing down at the speaker
    assert head_gap(balloon("Hola.", 200, 80, 100, target=target, avoid=old), drawn) < 0   # on the spikes


def test_a_speakers_tail_clears_their_spiky_hair_in_a_spec():
    spec = _lint_spec([{"text": "Hola.", "at": [.5, .27], "width": 100, "speaker": "ana"}],
                      cast={"ana": {"x": 310, "y": 330, "hairstyle": "spiky"}})
    assert lint(spec) == []


def _tipped(tip):
    return {"outline": [(150, 20), (250, 20), (250, 60), (150, 60)], "root": (200, 60), "tip": tip, "offpanel": False}


def test_the_lint_flags_a_tail_on_spiky_hair_beyond_the_old_outline():
    p = {"x": 310, "y": 330, "hairstyle": "spiky"}
    drawn, old = _page(head_silhouette(p)), _page(head_outline(p))
    top = min(drawn, key=lambda pt: pt[1])
    tip = (top[0], top[1] + 3)   # on a spike, well outside the hair cap's circle
    assert not inside(tip, old)
    panel = [(0, 0), (400, 0), (400, 300), (0, 300)]
    assert problems([_tipped(tip)], [("ana", drawn)], panel) == [(0, "tail ends on ana's head")]


def test_the_lint_flags_a_tail_that_stops_too_near_a_head():
    p = {"x": 310, "y": 330, "hairstyle": "spiky"}
    drawn = _page(head_silhouette(p))
    top = min(drawn, key=lambda pt: pt[1])
    panel = [(0, 0), (400, 0), (400, 300), (0, 300)]
    near = (top[0], top[1] - lettering.TAIL_INK - 3)   # 3 px of paper between the tail's ink and the spike
    assert problems([_tipped(near)], [("ana", drawn)], panel) == \
        [(0, f"tail stops 3.0 px from ana's head (leave {lettering.HEAD_GAP})")]
    assert problems([_tipped(near)], [(None, drawn)], panel)[0][1].endswith("from a head (leave 8)")
    clear = (top[0], top[1] - lettering.TAIL_INK - lettering.HEAD_GAP - .1)
    assert problems([_tipped(clear)], [("ana", drawn)], panel) == []


def test_a_tail_to_a_point_that_stops_by_spiky_hair_is_flagged_in_a_spec():
    # a tail aimed at a point isn't stopped short, so the lint says when it ends by someone's hair
    bs = [{"text": "Hola.", "at": [.5, .15], "width": 100, "tail_to": [310, 242]}]
    assert lint(_lint_spec(bs, cast={"ana": {"x": 310, "y": 330, "hairstyle": "spiky"}})) == \
        ['panel 1, "Hola.": tail stops 3.0 px from ana\'s head (leave 8)']
    assert lint(_lint_spec(bs, cast={"ana": {"x": 310, "y": 330}})) == []   # short hair: well clear


@pytest.mark.parametrize("species", SPECIES)
def test_the_mantle_a_tail_stops_short_of_includes_its_outline(species):
    from comicspec.spec import _mantle_drawn
    p = {"species": species, "x": 300, "y": 330, "s": 2}
    drawn = _mantle_drawn(p)
    assert all(inside(pt, drawn) and .75 < clearance(pt, drawn) < 1.5 for pt in mantle_outline(p))   # its ink no wider for `s`


def test_a_tail_to_a_point_is_not_stopped_short():
    cast = {"ana": {"x": 310, "y": 330}, "bea": {"x": 160, "y": 330}}
    near = [{"who": "ana"}, {"who": "bea"}]
    spec = _lint_spec([{"text": "Hola.", "at": [.5, .35], "width": 100, "tail_to": [310, 226]}], near, cast)
    assert lint(spec) == ['panel 1, "Hola.": tail ends on ana\'s head']


def _circles(b):
    """A thought balloon's trail, as (x, y, r) read from its shapes after the cloud."""
    out = []
    for d in b["shapes"][1:]:
        x0, y, r = (float(v) for v in re.match(r"M(-?[\d.]+) (-?[\d.]+) A(-?[\d.]+)", d).groups())
        out.append((x0 + r, y, r))
    return out


def test_a_thought_balloon_is_a_cloud_with_a_trail_of_shrinking_circles():
    b = balloon("Hmm.", 200, 80, 100, target=(200, 300), kind="thought")
    cloud = b["shapes"][0]
    assert cloud.count("Q") >= 8 and "A" not in cloud   # scallops, not an oval
    trail = _circles(b)
    assert len(trail) >= 3
    assert [r for *_, r in trail] == sorted((r for *_, r in trail), reverse=True)   # each smaller than the last
    assert [y for _, y, _ in trail] == sorted(y for _, y, _ in trail)               # running towards the target
    for (x0, y0, r0), (x1, y1, r1) in zip(trail, trail[1:]):
        assert math.hypot(x1 - x0, y1 - y0) - r0 - r1 >= lettering.TRAIL_GAP - 1e-6   # apart, never merged
    x, y, r = trail[-1]
    assert b["tip"] == pytest.approx((x, y + r), abs=.1)   # the path's points are written to one decimal
    assert b["root"][1] < trail[0][1] - trail[0][2] + .1


def test_a_thought_trail_stops_short_of_the_head_it_would_reach():
    head = _ring(200, 176, 25.7)
    b = balloon("Hmm.", 200, 60, 100, target=(200, 193), kind="thought", avoid=head)
    assert _clear(b["tip"], head) >= lettering.HEAD_GAP + lettering.TAIL_INK - .1
    assert all(_clear((x, y), head) > r for x, y, r in _circles(b))


def test_a_long_thought_trail_takes_more_circles_up_to_six():
    short = _circles(balloon("Hmm.", 200, 80, 100, target=(200, 200), kind="thought"))
    long_ = _circles(balloon("Hmm.", 200, 80, 100, target=(200, 500), kind="thought"))
    longest = _circles(balloon("Hmm.", 200, 80, 100, target=(200, 2000), kind="thought"))
    assert 3 <= len(short) < len(long_) <= len(longest) == 6


def test_a_thought_trail_with_no_room_still_has_three_circles_for_the_lint_to_flag():
    b = balloon("Hmm.", 200, 80, 100, target=(200, 110), kind="thought")
    assert len(_circles(b)) == 3


@pytest.mark.parametrize("dx, dy", [(1, 0), (-1, 0), (0, 1), (.7, .7)])
def test_a_thought_trail_with_no_room_still_heads_for_its_target(dx, dy):
    """A target just past the cloud's scallops gives the trail no length; it still runs towards the target."""
    b = balloon("Hmm.", 100, 50, 100, kind="thought")
    edge = max(abs((x - 100)*dx + (y - 50)*dy) for x, y in b["outline"])
    b = balloon("Hmm.", 100, 50, 100, target=(100 + dx*(edge + 8), 50 + dy*(edge + 8)), kind="thought")
    (x0, y0), (x1, y1) = [c[:2] for c in _circles(b)[:2]]
    assert (x1 - x0)*dx + (y1 - y0)*dy > 0 and abs((x1 - x0)*dy - (y1 - y0)*dx) < 1e-6 + .2


def test_a_thought_balloon_without_a_target_has_no_trail():
    b = balloon("Hmm.", 200, 80, 100, kind="thought")
    assert len(b["shapes"]) == 1 and b["tip"] is None and b["root"] is None


def test_a_thought_balloon_refuses_offpanel():
    with pytest.raises(ValueError, match="a thought balloon can't take offpanel"):
        balloon("Hmm.", 200, 80, 100, kind="thought", offpanel=(0, 80))
    spec = _lint_spec([{"text": "Hmm.", "at": [.5, .15], "width": 100, "kind": "thought", "offpanel": "top-left"}])
    with pytest.raises(ValueError, match=r'^panel 1, balloon 1 "Hmm\.": a thought balloon can\'t take offpanel'):
        to_svg(spec)


def test_a_thought_trail_on_a_head_or_across_a_balloon_is_flagged():
    on_head = _lint_spec([{"text": "Hmm.", "at": [.5, .45], "width": 100, "speaker": "ana", "kind": "thought"}])
    assert lint(on_head) == ['panel 1, "Hmm.": tail ends on ana\'s head']
    bs = [{"text": "Primero pienso yo, que llegué antes.", "at": [.15, .12], "width": 90, "tail_to": [450, 250],
           "kind": "thought"}, {"text": "En medio.", "at": [.5, .4], "width": 80}]
    assert 'panel 1, "Primero pienso yo, que…": tail crosses balloon 2' in lint(_lint_spec(bs, figures=()))


def test_a_well_placed_thought_balloon_gives_no_warnings():
    spec = _lint_spec([{"text": "Hmm.", "at": [.5, .15], "width": 100, "speaker": "ana", "kind": "thought"}])
    assert lint(spec) == []
    ET.fromstring(to_svg(spec))


def _lettering_group(svg):
    return re.search(r'<g font-family="Kalam, cursive"[^>]*>', svg)[0]


@pytest.mark.parametrize("kind", ["normal", "small", "burst", "dashed", "thought"])
def test_an_italic_balloon_is_lettered_in_italics_and_keeps_its_emphasis(kind):
    b = {"text": "Over *here*.", "at": [.5, .15], "width": 100, "kind": kind}
    upright, slanted = (to_svg(_lint_spec([{**b, **extra}], figures=())) for extra in ({}, {"italic": True}))
    assert "font-style" not in _lettering_group(upright)
    assert 'font-style="italic"' in _lettering_group(slanted)
    larger = 14 if kind == "small" else 17.5   # a spec letters at 14, and `small` at .8 of that
    assert f'<tspan font-size="{larger:g}">HERE</tspan>' in slanted and f'<tspan font-size="{larger:g}">HERE</tspan>' in upright


def test_an_italic_chat_balloon_loads_the_chat_sans_in_italic():
    chat = {"text": "Copy that.", "at": [.5, .15], "width": 100, "kind": "chat"}
    upright, slanted = (_lint_spec([{**chat, **extra}], figures=()) for extra in ({}, {"italic": True}))
    assert "1,400" not in fonts_css(upright) and "ital,wght@0,400;0,600;0,700;1,400;1,700" in fonts_css(slanted)
    assert re.search(r'<g font-family="Atkinson Hyperlegible Next, sans-serif"[^>]*font-style="italic"', to_svg(slanted))


def test_a_chat_line_on_a_screen_refuses_italic():
    spec = {"page": {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "cast": {"claudia": {"kind": "ai"}},
            "panels": [{"screen": {"device": "phone", "who": "claudia"},
                        "balloons": [{"text": "Hi.", "kind": "chat", "italic": True}]}]}
    with pytest.raises(ValueError, match='^chat line "Hi.": a screen letters its chat lines as the app does'):
        to_svg(spec)
    spec["panels"][0]["balloons"][0]["italic"] = False
    ET.fromstring(to_svg(spec))


@pytest.mark.parametrize("value", [None, False])
def test_italic_null_or_false_letters_upright(value):
    spec = _lint_spec([{"text": "Hola.", "at": [.5, .15], "width": 100, "italic": value}], figures=())
    assert to_svg(spec) == to_svg(_lint_spec([{"text": "Hola.", "at": [.5, .15], "width": 100}], figures=()))


@pytest.mark.parametrize("value", [float("nan"), float("inf"), "yes", 1, [True]])
def test_italic_must_be_true_or_false(value):
    spec = _lint_spec([{"text": "Hola.", "at": [.5, .15], "width": 100, "italic": value}], figures=())
    with pytest.raises(ValueError, match=r'^panel 1, balloon 1 "Hola\.": italic must be true or false, not '):
        to_svg(spec)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), True, "shout", "Burst"])
def test_an_unknown_balloon_kind_is_refused(value):
    spec = _lint_spec([{"text": "Hola.", "at": [.5, .15], "kind": value}], figures=())
    with pytest.raises(ValueError, match=r'^panel 1, balloon 1 "Hola\.": kind must be one of normal, small, burst, '
                                         r'dashed, thought, chat, not '):
        to_svg(spec)


def test_a_null_balloon_kind_letters_a_normal_balloon():
    spec = _lint_spec([{"text": "Hola.", "at": [.5, .15], "kind": None}], figures=())
    assert to_svg(spec) == to_svg(_lint_spec([{"text": "Hola.", "at": [.5, .15], "kind": "normal"}], figures=()))


# ---------------- screen close-ups ----------------
from comicspec import screen as scr  # noqa: E402
from comicspec.ai import BEZEL  # noqa: E402

SCREEN_SPEC = """page: {width: 600, tiers: [{h: 400, panels: [{w: 1}]}]}
cast:
  claudia: {kind: ai, mark: "#4F7FD9"}
  ana: {x: 300, y: 330}
panels:
  - screen: %s
    balloons: %s
"""
ROWS = '[{text: "Can you keep this safe?", kind: chat}, {text: "Of course.", speaker: claudia, kind: chat}]'


def _screen_svg(screen="{device: phone, who: claudia}", balloons=ROWS):
    return to_svg(yaml.safe_load(SCREEN_SPEC % (screen, balloons)))


def test_a_tablet_is_a_device_an_ai_can_be_on():
    assert "tablet" in DEVICES
    svg = ai_figure(device="tablet", mark="#123456")
    assert "#123456" in svg and svg != ai_figure(device="phone", mark="#123456")
    x, y = ai_voice({"device": "tablet", "x": 0, "y": 0})
    assert x == 0 and -100 < y < -20   # the mark sits on the screen, above the surface


def test_chat_rows_stack_in_order_with_the_ai_on_the_left():
    box = (0, 0, 600, 400)
    laid = scr.chat_rows([("Can you keep this safe?", False, None, 14), ("Of course.", True, None, 14),
                          ("Thanks.", False, None, 14)], box, "phone")
    tops = [min(y for _, y in b["outline"]) for b, _, _ in laid]
    assert tops == sorted(tops) and len(set(tops)) == 3
    (user, s1, a1), (ai, s2, a2), _ = laid
    assert (s1, s2) == ("right", "left") and a1 is None and a2 is not None
    x0, _, x1, _ = scr.screen_rect(box, "phone")
    assert max(x for x, _ in user["outline"]) > (x0 + x1)/2 > max(x for x, _ in ai["outline"])
    assert a2[0] < min(x for x, _ in ai["outline"])   # the avatar sits left of the AI's bubble
    assert all(user["tip"] is None for user, _, _ in laid)   # rows have no tails


def test_a_screen_panel_draws_the_device_the_rows_and_the_avatar():
    svg = _screen_svg()
    assert svg.count('width="30" height="30" rx="9" fill="#4F7FD9"') == 1   # one avatar, for one AI line
    assert f'fill="{scr.SENT}"' in svg   # the person's bubble, tinted
    assert "Can you keep this safe?" in svg and "Of course." in svg
    assert "CAN YOU" not in svg   # screen text keeps sentence case


@pytest.mark.parametrize("device", scr.SCREEN_DEVICES)
def test_each_device_frames_the_screen_inside_the_panel(device):
    x0, y0, x1, y1 = scr.screen_rect((10, 20, 400, 300), device)
    assert 10 < x0 < x1 < 410 and 20 < y0 < y1 < 320
    svg = _screen_svg(f"{{device: {device}, who: claudia}}")
    assert f'fill="{BEZEL}"' in svg


@pytest.mark.parametrize("screen, balloons, message", [
    ("{device: monitor, who: claudia}", ROWS, "device must be one of phone, tablet, laptop"),
    ("{device: phone, who: ana, state: thinking}", ROWS, "state sets an AI's mark, and ana is a person"),
    ("{device: phone, who: nobody}", ROWS, "no cast member 'nobody'"),
    ("{device: phone, who: claudia, colour: red}", ROWS, "screen has no colour"),
    ("laptop", ROWS, "screen must be a mapping with device and who"),
    ("{device: phone, who: claudia}", '[{text: "Hi.", kind: chat, at: [.5, .5]}]', "takes no at"),
    ("{device: phone, who: claudia}", "[" + ", ".join(['{text: "' + "word " * 30 + '", kind: chat}'] * 6) + "]",
     "doesn't fit on the screen"),
])
def test_a_screen_panel_refuses_what_it_cannot_draw(screen, balloons, message):
    with pytest.raises(ValueError, match=message):
        _screen_svg(screen, balloons)


@pytest.mark.parametrize("key", ["camera: [0, 0, 1]", "figures: [{who: ana}]", "background: plain"])
def test_a_screen_panel_takes_no_camera_figures_or_background(key):
    spec = yaml.safe_load(SCREEN_SPEC % ("{device: phone, who: claudia}", ROWS) + "    " + key + "\n")
    with pytest.raises(ValueError, match="screen panel"):
        to_svg(spec)


def test_a_screen_panel_keeps_ordinary_balloons_where_they_are_put():
    off = '{text: "Read it back to me.", at: [.5, .9], width: 160, offpanel: bottom-center}'
    svg = _screen_svg(balloons=ROWS[:-1] + ", " + off + "]")
    assert "READ IT BACK TO" in svg   # a spoken line, lettered as speech, in capitals


def test_the_lint_reads_screen_panels():
    from comicspec.spec import lint
    assert lint(yaml.safe_load(SCREEN_SPEC % ("{device: phone, who: claudia}", ROWS))) == []


def test_an_ai_mark_can_take_lashes_a_bow_and_rounder_corners():
    from comicspec.ai import mark
    plain = mark("idle", "#123456")
    dressed = mark("idle", "#123456", lashes=True, bow=True, corner=13)
    assert 'rx="9"' in plain and 'rx="13"' in dressed
    assert dressed.count('stroke="#fff"') == plain.count('stroke="#fff"') + 4   # two lashes at each outer corner
    assert dressed.count('fill="#fff" stroke="#1E1A16"') == 3   # a bow: two loops and a knot
    assert mark("idle", "#123456", lashes=False, bow=False, corner=9) == plain


@pytest.mark.parametrize("key, value, message", [("lashes", "yes", "lashes must be true or false"),
                                                  ("bow", 1, "bow must be true or false"),
                                                  ("corner", 16, "corner must be a number from 0 to 15")])
def test_an_ai_refuses_a_mark_it_cannot_draw(key, value, message):
    with pytest.raises(ValueError, match=message):
        ai_figure(**{key: value})


def test_the_screen_avatar_wears_the_ais_look():
    cast = '{kind: ai, mark: "#4F7FD9", bow: true, corner: 13}'
    svg = to_svg(yaml.safe_load((SCREEN_SPEC % ("{device: phone, who: claudia}", ROWS)).replace('{kind: ai, mark: "#4F7FD9"}', cast)))
    assert 'width="30" height="30" rx="13" fill="#4F7FD9"' in svg and 'fill="#fff" stroke="#1E1A16"' in svg


LAPTOP = "{device: laptop, who: claudia, window: %s}"


def test_a_window_draws_a_title_bar_with_three_buttons_and_its_title():
    svg = _screen_svg(LAPTOP % "{title: Claudia}")
    for colour in scr.BUTTONS:
        assert svg.count(f'fill="{colour}"') == 1
    assert ">Claudia</text>" in svg and f'fill="{scr.WINDOW["light"][0]}"' in svg


def test_a_window_with_no_title_draws_the_bar_alone():
    svg = _screen_svg(LAPTOP % "true")
    bare = _screen_svg("{device: laptop, who: claudia}")
    assert all(f'fill="{c}"' in svg for c in scr.BUTTONS) and svg.count("<text") == bare.count("<text")


def test_a_dark_window_draws_a_dark_bar_and_body():
    svg = _screen_svg(LAPTOP % "{title: Chat, theme: dark}")
    bar, body = scr.WINDOW["dark"][:2]
    assert f'fill="{bar}"' in svg and f'fill="{body}"' in svg


def test_a_windows_title_is_escaped():
    assert ">Q&amp;A &lt;3</text>" in _screen_svg(LAPTOP % '{title: "Q&A <3"}')


def test_chat_rows_start_below_the_title_bar():
    box, rows = (0, 0, 600, 400), [("Hi.", False, None, 14)]
    top = lambda laid: min(y for _, y in laid[0][0]["outline"])
    bare = scr.chat_rows(rows, box, "laptop")
    barred = scr.chat_rows(rows, box, "laptop", window={"title": None, "theme": "light"})
    assert top(barred) == pytest.approx(top(bare) + scr.BAR)


def test_a_window_title_loads_the_chat_font_without_chat_lines():
    from comicspec.spec import fonts_css
    spec = yaml.safe_load(SCREEN_SPEC % (LAPTOP % "{title: Claudia}", "[]"))
    assert "Atkinson" in fonts_css(spec)
    assert "0,600" in fonts_css(spec)   # the weight the title is drawn in, so the browser doesn't stand one in


NARROW = (0, 0, 240, 200)   # a laptop screen 204 px wide: a title centred on it has 72 px, 8 px clear of the buttons


@pytest.mark.parametrize("title", ["Claudia", "Claudia AI"])   # ten characters are the most that fit
def test_a_window_title_that_fits_its_bar_is_drawn(title):
    assert f">{title}</text>" in scr.screen_art(NARROW, "laptop", window={"title": title, "theme": "light"})


@pytest.mark.parametrize("title", ["Claudia, AI", "Asistente de IA: conversación nueva"])   # eleven are too many
def test_a_window_title_too_wide_for_its_bar_is_refused(title):
    with pytest.raises(ValueError, match=f"window title \"{title}\": it doesn't fit "
                                         "between the title bar's buttons and icons"):
        scr.screen_art(NARROW, "laptop", window={"title": title, "theme": "light"})


@pytest.mark.parametrize("screen, message", [
    ("{device: phone, who: claudia, window: true}", "needs device: laptop"),
    (LAPTOP % "{colour: red}", "window has no colour"),
    (LAPTOP % "{theme: blue}", "theme must be light or dark"),
    (LAPTOP % "{title: 3}", "title must be text"),
    (LAPTOP % "3", "window must be true or a mapping"),
])
def test_a_window_refuses_what_it_cannot_draw(screen, message):
    with pytest.raises(ValueError, match=message):
        _screen_svg(screen)



# --- a usage meter and a limit banner on a screen ---

def _contrast(a, b):
    def lum(h):
        c = [int(h[i:i + 2], 16)/255 for i in (1, 3, 5)]
        r, g, b = [v/12.92 if v <= .03928 else ((v + .055)/1.055)**2.4 for v in c]
        return .2126*r + .7152*g + .0722*b
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + .05)/(lo + .05)


def test_a_meter_sits_in_the_title_bar_left_of_the_icons():
    svg = _screen_svg("{device: laptop, who: claudia, window: {title: Claudia}, meter: 41}")
    assert ">41%</text>" in svg and 'fill="#2E9E5B"' in svg
    x1 = scr.screen_rect((0, 0, 600, 400), "laptop")[2]
    track = re.search(r'<rect x="([\d.]+)" y="[\d.]+" width="38" height="8" rx="4" fill="none"', svg)
    assert track and float(track[1]) + scr.METER_W <= x1 - 52   # clear of the sidebar icon
    assert float(track[1]) > 300   # in the right half of the bar
    assert '<rect x="0" y="0" width="600" height="400"' not in svg


@pytest.mark.parametrize("pct, fill", [(41, "#2E9E5B"), (70, "#2E9E5B"), (71, "#F2B544"), (90, "#F2B544"),
                                       (91, "#D6453A"), (100, "#D6453A")])
def test_a_meter_fills_green_then_amber_past_70_and_red_past_90(pct, fill):
    svg = scr._meter(0, 0, pct, "#888", "#000", "#000")
    assert f'fill="{fill}"' in svg and f">{pct}%</text>" in svg


def test_an_empty_meter_draws_only_its_track():
    svg = scr._meter(0, 0, 0, "#888", "#000", "#000")
    assert svg.count("<rect") == 1 and ">0%</text>" in svg


def test_without_a_title_bar_the_meter_takes_a_strip_and_the_rows_start_below_it():
    box, row = (0, 0, 600, 400), [("Hi.", False, None, 14)]
    plain = min(y for _, y in scr.chat_rows(row, box, "phone")[0][0]["outline"])
    for pct in (50, 0):   # an empty meter takes its strip too
        metered = min(y for _, y in scr.chat_rows(row, box, "phone", meter=pct)[0][0]["outline"])
        assert metered - plain == pytest.approx(scr.METER_H)
    assert ">50%</text>" in _screen_svg("{device: phone, who: claudia, meter: 50}")


def test_a_banner_runs_across_the_screen_and_the_rows_start_below_it():
    svg = _screen_svg("{device: laptop, who: claudia, window: true, banner: '429: usage limit reached.'}")
    assert ">429: usage limit reached.</text>" in svg and f'fill="{scr.BANNER_RED}"' in svg
    box, row = (0, 0, 600, 400), [("Hi.", False, None, 14)]
    barred = min(y for _, y in scr.chat_rows(row, box, "laptop", {"title": None, "theme": "light"})[0][0]["outline"])
    bannered = min(y for _, y in scr.chat_rows(row, box, "laptop", {"title": None, "theme": "light"},
                                               "429")[0][0]["outline"])
    assert bannered - barred == pytest.approx(scr.BANNER)


def test_a_banners_white_text_meets_the_contrast_wcag_asks():
    assert _contrast(scr.BANNER_RED, "#FFFFFF") >= 4.5


def test_a_banner_and_a_meter_stack_under_each_other_without_a_title_bar():
    box, row = (0, 0, 600, 400), [("Hi.", False, None, 14)]
    plain = min(y for _, y in scr.chat_rows(row, box, "tablet")[0][0]["outline"])
    both = min(y for _, y in scr.chat_rows(row, box, "tablet", None, "Stop.", 99)[0][0]["outline"])
    assert both - plain == pytest.approx(scr.BANNER + scr.METER_H)


def test_a_dark_window_letters_its_meter_in_its_own_ink():
    svg = _screen_svg("{device: laptop, who: claudia, window: {theme: dark}, meter: 5}")
    assert 'fill="#E8EAED">5%</text>' in svg


def test_a_title_that_fits_beside_the_icons_may_not_fit_beside_a_meter():
    title = "Claudia and the billing module refactor and part two"   # 53 characters: room for 63, not 42
    _screen_svg("{device: laptop, who: claudia, window: {title: %s}}" % title)
    with pytest.raises(ValueError, match="doesn't fit between"):
        _screen_svg("{device: laptop, who: claudia, window: {title: %s}, meter: 50}" % title)


@pytest.mark.parametrize("value", [".nan", ".inf", "-.inf", "true", "'41'", "-1", "101", "1" + "0" * 400])
def test_a_meter_takes_only_a_percentage(value):
    with pytest.raises(ValueError, match="meter must be a number from 0 to 100"):
        _screen_svg("{device: phone, who: claudia, meter: %s}" % value)


def test_a_null_meter_or_banner_draws_none():
    assert _screen_svg("{device: phone, who: claudia, meter: null, banner: null}") == _screen_svg()
    assert _screen_svg("{device: phone, who: claudia, banner: ''}") == _screen_svg()


def test_a_banner_takes_text_and_reads_a_number_as_text():
    assert ">429</text>" in _screen_svg("{device: phone, who: claudia, banner: 429}")
    with pytest.raises(ValueError, match="banner must be text"):
        _screen_svg("{device: phone, who: claudia, banner: true}")


def test_a_banner_too_long_for_the_screen_is_refused():
    with pytest.raises(ValueError, match="doesn't fit across the screen"):
        _screen_svg("{device: phone, who: claudia, banner: '%s'}" % ("limit " * 20))


@pytest.mark.parametrize("screen", ["{device: phone, who: claudia, meter: 0}",
                                    "{device: phone, who: claudia, banner: Stop.}"])
def test_a_meter_or_banner_loads_the_chat_font(screen):
    from comicspec.spec import CHAT_CSS, fonts_css
    spec = yaml.safe_load(SCREEN_SPEC % (screen, '[{text: "Hi.", at: [.5, .5]}]'))
    plain = yaml.safe_load(SCREEN_SPEC % ("{device: phone, who: claudia}", '[{text: "Hi.", at: [.5, .5]}]'))
    assert CHAT_CSS in fonts_css(spec) and CHAT_CSS not in fonts_css(plain)



# --- a battery on a screen ---

@pytest.mark.parametrize("pct, fill", [(100, "#2E9E5B"), (41, "#2E9E5B"), (40, "#F2B544"), (21, "#F2B544"),
                                       (20, "#D6453A"), (4, "#D6453A")])
def test_a_battery_fills_green_then_amber_at_40_and_red_at_20(pct, fill):
    svg = scr._meter(0, 0, pct, "#888", "#000", "#000", battery=True)
    assert f'fill="{fill}"' in svg and f">{pct}%</text>" in svg


def test_a_battery_is_a_squarer_track_with_a_nub_and_fills_to_its_charge():
    svg = scr._meter(0, 0, 4, "#888", "#000", "#000", battery=True)
    rects = [e for e in ET.fromstring(f"<svg>{svg}</svg>").iter("rect")]
    track, nub, charge = rects
    assert track.get("rx") == "1.5" and float(nub.get("x")) >= float(track.get("width"))
    assert float(charge.get("width")) == 3   # a low charge shows at least 3 px
    assert float(list(ET.fromstring(f"<svg>{scr._meter(0, 0, 50, '#888', '#000', '#000', battery=True)}</svg>")
                      .iter("rect"))[2].get("width")) == scr.METER_TRACK/2
    assert len(list(ET.fromstring(f"<svg>{scr._meter(0, 0, 4, '#888', '#000', '#000')}</svg>").iter("rect"))) == 2


def test_a_battery_takes_the_meters_place_on_a_screen():
    svg = _screen_svg("{device: laptop, who: claudia, window: {title: Tom}, battery: 4}")
    assert ">4%</text>" in svg and 'fill="#D6453A"' in svg
    metered = _screen_svg("{device: laptop, who: claudia, window: {title: Tom}, meter: 4}")
    assert 'fill="#D6453A"' not in metered   # the same charge as a meter reads green
    assert ">7%</text>" in _screen_svg("{device: phone, who: claudia, battery: 7}")   # in its strip without a bar


def test_a_screen_takes_a_meter_or_a_battery_not_both():
    with pytest.raises(ValueError, match="a meter and a battery take the same place"):
        _screen_svg("{device: phone, who: claudia, meter: 50, battery: 50}")


@pytest.mark.parametrize("value", [".nan", ".inf", "-.inf", "true", "'41'", "-1", "101", "1" + "0" * 400])
def test_a_battery_takes_only_a_percentage(value):
    with pytest.raises(ValueError, match="battery must be a number from 0 to 100"):
        _screen_svg("{device: phone, who: claudia, battery: %s}" % value)


def test_a_null_battery_draws_none_and_a_battery_loads_the_chat_font():
    from comicspec.spec import CHAT_CSS, fonts_css
    assert _screen_svg("{device: phone, who: claudia, battery: null}") == _screen_svg()
    spec = yaml.safe_load(SCREEN_SPEC % ("{device: phone, who: claudia, battery: 0}", '[{text: "Hi.", at: [.5, .5]}]'))
    assert CHAT_CSS in fonts_css(spec)


# --- a scrolled chat ---

MANY = "[" + ", ".join('{text: "Question %d?", kind: chat, speaker: claudia}, {text: "Yes.", kind: chat}' % n
                       for n in range(8)) + "]"


def _tops(laid):
    return [min(y for _, y in b["outline"]) for b, _, _ in laid]


def test_a_scrolled_chat_stacks_up_from_the_bottom_of_the_screen():
    box = (0, 0, 600, 400)
    rows = [("Tabs or spaces?", True, None, 14), ("Spaces.", False, None, 14), ("Sure?", True, None, 14)]
    laid = scr.chat_rows(rows, box, "phone", scroll=True)
    _, _, _, y1 = scr.screen_rect(box, "phone")
    assert max(y for _, y in laid[-1][0]["outline"]) == pytest.approx(y1 - scr.PAD, abs=.6)
    assert _tops(laid) == sorted(_tops(laid))   # still in order, top to bottom
    spoken = scr.chat_rows([("One.", False, None, 14), ("Two.", False, None, 14)], box, "phone", scroll=True)
    gap = _tops(spoken)[1] - max(y for _, y in spoken[0][0]["outline"])
    assert gap == pytest.approx(scr.GAP, abs=.6)   # spaced as an unscrolled chat is
    assert [side for _, side, _ in laid] == ["left", "right", "left"]


def test_a_scrolled_chat_too_long_for_the_screen_runs_off_the_top_of_the_chat():
    box = (0, 0, 600, 300)
    rows = [(f"Question {n}?", n % 2 == 0, None, 14) for n in range(12)]
    with pytest.raises(ValueError, match="or scroll it"):
        scr.chat_rows(rows, box, "laptop", {"title": None, "theme": "light"})
    laid = scr.chat_rows(rows, box, "laptop", {"title": None, "theme": "light"}, scroll=True)
    _, top, _, _ = scr.chat_clip(box, "laptop", {"title": None, "theme": "light"})
    assert _tops(laid)[0] < top < _tops(laid)[-1]


def test_a_line_too_wide_is_refused_scrolled_or_not():
    with pytest.raises(ValueError, match="shorten it"):
        scr.chat_rows([("x" * 80, False, None, 14)], (0, 0, 600, 400), "phone", scroll=True)   # one word


def test_the_chat_clip_starts_under_the_title_bar_banner_and_meter():
    box = (0, 0, 600, 400)
    x0, y0, x1, y1 = scr.screen_rect(box, "phone")
    assert scr.chat_clip(box, "phone") == (x0, y0, x1 - x0, y1 - y0)
    _, top, _, h = scr.chat_clip(box, "phone", None, "Stop.", 50)
    assert top == y0 + scr.BANNER + scr.METER_H and top + h == y1


def test_a_scrolled_screen_clips_its_rows_and_only_its_rows():
    svg = _screen_svg("{device: phone, who: claudia, scroll: true}",
                      MANY[:-1] + ', {text: "Spoken.", at: [.5, .9], width: 120}]')
    assert svg.count('<clipPath id="cs0">') == 1 and svg.count('clip-path="url(#cs0)"') == 1
    root = ET.fromstring(svg)
    group = next(g for g in root.iter("{http://www.w3.org/2000/svg}g") if g.get("clip-path") == "url(#cs0)")
    text = "".join(group.itertext())
    assert "Question 0?" in text and "Question 7?" in text and "SPOKEN." not in text
    assert "cs0" not in _screen_svg()


def test_the_lint_lets_a_scrolled_chat_run_under_the_title_bar():
    spec = yaml.safe_load(SCREEN_SPEC % ("{device: laptop, who: claudia, window: true, scroll: true}", MANY))
    assert [m for m in spec_lint(spec) if "Question" in m] == []
    rows = scr.chat_rows([(f"Question {n}?", True, None, 14) for n in range(8)] * 2, (0, 0, 600, 400), "laptop",
                         {"title": None, "theme": "light"}, scroll=True)
    assert min(_tops(rows)) < 0   # the earliest are above the panel, where the lint would flag them


@pytest.mark.parametrize("value", [".nan", ".inf", "1", "'yes'", "[]"])
def test_scroll_takes_only_true_or_false(value):
    with pytest.raises(ValueError, match="scroll must be true or false"):
        _screen_svg("{device: phone, who: claudia, scroll: %s}" % value)


def test_scroll_null_or_false_is_no_scroll():
    assert _screen_svg("{device: phone, who: claudia, scroll: null}") == _screen_svg()
    assert _screen_svg("{device: phone, who: claudia, scroll: false}") == _screen_svg()



# --- a person answering on a screen ---

from comicspec.figure import PORTRAIT_W, portrait  # noqa: E402

SWAP = ('[{text: "One more question.", speaker: claudia, kind: chat}, '
        '{text: "Is there anything else I can help you with?", speaker: ana, kind: chat}]')


def test_a_portrait_is_a_head_alone_centred_on_the_origin():
    svg = portrait(skin="#C68642", hair="#3B2A1A")
    assert 'fill="#C68642"' in svg and 'fill="#3B2A1A"' in svg
    assert "translate(" not in svg and "rotate(" not in svg   # no body, no placing on the page
    xs = [float(x) for x in re.findall(r'[ML](-?[\d.]+) -?[\d.]+', svg)]
    assert -PORTRAIT_W/2 - 6 < min(xs) and max(xs) < PORTRAIT_W/2 + 6


def test_a_portrait_is_drawn_plainly_whatever_the_cast_entry_degrades():
    assert portrait(degrade=.8) == portrait()
    assert portrait(yaw=55, hyaw=45) != portrait()   # it keeps the head's turn


def test_a_person_answers_on_a_screen_by_their_head_and_the_ai_asks_from_the_other_side():
    svg = _screen_svg("{device: phone, who: ana}", SWAP)
    laid = scr.chat_rows([("One more question.", False, None, 14), ("Is there anything else?", True, None, 14)],
                         (0, 0, 600, 400), "phone")
    assert [side for _, side, _ in laid] == ["right", "left"]
    assert f'fill="{scr.SENT}"' in svg   # the AI's line, tinted as a sender's
    assert 'width="30" height="30" rx="9" fill="#4F7FD9"' not in svg   # no mark
    head = portrait(**{"x": 300, "y": 330})
    assert head[:200] in svg   # ana's head beside her line


def test_an_avatar_is_scaled_from_its_own_width():
    from comicspec.geometry import f as fmt
    row = scr.chat_rows([("Hi.", True, None, 20)], (0, 0, 600, 400), "phone")
    k = row[0][2][2]   # the avatar's scale for a 30-wide mark
    face = '<circle r="5"></circle>'
    assert f"scale({fmt(k)})" in scr.draw_rows(row, face)
    assert f"scale({fmt(k*scr.MARK_W/120)})" in scr.draw_rows(row, face, 120)   # a face 4 times as wide, a quarter


def test_a_screen_takes_no_cephalopod():
    spec = yaml.safe_load((SCREEN_SPEC % ("{device: phone, who: olga}", ROWS)).replace(
        "  ana: {x: 300, y: 330}", "  ana: {x: 300, y: 330}\n  olga: {kind: cephalopod, species: octopus}"))
    with pytest.raises(ValueError, match="olga is a cephalopod; a screen's who is an AI or a person"):
        to_svg(spec)


def test_the_language_lint_reads_a_person_answering_on_a_screen():
    spec = yaml.safe_load((SCREEN_SPEC % ("{device: phone, who: ana}",
                                          '[{text: "Is there anything else I can help you with today?", '
                                          'speaker: ana, kind: chat}]')).replace(
        "  ana: {x: 300, y: 330}", "  ana: {x: 300, y: 330, speaks: [es]}"))
    assert any("speaks es" in m for m in spec_lint(spec))
    asking = yaml.safe_load((SCREEN_SPEC % ("{device: phone, who: claudia}",
                                            '[{text: "Is there anything else I can help you with today?", '
                                            'speaker: ana, kind: chat}]')).replace(
        "  ana: {x: 300, y: 330}", "  ana: {x: 300, y: 330, speaks: [es]}"))
    assert spec_lint(asking) == []   # a person typing to an AI isn't checked



# --- head pitch ---

from comicspec.figure import nod  # noqa: E402


def _eye_ys(svg):
    return [float(y) for y in re.findall(r'<ellipse cx="-?[\d.]+" cy="(-?[\d.]+)" rx="[\d.]+" ry="[\d.]+" fill="#2A1E18"', svg)]


def test_pitch_at_rest_draws_as_before():
    assert figure(pitch=0) == figure()
    assert figure(yaw=90, hyaw=90, pitch=0) == figure(yaw=90, hyaw=90)
    assert mouth({"pitch": 0, "yaw": 40}) == mouth({"yaw": 40})


def test_a_face_looking_down_moves_its_features_down_and_up_when_looking_up():
    level, down, up = (_eye_ys(figure(pitch=v)) for v in (0, 30, -30))
    assert min(down) > max(level) and max(up) < min(level)
    assert mouth({"pitch": 30})[1] > mouth({})[1] > mouth({"pitch": -30})[1]


def test_nodding_lowers_the_hairline_and_shows_more_crown():
    def cap_bottom(svg):   # the lowest point of the hair cap, the polygon filled and stroked in the hair colour
        cap = re.search(r'<path d="M([^"]+)Z" fill="#3A2A20" stroke="#3A2A20" stroke-width="1"', svg)
        return max(float(y) for y in re.findall(r"-?[\d.]+ (-?[\d.]+)", cap[1]))
    assert cap_bottom(figure(pitch=30)) > cap_bottom(figure()) > cap_bottom(figure(pitch=-30))


def test_a_profile_nods_by_turning_about_the_neck():
    assert 'rotate(30.0 ' in figure(yaw=90, hyaw=90, pitch=30)   # facing right, the nose dips: clockwise
    assert 'rotate(30.0 ' in figure(yaw=-90, hyaw=-90, pitch=-30)   # facing left, the nose lifts: clockwise too
    assert 'rotate(-30.0 ' in figure(yaw=-90, hyaw=-90, pitch=30)
    assert 'rotate(0 ' in figure(pitch=30)   # a face to the reader doesn't turn
    x0, y0 = mouth({"yaw": 90, "hyaw": 90})
    x1, y1 = mouth({"yaw": 90, "hyaw": 90, "pitch": 30})
    turned = math.atan2(y1 + 82, x1 - 1.5) - math.atan2(y0 + 82, x0 - 1.5)   # the mouth swings down round the neck
    assert math.degrees(turned) == pytest.approx(30) and math.dist((x1, y1), (1.5, -82)) == pytest.approx(math.dist((x0, y0), (1.5, -82)))
    assert head_outline({"yaw": 90, "hyaw": 90, "pitch": 30}) != head_outline({"yaw": 90, "hyaw": 90})


def test_nod_moves_a_feature_by_its_depth():
    assert nod(10, .85, 0) == (10, 1)
    deep, shallow = nod(0, 1, 30)[0], nod(0, .5, 30)[0]
    assert deep == pytest.approx(24*.5) and shallow == pytest.approx(12*.5)
    assert nod(10, .85, 30)[1] < 1 < nod(10, .85, -30)[1]   # tipping away narrows, towards widens


def test_a_nodding_face_is_kept_inside_its_head():
    assert '<clipPath id="hd' in figure(yaw=40, hyaw=40, pitch=-30)
    level = figure(yaw=90, hyaw=90, pitch=30, blush=False)   # a cheek's blush is clipped on its own at the edge
    assert '<clipPath id="hd' not in figure() and '<clipPath id="hd' not in level


@pytest.mark.parametrize("value", [float("nan"), float("inf"), True, "10", 41, -41, 10**400])   # null: its default
def test_pitch_takes_only_degrees_from_minus_40_to_40(value):
    with pytest.raises(ValueError, match="pitch must be a number of degrees from -40"):
        figure(pitch=value)


def test_a_mood_may_set_pitch():
    assert "pitch" in MOOD_KEYS
    plain = _pose({"ana": {"x": 0}}, {"who": "ana"})
    down = _pose({"ana": {"x": 0, "moods": {"glum": {"pitch": 20}}}}, {"who": "ana", "mood": "glum"})
    assert down["pitch"] == 20 and "pitch" not in plain


def test_a_cephalopod_takes_no_pitch():
    spec = yaml.safe_load(CEPH_SPEC % "[{who: olga, pitch: 10}]")
    with pytest.raises(ValueError, match="pitch"):
        to_svg(spec)


# --- the chair ---


def _chair_rects(svg):   # the backrest and the seat, in the order drawn
    return [e for e in ET.fromstring(f"<svg>{svg}</svg>").iter("rect") if e.get("rx")]


def test_a_chair_is_a_prop_with_its_seat_and_backrest_where_asked():
    from comicspec.scenes import PROPS, chair
    assert PROPS["chair"] is chair
    back, seat = _chair_rects(chair(x=200, seat=340, back=230, color="#B0453A"))
    assert float(seat.get("y")) == 340 and float(seat.get("x")) + float(seat.get("width"))/2 == 200
    assert float(back.get("y")) == 230 and float(back.get("y")) + float(back.get("height")) == 340 - 18
    assert seat.get("fill") == back.get("fill") == "#B0453A"


def test_a_chair_keeps_its_backrest_behind_the_way_it_faces():
    from comicspec.scenes import chair
    right, left = (float(_chair_rects(chair(x=200, facing=w))[0].get("x")) + 7 for w in ("right", "left"))
    assert right == 170 and left == 230


def test_a_chair_draws_in_a_spec():
    spec = {"page": {"tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "panels": [{"camera": [310, 300, 1], "background": "plain", "under": [{"type": "chair", "x": 300}]}]}
    ET.fromstring(to_svg(spec))


@pytest.mark.parametrize("key", ["x", "seat", "back"])
@pytest.mark.parametrize("value", [float("nan"), float("inf"), True, None, "300", 10**400])
def test_a_chair_takes_only_finite_numbers(key, value):
    from comicspec.scenes import chair
    with pytest.raises(ValueError, match=f"chair: {key} must be a number from"):
        chair(**{key: value})


def test_a_chair_stands_on_the_floor_with_its_back_above_its_seat():
    from comicspec.scenes import chair
    chair(seat=385, back=355)
    with pytest.raises(ValueError, match="chair: seat must be a number from -10000 to 385"):
        chair(seat=386)
    with pytest.raises(ValueError, match=r"chair: back must be at least 30 above the seat \(seat 345\), not 316"):
        chair(seat=345, back=316)


@pytest.mark.parametrize("kw, msg", [({"facing": "up"}, "facing must be right, left or front, not 'up'"),
                                     ({"facing": None}, "facing must be right, left or front, not None"),
                                     ({"color": "grey"}, "color must be a hex colour"),
                                     ({"color": None}, "color must be a hex colour"),
                                     ({"color": True}, "color must be a hex colour")])
def test_a_chair_refuses_a_facing_or_colour_it_cannot_draw(kw, msg):
    from comicspec.scenes import chair
    with pytest.raises(ValueError, match=f"chair: {msg}"):
        chair(**kw)


# --- the thinking ring ---

from comicspec import thinking as thk  # noqa: E402


def test_thinking_true_takes_each_styles_defaults_and_false_or_null_none():
    t = thk.thinking_checked(True)
    assert t == {**thk.DEFAULTS, "dots": 8}
    assert thk.thinking_checked({"style": "orbit"})["dots"] == 5
    assert thk.thinking_checked({"style": "stars"})["dots"] == 6
    assert thk.thinking_checked({"style": "orbit", "dots": 3})["dots"] == 3
    assert thk.thinking_checked({"size": None}) == t   # a null key keeps its default
    assert thk.thinking_checked(False) is None and thk.thinking_checked(None) is None


@pytest.mark.parametrize("key", ["size", "period", "radius", "slope", "height"])
@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf"), True, "3", 10**400, -100])
def test_thinking_takes_only_finite_numbers_in_range(key, value):
    with pytest.raises(ValueError, match=f"thinking: {key} must be a number from"):
        thk.thinking_checked({key: value})


@pytest.mark.parametrize("key", ["dots", "turns"])
@pytest.mark.parametrize("value", [2.0, True, "4", float("nan"), 0, 100])
def test_thinking_counts_are_whole_numbers(key, value):
    with pytest.raises(ValueError, match=f"thinking: {key} must be a whole number"):
        thk.thinking_checked({key: value, "period": .2})


@pytest.mark.parametrize("v, msg", [({"style": "beachball"}, "style must be one of fade, orbit, stars"),
                                    ({"colour": "green"}, "colour must be a hex colour"),
                                    ({"colour": 7}, "colour must be a hex colour"),
                                    ({"speed": 2}, "thinking has no speed"), ("yes", "thinking must be true, false or a mapping"),
                                    (3, "thinking must be true, false or a mapping"),
                                    ({"period": 2, "turns": 3}, "3 turns of 2 s run past 5 s")])
def test_thinking_refuses_what_it_cannot_draw(v, msg):
    with pytest.raises(ValueError, match=msg):
        thk.thinking_checked(v)


def test_the_ring_sits_on_an_ellipse_above_the_heads_centre_its_front_lower():
    t = thk.thinking_checked({"slope": 30, "height": 1})
    rr, flat = 1.7*24, math.sin(math.radians(30))
    for fr in thk.frames(t, 24, 20):
        x, y, depth, *_ = fr[0]
        assert (x/rr)**2 + ((y + 24)/(rr*flat))**2 == pytest.approx(1, abs=1e-6)
        assert (y > -24) == (depth > 0)   # seen from above, the near half of the ring hangs below its centre
    back, front = thk.ring(t, 24, 20)
    assert front.count("<circle") + back.count("<circle") == 8 and front.count("<circle") >= 3


def test_the_ring_turns_and_tips_with_the_head():
    t = thk.thinking_checked(True)
    assert thk.ring(t, 24, 0) != thk.ring(t, 24, 40)
    level = [y for (_, y, d, _, _), *_ in thk.frames(t, 24, 0) if d > .9]
    nodding = [y for (_, y, d, _, _), *_ in thk.frames(t, 24, 0, nod=30) if d > .9]
    assert nodding[0] > level[0]   # looking down tips the ring's front down
    assert thk.ring(thk.thinking_checked({"slope": -30}), 24, 0) != thk.ring(t, 24, 0)


def test_a_fade_runs_round_still_dots_and_stops_within_five_seconds():
    t = thk.thinking_checked({"period": 1.5, "turns": 3})
    back, front = thk.ring(t, 24, 0)
    root = ET.fromstring(f"<svg>{back}{front}</svg>")
    for c in root.iter("circle"):
        anims = c.findall("animate")
        assert [a.get("attributeName") for a in anims] == ["opacity"]   # the dots stay put
        a = anims[0]
        values = a.get("values").split(";")
        assert len(values) == 8 and a.get("calcMode") == "discrete" and c.get("opacity") == values[0]
        assert float(a.get("dur").rstrip("s"))*int(a.get("repeatCount")) <= 5
    leads = [c.get("opacity") for c in root.iter("circle")].count("1.00")
    assert leads == 1


def test_an_orbits_dots_travel_round_and_pass_behind_the_head():
    t = thk.thinking_checked({"style": "orbit"})
    back, front = thk.ring(t, 24, 0)
    root = ET.fromstring(f"<svg>{back}{front}</svg>")
    moves = [a for a in root.iter("animate") if a.get("attributeName") == "cx"]
    assert moves and all(len(a.get("values").split(";")) == thk.ORBIT_FRAMES + 1 for a in moves)
    assert all(a.get("values").split(";")[0] == a.get("values").split(";")[-1] for a in moves)   # each turn joins the next
    assert back.count("<circle") == front.count("<circle") == 5   # each dot drawn on both sides
    for fr in thk.frames(t, 24, 0):   # each frame shows a dot on one side only
        seen_front = [o if d > 0 else 0 for *_, d, o, _ in fr]
        seen_back = [o if d <= 0 else 0 for *_, d, o, _ in fr]
        assert all((a > 0) != (b > 0) for a, b in zip(seen_front, seen_back))
    xs = [fr[0][0] for fr in thk.frames(t, 24, 0)]
    assert max(xs) - min(xs) > 24   # the still shows them spread out, not bunched


def test_stars_swell_in_turn():
    t = thk.thinking_checked({"style": "stars", "colour": "#D97757"})
    back, front = thk.ring(t, 24, 0)
    swells = re.findall(r'<animateTransform attributeName="transform" type="scale" values="([^"]+)"', back + front)
    assert len(swells) == 6 and 'stroke="#D97757"' in front
    assert all(max(map(float, v.split(";"))) == 1.35 for v in swells)
    root = ET.fromstring(f"<svg>{back}{front}</svg>")
    for path in root.iter("path"):   # the swell replaces the star's own scale, its first value; nothing scales it twice
        swell = path.find("animateTransform")
        assert path.get("transform") == f"scale({swell.get('values').split(';')[0]})"
    assert not any(g.get("transform", "").startswith("scale(") for g in root.iter("g"))


def test_a_person_thinks_in_a_ring_behind_and_over_the_head():
    from comicspec.figure import head
    p = {**DEF, "thinking": True}
    back, front = head(p)
    plain_back, plain_front = head(DEF)
    assert back.startswith("<circle") and back.endswith(plain_back)   # behind the back hair
    assert front.startswith(plain_front) and "<circle" in front[len(plain_front):]   # over the face and hair
    assert figure() == figure(thinking=None) == figure(thinking=False)
    with pytest.raises(ValueError, match="thinking: size"):
        figure(thinking={"size": float("nan")})


def test_a_portrait_on_a_screen_draws_no_ring():
    assert portrait(thinking=True) == portrait()


def test_a_cephalopod_thinks_round_its_mantle():
    from comicspec.cephalopod import _shape
    svg = cephalopod(species="squid", x=0, y=0, yaw=40, thinking=True)
    (cx, cy), _ = _shape("squid", 40)
    rings = [g for g in ET.fromstring(f"<svg>{svg}</svg>").iter("g") if g.find("circle/animate") is not None]
    assert len(rings) == 2   # behind the mantle and over it
    for g in rings:
        ox, oy = (float(v) for v in re.fullmatch(r"translate\((\S+) (\S+)\)", g.get("transform")).groups())
        assert (ox, oy) == pytest.approx((cx, cy), abs=.1)   # centred on the mantle, not the face
    assert "<animate" not in cephalopod(species="squid", x=0, y=0, yaw=40)
    with pytest.raises(ValueError, match="thinking: style"):
        cephalopod(thinking={"style": "spin"})


def _ring_dots(svg):
    return [(float(x), float(y)) for x, y in re.findall(r'<circle cx="(-?[\d.]+)" cy="(-?[\d.]+)" r="[\d.]+" fill="#2E9E5B"', svg)]


def test_a_fades_lead_steps_on_to_the_next_dot_round():
    for s, step in enumerate(zip(*thk.frames(thk.thinking_checked(True), 24, 0))):
        assert [o for *_, o, _ in step].index(1) == s


def test_an_orbiting_dot_slows_at_its_rest_on_the_rings_right():
    fr = thk.frames(thk.thinking_checked({"style": "orbit", "slope": 0}), 24, 0)[0]
    th = [math.atan2(x, d) for x, _, d, _, _ in fr]
    steps = [(b - a) % (2*math.pi) for a, b in zip(th, th[1:] + th[:1])]
    slowest = steps.index(min(steps))
    assert fr[slowest][0] > .9*1.7*24 and max(steps) > 3*min(steps)


def test_a_nodding_head_tips_its_ring():
    from comicspec.figure import head
    level = _ring_dots("".join(head({**DEF, "thinking": True})))
    nodding = _ring_dots("".join(head({**DEF, "thinking": True, "pitch": 30})))
    assert max(y for _, y in nodding) > max(y for _, y in level) + 3


def test_a_cephalopods_ring_is_wider_than_its_mantle():
    from comicspec.cephalopod import _shape
    (cx, _), pts = _shape("octopus", 0)
    half = max(abs(x - cx) for x, _ in pts)
    svg = cephalopod(species="octopus", x=0, y=0, thinking=True)
    assert max(abs(x) for x, _ in _ring_dots(svg)) > 1.5*half


def test_a_mood_may_set_thinking():
    assert "thinking" in MOOD_KEYS
    posed = _pose({"ana": {"x": 0, "moods": {"pensive": {"thinking": True}}}}, {"who": "ana", "mood": "pensive"})
    assert posed["thinking"] is True


# --- voice defaults and the language lint ---

from comicspec import language  # noqa: E402
from comicspec.spec import lint as spec_lint, resolve_voices  # noqa: E402

VOICE_SPEC = """page: {width: 600, tiers: [{h: 400, panels: [{w: 1}]}]}
cast:
  ana: {x: 300, y: 330, speaks: %s}
  claudia: {kind: ai, x: 450, y: 200, speaks: [en, es], balloon: {kind: chat, size: 12}}
panels:
  - camera: [310, 230, 1]
    figures: %s
    balloons: %s
"""


def _voice(speaks="es", figures="[{who: ana}]", balloons="[]"):
    return yaml.safe_load(VOICE_SPEC % (speaks, figures, balloons))


@pytest.mark.parametrize("text, lang", [
    ("Le he pedido a la IA que lo haga más de cómic.", "es"),
    ("Y así hasta el original.", "es"),
    ("I think we've finally found our style.", "en"),
    ("RSA. BROKEN. *BEFORE* MY TEA.", "en"),
    ("Avui no tinc temps per a això, però demà sí.", "ca"),
    ("Els servidors són molt calents i l'aire no es mou.", "ca"),
    ("Hi ha molt de soroll avui.", "ca"),            # `hi ha` counts for neither side; molt and avui settle it
    ("Hi ha un gat al jardí.", "ca"),                # but once the line reads as Romance, `hi` tells Catalan
    ("यह डेटा कहाँ से आया?", "hi"),
])
def test_the_language_guess_reads_a_clear_line(text, lang):
    assert language.guess(text) == lang


@pytest.mark.parametrize("text", [
    "Muy thorough.",                                   # too short to call
    "I think que the update es muy bueno.",            # mixed, no clear majority
    "Comic *Neue*. Open source, inspirada en Comic Sans.",
    "404.",
])
def test_the_language_guess_declines_a_short_or_mixed_line(text):
    assert language.guess(text) is None


@pytest.mark.parametrize("text", [
    "I need a hand", "I want a coffee", "I saw a ghost",                    # once read as Catalan
    "Give me a minute", "Tell me a story", "Send me a photo", "Make me a sandwich",   # once read as Spanish
    "Claudia, I need a hand", "Make me a sandwich, a big one",   # the last reads as Spanish without `a` in English
    "Hi! Hi, Claudia!", "Hi, hi. No, I'm on a call", "Ha! Ha, ha!",   # Catalan `hi` and `ha` once outweighed them
])
def test_english_lines_with_words_romance_shares_never_read_as_romance(text):
    assert language.guess(text) in ("en", None)


@pytest.mark.parametrize("text, lang", [
    ("of the", None),                  # two words: under the three-word floor, however clear
    ("of the dog", "en"),              # three words, two English: just clear
    ("the big dog", None),             # one English word is too few to call
    ("of the with pero vale", None),   # three English against two Spanish: short of twice as many
    ("of the with for pero vale", "en"),   # four against two: exactly twice, so clear
    ("pero de la", "es"),              # one word only Spanish uses settles Spanish against Catalan
    ("de la que", None),               # with no such word, neither wins
    ("No, me he ido a la casa de mi madre", "es"),   # shared words (no, me, he, a) count for neither side
    ("नम", None),                      # two Devanagari letters are too few for Hindi
    ("नमस", "hi"),                     # three are enough
    ("नमस्ते", "hi"),
])
def test_the_language_guess_thresholds(text, lang):
    assert language.guess(text) == lang


def test_a_speakers_balloon_defaults_fill_what_the_balloon_leaves_out():
    spec = _voice(figures="[{who: claudia, id: c2}]",
                  balloons='[{text: "Hola.", at: [.5, .2], speaker: c2}, {text: "Hi.", at: [.5, .5], speaker: c2, size: 16}]')
    a, b = resolve_voices(spec)["panels"][0]["balloons"]
    assert (a["kind"], a["size"]) == ("chat", 12) and (b["kind"], b["size"]) == ("chat", 16)
    assert resolve_voices(resolve_voices(spec)) == resolve_voices(spec)   # idempotent


def test_a_speaker_with_defaults_draws_chat_without_saying_so():
    spec = _voice(figures="[{who: claudia}]", balloons='[{text: "Hello there.", at: [.5, .2], speaker: claudia}]')
    svg = to_svg(spec)
    assert "Hello there." in svg and "HELLO" not in svg   # chat keeps sentence case
    assert "Atkinson" in svg   # the chat font is loaded for a defaulted chat balloon


def test_speaks_and_balloon_reach_no_drawer():
    to_svg(_voice(speaks="[en, es]", figures="[{who: ana}, {who: claudia}]"))   # no "has no speaks" error


def test_a_sheet_ignores_speaks_and_balloon():
    from comicspec.sheet import sheet_spec
    to_svg(sheet_spec("ana", {"speaks": "es", "balloon": {"size": 13}}))
    to_svg(sheet_spec("claudia", {"kind": "ai", "speaks": ["en"], "balloon": {"kind": "chat"}}))


def test_a_screen_panel_takes_an_ai_with_speaks():
    spec = yaml.safe_load((SCREEN_SPEC % ("{device: phone, who: claudia}", ROWS)).replace(
        '{kind: ai, mark: "#4F7FD9"}', '{kind: ai, mark: "#4F7FD9", speaks: [en], balloon: {kind: chat}}'))
    assert "Of course." in to_svg(spec)


@pytest.mark.parametrize("cast, message", [
    ('{x: 300, speaks: xx}', "speaks: 'xx' is not a language code"),
    ('{x: 300, speaks: [es, 3]}', "speaks: 3 is not a language code"),
    ('{x: 300, speaks: []}', "speaks: give at least one language code, such as es or [en, es]"),
    ('{x: 300, balloon: {kind: shout}}', "balloon: kind must be one of normal, small, burst, dashed, thought, chat"),
    ('{x: 300, balloon: {size: 0}}', "balloon: size must be a number from 1 to 1000"),
    ('{x: 300, balloon: {at: [0, 0]}}', "balloon has no at: use kind, size"),
])
def test_bad_voice_defaults_are_refused(cast, message):
    spec = yaml.safe_load(VOICE_SPEC.replace("{x: 300, y: 330, speaks: %s}", cast) % ("[{who: ana}]", "[]"))
    with pytest.raises(ValueError, match=re.escape(message)):
        to_svg(spec)


BAD_SIZES = [float("nan"), float("inf"), float("-inf"), True, False, "big", "12", 0, -3,
             1e-4, .99, 1000.5, 10**9, 10**400]   # the last five would hang the render or overflow
BAD_LENGTHS = [float("nan"), float("inf"), True, "big", 0, -3, 10**400]   # a caption's width and height


@pytest.mark.parametrize("value", BAD_SIZES)
def test_a_balloons_size_must_be_a_number_from_1_to_1000(value):
    spec = _lint_spec([{"text": "Hola.", "at": [.5, .15], "size": value}], figures=())
    with pytest.raises(ValueError, match=r'^panel 1, balloon 1 "Hola\.": size must be a number from 1 to 1000, not '):
        to_svg(spec)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), True, "big", 0, -3, 10**400])
def test_a_balloons_width_must_be_a_number_above_0_or_auto(value):
    spec = _lint_spec([{"text": "Hola.", "at": [.5, .15], "width": value}], figures=())
    for check in (to_svg, lint):
        with pytest.raises(ValueError, match=r'^panel 1, balloon 1 "Hola\.": width must be a number above 0 or auto, not '):
            check(spec)


def test_a_balloons_null_size_is_refused_even_over_a_cast_default():
    spec = _lint_spec([{"text": "Hola.", "at": [.5, .15], "speaker": "ana", "size": None}],
                      cast={"ana": {"x": 310, "y": 330, "balloon": {"size": 12}}})
    with pytest.raises(ValueError, match=r'^panel 1, balloon 1 "Hola\.": size can\'t be null'):
        to_svg(spec)


@pytest.mark.parametrize("value", [*BAD_SIZES, None])
def test_a_cast_entrys_balloon_size_must_be_a_number_from_1_to_1000(value):
    spec = _lint_spec([{"text": "Hola.", "at": [.5, .15], "speaker": "ana"}],
                      cast={"ana": {"x": 310, "y": 330, "balloon": {"size": value}}})
    with pytest.raises(ValueError, match=r"^cast entry 'ana': balloon: size must be a number from 1 to 1000, not "):
        to_svg(spec)


@pytest.mark.parametrize("size", [1, 1000])
@pytest.mark.parametrize("extra", [{}, {"kind": "thought"}, {"kind": "chat"}, {"width": "auto"}, {"shape": "rounded"}])
def test_the_smallest_and_largest_balloon_sizes_render(size, extra):
    ET.fromstring(to_svg(_lint_spec([{"text": "Hola.", "at": [.5, .15], "speaker": "ana", "size": size, **extra}])))


@pytest.mark.parametrize("size", [1, 1000])
def test_the_smallest_and_largest_caption_sizes_render(size):
    ET.fromstring(to_svg(_one_panel_spec(size=size)))
    ET.fromstring(to_svg(_one_panel_spec(size=size, height=150, fit=True)))


@pytest.mark.parametrize("fit", [False, True])
@pytest.mark.parametrize("value", BAD_SIZES)
def test_a_captions_size_must_be_a_number_from_1_to_1000(value, fit):
    spec = _one_panel_spec(size=value, height=150, fit=fit)
    for check in (to_svg, lint):
        with pytest.raises(ValueError, match=r'^panel 1, caption 1 "x": size must be a number from 1 to 1000, not '):
            check(spec)


@pytest.mark.parametrize("key", ["width", "height"])
@pytest.mark.parametrize("value", BAD_LENGTHS)
def test_a_captions_width_and_height_must_be_numbers_above_0(key, value):
    spec = _one_panel_spec(**{key: value})
    for check in (to_svg, lint):
        with pytest.raises(ValueError, match=rf'^panel 1, caption 1 "x": {key} must be a number above 0, not '):
            check(spec)


@pytest.mark.parametrize("key", ["width", "size"])
def test_a_captions_null_width_or_size_is_refused(key):
    with pytest.raises(ValueError, match=rf'^panel 1, caption 1 "x": {key} can\'t be null'):
        to_svg(_one_panel_spec(**{key: None}))


def test_a_captions_null_height_and_extreme_width_and_height_are_allowed():
    for extremes in ({"height": None}, {"height": 10**9}, {"width": 1e-4}, {"width": 10**9}):
        ET.fromstring(to_svg(_one_panel_spec(**extremes)))
    with pytest.raises(ValueError, match="caption text needs"):   # a tiny height is a fraction the text won't fit
        to_svg(_one_panel_spec(height=1e-4))


def test_a_balloons_lang_must_be_a_language_code():
    spec = _voice(balloons='[{text: "Hola, ¿qué tal estás hoy?", at: [.5, .2], speaker: ana, lang: spanish}]')
    with pytest.raises(ValueError, match="lang: 'spanish' is not a language code"):
        to_svg(spec)


def _language_lint(spec):
    return [m for m in spec_lint(spec) if "reads as" in m]


def test_the_lint_flags_a_line_in_a_language_the_speaker_doesnt_speak():
    spec = _voice(balloons='[{text: "I think we have finally found our style.", at: [.5, .2], speaker: ana}]')
    [msg] = _language_lint(spec)
    assert msg.startswith('panel 1, "I think we have finally…"') and "English (en)" in msg and "ana speaks es" in msg


@pytest.mark.parametrize("speaks, balloon", [
    ("[es, en]", '{text: "I think we have finally found our style.", at: [.5, .2], speaker: ana}'),
    ("es", '{text: "I think we have finally found our style.", at: [.5, .2], speaker: ana, lang: es}'),   # lang overrides
    ("es", '{text: "Tienes razón, es lo que hay.", at: [.5, .2], speaker: ana}'),
    ("es", '{text: "I think we have finally found our style.", at: [.5, .2]}'),                            # no speaker
    ("es", '{text: "I think we have finally found our style.", at: [.5, .2], speaker: ana, kind: chat}'),  # typed
])
def test_the_lint_passes_a_line_the_speaker_can_say(speaks, balloon):
    assert _language_lint(_voice(speaks, balloons=f"[{balloon}]")) == []


def test_the_lint_skips_a_speaker_with_no_speaks():
    spec = _voice(balloons='[{text: "I think we have finally found our style.", at: [.5, .2], speaker: ana}]')
    del spec["cast"]["ana"]["speaks"]
    assert _language_lint(spec) == []


def test_the_lint_finds_an_ids_cast_entry():
    spec = _voice(figures="[{who: ana, id: a2}]",
                  balloons='[{text: "I think we have finally found our style.", at: [.5, .2], speaker: a2}]')
    assert len(_language_lint(spec)) == 1


def test_every_shared_cast_file_says_what_it_speaks():
    for p in sorted(Path("cast").glob("*.yaml")):
        speaks = yaml.safe_load(p.read_text())["speaks"]
        assert set([speaks] if isinstance(speaks, str) else speaks) <= set(language.LANGUAGES), p



# --- body shape ---

from comicspec.figure import SHAPES, shaped, torso_d, widths  # noqa: E402


def _xs(d):
    """Every point in a path's d, control points included, as (x, y); H takes its y from the point before."""
    out, cmd, nums = [], None, []
    for tok in re.findall(r"[A-Za-z]|-?\d+(?:\.\d+)?", d) + ["Z"]:
        if tok.isalpha():
            if cmd == "H":
                out += [(float(n), out[-1][1]) for n in nums]
            elif cmd:
                out += [(float(x), float(y)) for x, y in zip(nums[::2], nums[1::2])]
            cmd, nums = tok, []
        else:
            nums.append(tok)
    return out


def _fig(**kw):
    return checked_shape({**DEF, **kw})


def checked_shape(p):
    from comicspec.figure import checked
    return checked(shaped(p))


@pytest.mark.parametrize("yaw", [0, 30, 60, 90, 135, 180, -45])
def test_waist_narrows_hips_widen_and_shoulders_broaden(yaw):
    sw0, ww0, hw0, k0 = widths(_fig(yaw=yaw))
    sw, ww, hw, k = widths(_fig(yaw=yaw, waist=1, hips=1, shoulders=1))
    assert ww < ww0 and hw > hw0 and sw > sw0 and k > k0 == 1


@pytest.mark.parametrize("yaw, facing", [(60, 1), (90, 1), (-60, -1), (-90, -1)])
def test_the_bust_curves_out_on_the_side_the_figure_faces_only(yaw, facing):
    plain = _xs(torso_d(_fig(yaw=yaw)))
    curved = _xs(torso_d(_fig(yaw=yaw, bust=1)))
    chest = [x for x, y in curved if -62 < y < -40]
    if facing > 0:
        assert max(chest) > max(x for x, _ in plain) + 3 and min(x for x, _ in curved) == min(x for x, _ in plain)
    else:
        assert min(chest) < min(x for x, _ in plain) - 3 and max(x for x, _ in curved) == max(x for x, _ in plain)


def test_the_bust_doesnt_change_the_outline_from_the_front():
    assert torso_d(_fig(yaw=0, bust=1)) == torso_d(_fig(yaw=0))


def test_the_skirt_follows_the_hips():
    a, b = figure(skirt=True), figure(skirt=True, hips=1)
    assert a != b
    from comicspec.geometry import f as fmt
    hw = widths(_fig(hips=1))[2]
    assert f"H{fmt(hw + 10)}" in b


@pytest.mark.parametrize("which, yaw", [("A", 0), ("B", 0), ("A", 40), ("B", -40)])
def test_the_phone_hand_moves_with_the_shoulders(which, yaw):
    pose = dict(yaw=yaw, hold=("phone", which), **{"arm" + which: (150, 30)})
    x0, _ = held(pose)
    x1, _ = held({**pose, "shoulders": 1})
    sx = -1 if which == "A" else 1
    assert (x1 - x0)*sx > 1   # the hand moves out with its shoulder


def test_a_shape_presets_the_keys_and_explicit_keys_win():
    assert shaped({"shape": "feminine"}) == {**SHAPES["feminine"], "shape": "feminine"}
    assert shaped({"shape": "feminine", "waist": 0})["waist"] == 0
    assert shaped({"shape": "masculine"})["shoulders"] > 0
    assert shaped({"bust": .2}) == {"bust": .2}
    assert figure(shape="masculine") == figure(**SHAPES["masculine"])


@pytest.mark.parametrize("kw, message", [
    ({"bust": 1.5}, "bust must be a number from 0 to 1"),
    ({"waist": -.1}, "waist must be a number from 0 to 1"),
    ({"hips": "wide"}, "hips must be a number from 0 to 1"),
    ({"shoulders": True}, "shoulders must be a number from 0 to 1"),
    ({"shape": "curvy"}, "shape must be feminine, hourglass or masculine"),
])
def test_body_shape_refuses_what_it_cannot_draw(kw, message):
    with pytest.raises(ValueError, match=message):
        figure(**kw)


@pytest.mark.parametrize("yaw", [0, 45, 90, 135, 180, -90])
@pytest.mark.parametrize("extra", [{}, {"degrade": .6}, {"line": "wobbly"}, {"skirt": True}])
def test_a_shaped_figure_draws_at_every_yaw(yaw, extra):
    ET.fromstring(f'<svg xmlns="http://www.w3.org/2000/svg">{figure(yaw=yaw, shape="feminine", **extra)}</svg>')
    ET.fromstring(f'<svg xmlns="http://www.w3.org/2000/svg">{figure(yaw=yaw, shape="masculine", **extra)}</svg>')


@pytest.mark.parametrize("yaw, least", [(90, 6), (45, 5)])
def test_the_feminine_bust_shows_plainly_once_turned(yaw, least):
    # the preset's bust stands clear of the plain outline by `least` px or more, well past the 2 px line width
    plain = max(x for x, _ in _xs(torso_d(_fig(yaw=yaw))))
    curved = max(x for x, y in _xs(torso_d(_fig(yaw=yaw, **SHAPES["feminine"]))) if -62 < y < -38)
    assert curved - plain >= least



from comicspec.figure import seat_d, skirt_d  # noqa: E402


@pytest.mark.parametrize("yaw, back", [(90, -1), (45, -1), (-90, 1), (-45, 1), (135, -1)])
def test_the_seat_curves_out_at_the_back(yaw, back):
    p = _fig(yaw=yaw, seat=1)
    hw = widths(p)[2]
    pts = _xs(seat_d(p)[0])
    assert min(back*x for x, _ in pts) >= 0   # all on the back side
    assert max(back*x for x, y in pts if -8 < y < 26) > hw + 6   # standing clear of the hips


@pytest.mark.parametrize("kw", [{"yaw": 0, "seat": 1}, {"yaw": 180, "seat": 1}, {"yaw": 90}, {"yaw": 90, "seat": 1, "skirt": True}])
def test_no_seat_shape_from_the_front_back_at_zero_or_under_a_skirt(kw):
    assert seat_d(_fig(**kw)) is None


def test_a_skirt_curves_out_over_the_seat_at_the_back_only():
    plain, curved = _xs(skirt_d(_fig(yaw=90, skirt=True))), _xs(skirt_d(_fig(yaw=90, skirt=True, seat=1)))
    assert min(x for x, _ in curved) < min(x for x, _ in plain) - 5
    assert max(x for x, _ in curved) == max(x for x, _ in plain)
    assert skirt_d(_fig(yaw=0, skirt=True, seat=1)) == skirt_d(_fig(yaw=0, skirt=True))


def test_the_seat_is_drawn_in_the_bottoms_colour():
    svg = figure(yaw=90, seat=1, bottom="#123456")
    fill, outline = seat_d(_fig(yaw=90, seat=1))
    assert f'd="{fill}" fill="#123456" stroke="none"' in svg and f'd="{outline}" fill="none"' in svg


def test_the_feminine_preset_has_a_seat_and_seat_is_range_checked():
    assert SHAPES["feminine"]["seat"] > 0
    with pytest.raises(ValueError, match="seat must be a number from 0 to 1"):
        figure(seat=2)


def _sampled(d, n=24):
    """Points along a path of M, L, H, Q and C segments, n to a curve, for where an outline actually runs."""
    toks, i, cmd, cur, out = re.findall(r"[A-Za-z]|-?\d+(?:\.\d+)?", d), 0, None, (0, 0), []
    while i < len(toks):
        if toks[i].isalpha():
            cmd, i = toks[i], i + 1
            continue
        k = {"M": 2, "L": 2, "H": 1, "Q": 4, "C": 6}.get(cmd)
        if k is None:
            i += 1
            continue
        v = [float(x) for x in toks[i:i + k]]
        i += k
        if cmd == "H":
            cur = (v[0], cur[1])
            out.append(cur)
        elif cmd in "ML":
            cur = (v[0], v[1])
            out.append(cur)
        else:
            ps = [cur] + [tuple(v[j:j + 2]) for j in range(0, k, 2)]
            for s in range(1, n + 1):
                t, q = s/n, ps
                while len(q) > 1:
                    q = [((1 - t)*a[0] + t*b[0], (1 - t)*a[1] + t*b[1]) for a, b in zip(q, q[1:])]
                out.append(q[0])
            cur = ps[-1]
    return out


@pytest.mark.parametrize("yaw", [90, 45, -90])
def test_the_hourglass_bust_is_fullest_about_halfway_from_shoulder_to_waist(yaw):
    # shoulders at y -68, waist at -30: the hourglass's fullest point sits near the middle; other shapes keep
    # theirs in the upper third
    s = 1 if yaw > 0 else -1
    fullest = lambda **kw: max((s*x, y) for x, y in _sampled(torso_d(_fig(yaw=yaw, bust=1, **kw))) if -66 < y < -30)[1]
    assert -50 <= fullest(shape="hourglass") <= -42
    assert fullest() < -50 and fullest(shape="feminine") < -50


@pytest.mark.parametrize("yaw, back", [(90, -1), (45, -1), (-90, 1)])
def test_the_hourglass_top_flares_out_over_the_seat_at_the_back(yaw, back):
    plain, curved = _sampled(torso_d(_fig(yaw=yaw))), _sampled(torso_d(_fig(yaw=yaw, shape="hourglass", seat=1)))
    hips = [back*x for x, y in curved if -16 < y < 3]
    assert max(hips) > max(back*x for x, _ in plain if -16 < _ < 3) + 4
    # the front stays as it was
    assert max(-back*x for x, _ in curved) == max(-back*x for x, _ in plain)


@pytest.mark.parametrize("kw", [{"yaw": 0, "seat": 1, "shape": "hourglass"},
                                {"yaw": 90, "seat": 1, "skirt": True, "shape": "hourglass"},
                                {"yaw": 90, "seat": 1}, {"yaw": 90, "seat": 1, "shape": "feminine"}])
def test_no_flare_from_the_front_under_a_skirt_or_without_the_hourglass(kw):
    assert torso_d(_fig(**kw)) == torso_d(_fig(**{**kw, "seat": 0}))


@pytest.mark.parametrize("yaw", [90, 45, -90])
def test_the_hourglass_seat_carries_on_from_the_tops_hem_and_is_fullest_near_it(yaw):
    p = _fig(yaw=yaw, shape="hourglass", seat=1)
    back = _back_sign(yaw)
    hem = max(back*x for x, y in _sampled(torso_d(p)) if abs(y - 2) < .01)   # the top's hem at the back
    start, *rest = _sampled(seat_d(p)[1])
    assert abs(back*start[0] - hem) < .01 and start[1] == 2
    assert max((back*x, y) for x, y in [start, *rest])[1] < 8   # fullest level with the hand, not down the thigh


def _back_sign(yaw):
    return -1 if yaw > 0 else 1


@pytest.mark.parametrize("yaw", [90, 45, -90])
def test_the_hourglass_back_dips_in_below_the_waist_before_the_seat(yaw):
    p = _fig(yaw=yaw, shape="hourglass", seat=1)
    back, (_, ww, hw, _) = _back_sign(yaw), widths(p)
    line = lambda y: ww + (hw - ww)*(y + 30)/32   # the plain back edge, waist to hem
    lower_back = [(back*x, y) for x, y in _sampled(torso_d(p)) if -28 < y < -20 and back*x > 0]
    assert any(x < line(y) - .3 for x, y in lower_back)


@pytest.mark.parametrize("yaw", [90, -90])
def test_the_hourglass_seat_folds_level_into_the_thigh(yaw):
    *_, (x1, y1), (x2, y2) = _xs(seat_d(_fig(yaw=yaw, shape="hourglass", seat=1))[1])
    assert y1 == y2 == 24 and abs(x1) > abs(x2)   # its last stretch runs level, in towards the leg


FROZEN = [("ai", "AI_DEF"), ("ai", "_SEAT"), ("cephalopod", "SPECIES"), ("cephalopod", "CEPH_DEF"),
          ("cephalopod", "MANTLE_BOX"), ("figure", "DEF"), ("figure", "SHAPES"), ("figure", "DRAWN"),
          ("hands", "OUTLINES"), ("hands", "DETAIL"), ("market", "PRODUCE"), ("market", "MARKET_PROPS"), ("held", "HELD"), ("held", "WORN"), ("held", "HANGS"), ("held", "DRINKS"), ("held", "RISES"),
          ("language", "LANGUAGES"), ("language", "STOP"), ("lettering", "LETTERING"), ("screen", "BEZELS"),
          ("screen", "WINDOW"), ("scenes", "BACKGROUNDS"), ("scenes", "_SHOWS"), ("scenes", "PROPS"),
          ("sheet", "AI_BOX"), ("spec", "KINDS"), ("spec", "OUTLINES"), ("layout", "CORNER_X"),
          ("layout", "CORNER_Y")]


@pytest.mark.parametrize("module, name", FROZEN)
def test_lookup_tables_and_defaults_cant_be_changed_in_place(module, name):
    import importlib
    table = getattr(importlib.import_module(f"comicspec.{module}"), name)
    inner = [v for v in (table.values() if hasattr(table, "values") else table) if isinstance(v, (dict, set, list))]
    assert isinstance(table, (frozendict, frozenset)) and not inner, (name, inner)


@pytest.mark.parametrize("at", [[0.5], {"x": 0.5}, 3, "top", "top-centre", "middle-left-ish", "left-top"])
def test_a_balloon_at_that_is_neither_a_corner_nor_a_point_is_refused(at):
    from comicspec.layout import anchor
    with pytest.raises(ValueError, match="at takes a corner name"):
        anchor({"bbox": (0, 0, 100, 100)}, at)


PAGE = "page: {width: 400, tiers: [{h: 200, panels: [{w: 1}]}]}\n"


@pytest.mark.parametrize("broken, error", [
    (PAGE + "panels: [{camera: [310, 250, 1]}]\ncast: {ana: {speaks: []}}\n", ValueError),   # a bad value
    (PAGE + "panels: [{camera: [310, 250, 1]\n", yaml.YAMLError),                              # malformed YAML
    (PAGE + "panels: [{figures: []}]\n", ValueError),                                          # a panel with no camera
])
def test_an_error_in_one_of_several_specs_names_that_spec(tmp_path, broken, error):
    good, bad = tmp_path / "good.yaml", tmp_path / "bad.yaml"
    good.write_text(PAGE + "panels: [{camera: [310, 250, 1]}]\n")
    bad.write_text(broken)
    with pytest.raises(error) as err:
        cli_main(["render", str(good), str(bad), "-o", str(tmp_path / "out")])
    assert err.value.__notes__ == [f"in {bad}"]


INJECT = '#fff" onload="alert(1)'


def _injected_spec(tmp_path, **top):
    path = tmp_path / "s.yaml"
    path.write_text(yaml.safe_dump({"page": {"width": 400, "background": INJECT,
                                             "tiers": [{"h": 200, "panels": [{"w": 1}]}]},
                                    "cast": {"ana": {"hair": INJECT, "top": INJECT}},
                                    "panels": [{"camera": [310, 250, 1], "figures": [{"who": "ana"}],
                                                "balloons": [{"speaker": "ana", "text": "<b>Fish & chips</b>",
                                                              "at": [0.5, 0.2]}]}], **top}))
    return load(path)


def test_a_spec_value_cant_add_an_attribute_or_an_element_to_the_svg(tmp_path):
    import xml.etree.ElementTree as ET
    svg = to_svg(_injected_spec(tmp_path))
    root = ET.fromstring(svg)   # still well-formed
    assert not [e for e in root.iter() if "onload" in e.attrib]
    assert not [e for e in root.iter() if e.tag.endswith("}b")]
    assert 'fill="#fff&quot; onload=&quot;alert(1)"' in svg


def test_the_html_page_escapes_its_title_subtitle_alt_and_background(tmp_path):
    page = to_html(_injected_spec(tmp_path, title="<i>T</i> & co", subtitle="<s>", alt='a "quoted" alt', lang='en" x="y'))
    assert "<title>&lt;i&gt;T&lt;/i&gt; &amp; co</title>" in page and '<p class="sub">&lt;s&gt;</p>' in page
    assert 'aria-label="a &quot;quoted&quot; alt"' in page and '<html lang="en&quot; x=&quot;y">' in page
    from html.parser import HTMLParser
    attrs = []
    class Attrs(HTMLParser):
        def handle_starttag(self, tag, a):
            attrs.extend(name for name, _ in a)
    Attrs().feed(page)
    assert "onload" not in attrs   # the background is text in <style>, where quotes are inert


V = 'a"b<c>&\'d'


@pytest.mark.parametrize("make, expected", [
    (lambda: markup(t'<rect fill="{V}"/>'), '<rect fill="a&quot;b&lt;c&gt;&amp;&#x27;d"/>'),
    (lambda: markup(t"<rect fill='{V}'/>"), "<rect fill='a&quot;b&lt;c&gt;&amp;&#x27;d'/>"),
    (lambda: markup(t'<rect title="x>y" fill="{V}"/>'), '<rect title="x>y" fill="a&quot;b&lt;c&gt;&amp;&#x27;d"/>'),
    (lambda: markup(t'<g>say "hi"</g><rect fill="{V}"/>'), '<g>say "hi"</g><rect fill="a&quot;b&lt;c&gt;&amp;&#x27;d"/>'),
    (lambda: markup(t'<g>{"<b/>"}</g>'), '<g><b/></g>'),
    (lambda: markup(t'<title>{V:text}</title>'), '<title>a&quot;b&lt;c&gt;&amp;&#x27;d</title>'),
    (lambda: markup(t'<rect x="{1.234:.2f}" fill="{V!r}"/>'), '<rect x="1.23" fill="&#x27;a&quot;b&lt;c&gt;&amp;\\&#x27;d&#x27;"/>'),
    (lambda: markup(t'<rect fill="{V:text}"/>'), '<rect fill="a&quot;b&lt;c&gt;&amp;&#x27;d"/>'),
])
def test_markup_escapes_values_in_attributes_and_text_but_not_in_content(make, expected):
    assert make() == expected


@pytest.mark.parametrize("make", [
    lambda: markup(t'<rect fill={V}/>'),
    lambda: markup(t'<rect {"fill"}="red"/>'),
])
def test_markup_refuses_a_value_inside_a_tag_but_outside_quotes(make):
    with pytest.raises(ValueError, match="quoted attribute"):
        make()


def _templates():
    """Every template string in the package, as (where, static strings), the way `markup` will see it."""
    import ast
    from pathlib import Path
    import comicspec
    for path in sorted(Path(comicspec.__file__).parent.glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.TemplateStr):
                strings = [""]
                for part in node.values:
                    if isinstance(part, ast.Constant):
                        strings[-1] += part.value
                    else:
                        strings.append("")
                yield f"{path.name}:{node.lineno}", tuple(strings)


def test_every_template_puts_its_values_in_content_or_quoted_attributes():
    """`markup` refuses a badly placed value only when the template runs; this checks them all, on every path."""
    from comicspec.geometry import _in_attribute
    found = list(_templates())
    assert len(found) > 40
    for where, strings in found:
        _in_attribute(strings)   # raises for a value inside a tag but outside quotes
        before_tag = strings[0].split("<")[0]
        assert '="' not in before_tag and "='" not in before_tag, f"{where} starts inside a tag"


# Even line weights: an ink line keeps its width on the page whatever the camera's zoom

def _zoomed(fig, background="cafe", zoom=2):
    """The stroked elements of the same scene in two panels, at zoom 1 and at `zoom`, as (tag, stroke, fill, width,
    d) in drawing order, one list per panel."""
    spec = {"page": {"width": 1000, "tiers": [{"h": 300, "panels": [{"w": .5}, {"w": .5}]}]},
            "panels": [{"camera": [310, 250, k], "background": background, "figures": [fig] if fig else []}
                       for k in (1, zoom)]}
    root = ET.fromstring(to_svg(spec))
    ns = "{http://www.w3.org/2000/svg}"
    panels = [g for g in root.iter(f"{ns}g") if (g.get("clip-path") or "").startswith("url(#cp")]   # not a head's own clips
    assert len(panels) == 2
    return [[(e.tag.removeprefix(ns), e.get("stroke"), e.get("fill"), float(e.get("stroke-width")), e.get("d"))
             for e in g.iter() if e.get("stroke-width") is not None] for g in panels]


@pytest.mark.parametrize("extra", [{}, {"lc": "#123456"}, {"degrade": .5}])
def test_an_ink_line_keeps_its_width_on_the_page_when_the_camera_zooms(extra):
    near, far = _zoomed({"x": 310, "y": 330, "shoes": "#ABCDEF", **extra})
    shoes = [(a[3], b[3]) for a, b in zip(near, far) if a[0] == "ellipse" and a[2] == "#ABCDEF"]
    assert len(shoes) == 2
    assert all(b == pytest.approx(a/2, abs=.01) for a, b in shoes)


def test_a_limb_keeps_its_thickness_and_only_its_edge_thins():
    near, far = _zoomed({"x": 310, "y": 330, "top": "#ABCDEF", "hands": "round"})   # the one hand that is the same shape at any size
    pairs = [(near[i-1][3], near[i][3], far[i-1][3], far[i][3]) for i in range(1, len(near))
             if near[i][1] == "#ABCDEF" and near[i][4] == near[i-1][4]]   # an arm's fill over its outline
    assert len(pairs) == 2
    for out1, fill1, out2, fill2 in pairs:
        assert fill2 == fill1
        assert (out2 - fill2)*2 == pytest.approx(out1 - fill1, abs=.02)   # the edge on the page, at zoom 2 and 1


@pytest.mark.parametrize("zoom", [2, .8])
def test_a_coloured_stroke_keeps_its_width_when_the_camera_zooms(zoom):
    near, far = _zoomed({"x": 310, "y": 330, "hands": "round"}, zoom=zoom)
    assert len(near) == len(far)
    coloured = [(a, b) for a, b in zip(near, far) if a[1] != "#1E1A16"]   # the café's and the figure's own colours
    assert len(coloured) >= 5 and all(a[3] == b[3] for a, b in coloured)


def test_a_stroke_in_its_own_fill_colour_is_part_of_the_shape_not_a_line():
    # ink-coloured hair: its outline stroke fattens the shape, so it keeps its width
    near, far = _zoomed({"x": 310, "y": 330, "hair": "#1E1A16", "fringe": True})
    own = [(a, b) for a, b in zip(near, far) if a[1] == a[2] == "#1E1A16"]
    assert own and all(a[3] == b[3] for a, b in own)


def test_at_zoom_one_nothing_changes():
    from comicspec.layout import even_lines
    from comicspec.geometry import INK
    svg = figure(x=310, y=330, lc="#123456")
    assert even_lines(svg, 1, {INK, "#123456"}) == svg


def test_an_ink_brow_over_a_fringe_thins_with_its_band_of_skin():
    near, far = _zoomed({"x": 310, "y": 330, "skin": "#ABCDEF", "fringe": True})
    brows = [(near[i-1][3], near[i][3], far[i-1][3], far[i][3]) for i in range(1, len(near))
             if near[i-1][1] == "#ABCDEF" and near[i][1] == "#1E1A16" and near[i][4] == near[i-1][4]]
    assert len(brows) == 2
    for band1, ink1, band2, ink2 in brows:
        assert band2 == pytest.approx(band1/2, abs=.01) and ink2 == pytest.approx(ink1/2, abs=.01)


def test_a_figures_line_colour_leaves_the_backgrounds_strokes_alone():
    bare = _zoomed(None, background="office")
    colour = "#8C9AA2"   # the office's blinds
    assert any(e[1] == colour for e in bare[1])
    near, far = _zoomed({"x": 310, "y": 330, "lc": colour}, background="office")
    assert [e[3] for e in far[:len(bare[1])]] == [e[3] for e in bare[1]]   # the office, drawn first, as without her
    assert any(e[1] == colour and e[3] < n[3] for e, n in zip(far[len(bare[1]):], near[len(bare[0]):]))   # her lines thin


@pytest.mark.parametrize("camera", [[310, 250, 0], [310, 250, -1], [310, 250], [310, 250, "2"], [310, 250, True],
                                    [310, 250, math.nan], [310, 250, math.inf], [math.nan, 250, 1], [310, -math.inf, 1]])
def test_a_camera_needs_finite_numbers_and_a_zoom_above_zero(camera):
    spec = {"page": {"width": 1000, "tiers": [{"h": 300, "panels": [{"w": .5}, {"w": .5}]}]},
            "panels": [{"camera": [310, 250, 1], "background": "cafe"}, {"camera": camera, "background": "cafe"}]}
    with pytest.raises(ValueError, match=r"^panel 2: camera must be \[x, y, zoom\], finite numbers with a zoom above 0"):
        to_svg(spec)


def test_a_cameras_yaml_nan_and_inf_are_refused():
    spec = yaml.safe_load("page: {width: 1000, tiers: [{h: 300, panels: [{w: 1}]}]}\n"
                          "panels: [{camera: [310, 250, .nan]}]")
    with pytest.raises(ValueError, match="panel 1: camera"):
        to_svg(spec)


from comicspec.layout import framed  # noqa: E402
from comicspec.spec import _cam, EXTENTS  # noqa: E402
from comicspec.figure import extent as person_extent  # noqa: E402
from comicspec.cephalopod import extent as ceph_extent  # noqa: E402
from comicspec.ai import extent as ai_extent  # noqa: E402

FRAME_PANEL = {"bbox": (0, 0, 400, 300)}


def _framing_spec(camera, balloons=(), figures=None, cast=None):
    """A 400 × 300 panel framed by `camera`, with ana and bea standing apart, and olga and claudia in the cast."""
    return {"page": {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "cast": cast or {"ana": {"x": 200, "ground": 425}, "bea": {"x": 420, "ground": 425, "s": .8},
                             "olga": {"kind": "cephalopod", "x": 300, "ground": 425},
                             "claudia": {"kind": "ai", "device": "laptop", "x": 300, "y": 425}},
            "panels": [{"camera": camera, "figures": figures or [{"who": "ana"}, {"who": "bea"}],
                        "balloons": list(balloons)}]}


def _framed_cam(spec):
    return _cam(1, spec["panels"][0], FRAME_PANEL, None, spec["cast"])


def test_a_framed_box_fills_the_panel_less_its_margin_whichever_way_is_tighter():
    cx, cy, k = framed((100, 200, 300, 250), FRAME_PANEL, margin=.1)   # wide: its width is the tighter fit
    assert (cx, cy) == (200, 225) and k == pytest.approx(400*.8/200)
    cx, cy, k = framed((100, 0, 120, 600), FRAME_PANEL, margin=0)      # tall: its height is
    assert (cx, cy) == (110, 300) and k == pytest.approx(300/600)


def test_headroom_keeps_the_top_of_the_panel_clear_above_the_box():
    box = (0, 0, 100, 200)
    cx, cy, k = framed(box, FRAME_PANEL, margin=.05, headroom=.25)
    assert k == pytest.approx(300*(1 - .1 - .25)/200)
    top = 150 + k*(box[1] - cy)   # where the box's top lands on the page, the panel's centre at y 150
    bottom = 150 + k*(box[3] - cy)
    assert top == pytest.approx(300*(.25 + .05)) and bottom == pytest.approx(300*(1 - .05))


def test_zoom_replaces_the_fitted_zoom_and_keeps_the_centre():
    assert framed((100, 200, 300, 250), FRAME_PANEL, zoom=3) == (200, 225, 3)


def test_a_frame_camera_frames_the_union_of_its_figures_boxes():
    spec = _framing_spec({"frame": ["ana", "bea"], "margin": .1})
    a, b = (person_extent(spec["cast"][n]) for n in ("ana", "bea"))
    box = (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))
    assert _framed_cam(spec) == pytest.approx(framed(box, FRAME_PANEL, .1))
    ET.fromstring(to_svg(spec))


def test_a_frame_camera_follows_its_figure_when_it_moves():
    here = _framed_cam(_framing_spec({"frame": "ana"}))
    moved = _framing_spec({"frame": "ana"})
    moved["cast"]["ana"]["x"] += 100
    there = _framed_cam(moved)
    assert there == pytest.approx((here[0] + 100, here[1], here[2]))


def test_a_frame_names_a_figure_by_its_id_or_its_cast_name():
    figs = [{"who": "ana", "id": "left"}, {"who": "ana", "id": "right", "x": 400}]
    by_id = _framed_cam(_framing_spec({"frame": "right"}, figures=figs))
    assert by_id == pytest.approx(_framed_cam(_framing_spec({"frame": "ana"}, figures=[{"who": "ana", "x": 400}])))
    both = _framed_cam(_framing_spec({"frame": "ana"}, figures=figs))   # a cast name takes every figure of it
    assert both == pytest.approx(_framed_cam(_framing_spec({"frame": ["left", "right"]}, figures=figs)))


@pytest.mark.parametrize("figures", [[{"who": "olga"}], [{"who": "claudia"}], [{"who": "ana"}, {"who": "olga"}]])
def test_a_frame_camera_frames_each_kind_of_cast_member(figures):
    spec = _framing_spec({"frame": [f["who"] for f in figures]}, figures=figures)
    cx, cy, k = _framed_cam(spec)
    assert all(math.isfinite(v) for v in (cx, cy, k)) and k > 0
    ET.fromstring(to_svg(spec))


def test_headroom_is_a_quarter_of_a_lettered_panel_and_none_of_a_bare_one():
    balloon_ = {"text": "Hola.", "at": [.5, .1], "width": 100, "speaker": "ana"}
    for balloons, room in (((), 0), ((balloon_,), .25)):
        spec = _framing_spec({"frame": "ana"}, balloons)
        box = person_extent(spec["cast"]["ana"])
        assert _framed_cam(spec) == pytest.approx(framed(box, FRAME_PANEL, .1, None, room))
    spec = _framing_spec({"frame": "ana", "headroom": 0}, (balloon_,))
    assert _framed_cam(spec) == pytest.approx(framed(person_extent(spec["cast"]["ana"]), FRAME_PANEL, .1))


@pytest.mark.parametrize("extent, pose", [
    (person_extent, {"x": 300, "ground": 425}),
    (person_extent, {"x": 300, "ground": 425, "armA": [170, 0], "legA": {"forward": 90, "knee": 90},
                     "legB": {"forward": 90, "knee": 90}}),
    (ceph_extent, {"x": 300, "ground": 425}),
    (ceph_extent, {"x": 300, "ground": 425, "species": "squid"}),
])
def test_a_closer_shot_frames_less_from_the_same_top(extent, pose):
    close, medium, wide = (extent(pose, s) for s in ("close", "medium", "wide"))
    assert close[3] < medium[3] < wide[3]
    assert wide[1] <= medium[1] + 1e-9 and wide[1] <= close[1] + 1e-9


def test_an_ais_shots_all_frame_its_device():
    pose = {"device": "laptop", "x": 300, "y": 425}
    assert ai_extent(pose, "close") == ai_extent(pose, "medium") == ai_extent(pose, "wide")


def test_a_standing_persons_box_runs_from_their_hair_to_their_shoes():
    from comicspec.figure import arm_points, head_outline
    pose = {"x": 300, "ground": 425, "armA": [120, 30], "armB": [-20, 0]}
    x0, y0, x1, y1 = person_extent(pose)
    assert y0 < min(y for _, y in head_outline(pose)) and 425 < y1 < 432
    for w in "AB":
        for x, y in arm_points(pose, w):
            assert x0 < x < x1 and y0 < y < y1


def test_a_frame_camera_frames_an_insets_own_figures():
    spec = _framing_spec([200, 300, 1])
    spec["panels"][0]["inset"] = {"at": "top-right", "w": .4, "h": .5, "camera": {"frame": "bea"},
                                  "figures": [{"who": "bea"}]}
    ET.fromstring(to_svg(spec))
    spec["panels"][0]["inset"]["camera"] = {"frame": "ana"}
    with pytest.raises(ValueError, match=r"^panel 1 inset: camera: frame names 'ana', which this panel doesn't draw; "
                                         r"it draws bea$"):
        to_svg(spec)


def test_a_frame_camera_in_a_panel_with_a_parallax_layer_renders():
    spec = _framing_spec({"frame": "ana"})
    spec["page"]["layers"] = {"far": {"z": 5, "parallax": .5, "items": [{"type": "chair", "x": 200}]}}
    ET.fromstring(to_svg(spec))


@pytest.mark.parametrize("camera, message", [
    ({"frame": "zoe"}, r"camera: frame names 'zoe', which this panel doesn't draw; it draws ana, bea$"),
    ({"frame": []}, r"camera: frame must name one figure or a list of them, not \[\]"),
    ({"frame": None}, r"camera: frame must name one figure or a list of them, not None"),
    ({"frame": [1]}, r"camera: frame must name one figure or a list of them"),
    ({"frame": "ana", "shot": "extreme"}, r"camera: shot must be one of close, medium, wide, not 'extreme'"),
    ({"frame": "ana", "margn": .1}, r"camera has no margn; did you mean margin\?"),
    ({"frame": "ana", "margin": .3, "headroom": .4}, r"camera: a margin of 0.3 on each side and headroom of 0.4 leave"),
] + [({"frame": "ana", key: v}, rf"camera: {key} must be ")
     for key in ("margin", "headroom", "zoom") for v in (math.nan, math.inf, -math.inf, True, "0.1", -1)]
  + [({"frame": "ana", "margin": .5}, r"camera: margin must be a number from 0 up to 0.5, not 0.5"),
     ({"frame": "ana", "zoom": 0}, r"camera: zoom must be a number above 0, not 0")])
def test_a_frame_camera_refuses_what_it_cant_frame(camera, message):
    with pytest.raises(ValueError, match=r"^panel 1: " + message):
        to_svg(_framing_spec(camera))


@pytest.mark.parametrize("key", ["margin", "headroom", "zoom", "shot"])
def test_a_frame_cameras_null_keeps_the_default(key):
    assert _framed_cam(_framing_spec({"frame": "ana", key: None})) == _framed_cam(_framing_spec({"frame": "ana"}))


def test_a_frame_camera_on_a_screen_panel_is_refused():
    spec = yaml.safe_load(SCREEN_SPEC % ("{device: phone, who: claudia}", ROWS) + "    camera: {frame: claudia}\n")
    with pytest.raises(ValueError, match="screen panel"):
        to_svg(spec)


@pytest.mark.parametrize("kind", ["robot", ["ai"]])
def test_a_frame_camera_on_an_unknown_kind_gives_the_kind_error(kind):
    spec = _framing_spec({"frame": "ana"})
    spec["cast"]["ana"]["kind"] = kind
    with pytest.raises(ValueError, match=r"^panel 1, ana: kind must be ai or cephalopod, or left out for a person"):
        to_svg(spec)


def test_extents_cover_every_kind_a_cast_member_can_be():
    from comicspec.spec import KINDS
    assert set(EXTENTS) == set(KINDS)


# --- the mobile layout ---

from comicspec.spec import _mobile, _prefixed, render  # noqa: E402

MOBILE_SPEC = """page: {width: 800, gutter_x: 20, gutter_y: 20, tiers: [{h: 300, panels: [{w: 0.5}, {w: 0.5}]}]}
cast:
  ana: {x: 250, y: 330, yaw: 30}
  bea: {x: 400, y: 330, yaw: -30}
panels:
  - camera: [310, 250, 1]
    background: {type: plain, color: "#EEE"}
    figures: [{who: ana}, {who: bea}]
    balloons: [{text: "Hola.", at: [0.3, 0.12], width: 100, speaker: ana},
               {text: "Hi.", at: [0.7, 0.12], width: 80, speaker: bea}]
    captions: [{text: "Arriba.", at: top-right, width: 120}]
  - camera: {frame: [ana, bea]}
    background: {type: plain, color: "#EEE"}
    under: [{type: chair, x: 300}]
    figures: [{who: ana}, {who: bea}]
    inset: {at: top-right, w: 0.3, h: 0.3, camera: [250, 200, 2]}
    layers: {wash: {z: 15, items: [{type: chair, x: 200}], clip: [[0, 0], [300, 0], [300, 300]]}}
mobile:
  tiers: [{h: 250, panels: [{w: 1}]}, {h: 250, panels: [{w: 1}]}]
"""


def _mobile_spec(**changes):
    spec = yaml.safe_load(MOBILE_SPEC)
    spec["mobile"].update(changes)
    return spec


def test_the_mobile_layout_lays_the_panels_out_on_its_own_tiers():
    spec = _mobile_spec()
    m = _mobile(spec)
    assert m["page"]["width"] == 360 and m["page"]["gutter_x"] == 10 and m["page"]["gutter_y"] == 12
    assert m["page"]["tiers"] == spec["mobile"]["tiers"]
    _, w, h = render(spec, "mobile")
    assert w == 360 and h == pytest.approx(512, abs=1)
    _, dw, _ = render(spec)
    assert dw == 800


def test_a_list_camera_is_scaled_to_contain_what_the_desktop_panel_showed():
    spec = _mobile_spec()
    # desktop panel: (800 - 20) / 2 = 390 by 300; mobile: 360 by 250, so min(360/390, 250/300), the height's
    assert _mobile(spec)["panels"][0]["camera"] == pytest.approx([310, 250, 250 / 300])
    spec["panels"][0]["camera"] = [310, 250, 2]
    assert _mobile(spec)["panels"][0]["camera"] == pytest.approx([310, 250, 2 * 250 / 300])
    spec["mobile"]["tiers"] = [{"h": 400, "panels": [{"w": 1}]}] * 2   # a taller panel: now the width's
    assert _mobile(spec)["panels"][0]["camera"] == pytest.approx([310, 250, 2 * 360 / 390])


def test_a_frame_camera_is_left_to_refit_the_mobile_panel():
    spec = _mobile_spec()
    assert _mobile(spec)["panels"][1]["camera"] == {"frame": ["ana", "bea"]}


def test_an_insets_list_camera_is_contained_too():
    spec = _mobile_spec()
    # the inset is 0.3 of its panel both ways, so it scales as the panel does
    assert _mobile(spec)["panels"][1]["inset"]["camera"] == pytest.approx([250, 200, 2 * 250 / 300])


def test_mobile_panels_override_a_panels_camera_and_its_lettering_by_place():
    spec = _mobile_spec(panels={1: {"camera": [300, 240, 0.8],
                                    "balloons": [None, {"at": [0.6, 0.2], "width": 70, "size": 13}],
                                    "captions": [{"at": "bottom-left", "width": 0.5}]}})
    ps = _mobile(spec)["panels"][0]
    assert ps["camera"] == [300, 240, 0.8]
    assert ps["balloons"][0] == spec["panels"][0]["balloons"][0]
    assert ps["balloons"][1] == {**spec["panels"][0]["balloons"][1], "at": [0.6, 0.2], "width": 70, "size": 13}
    assert ps["captions"][0]["at"] == "bottom-left" and ps["captions"][0]["text"] == "Arriba."
    assert spec["panels"][0]["camera"] == [310, 250, 1]   # the desktop panel is untouched
    assert "13" in render(spec, "mobile")[0]


def test_a_shorter_override_list_keeps_the_rest_and_null_keeps_one():
    spec = _mobile_spec(panels={1: {"balloons": [{"at": None, "width": 90}]}})
    b = _mobile(spec)["panels"][0]["balloons"]
    assert b[0] == {**spec["panels"][0]["balloons"][0], "width": 90} and b[1] == spec["panels"][0]["balloons"][1]


@pytest.mark.parametrize("mobile, message", [
    ({"tiers": [{"h": 250, "panels": [{"w": 1}]}]}, r"^mobile: its tiers lay out 1 panels but the spec has 2$"),
    ({"tiers": [], "colour": 1}, r"^mobile has no colour"),
    ({"tiers": None}, r"^mobile: tiers can't be null"),
    ("phone", r"^mobile must be a mapping with tiers, not 'phone'$"),
    ({"panels": {3: {}}}, r"^mobile: panels: 3 isn't a panel; number them from 1 to 2$"),
    ({"panels": {True: {}}}, r"^mobile: panels: True isn't a panel"),
    ({"panels": {"one": {}}}, r"^mobile: panels: 'one' isn't a panel"),
    ({"panels": [1]}, r"^mobile: panels must be a mapping from panel number"),
    ({"panels": {1: {"figures": []}}}, r"^mobile: panel 1 has no figures"),
    ({"panels": {1: "close"}}, r"^mobile: panel 1 must be a mapping of camera, balloons, captions"),
    ({"panels": {1: {"balloons": [{}, {}, {}]}}}, r"^mobile: panel 1, balloons lists 3 but the panel has 2 balloons$"),
    ({"panels": {1: {"balloons": {"at": [0, 0]}}}}, r"^mobile: panel 1, balloons must be a list"),
    ({"panels": {1: {"balloons": [{"text": "Adiós."}]}}}, r'^mobile: panel 1, balloon 1 "Hola." has no text: use at, width, size$'),
    ({"panels": {1: {"balloons": ["x"]}}}, r'^mobile: panel 1, balloon 1 "Hola." must be a mapping of at'),
    ({"panels": {2: {"captions": [{}]}}}, r"^mobile: panel 2, captions lists 1 but the panel has 0 captions$"),
])
def test_a_wrong_mobile_block_is_refused(mobile, message):
    spec = yaml.safe_load(MOBILE_SPEC)
    spec["mobile"] = {"tiers": spec["mobile"]["tiers"], **mobile} if isinstance(mobile, dict) else mobile
    with pytest.raises(ValueError, match=message):
        render(spec, "mobile")


@pytest.mark.parametrize("key", ["width", "gutter_x", "gutter_y"])
@pytest.mark.parametrize("value", [float("nan"), float("inf"), True, "360", -1])
def test_the_mobile_pages_numbers_are_checked(key, value):
    if key != "width" and value == float("inf"):
        value = -float("inf")
    with pytest.raises(ValueError, match=rf"^mobile: {key} must be a number"):
        render(_mobile_spec(**{key: value}), "mobile")
    with pytest.raises(ValueError, match=rf"^mobile: {key} can't be null"):
        render(_mobile_spec(**{key: None}), "mobile")


@pytest.mark.parametrize("cam", [[1, 2, "c"], ["a", "b", "c"], [1, 2, True], [1, 2, float("nan")]])
def test_a_wrong_desktop_camera_gives_its_named_error_on_mobile_too(cam):
    spec = _mobile_spec()
    spec["panels"][0]["camera"] = cam
    with pytest.raises(ValueError, match=r"^panel 1: camera must be \[x, y, zoom\]"):
        render(spec, "mobile")


def test_a_json_specs_panel_numbers_are_strings():
    spec = _mobile_spec(panels={"1": {"camera": [300, 240, 0.8]}})
    assert _mobile(spec)["panels"][0]["camera"] == [300, 240, 0.8]
    with pytest.raises(ValueError, match=r"^mobile: panels: panel 1 is given twice$"):
        render(_mobile_spec(panels={"1": {}, 1: {}}), "mobile")
    with pytest.raises(ValueError, match=r"^mobile: panels: '1\.5' isn't a panel"):
        render(_mobile_spec(panels={"1.5": {}}), "mobile")


@pytest.mark.parametrize("key, value, says", [
    ("width", v, "a number above 0") for v in (float("nan"), float("inf"), True, "x", 0, -3, 10**400)
] + [
    ("size", v, "a number from 1 to 1000") for v in BAD_SIZES
] + [
    ("at", v, "at takes a corner name") for v in ("top", [0.5], [float("nan"), 0.2], [True, 0.2], "x-y", 3, [10**400, .2])
])
def test_a_mobile_balloons_overrides_are_checked(key, value, says):
    spec = _mobile_spec(panels={1: {"balloons": [{key: value}]}})
    with pytest.raises(ValueError, match=rf'^mobile: panel 1, balloon 1 "Hola.": {re.escape(says if key == "at" else f"{key} must be {says}")}'):
        render(spec, "mobile")


@pytest.mark.parametrize("key, value", [("height", float("inf")), ("size", "12"), ("width", float("nan")),
                                        ("size", 1e-4), ("size", 10**9), ("size", 10**400), ("width", 10**400),
                                        ("height", True), ("fit", "yes"), ("fit", 1)])
def test_a_mobile_captions_overrides_are_checked(key, value):
    spec = _mobile_spec(panels={1: {"captions": [{key: value}]}})
    with pytest.raises(ValueError, match=rf'^mobile: panel 1, caption 1 "Arriba.": {key} must be'):
        render(spec, "mobile")


def test_a_mobile_block_needs_tiers():
    spec = yaml.safe_load(MOBILE_SPEC)
    spec["mobile"] = {"width": 360}
    with pytest.raises(ValueError, match=r"^mobile: needs tiers, its own page layout of the spec's panels$"):
        render(spec, "mobile")


def test_a_gutter_may_be_zero_but_the_width_may_not():
    render(_mobile_spec(gutter_x=0, gutter_y=0), "mobile")
    with pytest.raises(ValueError, match=r"^mobile: width must be a number above 0, not 0$"):
        render(_mobile_spec(width=0), "mobile")


def test_a_spec_without_a_mobile_block_has_no_mobile_layout():
    spec = yaml.safe_load(MOBILE_SPEC)
    del spec["mobile"]
    with pytest.raises(ValueError, match=r"^the spec has no mobile: block, so it has no mobile layout$"):
        render(spec, "mobile")
    spec["mobile"] = None   # null is no mobile block
    with pytest.raises(ValueError, match=r"no mobile: block"):
        render(spec, "mobile")
    assert "svg.mobile" not in to_html(spec)
    with pytest.raises(ValueError, match=r"^the layout is desktop or mobile, not 'phone'$"):
        render(spec, "phone")


def test_the_mobile_copy_prefixes_its_ids_and_references():
    inner, _, _ = render(_mobile_spec(), "mobile")
    ids = re.findall(r'\sid="([^"]+)"', inner)
    assert ids and all(i.startswith("m-") for i in ids)
    refs = re.findall(r'url\(#([^)]+)\)', inner)
    assert refs and all(r.startswith("m-") for r in refs) and set(refs) <= set(ids)


def test_prefixing_touches_tags_only_and_ids_the_svg_defines():
    svg = '<clipPath id="cp0"></clipPath><g clip-path="url(#cp0)" fill="url(#elsewhere)"><text>url(#cp0)</text></g>'
    assert _prefixed(svg, "m-") == ('<clipPath id="m-cp0"></clipPath><g clip-path="url(#m-cp0)" '
                                    'fill="url(#elsewhere)"><text>url(#cp0)</text></g>')


def test_the_html_holds_both_layouts_with_no_id_twice():
    page = to_html(_mobile_spec())
    root = ET.fromstring(page.split("<main>", 1)[1].split("</main>", 1)[0].join(["<main>", "</main>"]))
    svgs = root.findall("{http://www.w3.org/2000/svg}svg") or root.findall("svg")
    assert [s.get("class") for s in svgs] == ["desktop", "mobile"]
    assert len({s.get("aria-label") for s in svgs}) == 1
    ids = re.findall(r'\sid="([^"]+)"', page)
    assert len(ids) == len(set(ids))
    assert "@media (max-width: 720px)" in page and "max-width: 360px" in page


def test_the_html_of_a_spec_without_mobile_has_one_strip_and_no_switch():
    spec = yaml.safe_load(MOBILE_SPEC)
    del spec["mobile"]
    page = to_html(spec)
    assert page.count("<svg") == 1 and "@media" not in page and 'class="desktop"' not in page


def test_the_lint_checks_both_layouts_and_says_which():
    spec = _mobile_spec(panels={1: {"balloons": [{"at": [0.02, 0.02]}]}})
    found = spec_lint(spec)
    assert not any("border" in m for m in found if not m.startswith("mobile: "))
    assert any(m.startswith('mobile: panel 1, "Hola.": balloon') for m in found)


def test_the_cli_renders_a_mobile_svg_and_names_it_in_a_folder(tmp_path):
    spec = tmp_path / "m.yaml"
    spec.write_text(MOBILE_SPEC)
    assert cli_main(["render", str(spec), "--layout", "mobile", "-o", str(tmp_path / "one.svg")]) == 0
    assert 'viewBox="0 0 360 ' in (tmp_path / "one.svg").read_text()
    assert cli_main(["render", str(spec), "--layout", "mobile", "--format", "svg", "-o", str(tmp_path / "out")]) == 0
    assert (tmp_path / "out" / "m.mobile.svg").is_file()
    assert cli_main(["render", str(spec), "-o", str(tmp_path / "d.svg")]) == 0
    assert 'viewBox="0 0 800 ' in (tmp_path / "d.svg").read_text()


def test_the_cli_refuses_a_mobile_html_and_a_spec_without_mobile(tmp_path, capsys):
    spec = tmp_path / "m.yaml"
    spec.write_text(MOBILE_SPEC)
    assert cli_main(["render", str(spec), "--layout", "mobile", "-o", str(tmp_path / "x.html")]) == 2
    assert "--layout is for SVG and PNG" in capsys.readouterr().err
    plain = tmp_path / "p.yaml"
    plain.write_text(MOBILE_SPEC.split("mobile:")[0])
    with pytest.raises(ValueError, match="no mobile: block"):
        cli_main(["render", str(plain), "--layout", "mobile", "-o", str(tmp_path / "p.svg")])


@pytest.mark.parametrize("background", ["cafe", "office"])
def test_a_backgrounds_ink_lines_keep_their_width_when_the_camera_zooms(background):
    near, far = _zoomed(None, background=background)
    ink = [(a[3], b[3]) for a, b in zip(near, far) if a[1] == "#1E1A16" and a[2] != "#1E1A16"]
    assert ink and all(b == pytest.approx(a/2, abs=.01) for a, b in ink)


@pytest.mark.parametrize("layer", ["under", "over"])
def test_a_props_ink_lines_keep_their_width_when_the_camera_zooms(layer):
    spec = {"page": {"width": 1000, "tiers": [{"h": 300, "panels": [{"w": .5}, {"w": .5}]}]},
            "panels": [{"camera": [310, 250, k], "background": "none", layer: [{"type": "table", "x": 310}]}
                       for k in (1, 2)]}
    root = ET.fromstring(to_svg(spec))
    ns = "{http://www.w3.org/2000/svg}"
    near, far = [[(e.get("stroke"), e.get("fill"), float(e.get("stroke-width"))) for e in g.iter()
                  if e.get("stroke-width") is not None] for g in root.iter(f"{ns}g") if g.get("clip-path")]
    ink = [(a[2], b[2]) for a, b in zip(near, far) if a[0] == "#1E1A16" and a[1] != "#1E1A16"]
    assert ink and all(b == pytest.approx(a/2, abs=.01) for a, b in ink)


# Moods: a named bundle of expression keys, between the cast entry and the panel

from comicspec.moods import MOOD_KEYS  # noqa: E402
from comicspec.spec import _pose  # noqa: E402


def test_a_mood_sits_between_the_cast_entry_and_the_panel():
    cast = {"ana": {"eyes": "dot", "mouth": "smile", "brows": "neutral", "mood": "angry"}}
    assert _pose(cast, {"who": "ana"})["eyes"] == "narrow"                     # the mood over the cast entry
    assert _pose(cast, {"who": "ana", "eyes": "wide"})["eyes"] == "wide"       # the panel over the mood
    assert _pose(cast, {"who": "ana", "mood": "happy"})["mouth"] == "open"     # the panel's mood over the entry's
    assert _pose({"ana": {"mouth": "smile"}}, {"who": "ana"})["mouth"] == "smile"   # no mood, no change


def test_a_mood_and_the_moods_never_reach_the_drawer():
    pose = _pose({"ana": {"moods": {"smug": {"eyes": "half"}}, "mood": "smug"}}, {"who": "ana"})
    assert pose["eyes"] == "half" and "mood" not in pose and "moods" not in pose


def test_a_cast_mood_overrides_a_global_one_whole():
    cast = {"ana": {"moods": {"happy": {"mouth": "grin"}}}}
    pose = _pose(cast, {"who": "ana", "mood": "happy"})
    assert pose["mouth"] == "grin" and "eyes" not in pose   # the global happy's eyes don't come with it


def test_a_mood_draws_as_its_keys_would():
    spec = lambda fig: {"page": {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
                        "panels": [{"camera": [310, 250, 1], "figures": [fig]}]}
    assert to_svg(spec({"mood": "surprised"})) == to_svg(spec(dict(MOODS["surprised"])))


def test_an_unknown_mood_is_refused_naming_those_available():
    with pytest.raises(ValueError, match=r"ana: no mood 'gleeful': use sly, neutral, happy, surprised, angry, worried, "
                                         r"embarrassed, cursing, sinister, smug, menacing, saintly$"):
        _pose({"ana": {"moods": {"sly": {"eyes": "half"}}}}, {"who": "ana", "mood": "gleeful"})


@pytest.mark.parametrize("moods, msg", [
    ({"smug": {"armA": [10, 0]}}, r"mood 'smug' has no armA: use eyes, brows, mouth"),
    ({"smug": "half"}, r"mood 'smug' must be a name with a mapping of keys"),
    (["smug"], r"moods must be a mapping of names to keys"),
])
def test_a_mood_with_a_key_it_cant_set_is_refused(moods, msg):
    with pytest.raises(ValueError, match=msg):
        _pose({"ana": {"moods": moods}}, {"who": "ana"})   # checked even when no figure takes it


def test_a_cephalopod_takes_a_mood():
    spec = lambda fig: {"page": {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
                        "panels": [{"camera": [310, 250, 1], "figures": [{"kind": "cephalopod", **fig}]}]}
    assert to_svg(spec({"mood": "worried"})) == to_svg(spec(dict(MOODS["worried"])))
    assert to_svg(spec({"mood": "worried"})) != to_svg(spec({}))


def _blots(svg):
    """The inkblots of a rorschach pattern: each blot's path as a list of (x, y) points."""
    import re
    group = re.search(r'<g opacity="[^"]+">(.*?)</g>', svg)
    return [[(float(a), float(b)) for a, b in re.findall(r'(-?[\d.]+) (-?[\d.]+)', d)]
            for d in re.findall(r'd="([^"]+)"', group[1])] if group else []


@pytest.mark.parametrize("species", ["octopus", "squid", "cuttlefish"])
@pytest.mark.parametrize("seed", [1, 2, "pulpo"])
def test_a_rorschach_pattern_mirrors_its_blots_inside_the_mantle(species, seed):
    import math
    from comicspec.cephalopod import rorschach, _ellipse_of
    blots = _blots(rorschach(species, 0, "#D66A4E", seed, .3))
    cx, cy, rx, ry = _ellipse_of(species, 0)
    assert 6 <= len(blots) <= 10 and len(blots) % 2 == 0
    for blot, mirror in zip(blots[::2], blots[1::2]):
        assert [(round(2*cx - x, 1), round(y, 1)) for x, y in blot] == [(round(x, 1), round(y, 1)) for x, y in mirror]
    assert all(math.hypot((x - cx)/rx, (y - cy)/ry) <= .89 for b in blots for x, y in b)


@pytest.mark.parametrize("species", ["octopus", "squid", "cuttlefish"])
@pytest.mark.parametrize("yaw", [0, 45, 90, -60, 180])
def test_a_rorschach_pattern_stays_inside_the_drawn_mantle(species, yaw):
    import re
    from comicspec.cephalopod import rorschach, _mantle
    from comicspec.geometry import inside
    body = re.search(r'd="(M[^"]+)Z"', _mantle(species, yaw, "#D66A4E", INK)[1])[1]   # the outline as drawn
    outline = [(float(a), float(b)) for a, b in re.findall(r'(-?[\d.]+) (-?[\d.]+)', body)]
    for seed in range(1, 9):
        assert all(inside(pt, outline) for b in _blots(rorschach(species, yaw, "#D66A4E", seed, .3)) for pt in b)


def test_a_rorschach_pattern_re_forms_with_the_seed_and_is_faint():
    from comicspec.cephalopod import cephalopod
    one, two = cephalopod(pattern="rorschach", seed=1), cephalopod(pattern="rorschach", seed=2)
    assert _blots(one) and _blots(one) != _blots(two) and _blots(one) == _blots(cephalopod(pattern="rorschach", seed=1))
    assert '<g opacity="0.3">' in one and '<g opacity="0.5">' in cephalopod(pattern="rorschach", pattern_opacity=.5)
    assert _blots(cephalopod()) == []


@pytest.mark.parametrize("bad", ["checks", True, 1, float("nan")])
def test_a_cephalopod_refuses_a_pattern_it_doesnt_draw(bad):
    from comicspec.cephalopod import cephalopod
    with pytest.raises(ValueError, match="pattern must be one of rorschach, or left out"):
        cephalopod(pattern=bad)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), True, ".3", 0, 1.5])   # null: its default
def test_a_cephalopod_refuses_a_pattern_opacity_out_of_range(bad):
    from comicspec.cephalopod import cephalopod
    with pytest.raises(ValueError, match="pattern_opacity must be a number above 0 and at most 1"):
        cephalopod(pattern="rorschach", pattern_opacity=bad)


def test_rorschach_blots_take_their_colours_from_the_list_in_mirrored_pairs():
    import re
    from comicspec.cephalopod import rorschach
    from comicspec.geometry import shade
    palette = ["#E24A32", "#3C6FB0", "#F4D84A"]
    fills = re.findall(r'fill="(#[0-9A-Fa-f]+)"', rorschach("octopus", 0, "#D66A4E", 7, .9, palette))
    assert set(fills) <= set(palette) and len(set(fills)) > 1
    assert fills[::2] == fills[1::2]   # each blot and its mirror image share a colour
    assert set(re.findall(r'fill="(#[0-9A-Fa-f]+)"', rorschach("octopus", 0, "#D66A4E", 7, .9))) == {shade("#D66A4E", .6)}
    # the same seed lays out the same blots, whatever their colours
    assert _blots(rorschach("octopus", 0, "#D66A4E", 7, .9, palette)) == _blots(rorschach("octopus", 0, "#D66A4E", 7, .9))


@pytest.mark.parametrize("bad", [[], None, "#E24A32", ["red"], ["#E24A32", 1], [float("nan")], True])
def test_a_cephalopod_refuses_pattern_colours_that_arent_hex(bad):
    from comicspec.cephalopod import cephalopod
    if bad is None:
        assert cephalopod(pattern="rorschach", pattern_colours=None)   # null leaves the blots a shade of the skin
        return
    with pytest.raises(ValueError, match="pattern_colours must be a list of hex colours"):
        cephalopod(pattern="rorschach", pattern_colours=bad)


@pytest.mark.parametrize("key, value, msg", [
    ("mood", "happy", r"claudia: no mood 'happy' for an AI: use sinister, smug, menacing, saintly"),
    ("mood", True, r"claudia: no mood True for an AI"),
    ("moods", {"smug": {"eyes": "half"}}, r"claudia: an AI takes a mood of sinister, smug, menacing, saintly, not moods of its own"),
])
def test_an_ai_takes_only_its_own_moods(key, value, msg):
    with pytest.raises(ValueError, match=msg):
        _pose({"claudia": {"kind": "ai", key: value}}, {"who": "claudia"})


def test_a_cast_entry_adds_moods_to_its_cast_files(tmp_path):
    (tmp_path / "cast").mkdir()
    (tmp_path / "cast" / "ana.yaml").write_text("moods: {smug: {eyes: half}, sly: {gaze: left}}\n")
    spec = load(_spec_with_cast(tmp_path / "specs", {"ana": {"from": "ana", "moods": {"sly": {"gaze": "right"}}}}))
    assert spec["cast"]["ana"]["moods"] == {"smug": {"eyes": "half"}, "sly": {"gaze": "right"}}


def test_mood_keys_are_expression_keys_the_drawers_know():
    assert set(MOOD_KEYS) <= set(DEF) and all(set(m) <= set(MOOD_KEYS) for m in MOODS.values())


@pytest.mark.parametrize("own", [0, 1, 7])
def test_a_sheet_draws_a_cast_files_own_moods_first_in_rows_of_six(own):
    moods = {f"m{i}": {"eyes": "half"} for i in range(own)}
    moods["happy"] = {"mouth": "grin"}   # overrides a global one, drawn in its place
    spec = sheet_spec("ana", {**LOOK, "moods": moods})
    names = [f"m{i}" for i in range(own)] + list(MOODS)
    faces = [p for p in spec["panels"] if p.get("figures") and p["figures"][0].get("mood")]
    assert [p["figures"][0]["mood"] for p in faces] == names
    assert [p["captions"][0]["text"] for p in faces] == names
    rows = spec["page"]["tiers"][2:]
    assert len(rows) == -(-len(names) // 6)
    for row in rows:   # a short row is padded with empty columns, so its faces line up with the row above
        assert [pn["w"] for pn in row["panels"]] == pytest.approx([1/6]*6)
    assert len(spec["panels"]) == sum(len(t["panels"]) for t in spec["page"]["tiers"])
    to_svg(spec)   # and it renders


def _faces(spec):
    return {p["figures"][0]["mood"]: p for p in spec["panels"] if p.get("figures") and p["figures"][0].get("mood")}


def test_a_sheet_frames_each_mood_where_it_puts_the_head():
    from comicspec.figure import head_outline
    spec = sheet_spec("ana", {**LOOK, "moods": {"askew": {"tilt": 25, "lean": 12}}})
    faces = _faces(spec)
    centre = lambda m: [sum(c)/len(c) for c in zip(*head_outline(_pose(spec["cast"], {"who": "rest", "mood": m})))]
    off = lambda m: [faces[m]["camera"][i] - centre(m)[i] for i in (0, 1)]
    assert off("askew") == pytest.approx(off("neutral"), abs=.1)     # the camera follows the head
    assert faces["askew"]["camera"] != faces["neutral"]["camera"]
    assert all(faces[m]["camera"] == faces["neutral"]["camera"] for m in MOODS)   # the global moods don't move it


def test_a_cephalopod_sheet_takes_the_cast_files_moods_and_a_mood_on_its_card():
    look = {"kind": "cephalopod", "moods": {"smug": {"eyes": "half", "tilt": 10}}, "card": {"pose": {"mood": "smug"}}}
    spec = sheet_spec("olga", look)
    assert list(_faces(spec)) == ["smug", *MOODS]
    assert spec["cast"]["hero"]["mood"] == "smug"
    ET.fromstring(to_svg(spec))


def test_a_cast_files_own_mood_on_its_rest_pose_reaches_a_sheet():
    for look in ({**LOOK, "mood": "happy"}, {"kind": "cephalopod", "mood": "happy"}):
        ET.fromstring(to_svg(sheet_spec("ana", look)))


@pytest.mark.parametrize("key, msg", [("mood: happy", r"claudia: no mood 'happy' for an AI"),
                                      ("moods: {smug: {eyes: half}}", r"claudia: an AI takes a mood of")])
def test_an_ai_on_a_screen_takes_only_its_own_moods(key, msg):
    spec = yaml.safe_load(SCREEN_SPEC.replace('mark: "#4F7FD9"}', f'mark: "#4F7FD9", {key}}}')
                          % ("{device: phone, who: claudia}", ROWS))
    with pytest.raises(ValueError, match=msg):
        to_svg(spec)


def test_an_ai_on_a_screen_shows_its_mood():
    plain = to_svg(yaml.safe_load(SCREEN_SPEC % ("{device: phone, who: claudia}", ROWS)))
    smug = to_svg(yaml.safe_load(SCREEN_SPEC.replace('mark: "#4F7FD9"}', 'mark: "#4F7FD9", mood: smug}')
                                 % ("{device: phone, who: claudia}", ROWS)))
    assert smug != plain


def test_a_panels_moods_add_to_its_cast_entrys():
    cast = {"ana": {"moods": {"smug": {"eyes": "half"}}}}
    assert _pose(cast, {"who": "ana", "moods": {"sly": {"gaze": "left"}}, "mood": "smug"})["eyes"] == "half"
    assert _pose(cast, {"who": "ana", "moods": {"sly": {"gaze": "left"}}, "mood": "sly"})["gaze"] == "left"
    assert _pose(cast, {"who": "ana", "moods": {"smug": {"eyes": "wide"}}, "mood": "smug"})["eyes"] == "wide"
    with pytest.raises(ValueError, match=r"ana: no mood 'x': use smug, sly, neutral"):
        _pose(cast, {"who": "ana", "moods": {"sly": {"gaze": "left"}}, "mood": "x"})


# Hands: a shape at the end of each arm, turned along the forearm

from comicspec.figure import hand_shapes, held as phone_at, mouth as mouth_at  # noqa: E402
from comicspec.hands import HAND_SHAPES, R_HAND, hand, knuckle_side, thumb_side  # noqa: E402
from comicspec.geometry import INK  # noqa: E402


def _points(svg):
    """Every coordinate pair in a hand's paths, end points and control points alike."""
    nums = [float(v) for d in re.findall(r' d="([^"]+)"', svg) for v in re.findall(r"-?[\d.]+", d)]
    return list(zip(nums[::2], nums[1::2]))


def test_each_hand_shape_draws_and_differs_from_the_others():
    svgs = [figure(hands=s, armA=(60, 40), armB=(-60, -40)) for s in HAND_SHAPES]
    assert len(set(svgs)) == len(HAND_SHAPES)
    for svg in svgs:
        ET.fromstring(f"<svg>{svg}</svg>")


@pytest.mark.parametrize("pose, key", [({"pocket": "A", "handA": "point"}, "handA"),
                                       ({"pocket": "both", "handB": "fist"}, "handB")])
def test_a_shape_for_a_pocketed_hand_is_refused(pose, key):
    with pytest.raises(ValueError, match=rf"{key}: hand {key[-1]} is in a pocket, so it has no shape"):
        figure(**pose)


def test_hands_still_shapes_the_hand_out_of_the_pocket():
    assert figure(pocket="A", hands="point") != figure(pocket="A", hands="fist")


@pytest.mark.parametrize("key", ["hands", "handA", "handB"])
def test_an_unknown_hand_shape_is_refused(key):
    with pytest.raises(ValueError, match=rf"{key}: no 'claw'; use one of round, open, point, fist, hold, thumbs-up, frame, throw, grasp$"):
        figure(**{key: "claw"})


def test_round_hands_draw_the_circle_they_always_did():
    assert hand("round", (3.5, 4.5), 30, 1, "#F6DCC0", INK) == \
        '<circle cx="3.5" cy="4.5" r="5.5" fill="#F6DCC0" stroke="#1E1A16" stroke-width="1.6"></circle>'


@pytest.mark.parametrize("pose, expected", [
    ({}, {"A": "open", "B": "open"}),
    ({"hold": ["mug", "A"]}, {"A": "hold", "B": "open"}),
    ({"hold": ["laptop", "both"]}, {"A": "hold", "B": "hold"}),
    ({"hold": ["backpack", "back"]}, {"A": "open", "B": "open"}),      # a backpack worn on the back takes no hand
    ({"hands": "fist", "hold": ["mug", "A"]}, {"A": "fist", "B": "fist"}),
    ({"hands": "fist", "handB": "point"}, {"A": "fist", "B": "point"}),  # one hand's own key wins
])
def test_a_hand_takes_its_own_shape_else_both_hands_else_what_it_does(pose, expected):
    assert hand_shapes(pose) == expected


def test_a_hand_is_turned_along_its_forearm():
    for fore in (0, 60, 135, -90):
        a, r = math.radians(fore), max(_points(hand("point", (0, 0), fore, 1, "#fff", INK)),
                                       key=lambda q: q[0]*math.sin(math.radians(fore)) + q[1]*math.cos(math.radians(fore)))
        assert r[0]*math.sin(a) + r[1]*math.cos(a) > 15   # the fingertip lies furthest along the forearm


def test_the_thumb_goes_on_the_side_it_is_given():
    # hanging straight down, the thumb's side is to the reader's right for 1 and left for -1
    assert max(x for x, _ in _points(hand("open", (0, 0), 0, 1, "#fff", INK))) > 9
    assert min(x for x, _ in _points(hand("open", (0, 0), 0, -1, "#fff", INK))) < -9


@pytest.mark.parametrize("yaw, shoulder_x, side", [(60, -10, 1), (60, 10, 1), (-60, -10, -1), (-60, 10, -1),
                                                    (0, -21, 1), (0, 21, -1), (180, 21, -1), (180, -21, 1)])
def test_thumbs_point_the_way_the_figure_faces_or_in_towards_the_body(yaw, shoulder_x, side):
    assert thumb_side(math.sin(math.radians(yaw)), shoulder_x) == side


@pytest.mark.parametrize("yaw, shoulder_x, side", [(60, -10, 1), (-60, 10, -1), (0, -21, -1), (0, 21, 1)])
def test_a_thumbs_ups_knuckles_face_forward_or_outward(yaw, shoulder_x, side):
    assert knuckle_side(math.sin(math.radians(yaw)), shoulder_x) == side


def test_two_thumbs_up_facing_the_reader_mirror_each_other():
    svg = figure(hands="thumbs-up", armA=(-30, -120), armB=(30, 120))   # each hand raised on its own side
    a, b = [_points(f'<path d="{p.get("d")}"/>') for p in ET.fromstring(f"<svg>{svg}</svg>").iter("path")
            if p.get("fill") == DEF["skin"] and p.get("stroke-width") == "1.6" and "Q" in p.get("d")]
    assert sorted(x for x, _ in a) == pytest.approx(sorted(-x for x, _ in b), abs=.05)
    for pts in (a, b):   # knuckles outwards: the thumb stands on the side nearer the body
        tip, mean = min(pts, key=lambda q: q[1]), sum(x for x, _ in pts)/len(pts)
        assert abs(tip[0]) < abs(mean)


@pytest.mark.parametrize("fore", [0, 45, 90, 180, -90])
def test_a_thumbs_up_points_up_whatever_the_forearm(fore):
    pts = _points(hand("thumbs-up", (0, 0), fore, 1, "#fff", INK))
    top = min(pts, key=lambda q: q[1])
    assert top[1] < math.cos(math.radians(fore))*2 - 12   # the thumb's tip stands well above the fist


def test_degrade_pulls_a_hand_back_to_the_round_one():
    for shape in HAND_SHAPES[1:]:
        pts = _points(hand(shape, (0, 0), 0, 1, "#fff", INK, dg=1))
        centre = (0, 2) if shape == "thumbs-up" else (0, 0)   # a thumbs-up sits a little beyond the wrist
        assert all(math.hypot(x - centre[0], y - centre[1]) == pytest.approx(R_HAND, abs=.06) for x, y in pts)
        assert hand(shape, (0, 0), 0, 1, "#fff", INK, dg=.5).count("<path") == 1   # the creases go first
    for shape in ("fist", "hold", "point", "thumbs-up", "frame"):
        assert hand(shape, (0, 0), 0, 1, "#fff", INK, dg=.4).count("<path") > 1      # and not before .5


@pytest.mark.parametrize("hands", HAND_SHAPES)
def test_a_hand_shape_moves_no_held_object_and_no_tail(hands):
    pose = dict(yaw=30, armA=(60, 60), hold=[["phone", "A"], ["mug", "B"]], x=310, y=330)
    def not_hands(svg):   # every element but the hands: skin outlined at 1.6 (the neck and near ear too) and creases at 1.2
        return [(e.tag, sorted(e.attrib.items())) for e in ET.fromstring(f"<svg>{svg}</svg>").iter()
                if not (e.get("fill") == DEF["skin"] and e.get("stroke-width") == "1.6")
                and e.get("stroke-width") != "1.2"]
    assert not_hands(figure(**pose, hands=hands)) == not_hands(figure(**pose, hands="round"))
    assert phone_at({**pose, "hands": hands}) == phone_at(pose)
    assert mouth_at({**pose, "hands": hands}) == mouth_at(pose)


@pytest.mark.parametrize("name", ["prompts", "detras"])
def test_the_strips_drawn_with_round_hands_keep_them(name):
    spec = load(Path(__file__).parent.parent / "specs" / f"{name}.yaml")
    rounded = {**spec, "cast": {k: {**v, "hands": "round"} for k, v in spec["cast"].items()}}
    rounded["panels"] = [{**pn, "figures": [{**fg, "hands": "round"} for fg in pn.get("figures", [])]}
                         for pn in spec["panels"]]
    assert to_svg(spec) == to_svg(rounded)


# Named poses: `pose:` sets the arms and hands, picking the near or far arm from yaw

from comicspec.figure import arm_points  # noqa: E402
from comicspec.poses import POSES, pose_keys, with_pose  # noqa: E402

FACING = {-60: (-1, "B", "A"), 0: (1, "B", "A"), 60: (1, "A", "B")}   # yaw: facing, near arm, far arm


def _posed(name, yaw, **kw):
    return with_pose("x", {}, {"pose": name}, {"yaw": yaw, "x": 310, "y": 330, **kw})


def _along(points, n=12):
    """Points every 1/n of the way along a polyline."""
    return [(a[0] + (b[0] - a[0])*i/n, a[1] + (b[1] - a[1])*i/n) for a, b in zip(points, points[1:]) for i in range(n + 1)]


@pytest.mark.parametrize("kw, w", [({"yaw": 30, "armA": (40, 30)}, "A"), ({"yaw": -50, "armB": (-120, 20)}, "B"),
                                   ({"pocket": "A"}, "A"), ({"yaw": 20, "armA": (60, 40), "degrade": .5}, "A"),
                                   ({"yaw": -30, "armB": (-70, -20), "shoulders": 1}, "B")])
def test_arm_points_find_the_elbow_and_hand_the_figure_draws(kw, w):
    _, el, hand = arm_points(kw, w)
    assert f"L{el[0]:.1f} {el[1]:.1f} L{hand[0]:.1f} {hand[1]:.1f}\"" in figure(**kw)


def test_arm_points_follow_the_figure_into_the_scene():
    kw = {"yaw": 30, "armA": (40, 30)}
    local = arm_points(kw, "A")
    a = math.radians(12)
    moved = arm_points({**kw, "x": 200, "y": 300, "s": .8, "lean": 12}, "A")
    for (lx, ly), (x, y) in zip(local, moved):   # turned by lean, scaled by s, then placed at (x, y)
        assert (x, y) == pytest.approx((200 + .8*(lx*math.cos(a) - ly*math.sin(a)),
                                        300 + .8*(lx*math.sin(a) + ly*math.cos(a))))


@pytest.mark.parametrize("yaw", [-60, 0, 60])
def test_point_holds_the_near_arm_out_the_way_the_figure_faces(yaw):
    facing, near, far = FACING[yaw]
    p = _posed("point", yaw)
    sh, _, hand = arm_points(p, near)
    assert (hand[0] - sh[0])*facing > 60 and abs(hand[1] - sh[1]) < 6
    assert p["hand" + near] == "point" and p["arm" + far] == DEF["arm" + far]


@pytest.mark.parametrize("yaw", [-60, 0, 60])
def test_wave_raises_the_far_hand_and_leaves_the_near_arm_down(yaw):
    facing, near, far = FACING[yaw]
    p = _posed("wave", yaw)
    assert arm_points(p, far)[2][1] < arm_points(p, far)[0][1] - 50
    assert arm_points(p, near)[2][1] > arm_points(p, near)[0][1] + 50


@pytest.mark.parametrize("yaw", [-60, 0, 60])
def test_shrug_holds_both_forearms_out_to_the_sides(yaw):
    p = _posed("shrug", yaw)
    (shA, _, hA), (shB, _, hB) = arm_points(p, "A"), arm_points(p, "B")
    assert hA[0] < shA[0] - 20 and hB[0] > shB[0] + 20 and hA[1] > shA[1] and hB[1] > shB[1]
    assert p["handA"] == p["handB"] == "open"


@pytest.mark.parametrize("yaw", [-60, 0, 60])
def test_arms_crossed_bring_each_hand_across_the_body(yaw):
    p = _posed("arms-crossed", yaw)
    (shA, _, hA), (shB, _, hB) = arm_points(p, "A"), arm_points(p, "B")
    middle = (shA[0] + shB[0])/2
    assert hA[0] > middle and hB[0] < middle and p["handA"] == p["handB"] == "fist"


@pytest.mark.parametrize("yaw", [-60, 0, 60, 90, -90])
def test_facepalm_puts_the_near_hand_on_the_face(yaw):
    near = "A" if yaw > 0 else "B"
    p = _posed("facepalm", yaw)
    assert inside(arm_points(p, near)[2], head_outline(p))


@pytest.mark.parametrize("yaw", [-60, 0, 60])
def test_hands_on_hips_puts_both_hands_in_pockets(yaw):
    p = _posed("hands-on-hips", yaw)
    assert p["pocket"] == "both"
    assert all(abs(arm_points(p, w)[2][1] - (330 - 10)) < 1 for w in "AB")


@pytest.mark.parametrize("name", [n for n in POSES if n != "facepalm"])
@pytest.mark.parametrize("yaw", range(-90, 91, 15))
def test_a_pose_keeps_its_hands_and_its_near_arm_off_the_face(name, yaw):
    p = _posed(name, yaw)
    face = head_outline(p)
    near = "A" if yaw > 0 else "B"
    for w in "AB":
        pts = arm_points(p, w)
        checked = _along(pts) if w == near or yaw == 0 else [pts[2]]   # a far arm is drawn behind the head
        assert not any(inside(pt, face) for pt in checked), (name, yaw, w)


def test_keys_beside_a_pose_win_over_it():
    cast = {"lucia": {"armA": (20, 10), "handB": "fist"}}
    assert _pose(cast, {"who": "lucia", "yaw": 60, "pose": "wave"})["armA"] == DEF["armA"]   # the cast entry's lose
    assert _pose(cast, {"who": "lucia", "yaw": 60, "pose": "wave", "armB": (5, 5)})["armB"] == (5, 5)
    posed = {"lucia": {"pose": "wave", "yaw": 60, "armA": (20, 10)}}
    assert _pose(posed, {"who": "lucia"})["armA"] == (20, 10)   # given beside the cast entry's pose
    assert _pose(posed, {"who": "lucia", "armB": (5, 5)})["armB"] == (5, 5)   # the panel's win too
    assert _pose(posed, {"who": "lucia", "pose": "point"})["handA"] == "point"   # the panel's pose replaces it
    assert "pose" not in _pose(posed, {"who": "lucia"})


def test_hands_keeps_its_shape_over_a_pose():
    p = _pose({"lucia": {"hands": "round"}}, {"who": "lucia", "yaw": 60, "pose": "point"})
    assert p.get("handA") is None and p["hands"] == "round" and p["armA"] == (92, 0)


def test_a_pose_draws_the_same_as_its_keys():
    for name in POSES:
        keys = pose_keys(name, {**DEF, "yaw": 40})
        assert figure(**_posed(name, 40)) == figure(**{"yaw": 40, "x": 310, "y": 330, **keys})


def test_an_unknown_pose_is_refused_naming_the_poses():
    with pytest.raises(ValueError, match="lucia: no pose 'dab': use point, wave, shrug, arms-crossed, facepalm, "
                                         "hands-on-hips"):
        _pose({"lucia": {}}, {"who": "lucia", "pose": "dab"})


@pytest.mark.parametrize("kind, says", [("ai", "state"), ("cephalopod", "arms")])
def test_a_pose_is_refused_for_an_ai_or_a_cephalopod(kind, says):
    with pytest.raises(ValueError, match=f"a pose is for a person; a {kind} sets its own {says}"):
        _pose({"x": {"kind": kind}}, {"who": "x", "pose": "wave"})


def test_hands_on_hips_refuses_a_held_object():
    with pytest.raises(ValueError, match="hold: the phone is in hand A, but hand both is in a pocket"):
        figure(**_posed("hands-on-hips", 0, hold=("phone", "A")))


def test_a_page_figure_takes_a_pose():
    from comicspec.scenes import PROPS
    posed = PROPS["page"](figure={"pose": "wave", "yaw": 40})
    assert posed == PROPS["page"](figure={"yaw": 40, **pose_keys("wave", {**DEF, "yaw": 40})})
    assert posed != PROPS["page"](figure={"yaw": 40})


@pytest.mark.parametrize("yaw, near", [(3, "B"), (-3, "A"), (5, "B"), (-5, "A"), (175, "A"), (177, "A"), (180, "A"),
                                       (-177, "B"), (-175, "B")])
def test_facing_the_reader_or_away_point_comes_from_the_shoulder_it_faces(yaw, near):
    """Where `figure` draws both arms alike, the pointing arm is the one whose shoulder is on the facing side, so
    it points outwards rather than across the body."""
    p = _posed("point", yaw)
    facing = 1 if math.sin(math.radians(yaw)) >= 0 else -1
    assert p["hand" + near] == "point"
    sh, _, hand = arm_points(p, near)
    assert (sh[0] - 310)*facing > 0 and (hand[0] - sh[0])*facing > 60


@pytest.mark.parametrize("yaw", [80, 89, 90, -80, -89, -90])
def test_side_on_arms_cross_forward_and_wave_ahead(yaw):
    facing = 1 if yaw > 0 else -1
    p = _posed("arms-crossed", yaw)
    for w in "AB":
        sh, _, hand = arm_points(p, w)
        if abs(yaw) >= 85:   # forearms forward, side on
            assert (hand[0] - sh[0])*facing > 25
    far = "B" if yaw > 0 else "A"
    sh, _, hand = arm_points(_posed("wave", yaw), far)
    assert (hand[0] - sh[0])*facing > 10 and hand[1] < sh[1] - 50


@pytest.mark.parametrize("name", ["point", "wave", "shrug", "facepalm", "hands-on-hips"])
def test_poses_turn_smoothly_through_side_on(name):
    a, b = _posed(name, 89), _posed(name, 90)
    for w in "AB":
        assert math.dist(arm_points(a, w)[2], arm_points(b, w)[2]) < 4


def test_facepalm_follows_the_head_turned_apart_from_the_body():
    ahead, aside = _posed("facepalm", 0, hyaw=60), _posed("facepalm", 0)
    assert arm_points(ahead, "B")[2][0] > arm_points(aside, "B")[2][0] + 8   # the face has turned right
    assert inside(arm_points(ahead, "B")[2], head_outline(ahead))


@pytest.mark.parametrize("yaw", [-60, 0, 60])
def test_facepalm_bows_the_elbow_outwards(yaw):
    near = "A" if yaw > 0 else "B"
    p = _posed("facepalm", yaw)
    sh, el, _ = arm_points(p, near)
    mid = (arm_points(p, "A")[0][0] + arm_points(p, "B")[0][0])/2
    assert (el[0] - sh[0])*(1 if sh[0] > mid else -1) > 0


def test_a_panel_pose_takes_the_hand_out_of_a_cast_pocket():
    assert _pose({"lucia": {"pocket": "A"}}, {"who": "lucia", "pose": "wave", "yaw": 60})["pocket"] is None


@pytest.mark.parametrize("pose, pocket, yaw", [("shrug", "B", 0), ("point", "A", 60), ("facepalm", "B", 0)])
def test_a_pocket_beside_a_pose_wins_and_its_hand_takes_no_shape(pose, pocket, yaw):
    p = with_pose("x", {}, {"pose": pose, "pocket": pocket}, {"yaw": yaw, "pocket": pocket})
    assert p["pocket"] == pocket and p.get("hand" + pocket) is None
    figure(**p)   # draws, the pocketed hand with no shape


@pytest.mark.parametrize("fig, shape", [({"pose": "shrug", "pocket": "A"}, None), ({"pose": "point", "yaw": 40, "hold": ["phone", "A"]}, None),
                                        ({"pose": "point", "yaw": 40, "hands": "fist"}, None)])
def test_a_yielded_hand_shape_clears_the_cast_entrys(fig, shape):
    p = _pose({"x": {"handA": "open"}}, {"who": "x", **fig})
    assert p["handA"] is shape
    figure(**p)   # the pocket, the hold shape or `hands` draws


def test_hands_on_hips_clears_a_cast_entrys_hand_shapes():
    p = _pose({"lucia": {"handA": "fist", "handB": "point"}}, {"who": "lucia", "pose": "hands-on-hips"})
    assert p["pocket"] == "both" and p["handA"] is None and p["handB"] is None
    figure(**p)


@pytest.mark.parametrize("pose, yaw, hold", [("point", 60, ("phone", "A")), ("wave", 60, ("mug", "B")),
                                            ("shrug", 0, ("laptop", "both"))])
def test_a_pose_leaves_a_holding_hand_its_hold_shape(pose, yaw, hold):
    p = _posed(pose, yaw, hold=hold)
    held_by = ("A", "B") if hold[1] == "both" else (hold[1],)
    assert all(p.get("hand" + w) is None for w in held_by)


@pytest.mark.parametrize("cutout, yaw, near", [("back", 30, "B"), ("edge", 30, "A"), ("edge", -30, "B")])
def test_a_cutout_is_posed_at_the_yaw_it_is_drawn_at(cutout, yaw, near):
    p = _posed("point", yaw, cutout=cutout)
    assert p["hand" + near] == "point"


@pytest.mark.parametrize("shoulders", [0, .5, 1])
def test_arms_crossed_cross_whatever_the_shoulders(shoulders):
    p = _posed("arms-crossed", 0, shoulders=shoulders)
    (shA, _, hA), (shB, _, hB) = arm_points(p, "A"), arm_points(p, "B")
    middle = (shA[0] + shB[0])/2
    assert hA[0] - middle == pytest.approx(8, abs=.5) and middle - hB[0] == pytest.approx(8, abs=.5)


# ---------------- insets ----------------
def _inset_spec(inset=None, **panel):
    """A one-panel page 600 x 300 with a market and, if given, an inset holding a watch."""
    ps = {"camera": [310, 230, 1], "background": {"type": "market", "crowd": 0}, **panel}
    if inset is not None:
        ps["inset"] = {"camera": [310, 230, .5], "over": [{"type": "watch"}], **inset}
    return {"page": {"width": 600, "tiers": [{"h": 300, "panels": [{"w": 1}]}]}, "panels": [ps]}


@pytest.mark.parametrize("at, w, h, margin, box", [
    ("top-right", .3, .4, 10, (600 - 10 - 180, 10, 180, 120)), ("top-left", 150, 100, 10, (10, 10, 150, 100)),
    ("bottom-left", .5, .5, 0, (0, 150, 300, 150)), ("bottom-right", 100, 60, 20, (480, 220, 100, 60)),
    ("middle-center", .2, .2, 10, (240, 120, 120, 60)), ("top-left", 1, 1, 0, (0, 0, 600, 300))])
def test_an_inset_sits_in_its_corner_at_its_margin(at, w, h, margin, box):
    from comicspec.layout import inset_panel
    pn = inset_panel({"bbox": (0, 0, 600, 300)}, at, w, h, margin)
    assert pn["bbox"] == pytest.approx(box)
    x, y, iw, ih = box
    assert [v for pt in pn["poly"] for v in pt] == pytest.approx([x, y, x + iw, y, x + iw, y + ih, x, y + ih])
    assert pn["border"] is True


def test_an_inset_is_clipped_to_its_box_drawn_after_its_panel_and_framed_by_its_camera():
    svg = to_svg(_inset_spec({"at": "top-right", "w": .3, "h": .4}))
    clips = re.findall(r'<clipPath id="(cp\d)"><path d="([^"]+)"', svg)
    assert [c for c, _ in clips] == ["cp0", "cp1"] and clips[1][1].startswith("M410")   # 600 - 10 - 180
    art = re.findall(r'<g clip-path="url\(#(cp\d)\)"><g transform="([^"]+)"', svg)
    assert [c for c, _ in art] == ["cp0", "cp1"]
    assert art[1][1] == "translate(345.0 -45.0) scale(0.5)"   # the inset's centre (500, 70) less half its camera's point
    assert svg.index('url(#cp1)') > svg.index('url(#cp0)') and svg.count("Encode Sans Expanded") >= 2


def test_an_inset_takes_its_panels_style_not_the_pages():
    spec = _inset_spec({}, style="grey")
    inset = to_svg(spec)[to_svg(spec).index('url(#cp1)'):]
    assert 'filter="url(#saturate-0)"' in inset


def test_a_page_without_insets_draws_as_before():
    assert "cp1" not in to_svg(_inset_spec())


@pytest.mark.parametrize("inset_style, page_style, grey", [(None, "grey", True), ("colour", "grey", False),
                                                            ("grey", None, True), (None, None, False)])
def test_an_inset_takes_its_panels_style_unless_it_sets_its_own(inset_style, page_style, grey):
    spec = _inset_spec({} if inset_style is None else {"style": inset_style})
    if page_style:
        spec["page"]["style"] = page_style
    svg = to_svg(spec)
    inset = svg[svg.index('url(#cp1)'):]
    assert ('filter="url(#saturate-0)"' in inset) == grey


@pytest.mark.parametrize("inset, msg", [
    ({"balloons": []}, "panel 1 inset takes no balloons"), ({"captions": []}, "panel 1 inset takes no captions"),
    ({"inset": {}}, "panel 1 inset can't hold an inset"), ({"tilt": 3}, "panel 1 inset has no tilt"),
    ({"at": "top"}, "panel 1 inset: at must be a corner"), ({"at": [1, 0]}, "panel 1 inset: at must be a corner"),
    ({"w": 0}, "panel 1 inset: w must be a number above 0"), ({"h": True}, "panel 1 inset: h must be"),
    ({"margin": -1}, "panel 1 inset: margin must be a number from 0"),
    ({"w": 590}, "panel 1 inset: 590 x 90 px with a margin of 10 doesn't fit"),
    ({"camera": [1, 2]}, "panel 1 inset: camera must be"),
    ({"over": [{"type": "turno", "style": "sepia"}]}, "panel 1 inset, turno: no style 'sepia'")])
def test_an_inset_refuses_what_it_cant_draw_naming_its_panel(inset, msg):
    with pytest.raises(ValueError, match=f"^{re.escape(msg)}"):
        to_svg(_inset_spec(inset))


def test_an_inset_must_be_a_mapping():
    spec = _inset_spec()
    spec["panels"][0]["inset"] = "top-right"
    with pytest.raises(ValueError, match="^panel 1: inset must be a mapping"):
        to_svg(spec)


# The collage: a pop-art street collage generated from a seed.

def _marks(svg):
    """Every drawn mark of an SVG fragment as (kind, element)."""
    root = ET.fromstring(f"<svg>{svg}</svg>")
    return [(e.tag, e) for e in root.iter() if e.tag in ("path", "circle", "ellipse", "rect")]


@pytest.mark.parametrize("seed", [1, 2, 9])
@pytest.mark.parametrize("s", [1, .3])
def test_a_collage_keeps_every_mark_inside_its_box(seed, s):
    import random
    from comicspec.collage import _collage, PALETTE
    box = (100, 50, 260, 250)
    for tag, e in _marks(_collage(box, random.Random(seed), PALETTE, "#E9DFC9", True, s)):
        if tag == "circle":
            cx, cy, r = (float(e.get(k)) for k in ("cx", "cy", "r"))
            assert box[0] - .05 <= cx - r and cx + r <= box[2] + .05 and box[1] - .05 <= cy - r and cy + r <= box[3] + .05
        elif tag == "rect":
            assert (float(e.get("x")), float(e.get("y"))) == box[:2]
        else:
            pad = float(e.get("stroke-width", 0))/2 if e.get("stroke") != "none" else 0
            nums = [float(v) for v in re.findall(r'-?[\d.]+', e.get("d"))]
            for x, y in zip(nums[::2], nums[1::2]):
                assert box[0] - .05 <= x - pad and x + pad <= box[2] + .05 and box[1] - .05 <= y - pad and y + pad <= box[3] + .05


def test_a_collage_is_laid_out_by_its_seed_in_its_palette():
    from comicspec.collage import collage
    assert collage(seed=1) == collage(seed=1) != collage(seed=2)
    palette = ["#112233", "#445566"]
    fills = set(re.findall(r'fill="(#[0-9A-Fa-f]{6})"', collage(seed=3, palette=palette, base="#FFFFFF")))
    assert fills == {"#112233", "#445566", "#FFFFFF"}   # the letters are strokes in ink, never a fill
    assert "#1E1A16" in collage(seed=3) and "#1E1A16" not in collage(seed=3, letters=False)


def test_a_collage_is_a_background_a_spec_can_name():
    from comicspec.scenes import BACKGROUNDS
    from comicspec.collage import collage
    assert BACKGROUNDS["collage"] is collage


@pytest.mark.parametrize("key, bad, says", [
    ("seed", float("nan"), "seed must be a whole number"), ("seed", float("inf"), "seed must be a whole number"),
    ("seed", True, "seed must be a whole number"), ("seed", None, "seed must be a whole number"),
    ("seed", "1", "seed must be a whole number"), ("seed", 1.5, "seed must be a whole number"),
    ("palette", [], "palette must be a list of hex colours"), ("palette", "#E24A32", "palette must be a list of hex colours"),
    ("palette", ["red"], "palette must be a list of hex colours"), ("palette", [float("nan")], "palette must be a list of hex colours"),
    ("palette", True, "palette must be a list of hex colours"),
    ("base", None, "base must be a hex colour"), ("base", "beige", "base must be a hex colour"),
    ("base", float("inf"), "base must be a hex colour"), ("base", True, "base must be a hex colour"),
    ("letters", None, "letters must be true or false"), ("letters", 1, "letters must be true or false"),
    ("letters", "yes", "letters must be true or false"), ("letters", float("nan"), "letters must be true or false"),
])
def test_a_collage_refuses_a_value_it_cannot_use(key, bad, says):
    from comicspec.collage import collage
    with pytest.raises(ValueError, match=f"collage: {says}"):
        collage(**{key: bad})


def _mark_points(tag, e):
    """The (x, y) points a mark puts down: an ellipse's extremes, a circle's centre, a rect's corner, a path's
    numbers."""
    if tag == "ellipse":
        cx, cy, rx, ry = (float(e.get(k)) for k in ("cx", "cy", "rx", "ry"))
        return [(cx - rx, cy - ry), (cx + rx, cy + ry)]
    nums = ([float(e.get(k)) for k in ("cx", "cy")] if tag == "circle" else
            [float(e.get(k)) for k in ("x", "y")] if tag == "rect" else [float(v) for v in re.findall(r'-?[\d.]+', e.get("d"))])
    return list(zip(nums[::2], nums[1::2]))


def test_a_framed_print_holds_a_collage_and_a_sitter_inside_its_frame():
    from comicspec.collage import framed, HAIR, RIM, LENS
    from comicspec.scenes import PROPS
    assert PROPS["framed"] is framed
    svg = framed(x=300, y=200, w=150, h=200, seed=4)
    assert all(c in svg for c in (HAIR, RIM, LENS))         # the sitter's hair and gold-rimmed aviators
    assert not any(c in framed(x=300, y=200, w=150, h=200, seed=4, sitter=False) for c in (HAIR, RIM, LENS))
    assert framed(seed=4) != framed(seed=5)
    for tag, e in _marks(svg):                              # nothing hangs outside the frame
        assert not re.search(r"[a-z]", e.get("d") or ""), "relative path commands hold offsets, not points"
        for x, y in _mark_points(tag, e):
            assert 225 - .05 <= x <= 375 + .05 and 100 - .05 <= y <= 300 + .05


def test_a_framed_print_with_dots_prints_the_sitters_skin_in_ben_day_dots():
    from comicspec.collage import BENDAY, SKIN, framed
    assert BENDAY not in framed(seed=4) and SKIN in framed(seed=4)
    dotted = framed(seed=4, dots=True)
    assert dotted.count(BENDAY) == 3                                    # face, chest and the hand on top
    assert BENDAY not in framed(seed=4, dots=True, sitter=False)


def _print_spec(**print_keys):
    return {"page": {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "mobile": {"tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "panels": [{"camera": [310, 200, 1], "under": [{"type": "framed", "x": 310, "y": 200, **print_keys}]}]}


def test_the_ben_day_pattern_is_defined_only_where_a_print_uses_it():
    assert to_svg(_print_spec(dots=True)).count('<pattern id="benday"') == 1
    assert "benday" not in to_svg(_print_spec())
    assert "benday" not in to_svg(_print_spec(dots=None))               # null keeps the default, no dots
    phone = to_svg(_print_spec(dots=True), "mobile")
    assert '<pattern id="m-benday"' in phone and "url(#m-benday)" in phone and "url(#benday)" not in phone


@pytest.mark.parametrize("style", ["manga-bw", "noir"])
def test_a_palette_tones_the_dotted_skin_as_it_tones_the_flat_skin(style):
    dotted, flat = (to_svg({**_print_spec(dots=d), "page": {"width": 400, "style": style,
                                                            "tiers": [{"h": 300, "panels": [{"w": 1}]}]}})
                    for d in (True, False))
    assert "benday" not in dotted and dotted == flat


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), 1, "yes"])
def test_a_framed_print_refuses_dots_that_arent_true_or_false(bad):
    from comicspec.collage import framed
    with pytest.raises(ValueError, match="framed: dots must be true or false"):
        framed(dots=bad)


def test_a_print_takes_every_strip_style_for_its_picture():
    from typing import get_args
    from comicspec.collage import PictureStyle
    from comicspec.spec import STYLES
    assert get_args(PictureStyle) == tuple(STYLES)


def test_a_print_in_manga_bw_keeps_its_frame_and_mount_in_colour():
    from comicspec.collage import framed
    colour, bw = framed(seed=4), framed(seed=4, picture_style="manga-bw")
    assert "#5FA8D8" in colour and "#5FA8D8" not in bw                  # the collage's blue is gone from the picture
    assert "url(#t1)" in bw and "url(#t1)" not in colour                # and toned in screentone
    assert all(c in bw for c in ('fill="#D6B47C"', 'fill="#F7F5F0"'))  # the frame and the mount stay


def test_a_print_in_grey_greys_its_picture_alone():
    from comicspec.collage import framed
    grey = framed(seed=4, picture_style="grey")
    frame_at, filter_at = grey.index('fill="#D6B47C"'), grey.index('filter="url(#saturate-0)"')
    assert frame_at < filter_at and grey.count("saturate-0") == 1         # the frame is drawn before the filter starts
    assert framed(seed=4, picture_style="colour") == framed(seed=4) == framed(seed=4, picture_style=None)


def test_a_prints_picture_style_draws_in_a_spec_and_null_keeps_it_as_the_rest():
    assert "url(#t1)" in to_svg(_print_spec(picture_style="manga-bw"))
    assert to_svg(_print_spec(picture_style=None)) == to_svg(_print_spec())
    assert "url(#t1)" in to_svg(_print_spec(picture_style="manga-bw", style="noir"))   # with the print's own style


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), True, 1, "sepia"])
def test_a_print_refuses_a_picture_style_it_cant_draw(bad):
    from comicspec.collage import framed
    with pytest.raises(ValueError, match="framed: picture_style must be one of colour, grey, manga-bw, noir"):
        framed(picture_style=bad)


def _wave_points(path):
    """The control and end points of a wave's Q commands, in order."""
    nums = [float(v) for v in re.findall(r'-?[\d.]+', path)]
    return list(zip(nums[::2], nums[1::2]))


def test_a_wave_runs_from_a_to_b_in_n_half_waves_that_alternate_sides():
    from comicspec.geometry import wave
    path = wave((0, 0), (0, 100), 4, 5)
    assert path.count("Q") == 4
    pts = _wave_points(path)
    ends, controls = pts[1::2], pts[0::2]
    assert ends == [(0, 25), (0, 50), (0, 75), (0, 100)]          # it ends at b, in even steps
    assert [x for x, _ in controls] == [-10, 10, -10, 10]          # bulging amp (control 2 amp out), side to side
    assert [y for _, y in controls] == [12.5, 37.5, 62.5, 87.5]
    assert [x for x, _ in _wave_points(wave((0, 0), (0, 100), 4, -5))[0::2]] == [10, -10, 10, -10]


def test_a_flat_wave_is_a_straight_line():
    from comicspec.geometry import wave
    pts = _wave_points(wave((10, 20), (110, 70), 3, 0))
    assert all(abs((y - 20) - (x - 10)/2) < .06 for x, y in pts)   # every point on the line from a to b


def test_a_fringe_is_cut_straight_across_with_strands_rising_from_the_cut():
    from comicspec.geometry import fringe
    shape, strands = fringe((0, 30), (50, 0), (100, 30), 4)
    assert shape.startswith("M0.0 30.0") and shape.endswith("100.0 30.0Z")   # closed by the straight cut
    assert "Q0.0 0.0 50.0 0.0" in shape and "Q100.0 0.0" in shape             # the hairline rises to the apex
    lines = re.findall(r"M(-?[\d.]+) (-?[\d.]+) L(-?[\d.]+) (-?[\d.]+)", strands)
    assert [float(x) for x, *_ in lines] == [20, 40, 60, 80]                 # evenly spaced along the cut
    assert all(float(y0) == 30 and float(x1) == float(x0) and float(y1) == 30 - .45*30 for x0, y0, x1, y1 in lines)
    assert fringe((0, 30), (50, 0), (100, 30), 0)[1] == ""


def test_a_framed_sitter_has_wavy_hair_and_a_straight_fringe():
    from comicspec.collage import _sitter, HAIR
    hair = [e.get("d") for tag, e in _marks(_sitter((0, 0, 100, 110))) if e.get("fill") == HAIR]
    assert len(hair) == 4
    assert sum(d.count("Q") >= 7 for d in hair) == 3                       # back and both front locks ripple
    cut = [d for d in hair if d.count("Q") == 2]                            # the fringe: a hairline, then the cut
    assert len(cut) == 1 and re.match(r"M[\d.]+ ([\d.]+) .* [\d.]+ \1Z$", cut[0])   # level across


def test_a_framed_sitter_without_glasses_shows_her_eyes():
    from comicspec.collage import framed, HAIR, LENS, GLINT
    bare = framed(x=300, y=200, w=150, h=200, seed=4, glasses=False)
    assert HAIR in bare and LENS not in bare and GLINT not in bare
    assert bare.count('fill="#6B4A2E"') == 2                # two irises, a cartoon figure's
    assert 'fill="#6B4A2E"' not in framed(x=300, y=200, w=150, h=200, seed=4)
    assert framed(seed=4, glasses=False, iris="#3A2418").count('fill="#3A2418"') == 2
    assert framed(seed=4, glasses=False, sitter=False) == framed(seed=4, sitter=False)


@pytest.mark.parametrize("glasses", [True, False])
def test_the_framed_sitter_stays_inside_the_print(glasses):
    from comicspec.collage import _sitter
    box = (244.5, 134, 354, 250)                            # the print's box in a 150 by 200 frame at (300, 200)
    for tag, e in _marks(_sitter(box, glasses)):
        assert not re.search(r"[a-z]", e.get("d") or "")
        for x, y in _mark_points(tag, e):
            assert box[0] - .05 <= x <= box[2] + .05 and box[1] - .05 <= y <= box[3] + .05, (tag, x, y)


@pytest.mark.parametrize("key, bad, says", [
    ("x", float("nan"), "x must be a number"), ("y", float("inf"), "y must be a number"), ("x", True, "x must be a number"),
    ("y", None, "y must be a number"), ("x", "10", "x must be a number"),
    ("w", 0, "w must be a number from 1 to 10000"), ("h", -5, "h must be a number from 1 to 10000"),
    ("w", float("nan"), "w must be a number from 1 to 10000"), ("w", 1e-200, "w must be a number from 1 to 10000"),
    ("h", 1e300, "h must be a number from 1 to 10000"), ("x", 1e300, "x must be a number from -10000 to 10000"),
    ("y", -1e6, "y must be a number from -10000 to 10000"), ("w", 10**400, "w must be a number from 1 to 10000"),
    ("seed", 1.5, "seed must be a whole number"), ("seed", None, "seed must be a whole number"),
    ("frame", "oak", "frame must be a hex colour"), ("mount", None, "mount must be a hex colour"),
    ("sitter", None, "sitter must be true or false"), ("sitter", "yes", "sitter must be true or false"),
    ("glasses", None, "glasses must be true or false"), ("glasses", "no", "glasses must be true or false"),
    ("glasses", 1, "glasses must be true or false"), ("glasses", float("nan"), "glasses must be true or false"),
    ("glasses", float("inf"), "glasses must be true or false"),
    ("iris", None, "iris must be a hex colour"), ("iris", "brown", "iris must be a hex colour"),
    ("iris", 3, "iris must be a hex colour"), ("iris", True, "iris must be a hex colour"),
    ("iris", float("nan"), "iris must be a hex colour"),
])
def test_a_framed_print_refuses_a_value_it_cannot_use(key, bad, says):
    from comicspec.collage import framed
    with pytest.raises(ValueError, match=f"framed: {says}"):
        framed(**{key: bad})


from comicspec.spec import _figures, _layers  # noqa: E402


def test_a_panel_draws_its_four_layers_in_z_order():
    ps = {"background": {"type": "plain"}, "under": [{"type": "stall"}], "figures": [{"who": "a"}],
          "over": [{"type": "table"}]}
    assert [(name, z) for name, z, _, _ in _layers(ps)] == [("background", 0), ("under", 10), ("figures", 20),
                                                         ("over", 30)]
    assert [items for _, _, items, _ in _layers(ps)] == [[("background", {"type": "plain"})],
                                                      [("prop", {"type": "stall"})], [("figure", {"who": "a"})],
                                                      [("prop", {"type": "table"})]]
    assert _figures(ps) == [{"who": "a"}]


@pytest.mark.parametrize("bg", [None, "", "beach"])
def test_a_layer_with_nothing_in_it_is_empty_and_a_named_background_stays_a_name(bg):
    layers = dict((name, items) for name, _, items, _ in _layers({"background": bg, "under": None}))
    assert layers == {"background": [("background", bg)] if bg else [], "under": [], "figures": [], "over": []}


def _four_layers(bg, under, fig, over):
    return {"page": {"width": 600, "tiers": [{"h": 200, "panels": [{"w": 1}]}]}, "cast": {"a": {}},
            "panels": [{"camera": [310, 230, 1], "background": bg, "under": [under], "figures": [fig],
                        "over": [over]}]}


BAD_STALL, FINE_STALL = {"type": "stall", "saturate": 2}, {"type": "stall"}
BAD_HOLD, FINE_FIGURE = {"who": "a", "hold": [["nope", "A"]]}, {"who": "a"}


@pytest.mark.parametrize("bg, under, fig, says", [
    ({"type": "plain", "saturate": 2}, BAD_STALL, BAD_HOLD, "plain: saturate"),
    ("beach", BAD_STALL, BAD_HOLD, "stall: saturate"),
    ("beach", FINE_STALL, BAD_HOLD, "hold: no object 'nope'"),
    ("beach", FINE_STALL, FINE_FIGURE, "table: saturate"),
])
def test_a_panel_with_several_bad_items_refuses_the_first_it_draws(bg, under, fig, says):
    with pytest.raises(ValueError, match=says):
        to_svg(_four_layers(bg, under, fig, {"type": "table", "saturate": 2}))


# ---------------- page and panel layers ----------------
from comicspec.spec import fonts_css  # noqa: E402
from comicspec.scenes import BACKGROUNDS, PROPS  # noqa: E402

TABLE, STALL = {"type": "table", "x": 310}, {"type": "stall", "x1": 370, "x2": 560, "top": 330}


def _layered(page_layers=None, *panels):
    """A spec of one panel per entry in `panels` (its own keys), with `page_layers` on the page."""
    n = max(len(panels), 1)
    page = {"width": 300 * n, "tiers": [{"h": 200, "panels": [{"w": 1/n}] * n}]}
    if page_layers is not None:
        page["layers"] = page_layers
    return {"page": page, "cast": {"a": {}, "b": {}},
            "panels": [{"camera": [310, 250, 1], "background": "beach", **ps} for ps in panels or [{}]]}


def test_backgrounds_and_props_share_no_name_so_a_layer_can_tell_them_apart():
    assert not set(BACKGROUNDS) & set(PROPS)


def test_a_page_layer_draws_in_every_panel_as_if_each_panel_listed_its_items():
    assert to_svg(_layered({"front": {"z": 25, "items": [TABLE]}}, {}, {})) == \
        to_svg(_layered(None, {"over": [TABLE]}, {"over": [TABLE]}))


def test_layers_draw_in_z_order_and_a_tie_keeps_page_then_panel_order():
    lone = {"type": "table", "x": 200}
    assert to_svg(_layered({"low": {"z": 5, "items": [TABLE]}}, {"under": [STALL]})) == \
        to_svg(_layered(None, {"under": [TABLE, STALL]}))
    assert to_svg(_layered({"p": {"z": 15, "items": [TABLE]}}, {"layers": {"q": {"z": 15, "items": [lone]}}})) == \
        to_svg(_layered(None, {"under": [TABLE, lone]}))
    assert to_svg(_layered({"p": {"z": 20, "items": [{"who": "b", "x": 400}]}}, {"figures": [{"who": "a"}]})) == \
        to_svg(_layered(None, {"figures": [{"who": "a"}, {"who": "b", "x": 400}]}))   # reserved layers first


def test_a_panel_patches_a_page_layers_item_by_id_one_level_deep():
    page = {"cast": {"z": 20, "items": [{"who": "a", "x": 200, "eyes": "open"}]},
            "set": {"z": 5, "items": [{**TABLE, "id": "t"}]}}
    patched = _layered(page, {}, {"layers": {"cast": {"items": {"a": {"eyes": "closed"}}},
                                            "set": {"items": {"t": {"x": 250}}}}})
    plain = _layered(None, {"under": [TABLE], "figures": [{"who": "a", "x": 200, "eyes": "open"}]},
                     {"under": [{**TABLE, "x": 250}], "figures": [{"who": "a", "x": 200, "eyes": "closed"}]})
    assert to_svg(patched) == to_svg(plain)


def test_a_list_replaces_a_page_layers_items_and_null_removes_one():
    page = {"set": {"z": 5, "items": [{**TABLE, "id": "t"}, {**STALL, "id": "s"}]}}
    assert to_svg(_layered(page, {"layers": {"set": {"items": [STALL]}}})) == \
        to_svg(_layered(None, {"under": [STALL]}))
    assert to_svg(_layered(page, {"layers": {"set": {"items": {"t": None}}}})) == \
        to_svg(_layered(None, {"under": [STALL]}))
    assert to_svg(_layered(page, {"layers": {"set": {"items": []}}})) == to_svg(_layered(None, {}))


def test_a_panel_can_move_a_page_layer_or_add_a_layer_of_its_own():
    page = {"set": {"z": 5, "items": [TABLE]}}
    assert to_svg(_layered(page, {"under": [STALL], "layers": {"set": {"z": 15}}})) == \
        to_svg(_layered(None, {"under": [STALL, TABLE]}))
    assert to_svg(_layered(None, {"layers": {"mine": {"z": 5, "items": [TABLE]}}}, {})) == \
        to_svg(_layered(None, {"under": [TABLE]}, {}))


def test_a_page_layers_figure_speaks_and_is_linted_as_a_panels_figure_is():
    in_layer = _lint_spec([{"text": "Hola.", "at": [.5, .45], "width": 100, "speaker": "ana"}], figures=())
    in_layer["page"]["layers"] = {"cast": {"z": 20, "items": [{"who": "ana"}]}}
    assert lint(in_layer) == ['panel 1, "Hola.": tail ends on ana\'s head']
    plain = _lint_spec([{"text": "Hola.", "at": [.5, .45], "width": 100, "speaker": "ana"}])
    assert to_svg(in_layer) == to_svg(plain)


def test_a_page_layers_watch_loads_the_watch_lettering():
    assert "Encode+Sans+Expanded" in fonts_css(_layered({"w": {"z": 30, "items": [{"type": "watch"}]}}, {}))


def test_page_layers_stay_out_of_insets_and_screen_close_ups():
    sign = {"type": "sign", "lines": ["ONLY-ONCE"]}
    spec = _layered({"s": {"z": 30, "items": [sign]}},
                    {"inset": {"at": "top-right", "w": .4, "h": .4, "camera": [310, 250, .5]}})
    assert to_svg(spec).count("ONLY-ONCE") == 1
    screen = yaml.safe_load(SCREEN_SPEC % ("{device: phone, who: claudia}", ROWS))
    screen["page"]["layers"] = {"s": {"z": 30, "items": [sign]}}
    assert "ONLY-ONCE" not in to_svg(screen)


@pytest.mark.parametrize("page, panel, says", [
    ({"set": {"z": 5, "items": [{**TABLE, "id": "t"}]}}, {"set": {"items": {"u": {"x": 1}}}},
     "panel 1, layer set: no item has id 'u'; use one of t"),
    ({"set": {"z": 5, "items": [{**TABLE, "id": "t"}]}}, {"set": {"items": {"t": {"type": "stall"}}}},
     "panel 1, layer set, t: a patch can't change type"),
    ({"cast": {"z": 20, "items": [{"who": "a"}]}}, {"cast": {"items": {"a": {"who": "b"}}}},
     "panel 1, layer cast, a: a patch can't change who"),
    ({"set": {"z": 5, "items": [{**TABLE, "id": "t"}]}}, {"set": {"items": {"t": 3}}},
     "panel 1, layer set, t: a patch is a mapping"),
    ({"set": {"z": 5, "items": [TABLE]}}, {"set": None}, "panel 1, layer set: a layer is a mapping"),
    ({"set": {"z": 5, "items": [TABLE]}}, {"set": {"items": "table"}}, "panel 1, layer set: items must be a list"),
    ({"set": {"z": 5, "items": [TABLE]}}, {"set": {"colour": "red"}}, "panel 1, layer set: a layer has no colour"),
    (None, {"mine": {"items": [TABLE]}}, "panel 1, layer mine: a layer needs a z"),
    (None, {"mine": {"z": 5, "items": {"t": {}}}}, "panel 1, layer mine: items must be a list"),
    (None, {"under": {"z": 5, "items": []}}, "panel 1, layers: under is a panel's own layer"),
    (None, {"a b": {"z": 5, "items": []}}, "panel 1, layers: a layer's name is letters, digits, _ and -"),
    (None, {3: {"z": 5, "items": []}}, "panel 1, layers: a layer's name"),
    (None, [{"z": 5}], "panel 1, layers: layers must be a mapping"),
    ({"figures": {"z": 5, "items": []}}, {}, "panel 1, page layers: figures is a panel's own layer"),
    ({"set": {"items": [TABLE]}}, {}, "panel 1, page layer set: a layer needs a z"),
    ({"set": {"z": 5, "items": [{"type": "nope"}]}}, {}, "panel 1, page layer set: an item is a figure"),
    ({"set": {"z": 5, "items": ["beach"]}}, {}, "panel 1, page layer set: an item is a figure"),
    ({"set": {"z": 5, "items": [None]}}, {}, "panel 1, page layer set: an item is a figure"),
    ({"set": {"z": 5, "items": [{**TABLE, "id": 3}]}}, {}, "panel 1, page layer set: id must be a name"),
    ({"set": {"z": 5, "items": [{**TABLE, "id": None}]}}, {}, "panel 1, page layer set: id must be a name"),
    (None, {"mine": {"z": 5, "items": [{"type": "nope"}]}}, "panel 1, layer mine: an item is a figure"),
    ({"set": {"z": 5, "items": [TABLE]}}, {"set": {"items": [{"type": "nope"}]}},
     "panel 1, layer set: an item is a figure"),
    ({"cast": {"z": 25, "items": [{"who": "a"}, {**TABLE, "id": "a"}]}}, {}, "panel 1: two items in layer cast share id 'a'"),
])
def test_layers_refuse_what_they_cannot_use_and_name_the_panel_and_layer(page, panel, says):
    with pytest.raises(ValueError, match=re.escape(says)):
        to_svg(_layered(page, {"layers": panel} if isinstance(panel, (dict, list)) and panel else {}))


@pytest.mark.parametrize("z", [float("nan"), float("inf"), True, None, "5", 10**400])
@pytest.mark.parametrize("where", ["page", "patch", "panel"])
def test_a_layers_z_is_a_finite_number(z, where):
    page = {"set": {"z": z if where == "page" else 5, "items": [TABLE]}}
    panel = {"layers": {"set": {"z": z}}} if where == "patch" else \
        {"layers": {"mine": {"z": z, "items": []}}} if where == "panel" else {}
    with pytest.raises(ValueError, match=r"layer (set|mine): z must be a number"):
        to_svg(_layered(page, panel))


def test_an_id_is_used_once_across_a_panels_own_figures_and_its_layers():
    with pytest.raises(ValueError, match="panel 1: id 'a' is in layer figures and layer cast; give one of them"):
        to_svg(_layered({"cast": {"z": 25, "items": [{"who": "a"}]}}, {"figures": [{"who": "a"}]}))


def test_a_panels_own_figures_may_still_share_a_who_when_the_page_has_layers():
    twins = {"figures": [{"who": "a", "x": 200}, {"who": "a", "x": 400}]}
    assert to_svg(_layered({"set": {"z": 5, "items": [TABLE]}}, twins)) == \
        to_svg(_layered(None, {"under": [TABLE], **twins}))


def test_a_bad_page_layer_names_its_panel_whichever_check_finds_it_first():
    spec = _layered({"s": {"z": "x", "items": []}}, {}, {"balloons": [{"text": "Hola.", "speaker": "a"}]})
    with pytest.raises(ValueError, match=r"^panel 2, page layer s: z must be a number"):   # found by panel 2's speaker
        to_svg(spec)
    from comicspec.spec import resolve_voices
    with pytest.raises(ValueError, match=r"^panel 2, layer s: z must be a number"):   # panel 2's own patch
        resolve_voices({**spec, "page": {**spec["page"], "layers": {"s": {"z": 5, "items": []}}},
                        "panels": [spec["panels"][0], {**spec["panels"][1], "layers": {"s": {"z": "x"}}}]})
    with pytest.raises(ValueError, match=r"^panel 1, page layer s"):
        fonts_css(_layered({"s": {"z": "x", "items": []}}, {}))


def test_only_a_named_layers_items_drop_their_id_before_drawing():
    assert to_svg(_layered({"set": {"z": 5, "items": [{**TABLE, "id": "t"}]}}, {})) == \
        to_svg(_layered(None, {"under": [TABLE]}))
    with pytest.raises(ValueError, match="^panel 1, table has no id"):   # a panel's own prop takes no id
        to_svg(_layered(None, {"under": [{**TABLE, "id": "t"}]}))


def test_a_screen_close_up_takes_no_layers():
    spec = yaml.safe_load(SCREEN_SPEC % ("{device: phone, who: claudia}", ROWS))
    spec["panels"][0]["layers"] = {"mine": {"z": 5, "items": [TABLE]}}
    with pytest.raises(ValueError, match="takes no layers"):
        to_svg(spec)


# ---------------- layers: range and treatment ----------------
TWO = [{"who": "a", "x": 280}, {"who": "b", "x": 330}]   # two figures that overlap


def test_visible_false_in_a_panels_patch_hides_a_page_layer_there_only():
    page = {"set": {"z": 5, "items": [TABLE]}}
    assert to_svg(_layered(page, {}, {"layers": {"set": {"visible": False}}})) == \
        to_svg(_layered(None, {"under": [TABLE]}, {}))


def test_a_page_layer_hidden_by_default_shows_where_a_panel_says_visible():
    page = {"set": {"z": 5, "visible": False, "items": [TABLE]}}
    assert to_svg(_layered(page, {}, {"layers": {"set": {"visible": True}}})) == \
        to_svg(_layered(None, {}, {"under": [TABLE]}))


def test_a_hidden_layers_figure_neither_speaks_nor_is_linted():
    spec = _layered({"cast": {"z": 20, "items": [{"who": "a", "id": "ana"}], "panels": [2]}},
                    {"balloons": [{"text": "Hola.", "at": [.5, .2], "speaker": "ana"}]}, {})
    with pytest.raises(ValueError, match="'ana' is not in this panel"):
        to_svg(spec)


def test_panels_limits_a_page_layer_to_the_panels_it_names_counted_from_1():
    page = {"set": {"z": 5, "panels": [1, 3], "items": [TABLE]}}
    assert to_svg(_layered(page, {}, {}, {})) == to_svg(_layered(None, {"under": [TABLE]}, {}, {"under": [TABLE]}))


@pytest.mark.parametrize("panels, says", [
    ([1, 4], "panels: the page has panels 1 to 3, not 4"),
    ([0], "panels: the page has panels 1 to 3, not 0"),
    ([], "panels must be a list of panel numbers"),
    (2, "panels must be a list of panel numbers"),
    ([True], "panels must be a list of panel numbers"),
    ([1.0], "panels must be a list of panel numbers"),
    ([float("nan")], "panels must be a list of panel numbers"),
    (["2"], "panels must be a list of panel numbers"),
    (None, "panels must be a list of panel numbers"),
])
def test_panels_is_a_list_of_the_pages_panel_numbers(panels, says):
    with pytest.raises(ValueError, match=r"^panel 1, page layer set: " + re.escape(says)):
        to_svg(_layered({"set": {"z": 5, "panels": panels, "items": [TABLE]}}, {}, {}, {}))


@pytest.mark.parametrize("layers", [{"set": {"panels": [1]}}, {"mine": {"z": 5, "panels": [1], "items": []}}])
def test_panels_is_set_on_a_page_layer_only(layers):
    with pytest.raises(ValueError, match="panel 1, layer (set|mine): panels is only taken on a page layer"):
        to_svg(_layered({"set": {"z": 5, "items": [TABLE]}}, {"layers": layers}))


def test_a_layers_style_is_its_items_default_and_their_own_style_wins():
    grey = {"style": "grey"}
    assert to_svg(_layered({"set": {"z": 15, "style": "grey", "items": [TABLE, {"who": "a"}]}}, {})) == \
        to_svg(_layered(None, {"under": [{**TABLE, **grey}], "figures": [{"who": "a", **grey}]}))
    assert to_svg(_layered({"set": {"z": 15, "style": "grey", "items": [{**TABLE, "style": "colour"}]}}, {})) == \
        to_svg(_layered(None, {"under": [TABLE]}))
    assert to_svg(_layered({"set": {"z": 15, "items": [TABLE]}}, {"layers": {"set": {"style": "grey"}}})) == \
        to_svg(_layered(None, {"under": [{**TABLE, **grey}]}))   # a patch can set it


def _unwrapped(svg, opening):
    """`svg` without the group that `opening` starts (its contents kept) and without filter definitions."""
    i, depth = svg.index(opening), 0
    for m in re.finditer(r"<g\b|</g>", svg[i:]):
        depth += 1 if m.group() == "<g" else -1
        if depth == 0:
            end = i + m.start()
            svg = svg[:i] + svg[i + len(opening):end] + svg[end + len("</g>"):]
            return re.sub(r'<filter id="(saturate|degrade)-.*?</filter>', "", svg)
    raise AssertionError("unclosed group")


@pytest.mark.parametrize("key, value, opening", [
    ("opacity", .4, '<g opacity="0.4">'),
    ("saturate", .3, '<g filter="url(#saturate-300)">'),
    ("degrade", .5, '<g filter="url(#degrade-bg-500)">'),
])
def test_a_layers_treatment_wraps_all_its_items_in_one_group(key, value, opening):
    svg = to_svg(_layered({"ghost": {"z": 25, key: value, "items": TWO}}, {}))
    assert svg.count(opening) == 1
    untreated = to_svg(_layered({"ghost": {"z": 25, "items": TWO}}, {}))
    assert _unwrapped(svg, opening) == re.sub(r'<filter id="(saturate|degrade)-.*?</filter>', "", untreated)


def test_a_layers_filters_are_defined_once_and_opacity_wraps_them():
    svg = to_svg(_layered({"ghost": {"z": 25, "opacity": .4, "saturate": .3, "degrade": .5, "items": TWO}}, {}, {}))
    assert svg.count('id="saturate-300"') == 1 and svg.count('id="degrade-bg-500"') == 1
    assert svg.count('<g opacity="0.4"><g filter="url(#saturate-300)"><g filter="url(#degrade-bg-500)">') == 2


def test_an_untreated_layer_or_a_full_one_draws_as_the_panels_own_keys():
    plain = to_svg(_layered(None, {"over": [TABLE]}))
    assert to_svg(_layered({"s": {"z": 30, "items": [TABLE]}}, {})) == plain
    assert to_svg(_layered({"s": {"z": 30, "opacity": 1, "saturate": 1, "degrade": 0, "items": [TABLE]}}, {})) == plain


@pytest.mark.parametrize("key", ["saturate", "degrade", "opacity"])
@pytest.mark.parametrize("v", [float("nan"), float("inf"), True, None, ".5", 10**400, -.1, 1.5])
@pytest.mark.parametrize("where", ["page", "patch"])
def test_a_layers_treatment_is_a_number_from_0_to_1(key, v, where):
    page = {"set": {"z": 5, "items": [TABLE], **({key: v} if where == "page" else {})}}
    with pytest.raises(ValueError, match=rf"layer set: {key} must be a number from 0 to 1"):
        to_svg(_layered(page, {"layers": {"set": {key: v}}} if where == "patch" else {}))


@pytest.mark.parametrize("v", ["false", 0, None, float("nan")])
def test_visible_is_true_or_false(v):
    with pytest.raises(ValueError, match="panel 1, layer set: visible must be true or false"):
        to_svg(_layered({"set": {"z": 5, "items": [TABLE]}}, {"layers": {"set": {"visible": v}}}))


@pytest.mark.parametrize("v", ["sepia", True, None, float("nan"), 1])
def test_a_layers_style_is_a_strip_style(v):
    with pytest.raises(ValueError, match="page layer set: no style"):
        to_svg(_layered({"set": {"z": 5, "style": v, "items": [TABLE]}}, {}))


def test_a_patch_adds_to_a_page_layers_treatment_and_keeps_the_rest():
    page = {"ghost": {"z": 25, "opacity": .4, "visible": False, "items": TWO}}
    both = {"ghost": {"z": 25, "opacity": .4, "saturate": .3, "items": TWO}}
    assert to_svg(_layered(page, {"layers": {"ghost": {"saturate": .3, "visible": True}}})) == \
        to_svg(_layered(both, {}))
    assert to_svg(_layered(page, {"layers": {"ghost": {"saturate": .3}}})) == to_svg(_layered(None, {}))


@pytest.mark.parametrize("layer", [{"z": 5, "panels": [9], "items": []}, {"z": 5, "saturate": 2, "items": []},
                                   {"z": "5", "items": []}, {"z": 5, "items": [{"type": "nope"}]}])
def test_a_page_of_screen_close_ups_still_refuses_a_bad_page_layer(layer):
    spec = yaml.safe_load(SCREEN_SPEC % ("{device: phone, who: claudia}", ROWS))
    spec["page"]["layers"] = {"set": layer}
    with pytest.raises(ValueError, match="^panel 1, page layer set: "):
        to_svg(spec)


@pytest.mark.parametrize("item, says", [({"type": "nope"}, "an item is a figure"), ({**TABLE, "id": ""}, "id")])
def test_a_page_layers_bad_item_is_named_as_the_pages(item, says):
    with pytest.raises(ValueError, match=rf"^panel 1, page layer set: .*{says}"):
        to_svg(_layered({"set": {"z": 5, "items": [item]}}, {}))


def test_a_treatment_that_changes_nothing_or_has_nothing_to_change_draws_no_group():
    plain = to_svg(_layered(None, {"under": [STALL], "over": [TABLE]}))
    for key, v in (("saturate", 1), ("degrade", 0), ("opacity", 1)):   # between the background and `under`, as one
        assert to_svg(_layered({"s": {"z": 5, key: v, "items": [TABLE]}}, {"under": [STALL]})) == \
            to_svg(_layered(None, {"under": [TABLE, STALL]}))
    assert to_svg(_layered({"s": {"z": 25, "opacity": .4, "saturate": .3, "items": []}},
                           {"under": [STALL], "over": [TABLE]})) == plain


# ---------------- layers: clip ----------------
WINDOW = [250, 200, 120, 90]


def test_a_layer_clips_to_a_rectangle_in_scene_coordinates():
    svg = to_svg(_layered({"view": {"z": 5, "clip": WINDOW, "items": [TABLE]}}, {}))
    assert '<clipPath id="cp0-view"><path d="M250.0 200.0 L370.0 200.0 L370.0 290.0 L250.0 290.0Z"></path></clipPath>' in svg
    assert svg.count('<g clip-path="url(#cp0-view)">') == 1
    inner = to_svg(_layered({"view": {"z": 5, "items": [TABLE]}}, {}))
    assert _unwrapped(svg, '<g clip-path="url(#cp0-view)">').replace(
        '<clipPath id="cp0-view"><path d="M250.0 200.0 L370.0 200.0 L370.0 290.0 L250.0 290.0Z"></path></clipPath>', "") == inner


def test_a_rectangle_clips_as_the_polygon_of_its_corners():
    rect = to_svg(_layered({"view": {"z": 5, "clip": WINDOW, "items": [TABLE]}}, {}))
    corners = [[250, 200], [370, 200], [370, 290], [250, 290]]
    assert to_svg(_layered({"view": {"z": 5, "clip": corners, "items": [TABLE]}}, {})) == rect


def test_two_panels_clipping_a_layer_of_the_same_name_get_ids_of_their_own():
    svg = to_svg(_layered({"view": {"z": 5, "clip": WINDOW, "items": [TABLE]}}, {}, {"layers": {"view": {
        "clip": [[250, 200], [370, 200], [310, 290]]}}}))
    assert '<clipPath id="cp0-view"><path d="M250.0 200.0 L370.0 200.0 L370.0 290.0 L250.0 290.0Z">' in svg
    assert '<clipPath id="cp1-view"><path d="M250.0 200.0 L370.0 200.0 L310.0 290.0Z">' in svg
    assert svg.count('clip-path="url(#cp0-view)"') == svg.count('clip-path="url(#cp1-view)"') == 1


def test_a_panels_inset_counts_as_a_shot_so_the_next_panels_clip_ids_move_on():
    inset = {"inset": {"camera": [310, 250, 1], "background": "beach"}}
    svg = to_svg(_layered({"view": {"z": 5, "clip": WINDOW, "items": [TABLE]}}, inset, {}))
    assert 'id="cp0-view"' in svg and 'id="cp2-view"' in svg and 'id="cp1-view"' not in svg   # cp1 is the inset


def test_a_clip_wraps_the_layers_other_treatment_and_null_in_a_patch_lifts_it():
    page = {"view": {"z": 5, "clip": WINDOW, "opacity": .5, "items": [TABLE]}}
    assert '<g clip-path="url(#cp0-view)"><g opacity="0.5">' in to_svg(_layered(page, {}))
    assert to_svg(_layered(page, {"layers": {"view": {"clip": None}}})) == \
        to_svg(_layered({"view": {"z": 5, "opacity": .5, "items": [TABLE]}}, {}))


def test_a_clipped_layer_with_nothing_in_it_writes_no_clip_path():
    assert to_svg(_layered({"view": {"z": 5, "clip": WINDOW, "items": []}}, {})) == to_svg(_layered(None, {}))


BIG = 10**400


@pytest.mark.parametrize("clip", [
    [250, 200, 0, 90], [250, 200, 120, 0], [250, 200, 120, -1], [250, 200, 120], [250, 200, 120, 90, 5], [float("nan"), 200, 120, 90],
    [250, float("inf"), 120, 90], [True, 200, 120, 90], [BIG, 200, 120, 90], ["250", 200, 120, 90],
    [[0, 0], [10, 0]], [[0, 0], [10, 0], [5]], [[0, 0], [10, 0], [5, float("nan")]], [[0, 0], [10, 0], [5, True]],
    [[0, 0], [10, 0], [5, BIG]], [[0, 0], [10, 0], "5,5"], [[0, 0], [10, 0], [5, None]],
    "250 200 120 90", 5, True, float("nan"), {"x": 250},
])
@pytest.mark.parametrize("where", ["page", "patch", "panel"])
def test_a_clip_is_a_rectangle_or_a_polygon_of_finite_points(clip, where):
    page = {"view": {"z": 5, "items": [TABLE], **({"clip": clip} if where == "page" else {})}}
    panel = {"layers": {"view": {"clip": clip}}} if where == "patch" else \
        {"layers": {"mine": {"z": 5, "clip": clip, "items": [TABLE]}}} if where == "panel" else {}
    with pytest.raises(ValueError, match=r"^panel 1, (page )?layer (view|mine): clip must be a rectangle"):
        to_svg(_layered(page, panel))


@pytest.mark.parametrize("layer", [{"z": 5, "clip": [0, 0, 0, 0], "items": []},
                                   {"z": 5, "clip": [0, 0, 0, 0], "panels": [2], "items": [TABLE]}])
def test_a_bad_clip_is_refused_even_where_nothing_is_drawn_through_it(layer):
    with pytest.raises(ValueError, match="^panel 1, page layer view: clip must be"):
        to_svg(_layered({"view": layer}, {}, {}))


# ---------------- layers: blend and parallax ----------------
from comicspec.spec import BLENDS, _anchors  # noqa: E402


@pytest.mark.parametrize("mode", ["multiply", "screen", "overlay", "darken", "lighten"])
def test_a_blended_layer_is_one_group_in_its_mode_and_isolates_its_panel(mode):
    svg = to_svg(_layered({"tint": {"z": 35, "blend": mode, "items": [TABLE]}}, {}, {"layers": {"tint": {
        "visible": False}}}))
    assert svg.count(f'<g style="mix-blend-mode:{mode}">') == 1
    assert svg.count('style="isolation:isolate"') == 1 and '<g clip-path="url(#cp0)" style="isolation:isolate">' in svg
    plain = to_svg(_layered({"tint": {"z": 35, "items": [TABLE]}}, {}, {"layers": {"tint": {"visible": False}}}))
    assert _unwrapped(svg, f'<g style="mix-blend-mode:{mode}">').replace(' style="isolation:isolate"', "") == plain


def test_blend_modes_are_the_five_both_renderers_draw_alike():
    assert BLENDS == ("multiply", "screen", "overlay", "darken", "lighten")


def test_null_lifts_a_blend_and_an_empty_blended_layer_isolates_nothing():
    page = {"tint": {"z": 35, "blend": "multiply", "items": [TABLE]}}
    assert to_svg(_layered(page, {"layers": {"tint": {"blend": None}}})) == \
        to_svg(_layered({"tint": {"z": 35, "items": [TABLE]}}, {}))
    assert to_svg(_layered({"tint": {"z": 35, "blend": "multiply", "items": []}}, {})) == to_svg(_layered(None, {}))


def _panning(layer, *xs):
    """Panels with cameras centred at each x (y 250), and a page layer `back`."""
    n = len(xs)
    return {"page": {"width": 300 * n, "tiers": [{"h": 200, "panels": [{"w": 1/n}] * n}], "layers": {"back": layer}},
            "cast": {"a": {}}, "panels": [{"camera": [x, 250, 1], "background": "beach"} for x in xs]}


def _shifts(svg):
    return re.findall(r'<g transform="translate\(([-\d.]+) ([-\d.]+)\)">', svg)


def test_parallax_moves_a_layer_by_one_minus_parallax_times_the_pan_from_its_anchor():
    svg = to_svg(_panning({"z": 5, "parallax": .5, "items": [TABLE]}, 200, 300, 400))
    assert _shifts(svg) == [("50.0", "0.0"), ("100.0", "0.0")]   # anchored on panel 1's camera, which moves nothing
    fixed = to_svg(_panning({"z": 5, "parallax": 0, "items": [TABLE]}, 200, 300, 400))
    assert _shifts(fixed) == [("100.0", "0.0"), ("200.0", "0.0")]   # 0: fixed to the panel
    assert to_svg(_panning({"z": 5, "parallax": 1, "items": [TABLE]}, 200, 300, 400)) == \
        to_svg(_panning({"z": 5, "items": [TABLE]}, 200, 300, 400))


def test_an_anchor_given_or_taken_from_the_first_panel_that_draws_the_layer():
    given = to_svg(_panning({"z": 5, "parallax": .5, "anchor": [100, 250], "items": [TABLE]}, 200, 300))
    assert _shifts(given) == [("50.0", "0.0"), ("100.0", "0.0")]
    later = to_svg(_panning({"z": 5, "parallax": .5, "panels": [2, 3], "items": [TABLE]}, 200, 300, 500))
    assert _shifts(later) == [("100.0", "0.0")]   # anchored on panel 2
    spec = _panning({"z": 5, "items": [TABLE]}, 200, 300)
    spec["panels"][1]["layers"] = {"back": {"parallax": 0}}
    assert _shifts(to_svg(spec)) == [("100.0", "0.0")]   # a patch's parallax still anchors on panel 1
    assert _anchors(_panning({"z": 5, "items": [TABLE]}, 200, 300)) == {}   # no parallax: no camera read early


def test_a_panels_own_parallax_layer_anchors_on_its_own_camera_and_does_not_move():
    spec = _panning({"z": 5, "items": []}, 200, 300)
    spec["panels"][1]["layers"] = {"mine": {"z": 6, "parallax": .5, "items": [TABLE]}}
    assert _shifts(to_svg(spec)) == []


def test_a_clip_stays_with_the_panel_while_its_parallax_layer_moves_inside_it():
    svg = to_svg(_panning({"z": 5, "parallax": .5, "clip": [200, 150, 100, 100], "items": [TABLE]}, 200, 300))
    assert '<g clip-path="url(#cp1-back)"><g transform="translate(50.0 0.0)">' in svg


def test_the_lint_and_tails_find_a_head_in_a_parallax_layer_where_it_is_drawn():
    line = {"text": "Hola.", "at": [.5, .45], "width": 100, "speaker": "ana"}
    spec = {"page": {"width": 828, "tiers": [{"h": 300, "panels": [{"w": .5}, {"w": .5}]}],
                     "layers": {"cast": {"z": 20, "parallax": 0, "items": [{"who": "ana"}]}}},
            "cast": {"ana": {"x": 310, "y": 330}},
            "panels": [{"camera": [310, 200, 1], "balloons": [line]}, {"camera": [410, 200, 1], "balloons": [line]}]}
    assert lint(spec) == ['panel 1, "Hola.": tail ends on ana\'s head', 'panel 2, "Hola.": tail ends on ana\'s head']


@pytest.mark.parametrize("key, v", [
    *[("blend", v) for v in ["add", "Multiply", True, 5, float("nan"), [], {}]],
    *[("parallax", v) for v in [float("nan"), float("inf"), True, None, "1", 10**400, -.5]],
    *[("anchor", v) for v in [[float("nan"), 0], [0], [0, 0, 0], "0,0", [True, 0], [10**400, 0], [0, None], 5]],
])
@pytest.mark.parametrize("where", ["page", "patch"])
def test_blend_parallax_and_anchor_refuse_what_they_cannot_use(key, v, where):
    page = {"back": {"z": 5, "items": [TABLE], **({key: v} if where == "page" else {})}}
    with pytest.raises(ValueError, match=rf"^panel 1, (page )?layer back: {key} must be"):
        to_svg(_layered(page, {"layers": {"back": {key: v}}} if where == "patch" else {}))


def test_a_tail_aims_at_a_speaker_where_its_parallax_layer_draws_it():
    line = {"text": "Hola.", "at": [.5, .15], "width": 100, "speaker": "ana"}
    page = {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]}
    moved = {"page": {**page, "layers": {"cast": {"z": 20, "parallax": 0, "anchor": [310, 150],
                                                  "items": [{"who": "ana"}]}}},
             "cast": {"ana": {"x": 310, "y": 330}}, "panels": [{"camera": [410, 200, 1], "balloons": [line]}]}
    placed = {"page": page, "cast": {"ana": {"x": 410, "y": 380}},   # where the shift (100, 50) draws her
              "panels": [{"camera": [410, 200, 1], "figures": [{"who": "ana"}], "balloons": [line]}]}
    lettering = lambda svg: svg.rsplit('stroke-linecap="round"></path>', 1)[1]   # after the panel's border
    assert '<g transform="translate(100.0 50.0)">' in to_svg(moved)
    assert lettering(to_svg(moved)) == lettering(to_svg(placed))


def test_anchor_null_means_the_default_anchor_on_a_page_layer_and_in_a_patch():
    base = to_svg(_panning({"z": 5, "parallax": .5, "items": [TABLE]}, 200, 300))
    assert to_svg(_panning({"z": 5, "parallax": .5, "anchor": None, "items": [TABLE]}, 200, 300)) == base
    spec = _panning({"z": 5, "parallax": .5, "anchor": [100, 250], "items": [TABLE]}, 200, 300)
    spec["panels"][1]["layers"] = {"back": {"anchor": None}}
    assert _shifts(to_svg(spec)) == [("50.0", "0.0"), ("50.0", "0.0")]   # panel 2 back on panel 1's camera


def test_a_parallax_shift_too_big_to_write_is_refused_naming_the_layer():
    spec = _panning({"z": 5, "parallax": 1e299, "anchor": [-1e299, 250], "items": [TABLE]}, 200, 300)
    with pytest.raises(ValueError, match="^panel 1, layer back: parallax .* further than a number can say"):
        to_svg(spec)
    spec["page"]["layers"]["back"]["items"] = [{"who": "a"}]   # the lint moves figures only
    with pytest.raises(ValueError, match="^panel 1, layer back: parallax"):
        lint(spec)


# --- legs posed in the body (hip rotation) ---
from comicspec.figure import LEG_SEG, grounded, limb, posed_leg, rested  # noqa: E402
from comicspec.geometry import cs, sn, f  # noqa: E402

SIT = {"forward": 90, "knee": 90}


@pytest.mark.parametrize("yaw, side, tuple_leg", [(90, -1, (90, -90)), (-90, 1, (-90, 90)), (90, 1, (90, -90))])
def test_a_posed_leg_in_profile_lands_where_the_screen_angles_put_it(yaw, side, tuple_leg):
    root = (side*10*cs(yaw), -2)
    knee, foot, _, _ = posed_leg(root, -side*10*sn(yaw), SIT, side, yaw)
    _, end = limb(root, *tuple_leg, LEG_SEG, LEG_SEG, 14, "#000", "#000")
    assert math.dist(foot, end) < .01
    assert math.dist(knee, (root[0] + LEG_SEG*sn(tuple_leg[0]), root[1] + LEG_SEG*cs(tuple_leg[0]))) < .01


def test_a_posed_leg_hanging_straight_is_the_standing_leg():
    knee, foot, depth, _ = posed_leg((-10, -2), 0, {}, -1, 0)
    assert math.dist(knee, (-10, 44)) < 1e-9 and math.dist(foot, (-10, 90)) < 1e-9 and depth == 0


def test_a_thigh_coming_at_the_reader_is_foreshortened_and_seen_from_above():
    knee, foot, depth, _ = posed_leg((-10, -2), 0, SIT, -1, 0)
    assert depth == pytest.approx(LEG_SEG)
    assert knee[0] == pytest.approx(-10) and knee[1] == pytest.approx(-2 + LEG_SEG*sn(30))   # ELEV
    assert foot[1] == pytest.approx(knee[1] + LEG_SEG)


def test_out_swings_a_leg_to_its_own_side_and_turn_brings_a_bent_shin_across_the_front():
    for side, root in ((-1, (-10, -2)), (1, (10, -2))):
        knee, _, _, _ = posed_leg(root, 0, {"out": 40}, side, 0)
        assert (knee[0] - root[0])*side > 20
        bent = {"forward": 90, "knee": 90, "out": 30, "turn": 80}
        knee, foot, _, _ = posed_leg(root, 0, bent, side, 0)
        assert (foot[0] - knee[0])*side < -30   # towards the middle
        assert abs(foot[1] - knee[1]) < 20      # nearly level


def _first(svg, colour):
    return svg.index(colour)


@pytest.mark.parametrize("yaw", [0, 20, -20])
def test_seated_facing_the_reader_the_legs_go_over_the_torso_and_under_the_hands(yaw):
    svg = figure(yaw=yaw, top="#123456", bottom="#ABCDEF", legA=SIT, legB=SIT)
    torso = svg.index('fill="#123456"')
    assert torso < _first(svg, 'stroke="#ABCDEF"')   # a sitter's seat, a fill, may go under it
    assert svg.rindex("#ABCDEF") < svg.rindex('stroke="#123456"')   # an arm after the last leg


@pytest.mark.parametrize("yaw", [180, 160])
def test_seated_with_the_back_to_the_reader_the_legs_go_behind_the_torso(yaw):
    svg = figure(yaw=yaw, top="#123456", bottom="#ABCDEF", legA=SIT, legB=SIT)
    assert svg.rindex("#ABCDEF") < svg.index('fill="#123456"')


def test_standing_posed_legs_facing_the_reader_go_behind_the_torso_as_list_legs_do():
    svg = figure(top="#123456", bottom="#ABCDEF", legA={}, legB={})
    assert svg.rindex("#ABCDEF") < svg.index('fill="#123456"')


@pytest.mark.parametrize("yaw", [30, -30])
def test_the_nearer_knee_is_drawn_last(yaw):
    svg = figure(yaw=yaw, legA=SIT, legB=SIT)
    hip = lambda side: f"M{f(side*10*cs(yaw))} -2"
    near, far = (-1, 1) if yaw > 0 else (1, -1)
    assert svg.rindex(hip(far)) < svg.index(hip(near))


def test_a_list_leg_beside_a_posed_leg_draws_from_its_screen_angles():
    svg = figure(legA=SIT, legB=(-4, 0))
    _, end = limb((10, -2), -4, 0, LEG_SEG, LEG_SEG, 14, "#000", "#000")
    assert f"L{f(end[0])} {f(end[1])}" in svg


def test_a_skirt_makes_a_posed_thigh_a_lap_in_its_colour_and_bares_the_shin():
    svg = figure(skirt=True, bottom="#ABCDEF", skin="#FEDCBA", legA=SIT, legB=SIT)
    knee, foot, _, _ = posed_leg((-10, -2), 0, SIT, -1, 0)
    shin = f"M{f(knee[0])} {f(knee[1])} L{f(foot[0])} {f(foot[1])}"
    assert f'd="{shin}" fill="none" stroke="#FEDCBA"' in svg
    assert f'd="M{f(-10)} {f(-2)} L{f(knee[0])} {f(knee[1])}" fill="none" stroke="#ABCDEF"' in svg


def test_null_in_a_posed_leg_keeps_its_default():
    assert figure(legA={"forward": None, "knee": 90}) == figure(legA={"knee": 90})


@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf, True, "90", 141, -46, 10**400])
def test_a_posed_legs_numbers_are_checked(bad):
    with pytest.raises(ValueError, match="^legA: forward must be a number of degrees from -45 to 140"):
        figure(legA={"forward": bad})


@pytest.mark.parametrize("key, bad", [("knee", 161), ("knee", -1), ("out", 81), ("out", -21), ("turn", 91), ("turn", -46)])
def test_each_posed_leg_key_has_its_range(key, bad):
    with pytest.raises(ValueError, match=f"^legB: {key} must"):
        figure(legB={key: bad})


def test_a_posed_leg_names_an_unknown_key():
    with pytest.raises(ValueError, match="^legA has no hip: use forward, knee, out, turn"):
        figure(legA={"hip": 90})


@pytest.mark.parametrize("bad", [True, "sit", "ab", 90, [90], [90, 0, 0], [90, math.nan], [math.inf, 0], [True, 0], ["a", 0]])
def test_a_leg_must_be_two_screen_angles_or_a_mapping(bad):
    with pytest.raises(ValueError, match="^legA must be \\[upper, bend\\]"):
        figure(legA=bad)


def test_degrade_leaves_a_posed_leg_posed_and_straightens_a_list_leg():
    p = rested(dict(DEF, degrade=1, legA=SIT, legB=(-60, 40)))
    assert p["legA"] == SIT and p["legB"] == (-4, 0)


def test_ground_rests_a_seated_figures_feet_on_the_line():
    assert grounded(dict(DEF, ground=425, legA=SIT, legB=SIT))["y"] == pytest.approx(425 - (-2 + LEG_SEG + 5))


def test_a_spec_poses_legs_with_a_mapping():
    spec = {"page": {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
            "cast": {"ana": {"x": 200, "y": 330, "legA": {"forward": 90, "knee": 90}}},
            "panels": [{"camera": [200, 250, 1], "figures": [{"who": "ana", "legB": {"forward": 90, "knee": 90}}]}]}
    assert to_svg(spec) == to_svg({**spec, "cast": {"ana": {"x": 200, "y": 330, "legA": SIT, "legB": SIT}},
                                   "panels": [{"camera": [200, 250, 1], "figures": [{"who": "ana"}]}]})


@pytest.mark.parametrize("side, nearer", [(-1, True), (1, False)])
def test_a_leg_swung_out_comes_nearer_on_the_side_turned_to_the_reader(side, nearer):
    _, _, depth, _ = posed_leg((0, -2), 0, {"out": 60}, side, 90)   # facing right: leg A's side is the near one
    assert (depth > 20) if nearer else (depth < -20)


@pytest.mark.parametrize("yaw", [90, -90])
def test_a_posed_legs_shoe_points_the_way_the_foot_does(yaw):
    knee, foot, _, _ = posed_leg((0, -2), 10*sn(yaw), SIT, -1, yaw)
    cx = float(re.search(r'<ellipse cx="([-\d.]+)" cy="' + re.escape(f(foot[1] + 2)), figure(yaw=yaw, legA=SIT, legB=SIT)).group(1))
    assert (cx - foot[0])*(1 if yaw > 0 else -1) == pytest.approx(5)


def test_a_thigh_coming_at_the_reader_widens_to_a_round_knee_and_a_side_on_one_does_not():
    fill = 'fill="#ABCDEF" stroke="#1E1A16" stroke-width="1.8"'
    assert figure(bottom="#ABCDEF", legA=SIT, legB=SIT).count(fill) == 2
    assert fill not in figure(yaw=90, bottom="#ABCDEF", legA=SIT, legB=SIT)


from comicspec.figure import SEAT_UNDER, _round_seat, sitting  # noqa: E402

FLOOR = {"forward": 90, "knee": 0}


@pytest.mark.parametrize("legA, legB, sits", [({"forward": 46}, (4, 0), True), ({"forward": 45}, {"forward": 45}, False),
                                              ((90, -90), (90, -90), False), ({"forward": None}, (4, 0), False)])
def test_a_figure_sits_once_a_posed_thigh_comes_forward_past_45(legA, legB, sits):
    assert sitting(dict(DEF, legA=legA, legB=legB)) is sits


def test_ground_rests_a_floor_sitter_on_its_seat_and_a_croucher_on_its_feet():
    assert grounded(dict(DEF, ground=425, legA=FLOOR, legB=FLOOR))["y"] == 425 - SEAT_UNDER
    crouch = {"forward": 120, "knee": 140}
    p = grounded(dict(DEF, ground=425, legA=crouch, legB=crouch))
    feet = -2 + LEG_SEG*(cs(120) + cs(120 - 140)) + 5
    assert feet > SEAT_UNDER and p["y"] == pytest.approx(425 - feet)


def test_standing_on_posed_legs_the_seat_does_not_count_for_the_ground():
    assert grounded(dict(DEF, ground=425, legA={"forward": 45, "knee": 0}, legB={}))["y"] == pytest.approx(425 - 95)


@pytest.mark.parametrize("seat", [0, 1])
@pytest.mark.parametrize("yaw", [90, -60])
def test_a_sitters_seat_runs_round_under_to_the_thigh(seat, yaw):
    fill, curve = seat_d(dict(DEF, yaw=yaw, seat=seat, legA=SIT, legB=SIT))
    assert curve.endswith(f"{f(0)} {f(SEAT_UNDER - 1)}") and fill.startswith(curve)
    back = -1 if yaw > 0 else 1
    x_out = float(curve.split("C")[1].split()[0])
    assert x_out*back > 11   # out past the hips at the back


def test_a_sitters_seat_stands_further_out_with_more_seat():
    out = lambda seat: abs(float(seat_d(dict(DEF, yaw=90, seat=seat, legA=SIT, legB=SIT))[1].split("C")[1].split()[0]))
    assert out(1) > out(0) + 5


def test_a_sitter_facing_the_reader_shows_no_seat_and_a_skirted_one_shows_it_in_the_skirt():
    assert seat_d(dict(DEF, yaw=0, legA=SIT, legB=SIT)) is None
    assert seat_d(dict(DEF, yaw=90, skirt=True, legA=SIT, legB=SIT)) is not None


def test_sitting_in_a_skirt_drops_its_flare_and_a_round_seat():
    p = dict(DEF, yaw=90, skirt=True, legA=SIT, legB=SIT)
    assert skirt_d(p) not in figure(**p)
    assert skirt_d(dict(p, legA=(4, 0), legB=(-4, 0))) in figure(**dict(p, legA=(4, 0), legB=(-4, 0)))
    hourglass = dict(DEF, yaw=90, shape="hourglass", bust=.7, waist=.6, hips=.6, seat=.6)
    assert _round_seat(hourglass) > 0 and _round_seat(dict(hourglass, legA=SIT, legB=SIT)) == 0


@pytest.mark.parametrize("yaw", [90, -90])
def test_toes_up_the_shoe_turns_to_point_along_the_foot(yaw):
    turned = lambda svg: re.findall(r'<ellipse[^>]*transform="rotate\(([-\d.]+) ', svg)
    assert turned(figure(yaw=yaw, legA=FLOOR, legB=FLOOR)) == ["-90.0", "-90.0"]
    assert turned(figure(yaw=yaw, legA=SIT, legB=SIT)) == []


def test_list_legs_raised_level_are_grounded_by_their_feet_as_before():
    assert grounded(dict(DEF, ground=425, yaw=90, legA=(90, 0), legB=(90, 0)))["y"] == pytest.approx(425 - 3)


def test_a_standing_posed_legs_shoe_facing_the_reader_does_not_turn():
    assert "<ellipse" in figure(legA={}, legB={}) and not re.findall(r'<ellipse[^>]*transform', figure(legA={}, legB={}))


# --- leg poses (`legs:`) and the chair seen from the front ---
from comicspec.poses import LEG_POSES, with_legs  # noqa: E402


def _legs_of(entry, own):
    return with_legs("ana", entry, own, {**entry, **own})


@pytest.mark.parametrize("name", list(LEG_POSES))
def test_a_leg_pose_poses_both_legs(name):
    d = _legs_of({}, {"legs": name})
    assert "legs" not in d and d["legA"] == d["legB"] == dict(LEG_POSES[name])
    figure(**{k: v for k, v in d.items()})   # each pose draws


def test_the_leg_poses_are_the_five_named():
    assert list(LEG_POSES) == ["sit", "floor", "crouch", "cross-legged", "lotus"]


def test_a_leg_given_beside_a_leg_pose_wins_and_so_does_the_panels():
    assert _legs_of({}, {"legs": "sit", "legA": (4, 0)})["legA"] == (4, 0)
    assert _legs_of({"legs": "sit"}, {"legB": {"forward": 10}})["legB"] == {"forward": 10}
    assert _legs_of({"legs": "sit", "legA": (4, 0)}, {})["legA"] == (4, 0)
    assert _legs_of({"legA": (4, 0)}, {"legs": "floor"})["legA"] == dict(LEG_POSES["floor"])   # the panel's legs over the cast's leg


def test_no_leg_pose_leaves_the_legs_alone_and_null_means_none():
    assert _legs_of({"legA": (4, 0)}, {}) == {"legA": (4, 0)}
    assert _legs_of({"legs": "sit"}, {"legs": None}) == {}


@pytest.mark.parametrize("bad", ["kneel", "", 3, True, ["sit"]])
def test_an_unknown_leg_pose_lists_the_five(bad):
    with pytest.raises(ValueError, match="^ana: no legs .*: use sit, floor, crouch, cross-legged, lotus$"):
        _legs_of({}, {"legs": bad})


@pytest.mark.parametrize("kind", ["ai", "cephalopod"])
def test_a_leg_pose_is_for_a_person(kind):
    with pytest.raises(ValueError, match=f"^ana: legs is for a person; a {kind} has no legs"):
        _legs_of({"kind": kind}, {"legs": "sit"})


def test_a_spec_sits_a_figure_with_legs_and_waves_with_pose():
    page = {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]}
    by_pose = {"page": page, "cast": {"ana": {"x": 200, "ground": 425, "legs": "sit"}},
               "panels": [{"camera": [200, 330, 1], "figures": [{"who": "ana", "pose": "wave"}]}]}
    by_hand = {"page": page, "cast": {"ana": {"x": 200, "ground": 425, "legA": dict(LEG_POSES["sit"]), "legB": dict(LEG_POSES["sit"])}},
               "panels": [{"camera": [200, 330, 1], "figures": [{"who": "ana", "pose": "wave"}]}]}
    assert to_svg(by_pose) == to_svg(by_hand)
    assert to_svg(by_pose) != to_svg({**by_pose, "panels": [{"camera": [200, 330, 1], "figures": [{"who": "ana"}]}]})


def test_a_figure_on_a_page_prop_takes_a_leg_pose():
    from comicspec.scenes import page as paper
    assert paper(figure={"legs": "sit"}) != paper(figure={})


def test_the_chairs_default_seat_takes_a_seated_figure_on_the_ground():
    import inspect
    from comicspec.scenes import chair
    seat = inspect.signature(chair).parameters["seat"].default
    sit = dict(LEG_POSES["sit"])
    assert grounded(dict(DEF, ground=425, legA=sit, legB=sit))["y"] + SEAT_UNDER == seat


def test_a_chair_seen_from_the_front_has_its_backrest_behind_the_seat_as_wide():
    from comicspec.scenes import chair
    back, seat = _chair_rects(chair(x=200, seat=380, back=290, facing="front"))
    assert float(back.get("x")) + float(back.get("width"))/2 == 200 and float(back.get("width")) > 50
    assert float(back.get("y")) == 290 and float(back.get("y")) + float(back.get("height")) > 380
    assert "L" not in "".join(e.get("d", "") for e in ET.fromstring(f"<svg>{chair(facing='front')}</svg>").iter("path")
                              if e.get("stroke") == "#8A8F98")   # no post seen


# ---------------- held tools: a pencil, a brush, a ruler and a blank balloon ----------------
from comicspec import held as held_mod  # noqa: E402
from comicspec.held import BALLOON, BRISTLES, ERASER, GRAPHITE, HANDLE, PENCIL  # noqa: E402
from comicspec.held import RULER as RULER_FILL  # noqa: E402


def _filled(svg, fill):
    """Every point of the paths filled `fill`."""
    return [q for e in ET.fromstring(f"<svg>{svg}</svg>").iter("path") if e.get("fill") == fill
            for q in _points(f'<path d="{e.get("d")}"/>')]


@pytest.mark.parametrize("obj, colour", [("pencil", PENCIL), ("brush", HANDLE), ("ruler", RULER_FILL), ("balloon", BALLOON)])
@pytest.mark.parametrize("yaw", [-60, 0, 60, 180])
@pytest.mark.parametrize("turn", [0, -45, 90])
def test_each_tool_draws_in_any_facing_at_any_turn(obj, colour, yaw, turn):
    svg = figure(yaw=yaw, armA=(40, 60), hold=[obj, "A", turn])
    ET.fromstring(f"<svg>{svg}</svg>")
    assert colour in svg and colour not in figure(yaw=yaw, armA=(40, 60))


@pytest.mark.parametrize("obj, tip", [("pencil", GRAPHITE), ("brush", BRISTLES)])
@pytest.mark.parametrize("d", [1, -1])
def test_a_pencil_or_a_brush_points_down_the_way_the_figure_faces(obj, tip, d):
    pts = _filled(getattr(held_mod, obj)(100, 100, d, INK, None), tip)
    x, y = sum(q[0] for q in pts)/len(pts), sum(q[1] for q in pts)/len(pts)
    assert (x - 100)*d > 6 and y > 108


@pytest.mark.parametrize("obj, end", [("pencil", ERASER), ("brush", HANDLE)])
@pytest.mark.parametrize("d", [1, -1])
def test_a_tool_shows_above_the_back_of_the_fist_and_not_inside_it(obj, end, d):
    svg = getattr(held_mod, obj)(100, 100, d, INK, None)
    top = min(_filled(svg, end), key=lambda q: q[1])
    assert top[1] < 90 and (top[0] - 100)*d < 0
    assert min(math.hypot(x - 100, y - 100) for x, y in _points(svg)) >= R_HAND   # the fist hides the middle


@pytest.mark.parametrize("d", [1, -1])
def test_a_ruler_reaches_level_the_way_the_figure_faces(d):
    rect = next(ET.fromstring(f"<svg>{held_mod.ruler(100, 100, d, INK, None)}</svg>").iter("rect"))
    x0, w = float(rect.get("x")), float(rect.get("width"))
    assert x0 + w/2 == pytest.approx(100 + 30*d) and w > 60 and float(rect.get("height")) < 12


@pytest.mark.parametrize("d", [1, -1])
def test_a_held_balloon_hangs_from_its_tail_above_the_hand(d):
    root = ET.fromstring(f"<svg>{held_mod.balloon(100, 100, d, INK, None)}</svg>")
    ell = next(root.iter("ellipse"))
    assert float(ell.get("cy")) + float(ell.get("ry")) < 85 and (float(ell.get("cx")) - 100)*d > 0
    tail = _points(f'<path d="{next(root.iter("path")).get("d")}"/>')
    assert max(tail, key=lambda q: q[1]) == (100, 97)   # the tail's point is in the hand


def test_the_lint_reads_no_held_balloon():
    # ana's hand raised straight up puts the held balloon's top above the panel's top edge, scene y 50, where a
    # balloon the lint read would cross the border; with a real balloon of hers in the panel the lint finds the
    # same as with her hand empty, and with none it finds nothing
    pose = {"who": "ana", "y": 230, "armB": [180, 0]}
    ell = next(e for e in ET.fromstring(f"<svg>{figure(x=310, y=230, armB=(180, 0), hold=('balloon', 'B'))}</svg>").iter("ellipse")
               if e.get("fill") == BALLOON)
    assert float(ell.get("cy")) - float(ell.get("ry")) < 50
    said = [{"text": "Hola.", "at": [.5, .3], "width": 100, "speaker": "ana"}]
    empty = lint(_lint_spec(said, [pose]))
    assert lint(_lint_spec(said, [{**pose, "hold": ["balloon", "B"]}])) == empty
    assert lint(_lint_spec([], [{**pose, "hold": ["balloon", "B"]}])) == []


def test_both_hands_hold_a_balloon_between_them():
    pose = dict(yaw=0, armA=(30, 0), armB=(-30, 0))   # symmetric, so the hands' midpoint is x = 0
    ell = next(e for e in ET.fromstring(f"<svg>{figure(**pose, hold=('balloon', 'both'))}</svg>").iter("ellipse")
               if e.get("fill") == BALLOON)
    assert float(ell.get("cx")) == pytest.approx(8)   # the midpoint, shifted the way the figure faces


def test_a_ruler_is_marked_every_few_units_and_longer_every_fifth():
    ticks = re.findall(r"v([\d.]+)", next(e.get("d") for e in ET.fromstring(
        f"<svg>{held_mod.ruler(100, 100, 1, INK, None)}</svg>").iter("path")))
    assert len(ticks) == 15 and [float(v) > 3 for v in ticks] == [i % 5 == 0 for i in range(15)]


@pytest.mark.parametrize("deg", [45, 90, -90])
def test_a_turned_balloon_keeps_its_tail_in_the_hand(deg):
    svg = held_mod.turned("balloon", 100, 100, deg, 1, INK, None)
    rot = re.search(r'rotate\((-?[\d.]+) 100(?:\.0)? 100(?:\.0)?\)', svg)
    assert rot and float(rot.group(1)) == deg   # turned about the hand, where the tail's point is


def test_a_cephalopod_holds_a_pencil_in_each_of_eight_arms():
    svg = cephalopod(hold=[["pencil", n] for n in range(1, 9)])
    assert svg.count(f'fill="{GRAPHITE}"') == 8


# ---------------- the frame hand: half a viewfinder ----------------

def test_a_frame_hand_is_seen_palm_out_so_its_thumb_crosses_over():
    # hanging straight down, an open hand's thumb is to the reader's right for thumb side 1; a frame's is to the left
    pts = _points(hand("frame", (0, 0), 0, 1, "#fff", INK))
    assert min(x for x, _ in pts) < -11 and max(x for x, _ in pts) < 6
    assert max(x for x, _ in _points(hand("open", (0, 0), 0, 1, "#fff", INK))) > 9


@pytest.mark.parametrize("fore", [0, 90, 180, -90])
def test_a_frame_hands_index_runs_along_the_forearm(fore):
    a = math.radians(fore)
    pts = _points(hand("frame", (0, 0), fore, 1, "#fff", INK))
    assert max(x*math.sin(a) + y*math.cos(a) for x, y in pts) > 15


def test_two_frame_hands_make_the_corners_of_a_viewfinder():
    # facing the reader, as `thumb_side` gives it: the left hand (thumb side 1) at the bottom left, forearm and index
    # up, thumb out to the right; the right hand (-1) at the top right, forearm and index pointing left, thumb down
    low = _points(hand("frame", (0, 0), 180, 1, "#fff", INK))
    assert min(y for _, y in low) < -15 and max(x for x, _ in low) > 11
    high = _points(hand("frame", (0, 0), -90, -1, "#fff", INK))
    assert min(x for x, _ in high) < -15 and max(y for _, y in high) > 11


# ---------------- street, car and bicycle ----------------
from comicspec import street as street_mod  # noqa: E402
from comicspec.street import bicycle, car, street  # noqa: E402
from comicspec.geometry import poly  # noqa: E402


@pytest.mark.parametrize("view", ["across", "along"])
@pytest.mark.parametrize("night", [False, True])
def test_a_street_draws_in_each_view_by_day_and_night(view, night):
    svg = street(view=view, night=night)
    ET.fromstring(f"<svg>{svg}</svg>")
    lit = svg.count(f'fill="{street_mod.LIT}"')
    assert (lit > 3) if night else (lit == 0)   # windows lit only at night
    assert (street_mod.NIGHT_SKY in svg) == night


def test_a_street_paints_its_fronts_in_the_colours_given_in_turn():
    svg = street(colours=["#123456", "#ABCDEF"])
    assert svg.count('fill="#123456"') > 3 and svg.count('fill="#ABCDEF"') > 3
    assert 'fill="#8FA9D6"' not in svg   # the defaults are replaced


def test_a_night_street_darkens_the_fronts():
    assert 'fill="#8FA9D6"' in street() and 'fill="#8FA9D6"' not in street(night=True)


def _fronts(svg):
    """Each house front's top, left to right: the tall rects a house's width wide (its plinth is 12 high)."""
    return [float(y) for y, h in re.findall(r'<rect x="[-\d.]+" y="([-\d.]+)" width="124.0" height="([\d.]+)"', svg)
            if float(h) > 100]


def test_the_across_view_steps_up_the_hill_to_the_left():
    tops = _fronts(street(slope=6))
    assert len(tops) == 12 and all(b - a == pytest.approx(6) for a, b in zip(tops, tops[1:]))   # lower to the right
    assert len(set(_fronts(street(slope=0)))) == 1


@pytest.mark.parametrize("kw, msg", [
    ({"view": "sideways"}, "view must be one of across, along, not 'sideways'"),
    ({"view": None}, "view must be one of across, along, not None"),
    ({"night": "yes"}, "night must be true or false, not 'yes'"),
    ({"night": 1}, "night must be true or false, not 1"),
    ({"night": None}, "night must be true or false, not None"),
    ({"colours": "#123456"}, "colours must be a list of hex colours"),
    ({"colours": []}, "colours must be a list of hex colours"),
    ({"colours": ["blue"]}, "colours must be a hex colour such as #E9DFC9, not 'blue'"),
    *[({key: bad}, f"{key} must be a number from")
      for key in ("lamp_x", "pole_x", "slope") for bad in (float("nan"), float("inf"), True, None, "1")],
])
def test_a_street_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^street: {re.escape(msg)}"):
        street(**kw)


def test_a_street_takes_its_default_colours_when_given_none():
    assert street(colours=None) == street()


def _transform(svg):
    m = re.match(r'<g transform="translate\(([-\d.]+) ([-\d.]+)\) scale\(([-\d.]+) ([-\d.]+)\)">', svg)
    return tuple(float(v) for v in m.groups())


@pytest.mark.parametrize("prop, r", [(car, street_mod.R_WHEEL), (bicycle, 44)])
@pytest.mark.parametrize("y", [425, 380])
@pytest.mark.parametrize("facing", ["right", "left"])
def test_wheels_stand_on_the_ground(prop, r, y, facing):
    svg = prop(y=y, facing=facing)
    tx, ty, sx, sy = _transform(svg)
    assert ty == y and (sx < 0) == (facing == "left")
    wheels = [e for e in ET.fromstring(f"<svg>{svg}</svg>").iter("circle") if e.get("r") in (str(r), f"{r}.0")]
    assert len(wheels) == 2 and all(float(e.get("cy")) + r == pytest.approx(0, abs=1) for e in wheels)


def test_a_car_and_a_bicycle_are_drawn_to_a_figures_size():
    assert _transform(car())[2] == pytest.approx(street_mod.SIZE)
    assert _transform(car(s=2))[2] == pytest.approx(2*street_mod.SIZE)
    assert _transform(bicycle())[2] == pytest.approx(street_mod.SIZE)


def test_a_car_body_has_its_windows_cut_out_so_a_figure_behind_it_shows():
    body = car(part="body")
    path = next(e for e in ET.fromstring(f"<svg>{body}</svg>").iter("path") if e.get("fill") == "#A7ACB2")
    assert path.get("fill-rule") == "evenodd"
    for win in (street_mod.FRONT_WIN, street_mod.REAR_WIN, street_mod.BACK_WIN):
        assert poly(win) in path.get("d")


def test_a_cars_parts_split_it_in_two():
    inside, body, whole = car(part="inside"), car(part="body"), car()
    inner = lambda svg: re.sub(r"^<g [^>]*>|</g>$", "", svg)   # noqa: E731
    assert inner(whole) == inner(inside) + inner(body)
    assert "#23272D" in inside and "#23272D" not in body          # the cabin
    assert 'fill="#A7ACB2"' in body and 'fill="#A7ACB2"' not in inside


def test_a_broken_window_loses_its_glass_and_drops_shards():
    whole, broken = car(), car(window="broken")
    assert whole.count('fill="#BFD6E6"') == 3 and broken.count('fill="#BFD6E6"') == 2
    assert broken.count('fill="#CFE0EA"') > 5 and 'fill="#CFE0EA"' not in whole


def test_a_car_carries_a_bicycle_under_a_blanket_or_leaves_the_blanket_flat():
    bike, covered, flat = car(load="bicycle"), car(load="bicycle", blanket=True), car(blanket=True)
    assert "#2F7DBE" in bike and "#2F7DBE" not in car()
    assert "#7A4A6A" in covered and "#7A4A6A" in flat and "#7A4A6A" not in bike
    assert "Q-176 -196" in covered and "Q-176 -196" not in flat   # draped over the bicycle's humps
    assert "#123456" in car(load="bicycle", bike="#123456")


def test_a_blanket_over_a_bicycle_leaves_its_handlebars_in_sight():
    from comicspec.street import BACK_WIN, REAR_WIN
    drape = re.search(r'<path d="(M-246 -146 [^"]+)"[^>]*fill="#7A4A6A"', car(load="bicycle", blanket=True))
    assert drape
    xs = [float(v) for v in re.findall(r"(-?[\d.]+) -?[\d.]+", drape[1])]
    back_edge, rear_edge = max(x for x, _ in BACK_WIN), min(x for x, _ in REAR_WIN)
    assert max(xs) < rear_edge   # it stops before the rear door's window, where the handlebars show
    assert max(xs) > back_edge - 10   # and reaches the pillar, so the back window is covered


def test_a_car_packed_with_clutter_shows_boxes_of_books_and_a_keyboard():
    packed, empty = car(load="clutter"), car()
    assert "#C49A6C" in packed and "#F2F0EA" in packed   # the boxes' card and the keyboard's keys
    assert "#C49A6C" not in empty and "#2F7DBE" not in packed   # no bicycle in it
    assert car(part="body", load="clutter") == car(part="body")   # only the windows show it
    flat = car(load="clutter", blanket=True)
    assert flat.index("#7A4A6A") < flat.index("#C49A6C")   # a blanket lies under the boxes


def test_a_cars_lights_go_on():
    assert street_mod.LAMP in car(lights=True) and street_mod.LAMP not in car()


def test_a_car_flashes_its_tail_lights_alone_when_it_is_locked():
    tail, both, off = car(lights="tail"), car(lights=True), car()
    assert "#E2402E" in tail and "#E2402E" in both and "#E2402E" not in off   # the tail lights lit
    assert street_mod.LAMP not in tail   # no headlights, no beam


def test_an_open_tailgate_rises_behind_the_roof_and_the_inside_part_leaves_it_out():
    shut, open_ = car(), car(tailgate="open")
    assert open_.startswith(shut[:-4]) and len(open_) > len(shut)   # the same car with the tailgate drawn last
    assert car(tailgate="closed") == shut
    assert car(part="inside", tailgate="open") == car(part="inside")
    ys = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", open_[len(shut) - 4:])[1::2]]
    assert min(ys) < -230   # the slab tilts up above the roof (-198)


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"{key} must be a number from") for key in ("x", "y", "s")
      for bad in (float("nan"), float("inf"), True, None, "1")],
    ({"s": 0}, "s must be a number from"),
    ({"facing": "up"}, "facing must be right or left, not 'up'"),
    ({"facing": None}, "facing must be right or left, not None"),
    ({"color": "silver"}, "color must be a hex colour"),
    ({"color": None}, "color must be a hex colour"),
    ({"bike": True}, "bike must be a hex colour"),
    ({"window": "open"}, "window must be one of whole, broken, not 'open'"),
    *[({"load": bad}, f"load must be one of none, bicycle, clutter, not {bad!r}")
      for bad in (float("nan"), float("inf"), True, None, "dog")],
    ({"part": "roof"}, "part must be one of whole, inside, body, not 'roof'"),
    *[({"tailgate": bad}, f"tailgate must be one of closed, open, not {bad!r}")
      for bad in (float("nan"), float("inf"), True, None, "up")],
    ({"blanket": "yes"}, "blanket must be true or false, not 'yes'"),
    *[({"lights": bad}, f"lights must be true, false or tail, not {bad!r}")
      for bad in (float("nan"), float("inf"), None, "head", 1)],
])
def test_a_car_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^car: {re.escape(msg)}"):
        car(**kw)


@pytest.mark.parametrize("kw, msg", [
    *[({key: bad}, f"{key} must be a number from") for key in ("x", "y")
      for bad in (float("nan"), float("inf"), True, None, "1")],
    ({"facing": 1}, "facing must be right or left, not 1"),
    ({"color": None}, "color must be a hex colour"),
])
def test_a_bicycle_refuses_what_it_cant_draw(kw, msg):
    with pytest.raises(ValueError, match=rf"^bicycle: {re.escape(msg)}"):
        bicycle(**kw)


def test_the_street_and_its_props_are_registered():
    from comicspec.scenes import BACKGROUNDS, PROPS
    assert BACKGROUNDS["street"] is street and PROPS["car"] is car and PROPS["bicycle"] is bicycle


# ---------------- cursing ----------------
from comicspec.figure import FLUSH  # noqa: E402
from comicspec.geometry import mix  # noqa: E402
from comicspec.moods import MORE_MOODS, mood_names  # noqa: E402


@pytest.mark.parametrize("yaw", [0, 45, 80, -60])
def test_a_grawlix_mouth_is_a_band_of_symbols_as_wide_as_the_mouth(yaw):
    svg = figure(mouth="grawlix", yaw=yaw, hyaw=yaw)
    band = re.search(r'<rect x="([-\d.]+)" y="[-\d.]+" width="([\d.]+)" height="7(?:\.0)?" rx="1.6" fill="#1E1A16"', svg)
    assert band
    scale = float(re.search(r'scale\(([\d.]+) 1\)"><path d="M1.3 -2', svg).group(1))
    assert scale*20 == pytest.approx(float(band.group(2)), abs=.1)   # the symbols squeezed to the band


def test_a_grawlix_narrows_as_the_head_turns():
    width = lambda yaw: float(re.search(r'width="([\d.]+)" height="7(?:\.0)?" rx="1.6"', figure(mouth="grawlix", hyaw=yaw)).group(1))   # noqa: E731
    assert width(0) > width(60) > width(85)


def test_a_flushed_face_goes_red_ears_and_all():
    svg = figure(marks=["flush"], yaw=60, hyaw=60)
    assert f'fill="{FLUSH}"' in svg and f'fill="{FLUSH}"' not in figure(yaw=60, hyaw=60)
    ear = mix("#F5D9BC", FLUSH, .6)
    assert f'fill="{ear}"' in figure(marks=["flush"], yaw=60, hyaw=60, skin="#F5D9BC")


def test_a_flushed_cephalopod_goes_red_all_over():
    from comicspec.cephalopod import cephalopod
    assert mix("#D66A4E", FLUSH, .55) in cephalopod(marks=["flush"]) and mix("#D66A4E", FLUSH, .55) not in cephalopod()


def test_cursing_is_a_mood_any_figure_takes_but_no_sheet_draws():
    pose = _pose({"ana": {}}, {"who": "ana", "mood": "cursing"})
    assert pose["mouth"] == "grawlix" and pose["marks"] == ["flush"] and pose["brows"] == "angry"
    assert "cursing" in MORE_MOODS and "cursing" not in MOODS and "cursing" not in mood_names("ana")
    assert _pose({"ana": {}}, {"who": "ana", "mood": "cursing", "mouth": "open"})["mouth"] == "open"


# ---------------- high-visibility vest ----------------
from comicspec.figure import HIVIS, REFLECTIVE  # noqa: E402


@pytest.mark.parametrize("yaw", [0, 45, -60, 180])
def test_a_hivis_vest_covers_the_torso_with_two_reflective_bands_and_leaves_the_sleeves(yaw):
    plain, vest = figure(yaw=yaw, top="#123456"), figure(yaw=yaw, top="#123456", hivis=True)
    assert HIVIS not in plain and vest.count(f'fill="{HIVIS}"') == 1
    assert vest.count(f'fill="{REFLECTIVE}"') == 2 and "clip-path=" in vest
    assert "#123456" in vest   # the sleeves keep the top's colour


def test_a_cardboard_back_draws_no_vest():
    assert HIVIS not in figure(hivis=True, cutout="back")


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), "yes", 1])
def test_hivis_must_be_true_or_false(bad):
    with pytest.raises(ValueError, match=r"^hivis must be true or false, not "):
        figure(hivis=bad)


# ---------------- hair and head shapes ----------------

from comicspec.figure import HAIRSTYLES, R, grey_streaks, greyed  # noqa: E402

@pytest.mark.parametrize("yaw", [-90, -45, 0, 45, 90, 180])
def test_wavy_hair_is_a_mass_of_its_own_that_ripples(yaw):
    wavy, long = figure(hairstyle="wavy", yaw=yaw), figure(hairstyle="long", yaw=yaw)
    ET.fromstring(f"<svg>{wavy}</svg>")
    assert wavy != long and wavy.count(" Q") > long.count(" Q") + 10   # each half-wave is a curve


def test_wavy_hair_hangs_behind_a_face_and_over_the_back_of_a_head():
    back, front = head({**DEF, "hairstyle": "wavy", "yaw": 0})
    assert back.count(" Q") > 15 > front.count(" Q")   # the mass is the one shape of many curves
    back, front = head({**DEF, "hairstyle": "wavy", "yaw": 180})
    assert front.count(" Q") > 15 and " Q" not in back   # only the jaw is behind the neck


@pytest.mark.parametrize("bad", ["curly", "", 3, True, ["long"], float("nan")])
def test_an_unknown_hairstyle_is_refused_naming_the_styles(bad):
    with pytest.raises(ValueError, match=r"^hairstyle: no .*; use one of short, long, pony, spiky, wavy, quiff, bald$"):
        figure(hairstyle=bad)


def test_a_spec_refuses_an_unknown_hairstyle():
    with pytest.raises(ValueError, match="hairstyle: no 'bob'"):
        to_svg(_keyed(lambda s: s["cast"]["ana"].update(hairstyle="bob")))


@pytest.mark.parametrize("style", [s for s in HAIRSTYLES if s != "bald"])
def test_greying_streaks_every_hairstyle_in_a_lighter_tone_of_its_hair(style):
    grey = greyed("#3A2A20")
    assert grey not in figure(hairstyle=style, hair="#3A2A20")
    some, all_ = (figure(hairstyle=style, hair="#3A2A20", greying=g) for g in (.3, 1))
    assert grey in some and len(all_) > len(some)
    assert figure(hairstyle=style, greying=0) == figure(hairstyle=style)


def test_greying_starts_at_the_temples():
    streaks = grey_streaks({**DEF, "greying": 2/16}, 0, 18, True).split("M")[1:]
    xs = sorted(max((float(pt.split()[0]) for pt in s.rstrip("Z ").split(" L")), key=abs) for s in streaks)
    assert len(xs) == 2 and xs[0] < -.9*R and xs[1] > .9*R   # one each side, reaching the head's edge


@pytest.mark.parametrize("yaw", [0, 90, -90])
def test_grey_streaks_stop_above_the_ear(yaw):
    for streak in grey_streaks({**DEF, "greying": 1}, yaw, 18, True).split("M")[1:]:
        for pt in streak.rstrip("Z ").split(" L"):
            x, y = (float(v) for v in pt.split())
            for L in (yaw - 90, yaw + 90):   # each ear in view, as `head` draws it, and a little round it
                if cs(L) > .25:
                    assert ((x - .95*R*sn(L))/(3 + 4*cs(L)))**2 + ((y - .12*R)/7)**2 > 1


def test_greying_fades_as_the_outlines_do():
    assert greyed(DEF["hair"]) not in figure(greying=1, degrade=.6)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -.1, 1.5, True, "some"])
def test_greying_must_be_a_number_from_0_to_1(bad):
    with pytest.raises(ValueError, match=r"^greying must be a number from 0 \(none\) to 1, not "):
        figure(greying=bad)


@pytest.mark.parametrize("shape, wider, lower", [("round", True, False), ("long", False, True), ("square", True, False)])
def test_a_head_shape_moves_the_chin_and_the_jaw(shape, wider, lower):
    plain, shaped_ = hull(face_points(0)), hull(face_points(0, 0, shape))
    jaw = lambda pts: max(x for x, y in pts if y > .65*R)   # the widest point below the cheeks
    chin = lambda pts: max(y for _, y in pts)
    assert (jaw(shaped_) > jaw(plain)) is wider and (chin(shaped_) > chin(plain)) is lower
    assert figure(head=shape) != figure()


def test_a_square_jaw_sits_wider_and_lower_than_a_round_one():
    sq, rd = face_points(0, 0, "square"), face_points(0, 0, "round")
    assert max(y for _, y in rd) < max(y for _, y in sq) and sq[-2][1] > rd[-2][1]


@pytest.mark.parametrize("bad", ["oval", "", 3, True, ["long"], float("nan")])
def test_an_unknown_head_shape_is_refused_naming_the_shapes(bad):
    with pytest.raises(ValueError, match=r"^head: no .*; use one of round, long, square$"):
        figure(head=bad)


@pytest.mark.parametrize("key", ["head", "hairstyle", "greying"])
def test_null_on_a_hair_or_head_key_draws_its_default(key):
    assert figure(**{key: None}) == figure()


@pytest.mark.parametrize("hairstyle", ["pony", "long", "wavy"])
def test_hair_that_hangs_takes_what_a_figure_gives_off(hairstyle):
    assert figure(hairstyle=hairstyle, emit="love") != figure(hairstyle=hairstyle)


@pytest.mark.parametrize("style", ["manga-bw", "noir", "grey"])
def test_greying_still_shows_in_a_strip_style(style):
    svg, plain = (to_svg(_keyed(lambda s: s["page"].update(style=style) or s["cast"]["ana"].update(
        hair="#3A2A20", **look))) for look in ({"greying": 1}, {}))
    assert svg != plain and len(svg) > len(plain)

# ---------------- beards, brows, freckles, headphones, a stare ----------------

from comicspec.figure import BEARDS, HEADPHONES, beard_shapes, headphone_parts, pitched  # noqa: E402

TURNED = [-90, -45, 0, 45, 90]   # every yaw that shows the face


@pytest.mark.parametrize("yaw", TURNED)
@pytest.mark.parametrize("beard", BEARDS)
def test_a_beard_is_drawn_in_its_colour_inside_the_heads_outline(beard, yaw):
    svg = figure(beard=beard, beard_colour="#7A6450", yaw=yaw)
    ET.fromstring(f"<svg>{svg}</svg>")
    assert 'fill="#7A6450"' in svg and 'clip-path="url(#hd' in svg
    assert len(set(re.findall(r'<clipPath id="(hd\w+)">.*?</clipPath>', svg))) == 1   # a cheek at the edge repeats it


def test_a_beard_takes_the_hairs_colour_unless_it_has_its_own():
    assert figure(beard="short", hair="#123456").count('fill="#123456"') > figure(hair="#123456").count('fill="#123456"')
    assert figure(beard="short", beard_color="#7A6450") == figure(beard="short", beard_colour="#7A6450")
    with pytest.raises(ValueError, match="beard_colour and beard_color are one key"):
        figure(beard="short", beard_color="#111111", beard_colour="#222222")


def test_stubble_is_the_beard_as_a_shadow_and_no_darker_where_its_halves_meet():
    stubble, short = (head({**DEF, "beard": b, "yaw": 90})[1] for b in BEARDS)
    assert 'opacity="0.32"' in stubble and 'opacity="0.32"' not in short
    assert stubble.count(f'fill="{DEF["hair"]}" stroke="none"') == short.count(f'fill="{DEF["hair"]}" stroke="none"')   # one shape, both halves


def test_a_beard_lies_under_the_mouth_and_is_not_drawn_from_behind():
    front = head({**DEF, "beard": "short", "beard_colour": "#7A6450"})[1]
    assert front.index('fill="#7A6450"') < front.index(face(DEF, 0)[:60])
    assert figure(beard="short", yaw=180) == figure(yaw=180)


def test_a_beards_far_half_narrows_as_the_head_turns():
    width = lambda pts: max(x for x, _ in pts) - min(x for x, _ in pts)
    left, right = beard_shapes(50)
    assert width(left) != pytest.approx(width(right)) and min(width(left), width(right)) < .6*max(width(left), width(right))
    left, right = beard_shapes(0)
    assert width(left) == pytest.approx(width(right))


def test_a_beard_fades_as_a_figure_degrades_and_a_blank_face_has_none():
    assert "#7A6450" not in figure(beard="short", beard_colour="#7A6450", degrade=.6)
    assert "#7A6450" not in figure(beard="short", beard_colour="#7A6450", cutout="back")


@pytest.mark.parametrize("bad", ["full", "", 3, True, ["short"], float("nan")])
def test_an_unknown_beard_is_refused_naming_the_beards(bad):
    with pytest.raises(ValueError, match=r"^beard: no .*; use one of stubble, short$"):
        figure(beard=bad)


@pytest.mark.parametrize("bad", [3, True, float("nan"), float("inf"), ["#111"], "", "brown", "#zzz", "#12345", "</g><script>"])
def test_a_beards_colour_must_be_a_colour(bad):
    with pytest.raises(ValueError, match=r"^beard_colour must be a hex colour or a screentone \(url\(#t1\)\), not "):
        figure(beard="short", beard_colour=bad)


@pytest.mark.parametrize("colour", ["#abc", "#7A6450", "url(#t1)"])
@pytest.mark.parametrize("yaw", [0, 90])
def test_a_beard_and_headphones_take_a_hex_colour_or_a_screentone(colour, yaw):
    svg = figure(beard="short", beard_colour=colour, headphones=colour, yaw=yaw)
    assert svg.count(f'fill="{colour}"') >= 2 and f'stroke="{colour}"' in svg


def test_brow_size_thickens_and_lengthens_the_brows_and_one_is_as_before():
    width = lambda svg: re.search(r'stroke-width="([\d.]+)"', svg).group(1)
    plain, heavy, light = (_brow_of(s) for s in (1, 2, .5))
    assert float(width(heavy)) == pytest.approx(3.6) and float(width(light)) == pytest.approx(.9)
    assert _span(heavy) > _span(plain) > _span(light)
    assert figure(brow_size=1) == figure() == figure(brow_size=1.0)


def _brow_of(size):
    from comicspec.figure import _brow
    return _brow({**DEF, "brow_size": size}, -1, 1, -9)


def _span(svg):
    xs = [float(v) for v in re.findall(r"[ML](-?[\d.]+) ", svg)]
    return max(xs) - min(xs)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), 0, .4, 2.5, True, "heavy"])
def test_brow_size_must_be_a_number_from_a_half_to_two(bad):
    with pytest.raises(ValueError, match=r"^brow_size must be a number from 0.5 to 2, not "):
        figure(brow_size=bad)


def test_freckles_are_dots_on_each_cheek_in_view_toned_from_the_skin():
    count = lambda **kw: figure(freckles=True, **kw).count('r="0.65"')
    assert count() == 14 and count(yaw=90) == 7 and count(yaw=180) == 0
    assert figure(freckles=True, skin="#8A5A3C") != figure(freckles=True)
    assert count(degrade=.5) == 0 and count(cutout="back") == 0


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), "yes", 1])
def test_freckles_must_be_true_or_false(bad):
    with pytest.raises(ValueError, match=r"^freckles must be true or false, not "):
        figure(freckles=bad)


@pytest.mark.parametrize("yaw", [-90, -45, 0, 45, 90, 180])
def test_headphones_are_a_band_and_the_cups_in_view(yaw):
    svg = figure(headphones=True, yaw=yaw)
    ET.fromstring(f"<svg>{svg}</svg>")
    band, cups = headphone_parts(yaw)
    assert len(cups) == (1 if abs(yaw) in (45, 90) else 2)   # the far cup of a turned head is hidden
    assert svg.count(f'fill="{HEADPHONES}"') == len(cups) and f'stroke="{HEADPHONES}"' in svg
    assert max(y for _, y in band) < 0 and min(y for _, y in band) < -R   # over the crown, from above the ears


def test_headphones_take_a_colour_and_sit_over_the_hair():
    front = head({**DEF, "headphones": "#C0453A", "hairstyle": "spiky"})[1]
    assert 'stroke="#C0453A"' in front and HEADPHONES not in front
    assert front.rindex(f'fill="{DEF["hair"]}"') < front.index('stroke="#C0453A"')


def test_a_cup_is_a_disc_in_profile_and_a_sliver_from_the_front():
    (_, _, side, _), = headphone_parts(90)[1]
    (_, _, front, _), _ = headphone_parts(0)[1]
    assert side > 3*front


def test_a_nodding_heads_cups_move_with_its_ears():
    assert headphone_parts(0, 25)[1][0][1] != headphone_parts(0)[1][0][1]


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), 1, "", ["#111"], "red", "#zzz", "</g><script>"])
@pytest.mark.parametrize("yaw", [0, 90])
def test_headphones_must_be_true_false_or_a_colour(bad, yaw):
    with pytest.raises(ValueError, match=r"^headphones must be true, false, a hex colour or a screentone \(url\(#t1\)\), not "):
        figure(headphones=bad, yaw=yaw)


def test_a_cardboard_back_wears_no_headphones():
    assert figure(cutout="back", headphones="#C0453A") == figure(cutout="back")


@pytest.mark.parametrize("yaw", [0, 60, -60, 90, 180])
@pytest.mark.parametrize("extra", [{}, {"pitch": 25}, {"hairstyle": "wavy"}, {"head": "square"}])
def test_the_drawn_head_holds_headphones(extra, yaw):
    q = {**DEF, "headphones": True, "yaw": yaw, **extra}
    outline = head_drawn(q)
    assert all(inside(pt, outline) for pt in _drawn_through("".join(head(q))))
    # the band is a stroke and the cups are ellipses, which `_drawn_through` doesn't read: take them from their parts
    band, cups = headphone_parts(yaw, pitched(q, yaw)[0])
    rim = [(x + rx*cs(a), y + ry*sn(a)) for x, y, rx, ry in cups for a in range(0, 360, 15)]
    assert len(band) > 20 and cups
    assert all(inside(pt, outline) and clearance(pt, outline) >= 2.3 - .15 for pt in band)   # half the band's outline
    assert all(inside(pt, outline) and clearance(pt, outline) >= .8 - .15 for pt in rim)     # half a cup's


def test_without_its_headphones_the_drawn_head_is_too_small_for_them():
    bare = head_drawn(DEF)
    band, cups = headphone_parts(0)
    assert not all(inside(pt, bare) for pt in band) and not inside((cups[0][0] - cups[0][2], cups[0][1]), bare)


def test_headphones_widen_what_a_camera_frames():
    plain, worn = (person_extent({"x": 310, "y": 330, **kw}) for kw in ({}, {"headphones": True}))
    assert worn[0] < plain[0] and worn[1] < plain[1] and worn[2] > plain[2]


@pytest.mark.parametrize("yaw", TURNED)
def test_a_stare_shows_the_iris_whole_inside_the_white(yaw):
    svg = face({**DEF, "eyes": "stare", "iris": "#4E8FD0"}, yaw)
    assert svg.count('fill="#4E8FD0"') == svg.count('fill="#fff" stroke=') >= 1
    wide = face({**DEF, "eyes": "wide", "iris": "#4E8FD0"}, yaw)
    assert "#4E8FD0" not in wide   # as before: a white and a dot


def test_a_stare_follows_the_gaze_and_degrades_to_a_dot():
    assert len({face({**DEF, "eyes": "stare", "gaze": g}, 0) for g in (None, "left", "right", "up", "down")}) == 5
    assert face({**DEF, "eyes": "stare", "degrade": .5}, 0) == face({**DEF, "eyes": "dot", "degrade": .5}, 0)


@pytest.mark.parametrize("key", ["beard", "beard_colour", "brow_size", "freckles", "headphones"])
def test_null_on_a_face_or_headphones_key_draws_its_default(key):
    assert figure(**{key: None}) == figure()


def test_a_cast_file_spells_the_beards_colour_either_way():
    svg = to_svg(_keyed(lambda s: s["cast"]["ana"].update(beard="short", beard_color="#7A6450", freckles=True,
                                                          headphones=True, brow_size=1.5, eyes="stare")))
    assert 'fill="#7A6450"' in svg

# ---------------- strip styles' palettes ----------------
from comicspec.palette import (CYBER_BANDS, CYBER_INK, MANGA_BANDS, MANGA_STROKE_WHITE, NOIR_BANDS, NOIR_RED, T1, T2, WHITE,  # noqa: E402
                               cyberpunk, manga_bw, noir, recoloured)


def _grey(v):
    return f"#{v:02X}{v:02X}{v:02X}"


def _either_side(edge):
    """Two greys whose luma falls just at or above `edge` and just below it."""
    hi = math.ceil(edge*255)
    return _grey(hi), _grey(hi - 1)


@pytest.mark.parametrize("palette, bands", [(manga_bw, MANGA_BANDS), (noir, NOIR_BANDS), (cyberpunk, CYBER_BANDS)])
def test_each_band_starts_at_its_edge(palette, bands):
    below = [to for _, to in bands[1:]] + [palette(INK, "fill")]
    for (edge, to), under in zip(bands, below):
        at, just_under = _either_side(edge)
        assert palette(at, "fill") == to and palette(just_under, "fill") == under


def test_manga_strokes_are_white_when_light_and_ink_otherwise():
    at, under = _either_side(MANGA_STROKE_WHITE)
    assert manga_bw(at, "stroke") == WHITE and manga_bw(under, "stroke") == INK
    assert manga_bw("#C0453A", "stroke") == INK and manga_bw("#C0453A", "fill") == T2


@pytest.mark.parametrize("c, tone", [("#3D4A5C", INK), ("#3A3A44", INK),   # Tom's jumper and trousers
                                     ("#6B3A22", INK), ("#2E3A6B", INK),   # Lucia's hair and skirt
                                     ("#6A4A2E", T2),                      # Tom's hair: "WHY IS MY HAIR *DOTS*?"
                                     ("#4E7A3A", T1), ("#F6DCC0", WHITE)])  # Lucia's iris, skin
def test_manga_prints_the_casts_dark_clothes_black_and_keeps_toms_hair_dots(c, tone):
    assert manga_bw(c, "fill") == tone


@pytest.mark.parametrize("c, red", [("#E0453A", True), ("#D8392E", True), ("#8A2A22", False),   # too dark
                                    ("#C9908A", False), ("#E89A2E", False), ("#3F7FA6", False)])   # too pale, orange, blue
def test_noir_keeps_strong_reds_as_its_one_accent(c, red):
    assert (noir(c, "fill") == NOIR_RED) == red


def test_noir_keeps_lamplight_warm_but_greys_other_yellows():
    from comicspec.street import LAMP, LIT, FRONTS
    assert noir(LIT, "fill") == LIT and noir(LAMP, "fill") == LAMP and noir(LIT.lower(), "fill") == LIT.lower()
    assert noir("#EFC66B", "fill") in {to for _, to in NOIR_BANDS} and "#EFC66B" in FRONTS   # a house painted yellow goes grey
    night = recoloured(street(night=True), noir)
    assert f'fill="{LIT}"' in night and f'fill="{LAMP}"' in night


def test_cyberpunk_keeps_neon_and_lamplight_and_draws_strong_reds_in_magenta():
    from comicspec.city import MAGENTA, NEONS
    from comicspec.street import LAMP, LIT
    for c in (*NEONS, LIT, LAMP):
        assert cyberpunk(c, "fill") == c and cyberpunk(c.lower(), "stroke") == c.lower()
    assert cyberpunk("#E0453A", "fill") == MAGENTA   # a strong red
    assert cyberpunk("#3F7FA6", "fill") in {to for _, to in CYBER_BANDS}   # any other colour goes to an indigo
    assert cyberpunk("#EFC66B", "fill") in {to for _, to in CYBER_BANDS}   # a yellow that is no lamp's
    assert cyberpunk(INK, "fill") == cyberpunk(INK, "stroke") == CYBER_INK != INK   # its line is a blue-black


@pytest.mark.parametrize("palette", [manga_bw, noir, cyberpunk])
def test_a_palette_maps_its_own_colours_to_themselves(palette):
    for c in {palette(_grey(v), attr) for v in range(0, 256, 5) for attr in ("fill", "stroke")} - {T1, T2}:
        for attr in ("fill", "stroke"):
            assert palette(palette(c, attr), attr) in (palette(c, attr), c)
    assert recoloured(recoloured(car(load="clutter"), palette), palette) == recoloured(car(load="clutter"), palette)


def test_recolouring_touches_only_hex_fills_and_strokes():
    svg = '<rect fill="url(#t2)" stroke="none" stroke-width="2"></rect><text fill="#fff">#C0453A</text>'
    assert recoloured(svg, manga_bw) == svg.replace('fill="#fff"', f'fill="{WHITE}"')


def test_an_ink_shape_takes_a_keyline_unless_its_colour_is_kept():
    shape = '<path d="M0 0" fill="#2B2F36" stroke="#1E1A16"></path>'
    assert recoloured(shape, manga_bw, WHITE) == f'<path d="M0 0" fill="{INK}" stroke="{WHITE}"></path>'
    assert recoloured(shape, manga_bw, WHITE, frozenset({"#2B2F36"})) == \
        f'<path d="M0 0" fill="{INK}" stroke="{INK}"></path>'
    assert recoloured(shape, manga_bw) == f'<path d="M0 0" fill="{INK}" stroke="{INK}"></path>'   # no keyline
    toned = '<path d="M0 0" fill="#C0453A" stroke="#1E1A16"></path>'
    assert recoloured(toned, manga_bw, WHITE) == f'<path d="M0 0" fill="{T2}" stroke="{INK}"></path>'


def test_a_limb_takes_its_fill_strokes_tone_and_a_keyline_when_both_are_ink():
    from comicspec.figure import limb
    toned = recoloured(limb((0, 0), 10, 20, 30, 30, 11, "#C0453A", INK)[0], manga_bw, WHITE)
    assert re.findall(r'stroke="([^"]+)"', toned) == [INK, T2]
    inked = recoloured(limb((0, 0), 10, 20, 30, 30, 11, "#2B2F36", INK)[0], manga_bw, WHITE)
    assert re.findall(r'stroke="([^"]+)"', inked) == [WHITE, INK]


def _hexes(svg):
    return set(re.findall(r'(?:fill|stroke)="(#[0-9A-Fa-f]{3,6})"', svg))


def _topped(**kw):
    """`_styled`'s spec with the figure's top in a colour nothing else draws."""
    spec = _styled(**kw)
    spec["cast"]["ana"]["top"] = "#A1B2C3"
    return spec


def test_a_manga_page_draws_its_art_in_ink_white_and_tone_and_keeps_its_lettering():
    colour, manga = to_svg(_topped()), to_svg(_topped(page="manga-bw"))
    assert "#A1B2C3" in colour and "#A1B2C3" not in manga   # the figure's top
    assert "url(#t1)" in manga and "url(#t2)" in manga and "HOLA." in manga
    assert len(_hexes(manga)) < len(_hexes(colour))


@pytest.mark.parametrize("kw", [{"page": "manga-bw"}, {"panel": "manga-bw"}, {"fig": "manga-bw"},
                                {"entry": "manga-bw"}, {"page": "noir", "fig": "manga-bw"}])
def test_a_figure_takes_the_most_specific_style(kw):
    assert "#A1B2C3" not in to_svg(_topped(**kw))


def test_a_figure_in_colour_keeps_its_colours_in_a_manga_panel():
    svg = to_svg(_topped(panel="manga-bw", fig="colour"))
    assert "#A1B2C3" in svg and "url(#t1)" in svg   # the figure in colour, the market in tone


def test_a_layer_and_an_inset_take_a_palette_style():
    assert to_svg(_layered({"set": {"z": 15, "style": "noir", "items": [TABLE]}}, {})) == \
        to_svg(_layered(None, {"under": [{**TABLE, "style": "noir"}]}))
    colour, manga = to_svg(_inset_spec({})), to_svg(_inset_spec({"style": "manga-bw"}))
    inset = lambda svg: svg[svg.index('url(#cp1)'):]
    assert inset(colour) != inset(manga) and colour[:colour.index('url(#cp1)')] == manga[:manga.index('url(#cp1)')]
    assert _hexes(inset(manga)) <= _hexes(inset(colour)) | {WHITE, INK}


def test_colour_and_grey_draw_as_before_with_no_palette():
    assert "url(#t" not in to_svg(_styled()) and "url(#t" not in to_svg(_styled(page="grey"))


def test_the_page_loads_fraunces_bold_italic_for_caption_emphasis():
    from comicspec.spec import FONTS_CSS
    assert "1,9..144,700" in FONTS_CSS   # without it a browser fakes the bold of *word* in a caption


# --- emanations ---

from comicspec import emanations as em  # noqa: E402


def test_emit_takes_a_kind_a_mapping_or_a_list_and_null_keeps_a_default():
    love = {"kind": "love", "colour": em.COLOURS["love"], "size": 1}
    assert em.emit_checked("love") == (love,)
    assert em.emit_checked({"kind": "love", "colour": None, "size": None}) == (love,)
    assert em.emit_checked(["gloom", {"kind": "love", "size": 1.5}])[1]["size"] == 1.5
    assert em.emit_checked(None) == em.emit_checked(False) == em.emit_checked([]) == ()


@pytest.mark.parametrize("v, msg", [
    ("joy", "kind must be one of gloom, love"), ({"kind": None}, "kind must be one of"), (3, "emit takes a kind"),
    (True, "emit takes a kind"), ({"kind": "love", "speed": 2}, "emit has no speed"),
    (["love", {"kind": "love"}], "emit names love more than once"),
    ({"kind": "love", "colour": "red"}, "love's colour must be a hex colour"),
    ({"kind": "love", "colour": True}, "love's colour must be a hex colour"),
    ({"kind": "love", "colour": float("nan")}, "love's colour must be a hex colour"),
])
def test_emit_refuses_what_it_cannot_draw(v, msg):
    with pytest.raises(ValueError, match=msg):
        em.emit_checked(v)


@pytest.mark.parametrize("size", [float("nan"), float("inf"), True, "big", .4, 2.5])
def test_emit_takes_only_a_finite_size_in_range(size):
    with pytest.raises(ValueError, match="love's size must be a number from 0.5 to 2"):
        em.emit_checked({"kind": "love", "size": size})


@pytest.mark.parametrize("kind", em.KINDS)
def test_each_kind_draws_round_a_person_in_its_colour(kind):
    plain, svg = figure(x=100, y=300), figure(x=100, y=300, emit=kind)
    assert svg != plain and em.COLOURS[kind] in svg and em.COLOURS[kind] not in plain


def test_peace_glows_behind_the_body_and_love_floats_over_the_head():
    svg = figure(top="#123456", emit=["peace", {"kind": "love", "colour": "#ABCDEF"}])
    assert svg.index(em.COLOURS["peace"]) < svg.index("#123456") < svg.index("#ABCDEF")


def test_an_emanation_scales_with_its_figure():
    assert figure(s=.5, emit="love") == figure(s=1.0, emit="love").replace("scale(1.0)", "scale(0.5)", 1)


def test_love_drifts_towards_the_side_the_head_faces():
    xs = lambda svg: [float(x) for x in re.findall(r'translate\((-?[\d.]+) -?[\d.]+\) rotate', svg)]
    right, left = xs(em.emanations(em.emit_checked("love"), 24, 24, 90)[1]), xs(em.emanations(em.emit_checked("love"), 24, 24, -90)[1])
    assert right == [-x for x in left] and sum(right) > 0


def test_emanations_fade_as_a_figure_degrades_and_a_portrait_has_none():
    assert em.COLOURS["love"] not in figure(emit="love", degrade=.5)
    from comicspec.figure import portrait
    assert portrait(emit="love") == portrait()


def test_a_cephalopod_and_an_ai_take_emit():
    assert em.COLOURS["love"] in cephalopod(emit="love") and em.COLOURS["love"] not in cephalopod()
    assert em.COLOURS["gloom"] in ai_figure(emit="gloom") and em.COLOURS["gloom"] not in ai_figure()
    with pytest.raises(ValueError, match="emit: kind must be one of"):
        ai_figure(emit="joy")
    with pytest.raises(ValueError, match="emit: kind must be one of"):
        cephalopod(emit="joy")


def test_a_mood_may_set_emit():
    assert "emit" in MOOD_KEYS
    posed = _pose({"ana": {"x": 0, "moods": {"smitten": {"emit": "love"}}}}, {"who": "ana", "mood": "smitten"})
    assert posed["emit"] == "love"


def test_the_glow_line_strokes_one_path_three_times():
    g = em.glow("M0 0 L10 0", "#F2C94C", 2)
    assert g.count('d="M0 0 L10 0"') == 3 and "filter" not in g


def test_music_takes_a_tune_sweet_by_default_and_no_other_kind_does():
    assert em.emit_checked("music")[0]["tune"] == "sweet"
    assert em.emit_checked({"kind": "music", "tune": None})[0]["tune"] == "sweet"
    assert "tune" not in em.emit_checked("love")[0]
    sweet, sour = (em.emanations(em.emit_checked({"kind": "music", "tune": t}), 24, 24)[1] for t in em.TUNES)
    assert sweet != sour and "<ellipse" in sweet and "<ellipse" not in sour   # round heads only when sweet


@pytest.mark.parametrize("v, msg", [
    ({"kind": "love", "tune": "sweet"}, "emit: tune is music's, not love's"),
    ({"kind": "music", "tune": "flat"}, "music's tune must be sweet or sour"),
    ({"kind": "music", "tune": True}, "music's tune must be sweet or sour"),
    ({"kind": "music", "tune": float("nan")}, "music's tune must be sweet or sour"),
    ({"kind": "music", "tune": 3}, "music's tune must be sweet or sour"),
])
def test_tune_is_musics_and_sweet_or_sour(v, msg):
    with pytest.raises(ValueError, match=msg):
        em.emit_checked(v)


def test_sparkle_is_drawn_behind_and_the_rest_over():
    for kind in em.KINDS:
        behind, over = em.emanations(em.emit_checked(kind), 24, 24)
        assert bool(behind) == (kind in ("peace", "sparkle")) and bool(over) == (kind not in ("peace", "sparkle"))


def test_sleep_and_music_trails_keep_apart():
    zeds = [(a, b) for a, b, _ in em.ZEDS]
    notes = [(a, b) for a, b, _, _ in em.NOTES]
    assert min(math.dist(z, n) for z in zeds for n in notes) > .6   # in head radii, glyph centres
    assert max(b for _, b in notes) > max(b for _, b in zeds)       # the notes leave below the Zs


def test_sleep_and_music_trail_off_the_side_the_head_faces():
    for kind in ("sleep", "music"):
        right, left = (em.emanations(em.emit_checked(kind), 24, 24, y)[1] for y in (90, -90))
        at = lambda svg: [float(x) for x in re.findall(r'translate\((-?[\d.]+)', svg) or re.findall(r'd="M(-?[\d.]+)', svg)]
        xr, xl = at(right), at(left)   # each note's place, or each Z's start
        assert min(xr) > 0 > max(xl)



# --- temperaments ---

from comicspec.figure import BROWS, SHADOW  # noqa: E402
from comicspec.ai import AI_EYES, AI_MOODS, AI_MOUTHS, mark, with_ai_mood  # noqa: E402


def test_every_brow_draws_differently():
    assert len({figure(brows=b) for b in BROWS}) == len(BROWS)


@pytest.mark.parametrize("yaw, raised", [(0, -1), (40, -1), (-40, 1)])
def test_a_sly_brow_is_raised_over_the_eye_nearer_the_reader(yaw, raised):
    from comicspec.figure import _brow
    arched = lambda k: "Q" in _brow({**DEF, "brows": "sly"}, k, 1, 0, H=yaw)
    assert arched(raised) and not arched(-raised)


def test_a_glinting_eye_has_a_point_of_light_and_a_lid_sloping_to_the_nose():
    svg = face({**DEF, "eyes": "glint", "mouth": "flat"}, 0)
    assert svg.count('fill="#fff"') == 2 and svg != face({**DEF, "eyes": "narrow", "mouth": "flat"}, 0)


def test_a_smirk_lifts_the_corner_the_head_turns_to():
    corner = lambda yaw: float(re.search(r'Q[-\d.]+ [-\d.]+ ([-\d.]+) [-\d.]+"', face({**DEF, "eyes": "closed", "mouth": "smirk"}, yaw)).group(1))
    assert corner(30) > 0 > corner(-30)


def test_shadow_lays_ink_over_the_upper_face_under_the_eyes():
    svg = figure(shadow=True, iris="#ABCDEF")
    dark = f'opacity="{SHADOW:.2f}"'
    assert dark in svg and dark not in figure(iris="#ABCDEF")
    assert svg.index(dark) < svg.index("#ABCDEF")   # the eyes are drawn over it
    assert dark not in figure(shadow=True, degrade=.5)   # it fades as the brows do
    assert dark in cephalopod(shadow=True) and dark not in cephalopod()


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), "yes", 1])
def test_shadow_is_true_or_false(bad):
    with pytest.raises(ValueError, match="shadow must be true, false or solid"):
        figure(shadow=bad)
    with pytest.raises(ValueError, match="shadow must be true, false or solid"):
        cephalopod(shadow=bad)


@pytest.mark.parametrize("mood", ["sinister", "smug", "menacing", "saintly"])
def test_each_temperament_is_a_mood_any_figure_can_take(mood):
    assert mood in MORE_MOODS and mood not in MOODS   # not drawn on a character sheet
    posed = _pose({"ana": {"x": 0}}, {"who": "ana", "mood": mood})
    assert {k: posed[k] for k in MORE_MOODS[mood]} == dict(MORE_MOODS[mood])
    assert figure(**posed) != figure(x=0) and cephalopod(**{k: v for k, v in posed.items() if k != "mood"}) != cephalopod()


def test_a_saintly_figure_glows_with_peace():
    assert MORE_MOODS["saintly"]["emit"] == "peace" and "shadow" in MOOD_KEYS


def test_every_ai_eye_and_mouth_draws_differently():
    assert len({mark("idle", "#4F7FD9", eyes=e) for e in AI_EYES}) == len(AI_EYES)
    assert len({mark("idle", "#4F7FD9", mouth=m) for m in (None, *AI_MOUTHS)}) == len(AI_MOUTHS) + 1
    assert mark("thinking", "#4F7FD9", mouth="grin") == mark("idle", "#4F7FD9", mouth="grin")   # over the state's


@pytest.mark.parametrize("key, bad, msg", [("eyes", "half", "eyes must be one of round, narrow"),
                                           ("eyes", True, "eyes must be one of"),
                                           ("mouth", "frown", "mouth must be grin or smirk"),
                                           ("mouth", float("nan"), "mouth must be grin or smirk"),
                                           ("mouth", 3, "mouth must be grin or smirk")])
def test_an_ais_eyes_and_mouth_are_its_own(key, bad, msg):
    with pytest.raises(ValueError, match=msg):
        ai_figure(**{key: bad})


def test_an_ais_mood_sits_between_its_cast_entry_and_the_panel():
    assert with_ai_mood("c", {"kind": "ai", "mood": "sinister"}, {}) == {"kind": "ai", **AI_MOODS["sinister"]}
    assert with_ai_mood("c", {"kind": "ai", "mood": "sinister"}, {"eyes": "round"})["eyes"] == "round"
    assert with_ai_mood("c", {"kind": "ai", "eyes": "closed", "mood": "menacing"}, {})["eyes"] == "narrow"
    assert with_ai_mood("c", {"kind": "ai", "mood": "smug"}, {"mood": "saintly"})["emit"] == "peace"
    posed = _pose({"c": {"kind": "ai", "mood": "menacing"}}, {"who": "c"})
    assert "mood" not in posed and ai_figure(**{k: v for k, v in posed.items() if k != "kind"}) != ai_figure()



def test_above_keeps_the_part_of_a_polygon_over_a_line():
    from comicspec.geometry import above
    square = [(0, 0), (10, 0), (10, 10), (0, 10)]
    assert above(square, -1) == []                                    # all of it below
    assert above(square, 20) == square                                # all of it above
    assert sorted(set(above(square, 4))) == [(0, 0), (0, 4), (10, 0), (10, 4)]
    assert {y for _, y in above(square, 10)} == {0, 10}               # a line through two corners


@pytest.mark.parametrize("bad", [float("nan"), True])
def test_a_cephalopods_shadow_is_true_or_false(bad):
    with pytest.raises(ValueError, match="shadow must be true, false or solid"):
        cephalopod(shadow=bad if bad is not True else 1)


# ---------------- unknown keys ----------------
from comicspec.keys import refuse_unknown
from comicspec.spec import lint as lint_spec

KEYED_SPEC = """page: {width: 600, tiers: [{h: 300, panels: [{w: 1}]}]}
cast:
  ana: {x: 250, y: 330, yaw: 30}
  olga: {kind: cephalopod, species: octopus, x: 420, y: 330}
  claudia: {kind: ai, x: 330, y: 200}
panels:
  - camera: [310, 250, 1]
    background: {type: plain, color: "#EEE"}
    figures: [{who: ana}, {who: olga}, {who: claudia}]
    over: [{type: chair, x: 300}]
    balloons: [{text: "Hola.", at: [0.3, 0.1], width: 100, speaker: ana}]
    captions: [{text: "Arriba.", at: top-right}]
"""


def _keyed(change):
    spec = yaml.safe_load(KEYED_SPEC)
    change(spec)
    return spec


def test_refuse_unknown_suggests_the_nearest_key_else_lists_or_points_to_the_docs():
    refuse_unknown("x", {"a": 1}, ("a", "b"))   # nothing unknown
    with pytest.raises(ValueError, match=r"^x has no eyse; did you mean eyes\?$"):
        refuse_unknown("x", {"eyse": 1}, ("eyes", "mouth"))
    with pytest.raises(ValueError, match=r"^x has no eyse, mouht; did you mean eyes for eyse, mouth for mouht\?$"):
        refuse_unknown("x", {"eyse": 1, "mouht": 1}, ("eyes", "mouth"))
    with pytest.raises(ValueError, match=r"^x has no wings: use eyes, mouth$"):
        refuse_unknown("x", {"wings": 1}, ("eyes", "mouth"))
    with pytest.raises(ValueError, match=r"^x has no wings: see docs/spec-format\.md#cast$"):
        refuse_unknown("x", {"wings": 1}, [f"k{i}" for i in range(20)], "cast")
    with pytest.raises(ValueError, match=r"^x has no 3: use a, b$"):   # a key YAML read as a number
        refuse_unknown("x", {3: 1}, {"b", "a"})


@pytest.mark.parametrize("change, msg", [
    (lambda s: s.update(titel="T"), r"^the spec has no titel; did you mean title\?"),
    (lambda s: s.update(zzz=1), r"^the spec has no zzz: use title, subtitle, lang, alt"),
    (lambda s: s["page"].update(widht=600), r"^page has no widht; did you mean width\?"),
    (lambda s: s["page"]["tiers"][0].update(dyy=4), r"^page: tier 1 has no dyy; did you mean dy\?"),
    (lambda s: s["page"]["tiers"][0]["panels"][0].update(slnat=4), r"^page: tier 1, panel 1 has no slnat; did you mean slant\?"),
    (lambda s: s["panels"][0].update(figurs=[]), r"^panel 1 has no figurs; did you mean figures\?"),
    (lambda s: s["panels"][0]["balloons"][0].update(speeker="ana"),
     r'^panel 1, balloon 1 "Hola\." has no speeker; did you mean speaker\?'),
    (lambda s: s["panels"][0]["balloons"][0].update(small=True), r'^panel 1, balloon 1 "Hola\." has no small: use text, at'),
    (lambda s: s["panels"][0]["captions"][0].update(itallic=False),
     r'^panel 1, caption 1 "Arriba\." has no itallic; did you mean italic\?'),
    (lambda s: s["panels"][0]["figures"][0].update(eyse="happy"), r"^panel 1, ana: a person has no eyse; did you mean eyes\?"),
    (lambda s: s["cast"]["ana"].update(eyse="happy"), r"^panel 1, ana: a person has no eyse; did you mean eyes\?"),
    (lambda s: s["panels"][0]["figures"][0].update(wings=2), r"^panel 1, ana: a person has no wings: see docs/spec-format\.md#cast$"),
    (lambda s: s["panels"][0]["figures"][1].update(armz={}), r"^panel 1, olga: a cephalopod has no armz; did you mean arms\?"),
    (lambda s: s["panels"][0]["figures"][2].update(mrak="#000"),
     r"^panel 1, claudia: an AI cast member has no mrak; did you mean mark\?"),
    (lambda s: s["panels"][0]["over"][0].update(colr="red"), r"^panel 1, chair has no colr; did you mean color\?"),
    (lambda s: s["panels"][0]["background"].update(colr="red"), r"^panel 1, plain has no colr; did you mean color\?"),
])
def test_an_unknown_key_is_refused_naming_where_it_is(change, msg):
    with pytest.raises(ValueError, match=msg):
        to_svg(_keyed(change))


def test_the_lint_refuses_an_unknown_key_as_render_does():
    with pytest.raises(ValueError, match=r"^panel 1 has no figurs"):
        lint_spec(_keyed(lambda s: s["panels"][0].update(figurs=[])))


def test_a_spec_may_name_its_schema():
    assert to_svg(_keyed(lambda s: s.update({"$schema": "schema/spec.schema.json"}))) == to_svg(_keyed(lambda s: None))


def test_a_key_refused_later_keeps_its_own_message():
    with pytest.raises(ValueError, match="a figure takes `style`"):
        to_svg(_keyed(lambda s: s["panels"][0]["figures"][0].update(saturate=0)))


# ---------------- colour and color ----------------
from comicspec.emanations import emit_checked
from comicspec.keys import colour_spelled
from comicspec.thinking import thinking_checked


def test_colour_spelled_renames_to_the_drawers_spelling_and_refuses_both():
    assert colour_spelled("x", {"colour": "red"}, ("color",)) == {"color": "red"}
    assert colour_spelled("x", {"color": "red"}, ("colour",)) == {"colour": "red"}
    assert colour_spelled("x", {"colors": ["red"]}, ("colours",)) == {"colours": ["red"]}
    assert colour_spelled("x", {"colour": "red"}, ("size",)) == {"colour": "red"}   # left for the key check
    with pytest.raises(ValueError, match=r"^x: colour and color are one key; give one of them$"):
        colour_spelled("x", {"colour": "red", "color": "blue"}, ("color",))


def _chair_spec(**chair):
    return _keyed(lambda s: s["panels"][0].update(over=[{"type": "chair", "x": 300, **chair}]))


@pytest.mark.parametrize("value", ["#C0453A", float("nan"), float("inf"), True, None])
def test_a_prop_takes_colour_as_it_takes_color(value):
    def drawn(**kw):
        try:
            return to_svg(_chair_spec(**kw))
        except (ValueError, TypeError) as e:
            return type(e), str(e)
    assert drawn(colour=value) == drawn(color=value)


@pytest.mark.parametrize("make", [
    lambda k: _keyed(lambda s: s["panels"][0].update(background={"type": "plain", k: "#223344"})),
    lambda k: _keyed(lambda s: s["panels"][0].update(background={"type": "street", f"{k}s": ["#AA3322", "#3355AA"]})),
    lambda k: _keyed(lambda s: s["cast"]["olga"].update(pattern="rorschach", **{f"pattern_{k}s": ["#AA3322"]})),
    lambda k: _keyed(lambda s: s["panels"][0]["figures"][1].update(pattern="rorschach", **{f"pattern_{k}s": ["#AA3322"]})),
])
def test_either_spelling_draws_the_same(make):
    assert to_svg(make("colour")) == to_svg(make("color"))


def test_a_panel_figures_colour_key_wins_over_its_cast_entrys_whatever_the_spelling():
    both = _keyed(lambda s: (s["cast"]["olga"].update(pattern="rorschach", pattern_colours=["#AA3322"]),
                             s["panels"][0]["figures"][1].update(pattern_colors=["#3355AA"])))
    one = _keyed(lambda s: s["cast"]["olga"].update(pattern="rorschach", pattern_colours=["#3355AA"]))
    assert to_svg(both) == to_svg(one)


def test_thinking_and_emit_take_color_too():
    assert thinking_checked({"color": "#112233"}) == thinking_checked({"colour": "#112233"})
    assert emit_checked({"kind": "love", "color": "#112233"}) == emit_checked({"kind": "love", "colour": "#112233"})


@pytest.mark.parametrize("change, msg", [
    (lambda s: s["panels"][0]["over"][0].update(color="red", colour="red"), r"^panel 1, chair: colour and color are one key"),
    (lambda s: s["panels"][0]["figures"][1].update(pattern_colours=[], pattern_colors=[]),
     r"^panel 1, olga: pattern_colours and pattern_colors are one key"),
    (lambda s: s["panels"][0]["figures"][0].update(thinking={"colour": "red", "color": "red"}),
     r"thinking: colour and color are one key"),
    (lambda s: s["panels"][0]["figures"][0].update(emit={"kind": "love", "colour": "red", "color": "red"}),
     r"emit: colour and color are one key"),
])
def test_both_spellings_together_are_refused(change, msg):
    with pytest.raises(ValueError, match=msg):
        to_svg(_keyed(change))


# ---------------- null keeps a true-or-false key's default ----------------
from comicspec.keys import null_default, null_kept, refuse_null
from comicspec.ai import ai_figure as _ai_figure


def test_null_kept_reads_null_on_a_true_or_false_key_as_its_default():
    assert null_kept({"blush": None, "hold": None, "x": 3}, {"blush": True, "hold": None, "x": 0}) == \
        {"blush": True, "hold": None, "x": 3}   # only a bool default is put back


def test_null_default_reads_null_on_any_key_with_a_default_as_that_default():
    assert null_default({"blush": None, "hold": None, "hair": None, "x": 3, "new": None},
                        {"blush": True, "hold": None, "hair": "#000", "x": 0}) == \
        {"blush": True, "hold": None, "hair": "#000", "x": 3, "new": None}


def test_refuse_null_names_the_item_and_the_keys():
    refuse_null("page", {"width": 600, "font": None}, ("width",))   # a null not listed is left to the render
    with pytest.raises(ValueError, match=r"^page: border, width can't be null; give it a value$"):
        refuse_null("page", {"width": None, "border": None}, ("width", "border", "gutter_x"))


@pytest.mark.parametrize("draw, key", [(figure, "pitch"), (figure, "legA"), (figure, "hair"), (figure, "skin"),
                                       (figure, "top"), (figure, "x"), (figure, "armA"), (cephalopod, "s"),
                                       (cephalopod, "tilt"), (cephalopod, "iris"), (cephalopod, "lc"),
                                       (_ai_figure, "s"), (_ai_figure, "mark"), (_ai_figure, "lc"), (_ai_figure, "eyes")])
def test_null_on_a_cast_members_key_draws_its_default(draw, key):
    assert draw(**{key: None}) == draw()


def test_a_panels_null_brings_back_the_default_hair_its_cast_entry_changed():
    dyed = _keyed(lambda s: s["cast"]["ana"].update(hair="#C33"))
    back = _keyed(lambda s: (s["cast"]["ana"].update(hair="#C33"), s["panels"][0]["figures"][0].update(hair=None)))
    assert to_svg(back) == to_svg(_keyed(lambda s: None)) != to_svg(dyed)


@pytest.mark.parametrize("change, msg", [
    (lambda s: s["page"].update(background=None), r"^page: background can't be null"),
    (lambda s: s["page"].update(border_width=None), r"^page: border_width can't be null"),
    (lambda s: s["page"]["tiers"][0]["panels"][0].update(w=None), r"^page: tier 1, panel 1: w can't be null"),
    (lambda s: s["panels"][0].update(figures=None), r"^panel 1: figures can't be null"),
    (lambda s: s["panels"][0]["balloons"][0].update(size=None), r"^panel 1, balloon 1 .Hola\..: size can't be null"),
    (lambda s: s["panels"][0]["captions"][0].update(fill=None), r"^panel 1, caption 1 .Arriba\..: fill can't be null"),
    (lambda s: s.update(cast=None), r"^the spec: cast can't be null"),
    (lambda s: s["panels"][0].update(inset={"at": "top-right", "camera": [300, 250, .5], "figures": None}),
     r"^panel 1 inset: figures can't be null"),
    (lambda s: s["panels"][0].update(background={"type": "beach", "sky": None}), r"^panel 1, beach: sky can't be null"),
    (lambda s: s["panels"][0]["over"].append({"type": "stall", "color": None}), r"^panel 1, stall: color can't be null"),
    (lambda s: s["panels"][0]["over"].append({"type": "clock", "hour": None}), r"^panel 1, clock: hour can't be null"),
    (lambda s: s["panels"][0]["over"].append({"type": "ticket", "rot": None}), r"^panel 1, ticket: rot can't be null"),
])
def test_a_null_the_render_cant_read_is_refused_by_item_and_key(change, msg):
    with pytest.raises(ValueError, match=msg):
        to_svg(_keyed(change))


def test_a_drawers_own_check_names_what_a_nulled_key_takes():
    with pytest.raises(ValueError, match="show must be one of"):
        to_svg(_keyed(lambda s: s["panels"][0]["over"].append({"type": "screen", "show": None})))


@pytest.mark.parametrize("draw, key", [(figure, "glasses"), (figure, "hivis"), (figure, "shadow"), (figure, "blush"),
                                       (cephalopod, "shadow"), (cephalopod, "blush"), (_ai_figure, "lashes")])
def test_null_on_a_true_or_false_key_draws_its_default(draw, key):
    assert draw(**{key: None}) == draw()


def test_a_panels_null_brings_back_the_default_its_cast_entry_turned_off():
    off = _keyed(lambda s: s["cast"]["ana"].update(blush=False))
    back = _keyed(lambda s: (s["cast"]["ana"].update(blush=False), s["panels"][0]["figures"][0].update(blush=None)))
    assert to_svg(back) == to_svg(_keyed(lambda s: None)) != to_svg(off)


@pytest.mark.parametrize("change", [
    lambda s: s["panels"][0]["over"].append({"type": "sign", "x": 200, "lines": ["SALIDA"], "post": None}),
    lambda s: s["panels"][0]["captions"][0].update(italic=None, fit=None),
    lambda s: s["page"]["tiers"][0]["panels"][0].update(border=None),
])
def test_null_on_a_props_captions_or_borders_true_or_false_key_keeps_its_default(change):
    def unset(s):   # the same spec with the null keys left out
        change(s)
        for d in (s["panels"][0]["over"][-1], s["panels"][0]["captions"][0], s["page"]["tiers"][0]["panels"][0]):
            for k in [k for k, v in d.items() if v is None]:
                del d[k]
    assert to_svg(_keyed(change)) == to_svg(_keyed(unset))


# ---------------- JSON Schema ----------------
from jsonschema import Draft202012Validator
from comicspec import schema as js
from comicspec.spec import _read

ROOT = Path(__file__).resolve().parent.parent
SPEC_SCHEMA, CAST_SCHEMA = js.build()


def test_the_schemas_are_valid_json_schema():
    Draft202012Validator.check_schema(SPEC_SCHEMA)
    Draft202012Validator.check_schema(CAST_SCHEMA)


def test_the_committed_schemas_are_the_built_ones():
    for name, built in (("spec", SPEC_SCHEMA), ("cast", CAST_SCHEMA)):
        committed = json.loads((ROOT / "schema" / f"{name}.schema.json").read_text())
        assert committed == built, f"schema/{name}.schema.json is stale: run comicspec schema -o schema"


def test_a_key_without_a_type_or_a_type_without_a_key_stops_the_build():
    with pytest.raises(ValueError, match=r"^schema: panel: untyped \['zoom'\], typed but not a key \[\]"):
        js.keyed("panel", ("camera", "zoom"), {"camera": js.CAMERA})
    with pytest.raises(ValueError, match=r"typed but not a key \['zoom'\]"):
        js.keyed("panel", ("camera",), {"camera": js.CAMERA, "zoom": js.NUM})


@pytest.mark.parametrize("path", sorted((ROOT / "specs").glob("*.yaml")), ids=lambda p: p.stem)
def test_every_spec_meets_the_schema(path):
    assert [e.message for e in Draft202012Validator(SPEC_SCHEMA).iter_errors(_read(path))] == []


@pytest.mark.parametrize("path", sorted((ROOT / "cast").glob("*.yaml")) + sorted((ROOT / "cast" / "public").glob("*.yaml")),
                         ids=lambda p: p.stem)
def test_every_cast_file_meets_the_schema(path):
    assert [e.message for e in Draft202012Validator(CAST_SCHEMA).iter_errors(_read(path))] == []


@pytest.mark.parametrize("size, taken", [(.99, False), (1, True), (1000, True), (1000.5, False)])
@pytest.mark.parametrize("place", ["balloon", "caption", "cast", "mobile balloon", "mobile caption"])
def test_the_schema_takes_the_lettering_sizes_a_render_takes(place, size, taken):
    spec = _one_panel_spec()
    mobile = {"tiers": spec["page"]["tiers"], "panels": {"1": {}}}
    sized = {"size": size}
    if place == "balloon":
        spec["panels"][0]["balloons"] = [{"text": "Hola.", **sized}]
    elif place == "caption":
        spec["panels"][0]["captions"][0].update(sized)
    elif place == "cast":
        spec["cast"] = {"ana": {"balloon": sized}}
    else:
        mobile["panels"]["1"] = {place.split()[1] + "s": [sized]}
        spec["mobile"] = mobile
    assert (not list(Draft202012Validator(SPEC_SCHEMA).iter_errors(spec))) == taken


def _schema_errors(change, schema=SPEC_SCHEMA):
    spec = yaml.safe_load(KEYED_SPEC)
    change(spec)
    return [(list(e.absolute_path), e.message) for e in Draft202012Validator(schema).iter_errors(spec)]


@pytest.mark.parametrize("change, path, msg", [
    (lambda s: s["panels"][0]["figures"][0].update(eyse="happy"), ["panels", 0, "figures", 0], "'eyse' was unexpected"),
    (lambda s: s["panels"][0]["figures"][0].update(armA=[30]), ["panels", 0, "figures", 0, "armA"], "is too short"),
    (lambda s: s["panels"][0]["figures"][0].update(eyes="hapy"), ["panels", 0, "figures", 0, "eyes"], "'hapy'"),
    (lambda s: s["cast"]["ana"].update(species="squid"), ["cast", "ana"], "'species' was unexpected"),
    (lambda s: s["cast"]["olga"].update(armA=[1, 2]), ["cast", "olga"], "'armA' was unexpected"),
    (lambda s: s["panels"][0].update(figurs=[]), ["panels", 0], "'figurs' was unexpected"),
    (lambda s: s["panels"][0]["over"][0].update(colr="red"), ["panels", 0, "over", 0], "'colr' was unexpected"),
    (lambda s: s["panels"][0]["over"][0].update(color="red", colour="red"), ["panels", 0, "over", 0], "should not be valid"),
    (lambda s: s["panels"][0]["balloons"][0].update(speeker="ana"), ["panels", 0, "balloons", 0], "'speeker' was unexpected"),
    (lambda s: s["page"].update(widht=1), ["page"], "'widht' was unexpected"),
])
def test_the_schema_flags_what_the_render_refuses(change, path, msg):
    assert any(p == path and msg in m for p, m in _schema_errors(change)), _schema_errors(change)


@pytest.mark.parametrize("change", [
    lambda s: s["panels"][0]["over"][0].update(colour="red"),         # either spelling
    lambda s: s["panels"][0]["figures"][0].update(blush=None),        # null keeps the default
    lambda s: s.update({"$schema": "schema/spec.schema.json"}),
    lambda s: s["cast"]["ana"].update({"from": "lucia"}),
    lambda s: s["cast"].update(maybe={"from": "octavia", "species": "squid"}),   # its kind is in the file
])
def test_the_schema_takes_what_the_render_takes(change):
    assert _schema_errors(change) == []


def test_comicspec_schema_writes_both_files(tmp_path):
    assert cli_main(["schema", "-o", str(tmp_path)]) == 0
    assert json.loads((tmp_path / "spec.schema.json").read_text()) == SPEC_SCHEMA
    assert json.loads((tmp_path / "cast.schema.json").read_text()) == CAST_SCHEMA



def _null_places():
    """Each key of each part of a spec and each kind of cast member, with where it sits in a small spec (and the
    spec it sits in, if not KEYED_SPEC), and whether the schema must agree with the render both ways or need only
    take what it draws (a panel figure is typed for every kind at once)."""
    from comicspec.spec import (PAGE_KEYS, PANEL_KEYS, BALLOON_KEYS, CAPTION_KEYS, TIER_PANEL_KEYS, TOP_KEYS,
                                INSET_KEYS, LAYER_KEYS, SCREEN_KEYS, FIGURE_KEYS, MOBILE_KEYS, MOBILE_PANEL_KEYS,
                                MOBILE_BALLOON_KEYS, MOBILE_CAPTION_KEYS, GROUP_KEYS, GROUP_PLACE_KEYS, SCATTER_KEYS)
    from comicspec.figure import PERSON_KEYS
    from comicspec.cephalopod import CEPH_KEYS
    from comicspec.ai import AI_KEYS
    extra = set(FIGURE_KEYS) - {"saturate"}
    inset = lambda s: s["panels"][0].setdefault("inset", {"at": "top-right", "camera": [300, 250, .5]})
    layer = lambda s: s["page"].setdefault("layers", {"l": {"z": 15, "items": [{"type": "chair", "x": 200}]}})
    screen = SCREEN_SPEC % ("{device: phone, who: claudia}", ROWS)
    def framing(s):
        s["panels"][0]["camera"] = {"frame": s["panels"][0]["figures"][0]["who"]}
        return s["panels"][0]["camera"]
    mobile = lambda s: s.setdefault("mobile", {"tiers": [{"h": 250, "panels": [{"w": 1}]}]})
    mobile_panel = lambda s: mobile(s).setdefault("panels", {1: {}})[1]
    mobile_balloon = lambda s: mobile_panel(s).setdefault("balloons", [{"width": 90}])[0]
    mobile_caption = lambda s: mobile_panel(s).setdefault("captions", [{"width": 90}])[0]
    group = lambda s: s["page"].setdefault("groups", {"g": {"items": [{"type": "chair", "x": 200}]}})["g"]
    def placement(s):
        group(s)
        s["panels"][0]["over"].append({"type": "group", "name": "g", "x": 10})
        return s["panels"][0]["over"][-1]
    def scatter(s):
        group(s)
        s["panels"][0]["over"].append({"type": "scatter", "name": "g", "count": 2, "inside": [0, 0, 90, 90]})
        return s["panels"][0]["over"][-1]
    places = [
        ("group", group, GROUP_KEYS, None, True),
        ("group placement", placement, set(GROUP_PLACE_KEYS) - {"type"}, None, True),
        ("scatter", scatter, set(SCATTER_KEYS) - {"type"}, None, True),
        ("spec", lambda s: s, set(TOP_KEYS) - {"page", "panels"}, None, True),
        ("page", lambda s: s["page"], set(PAGE_KEYS) - {"tiers"}, None, True),
        ("tier panel", lambda s: s["page"]["tiers"][0]["panels"][0], TIER_PANEL_KEYS, None, True),
        ("panel", lambda s: s["panels"][0], PANEL_KEYS, None, True),
        ("balloon", lambda s: s["panels"][0]["balloons"][0], set(BALLOON_KEYS) - {"text"}, None, True),
        ("caption", lambda s: s["panels"][0]["captions"][0], set(CAPTION_KEYS) - {"text"}, None, True),
        ("inset", lambda s: inset(s), INSET_KEYS, None, True),
        ("layer", lambda s: layer(s)["l"], LAYER_KEYS, None, True),
        ("screen", lambda s: s["panels"][0]["screen"], set(SCREEN_KEYS) - {"device", "who"}, screen, True),
        ("camera", framing, {"margin", "headroom", "zoom", "shot"}, None, True),
        ("mobile", mobile, set(MOBILE_KEYS), None, True),
        ("mobile panel", mobile_panel, MOBILE_PANEL_KEYS, None, True),
        ("mobile balloon", mobile_balloon, MOBILE_BALLOON_KEYS, None, True),
        ("mobile caption", mobile_caption, MOBILE_CAPTION_KEYS, None, True),
        ("person", lambda s: s["cast"]["ana"], PERSON_KEYS | extra, None, True),
        ("cephalopod", lambda s: s["cast"]["olga"], (CEPH_KEYS | extra) - {"screen", "pose", "legs", "kind"}, None, True),
        ("ai", lambda s: s["cast"]["claudia"], (AI_KEYS | extra) - {"moods", "pose", "legs", "kind"}, None, True),
        ("panel person", lambda s: s["panels"][0]["figures"][0], PERSON_KEYS | extra, None, False),
        ("panel cephalopod", lambda s: s["panels"][0]["figures"][1], CEPH_KEYS | extra, None, False),
        ("panel ai", lambda s: s["panels"][0]["figures"][2], AI_KEYS | extra, None, False),
    ]
    return [pytest.param(where, k, base, both, id=f"{name}.{k}") for name, where, keys, base, both in places
            for k in sorted(keys)]


def _rendered(where, key, base, value):
    """The spec rendered with `key` set to `value` where `where` points, or left out for `...`; None if refused."""
    spec = yaml.safe_load(base or KEYED_SPEC)
    d = where(spec)
    if value is ...:
        d.pop(key, None)
    else:
        d[key] = value
    try:
        return spec, _both(spec)
    except Exception:          # refused, or a crash: either way null isn't drawn
        return spec, None


def _both(spec):
    """The spec's SVG, and its mobile layout's after it where it has one."""
    return to_svg(spec) + (to_svg(spec, "mobile") if spec.get("mobile") is not None else "")


def _null_draws(where, key, base):
    """The spec with `key` set to null, and whether the render draws that null rightly: it renders, and no value
    in the drawing reads `None`."""
    _, unset = _rendered(where, key, base, ...)
    spec, nulled = _rendered(where, key, base, None)
    leaks = lambda svg: len(re.findall(r"\bNone\b", svg or ""))
    return spec, nulled is not None and leaks(nulled) == leaks(unset)


@pytest.mark.parametrize("where, key, base, both", _null_places())
def test_the_schema_takes_null_just_where_the_render_draws_it(where, key, base, both):
    spec, draws = _null_draws(where, key, base)
    takes = not list(Draft202012Validator(SPEC_SCHEMA).iter_errors(spec))
    assert takes == draws if both else takes or not draws


@pytest.mark.parametrize("table, name, key", [
    pytest.param(t, n, k, id=f"{n}.{k}") for t in ("PROPS", "BACKGROUNDS")
    for n, fn in getattr(__import__("comicspec.scenes", fromlist=[t]), t).items()
    for k in __import__("inspect").signature(fn).parameters])
def test_a_props_or_backgrounds_null_meets_the_schema_just_where_the_render_draws_it(table, name, key):
    """The drawer's annotation is its contract: where it admits no `None` (and the default isn't true or false), a
    null that happens to draw (`ticket.rot`, read as no turn) is still refused."""
    import inspect, types, typing
    p = inspect.signature(getattr(__import__("comicspec.scenes", fromlist=[table]), table)[name]).parameters[key]
    admits = isinstance(p.default, bool) or p.annotation in (object, type(None)) or (
        typing.get_origin(p.annotation) in (types.UnionType, typing.Union) and type(None) in typing.get_args(p.annotation))
    where = (lambda s: s["panels"][0].update(over=[{"type": name}]) or s["panels"][0]["over"][0]) if table == "PROPS" \
        else (lambda s: s["panels"][0].update(background={"type": name}) or s["panels"][0]["background"])
    spec, draws = _null_draws(where, key, None)
    assert (not list(Draft202012Validator(SPEC_SCHEMA).iter_errors(spec))) == (draws and admits)


def _every_null():
    """Every key of every part of a spec, cast member, prop and background, with where it sits and its base spec."""
    for p in _null_places():
        where, key, base, _ = p.values
        yield pytest.param(where, key, base, id=p.id)
    from comicspec.scenes import PROPS, BACKGROUNDS
    import inspect
    for table, slot in ((PROPS, "over"), (BACKGROUNDS, "background")):
        for name, fn in table.items():
            for key in inspect.signature(fn).parameters:
                where = (lambda s, n=name: s["panels"][0].update(over=[{"type": n}]) or s["panels"][0]["over"][0]) \
                    if slot == "over" else \
                    (lambda s, n=name: s["panels"][0].update(background={"type": n}) or s["panels"][0]["background"])
                yield pytest.param(where, key, None, id=f"{name}.{key}")


@pytest.mark.parametrize("where, key, base", list(_every_null()))
def test_no_null_draws_none_or_crashes_with_anything_but_a_value_error(where, key, base):
    _, unset = _rendered(where, key, base, ...)
    spec = yaml.safe_load(base or KEYED_SPEC)
    where(spec)[key] = None
    try:
        svg = _both(spec)
    except ValueError:
        return
    assert len(re.findall(r"\bNone\b", svg)) == len(re.findall(r"\bNone\b", unset or ""))


def test_null_resets_a_true_or_false_key_over_a_moods_value_too():
    worried = _pose({}, {"mood": "worried"})
    assert worried["sweat"] is True
    assert _pose({}, {"mood": "worried", "sweat": None})["sweat"] is False   # the renderer's default


# ---------------- gaze: reader ----------------
from comicspec.figure import gaze_shift  # noqa: E402


def test_gaze_reader_turns_the_pupils_against_the_heads_turn():
    assert gaze_shift("reader", 0) == (0, 0)
    assert gaze_shift("reader", 20)[0] < 0 < gaze_shift("reader", -20)[0]   # a head turned right looks back left
    assert abs(gaze_shift("reader", 20)[0]) < abs(gaze_shift("reader", 40)[0]) <= 1
    assert gaze_shift("reader", 60) == (-1, 0) == gaze_shift("left", 60) and gaze_shift("reader", -80) == (1, 0)


def test_gaze_reader_draws_as_no_gaze_facing_the_reader_and_as_a_side_glance_turned_away():
    assert figure(hyaw=0, gaze="reader") == figure(hyaw=0)
    assert figure(hyaw=60, gaze="reader") == figure(hyaw=60, gaze="left")
    assert figure(hyaw=-60, gaze="reader") == figure(hyaw=-60, gaze="right")
    assert figure(hyaw=30, gaze="reader") not in (figure(hyaw=30), figure(hyaw=30, gaze="left"))


def test_a_cephalopod_and_a_mood_take_gaze_reader():
    from comicspec.cephalopod import cephalopod
    assert cephalopod(species="squid", yaw=50, gaze="reader") == cephalopod(species="squid", yaw=50, gaze="left")
    assert cephalopod(species="squid", yaw=50, gaze="reader") != cephalopod(species="squid", yaw=50)


# ---------------- a figure's errors name the figure ----------------
_FIGURE_BASE = {"page": {"tiers": [{"h": 300, "panels": [{"w": 1}]}]},
                "cast": {"tom": {"line": "clean"}, "ink": {"kind": "cephalopod"}, "bot": {"kind": "ai", "device": "phone"}},
                "panels": [{"camera": [310, 230, 1], "figures": []}]}
_BAD_FIGURES = {"tom": {"line": "sketchy"}, "ink": {"expression": "wide"}, "bot": {"state": "sulking"}}


def _figure_spec(place: str, fig: dict) -> dict:
    spec = copy.deepcopy(_FIGURE_BASE)
    panel = spec["panels"][0]
    if place == "panel":
        panel["figures"] = [fig]
    elif place == "inset":
        panel["inset"] = {"at": "top-right", "w": .3, "h": .4, "camera": [310, 230, 1], "figures": [fig]}
    elif place == "layer":
        panel["layers"] = {"l": {"z": 15, "items": [fig]}}
    else:
        spec["page"]["layers"] = {"l": {"z": 15, "items": [fig]}}
    return spec


@pytest.mark.parametrize("place, where", [("panel", "panel 1"), ("inset", "panel 1 inset"), ("layer", "panel 1"),
                                          ("page layer", "panel 1")])
@pytest.mark.parametrize("who", _BAD_FIGURES)
def test_a_figures_error_names_its_panel_and_its_cast_member_once(place, where, who):
    with pytest.raises(ValueError) as e:
        to_svg(_figure_spec(place, {"who": who, **_BAD_FIGURES[who]}))
    msg = str(e.value)
    assert msg.startswith(f"{where}, {who}: ")
    assert msg.count(f"{who}:") == 1 and msg.count("panel 1") == 1
    assert msg.count("panel 1") == 1


def test_a_drawers_message_keeps_its_own_words_after_the_figures_name():
    with pytest.raises(ValueError, match=r"^panel 1, tom: line: no 'sketchy'; use one of clean, wobbly"):
        to_svg(_figure_spec("panel", {"who": "tom", "line": "sketchy"}))
    with pytest.raises(ValueError, match=r"^panel 1, bot: state must be one of idle, thinking"):
        to_svg(_figure_spec("panel", {"who": "bot", "state": "sulking"}))


@pytest.mark.parametrize("fig, tail", [({"who": "tom", "mood": "gloomy"}, "no mood 'gloomy'"),
                                       ({"who": "tom", "sketchy": 1}, "a person has no sketchy"),
                                       ({"who": "tom", "style": "sepia"}, "no style 'sepia'"),
                                       ({"who": "tom", "saturate": .5}, "a figure takes `style`"),
                                       ({"who": "tom", "recolour": "red"}, "recolour must be a mapping")])
def test_a_figure_error_found_before_it_is_drawn_names_the_figure_once(fig, tail):
    with pytest.raises(ValueError) as e:
        to_svg(_figure_spec("panel", fig))
    assert str(e.value).startswith("panel 1, tom: ") and tail in str(e.value)
    assert str(e.value).count("tom") == 1


def test_a_figure_with_no_who_is_named_a_figure():
    with pytest.raises(ValueError, match=r"^panel 1, a figure: "):
        to_svg(_figure_spec("panel", {"line": "sketchy"}))


@pytest.mark.parametrize("name, look, said", [
    ("tom", {"line": "sketchy"}, r"^tom: line: no 'sketchy'"),
    ("ink", {"kind": "cephalopod", "expression": "wide"}, r"^ink: a cephalopod has no expression"),
    ("bot", {"kind": "ai", "state": "sulking"}, r"^bot: state must be one of"),
    ("odd", {"kind": "robot"}, r"^odd: kind must be ai or cephalopod"),
    ("tom", {"card": {"pose": {"line": "zz"}}}, r"^tom: line: no 'zz'"),
    ("bot", {"kind": "ai", "card": {"pose": {"zz": 1}}}, r"^bot: an AI cast member has no zz"),
    ("tom", {"recolour": {"zz": "red"}}, r"^tom: recolour must be a mapping")])
def test_a_character_sheets_error_names_the_cast_file_alone(name, look, said):
    with pytest.raises(ValueError, match=said) as e:
        sheet_spec(name, look)
    assert "panel" not in str(e.value).split(":")[0] and str(e.value).count(name + ":") == 1
