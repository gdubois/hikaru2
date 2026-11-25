#!/usr/bin/env python3
"""List every HG type-04 art container in a ROM: header offset, tile count, payload.

    python3 tools/hg04.py "build/Hikaru no Go (English).gba" [--lo 0x5B0000]

Type-04 grammar (measured this pass): 'HG' 04 00, u16 N (64-byte block count),
u16 bpp (8 or 4), u16 flags, u32 payload length = N*64, 2 zero bytes; payload starts
at header+16. bpp=8: N raw 8x8 8bpp tiles. bpp=4: N 8x16 cells, i.e. 2N raw 8x8 4bpp
GBA tiles (the link-dialog message strip at 0x3C2FC4, N=74 -> 148 tiles at 0x3C2FD4).
"""
from __future__ import annotations

import argparse
import struct
import sys


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--lo", type=lambda x: int(x, 0), default=0)
    ap.add_argument("--hi", type=lambda x: int(x, 0), default=0)
    args = ap.parse_args()
    rom = open(args.rom, "rb").read()
    hi = args.hi or len(rom)
    n = 0
    off = args.lo
    while True:
        off = rom.find(b"HG\x04\x00", off)
        if off < 0 or off >= hi:
            break
        cnt, bpp, flags, size = struct.unpack_from("<HHHI", rom, off + 4)
        if bpp not in (4, 8) or size != cnt * 64:
            off += 4
            continue
        print(f"0x{off:06X}  blocks={cnt:5d}  bpp={bpp}  len=0x{size:06X}  "
              f"flags={flags:#06x}  payload=0x{off+16:06X}-0x{off+16+size:06X}",
              flush=True)
        n += 1
        off += 16 + size
    print(f"{n} well-formed type-04 records", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
