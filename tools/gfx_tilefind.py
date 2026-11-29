#!/usr/bin/env python3
"""gfx_tilefind.py - which 4bpp tile paints this screen pixel box?

The pass-74 lesson: measure screen truth from decoded plate + attrs, never from a
screenshot pixel scan - but when the layer config (BG scroll/map base, OAM shape) is
unknown or the PPU register probe is junk, the tile CONTENT is the reliable join:
a tile paints a box iff its 16 (or 64) nibbles can be mapped onto the box's colours
by a BIJECTION - one nibble per colour, one colour per nibble. That is palette-bank
agnostic, so it works without knowing which OBJ/BG palette the layer uses.

Scan every 4bpp tile window in a VRAM range against every tile-aligned box position in
a screen area; print each hit with the tile's ROM offset (--rom grep, or the --vramfind
TSV from tools/vramfind.py). Flips are tried because OAM/BG flip bits reorder a tile:
H mirrors columns, V mirrors rows (the PPU flips the whole cell).

    python3 tools/gfx_tilefind.py SHOT.PNG VRAM.BIN --area 84,96,100,112 \
        [--lo 0x10000 --hi 0x18000] [--rom ROM.GBA] [--vramfind VRAMFIND.TSV] [--cell 8]
"""
import argparse

import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("shot")
ap.add_argument("vram")
ap.add_argument("--area", required=True, help="x0,y0,x1,y1 screen px (box positions to try)")
ap.add_argument("--cell", type=int, default=8, help="tile edge in px (8 = 4bpp 8x8)")
ap.add_argument("--lo", type=lambda v: int(v, 0), default=0x10000)
ap.add_argument("--hi", type=lambda v: int(v, 0), default=0x18000)
ap.add_argument("--rom")
ap.add_argument("--vramfind", help="vramfind.py TSV (VRAM block -> ROM offsets)")
a = ap.parse_args()

sp = np.asarray(Image.open(a.shot).convert("RGB"), dtype=np.int32)
vr = np.frombuffer(open(a.vram, "rb").read(), dtype=np.uint8)
rom = open(a.rom, "rb").read() if a.rom else None

vr2rom = {}
if a.vramfind:
    for line in open(a.vramfind):
        f = line.split()
        if len(f) >= 2 and f[1].startswith("0x"):
            vr2rom[int(f[0], 16)] = int(f[1], 16)

C = a.cell
BP = C * C // 2
offs = np.arange(a.lo, a.hi - BP + 1, BP)
raw = np.stack([vr[o:o + BP] for o in offs])                    # (N, BP)
nib = np.empty((len(offs), C * C), dtype=np.int32)
nib[:, 0::2] = raw & 15
nib[:, 1::2] = raw >> 4
grid = nib.reshape(len(offs), C, C)
variants = {"-": grid, "H": grid[:, :, ::-1], "V": grid[:, ::-1, :],
            "HV": grid[:, ::-1, ::-1]}
un = np.array([len(np.unique(g)) for g in grid])   # flips never change this

x0, y0, x1, y1 = (int(v, 0) for v in a.area.split(","))
print(f"# {len(offs)} tile windows in VRAM {a.lo:#x}-{a.hi:#x}; area {a.area}; cell {C}")
for by in range(y0, y1 - C + 1):
    for bx in range(x0, x1 - C + 1):
        px = sp[by:by + C, bx:bx + C].reshape(-1)
        key = px[0::3] * 65536 + px[1::3] * 256 + px[2::3]
        _, col = np.unique(key, return_inverse=True)
        if len(np.unique(col)) < 2:
            continue
        col = col.astype(np.int32)
        for tag, v in variants.items():
            vv = v.reshape(len(offs), -1)
            pairs = vv * len(np.unique(col)) + col
            uniq = np.fromiter((len(np.unique(p)) for p in pairs), np.int32, len(pairs))
            for i in np.where((uniq == un) & (uniq == len(np.unique(col))))[0]:
                off = int(offs[i])
                blob = vr[off:off + BP].tobytes()
                if not blob.strip(b"\0"):
                    continue
                n = rom.count(blob) if rom else 0
                loc = f"ROM {rom.find(blob):#x} x{n}" if n else \
                    (f"vramfind ROM {vr2rom[off]:#x}" if off in vr2rom
                     else "no verbatim ROM match")
                print(f"box {bx},{by} VRAM {off:#06x} flip{tag} colours "
                      f"{len(np.unique(col))} -> {loc}")
