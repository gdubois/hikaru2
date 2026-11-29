#!/usr/bin/env python3
"""gfx_matchpill.py - the start-of-match nigiri pill (奇数) -> "ODD".

The black/white animation (freeplay_game.txt f3300-f3750) shows a green speech pill with a
tail, drawn as raw 4bpp OBJ tiles the engine blits verbatim from ROM: the pill frame AND the
two kanji are baked into the same tiles, and this is the only copy of the pill in the cart -
a whole-ROM look-alike search over every 4-byte position found no second variant, so the
engine has no "even" art to switch to; the animation always announces 奇数.

Tile -> screen cell was pinned by gfx_windowattrib.py (fill 0xB6D000-0xB6DA00 at --step 0x20,
route freeplay_game.txt f3550) and by matching every tile's 4bpp indices to the shot through
OBJ palette 14 (0x3C0: 1 = white, 6 = pill green). Palette 14 is what the pill renders with;
the roles come from that palette's own entries, no measured-colour table.

The pill ring is a closed rounded rect at x10-38,y139-153 (measured off the f3550 shot,
white + its antialias pixels); everything strictly inside x12-35,y141-151 is glyph area, so
that rectangle alone is rewritten: green background, white 5x7 caps from gfx_font, centred.
Ring, tail and cursor tiles keep their bytes.

    python3 -X utf8 tools/gfx_matchpill.py "rom/Hikaru no Go 2 (Japan).gba" \
        --out patches/gfx_matchpill.tsv
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
from gfx_font import GLYPHS

TEXT = "ODD"
WHITE, GREEN = 1, 6
PITCH, CW, CH = 6, 5, 7
INNER = (12, 141, 35, 151)  # x0 y0 x1 y1 - pill interior, ring excluded
CELLS = ((0xB6D45C, 7, 139), (0xB6D47C, 15, 139), (0xB6D29C, 23, 139), (0xB6D2BC, 31, 139),
         (0xB6D49C, 7, 147), (0xB6D4BC, 15, 147), (0xB6D2DC, 23, 147), (0xB6D2FC, 31, 147))


def rows(rom):
    """TSV rows (offset, old hex, new hex) for the eight pill tiles."""
    x0, y0, x1, y1 = INNER
    tx = x0 + (x1 - x0 + 1 - (len(TEXT) - 1) * PITCH - CW) // 2
    ty = y0 + (y1 - y0 + 1 - CH) // 2
    out = []
    for off, cx, cy in CELLS:
        idx = []
        for y in range(8):
            for x in range(8):
                sx, sy = cx + x, cy + y
                if not (x0 <= sx <= x1 and y0 <= sy <= y1):
                    b = rom[off + y * 4 + (x >> 1)]
                    idx.append(b & 15 if not x & 1 else b >> 4)
                    continue
                gx, gy = sx - tx, sy - ty
                ink = (0 <= gx < len(TEXT) * PITCH and (gx % PITCH) < CW and 0 <= gy < CH
                       and GLYPHS[TEXT[gx // PITCH]][gy][gx % PITCH] == "#")
                idx.append(WHITE if ink else GREEN)
        old = rom[off:off + 32]
        packed = bytes(idx[y * 8 + x] | idx[y * 8 + x + 1] << 4
                       for y in range(8) for x in range(0, 8, 2))
        if packed != old:
            out.append(f"{off}\t{old.hex()}\t{packed.hex()}")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--out", default="-")
    a = ap.parse_args()
    rs = rows(open(a.rom, "rb").read())
    text = "\n".join(rs) + "\n"
    sys.stdout.write(text) if a.out == "-" else open(a.out, "w").write(text)
    print(f"{len(rs)} tile rows, text '{TEXT}'", file=sys.stderr)
