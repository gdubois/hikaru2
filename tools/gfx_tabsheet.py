#!/usr/bin/env python3
"""Render the six tab-character tile blocks (2x2 tiles each) from ROM as one sheet.

    python3 tools/gfx_tabsheet.py ROM out.png [--chunky]
"""
import struct
import sys

from PIL import Image

BLOCKS = [0x4F5C00, 0x4F5B80, 0x4F5B00, 0x4F5A80, 0x4F5A00, 0x4F5980]


def idxs(d, chunky):
    if chunky:
        return [[(d[r * 4 + c // 2] >> (4 * (1 - (c & 1)))) & 15 for c in range(8)]
                for r in range(8)]
    pl = [sum(((d[8 * p + r] >> (7 - c)) & 1) << p for p in range(4))
          for r in range(8) for c in range(8)]
    return [[pl[r * 8 + c] for c in range(8)] for r in range(8)]


def main():
    rom = open(sys.argv[1], "rb").read()
    out = sys.argv[2]
    chunky = "--chunky" in sys.argv
    pal = open("work/gfx/p13_pal.bin", "rb").read()
    cols = [((c & 0x1F) * 8, ((c >> 5) & 0x1F) * 8, ((c >> 10) & 0x1F) * 8)
            for c in (struct.unpack_from("<H", pal, 2 * i)[0] for i in range(16))]
    Z = 8
    grid = Image.new("RGB", (len(BLOCKS) * 16, 16), (0, 0, 0))
    g = grid.load()
    for n, b in enumerate(BLOCKS):
        for k in range(4):
            for r, row in enumerate(idxs(rom[b + k * 0x20:b + k * 0x20 + 32], chunky)):
                for c, v in enumerate(row):
                    g[n * 16 + (k % 2) * 8 + c, (k // 2) * 8 + r] = cols[v]
    grid = grid.resize((grid.width * Z, grid.height * Z), Image.NEAREST)
    grid.save(out)
    print(out, grid.size, "chunky" if chunky else "planar")


main()
