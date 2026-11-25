#!/usr/bin/env python3
"""gfx_hg05plate.py - repaint the OBJ glyphs an HG02+HG05 label pair streams into VRAM.

The in-match action menu's ten buttons are not BG tiles and not one HG04 atlas: they
are **HG02+HG05 OBJ label runs** (docs/re/graphics.md §HG02+HG05 label pairs). One
pair, `0xB736CC`, holds all ten bar labels as 18 OBJ sprites whose tile bytes live in
the HG05 payload at `0xB73B8C`+... . The text OBJ tiles are copied verbatim ROM->VRAM,
so editing the HG05 bytes repaints the label in BOTH the normal and highlighted states
(pinned 2026-11-25: the tile bytes at OBJ tile 0x27c / 0x28a are identical at the JP
f6300 highlight frame and the f6600 normal frame). No tile is duplicated per state.

Pipeline (the pass-15 house method for every HG02+HG05 plate):
  HG05 run -> decode each item's 4bpp tiles (tools/atlas_codec) -> blank the glyph box
  to OBJ-transparent (index 0) -> typeset the English word with the house cap font
  (tools/gfx_font) -> re-encode, writing ink with that bar's own modal JP ink index.
  Same item, same tile count: the swap is in-place, byte-for-byte, so the OBJ size and
  the palette indices never move and no colour can shift.

Item geometry comes from the tile count (every bar family painted so far stacks 8px tiles
to height 16 - two rows - except single-tile sprites = 8x8). Left-to-right item order is
the `SPEC` table below, keyed by pair (HG02's own x/y are group-relative and do NOT match
the composed screen boxes, so order is declared here, not derived). Pass 15 did the
in-match SELECT menu; pass 19 added the main-menu mode bars, the mode-entry bars, the
management submenu bars and the options bars.

    python3 tools/gfx_hg05plate.py ROM --pair 0xB736CC --out SCRATCH.GBA [--tsv STAGE.tsv]
    python3 tools/gfx_hg05plate.py ROM --pair 0xF71B30 --pair 0xF717E0 --tsv STAGE.tsv
    python3 tools/gfx_hg05plate.py ROM --pair 0xB736CC --preview PNG
"""
from __future__ import annotations

import argparse
import collections
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
import atlas_codec
import gfx_font
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hg05

# One entry per label pair: English word -> on-screen left-to-right HG05 item indices.
# Indices are into the pair's item list (hg05 order). The bar's canvas = the item
# widths summed in this order (they are contiguous on screen).
SPEC = {
    0xB736CC: {                     # freeplay_menu f6300: the ten SELECT-menu bars
        "End game":  [9, 8, 7],      # 終局確認
        "Resign":    [6],            # 投了
        "Pass":      [5],            # パス
        "Pause":     [4],            # 中断
        "Options":   [1, 0],         # オプション (item 1 = left OBJ, item 0 = right)
        "Undo":      [12, 11],       # 待った
        "Review":    [10],           # 検討
        "Hint":      [17, 16],       # ヒント (item 16 = 8x8 trailing kana, blanked)
        "Score":     [15, 14, 13],   # 地合分析
        "Support":   [3, 2],         # サポート
    },
    # pass 19 - main menu f2100: the four mode bars (96 px canvas; 0xf71140 is also the
    # management submenu's title bar, so it reads MANAGEMENT in both places)
    0xF71B30: {"Campaign":   [2, 1, 0]},    # キャンペーンモード
    0xF717E0: {"Free game":  [2, 1, 0]},    # フリー対局モード (style guide: フリー対局 = FREE GAME)
    0xF71490: {"Survival":   [2, 1, 0]},    # サーバイバルモード
    0xF71140: {"Management": [2, 1, 0]},    # マネージメントモード
    # pass 19 - mode entry f2200 (72 px canvas): 0x8692d0/0x869560 are shared by all three
    # entries, 0x8697f0 is only フリー対局's third bar
    0x8692D0: {"New game":   [2, 1, 0]},    # ニューゲーム
    0x869560: {"Load":       [2, 1, 0]},    # ロード
    0x8697F0: {"Link game":  [2, 1, 0]},    # 通信対局 (style guide: 通信対局 = LINK GAME)
    # pass 19 - management submenu f2100 (80 px for 碁石コレクション, 64 px for the rest)
    0xF72300: {"Collection": [2, 1, 0]},    # 碁石コレクション (STONE COLLECTION needs 95 px)
    0xF71E80: {"Records":    [1, 0]},       # 成績管理
    0xF720C0: {"Games":      [1, 0]},       # 棋譜管理 (glossary 棋譜 = GAMES, avoids REPLAY)
    0xF725D0: {"Options":    [1, 0]},       # オプション
    # pass 19 - options screen f2550 (48 / 96 / 56 px canvases)
    0xEE219C: {"Rename":     [1, 0]},       # 名前変更 (glossary: RENAME)
    0xEE235C: {"Erase data": [2, 1, 0]},    # バックアップ初期化 (glossary: ERASE DATA)
    0xEE26AC: {"Key setup":  [2, 1, 0]},    # キー配置
}
# cap fonts tried widest-first; the first that fits the bar canvas wins
FONTS = [gfx_font.GLYPHS, gfx_font.FONT4, gfx_font.FONT3]


def item_dims(n_tiles: int) -> tuple[int, int]:
    """(w, h) px for an OBJ of n_tiles 4bpp tiles in this bar family."""
    if n_tiles <= 1:
        return (8, 8)
    return (n_tiles * 4, 16)


def modal_ink(rom: bytes, runs) -> int:
    """The most-used non-transparent palette index of a bar's JP tiles."""
    c = collections.Counter()
    for off, blen in runs:
        for i in range(blen // 32):
            for row in atlas_codec.dec(rom[off + i * 32:off + i * 32 + 32]):
                for v in row:
                    if v:
                        c[v] += 1
    return c.most_common(1)[0][0]


def typeset(word: str, avail_w: int):
    """(grid[rows][cols], w, h, font) for the widest cap font that fits avail_w."""
    for font in FONTS:
        gh = len(font["A"])
        gw = len(font["A"][0])
        pitch = gw + 1
        need = len(word) * pitch - 1
        if need <= avail_w:
            cols = need
            grid = [[0] * cols for _ in range(gh)]
            x = 0
            for ch in word.upper():
                g = font.get(ch, font[" "])
                for gy in range(gh):
                    for gx in range(gw):
                        if g[gy][gx] == "#":
                            grid[gy][x + gx] = 1
                x += pitch
            return grid, cols, gh
    return None  # nothing fits


def repaint(rom: bytearray, pair: int, out=None) -> tuple[list, dict]:
    """Paint SPEC's words over the pair's items in `rom` (a bytearray, in place)."""
    labels, runs, _, data_off = hg05.parse(bytes(rom), pair)
    runs = [(data_off + o, ln) for o, ln in runs]
    changed: dict[int, int] = {}
    for word, idxs in SPEC[pair].items():
        bar_runs = [runs[i] for i in idxs]
        ink = modal_ink(bytes(rom), bar_runs)
        dims = [item_dims(r[1] // 32) for r in bar_runs]
        # canvas = items in SPEC order; blank any 8x8 tail sprite to transparent
        main = [k for k, (w, h) in enumerate(dims) if h == 16]
        canvas_w = sum(dims[k][0] for k in main)
        grid, gw, gh = typeset(word, canvas_w)
        if grid is None:
            raise SystemExit(f"'{word}' does not fit {canvas_w}px in bar {idxs}")
        ox = (canvas_w - gw) // 2           # centre the word in the canvas
        oy = (16 - gh) // 2
        cx = 0
        for k in range(len(idxs)):
            off, blen = runs[idxs[k]]
            w, h = dims[k]
            # this item's window inside the canvas
            for t in range(blen // 32):
                # 4bpp tiles are row-major: 2 tiles wide x h/8 tall
                tx, ty = (t % (w // 8)), (t // (w // 8))
                tile = [[0] * 8 for _ in range(8)]
                for py in range(8):
                    for px in range(8):
                        sx = cx + tx * 8 + px          # canvas x
                        sy = ty * 8 + py               # canvas y
                        wx = sx - ox; wy = sy - oy     # word-local
                        if 0 <= wx < gw and 0 <= wy < gh and grid[wy][wx]:
                            tile[py][px] = ink
                atlas = atlas_codec.enc(tile)
                for b in range(32):
                    changed[off + t * 32 + b] = atlas[b]
            cx += w
    for a, v in changed.items():
        rom[a] = v
    return runs, changed


def main() -> int:
    ap = argparse.ArgumentParser(prog="gfx_hg05plate", description=__doc__.splitlines()[0])
    ap.add_argument("rom")
    ap.add_argument("--pair", type=lambda x: int(x, 0), action="append", required=True)
    ap.add_argument("--out")
    ap.add_argument("--tsv")
    ap.add_argument("--preview")
    a = ap.parse_args()
    import numpy as np
    from PIL import Image
    rom = bytearray(open(a.rom, "rb").read())
    orig = bytes(rom)
    changed: dict[int, int] = {}
    for pair in a.pair:
        _, ch = repaint(rom, pair)
        changed.update(ch)
    print(f"{len(changed)} bytes changed (HG05 pairs "
          f"{', '.join(f'{p:#x}' for p in a.pair)})")
    if changed:
        runs = []
        for off in sorted(changed):
            runs.append([off, 1, bytearray(orig[off:off + 1]), bytearray([changed[off]])])
        merged = []
        for off, ln, ob, nb in runs:
            if merged and merged[-1][0] + merged[-1][1] == off:
                merged[-1][1] += 1; merged[-1][2] += ob; merged[-1][3] += nb
            else:
                merged.append([off, ln, ob, nb])
        print(f"-> {len(merged)} runs, {sum(m[1] for m in merged)} bytes")
    if a.tsv:
        with open(a.tsv, "w", encoding="ascii") as f:
            f.write("# gfx_hg05plate HG02+HG05 label bars -> English (tools/gfx_hg05plate.py)\n")
            for pair in a.pair:
                for word, idxs in SPEC[pair].items():
                    f.write(f"#   pair {pair:06X} items {' '.join(map(str, idxs))} -> {word}\n")
            for off, ln, ob, nb in merged:
                f.write(f"{off}\t{ob.hex()}\t{nb.hex()}\n")
        print("tsv", a.tsv)
    if a.out:
        open(a.out, "wb").write(rom)
        print("wrote", a.out)
    if a.preview:
        img = Image.new("RGB", (300, 16 * sum(len(SPEC[p]) for p in a.pair)), (40, 40, 40))
        y = 0
        for pair in a.pair:
            labels, runs, _, do = hg05.parse(bytes(rom), pair)
            for word, idxs in SPEC[pair].items():
                cx = 0
                for i in idxs:
                    off = do + runs[i][0]; n = runs[i][1] // 32
                    w, h = item_dims(n)
                    for t in range(n):
                        tx, ty = t % (w // 8), t // (w // 8)
                        for py, row in enumerate(atlas_codec.dec(rom[off + t * 32:off + t * 32 + 32])):
                            for px, v in enumerate(row):
                                if v:
                                    img.putpixel((cx + tx * 8 + px, y + ty * 8 + py), (230, 210, 40))
                    cx += w
                y += 16
        img.save(a.preview)
        print("preview", a.preview)
    return 0


if __name__ == "__main__":
    sys.exit(main())
