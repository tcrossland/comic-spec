"""Spec (YAML/JSON) -> SVG page. See docs/spec-format.md for the full format."""
import json
import math
lazy from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from pathlib import Path
lazy from typing import Any

lazy import yaml   # only specs and cast files written in YAML need it

from .ai import AI_DEF, STATES, ai_checked, ai_figure, ai_voice, look
from .cephalopod import cephalopod, ceph_voice, mantle_outline
from .figure import degraded_lc, figure, head_outline, held, mouth
from .held import phone_hand
from .layout import layout, compose, anchor, camera, even_lines, inset_panel
from .language import LANGUAGES, checked as languages, guess
from .lettering import BALLOON_KINDS, balloon, letter, caption, caption_layout
from .lint import problems
from .moods import CAST_KEYS as MOOD_CAST_KEYS, with_mood
from .poses import with_pose
from .scenes import BACKGROUNDS, PROPS, PATTERNS
from .screen import SCREEN_DEVICES, LaidRow, chat_rows, draw_rows, screen_art, window_checked
from .geometry import INK, Markup, Params, Point, degrade_id, degrade_defs, markup, saturate_defs, saturate_id

FONTS_CSS = ("https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,600;"
             "0,9..144,800;1,9..144,400&family=Kalam:wght@400;700&family=Bangers&display=swap")
COMIC_CSS = "&family=Comic+Neue:ital,wght@0,700;1,700"   # added only for pages lettered in `font: comic`
CHAT_CSS = "&family=Atkinson+Hyperlegible+Next:ital,wght@0,400;0,600;0,700;1,700"   # for chat balloons and window titles
WATCH_CSS = "&family=Encode+Sans+Expanded:wght@400;700"   # for the lettering of a digital watch and a queue board
WATCH_TYPES = ("turno", "watch")   # the props lettered in it
TUPLE_KEYS = ("armA", "armB", "legA", "legB", "hold")
VOICE_KEYS = ("speaks", "balloon")       # how a cast member speaks, which no drawer sees
NOT_DRAWN = ("card", "style", *VOICE_KEYS, *MOOD_CAST_KEYS)   # and a sheet's card, the strip style, and the moods
# a strip style's settings, by name: what the page, a panel or an item set with `style:`
STYLES: frozendict[str, frozendict[str, float]] = frozendict(colour=frozendict(saturate=1),
                                                             grey=frozendict(saturate=0))
HAIRSTYLES = ("short", "long", "pony", "spiky")   # what `style` held on a figure before it was `hairstyle`
BALLOON_DEFAULTS = ("kind", "size")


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
    """Expand each `from: <name>` cast entry with cast/<name>.yaml from the first folder in dirs that has it.
    The entry's own keys override the file's, and its `moods` add to the file's."""
    out = {}
    for name, entry in (cast or {}).items():
        entry = dict(entry or {})
        src = entry.pop("from", None)
        if src is not None:
            found = next((d / f"{src}.yaml" for d in dirs if (d / f"{src}.yaml").is_file()), None)
            if found is None:
                where = ", ".join(str(d) for d in dirs) or "no cast/ folder found"
                raise ValueError(f"cast entry {name!r}: no {src}.yaml in {where}")
            look = _read(found) or {}
            if isinstance(look.get("moods"), dict) and isinstance(entry.get("moods"), dict):
                entry["moods"] = {**look["moods"], **entry["moods"]}   # the entry's moods add to the file's
            entry = {**look, **entry}
        out[name] = entry
    return out


def load(path: str | Path) -> dict[str, Any]:
    spec = _read(Path(path))
    if spec.get("cast"):
        spec = {**spec, "cast": resolve_cast(spec["cast"], cast_dirs(path))}
    return spec


def _pose(cast: Params, fig: Params) -> dict[str, Any]:
    """A panel's figure entry as the keys its drawer takes: its cast entry's, then its mood's, then its own, with
    its pose's arms between the cast entry's and the keys given beside the pose."""
    who = fig.get("who")
    entry, own = (cast.get(who, {}) if who else {}), {k: v for k, v in fig.items() if k != "who"}
    name = who or "a figure"
    if {**entry, **own}.get("kind") == "ai":
        if any(k in entry or k in own for k in MOOD_CAST_KEYS):
            raise ValueError(f"{name}: an AI shows a state, not a mood: set state")
        d = {**entry, **own}
    else:
        d = with_mood(name, entry, own)   # the cast entry's keys, then its mood's, then the panel's
    d = with_pose(name, entry, own, d)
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
    return d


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


def _saturated(svg: Markup, s: float) -> Markup:
    """`saturate` on a background or prop, or a strip style's: its colours kept to the fraction `s`, 0 grey and 1
    as drawn."""
    return markup(t'<g filter="url(#{saturate_id(s)})">{svg}</g>') if s < 1 else svg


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
        raise ValueError(f"{who or 'a figure'}: a figure takes `style` (colour or grey), not `saturate`")
    return _style(who or "a figure", fig.get("style", entry.get("style", style)))


def _inks(pose: Params) -> set[str]:
    """A figure's ink colours, which `even_lines` keeps even: the ink, its line colour, and the softer one it draws
    in when degraded. Each figure is evened with its own, so its line colour can't thin a background's strokes."""
    lc, d = pose.get("lc", INK), pose.get("degrade", 0)
    return {INK, lc, degraded_lc(lc, d)} if d else {INK, lc}


def _drawn(table: Mapping[str, Callable[..., Markup]], item: Params, style: str = "colour", where: str = "") -> Markup:
    """A background or prop, drawn in its own strip `style`, else the panel's (`style`); its own `saturate` wins
    over either. `where` names its panel in a style error."""
    item = dict(item)
    st = _style(f"{where}{item.get('type')}", item.pop("style", style))
    d, s = item.pop("degrade", 0), item.pop("saturate", STYLES[st]["saturate"])
    for key, v in (("degrade", d), ("saturate", s)):
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not 0 <= v <= 1:
            raise ValueError(f"{item.get('type')}: {key} must be a number from 0 to 1, not {v!r}")
    return _saturated(_degraded(table[item.pop("type")](**item), d), s)


def _props(items: Iterable[Params] | None, style: str = "colour", where: str = "") -> Markup:
    return "".join(_drawn(PROPS, it, style, where) for it in items or [])


# A panel's layers, drawn in z order: a name, a z and the layer's items in drawing order.
type Layer = tuple[str, float, list[Any]]


def _layers(ps: Params) -> list[Layer]:
    """A panel's (or an inset's) layers in drawing order, from its `background`, `under`, `figures` and `over`:
    z 0, 10, 20 and 30. A background given by name stays a string."""
    bg = ps.get("background")
    return [("background", 0, [bg] if bg else []), ("under", 10, list(ps.get("under") or [])),
            ("figures", 20, list(ps.get("figures", []))), ("over", 30, list(ps.get("over") or []))]


def _figures(ps: Params) -> list[Params]:
    """The figures a panel draws, from its layers, in drawing order."""
    return [fg for name, _, items in _layers(ps) if name == "figures" for fg in items]


def _background(bg: str | Params | None, style: str = "colour", where: str = "") -> Markup:
    if not bg:
        return ""
    if isinstance(bg, str):
        return _saturated(BACKGROUNDS[bg](), STYLES[style]["saturate"])
    return _drawn(BACKGROUNDS, bg, style, where)


def _caption(pn: Params, c: Params) -> Markup:
    """width and height are px, or fractions of the panel when 1 or less."""
    bw, bh = pn["bbox"][2], pn["bbox"][3]
    w, size = c.get("width", 200), c.get("size", 12.5)
    w = w * bw if w <= 1 else w
    hh = c.get("height")
    hh = hh * bh if hh is not None and hh <= 1 else hh
    x, y = anchor(pn, c.get("at", "top-left"))
    corner = c.get("at", "top-left") if isinstance(c.get("at"), str) else "top-left"
    size, _, h = caption_layout(c["text"], w, size, hh, c.get("fit", False))
    if corner.endswith("right"):
        x -= w
    if corner.endswith("center"):
        x -= w / 2
    if corner.startswith("bottom"):
        y -= h
    return caption(c["text"], x, y, w, italic=c.get("italic", True), fill=c.get("fill", "#FBF6EC"), size=size, height=h)


def _font(page: Params, panel: Params, balloon: Params) -> str:
    """A balloon's lettering font: its own `font`, else its panel's, else the page's, else kalam."""
    return balloon.get("font", panel.get("font", page.get("font", "kalam")))


def _voice_checked(name: str, entry: Params) -> None:
    """A cast entry's `speaks` and `balloon`, checked: known language codes, and balloon defaults of `kind` and
    `size` only."""
    if "speaks" in entry:
        languages(entry["speaks"], f"cast entry {name!r}: speaks")
    d = entry.get("balloon")
    if d is None:
        return
    if not isinstance(d, dict):
        raise ValueError(f"cast entry {name!r}: balloon must be a mapping with kind and size, not {d!r}")
    unknown = sorted(set(d) - set(BALLOON_DEFAULTS))
    if unknown:
        raise ValueError(f"cast entry {name!r}: balloon has no {', '.join(unknown)}: use {', '.join(BALLOON_DEFAULTS)}")
    if "kind" in d and d["kind"] not in BALLOON_KINDS:
        raise ValueError(f"cast entry {name!r}: balloon: kind must be one of {', '.join(BALLOON_KINDS)}, not {d['kind']!r}")
    s = d.get("size", 1)
    if isinstance(s, bool) or not isinstance(s, (int, float)) or s <= 0:
        raise ValueError(f"cast entry {name!r}: balloon: size must be a positive number, not {s!r}")


def _cast_name(cast: Params, ps: Params, speaker: str) -> str:
    """The cast entry a balloon's `speaker` names: through a figure's `id`, or the cast member itself (an AI on a
    phone, or a speaker not drawn in the panel)."""
    whos: dict[Any, Any] = {fg.get("id", fg.get("who")): fg.get("who") for fg in _figures(ps)}
    return whos.get(speaker, speaker)


def resolve_voices(spec: Params) -> dict[str, Any]:
    """The spec with each balloon's speaker's `balloon:` defaults filled in under the balloon's own keys, after
    checking every cast entry's `speaks` and `balloon` and every balloon's `lang`. A new spec; the same again if
    resolved twice."""
    cast = spec.get("cast") or {}
    for name, entry in cast.items():
        _voice_checked(name, entry or {})
    panels = []
    for ps in spec["panels"]:
        bs = []
        for b in ps.get("balloons", []):
            if "lang" in b and b["lang"] not in LANGUAGES:
                raise ValueError(f'balloon "{b["text"]}": lang: {b["lang"]!r} is not a language code; '
                                 f'use one of {", ".join(LANGUAGES)}')
            entry = cast.get(_cast_name(cast, ps, b["speaker"])) if "speaker" in b else None
            bs.append({**((entry or {}).get("balloon") or {}), **b})
        panels.append({**ps, "balloons": bs} if "balloons" in ps else ps)
    return {**spec, "panels": panels}


def wrong_language(cast: Params, ps: Params, b: Params) -> str | None:
    """The lint's message for a line in a language its speaker doesn't speak, or None. Not checked: a line with
    no speaker, a speaker with no `speaks`, a chat line a person types, and a line too short or mixed to guess."""
    if "speaker" not in b:
        return None
    name = _cast_name(cast, ps, b["speaker"])
    entry = cast.get(name) or {}
    if "speaks" not in entry or (b.get("kind") == "chat" and entry.get("kind") != "ai"):
        return None
    lang = b.get("lang") or guess(b["text"])
    speaks = languages(entry["speaks"], "speaks")
    if lang is None or lang in speaks:
        return None
    return (f"line reads as {LANGUAGES[lang]} ({lang}), but {name} speaks {', '.join(speaks)}; "
            "set lang: on the balloon if the guess is wrong")


def _types(ps: Params) -> Iterator[str]:
    """The type of each background and prop a panel draws, its inset's included."""
    for name, _, items in _layers(ps):
        if name != "figures":
            yield from (item if isinstance(item, str) else str(item.get("type")) for item in items)
    if isinstance(ps.get("inset"), dict):
        yield from _types(ps["inset"])


def fonts_css(spec: Params) -> str:
    """The Google Fonts URL for a page: the base families, plus Comic Neue and the chat sans if a balloon uses them,
    and the watch's lettering if a prop is lettered in it."""
    spec = resolve_voices(spec)
    page = spec["page"]
    bs = [(ps, b) for ps in spec["panels"] for b in ps.get("balloons", [])]
    extra = (COMIC_CSS if any(_font(page, ps, b) == "comic" for ps, b in bs) else "") \
        + (CHAT_CSS if any(b.get("kind") == "chat" for _, b in bs)
           or any(isinstance(ps.get("screen"), dict) and ps["screen"].get("window") for ps in spec["panels"]) else "")
    extra += WATCH_CSS if any(t in WATCH_TYPES for ps in spec["panels"] for t in _types(ps)) else ""
    return FONTS_CSS.replace("&display=swap", extra + "&display=swap")


OUTLINES: frozendict[str | None, Callable[[Params], list[Point]]] = frozendict(
    {None: head_outline, "cephalopod": mantle_outline})   # an AI has no head for a tail to land on


def _head(pose: Params | None, mp: Callable[[Point], Point]) -> list[Point] | None:
    """The outline of a figure's head on the page, for a tail to stop short of and for the lint; None for an AI,
    or for no figure (a speaker who isn't drawn in the panel)."""
    if pose is None or pose.get("kind") not in OUTLINES:
        return None
    return [mp(pt) for pt in OUTLINES[pose.get("kind")](pose)]


SCREEN_KEYS = ("device", "state", "who", "window")


def _screen(cast: Params, ps: Params) -> dict[str, Any] | None:
    """A panel's `screen:` checked, with what draws it: the device, and the AI whose lines sit by its mark. None
    for a panel that shows a scene."""
    s = ps.get("screen")
    if s is None:
        return None
    for k in ("camera", "figures", "background", "under", "over"):
        if k in ps:
            raise ValueError(f"a screen panel draws the device's screen itself, so it takes no {k}")
    if not isinstance(s, dict):
        raise ValueError(f"screen must be a mapping with device and who, such as {{device: phone, who: claudia}}, "
                         f"not {s!r}")
    unknown = sorted(set(s) - set(SCREEN_KEYS))
    if unknown:
        raise ValueError(f"screen has no {', '.join(unknown)}: use {', '.join(SCREEN_KEYS)}")
    if s.get("device") not in SCREEN_DEVICES:
        raise ValueError(f"screen: device must be one of {', '.join(SCREEN_DEVICES)}, not {s.get('device')!r}")
    who: Any = s.get("who")   # loose YAML until checked against the cast
    if who not in cast:
        raise ValueError(f"screen: no cast member {who!r}")
    ai = cast[who]
    if ai.get("kind") != "ai":
        raise ValueError(f"screen: {who} is not an AI (kind: ai), so has no mark to show")
    if any(k in ai for k in MOOD_CAST_KEYS):
        raise ValueError(f"{who}: an AI shows a state, not a mood: set state")
    state = s.get("state", ai.get("state", AI_DEF["state"]))
    if state not in STATES:
        raise ValueError(f"screen: state must be one of {', '.join(STATES)}, not {state!r}")
    q = ai_checked({**AI_DEF, **{k: v for k, v in ai.items() if k not in NOT_DRAWN}, "state": state})
    return dict(device=s["device"], who=who, state=state, mark=q["mark"], lc=q["lc"], look=look(q),
                window=window_checked(s.get("window"), s["device"]))


def _cam(n: int | str, ps: Params, pn: Params, scr: Params | None) -> tuple[float, float, float]:
    """Panel n's camera (counted from 1, or a name such as "panel 2 inset"): its own, or for a screen panel one that
    leaves page coordinates as they are."""
    if scr is None:
        cam = ps.get("camera")
        if (not isinstance(cam, (list, tuple)) or len(cam) != 3
                or not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in cam)
                or cam[2] <= 0):
            where = n if isinstance(n, str) else f"panel {n}"
            raise ValueError(f"{where}: camera must be [x, y, zoom], finite numbers with a zoom above 0, not {cam!r}")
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
        rows.append((b["text"], b.get("speaker") == scr["who"], b.get("width"), b.get("size", 14)))
    return chat_rows(rows, pn["bbox"], scr["device"], scr["window"])


def _balloons(page: Params, ps: Params, poses: Mapping[str | None, Params], mp: Callable[[Point], Point], pn: Params,
              scr: Params | None = None) -> list[dict[str, Any]]:
    """A panel's balloons, as `lettering.balloon` lays them out on the page; mp maps scene points to the page.
    A speaker's tail stops short of the speaker's head. On a screen, chat lines are its rows."""
    bs = []
    rows = iter(_rows(ps, pn, scr) if scr else [])
    for b in ps.get("balloons", []):
        if scr and b.get("kind") == "chat":
            bs.append(next(rows)[0])
            continue
        cx, cy = anchor(pn, b["at"])
        target = off = avoid = None
        if "speaker" in b:
            target = mp(_voice(poses, b["speaker"]))
            avoid = _head(poses.get(b["speaker"]), mp)
        elif "tail_to" in b:
            target = mp(tuple(b["tail_to"]))
        if "offpanel" in b:
            off = anchor(pn, b["offpanel"])
        bs.append(balloon(b["text"], cx, cy, b.get("width", 150), target, kind=b.get("kind", "normal"),
                          size=b.get("size", 14), offpanel=off, font=_font(page, ps, b), avoid=avoid))
    return bs


def lint(spec: Params) -> list[str]:
    """Lettering problems on the page, as messages naming the panel (counted from 1) and the balloon's opening
    words: a tail that ends on a head or crosses another balloon, and a balloon that touches its panel border.
    Rendering doesn't depend on it; `comicspec render` prints what it finds."""
    spec = resolve_voices(spec)
    page = spec["page"]
    panels, _ = layout(page["tiers"], page.get("width", 1216), page.get("gutter_x", 14), page.get("gutter_y", 18))
    cast, out = spec.get("cast", {}), []
    for n, (pn, ps) in enumerate(zip(panels, spec["panels"]), 1):
        scr = _screen(cast, ps)
        mp, _ = camera(pn, _cam(n, ps, pn, scr))
        named = [(fg.get("id", fg.get("who")), _pose(cast, fg)) for fg in _figures(ps)]
        poses = dict(named)
        heads = [(name, h) for name, pose in named if (h := _head(pose, mp)) is not None]   # unnamed figures too
        bs = _balloons(page, ps, poses, mp, pn, scr)
        border = page.get("border_width", 3) if pn["border"] else 0
        found = problems(bs, heads, pn["poly"], border)
        found += [(i, msg) for i, b in enumerate(ps.get("balloons", [])) if (msg := wrong_language(cast, ps, b))]
        for i, msg in found:
            words = ps["balloons"][i]["text"]
            words = words if len(words) <= 24 else words[:24].rsplit(" ", 1)[0].rstrip(" ,.") + "…"
            out.append(f'panel {n}, "{words}": {msg}')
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
        if k not in INSET_KEYS:
            raise ValueError(f"{where} inset has no {k}: use {', '.join(INSET_KEYS)}")
    return inset_panel(pn, ins.get("at", "top-right"), ins.get("w", .3), ins.get("h", .3), ins.get("margin", 10),
                       ins.get("border", True), f"{where} inset"), ins


def _shot(where: str, pn: Params, ps: Params, page: Params, cast: Params, style: str) -> dict[str, Any]:
    """What compose needs to draw one panel or inset (`where` names it in an error): its scene in `style`, its
    camera, and its lettering."""
    scr = _screen(cast, ps)
    cam = _cam(where, ps, pn, scr)
    poses: dict[str | None, Params] = {}
    runs: list[Markup] = []   # the scene's art, in drawing order, its ink lines as wide whatever the zoom
    flat: list[Markup] = []   # background and prop art since the last figure, evened as one
    even = lambda svg: even_lines(svg, cam[2], {INK})
    at = f"{where}, "
    for name, _, items in [] if scr else _layers(ps):   # a screen panel takes none of the layer keys
        if name == "figures":
            runs.append(even("".join(flat)))
            flat = []
            for fg in items:
                pose = _pose(cast, fg)
                poses[fg.get("id", fg.get("who"))] = pose
                drawn = _saturated(_draw(pose), STYLES[_figure_style(cast, fg, style)]["saturate"])
                runs.append(even_lines(drawn, cam[2], _inks(pose)))   # each figure evened with its own inks
        else:
            flat.append(_background(items[0] if items else None, style, at) if name == "background"
                        else _props(items, style, at))
    runs.append(even("".join(flat)))
    if scr:
        scene = _saturated(screen_art(pn["bbox"], scr["device"], scr["lc"], scr["window"]), STYLES[style]["saturate"])
    else:
        scene = "".join(runs)
    for b in ps.get("balloons", []):
        if "speaker" in b and "tail_to" in b:
            raise ValueError(f'balloon "{b["text"]}": speaker and tail_to both aim the tail; keep one')

    def ink(mp: Callable[[Point], Point], pn: Params, ps: Params = ps, poses: Mapping[str | None, Params] = poses,
            scr: Params | None = scr) -> Markup:
        bs = _balloons(page, ps, poses, mp, pn, scr)
        if scr:
            spoken = [b for b, src in zip(bs, ps.get("balloons", [])) if src.get("kind") != "chat"]
            rows = draw_rows(_rows(ps, pn, scr), scr["mark"], scr["state"], scr["lc"], **scr["look"])
            lettered = rows + (letter(*spoken) if spoken else "")
        else:
            lettered = letter(*bs)
        return lettered + "".join(_caption(pn, c) for c in ps.get("captions", []))

    return dict(scene=scene, cam=cam, ink=ink)


def render(spec: Params) -> tuple[Markup, float, float]:
    """Return (svg_inner, width, height)."""
    spec = resolve_voices(spec)
    page = spec["page"]
    width = page.get("width", 1216)
    panels, height = layout(page["tiers"], width, page.get("gutter_x", 14), page.get("gutter_y", 18))
    cast = spec.get("cast", {})
    if len(spec["panels"]) != len(panels):
        raise ValueError(f"layout has {len(panels)} panels but spec lists {len(spec['panels'])}")
    drawn, shots = [], []   # the panels in drawing order, each inset right after its panel, and how each is drawn
    page_style = _style("page", page.get("style", "colour"))
    for n, (pn, ps) in enumerate(zip(panels, spec["panels"]), 1):
        where = f"panel {n}"
        style = _style(where, ps.get("style", page_style))
        drawn.append(pn)
        shots.append(_shot(where, pn, ps, page, cast, style))
        if (ins := _inset(where, pn, ps)) is not None:
            ipn, ips = ins
            drawn.append(ipn)
            shots.append(_shot(f"{where} inset", ipn, ips, page, cast, _style(f"{where} inset", ips.get("style", style))))
    svg = compose(drawn, shots, border=page.get("border", "#F4F1EC"), border_width=page.get("border_width", 3))
    return "<defs>" + PATTERNS + degrade_defs(svg) + saturate_defs(svg) + "</defs>" + svg, width, height


def to_svg(spec: Params) -> Markup:
    inner, w, h = render(spec)
    bg = spec["page"].get("background", "#141418")
    return (markup(t'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h:.0f}" width="{w}" height="{h:.0f}">'
                   t'<style>@import url("{fonts_css(spec):text}");</style>'
                   t'<rect x="-40" y="-40" width="{w + 80}" height="{h + 80:.0f}" fill="{bg}"></rect>{inner}</svg>'))


def to_html(spec: Params) -> Markup:
    inner, w, h = render(spec)
    page = spec["page"]
    bg = page.get("background", "#141418")
    title, sub = spec.get("title", "Comic"), spec.get("subtitle", "")
    alt = spec.get("alt", spec.get("title", ""))
    return markup(t"""<!doctype html>
<html lang="{spec.get('lang', 'en')}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title:text}</title>
<link rel="stylesheet" href="{fonts_css(spec)}">
<style>
body {{ margin: 0; background: {bg:text}; color: #F4F1EC; font-family: Fraunces, serif; }}
main {{ max-width: {w + 64}px; margin: 0 auto; padding: 28px 32px; }}
h1 {{ margin: 0 0 4px; font-weight: 600; font-size: 34px; }}
p.sub {{ margin: 0 0 18px; font-style: italic; color: #B8AFA2; }}
svg {{ width: 100%; height: auto; display: block; overflow: visible; }}
</style>
</head>
<body>
<main>
<h1>{title:text}</h1>
<p class="sub">{sub:text}</p>
<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{alt}">{inner}</svg>
</main>
</body>
</html>
""")
