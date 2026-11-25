#!/usr/bin/env python3
"""Map VRAM chunks to verbatim ROM blocks (this game DMA's art whole).

    python3 tools/blockmap.py VRAM_DUMP ROM [--from 0x10000 --to 0x14000]

For every non-empty STEP-sized chunk of the dump: print the ROM offset of a
verbatim match ("full 0x..."), the longest partial match found by probing each
0x20 offset ("part N @0x..."), or "none". Consecutive chunks that are contiguous
in ROM are folded into one line, so a whole DMA block reads as one record.
"""
import argparse


def locate(rom, blk):
    k = rom.find(blk)
    if k >= 0:
        return k, len(blk)
    best = (0, 0)
    for anchor in range(0, max(1, len(blk) - 32), 0x20):
        p = rom.find(blk[anchor:anchor + 64])
        if p < 0:
            continue
        n = 64
        while (p + n < len(rom) and anchor + n < len(blk) and rom[p + n] == blk[anchor + n]):
            n += 1
        if n > best[0]:
            best = (n, p - anchor)
    return best[1], best[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vram")
    ap.add_argument("rom")
    ap.add_argument("--from", dest="lo", type=lambda x: int(x, 0), default=0)
    ap.add_argument("--to", dest="hi", type=lambda x: int(x, 0), default=0x18000)
    ap.add_argument("--step", type=lambda x: int(x, 0), default=0x100)
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    for f in a.vram.split(","):
        v = open(f, "rb").read()
        print("== %s" % f)
        open_start = open_rom = None
        for base in range(a.lo, min(a.hi, len(v)), a.step):
            blk = v[base:base + a.step]
            if not any(blk):
                continue
            off, n = locate(rom, blk)
            full = n >= len(blk)
            if open_start is not None and full and off == open_rom + (base - open_start):
                continue
            if open_start is not None:
                print("  VRAM %05X-%05X <- ROM %06X+0x%X (full)"
                      % (open_start, base - 1, open_rom, base - open_start))
                open_start = None
            if full:
                open_start, open_rom = base, off
            else:
                print("  VRAM %05X-%05X %s" % (base, base + len(blk) - 1,
                                               "part %d @%06X" % (n, off) if n else "none"))
        if open_start is not None:
            print("  VRAM %05X-%05X <- ROM %06X+0x%X (full)"
                  % (open_start, min(a.hi, len(v)) - 1, open_rom,
                     len(v) - open_start if a.hi > len(v) else a.hi - open_start))


if __name__ == "__main__":
    main()
