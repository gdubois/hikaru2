#!/usr/bin/env python3
"""gfx_bubbles.py - repaint the seven in-match speech-bubble sentences with English.

The bubble sentences are not composed from an atlas: each is a baked 4bpp tile
strip (HG\\x05\\x00 record, header = 0x10 + 8*chunks bytes) that the game copies
verbatim into OBJ VRAM slot 0x10880 and draws with the action bar's OBJ cells.
The records are the seven sentence slots of the action-menu table (word 3 of each
20-byte node at 0x2CDB30,0x2CDB48,...,0x2CDBB8; the eighth node, 0x4F5C7C, is the
bar frame and carries no text):

 node   JP sentence                                    record  payload  tiles
 0      1回 パスします                                  4F724C  4F7284   72
 1      投了します                                       4F7B84  4F7BB4   53
 2      対局を 中断します                                 4F8254  4F828C   72
 3      終局しても良いか 相手に確認します                    4F8B8C  4F8BB4  132
 4      前回の自分の手番を 打ち直すことができます              4F9C34  4F9C5C  160
 5      初心者設定を変更 することができます                 4FB05C  4FB084  132
 6      現在このメニューは 使うことができません                4FC104  4FC12C  160

Tile order inside a strip (measured per-tile with tools/mgba_sweep.py --step 0x20
--set 0xFF on tools/routes/match_tabs.txt - shots f15400/f18500/f19700/f20900/
f22100 - then pinned to screen pixels with the OBJ cells read out of the OAM dump
from tools/mgba_snap.py at the same frames): tiles run in row-major order inside
each OBJ cell, and the cells are laid right-to-left, biggest block first:

  72 tiles (12 x 6 cells of 8 px, canvas 96x48 at screen x63 y103):
      0-7  x127 y135 4x2 | 8-15 x95 y135 4x2 | 16-23 x63 y135 4x2
     24-31 x127 y103 4x2 | 32-39 x127 y119 4x2
     40-47 x63 y103 8x1 | 48-55 x63 y111 8x1 | 56-63 x63 y119 8x1 | 64-71 x63 y127 8x1
  53 tiles (the short 投了します bubble, canvas 96x40 at x63 y109):
      0 x118 y141 | 1-4 x86 y141 4x1 | 5-20 x127 y109 4x4
     21-44 x63 y109 8x3 | 45-47 x63 y133 3x1 | 48-52 x86 y141 5x1
  132 tiles (canvas 144x64 at x23 y103):
      0-3 x151 y119 2x2 | 4-67 x87 y103 8x8 | 68-131 x23 y103 8x8
  160 tiles (canvas 160x64 at x3 y103):
      0-31 x131 y103 4x8 | 32-95 x67 y103 8x8 | 96-159 x3 y103 8x8

Encoding is the same 4bpp chunky OBJ family as the bar words: 8x8 tiles, 8 B per
row, low nibble = left pixel. Here the bubble interior is index 15 (white), the
Japanese stroke is index 1, indices 2-8 are the baked antialiasing and 0 is
transparent (kept transparent, so the strips stay out of the bubble outline).
Inside the measured text box each strip is cleared to 15 and the English is drawn
with 5x7 capitals (tools/shared/tools/gfx_font.py) at pitch 6, left-aligned at the same margin as
the Japanese. Words follow glossary.md (PASS / PAUSE / RESIGN, "Beginner settings")
and keep Sai's plain polite register; nothing is abbreviated.

 python3 tools/gfx_bubbles.py ROM --tsv patches/gfx_bubbles.tsv
 python3 tools/gfx_bubbles.py ROM --scratch work/gfx/scratch_bubbles.gba
"""
import argparse
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
from gfx_font import GLYPHS  # noqa: E402

TILE = 0x20
FILL = 15  # bubble interior
INK = 1    # stroke

# blocks: (first tile, screen x, screen y, tiles wide, tiles high), tiles row-major
B72 = [(0, 127, 135, 4, 2), (8, 95, 135, 4, 2), (16, 63, 135, 4, 2), (24, 127, 103, 4, 2),
       (32, 127, 119, 4, 2), (40, 63, 103, 8, 1), (48, 63, 111, 8, 1), (56, 63, 119, 8, 1),
       (64, 63, 127, 8, 1)]
B53 = [(0, 118, 141, 1, 1), (1, 86, 141, 4, 1), (5, 127, 109, 4, 4), (21, 63, 109, 8, 3),
       (45, 63, 133, 3, 1), (48, 86, 141, 5, 1)]
B132 = [(0, 151, 119, 2, 2), (4, 87, 103, 8, 8), (68, 23, 103, 8, 8)]
B160 = [(0, 131, 103, 4, 8), (32, 67, 103, 8, 8), (96, 3, 103, 8, 8)]

# (JP, payload, span, blocks, erase box, line tops, English lines).
# The erase box is the largest rectangle around the Japanese ink (found by 8-connected
# components of index <= 6 that do not touch the canvas edge) that contains no bubble
# frame pixels. The English is centred in that box - horizontally per line, and the
# block vertically, at the Japanese line rhythm (the gap between its line tops).
RECORDS = (
    ("1回 パスします", 0x4F7284, 0x900, B72, (10, 8, 74, 34), (11, 25),
     ("I WILL PASS", "THIS TURN.")),
    ("投了します", 0x4F7BB4, 0x6A0, B53, (3, 10, 82, 22), (13,),
     ("I RESIGN.",)),
    ("対局を 中断します", 0x4F828C, 0x900, B72, (8, 10, 76, 36), (13, 27),
     ("PAUSING THE", "GAME.")),
    ("終局しても良いか 相手に確認します", 0x4F8BB4, 0x1080, B132, (6, 9, 119, 35),
     (12, 26), ("I WILL CONFIRM WITH", "YOUR OPPONENT.")),
    ("前回の自分の手番を 打ち直すことができます", 0x4F9C5C, 0x1400, B160, (5, 9, 142, 35),
     (12, 26), ("YOU CAN TAKE BACK", "YOUR LAST MOVE.")),
    ("初心者設定を変更 することができます", 0x4FB084, 0x1080, B132, (6, 9, 119, 35),
     (12, 26), ("YOU CAN CHANGE THE", "BEGINNER SETTINGS.")),
    ("現在このメニューは 使うことができません", 0x4FC12C, 0x1400, B160, (5, 10, 131, 36),
     (13, 27), ("THIS MENU CANNOT BE", "USED RIGHT NOW.")),
)


def tile_xy(blocks):
    """Tile index in the strip -> screen (x, y)."""
    m = {}
    for t, x, y, w, h in blocks:
        for k in range(w * h):
            m[t + k] = (x + 8 * (k % w), y + 8 * (k // w))
    return m


def block(rom, rec, ink=INK, fill=FILL):
    """span bytes: the strip with its Japanese text box cleared and the English drawn."""
    jp, pay, span, blocks, (x0, y0, x1, y1), tops, lines = rec
    xy = tile_xy(blocks)
    ox = min(x for x, _ in xy.values())
    oy = min(y for _, y in xy.values())
    w = max(x for x, _ in xy.values()) - ox + 8
    h = max(y for _, y in xy.values()) - oy + 8
    cv = [[0] * w for _ in range(h)]
    for t, (x, y) in xy.items():
        tile = rom[pay + t * TILE:pay + t * TILE + TILE]
        for r in range(8):
            for c in range(8):
                cv[y - oy + r][x - ox + c] = (tile[r * 4 + (c >> 1)] >> ((c & 1) * 4)) & 15
    for r in range(y0, y1 + 1):  # erase; index 0 stays transparent
        for c in range(x0, x1 + 1):
            if cv[r][c]:
                cv[r][c] = fill
    gap = tops[1] - tops[0] if len(tops) > 1 else 14
    block_h = 7 + gap * (len(lines) - 1)
    top0 = y0 + (y1 - y0 + 1 - block_h) // 2
    for row, text in enumerate(lines):
        px = x0 + (x1 - x0 + 1 - (6 * len(text) - 1)) // 2
        if px < x0:
            sys.exit("line %r does not fit the text box" % text)
        top = top0 + row * gap
        for ch in text:
            if ch not in GLYPHS:
                sys.exit("no glyph %r in gfx_font" % ch)
            for r, bitmap in enumerate(GLYPHS[ch]):
                for c, bit in enumerate(bitmap):
                    if bit == "#":
                        cv[top + r][px + c] = ink
            px += 6
    out = bytearray(rom[pay:pay + span])
    for t, (x, y) in xy.items():
        for r in range(8):
            for c in range(8):
                v = cv[y - oy + r][x - ox + c]
                j = t * TILE + r * 4 + (c >> 1)
                out[j] = (out[j] & (0x0F if c & 1 else 0xF0)) | (v << ((c & 1) * 4))
    return bytes(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--tsv")
    ap.add_argument("--scratch")
    ap.add_argument("--ink", type=int, default=INK)
    a = ap.parse_args()
    rom = bytearray(open(a.rom, "rb").read())
    rows = []
    for rec in RECORDS:
        off, span = rec[1], rec[2]
        old = bytes(rom[off:off + span])
        new = block(rom, rec, a.ink)
        rows.append("%d\t%s\t%s" % (off, old.hex(), new.hex()))
        rom[off:off + span] = new
    if a.tsv:
        with open(a.tsv, "w", encoding="utf-8") as f:
            f.write("# rom_offset\told_hex\tnew_hex - seven in-match bubble strips, "
                    "5x7 capitals (tools/gfx_bubbles.py)\n")
            f.write("\n".join(rows) + "\n")
        print("wrote %s (%d rows)" % (a.tsv, len(rows)))
    if a.scratch:
        open(a.scratch, "wb").write(rom)
        print("wrote %s (%s)" % (a.scratch, ", ".join(r[7][0] for r in RECORDS)))


if __name__ == "__main__":
    main()
