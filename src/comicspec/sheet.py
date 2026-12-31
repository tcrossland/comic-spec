"""Character sheets: a card, a turnaround and a grid of expressions for one cast file.

`sheet_spec` builds an ordinary spec from a character's look, so a sheet renders through `spec.to_svg` and
`spec.to_html` like any strip: there is no drawing code here, only framing."""
lazy from collections.abc import Callable
lazy from typing import Any

from .keys import refuse_unknown
from .ai import AI_BOX, DEVICES, STATES
from .cephalopod import bounds, face_at
from .figure import DEF, HEAD_TOP, grounded, head_outline
from .geometry import Params
from .moods import CAST_KEYS as MOOD_CAST_KEYS, mood_names, with_mood
from .spec import NOT_DRAWN, RECOLOUR, figure_checked

CARD_KEYS = ("name", "blurb", "pose", "background", "under", "over")
TURNAROUND = (-90, -45, 0, 45, 90, 180)
PAPER = {"type": "plain", "color": "#F7F3EA"}
X, GROUND = 310, 425
WIDTH, GUTTER = 1216, 14   # the page, and the gap between panels in a tier
TALL = 240          # a standing figure at s=1, from the soles to the top of the hair, with a little headroom
CARD_H, TURN_H, MOOD_H = 380, 300, 210
NUMBERS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")


def card_of(look: Params) -> dict[str, Any]:
    """A cast file's `card:` block, checked. Unknown keys are refused rather than ignored."""
    card = look.get("card") or {}
    if not isinstance(card, dict):
        raise ValueError(f"card must be a mapping, not {card!r}")
    refuse_unknown("card", card, CARD_KEYS)
    return card


def _cast_entry(look: Params) -> dict[str, Any]:
    """A cast file's keys as a sheet's cast entry: its moods kept, for its figures to take, and its card and voice
    left out. Its `recolour` stays too: the sheet shows the look as a strip draws it."""
    return {k: v for k, v in look.items() if k not in NOT_DRAWN or k in MOOD_CAST_KEYS or k in RECOLOUR}


def _standing(look: Params, **over: Any) -> dict[str, Any]:
    """The figure as a cast entry, standing on the ground at the scene's centre."""
    base = _cast_entry(look)
    return {**base, "x": X, "ground": base.get("ground", GROUND), **over}


def _taller(pose: Params) -> float:
    """How much higher a head larger than usual (`head_size`) stands, at s=1."""
    return max(0, HEAD_TOP*((pose.get("head_size") or 1) - 1))


def _body_cam(pose: Params, panel_h: float, fill: float = .86) -> list[float]:
    s, tall = pose.get("s", 1), TALL + _taller(pose)
    return [X, pose["ground"] - tall*s/2, round(fill*panel_h/(tall*s), 3)]


def _head_cam(pose: Params, panel_h: float) -> list[float]:
    """Head and shoulders: from the top of the hair to mid-chest, about 105 scene px at s=1, and more for a large head."""
    s, more = pose.get("s", 1), _taller(pose)
    q = {**DEF, **pose}
    q = grounded({**q, **{k: tuple(v) for k, v in q.items() if k in ("legA", "legB") and isinstance(v, list)}})
    return [X, q["y"] - (100 + more/2)*s, round(.9*panel_h/((105 + more)*s), 3)]


def _drawn(entry: Params, **fig: Any) -> dict[str, Any]:
    """The keys a sheet's figure is drawn with: its cast entry's, its mood's, then the panel's, less the keys no
    drawer takes. A sheet frames these, so a mood that tilts or leans the head is framed as it is drawn."""
    return {k: v for k, v in with_mood("the cast file", entry, fig).items() if k not in NOT_DRAWN}


def _centre(points: list[tuple[float, float]]) -> tuple[float, float]:
    return sum(x for x, _ in points)/len(points), sum(y for _, y in points)/len(points)


def _face_cam(rest: Params, mood: str) -> list[float]:
    """`_head_cam`, moved as far as `mood` moves the head from where it is without one."""
    cam = _head_cam(rest, MOOD_H)
    plain = {k: v for k, v in rest.items() if k != "mood"}
    (x0, y0), (x1, y1) = _centre(head_outline(_drawn(plain))), _centre(head_outline(_drawn(rest, mood=mood)))
    if (x0, y0) == (x1, y1):
        return cam
    return [round(cam[0] + x1 - x0, 1), round(cam[1] + y1 - y0, 1), cam[2]]


def _moods(look: Params, camera: Callable[[str], list[float]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str]:
    """A sheet's expressions: a panel for each mood the cast file can take, its own first, in rows of six (a short
    row ends in empty, borderless panels, so its columns line up with the row above), each framed by `camera(mood)`;
    the rows as tiers; and how many, in words."""
    names = mood_names("the cast file", look)
    panels: list[dict[str, Any]] = []
    tiers = []
    for i in range(0, len(names), 6):
        row = names[i:i + 6]
        panels += [{"camera": camera(m), "background": PAPER, "figures": [{"who": "rest", "mood": m}],
                    "captions": [_label(m)]} for m in row]
        panels += [{"camera": [X, 200, 1]} for _ in range(6 - len(row))]
        widths = [{"w": 1/6} for _ in row] + [{"w": 1/6, "border": False} for _ in range(6 - len(row))]
        tiers.append({"h": MOOD_H, "panels": widths})
    return panels, tiers, NUMBERS[len(names)] if len(names) < len(NUMBERS) else str(len(names))


def _label(text: str) -> dict[str, Any]:
    return {"text": text, "at": "bottom-left", "width": round(18 + 6.4*len(text)), "size": 11, "fill": "#FBF6EC"}   # hugs the word


def _card_text(title: str, card: Params) -> list[dict[str, Any]]:
    text = [{"text": title, "at": "top-left", "width": .9, "size": 40, "italic": False}]
    if card.get("blurb"):
        text.append({"text": card["blurb"], "at": [0, .3], "width": .9, "size": 16})
    return text


# AI cast members: each device's size in scene px (width, height) at s=1, standing on y; the ether is centred on y
AI_ROW_H = 230
AI_PANEL_W = (WIDTH - 3*GUTTER)/4   # a state panel; a device panel is narrower, one of len(DEVICES)


def _ai_cam(pose: Params, panel_w: float, panel_h: float, fill: float = .8) -> list[float]:
    """Frame an AI's device (or its rings, in the ether) so it fills the panel's shorter way."""
    w, h = AI_BOX[pose["device"]]
    s = pose.get("s", 1)
    cy = pose["y"] if pose["device"] == "ether" else pose["y"] - h*s/2
    return [pose["x"], cy, round(fill*min(panel_w/(w*s), panel_h/(h*s)), 3)]


def _ai_sheet(title: str, look: Params, card: Params) -> dict[str, Any]:
    """An AI's sheet: a card, then its four states in the ether, then each device it can appear on."""
    base = _cast_entry(look)   # a mood on an AI is refused when it's drawn
    hero = {**base, "x": X, "device": "laptop", "state": "answering", **(card.get("pose") or {})}
    hero.setdefault("y", 250 if hero["device"] == "ether" else GROUND)
    states = [{**base, "x": X, "y": 250, "device": "ether", "state": st} for st in STATES]
    devices = [{**base, "x": X, "y": 250 if d == "ether" else GROUND, "device": d, "state": "answering"} for d in DEVICES]
    card_w = (WIDTH - GUTTER)*.42
    panels = [
        {"camera": _ai_cam(hero, card_w, CARD_H, .7), "background": card.get("background", PAPER),
         "under": card.get("under", []), "figures": [{"who": "hero"}], "over": card.get("over", [])},
        {"camera": [X, 200, 1], "captions": _card_text(title, card)},
    ]
    device_w = (WIDTH - (len(DEVICES) - 1)*GUTTER)/len(DEVICES)
    panels += [{"camera": _ai_cam(p, AI_PANEL_W if row == "state" else device_w, AI_ROW_H), "background": PAPER,
                "figures": [{"who": "hero", **p}], "captions": [_label(p["state"] if row == "state" else p["device"])]}
               for row, ps in (("state", states), ("device", devices)) for p in ps]
    four = [{"w": .25} for _ in range(4)]
    return {
        "title": title,
        "subtitle": "Character sheet · card, states and devices",
        "alt": f"Character sheet for {title}, an AI: a card, its mark in four states, and the mark on each of its devices.",
        "page": {"width": WIDTH, "gutter_x": GUTTER, "tiers": [
            {"h": CARD_H, "panels": [{"w": .42}, {"w": .58, "border": False}]},
            {"h": AI_ROW_H, "panels": four},
            {"h": AI_ROW_H, "panels": [{"w": 1/len(DEVICES)} for _ in DEVICES]},
        ]},
        "cast": {"hero": hero},
        "panels": panels,
    }


def _ceph_cam(pose: Params, panel_w: float, panel_h: float, fill: float = .86) -> list[float]:
    """Frame a cephalopod's mantle and arms so they fill the panel's tighter way."""
    x0, y0, x1, y1 = bounds(pose)
    return [round((x0 + x1)/2, 1), round((y0 + y1)/2, 1), round(fill*min(panel_w/(x1 - x0), panel_h/(y1 - y0)), 3)]


def _ceph_face_cam(pose: Params, panel_h: float) -> list[float]:
    """The face and the mantle round it: about 135 scene px from top to bottom at s=1."""
    x, y = face_at(pose)
    return [round(x, 1), round(y - 6*pose.get("s", 1), 1), round(.9*panel_h/(135*pose.get("s", 1)), 3)]


def _ceph_sheet(title: str, look: Params, card: Params) -> dict[str, Any]:
    """A cephalopod's sheet, laid out as a person's: a card, a turnaround and its expressions on the mantle."""
    hero = _standing(look, **{"yaw": 30, **(card.get("pose") or {})})
    rest = _standing(look)
    card_w, six_w = (WIDTH - GUTTER)*.42, (WIDTH - 5*GUTTER)/6
    panels = [
        {"camera": _ceph_cam(_drawn(hero), card_w, CARD_H), "background": card.get("background", PAPER),
         "under": card.get("under", []), "figures": [{"who": "hero"}], "over": card.get("over", [])},
        {"camera": [X, 200, 1], "captions": _card_text(title, card)},
    ]
    panels += [{"camera": _ceph_cam(_drawn(rest, yaw=y), six_w, TURN_H), "background": PAPER,
                "figures": [{"who": "rest", "yaw": y}], "captions": [_label(f"{y}°")]} for y in TURNAROUND]
    faces, rows, n = _moods(look, lambda m: _ceph_face_cam(_drawn(rest, mood=m), MOOD_H))
    six = [{"w": 1/6} for _ in range(6)]
    kind = look.get("species", "octopus")
    return {
        "title": title,
        "subtitle": "Character sheet · card, turnaround and expressions",
        "alt": f"Character sheet for {title}, a {kind}: a card, the {kind} turned through six angles, and {n} expressions.",
        "page": {"width": WIDTH, "gutter_x": GUTTER, "tiers": [
            {"h": CARD_H, "panels": [{"w": .42}, {"w": .58, "border": False}]},
            {"h": TURN_H, "panels": six},
            *rows,
        ]},
        "cast": {"hero": hero, "rest": rest},
        "panels": panels + faces,
    }


def sheet_spec(name: str, look: Any) -> dict[str, Any]:
    """The spec of a character sheet for the cast file `name` (its stem) whose contents are `look`."""
    if not isinstance(look, dict):
        raise ValueError(f"a cast file must be a mapping of keys, not {type(look).__name__}")
    figure_checked({name: _cast_entry(look)}, name)   # a figure that won't draw is refused by the cast file's name
    card = card_of(look)
    figure_checked({name: {**_cast_entry(look), **(card.get("pose") or {})}}, name)   # and as its card poses it
    title = card.get("name", name.replace("-", " ").replace("_", " ").title())
    match look.get("kind"):
        case "ai":
            return _ai_sheet(title, look, card)
        case "cephalopod":
            return _ceph_sheet(title, look, card)
    hero = _standing(look, **{"yaw": 30, **(card.get("pose") or {})})   # a ¾ view unless the card says otherwise
    rest = _standing(look)
    card_text = _card_text(title, card)
    panels = [
        {"camera": _body_cam(hero, CARD_H), "background": card.get("background", PAPER),
         "under": card.get("under", []), "figures": [{"who": "hero"}], "over": card.get("over", [])},
        {"camera": [X, 200, 1], "captions": card_text},
    ]
    panels += [{"camera": _body_cam(rest, TURN_H), "background": PAPER,
                "figures": [{"who": "rest", "yaw": y}], "captions": [_label(f"{y}°")]} for y in TURNAROUND]
    faces, rows, n = _moods(look, lambda m: _face_cam(rest, m))
    six = [{"w": 1/6} for _ in range(6)]
    return {
        "title": title,
        "subtitle": "Character sheet · card, turnaround and expressions",
        "alt": f"Character sheet for {title}: a card, the figure turned through six angles, and {n} expressions.",
        "page": {"width": WIDTH, "gutter_x": GUTTER, "tiers": [
            {"h": CARD_H, "panels": [{"w": .42}, {"w": .58, "border": False}]},
            {"h": TURN_H, "panels": six},
            *rows,
        ]},
        "cast": {"hero": hero, "rest": rest},
        "panels": panels + faces,
    }
