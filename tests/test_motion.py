"""SMIL motion: motion.py's helpers, and every animation in every tracked strip and character sheet, checked
against WCAG 2.2.2's 5 s and against the still the PNG shows."""
import math
import re
from collections import Counter
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import yaml

from comicspec import load, motion, to_svg
from comicspec.cephalopod import cephalopod
from comicspec.figure import figure
from comicspec.sheet import sheet_spec
from comicspec.spec import _read
from comicspec.thinking import MOVES, thinking_checked

ROOT = Path(__file__).parent.parent
SVG = "{http://www.w3.org/2000/svg}"
NUMBERS = re.compile(r"[\s,]+")
SECONDS = re.compile(r"(\d+(?:\.\d+)?)s")
CLICK = re.compile(r"([\w-]+)\.click(?:\+(\d+(?:\.\d+)?)s)?")


def _numbers(v: str) -> list[float]:
    return [float(x) for x in NUMBERS.split(v.strip()) if x]


def _still_transform(kind: str, transform: str | None) -> list[float] | None:
    """The arguments of the element's own transform of this kind, the identity when it has none, or None when
    its transform isn't one function of that kind."""
    if transform is None:
        return {"translate": [0, 0], "rotate": [0], "scale": [1, 1]}[kind]
    m = re.fullmatch(rf"\s*{kind}\(([^)]*)\)\s*", transform)
    return _numbers(m.group(1)) if m else None


def _same(kind: str | None, a: list[float], b: list[float]) -> bool:
    """Equal values, a translate's missing y read as 0, a scale's as its x, and a rotate's centre ignored."""
    def full(v: list[float]) -> list[float]:
        match kind:
            case "translate":
                return (v + [0, 0])[:2]
            case "scale":
                return (v + v[:1])[:2]
            case "rotate":
                return v[:1]
        return v
    x, y = full(a), full(b)
    return len(x) == len(y) and all(math.isclose(p, q, abs_tol=1e-9) for p, q in zip(x, y))


def problems(svg: str) -> list[str]:
    """Every animation in an SVG that runs past 5 s, can't be timed, or whose first value isn't the still."""
    root = ET.fromstring(svg)
    parent = {child: el for el in root.iter() for child in el}
    ids = {el.get("id") for el in root.iter()}
    out = []
    for el in root.iter():
        tag = el.tag.removeprefix(SVG)
        if tag in ("set", "animateMotion", "animateColor"):
            out.append(f"<{tag}>: only <animate> and <animateTransform>, from motion.py")
            continue
        if tag not in ("animate", "animateTransform"):
            continue
        name = f'<{tag} {el.get("attributeName")}>'
        # a begin is an offset after the page loads, then, for a panel's replay, the same offset after a click on
        # an element the SVG holds
        first, *again = el.get("begin", "0s").split(";")
        times = [SECONDS.fullmatch(el.get("dur", "")), SECONDS.fullmatch(first)]
        clicks = [CLICK.fullmatch(b) for b in again]
        count = el.get("repeatCount", "1")
        if not all(times) or not count.isdigit() or el.get("repeatDur") or el.get("end"):
            out.append(f"{name}: no end in seconds (dur {el.get('dur')}, begin {el.get('begin')}, repeat {count})")
            continue
        dur, begin = (float(m.group(1)) for m in times if m)
        for b, m in zip(again, clicks):
            if m is None or m.group(1) not in ids or float(m.group(2) or 0) != begin:
                out.append(f"{name}: begin {b!r} isn't a click on an element here, at the load's offset {begin:g} s")
        if begin + dur*int(count) > motion.LIMIT:
            out.append(f"{name}: runs to {begin + dur*int(count):g} s, past {motion.LIMIT} s")
        values = el.get("values")
        first = values.split(";")[0] if values is not None else el.get("from")
        if first is None:
            out.append(f"{name}: no first value (from or values)")
            continue
        holder = parent[el]
        if tag == "animateTransform":
            kind = el.get("type", "translate")
            still = (_still_transform(kind, None) if el.get("additive") == "sum"
                     else _still_transform(kind, holder.get("transform")))
        else:
            kind = None
            attr = el.get("attributeName", "")
            drawn = holder.get(attr, "1" if attr == "opacity" else None)
            if attr in ("d", "filter"):   # a path's outline, a filter's url: the same text
                if first != drawn:
                    out.append(f"{name}: first value {first!r} isn't the still {drawn!r}")
                continue
            still = _numbers(drawn) if drawn is not None else None
        if still is None or not _same(kind, _numbers(first), still):
            out.append(f"{name}: first value {first!r} isn't the still {still!r}")
    return out


def _renders():
    for src in sorted((ROOT / "specs").glob("*.yaml")):
        spec = load(src)
        yield f"specs/{src.name}", to_svg(spec)
        if spec.get("mobile") is not None:
            yield f"specs/{src.name} (mobile)", to_svg(spec, "mobile")
    for src in sorted((ROOT / "cast").glob("*.yaml")):
        yield f"cast/{src.name} (sheet)", to_svg(sheet_spec(src.stem, _read(src) or {}))


RENDERS = list(_renders())


@pytest.mark.parametrize("name, svg", RENDERS, ids=[n for n, _ in RENDERS])
def test_every_animation_stops_within_5_s_and_starts_at_the_still(name, svg):
    assert problems(svg) == []


def test_some_tracked_render_animates():
    """The check above has something to check: rings, spinners, smoke and the foundry animate somewhere. No
    tracked strip draws an `orbit` or `stars` ring, so their moving dots and swell are checked only below."""
    found = "".join(svg for _, svg in RENDERS)
    for what in ('type="rotate"', 'attributeName="opacity"', 'type="translate"'):
        assert what in found


# What no tracked strip draws: the orbit and stars rings, on a person and a cephalopod, the AI's spinner, and the
# datacentre's smoke inside and out.
SCRATCH = """page: {width: 1200, tiers: [{h: 300, panels: [{w: 1}, {w: 1}, {w: 1}]}]}
cast:
  ana: {x: 200, y: 330, yaw: 20, thinking: {style: orbit}}
  bea: {x: 420, y: 330, yaw: -20, thinking: {style: stars, turns: 4}}
  olga: {kind: cephalopod, species: octopus, x: 310, y: 330, thinking: {style: fade, period: 1, turns: 5}}
  hal: {kind: ai, x: 310, y: 400, state: thinking}
panels:
  - {camera: [310, 250, 1], background: {type: datacentre, miasma: 1}, figures: [{who: ana}, {who: bea}]}
  - {camera: [310, 250, 1], background: {type: datacentre, view: outside, miasma: 1}, figures: [{who: olga}]}
  - {camera: [310, 250, 1], background: {type: foundry}, figures: [{who: hal}]}
"""


def test_every_kind_of_motion_stops_within_5_s_and_starts_at_the_still():
    svg = to_svg(yaml.safe_load(SCRATCH))
    for what in ('type="scale"', 'attributeName="cx"', 'attributeName="r"', 'type="rotate"', 'type="translate"',
                 'attributeName="opacity"'):
        assert what in svg
    assert problems(svg) == []


def _page(inner: str) -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg">{inner}</svg>'


def test_the_check_refuses_motion_past_5_s():
    six = _page('<g><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="2s" '
                'repeatCount="3"/></g>')
    assert problems(six) == ['<animateTransform transform>: runs to 6 s, past 5 s']
    late = _page('<circle opacity=".5"><animate attributeName="opacity" values=".5;1" begin="2s" dur="4s"/></circle>')
    assert "runs to 6 s" in problems(late)[0]
    endless = _page('<g><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="1s" '
                    'repeatCount="indefinite"/></g>')
    assert "no end" in problems(endless)[0]


def test_the_check_refuses_a_first_frame_that_isnt_the_still():
    moved = _page('<g><animateTransform attributeName="transform" type="translate" values="4 0;0 0" dur="1s"/></g>')
    assert "isn't the still" in problems(moved)[0]
    faded = _page('<circle opacity=".2"><animate attributeName="opacity" values=".8;.2" dur="1s"/></circle>')
    assert "isn't the still" in problems(faded)[0]
    scaled = _page('<path transform="scale(1.20)"><animateTransform attributeName="transform" type="scale" '
                   'values="1.35;1.20" dur="1s"/></path>')
    assert "isn't the still" in problems(scaled)[0]


def test_the_check_refuses_a_replay_on_a_missing_element_or_at_another_offset():
    missing = _page('<g><animateTransform attributeName="transform" type="rotate" from="0" to="360" '
                    'begin="0s;panel7.click" dur="1s"/></g>')
    assert "isn't a click on an element here" in problems(missing)[0]
    late = _page('<g id="panel1"><animate attributeName="opacity" values="1;0" begin="0.5s;panel1.click+1s" '
                 'dur="1s"/></g>')
    assert "at the load's offset 0.5 s" in problems(late)[0]


def test_the_check_passes_motion_that_starts_at_the_still():
    page = _page('<g transform="scale(1.35)"><animateTransform attributeName="transform" type="scale" '
                 'values="1.35;.6;1.35" dur="1s" repeatCount="5"/></g>'
                 '<circle cx="3.0" opacity=".80"><animate attributeName="cx" values="3.0;4" dur="1s"/>'
                 '<animate attributeName="opacity" values=".8;0" dur="1s"/></circle>'
                 '<g><animateTransform attributeName="transform" type="translate" values="0 0;4 -8;0 0" dur="4s" '
                 'fill="freeze"/></g>')
    assert problems(page) == []


def test_a_transform_is_written_in_one_order():
    assert (motion.transform("translate", ("0 0", "1.5 0", "0 0"), 4, hold=True)
            == '<animateTransform attributeName="transform" type="translate" values="0 0;1.5 0;0 0" dur="4s" '
               'fill="freeze"/>')
    assert (motion.animate("opacity", ("1", "0", ".5"), 1.2, 3, begin=.5, mode="discrete")
            == '<animate attributeName="opacity" values="1;0;.5" begin="0.5s" dur="1.2s" repeatCount="3" '
               'calcMode="discrete"/>')


def test_two_values_are_written_from_and_to():
    assert (motion.transform("rotate", ("0", "-360"), 1.2, 3)
            == '<animateTransform attributeName="transform" type="rotate" from="0" to="-360" dur="1.2s" '
               'repeatCount="3"/>')


def test_the_helper_refuses_motion_past_5_s_begin_included():
    assert motion.animate("opacity", ("1", "0"), 1, 5)   # 5 s exactly is allowed
    with pytest.raises(ValueError, match="runs past 5 s"):
        motion.animate("opacity", ("1", "0"), 1.2, 5)
    with pytest.raises(ValueError, match="runs past 5 s"):
        motion.transform("rotate", ("0", "360"), 4, begin=1.5)


@pytest.mark.parametrize("key, bad", [(k, v) for k in ("period", "begin")
                                      for v in (math.nan, math.inf, True, None, "1s", -1)])
def test_the_helper_refuses_a_bad_time(key, bad):
    with pytest.raises(ValueError, match=f"motion: {key}"):
        motion.animate("opacity", ("1", "0"), **{"period": 1, key: bad})


@pytest.mark.parametrize("bad", [0, 1.5, True, None, "2"])
def test_the_helper_refuses_a_bad_count(bad):
    with pytest.raises(ValueError, match="motion: count"):
        motion.animate("opacity", ("1", "0"), 1, bad)


def test_the_helper_refuses_bad_values_kinds_and_modes():
    with pytest.raises(ValueError, match="motion: values"):
        motion.animate("opacity", (), 1)
    with pytest.raises(ValueError, match="motion: values"):
        motion.animate("opacity", (1, 0), 1)
    with pytest.raises(ValueError, match="motion: a transform"):
        motion.transform("skewX", ("0", "10"), 1)
    with pytest.raises(ValueError, match="motion: mode"):
        motion.animate("opacity", ("1", "0"), 1, mode="spline")


def test_a_replay_starts_each_animation_on_a_click_at_its_own_offset():
    page = ('<g><animate attributeName="opacity" values="1;0" dur="1s"/>'
            '<animate attributeName="x" values="1;0" begin="0.5s" dur="1s"/></g>')
    assert motion.replay(page, "panel2") == (
        '<g><animate attributeName="opacity" values="1;0" begin="0s;panel2.click" dur="1s"/>'
        '<animate attributeName="x" values="1;0" begin="0.5s;panel2.click+0.5s" dur="1s"/></g>')
    assert motion.replay("<g></g>", "panel2") == "<g></g>"


def test_a_moving_panel_replays_on_a_click_and_a_still_one_takes_no_id():
    svg = to_svg(yaml.safe_load(SCRATCH))
    for i in range(3):
        assert f'id="panel{i}" cursor="pointer"' in svg
    assert svg.count('begin="0s;panel0.click"') > 0 and problems(svg) == []
    still = to_svg({"page": {"width": 400, "tiers": [{"h": 300, "panels": [{"w": 1}]}]},
                    "panels": [{"camera": [310, 250, 1], "background": {"type": "office"}}]})
    assert 'id="panel' not in still and "begin=" not in still


def test_the_mobile_copy_replays_on_its_own_panels():
    svg = to_svg(load(ROOT / "specs" / "cargando.yaml"), "mobile")
    begins = set(re.findall(r'begin="([^"]+)"', svg))
    assert begins and all(re.fullmatch(r"0s;mpanel\d\.click", b) for b in begins)   # no hyphen: browsers miss one
    assert problems(svg) == []


def test_a_value_is_escaped():
    assert 'values="a&amp;b;&quot;c;d"' in motion.animate("x", ("a&b", '"c', "d"), 1)


def test_an_additive_transform_says_so():
    assert (motion.transform("rotate", ("0 0 22", "6 0 22", "0 0 22"), 3.6, add=True)
            == '<animateTransform attributeName="transform" type="rotate" additive="sum" values="0 0 22;6 0 22;0 0 22" '
               'dur="3.6s"/>')


# ---------------- tween ----------------
A = '<g><ellipse cx="1" cy="2" rx="3"></ellipse><path d="M1 2 L3 4" fill="none" /><circle r="1"/></g>'


def test_tween_animates_what_differs_and_keeps_the_rest_as_written():
    b = A.replace('cx="1"', 'cx="1.5"').replace("L3 4", "L3 5").replace('r="1"', 'r="2"')
    out = motion.tween([A, b, A], 4, attrs=("cx", "cy", "d", "r"))
    assert out == ('<g><ellipse cx="1" cy="2" rx="3"><animate attributeName="cx" values="1;1.5;1" dur="4s"/></ellipse>'
                   '<path d="M1 2 L3 4" fill="none"><animate attributeName="d" values="M1 2 L3 4;M1 2 L3 5;M1 2 L3 4" '
                   'dur="4s"/></path><circle r="1"><animate attributeName="r" values="1;2;1" dur="4s"/></circle></g>')
    assert problems(_page(out)) == []


def test_tween_of_frames_that_dont_differ_is_the_first_as_it_is():
    assert motion.tween([A], 4) == A and motion.tween([A, A, A], 4) == A


@pytest.mark.parametrize("other", [A.replace('rx="3"', 'rx="4"'), A.replace("<circle", "<rect"), A + "<g></g>",
                                   A.replace("</g>", "x</g>"), A.replace('r="1"', 'r="2"')])
def test_tween_refuses_frames_that_differ_in_more_than_its_attributes(other):
    with pytest.raises(ValueError, match="motion: tween"):
        motion.tween([A, other], 4)


def test_tween_refuses_no_frames_and_motion_past_5_s():
    with pytest.raises(ValueError, match="motion: tween needs"):
        motion.tween([], 4)
    with pytest.raises(ValueError, match="runs past 5 s"):
        motion.tween([A, A.replace('cx="1"', 'cx="2"')], 6)


# ---------------- thinking moves ----------------
def test_move_names_its_moves_in_one_order():
    assert thinking_checked({"move": True})["move"] == MOVES
    assert thinking_checked({"move": ["tilt", "eyes", "tilt"]})["move"] == ("eyes", "tilt")
    for none in (False, None, []):
        assert thinking_checked({"move": none})["move"] == ()
    assert thinking_checked(True)["move"] == ()


@pytest.mark.parametrize("bad", [math.nan, math.inf, 1, "eyes", ["wink"], [["eyes"]], {"eyes": True}])
def test_move_refuses_what_isnt_a_list_of_moves(bad):
    with pytest.raises(ValueError, match="thinking: move must be true, false or a list of eyes, tap, tilt"):
        thinking_checked({"move": bad})


def _opened(svg: str) -> bytes:
    """An SVG without its animations, each bare <g> opened into its children: what a still draws."""
    root = ET.fromstring(svg)
    def walk(el: ET.Element) -> None:
        kids: list[ET.Element] = []
        for ch in list(el):
            walk(ch)
            tag = ch.tag.removeprefix(SVG)
            if tag in ("animate", "animateTransform"):
                continue
            kids.extend(list(ch) if tag == "g" and not ch.attrib else [ch])
        for ch in list(el):
            el.remove(ch)
        el.extend(kids)
        el.text = (el.text or "").strip() or None
        for k in kids:
            k.tail = (k.tail or "").strip() or None
    walk(root)
    return ET.tostring(root)


PEOPLE = {"desk": {"yaw": 40, "armA": [40, 60]}, "chin": {"yaw": 40, "armA": [160, 140]},
          "phone": {"yaw": -40, "hold": ["phone", "B"], "armB": [-20, -100]}, "front": {"yaw": 0, "gaze": "left"},
          "sparkle": {"yaw": 30, "eyes": "sparkle"}}


def _person(move, **pose):
    return figure(**pose, thinking={"move": move, "style": "orbit"})


@pytest.mark.parametrize("pose", PEOPLE.values(), ids=PEOPLE.keys())
def test_a_moving_thinker_still_draws_as_without_move_and_moves_within_5_s(pose):
    moving = _person(True, **pose)
    assert moving != _person(False, **pose)
    assert _opened(_page(moving)) == _opened(_page(_person(False, **pose)))
    assert problems(_page(moving)) == []


@pytest.mark.parametrize("species", ["octopus", "squid", "cuttlefish"])
def test_a_moving_cephalopod_still_draws_as_without_move_and_moves_within_5_s(species):
    def drawn(move):
        return cephalopod(species=species, yaw=20, hold=["mug", 2], thinking={"style": "stars", "move": move})
    assert drawn(True) != drawn(False)
    assert _opened(_page(drawn(True))) == _opened(_page(drawn(False)))
    assert problems(_page(drawn(True))) == []


def _taps(svg: str) -> list[str]:
    """Each tap's turn: the rotate in a bare <g>, its values."""
    return re.findall(r'<g><.*?type="rotate" values="([^"]+)"', svg)


def _added(move, **pose) -> list[str]:
    """The animations `move` adds to a thinker, past the ring's own."""
    def found(svg: str) -> Counter[str]:
        return Counter(re.findall(r"<animate(?:Transform)? [^>]*/>", svg))
    return list((found(_person(move, **pose)) - found(_person(False, **pose))).elements())


def test_each_move_moves_its_own_part():
    eyes = _added(["eyes"], yaw=40)
    assert eyes and all(re.match(r'<animate attributeName="c[xy]" values="[^"]+" dur="3.6s"/>', a) for a in eyes)
    tilt = _added(["tilt"], yaw=40)
    assert tilt == ['<animateTransform attributeName="transform" type="rotate" additive="sum" '
                    'values="0 0 22.0;6 0 22.0;0 0 22.0" dur="3.6s"/>']*2   # the head is drawn twice, its back behind
    assert 'values="0 0 22.0;-6 0 22.0;0 0 22.0"' in _added(["tilt"], yaw=-40)[0]   # towards the side it faces
    (tap,) = _added(["tap"], yaw=40, armA=[40, 60])
    assert 'type="rotate" values="0 ' in tap and "additive" not in tap


def test_a_tap_lifts_the_near_hand_once_a_turn():
    (values,) = _taps(_person(["tap"], yaw=40, armA=[40, 60]))
    shoulder = "-14.2 -66.0"   # arm A's, facing right
    assert values == f"0 {shoulder};-5 {shoulder};0 {shoulder};0 {shoulder}"
    assert 'dur="1.2s" repeatCount="3"' in _person(["tap"], yaw=40, armA=[40, 60])


def test_a_tap_falls_back_to_the_far_arm_when_the_near_hand_is_at_the_face_or_busy():
    far = "18.0 -66.0"   # arm B's shoulder, facing right
    for pose in ({"armA": [160, 140]}, {"hold": ["mug", "A"]}, {"pocket": "A"}):
        (values,) = _taps(_person(["tap"], yaw=40, **pose))
        assert values.startswith(f"0 {far};"), pose


def test_no_tap_when_both_hands_are_busy():
    for pose in ({"hold": ["mug", "both"]}, {"hold": [["mug", "A"], ["phone", "B"]]}, {"pocket": "both"}):
        assert _taps(_person(["tap"], yaw=40, **pose)) == [], pose


def test_eyes_that_cant_look_dont_move():
    for eyes in ("closed", "happy", "dot"):
        assert _added(["eyes"], yaw=20, eyes=eyes) == []


def test_a_cephalopods_nearest_free_arm_taps():
    from comicspec.cephalopod import CEPH_DEF, _arms, ceph_checked
    arms = sorted(_arms(ceph_checked({**CEPH_DEF, "species": "octopus", "yaw": 20})), key=lambda a: a["z"])
    nearest, next_one = arms[-1], arms[-2]
    def tapped(**kw):
        (values,) = _taps(cephalopod(species="octopus", yaw=20, thinking={"move": ["tap"]}, **kw))
        return values.split(";")[0]
    root = lambda a: f"0 {a['pts'][0][0]:.1f} {a['pts'][0][1]:.1f}"
    assert tapped() == root(nearest)
    assert tapped(hold=["mug", nearest["k"]]) == root(next_one)


def test_moving_thinkers_in_a_spec_stop_within_5_s():
    svg = to_svg(yaml.safe_load(SCRATCH.replace("thinking: {style: orbit}", "thinking: {style: orbit, move: true}")
                                .replace("thinking: {style: stars, turns: 4}", "thinking: {style: stars, turns: 4, move: [tap, tilt]}")
                                .replace("thinking: {style: fade, period: 1, turns: 5}", "thinking: {style: fade, period: 1, turns: 5, move: true}")))
    assert svg.count('additive="sum"') >= 3
    assert problems(svg) == []
