#!/usr/bin/env python3
"""Which ROM canvases are sitting in VRAM at each frame of a route.

    gfx_present.py ROM 0x4E9AF4+0x200,0x4E9CF4+0x100 FRAME_vramfull.bin ...

Prints one row per canvas: VRAM address where the ROM bytes appear verbatim, or
`.` for absent. That is the cheap way to prove which copy of a word is live at
which frame (and hence which canvas belongs to which value) - use this instead
of `vramtilewatch.py --sig`, which converts its signature chunky->planar and so
reports 0 hits for art that is already planar in ROM.
"""
import sys

rom_path, ranges, *frames = sys.argv[1:]
rom = open(rom_path, "rb").read()
spans = []
for r in ranges.split(","):
    off, ln = r.split("+") if "+" in r else (r, "0x100")
    start = int(off, 0)
    spans.append((start, start + int(ln, 0)))

tags, dumps = [], []
for f in frames:
    data = open(f, "rb").read()
    tag = f.rsplit("/", 1)[-1].split("_vramfull")[0]
    tags.append(tag)
    dumps.append(data)

print("%-16s %s" % ("canvas", " ".join("%-13s" % t for t in tags)))
for start, end in spans:
    chunk = rom[start:end]
    cells = []
    for data in dumps:
        at = data.find(chunk)
        cells.append("-" if at < 0 else "0x%04X" % at)
    print("%-16s %s" % ("0x%X+0x%X" % (start, end - start),
                        " ".join("%-13s" % c for c in cells)))
