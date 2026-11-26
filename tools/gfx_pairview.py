#!/usr/bin/env python3
"""gfx_pairview.py ROM PAIR [PAIR..] --out PNG - read what HG02+HG05 label pairs say.

Renders every item of a label pair at its HG02-declared OBJ size (the attrs, not the
tile-count guess `gfx_hg05plate` falls back on when the pair mixes 8- and 16-row items),
index-shaded, one row per pair, so an attribution pass can read a whole bank's labels in
one image. Pair offsets print at the left of each row as the row's height allows.

    python3 tools/gfx_pairview.py "rom/Hikaru no Go 2 (Japan).gba" 0xECAEE8 0xECC3E8 \
        --out work/gfx/pairview.png [--scale 6] [--gray]
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
import atlas_codec
import hg05
from PIL import Image, ImageDraw


def main() -> int:
    ap = argparse.ArgumentParser(prog="gfx_pairview", description=__doc__.splitlines()[0])
    ap.add_argument("rom")
    ap.add_argument("pairs", nargs="+", type=lambda x: int(x, 0))
    ap.add_argument("--out", required=True)
    ap.add_argument("--scale", type=int, default=5)
    a = ap.parse_args()

    rom = open(a.rom, "rb").read()
    rows = []
    for pair in a.pairs:
        labels, runs, _, data = hg05.parse(rom, pair)
        cells = []
        for label, (off, ln) in zip(labels, runs):
            w, h = hg05.item_dims(label, ln // 32)
            cols, rows_t = w // 8, h // 8
            cv = [[0] * w for _ in range(h)]
            for t in range(ln // 32):
                for py, line in enumerate(atlas_codec.dec(rom[data + off + t * 32:
                                                             data + off + t * 32 + 32])):
                    for px, v in enumerate(line):
                        cv[(t // cols) * 8 + py][(t % cols) * 8 + px] = v
            im = Image.new("L", (w, h), 255)
            for y in range(h):
                for x in range(w):
                    if cv[y][x]:
                        im.putpixel((x, y), 255 - 17 * min(cv[y][x], 15))
            cells.append(im)
        wide = sum(i.size[0] for i in cells)
        high = max(i.size[1] for i in cells)
        strip = Image.new("L", (wide, high), 128)
        x = 0
        for i in cells:
            strip.paste(i, (x, high - i.size[1]))
            x += i.size[0]
        rows.append((f"0x{pair:06X}", strip))

    scale = a.scale
    pad = 16 * scale
    wide = max(i.size[0] for _, i in rows) + pad
    high = sum(i.size[1] + 4 for _, i in rows)
    sheet = Image.new("RGB", (wide, high), (255, 255, 255))
    draw = ImageDraw.Draw(sheet)
    y = 0
    for name, im in rows:
        sheet.paste(im.convert("RGB"), (pad, y))
        draw.text((2, y + 2), name, fill=(0, 0, 0))
        y += im.size[1] + 4
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    sheet.resize((wide * scale, high * scale), Image.NEAREST).save(a.out)
    print(f"wrote {a.out}: {len(rows)} pairs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
