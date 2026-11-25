#!/usr/bin/env python3
"""panel_img.py - print the free-play side panel canvas as ASCII from the ROM pool.

The panel is a baked canvas: 8x8 4bpp tiles (low nibble = left pixel) in a linear pool,
laid out column-major in vertical PAIRS, each pair covering 8 image rows of which only
rows 0..3 of each tile are visible (the second tile of a pair is drawn 4 px lower and
covers the first tile's bottom half):

    tile bytes at pool_base + g*0x200 + c*0x40 + p*0x20
    image pixel (x, y) -> c = (x-176)/8, g = y/8, p = (y%8)/4, row = y%4, col = x%8

pool copy A: ROM = vram + 0x3A5BA4  (vram base 0x4080), copy B: + 0x3A73B4.
'#' = ink index 3, '.' = index 0, ',' = everything else (the plate, indices 4-15).
"""
import sys

BASES = {"A": 0x3A5BA4, "B": 0x3A73B4}
which = sys.argv[2] if len(sys.argv) > 2 else "A"
JP = open(sys.argv[1], "rb").read()
POOL = 0x4080 + BASES[which]

x0, y0, x1, y1 = (int(v, 0) for v in sys.argv[3:7])
for y in range(y0, y1):
    c_, g, p, r = 0, y // 8, (y % 8) // 4, y % 4
    line = []
    for x in range(x0, x1):
        off = POOL + g * 0x200 + ((x - 176) // 8) * 0x40 + p * 0x20 + r * 8 + (x % 8) // 2
        by = JP[off]
        ix = by & 15 if x % 2 == 0 else by >> 4
        line.append("#" if ix == 3 else ("." if ix == 0 else ","))
    print("y%03d %s" % (y, "".join(line)))
