#!/usr/bin/env python3
"""bgrom.py - screen pixel -> ROM tile-block map, from a VRAM dump.

The GBA reads tile maps and tile art raw, so a VRAM dump plus the PPU register snapshot
gives an exact map from screen coordinates to VRAM, and vramfind.py's TSV maps VRAM
blocks to ROM blocks. Unlike the zeroing sweep this has no attribution guesswork: a
shared glyph shows up as one ROM block with several screen cells, which is exactly the
information needed to decide between repainting in place and adding new tiles.

usage: bgrom.py VRAM.BIN ROMMAP.TSV --bg N --screen 0x19800 --chars 0x18000 \
       [--box X:Y:W:H] [--tsv OUT]
prints "ROM_OFF X Y [flip]" per tile cell touching the box (screen px, tile origins).
"""
import argparse
import sys

FLIP = {0: "", 1: "H", 2: "V", 3: "HV"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vram")
    ap.add_argument("rommap", help="vramfind TSV: VRAM_OFF ROM_OFF")
    ap.add_argument("--bg", type=int, default=0)
    ap.add_argument("--screen", type=lambda x: int(x, 0), default=0x19800)
    ap.add_argument("--chars", type=lambda x: int(x, 0), default=0x18000)
    ap.add_argument("--box", help="X:Y:W:H screen px (default: whole 240x160)")
    ap.add_argument("--tsv", help="write ROM_OFF X Y rows here")
    a = ap.parse_args()

    vram = open(a.vram, "rb").read()
    rom = {int(f[0]): int(f[1]) for f in
           (l.split("\t") for l in open(a.rommap)) if len(f) == 2}
    ox, oy, ow, oh = [int(v, 0) for v in a.box.split(":")] if a.box else (0, 0, 240, 160)

    rows, unmapped = [], 0
    for ty in range(oy // 8, (oy + oh + 7) // 8):
        for tx in range(ox // 8, (ox + ow + 7) // 8):
            if tx * 8 >= 240 or ty * 8 >= 160:
                continue
            ent = int.from_bytes(vram[a.screen + 2 * ((ty % 30) * 32 + (tx % 32)):][:2],
                                 "little")
            idx, flags = ent & 0x3FF, ent >> 10
            vo = a.chars + idx * 32
            off = rom.get(vo)
            if off is None:
                unmapped += 1
                continue
            rows.append((off, tx * 8, ty * 8, FLIP[flags & 3]))
    for off, x, y, fl in rows:
        print("%06X %d %d %s" % (off, x, y, fl))
    print("# bg%d screen %05X chars %05X: %d cells mapped, %d with no ROM match"
          % (a.bg, a.screen, a.chars, len(rows), unmapped), file=sys.stderr)
    if a.tsv:
        with open(a.tsv, "w", encoding="utf-8") as f:
            for off, x, y, _ in rows:
                f.write("%d\t%d\t%d\n" % (off, x, y))


if __name__ == "__main__":
    main()
