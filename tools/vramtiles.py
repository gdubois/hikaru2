#!/usr/bin/env python3
"""Every OBJ-VRAM tile -> every ROM offset whose bytes match it (any alignment).

    python3 tools/vramtiles.py VRAM ROM [--tiles LO-HI] [--rom-range LO:HI]
Tiles with no ROM hit are reported as "-".  This is the reverse of objmap: it answers
"which ROM bytes are on screen right now" without knowing the OAM layout.
"""
import argparse


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vram"); ap.add_argument("rom")
    ap.add_argument("--tiles", default="0-1024", help="VRAM OBJ tile index range")
    ap.add_argument("--rom-range", default="0:0")
    ap.add_argument("--all", action="store_true", help="print every hit, not just the first")
    a = ap.parse_args()
    vram = open(a.vram, "rb").read()
    rom = open(a.rom, "rb").read()
    lo, hi = [int(v, 0) for v in a.rom_range.split(":")]
    hi = hi or len(rom)
    t0, t1 = [int(v) for v in a.tiles.split("-")]
    find = rom.find
    for t in range(t0, min(t1, 1024)):
        blk = bytes(vram[0x10000 + t * 32:0x10000 + t * 32 + 32])
        if blk == b"\0" * 32:
            continue
        hits = []
        p = lo
        while len(hits) < (64 if a.all else 1):
            k = find(blk, p, hi)
            if k < 0:
                break
            hits.append(k)
            p = k + 1
        print("tile %4d VRAM 0x%05X  %s"
              % (t, 0x10000 + t * 32,
                 " ".join("0x%06X" % h for h in hits) if hits else "-"))


if __name__ == "__main__":
    main()
