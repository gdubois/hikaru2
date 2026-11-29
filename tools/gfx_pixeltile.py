#!/usr/bin/env python3
"""gfx_pixeltile.py - screen pixels -> VRAM 4bpp tile -> ROM, with no PPU config.

Pass 74 needed to know WHICH record paints a drawn glyph on a screen whose PPU register
probe reads garbage (`tools/probes/*/f*_regs.tsv` prints 0x30B8 for every BGOFS). This
skips the layer maths: take a screen box from a shot, ask which 4bpp tile window in a VRAM
dump could paint exactly those pixels - the window's nibbles must map injectively onto the
box's distinct colours (so any palette works), under any of the H/V/HV flips - then resolve
the VRAM offset to a ROM offset through a `vramfind.py` TSV.

    python3 tools/gfx_pixeltile.py SHOT.PNG VRAM.BIN --box X:Y:W:H [--vramfind TSV]
        [--lo 0 --hi 0x10000] [--out TSV]

The box must be a whole number of 8x8 cells, and it must be the *tile-aligned* window: if
the layer is offset by a few pixels, widen the box to the enclosing tile grid and read the
hit's own cell (see the `cell` column it prints).
"""
import argparse
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
import atlas_codec   # noqa: E402


def flipped_tiles(vr, off, nrow, ncol, tag):
    """The tiles of a VRAM window in SCREEN order for one OAM flip setting: H mirrors the
    tile order inside each row and each tile's columns, V mirrors the row order and each
    tile's rows (the PPU flips the whole cell)."""
    grid = [[atlas_codec.dec(vr[off + (r * ncol + c) * 32:off + (r * ncol + c) * 32 + 32])
             for c in range(ncol)] for r in range(nrow)]
    if "H" in tag:
        grid = [[[row[::-1] for row in t] for t in reversed(row)] for row in grid]
    if "V" in tag:
        grid = [[t[::-1] for t in row] for row in reversed(grid)]
    return [t for row in grid for t in row]


def consistent(cells, grid, w, h):
    """True if one injective nibble->colour map explains every pixel of the window AND
    every colour in the box is explained by some nibble: a bijection. Flat or sparse
    windows (the flood that any 3-colour box matches) drop out on the colour side; index
    0 counts as a real colour, so a transparent window only matches when the layer under
    it is a single flat colour there - which is the case for every glyph box here."""
    fwd, back = {}, {}
    k = 0
    for t in cells:
        for y in range(8):
            for x in range(8):
                n, c = t[y][x], grid[k // w][k % w]
                k += 1
                if fwd.setdefault(n, c) != c or back.setdefault(c, n) != n:
                    return False
    return len(back) == len(fwd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shot")
    ap.add_argument("vram")
    ap.add_argument("--box", required=True, help="screen x:y:w:h in shot pixels")
    ap.add_argument("--vramfind", help="vramfind.py TSV (VRAM offset -> ROM offset) to resolve hits")
    ap.add_argument("--lo", type=lambda v: int(v, 0), default=0)
    ap.add_argument("--hi", type=lambda v: int(v, 0), default=0x10000)
    a = ap.parse_args()

    x0, y0, w, h = (int(v, 0) for v in a.box.split(":"))
    assert w % 8 == 0 and h % 8 == 0, "box must be a whole number of 8x8 cells"
    im = Image.open(a.shot).convert("RGB")
    px = im.load()
    cols = {}
    grid = [[cols.setdefault(px[x0 + x, y0 + y], len(cols)) for x in range(w)]
            for y in range(h)]

    vr = open(a.vram, "rb").read()
    nrow, ncol = h // 8, w // 8
    hits = []
    for off in range(a.lo, a.hi - w * h // 2 + 1, 32):
        for tag in ("", "H", "V", "HV"):
            if consistent(flipped_tiles(vr, off, nrow, ncol, tag), grid, w, h):
                hits.append((off, tag))
                break

    vr2rom = {}
    if a.vramfind:
        for line in open(a.vramfind):
            f = line.split()
            if len(f) >= 2 and f[1].startswith("0x"):
                vr2rom[int(f[0], 16)] = int(f[1], 16)
    print(f"box {a.box}: {len(cols)} distinct colours; "
          f"{len(hits)} VRAM window(s) match in {a.lo:#x}-{a.hi:#x}")
    for off, tag in hits:
        romoff = vr2rom.get(off)
        near = [(o, vr2rom[o]) for o in vr2rom if o <= off < o + w * h // 2]
        print(f"  VRAM {off:#06x} flip{tag or '-'} -> "
              + (f"ROM {romoff:#x}" if romoff is not None else "no verbatim ROM match")
              + (f"; {len(near)} matched cell(s) in window" if near else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
