#!/usr/bin/env python3
"""Identify a graphics block's tile codec by byte-exact tile search.

Feed it a render whose pixels are the asset's palette indices (grey ramp =
index*17, e.g. from tiles_png) and it re-encodes every 8x8 tile under each
candidate codec, counting verbatim matches in the ROM. The codec where ~all
non-blank tiles match is the real one; the others match only flat/solid tiles.
This proved the rank-up banner (0x4FFF04 + 0x4FFB04) is chunky-4bpp, not the
GBA-planar default: hikago.xml records no codec and the engine DMA-converts
some assets (C2K) before VRAM.

    python3 -X utf8 tools/codecfind.py work/qa/rk_B_1x.png
"""
import argparse

from PIL import Image

from gbagfx import encode


def encoders(px):                  # px = row-major indices of one 8x8 tile
    yield "gba", encode("gba", px)
    yield "chunky", encode("chunky", px)
    yield "gba8", bytes(px)
    yield "chunky_hi", bytes((px[y * 8 + x] << 4) | px[y * 8 + x + 1]
                             for y in range(8) for x in (0, 2, 4, 6))
    yield "planar_outer", bytes(sum(((px[y * 8 + x] >> p) & 1) << (7 - x)
                                    for x in range(8))
                                for p in range(4) for y in range(8))
    yield "planar_lsb", bytes(sum(((px[y * 8 + x] >> p) & 1) << x for x in range(8))
                              for y in range(8) for p in range(4))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("png")
    ap.add_argument("rom", nargs="?", default="rom/Hikaru no Go (Japan).gba")
    a = ap.parse_args()

    rom = open(a.rom, "rb").read()
    im = Image.open(a.png).convert("L")
    W, H, px = im.width, im.height, list(im.get_flattened_data())
    assert all(v % 17 == 0 for v in px), "not a grey-ramp index render"
    idx = [v // 17 for v in px]
    tiles = [[v for y in range(8)
              for v in idx[(ty * 8 + y) * W + tx * 8:(ty * 8 + y) * W + tx * 8 + 8]]
             for ty in range(H // 8) for tx in range(W // 8)]
    counts, first = {}, {}
    for t in tiles:
        for name, blob in encoders(t):
            if blob == b"\0" * len(blob):
                continue                       # blank tiles match everywhere
            c = counts.setdefault(name, [0, 0])
            c[0] += 1
            j = rom.find(blob)
            if j >= 0:
                c[1] += 1
                first.setdefault(name, hex(j))
            counts[name] = c
    print(f"{len(tiles)} 8x8 tiles from {a.png}")
    for name, (n, f) in sorted(counts.items(), key=lambda kv: -kv[1][1]):
        print(f"{name:14} {f:3}/{n:3} non-blank verbatim"
              + (f"   first {first[name]}" if f else ""))


main()
