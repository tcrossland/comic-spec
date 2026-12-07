"""`recolour`: a map of hex colours an item, a cast entry or a layer swaps after drawing."""
import pytest

from comicspec import to_svg
from comicspec.geometry import INK
from comicspec.palette import hex6, swapped

RED, GREEN, BLUE = "#C0453A", "#00FF00", "#0000FF"
STROKE = {"type": "motion", "d": "M0 0L10 10", "color": RED}
BAD = [None, True, 3, "red", [RED, GREEN], {RED: "green"}, {"red": GREEN}, {RED: None}, {3: GREEN},
       {"#fff": GREEN, "#FFFFFF": BLUE}]


def _spec(**panel):
    return {"page": {"tiers": [{"h": 300, "panels": [{"w": 1}]}]}, "cast": {"ana": {"top": RED}},
            "panels": [{"camera": [310, 250, 1], **panel}]}


def test_a_swap_trades_colours_at_once_whatever_their_spelling():
    svg = '<path fill="#abc" stroke="#C0453A"></path><path fill="#c0453a" stroke="#AABBCC"></path>'
    out = swapped(svg, {hex6("#ABC"): RED, hex6(RED): "#AABBCC"})
    assert out == '<path fill="#C0453A" stroke="#AABBCC"></path><path fill="#AABBCC" stroke="#C0453A"></path>'


def test_a_swap_leaves_other_paints_and_text_alone():
    svg = f'<rect fill="url(#t2)" stroke="none"></rect><text fill="#111111">fill="{RED}"</text>'
    assert swapped(svg, {RED: GREEN}) == svg
    assert swapped(svg, {}) is svg


def test_a_limbs_two_strokes_are_each_swapped_once():
    limb = f'<path d="M0 0" stroke="{INK}" stroke-width="9"></path><path d="M0 0" stroke="{RED}" stroke-width="5"></path>'
    assert swapped(limb, {INK: RED, RED: INK}) == limb.replace(INK, "#X").replace(RED, INK).replace("#X", RED)


@pytest.mark.parametrize("key", ["recolour", "recolor"])
def test_a_prop_takes_recolour_in_either_spelling(key):
    svg = to_svg(_spec(over=[{**STROKE, key: {"#c0453a": GREEN}}]))
    assert f'stroke="{GREEN}"' in svg and RED not in svg


def test_a_mapping_background_takes_recolour_and_a_named_one_takes_its_layers():
    plain = to_svg(_spec(background={"type": "plain", "color": RED}))
    assert RED in plain
    assert RED not in to_svg(_spec(background={"type": "plain", "color": RED, "recolour": {RED: GREEN}}))
    lit = to_svg(_spec(layers={"wall": {"z": 1, "recolour": {RED: GREEN},
                                        "items": [{"type": "plain", "color": RED}, STROKE]}}))
    assert RED not in lit and lit.count(GREEN) == 2


def test_recolour_comes_before_the_strip_style():
    grey = lambda **kw: to_svg(_spec(over=[{**STROKE, "style": "manga-bw", **kw}]))
    assert f'stroke="{INK}"' in grey() and 'stroke="#FFFFFF"' not in grey()
    assert 'stroke="#FFFFFF"' in grey(recolour={RED: "#FFFFFF"})   # the style sees the new colour, and keeps white


def test_a_framed_prints_sitter_is_recoloured():
    import re
    plain = to_svg(_spec(over=[{"type": "framed", "x": 300, "y": 200}]))
    fills = re.findall(r'fill="(#[0-9A-Fa-f]{6})"', plain)
    old = max(set(fills), key=fills.count)
    assert old != GREEN
    swapped_print = to_svg(_spec(over=[{"type": "framed", "x": 300, "y": 200, "recolour": {old: GREEN}}]))
    assert swapped_print.count(GREEN) == plain.count(f'"{old}"') and f'"{old}"' not in swapped_print


def test_a_figure_takes_its_own_recolour_over_its_cast_entrys_over_its_layers():
    fig = {"who": "ana", "x": 300}
    assert RED in to_svg(_spec(figures=[fig]))
    own = to_svg(_spec(figures=[{**fig, "recolour": {RED: GREEN}}]))
    assert RED not in own and GREEN in own
    spec = _spec(layers={"back": {"z": 15, "recolour": {RED: BLUE, INK: "#222222"}, "items": [fig]}})
    layered = to_svg(spec)
    assert RED not in layered and BLUE in layered and "#222222" in layered
    spec["cast"]["ana"]["recolor"] = {RED: GREEN}
    cast = to_svg(spec)
    assert BLUE not in cast and GREEN in cast and "#222222" in cast   # the layer's other swap still applies
    spec["panels"][0]["layers"]["back"]["items"][0] = {**fig, "recolour": {RED: "#ABCDEF"}}
    assert "#ABCDEF" in to_svg(spec) and GREEN not in to_svg(spec)


def test_a_figures_recoloured_line_is_still_evened_with_the_zoom():
    close = lambda **kw: to_svg({**_spec(figures=[{"who": "ana", "x": 300, **kw}]),
                                 "page": {"border": "#FFFFFF", "tiers": [{"h": 300, "panels": [{"w": 1}]}]}}
                                | {"panels": [{"camera": [300, 150, 2.5], "figures": [{"who": "ana", "x": 300, **kw}]}]})
    assert close(recolour={INK: "#112233"}).replace("#112233", INK) == close()


def test_a_panels_patch_can_recolour_a_page_layer():
    spec = _spec(layers={"set": {"recolour": {RED: GREEN}}})
    spec["page"]["layers"] = {"set": {"z": 15, "items": [STROKE]}}
    assert GREEN in to_svg(spec) and RED not in to_svg(spec)


@pytest.mark.parametrize("bad", BAD, ids=repr)
@pytest.mark.parametrize("place", ["prop", "background", "figure", "cast", "layer"])
def test_recolour_refuses_what_is_not_a_map_of_hex_colours(place, bad):
    spec = _spec(over=[dict(STROKE)], background={"type": "plain"}, figures=[{"who": "ana"}],
                 layers={"l": {"z": 15, "items": []}})
    target = {"prop": spec["panels"][0]["over"][0], "background": spec["panels"][0]["background"],
              "figure": spec["panels"][0]["figures"][0], "cast": spec["cast"]["ana"],
              "layer": spec["panels"][0]["layers"]["l"]}[place]
    target["recolour"] = bad
    msg = "gives #FFFFFF twice" if isinstance(bad, dict) and len(bad) == 2 else "recolour must be a mapping of hex colours"
    with pytest.raises(ValueError, match=msg):
        to_svg(spec)


def test_a_null_recolour_says_to_quote_the_colours():
    with pytest.raises(ValueError, match="motion: recolour must be .* not null; quote each colour"):
        to_svg(_spec(over=[{**STROKE, "recolour": None}]))


def test_both_spellings_together_are_refused():
    with pytest.raises(ValueError, match="recolour and recolor are one key"):
        to_svg(_spec(over=[{**STROKE, "recolour": {RED: GREEN}, "recolor": {RED: BLUE}}]))


def test_a_cast_files_recolour_is_drawn_on_its_sheet():
    from comicspec.sheet import sheet_spec
    look = {"skin": "#F2C230", "recolour": {"#F2C230": "#5FA8D8"}}
    svg = to_svg(sheet_spec("probe", look))
    assert "#5FA8D8" in svg and "#F2C230" not in svg


def test_a_panels_patch_replaces_a_layers_recolour_and_an_empty_map_lifts_it():
    def page(patch):
        spec = {"page": {"width": 400, "tiers": [{"h": 200, "panels": [{"w": 1}]}],
                         "layers": {"mid": {"z": 5, "recolour": {"#F2C230": "#5FA8D8"},
                                            "items": [{"type": "shape", "id": "dot", "points": [[0, 0], [9, 0], [0, 9]],
                                                       "x": 300, "y": 300, "fill": "#F2C230"}]}}},
                "panels": [{"camera": [310, 250, 1], "background": {"type": "plain", "color": "#FFFFFF"}, **patch}]}
        return to_svg(spec)
    assert "#5FA8D8" in page({})
    lifted = page({"layers": {"mid": {"recolour": {}}}})
    assert "#F2C230" in lifted and "#5FA8D8" not in lifted
    assert "#112233" in page({"layers": {"mid": {"recolour": {"#F2C230": "#112233"}}}})


@pytest.mark.parametrize("kind", ["ai", "cephalopod"])
def test_an_ai_or_cephalopod_sheet_draws_its_recolour(kind):
    from comicspec.sheet import sheet_spec
    plain = to_svg(sheet_spec("probe", {"kind": kind}))
    swapped_ = to_svg(sheet_spec("probe", {"kind": kind, "recolour": {INK: "#5FA8D8"}}))
    assert "#5FA8D8" not in plain and "#5FA8D8" in swapped_
