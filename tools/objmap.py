#!/usr/bin/env python3
"""objmap.py - decode the OBJ layer of a dumped frame: boxes, VRAM windows and
the ROM offset of every tile, plus a render of what the OBJs actually paint.

An earlier attempt walked the OBJ tile grid with a BG-map stride (`tile + ry*32`),
which puts the second row of every multi-row OBJ in the wrong VRAM block; GBA OBJ
tiles are consecutive, row-major inside the shape. This uses that rule and renders
the layer so a drawn label can be matched to its OBJs by eye.

    python3 tools/objmap.py VRAM.BIN OAM.BIN PAL.BIN ROM [--out PREFIX]
        [--box x:y:w:h] [--rom-pool lo:hi]
"""
import argparse
from collections import defaultdict

from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("vram")
ap.add_argument("oam")
ap.add_argument("pal")
ap.add_argument("rom")
ap.add_argument("--out", help="write PREFIX_objs.png (layer, and a 2x copy)")
ap.add_argument("--box", help="keep OBJs whose box intersects x:y:w:h")
ap.add_argument("--rom-pool", default="0:0", help="ROM range to index (0:0 = whole)")
ap.add_argument("--runs", action="store_true",
                help="print per-OBJ contiguous ROM sources (tile k at src+k*block) instead of per-tile hits")
a = ap.parse_args()

# (attr0 shape bits, attr1 size bits) -> (w, h); GBATEK sprites.md, matching mGBA's
# GBAObjAttributesWidth/Height. Shape 3 is not rendered, so it has no entry.
SIZES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64),
         (1, 0): (16, 8), (1, 1): (32, 8), (1, 2): (32, 16), (1, 3): (64, 32),
         (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}

vram = open(a.vram, "rb").read()
oam = open(a.oam, "rb").read()
pal = open(a.pal, "rb").read()
rom = open(a.rom, "rb").read()
lo, hi = (int(v, 0) for v in a.rom_pool.split(":"))
hi = hi or len(rom)
pool = defaultdict(list)
for off in range(lo, hi - 31):
    blk = rom[off:off + 32]
    if blk.strip(b"\0"):
        pool[blk].append(off)

bx, by, bw, bh = 0, 0, 240, 160
if a.box:
    bx, by, bw, bh = (int(v, 0) for v in a.box.split(":"))


def rgb(bank, idx):
    c = int.from_bytes(pal[512 + bank * 32 + idx * 2:514 + bank * 32 + idx * 2], "little")
    return ((c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8)


def decode(i):
    """(x, y, w, h, bpp, bank, prio, tile, [vram offsets]) for OAM entry i."""
    a0, a1, a2 = (int.from_bytes(oam[i * 8 + j * 2:i * 8 + j * 2 + 2], "little")
                  for j in (0, 1, 2))
    # attr0 bits 14-15 (shape) and attr1 bits 14-15 (size) select the WxH PAIR
    # together; reading them as height and width separately under-reports every
    # square shape - a 16x16 OBJ is shape 00 size 01, not "16 wide, 8 tall".
    w, h = SIZES.get(((a0 >> 14) & 3, (a1 >> 14) & 3), (0, 0))
    if (a0 >> 8) & 1 and (a0 >> 9) & 1:          # rotation obj with double-size bit
        w, h = w * 2, h * 2
    bpp8 = (a1 >> 12) & 1
    step = 0x40 if bpp8 else 0x20
    tile = a2 & 0x3FF
    cols = w // 8
    wins = [0x10000 + (tile + ry * cols + rx) * step
            for ry in range(h // 8) for rx in range(cols)]
    return (a1 & 0x1FF, a0 & 0xFF, w, h, 8 if bpp8 else 4, (a2 >> 10) & 3,
            (a2 >> 12) & 3, tile, wins)


def hits(off, bpp):
    """ROM offsets holding this OBJ tile's bytes verbatim ("" = blank tile)."""
    blk = vram[off:off + (0x40 if bpp == 8 else 0x20)]
    if not blk.strip(b"\0"):
        return None
    if bpp == 8:
        k = rom.find(blk)
        return [] if k < 0 else [k]
    return pool.get(blk, [])


layer = Image.new("RGBA", (240, 160), (0, 0, 0, 0))
cells = []
for i in range(128):
    if not any(oam[i * 8:i * 8 + 8]):
        continue
    x, y, w, h, bpp, bank, prio, tile, wins = decode(i)
    if x >= 240 or y >= 160 or not w:               # hidden / off-screen / shape 3
        continue
    if not (bx <= x + w and x <= bx + bw and by <= y + h and y <= by + bh):
        continue
    parts = []
    for off in wins:
        src = hits(off, bpp)
        parts.append("%05X:%s" % (off, ",".join(hex(o) for o in src[:3])
                                  if src else ("- " if src is not None else ".")))
    if a.runs:
        size = 0x40 if bpp == 8 else 0x20
        # a canvas often starts with a fully transparent tile, so candidate cell
        # starts come from every non-blank tile, not just the first one
        starts = {o - k * size for k, off in enumerate(wins) for o in (hits(off, bpp) or [])}
        runs = [o for o in sorted(starts)
                if all(rom[o + size * k:o + size * k + size] == vram[w:w + size]
                       for k, w in enumerate(wins))]
        print("obj#%-3d box(%3d,%3d) %2dx%-2d tile%03X %dbpp pal%d prio%d %s"
              % (i, x, y, w, h, tile, bpp, bank, prio,
                 "run " + " ".join(hex(o) for o in runs[:8]) if runs else "no contiguous run"))
        continue
    print("obj#%-3d box(%3d,%3d) %2dx%-2d tile%03X %dbpp pal%d prio%d %s"
          % (i, x, y, w, h, tile, bpp, bank, prio, " ".join(parts)))
    cols = w // 8
    for n, off in enumerate(wins):
        blk = vram[off:off + (0x40 if bpp == 8 else 0x20)]
        if not blk.strip(b"\0"):
            continue
        ox, oy = x + (n % cols) * 8, y + (n // cols) * 8
        for py in range(8):
            for px in range(8):
                if bpp == 8:
                    idx = blk[py * 8 + px]
                else:
                    idx = blk[py * 4 + px // 2] >> (4 * (px & 1)) & 15
                if idx and 0 <= ox + px < 240 and 0 <= oy + py < 160:
                    layer.putpixel((ox + px, oy + py), (*rgb(bank, idx), 255))
    cells.append((x, y, w, h, i))

if a.out:
    layer.save(a.out + "_objs.png")
    layer.resize((480, 320), Image.NEAREST).save(a.out + "_objs2x.png")
    print("cells:", " ".join("%d:%d:%dx%d(#%d)" % c for c in sorted(cells)))
