"""Scans of public-domain artworks a strip quotes, vendored in `art/` with their source and licence in its README,
and embedded in the page as data URIs, so the SVG stays one self-contained file (ADR 0001)."""
import base64
from pathlib import Path

ART = Path(__file__).parent / "art"
TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}


def names() -> list[str]:
    """The scans there are."""
    return sorted(p.name for p in ART.iterdir() if p.suffix in TYPES)


def scan(name: str) -> str:
    """The data URI of the scan `name` in `art/`."""
    if not isinstance(name, str) or name not in names():
        raise ValueError(f"no artwork scan {name!r}; there are {', '.join(names())}")
    path = ART / name
    return f"data:{TYPES[path.suffix]};base64," + base64.b64encode(path.read_bytes()).decode("ascii")
