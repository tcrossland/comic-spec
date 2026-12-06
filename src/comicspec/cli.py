"""comicspec render specs/raccord.yaml -o out/raccord.html   (or .svg, or .png)
comicspec render specs/bucle.yaml --layout mobile -o out/bucle.mobile.svg   (a spec's mobile: layout alone)
comicspec sheet cast/lucia.yaml -o out/                     (a character sheet per cast file)
comicspec schema -o schema/                                 (JSON Schemas for specs and cast files)"""
import argparse
import sys
lazy from collections.abc import Sequence
from pathlib import Path

from .png import PngError, write_png
from .schema import write as write_schema
from .sheet import sheet_spec
from .spec import VIEWS, _read, lint, load, to_html, to_svg

FORMATS = ("html", "svg", "png")


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="comicspec", description="Render comic strip specs to HTML, SVG or PNG.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render", help="render one or more specs")
    r.add_argument("specs", nargs="+")
    r.add_argument("-o", "--out", help="output file (single spec) or directory (several)")
    r.add_argument("--format", choices=FORMATS, help="default: from --out extension, else html")
    r.add_argument("--layout", choices=VIEWS, default="desktop",
                   help="for SVG and PNG: the page, or the spec's mobile: layout (HTML holds both)")
    sh = sub.add_parser("sheet", help="render a character sheet for one or more cast files")
    sh.add_argument("specs", nargs="+", metavar="cast")
    sh.add_argument("-o", "--out", help="output file (single cast file) or directory (several)")
    sh.add_argument("--format", choices=FORMATS, help="default: from --out extension, else html")
    sc = sub.add_parser("schema", help="write the JSON Schemas for specs and cast files")
    sc.add_argument("-o", "--out", default="schema", help="output directory (default: schema)")
    a = ap.parse_args(argv)
    if a.cmd == "schema":
        for path in write_schema(Path(a.out)):
            print(path)
        return 0

    out = Path(a.out) if a.out else None
    for sp in a.specs:
        try:
            spec = sheet_spec(Path(sp).stem, _read(Path(sp)) or {}) if a.cmd == "sheet" else load(sp)
            view = getattr(a, "layout", "desktop")
            if out and out.suffix in tuple("." + x for x in FORMATS) and len(a.specs) == 1:
                dest = out
            else:
                fmt = a.format or "html"
                dest = (out or Path("out")) / (Path(sp).stem + ("" if view == "desktop" else f".{view}") + "." + fmt)
            fmt = a.format or dest.suffix.lstrip(".") or "html"
            if view != "desktop" and fmt == "html":
                print(f"comicspec: {sp}: --layout is for SVG and PNG; the HTML page holds both layouts",
                      file=sys.stderr)
                return 2
            dest.parent.mkdir(parents=True, exist_ok=True)
            if fmt == "png":
                try:
                    warning = write_png(to_svg(spec, view), dest)
                except PngError as e:
                    print(f"comicspec: {e}", file=sys.stderr)
                    return 1
                if warning:
                    print(f"comicspec: {warning}", file=sys.stderr)
            else:
                dest.write_text(to_svg(spec, view) if fmt == "svg" else to_html(spec))
            print(dest)
            if a.cmd == "render":
                for warning in lint(spec):
                    print(f"{sp}: {warning}", file=sys.stderr)
        except Exception as e:
            e.add_note(f"in {sp}")   # a batch render says which spec broke; the error itself is unchanged
            raise
    return 0


if __name__ == "__main__":
    sys.exit(main())
