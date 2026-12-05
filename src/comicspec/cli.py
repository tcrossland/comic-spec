"""comicspec render specs/raccord.yaml -o out/raccord.html   (or .svg, or .png)
comicspec sheet cast/lucia.yaml -o out/                     (a character sheet per cast file)"""
import argparse
import sys
lazy from collections.abc import Sequence
from pathlib import Path

from .png import PngError, write_png
from .sheet import sheet_spec
from .spec import _read, lint, load, to_html, to_svg

FORMATS = ("html", "svg", "png")


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="comicspec", description="Render comic strip specs to HTML, SVG or PNG.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render", help="render one or more specs")
    r.add_argument("specs", nargs="+")
    r.add_argument("-o", "--out", help="output file (single spec) or directory (several)")
    r.add_argument("--format", choices=FORMATS, help="default: from --out extension, else html")
    sh = sub.add_parser("sheet", help="render a character sheet for one or more cast files")
    sh.add_argument("specs", nargs="+", metavar="cast")
    sh.add_argument("-o", "--out", help="output file (single cast file) or directory (several)")
    sh.add_argument("--format", choices=FORMATS, help="default: from --out extension, else html")
    a = ap.parse_args(argv)

    out = Path(a.out) if a.out else None
    for sp in a.specs:
        try:
            spec = sheet_spec(Path(sp).stem, _read(Path(sp)) or {}) if a.cmd == "sheet" else load(sp)
            if out and out.suffix in tuple("." + x for x in FORMATS) and len(a.specs) == 1:
                dest = out
            else:
                fmt = a.format or "html"
                dest = (out or Path("out")) / (Path(sp).stem + "." + fmt)
            fmt = a.format or dest.suffix.lstrip(".") or "html"
            dest.parent.mkdir(parents=True, exist_ok=True)
            if fmt == "png":
                try:
                    warning = write_png(to_svg(spec), dest)
                except PngError as e:
                    print(f"comicspec: {e}", file=sys.stderr)
                    return 1
                if warning:
                    print(f"comicspec: {warning}", file=sys.stderr)
            else:
                dest.write_text(to_svg(spec) if fmt == "svg" else to_html(spec))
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
