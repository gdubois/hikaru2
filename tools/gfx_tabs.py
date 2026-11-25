#!/usr/bin/env python3
"""Repaint the six in-match tab labels (16x16 px each) with English lettering.

The game copies each label's 0x80 ROM block into four 8x8 OBJ tiles with a
four-byte skew, so the displayed cell is ROM[base-4, base+0x7C) read as 32
four-byte rows (low nibble = left pixel): 8 rows of the top-left quadrant, 8
top-right, 8 bottom-left, 8 bottom-right. Proved with single-pixel probes
(mgba_sweep.py --step 4 --set 0x0F on the JP ROM at the freeplay screen):
ROM 0x4F5AFC -> (93,26), +4 -> (93,27) ... 0x4F5B18 -> (93,33),
0x4F5B1C -> (101,26) ... 0x4F5B3C -> (93,34).

In these OBJ tiles index 0 is transparent (the strip's plate is drawn by the BG
layer), 7 is the JP plate/label colour, 1-6 the dithered kanji strokes. English
caps (3x6, gfx_font.FONT3) are drawn solid 7 on a transparent canvas.

    python3 tools/gfx_tabs.py ROM out.tsv|out.gba

Regenerating patches/gfx_tabs.tsv: run this on a build made **without** the tab
stage (drop `patches/gfx_tabs.tsv` from build.py's stage list, build, generate,
restore) - against an already-painted build it finds nothing to change.
"""
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
sys.path.insert(0, __file__.rsplit("/", 1)[0] + "/shared/tools")
from gfx_font import FONT3

# ROM block base, words top/bottom (decisions.md ruling 10: full words, stacked)
LABELS = [
    (0x4F5C00, "PASS", None),   # パス
    (0x4F5B80, "END", "GAME"),  # 終局
    (0x4F5B00, "GIVE", "UP"),   # 投了
    (0x4F5A80, "PA", "USE"),    # 中断
    (0x4F5A00, "UN", "DO"),     # 待った
    (0x4F5980, "SET", "UP"),    # 初手
]
PITCH, GW, ROWS = 4, 3, 6     # 3 px caps at 4 px pitch -> 4 letters in 16 px
LINES = {1: [5], 2: [2, 9]}    # top row of the line(s) inside the 16 px cell
INK = 7                        # opaque label colour used by the JP art
SKEW = -4                      # ROM byte of displayed pixel (0,0) of the cell

def canvas(top, bot):
    px = [[0] * 16 for _ in range(16)]
    lines = [top] + ([bot] if bot else [])
    for w, y in zip(lines, LINES[len(lines)]):
        x0 = (16 - ((len(w) - 1) * PITCH + GW)) // 2
        for i, ch in enumerate(w):
            g = FONT3[ch]
            for gy in range(ROWS):
                for gx in range(GW):
                    if g[gy][gx] == "#":
                        px[y + gy][x0 + i * PITCH + gx] = INK
    return px


def main():
    rom = bytearray(open(sys.argv[1], "rb").read())
    out_path = sys.argv[2]
    orig, last = {}, {}

    for base, top, bot in LABELS:
        px = canvas(top, bot)
        for q in range(4):                      # TL, TR, BL, BR
            for ry in range(8):
                row = px[(q // 2) * 8 + ry][(q % 2) * 8:(q % 2) * 8 + 8]
                for c in range(4):
                    off = base + SKEW + q * 0x20 + ry * 4 + c
                    val = row[c * 2] | (row[c * 2 + 1] << 4)
                    orig.setdefault(off, rom[off])
                    rom[off] = val
                    last[off] = val
        print("%s words=%s" % (hex(base), [w for w in (top, bot) if w]))

    merged = []
    for o in sorted(orig):
        if orig[o] == last[o]:
            continue
        if merged and o == merged[-1][-1] + 1:
            merged[-1].append(o)
        else:
            merged.append([o])
    if out_path.endswith(".tsv"):
        with open(out_path, "w", encoding="ascii") as f:
            f.write("# rom_offset\told_hex\tnew_hex\n")
            for r in merged:
                f.write("%d\t%s\t%s\n" % (
                    r[0],
                    "".join("%02X" % orig[a] for a in r),
                    "".join("%02X" % last[a] for a in r)))
    else:
        open(out_path, "wb").write(rom)
    print("%d bytes in %d runs -> %s"
          % (sum(map(len, merged)), len(merged), out_path))


if __name__ == "__main__":
    main()
