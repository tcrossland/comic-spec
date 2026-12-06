"""Keys a spec gives that nothing reads, refused with the nearest one that is read."""
lazy from collections.abc import Collection, Iterable
import difflib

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
