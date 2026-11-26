#!/usr/bin/env python3
"""gfx_atlaslive.py VRAM.BIN ROM LO HI - list every HG04 atlas whose 64-byte blocks
appear verbatim in a dumped frame's BG/char VRAM (the BG-panel twin of gfx_pairscreen.py:
dump with `mgba_run.py --probe F --dump vramfull:0:131072=v.bin`, then read off which
atlas records the frame actually shows, and how much of each).

Only records with at least one live block are printed, with the live VRAM window, so the
panel/banner attribution is one line per record. Blocks that are all-zero cannot be
attributed (every blank tile matches), so `live` undercounts blank-heavy atlases.

    python3 tools/gfx_atlaslive.py work/gfx/p23/champion_v.bin ROM 0x980000 0x9C0000
"""
import os
import re
import struct
import sys


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="gfx_atlaslive", description=__doc__.splitlines()[0])
    ap.add_argument("vram")
    ap.add_argument("rom")
    ap.add_argument("lo", type=lambda x: int(x, 0))
    ap.add_argument("hi", type=lambda x: int(x, 0))
    ap.add_argument("--vram-lo", type=lambda x: int(x, 0), default=0)
    ap.add_argument("--vram-hi", type=lambda x: int(x, 0), default=0x10000)
    a = ap.parse_args()

    rom = open(a.rom, "rb").read()
    vram = open(a.vram, "rb").read()
    blocks = {}
    for off in range(a.vram_lo, min(a.vram_hi, len(vram)), 64):
        blk = vram[off:off + 64]
        if blk.strip(b"\0"):
            blocks.setdefault(blk, []).append(off)

    for off in (m.start() for m in re.finditer(b"HG\x04\x00", rom)):
        if not (a.lo <= off < a.hi):
            continue
        cnt, bpp, flags, size = struct.unpack_from("<HHHI", rom, off + 4)
        if bpp not in (4, 8) or size != cnt * 64:
            continue
        payload = off + 16
        hits = []
        for k in range(cnt):
            blk = rom[payload + k * 64:payload + k * 64 + 64]
            if blk.strip(b"\0"):
                hits.extend(blocks.get(blk, []))
        if hits:
            print(f"0x{off:06X} blocks={cnt:5d} bpp={bpp} flags={flags:#06x} "
                  f"live={len(hits)}/{cnt} VRAM {min(hits):#x}-{max(hits) + 64:#x} "
                  f"payload=0x{payload:06X}-0x{payload + size:06X}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
