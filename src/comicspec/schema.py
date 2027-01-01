"""A JSON Schema (2020-12) for specs and cast files, built from the renderer's own key lists, defaults and value
tables, so an editor can check a spec's keys before it is rendered (`comicspec schema`).

The schema checks key names and simple value types. What only a render can check stays with the render: a
`speaker` naming a cast member, a `from:` file, ranges and the rules that join two keys."""
import json
import types
import typing
from inspect import Parameter, signature
lazy from collections.abc import Callable, Mapping
from pathlib import Path
lazy from typing import Any

from .ai import AI_DEF, AI_EYES, AI_KEYS, AI_MOUTHS, DEVICES, STATES
from .cephalopod import CEPH_DEF, CEPH_KEYS, PATTERNS, SPECIES
from .emanations import KINDS as EMIT_KINDS, TUNES
from .figure import BEARDS, BROWS, COATS, DEF, EYES, GAZES, HEADS, LEG_KEYS, LIGHTS, LINES, MARKS, MOUTHS, PERSON_KEYS, SHAPES
from .hands import HAND_SHAPES
from .held import HANDS, HELD, WORN
from .keys import SPELLINGS
from .layout import CORNER_X, CORNER_Y, SHOTS
from .lettering import BALLOON_KINDS, BALLOON_SHAPES, CAPTION_FONTS, LETTERING
from .moods import MOOD_KEYS
from .poses import LEG_POSES, POSES
from .scenes import BACKGROUNDS, PROPS
from .shape import FILL_PATTERNS, REACH, SIZE
from .scatter import COUNT_MAX, OUTLINE_MAX
from .screen import SCREEN_DEVICES, WINDOW, WINDOW_KEYS
from .spirits import DIRECTIONS, OUTLINES
from .sheet import CARD_KEYS
from .spec import (BALLOON_DEFAULTS, BALLOON_KEYS, BENEATH_KEYS, BLENDS, MOBILE_BENEATH_KEYS, CAMERA_KEYS, CAPTION_KEYS, FIGURE_KEYS, GROUP,
                   GROUP_KEYS, GROUP_PLACE_KEYS, HAIRSTYLES, INSET_KEYS,
                   LAYER_KEYS, LETTERING_SIZES, MOBILE_BALLOON_KEYS, MOBILE_CAPTION_KEYS, MOBILE_KEYS, MOBILE_PANEL_KEYS, PAGE_KEYS,
                   PANEL_KEYS, PLACED, SCATTER, SCATTER_KEYS, SCREEN_KEYS, STYLES, TIER_KEYS, TIER_PANEL_KEYS, TOP_KEYS)
from .thinking import DEFAULTS as THINKING, MOVES as THINKING_MOVES, STYLES as THINKING_STYLES

DRAFT = "https://json-schema.org/draft/2020-12/schema"
type Schema = dict[str, Any]

NUM: Schema = {"type": "number"}
INT: Schema = {"type": "integer"}
STR: Schema = {"type": "string"}
NULL: Schema = {"type": "null"}
BOOL: Schema = {"type": ["boolean", "null"]}   # `null` keeps a true-or-false key's default
ANY: Schema = {}


def enum(*values: object) -> Schema:
    return {"enum": list(values)}


def opt(s: Schema) -> Schema:
    """s, or `null`."""
    return {"anyOf": [s, NULL]}


def either(*ss: Schema) -> Schema:
    return {"anyOf": list(ss)}


def arr(item: Schema) -> Schema:
    return {"type": "array", "items": item}


def tup(*items: Schema) -> Schema:
    """A positional list: each place its own type."""
    return {"type": "array", "prefixItems": list(items), "minItems": len(items), "maxItems": len(items)}


def one_or_list(s: Schema) -> Schema:
    return either(s, arr(s))


def nullable(s: Schema) -> Schema:
    """s, or `null`. `null` joins s's own `type`, `enum` or `anyOf` where it has one, so a validator still reports
    a wrong value at the key inside it rather than at s as a whole."""
    if s == ANY:
        return s
    if "type" in s:
        t = s["type"] if isinstance(s["type"], list) else [s["type"]]
        return s if "null" in t else {**s, "type": [*t, "null"]}
    if "enum" in s:
        return s if None in s["enum"] else {**s, "enum": [*s["enum"], None]}
    if "anyOf" in s:
        return s if any(x == NULL or nullable(x) == x for x in s["anyOf"] if x != ANY) else {**s, "anyOf": [*s["anyOf"], NULL]}
    return opt(s)


def obj(props: Mapping[str, Schema], required: tuple[str, ...] = ()) -> Schema:
    """A mapping of exactly these keys; a colour key takes either spelling, not both."""
    props = dict(props)
    both = []
    for uk, us in SPELLINGS:
        if uk in props or us in props:
            props.setdefault(uk, props.get(us, ANY))
            props.setdefault(us, props[uk])
            both.append({"not": {"required": [uk, us]}})
    s: Schema = {"type": "object", "properties": props, "additionalProperties": False}
    if required:
        s["required"] = list(required)
    if both:
        s["allOf"] = both
    return s


def keyed(name: str, keys: tuple[str, ...], types_: Mapping[str, Schema], required: tuple[str, ...] = ()) -> Schema:
    """A mapping of `keys`, typed by `types_`, which must type each key and no other (a key added to a list needs a
    type here); the keys `NULLS` names for `name` take `null` too."""
    if set(keys) != set(types_):
        raise ValueError(f"schema: {name}: untyped {sorted(set(keys) - set(types_))}, "
                         f"typed but not a key {sorted(set(types_) - set(keys))}")
    return obj({k: nullable(types_[k]) if k in NULLS.get(name, ()) else types_[k] for k in keys}, required)


# The keys on which `null` renders as if the key were left out, beyond those whose type takes `null` already (a
# `None` default, a true-or-false key) and a cast member's keys with a default, which `null` reads as that default
# (`keys.null_default`). Elsewhere the render refuses `null`, so the schema refuses it; tests/test_comicspec.py
# checks this table against the render both ways.
NULLS: dict[str | None, tuple[str, ...]] = {
    "spec": ("title", "subtitle", "alt", "lang", "caption", "mobile", "$schema"), "page": ("layers", "groups"), "tier panel": ("slant",),
    "panel": ("inset", "layers", "over", "screen", "under"), "balloon": ("kind", "shape"), "cast balloon": ("shape",),
    "caption": ("height",),
    "inset": ("over", "under"), "layer": ("blend", "clip", "items"), "screen": ("window",),
    "camera": ("margin", "headroom", "zoom", "shot"), "mobile": ("panels", "caption"),
    "mobile panel": ("camera", "balloons", "captions"), "mobile balloon": ("at", "width", "size"),
    "mobile caption": ("at", "width", "height", "size"),
    None: ("kind", "who", "id", "mood", "moods", "pose", "legs", "card", "balloon", "screen"),
    "cephalopod": ("id", "mood", "moods", "card", "balloon"),
    "ai": ("kind", "id", "mood", "card", "balloon"),
}


CORNER = enum(*(f"{y}-{x}" for y in CORNER_Y for x in CORNER_X))
LETTER_SIZE: Schema = {"type": "number", "minimum": LETTERING_SIZES[0], "maximum": LETTERING_SIZES[1]}
POINT = tup(NUM, NUM)
AT = either(CORNER, POINT)
COLOUR = STR
RECOLOURS: Schema = {"type": "object", "additionalProperties": COLOUR}   # `recolour`: hex colours to hex colours
SHARE: Schema = {"type": "number", "minimum": 0, "maximum": 1}
STOPS = {"type": "array", "minItems": 2, "items": either(tup(SHARE, COLOUR), tup(SHARE, COLOUR, SHARE))}
# a `shape`'s fill: a colour, `none`, or a gradient or a pattern in the shape's own coordinates (`shape._gradient`,
# `shape._pattern`)
PLACE: Schema = {"type": "number", "minimum": -REACH, "maximum": REACH}
SHAPE_FILL = either(COLOUR, obj({"linear": tup(PLACE, PLACE, PLACE, PLACE), "stops": STOPS}, ("linear", "stops")),
                    obj({"radial": tup(PLACE, PLACE, {**PLACE, "exclusiveMinimum": 0}), "stops": STOPS},
                        ("radial", "stops")),
                    {**obj({"pattern": enum(*FILL_PATTERNS), "colours": tup(COLOUR, COLOUR),
                            "size": {"type": "number", "minimum": SIZE[0], "maximum": SIZE[1]},
                            "angle": {"type": "number", "minimum": -360, "maximum": 360}}, ("pattern",)),
                     "anyOf": [{"required": ["colours"]}, {"required": ["colors"]}]})
STYLE = enum(*STYLES)
HAND: Schema = {**NUM, "minimum": 0, "maximum": 1}   # how much of a hand's line a page, a panel or an item takes
CAMERA = either(tup(NUM, NUM, NUM), keyed("camera", CAMERA_KEYS, {
    "frame": either(STR, arr(STR)), "margin": NUM, "headroom": NUM, "zoom": NUM, "shot": enum(*SHOTS)}, ("frame",)))


def face(names: tuple[str, ...]) -> Schema:
    """A face key: one value, or a [left, right] pair."""
    return either(enum(*names), tup(enum(*names), enum(*names)))


HOLD_ONE = either(tup(enum(*HELD, *WORN), either(enum(*HANDS), INT)),
                  tup(enum(*HELD, *WORN), either(enum(*HANDS), INT), NUM))
EMIT_ONE = either(enum(*EMIT_KINDS), obj({"kind": enum(*EMIT_KINDS), "colour": opt(COLOUR), "size": opt(NUM),
                                          "tune": opt(enum(*TUNES))}, ("kind",)))
THINKING_KEYS = obj({k: opt(enum(*THINKING_STYLES) if k == "style" else STR if k == "colour"
                         else either(BOOL, arr(enum(*THINKING_MOVES))) if k == "move" else NUM)
                     for k in THINKING})

# a cast member's keys whose default doesn't say their type
TYPES: dict[str, Schema] = {
    "hyaw": opt(NUM), "ground": opt(NUM), "gaze": opt(enum(*GAZES)),
    "eyes": face(EYES), "brows": face(BROWS), "mouth": enum(*MOUTHS),
    "marks": opt(one_or_list(enum(*MARKS))), "cutout": opt(enum("edge", "back")), "pocket": opt(enum("A", "B", "both")),
    "shape": opt(enum(*SHAPES)), "hands": opt(enum(*HAND_SHAPES)), "handA": opt(enum(*HAND_SHAPES)),
    "handB": opt(enum(*HAND_SHAPES)), "hairstyle": enum(*HAIRSTYLES), "head": opt(enum(*(k for k in HEADS if k))),
    "beard": opt(enum(*BEARDS)), "beard_colour": opt(COLOUR), "coat": opt(enum(*COATS)), "coat_colour": opt(COLOUR), "coat_stripe": opt(COLOUR), "tie": opt(COLOUR), "headphones": either(BOOL, COLOUR), "line": enum(*LINES), "shadow": either(BOOL, enum("solid")), "light": opt(enum(*LIGHTS)), "outline": opt(enum(*OUTLINES)),
    "dissolve": opt(either(BOOL, obj({"amount": opt(NUM), "towards": opt(either(enum(*DIRECTIONS), NUM))}))),
    "double": opt(either(BOOL, obj({"rise": opt(NUM), "colour": opt(COLOUR)}))),
    "glasses": either(BOOL, enum("aviator")), "seed": INT,
    "armA": tup(NUM, NUM), "armB": tup(NUM, NUM),
    "legA": either(tup(NUM, NUM), obj({k: opt(NUM) for k in LEG_KEYS})),
    "legB": either(tup(NUM, NUM), obj({k: opt(NUM) for k in LEG_KEYS})),
    "hold": opt(either(HOLD_ONE, arr(HOLD_ONE))),
    "thinking": opt(either({"type": "boolean"}, THINKING_KEYS)),
    "emit": either(NULL, {"const": False}, EMIT_ONE, arr(EMIT_ONE)),
    # an AI's
    "device": enum(*DEVICES), "state": enum(*STATES), "corner": NUM,
}
CEPH_TYPES = {"species": enum(*SPECIES), "skin": opt(COLOUR), "arms": opt({"type": "object"}),
              "pattern": opt(enum(*PATTERNS)), "pattern_colours": opt(arr(COLOUR))}   # a person's `skin` is a str
AI_TYPES = {"eyes": enum(*AI_EYES), "mouth": opt(enum(*AI_MOUTHS)), "emit": TYPES["emit"]}
# what any cast member takes beyond its drawer's keys (`spec.FIGURE_KEYS`), and `kind`, `id` and `screen`
EXTRA: dict[str, Schema] = {
    "who": STR, "id": STR, "kind": enum("ai", "cephalopod"), "screen": STR,
    "pose": enum(*POSES), "legs": enum(*LEG_POSES), "mood": STR,
    "card": obj({k: STR if k in ("name", "blurb") else {"type": "object"} if k == "pose" else ANY for k in CARD_KEYS}),
    "style": STYLE, "hand": opt(HAND), "recolour": RECOLOURS, "recolor": RECOLOURS, "speaks": one_or_list(STR),
    "balloon": keyed("cast balloon", BALLOON_DEFAULTS, {"kind": enum(*BALLOON_KINDS), "size": LETTER_SIZE,
                                                         "shape": enum(*BALLOON_SHAPES)}),
}


def from_default(v: object) -> Schema:
    """The type a key's default implies."""
    if isinstance(v, bool):
        return BOOL
    if isinstance(v, (int, float)):
        return NUM
    if isinstance(v, str):
        return STR
    if isinstance(v, (tuple, list)):
        return arr(ANY)
    raise ValueError(f"schema: no type for a default of {v!r}")


def member(kind: str | None, defaults: Mapping[str, object], keys: frozenset[str] | set[str],
           own: Mapping[str, Schema] = {}) -> dict[str, Schema]:
    """A cast member's keys and their types: its drawer's, then the keys every member takes; those with a default
    and those `NULLS` names for its kind take `null` too."""
    out = {}
    for k in sorted(keys):
        if k in own:
            out[k] = own[k]
        elif k in TYPES:
            out[k] = TYPES[k]
        elif k in EXTRA:
            out[k] = EXTRA[k]
        elif k in defaults and defaults[k] is not None:
            out[k] = from_default(defaults[k])
        else:
            raise ValueError(f"schema: no type for {k}")
        if k in NULLS[kind] or defaults.get(k) is not None:
            out[k] = nullable(out[k])
    return out


def mood_keys() -> Schema:
    return obj({k: TYPES[k] if k in TYPES else from_default(DEF[k]) for k in MOOD_KEYS})


def members() -> dict[str | None, dict[str, Schema]]:
    """Each kind's keys: a person (None), an AI and a cephalopod. `saturate`, a cephalopod's `screen` and the
    person's `pose` and `legs` on other kinds are left out: the render refuses them with messages of their own."""
    extra = {k for k in FIGURE_KEYS if k != "saturate"}
    moods = {"moods": {"type": "object", "additionalProperties": mood_keys()}}
    return {None: member(None, DEF, PERSON_KEYS | extra, moods),
            "ai": member("ai", AI_DEF, AI_KEYS | extra - {"moods", "pose", "legs"}, AI_TYPES),   # its moods are fixed
            "cephalopod": member("cephalopod", CEPH_DEF, (CEPH_KEYS | extra) - {"screen", "pose", "legs"},
                                    {**moods, **CEPH_TYPES})}


def union(kinds: Mapping[str | None, Mapping[str, Schema]]) -> dict[str, Schema]:
    """Every kind's keys together: where kinds type a key differently, either type."""
    out: dict[str, list[Schema]] = {}
    for props in kinds.values():
        for k, s in props.items():
            if all(json.dumps(s, sort_keys=True) != json.dumps(t, sort_keys=True) for t in out.get(k, [])):
                out.setdefault(k, []).append(s)
    return {k: ss[0] if len(ss) == 1 else either(*ss) for k, ss in sorted(out.items())}


def by_kind(kinds: Mapping[str | None, Mapping[str, Schema]], extra: Mapping[str, Schema] = {}) -> Schema:
    """A cast entry checked as its `kind` says; with no `kind` and a `from:`, the kind is in the file, so any
    kind's keys are taken."""
    rules: list[Schema] = [
        {"if": {"required": ["kind"], "properties": {"kind": {"const": kind}}},
         "then": obj({**props, **extra})} for kind, props in kinds.items() if kind is not None]
    rules.append({"if": {"not": {"required": ["kind"]}},
                  "then": {"if": {"required": ["from"]}, "then": obj({**union(kinds), **extra}),
                           "else": obj({**kinds[None], **extra})} if "from" in extra else obj({**kinds[None], **extra})})
    return {"type": "object", "properties": {"kind": nullable(EXTRA["kind"])}, "allOf": rules}


def from_annotation(a: object, default: object) -> Schema:
    """The type a prop's or background's parameter is annotated with; `null` too where its default is a bool."""
    s = _annotated(a)
    return nullable(s) if isinstance(default, bool) else s


def _annotated(a: object) -> Schema:
    origin, args = typing.get_origin(a), typing.get_args(a)
    if a is bool:
        return {"type": "boolean"}       # `null` comes from the default, in from_annotation
    if a in (int, float):
        return NUM
    if a is str:
        return STR
    if a is type(None):
        return NULL
    if origin in (types.UnionType, typing.Union):
        return either(*(_annotated(x) for x in args))
    if origin is typing.Literal:
        return enum(*args)
    if origin is tuple and args and args[-1] is not Ellipsis:
        return tup(*(_annotated(x) for x in args))
    if origin in (list, tuple) or getattr(origin, "__name__", "") in ("Sequence", "Iterable"):
        return arr(_annotated(args[0]) if args else ANY)
    if origin in (dict,) or getattr(origin, "__name__", "") == "Mapping":
        return {"type": "object"}
    return ANY


def item(name: str, draw: Callable[..., Any]) -> Schema:
    """A prop or background given as a mapping: its parameters, its `type`, and the keys every item takes."""
    props = {k: from_annotation(p.annotation if p.annotation is not Parameter.empty else Any, p.default)
             for k, p in signature(draw).parameters.items()}
    if name == "shape":
        props["fill"] = SHAPE_FILL
    props.update(type={"const": name}, style=STYLE, hand=opt(HAND), recolour=RECOLOURS, recolor=RECOLOURS, degrade=NUM, saturate=NUM, id=STR)
    return obj(props, ("type",))


def items(table: Mapping[str, Callable[..., Any]]) -> Schema:
    """Any item of `table`, checked as its `type` says."""
    return {"type": "object", "required": ["type"], "properties": {"type": enum(*table)},
            "allOf": [{"if": {"properties": {"type": {"const": n}}}, "then": item(n, d)} for n, d in table.items()]}


def placed_groups(table: Mapping[str, Callable[..., Any]]) -> Schema:
    """Any item of `table`, a placed group (`type: group`) or a scattered one (`type: scatter`), checked as its `type`
    says."""
    s = items(table)
    placement = keyed("group placement", (*GROUP_PLACE_KEYS, "id"), {
        "type": {"const": GROUP}, "name": STR, "x": NUM, "y": NUM, "s": NUM, "rot": NUM, "style": STYLE, "hand": opt(HAND),
        "recolour": RECOLOURS, "recolor": RECOLOURS, "degrade": NUM, "saturate": NUM, "id": STR}, ("type", "name"))
    ranged = either(NUM, tup(NUM, NUM))
    arc, outline = either(tup(POINT, POINT), tup(POINT, POINT, POINT)), either(tup(NUM, NUM, NUM, NUM), {**arr(POINT), "minItems": 3, "maxItems": OUTLINE_MAX})
    scattered = keyed("scatter", (*SCATTER_KEYS, "id"), {
        "type": {"const": SCATTER}, "name": STR, "count": {**INT, "minimum": 1, "maximum": COUNT_MAX}, "seed": INT,
        "along": arc, "inside": outline, "spread": NUM,
        "s": either(ranged, obj({"from": NUM, "to": NUM}, ("from", "to"))), "rot": ranged, "style": STYLE, "hand": opt(HAND),
        "recolour": RECOLOURS, "recolor": RECOLOURS, "degrade": NUM, "saturate": NUM, "id": STR}, ("type", "name", "count"))
    scattered = {**scattered, "oneOf": [{"required": ["along"]}, {"required": ["inside"]}]}
    return {**s, "properties": {"type": enum(*table, *PLACED)},
            "allOf": [*s["allOf"], *({"if": {"properties": {"type": {"const": t}}}, "then": then}
                                     for t, then in ((GROUP, placement), (SCATTER, scattered)))]}


def ref(name: str) -> Schema:
    return {"$ref": f"#/$defs/{name}"}


def build() -> tuple[Schema, Schema]:
    """The schema for a spec and the schema for a cast file."""
    kinds = members()
    defs: dict[str, Schema] = {"prop": placed_groups(PROPS), "background": items(BACKGROUNDS),
                               "figure": obj({**union(kinds), "who": nullable(STR),     # any kind's keys: its kind
                                              "speaks": nullable(EXTRA["speaks"])})}   # is the cast entry's
    prop, background, figure = ref("prop"), ref("background"), ref("figure")
    named = {"allOf": [figure], "required": ["who"]}   # a layer's figure is known by its `who`
    scene_bg = either(enum(*BACKGROUNDS), NULL, background)
    defs["layer"] = keyed("layer", LAYER_KEYS, {
        "z": NUM, "items": either(arr(either(named, prop, background)), {"type": "object"}),
        "visible": {"type": "boolean"}, "panels": arr(INT), "style": STYLE, "recolour": RECOLOURS,
        "recolor": RECOLOURS, "saturate": NUM, "degrade": NUM,
        "opacity": NUM, "clip": arr(ANY), "blend": enum(*BLENDS), "parallax": NUM, "anchor": opt(POINT)})
    layers = {"type": "object", "additionalProperties": ref("layer")}
    balloon = keyed("balloon", BALLOON_KEYS, {
        "text": STR, "at": AT, "width": either(NUM, enum("auto")), "speaker": STR, "tail_to": POINT, "offpanel": AT,
        "kind": enum(*BALLOON_KINDS), "shape": enum(*BALLOON_SHAPES), "size": LETTER_SIZE, "font": enum(*LETTERING), "lang": STR,
        "italic": BOOL}, ("text",))
    caption = keyed("caption", CAPTION_KEYS, {
        "text": STR, "at": AT, "width": NUM, "height": NUM, "fit": BOOL, "size": LETTER_SIZE, "italic": BOOL, "fill": COLOUR,
        "font": enum(*CAPTION_FONTS)}, ("text",))
    scene = {"camera": CAMERA, "background": scene_bg, "under": arr(prop), "figures": arr(figure), "over": arr(prop),
             "style": STYLE}
    inset = keyed("inset", INSET_KEYS, {**scene, "at": CORNER, "w": NUM, "h": NUM, "margin": NUM, "border": BOOL})
    screen = keyed("screen", SCREEN_KEYS, {
        "device": enum(*SCREEN_DEVICES), "state": enum(*STATES), "who": STR,
        "window": either({"type": "boolean"}, keyed("window", WINDOW_KEYS, {"title": STR, "theme": enum(*WINDOW)})),
        "banner": opt(STR), "meter": opt(NUM), "battery": opt(NUM), "scroll": BOOL}, ("device", "who"))
    panel = keyed("panel", PANEL_KEYS, {**scene, "layers": layers, "balloons": arr(balloon), "captions": arr(caption),
                                       "inset": inset, "screen": screen, "font": enum(*LETTERING),
                                       "light": opt(enum(*LIGHTS)), "low_key": BOOL, "line": opt(enum(*LINES)), "hand": opt(HAND)})
    tier = keyed("tier", TIER_KEYS, {
        "h": NUM, "dy": NUM,
        "panels": arr(keyed("tier panel", TIER_PANEL_KEYS, {"w": NUM, "slant": NUM, "border": BOOL}))}, ("h", "panels"))
    page = keyed("page", PAGE_KEYS, {
        "width": NUM, "gutter_x": NUM, "gutter_y": NUM, "background": COLOUR, "border": COLOUR, "border_width": NUM,
        "font": enum(*LETTERING), "style": STYLE, "light": opt(enum(*LIGHTS)), "low_key": BOOL, "hand": opt(HAND),
        "tiers": arr(tier), "layers": layers,
        "groups": {"type": "object", "additionalProperties": keyed("group", GROUP_KEYS, {   # an item in a group takes no id
            "items": arr({"allOf": [prop], "not": {"required": ["id"]}})}, ("items",))}},
        ("tiers",))
    cast_entry = by_kind(kinds, {"from": STR})
    by_place = lambda s: arr(either(s, NULL))   # an override for each balloon or caption in order; null keeps one
    mobile_panel = keyed("mobile panel", MOBILE_PANEL_KEYS, {
        "camera": CAMERA,
        "balloons": by_place(keyed("mobile balloon", MOBILE_BALLOON_KEYS, {"at": AT, "width": either(NUM, enum("auto")), "size": LETTER_SIZE})),
        "captions": by_place(keyed("mobile caption", MOBILE_CAPTION_KEYS,
                                   {"at": AT, "width": NUM, "height": NUM, "size": LETTER_SIZE, "fit": BOOL}))})
    mobile = keyed("mobile", MOBILE_KEYS, {
        "width": NUM, "gutter_x": NUM, "gutter_y": NUM, "tiers": arr(tier),
        "panels": {"type": "object", "propertyNames": {"pattern": "^[1-9][0-9]*$"},
                   "additionalProperties": either(mobile_panel, NULL)},
        "caption": keyed("mobile page caption", MOBILE_BENEATH_KEYS, {"size": NUM})}, ("tiers",))
    spec = keyed("spec", TOP_KEYS, {
        "title": STR, "subtitle": STR, "lang": STR, "alt": STR, "page": page,
        "caption": either(STR, keyed("page caption", BENEATH_KEYS, {
            "text": STR, "size": NUM, "font": enum(*CAPTION_FONTS), "italic": BOOL, "fill": COLOUR}, ("text",))),
        "cast": {"type": "object", "additionalProperties": cast_entry}, "panels": arr(panel), "mobile": mobile,
        "$schema": STR}, ("page", "panels"))
    cast_file = by_kind(kinds, {"$schema": STR})
    head = {"$schema": DRAFT}
    return ({**head, "title": "comicspec spec", **spec, "$defs": defs},
            {**head, "title": "comicspec cast file", **cast_file})


def write(out: Path) -> list[Path]:
    """Write `spec.schema.json` and `cast.schema.json` into the folder `out`; return their paths."""
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, s in zip(("spec", "cast"), build()):
        path = out / f"{name}.schema.json"
        path.write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n")
        paths.append(path)
    return paths
