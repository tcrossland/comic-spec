"""Keys a spec gives that nothing reads, refused with the nearest one that is read."""
lazy from collections.abc import Collection, Iterable, Mapping
lazy from typing import Any
import difflib
import types
import typing

DOCS = "docs/spec-format.md"
LISTED = 16      # name every known key when there are this many or fewer; else point to the docs
NEAR = .7        # how close a typo must be to a known key to be suggested (difflib's ratio)


def unknown(given: Iterable[object], known: Collection[str]) -> list[str]:
    """The keys in `given` that `known` doesn't hold, as text, in order."""
    return sorted({str(k) for k in given} - set(known))


def refuse_unknown(what: str, given: Iterable[object], known: Collection[str], docs: str = "") -> None:
    """Raise a ValueError if `given` holds a key `known` doesn't: `{what} has no eyse; did you mean eyes?`. With no
    near key, name the known keys if there are few, else the section of the spec format (`docs`, its anchor)."""
    bad = unknown(given, known)
    if not bad:
        return
    names = sorted(known) if isinstance(known, (set, frozenset)) else list(known)
    near = {k: m[0] for k in bad if (m := difflib.get_close_matches(k, names, n=1, cutoff=NEAR))}
    msg = f"{what} has no {', '.join(bad)}"
    if near:
        msg += "; did you mean " + ", ".join(near[k] if len(bad) == 1 else f"{near[k]} for {k}" for k in near) + "?"
    elif len(names) <= LISTED or not docs:
        msg += f": use {', '.join(names)}"
    else:
        msg += f": see {DOCS}#{docs}"
    raise ValueError(msg)


SPELLINGS = (("colour", "color"), ("colours", "colors"), ("pattern_colours", "pattern_colors"), ("beard_colour", "beard_color"),
             ("coat_colour", "coat_color"))


def colour_spelled[T](what: str, d: Mapping[str, T], takes: Collection[str]) -> dict[str, T]:
    """d with each colour key spelled as `takes` spells it, British or American: a prop's `colour` becomes its
    `color`, `thinking`'s `color` its `colour`. Both spellings of one key together are refused."""
    out = dict(d)
    for uk, us in SPELLINGS:
        if uk in out and us in out:
            raise ValueError(f"{what}: {uk} and {us} are one key; give one of them")
        own = uk if uk in takes else us if us in takes else None
        other = us if own == uk else uk
        if own is not None and other in out:
            out[own] = out.pop(other)
    return out


def null_kept[T](d: Mapping[str, T], defaults: Mapping[str, object]) -> dict[str, Any]:
    """d with `null` on a key whose default is true or false read as that default, the renderer's and not a cast
    entry's or a mood's: a panel's `blush: null` draws the blush that a cast entry's `blush: false` took away."""
    return {k: defaults[k] if v is None and isinstance(defaults.get(k), bool) else v for k, v in d.items()}


def null_default[T](d: Mapping[str, T], defaults: Mapping[str, object]) -> dict[str, Any]:
    """d with `null` on any key that has a default read as that default, the renderer's and not a cast entry's or a
    mood's: a cast member's `hair: null` draws the default hair. A key whose default is `None` keeps its `null`."""
    return {k: defaults[k] if v is None and defaults.get(k) is not None else v for k, v in d.items()}


def refuse_null(what: str, d: Mapping[str, object], keys: Iterable[str]) -> None:
    """Raise a ValueError if `d` gives `null` for one of `keys`: `page: width can't be null; give it a value`."""
    bad = sorted(k for k in keys if k in d and d[k] is None)
    if bad:
        raise ValueError(f"{what}: {', '.join(bad)} can't be null; give it a value")


def admits_none(annotation: object) -> bool:
    """Whether a drawer's parameter annotation takes `None`: `None`, `object`, or a union with `None` in it."""
    return annotation in (object, type(None)) or (
        typing.get_origin(annotation) in (types.UnionType, typing.Union) and type(None) in typing.get_args(annotation))
