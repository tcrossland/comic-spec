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
MOOD_KEYS = ("eyes", "brows", "mouth", "gaze", "blush", "sweat", "marks", "tilt", "lean", "hyaw")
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


def mood_names(who: str, entry: Params) -> list[str]:
    """Every mood `entry` can take: its own that aren't global first, then the global ones, in sheet order."""
    own = moods_checked(who, entry.get("moods"))
    return [*(m for m in own if m not in MOODS), *MOODS]


def with_mood(who: str, entry: Params, fig: Params) -> dict[str, Any]:
    """A figure's keys: the cast entry's, then its mood's, then the panel's, each over the one before. The mood is
    the panel's `mood`, else the entry's; its keys come from the moods the entry and the panel give, else
    `MOODS`. An unknown mood is an error naming those available."""
    merged = {**entry, **fig}
    table = {**MOODS, **moods_checked(who, merged.get("moods"))}
    name = merged.get("mood")
    if name is None:
        return merged
    if not isinstance(name, str) or name not in table:
        raise ValueError(f"{who}: no mood {name!r}: use {', '.join(mood_names(who, merged))}")
    return {**entry, **table[name], **fig}
