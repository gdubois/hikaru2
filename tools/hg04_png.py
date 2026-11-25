#!/usr/bin/env python3
"""hg04_png.py - render an HG\\x04 bpp=4 record's tiles as a labelled sheet.

The bpp=4 records hold their tiles as raw 8x8 **chunky** 4bpp (low nibble = left pixel);
planar reads them as noise. `tools/shared/tools/atlas_codec.py` decodes them - the layout is pinned
against the emulator in tests/test_atlas_codec.py. Each tile is printed with its block
index, so a cell from patches/gfx_link_cells.txt maps straight back to a ROM offset.

  python3 tools/hg04_png.py ROM --off 0x3C2FD4 --len 0x1280 [--cols 16]
      [--scale 3] [--pal work/gfx/p31/p7970.bin] [--palidx 256] --out work/gfx/x.png
"""
import argparse
import os
import struct
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
from atlas_codec import dec

def decode(block):
    """chunky 4bpp 8x8 -> 8 rows of palette indices (measured layout)."""
    return dec(block)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rom')
    ap.add_argument('--off', required=True, help='payload offset (record + 16)')
    ap.add_argument('--len', required=True, help='payload byte count (N * 64)')
    ap.add_argument('--cols', type=int, default=16)
    ap.add_argument('--scale', type=int, default=3)
    ap.add_argument('--pal', help='palette dump (RGB555 LE)')
    ap.add_argument('--palidx', type=int, default=0, help='palette bank offset')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()

    rom = open(a.rom, 'rb').read()
    off, n = int(a.off, 0), int(a.len, 0) // 32
    pal = [(255, 255, 255)] * 16
    if a.pal:
        raw = open(a.pal, 'rb').read()
        pal = [tuple((struct.unpack_from('<H', raw, 2 * (a.palidx + i))[0] >> s & 31) * 8
                     for s in (0, 5, 10)) for i in range(16)]

    s, lab = a.scale, 12
    per = 8 * s + lab
    cols = a.cols
    rows = (n + cols - 1) // cols
    im = Image.new('RGB', (cols * per, rows * per), (40, 40, 40))
    d = ImageDraw.Draw(im)
    for i in range(n):
        x0, y0 = (i % cols) * per, (i // cols) * per
        for y, row in enumerate(decode(rom[off + i * 32:off + (i + 1) * 32])):
            for x, v in enumerate(row):
                d.rectangle([x0 + x * s, y0 + y * s, x0 + x * s + s - 1, y0 + y * s + s - 1],
                            fill=pal[v])
        d.text((x0, y0 + 8 * s), str(i), fill=(255, 255, 0))
    im.save(a.out)
    print('%d tiles (%d cols) -> %s' % (n, cols, a.out))


if __name__ == '__main__':
    main()
