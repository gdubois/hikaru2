#!/usr/bin/env python3
"""textcanvas.py - render a baked screen-art run from ROM as a PNG.

Some screens ship their drawn art as one contiguous run of ordinary GBA tiles,
in canvas order, DMA'd verbatim into VRAM (link-menu pass 31: the whole link
dialog message is the HG type-04 payload at 0x3C2FD4, copied to VRAM 0x8000).

    python3 tools/textcanvas.py ROM --run 0x3C2FD4 --lines 5 --bpp 4 --out work/gfx/p31/msg.png
    python3 tools/textcanvas.py ROM --run 0x5F1ED0 --lines 14 --bpp 8 --out work/gfx/p31/snap.png

--bpp 8 (default): 64-byte tiles, one byte per pixel (this game's text layer);
--bpp 4: 32-byte GBA-planar tiles. One line = --tiles tiles (default 32 = 256 px).
Without --pal the render is a grey ramp of the stored indices.
"""
import argparse

from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("rom")
ap.add_argument("--run", required=True, help="ROM offset of the first line")
ap.add_argument("--lines", type=int, default=1)
ap.add_argument("--tiles", type=int, default=32, help="tiles per line (8 px wide each)")
ap.add_argument("--bpp", type=int, choices=(4, 8), default=8)
ap.add_argument("--pal", help="palette RAM dump (1024 B) for real colours")
ap.add_argument("--bank", type=int, default=0, help="palette bank when --pal")
ap.add_argument("--ink", action="store_true", help="index 0 = black, any other index = white")
ap.add_argument("--out", required=True)
a = ap.parse_args()

rom = open(a.rom, "rb").read()
run = int(a.run, 0)
W, H = a.tiles * 8, a.lines * 8
img = Image.new("P", (W, H), 0)
px = img.load()
step = 0x40 if a.bpp == 8 else 0x20
for i in range(a.lines * a.tiles):
    o = run + i * step
    line, tile = divmod(i, a.tiles)
    x0, y0 = tile * 8, line * 8
    if a.bpp == 8:
        for y in range(8):
            for x in range(8):
                px[x0 + x, y0 + y] = rom[o + y * 8 + x]
    else:
        for y in range(8):
            p = rom[o + y * 4:o + y * 4 + 4]
            for x in range(8):
                px[x0 + x, y0 + y] = ((p[0] >> x) & 1) | (((p[1] >> x) & 1) << 1) \
                    | (((p[2] >> x) & 1) << 2) | (((p[3] >> x) & 1) << 3)
if a.pal:
    pal = open(a.pal, "rb").read()
    lut = []
    for i in range(16):
        g = a.bank * 16 + i
        c = pal[g * 2] | pal[g * 2 + 1] << 8
        lut += [(c & 31) * 8, ((c >> 5) & 31) * 8, ((c >> 10) & 31) * 8]
elif a.ink:
    img.putpalette([v for i in range(256) for v in (255 if i else 0,) * 3])
else:
    top = max(1, max(px[x, y] for y in range(H) for x in range(W)))
    img.putpalette([v for i in range(256)
                    for v in (min(255, i * 255 // top),) * 3])
img.save(a.out)
print("wrote %s %dx%d from %06X" % (a.out, W, H, run))
