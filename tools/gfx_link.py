#!/usr/bin/env python3
"""Pass 32 copy: the link-start message box (see tools/gfx_atlas_text.py).

The box is drawn by a run of chunky 4bpp tiles at 0x3C2FD4 (patches/gfx_link_cells.txt
maps each tile to its screen cell, measured by tools/tilecells.py on
tools/routes/multiplayer.txt at frame 7970). Regenerate the shipped stage with:

    python3 tools/gfx_unstage.py "build/Hikaru no Go (English).gba" \
        --tsv patches/gfx_link_dialog.tsv --out work/gfx/p32/pre.gba
    python3 tools/gfx_link.py --rom work/gfx/p32/pre.gba --out work/gfx/p32/painted.gba
    python3 tools/gfx_diff2tsv.py work/gfx/p32/painted.gba patches/gfx_link_dialog.tsv \
        --base work/gfx/p32/pre.gba

The colour roles are read off docs/re/graphics/link_box_shipped.png (the shipped dialog,
shot by mgba_run on tools/routes/multiplayer.txt at frame 7970); tests/test_gfx_link.py
re-runs this module against the built ROM and asserts the shipped TSV matches.
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
from atlas_codec import TILE, enc
from gfx_atlas_text import canvas, load_map, roles, tile_for

ROM_RUN = 0x3C2FD4
MAP = "patches/gfx_link_cells.txt"
BOX_W = 176  # the box is x32..x207; caps step 6 px, so a line must fit BOX_W // 6 glyphs

# (top row, left column, text) - three 8-px rows inside the 16-px line pitch
LINES = [(56, 63, "STARTING LINK PLAY."),
         (72, 51, "CHECK THAT THE CABLE IS"),
         (88, 60, "CONNECTED CORRECTLY.")]

assert all(len(text) * 6 <= BOX_W for _, _, text in LINES), "a line overflows the box"


def paint(rom, base, run=ROM_RUN, map_path=MAP, lines=LINES):
    """{rom offset: 32 painted bytes} for every tile the box draws."""
    rom = bytearray(rom)
    wins = load_map(map_path, run)
    core, shade = canvas(lines)
    out = {}
    for t, cells in sorted(wins):
        ox, oy = max(cells, key=lambda c: core[c[1]:c[1] + 8, c[0]:c[0] + 8].sum())
        _, ink, outline = roles(rom, run, base, t, ox, oy)
        out[run + t * TILE] = enc(tile_for(core, shade, ink, outline, ox, oy))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rom", default="build/Hikaru no Go (English).gba")
    ap.add_argument("--base", default="docs/re/graphics/link_box_shipped.png",
                    help="shipped dialog shot the colour roles come from")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rom = bytearray(open(a.rom, "rb").read())
    base = np.asarray(Image.open(a.base).convert("RGB")).astype(int)
    for off, tile in paint(rom, base).items():
        rom[off:off + TILE] = tile
    open(a.out, "wb").write(bytes(rom))
    print("%s" % a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
