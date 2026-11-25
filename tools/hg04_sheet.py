#!/usr/bin/env python3
"""Render / match an HG type-04 (8x8, 8bpp, raw) tile container.

    python3 tools/hg04_sheet.py ROM --pal PALDUMP --pal-off 0 \
        --from 0x5C5640 --to 0x5CD380 [--sheet OUT.png] [--match SHOT.png]

--sheet: PNG contact sheet, --cols tiles per row (default 32), each tile zoomed --zoom.
--match: for every tile, find the 8x8 blocks of SHOT whose colours equal the tile's
         palette colours; print `0xOFFSET index -> x,y` lines (only exact matches).
Palette dump = `--dump palette:0:1024=p.bin` (512 u16 RGB555: 0-255 = BG bank,
256-511 = OBJ bank); --pal-off picks the 256-colour window.
"""
from __future__ import annotations

import argparse

import numpy as np
from PIL import Image


def palette(path: str, off: int) -> np.ndarray:
    raw = np.frombuffer(open(path, "rb").read(), dtype="<u2")
    rgb = np.zeros((256, 3), dtype=np.uint8)
    for i in range(256):
        c = raw[off // 2 + i]
        rgb[i] = [(c >> 0 & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8]
    return rgb


def tiles(rom_path: str, frm: int, to: int) -> np.ndarray:
    rom = open(rom_path, "rb").read()
    return np.frombuffer(rom[frm:to], dtype=np.uint8).reshape(-1, 8, 8)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--pal", required=True)
    ap.add_argument("--pal-off", type=lambda x: int(x, 0), default=0)
    ap.add_argument("--from", dest="frm", type=lambda x: int(x, 0), required=True)
    ap.add_argument("--to", dest="to", type=lambda x: int(x, 0), required=True)
    ap.add_argument("--sheet")
    ap.add_argument("--cols", type=int, default=32)
    ap.add_argument("--zoom", type=int, default=3)
    ap.add_argument("--match")
    ap.add_argument("--gray", action="store_true",
                    help="render raw palette indices as grey (structure, no palette)")
    args = ap.parse_args()

    pal = palette(args.pal, args.pal_off)
    ts = tiles(args.rom, args.frm, args.to)
    print(f"{len(ts)} tiles, palette window 0x{args.pal_off:X}")

    if args.sheet:
        cols = args.cols
        rows = -(-len(ts) // cols)
        sheet = Image.new("RGB", (cols * 8 * args.zoom, rows * 8 * args.zoom))
        for i, t in enumerate(ts):
            img = Image.fromarray((t if args.gray else pal[t]).astype(np.uint8),
                                  "L" if args.gray else "RGB")
            img = img.resize((8 * args.zoom, 8 * args.zoom), Image.NEAREST)
            sheet.paste(img, ((i % cols) * 8 * args.zoom, (i // cols) * 8 * args.zoom))
        sheet.save(args.sheet)
        print("sheet", args.sheet)

    if args.match:
        shot = np.asarray(Image.open(args.match).convert("RGB"))
        # index every shot block by its 5-bit colour tuple (the art palette is RGB555,
        # the screenshot is 8-bit: compare at source precision)
        blocks: dict[tuple, list[tuple[int, int]]] = {}
        for y in range(0, 160, 8):
            for x in range(0, 240, 8):
                px = (shot[y:y + 8, x:x + 8] >> 3).reshape(64, 3)
                blocks.setdefault(tuple(map(tuple, px)), []).append((x, y))
        hit = 0
        for i, t in enumerate(ts):
            key = tuple(map(tuple, (pal[t] >> 3).reshape(64, 3)))
            for (x, y) in blocks.get(key, []):
                print(f"0x{args.frm + i*64:06X} {i:4d} -> {x},{y}")
                hit += 1
        print(f"{hit} exact tile->block matches; {len(blocks)} distinct shot blocks")
    return 0


if __name__ == "__main__":
    main()
