"""Write the documentation site's gallery, artwork and cast pages.

Each strip in specs/ with an SVG in examples/, and each cast file with a sheet in examples/cast/, gets a page of
its own in docs/gallery/<name>/ or docs/cast/<name>/, beside a copy of its SVG and PNG and a thumbnail of its first
panel, and a card on its folder's index page. A strip with copies drawn by AI models in examples/<name>/ shows
them on its page too. Each traced artwork gets a page in docs/art/<name>/, its trace
drawn at every level of detail as SVG files written here. rsvg-convert draws the thumbnails with the bundled
fonts. The three folders are generated and git ignores them: run this before `zensical build`.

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

from comicspec.art import CUT, DETAILS, RAMPS, laid, trace_text, traced, traces
from comicspec.geometry import Params
from comicspec.greatwave import ORIGIN, PRINT_H, PRINT_W, greatwave
from comicspec.palette import PALETTES, recoloured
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


def figure(name: str, alt: str, size: tuple[str, str], mobile: tuple[str, str] | None = None,
           links: Iterable[Link] = ()) -> str:
    """The SVG in an <object>, so its own fonts load, at full width; the PNG inside it for readers without SVG.
    With a mobile layout's size, its copy follows in an <object> of its own, and the site's stylesheet shows one
    or the other by the screen's width. `links` lays a link over each of its panels that opens an artwork's
    page: the SVG itself holds none, so the file is the same wherever it is shown."""
    a = html.escape(alt, quote=True)
    over = "".join(
        f'<a href="../../art/{work}/" aria-label="{html.escape(WORKS[work][1], quote=True)}" style="left: {100 * x / float(size[0]):.3f}%; '
        f'top: {100 * y / float(size[1]):.3f}%; width: {100 * w / float(size[0]):.3f}%; '
        f'height: {100 * h / float(size[1]):.3f}%"></a>' for (x, y, w, h), work in links)
    def obj(file: str, size: tuple[str, str], cls: str = "", cap: str = "") -> str:
        w, h = size
        return (f'<object{cls} data="{file}.svg" type="image/svg+xml" role="img" aria-label="{a}" '
                f'style="width: 100%; height: auto; aspect-ratio: {w} / {h}{cap}">'
                f'<img src="{file}.png" alt="{a}"></object>')
    if mobile is None:
        return f'<div class="strip-links">{obj(name, size)}{over}</div>' if over else obj(name, size)
    desktop = (f'<div class="strip-links strip-desktop">{obj(name, size)}{over}</div>' if over
               else obj(name, size, ' class="strip-desktop"'))
    # the mobile copy no wider than drawn, so it never scales up; its panels sit elsewhere, so it has no links
    return desktop + obj(f"{name}.mobile", mobile, ' class="strip-mobile"', f"; max-width: {mobile[0]}px")


def strip_label(name: str, spec: Params) -> tuple[str, str]:
    """A strip's title and description: its spec's `title` and `alt`, else its file name and its title."""
    title = spec.get("title", name)
    return title, spec.get("alt", title)


def cast_label(name: str, cast: Params) -> tuple[str, str]:
    """A character's name and description: the name on their card, else their file name capitalised, and the alt
    text `comicspec sheet` gives their sheet."""
    return (cast.get("card") or {}).get("name", name.capitalize()), sheet_spec(name, cast)["alt"]


def strip_page(name: str, spec: Params, size: tuple[str, str], mobile: tuple[str, str] | None = None,
               svg: str = "") -> str:
    """A strip's page: its title, the strip (and its mobile layout, if it has one), its description, the traced
    artworks it hangs, each linked to its page, and where its spec lives. Given the strip's `svg`, a panel that
    shows only an artwork is a link to it too (`panel_links`)."""
    title, alt = strip_label(name, spec)
    more = f" · [Mobile SVG]({name}.mobile.svg)" if mobile else ""
    hung = " · ".join(f"[{heading_text(WORKS[w][1])}](../../art/{w}/index.md)" for w in works_shown(spec))
    return "\n\n".join([p for p in [
        f"# {heading_text(title)}",
        figure(name, alt, size, mobile, panel_links(spec, svg)),
        paragraph(alt),
        hung and f"Traced here: {hung}",
        f"[Spec]({SOURCE}/specs/{name}.yaml) · [SVG]({name}.svg) · [PNG]({name}.png){more}",
    ] if p]) + "\n"


def cast_page(name: str, cast: Params, size: tuple[str, str], mobile: tuple[str, str] | None = None,
              svg: str = "") -> str:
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


type Copy = tuple[str, str, str]   # a copy's file stem, who drew it, and a note on what it kept, dropped or invented

COPIES = "copies.yaml"   # in examples/<strip>/: the list of that strip's copies drawn by AI models, not by comicspec


def copies(folder: Path) -> tuple[str, list[Copy]]:
    """A strip's model-drawn copies, from `folder`'s COPIES file: the line that introduces them, and each one's
    (file stem, who drew it, note), in the file's order. ("", []) for a strip with none."""
    if not (folder / COPIES).is_file():
        return "", []
    data = yaml.safe_load((folder / COPIES).read_text())
    return str(data["intro"]).strip(), [(str(c["file"]), str(c["by"]), str(c["note"]).strip()) for c in data["copies"]]


def copy_size(svg: str) -> tuple[str, str]:
    """A hand-written page's width and height, from its root's attributes wherever its writer put them:
    `svg_size` reads only the opening tag comicspec writes."""
    root = re.search(r"<svg\b[^>]*>", svg)
    found = [re.search(rf'\s{name}="([\d.]+)(?:px)?"', root[0] if root else "") for name in ("width", "height")]
    if not all(found):
        sys.exit("a model-drawn copy's <svg> has no width and height in px")
    return found[0][1], found[1][1]   # type: ignore[index]


def kilobytes(size: int) -> str:
    return f"{round(size / 1000)} kB"


def copies_section(name: str, folder: Path, ours: int) -> str:
    """The part of a strip's page that shows its model-drawn copies under the comicspec one: the line introducing
    them and the brief they were drawn from, then each copy under who drew it, as figure() shows a strip, with
    the note on it and its file's size. `ours` is the comicspec SVG's size in bytes, given for comparison. ""
    for a strip with none."""
    intro, drawn = copies(folder)
    if not drawn:
        return ""
    count = {2: "two", 3: "three", 4: "four", 5: "five"}.get(len(drawn), str(len(drawn)))
    parts = [f"## The same strip, drawn by {count} models" if len(drawn) > 1 else "## The same strip, drawn by a model",
             paragraph(intro),
             f"[The brief]({SOURCE}/examples/{name}/brief.md) · the comicspec version above is {kilobytes(ours)} of SVG."]
    for stem, by, note in drawn:
        svg = folder / f"{stem}.svg"
        parts += [f"### {heading_text(by)}",
                  figure(stem, f"The strip as drawn by {by}. {note}", copy_size(svg.read_text())),
                  paragraph(note),
                  f"[SVG]({stem}.svg) · {kilobytes(svg.stat().st_size)}"]
    return "\n\n".join(parts) + "\n"


def write_copies(folder: Path, here: Path) -> None:
    """Copy a strip's model-drawn SVGs from `folder` into its page's folder `here`, each with a PNG drawn by
    rsvg-convert with the bundled fonts, for a reader without SVG."""
    for stem, _, _ in copies(folder)[1]:
        shutil.copyfile(folder / f"{stem}.svg", here / f"{stem}.svg")
        argv, env = rsvg_command(here / f"{stem}.svg", here / f"{stem}.png", FONTS_CONF, os.environ)
        done = subprocess.run(argv, env=env, capture_output=True, text=True)
        if done.returncode:
            sys.exit(f"rsvg-convert failed on {folder / stem}.svg: {done.stderr.strip()}")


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


def write_section(folder: Path, items: Iterable[Item],
                  page: Callable[[str, Any, tuple[str, str], tuple[str, str] | None, str], str], title: str,
                  intro: str, label: Callable[[str, Any], tuple[str, str]]) -> int:
    """Replace `folder` with one page and its pictures per item, and an index of them, each entry labelled by
    `label(name, data)` and shown by a thumbnail of its first panel. Each page ends with links to the pages either
    side of it in the index (`steps`). An item with a mobile layout rendered beside it (`<name>.mobile.svg` and
    `.png`) shows that too, on a phone. One with a folder of model-drawn copies beside it (`<name>/copies.yaml`)
    shows those under it (`copies_section`)."""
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
        drawn = svg.read_text()
        write_copies(svg.parent / name, here)
        others = copies_section(name, svg.parent / name, svg.stat().st_size)
        (here / "index.md").write_text(page(name, data, svg_size(drawn), mobile, drawn) + (others and "\n" + others)
                                       + (side and "\n" + side))
        entries.append((name, *label(name, data), write_thumb(here / svg.name, here / THUMB)))
    (folder / "index.md").write_text(index_page(title, intro, entries))
    return len(entries)


type Work = tuple[str, str, str]   # who made it, its title, and when
type Picture = tuple[str, str, str, str]   # its file's stem, its label, a line on what it shows, and its SVG

# Works in copyright, traced for the strip that parodies them (ADR 0005): shown in that strip only, so none has
# a page, a link from a panel or a place in a strip's list of the works it hangs.
STRIP_ONLY = frozenset({"soup-can", "aneto-caldo", "avecrem"})
# The traced artworks, in the order their pages go. A trace with no row here and not in STRIP_ONLY fails a test.
WORKS: dict[str, Work] = {
    "great-wave": ("Katsushika Hokusai", "Under the Wave off Kanagawa (The Great Wave)", "c. 1830–32"),
    "red-fuji": ("Katsushika Hokusai", "South Wind, Clear Sky (Red Fuji)", "c. 1830–32"),
    "sudden-shower": ("Utagawa Hiroshige", "Sudden Shower over Shin-Ōhashi Bridge and Atake", "1857"),
    "takiyasha-left": ("Utagawa Kuniyoshi", "Takiyasha the Witch and the Skeleton Spectre, left sheet", "c. 1844"),
    "takiyasha-centre": ("Utagawa Kuniyoshi", "Takiyasha the Witch and the Skeleton Spectre, centre sheet", "c. 1844"),
    "takiyasha-right": ("Utagawa Kuniyoshi", "Takiyasha the Witch and the Skeleton Spectre, right sheet", "c. 1844"),
    "glittering-sea": ("Yoshida Hiroshi", "Glittering Sea (Hikaru umi)", "1926"),
    "sailing-boats-evening": ("Yoshida Hiroshi", "Sailing Boats: Evening", "1926"),
    "sailing-boats-night": ("Yoshida Hiroshi", "Sailing Boats: Night", "1926"),
    "sailing-boats-mist": ("Yoshida Hiroshi", "Sailing Boats: Mist", "1926"),
    "taj-mahal-mist": ("Yoshida Hiroshi", "The Taj Mahal in Morning Mist, No. 5", "1932"),
    "hirosaki-castle": ("Yoshida Hiroshi", "Hirosaki Castle", "1935"),
    "yomei-gate": ("Yoshida Hiroshi", "Yōmei Gate (Yōmeimon)", "1937"),
    "toshogu-shrine": ("Yoshida Hiroshi", "Tōshōgū Shrine", "1937"),
    "mona-lisa": ("Leonardo da Vinci", "Mona Lisa", "c. 1503–19"),
    "pop-mona": ("An AI image tool, for the repository's maintainer", "A pop-art print after the Mona Lisa", "undated"),
    "rhinoceros": ("Albrecht Dürer", "The Rhinoceros", "1515"),
    "harvesters": ("Pieter Bruegel the Elder", "The Harvesters", "1565"),
    "young-woman": ("Johannes Vermeer", "Study of a Young Woman", "c. 1665–67"),
    "dance-class": ("Edgar Degas", "The Dance Class", "1874"),
    "madame-x": ("John Singer Sargent", "Madame X (Virginie Amélie Avegno Gautreau)", "1883–84"),
    "grande-jatte-study": ("Georges Seurat", "Study for “A Sunday on La Grande Jatte”", "1884"),
    "wheat-field": ("Vincent van Gogh", "Wheat Field with Cypresses", "1889"),
    "mada-primavesi": ("Gustav Klimt", "Mäda Primavesi", "1912–13"),
}
ART_SIDE = 640   # px the longer side of an artwork's picture is shown at, so a portrait is as tall as a landscape
                 # is wide: narrower than the column on a desktop, and scaled down to it on a phone, never up
RED = {"deep": "#8C2B23", "mid": "#C4604E", "pale": "#F0CDB4", "line": "#4A1814"}   # the wave reprinted in red inks
STEPS = ["medium", "rough", "low", "medium"]   # the levels the wave steps through, a second each
REINKED = "medium"   # the level a page shows a trace at in other inks


def standalone(markup: str, width: float, height: float) -> str:
    """Markup drawn `width` by `height` from the origin, as an SVG file of its own."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" height="{height:g}" '
            f'viewBox="0 0 {width:g} {height:g}">{markup}</svg>')


def trace_svg(name: str, detail: str, ramp: str | None = None, palette: str | None = None) -> str:
    """The traced artwork `name` at a level of detail, alone: its longer side ART_SIDE, the other as its shape makes it.
    With a `ramp`, in the tones of that one colour; with a `palette`, in that strip style's colours."""
    trace = traced(name, detail)
    scale = ART_SIDE / max(trace.width, trace.height)
    width, height = round(trace.width * scale), round(trace.height * scale)
    drawn = laid(name, trace, width, height, ramp=ramp)
    if palette is not None:
        drawn = recoloured(drawn, PALETTES[palette])
    return standalone(drawn, width, height)


def wave_svg(palette: str | None = None, **keys: Any) -> str:
    """The `greatwave` background alone in its print's frame, drawn as `keys` ask (`source`, `layers`, `colours`,
    `detail`, `step`) and, with a `palette`, in that strip style's colours."""
    drawn = greatwave(**keys)
    if palette is not None:
        drawn = recoloured(drawn, PALETTES[palette])
    return standalone(f'<g transform="translate({-ORIGIN[0]:g} {-ORIGIN[1]:g})">{drawn}</g>', PRINT_W, PRINT_H)


def levels(name: str) -> list[Picture]:
    """An artwork's trace at each level of detail, roughest first, each with the weight a page pays for it."""
    return [(f"{name}.{level}", level.capitalize(),
             f"{len(trace_text(name, level).encode()) / 1000:.0f} KB of paths.", trace_svg(name, level))
            for level in DETAILS]


def wave_extras() -> list[Picture]:
    """What the great wave's page shows besides its levels: the one trace in two strip styles, its key block
    alone, a reprint in other inks, the trace stepping through its levels, and what it is a trace of."""
    trace = {"source": "trace", "detail": "low"}
    return [
        ("great-wave.manga-bw", "In manga-bw", "The trace in a strip's `manga-bw` style.", wave_svg("manga-bw", **trace)),
        ("great-wave.noir", "In noir", "The trace in a strip's `noir` style.", wave_svg("noir", **trace)),
        ("great-wave.line", "The key block alone", "`layers: [paper, line]`: the print's line on its paper.",
         wave_svg(**trace, layers=["paper", "line"])),
        ("great-wave.red", "Reprinted in red", "`colours` gives four of the blocks other inks.",
         wave_svg(**trace, colours=RED)),
        ("great-wave.stepped", "Stepping through its levels",
         f"`detail: [{', '.join(STEPS)}]`, a second each: an animation with no script.",
         wave_svg(source="trace", detail=STEPS, step=1)),
        ("great-wave.drawn", "Redrawn by hand", "`source: drawn`: the same print as geometry written by hand.",
         wave_svg()),
        ("great-wave.scan", "The scan", "`source: scan`: the museum's photograph the trace was made from.",
         wave_svg(source="scan")),
    ]


def reinkings(name: str, ramps: Iterable[str] = ()) -> list[Picture]:
    """An artwork's trace printed in other inks, at REINKED: in a strip's `ukiyo-e` style, the great wave's own
    blues, and on each of the `ramps` named."""
    return [(f"{name}.ukiyo-e", "In ukiyo-e", "The trace in a strip's `ukiyo-e` style: the great wave's inks.",
             trace_svg(name, REINKED, palette="ukiyo-e"))] + [
        (f"{name}.{ramp}", f"On the {ramp} ramp", f"`ramp: {ramp}`: " + (
            "two tones and none between, the darker half of the inks black." if ramp in CUT else
            "each layer a tone of one colour, by its rank in lightness."), trace_svg(name, REINKED, ramp=ramp))
        for ramp in ramps]


def art_pictures(name: str) -> list[Picture]:
    """Every picture on an artwork's page, in order: its levels, then what its page alone shows (the great
    wave's variants, the Mona Lisa and the pop print after her in other inks)."""
    more = {"great-wave": wave_extras, "mona-lisa": lambda: reinkings("mona-lisa", RAMPS),
            "pop-mona": lambda: reinkings("pop-mona")}
    return levels(name) + (more[name]() if name in more else [])


def art_label(name: str) -> tuple[str, str]:
    """An artwork's title and a line describing its page's pictures."""
    who, title, _ = WORKS[name]
    return title, f"{title}, by {who}, traced to flat vector shapes."


def art_page(name: str, pictures: Iterable[tuple[str, str, str, tuple[str, str]]]) -> str:
    """An artwork's page: its title, who made it and when, then each picture under its label at the column's
    size, its longer side the same on every page, the first loaded with the page and the rest as they scroll into view; and where its source and
    licence are recorded. A picture is (stem, label, line, size)."""
    who, title, when = WORKS[name]
    parts = [f"# {heading_text(title)}", paragraph(f"{who}, {when}. Traced to flat vector shapes at four levels "
                                                  f"of detail; a strip hangs it with the painting prop.")]
    for i, (stem, label, line, size) in enumerate(pictures):
        scale = ART_SIDE / max(float(size[0]), float(size[1]))   # whatever size its file is drawn at
        w, h = round(float(size[0]) * scale), round(float(size[1]) * scale)
        alt = html.escape(f"{title}: {label.lower()}", quote=True)
        lazy = "" if i == 0 else ' loading="lazy"'
        parts += [f"## {heading_text(label)}",
                  f'<img src="{stem}.svg" alt="{alt}" width="{w}" height="{h}"{lazy} '
                  f'class="artwork" style="max-width: {w}px">',
                  f"{line} [SVG]({stem}.svg)"]
    parts.append(f"[Source and licence]({SOURCE}/src/comicspec/art/README.md) · [How it was traced](../../tracing.md)")
    return "\n\n".join(parts) + "\n"


def write_art(folder: Path) -> int:
    """Replace `folder` with a page for each traced artwork, its pictures beside it as SVG files, and an index
    of them, each shown by a thumbnail of its trace at `low`."""
    if folder.exists():
        shutil.rmtree(folder)
    names = [n for n in WORKS if n in traces()]
    titles = [(n, art_label(n)[0]) for n in names]
    entries = []
    for i, name in enumerate(names):
        here = folder / name
        here.mkdir(parents=True)
        shown = []
        for stem, label, line, svg in art_pictures(name):
            (here / f"{stem}.svg").write_text(svg)
            shown.append((stem, label, line, svg_size(svg)))
        side = steps(titles[i - 1] if i else None, titles[i + 1] if i + 1 < len(titles) else None)
        (here / "index.md").write_text(art_page(name, shown) + (side and "\n" + side))
        entries.append((name, *art_label(name), write_thumb(here / f"{name}.low.svg", here / THUMB)))
    (folder / "index.md").write_text(index_page(
        "Artworks", "The public-domain artworks traced to vector paths, each at every level of detail. A strip "
        "hangs one with the `painting` prop.", entries))
    return len(entries)


type Link = tuple[Box, str]   # a panel's box on the page, and the artwork its click opens
BARE = {"camera", "background", "over", "captions", "font", "style"}   # the keys a panel of an artwork alone may have


def panel_boxes(svg: str) -> list[Box]:
    """The box round each of a page's panels, in order, from the clip paths `layout.compose` gives them (`cp0`,
    `cp1`, …); a slanted panel's box takes in the corners of its gutter."""
    boxes = []
    for i, d in sorted((int(m[1]), m[2]) for m in re.finditer(r'<clipPath id="cp(\d+)"><path d="([^"]*)"', svg)):
        nums = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", d)]
        xs, ys = nums[0::2], nums[1::2]
        boxes.append((min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)))
    return boxes


def works_shown(part: Any) -> list[str]:
    """The traced artworks a panel, or any part of a spec, draws, in the order it names them: each `painting`'s
    `work` (the Mona Lisa if it names none) and a `greatwave` drawn from its trace or its scan. Only works with
    a page are named, each once."""
    found: list[str] = []
    if isinstance(part, dict):
        if part.get("type") == "painting":
            work = part.get("work", "mona-lisa")
            found += [w for w in (work if isinstance(work, list) else [work]) if isinstance(w, str)]
        elif part.get("type") == "greatwave" and part.get("source") in ("trace", "scan"):
            found.append("great-wave")
        for value in part.values():
            found += works_shown(value)
    elif isinstance(part, list):
        for value in part:
            found += works_shown(value)
    return [w for w in dict.fromkeys(found) if w in WORKS]


def panel_links(spec: Params, svg: str) -> list[Link]:
    """The panels of a strip that click through to an artwork's page, each with its box: a panel that shows a
    traced work and nothing else. That is one `painting` alone on a plain wall, or the great wave's trace or scan
    as the background with nothing over it, in a panel with no key but those in BARE: any other (a figure, a
    balloon, an inset, a layer, `under`) may draw something a link would cover, and the page's own layers draw
    in every panel. Nor a panel with an animation, since a link over it would take the click that plays it
    again. A frame of several sheets links the middle one, the earlier of a middle two, whose page steps to the
    others."""
    links = []
    panels = spec.get("panels") or []
    page = spec.get("page")
    if isinstance(page, dict) and page.get("layers"):
        return []
    for i, box in enumerate(panel_boxes(svg)[:len(panels)]):
        panel = panels[i] if isinstance(panels[i], dict) else {}
        ground = panel.get("background")
        ground = ground.get("type") if isinstance(ground, dict) else ground
        over = panel.get("over") or []
        hung = (isinstance(over, list) and len(over) == 1 and isinstance(over[0], dict)
                and over[0].get("type") == "painting" and ground in (None, "none", "plain"))
        works = works_shown(panel)
        if (works and (hung or (ground == "greatwave" and not over)) and set(panel) <= BARE
                and f"panel{i}.click" not in svg):
            links.append((box, works[(len(works) - 1) // 2]))
    return links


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
    a = write_art(docs / "art")
    print(f"wrote {n} strip pages to docs/gallery/, {a} artwork pages to docs/art/ and {m} character pages to "
          f"docs/cast/", file=sys.stderr)


if __name__ == "__main__":
    main()
