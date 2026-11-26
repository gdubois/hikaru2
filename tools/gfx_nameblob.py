#!/usr/bin/env python3
"""gfx_nameblob.py - repaint the words baked into the name-entry art blob.

The name-entry screen runs GBA video mode 2 (DISPCNT 0x1740 at f1015, no BG/OBJ tiles in
play): the screen is a 512x160 byte-per-pixel bitmap the engine blits its art into, which is
why no name-entry pixel has a verbatim match in a VRAM tile dump. The art this screen shows
lives in a raw blob, `0x812000`-`0x81C000`: 64-byte tiles, one byte per pixel, indices 0-15
(`5` = pill face, `6` = face highlight, `7` = ink). `tools/gfx_blobpaint.py ROM BASESHOT
0x812000 0x81C000 0x40` (64-byte fill sweep, one boot per tile) gives the tile -> screen-cell
link, kept in `tools/nameentry_tiles.txt`; that map is the ROM-to-screen contract here.

Same painting contract as gfx_hg05plate / gfx_hg04plate: inside each declared word box blank
every pixel that is not the plate's own face index, typeset the English word centred in the
box with the Japanese word's own ink index, swap in place at the same size. Nothing else in
the tile changes, so the pill trim, the highlight ring and the keyboard grid are untouched and
no new colour can appear.
The centring/slack/stage-writing pieces run through the shared
`tools/shared/tools/plate_core.py` (pass 37, shared package pass 42); this tool owns the blob carrier and its sweep map.

    python3 tools/gfx_nameblob.py ROM --map tools/nameentry_tiles.txt --stage pills \
        --out SCRATCH.GBA --tsv patches/gfx_nameentry_pills.tsv [--preview PNG]
"""
from __future__ import annotations

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
import gfx_font
import plate_core

# (stage, English word, box x0 y0 x1 y1 in screen px, face index, ink index, font).
# face index is the pill face (byte 5 -> 148 grey); byte 6 is the face highlight, byte 7 the
# JP ink (41). The box is the measured Japanese ink band inside the button face - the pill trim and the
# selection ring sit outside it, so blanking cannot reach them. ひらがな / カタカナ are 6 px
# tall, 英数字 8 px (kanji); 3 px wide caps are the widest style the 27-30 px faces take.
SPEC = [
    ("pills", "HIRAGANA", 121, 117, 150, 123, 5, 7, gfx_font.FONT3),   # x112-151 pill
    ("pills", "KATAKANA", 157, 117, 186, 123, 5, 7, gfx_font.FONT3),   # x152-191 pill
    ("pills", "A-Z 0-9", 194, 116, 221, 124, 5, 7, gfx_font.FONT3),    # x192-223 pill
]

CELL = re.compile(r"^([0-9A-Fa-f]{6}) \+0x40\s+(\d+) px x\[(\d+),(\d+)\] y\[(\d+),(\d+)\]")


def load_map(path: str) -> dict[int, tuple[int, int]]:
    """rom offset -> screen cell, from the fill sweep. A window whose diff spans more than
    one cell is a tile the screen draws twice (background/trim art), so it is not paintable
    and is skipped; bboxes are floored to the 8 px grid because pixels that already held the
    fill value report an origin inside the cell."""
    tiles = {}
    for line in open(path):
        m = CELL.match(line)
        if not m:
            continue
        x0, x1, y0, y1 = (int(m.group(i)) for i in (3, 4, 5, 6))
        if x1 - x0 < 8 and y1 - y0 < 8:
            tiles[int(m.group(1), 16)] = (x0 & ~7, y0 & ~7)
    return tiles


def repaint(rom: bytearray, tiles: dict[int, tuple[int, int]], stage: str) -> None:
    """Paint `stage`'s words into `rom` in place."""
    px2rom: dict[tuple[int, int], int] = {}
    for off, (x, y) in tiles.items():
        for dy in range(8):
            for dx in range(8):
                px2rom[(x + dx, y + dy)] = off + dy * 8 + dx
    for name, word, x0, y0, x1, y1, face, ink, font in SPEC:
        if name != stage:
            continue
        plate_core.check_slack([(word, x0, y0, x1, y1)],
                               lambda x, y: px2rom.get((x, y)))
        if not any(rom[px2rom[(x, y)]] == face for y in range(y0, y1) for x in range(x0, x1)):
            raise SystemExit(f"{word!r}: face index {face} is not in the box declared for it - "
                             f"the blob moved, re-measure")
        for y in range(y0, y1):
            for x in range(x0, x1):
                if rom[px2rom[(x, y)]] != face:
                    rom[px2rom[(x, y)]] = face     # blank the Japanese word to the face
        gw, gh = len(font["A"][0]), len(font["A"])
        if gw * len(word) > x1 - x0 or gh > y1 - y0:
            raise SystemExit(f"{word!r}: {gw * len(word)}x{gh} px does not fit the "
                             f"{x1 - x0}x{y1 - y0} px box declared for it")
        gx = x0 + plate_core.centre(x1 - x0, gw * len(word))
        gy = y0 + plate_core.centre(y1 - y0, gh)
        for li, letter in enumerate(word):
            for ry, row in enumerate(font[letter]):
                for rx, v in enumerate(row):
                    if v == "#":
                        rom[px2rom[(gx + li * gw + rx, gy + ry)]] = ink
        print(f"{word:<9} box {x1 - x0}x{y1 - y0} at ({x0},{y0}) -> "
              f"{gw * len(word)}x{gh} px at ({gx},{gy})", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--map", required=True)
    ap.add_argument("--stage", required=True)
    ap.add_argument("--out", help="write the painted ROM here (for an emulator shot)")
    ap.add_argument("--tsv", help="write the stage TSV here")
    a = ap.parse_args()
    rom = bytearray(open(a.rom, "rb").read())
    base = bytes(rom)
    repaint(rom, load_map(a.map), a.stage)
    diff = [(i, base[i], rom[i]) for i in range(len(rom)) if base[i] != rom[i]]
    print(f"stage {a.stage}: {len(diff)} bytes changed")
    if a.tsv:
        plate_core.write_stage(a.tsv, ["# rom_offset\told_hex\tnew_hex"],
                               [(off, bytes([old]), bytes([new])) for off, old, new in diff])
    if a.out:
        open(a.out, "wb").write(rom)


if __name__ == "__main__":
    main()
