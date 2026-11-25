#!/usr/bin/env python3
"""bgcells.py - forward-decode one BG over a screen band: cell -> VRAM tile -> ROM.

The PPU register snapshot (tools/ppu_regs.py) gives the map base, tile base and scroll;
this renders every 8x8 map cell that touches the band, scores it against the screenshot
(mismatching pixels: non-zero means the cell is covered by another layer or blended),
and greps the ROM for the tile's raw bytes - a hit means verbatim, paintable art.

    python3 tools/bgcells.py VRAM.BIN PAL.BIN SHOT.PNG --band 72,2,34,24 \
        --screen 0x19000 --chars 0x4000 --ofs 284,0 [--rom "build/…gba"] [--map 32]
"""
import argparse

from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("vram")
ap.add_argument("pal")
ap.add_argument("shot")
ap.add_argument("--band", required=True, help="x,y,w,h screen px")
ap.add_argument("--screen", type=lambda v: int(v, 0), default=0x19000)
ap.add_argument("--chars", type=lambda v: int(v, 0), default=0x4000)
ap.add_argument("--ofs", default="0,0", help="BGxHOFS,BGxVOFS")
ap.add_argument("--map", type=int, default=32, help="map side in tiles (32 = 256x256)")
ap.add_argument("--rom")
a = ap.parse_args()

vram = open(a.vram, "rb").read()
pal_raw = open(a.pal, "rb").read()
rom = open(a.rom, "rb").read() if a.rom else None
sp = Image.open(a.shot).convert("RGB").load()

PAL = []
for p in range(16):
    cols = []
    for i in range(16):
        c = int.from_bytes(pal_raw[p * 32 + i * 2:p * 32 + i * 2 + 2], "little")
        r, g, b = c & 31, (c >> 5) & 31, (c >> 10) & 31
        cols.append(((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2)))
    PAL.append(cols)

hofs, vofs = (int(v, 0) for v in a.ofs.split(","))
x0, y0, w, h = (int(v) for v in a.band.split(","))
M = a.map


def render(idx, pal, flags):
    """8x8 RGB list for map entry (tile idx, palette, flip bits)."""
    base = a.chars + idx * 32
    rows = []
    for r in range(8):
        row = vram[base + r * 4: base + r * 4 + 4]
        px = [(row[k] & 15, row[k] >> 4) for k in range(4)]
        px = [v for pair in px for v in pair]
        if flags & 1:
            px = px[::-1]
        rows.append(px)
    if flags & 2:
        rows = rows[::-1]
    return [[PAL[pal][v] for v in row] for row in rows]


print("# band %s over map %05X chars %05X ofs %d,%d" % (a.band, a.screen, a.chars,
                                                        hofs, vofs))
for ty in range((y0 + vofs) // 8, (y0 + h + vofs + 7) // 8):
    for tx in range((x0 + hofs) // 8, (x0 + w + hofs + 7) // 8):
        ent = int.from_bytes(vram[a.screen + 2 * ((ty % M) * M + tx % M):][:2], "little")
        idx, flags = ent & 0x3FF, ent >> 10
        voff = a.chars + idx * 32
        sx, sy = tx * 8 - hofs, ty * 8 - vofs
        if sx < 0:
            sx %= M * 8
        if sy < 0:
            sy %= M * 8
        grid = render(idx, (flags >> 2) & 7, flags & 3)
        bad = sum(1 for j in range(8) for i in range(8)
                  if grid[j][i] != sp[sx + i, sy + j])
        blob = vram[voff:voff + 32]
        hit = rom.find(blob) if rom and blob.strip(b"\0") else -1
        print("cell(%3d,%3d) map[%2d,%2d] i%03X pal%d f%d vram %05X rom %s bad %d"
              % (sx, sy, tx % M, ty % M, idx, (flags >> 2) & 7, flags & 3, voff,
                 "0x%06X" % hit if hit >= 0 else "-", bad))
