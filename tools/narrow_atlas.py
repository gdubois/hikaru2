#!/usr/bin/env python3
"""narrow_atlas.py ROM [--code C] - static read of the printer's narrow atlas.

Run-9/10 pins: the render pass (0x080411E0-0x080412B2) picks the narrow
carrier for codes <= 0xFF as src = A094(5) base + 36*code (6x12 px, 4bpp,
36 B/slice); the wide path is A094(2) base + 72*bsearch(code). The A094
helper (0x0800A094/0x0800A0A4) reads a 9-word offset table whose live
address is 0x087D6C20 (ROM offset 0x7D6C20, DMA-installed). This probe
reads that table statically, dumps the 256-slice narrow atlas, reports the
ink profile per code (which code ranges actually carry art) and renders
selected slices as ASCII art. It answers "what does the narrow font
contain" without an emulator run.

VERDICT (coordinator, 2026-12-14): REFUTED as a static narrow-atlas
reader. The 9-word table at ROM 0x7D6C20 is a monotonic list of region
offsets (sizes 0x9920/0xEF44/0x15888/0x1000/0x1E00/0x2400/0x24/0x150;
word[2..3] = 1225*72 pins the wide atlas, and word[6]-word[5] = 0x2400
= 256*36 LOOKS like the narrow window) but the word[5] window's bytes
are noise, not 4bpp glyph art (all 256 slices inked with non-{0,7}
nibbles, no glyph shapes). The bracket match is coincidence or the A094
indexing/anchor differs; the narrow atlas needs a runtime-confirmed
anchor before this probe can answer coverage. Kept per the
keep-analysis-code ruling.

Usage: python3 tools/narrow_atlas.py "rom/Hikaru no Go 2 (Japan).gba"
"""
import sys, os

TOOLS = os.path.dirname(os.path.abspath(__file__))
TABLE_ROM_OFF = 0x7D6C20          # 0x087D6C20 minus the 0x08000000 cart base
NARROW_WORDS, NARROW_STRIDE = 5, 36   # A094(5), 6x12 4bpp = 36 B
WIDE_WORDS = 2                    # A094(2), sanity only
SLICES = 256


def main(argv):
    rom_path = argv[1] if len(argv) > 1 else os.path.join(
        TOOLS, "..", "rom", "Hikaru no Go 2 (Japan).gba")
    show = [int(a.split("=", 1)[1], 0) for a in argv[2:] if a.startswith("--code=")]
    with open(rom_path, "rb") as f:
        rom = f.read()
    words = [int.from_bytes(rom[TABLE_ROM_OFF + 4 * i:TABLE_ROM_OFF + 4 * i + 4],
                            "little") for i in range(9)]
    print("offset table @ ROM 0x%06X:" % TABLE_ROM_OFF)
    for i, w in enumerate(words):
        print("  word[%d] = 0x%08X" % (i, w))
    # Table words are raw ROM offsets; the next word brackets the region
    # (word[6]-word[5] = 0x2400 = 256*36 pins the narrow atlas window).
    off = words[NARROW_WORDS]
    end = words[NARROW_WORDS + 1]
    if end - off != SLICES * NARROW_STRIDE:
        print("narrow window 0x%06X..0x%06X is %d B, expected %d; stop."
              % (off, end, end - off, SLICES * NARROW_STRIDE))
        return 1
    need = off + SLICES * NARROW_STRIDE
    if need > len(rom):
        print("atlas window 0x%06X..0x%06X overruns the %d B cart; stop."
              % (off, need, len(rom)))
        return 1
    ink = []
    for c in range(SLICES):
        sl = rom[off + c * NARROW_STRIDE: off + (c + 1) * NARROW_STRIDE]
        ink.append(sum(1 for b in sl for n in (b >> 4, b & 0xF) if n))
    runs, start = [], None
    for c, n in enumerate(ink + [0]):
        if n and start is None:
            start = c
        elif not n and start is not None:
            runs.append((start, c - 1))
            start = None
    print("ink ranges (code: nibble count):")
    for a, b in runs:
        tot = sum(ink[a:b + 1])
        print("  0x%02X..0x%02X  %d codes, %d ink nibbles" % (a, b, b - a + 1, tot))
    blank = [c for c in range(SLICES) if not ink[c]]
    print("blank slices: %d of %d" % (len(blank), SLICES))
    want = show or [0x30, 0x41, 0x61, 0x20]
    for c in want:
        if c >= SLICES:
            continue
        print("-- code 0x%02X (%d ink nibbles) --" % (c, ink[c]))
        for r in range(12):
            row = rom[off + c * NARROW_STRIDE + 3 * r:
                      off + c * NARROW_STRIDE + 3 * r + 3]
            print("   " + "".join(
                " #" if n == 7 else ("." if n == 0 else "?")
                for b in row for n in (b >> 4, b & 0xF)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))