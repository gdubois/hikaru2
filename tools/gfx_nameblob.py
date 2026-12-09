#!/usr/bin/env python3
"""gfx_nameblob.py - repaint the words baked into the name-entry art blob.

The name-entry screen runs GBA video mode 2 (DISPCNT 0x1740 at f1015, no BG/OBJ tiles in
play): the screen is a 512x160 byte-per-pixel bitmap the engine blits its art into, which is
why no name-entry pixel has a verbatim match in a VRAM tile dump. The art this screen shows
lives in a raw blob, `0x812000`-`0x81C000`: 64-byte tiles, one byte per pixel, indices 0-15
(`6` = button face / 198; `5` = panel grey / 148 around the pill, `7` = ink / 41).
`tools/gfx_blobpaint.py ROM BASESHOT
0x812000 0x81C000 0x40` (64-byte fill sweep, one boot per tile) gives the tile -> screen-cell
link, kept in `tools/nameentry_tiles.txt`; that map is the ROM-to-screen contract here.

Same painting contract as gfx_hg05plate / gfx_hg04plate: inside each declared word box blank
the Japanese glyph only inside that row's capsule face span - blanking stops at the capsule
chrome - then typeset the English word centred in the box with the Japanese word's own ink
index, swap in place at the same size. Nothing else in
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
# The button face is byte 6 (198); byte 5 (148) is the panel grey AROUND the pill, byte 7
# the JP ink (41), and 1/2/3/4 the pill's cap/bevel shading plus the glyph AA. The box is
# the measured Japanese ink band inside the button face. An empty word = blank the label only.
# All three mode pills are blanked: ruling 23 (2026-11-27) ripped kana entry out, so the Latin
# grid is the only keypad mode and a mode label on the one live pill names a mode that can never
# change - blank capsule chrome reads as decoration. (Supersedes "the A-Z 0-9 label stays",
# the ruling-13 note pass 50 shipped.)
SPEC = [
    ("pills", "", 121, 117, 150, 123, 6, 7, gfx_font.FONT3),          # blanked pill x116-151
    ("pills", "", 157, 117, 186, 123, 6, 7, gfx_font.FONT3),          # blanked pill x152-187
    ("pills", "", 194, 116, 221, 124, 6, 7, gfx_font.FONT3),          # blanked pill x188-223
]
# The three mode buttons are 36-px capsules sharing a 2-px bevel bar, at these screen x
# origins. Each capsule's two ends are CAP CHROME: on every row the values run
# bevel/cap-curve (7/3/1/2/4/5) up to the first face pixel, so a flat blank-to-face over
# the box erases that shading and darkens the pill (playtest bug 2: pass 26 blanked to 5,
# the panel grey, when the face is 6). Blanking therefore walks inward from the capsule
# ends to that row's own face span and clears only inside it - every chrome pixel outside
# the span, and every chrome row above and below it, stays byte-identical.
PILL_X = (116, 152, 188)
PILL_W = 36
# Ruling 23 (pass-100 bug 1; extended pass-103 playtest round 3): EVERY mode pill must be
# IMPOSSIBLE to select AND draw zero pixels. The engine patch (patches/code_kanaoff.tsv) makes
# them unselectable; this blanks their capsule chrome outright. REMOVE = (x0, y0, x1, y1, fill)
# screen-px rects, x1/y1 exclusive; fill 5 = the panel grey the capsules sit on, so a blanked
# capsule reads as bare panel. All three capsules span x116-225 (HIRA x116-151, KATA
# x152-187, A-Z x188-225). The A-Z capsule's rounded right edge reaches x225 (measured at
# y119 on the pass-103 f1015 capture), so x1=226 covers it without clipping the grid column
# (x226-235) or the permanent right border (x236-239), which stay byte-identical.
# Vertically the capsules occupy y112-125 (top bevel y112-113, face y114-124, bottom bevel
# y125); the OK button's top outline starts at y126, so y1=126 (exclusive) blanks the pills
# and stops short of the OK button. Pass 109 (playtest round 4): y1 was 128, overreaching
# 2px into the OK top and clipping the un-selected OK pill - the engine's highlight record
# redraws the top only when the cursor sits on it ("not fully rendered unless selected").
REMOVE = [(116, 112, 226, 126, 5)]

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


def face_span(rom, px2rom, ox: int, y: int, face: int):
    """The row's face run inside the capsule at `ox`: walk inward from both capsule ends to
    the first face pixel. None on a chrome rim row (no face pixel at all)."""
    row = [rom[px2rom[(ox + r, y)]] for r in range(PILL_W)]
    if face not in row:
        return None
    return ox + row.index(face), ox + PILL_W - 1 - row[::-1].index(face)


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
        ox = min(PILL_X, key=lambda o: abs(x0 - o))
        spans = {y: face_span(rom, px2rom, ox, y, face) for y in range(y0, y1)}
        for y, span in spans.items():
            if span is None:
                continue                                    # chrome rim row: nothing to clear
            for x in range(span[0], span[1] + 1):
                if rom[px2rom[(x, y)]] != face:
                    rom[px2rom[(x, y)]] = face   # clear the JP glyph, inside the face span only
        gw, gh = len(font["A"][0]), len(font["A"])
        if gw * len(word) > x1 - x0 or gh > y1 - y0:
            raise SystemExit(f"{word!r}: {gw * len(word)}x{gh} px does not fit the "
                             f"{x1 - x0}x{y1 - y0} px box declared for it")
        gx = x0 + plate_core.centre(x1 - x0, gw * len(word))
        gy = y0 + plate_core.centre(y1 - y0, gh)
        for li, letter in enumerate(word):
            for ry, row in enumerate(font[letter]):
                for rx, v in enumerate(row):
                    if v != "#":
                        continue
                    px, py = gx + li * gw + rx, gy + ry
                    span = spans[py]
                    if span is None:
                        raise SystemExit(f"{word!r}: no face pixel on ink row y{py} - re-measure")
                    lo, hi = span
                    if not lo <= px <= hi:
                        raise SystemExit(f"{word!r}: ink at ({px},{py}) falls on the capsule "
                                         f"chrome (face span {lo}-{hi}) - re-measure the box")
                    rom[px2rom[px, py]] = ink
        print(f"{word:<9} box {x1 - x0}x{y1 - y0} at ({x0},{y0}) -> "
              f"{gw * len(word)}x{gh} px at ({gx},{gy})", flush=True)
    # Ruling 23 / pass-100 bug 1 (extended pass-103): the mode capsules are not merely
    # label-blanked - the leftover empty capsule chrome must draw ZERO pixels. Blank all three
    # capsules' whole band to the panel grey so they blend into the panel: x116-225 (HIRA
    # x116-151 + KATA x152-187 + A-Z x188-225) x y112-125, fill index 5 (RGB 148). Runs after
    # the SPEC loop so it overwrites the kana label clears. The A-Z capsule's rounded right edge
    # reaches x225, so x1=226 covers it; the grid column (x226-235) and right border (x236-239)
    # are left byte-identical. x1/y1 are exclusive.
    if stage == "pills":
        for x0, y0, x1, y1, fill in REMOVE:
            for y in range(y0, y1):
                for x in range(x0, x1):
                    off = px2rom.get((x, y))
                    if off is not None:
                        rom[off] = fill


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
