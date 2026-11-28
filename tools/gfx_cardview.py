#!/usr/bin/env python3
"""gfx_cardview.py - read HG05 OBJ pairs as their on-screen strip, items in SCREEN order.

The HG02 record stores multi-cell card words right-to-left (pass 57: obj#37 x136 -> run
0x991d78 = the right-hand word), so gfx_pairview's record-order strip prints every card
backwards. This flips the item order, bottom-aligns mixed-height items, and renders each
palette index as a grey so JP or EN words read normally (the campaign scene cards, pass 71).

    python3 tools/gfx_cardview.py ROM OUT.PNG PAIR [PAIR..]
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "shared", "tools"))
import atlas_codec
import hg05
from PIL import Image

SCALE = 5
rom = open(sys.argv[1], "rb").read()
out = sys.argv[2]
pairs = [int(x, 0) for x in sys.argv[3:]]

rows = []
for pair in pairs:
    labels, runs, _, data_off = hg05.parse(rom, pair)
    runs = [(data_off + o, ln) for o, ln in runs]
    items = []
    for i in reversed(range(len(runs))):          # screen order: last run is leftmost
        off, ln = runs[i]
        w, h = hg05.item_dims(labels[i], ln // 32)
        cols = w // 8
        pts = [[0] * w for _ in range(h)]
        for t in range(ln // 32):
            for py, row in enumerate(atlas_codec.dec(rom[off + t * 32:off + t * 32 + 32])):
                for px, v in enumerate(row):
                    pts[(t // cols) * 8 + py][(t % cols) * 8 + px] = v
        items.append((w, h, pts))
    W = sum(w for w, _h, _p in items)
    H = max(h for _w, h, _p in items)
    canvas = Image.new("L", (W * SCALE, H * SCALE), 255)
    x = 0
    for w, h, pts in items:
        for y in range(h):
            for px in range(w):
                v = pts[y][px]
                c = 255 if v == 0 else (0 if v == 15 else 64 + v * 12)
                for dy in range(SCALE):
                    for dx in range(SCALE):
                        canvas.putpixel(((x + px) * SCALE + dx, (H - h + y) * SCALE + dy), c)
        x += w
    rows.append((f"{pair:#08x}", canvas))

W = max(c.width for _n, c in rows) + 90
H = sum(c.height + 10 for _n, c in rows)
sheet = Image.new("RGB", (W, H), (245, 245, 245))
from PIL import ImageDraw
d = ImageDraw.Draw(sheet)
y = 4
for name, c in rows:
    d.text((4, y + c.height // 2), name, fill=(200, 0, 0))
    sheet.paste(c.convert("RGB"), (90, y))
    y += c.height + 10
sheet.save(out)
print("wrote", out, len(rows), "cards")
