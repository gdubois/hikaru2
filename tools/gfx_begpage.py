#!/usr/bin/env python3
"""gfx_begpage.py - repaint the 初心者設定 (beginner setup) page with English, in place.

The page (ring node F(118,132) on the match-setup ring, `tools/routes/beg_page.txt`) draws
every readable word the same way the ring does: baked 4 bpp chunky OBJ canvases (8x8 tiles,
32 B/tile, low nibble = left pixel, index 0 transparent = the metal-panel BG, ink ramp 1..7)
DMA'd verbatim into OBJ VRAM slots - no LZ77, no atlas, no glyph table. Canvas bases, tile
counts and screen boxes are pinned in docs/re/graphics.md, "Beginner setup page labels
(pass 46)". Same family of fix as tools/gfx_matchlabels.py (which paints the ring itself).

Tile order: inside one canvas the tiles run row-major over the OBJ cell, and a multi-canvas
word is stored right-to-left in ROM (rightmost word first), exactly as in the ring strips:

  ノーマル 0x4EDBD4 +0x500: ーマル x176 8x4 | ノ x160 2x4          (80x32)
  地合表示 0x4ED07C +0x200: 表示 x192 4x2 | 地合 x160 4x2          (64x16)
  待った   0x4EFC7C +0x300: った x174 4x2 | 待 x142 4x4           (64x32)
  初心者   0x4F27EC +0x380: 設定 x64 4x2 | 心者 x32 4x2 | 初 x0 4x4 (96x32)
  対局設定 0x4F0344 +0x500: 設定 x98 4x2 | 対局 x34 8x4            (96x32)

Each canvas holds nothing but its word, so the *whole* canvas is cleared to 0 (not just the
JP ink box: these strips have no other art inside the cell, and pass 42's half-cell leftovers
came from clearing less than the canvas) and the English is drawn with tools/shared/tools/gfx_font.py
capitals at the largest whole-number scale the cell takes, centred, body index 7 and a 1 px
outline at index 1 - the JP's own ink indices off every canvas here (7 is the body, 1 the
darkest entry; the on-screen colours come from OBJ palette bank 2 unchanged).

Wording is v0.3 + glossary.md (初心者設定 -> BEGINNER + SETUP, 無 -> NONE, 待った -> UNDO,
対局設定 -> GAME + SETUP, the same words gfx.match.padtitles paints in the ring centre).
The two 32 px columns the 5x7 set cannot hold - 警告 and the 16 px 有 value cell - take the
3 px set (gfx_font.FONT3, pitch 4), the fit the 16 px SELECT-bar tabs and 目半 -> KOMI use.
ヒント and 警告 are stacked kana in 32x64 columns; the English goes horizontally in the row
of the value cell beside them (docs/decisions.md). The page's Latin ON/OFF canvases were left
as drawn by pass 47; ruling 26 re-letters them in this cap family (body 7 / edge 1), because
the JP drew them in its own hand and they jar against the capitals beside them. objmap on the
JP frame pins every byte-identical copy: big ON 0x4F26EC (box (32,20)) with twin 0x4EAFEC;
big OFF 0x4F1F8C (box (0,58), 64x32); small OFF 0x4EF7A4 (box (176,100), the WARNING value)
with four more copies - two here (0x4F2BEC, padstone-table 0x7F0F68) and two on the ring/menu
(0x4EAEBC, 0x4EB2EC -> tools/gfx_matchlabels.py). 有 has a byte-identical copy at 0x7F18C8
inside the padstone table - both get the same canvas (the 置 rule; tools/objfind.py --dupes).

    python3 tools/gfx_begpage.py "rom/Hikaru no Go (Japan).gba" --tsv patches/gfx_begpage.tsv
    python3 tools/gfx_begpage.py "rom/Hikaru no Go (Japan).gba" --scratch work/gfx/p47/scratch.gba
    python3 tools/gfx_begpage.py "rom/Hikaru no Go (Japan).gba" --boxes   # JP ink boxes
"""
import argparse
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
from gfx_font import FONT3, GLYPHS # noqa: E402

TILE = 0x20
FILL = 0 # index 0: transparent, the metal-panel BG shows through
WHITE = 7 # kanji body on OBJ palette bank 2
OUTLINE = 1 # darkest ramp entry: the kanji edge

# (jp, offset, span, blocks, English lines[, font=5[, box the English sits in]]).
# blocks: (first tile, screen x, screen y, tiles wide, tiles high), row-major; the screen
# boxes come off the pass-46 OAM decode. box defaults to the whole canvas union.
RECORDS = (
    # 初心者設定 header, y4..19: BEGINNER runs across 初 + 心者 (both have tiles in that
    # band; the 32x32 初's lower half is blank in English), SETUP in its own cell.
    ("初心", 0x4F28EC, 0x300, [(0, 32, 4, 4, 2), (8, 0, 4, 4, 4)], ("BEGINNER",), 5,
     (0, 0, 63, 15)),
    ("設定", 0x4F27EC, 0x100, [(0, 64, 4, 4, 2)], ("SETUP",)),
    # body labels
    ("目算", 0x4F1E8C, 0x100, [(0, 63, 94, 4, 2)], ("COUNT",)),
    # ヒント is a vertical 32x64 column; the word sits in the value row (y99..114 ->
    # canvas rows 5..20) so the pair reads HINT NONE.
    ("ヒント", 0x4F0C2C, 0x400, [(0, 2, 94, 4, 8)], ("HINT",), 5, (0, 5, 31, 20)),
    ("無", 0x4F122C, 0x100, [(0, 27, 99, 4, 2)], ("NONE",)),
    # 警告: same, in the OFF value row (y100..115 -> rows 28..43); 7 letters will not fit
    # 32 px in 5x7, so the 3 px set.
    ("警告", 0x4EF3A4, 0x400, [(0, 208, 72, 4, 8)], ("WARNING",), 3, (0, 28, 31, 43)),
    ("ーマル", 0x4EDBD4, 0x500, [(0, 176, 2, 8, 4), (16, 160, 2, 2, 4)], ("NORMAL",)),
    ("表示", 0x4ED07C, 0x200, [(0, 192, 24, 4, 2), (8, 160, 24, 4, 2)], ("TERRITORY",)),
    # 待った: 待 is 32x32 but only った's band (y142..157 -> rows 16..31) is tiled in both.
    ("待", 0x4EFC7C, 0x300, [(0, 174, 142, 4, 2), (8, 142, 126, 4, 4)], ("UNDO",), 5,
     (0, 16, 63, 31)),
    ("有", 0x4EFBFC, 0x80, [(0, 210, 142, 2, 2)], ("YES",), 3),
    ("有 (copy)", 0x7F18C8, 0x80, [(0, 0, 0, 2, 2)], ("YES",), 3),
    # green breadcrumb under the ring: one run 0x4F0344+0x500, wording must agree with
    # gfx.match.padtitles (GAME + SETUP).
    ("対局", 0x4F0444, 0x400, [(0, 34, 126, 8, 4)], ("GAME",)),
    ("設定 (green)", 0x4F0344, 0x100, [(0, 98, 142, 4, 2)], ("SETUP",)),
    # ruling 26: the JP drew ON / OFF as Latin art in its own hand; re-lettered in this cap
    # family (body 7 / edge 1) so they match the COUNT / WARNING capitals. Every byte-identical
    # copy is written. Scale: big ON 32x16 and the small OFFs auto-pick scale 2 (fill the cell
    # like the JP footprint did); the 64x32 big OFF is pinned to scale 2 (ruling 26) via a
    # 14 px-tall box, centred in the value cell.
    ("ON", 0x4F26EC, 0x100, [(0, 32, 20, 4, 2)], ("ON",)),
    ("OFF", 0x4F1F8C, 0x400, [(0, 0, 58, 8, 4)], ("OFF",), 5, (0, 9, 63, 22)),
    ("OFF", 0x4EF7A4, 0x100, [(0, 176, 100, 4, 2)], ("OFF",)),
    ("OFF (copy)", 0x4F2BEC, 0x100, [(0, 0, 0, 4, 2)], ("OFF",)),
    ("OFF (copy)", 0x7F0F68, 0x100, [(0, 0, 0, 4, 2)], ("OFF",)),
)


def tile_xy(blocks):
    """Tile index in the canvas -> screen (x, y)."""
    m = {}
    for t, x, y, w, h in blocks:
        for k in range(w * h):
            m[t + k] = (x + 8 * (k % w), y + 8 * (k // w))
    return m


def canvas(rom, rec):
    """the canvas decoded to pixels: rows, and tile index -> canvas (x, y)."""
    pay, blocks = rec[1], rec[3]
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
    return cv, xy, ox, oy


def block(rom, rec):
    """span bytes: the canvas with its Japanese cleared and the English centred in it,
    body index 7 and a 1 px outline at index 1 (the JP's own ink indices)."""
    jp, pay, span, blocks, lines = rec[:5]
    glyphs, gw = (FONT3, 3) if len(rec) > 5 and rec[5] == 3 else (GLYPHS, 5)
    gh = len(next(iter(glyphs.values())))
    cv, xy, ox, oy = canvas(rom, rec)
    ex0, ey0, ex1, ey1 = rec[6] if len(rec) > 6 else (0, 0, len(cv[0]) - 1, len(cv) - 1)
    for row in cv: # word-only canvas: clear the whole cell, not just the ink box
        for c in range(len(row)):
            row[c] = FILL
    box_w, box_h = ex1 - ex0 + 1, ey1 - ey0 + 1
    # biggest whole-number scale whose lines fit the cell, 1 px spacing preferred
    gap = height = 0
    sy = 1
    for scale in (3, 2, 1):
        gap = next((g for g in (1, 0)
                    if all(len(t) * (gw * scale + g) - g <= box_w for t in lines)), None)
        if gap is None:
            continue
        # the 3 px set lives in 16 px-wide cells, so it stretches taller to fill them
        sy = scale if gw != 3 else max(scale, min(2 * scale, box_h // gh))
        height = len(lines) * gh * sy + (len(lines) - 1) * (sy + 1)
        if height <= box_h:
            break
    else:
        sys.exit("%s: %r does not fit the %dx%d cell" % (jp, lines, box_w, box_h))
    top0 = ey0 + (box_h - height) // 2
    body = set()
    for row, text in enumerate(lines):
        px = ex0 + (box_w - (len(text) * (gw * scale + gap) - gap)) // 2
        top = top0 + row * (gh * sy + sy + 1)
        for ch in text:
            if ch not in glyphs:
                sys.exit("no glyph %r in gfx_font" % ch)
            for r in range(gh):
                for c in range(gw):
                    if glyphs[ch][r][c] == "#":
                        for dy in range(sy):
                            for dx in range(scale):
                                body.add((px + c * scale + dx, top + r * sy + dy))
            px += gw * scale + gap
    for x, y in body:
        cv[y][x] = WHITE
    for x, y in body: # 1 px dark edge, dropped where the cell leaves no room
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                q = (x + dx, y + dy)
                if q in body or not (ex0 <= q[0] <= ex1 and ey0 <= q[1] <= ey1):
                    continue
                if cv[q[1]][q[0]] == FILL:
                    cv[q[1]][q[0]] = OUTLINE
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
    ap.add_argument("--boxes", action="store_true",
                    help="print each label's Japanese ink box off this ROM and stop")
    a = ap.parse_args()
    rom = bytearray(open(a.rom, "rb").read())
    if a.boxes:
        for rec in RECORDS:
            cv, _, _, _ = canvas(rom, rec)
            pts = [(c, r) for r, row in enumerate(cv) for c, v in enumerate(row) if v]
            print("%-12s %06X+0x%X ink (%d,%d,%d,%d) in %dx%d" % (
                rec[0], rec[1], rec[2], min(p[0] for p in pts), min(p[1] for p in pts),
                max(p[0] for p in pts), max(p[1] for p in pts), len(cv[0]), len(cv)))
        return
    rows = []
    for rec in RECORDS:
        off, span = rec[1], rec[2]
        old = bytes(rom[off:off + span])
        new = block(rom, rec)
        rows.append("%d\t%s\t%s" % (off, old.hex(), new.hex()))
        rom[off:off + span] = new
    if a.tsv:
        with open(a.tsv, "w", encoding="utf-8") as f:
            f.write("# rom_offset\told_hex\tnew_hex - 初心者設定 (beginner setup) page OBJ "
                    "canvases (English drawn in place, whole cell cleared). Regenerate from "
                    "the unstaged image, see the module docstring (tools/gfx_begpage.py)\n")
            f.write("\n".join(rows) + "\n")
        print("wrote %s (%d rows)" % (a.tsv, len(rows)))
    if a.scratch:
        open(a.scratch, "wb").write(rom)
        print("wrote %s (%s)" % (a.scratch, ", ".join(r[4][0] for r in RECORDS)))


if __name__ == "__main__":
    main()
