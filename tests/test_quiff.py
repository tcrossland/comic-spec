"""`hairstyle: quiff`: short hair with one tuft swept up over the forehead."""
import pytest

import re

from comicspec.figure import DEF, FRINGE, HAIR, INK, R, QUIFF, RH, checked, extent, figure, grounded, head_drawn, quiff

BASE = {"x": 300, "y": 330}


def drawn(**keys):
    return figure(**{**BASE, **keys})


def test_a_quiff_is_short_hair_with_a_tuft_added():
    short, tuft = drawn(hairstyle="short"), drawn(hairstyle="quiff")
    assert tuft != short and len(tuft) > len(short)
    assert tuft.count("<path") == short.count("<path") + 2   # its fill, and its two inked curves


@pytest.mark.parametrize("H", [-90, -45, 0, 45, 90, 150])
def test_the_tuft_stands_above_the_cap_on_the_side_the_head_faces(H):
    front, _, tip, _, back = quiff(H)
    assert (tip[0]**2 + tip[1]**2)**.5 == pytest.approx(RH*(1 + QUIFF))
    assert tip[1] < front[1] and tip[1] < back[1]            # the tip is the highest of the three
    if abs(H) >= 45:
        assert (front[0] > back[0]) == (H > 0)               # its front root towards the face


def test_a_quiff_mirrors_with_the_heads_turn():
    left, right = quiff(-60), quiff(60)
    assert [c for x, y in left for c in (-x, y)] == pytest.approx([c for pt in right for c in pt])


def test_a_quiffs_tip_is_in_the_heads_outline_and_its_extent():
    q = {**BASE, "hairstyle": "quiff", "yaw": 50, "hyaw": 50}
    def top(keys): return min(y for _, y in head_drawn(grounded(checked({**DEF, **keys}))))
    assert top(q) < top({**q, "hairstyle": "short"}) - .3*RH
    assert extent(q)[1] == pytest.approx(extent({**q, "hairstyle": "short"})[1] - (HAIR["quiff"][0] - 2))


def test_a_degraded_quiff_shrinks_back_into_the_head():
    whole, half, gone = (drawn(hairstyle="quiff", degrade=d) for d in (0, .2, .6))
    plain = drawn(hairstyle="short", degrade=.6)
    assert whole != half and gone.count("<path") == plain.count("<path")


def test_no_ink_crosses_a_quiffs_foot():
    """The tuft is filled as a closed shape with no stroke, and inked as an open one: two curves, no closing line."""
    short, tuft = drawn(hairstyle="short", hair="#E3B04B"), drawn(hairstyle="quiff", hair="#E3B04B")
    new = [m for m in re.findall(r'<path d="([^"]+)"([^>]*)>', tuft) if f'd="{m[0]}"' not in short]
    (fill_d, fill), (ink_d, ink) = new
    assert fill_d == ink_d + "Z" and 'stroke="none"' in fill and 'fill="#E3B04B"' in fill
    assert f'stroke="{INK}"' in ink and 'fill="none"' in ink and not ink_d.endswith("Z")


# ---- the edges of a head's hair, which a light colour shows up ----

def cap_arcs(svg):
    """The (start, end) angles, in degrees, of each arc of radius RH inked round the hair cap."""
    import math
    out = []
    for d in re.findall(r'<path d="(M[^"]* A[^"]*)" fill="none"', svg):
        for x1, y1, x2, y2 in re.findall(rf"M(-?[\d.]+) (-?[\d.]+) A{RH:.1f} {RH:.1f} 0 0 0 (-?[\d.]+) (-?[\d.]+)", d):
            out.append(tuple(round(math.degrees(math.atan2(-float(y), float(x)))) for x, y in ((x1, y1), (x2, y2))))
    return out


@pytest.mark.parametrize("yaw", [-60, -40, 0, 40, 60])
def test_a_caps_edge_is_inked_from_hairline_to_hairline(yaw):
    for line in ("clean", "ligne-claire", "hatched"):
        (a, b), = cap_arcs(drawn(yaw=yaw, hyaw=yaw, line=line))
        assert a < 20 and b > 160 and a + b == pytest.approx(180, abs=1)     # the whole cap, either way the head turns
    assert sorted(cap_arcs(drawn(yaw=180, hyaw=180))) == [(20, 80), (60, 120)]   # the back of a head keeps its crown arc


def fringe_clip(svg):
    """The shapes a clear-line fringe's clip is made of: the head's circle first, then each side's hair left out."""
    clips = re.findall(r'<clipPath id="fr\w+i"><path d="([^"]+)" clip-rule="evenodd">', svg)
    if not clips:
        return None
    (d,), = [clips]
    return [s for s in d.split("Z") if s.strip()]


@pytest.mark.parametrize("yaw, sides", [(-90, 1), (-40, 1), (0, 2), (40, 1), (90, 1)])
def test_a_fringes_ink_stays_off_the_side_hair_below_the_cap(yaw, sides):
    """Where the cap's edge or a lock crosses the side hair it is hair on hair: the fringe's clip leaves the side
    hair out, from just above the cap's edge down."""
    shapes = fringe_clip(drawn(yaw=yaw, hyaw=yaw))
    assert shapes[0].count("A") == 2 and len(shapes) == 1 + sides            # the head's circle, and each side in view
    for side in shapes[1:]:
        pts = [(float(x), float(y)) for x, y in re.findall(r"(-?[\d.]+) (-?[\d.]+)", side)]
        assert max(y for _, y in pts) == pytest.approx(.5*RH, abs=.1)         # down to where the side hair ends
        top = min(y for _, y in pts)
        assert top == pytest.approx(-.34*R - FRINGE - 1, abs=.1)              # from clear of the ink on the cap's edge
        assert all(x*x + y*y <= (RH + .1)**2 for x, y in pts)                 # and inside the head


def test_only_a_head_that_shows_its_face_has_the_clip_and_only_its_ink_takes_it():
    assert fringe_clip(drawn(yaw=180, hyaw=180)) is None
    ink, fill = re.findall(r'<path d="[^"]+" fill="[^"]+" stroke="([^"]+)"[^>]*?( clip-path="url\(#fr\w+i\)")?></path>',
                           re.search(r'<g clip-path="url\(#fr\w+\)">(.*?)</g>', drawn())[1])
    assert ink == (INK, ink[1]) and ink[1] and fill[1] == ""                  # the fill is drawn whole, over the seam


# ---- the clear line's eyes, and a page's head clips ----

def test_the_clear_line_draws_dot_eyes_unless_the_figure_names_its_own():
    dots = drawn(line="ligne-claire")
    assert dots == drawn(line="ligne-claire", eyes="dot") != drawn(line="ligne-claire", eyes="open")
    assert drawn(line="ligne-claire", eyes=None) == drawn(line="ligne-claire", eyes="open")   # null is the default eye, as on any key
    assert drawn(line="ligne-claire", eyes=("open", "closed")) != dots
    for line in ("clean", "wobbly", "hatched"):
        assert drawn(line=line) == drawn(line=line, eyes="open")            # the other lines keep the open eye


def test_a_page_defines_each_heads_clips_once():
    import yaml
    from comicspec import to_html, to_svg
    spec = yaml.safe_load("""
page: {width: 600, tiers: [{h: 300, panels: [{w: .5}, {w: .5}]}]}
mobile: {tiers: [{h: 300, panels: [{w: 1}]}, {h: 300, panels: [{w: 1}]}]}
panels:
  - {camera: [310, 230, 1], figures: [{x: 250, y: 330}, {x: 350, y: 330}, {x: 300, y: 330, shadow: solid, light: left}]}
  - {camera: [310, 230, 1], figures: [{x: 250, y: 330}, {x: 300, y: 330, yaw: 40, hyaw: 40}]}
""")
    svg = to_svg(spec)
    ids = re.findall(r'<clipPath id="((?:fr|sh)\w+)"', svg)
    assert len(ids) == len(set(ids)) and len([i for i in ids if i.startswith("fr")]) == 4   # two heads' worth, of five drawn
    assert svg.count('<g clip-path="url(#fr') == 5                           # and every head still uses one
    assert all(f'id="{use}"' in svg for use in re.findall(r'url\(#((?:fr|sh)\w+)\)', svg))
    page_ids = re.findall(r'\sid="([^"]+)"', to_html(spec))
    assert len(page_ids) == len(set(page_ids))                               # nor twice across the two layouts


# ---- found in review ----

@pytest.mark.parametrize("pitch, large", [(-40, 0), (0, 0), (20, 0), (30, 1), (40, 1)])
def test_a_cap_that_reaches_past_the_heads_middle_is_outlined_the_long_way_round(pitch, large):
    """A head pitched down shows more than half its circle as hair: the outline's arc must say so, or SVG draws
    the short arc of another circle across the hair."""
    (x0, y0, flag, x1, y1), = re.findall(
        r'<path d="M([-\d.]+) ([-\d.]+) A25\.7 25\.7 0 ([01]) 0 ([-\d.]+) ([-\d.]+)" fill="none"[^>]*stroke-width="1.9"',
        drawn(pitch=pitch))
    assert int(flag) == large == (float(y0) > 0) and float(y0) == pytest.approx(float(y1), abs=.11)
    assert float(x0) == pytest.approx(-float(x1), abs=.11)


def test_in_a_spec_null_eyes_are_the_open_eye_and_no_eyes_the_lines_own():
    import yaml
    from comicspec import to_svg
    def page(eyes):
        return to_svg(yaml.safe_load(f"""
page: {{width: 300, tiers: [{{h: 300, panels: [{{w: 1}}]}}]}}
cast: {{a: {{x: 300, y: 330, mood: sinister}}}}
panels:
  - {{camera: [310, 230, 1], line: ligne-claire, figures: [{{who: a{eyes}}}]}}
"""))
    assert page(", eyes: null") == page(", eyes: open") != page("")
    assert page("") != page(", eyes: dot")   # the mood's eyes win over the line's


def test_the_strips_page_repeats_no_id():
    from pathlib import Path
    html = (Path(__file__).parent.parent / "examples" / "el-estilo-de.html").read_text()
    ids = re.findall(r'\sid="([^"]+)"', html)
    assert len(ids) == len(set(ids)), sorted({i for i in ids if ids.count(i) > 1})[:5]
    assert set(re.findall(r"url\(#([^)]+)\)", html)) <= set(ids)
