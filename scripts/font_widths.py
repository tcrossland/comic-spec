"""Writes `src/comicspec/widths.py`, the advance width in em of each glyph a lettering face can set, read from the
font files in `fonts/` (a dev tool; standard library only).

    .venv/bin/python scripts/font_widths.py            # write the table
    .venv/bin/python scripts/font_widths.py --check    # exit 1 if the committed table is stale

It reads three of a TrueType file's tables: `head` (units per em), `cmap` (character to glyph, in the Unicode
subtable of format 4 or 12) and `hmtx` with `hhea` (glyph to advance). Kerning and other shaping (`GPOS`, `GSUB`)
are not read: a line's width is the sum of its glyphs' own advances. Only the characters in KEPT are written: the
Latin a balloon is lettered in, not Kalam's Devanagari, whose widths mean nothing unshaped.
"""
import argparse
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "comicspec" / "widths.py"
# the faces a balloon's lettering is measured in: its name in the table, and its file under fonts/
FACES = {
    "kalam": "kalam/Kalam-Bold.ttf",                     # `font: kalam`; its emphasis is this face, larger
    "comic": "comicneue/ComicNeue-Bold.ttf",             # `font: comic`
    "comic-italic": "comicneue/ComicNeue-BoldItalic.ttf",   # its emphasis, and a balloon with `italic: true`
}
# Basic Latin to Latin Extended-A (but the soft hyphen, which a renderer gives no width), general punctuation, currency signs, the trade mark sign and arrows
KEPT = ((0x20, 0x7E), (0xA0, 0xAC), (0xAE, 0x17F), (0x2010, 0x2044), (0x20A0, 0x20BF), (0x2122, 0x2122), (0x2190, 0x2193))
AVERAGED = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"   # a face's average, for a glyph not in the table: its capitals' mean


def tables(data: bytes) -> dict[str, bytes]:
    """A font file's tables by tag."""
    if data[:4] not in (b"\x00\x01\x00\x00", b"true"):
        raise ValueError("not a TrueType font file (a collection or an OpenType CFF font isn't read)")
    (count,) = struct.unpack_from(">H", data, 4)
    found = {}
    for i in range(count):
        tag, _, offset, length = struct.unpack_from(">4sIII", data, 12 + 16*i)
        if offset + length > len(data):
            raise ValueError(f"table {tag!r} runs past the end of the file")
        found[tag.decode("latin-1")] = data[offset:offset + length]
    return found


def glyphs(cmap: bytes) -> dict[int, int]:
    """Code point to glyph, from the `cmap` table's Unicode subtable: the full repertoire (format 12) where there
    is one, the Basic Multilingual Plane (format 4) otherwise."""
    (count,) = struct.unpack_from(">H", cmap, 2)
    records = [struct.unpack_from(">HHI", cmap, 4 + 8*i) for i in range(count)]
    # (platform, encoding): Windows full, Unicode full, Windows BMP, Unicode BMP
    for wanted in ((3, 10), (0, 4), (0, 6), (3, 1), (0, 3)):
        for platform, encoding, offset in records:
            if (platform, encoding) == wanted:
                (form,) = struct.unpack_from(">H", cmap, offset)
                if form == 12: return _format12(cmap[offset:])
                if form == 4: return _format4(cmap[offset:])
    raise ValueError("no Unicode cmap subtable of format 4 or 12")


def _format4(sub: bytes) -> dict[int, int]:
    (segx2,) = struct.unpack_from(">H", sub, 6)
    n = segx2//2
    ends = struct.unpack_from(f">{n}H", sub, 14)
    starts = struct.unpack_from(f">{n}H", sub, 16 + segx2)
    deltas = struct.unpack_from(f">{n}h", sub, 16 + 2*segx2)
    at = 16 + 3*segx2   # where idRangeOffset begins: each offset is counted from its own place in that array
    offsets = struct.unpack_from(f">{n}H", sub, at)
    found = {}
    for i in range(n):
        for code in range(starts[i], ends[i] + 1):
            if code == 0xFFFF: continue
            if offsets[i] == 0:
                glyph = (code + deltas[i]) & 0xFFFF
            else:
                (glyph,) = struct.unpack_from(">H", sub, at + 2*i + offsets[i] + 2*(code - starts[i]))
                if glyph: glyph = (glyph + deltas[i]) & 0xFFFF
            if glyph: found[code] = glyph
    return found


def _format12(sub: bytes) -> dict[int, int]:
    (count,) = struct.unpack_from(">I", sub, 12)
    found = {}
    for i in range(count):
        start, end, glyph = struct.unpack_from(">III", sub, 16 + 12*i)
        if end < start or end > 0x10FFFF:
            raise ValueError("a cmap group's range is not a range of code points")
        for code in range(start, end + 1):
            if glyph + code - start: found[code] = glyph + code - start
    return found


def advances(path: Path) -> dict[str, float]:
    """The advance in em of each character of KEPT the font at `path` has a glyph for. A file that can't be read
    as a font is a ValueError naming it."""
    try:
        return _advances(path)
    except (struct.error, KeyError, ValueError) as e:
        what = f"no {e.args[0]!r} table" if isinstance(e, KeyError) else str(e)
        raise ValueError(f"{path.name}: {what}") from e


def _advances(path: Path) -> dict[str, float]:
    t = tables(path.read_bytes())
    (upem,) = struct.unpack_from(">H", t["head"], 18)
    (long_metrics,) = struct.unpack_from(">H", t["hhea"], 34)
    if not upem or not long_metrics:
        raise ValueError("no units per em or no horizontal metrics")
    def advance(glyph: int) -> int:   # glyphs past the long metrics share the last one's advance
        return struct.unpack_from(">H", t["hmtx"], 4*min(glyph, long_metrics - 1))[0]
    return {chr(code): round(advance(glyph)/upem, 4) for code, glyph in sorted(glyphs(t["cmap"]).items())
            if any(lo <= code <= hi for lo, hi in KEPT)}


def table(fonts: Path = ROOT / "fonts") -> str:
    """The text of `widths.py` for the faces in FACES."""
    out = ['"""Advance widths of the lettering faces\' glyphs, in em: written by `scripts/font_widths.py` from the files',
           'in `fonts/`, and never edited by hand. AVERAGE is each face\'s mean over its capitals, for a glyph not here."""',
           "", "ADVANCES: dict[str, dict[str, float]] = {"]
    means = {}
    for name, file in FACES.items():
        adv = advances(fonts / file)
        means[name] = round(sum(adv[c] for c in AVERAGED)/len(AVERAGED), 4)
        out.append(f"    {name!r}: {{   # {file}")
        items = [f"{c!r}: {w:g}" for c, w in adv.items()]
        line = "       "
        for item in items:
            if len(line) + len(item) + 2 > 118:
                out.append(line)
                line = "       "
            line += f" {item},"
        out += [line, "    },"]
    out += ["}", "AVERAGE: dict[str, float] = {" + ", ".join(f"{n!r}: {m:g}" for n, m in means.items()) + "}", ""]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.add_argument("--check", action="store_true", help="write nothing; exit 1 if the committed table is stale")
    args = ap.parse_args(argv)
    text = table()
    if args.check:
        if not OUT.exists() or OUT.read_text() != text:
            print(f"{OUT.relative_to(ROOT)} is stale: run scripts/font_widths.py", file=sys.stderr)
            return 1
        return 0
    OUT.write_text(text)
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
