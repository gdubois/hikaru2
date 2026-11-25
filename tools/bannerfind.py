#!/usr/bin/env python3
"""Sweep every route for the frame where the rank-up banner reaches VRAM.

The ROM stores the banner chunky-4bpp, so a byte search against the real ROM can
never match VRAM whatever the game does at load. This writes two scratch ROMs
whose banner blocks are replaced by the planar and the 8bpp conversions of the
same pixels (same offsets), then runs each route with mgba_run --find on the
first tile of the big block. A hit means that route loads the asset.

    python3 tools/bannerfind.py [route ...]
"""
import subprocess
import sys

sys.path.insert(0, "tools")
from gbagfx import encode  # noqa: E402

SRC = "rom/Hikaru no Go (Japan).gba"
BLOCKS = ((0x4FFB04, 1024), (0x4FFF04, 2048))
SIGOFF = "0x4FFF04:64"
ROUTES = ("title boot boot2menu main main2 main3 menu1 menu2 menu3 menu4 menu5 "
          "options modes hub1 hub_a hub_book hub_desk hub_left name_entry "
          "name_decide name_softkeys archive freeplay freeplay_board").split()


def tiles(rom, off, size):
    """chunky 4bpp block -> list of 8x8 index grids."""
    out = []
    for t in range(size // 32):
        px = []
        for y in range(8):
            row = rom[off + 32 * t + 4 * y: off + 32 * t + 4 * y + 4]
            px += [(row[x >> 1] >> (4 * (x & 1))) & 0xF for x in range(8)]
        out.append(px)
    return out


def scratch(fmt):
    """copy of the ROM with the banner blocks re-encoded as `fmt`."""
    rom = bytearray(open(SRC, "rb").read())
    for off, size in BLOCKS:
        if fmt == "8bpp":
            blob = bytes(v for px in tiles(rom, off, size) for v in px)
        else:
            blob = b"".join(encode("gba", px) for px in tiles(rom, off, size))
        rom[off:off + size] = blob
    out = f"work/qa/{fmt}_sig.gba"
    open(out, "wb").write(rom)
    return out


def main():
    routes = sys.argv[1:] or ROUTES
    for fmt in ("planar", "8bpp"):
        rom = scratch(fmt)
        print(f"== {fmt} signature ROM -> {rom}", flush=True)
        hits = []
        for r in routes:
            out = subprocess.run(
                [sys.executable, "tools/mgba_run.py", rom, "--frames", "6000",
                 "--route", f"tools/routes/{r}.txt", "--find", SIGOFF],
                capture_output=True, text=True, timeout=300).stdout.splitlines()
            line = out[-1] if out else "no output"
            print(f"[{fmt} {r}] {line}", flush=True)
            if "no signature" not in line:
                hits.append(r)
        print(f"{fmt}: routes loading the banner: {hits or 'none'}", flush=True)


main()
