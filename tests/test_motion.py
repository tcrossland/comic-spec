"""SMIL motion: motion.py's helpers, and every animation in every tracked strip and character sheet, checked
against WCAG 2.2.2's 5 s and against the still the PNG shows."""
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import yaml

from comicspec import load, motion, to_svg
from comicspec.sheet import sheet_spec
from comicspec.spec import _read

ROOT = Path(__file__).parent.parent
SVG = "{http://www.w3.org/2000/svg}"
NUMBERS = re.compile(r"[\s,]+")
SECONDS = re.compile(r"(\d+(?:\.\d+)?)s")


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
    out = []
    for el in root.iter():
        tag = el.tag.removeprefix(SVG)
        if tag in ("set", "animateMotion", "animateColor"):
            out.append(f"<{tag}>: only <animate> and <animateTransform>, from motion.py")
            continue
        if tag not in ("animate", "animateTransform"):
            continue
        name = f'<{tag} {el.get("attributeName")}>'
        times = [SECONDS.fullmatch(el.get(k, d)) for k, d in (("dur", ""), ("begin", "0s"))]
        count = el.get("repeatCount", "1")
        if not all(times) or not count.isdigit() or el.get("repeatDur") or el.get("end"):
            out.append(f"{name}: no end in seconds (dur {el.get('dur')}, begin {el.get('begin')}, repeat {count})")
            continue
        dur, begin = (float(m.group(1)) for m in times if m)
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


def test_a_value_is_escaped():
    assert 'values="a&amp;b;&quot;c;d"' in motion.animate("x", ("a&b", '"c', "d"), 1)
