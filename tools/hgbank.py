#!/usr/bin/env python3
"""hgbank.py - render an HG01 BG-map + adjacent HG04 atlas pair (game 2).

Game 2 pairs records by ADJACENCY in the bank (no pointer table: tools/hgptrscan.py
found zero u32 tables aiming at HG headers). Chain shape, measured 2026-11-25:
`HG01[w,h] payload w*h u16 entries [gap] HG04[blocks,bpp,flags,size] tiles`.
Entry = GBA BG map word: tile=e&0x3FF, bg-pal=(e>>10)&7, xflip=e>>14, yflip=e>>15
(pinned on the 0xF54AF0 pair: its tiles 592/594/602/610 are HG04-indexed, flips set).
Tiles: bpp=4 -> 32B chunky (tools/atlas_codec), bpp=8 -> 64B, one byte per pixel.

  python3 -X utf8 tools/hgbank.py ROM MAP_OFF [MAP_OFF..] --pal PALDUMP --out DIR
  python3 -X utf8 tools/hgbank.py ROM --scan LO HI --pal PALDUMP --out DIR [--gray]
PALDUMP = raw BG palette RAM dump (1024B); bg bank i (the map word's pal field)
lives at 0x20*i. --gray ignores the palette.
"""
import argparse
import os
import re
import struct
import sys

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
import atlas_codec


def hg01(rom, off):
    assert rom[off:off + 4] == b"HG\x01\x00", f"no HG01 at {off:06X}"
    w, h = struct.unpack_from("<HH", rom, off + 4)
    ents = [struct.unpack_from("<H", rom, off + 16 + 2 * i)[0] for i in range(w * h)]
    return w, h, off + 16 + 2 * w * h


def next_hg04(rom, start):
    m = re.compile(rb"HG\x04\x00").search(rom, start, start + 0x2000)
    if not m:
        return None
    blocks, bpp, flags, size = struct.unpack_from("<HHHI", rom, m.start() + 4)
    return m.start(), blocks, bpp, flags, size


def tile_pixels(rom, off, bpp):
    if bpp == 8:
        b = rom[off:off + 64]
        return [[b[y * 8 + x] for x in range(8)] for y in range(8)]
    return atlas_codec.dec(rom[off:off + 32])


def render(rom, map_off, pal, gray=False):
    w, h, end = hg01(rom, map_off)
    atlas = next_hg04(rom, end)
    if not atlas:
        return None, f"{map_off:06X}: no adjacent HG04"
    aoff, blocks, bpp, flags, size = atlas
    img = Image.new("RGB", (w * 8, h * 8))
    px = img.load()
    base = flags // (32 if bpp == 4 else 64)
    for i, e in enumerate(_ents(rom, map_off, w, h)):
        t = (e & 0x3FF) - base
        if t < 0 or t >= blocks * (1 if bpp == 8 else 2):
            continue  # blank cell
        if bpp == 8:
            p = tile_pixels(rom, aoff + 16 + t * 64, 8)
        else:
            p = tile_pixels(rom, aoff + 16 + (t // 2) * 64 + (t % 2) * 32, 4)
        if e >> 14 & 1:
            p = [row[::-1] for row in p]
        if e >> 15 & 1:
            p = p[::-1]
        bank = (e >> 10) & 7
        for y in range(8):
            for x in range(8):
                v = p[y][x]
                if bpp == 4:
                    v &= 15
                if gray:
                    g = v * 17 if bpp == 4 else v
                    px[(i % w) * 8 + x, (i // w) * 8 + y] = (g, g, g)
                else:
                    c = struct.unpack_from("<H", pal, bank * 0x20 + 2 * (v & 255))[0]
                    px[(i % w) * 8 + x, (i // w) * 8 + y] = (
                        (c & 31) * 8, ((c >> 5) & 31) * 8, ((c >> 10) & 31) * 8)
    return img, f"{map_off:06X} map {w}x{h} + HG04 {aoff:06X} blocks={blocks} bpp={bpp} flags={flags:04X}"


def _ents(rom, map_off, w, h):
    return [struct.unpack_from("<H", rom, map_off + 16 + 2 * i)[0] for i in range(w * h)]


def main():
    ap = argparse.ArgumentParser(prog="hgbank", description=__doc__.splitlines()[0])
    ap.add_argument("rom")
    ap.add_argument("maps", nargs="*", type=lambda s: int(s, 0))
    ap.add_argument("--scan", nargs=2, type=lambda s: int(s, 0), metavar=("LO", "HI"),
                    help="render every HG01 in range instead of named offsets")
    ap.add_argument("--pal", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--gray", action="store_true")
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    pal = open(a.pal, "rb").read()
    assert len(pal) % 4 == 0 and len(pal) >= 0x20, "palette dump must be whole u16 words"
    maps = a.maps
    if a.scan:
        lo, hi = a.scan
        maps = [m.start() for m in re.compile(rb"HG\x01\x00").finditer(rom, lo, hi)]
    os.makedirs(a.out, exist_ok=True) if not a.out.endswith(".png") else None
    for off in maps:
        if rom[off:off + 4] != b"HG\x01\x00":
            continue
        try:
            img, note = render(rom, off, pal, a.gray)
        except Exception as ex:
            print(f"{off:06X}: {ex}")
            continue
        if img is None:
            print(note)
            continue
        out = a.out if a.out.endswith(".png") and len(maps) == 1 else \
            os.path.join(a.out, f"map{off:06X}.png")
        img.save(out)
        print(f"{out}  {note}")


if __name__ == "__main__":
    main()
