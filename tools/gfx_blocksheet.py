#!/usr/bin/env python3
"""gfx_blocksheet.py - render a ROM byte range as label-canvas rows you can read.

The 対局設定 / 通信設定 label banks (0x4E0000-0x4F0000) are 4 bpp chunky strips
(32 B/tile, low nibble = left pixel, index 0 transparent, ink ramp 1..7) packed
back to back; a word is one or more row-major 0x200/0x100 canvases. Reading a
range means a sheet where every 0x100 block starts a fresh pair of tile rows, so
a word never wraps across a row break - tiles_png.py's flat grid does wrap.

    python3 tools/gfx_blocksheet.py ROM 0x4EC800 0x800 [--out PNG] [--cols 4]
        [--scale 4] [--fmt chunky] [--pal PALETTE.BIN --bank N]

Offsets: row k (counting separators out) starts at START + k*cols*0x20, so a
block boundary lands every 0x100/32/cols rows. Index 0 draws black, 1..7 the
grey ramp, 8..15 magenta (unused by these labels, so a stray bank shows up).

`--pal` takes a 1024-byte OBJ palette dump and `--bank` the attribute's bank: 4 bpp OBJ
addresses that bank's *upper* half, so nibble 8..15 render as the real screen colours and
nibble 0 (always transparent in OBJ) draws magenta.
"""
import argparse
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tiles_png import decode  # noqa: E402

RAMP = [(0, 0, 0)] + [(0x20 + 0x1C * i,) * 3 for i in range(1, 8)] + [(255, 0, 255)] * 8


def pal_ramp(dump, bank):
    pal = open(dump, "rb").read()
    ramp = [(255, 0, 255)]
    for n in range(1, 16):                     # 4 bpp OBJ = bank entries 16..31
        off = 0x200 + 2 * (16 + 16 * bank + n)
        v = int.from_bytes(pal[off:off + 2], "little")
        ramp.append(((v & 31) * 8, (v >> 5 & 31) * 8, (v >> 10 & 31) * 8))
    return ramp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("start")
    ap.add_argument("length")
    ap.add_argument("--out", help="default work/gfx/blocksheet_<start>.png")
    ap.add_argument("--cols", type=int, default=4, help="tiles per row (4 = 32 px canvases)")
    ap.add_argument("--scale", type=int, default=4)
    ap.add_argument("--pal", help="1024-byte OBJ palette dump to colour the tiles with")
    ap.add_argument("--bank", type=int, help="OBJ palette bank for --pal")
    ap.add_argument("--fmt", default="chunky")
    a = ap.parse_args()
    if a.pal and a.bank is None:
        ap.error("--pal needs --bank")
    ramp = pal_ramp(a.pal, a.bank) if a.pal else RAMP

    start, length = int(a.start, 0), int(a.length, 0)
    rom = open(a.rom, "rb").read()
    data = rom[start:start + length]
    tiles = [decode(data[t * 0x20:t * 0x20 + 0x20], a.fmt, 8, 8)
             for t in range(len(data) // 0x20)]
    gap = max(1, 0x100 // (a.cols * 0x20))          # tile rows per 0x100 block
    rows = (len(tiles) + a.cols - 1) // a.cols
    h = rows * 8 * a.scale + (rows // gap) * a.scale
    img = Image.new("RGB", (a.cols * 8 * a.scale, h), (40, 40, 40))
    px = img.load()
    y = 0
    for r in range(rows):
        if r and r % gap == 0:
            y += a.scale                          # block separator band
        for c in range(a.cols):
            t = r * a.cols + c
            if t >= len(tiles):
                continue
            for py in range(8):
                for pxc in range(8):
                    col = ramp[tiles[t][py * 8 + pxc]]
                    for sy in range(a.scale):
                        for sx in range(a.scale):
                            px[c * 8 * a.scale + pxc * a.scale + sx, y + py * a.scale + sy] = col
        y += 8 * a.scale
    out = a.out or os.path.join("work", "gfx", "blocksheet_%X.png" % start)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    img.save(out)
    print("%d tiles from 0x%X (%d rows of %d, a band every 0x100) -> %s"
          % (len(tiles), start, rows, a.cols, out))


if __name__ == "__main__":
    main()
