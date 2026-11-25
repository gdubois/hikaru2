#!/usr/bin/env python3
"""vramfind.py - do the VRAM tile blocks of a screen exist verbatim in the ROM?

Dumps tell what the PPU is showing; this answers how it got there: a raw 4bpp block
that the game DMA'd out of ROM can be repainted in place, a block with no ROM match was
produced by the (still unknown) HG container codec.

usage: vramfind.py VRAM.BIN ROM [--start 0x0] [--len 0x18000] [--tile 32]
prints "<vram_off> <rom_offs...>" for matched blocks and a summary line.
"""
import argparse
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vram")
    ap.add_argument("rom")
    ap.add_argument("--start", type=lambda x: int(x, 0), default=0)
    ap.add_argument("--len", type=lambda x: int(x, 0), default=0x18000)
    ap.add_argument("--tile", type=int, default=32)
    ap.add_argument("--tsv")
    a = ap.parse_args()

    vram = open(a.vram, "rb").read()
    rom = open(a.rom, "rb").read()
    # scan the ROM once for the (few) distinct VRAM blocks - a ROM-side index over
    # 8 MB costs more memory than the dump itself.
    want = {}
    total = 0
    for off in range(a.start, min(a.start + a.len, len(vram)), a.tile):
        blk = vram[off:off + a.tile]
        if blk in (b"\0" * a.tile, b"\xFF" * a.tile):
            continue
        total += 1
        want.setdefault(blk, off)
    at = {}
    for p in range(0, len(rom) - a.tile + 1):
        off = want.get(rom[p:p + a.tile])
        if off is not None:
            at.setdefault(off, []).append(p)
    hits = sorted(at.items())

    for off, cand in hits:
        print("%05X %s" % (off, " ".join("0x%X" % c for c in cand[:6])))
    print("# %d/%d distinct non-blank blocks matched verbatim in ROM"
          % (len(hits), total), file=sys.stderr)
    if a.tsv:
        with open(a.tsv, "w", encoding="utf-8") as f:
            for off, cand in hits:
                f.write("%d\t%d\n" % (off, cand[0]))


if __name__ == "__main__":
    main()
