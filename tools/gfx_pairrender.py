#!/usr/bin/env python3
"""gfx_pairrender.py ROM O.BIN PAL.BIN OUT.PNG PAIR.. - compose each HG02+HG05 pair item as
OBJ box, coloured from the frame's palette, in on-screen (y,x) order read from OAM.

The printout is the SPEC hand-off: pair, item index, on-screen box, run length, palette bank.
A tile-count/OAM-shape mismatch falls back to the single-row (n*4 x 16) layout.
Stays repo-side (pass 42 verdict): it parses the pairs with this repo's `hg05.py`.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
import atlas_codec
import hg05
from PIL import Image

rom = open(sys.argv[1], "rb").read()
oam_f, pal_f, out = sys.argv[2:5]
oam = open(oam_f, "rb").read()
pal = open(pal_f, "rb").read()
pairs = [int(x, 0) for x in sys.argv[5:]]

SIZES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64),
         (1, 0): (16, 8), (1, 1): (32, 8), (1, 2): (32, 16), (1, 3): (64, 32),
         (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}


def rgb(bank, idx):
    c = int.from_bytes(pal[512 + bank * 32 + idx * 2:514 + bank * 32 + idx * 2], 'little')
    return ((c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8)


def oam_hits(tile):
    """[(x, y, w, h, bank)] of every OAM entry whose first OBJ tile is `tile`."""
    hits = []
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(oam[i * 8 + k * 2:i * 8 + k * 2 + 2], 'little')
                      for k in range(3))
        if (a2 & 0x3FF) == tile:
            hits.append((a1 & 511, a0 & 255, *SIZES[((a0 >> 14) & 3, (a1 >> 14) & 3)], (a2 >> 10) & 3))
    return hits


rows = []
for p in pairs:
    labels, runs, rb, do = hg05.parse(rom, p)
    for idx, ((a1, a0, oa, _), (ro, ln)) in enumerate(zip(labels, runs)):
        hits = oam_hits(oa & 0x3FF)
        if not hits:
            print(f'  pair {p:#x} item{idx}: not in OAM (len {ln})')
            continue
        onscreen = [h for h in hits if h[0] < 240] or hits
        n = ln // 32
        live = next((h for h in onscreen if (h[2] // 8) * (h[3] // 8) == n), onscreen[0])
        x, y, w, h, bank = live
        if (w // 8) * (h // 8) != n:
            print(f'  note {p:#x} item{idx:2d}: OAM {w}x{h} vs {n} tiles -> {n * 4}x16')
            w, h = n * 4, 16
        img = Image.new('RGB', (w, h), (28, 28, 28))
        for t in range(n):
            tx, ty = t % (w // 8), t // (w // 8)
            for py, r in enumerate(atlas_codec.dec(rom[do + ro + t * 32:do + ro + t * 32 + 32])):
                for px, v in enumerate(r):
                    if v:
                        img.putpixel((tx * 8 + px, ty * 8 + py), rgb(bank, v))
        rows.append((p, (y, x, idx, ln, img, bank, len(hits))))
rows.sort(key=lambda r: r[1][:2])
W = max(r[1][4].width for r in rows) + 12
H = sum(r[1][4].height + 6 for r in rows)
sheet = Image.new('RGB', (W, H), (70, 70, 70))
y = 0
for p, (sy, sx, idx, ln, img, bank, nhit) in rows:
    sheet.paste(img, (4, y))
    print(f'{p:#x} item{idx:2d} box({sx:3d},{sy:3d}) {img.width:2d}x{img.height:2d} len={ln:4d} pal{bank} hits={nhit}')
    y += img.height + 6
sheet.resize((W * 3, H * 3), Image.NEAREST).save(out)
print('wrote', out)
