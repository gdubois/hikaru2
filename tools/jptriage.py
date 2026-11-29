"""Join a jp_left.py report with the repo's text tables and EN overrides.

Usage: python3 -X utf8 tools/jptriage.py work/qa/jpleft_untouched.txt [ROM]

For every reported run it prints: target, slot, the FULL JP string at that target
(control bytes as the glyphs of text/CONTROL.md), and which extraction artefact owns
the slot (a table TSV row, an EN override row, or nothing = never extracted).
"""
import glob
import os
import re
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
import enc  # noqa: E402

LINE = re.compile(r"^0x([0-9A-Fa-f]+)\s+(\d+)B\s+(.+?)\s+<- 0x([0-9A-Fa-f]+)")

# textex.py's control-byte display glyphs (text/CONTROL.md), longest code first.
GLYPH = {
    b"\x81\xab": "↓", b"\x87\x40": "①", b"\x87\x41": "②", b"\x87\x42": "③",
    b"\x87\x43": "④", b"\x87\x44": "⑤", b"\x87\x45": "⑥", b"\x81\xa2": "△",
    b"\x81\xa0": "□", b"\x81\x60": "～", b"\x81\x83": "＜", b"\x81\x84": "＞",
    b"\x84\x9f": "─", b"\x81\x7b": "＋", b"\x81\x7e": "×", b"\x81\x9b": "○",
    b"\x81\xa8": "→", b"\x81\x9f": "◆", b"\x81\xf4": "♪",
}


def jp_string(rom, off):
    end = rom.index(b"\x00", off)
    raw = rom[off:end]
    out, i = [], 0
    while i < len(raw):
        two = raw[i:i + 2]
        if two in GLYPH:
            out.append(GLYPH[two])
            i += 2
            continue
        try:
            out.append(two.decode("cp932"))
            i += 2
        except UnicodeDecodeError:
            out.append(raw[i:i + 1].decode("cp932", "replace"))
            i += 1
    return "".join(out)


def owners(needle):
    """TSV rows (file:line) mentioning this hex value, EN override first."""
    hits = []
    for path in ["text/EN/slots.tsv"] + sorted(glob.glob("text/*.tsv")) + sorted(
            glob.glob("text/rec/*.tsv")) + sorted(glob.glob("text/inline/*.tsv")):
        try:
            with open(path, encoding="utf-8") as fh:
                for n, row in enumerate(fh, 1):
                    if needle in row.lower():
                        hits.append(f"{path}:{n}")
                        break
        except OSError:
            pass
    return hits


def main():
    report = open(sys.argv[1], encoding="utf-8").read()
    rom_path = sys.argv[2] if len(sys.argv) > 2 else "rom/Hikaru no Go 2 (Japan).gba"
    rom = open(rom_path, "rb").read()
    for row in report.splitlines():
        m = LINE.match(row)
        if not m:
            continue
        target, _, run, slot = m.groups()
        needle_t, needle_s = target.lower(), slot.lower()
        print(f"target 0x{target.upper()} slot 0x{slot.upper()}")
        print(f"  jp   {jp_string(rom, int(target, 16))!r}")
        print(f"  run  {run!r}")
        for label, needle in (("slot", needle_s), ("target", needle_t)):
            hits = owners(needle)
            print(f"  {label} in: {', '.join(hits) if hits else '-'}")


if __name__ == "__main__":
    main()
