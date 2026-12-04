"""comicspec render specs/raccord.yaml -o out/raccord.html   (or .svg)"""
import argparse
import sys
from pathlib import Path

from .spec import load, to_html, to_svg


def main(argv=None):
    ap = argparse.ArgumentParser(prog="comicspec", description="Render comic strip specs to HTML or SVG.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render", help="render one or more specs")
    r.add_argument("specs", nargs="+")
    r.add_argument("-o", "--out", help="output file (single spec) or directory (several)")
    r.add_argument("--format", choices=["html", "svg"], help="default: from --out extension, else html")
    a = ap.parse_args(argv)

    out = Path(a.out) if a.out else None
    for sp in a.specs:
        spec = load(sp)
        if out and out.suffix in (".html", ".svg") and len(a.specs) == 1:
            dest = out
        else:
            fmt = a.format or "html"
            dest = (out or Path("out")) / (Path(sp).stem + "." + fmt)
        fmt = a.format or dest.suffix.lstrip(".") or "html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(to_svg(spec) if fmt == "svg" else to_html(spec), encoding="utf-8")
        print(dest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
