#!/usr/bin/env python3
"""hgmap.py - render a link-dialog record the way the engine composes it.

The link dialogs are not row-major text: each record is a **glyph set** and the dialog
line comes from an `HG\\x01\\x00` 24x8 BG map that pairs with it in the 16-byte table at
`0x2CF250`: `[map ptr][HG-04 tile record][HG-03 palette][0]` (all bus addresses).
Map entry = `0xF000 | tile`, tile index `t` -> 32-byte chunky 4bpp tile at
`payload + 32*t` (`tools/shared/tools/atlas_codec.dec`), cell (col, row) -> screen (24+8*col,
40+8*row). Those three rules are pinned by tests/test_hgmap.py against the shipped
dialog's measured cells in `patches/gfx_link_cells.txt`.

  python3 tools/hgmap.py "rom/Hikaru no Go (Japan).gba" --all --out work/gfx/p62
  python3 tools/hgmap.py ROM --header 0x3C4724 [--scale 4] [--lo 0x3C4000 --hi 0x3CB000] --out X.png
  python3 tools/hgmap.py ROM --all --crop --scale 6 --out DIR   # crop to the text block
  python3 tools/hgmap.py ROM --list            # the table itself
"""
import argparse
import os
import struct
import sys

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
import hg03
from atlas_codec import TILE, dec

TABLE = 0x2CF250      # first entry; the table walks forward from here
STRIDE = 16
ORIGIN = (24, 40)     # map cell (0,0) on the live dialog screen


def hg04_ok(rom, off):
    """(blocks, bpp, flags) if off is a well-formed HG type-04 header, else None."""
    if rom[off:off + 4] != b"HG\x04\x00":
        return None
    blocks, bpp, flags, size = struct.unpack_from("<HHHI", rom, off + 4)
    if bpp not in (4, 8) or size != blocks * 64:
        return None
    return blocks, bpp, flags

def records(rom, table=TABLE):
    """Walk the record table: (entry_off, map_off, hdr_off, pal_off), until it stops
    making sense - field 1 must be a well-formed HG-04, field 0 an HG-01 map."""
    off = table
    while True:
        map_off, hdr_off, pal_off = (v - 0x08000000 for v in
                                     struct.unpack_from("<3I", rom, off))
        if not (0 <= map_off < len(rom) and rom[map_off:map_off + 4] == b"HG\x01\x00"):
            return
        if not hg04_ok(rom, hdr_off):
            return
        yield off, map_off, hdr_off, pal_off
        off += STRIDE


def map_entries(rom, map_off):
    """[(col, row, tile, attr)] in map order for an HG-01 24x8 BG map."""
    w, h = struct.unpack_from("<HH", rom, map_off + 4)
    out = []
    for j in range(w * h):
        e = struct.unpack_from("<H", rom, map_off + 16 + 2 * j)[0]
        out.append((j % w, j // w, e & 0x3FF, e >> 10))
    return out


def compose(rom, hdr_off, pal_off=None):
    """(grid[64][192] of palette indices, 16 palette colours): the whole 24x8-cell
    dialog box as the engine composites it from the record's own map."""
    map_off, _, pal_ptr = _table_entry(rom, hdr_off)
    blocks, bpp, _ = hg04_ok(rom, hdr_off)
    assert bpp == 4, "hgmap places 32-byte chunky tiles; bpp=%d" % bpp
    pay = hdr_off + 16
    g = [[0] * (24 * 8) for _ in range(8 * 8)]
    for c, r, t, _attr in map_entries(rom, map_off):
        if t >= blocks * 2:
            continue          # index outside the record: the engine would read junk
        rows = dec(rom[pay + t * TILE:pay + (t + 1) * TILE])
        for y in range(8):
            for x in range(8):
                g[r * 8 + y][c * 8 + x] = rows[y][x]
    cols = [0] * 16
    src = pal_off if pal_off is not None else pal_ptr
    if src and rom[src:src + 4] == b"HG\x03\x00":
        cols = hg03.decode(rom, src)[2]
    return g, cols


def ink_box(g):
    """(x0, y0, x1, y1) of the text block: rows/columns holding ink, ink run at 8%."""
    prof = [sum(1 for v in row if v) for row in g]
    thr = max(8, max(prof) * 8 // 100)
    ys = [i for i, v in enumerate(prof) if v >= thr]
    xs = [x for y in range(ys[0], ys[-1] + 1) for x, v in enumerate(g[y]) if v]
    return min(xs), ys[0], max(xs), ys[-1]


def to_image(g, cols, scale=4):
    out = Image.new("P", (len(g[0]) * scale, len(g) * scale))
    for y, row in enumerate(g):
        for x, v in enumerate(row):
            for dy in range(scale):
                for dx in range(scale):
                    out.putpixel((x * scale + dx, y * scale + dy), v)
    out.putpalette([c for col in cols for c in hg03.rgb(col)] + [0] * (768 - 48))
    return out


def render(rom, hdr_off, scale=4, pal_off=None):
    """Composite the record through its own map -> PIL image of the dialog box."""
    g, cols = compose(rom, hdr_off, pal_off)
    return to_image(g, cols, scale)


def _table_entry(rom, hdr_off):
    for off, map_off, h, pal_off in records(rom):
        if h == hdr_off:
            return map_off, h, pal_off
    raise SystemExit("0x%X is not a record header in the table at 0x%X" % (hdr_off, TABLE))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--header", type=lambda x: int(x, 0), help="record header to render")
    ap.add_argument("--all", action="store_true", help="render every record in the table")
    ap.add_argument("--list", action="store_true", help="print the table, no images")
    ap.add_argument("--lo", type=lambda x: int(x, 0), default=0)
    ap.add_argument("--hi", type=lambda x: int(x, 0), default=0)
    ap.add_argument("--scale", type=int, default=4)
    ap.add_argument("--out", help="PNG file, or directory with --all")
    ap.add_argument("--crop", action="store_true", help="crop to the text block")
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    hi = a.hi or len(rom)
    recs = [e for e in records(rom) if a.lo <= e[2] <= hi]
    if a.header is not None:
        recs = [e for e in records(rom) if e[2] == a.header]
        if not recs:
            raise SystemExit("0x%X is not a record header in the table at 0x%X"
                             % (a.header, TABLE))
    if a.list:
        for off, map_off, hdr_off, pal_off in recs:
            blocks, bpp, flags = hg04_ok(rom, hdr_off)
            w, h = struct.unpack_from("<HH", rom, map_off + 4)
            used = [e[2] for e in map_entries(rom, map_off)]
            print("0x%06X  map=0x%06X %dx%d  hdr=0x%06X  blocks=%d bpp=%d flags=%#06x  "
                  "payload=0x%06X-0x%06X  tiles=%d max=%d  pal=0x%06X"
                  % (off, map_off, w, h, hdr_off, blocks, bpp, flags, hdr_off + 16,
                     hdr_off + 16 + blocks * 64, len({t for t in used if t}), max(used),
                     pal_off))
        print("%d entries" % len(recs), file=sys.stderr)
        return
    for _, _, hdr_off, _ in recs:
        g, cols = compose(rom, hdr_off)
        if a.crop:
            x0, y0, x1, y1 = ink_box(g)
            g = [row[x0:x1 + 1] for row in g[y0:y1 + 1]]
        img = to_image(g, cols, a.scale)
        path = a.out if a.out else "work/gfx/hgmap_%X.png" % hdr_off
        if a.all or os.path.isdir(path):
            os.makedirs(path, exist_ok=True)
            path = os.path.join(path, "record_%X.png" % hdr_off)
        img.save(path)
        print(path)


if __name__ == "__main__":
    main()
