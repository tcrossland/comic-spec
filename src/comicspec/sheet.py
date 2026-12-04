"""Character sheets: a card, a turnaround and a grid of expressions for one cast file.

`sheet_spec` builds an ordinary spec from a character's look, so a sheet renders through `spec.to_svg` and
`spec.to_html` like any strip: there is no drawing code here, only framing."""
from .figure import DEF, grounded

CARD_KEYS = ("name", "blurb", "pose", "background", "under", "over")
TURNAROUND = (-90, -45, 0, 45, 90, 180)
SHEET_MOODS = (   # each a bundle of expression keys, drawn facing the reader
    ("neutral", {}),
    ("happy", dict(eyes="happy", mouth="open", brows="up")),
    ("surprised", dict(eyes="wide", mouth="o", brows="up")),
    ("angry", dict(eyes="narrow", mouth="frown", brows="angry")),
    ("worried", dict(mouth="flat", brows="worried", sweat=True)),
    ("embarrassed", dict(eyes="closed", mouth="flat", brows="worried", blush=True)),
)
PAPER = {"type": "plain", "color": "#F7F3EA"}
X, GROUND = 310, 425
TALL = 240          # a standing figure at s=1, from the soles to the top of the hair, with a little headroom
CARD_H, TURN_H, MOOD_H = 380, 300, 210


def card_of(look):
    """A cast file's `card:` block, checked. Unknown keys are refused rather than ignored."""
    card = look.get("card") or {}
    if not isinstance(card, dict):
        raise ValueError(f"card must be a mapping, not {card!r}")
    unknown = sorted(set(card) - set(CARD_KEYS))
    if unknown:
        raise ValueError(f"unknown card key {', '.join(unknown)}: use {', '.join(CARD_KEYS)}")
    return card


def _standing(look, **over):
    """The figure as a cast entry, standing on the ground at the scene's centre."""
    base = {k: v for k, v in look.items() if k != "card"}
    return {**base, "x": X, "ground": base.get("ground", GROUND), **over}


def _body_cam(pose, panel_h, fill=.86):
    s = pose.get("s", 1)
    return [X, pose["ground"] - TALL*s/2, round(fill*panel_h/(TALL*s), 3)]


def _head_cam(pose, panel_h):
    """Head and shoulders: from the top of the hair to mid-chest, about 105 scene px at s=1."""
    s = pose.get("s", 1)
    q = {**DEF, **pose}
    q = grounded({**q, **{k: tuple(v) for k, v in q.items() if k in ("legA", "legB") and isinstance(v, list)}})
    return [X, q["y"] - 100*s, round(.9*panel_h/(105*s), 3)]


def _label(text):
    return {"text": text, "at": "bottom-left", "width": round(18 + 6.4*len(text)), "size": 11, "fill": "#FBF6EC"}   # hugs the word


def sheet_spec(name, look):
    """The spec of a character sheet for the cast file `name` (its stem) whose contents are `look`."""
    card = card_of(look)
    title = card.get("name", name.replace("-", " ").replace("_", " ").title())
    hero = _standing(look, **{"yaw": 30, **(card.get("pose") or {})})   # a ¾ view unless the card says otherwise
    rest = _standing(look)
    card_text = [{"text": title, "at": "top-left", "width": .9, "size": 40, "italic": False}]
    if card.get("blurb"):
        card_text.append({"text": card["blurb"], "at": [0, .3], "width": .9, "size": 16})
    panels = [
        {"camera": _body_cam(hero, CARD_H), "background": card.get("background", PAPER),
         "under": card.get("under", []), "figures": [{"who": "hero"}], "over": card.get("over", [])},
        {"camera": [X, 200, 1], "captions": card_text},
    ]
    panels += [{"camera": _body_cam(rest, TURN_H), "background": PAPER,
                "figures": [{"who": "rest", "yaw": y}], "captions": [_label(f"{y}°")]} for y in TURNAROUND]
    panels += [{"camera": _head_cam(rest, MOOD_H), "background": PAPER,
                "figures": [{"who": "rest", **m}], "captions": [_label(mood)]} for mood, m in SHEET_MOODS]
    six = [{"w": 1/6} for _ in range(6)]
    return {
        "title": title,
        "subtitle": "Character sheet · card, turnaround and expressions",
        "alt": f"Character sheet for {title}: a card, the figure turned through six angles, and six expressions.",
        "page": {"width": 1216, "tiers": [
            {"h": CARD_H, "panels": [{"w": .42}, {"w": .58, "border": False}]},
            {"h": TURN_H, "panels": six},
            {"h": MOOD_H, "panels": six},
        ]},
        "cast": {"hero": hero, "rest": rest},
        "panels": panels,
    }
