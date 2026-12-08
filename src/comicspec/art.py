"""Public-domain artworks a strip quotes, vendored in `art/` with their source and licence in its README: a scan,
embedded in the page as a data URI so the SVG stays one self-contained file (ADR 0001), or a trace of one, its
colour blocks as named layers of vector paths (ADR 0002; `scripts/trace_art.py` writes them)."""
import base64
import functools
import gzip
import json
import zlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from .geometry import HEX, Markup, E
from .keys import refuse_unknown

ART = Path(__file__).parent / "art"
TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}
TRACE = ".trace.json.gz"   # a trace is JSON, gzipped on disk to keep the checkout small
DETAILS = ("rough", "low", "medium", "high")   # the levels of detail a trace comes in, a file each
READS = 1   # the newest version of a trace's file this reads; a file that names none is version 1


def names() -> list[str]:
    """The scans there are."""
    return sorted(p.name for p in ART.iterdir() if p.suffix in TYPES)


def scan(name: str) -> str:
    """The data URI of the scan `name` in `art/`."""
    if not isinstance(name, str) or name not in names():
        raise ValueError(f"no artwork scan {name!r}; there are {', '.join(names())}")
    path = ART / name
    return f"data:{TYPES[path.suffix]};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


@dataclass(frozen=True)
class Layer:
    """One block of a traced artwork: its name, the colour it is printed in and its path data."""
    name: str
    fill: str
    d: str


@dataclass(frozen=True)
class Trace:
    """A traced artwork: its layers from the bottom up, in a frame `width` by `height`, and the version of the
    file it was read from."""
    width: int
    height: int
    layers: tuple[Layer, ...]
    version: int = 1


def trace_file(name: str, detail: str) -> Path:
    return ART / f"{name}.{detail}{TRACE}"


def traces() -> list[str]:
    """The traced artworks there are, by name: those with a file at every level of detail."""
    found = {p.name.removesuffix(TRACE).rsplit(".", 1)[0] for p in ART.iterdir() if p.name.endswith(TRACE)}
    return sorted(n for n in found if all(trace_file(n, d).exists() for d in DETAILS))


def trace_text(name: str, detail: str) -> str:
    """A trace's JSON, unpacked: what its size and its hash in the README are taken from, since the packed bytes
    vary with the zlib that wrote them."""
    path = trace_file(name, detail)
    try:
        if not (data := path.read_bytes()):
            raise EOFError("the file is empty")
        return gzip.decompress(data).decode()
    except (OSError, EOFError, zlib.error, UnicodeDecodeError) as e:
        raise ValueError(f"{path.name} is not a readable trace ({e}): trace it again with scripts/trace_art.py") from e


def version(file: str, data: object) -> int:
    """The version a trace's JSON says its file is, 1 if it says none. Refused, naming the file, if it isn't a
    whole number from 1, or is newer than this reads: a later tracer writes what this can't draw."""
    if not isinstance(data, Mapping):
        raise ValueError(f"{file} is not a trace (its JSON is not a mapping): trace it again with "
                         "scripts/trace_art.py")
    v = data.get("version", 1)
    if isinstance(v, bool) or not isinstance(v, int) or v < 1:
        raise ValueError(f"{file}: version must be a whole number from 1, or left out for 1, not {v!r}")
    if v > READS:
        raise ValueError(f"{file} is a version {v} trace, and this comicspec reads up to version {READS}: update "
                         "comicspec, or trace it again with this one's scripts/trace_art.py")
    return v


@functools.cache
def _read(name: str, detail: str) -> Trace:
    data = json.loads(trace_text(name, detail))
    says = version(trace_file(name, detail).name, data)
    return Trace(data["width"], data["height"], tuple(Layer(v["name"], v["fill"], v["d"]) for v in data["layers"]),
                 says)


def detailed(what: str, detail: object) -> str:
    """A level of detail a spec gives, `medium` if it gives none (`null`)."""
    if detail is None:
        return "medium"
    if not isinstance(detail, str) or detail not in DETAILS:
        raise ValueError(f"{what}: detail must be one of {', '.join(DETAILS)}, not {detail!r}")
    return detail


def traced(name: str, detail: str = "medium") -> Trace:
    """The traced artwork `name` in `art/`, at a level of detail."""
    if not isinstance(name, str) or name not in traces():
        raise ValueError(f"no traced artwork {name!r}; there are {', '.join(traces())}")
    return _read(name, detailed(f"traced artwork {name}", detail))


def _chosen(what: str, trace: Trace, layers: object) -> frozenset[str]:
    known = [v.name for v in trace.layers]
    if layers is None:
        return frozenset(known)
    if not isinstance(layers, list) or not layers or not all(isinstance(v, str) for v in layers):
        raise ValueError(f"{what}: layers must be a list of layer names ({', '.join(known)}), or left out, "
                         f"not {layers!r}")
    refuse_unknown(f"{what}: layers", layers, known)
    return frozenset(layers)


def _inks(what: str, trace: Trace, colours: object) -> dict[str, str]:
    known = [v.name for v in trace.layers]
    if colours is None:
        return {}
    if not isinstance(colours, Mapping) or not all(isinstance(k, str) for k in colours):
        raise ValueError(f"{what}: colours must map layer names ({', '.join(known)}) to hex colours, or be left "
                         f"out, not {colours!r}")
    refuse_unknown(f"{what}: colours", colours, known)
    for k, v in colours.items():
        if v is not None and (not isinstance(v, str) or not HEX.fullmatch(v)):
            raise ValueError(f"{what}: colours: {k} must be a hex colour such as #284462, or null for the "
                             f"artwork's own, not {v!r}")
    return {k: v for k, v in colours.items() if v is not None}


def laid(what: str, trace: Trace, width: float, height: float, layers: Sequence[str] | None = None,
         colours: Mapping[str, str | None] | None = None) -> Markup:
    """A traced artwork drawn `width` by `height` from the origin: the layers named in `layers` (all of them if
    it is left out), bottom up in the artwork's own order whatever order they are named in, each in its own
    colour or the one `colours` gives it. `what` names the item in an error."""
    chosen, inks = _chosen(what, trace, layers), _inks(what, trace, colours)
    paths = "".join(E("path", d=v.d, fill=inks.get(v.name, v.fill), fill_rule="evenodd")
                    for v in trace.layers if v.name in chosen and v.d)   # a block too small for this detail is empty
    # five significant figures: `f` keeps one decimal, which is too coarse for a scale
    return E("g", paths, transform=f"scale({width/trace.width:.5g} {height/trace.height:.5g})")
