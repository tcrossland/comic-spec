"""PNG output: the page's SVG drawn by rsvg-convert (librsvg) with the fonts in the repository's fonts/ folder.

rsvg-convert finds fonts through fontconfig. `fonts/fonts.conf` adds the bundled fonts to the system's; it must be
given as an absolute path, and on macOS Pango needs PANGOCAIRO_BACKEND=fc to use fontconfig at all. The PNG is as
wide as the SVG (the page's `width`)."""
import os
lazy from collections.abc import Mapping
from pathlib import Path

from .geometry import Markup

lazy import shutil   # needed only when a PNG is written
lazy import subprocess
lazy import tempfile

FONTS_CONF = Path(__file__).resolve().parents[2] / "fonts" / "fonts.conf"   # in a source checkout
INSTALL = "install librsvg: brew install librsvg, or apt install librsvg2-bin"


class PngError(Exception):
    """rsvg-convert is missing or failed."""


def rsvg_command(svg: str | os.PathLike[str], dest: str | os.PathLike[str], fonts_conf: str | os.PathLike[str] | None,
                 env: Mapping[str, str]) -> tuple[list[str], dict[str, str]]:
    """(argv, env) that draw the SVG file `svg` to `dest`, with the fonts `fonts_conf` names when it is a file.
    `env` is the environment to start from; it is not changed."""
    env = dict(env)
    if fonts_conf is not None and Path(fonts_conf).is_file():
        env.update(PANGOCAIRO_BACKEND="fc", FONTCONFIG_FILE=str(Path(fonts_conf).resolve()))
    return ["rsvg-convert", str(svg), "-o", str(dest)], env


def write_png(svg_text: Markup, dest: str | os.PathLike[str],
              fonts_conf: str | os.PathLike[str] | None = None) -> str | None:
    """Draw `svg_text` to the PNG file `dest` with the fonts `fonts_conf` names (default FONTS_CONF). Returns a
    warning to show when that file isn't there and the system's fonts were used, else None. Raises PngError if
    rsvg-convert is missing or fails."""
    fonts_conf = FONTS_CONF if fonts_conf is None else Path(fonts_conf)
    if shutil.which("rsvg-convert") is None:
        raise PngError(f"PNG output needs rsvg-convert, which isn't on the PATH; {INSTALL}")
    with tempfile.TemporaryDirectory() as tmp:
        svg = Path(tmp) / "page.svg"
        svg.write_text(svg_text)
        argv, env = rsvg_command(svg, Path(dest).resolve(), fonts_conf, os.environ)
        done = subprocess.run(argv, env=env, capture_output=True, text=True)
    if done.returncode:
        raise PngError(f"rsvg-convert failed on {dest}: {done.stderr.strip()}")
    if not fonts_conf.is_file():
        return f"no fonts/fonts.conf at {fonts_conf}: {dest} uses the system's fonts"
    return None
