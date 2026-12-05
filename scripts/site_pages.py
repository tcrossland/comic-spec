"""Write the documentation site's gallery and cast pages from the rendered examples.

Each strip in specs/ with an SVG in examples/, and each cast file with a sheet in examples/cast/, gets a page of
its own in docs/gallery/<name>/ or docs/cast/<name>/, beside a copy of its SVG and PNG, and a line on its folder's
index page. Both folders are generated and git ignores them: run this before `zensical build`.

    .venv/bin/python scripts/site_pages.py
"""
import html
import shutil
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SOURCE = "https://github.com/tcrossland/comic-spec/blob/main"


def svg_size(svg):
    """The width and height an SVG's root element declares, as text, for the page to keep its aspect ratio."""
    head = svg[:svg.index(">")]
    attr = lambda name: head.split(f' {name}="', 1)[1].split('"', 1)[0]
    return attr("width"), attr("height")


def figure(name, alt, size):
    """The SVG in an <object>, so its own fonts load, at full width; the PNG inside it for readers without SVG."""
    w, h = size
    a = html.escape(alt, quote=True)
    return (f'<object data="{name}.svg" type="image/svg+xml" role="img" aria-label="{a}" '
            f'style="width: 100%; height: auto; aspect-ratio: {w} / {h}">'
            f'<img src="{name}.png" alt="{a}"></object>')


def strip_page(name, spec, size):
    """A strip's page: its title, the strip, its description and where its spec lives."""
    title = spec.get("title", name)
    alt = spec.get("alt", title)
    return "\n\n".join([
        f"# {title}",
        figure(name, alt, size),
        alt,
        f"[Spec]({SOURCE}/specs/{name}.yaml) · [SVG]({name}.svg) · [PNG]({name}.png)",
    ]) + "\n"


def cast_page(name, cast, size):
    """A character's page: their name, their sheet, the blurb from their card and their cast file."""
    card = cast.get("card") or {}
    title = card.get("name", name.capitalize())
    blurb = card.get("blurb", "")
    alt = f"Character sheet for {title}: a card, the figure turned through six angles, and six expressions."
    return "\n\n".join([p for p in [
        f"# {title}",
        figure(name, alt, size),
        blurb,
        f"[Cast file]({SOURCE}/cast/{name}.yaml) · [SVG]({name}.svg) · [PNG]({name}.png)",
    ] if p]) + "\n"


def index_page(title, intro, entries):
    """An index: a heading, a line on what's here, then each entry's title linked to its page, over its PNG."""
    parts = [f"# {title}", intro]
    for name, label, alt in entries:
        parts += [f"## [{label}]({name}/index.md)", f'[![{alt.replace("]", ")").replace("[", "(")}]({name}/{name}.png)]({name}/index.md)']
    return "\n\n".join(parts) + "\n"


def collect(sources, rendered):
    """(name, data, svg path, png path) for each YAML file in `sources` with an SVG and PNG in `rendered`."""
    out = []
    for path in sorted(sources.glob("*.yaml")):
        svg, png = rendered / f"{path.stem}.svg", rendered / f"{path.stem}.png"
        if svg.is_file() and png.is_file():
            out.append((path.stem, yaml.safe_load(path.read_text()), svg, png))
    return out


def write_section(folder, items, page, title, intro, label):
    """Replace `folder` with one page and its pictures per item, and an index of them."""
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


def main():
    docs = ROOT / "docs"
    strips = collect(ROOT / "specs", ROOT / "examples")
    cast = collect(ROOT / "cast", ROOT / "examples" / "cast")
    n = write_section(
        docs / "gallery", sorted(strips, key=lambda s: s[1].get("title", s[0])), strip_page, "Gallery",
        "Every example strip, rendered from its spec. The strips are under CC BY 4.0: reuse them freely, with "
        "credit to Tomas Crossland.",
        lambda name, spec: (spec.get("title", name), spec.get("alt", name)))
    m = write_section(
        docs / "cast", cast, cast_page, "Cast",
        "The shared characters, as character sheets rendered by `comicspec sheet`. A strip pulls one in with "
        "`from:`.",
        lambda name, c: ((c.get("card") or {}).get("name", name.capitalize()),
                         f"Character sheet for {(c.get('card') or {}).get('name', name)}"))
    print(f"wrote {n} strip pages to docs/gallery/ and {m} character pages to docs/cast/", file=sys.stderr)


if __name__ == "__main__":
    main()
