"""Moods: named bundles of expression keys. A figure says `mood: happy` rather than setting eyes, brows and mouth
one by one. `MOODS` holds the six every character has, which a character sheet draws; a cast entry's `moods:`
adds its own or overrides one of these. A figure's keys resolve in three layers, each over the one before: the
cast entry's, its mood's, then the panel's."""
lazy from typing import Any

from .geometry import Params

MOODS: frozendict[str, frozendict[str, Any]] = frozendict({   # drawn on a character sheet in this order
    "neutral": frozendict(),
    "happy": frozendict(eyes="happy", mouth="open", brows="up"),
    "surprised": frozendict(eyes="wide", mouth="o", brows="up"),
    "angry": frozendict(eyes="narrow", mouth="frown", brows="angry"),
    "worried": frozendict(mouth="flat", brows="worried", sweat=True),
    "embarrassed": frozendict(eyes="closed", mouth="flat", brows="worried", blush=True),
})
# moods every figure can take that a character sheet doesn't draw
MORE_MOODS: frozendict[str, frozendict[str, Any]] = frozendict({
    "cursing": frozendict(eyes="narrow", brows="angry", mouth="grawlix", marks=["flush"]),
    # temperaments: what a figure is like rather than what it feels
    "sinister": frozendict(eyes="glint", brows="sly", mouth="leer", shadow=True),
    "smug": frozendict(eyes="half", brows="sly", mouth="smirk"),
    "menacing": frozendict(eyes="glint", brows="angry", mouth="gritted", shadow=True),
    "saintly": frozendict(eyes="closed", brows="up", mouth="smile", emit="peace"),
})
MOOD_KEYS = ("eyes", "brows", "mouth", "gaze", "blush", "sweat", "marks", "tilt", "pitch", "lean", "hyaw", "thinking", "emit", "shadow")
CAST_KEYS = ("mood", "moods")   # what a cast entry or a figure says about moods; no drawer sees them


def moods_checked(who: str, moods: Any) -> dict[str, Params]:
    """A cast entry's `moods:` checked: a mapping of names to mappings of mood keys. Unknown keys are refused, so
    a mood can't move a figure or change its look."""
    if moods is None:
        return {}
    if not isinstance(moods, dict):
        raise ValueError(f"{who}: moods must be a mapping of names to keys, such as {{smug: {{eyes: half}}}}, "
                         f"not {moods!r}")
    for name, keys in moods.items():
        if not isinstance(name, str) or not isinstance(keys, dict):
            raise ValueError(f"{who}: mood {name!r} must be a name with a mapping of keys, not {keys!r}")
        unknown = sorted(set(keys) - set(MOOD_KEYS))
        if unknown:
            raise ValueError(f"{who}: mood {name!r} has no {', '.join(map(str, unknown))}: "
                             f"use {', '.join(MOOD_KEYS)}")
    return moods


def _own(who: str, layers: tuple[Params, ...]) -> dict[str, Params]:
    """The `moods:` the layers give, each checked, a later layer's mood over an earlier one's of the same name."""
    return {k: v for layer in layers for k, v in moods_checked(who, layer.get("moods")).items()}


def mood_names(who: str, *layers: Params) -> list[str]:
    """Every mood a figure can take from the layers (a cast entry, then a panel's figure): their own that aren't
    global first, then the global ones, in sheet order."""
    return [*(m for m in _own(who, layers) if m not in MOODS), *MOODS]


def every_mood(who: str, *layers: Params) -> list[str]:
    """Every mood a figure can take, for an error: `mood_names`, then the ones no sheet draws."""
    return [*mood_names(who, *layers), *(m for m in MORE_MOODS if m not in _own(who, layers))]


def with_mood(who: str, entry: Params, fig: Params) -> dict[str, Any]:
    """A figure's keys: the cast entry's, then its mood's, then the panel's, each over the one before. The mood is
    the panel's `mood`, else the entry's; its keys come from the moods the entry and the panel give (the panel's
    over the entry's of the same name), else `MOODS`. An unknown mood is an error naming those available."""
    own = _own(who, (entry, fig))
    merged = {**entry, **fig, **({"moods": own} if own else {})}
    table = {**MOODS, **MORE_MOODS, **own}
    name = merged.get("mood")
    if name is None:
        return merged
    if not isinstance(name, str) or name not in table:
        raise ValueError(f"{who}: no mood {name!r}: use {', '.join(every_mood(who, entry, fig))}")
    return {**entry, **table[name], **fig}
