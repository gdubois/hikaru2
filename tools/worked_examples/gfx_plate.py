#!/usr/bin/env python3
"""gfx_plate.py - repaint the in-match top-right plate label 対局 -> GAME.

The plate panel (x177-232 y0-13 of the match screen, the metal strip above the white
message bar) is BG 8bpp art stored as plain 64-byte blocks: one block = one 8x8 screen
cell, and each byte drives one pixel of it - no palette index, no blending, no tile
indirection. The byte->pixel map is measured, not assumed, and committed as
tools/plate_map.tsv (`block  byte  x  y`); tools/gfx_platemap.py regenerates it (--sweep)
and re-proves it in the emulator (--validate, --selfcheck). Every mapped pixel has exactly
one byte, so the only unpaintable pixels are ones absent from the map; they are counted and
left alone.

Because there is no colour model to fit, the repaint only copies byte *values*:

  - the English ink gets the value the Japanese ink already used (median source byte of
    the dark pixels of tools/plate_base.png, the clean screenshot of this strip);
  - Japanese ink the English does not cover gets the value of the nearest light panel
    pixel on the same row, so the panel texture and its left-to-right shading survive;
  - every other byte is left alone.

Words follow glossary.md / v0.3: 対局 -> GAME, drawn with the house 5x7 capitals
(tools/shared/tools/gfx_font.py) at 1x with 1 px gaps = 23 px. The strip is only 14 px tall and its
light panel ends at x212 (the plate bevel shades dark to the right of that), so 2x text
(43 px) does not fit; --box is the JP ink box plus a margin, the only zone where ink and
panel separate cleanly.

    python3 tools/gfx_plate.py "build/Hikaru no Go (English).gba" \
        --tsv patches/gfx_plate.tsv --scratch work/gfx/p29/plate_scratch.gba
Undo the shipped stage before regenerating:
    tools/gfx_unstage.py "build/Hikaru no Go (English).gba" --tsv patches/gfx_plate.tsv \
        --out work/gfx/p29/prestage.gba
"""
import argparse
import os
import pathlib
import sys
import subprocess

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "shared" / "tools"))

from gfx_font import GLYPHS

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAP = ROOT / "tools" / "plate_map.tsv"
BASE = ROOT / "tools" / "plate_base.png"   # screenshot crop at BASE_X, BASE_Y
BASE_X, BASE_Y = 176, 0
HEADER = ("# rom_offset\told_hex\tnew_hex - in-match plate label 対局 -> GAME "
          "(byte->pixel repaint; tools/gfx_plate.py, map tools/plate_map.tsv)\n")


def load_map(path=MAP):
    """(x, y) -> [rom address, ...]: the ROM bytes that write each plate pixel."""
    px = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        b, i, x, y = line.split("\t")
        px.setdefault((int(x), int(y)), []).append(int(b, 16) + int(i))
    return px


def word_mask(word, scale=1, gap=1):
    """Font pixels of `word` at `scale`x: set of (x, y) and the right edge."""
    out, x = set(), 0
    for ch in word:
        for r, row in enumerate(GLYPHS[ch]):
            for c, cell in enumerate(row):
                if cell == "#":
                    for dy in range(scale):
                        for dx in range(scale):
                            out.add((x + c * scale + dx, r * scale + dy))
        x += 5 * scale + gap
    return out, x - gap


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom", type=pathlib.Path, help="image before this stage")
    ap.add_argument("--tsv", type=pathlib.Path, default=ROOT / "patches" / "gfx_plate.tsv")
    ap.add_argument("--scratch", type=pathlib.Path, help="also write the patched image here")
    ap.add_argument("--word", default="GAME")
    ap.add_argument("--box", default="194,1,221,12", help="x0,y0,x1,y1 label box (inclusive)")
    ap.add_argument("--shot", action="store_true",
                    help="render the scratch image in mGBA and print the screenshot")
    ap.add_argument("--frames", type=int, default=14300, help="frames for --shot")
    args = ap.parse_args()

    pre = bytearray(args.rom.read_bytes())
    rom = bytearray(pre)
    px = load_map()
    x0, y0, x1, y1 = (int(v) for v in args.box.split(","))

    lum = np.asarray(Image.open(BASE).convert("RGB"), np.int16).mean(2)
    # The ink is the darkest thing in the box: anything under the panel's darkest luma,
    # which also catches the kanji's anti-aliased edges. The plate's own shading sits right
    # of the box (x223+), so nothing dark inside the box is plate.
    vals = np.unique(lum[y0 - BASE_Y:y1 + 1 - BASE_Y, x0 - BASE_X:x1 + 1 - BASE_X].astype(int))
    lo, hi = max(((vals[k], vals[k + 1]) for k in range(len(vals) - 1)),
                 key=lambda g: g[1] - g[0])
    assert hi - lo >= 12, "label box is not two-tone: gap %d to %d" % (lo, hi)
    thr = hi - 1
    ink_px = {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)
              if lum[y - BASE_Y, x - BASE_X] <= thr}
    assert len(ink_px) > 40, "no Japanese ink found in the label box"
    seam = {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1) if (x, y) not in px}
    ink_val = int(np.median([rom[px[p][0]] for p in ink_px if p in px]))

    def panel_val(x, y):
        """Source byte of the nearest light panel pixel on the same row."""
        for d in range(1, 128):
            for xx in (x - d, x + d):
                if (xx, y) in px and lum[y - BASE_Y, xx - BASE_X] > thr:
                    return rom[px[(xx, y)][0]]
        raise AssertionError("no light panel pixel on row %d" % y)

    mask, wend = word_mask(args.word)
    mh = max(y for _, y in mask) + 1
    assert wend + 1 <= x1 - x0 + 1 and mh <= y1 - y0 + 1, \
        '"%s" is %dx%d px, the plate label area is %dx%d px' % (
            args.word, wend + 1, mh, x1 - x0 + 1, y1 - y0 + 1)
    wx = x0 + ((x1 - x0 + 1) - (wend + 1)) // 2
    wy = y0 + ((y1 - y0 + 1) - mh) // 2
    text = {(x + wx, y + wy) for (x, y) in mask}

    new = {}
    for p in text:
        for a in px.get(p, ()):
            new[a] = ink_val
    for p in ink_px - text:
        v = panel_val(*p)
        for a in px[p]:
            new[a] = v

    for a, v in new.items():
        rom[a] = v
    blocks = sorted({a & ~0x3F for a in new})
    runs, k = [], 0
    while k < len(blocks):
        j = k
        while j + 1 < len(blocks) and blocks[j + 1] == blocks[j] + 0x40:
            j += 1
        runs.append((blocks[k], blocks[j] + 0x40))
        k = j + 1
    with args.tsv.open("w", encoding="utf-8") as out:
        out.write(HEADER)
        for a, end in runs:
            out.write("%d\t%s\t%s\n" % (a, pre[a:end].hex(), rom[a:end].hex()))
    if args.scratch:
        args.scratch.write_bytes(rom)
    if args.shot:
        if not args.scratch:
            raise SystemExit("--shot needs --scratch")
        out = ROOT / "work" / "gfx" / "p29" / "plate_render_out"
        subprocess.run(["rm", "-rf", str(out)], check=True)
        env = dict(os.environ, LD_PRELOAD=str(ROOT / "tools" / "mgba-build" / "mgba-shim.so"))
        subprocess.run(["python3", "tools/mgba_run.py", str(args.scratch),
                        "--frames", str(args.frames), "--route", "tools/routes/freeplay.txt",
                        "--shot", str(args.frames - 150), "--shot-out", str(out)],
                       check=True, env=env, capture_output=True)
        print("render: %s" % sorted(out.iterdir())[0])
    print("%d bytes over %d blocks; ink value %d, luma threshold %d, word at %d,%d; "
          "pixels with no byte (unpaintable): %d ink, %d in the new word"
          % (len(new), len(blocks), ink_val, thr, wx, wy,
             len(ink_px & seam), len(text & seam)))


if __name__ == "__main__":
    main()
