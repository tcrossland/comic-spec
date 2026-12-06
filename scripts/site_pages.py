"""Write the documentation site's gallery and cast pages from the rendered examples.

Each strip in specs/ with an SVG in examples/, and each cast file with a sheet in examples/cast/, gets a page of
its own in docs/gallery/<name>/ or docs/cast/<name>/, beside a copy of its SVG and PNG and a thumbnail of its first
panel, and a card on its folder's index page. rsvg-convert draws the thumbnails with the bundled fonts. Both
folders are generated and git ignores them: run this before `zensical build`.

    .venv/bin/python scripts/site_pages.py
"""
import html
import os
import re
import shutil
import subprocess
import sys
lazy from collections.abc import Callable, Iterable
from pathlib import Path
lazy from typing import Any

import yaml

from comicspec.geometry import Params
from comicspec.png import FONTS_CONF, INSTALL, rsvg_command
from comicspec.sheet import sheet_spec

ROOT = Path(__file__).resolve().parent.parent
# The ref the site is built from: the Pages workflow passes the release tag, so a page links the spec it shows.
SOURCE = f"https://github.com/tcrossland/comic-spec/blob/{os.environ.get('SITE_REF') or 'main'}"

type Item = tuple[str, Any, Path, Path]   # name, the YAML file's data, its SVG and its PNG
type Box = tuple[float, float, float, float]   # x, y, width, height on the page

THUMB = "thumb.png"   # each page's thumbnail, beside its SVG and PNG
THUMB_WIDTH = 400     # px; an index card is about this wide on a desktop, and the whole column on a phone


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


def heading_text(text: str) -> str:
    """Text for a Markdown heading, on one line and shown as written. `<`, `>` and `&` become entities, and a
    backslash goes before each mark the site's Markdown can escape that way, which its breadcrumbs and search then
    show cleanly; not before a parenthesis, since `\\(…\\)` is maths there. What a backslash can't stop becomes a
    numeric entity: the `(` of `(c)`, `(r)` and `(tm)`, a slash between digits (`1/2`) or in `c/o`, and the first
    letter of an ordinal's suffix (`2nd`). Those show as written on the page but not in the search's breadcrumb.
    A title holding `</title` is refused: Zensical writes a page's heading into its `<title>` unescaped, where that
    would end the element; everywhere else the heading's `<` stays an entity."""
    if re.search(r"</title", text, re.I):
        raise ValueError(f"a title or name can't hold '</title': {text!r}")
    t = re.sub(r"([\\`*_{}\[\]#+\-.!$=~^:])", r"\\\1", html.escape(" ".join(text.split()), quote=False))
    t = re.sub(r"\((?=(?:c|r|tm)\))|(?<=\d)/(?=\d)|(?<=c)/(?=o)|(?<=\d)[snrt](?=(?:t|d|h)\b)",
               lambda m: f"&#{ord(m[0])};", t)
    return t


def svg_size(svg: str) -> tuple[str, str]:
    """The width and height an SVG's root element declares, as text, for the page to keep its aspect ratio."""
    head = svg[:svg.index(">")]
    attr: Callable[[str], str] = lambda name: head.split(f' {name}="', 1)[1].split('"', 1)[0]
    return attr("width"), attr("height")


def first_panel(svg: str) -> Box | None:
    """The box round a page's first panel, read from the clip path `layout.compose` gives it (`cp0`, a polygon of
    straight lines), or None for a page without one. A slanted panel's box takes in a corner of the gutter, and can
    take a sliver of the next panel; in a thumbnail that reads as the strip's own border, so it isn't clipped."""
    m = re.search(r'<clipPath id="cp0"><path d="([^"]*)"', svg)
    if m is None:
        return None
    nums = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", m[1])]
    xs, ys = nums[0::2], nums[1::2]
    return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)


def thumb_options(box: Box, width: int = THUMB_WIDTH) -> tuple[list[str], int]:
    """rsvg-convert's options that draw only `box` of the page, scaled to `width` px wide, and the height that
    gives the picture."""
    x, y, w, h = box
    zoom = width / w
    height = round(h * zoom)
    return ["-z", f"{zoom:.6f}", f"--left={-x * zoom:.3f}", f"--top={-y * zoom:.3f}",
            "--page-width", str(width), "--page-height", str(height)], height


def write_thumb(svg: Path, dest: Path) -> tuple[int, int]:
    """Draw the first panel of the page in `svg` (the whole page if it has no panels) to the PNG `dest`,
    THUMB_WIDTH px wide, with the bundled fonts. Returns its width and height. A whole strip at this width
    shrinks its lettering to a few pixels; one panel keeps it legible."""
    if shutil.which("rsvg-convert") is None:
        sys.exit(f"the thumbnails need rsvg-convert, which isn't on the PATH; {INSTALL}")
    text = svg.read_text()
    w, h = svg_size(text)
    box = first_panel(text) or (0.0, 0.0, float(w), float(h))
    options, height = thumb_options(box)
    argv, env = rsvg_command(svg, dest, FONTS_CONF, os.environ)
    done = subprocess.run([argv[0], *options, *argv[1:]], env=env, capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"rsvg-convert failed on {svg}: {done.stderr.strip()}")
    return THUMB_WIDTH, height


def figure(name: str, alt: str, size: tuple[str, str], mobile: tuple[str, str] | None = None) -> str:
    """The SVG in an <object>, so its own fonts load, at full width; the PNG inside it for readers without SVG.
    With a mobile layout's size, its copy follows in an <object> of its own, and the site's stylesheet shows one
    or the other by the screen's width."""
    a = html.escape(alt, quote=True)
    def obj(file: str, size: tuple[str, str], cls: str = "", cap: str = "") -> str:
        w, h = size
        return (f'<object{cls} data="{file}.svg" type="image/svg+xml" role="img" aria-label="{a}" '
                f'style="width: 100%; height: auto; aspect-ratio: {w} / {h}{cap}">'
                f'<img src="{file}.png" alt="{a}"></object>')
    if mobile is None:
        return obj(name, size)
    return (obj(name, size, ' class="strip-desktop"')   # the mobile copy no wider than drawn, so it never scales up
            + obj(f"{name}.mobile", mobile, ' class="strip-mobile"', f"; max-width: {mobile[0]}px"))


def strip_label(name: str, spec: Params) -> tuple[str, str]:
    """A strip's title and description: its spec's `title` and `alt`, else its file name and its title."""
    title = spec.get("title", name)
    return title, spec.get("alt", title)


def cast_label(name: str, cast: Params) -> tuple[str, str]:
    """A character's name and description: the name on their card, else their file name capitalised, and the alt
    text `comicspec sheet` gives their sheet."""
    return (cast.get("card") or {}).get("name", name.capitalize()), sheet_spec(name, cast)["alt"]


def strip_page(name: str, spec: Params, size: tuple[str, str], mobile: tuple[str, str] | None = None) -> str:
    """A strip's page: its title, the strip (and its mobile layout, if it has one), its description and where its
    spec lives."""
    title, alt = strip_label(name, spec)
    more = f" · [Mobile SVG]({name}.mobile.svg)" if mobile else ""
    return "\n\n".join([
        f"# {heading_text(title)}",
        figure(name, alt, size, mobile),
        paragraph(alt),
        f"[Spec]({SOURCE}/specs/{name}.yaml) · [SVG]({name}.svg) · [PNG]({name}.png){more}",
    ]) + "\n"


def cast_page(name: str, cast: Params, size: tuple[str, str], mobile: tuple[str, str] | None = None) -> str:
    """A character's page: their name, their sheet with the alt text `comicspec sheet` gives it, the blurb from
    their card and their cast file."""
    title, alt = cast_label(name, cast)
    blurb = (cast.get("card") or {}).get("blurb", "")
    return "\n\n".join([p for p in [
        f"# {heading_text(title)}",
        figure(name, alt, size),
        blurb.strip() and paragraph(blurb),
        f"[Cast file]({SOURCE}/cast/{name}.yaml) · [SVG]({name}.svg) · [PNG]({name}.png)",
    ] if p]) + "\n"


def steps(before: tuple[str, str] | None, after: tuple[str, str] | None) -> str:
    """The links at the foot of a page to the pages before and after it in its index, each a (name, title), or
    None at either end: `rel="prev"` and `rel="next"`, which the site's script also follows on ← and →."""
    links = ([f"[← {heading_text(before[1])}](../{before[0]}/index.md){{ rel=prev }}"] if before else []) + \
            ([f"[{heading_text(after[1])} →](../{after[0]}/index.md){{ rel=next }}"] if after else [])
    return " ".join(links) + "\n{: .steps }\n" if links else ""


type Entry = tuple[str, str, str, tuple[int, int]]   # name, title, alt text, the thumbnail's width and height


def index_page(title: str, intro: str, entries: Iterable[Entry]) -> str:
    """An index: a heading, a line on what's here, then a grid of cards, each with its entry's title linked to its
    page over its thumbnail, which loads only as it scrolls into view. The thumbnail shows one panel but links the
    whole strip or sheet, so its alt text is the whole one's: it names where the link goes."""
    def card(name: str, label: str, alt: str, size: tuple[int, int]) -> str:
        page = f"{name}/index.md"
        return (f"-   [**{heading_text(label)}**]({page})\n\n"
                f"    [![{alt_text(alt)}]({name}/{THUMB}){{ loading=lazy width={size[0]} height={size[1]} }}]({page})")
    cards = "\n\n".join(card(*e) for e in entries)
    return "\n\n".join([f"# {title}", intro, '<div class="grid cards" markdown>', cards, "</div>"]) + "\n"


def collect(sources: Path, rendered: Path) -> list[Item]:
    """(name, data, svg path, png path) for each YAML file in `sources` with an SVG and PNG in `rendered`."""
    out = []
    for path in sorted(sources.glob("*.yaml")):
        svg, png = rendered / f"{path.stem}.svg", rendered / f"{path.stem}.png"
        if svg.is_file() and png.is_file():
            out.append((path.stem, yaml.safe_load(path.read_text()), svg, png))
    return out


def write_section(folder: Path, items: Iterable[Item], page: Callable[[str, Any, tuple[str, str], tuple[str, str] | None], str], title: str,
                  intro: str, label: Callable[[str, Any], tuple[str, str]]) -> int:
    """Replace `folder` with one page and its pictures per item, and an index of them, each entry labelled by
    `label(name, data)` and shown by a thumbnail of its first panel. Each page ends with links to the pages either
    side of it in the index (`steps`). An item with a mobile layout rendered beside it (`<name>.mobile.svg` and
    `.png`) shows that too, on a phone."""
    if folder.exists():
        shutil.rmtree(folder)
    items = list(items)
    titles = [(name, label(name, data)[0]) for name, data, _, _ in items]
    entries = []
    for i, (name, data, svg, png) in enumerate(items):
        here = folder / name
        here.mkdir(parents=True)
        shutil.copyfile(svg, here / svg.name)
        shutil.copyfile(png, here / png.name)
        mobile = None
        if (m_svg := svg.with_name(f"{name}.mobile.svg")).is_file():
            shutil.copyfile(m_svg, here / m_svg.name)
            shutil.copyfile(m_svg.with_suffix(".png"), here / f"{name}.mobile.png")
            mobile = svg_size(m_svg.read_text())
        side = steps(titles[i - 1] if i else None, titles[i + 1] if i + 1 < len(titles) else None)
        (here / "index.md").write_text(page(name, data, svg_size(svg.read_text()), mobile) + (side and "\n" + side))
        entries.append((name, *label(name, data), write_thumb(here / svg.name, here / THUMB)))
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
