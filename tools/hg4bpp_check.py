#!/usr/bin/env python3
"""hg4bpp_check.py - which 4bpp codec makes a SHIPPED English label read as letters?

    python3 -X utf8 tools/hg4bpp_check.py ROM --pair 0x868320 --hg04 0x8259F4 --out DIR

Pass 60 could not read 4bpp art, and a4ff287 answered it by making both HG families
chunky. This decides the same question from shipped pixels instead of from a guess: the
records under `--pair`/`--hg04` are the ones a shipped `patches/gfx_*.tsv` stage already
repainted to English, so exactly one codec turns them into legible words. Every payload
is rendered twice (planar `tile_gba4`, chunky `atlas_codec`) in 2-tone ink (index 0 =
black, any other index = white) so the palette cannot flatter either answer.
"""
import argparse
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
import hg05                                    # noqa: E402  (repo tool, HG02+HG05 grammar)
from atlas_codec import dec as chunky_tile     # noqa: E402
from hgscan import tile_gba4                   # noqa: E402

import numpy as np
from PIL import Image                          # noqa: E402


def sheet(tiles, path, scale=2):
    n = len(tiles)
    cols = min(32, max(1, n))
    rows = (n + cols - 1) // cols
    grid = np.zeros((rows * 9, cols * 8), np.uint8)
    for i, t in enumerate(tiles):
        a = np.array(t, np.uint8).reshape(8, 8)
        grid[i // cols * 9:i // cols * 9 + 8, (i % cols) * 8:(i % cols) * 8 + 8] = \
            np.where(a != 0, 255, 0).astype(np.uint8)
    Image.fromarray(grid).resize((cols * 8 * scale, rows * 9 * scale), Image.NEAREST).save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--pair", action="append", default=[], help="HG02 pair offset (HG05 follows)")
    ap.add_argument("--hg04", action="append", default=[], help="HG04 record offset")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    os.makedirs(a.out, exist_ok=True)
    for spec in a.pair + a.hg04:
        off = int(spec, 0)
        if off in (int(p, 0) for p in a.pair):
            _, runs, _, data = hg05.parse(rom, off)
            pay = b"".join(rom[data + o:data + o + ln] for o, ln in runs)
            tag = "pair_%06X" % off
        else:
            import struct
            cnt, bpp = struct.unpack_from("<HH", rom, off + 4)
            pay = rom[off + 16:off + 16 + cnt * 64]
            tag = "hg04_%06X" % off
            if bpp != 4:
                print("%s bpp=%d - not a 4bpp control" % (tag, bpp))
                continue
        planar = [tile_gba4(pay[i:i + 32]) for i in range(0, len(pay) - 31, 32)]
        chunky = [chunky_tile(pay[i:i + 32]) for i in range(0, len(pay) - 31, 32)]
        for name, tiles in (("planar", planar), ("chunky", chunky)):
            sheet(tiles, os.path.join(a.out, "%s_%s.png" % (tag, name)))
        print("%s: %d tiles -> %s_{planar,chunky}.png" % (tag, len(planar), tag))
    return 0


if __name__ == "__main__":
    sys.exit(main())
