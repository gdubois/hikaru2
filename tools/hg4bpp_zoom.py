#!/usr/bin/env python3
"""hg4bpp_zoom.py - one big, correctly-ORDERED render of single records.

    python3 -X utf8 tools/hg4bpp_zoom.py ROM --record 0x829510 [--record ...] --out DIR
        [--zoom 4] [--mode pal|ink] [--wrap 16]

Why not the dump PNG: `hgscan` lays a record's tiles in one left-to-right strip, but an HG05
run is a *box* of OBJ tiles (a 32x16 label is 4 tiles wide x 2 tall), so the strip scrambles
letters into shapes-but-not-words - measured on the shipped English bar `0xB736CC`, whose
chunky tiles read ".END / CHIDEN / BESTON" until each run's tiles go back into its object
box (tools/hg4bpp_check.py). So here:

  HG05  one row per run; a record that an HG02 pair streams uses that pair's own OAM item
        dims (`hg05.item_dims` of its label attrs), a standalone record gets the package's
        height-16 guess (`tiles*4` x 16). Runs print in table order, labelled with their
        ROM range and tile box.
  HG04  one BG plate: the container's blocks in order, wrapped at `--wrap` tiles.

`--mode pal` colours with the bank `hgscan --pal-bank auto` would pick for that record (so
the sheet and the dump agree); `--mode ink` is palette-free - the record's modal index goes
black, every other index white, which is the best possible shape view of a one-ink glyph
pool. Both are written so a mushy palette and a real glyph are never confused.
`--ascii PATH` prints the same boxes as TEXT (`.` = the tile's commonest index, `#` its ink,
then `+ * = % @`), which reads at any terminal and survives no down-scaling at all.
"""
import argparse
import os
import struct
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
import hg05                                                      # noqa: E402
from hgscan import (hg_containers, pal_banks, bank_lums, best_bank,   # noqa: E402
                    tiles_chunky4, tiles_8bpp)

import numpy as np                                               # noqa: E402
from PIL import Image, ImageDraw, ImageFont                      # noqa: E402
from hg4bpp_sheets import tile_chars                              # noqa: E402


def pair_of(rom, h5):
    """the HG02 pair that streams the HG05 record at H5, or None (scan back over counts)."""
    for n in range(1, 512):
        p = h5 - 16 - 8 * n
        if p < 0:
            break
        if rom[p:p + 4] == b"HG\x02\xcd" and struct.unpack_from("<H", rom, p + 4)[0] == n:
            return p
    return None


def boxes(tiles, pair=None, item=None):
    """(w_px, h_px) of one run: its OAM item if the pair names one, else height 16."""
    if pair is not None:
        labels, _, _, _ = pair
        return hg05.item_dims(labels[item], tiles)
    return hg05.item_dims((0, 0), tiles)


def put(canvas, x, y, tiles, lut, w_px):
    cols = max(1, w_px // 8)
    for i, t in enumerate(tiles):
        a = np.array(t, np.int16).reshape(-1)
        if a.size < 64:
            a = np.pad(a, (0, 64 - a.size))
        a = a.reshape(8, 8)
        canvas[y + i // cols * 8:y + i // cols * 8 + 8,
               x + i % cols * 8:x + i % cols * 8 + 8] = lut[a]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--record", action="append", default=[], help="record offset (HG04/HG05)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--zoom", type=int, default=4)
    ap.add_argument("--mode", choices=("pal", "ink", "both"), default="both")
    ap.add_argument("--wrap", type=int, default=16, help="HG04 tiles per row")
    ap.add_argument("--ascii", metavar="PATH", help="also print the boxes as text")
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    banks, lums = pal_banks(rom), None
    os.makedirs(a.out, exist_ok=True)
    font = ImageFont.load_default(size=15)

    for spec in a.record:
        off = int(spec, 0)
        kind = rom[off:off + 4]
        if kind[:2] != b"HG":
            print("0x%06X: no HG header (0x%s)" % (off, kind.hex()))
            continue
        rows, tags = [], []
        if kind == b"HG\x05\x00":
            cnt = struct.unpack_from("<H", rom, off + 4)[0]
            base = off + 16 + 8 * cnt
            p = pair_of(rom, off)
            pair = hg05.parse(rom, p) if p is not None else None
            for i, (o, ln) in enumerate(struct.iter_unpack("<II", rom[off + 16:off + 16 + 8 * cnt])):
                tiles = tiles_chunky4(rom[base + o:base + o + ln])
                w, h = boxes(len(tiles), pair, i) if tiles else (0, 0)
                rows.append((tiles, w, h))
                tags.append("run%d @0x%06X %dt %dx%d" % (i, base + o, len(tiles), w, h))
            head = "HG05 0x%06X  %d runs%s" % (off, cnt, ("  pair 0x%06X" % p) if p else "  standalone")
        elif kind == b"HG\x04\x00":
            cnt, bpp = struct.unpack_from("<HH", rom, off + 4)
            pay = rom[off + 16:off + 16 + cnt * 64]
            tiles = tiles_8bpp(pay) if bpp == 8 else tiles_chunky4(pay)
            rows, tags = [(tiles, a.wrap * 8, -(-len(tiles) // a.wrap) * 8)], \
                         ["blocks 0-%d" % (len(tiles) - 1)]
            head = "HG04 0x%06X  bpp%d  %d blocks (%dt)" % (off, bpp, cnt, len(tiles))
        else:
            print("0x%06X: type %d carries no pixels" % (off, kind[2]))
            continue

        if a.ascii:
            with open(a.ascii, "a", encoding="utf-8") as fh:
                fh.write("%s\n" % head)
                for (tiles, w, h), tag in zip(rows, tags):
                    cols = max(1, w // 8)
                    fh.write("%s\n" % tag)
                    for r in range(0, len(tiles), cols):
                        ch = [tile_chars(t) for t in tiles[r:r + cols]]
                        for y in range(8):
                            fh.write("  " + " ".join("".join(c[y * 8 + x] for x in range(8))
                                                     for c in ch) + "\n")
                fh.write("\n")

        px = [v for tiles, _, _ in rows for tl in tiles for v in tl]
        modal = max(set(px), key=px.count) if px else 0
        modes = ("pal", "ink") if a.mode == "both" else (a.mode,)
        for mode in modes:
            if mode == "pal":
                if lums is None:
                    lums = bank_lums(banks)
                pal = banks[best_bank([t for tiles, _, _ in rows for t in tiles], banks, lums)]
                lut = np.array([pal[v] if v < len(pal) else (v * 16 % 256,) * 3
                                for v in range(256)], np.uint8)
            else:
                lut = np.array([(0, 0, 0) if v == modal else (250, 250, 250)
                                for v in range(256)], np.uint8)
            W = max([w for _, w, _ in rows] + [64])
            H = sum(max(h, 8) for _, w, h in rows) + 8 * len(rows) + 20
            canvas = np.zeros((max(H, 24), W, 3), np.uint8)
            y = 20
            for tiles, w, h in rows:
                put(canvas, 0, y, tiles, lut, max(w, 8))
                y += max(h, 8) + 8
            im = Image.fromarray(canvas).resize((W * a.zoom, canvas.shape[0] * a.zoom),
                                                Image.NEAREST)
            dr = ImageDraw.Draw(im)
            dr.text((0, 0), head + "  " + mode + ("  modal idx %d" % modal if mode == "ink" else ""),
                    fill=(255, 255, 0), font=font)
            name = "zoom_%06X_%s.png" % (off, mode)
            im.save(os.path.join(a.out, name))
            print("0x%06X %-4s %s -> %s" % (off, kind[2:3].hex(), head, name))
        for t in tags:
            print("   ", t)
    return 0


if __name__ == "__main__":
    sys.exit(main())
