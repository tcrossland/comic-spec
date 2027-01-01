"""Spec (YAML/JSON) -> SVG page. See docs/spec-format.md for the full format."""
import json
import math
import re
import sys
from contextlib import contextmanager
from dataclasses import dataclass, replace
from inspect import signature
lazy from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from pathlib import Path
lazy from typing import Any

lazy import yaml   # only specs and cast files written in YAML need it

from . import handline
from .ai import AI_DEF, AI_KEYS, STATES, ai_checked, ai_figure, ai_voice, extent as ai_extent, look, mark, with_ai_mood
from .art import shown
from .cephalopod import CEPH_DEF, CEPH_KEYS, cephalopod, ceph_voice, extent as ceph_extent, mantle_outline
from .figure import DEF, HAIRSTYLES, LIGHTS, LINES, PERSON_KEYS, PORTRAIT_W, SUIT_KEYS, degraded_lc, enlargement, extent as person_extent, figure, head_silhouette, held, mouth, portrait
from .held import phone_hand
from .keys import admits_none, colour_spelled, null_default, null_kept, refuse_null, refuse_unknown
from .layout import CORNER_X, CORNER_Y, SHOTS, layout, compose, anchor, camera, even_lines, framed, inset_panel
from .language import LANGUAGES, checked as languages, guess
from .lettering import (BALLOON_KINDS, FONTS, SERIF, lone, balloon, beneath, fonts_url, letter, caption, caption_layout,
                        OWN_SHAPE, shape_refused)
from .lighting import within
from .lowkey import ROOMS, lowkey
from .lint import problems
from .moods import CAST_KEYS as MOOD_CAST_KEYS, with_mood
from .poses import with_legs, with_pose
from .scenes import BACKGROUNDS, PROPS, PATTERNS
from .shape import REACH
from .scatter import COUNT_MAX, copies
from .collage import benday_defs
from .spirits import double_checked, waver_defs
from .ink import UNLINED, hatch_defs, scenery
from .screen import SCREEN_DEVICES, LaidRow, chat_clip, chat_rows, draw_rows, screen_art, window_checked
from .palette import KEYLINES, PALETTES, hex6, noir_dark, recoloured, swapped
from .painting import widest
from .geometry import Box, E, HEX, INK, Markup, Params, Point, degrade_id, degrade_defs, f, markup, outset, poly, saturate_defs, saturate_id
from .greatwave import PRINT_W

# the Google Fonts URL every page loads, and what a page adds to it, all read from `lettering.FONTS`
FONTS_CSS = fonts_url()
COMIC_CSS = f"&family={FONTS['comic'].css}"   # added only for pages lettered in `font: comic`
CHAT_CSS = f"&family={FONTS['atkinson'].css}"   # for chat balloons and window titles
CHAT_ITALIC_CSS = f"&family={FONTS['atkinson'].italic}"   # and for an italic chat balloon
WATCH_CSS = f"&family={FONTS['encode'].css}"   # for the lettering of a digital watch and a queue board
WATCH_TYPES = ("turno", "watch")   # the props lettered in it
TUPLE_KEYS = ("armA", "armB", "legA", "legB", "hold")
VOICE_KEYS = ("speaks", "balloon")       # how a cast member speaks, which no drawer sees
RECOLOUR = ("recolour", "recolor")   # one key in two spellings: a map of hex colours to swap after drawing
NOT_DRAWN = ("card", "style", "hand", *RECOLOUR, *VOICE_KEYS, *MOOD_CAST_KEYS)   # and a sheet's card, the strip style, the swap, and the moods
# a strip style's settings, by name: what the page, a panel or an item set with `style:`
STYLES: frozendict[str, frozendict[str, float]] = frozendict(colour=frozendict(saturate=1),
                                                             grey=frozendict(saturate=0),
                                                             **{"manga-bw": frozendict(saturate=1.0),
                                                                "noir": frozendict(saturate=1.0),
                                                                "ukiyo-e": frozendict(saturate=1.0),
                                                                "cyberpunk": frozendict(saturate=1.0)})
# a style with a palette also recolours its items' fills and strokes (`palette.PALETTES`)
# the line a style's figures are drawn in unless they or their cast entry say: none sets one yet
STYLE_LINES: frozendict[str, str] = frozendict()
# the font a style's balloons are lettered in unless the balloon, its panel or the page says: Kalam for the rest
STYLE_FONTS: frozendict[str, str] = frozendict({"manga-bw": "comic"})
BALLOON_DEFAULTS = ("kind", "size", "shape")
# what a balloon's or a caption's `size` may be: far outside it the lettering hangs the render
LETTERING_SIZES = (1, 1000)
# the keys each part of a spec takes; any other is refused (see keys.refuse_unknown)
TOP_KEYS = ("title", "subtitle", "lang", "alt", "caption", "page", "cast", "panels", "mobile", "$schema")
BENEATH_KEYS = ("text", "size", "font", "italic", "fill")   # the caption beneath the panels, a top-level `caption`
BENEATH_GAP = 14   # between the last tier and that caption
MOBILE_BENEATH_KEYS = ("size",)   # what `mobile.caption` may change of it
PAGE_KEYS = ("width", "gutter_x", "gutter_y", "background", "border", "border_width", "font", "style", "light", "low_key", "hand", "tiers",
             "layers", "groups")
TIER_KEYS = ("h", "dy", "panels")
TIER_PANEL_KEYS = ("w", "slant", "border")
PANEL_KEYS = ("camera", "background", "under", "figures", "over", "layers", "balloons", "captions", "inset", "screen",
              "font", "style", "light", "low_key", "line", "hand")
BALLOON_KEYS = ("text", "at", "width", "speaker", "tail_to", "offpanel", "kind", "shape", "size", "font", "lang",
                "italic")
BALLOON_FLAGS = frozendict(italic=False)   # a balloon's true-or-false keys, which `null` leaves as these
CAPTION_KEYS = ("text", "at", "width", "height", "fit", "size", "italic", "fill", "font")
CAPTION_DEFAULTS = frozendict(italic=True, fit=False)   # a caption's true-or-false keys, which `null` leaves as these
FIGURE_KEYS = ("who", "pose", "legs", *NOT_DRAWN)   # what any cast member takes beyond its drawer's keys
REFUSED_LATER = ("saturate", "screen")   # keys refused further on, each with a message of its own
# the keys of each part of a spec whose `null` is refused: it would draw as `None` or crash (`keys.refuse_null`)
NOT_NULL = frozendict({"spec": ("cast",), "page": ("width", "gutter_x", "gutter_y", "background", "border", "border_width"),
                       "tier panel": ("w",), "panel": ("figures", "balloons", "captions"), "balloon": ("width", "size"),
                       "caption": ("width", "size", "fill"), "inset": ("figures",),
                       "mobile": ("width", "gutter_x", "gutter_y", "tiers")})


def _read(p: Path) -> Any:
    text = p.read_text()
    if p.suffix in (".yaml", ".yml"):
        return yaml.safe_load(text)
    return json.loads(text)


def cast_dirs(path: str | Path) -> list[Path]:
    """Every cast/ folder in the spec's folder and its parents, nearest first."""
    here = Path(path).resolve().parent
    return [d / "cast" for d in (here, *here.parents) if (d / "cast").is_dir()]


def resolve_cast(cast: Params | None, dirs: Sequence[Path]) -> dict[str, Any]:
    """Expand each `from: <name>` cast entry with cast/<name>.yaml from the first folder in dirs that has it;
    `from: public/<name>` reads cast/public/<name>.yaml, the caricatures of ADR 0004.
    The entry's own keys override the file's, and its `moods` add to the file's."""
    out = {}
    for name, entry in (cast or {}).items():
        entry = dict(entry or {})
        src = entry.pop("from", None)
        if src is not None:
            # a name, or a path down from cast/ (`public/billy`): never up out of it, and never a path of its own
            if not isinstance(src, str) or not src or Path(src).is_absolute() or ".." in Path(src).parts or "\\" in src:
                raise ValueError(f"cast entry {name!r}: from takes a file's name in cast/, or a path below it "
                                 f"(public/billy), not {src!r}")
            found = next((d / f"{src}.yaml" for d in dirs if (d / f"{src}.yaml").is_file()), None)
            if found is None:
                where = ", ".join(str(d) for d in dirs) or "no cast/ folder found"
                raise ValueError(f"cast entry {name!r}: no {src}.yaml in {where}")
            look = _read(found) or {}
            if isinstance(look.get("moods"), dict) and isinstance(entry.get("moods"), dict):
                entry["moods"] = {**look["moods"], **entry["moods"]}   # the entry's moods add to the file's
            if "coat" in entry and entry["coat"] is None and not {"coat_colour", "coat_color"} & set(entry):
                look = {k: v for k, v in look.items() if k not in ("coat_colour", "coat_color")}   # the file's coat taken off, colour and all
            if "coat" in entry and entry["coat"] != "suit":   # and so are its suit's stripes and tie, under any other coat
                look = {k: v for k, v in look.items() if k not in SUIT_KEYS}
            entry = {**look, **entry}
        out[name] = entry
    return out


def load(path: str | Path) -> dict[str, Any]:
    spec = _read(Path(path))
    if spec.get("cast"):
        spec = {**spec, "cast": resolve_cast(spec["cast"], cast_dirs(path))}
    return spec


@contextmanager
def _naming(where: str, who: object) -> Iterator[None]:
    """An error raised while a figure is checked or drawn, its message starting `where, who: ` as a balloon's starts
    `panel 3, balloon 2`; with no `where` (a character sheet has no panel) the cast file's name alone. A message that
    already starts so is left alone, and one that starts with the figure's name has that name moved to the front."""
    name = str(who or "a figure")
    prefix = f"{where}, {name}" if where else name
    try:
        yield
    except ValueError as e:
        msg = str(e)
        if msg.startswith(prefix if where else f"{name}:"):
            raise
        e.args = (f"{prefix}: {msg.removeprefix(f'{name}: ')}", *e.args[1:])
        raise


def _pose(cast: Params, fig: Params, where: str = "panel") -> dict[str, Any]:
    """A panel's figure entry as the keys its drawer takes: its cast entry's, then its mood's, then its own, with
    its pose's arms between the cast entry's and the keys given beside the pose. `where` names its panel in an
    error, which also names the figure (see `_naming`); a `where` of "" names the figure alone."""
    with _naming(where, fig.get("who")):
        return _posed(cast, fig, where)


def figure_checked(cast: Params, who: str) -> None:
    """The figure `who` of `cast`, as a character sheet draws it, checked and drawn once: an error names the cast
    file's `who` alone."""
    pose = _pose(cast, {"who": who}, "")
    with _naming("", who):
        _recolour(who, cast.get(who) or {})
        _draw(pose)


def _posed(cast: Params, fig: Params, where: str) -> dict[str, Any]:
    who = fig.get("who")
    entry, own = (cast.get(who, {}) if who else {}), {k: v for k, v in fig.items() if k != "who"}
    name = who or "a figure"
    entry, own = _figure_keys(f"{where}, {name}" if where else name, entry, own)
    if {**entry, **own}.get("kind") == "ai":
        d = with_ai_mood(name, entry, own)
    else:
        d = with_mood(name, entry, own)   # the cast entry's keys, then its mood's, then the panel's
    d = with_legs(name, entry, own, with_pose(name, entry, own, d))
    if "coat" in own and own["coat"] is None and "coat_colour" not in own:   # the coat taken off in a panel: its cast entry's colour goes with it
        d.pop("coat_colour", None)
    if "coat" in own and own["coat"] != "suit":   # and a suit's stripes and tie with it, whatever goes on in its place
        d = {k: v for k, v in d.items() if k not in SUIT_KEYS or k in own}
    d = {k: v for k, v in d.items() if k not in NOT_DRAWN}   # a sheet's card and the voice aren't the figure's
    for k in TUPLE_KEYS:
        if isinstance(d.get(k), list):
            d[k] = tuple(d[k])
    if d.get("screen") and d.get("kind") == "cephalopod":
        raise ValueError(f"screen: {d['screen']!r} can't go on a cephalopod; a person shows an AI on a phone")
    if d.get("screen"):   # an AI cast member shown on this figure's phone
        ai = cast.get(d["screen"])
        if not ai or ai.get("kind") != "ai":
            raise ValueError(f"screen: {d['screen']!r} is not an AI cast member (kind: ai)")
        if "screen" in fig and not phone_hand(d.get("hold")):   # a cast-level screen may wait
            raise ValueError(f"screen: {d['screen']!r} needs the figure to hold a phone (hold: [phone, A])")
        d["screen_mark"] = ai.get("mark", "#4F7FD9")
    _kind(d)   # an unknown kind is refused here, naming the figure, as everywhere else
    return d


def _figure_keys(what: str, entry: Params, own: Params) -> tuple[dict[str, Any], dict[str, Any]]:
    """A cast entry's and a panel figure's keys, each with its colour keys spelled as the drawer spells them; a
    key a cast member of their kind doesn't take is refused, before moods and poses are resolved, and `null` on a
    key with a default reads as that default (`keys.null_default`), but for a person's `bottom`, which `figure`
    reads as a suit's cloth. An unknown `kind` is left to `_kind`."""
    known = {None: PERSON_KEYS, "ai": AI_KEYS, "cephalopod": CEPH_KEYS}
    kind = {**entry, **own}.get("kind")
    if not isinstance(kind, (str, type(None))) or kind not in known:
        return dict(entry), dict(own)
    noun = {None: "a person", "ai": "an AI cast member", "cephalopod": "a cephalopod"}[kind]
    docs = {None: "cast", "ai": "ai-cast-members", "cephalopod": "cephalopod-cast-members"}[kind]
    defaults = {None: {k: v for k, v in DEF.items() if k != "bottom"}, "ai": AI_DEF, "cephalopod": CEPH_DEF}[kind]
    e, o = (null_default(colour_spelled(what, d, known[kind]), defaults) for d in (entry, own))
    merged: dict[str, Any] = {**e, **o}
    refuse_unknown(f"{what}: {noun}", merged, known[kind] | {*FIGURE_KEYS, *REFUSED_LATER}, docs)
    return e, o


def _spec_checked(spec: Params) -> None:
    """Refuse a key the spec's top level, page, tiers, panels, balloons or captions don't take."""
    refuse_unknown("the spec", spec, TOP_KEYS)
    refuse_null("the spec", spec, NOT_NULL["spec"])
    page = spec.get("page")
    if isinstance(page, dict):
        refuse_unknown("page", page, PAGE_KEYS, "page")
        _light("page", page)
        _low_key("page", page)
        _hand("page", page)
        refuse_null("page", page, NOT_NULL["page"])
        _groups(page)
        for i, t in enumerate(page.get("tiers") or [], 1):
            if isinstance(t, dict):
                refuse_unknown(f"page: tier {i}", t, TIER_KEYS, "page")
                for j, tp in enumerate(t.get("panels") or [], 1):
                    if isinstance(tp, dict):
                        refuse_unknown(f"page: tier {i}, panel {j}", tp, TIER_PANEL_KEYS, "page")
                        refuse_null(f"page: tier {i}, panel {j}", tp, NOT_NULL["tier panel"])
    for n, ps in enumerate(spec.get("panels") or [], 1):
        if not isinstance(ps, dict):
            continue
        refuse_unknown(f"panel {n}", ps, PANEL_KEYS, "panels")
        _light(f"panel {n}", ps)
        _low_key(f"panel {n}", ps)
        _line(f"panel {n}", ps)
        _hand(f"panel {n}", ps)
        refuse_null(f"panel {n}", ps, NOT_NULL["panel"])
        for key, keys in (("balloons", BALLOON_KEYS), ("captions", CAPTION_KEYS)):
            for i, b in enumerate(ps.get(key) or [], 1):
                if isinstance(b, dict):
                    what = f"panel {n}, {key[:-1]} {i}{_quoted(b)}"
                    refuse_unknown(what, b, keys, "panels")
                    refuse_null(what, b, NOT_NULL[key[:-1]])


def _light(where: str, of: Params) -> str | None:
    """The side a panel's or the page's light is on, checked, or None where it sets none: `null` is the key left out."""
    light = of.get("light")
    if light is not None and (not isinstance(light, str) or light not in LIGHTS):
        raise ValueError(f"{where}: light: no {light!r}; use one of {', '.join(LIGHTS)}")
    return light


def _low_key(where: str, of: Params) -> bool | None:
    """Whether a panel's or the page's lit `noir` room goes dark, checked, or None where it doesn't say: `null` is the
    key left out."""
    low = of.get("low_key")
    if low is not None and not isinstance(low, bool):
        raise ValueError(f"{where}: low_key must be true or false, not {low!r}")
    return low


def _line(where: str, of: Params) -> str | None:
    """The line a panel draws its figures and scenery in, checked, or None where it sets none: `null` is the key
    left out. An inset sets none."""
    line = of.get("line")
    if line is not None and (not isinstance(line, str) or line not in LINES):
        raise ValueError(f"{where}: line: no {line!r}; use one of {', '.join(LINES)}")
    return line


def _hand(where: str, of: Params) -> float | None:
    """How much of a hand's line the page, a panel or an item takes, checked, or None where it doesn't say: `null` is
    the key left out. `where` names it in an error."""
    hand = of.get("hand")
    if hand is not None and (not _finite(hand) or not 0 <= hand <= 1):
        raise ValueError(f"{where}: hand must be a number from 0, a ruled line, to 1, a loose one, not {hand!r}")
    return hand


def _quoted(b: Params) -> str:
    """A balloon's or caption's first words, quoted as the lint quotes them, after a comma; nothing without text."""
    words = b.get("text")
    if not isinstance(words, str):
        return ""
    words = words if len(words) <= 24 else words[:24].rsplit(" ", 1)[0].rstrip(" ,.") + "…"
    return f' "{words}"'


# a cast member's drawer and voice: the voice takes the pose and gives the point a tail aims at
type Kind = tuple[Callable[..., Markup], Callable[[Params], Point]]

KINDS: frozendict[str | None, Kind] = frozendict({None: (figure, mouth), "ai": (ai_figure, ai_voice),
                                                  "cephalopod": (cephalopod, ceph_voice)})


def _kind(pose: Params) -> Kind:
    """What draws a cast member and finds its voice: a person (no `kind`), an AI or a cephalopod."""
    kind = pose.get("kind")
    if not isinstance(kind, (str, type(None))) or kind not in KINDS:
        raise ValueError(f"kind must be ai or cephalopod, or left out for a person, not {kind!r}")
    return KINDS[kind]


def _draw(pose: Params) -> Markup:
    return _kind(pose)[0](**pose)


def _voice(poses: Mapping[str | None, Params], who: str) -> Point:
    """Where a tail for `who` aims: their mouth, an AI's mark, or the phone showing an AI who isn't drawn."""
    if who in poses:
        return _kind(poses[who])[1](poses[who])
    on_phone = [p for p in poses.values() if p.get("screen") == who and phone_hand(p.get("hold"))]
    if on_phone:
        return held(on_phone[0])
    raise ValueError(f"speaker {who!r} is not in this panel, nor on a phone in it")


def _degraded(svg: Markup, d: float) -> Markup:
    """`degrade` on a background or prop: blur and wash it out through the page's degrade filter."""
    return markup(t'<g filter="url(#{degrade_id("bg", d)})">{svg}</g>') if d else svg


def _treated(svg: Markup, treat: Params, clip_id: str | None = None, shift: Point = (0, 0)) -> Markup:
    """A layer's art with its treatment: one degrade filter, one saturate filter and one opacity for the whole
    group, so overlapping items don't show through each other; moved by its parallax `shift`, inside the clip path
    `clip_id` (which stays put), and blended last, as one group."""
    svg = _saturated(_degraded(svg, treat.get("degrade", 0)), treat.get("saturate", 1))
    svg = markup(t'<g opacity="{treat["opacity"]}">{svg}</g>') if treat.get("opacity", 1) < 1 else svg
    if shift != (0, 0):
        svg = markup(t'<g transform="translate({f(shift[0])} {f(shift[1])})">{svg}</g>')
    if clip_id:   # a browser keeps a clipped group's blending to itself, so librsvg is told to
        svg = (markup(t'<g clip-path="url(#{clip_id})" style="isolation:isolate">{svg}</g>') if "mix-blend-mode:" in svg
               else markup(t'<g clip-path="url(#{clip_id})">{svg}</g>'))
    blend = treat.get("blend")
    return markup(t'<g style="mix-blend-mode:{blend}">{svg}</g>') if blend else svg


def _parallax_shift(at: str, treat: Params, cam: Sequence[float]) -> Point:
    """How far a layer with `parallax` p moves against the panel's camera centre c, in scene units: it is drawn
    as if the camera's centre were anchor + p × (c − anchor), so by (1 − p) × (c − anchor). The anchor defaults
    to c, which moves nothing. `at` names the layer if the shift is too big to draw."""
    p = treat.get("parallax", 1)
    if p == 1:
        return (0, 0)
    ax, ay = treat.get("anchor") or (cam[0], cam[1])
    shift = ((1 - p) * (cam[0] - ax), (1 - p) * (cam[1] - ay))
    if not all(math.isfinite(v) for v in shift):
        raise ValueError(f"{at}: parallax {p!r} with anchor [{ax!r}, {ay!r}] moves the layer further than a number "
                         "can say; use a smaller parallax or an anchor nearer the cameras")
    return shift


def _moved(mp: Callable[[Point], Point], shift: Point) -> Callable[[Point], Point]:
    """`mp` for a figure in a layer moved by `shift`."""
    return mp if shift == (0, 0) else (lambda pt: mp((pt[0] + shift[0], pt[1] + shift[1])))


def _anchors(spec: Params) -> dict[str, Point]:
    """Each page layer's default `anchor`: the camera centre of the first panel that draws it. Only worked out
    when some layer takes `parallax`, so a spec without one reads no camera early."""
    page = spec["page"]
    named = [page.get("layers")] + [ps.get("layers") for ps in spec["panels"]]
    if not any(isinstance(ls, dict) and any(isinstance(l, dict) and "parallax" in l for l in ls.values())
               for ls in named):
        return {}
    shared, count, out = page.get("layers") or {}, len(spec["panels"]), {}
    for n, ps in enumerate(spec["panels"], 1):
        for name, *_ in _layers(ps, _shared(page, n, count), f"panel {n}"):
            if name in shared and name not in out:
                cx, cy, _ = _cam(n, ps, {}, None, spec.get("cast") or {}, _shared(page, n, count))
                out[name] = (cx, cy)
    return out


def _saturated(svg: Markup, s: float) -> Markup:
    """`saturate` on a background or prop, or a strip style's: its colours kept to the fraction `s`, 0 grey and 1
    as drawn."""
    return markup(t'<g filter="url(#{saturate_id(s)})">{svg}</g>') if s < 1 else svg


def _styled(svg: Markup, style: str, s: float | None = None, keep: frozenset[str] = frozenset()) -> Markup:
    """An item drawn in a strip `style`: recoloured by the style's palette, if it has one, its shapes in `keep`'s
    colours keeping ink outlines, then kept to the fraction `s` of its colour (the style's own `saturate` unless
    the item sets one)."""
    pal = PALETTES.get(style)
    svg = recoloured(svg, pal, KEYLINES.get(style), keep) if pal else svg
    return _saturated(svg, STYLES[style]["saturate"] if s is None else s)


def _recolour(what: str, d: Mapping[str, Any]) -> dict[str, str]:
    """The `recolour` (or `recolor`) of an item, a cast entry or a layer, checked: a mapping of hex colours to hex
    colours, its keys as `palette.hex6` spells them; none if the key isn't there. `what` names it in the error."""
    if all(k in d for k in RECOLOUR):
        raise ValueError(f"{what}: recolour and recolor are one key; give one of them")
    key = next((k for k in RECOLOUR if k in d), None)
    if key is None:
        return {}
    v = d[key]
    takes = f'{what}: {key} must be a mapping of hex colours, such as {{"#F2C230": "#5FA8D8"}}'
    if v is None:
        raise ValueError(f"{takes}, not null; quote each colour, since an unquoted # starts a YAML comment")
    if not isinstance(v, dict) or not all(isinstance(c, str) and HEX.fullmatch(c) for kv in v.items() for c in kv):
        raise ValueError(f"{takes}, not {v!r}")
    out: dict[str, str] = {}
    for old, new in v.items():
        if hex6(old) in out:
            raise ValueError(f"{what}: {key} gives {hex6(old)} twice")
        out[hex6(old)] = new
    return out


def _style(where: str, name: object) -> str:
    """A strip style's name, checked: `where` is what set it, for the error."""
    if not isinstance(name, str) or name not in STYLES:
        hint = "; a hair style is `hairstyle`" if name in HAIRSTYLES else ""
        raise ValueError(f"{where}: no style {name!r}; use {', '.join(STYLES)}{hint}")
    return name


def _figure_style(cast: Params, fig: Params, style: str) -> str:
    """The strip style a panel's figure is drawn in: its own `style`, else its cast entry's, else the panel's."""
    who = fig.get("who")
    entry = cast.get(who, {}) if who else {}
    if "saturate" in fig or "saturate" in entry:
        raise ValueError(f"{who or 'a figure'}: a figure takes `style` ({', '.join(STYLES)}), not `saturate`")
    return _style(who or "a figure", fig.get("style", entry.get("style", style)))


def _figure_hand(cast: Params, fig: Params, hand: float) -> float:
    """How much of a hand's line a panel's figure takes: its own `hand`, else its cast entry's, else `hand`."""
    who = fig.get("who")
    given = (_hand(who or "a figure", d) for d in (fig, cast.get(who) or {} if who else {}))
    return next((v for v in given if v is not None), hand)


def _inks(pose: Params) -> set[str]:
    """A figure's ink colours, which `even_lines` keeps even: the ink, its line colour, and the softer one it draws
    in when degraded. Each figure is evened with its own, so its line colour can't thin a background's strokes."""
    lc, d = pose.get("lc", INK), pose.get("degrade", 0)
    return {INK, lc, degraded_lc(lc, d)} if d else {INK, lc}


def _drawn(table: Mapping[str, Callable[..., Markup]], item: Params, style: str = "colour", where: str = "",
           swap: Mapping[str, str] = frozendict()) -> Markup:
    """A background or prop, drawn in its own strip `style`, else the panel's (`style`); its own `saturate` wins
    over either. Its `recolour`, over its layer's (`swap`), swaps colours before the style sees them. `where`
    names its panel in a style error."""
    item = dict(item)
    swap = {**swap, **_recolour(f"{where}{item.get('type')}", item)}
    item = {k: v for k, v in item.items() if k not in RECOLOUR}
    st = _style(f"{where}{item.get('type')}", item.pop("style", style))
    item.pop("hand", None)   # its layer's to draw (`_scenery_art`)
    d, s = item.pop("degrade", 0), item.pop("saturate", STYLES[st]["saturate"])
    for key, v in (("degrade", d), ("saturate", s)):
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not 0 <= v <= 1:
            raise ValueError(f"{item.get('type')}: {key} must be a number from 0 to 1, not {v!r}")
    kind = item.pop("type")
    draw = table[kind]
    takes = signature(draw).parameters
    item = null_kept(colour_spelled(f"{where}{kind}", item, takes), {k: v.default for k, v in takes.items()})
    refuse_unknown(f"{where}{kind}", item, (*takes, "type", "style", "hand", "recolour", "degrade", "saturate"),
                   "backgrounds-scenesbackgrounds" if table is BACKGROUNDS else "props-scenesprops")
    nulls = [k for k, p in takes.items() if k in item and item[k] is None and not admits_none(p.annotation)]
    if kind == "lighting" and st == "manga-bw" and item.get("kind") == "spot" and item.get("dots") is None:
        item["dots"] = True   # a manga page's dark is a screentone, unless the spec says `dots: false`
    try:
        art = draw(**item)
    except ValueError:       # a drawer's own check names what the key takes
        raise
    except Exception:        # a crash on a null names the key instead
        refuse_null(f"{where}{kind}", item, nulls)
        raise
    refuse_null(f"{where}{kind}", item, nulls)   # a null its annotation doesn't take, even one that drew
    finished = lambda svg: _styled(_degraded(swapped(svg, swap), d), st, s)
    return within(art, finished) if kind == "lighting" else finished(art)


def _props(items: Iterable[Params] | None, style: str = "colour", where: str = "") -> Markup:
    return "".join(_drawn(PROPS, it, style, where) for it in items or [])


# A panel's layers, drawn in z order: a name, a z, the layer's items in drawing order, each item with its kind
# ("background", "prop" or "figure"), and its treatment. A background given by name stays a string.
type Item = tuple[str, Any]
type Layer = tuple[str, float, list[Item], Params]   # treatment: style, saturate, degrade, opacity


@dataclass(frozen=True)
class Shared:
    """The page's layers as one panel sees them: the page's `layers:`, the panel's number (from 1) and how many
    panels the page has."""
    layers: object
    n: int
    count: int
    anchors: Mapping[str, Point] = frozendict()   # each parallax page layer's default anchor, from `_anchors`


def _shared(page: Params, n: int, count: int, anchors: Mapping[str, Point] = frozendict()) -> Shared:
    return Shared(page.get("layers"), n, count, anchors)

RESERVED_LAYERS = ("background", "under", "figures", "over")   # built from a panel's own keys, at z 0, 10, 20, 30
LAYER_KEYS = ("z", "items", "visible", "panels", "style", *RECOLOUR, "saturate", "degrade", "opacity", "clip", "blend",
              "parallax", "anchor")
# What a layer does to everything in it, and the `blend` modes librsvg and browsers draw alike (checked 2026-12-05).
TREATMENT = ("style", "recolour", "saturate", "degrade", "opacity", "clip", "blend", "parallax", "anchor")
BLENDS = ("multiply", "screen", "overlay", "darken", "lighten")
LAYER_NAME = re.compile(r"[A-Za-z0-9_-]+")


def _layer_z(at: str, v: object) -> float:
    if isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e300:   # finite, and not too big for
        return v                                                                      # a float (10**400 overflows)
    raise ValueError(f"{at}: z must be a number, not {v!r}")


def _finite(v: object) -> bool:
    """A number a spec may give: not a bool, not nan or inf, and not too big for a float (10**400 overflows)."""
    return isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e300


def _clip(at: str, v: object, key: str = "clip") -> list[Point]:
    """A layer's `clip`, or a scatter's `inside` (`key`), as the corners of its outline in scene coordinates: a
    rectangle `[x, y, w, h]`, or a polygon of three or more `[x, y]` points."""
    num = _finite
    if isinstance(v, list) and len(v) == 4 and all(num(n) for n in v):
        x, y, w, h = v
        if w > 0 and h > 0:
            return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    elif isinstance(v, list) and len(v) >= 3 and all(isinstance(p, list) and len(p) == 2 and all(num(n) for n in p)
                                                     for p in v):
        return [(p[0], p[1]) for p in v]
    raise ValueError(f"{at}: {key} must be a rectangle [x, y, w, h] with w and h above 0, or a polygon of three or "
                     f"more [x, y] points, not {v!r}")


def _item_kind(at: str, item: object) -> str:
    """A named layer's item: a figure (it has `who`), a background or a prop (its `type` names one)."""
    if isinstance(item, dict):
        if "who" in item:
            return "figure"
        t = item.get("type")
        if isinstance(t, str) and t in BACKGROUNDS:
            return "background"
        if isinstance(t, str) and (t in PROPS or t in PLACED):
            return "prop"
    raise ValueError(f"{at}: an item is a figure (with who), a background or a prop (with its type), not {item!r}")


def _item_id(at: str, item: Params) -> str | None:
    """An item's `id`: its own, else a figure's `who`; None for a background or prop without one."""
    if "id" not in item:
        return item.get("who")
    if not isinstance(v := item["id"], str) or not v:
        raise ValueError(f"{at}: id must be a name, not {v!r}")
    return v


def _layer_checked(at: str, layer: object, patch: bool = False) -> Params:
    """A layer's keys checked; a layer a page or panel declares needs a `z`, a panel's patch of a page layer
    doesn't."""
    if not isinstance(layer, dict):
        raise ValueError(f"{at}: a layer is a mapping with z and items, not {layer!r}")
    refuse_unknown(f"{at}: a layer", layer, LAYER_KEYS, "layers")
    if not patch and "z" not in layer:
        raise ValueError(f"{at}: a layer needs a z, such as 15 to draw between under (10) and figures (20)")
    if "visible" in layer and not isinstance(layer["visible"], bool):
        raise ValueError(f"{at}: visible must be true or false, not {layer['visible']!r}")
    if "style" in layer:
        _style(at, layer["style"])
    if any(k in layer for k in RECOLOUR):
        _recolour(at, layer)
        layer = {**{k: v for k, v in layer.items() if k not in RECOLOUR}, "recolour": layer.get("recolour", layer.get("recolor"))}
    if layer.get("clip") is not None:   # null: no clip, so a panel's patch can lift the page's
        _clip(at, layer["clip"])
    if layer.get("blend") is not None and (not isinstance(layer["blend"], str) or layer["blend"] not in BLENDS):
        raise ValueError(f"{at}: blend must be one of {', '.join(BLENDS)}, not {layer['blend']!r}")
    if "parallax" in layer and not (_finite(layer["parallax"]) and layer["parallax"] >= 0):
        raise ValueError(f"{at}: parallax must be a number from 0 (fixed to the panel), 1 by default, not "
                         f"{layer['parallax']!r}")
    a = layer.get("anchor")
    if a is not None and not (isinstance(a, list) and len(a) == 2 and all(_finite(v) for v in a)):
        raise ValueError(f"{at}: anchor must be a scene point [x, y], not {a!r}")
    for key in ("saturate", "degrade", "opacity"):
        v = layer.get(key, 0)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 1:
            raise ValueError(f"{at}: {key} must be a number from 0 to 1, not {v!r}")
    return layer


def _panels(at: str, v: object, count: int) -> list[int]:
    """A page layer's `panels:`, the panels it draws in, counted from 1."""
    if not isinstance(v, list) or not v or any(isinstance(k, bool) or not isinstance(k, int) for k in v):
        raise ValueError(f"{at}: panels must be a list of panel numbers, counted from 1, not {v!r}")
    if bad := [k for k in v if not 1 <= k <= count]:
        raise ValueError(f"{at}: panels: the page has panels 1 to {count}, not {', '.join(map(str, bad))}")
    return v


def _named(at: str, layers: object) -> dict[str, Params]:
    """A page's or panel's `layers:` checked: a mapping of layer names, none of them reserved. `null` is none."""
    if layers is None:
        return {}
    if not isinstance(layers, dict):
        raise ValueError(f"{at}: layers must be a mapping of layer names, not {layers!r}")
    for name in layers:
        if not isinstance(name, str) or not LAYER_NAME.fullmatch(name):
            raise ValueError(f"{at}: a layer's name is letters, digits, _ and -, not {name!r}")
        if name in RESERVED_LAYERS:
            raise ValueError(f"{at}: {name} is a panel's own layer; give this layer another name")
    return layers


def _items(at: str, items: object) -> list[Any]:
    if items is None:
        return []
    if not isinstance(items, list):
        raise ValueError(f"{at}: items must be a list, not {items!r}")
    return list(items)


def _patched(at: str, items: list[Any], patch: object) -> list[Any]:
    """A page layer's items after a panel's patch: a list replaces them; a mapping of ids changes those items one
    level deep, or removes one given `null`. A patch can't change an item's `type` or `who`."""
    if not isinstance(patch, dict):
        return _items(at, patch)
    ids = {i: k for k, item in enumerate(items) if isinstance(item, dict) and (i := _item_id(at, item)) is not None}
    out: list[Any] = list(items)
    for i, change in patch.items():
        if i not in ids:
            raise ValueError(f"{at}: no item has id {i!r}; use one of {', '.join(map(str, ids)) or 'none'}")
        if change is None:
            out[ids[i]] = None
            continue
        if not isinstance(change, dict):
            raise ValueError(f"{at}, {i}: a patch is a mapping of keys to change, or null to remove, not {change!r}")
        for key in ("type", "who"):
            if key in change and change[key] != out[ids[i]].get(key):
                raise ValueError(f"{at}, {i}: a patch can't change {key}; remove the item and add another")
        out[ids[i]] = {**out[ids[i]], **change}
    return [item for item in out if item is not None]


GROUP = "group"   # the `type` of a placed group: the page's `groups` define them
SCATTER = "scatter"   # and of a group repeated along an arc or inside an outline (`scatter.copies`)
PLACED = (GROUP, SCATTER)
GROUP_KEYS = ("items",)
GROUP_PLACE_KEYS = ("type", "name", "x", "y", "s", "rot", "style", "hand", *RECOLOUR, "degrade", "saturate")
# a placement's numbers: its key, default, and the range it takes (`rot` in degrees, any turn)
GROUP_PLACE: tuple[tuple[str, float, float, float], ...] = (("x", 0, -REACH, REACH), ("y", 0, -REACH, REACH),
                                                            ("s", 1, .01, 100), ("rot", 0, -1e6, 1e6))
SCATTER_KEYS = ("type", "name", "count", "seed", "along", "inside", "spread", "s", "rot", "style", "hand", *RECOLOUR, "degrade", "saturate")
PLACED_MAX = 20_000   # the props a page may draw through its groups, one for each copy: nested scatters multiply


def _group_names(groups: Mapping[str, object]) -> str:
    return ", ".join(groups) or "none: the page defines no groups"


def _groups(page: Params) -> dict[str, list[Params]]:
    """The page's `groups:` checked: each name's items, props and placed groups, none of which reaches back to the
    group that holds it. `null` is none. A placement's own keys are checked where it is drawn (`_placed`)."""
    given = page.get("groups")
    if given is None:
        return {}
    if not isinstance(given, dict):
        raise ValueError(f"page: groups must be a mapping of group names, each with items, not {given!r}")
    out: dict[str, list[Params]] = {}
    for name, g in given.items():
        if not isinstance(name, str) or not LAYER_NAME.fullmatch(name):
            raise ValueError(f"page: a group's name is letters, digits, _ and -, not {name!r}")
        at = f"page: group {name}"
        if not isinstance(g, dict):
            raise ValueError(f"{at}: a group is a mapping with items, not {g!r}")
        refuse_unknown(at, g, GROUP_KEYS, "groups")
        items = g.get("items")
        if not isinstance(items, list):
            raise ValueError(f"{at}: items must be a list of props and placed groups, not {items!r}")
        for i, it in enumerate(items, 1):
            t = it.get("type") if isinstance(it, dict) else None
            if isinstance(it, dict) and "who" in it:
                raise ValueError(f"{at}, item {i}: a group holds props and other groups, not a figure")
            if isinstance(t, str) and t in BACKGROUNDS:
                raise ValueError(f"{at}, item {i}: a group holds props and other groups, not a background ({t})")
            if not isinstance(it, dict) or not isinstance(t, str) or not (t in PROPS or t in PLACED):
                raise ValueError(f"{at}, item {i}: an item is a prop or a placed group, with its type, not {it!r}")
            if "id" in it:
                raise ValueError(f"{at}, item {i}: an item in a group takes no id; give the group's placement one")
        out[name] = items
    done: set[str] = set()

    def visit(name: str, path: list[str]) -> None:   # depth first, each group once
        for i, it in enumerate(out[name], 1):
            if it["type"] not in PLACED:
                continue
            inner = it.get("name")
            if not isinstance(inner, str) or inner not in out:
                raise ValueError(f"page: group {name}, item {i}: name must be one of the page's groups "
                                 f"({_group_names(out)}), not {inner!r}")
            if inner in path:
                loop = [*path[path.index(inner):], inner]
                raise ValueError(f"page: group {inner} holds itself, through {', '.join(loop)}")
            if inner not in done:
                visit(inner, [*path, inner])
        done.add(name)

    for name in out:
        if name not in done:
            visit(name, [name])
    return out


def _drawn_props(items: Iterable[Any], groups: Mapping[str, list[Params]]) -> int:
    """How many props `items` draw through the page's groups, each copy counted, without drawing them. A copy of an
    empty group counts as one, since it is still written out, and so does a `count` its scatter would refuse: it is
    refused where it is drawn."""
    held: dict[str, int] = {}

    def through(it: object) -> int:
        if not isinstance(it, dict) or it.get("type") not in PLACED:
            return 0
        name, n = it.get("name"), it.get("count") if it["type"] == SCATTER else 1
        if not isinstance(name, str) or name not in groups:
            return 0
        if name not in held:
            held[name] = max(1, sum(through(i) if i["type"] in PLACED else 1 for i in groups[name]))
        return held[name]*(n if isinstance(n, int) and 0 < n <= COUNT_MAX else 1)
    return sum(map(through, items))


def _placed_name(at: str, item: Params, groups: Mapping[str, object]) -> str:
    """The group a placed group or a scatter draws, its keys and its name checked; `at` names its panel in an error."""
    kind = item["type"]
    refuse_unknown(f"{at}{kind}", item, *((SCATTER_KEYS, "scatter") if kind == SCATTER else (GROUP_PLACE_KEYS, "groups")))
    name = item.get("name")
    if not isinstance(name, str) or name not in groups:
        raise ValueError(f"{at}{kind}: name must be one of the page's groups ({_group_names(groups)}), not {name!r}")
    return name


def _placed(at: str, item: Params, groups: Mapping[str, object]) -> tuple[str, dict[str, float]]:
    """A placed group's name and its x, y, s and rot, checked; `at` names its panel in an error."""
    name = _placed_name(at, item, groups)
    nums = {}
    for key, default, lo, hi in GROUP_PLACE:
        v = item.get(key, default)
        if not _finite(v) or not lo <= v <= hi:
            says = f"a number {'of degrees ' if key == 'rot' else ''}from {lo:.10g} to {hi:.10g}"
            raise ValueError(f"{at}group {name}: {key} must be {says}, not {v!r}")
        nums[key] = v
    return name, nums


def _page_layers(shared: Shared | None, where: str) -> dict[str, tuple[float, list[Any], dict[str, Any]]]:
    """The page's layers as the panel `where` sees them, checked, before its patches: each name's z, items and
    treatment, with `visible: false` where its `panels` leave the panel out. Errors name the page layer."""
    named = {}
    for name, layer in _named(f"{where}, page layers", shared and shared.layers).items():
        at = f"{where}, page layer {name}"
        layer = _layer_checked(at, layer)
        items = _items(at, layer.get("items"))
        for it in items:
            _item_kind(at, it)
            if isinstance(it, dict):
                _item_id(at, it)
        treat = {k: layer[k] for k in (*TREATMENT, "visible") if k in layer}
        if "panels" in layer and shared and shared.n not in _panels(at, layer["panels"], shared.count):
            treat["visible"] = False
        named[name] = (_layer_z(at, layer["z"]), items, treat)
    return named


def _anchored(treat: Params, anchor: Point | None) -> dict[str, Any]:
    """A layer's treatment as drawn: without `visible`, and with its `anchor`, else `anchor` (a page layer's
    default) if it has one. `anchor: null` means the default."""
    out = {k: v for k, v in treat.items() if k != "visible" and not (k == "anchor" and v is None)}
    if anchor is not None:
        out.setdefault("anchor", list(anchor))
    return out


def _layers(ps: Params, shared: Shared | None = None, where: str = "panel") -> list[Layer]:
    """A panel's (or an inset's) layers in drawing order: its own `background`, `under`, `figures` and `over` at
    z 0, 10, 20 and 30, then the page's layers (`shared`) with the panel's patches, then the panel's own named
    layers, all sorted by z; a tie keeps that order. A layer hidden in this panel (`visible: false`, or a page
    layer whose `panels` leave it out) isn't drawn. A screen close-up draws none: its scene is the screen."""
    if ps.get("screen") is not None:
        _page_layers(shared, where)   # checked here too, so a page of screen close-ups can't hide a bad one
        return []
    bg = ps.get("background")
    layers: list[Layer] = [("background", 0, [("background", bg)] if bg else [], {}),
                           ("under", 10, [("prop", it) for it in ps.get("under") or []], {}),
                           ("figures", 20, [("figure", fg) for fg in ps.get("figures", [])], {}),
                           ("over", 30, [("prop", it) for it in ps.get("over") or []], {})]
    if (shared is None or shared.layers is None) and ps.get("layers") is None:
        return layers
    named = _page_layers(shared, where)
    for name, layer in _named(f"{where}, layers", ps.get("layers")).items():
        at = f"{where}, layer {name}"
        if "panels" in (layer if isinstance(layer, dict) else {}):
            raise ValueError(f"{at}: panels is only taken on a page layer; a panel shows or hides it with visible")
        if name in named:
            layer = _layer_checked(at, layer, patch=True)
            z, items, treat = named[name]
            named[name] = (_layer_z(at, layer["z"]) if "z" in layer else z,
                           _patched(at, items, layer["items"]) if "items" in layer else items,
                           {**treat, **{k: layer[k] for k in (*TREATMENT, "visible") if k in layer}})
        else:
            layer = _layer_checked(at, layer)
            named[name] = (_layer_z(at, layer["z"]), _items(at, layer.get("items")),
                           {k: layer[k] for k in (*TREATMENT, "visible") if k in layer})
    anchors = shared.anchors if shared else {}
    layers += [(name, z, [(_item_kind(f"{where}, layer {name}", it), it) for it in items],
                _anchored(treat, anchors.get(name)))
               for name, (z, items, treat) in named.items() if treat.get("visible", True)]
    seen: dict[str, str] = {}
    for name, _, items, _ in layers:
        for kind, item in items:
            if isinstance(item, dict) and (i := _item_id(f"{where}, layer {name}", item)) is not None:
                if i in seen and not (name == seen[i] == "figures"):   # a panel's own figures may share one, as before
                    raise ValueError(f"{where}: two items in layer {name} share id {i!r}" if seen[i] == name else
                                     f"{where}: id {i!r} is in layer {seen[i]} and layer {name}"
                                     "; give one of them an id of its own")
                seen[i] = name
    named_items = [(name, z, [(kind, item if kind == "figure" else {k: v for k, v in item.items() if k != "id"})
                              for kind, item in items], treat) for name, z, items, treat in layers[len(RESERVED_LAYERS):]]
    return sorted(layers[:len(RESERVED_LAYERS)] + named_items, key=lambda layer: layer[1])   # ids drawn by none


def _figures(ps: Params, shared: Shared | None = None, where: str = "panel") -> list[Params]:
    """The figures a panel draws, from its layers, in drawing order."""
    return [item for _, _, items, _ in _layers(ps, shared, where) for kind, item in items if kind == "figure"]


def _background(bg: str | Params | None, style: str = "colour", where: str = "",
                swap: Mapping[str, str] = frozendict()) -> Markup:
    if not bg:
        return ""
    if isinstance(bg, str):
        return _styled(swapped(BACKGROUNDS[bg](), swap), style)
    return _drawn(BACKGROUNDS, bg, style, where, swap)


def _caption_box(pn: Params, c: Params) -> tuple[float, float, float, float, float, str]:
    """Where a caption's box goes on the page and how it is lettered: (x, y, w, h, size, font). width and height
    are px, or fractions of the panel when 1 or less."""
    bw, bh = pn["bbox"][2], pn["bbox"][3]
    w, size = c.get("width", 200), c.get("size", 12.5)
    w = w * bw if w <= 1 else w
    hh = c.get("height")
    hh = hh * bh if hh is not None and hh <= 1 else hh
    x, y = anchor(pn, c.get("at", "top-left"))
    corner = c.get("at", "top-left") if isinstance(c.get("at"), str) else "top-left"
    font = c.get("font", "fraunces")
    size, _, h = caption_layout(c["text"], w, size, hh, c.get("fit", False), font)
    if corner.endswith("right"):
        x -= w
    if corner.endswith("center"):
        x -= w / 2
    if corner.startswith("bottom"):
        y -= h
    return x, y, w, h, size, font


def _caption(pn: Params, c: Params) -> Markup:
    """A panel's caption, drawn in its box."""
    c = null_kept(c, CAPTION_DEFAULTS)
    x, y, w, h, size, font = _caption_box(pn, c)
    return caption(c["text"], x, y, w, italic=c.get("italic", True), fill=c.get("fill", "#FBF6EC"), size=size, height=h,
                   font=font)


def _font(page: Params, panel: Params, balloon: Params) -> str:
    """A balloon's lettering font: its own `font`, else its panel's, else the page's, else its panel's strip
    style's (`STYLE_FONTS`), else kalam."""
    style = panel.get("style", page.get("style"))
    styled = STYLE_FONTS.get(style, "kalam") if isinstance(style, str) else "kalam"
    return balloon.get("font", panel.get("font", page.get("font", styled)))


def _voice_checked(name: str, entry: Params) -> None:
    """A cast entry's `speaks` and `balloon`, checked: known language codes, and balloon defaults of `kind`,
    `size` and `shape` only."""
    if "speaks" in entry:
        languages(entry["speaks"], f"cast entry {name!r}: speaks")
    d = entry.get("balloon")
    if d is None:
        return
    if not isinstance(d, dict):
        raise ValueError(f"cast entry {name!r}: balloon must be a mapping with kind, size and shape, not {d!r}")
    refuse_unknown(f"cast entry {name!r}: balloon", d, BALLOON_DEFAULTS)
    if "kind" in d and d["kind"] not in BALLOON_KINDS:
        raise ValueError(f"cast entry {name!r}: balloon: kind must be one of {', '.join(BALLOON_KINDS)}, not {d['kind']!r}")
    if (why := shape_refused(d.get("shape"), d.get("kind"))) is not None:
        raise ValueError(f"cast entry {name!r}: balloon: {why}")
    _size_checked(f"cast entry {name!r}: balloon", d.get("size", 1))


def _positive(v: object) -> bool:
    """Whether `v` is a finite number above 0; a bool doesn't count as one, nor an int too big for a float."""
    return isinstance(v, (int, float)) and not isinstance(v, bool) and 0 < v <= sys.float_info.max


def _size_checked(what: str, v: object) -> None:
    """A balloon's or a caption's `size`, refused unless it is a number within `LETTERING_SIZES`."""
    low, high = LETTERING_SIZES
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not low <= v <= high:
        raise ValueError(f"{what}: size must be a number from {low} to {high}, not {v!r}")


def _caption_checked(what: str, c: Params) -> None:
    """A caption's `width`, `height` and `size`, checked. A `null` width or size is refused earlier (`NOT_NULL`);
    a `null` height is no height."""
    for key in ("width", "height"):
        if (v := c.get(key)) is not None and not _positive(v):
            raise ValueError(f"{what}: {key} must be a number above 0, not {v!r}")
    if (s := c.get("size")) is not None:
        _size_checked(what, s)


def _cast_name(cast: Params, ps: Params, speaker: str, shared: Shared | None = None, where: str = "panel") -> str:
    """The cast entry a balloon's `speaker` names: through a figure's `id`, the page's layers' figures (`shared`)
    included, or the cast member itself (an AI on a phone, or a speaker not drawn in the panel)."""
    whos: dict[Any, Any] = {fg.get("id", fg.get("who")): fg.get("who") for fg in _figures(ps, shared, where)}
    return whos.get(speaker, speaker)


def resolve_voices(spec: Params) -> dict[str, Any]:
    """The spec with each balloon's speaker's `balloon:` defaults filled in under the balloon's own keys, after
    checking every cast entry's `speaks` and `balloon`, every balloon and every caption's `width`, `height` and
    `size`. A new spec; the same again if resolved twice."""
    cast = spec.get("cast") or {}
    page = spec.get("page") or {}
    for name, entry in cast.items():
        _voice_checked(name, entry or {})
    panels = []
    for n, ps in enumerate(spec["panels"], 1):
        bs: list[dict[str, Any]] = []
        for b in ps.get("balloons", []):
            if "lang" in b and b["lang"] not in LANGUAGES:
                raise ValueError(f'balloon "{b["text"]}": lang: {b["lang"]!r} is not a language code; '
                                 f'use one of {", ".join(LANGUAGES)}')
            entry = (cast.get(_cast_name(cast, ps, b["speaker"], _shared(page, n, len(spec["panels"])), f"panel {n}"))
                     if "speaker" in b else None)
            bs.append(_balloon_checked(f"panel {n}, balloon {len(bs) + 1}{_quoted(b)}",
                                       _with_defaults((entry or {}).get("balloon") or {}, b)))
        for i, c in enumerate(ps.get("captions", []), 1):
            _caption_checked(f"panel {n}, caption {i}{_quoted(c)}", c)
        panels.append({**ps, "balloons": bs} if "balloons" in ps else ps)
    return {**spec, "panels": panels}


def _with_defaults(defaults: Params, b: Params) -> dict[str, Any]:
    """A balloon with its speaker's `balloon:` defaults under its own keys. A default `shape` doesn't reach a
    balloon whose kind draws a shape of its own (a burst, a thought, a chat line): a speaker who talks in
    rounded boxes still shouts in a burst."""
    merged = {**defaults, **b}
    if "shape" not in b and isinstance(kind := merged.get("kind"), str) and kind in OWN_SHAPE:
        merged.pop("shape", None)
    return merged


def _balloon_checked(what: str, b: Params) -> dict[str, Any]:
    """A balloon, its cast defaults filled in, with `italic: null` read as false and `shape: null` as an oval; a
    `kind` that isn't one of `BALLOON_KINDS` or `null` (normal), a non-boolean `italic`, a `width` that is neither
    a number above 0 nor `auto` (which a chat balloon can't take), a `size` outside `LETTERING_SIZES`, a `shape`
    other than `oval` or `rounded` or one its kind can't take, or a thought balloon run off panel, is an error
    naming it."""
    b = null_kept(b, BALLOON_FLAGS)
    if (kind := b.get("kind")) is not None and kind not in BALLOON_KINDS:
        raise ValueError(f"{what}: kind must be one of {', '.join(BALLOON_KINDS)}, not {kind!r}")
    if (why := shape_refused(b.get("shape"), b.get("kind"))) is not None:
        raise ValueError(f"{what}: {why}")
    if (w := b.get("width")) is not None:
        if w == "auto":
            if b.get("kind") == "chat":
                raise ValueError(f"{what}: a chat balloon can't take width: auto; screen text wraps to a share of "
                                 f"the screen, so give a number of px or a fraction of it")
        elif not _positive(w):
            raise ValueError(f"{what}: width must be a number above 0 or auto, not {w!r}")
    if (s := b.get("size")) is not None:   # a null is refused earlier (`NOT_NULL`)
        _size_checked(what, s)
    if not isinstance(b.get("italic", False), bool):
        raise ValueError(f"{what}: italic must be true or false, not {b['italic']!r}")
    if b.get("kind") == "thought" and "offpanel" in b:
        raise ValueError(f"{what}: a thought balloon can't take offpanel; a thought isn't heard from outside the panel")
    return b


def wrong_language(cast: Params, ps: Params, b: Params, shared: Shared | None = None,
                   where: str = "panel") -> str | None:
    """The lint's message for a line in a language its speaker doesn't speak, or None. Not checked: a line with
    no speaker, a speaker with no `speaks`, a chat line a person types (unless they answer on the panel's screen),
    and a line too short or mixed to guess."""
    if "speaker" not in b:
        return None
    name = _cast_name(cast, ps, b["speaker"], shared, where)
    entry = cast.get(name) or {}
    answers = isinstance(ps.get("screen"), dict) and ps["screen"].get("who") == name
    if "speaks" not in entry or (b.get("kind") == "chat" and entry.get("kind") != "ai" and not answers):
        return None
    lang = b.get("lang") or guess(b["text"])
    speaks = languages(entry["speaks"], "speaks")
    if lang is None or lang in speaks:
        return None
    return (f"line reads as {LANGUAGES[lang]} ({lang}), but {name} speaks {', '.join(speaks)}; "
            "set lang: on the balloon if the guess is wrong")


def _scenery(ps: Params, shared: Shared | None = None, where: str = "panel") -> Iterator[str | Params]:
    """Each background and prop a panel draws, the page's layers' (`shared`) and its inset's included: a string
    background as its name, the rest as their mappings."""
    for _, _, items, _ in _layers(ps, shared, where):
        yield from (item for kind, item in items if kind != "figure")
    if isinstance(ps.get("inset"), dict):
        yield from _scenery(ps["inset"], where=f"{where} inset")


def _types(ps: Params, shared: Shared | None = None, where: str = "panel") -> Iterator[str]:
    """The type of each background and prop a panel draws, the page's layers' (`shared`) and its inset's
    included."""
    yield from (item if isinstance(item, str) else str(item.get("type")) for item in _scenery(ps, shared, where))


def _ungrouped(items: Iterable[Any], groups: Mapping[str, list[Params]]) -> Iterator[Any]:
    """`items` with each placed or scattered group replaced by its items, once, groups within it too (`_groups`
    refuses a cycle)."""
    for it in items:
        name = it.get("name") if isinstance(it, dict) and it.get("type") in PLACED else None
        if isinstance(name, str) and name in groups:
            yield from _ungrouped(groups[name], groups)
        else:
            yield it


def _screen_lettered(s: object) -> bool:
    """Whether a panel's `screen:` letters anything in the chat font beyond its chat lines: a title bar, a banner or
    a meter or a battery (one of 0 included)."""
    return isinstance(s, dict) and bool(s.get("window") or s.get("banner") or s.get("meter") is not None
                                        or s.get("battery") is not None)


def fonts_css(spec: Params) -> str:
    """The Google Fonts URL for a page: the base families, plus Comic Neue and the chat sans if a balloon uses them
    (a balloon's font as `_font` resolves it, its style's included), and the watch's lettering if a prop is
    lettered in it."""
    spec = resolve_voices(spec)
    page = spec["page"]
    bs = [(ps, b) for ps in spec["panels"] for b in ps.get("balloons", [])]
    count = len(spec["panels"])
    items = list(_ungrouped([i for n, ps in enumerate(spec["panels"], 1)
                             for i in _scenery(ps, _shared(page, n, count), f"panel {n}")], _groups(page)))
    types = [i if isinstance(i, str) else str(i.get("type")) for i in items]
    sign_fonts = {i.get("font") for i in items if isinstance(i, dict) and i.get("type") == "sign"}
    under = spec.get("caption")
    comic_captions = (any(c.get("font") == "comic" for ps in spec["panels"] for c in ps.get("captions", []))
                      or (isinstance(under, dict) and under.get("font") == "comic"))
    chats = [b for _, b in bs if b.get("kind") == "chat"]
    used = ({f for f in sign_fonts if isinstance(f, str) and f in FONTS}
            | ({"comic"} if any(_font(page, ps, b) == "comic" for ps, b in bs) or comic_captions else set())
            | ({"atkinson"} if chats or any(_screen_lettered(ps.get("screen")) for ps in spec["panels"]) else set())
            | ({"encode"} if any(t in WATCH_TYPES for t in types) else set()))
    return fonts_url(used, italic={"atkinson"} if any(b.get("italic") for b in chats) else ())


MANTLE_INK = 1.0   # half the stroke round a cephalopod's mantle, at s=1 and above


def _mantle_drawn(p: Params) -> list[Point]:
    """A cephalopod's mantle outline pushed out to the outer edge of its stroke."""
    return outset(mantle_outline(p), MANTLE_INK*p.get("s", 1)/enlargement(p))


# a head as drawn, for tails and the lint; a cephalopod's is its mantle and side-on face, without fins or frill
OUTLINES: frozendict[str | None, Callable[[Params], list[Point]]] = frozendict(
    {None: head_silhouette, "cephalopod": _mantle_drawn})   # an AI has no head for a tail to land on


def _head(pose: Params | None, mp: Callable[[Point], Point]) -> list[Point] | None:
    """The outer edge of a figure's head as drawn, on the page, for a tail to stop short of and for the lint;
    None for an AI, or for no figure (a speaker who isn't drawn in the panel)."""
    if pose is None or pose.get("kind") not in OUTLINES:
        return None
    return [mp(pt) for pt in OUTLINES[pose.get("kind")](pose)]


SCREEN_KEYS = ("device", "state", "who", "window", "banner", "meter", "battery", "scroll")


def _screen(cast: Params, ps: Params) -> dict[str, Any] | None:
    """A panel's `screen:` checked, with what draws it: the device, and who answers on it, an AI whose lines sit by
    its mark or a person whose lines sit by their head. None for a panel that shows a scene."""
    s = ps.get("screen")
    if s is None:
        return None
    for k in ("camera", "figures", "background", "under", "over", "layers"):
        if k in ps:
            raise ValueError(f"a screen panel draws the device's screen itself, so it takes no {k}")
    if not isinstance(s, dict):
        raise ValueError(f"screen must be a mapping with device and who, such as {{device: phone, who: claudia}}, "
                         f"not {s!r}")
    refuse_unknown("screen", s, SCREEN_KEYS)
    if s.get("device") not in SCREEN_DEVICES:
        raise ValueError(f"screen: device must be one of {', '.join(SCREEN_DEVICES)}, not {s.get('device')!r}")
    who: Any = s.get("who")   # loose YAML until checked against the cast
    if who not in cast:
        raise ValueError(f"screen: no cast member {who!r}")
    ai = cast[who]
    if ai.get("kind") not in ("ai", None):
        raise ValueError(f"screen: {who} is a {ai.get('kind')}; a screen's who is an AI or a person")
    if ai.get("kind") is None:   # a person answering, their head beside their lines
        if "state" in s:
            raise ValueError(f"screen: state sets an AI's mark, and {who} is a person")
        pose = _pose(cast, {"who": who}, "screen")
        face, face_w, lc, state = portrait(**pose), PORTRAIT_W, pose.get("lc", INK), None
    else:
        ai = with_ai_mood(who, ai, {})
        state = s.get("state", ai.get("state", AI_DEF["state"]))
        if state not in STATES:
            raise ValueError(f"screen: state must be one of {', '.join(STATES)}, not {state!r}")
        q = ai_checked({**AI_DEF, **null_default({k: v for k, v in ai.items() if k not in NOT_DRAWN}, AI_DEF), "state": state})
        face, face_w, lc = mark(state, q["mark"], q["lc"], **look(q)), 30, q["lc"]
    meter, battery, banner = s.get("meter"), s.get("battery"), s.get("banner")
    for key, v in (("meter", meter), ("battery", battery)):
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 100):
            raise ValueError(f"screen: {key} must be a number from 0 to 100, a percentage, not {v!r}")
    if meter is not None and battery is not None:
        raise ValueError("screen: a meter and a battery take the same place; give one")
    if isinstance(banner, bool):
        raise ValueError(f"screen: banner must be text, not {banner!r}")
    scroll = s.get("scroll", False)
    if scroll is not None and not isinstance(scroll, bool):
        raise ValueError(f"screen: scroll must be true or false, not {scroll!r}")
    return dict(device=s["device"], who=who, state=state, face=face, face_w=face_w, lc=lc,
                window=window_checked(s.get("window"), s["device"]),
                banner=None if banner is None else str(banner), meter=meter if battery is None else battery,
                battery=battery is not None, scroll=bool(scroll))


CAMERA_KEYS = ("frame", "margin", "headroom", "zoom", "shot")
EXTENTS: frozendict[str | None, Callable[[Params, str], tuple[float, float, float, float]]] = frozendict(
    {None: person_extent, "ai": ai_extent, "cephalopod": ceph_extent})   # the box each kind is framed by


def _number(where: str, key: str, v: object, ok: Callable[[float], bool], says: str) -> float:
    """v, a finite number that `ok` takes; anything else is an error naming `key` and what it `says` it takes."""
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not ok(v):
        raise ValueError(f"{where}: camera: {key} must be {says}, not {v!r}")
    return v


def _framing(where: str, cam: Params, ps: Params, pn: Params, cast: Params, shared: Shared | None) -> tuple[float, float, float]:
    """A `camera: {frame, margin, headroom, zoom, shot}`: the camera that frames the named figures (each a
    figure's `id`, or its cast name) in panel `pn`, from the union of their boxes (`EXTENTS`). `headroom` defaults
    to a quarter of the panel when it has balloons or captions to letter above the figures, and to none
    without."""
    refuse_unknown(f"{where}: camera", cam, CAMERA_KEYS, "camera-framing")
    names = cam.get("frame")
    names = [names] if isinstance(names, str) else names
    if not isinstance(names, list) or not names or not all(isinstance(n, str) for n in names):
        raise ValueError(f"{where}: camera: frame must name one figure or a list of them, not {cam.get('frame')!r}")
    margin = .1 if cam.get("margin") is None else _number(where, "margin", cam["margin"], lambda v: 0 <= v < .5,
                                                         "a number from 0 up to 0.5")
    lettered = bool(ps.get("balloons") or ps.get("captions"))
    headroom = (.25 if lettered else 0) if cam.get("headroom") is None else _number(
        where, "headroom", cam["headroom"], lambda v: 0 <= v < .8, "a number from 0 up to 0.8")
    if 2*margin + headroom >= .95:
        raise ValueError(f"{where}: camera: a margin of {margin:g} on each side and headroom of {headroom:g} leave "
                         f"no room in the panel for the figures")
    zoom = None if cam.get("zoom") is None else _number(where, "zoom", cam["zoom"], lambda v: v > 0, "a number above 0")
    shot = "wide" if cam.get("shot") is None else cam["shot"]
    if shot not in SHOTS:
        raise ValueError(f"{where}: camera: shot must be one of {', '.join(SHOTS)}, not {shot!r}")
    figs = [(item.get("id"), item.get("who"), item) for _, _, items, _ in _layers(ps, shared, where)
            for kind, item in items if kind == "figure"]
    boxes = []
    for name in names:
        found = [item for i, w, item in figs if name in (i, w)]
        if not found:
            here = sorted({str(i if i is not None else w) for i, w, _ in figs})
            raise ValueError(f"{where}: camera: frame names {name!r}, which this panel doesn't draw; "
                             + (f"it draws {', '.join(here)}" if here else "it draws no figures"))
        for item in found:
            pose = _pose(cast, item, where)
            x0, y0, x1, y1 = EXTENTS[pose.get("kind")](pose, shot)
            if (d := double_checked(pose.get("double"))) is not None:   # its double floats `rise` higher
                y0 -= d["rise"]*pose.get("s", 1)
            boxes.append((x0, y0, x1, y1))
    box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    return framed(box, pn, margin, zoom, headroom)


def _cam(n: int | str, ps: Params, pn: Params, scr: Params | None, cast: Params = frozendict(),
         shared: Shared | None = None) -> tuple[float, float, float]:
    """Panel n's camera (counted from 1, or a name such as "panel 2 inset"): its own, a `frame` camera worked out
    from the figures it names (with the page's layers, `shared`), or for a screen panel one that leaves page
    coordinates as they are. With no panel (`pn` empty) a `frame` camera's zoom is 1: only its centre is wanted."""
    if scr is None:
        cam = ps.get("camera")
        if isinstance(cam, dict):
            return _framing(n if isinstance(n, str) else f"panel {n}", cam, ps, pn, cast, shared)
        if (not isinstance(cam, (list, tuple)) or len(cam) != 3
                or not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in cam)
                or cam[2] <= 0):
            where = n if isinstance(n, str) else f"panel {n}"
            raise ValueError(f"{where}: camera must be [x, y, zoom], finite numbers with a zoom above 0, or a mapping "
                             f"with frame, not {cam!r}")
        return cam[0], cam[1], cam[2]
    bx, by, bw, bh = pn["bbox"]
    return (bx + bw/2, by + bh/2, 1)


def _rows(ps: Params, pn: Params, scr: Params) -> list[LaidRow]:
    """A screen panel's chat lines, laid out on its screen in order (see `screen.chat_rows`)."""
    rows = []
    for b in ps.get("balloons", []):
        if b.get("kind") != "chat":
            continue
        if "at" in b:
            raise ValueError(f'chat line "{b["text"]}": chat lines on a screen stack in order, so it takes no at')
        if b.get("italic"):
            raise ValueError(f'chat line "{b["text"]}": a screen letters its chat lines as the app does, so it takes '
                             f'no italic')
        rows.append((b["text"], b.get("speaker") == scr["who"], b.get("width"), b.get("size", 14)))
    return chat_rows(rows, pn["bbox"], scr["device"], scr["window"], scr["banner"], scr["meter"], scr["scroll"])


def _scrolled_off(ps: Params, pn: Params, scr: Params | None) -> set[int]:
    """The indices, among a screen panel's balloons, of the chat lines a scrolled chat has pushed wholly or partly
    above the top of the chat, where its clip hides them."""
    if not scr or not scr["scroll"]:
        return set()
    _, top, _, _ = chat_clip(pn["bbox"], scr["device"], scr["window"], scr["banner"], scr["meter"])
    chat = [i for i, b in enumerate(ps.get("balloons", [])) if b.get("kind") == "chat"]
    return {i for i, (b, _, _) in zip(chat, _rows(ps, pn, scr)) if min(y for _, y in b["outline"]) < top - .5}


def _balloons(page: Params, ps: Params, poses: Mapping[str | None, Params], mp: Callable[[Point], Point], pn: Params,
              scr: Params | None = None, shifts: Mapping[str | None, Point] = frozendict()) -> list[dict[str, Any]]:
    """A panel's balloons, as `lettering.balloon` lays them out on the page; mp maps scene points to the page, and
    `shifts` moves a figure in a parallax layer. A speaker's tail stops short of the speaker's head. On a screen,
    chat lines are its rows."""
    bs = []
    rows = iter(_rows(ps, pn, scr) if scr else [])
    for b in ps.get("balloons", []):
        if scr and b.get("kind") == "chat":
            bs.append(next(rows)[0])
            continue
        cx, cy = anchor(pn, b["at"])
        target = off = avoid = None
        if "speaker" in b:
            who = b["speaker"]
            holder = who if who in poses else next(   # an AI shown on a phone speaks from its holder's hand
                (k for k, p in poses.items() if p.get("screen") == who and phone_hand(p.get("hold"))), None)
            m = _moved(mp, shifts.get(holder, (0, 0)))
            target = m(_voice(poses, who))
            avoid = _head(poses.get(who), m)
        elif "tail_to" in b:
            target = mp(tuple(b["tail_to"]))
        if "offpanel" in b:
            off = anchor(pn, b["offpanel"])
        bs.append(balloon(b["text"], cx, cy, b.get("width", 150), target, kind=b.get("kind", "normal"),
                          size=b.get("size", 14), offpanel=off, font=_font(page, ps, b), avoid=avoid,
                          italic=b.get("italic", False), panel_w=pn["bbox"][2], shape=b.get("shape") or "oval"))
    return bs


def _widow(b: Params, drawn: Params) -> str | None:
    """The lint's message for a balloon of three lines or more, at a `width` of px, whose last line is one word
    set alone, or None. A balloon with `width: auto` or none, and a chat balloon, is left to its own wrapping."""
    w, lines = b.get("width"), drawn.get("lines", ())
    if isinstance(w, bool) or not isinstance(w, (int, float)) or len(lines) < 3 or len(lines[-1].split()) != 1:
        return None
    words = lone(b["text"].upper(), lines)
    return (f"{words[-1]} is a line of its own at the end of a balloon of {len(lines)} lines; try width: auto"
            if words and lines[-1].split()[0].strip("*") == words[-1] else None)


def lint(spec: Params) -> list[str]:
    """Lettering problems on the page, as messages naming the panel (counted from 1) and the balloon's opening
    words: a tail that ends on a head or crosses another balloon, and a balloon that touches its panel border or a caption.
    With a `mobile:` block its layout is checked too, its messages starting `mobile: `. Rendering doesn't depend
    on it; `comicspec render` prints what it finds."""
    _spec_checked(spec)
    found = _lint(spec)
    if spec.get("mobile") is not None:
        found += [f"mobile: {msg}" for msg in _lint(_mobile(spec))]
    return found


def _lint(spec: Params) -> list[str]:
    """`lint` for one layout."""
    spec = resolve_voices(spec)
    page = spec["page"]
    panels, _ = layout(page["tiers"], page.get("width", 1216), page.get("gutter_x", 14), page.get("gutter_y", 18))
    cast, out = spec.get("cast", {}), []
    anchors = _anchors(spec)
    for n, (pn, ps) in enumerate(zip(panels, spec["panels"]), 1):
        scr = _screen(cast, ps)
        sh = _shared(page, n, len(spec["panels"]), anchors)
        cam = _cam(n, ps, pn, scr, cast, sh)
        mp, _ = camera(pn, cam)
        placed = [(fg.get("id", fg.get("who")), _pose(cast, fg, f"panel {n}"),
                   _parallax_shift(f"panel {n}, layer {name}", treat, cam))
                  for name, _, items, treat in _layers(ps, sh, f"panel {n}") for kind, fg in items if kind == "figure"]
        poses = {name: pose for name, pose, _ in placed}
        shifts = {name: shift for name, _, shift in placed}
        heads = [(name, h) for name, pose, shift in placed   # unnamed figures too
                 if (h := _head(pose, _moved(mp, shift))) is not None]
        bs = _balloons(page, ps, poses, mp, pn, scr, shifts)
        border = page.get("border_width", 3) if pn["border"] else 0
        boxes = [(x, y, x + w, y + h) for x, y, w, h, _, _ in
                 (_caption_box(pn, null_kept(c, CAPTION_DEFAULTS)) for c in ps.get("captions", []))]
        hidden = _scrolled_off(ps, pn, scr)   # under the title bar by design, so not the lettering's fault
        found = [(i, msg) for i, msg in problems(bs, heads, pn["poly"], border, boxes) if i not in hidden]
        found += [(i, msg) for i, b in enumerate(ps.get("balloons", [])) if (msg := _widow(b, bs[i]))]
        found += [(i, msg) for i, b in enumerate(ps.get("balloons", []))
                  if (msg := wrong_language(cast, ps, b, _shared(page, n, len(spec["panels"])), f"panel {n}"))]
        for i, msg in found:
            out.append(f'panel {n},{_quoted(ps["balloons"][i])}: {msg}')
    return out


INSET_KEYS = ("at", "w", "h", "margin", "border", "camera", "background", "under", "figures", "over", "style")


def _inset(where: str, pn: Params, ps: Params) -> tuple[dict[str, Any], Params] | None:
    """A panel's `inset:` checked: the inset's own panel, placed in a corner of `pn`, and its spec. None for a panel
    with no inset."""
    ins = ps.get("inset")
    if ins is None:
        return None
    if not isinstance(ins, dict):
        raise ValueError(f"{where}: inset must be a mapping with at, w, h and a camera, not {ins!r}")
    for k in ins:
        if k in ("balloons", "captions"):
            raise ValueError(f"{where} inset takes no {k}; letter the panel round it instead")
        if k == "inset":
            raise ValueError(f"{where} inset can't hold an inset of its own")
    refuse_unknown(f"{where} inset", ins, INSET_KEYS, "insets")
    refuse_null(f"{where} inset", ins, NOT_NULL["inset"])
    return inset_panel(pn, ins.get("at", "top-right"), ins.get("w", .3), ins.get("h", .3), ins.get("margin", 10),
                       True if ins.get("border") is None else ins["border"], f"{where} inset"), ins


@dataclass(frozen=True)
class Scenery:
    """How a layer draws its backgrounds and props: in strip style `style`, errors starting `at`, colours swapped by
    `swap`, in the panel's `line` (None for the style's own), lit from `lit`, under a camera at zoom `k`, with the
    page's `groups`; `scale` is the page's pixels to a unit of the items, the zoom times any group's `s`. `hand` is how
    much of a hand's line they take unless they say."""
    style: str
    at: str
    swap: Mapping[str, str]
    line: str | None
    lit: str | None
    k: float
    groups: Mapping[str, list[Params]]
    scale: float
    hand: float = 0
    dark: Box | None = None   # what of the scene the panel shows, where a lit `noir` room is drawn in low key


def _sized(item: Any, scale: float) -> Any:
    """A `painting`, or a `greatwave` traced, that gives no `detail`, with the level its width on the page needs
    (`shown`): its widest sheet (`painting.widest`), or the print, at `scale`. One the drawer would refuse is left
    for it to refuse by name."""
    if not isinstance(item, dict) or item.get("detail") is not None:
        return item
    named = item.get("type")
    if named == "painting":
        try:
            w = widest(**{k: item[k] for k in ("w", "work", "frame", "mount") if k in item})
        except ValueError:
            return item
    elif named == "greatwave" and item.get("source") == "trace":
        w = PRINT_W
    else:
        return item
    return {**item, "detail": shown(w*abs(scale))}


def _scenery_art(kind: str, item: Any, sc: Scenery) -> Markup:
    """A background's or prop's art in its layer (`sc`), marked with the `hand` it takes where that isn't its layer's
    (`handline.drawn`). A quoted artwork, a framed print and a light take none."""
    own = _hand(f"{sc.at}{item.get('type')}", item) if isinstance(item, dict) else None
    hand = sc.hand if own is None else own
    named = item.get("type") if isinstance(item, dict) else item
    if named in handline.UNPENNED or named == "greatwave" and isinstance(item, dict) and item.get("source") in ("scan", "trace"):
        hand = 0
    art = _item_art(kind, item, replace(sc, hand=hand))
    return art if hand == sc.hand else handline.marked(art, hand)


def _item_art(kind: str, item: Any, sc: Scenery) -> Markup:
    """A background's or prop's art in its layer (`sc`): in its own style, else the layer's, and in the panel's
    line, else its style's. A placed or scattered group draws each of its items so, inside its transforms."""
    if kind != "background" and isinstance(item, dict) and item.get("type") in PLACED:
        return _scatter_art(item, sc) if item["type"] == SCATTER else _group_art(item, sc)
    named, its = (item.get("type"), item.get("style", sc.style)) if isinstance(item, dict) else (item, sc.style)
    # its panel's line, else its own style's, as `_drawn` draws it
    line = sc.line or (STYLE_LINES.get(its) if isinstance(its, str) else None)
    if line and kind != "background" and isinstance(item, dict) and named == "page" \
            and isinstance(item.get("figure"), dict):
        sheet = {"line": line, **({"light": sc.lit} if sc.lit else {}), **item["figure"]}
        item = {**item, "figure": sheet}   # the figure on a sheet of paper is drawn in the style's line too
    item = _sized(item, sc.scale)
    art = (_background(item, sc.style, sc.at, sc.swap) if kind == "background"
           else _drawn(PROPS, item, sc.style, sc.at, sc.swap))
    pal = PALETTES.get(its) if isinstance(its, str) else None
    lined = lambda svg: (svg if isinstance(named, str) and named in UNLINED
                         else scenery(svg, line, sc.k, sc.lit, pal(INK, "stroke") if pal else INK))
    if kind == "background" and its == "noir" and sc.lit and sc.dark and named in ROOMS:
        plain = {**(item if isinstance(item, dict) else {"type": item}), "style": "colour"}
        room = recoloured(_drawn(BACKGROUNDS, plain, "colour", sc.at, sc.swap), noir_dark, KEYLINES["noir"])
        return lowkey(lined(room), lined(art), sc.dark, sc.lit)
    return lined(art)


def _group_art(item: Params, sc: Scenery) -> Markup:
    """A placed group: its items drawn in its `style` (else the layer's) with its `recolour` over the layer's,
    inside `translate(x y) rotate(rot) scale(s)`, then filtered as one by its `degrade` and `saturate`."""
    name, n = _placed(sc.at, item, sc.groups)
    at = f"{sc.at}group {name}"
    art, finished = _items_art(item, sc, name, at, n["s"])
    turn = f" rotate({n['rot']:g})" if n["rot"] else ""
    return finished(E("g", art, transform=f"translate({n['x']:g} {n['y']:g}){turn} scale({n['s']:g})"))


def _scatter_art(item: Params, sc: Scenery) -> Markup:
    """A scatter: its group drawn once, as a placed group's items are, at the detail its largest copy needs, then
    repeated at each of its `copies`, and filtered as one."""
    name = _placed_name(sc.at, item, sc.groups)
    at = f"{sc.at}scatter {name}"
    placed = copies(at, item, _clip(at, item["inside"], "inside") if "inside" in item else None)
    art, finished = _items_art(item, sc, name, at, max(c.s for c in placed))
    return finished("".join(E("g", art, transform=f"translate({c.x:g} {c.y:g})" + (f" rotate({c.rot:g})" if c.rot else "")
                                                  + f" scale({c.s:g})") for c in placed))


def _items_art(item: Params, sc: Scenery, name: str, at: str, s: float) -> tuple[Markup, Callable[[Markup], Markup]]:
    """The items of the group `name` that `item` places or scatters, drawn for a copy at scale `s` in its `style` and
    `recolour`, and what lays its `degrade` and `saturate` over the copies as one."""
    style = _style(at, item.get("style", sc.style))
    swap = {**sc.swap, **_recolour(at, item)}
    d, sat = item.get("degrade", 0), item.get("saturate", 1)
    for key, v in (("degrade", d), ("saturate", sat)):
        if not _finite(v) or not 0 <= v <= 1:
            raise ValueError(f"{at}: {key} must be a number from 0 to 1, not {v!r}")
    inner = Scenery(style, f"{at}, ", swap, sc.line, sc.lit, sc.k, sc.groups, sc.scale*s, sc.hand)
    try:
        art = "".join(_scenery_art("prop", it, inner) for it in sc.groups[name])
    except ValueError as e:   # a drawer's own check (`shape: fill must be …`) told where it is
        if not str(e).startswith(at):
            e.args = (f"{at}, {e}", *e.args[1:])
        raise
    return art, lambda svg: _saturated(_degraded(svg, d), sat)


def _shot(where: str, i: int, pn: Params, ps: Params, page: Params, cast: Params, style: str,
          shared: Shared | None = None, light: str | None = None, low_key: bool | None = None,
          hand: float | None = None) -> dict[str, Any]:
    """What compose needs to draw one panel or inset (`where` names it in an error, and it is the page's `i`th
    shot, counted from 0): its scene in `style`, with the page's layers (`shared`) for a panel, its camera, its
    lettering, and the clip paths its layers use, each named `cp{i}-<layer>`."""
    scr = _screen(cast, ps)
    cam = _cam(where, ps, pn, scr, cast, shared)
    poses: dict[str | None, Params] = {}
    runs: list[Markup] = []   # the scene's art, in drawing order, its ink lines as wide whatever the zoom and a large figure's `s`
    flat: list[Markup] = []   # background and prop art since the last figure, evened as one
    even = lambda svg: even_lines(svg, cam[2], {INK})
    at = f"{where}, "
    clips: list[Markup] = []
    shifts: dict[str | None, Point] = {}   # how far each figure in a parallax layer is moved, for its tails
    (_, _, bw, bh), (cx, cy, k) = pn["bbox"], cam
    low = next((v for v in (_low_key(where, ps), low_key, _low_key("page", page)) if v is not None), True)
    penned = next((v for v in (_hand(where, ps), hand, _hand("page", page)) if v is not None), 0)
    isolate = False   # a blended layer mixes only with its own panel
    groups = _groups(page)
    for name, _, items, treat in _layers(ps, shared, where):
        st = treat.get("style", style)
        swap = _recolour(f"{where}, layer {name}", treat)
        shift = _parallax_shift(f"{where}, layer {name}", treat, cam)
        treated = bool(items) and (treat.get("saturate", 1) < 1 or treat.get("degrade", 0) > 0
                                   or treat.get("opacity", 1) < 1 or treat.get("clip") is not None
                                   or treat.get("blend") is not None or shift != (0, 0))
        isolate = isolate or (bool(items) and treat.get("blend") is not None)
        if name == "figures" or treated:
            runs.append(even("".join(flat)))
            flat = []
        start = len(runs)
        for kind, item in items:
            if kind == "figure":
                runs.append(even("".join(flat)))
                flat = []
                pose = _pose(cast, item, where)
                poses[item.get("id", item.get("who"))] = pose
                shifts[item.get("id", item.get("who"))] = shift
                with _naming(where, item.get("who")):
                    fs = _figure_style(cast, item, st)
                if (drawn_in := _line(where, ps) or STYLE_LINES.get(fs)) and pose.get("line") is None \
                        and _kind(pose) is not KINDS["ai"]:
                    pose["line"] = drawn_in   # its panel's, then its style's; an AI is a mark on a device, with no line
                if pose.get("light") is None and _kind(pose) is not KINDS["ai"]:   # nor a lit side
                    if (lit := _light(where, ps) or light or _light("page", page)) is not None:
                        pose["light"] = lit   # the panel's, an inset's panel's (`light`), then the page's
                hair = pose.get("hair") or (DEF["hair"] if _kind(pose) is KINDS[None] else None)   # a person's, given or not
                who = item.get("who")
                with _naming(where, who):
                    own = {**swap, **_recolour(f"{who}", cast.get(who) or {}), **_recolour(f"{who}", item)}
                def through(c: str) -> str:   # a colour as recoloured
                    return own.get(hex6(c), c) if HEX.fullmatch(c) else c
                with _naming(where, who):
                    art = _draw({**pose, "zoom": cam[2]} if _kind(pose) is KINDS[None] else pose)   # a person's hands show their fingers once large
                drawn = _styled(swapped(art, own), fs,
                                keep=frozenset({through(hair).upper()} if isinstance(hair, str) else ()))
                inks = {through(c) for c in _inks(pose)}
                if pal := PALETTES.get(fs):   # its inks as the style redraws them
                    inks = {pal(c, "stroke") for c in inks} - {"#FFFFFF"}
                evened = even_lines(drawn, cam[2]*enlargement(pose), inks)   # each figure with its own inks, and for its own size
                with _naming(where, who):
                    own_hand = _figure_hand(cast, item, 0 if _kind(pose) is KINDS["ai"] else penned)
                runs.append(evened if own_hand == penned else handline.marked(evened, own_hand))
            else:
                lit = _light(where, ps) or light or _light("page", page)
                left, top = cx - bw/2/k - shift[0], cy - bh/2/k - shift[1]   # the panel, as its layer is moved
                view = (left, top, left + bw/k, top + bh/k) if low else None
                flat.append(_scenery_art(kind, item, Scenery(st, at, swap, _line(where, ps), lit, k, groups, k, penned, view)))
        if treated:
            runs.append(even("".join(flat)))
            flat = []
            clip_id = None
            if treat.get("clip") is not None:
                clip_id = f"cp{i}-{name}"
                outline = poly(_clip(f"{where}, layer {name}", treat["clip"]))
                clips.append(markup(t'<clipPath id="{clip_id}"><path d="{outline}"></path></clipPath>'))
            runs[start:] = [_treated("".join(runs[start:]), treat, clip_id, shift)]
    runs.append(even("".join(flat)))
    isolate = isolate or any("mix-blend-mode:" in run for run in runs)   # nor does an item that blends itself, a light
    if scr:
        art = screen_art(pn["bbox"], scr["device"], scr["lc"], scr["window"], scr["banner"], scr["meter"], scr["battery"])
        if scr["scroll"]:   # the chat's clip, in page coordinates as the rows are
            cx, cy, cw, ch = chat_clip(pn["bbox"], scr["device"], scr["window"], scr["banner"], scr["meter"])
            clips.append(markup(t'<clipPath id="cs{i}"><rect x="{f(cx)}" y="{f(cy)}" width="{f(cw)}" '
                                t'height="{f(ch)}"></rect></clipPath>'))
        scene = _styled(art, style)
    else:
        scene = handline.drawn("".join(runs), penned, cam[2])
    for b in ps.get("balloons", []):
        if "speaker" in b and "tail_to" in b:
            raise ValueError(f'balloon "{b["text"]}": speaker and tail_to both aim the tail; keep one')

    def ink(mp: Callable[[Point], Point], pn: Params, ps: Params = ps, poses: Mapping[str | None, Params] = poses,
            scr: Params | None = scr) -> Markup:
        bs = _balloons(page, ps, poses, mp, pn, scr, shifts)
        if scr:
            spoken = [b for b, src in zip(bs, ps.get("balloons", [])) if src.get("kind") != "chat"]
            rows = draw_rows(_rows(ps, pn, scr), scr["face"], scr["face_w"], scr["lc"])
            if scr["scroll"]:
                rows = markup(t'<g clip-path="url(#cs{i})">{rows}</g>')
            lettered = rows + (letter(*spoken) if spoken else "")
        else:
            lettered = letter(*bs)
        return lettered + "".join(_caption(pn, c) for c in ps.get("captions", []))

    return dict(scene=scene, cam=cam, ink=ink, clips="".join(clips), isolate=isolate)


MOBILE_KEYS = ("width", "gutter_x", "gutter_y", "tiers", "panels", "caption")
MOBILE_PANEL_KEYS = ("camera", "balloons", "captions")
MOBILE_BALLOON_KEYS = ("at", "width", "size")
MOBILE_CAPTION_KEYS = ("at", "width", "height", "size", "fit")
MOBILE_PAGE = frozendict(width=360, gutter_x=10, gutter_y=12)   # a phone's column, 375 px less the page's margins
VIEWS = ("desktop", "mobile")
MOBILE_IDS = "m-"   # the prefix on the mobile copy's ids, so both copies can share an HTML page


def _list_camera(cam: object) -> bool:
    """Whether `cam` is a valid [x, y, zoom] camera."""
    return (isinstance(cam, (list, tuple)) and len(cam) == 3
            and all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in cam)
            and cam[2] > 0)


def _contained(cam: Sequence[float], was: Params, now: Params) -> list[float]:
    """A list camera moved from panel `was` to panel `now`: the same centre, its zoom scaled so that all the first
    panel showed still shows in the second ("contain")."""
    _, _, w0, h0 = was["bbox"]
    _, _, w1, h1 = now["bbox"]
    return [cam[0], cam[1], cam[2] * min(w1 / w0, h1 / h0)]


def _overrides(where: str, given: object, base: object, keys: tuple[str, ...]) -> list[Any]:
    """A panel's balloons or captions with the mobile layout's overrides laid over them by place: `given` is a list
    of mappings of `keys` (or null, keeping that one as it is), no longer than `base`."""
    base = list(base) if isinstance(base, list) else []
    if given is None:
        return base
    what = where.rsplit(" ", 1)[-1]
    if not isinstance(given, list):
        raise ValueError(f"{where} must be a list, one entry per {what[:-1]} in order, not {given!r}")
    if len(given) > len(base):
        raise ValueError(f"{where} lists {len(given)} but the panel has {len(base)} {what}")
    out = []
    for i, (b, o) in enumerate(zip(base, [*given, *[None] * (len(base) - len(given))]), 1):
        if o is None or not isinstance(b, dict):
            out.append(b)
            continue
        if not isinstance(o, dict):
            raise ValueError(f"{where[:-1]} {i}{_quoted(b)} must be a mapping of {', '.join(keys)}, not {o!r}")
        what = f"{where[:-1]} {i}{_quoted(b)}"
        refuse_unknown(what, o, keys, "mobile")
        out.append({**b, **{k: _override(what, k, v) for k, v in o.items() if v is not None}})
    return out


def _override(what: str, key: str, v: object) -> object:
    """A mobile override's value, checked: `at` a corner name or two finite numbers, `fit` true or false, `size`
    within `LETTERING_SIZES`, and `width` and `height` finite numbers above 0, a balloon's `width` also `auto`."""
    big = sys.float_info.max   # compared, not math.isfinite'd, which overflows on an int too big for a float
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and -big <= x <= big
    if key == "at":
        corner = isinstance(v, str) and len(p := v.split("-")) == 2 and p[0] in CORNER_Y and p[1] in CORNER_X
        if not corner and not (isinstance(v, list) and len(v) == 2 and all(num(x) for x in v)):
            raise ValueError(f"{what}: at takes a corner name such as top-left, or [x, y] fractions of the panel, "
                             f"not {v!r}")
    elif key == "fit":
        if not isinstance(v, bool):
            raise ValueError(f"{what}: fit must be true or false, not {v!r}")
    elif key == "width" and v == "auto" and ", balloon " in what:
        pass   # a balloon takes the width that balances its lines; a chat balloon is refused once merged
    elif key == "size":
        _size_checked(what, v)
    elif not _positive(v):
        auto = " or auto" if key == "width" and ", balloon " in what else ""
        raise ValueError(f"{what}: {key} must be a number above 0{auto}, not {v!r}")
    return v


def _mobile(spec: Params) -> dict[str, Any]:
    """The spec as its mobile layout draws it: the page's width, gutters and tiers from `mobile:`, each panel's
    camera, balloons and captions overridden where `mobile.panels` says (by panel number, from 1), and every other
    list camera, an inset's too, scaled to contain what the desktop panel showed. A `frame` camera refits itself."""
    m = spec.get("mobile")
    if m is None:
        raise ValueError("the spec has no mobile: block, so it has no mobile layout")
    if not isinstance(m, dict):
        raise ValueError(f"mobile must be a mapping with tiers, not {m!r}")
    refuse_unknown("mobile", m, MOBILE_KEYS, "mobile")
    refuse_null("mobile", m, NOT_NULL["mobile"])
    if "tiers" not in m:
        raise ValueError("mobile: needs tiers, its own page layout of the spec's panels")
    geo = {}
    for k, default in MOBILE_PAGE.items():
        v = m.get(k, default)
        if (isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
                or not (v > 0 if k == "width" else v >= 0)):
            raise ValueError(f"mobile: {k} must be a number {'above 0' if k == 'width' else 'from 0'}, not {v!r}")
        geo[k] = v
    page = spec["page"]
    desk, _ = layout(page["tiers"], page.get("width", 1216), page.get("gutter_x", 14), page.get("gutter_y", 18))
    mob, _ = layout(m["tiers"], geo["width"], geo["gutter_x"], geo["gutter_y"])
    count = len(spec["panels"])
    if len(mob) != count:
        raise ValueError(f"mobile: its tiers lay out {len(mob)} panels but the spec has {count}")
    given = {} if m.get("panels") is None else m["panels"]
    if not isinstance(given, dict):
        raise ValueError(f"mobile: panels must be a mapping from panel number to its overrides, not {given!r}")
    numbered: dict[int, Any] = {}
    for n, o in given.items():   # a JSON spec's keys are strings: "3" is panel 3
        num: object = int(n) if isinstance(n, str) and n.isascii() and n.isdigit() else n
        if isinstance(num, bool) or not isinstance(num, int) or not 1 <= num <= count:
            raise ValueError(f"mobile: panels: {n!r} isn't a panel; number them from 1 to {count}")
        if num in numbered:
            raise ValueError(f"mobile: panels: panel {num} is given twice")
        numbered[num] = o
    given = numbered
    panels = []
    for n, (ps, was, now) in enumerate(zip(spec["panels"], desk, mob), 1):
        o = given.get(n) or {}
        where = f"mobile: panel {n}"
        if not isinstance(o, dict):
            raise ValueError(f"{where} must be a mapping of {', '.join(MOBILE_PANEL_KEYS)}, not {o!r}")
        refuse_unknown(where, o, MOBILE_PANEL_KEYS, "mobile")
        if not isinstance(ps, dict):
            panels.append(ps)
            continue
        ps = dict(ps)
        if o.get("camera") is not None:
            ps["camera"] = o["camera"]
        elif _list_camera(ps.get("camera")):
            ps["camera"] = _contained(ps["camera"], was, now)
        for key, keys in (("balloons", MOBILE_BALLOON_KEYS), ("captions", MOBILE_CAPTION_KEYS)):
            if key in ps or o.get(key) is not None:
                ps[key] = _overrides(f"{where}, {key}", o.get(key), ps.get(key), keys)
        if isinstance(ps.get("inset"), dict) and _list_camera(ps["inset"].get("camera")):
            before, after = _inset(f"panel {n}", was, ps), _inset(f"panel {n}", now, ps)
            assert before is not None and after is not None
            ps["inset"] = {**ps["inset"], "camera": _contained(ps["inset"]["camera"], before[0], after[0])}
        panels.append(ps)
    out = {**spec, "page": {**page, **geo, "tiers": m["tiers"]}, "panels": panels}
    if (mc := m.get("caption")) is not None:   # the caption beneath the panels, at the phone's size
        base = spec.get("caption")
        if base is None:
            raise ValueError("mobile: caption: the spec has no caption to resize")
        if not isinstance(mc, dict):
            raise ValueError(f"mobile: caption must be a mapping of {', '.join(MOBILE_BENEATH_KEYS)}, not {mc!r}")
        refuse_unknown("mobile: caption", mc, MOBILE_BENEATH_KEYS, "mobile")
        out["caption"] = {**(base if isinstance(base, dict) else {"text": base}), **mc}
    return out


# a gradient's opening tag must not close itself, or the match would run on to the next gradient's end
ONCE = re.compile(r'<clipPath id="[^"]+">.*?</clipPath>'
                  r'|<(linearGradient|radialGradient|pattern|mask) id="[^"]+"[^>]*(?<!/)>.*?</\1>', re.S)


def _once(svg: Markup) -> Markup:
    """svg with each clip path, gradient, pattern and mask defined once. A figure names its clips by what they hold (a
    head's in `figure.head`, a shadow's or a hatched part's beside them), and a shape's gradient or pattern fill is
    named by what it draws (`shape.FILL_ID`), so two figures drawn alike, or one fill drawn in two panels, define the same one:
    a definition that repeats an earlier one to the letter, id included, goes, and its uses find the first."""
    seen: set[str] = set()
    def one(m: re.Match[str]) -> str:
        if m[0] in seen:
            return ""
        seen.add(m[0])
        return m[0]
    return ONCE.sub(one, svg)


def _prefixed(svg: Markup, prefix: str) -> Markup:
    """svg with `prefix` on each id it defines and on each reference to one (`url(#…)`, `href="#…"`, an
    animation's `begin` on a click), looked for only inside tags, so lettering that reads `url(#t1)` stays as
    written. An id an animation begins on takes the prefix without its hyphens: browsers don't find
    `m-panel2.click`, escaped or not."""
    ids = set(re.findall(r'<[^<>]*?\sid="([^"]+)"', svg))
    clicked = set(re.findall(r';([\w]+)\.click', svg))
    ref = re.compile(r'(\sid="|url\(#|href="#|;(?=\w+\.click))([^")\s;.+]+)')
    def one(r: re.Match[str]) -> str:
        if r[2] not in ids:
            return r[0]
        return r[1] + (prefix.replace("-", "") if r[2] in clicked else prefix) + r[2]
    return re.sub(r"<[^<>]*>", lambda tag: ref.sub(one, tag[0]), svg)


def _view(view: str) -> str:
    if view not in VIEWS:
        raise ValueError(f"the layout is {' or '.join(VIEWS)}, not {view!r}")
    return view


def _beneath(spec: Params, width: float) -> tuple[Markup, float] | None:
    """The spec's top-level `caption`, checked and set beneath a page `width` wide: its markup and height, or
    None if the spec has none. It is the caption's text, or a mapping of `BENEATH_KEYS`."""
    c = spec.get("caption")
    if c is None:
        return None
    if isinstance(c, str):
        c = {"text": c}
    if not isinstance(c, dict):
        raise ValueError(f"caption must be its text, or a mapping of {', '.join(BENEATH_KEYS)}, not {c!r}")
    refuse_unknown("caption", c, BENEATH_KEYS, "a-caption-beneath-the-panels")
    text, size, fill = c.get("text"), c.get("size", 22), c.get("fill", "#F4F1EC")
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f"caption: text must be the caption's words, not {text!r}")
    if isinstance(size, bool) or not isinstance(size, (int, float)) or not 6 <= size <= 96:
        raise ValueError(f"caption: size must be a number from 6 to 96, not {size!r}")
    if not isinstance(fill, str) or not HEX.fullmatch(fill):
        raise ValueError(f"caption: fill must be a hex colour such as #F4F1EC, not {fill!r}")
    italic = c.get("italic")
    if italic is not None and not isinstance(italic, bool):
        raise ValueError(f"caption: italic must be true or false, not {italic!r}")
    return beneath(text, width, size, c.get("font", "fraunces"), True if italic is None else italic, fill)


def render(spec: Params, view: str = "desktop") -> tuple[Markup, float, float]:
    """Return (svg_inner, width, height), for the desktop page or the `mobile:` layout (`view`), whose ids carry
    the prefix MOBILE_IDS."""
    _spec_checked(spec)
    if _view(view) == "mobile":
        inner, w, h = render(_mobile(spec))
        return _prefixed(inner, MOBILE_IDS), w, h
    spec = resolve_voices(spec)
    page = spec["page"]
    width = page.get("width", 1216)
    panels, height = layout(page["tiers"], width, page.get("gutter_x", 14), page.get("gutter_y", 18))
    cast = spec.get("cast", {})
    if len(spec["panels"]) != len(panels):
        raise ValueError(f"layout has {len(panels)} panels but spec lists {len(spec['panels'])}")
    # the panels in drawing order, each inset right after its panel, and how each is drawn
    drawn: list[Params] = []
    shots: list[dict[str, Any]] = []
    page_style = _style("page", page.get("style", "colour"))
    anchors = _anchors(spec)
    groups = _groups(page)
    if groups and (n := sum(_drawn_props(_scenery(ps, _shared(page, i, len(panels), anchors), f"panel {i}"), groups)
                            for i, ps in enumerate(spec["panels"], 1))) > PLACED_MAX:
        raise ValueError(f"page: its groups and scatters draw {n} props, each copy counted; a page takes at most "
                         f"{PLACED_MAX}: lower a scatter's count, or nest fewer")
    for n, (pn, ps) in enumerate(zip(panels, spec["panels"]), 1):
        where = f"panel {n}"
        style = _style(where, ps.get("style", page_style))
        drawn.append(pn)
        shots.append(_shot(where, len(shots), pn, ps, page, cast, style,
                           _shared(page, n, len(spec["panels"]), anchors)))
        if (ins := _inset(where, pn, ps)) is not None:
            ipn, ips = ins
            drawn.append(ipn)
            shots.append(_shot(f"{where} inset", len(shots), ipn, ips, page, cast,
                               _style(f"{where} inset", ips.get("style", style)), light=_light(where, ps),
                               low_key=_low_key(where, ps), hand=_hand(where, ps)))
    svg = _once(compose(drawn, shots, border=page.get("border", "#F4F1EC"), border_width=page.get("border_width", 3)))
    if (under := _beneath(spec, width)) is not None:   # the page grows to hold a caption beneath its panels
        svg += markup(t'<g transform="translate(0 {f(height + BENEATH_GAP)})">{under[0]}</g>')
        height += BENEATH_GAP + under[1]
    defs = PATTERNS + degrade_defs(svg) + saturate_defs(svg) + benday_defs(svg) + waver_defs(svg) + hatch_defs(svg)
    return "<defs>" + defs + "</defs>" + svg, width, height


def to_svg(spec: Params, view: str = "desktop") -> Markup:
    inner, w, h = render(spec, view)
    bg = spec["page"].get("background", "#141418")
    return (markup(t'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h:.0f}" width="{w}" height="{h:.0f}">'
                   t'<style>@import url("{fonts_css(spec):text}");</style>'
                   t'<rect x="-40" y="-40" width="{w + 80}" height="{h + 80:.0f}" fill="{bg}"></rect>{inner}</svg>'))


def to_html(spec: Params) -> Markup:
    """The strip on a page of its own. With a `mobile:` block the page holds both layouts, the mobile one shown on
    a screen narrower than twice its width, where the page's margins shrink so it draws at about its own size."""
    inner, w, h = render(spec)
    page = spec["page"]
    bg = page.get("background", "#141418")
    title, sub = spec.get("title", "Comic"), spec.get("subtitle", "")
    alt = spec.get("alt", spec.get("title", ""))
    css = strip = ""
    if spec.get("mobile") is not None:
        m_inner, mw, mh = render(spec, "mobile")
        css = markup(t"""svg.mobile {{ display: none; max-width: {mw}px; margin: 0 auto; }}
@media (max-width: {2 * mw}px) {{
  main {{ padding: 16px 8px; }}
  svg.desktop {{ display: none; }}
  svg.mobile {{ display: block; }}
}}
""")
        strip = markup(t'\n<svg class="mobile" viewBox="0 0 {mw} {mh:.0f}" role="img" aria-label="{alt}">{m_inner}</svg>')
    desktop = (markup(t'<svg class="desktop" viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{alt}">{inner}</svg>')
               if strip else markup(t'<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{alt}">{inner}</svg>'))
    return markup(t"""<!doctype html>
<html lang="{spec.get('lang', 'en')}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title:text}</title>
<link rel="stylesheet" href="{fonts_css(spec)}">
<style>
body {{ margin: 0; background: {bg:text}; color: #F4F1EC; font-family: {SERIF}; }}
main {{ max-width: {w + 64}px; margin: 0 auto; padding: 28px 32px; }}
h1 {{ margin: 0 0 4px; font-weight: 600; font-size: 34px; }}
p.sub {{ margin: 0 0 18px; font-style: italic; color: #B8AFA2; }}
svg {{ width: 100%; height: auto; display: block; overflow: visible; }}
{css}</style>
</head>
<body>
<main>
<h1>{title:text}</h1>
<p class="sub">{sub:text}</p>
{desktop}{strip}
</main>
</body>
</html>
""")
