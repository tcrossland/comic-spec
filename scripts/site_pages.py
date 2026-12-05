"""Write the documentation site's gallery and cast pages from the rendered examples.

Each strip in specs/ with an SVG in examples/, and each cast file with a sheet in examples/cast/, gets a page of
its own in docs/gallery/<name>/ or docs/cast/<name>/, beside a copy of its SVG and PNG, and a line on its folder's
index page. Both folders are generated and git ignores them: run this before `zensical build`.

    .venv/bin/python scripts/site_pages.py
"""
import html
import os
import re
import shutil
import sys
lazy from collections.abc import Callable, Iterable
from pathlib import Path
lazy from typing import Any

import yaml

from comicspec.geometry import Params
from comicspec.sheet import sheet_spec

ROOT = Path(__file__).resolve().parent.parent
# The ref the site is built from: the Pages workflow passes the release tag, so a page links the spec it shows.
SOURCE = f"https://github.com/tcrossland/comic-spec/blob/{os.environ.get('SITE_REF') or 'main'}"

type Item = tuple[str, Any, Path, Path]   # name, the YAML file's data, its SVG and its PNG


def paragraph(text: str) -> str:
    """Text as a raw HTML paragraph on one line, which the site's Markdown passes through as written: Zensical's
    extensions format far more than core Markdown (`~sub~`, `==mark==`, `:emoji:`, `(c)`, `$maths$`, `[x]` as
    display maths, `!!! note`), and escaping them one by one would miss the next extension's."""
    return f"<p>{html.escape(' '.join(text.split()), quote=False)}</p>"


def alt_text(text: str) -> str:
    """Text for an image's alt in Markdown, `![…]`, on one line and shown as written: `<`, `>` and `&` as entities,
    and a backslash before each character that would close the brackets, escape, or start code or maths (and before
    `*` and `_`, which can't act inside an alt, harmlessly)."""
    return re.sub(r"([\\`*_\[\]$])", r"\\\1", html.escape(" ".join(text.split()), quote=False))


def svg_size(svg: str) -> tuple[str, str]:
    """The width and height an SVG's root element declares, as text, for the page to keep its aspect ratio."""
    head = svg[:svg.index(">")]
    attr: Callable[[str], str] = lambda name: head.split(f' {name}="', 1)[1].split('"', 1)[0]
    return attr("width"), attr("height")


def figure(name: str, alt: str, size: tuple[str, str]) -> str:
    """The SVG in an <object>, so its own fonts load, at full width; the PNG inside it for readers without SVG."""
    w, h = size
    a = html.escape(alt, quote=True)
    return (f'<object data="{name}.svg" type="image/svg+xml" role="img" aria-label="{a}" '
            f'style="width: 100%; height: auto; aspect-ratio: {w} / {h}">'
            f'<img src="{name}.png" alt="{a}"></object>')


def strip_label(name: str, spec: Params) -> tuple[str, str]:
    """A strip's title and description: its spec's `title` and `alt`, else its file name and its title."""
    title = spec.get("title", name)
    return title, spec.get("alt", title)


def cast_label(name: str, cast: Params) -> tuple[str, str]:
    """A character's name and description: the name on their card, else their file name capitalised, and the alt
    text `comicspec sheet` gives their sheet."""
    return (cast.get("card") or {}).get("name", name.capitalize()), sheet_spec(name, cast)["alt"]


def strip_page(name: str, spec: Params, size: tuple[str, str]) -> str:
    """A strip's page: its title, the strip, its description and where its spec lives."""
    title, alt = strip_label(name, spec)
    return "\n\n".join([
        f"# {title}",
        figure(name, alt, size),
        paragraph(alt),
        f"[Spec]({SOURCE}/specs/{name}.yaml) · [SVG]({name}.svg) · [PNG]({name}.png)",
    ]) + "\n"


def cast_page(name: str, cast: Params, size: tuple[str, str]) -> str:
    """A character's page: their name, their sheet with the alt text `comicspec sheet` gives it, the blurb from
    their card and their cast file."""
    title, alt = cast_label(name, cast)
    blurb = (cast.get("card") or {}).get("blurb", "")
    return "\n\n".join([p for p in [
        f"# {title}",
        figure(name, alt, size),
        blurb.strip() and paragraph(blurb),
        f"[Cast file]({SOURCE}/cast/{name}.yaml) · [SVG]({name}.svg) · [PNG]({name}.png)",
    ] if p]) + "\n"


def index_page(title: str, intro: str, entries: Iterable[tuple[str, str, str]]) -> str:
    """An index: a heading, a line on what's here, then each entry's title linked to its page, over its PNG."""
    entry: Callable[[str, str, str], tuple[str, str]] = lambda name, label, alt: (
        f"## [{label}]({name}/index.md)", f"[![{alt_text(alt)}]({name}/{name}.png)]({name}/index.md)")
    return "\n\n".join([f"# {title}", intro, *[*entry(*e) for e in entries]]) + "\n"


def collect(sources: Path, rendered: Path) -> list[Item]:
    """(name, data, svg path, png path) for each YAML file in `sources` with an SVG and PNG in `rendered`."""
    out = []
    for path in sorted(sources.glob("*.yaml")):
        svg, png = rendered / f"{path.stem}.svg", rendered / f"{path.stem}.png"
        if svg.is_file() and png.is_file():
            out.append((path.stem, yaml.safe_load(path.read_text()), svg, png))
    return out


def write_section(folder: Path, items: Iterable[Item], page: Callable[[str, Any, tuple[str, str]], str], title: str,
                  intro: str, label: Callable[[str, Any], tuple[str, str]]) -> int:
    """Replace `folder` with one page and its pictures per item, and an index of them, each entry labelled by
    `label(name, data)`."""
    if folder.exists():
        shutil.rmtree(folder)
    entries = []
    for name, data, svg, png in items:
        here = folder / name
        here.mkdir(parents=True)
        shutil.copyfile(svg, here / svg.name)
        shutil.copyfile(png, here / png.name)
        (here / "index.md").write_text(page(name, data, svg_size(svg.read_text())))
        entries.append((name, *label(name, data)))
    (folder / "index.md").write_text(index_page(title, intro, entries))
    return len(entries)


def main() -> None:
    docs = ROOT / "docs"
    strips = collect(ROOT / "specs", ROOT / "examples")
    cast = collect(ROOT / "cast", ROOT / "examples" / "cast")
    n = write_section(
        docs / "gallery", sorted(strips, key=lambda s: s[1].get("title", s[0])), strip_page, "Gallery",
        "Every example strip, rendered from its spec. The strips are under CC BY 4.0: reuse them freely, with "
        "credit to Tomas Crossland.",
        strip_label)
    m = write_section(
        docs / "cast", cast, cast_page, "Cast",
        "The shared characters, as character sheets rendered by `comicspec sheet`. A strip pulls one in with "
        "`from:`.",
        cast_label)
    print(f"wrote {n} strip pages to docs/gallery/ and {m} character pages to docs/cast/", file=sys.stderr)


if __name__ == "__main__":
    main()
