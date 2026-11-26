#!/usr/bin/env python3
"""gfx_barwords.py - repaint the six in-match SELECT-bar words with English.

The six words (パス 終局 投了 中断 待った 初手) are not composed from a glyph
atlas: each is a baked 0x380-byte 4bpp strip at 0x4F5D4C + 0x380*k, copied
verbatim into OBJ VRAM slot 0x10500 and painted with four OBJ cells. Tile order
inside a strip (measured per-tile with tools/mgba_sweep.py --step 0x20 on the
freeplay route, shot f13850) is cells stored right-to-left, each cell's tiles
row-major:

    cell A  x160 w16  -> tiles 0..3      (ROM +0x000)
    cell B  x128 w32  -> tiles 4..11     (ROM +0x080)
    cell C  x96  w32  -> tiles 12..19    (ROM +0x100)
    cell D  x64  w32  -> tiles 20..27    (ROM +0x180)

so the visible canvas is x64-176 (112 px) x y61-77 (16 px). Ink is 5x7 capitals
(tools/shared/tools/gfx_font.py), index 0 transparent, index 7 = brightest stroke. Words follow
v0.3 prose (pass / resign / end / Pause) and glossary.md.

    python3 tools/gfx_barwords.py ROM --tsv patches/gfx_barwords.tsv
    python3 tools/gfx_barwords.py ROM --scratch work/gfx/scratch_words.gba
"""
import argparse
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
from gfx_font import GLYPHS  # noqa: E402

WORD0 = 0x4F5D4C               # first word block (パス); stride 0x380
STRIDE = 0x380
WORDS = ["PASS", "END", "RESIGN", "PAUSE", "UNDO", "FIRST"]   # jp order
CELLS = ((160, 16), (128, 32), (96, 32), (64, 32))            # OBJ cells, strip order
ORIGIN = (64, 61)             # canvas top-left on screen


def strip_tiles():
    """Tile index in the strip -> screen (x, y), for all 28 canvas tiles."""
    order = []
    for x, w in CELLS:
        for y in range(ORIGIN[1], ORIGIN[1] + 16, 8):
            order += [(x + dx, y) for dx in range(0, w, 8)]
    return order


TILE_OF = {(x - ORIGIN[0], y - ORIGIN[1]): i for i, (x, y) in enumerate(strip_tiles())}


def block(text, fg=7):
    """0x380 bytes: the strip with `text` centred on the 112x16 canvas."""
    text = text.upper()
    width = 6 * len(text) - 1
    if width > 112:
        sys.exit("text %r too long for the 112 px canvas" % text)
    px0 = (112 - width) // 2
    py = (16 - 7) // 2
    canvas = [[0] * 112 for _ in range(16)]
    px = px0
    for ch in text:
        if ch not in GLYPHS:
            sys.exit("no glyph %r in gfx_font" % ch)
        for row, bits in enumerate(GLYPHS[ch]):
            for col, bit in enumerate(bits):
                if bit == "#":
                    canvas[py + row][px + col] = fg
        px += 6
    out = bytearray(STRIDE)
    for (tx, ty), idx in TILE_OF.items():
        for y in range(8):
            for x in range(8):
                p = idx * 0x20 + y * 4 + x // 2
                if x & 1:
                    out[p] |= canvas[ty + y][tx + x] << 4   # low nibble = left pixel
                else:
                    out[p] |= canvas[ty + y][tx + x]
    return bytes(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--tsv", help="write gfx_labels-style rows for all six words")
    ap.add_argument("--scratch", help="write ROM with all six words painted")
    ap.add_argument("--fg", type=int, default=7)
    a = ap.parse_args()

    rom = bytearray(open(a.rom, "rb").read())
    rows = []
    for k, text in enumerate(WORDS):
        off = WORD0 + STRIDE * k
        old = bytes(rom[off:off + STRIDE])
        new = block(text, a.fg)
        rows.append("%d\t%s\t%s" % (off, old.hex(), new.hex()))
        rom[off:off + STRIDE] = new
    if a.tsv:
        with open(a.tsv, "w", encoding="utf-8") as f:
            f.write("# rom_offset\told_hex\tnew_hex - six SELECT-bar word blocks, "
                    "5x7 capitals (tools/gfx_barwords.py)\n")
            f.write("\n".join(rows) + "\n")
        print("wrote %s (%d rows)" % (a.tsv, len(rows)))
    if a.scratch:
        open(a.scratch, "wb").write(rom)
        print("wrote %s (%s)" % (a.scratch, ", ".join(WORDS)))


if __name__ == "__main__":
    main()
