#!/usr/bin/env python3
"""vramromscan.py - which ROM tiles are on screen? Positive control for tile probes.

Answers "is the art I am hunting ever loaded into VRAM?" the other way round: index
every 32-byte tile in a VRAM dump, then walk the whole ROM and report where each ROM
tile appears - raw (game DMA'd the block verbatim) and after a chunky-4bpp -> GBA
planar conversion (game C2K'd it). vramtilewatch.py only ever searched a handful of
signature tiles; this scans the whole ROM, so a zero result here means the detector
and the block are both fine and the art really is not on screen.

  python3 tools/vramromscan.py work/gfx/p55/vram_f31400.bin "build/....gba" \
      --range 0x4FFAE4:0x2F00          # restrict to one object table's art
  python3 tools/vramromscan.py VRAM ROM --hits 20            # whole-ROM top hits

Lines are "<rom_off> <kind> <vram_offs...>"; the summary prints per-kind tile counts.
"""
import argparse
from collections import Counter

from gbagfx import decode, encode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vram")
    ap.add_argument("rom")
    ap.add_argument("--range", default="", help="ROMOFF:LEN to restrict the ROM walk")
    ap.add_argument("--hits", type=int, default=40, help="max lines to print")
    a = ap.parse_args()

    vram = open(a.vram, "rb").read()
    rom = open(a.rom, "rb").read()
    index = {}
    for p in range(0, len(vram) - 31, 32):
        index.setdefault(vram[p:p + 32], []).append(p)
    lo, ln = (0, len(rom))
    if a.range:
        lo, ln = (int(x, 0) for x in a.range.split(":"))
    kinds = Counter()
    printed = 0
    for t in range(lo, lo + ln - 31, 32):
        raw = rom[t:t + 32]
        conv = encode("gba", decode("chunky", raw))
        for kind, tile in (("raw", raw), ("chunky->planar", conv)):
            if len(set(decode("chunky", raw))) < 3:
                break  # flat/solid tile: matches everywhere, proves nothing
            where = index.get(tile)
            if where:
                kinds[kind] += 1
                if printed < a.hits:
                    printed += 1
                    print("%06X %-13s %s" % (t, kind,
                          " ".join("%05X" % w for w in where[:6])))
    print("tiles scanned %d | raw %d | chunky->planar %d"
          % ((ln - 31) // 32, kinds["raw"], kinds["chunky->planar"]))


if __name__ == "__main__":
    main()
