#!/usr/bin/env python3
"""Paint English text over a scripted message box (see tools/tilecells.py).

The link dialog and other scripted boxes store their drawn text as a run of chunky 4bpp
tiles in ROM that the engine blits into 8x8 screen cells. tilecells.py maps each ROM
window to the cells it is drawn at; this tool writes new tile contents from the 5x7 cap
font in gfx_font.

Colour roles come off the shipped screen, not a table: every JP index in a tile paints a
colour measurable at that cell in the base shot, so the white ink index and the dark-blue
outline index are the ones that render white / blue there. Everything else becomes index
0, which the engine draws transparent, so the dialog's own frame shows through exactly as
it does under the Japanese glyphs (any painted plate colour leaves blotches - the JP
glyphs have anti-aliased edges that a per-tile "background" index picks up).

    python3 tools/gfx_atlas_text.py ROM --map work/gfx/p31/cells.txt \
        --base work/gfx/p31/base.png/Hikaru_no_Go__English__gba_f007970.png \
        --line 56,63:"STARTING LINK PLAY." --line 72,51:"CHECK THAT THE CABLE IS" \
        --line 88,60:"CONNECTED CORRECTLY." --out work/gfx/p31/painted.gba
"""
import argparse
import collections
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
from atlas_codec import TILE, dec, enc
from gfx_font import GLYPHS

W, H = 240, 120  # screen region the text canvas covers


def load_map(path, run):
    """tilecells output -> [(tile index in the run, screen cells it is drawn at)]."""
    wins = []
    for ln in open(path, encoding="utf-8"):
        off, px, *cells = ln.split()
        if int(px) > 1000:  # the container header: painting it moves the whole frame
            continue
        cs = [tuple(int(v) for v in c.split(",")) for c in cells]
        cs = [c for c in cs if 32 <= c[1] <= 104]  # the message box band
        if cs:
            wins.append(((int(off, 16) - run) // TILE, cs))
    return wins


def canvas(lines):
    """core mask = letter pixels, shade = their drop shadow one row and column down."""
    core = np.zeros((H, W), bool)
    shade = np.zeros((H, W), bool)
    for top, x, text in lines:
        for ch in text.upper():
            if ch != " ":
                for r, row in enumerate(GLYPHS[ch]):
                    for c, on in enumerate(row):
                        if on == "#":
                            core[top + r, x + c] = True
                            shade[top + r + 1, x + c + 1] = True
            x += 6
    return core, shade


def roles(rom, run, base, t, cx, cy):
    """(JP tile, ink index, outline index) for one cell, read off the shipped screen."""
    jp = dec(rom[run + t * TILE:run + (t + 1) * TILE])
    acc = collections.defaultdict(list)
    for y, row in enumerate(jp):
        for x, v in enumerate(row):
            acc[v].append(base[cy + y, cx + x])
    cols = {v: np.median(np.array(a), 0) for v, a in acc.items()}
    lum = lambda c: float(c[0]) + float(c[1]) + float(c[2])
    whites = [v for v in cols if lum(cols[v]) > 700]
    blues = [v for v in cols if cols[v][2] - cols[v][0] > 40]
    outline = max(blues, key=lambda v: cols[v][2] - cols[v][0]) if blues else 0
    ink = max(whites, key=lambda v: lum(cols[v])) if whites else outline
    return jp, ink, outline


def tile_for(core, shade, ink, outline, ox, oy):
    """one tile: letters in ink, their shadow in outline, everything else index 0."""
    return [[ink if core[oy + r, ox + c] else outline if shade[oy + r, ox + c] else 0
             for c in range(8)] for r in range(8)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("rom")
    ap.add_argument("--run", default="0x3C2FD4", help="ROM offset of atlas tile 0")
    ap.add_argument("--map", required=True, help="tilecells map: off px x,y ...")
    ap.add_argument("--base", required=True, help="shot of the unpatched build")
    ap.add_argument("--line", action="append", default=[], help="topY,x:TEXT")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    rom = bytearray(open(a.rom, "rb").read())
    run = int(a.run, 0)
    base = np.asarray(Image.open(a.base).convert("RGB")).astype(int)
    wins = load_map(a.map, run)
    lines = []
    for spec in a.line:
        top, rest = spec.split(",", 1)
        x, text = rest.split(":", 1)
        lines.append((int(top), int(x), text))
    core, shade = canvas(lines)

    for t, cells in sorted(wins):
        # a tile can be drawn at several cells; letter whichever carries the most text
        ox, oy = max(cells, key=lambda c: core[c[1]:c[1] + 8, c[0]:c[0] + 8].sum())
        _, ink, outline = roles(rom, run, base, t, ox, oy)
        tile = tile_for(core, shade, ink, outline, ox, oy)
        rom[run + t * TILE:run + (t + 1) * TILE] = enc(tile)

    open(a.out, "wb").write(bytes(rom))
    print("painted %d atlas tiles from %d lines -> %s" % (len(wins), len(lines), a.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
