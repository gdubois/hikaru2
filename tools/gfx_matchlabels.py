#!/usr/bin/env python3
"""gfx_matchlabels.py - repaint the 対局設定 (match setup) and 通信設定 (link-cable)
labels with English, in place.

Both screens draw every readable word with OBJ tiles: baked 4 bpp chunky strips
(8x8 tiles, 32 B/tile, low nibble = left pixel, index 0 transparent, ink ramp
1..7) DMA'd verbatim into OBJ VRAM slots - no LZ77, no atlas, no glyph table
(`docs/re/multiplayer.md`, pass 19: per-label bases, screen boxes and tile grids,
all swept with tools/mgba_sweep.py --step 0x20 --set 0xFF on the two routes).
So each label repaints at equal tile count in place, same family of fix as the
bar words (tools/gfx_barwords.py) and the bubble sentences (tools/gfx_bubbles.py).

Tile order (swept per 0x20 window, pinned to screen pixels with the OAM decode):
inside one label the tiles run row-major over the OBJ cell, and a multi-cell run
is stored right-to-left (biggest/last word first) exactly as in the bar-word
strips. Two labels are single canvas grids; two are right-to-left cell chains:

  置き石   0x4E9434 +0x180: 石 x188 2x2 | き x172 2x2 | 置 x156 2x2   (48x16)
  自宅へ戻る 0x4F36FC +0x280: る x84 2x2 | へ戻 x52 4x2 | 自宅 x20 4x2 (80x16)
  手合割設定 0x4EB8D4 +0x200: 割設 x111 4x2 | 手合 x79 4x2     (64x16)

The rest are one row-major grid (4x2 = 32x16, 4x8 = 32x64, 8x4 = 64x32,
4x4 = 32x32, 2x4 = 16x32). Two grids are not what the pass-19 table says - the
OAM attr bits under-report non-square entries, so the grids here come from the
sweeps: 開始 is 8x4 (its JP ink runs y64..93, one row of tiles below the box the
table printed), and 九路盤 is two OBJ cells, the value glyph 九 at (175,2) 4x4
and the fixed half 路/盤 at (207,0) 4x8.

Every one of these canvases holds nothing but the word: index 0 is transparent
(the metal-panel BG shows through) and indices 1..7 are the outline-to-fill ramp -
7 is the kanji body (white on the menu bank, yellow on the two centre buttons) and
1 the darkest entry ((33,33,33) grey on the menus, orange on the buttons) that
edges it; a pixel bar of indices 1..7 driven through the live OBJ entry gives those
colours on screen. So the whole Japanese ink box is cleared to 0 and the English is
drawn with 5x7 capitals (tools/shared/tools/gfx_font.py) at the largest whole-number scale the cell
takes, centred in the cell (the JP ink box is only the fallback), body index 7 and a
1 px outline at index 1 - the kanji colours, the same treatment as the OFF/ON art
the ROM already draws in Latin.

Words follow v0.3 (`hikago.xml`: 9x9, board, komi, handicap, beginner, game, black,
None) and glossary.md; 演出 and 通信設定 have no v0.3 wording. House rule (Main,
pass 23): a word is never broken mid-word - one word per cell, or one run across
cells that touch, or a split only at a real word boundary. So 九路盤 -> "9"+"BOARD" (the
value cells carry bare digits, the JP digit split - see the 三/十 records),
初心者設定 -> "BEGINNER" across the 初心 band (the 32x32 cell's bottom row and the
16x16 cell beside it, one contiguous run at 0x4E96DC +0x300) plus "SETUP" in its own
cell, and 目半's 16 px column takes "KOMI" in the 3 px set (gfx_font.FONT3, pitch 4 =
15 px - the same fit the 16 px SELECT-bar tabs use). 演出 is a ON/OFF toggle in a
30 px cell: "EFFECTS" is 41 px, so it takes Main's short word "FX". 手合割設定 is the handicap
pad's title: three cells, 32+32+16, and the 16 px 定 cell holds no English (see the record note),
so the phrase "HANDICAP SETUP" - glossary 設定 -> SETUP, decisions.md ruling 19 - is one run in the
contiguous 64 px band. 一 has no row of its own word: it is the handicap digit family's missing
value, lettered "1" to match its 二..九 siblings (unverifiable on screen - see its record note).
The 8 px 「Rank」 plate letters and the link menu's cyan dialog + name-plate kana are runtime
text, not tile art - they get no row (docs/re/multiplayer.md, "Painted (pass 23)"). The menu/
ring ON / OFF value canvases ARE tile art and get rows under ruling 26: they were left as drawn
by pass 23 ("Latin already") but the JP drew them in its own hand, so they re-letter in the 7/1
family beside AUTO / SETUP (the ring centre is always the current value, so they show on screen).

ROM is the image before this stage. The stage is wired into build.py, so undo it
first: tools/gfx_unstage.py "build/Hikaru no Go (English).gba" --tsv
patches/gfx_matchlabels.tsv --out work/gfx/p23/prestage.gba
 python3 tools/gfx_matchlabels.py work/gfx/p23/prestage.gba --tsv patches/gfx_matchlabels.tsv
 python3 tools/gfx_matchlabels.py work/gfx/p23/prestage.gba --scratch work/gfx/p23/scratch.gba
 python3 tools/gfx_matchlabels.py work/gfx/p23/prestage.gba --boxes  # JP ink boxes
"""
import argparse
import os
import struct
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
from gfx_font import FONT3, GLYPHS  # noqa: E402

TILE = 0x20
FILL = 0      # index 0: transparent, the BG panel shows through
WHITE = 7     # kanji body: white on the menu bank, yellow on the two buttons
OUTLINE = 1   # darkest ramp entry: the kanji edge (grey menus / orange buttons)

# (JP, payload, span, blocks, JP ink box (x0,y0,x1,y1 in canvas px),
#  JP line tops, English lines). Box and tops come off the decoded canvas
#  (--boxes): a strip is only its word, so the box is the bbox of every ink pixel.
# blocks: (first tile, screen x, screen y, tiles wide, tiles high), row-major.
RECORDS = (
    # --- 対局設定 (match setup), f11200, tools/routes/match_setup.txt ---
    ("自動", 0x4EB1EC, 0x100, [(0, 2, 4, 4, 2)], (1, 0, 31, 15), (0,),
     ("AUTO",)),
    ("設定", 0x4EB0EC, 0x100, [(0, 34, 4, 4, 2)], (0, 0, 28, 15), (0,),
     ("SETUP",)),
    ("演出", 0x4EAABC, 0x400, [(0, 0, 26, 4, 8)], (1, 1, 30, 58), (1, 31),
     ("FX",)),
    # 九路盤 is two OBJ cells: the value half (九) above and the fixed half 路盤/BOARD
    # below at 0x4E6634. The value is a kanji digit pair - see 三/十 under it.
    ("九", 0x4E6A74, 0x200, [(0, 175, 2, 4, 4)], (2, 2, 30, 29), (2,),
     ("9",), 5, (0, 0, 14, 31)),
    # 盤面選択 (the board-size setting) shows its value as a tens + units pair, each one
    # 0x200 block cut from the family chained at 0x4E6A74: 九 | blank | 三 | 十. The game
    # DMA's a pair into OBJ VRAM: 0x10600 feeds the tens cell (143,2), 0x10400 the units
    # cell (175,2). 9x9 = blank+九, 13x13 = 十+三, 19x19 = 十+九 - cold shots on
    # tools/routes/match_setup.txt at f11200 / f14080 / f15340 (docs/re/graphics.md).
    # So 十九 owns no cell: it shares its tens block with 十三 and its units block with 九.
    # That makes "9X9"/"13X13"/"19X19" impossible - the 9x9 and 19x19 plates end in the same
    # art, and 9X9 is not a suffix of 19X19 - so the cells carry bare digits the way the
    # Japanese does (九 / 十三 / 十九): 九 "9", its tens cell left blank, 十 "1", 三 "3",
    # reading 9 / 13 / 19 over BOARD. The digits hug the cell boundary so the pairs are tight.
    ("三", 0x4E6E74, 0x200, [(0, 175, 2, 4, 4)], (1, 3, 29, 27), (3,),
     ("3",), 5, (0, 0, 14, 31)),
    ("十", 0x4E7074, 0x200, [(0, 143, 2, 4, 4)], (1, 1, 29, 29), (1,),
     ("1",), 5, (15, 0, 29, 31)),
    ("路盤", 0x4E6634, 0x400, [(0, 207, 0, 4, 8)], (1, 3, 30, 59), (3,),
     ("BOARD",)),
    ("黒番", 0x4E729C, 0x400, [(0, 192, 62, 4, 8)], (2, 2, 30, 62), (2, 34),
     ("BLACK",)),
    # The 手番 (colour) submenu commits either 黒番 (above) or 白番: the same 64x32
    # plate cell (192,62) then DMAs the sibling canvas 0x4E769C (the chain on
    # tools/routes/match_values.txt at color_conf f25880 lists 0x4E769C..0x4E7A7C).
    ("白番", 0x4E769C, 0x400, [(0, 192, 62, 4, 8)], (2, 2, 30, 62), (2, 34),
     ("WHITE",)),
    ("五", 0x4EA474, 0x200, [(0, 24, 92, 4, 4)], (1, 3, 31, 28), (3,),
     ("5.5",)),
    # The komi ring value cell (24,92) 32x32 carries one canvas per committed digit
    # (docs/re/graphics.md pass 43 table); each JP digit names the pad's half-point step,
    # so the English is the same X.5 the painted 五 above already says. Same enbox so the
    # family renders identically.
    ("七", 0x4E9AF4, 0x200, [(0, 24, 92, 4, 4)], (2, 3, 30, 28), (3,),
     ("7.5",), 5, (1, 3, 31, 28)),
    ("六", 0x4E9DF4, 0x200, [(0, 24, 92, 4, 4)], (2, 3, 29, 29), (3,),
     ("6.5",), 5, (1, 3, 31, 28)),
    ("三", 0x4E9FF4, 0x200, [(0, 24, 92, 4, 4)], (1, 4, 29, 28), (3,),
     ("3.5",), 5, (1, 3, 31, 28)),
    ("四", 0x4EA274, 0x200, [(0, 24, 92, 4, 4)], (3, 4, 30, 28), (3,),
     ("4.5",), 5, (1, 3, 31, 28)),
    # 逆 = "reverse": the ring puts this 16x16 marker at (8,106), left of the digit and
    # mid-height, so the English pair reads "-3.5" (docs/decisions.md pass 45).
    ("逆", 0x4E9A74, 0x80, [(0, 8, 106, 2, 2)], (0, 0, 15, 15), (0,),
     ("-"), 5, (5, 0, 15, 15)),
    ("目半", 0x4E9CF4, 0x100, [(0, 56, 108, 2, 4)], (0, 0, 15, 31), (0, 16),
     ("KOMI",), 3),
    # komi 無 (no komi): the ring shows the label canvas 0x4EA894 (16x32 at (24,91)) next
    # to the value canvas 0x4EA694 (32x32 at (40,107)) = "KOMI NONE", the same shape as the
    # handicap pad label + its painted NONE.
    ("無", 0x4EA694, 0x200, [(0, 40, 107, 4, 4)], (1, 0, 29, 28), (2,), ("NONE",)),
    ("コミ", 0x4EA894, 0x100, [(0, 24, 91, 2, 4)], (1, 1, 14, 29), (0, 16),
     ("KOMI",), 3),
    ("初心者", 0x4E96DC, 0x300, [(0, 34, 142, 4, 2), (8, 2, 126, 4, 4)],
     (2, 2, 62, 31), (16,), ("BEGINNER",), 5, (2, 16, 62, 31)),
    ("設定", 0x4E95DC, 0x100, [(0, 66, 142, 4, 2)], (0, 0, 31, 15), (0,),
     ("SETUP",)),
    ("置き石", 0x4E9434, 0x180,
     [(0, 188, 142, 2, 2), (4, 172, 142, 2, 2), (8, 156, 142, 2, 2)],
     (0, 0, 47, 15), (0,), ("HANDICAP",)),
    ("無", 0x4E9234, 0x200, [(0, 204, 126, 4, 4)], (1, 2, 29, 30), (2,),
     ("NONE",)),
    # The handicap ring value cell (172,126) 32x32 = one canvas per committed number,
    # followed by the 32x16 tail the ring paints right of it: 子 at (204,142) and 置 at
    # (220,142), stored right-to-left (置 first) like the bar-word strips. 九's own canvas
    # 0x4EC60C is the board pad's entry, not this cell, so all eight numbers are here.
    # 置's byte-identical twin 0x4E9534 is the 置き石 pad label's own cell (inside the
    # painted 0x4E9434+0x180 span above) - objmap on the staged ROM proves the pad reads
    # that copy, so only 0x4E8104 needs painting.
    ("二", 0x4E8204, 0x200, [(0, 172, 126, 4, 4)], (1, 9, 29, 30), (3,), ("2",)),
    ("三", 0x4E8404, 0x200, [(0, 172, 126, 4, 4)], (2, 6, 30, 30), (3,), ("3",)),
    ("四", 0x4E8604, 0x200, [(0, 172, 126, 4, 4)], (3, 7, 30, 31), (3,), ("4",)),
    ("五", 0x4E8804, 0x200, [(0, 172, 126, 4, 4)], (1, 6, 31, 31), (3,), ("5",)),
    ("六", 0x4E8A04, 0x200, [(0, 172, 126, 4, 4)], (2, 4, 29, 30), (3,), ("6",)),
    ("七", 0x4E8C04, 0x200, [(0, 172, 126, 4, 4)], (2, 5, 30, 30), (3,), ("7",)),
    ("八", 0x4E8E04, 0x200, [(0, 172, 126, 4, 4)], (2, 5, 30, 30), (3,), ("8",)),
    ("九", 0x4E9004, 0x200, [(0, 172, 126, 4, 4)], (1, 4, 29, 31), (3,), ("9",)),
    ("子置", 0x4E8104, 0x100,
     [(0, 220, 142, 2, 2), (4, 204, 142, 2, 2)], (0, 0, 31, 15), (0,), ("STONES",)),
    ("対局", 0x7EF0A0, 0x100, [(0, 103, 48, 4, 2)], (0, 0, 30, 15), (0,),
     ("GAME",)),
    ("開始", 0x7EF1A0, 0x400, [(0, 87, 64, 8, 4)], (4, 1, 60, 29), (1,),
     ("START",)),
    # --- 通信設定 (link-cable menu), f7970, tools/routes/multiplayer.txt ---
    ("設定", 0x4F30BC, 0x100, [(0, 200, 4, 4, 2)], (0, 0, 29, 15), (0,),
     ("SETUP",)),
    ("通信", 0x4F31BC, 0x100, [(0, 168, 4, 4, 2)], (1, 0, 31, 15), (0,),
     ("LINK",)),
    ("接続", 0x4F32D4, 0x400, [(0, 20, 104, 8, 4)], (3, 1, 60, 29), (1,),
     ("CONNECT",)),
    ("自宅へ戻る", 0x4F36FC, 0x280,
     [(0, 84, 136, 2, 2), (4, 52, 136, 4, 2), (12, 20, 136, 4, 2)],
     (1, 0, 73, 15), (0,), ("RETURN HOME",)),
    # --- 対局設定 ring: the pad TITLES (shown in the ring centre after B closes a pad) and
    # the pad option ENTRIES (the three lattice cells of an open pad). Each is one OBJ canvas
    # that the game DMA's whole, so the DMA unit is the cell and each cell has exactly one live
    # source - named below, picked out of byte-identical family twins by fill probes
    # (tools/mgba_run.py --poke ... --pokefile) read back with tools/objmap.py --runs. Frames:
    # cold runs of tools/routes/match_titles.txt (titles), match_ring.txt + match_setuppad.txt
    # (pads) - docs/re/graphics.md.
    # These canvases live in OBJ tile bank 2 (the ring's bank), where the JP ink is nibble 15
    # (body) / 8 (edge) - not the bank-1 7/1 the value labels use - so each row declares its
    # nibbles as the last item (rec[9]). The sibling 選択/設定/表示/切替 cells of a wrapped JP
    # word are blanked: the English fits in one cell. JP reads and English fit per cell:
    # 盤面選択 BOARD SIZE | 手番選択 COLOR | コミ設定 KOMI | 自動設定選択 AUTO SETUP |
    # 演出表示切替 EFFECTS | 対局設定 GAME SETUP.
    ("盤面", 0x4EB50C, 0x100, [(0, 88, 71, 4, 2)], (0, 0, 31, 15), (0,),
     ("BOARD",), 5, (0, 0, 31, 15), (15, 8)),
    ("選択", 0x4EB40C, 0x100, [(0, 120, 71, 4, 2)], (0, 0, 31, 15), (0,),
     ("",), 5, (0, 0, 31, 15), (15, 8)),
    ("手番", 0x4EB72C, 0x100, [(0, 88, 71, 4, 2)], (0, 0, 31, 15), (0,),
     ("COLOR",), 5, (0, 0, 31, 15), (15, 8)),
    ("選択", 0x4EB62C, 0x100, [(0, 120, 71, 4, 2)], (0, 0, 31, 15), (0,),
     ("",), 5, (0, 0, 31, 15), (15, 8)),
    ("コミ", 0x4EBE9C, 0x100, [(0, 88, 71, 4, 2)], (0, 0, 31, 15), (0,),
     ("KOMI",), 5, (0, 0, 31, 15), (15, 8)),
    ("設定", 0x4EBD9C, 0x100, [(0, 120, 71, 4, 2)], (0, 0, 31, 15), (0,),
     ("",), 5, (0, 0, 31, 15), (15, 8)),
    # 演出表示切替 is one JP word across three cells; 7 letters need the 3px font in 32 px.
    ("演出", 0x4EC1C4, 0x100, [(0, 87, 64, 4, 2)], (0, 0, 31, 15), (0,),
     ("EFFECTS",), 3, (0, 0, 31, 15), (15, 8)),
    ("表示", 0x4EC0C4, 0x100, [(0, 119, 64, 4, 2)], (0, 0, 31, 15), (0,),
     ("",), 5, (0, 0, 31, 15), (15, 8)),
    ("切替", 0x4EBFC4, 0x100, [(0, 103, 80, 4, 2)], (0, 0, 31, 15), (0,),
     ("",), 5, (0, 0, 31, 15), (15, 8)),
    ("自動", 0x4EC4EC, 0x100, [(0, 87, 64, 4, 2)], (0, 0, 31, 15), (0,),
     ("AUTO",), 5, (0, 0, 31, 15), (15, 8)),
    ("設定", 0x4EC3EC, 0x100, [(0, 119, 64, 4, 2)], (0, 0, 31, 15), (0,),
     ("SETUP",), 5, (0, 0, 31, 15), (15, 8)),
    ("選択", 0x4EC2EC, 0x100, [(0, 103, 80, 4, 2)], (0, 0, 31, 15), (0,),
     ("",), 5, (0, 0, 31, 15), (15, 8)),
    # 対局設定 on the 初心者 page (not a ring pad - the same title layout, different canvases).
    ("対局", 0x4F0964, 0x100, [(0, 88, 71, 4, 2)], (0, 0, 31, 15), (0,),
     ("GAME",), 5, (0, 0, 31, 15), (15, 8)),
    ("設定", 0x4F0864, 0x100, [(0, 120, 71, 4, 2)], (0, 0, 31, 15), (0,),
     ("SETUP",), 5, (0, 0, 31, 15), (15, 8)),
    # Pad option entries: the lattice cells of an open pad (bank 1, JP ink 7/1 = the defaults).
    # board pad: 九 | 十三 | 十九 -> digits in the 16x16 / 32x16 cells;
    # colour pad: 黒番 | 白番 | ニギリ | 無.
    ("九", 0x4EC60C, 0x80, [(0, 112, 53, 2, 2)], (0, 0, 15, 15), (0,), ("9",)),
    ("十三", 0x4EC6F4, 0x100, [(0, 129, 71, 4, 2)], (0, 0, 31, 15), (0,), ("13",)),
    ("十九", 0x4EC8BC, 0x100, [(0, 147, 89, 4, 2)], (0, 0, 31, 15), (0,), ("19",)),
    ("黒番", 0x4ECA84, 0x100, [(0, 112, 53, 4, 2)], (0, 0, 31, 15), (0,), ("BLACK",)),
    ("白番", 0x4ECC4C, 0x100, [(0, 129, 71, 4, 2)], (0, 0, 31, 15), (0,), ("WHITE",)),
    ("ニギリ", 0x4ECE9C, 0x100, [(0, 147, 89, 4, 2)], (0, 0, 31, 15), (0,),
     ("NIGIRI",), 3),
    ("無", 0x4ECE1C, 0x80, [(0, 179, 89, 2, 2)], (0, 0, 15, 15), (0,), ("NONE",), 3),
    # The open komi and handicap choosers share their no-value plate at cell (129,89); the
    # other eight cells are stones carrying Latin digits already in the ROM, so the English
    # says NONE like the ring's painted 無. The whole plate is cleared, not just the 無 ink
    # box: the kanji sits on a stone disc that has no English counterpart.
    ("無", 0x7F1820, 0x80, [(0, 129, 89, 2, 2)], (0, 0, 15, 15), (0,), ("NONE",), 3),
    # 手合割設定 - the handicap pad's big blue title (pass 48). Its 定 cell cannot hold English
    # (16 px: the 3 px set tops out at 4 letters), and the 定 art is DMA'd from TWO byte-identical
    # 0x80 copies, so both are cleared and the phrase sits in the contiguous 手合/割設 run
    # (0x4EB8D4 +0x200 = cells (111,71)+(79,71), 64x16). Wording follows glossary 設定 -> SETUP,
    # ruling 25; a third byte-identical 定 copy at 0x4F2E1C sits inside a dense block that no
    # dumped frame DMA's at (143,71), so it stays Japanese. The run is stored right-to-left: cell
    # (111,71) is tiles 0-7 and (79,71) tiles 8-15 - a 4x2 tile cell is 8 tiles, so the second
    # block starts at 8; overlapping block ranges scramble the paint silently.
    ("手合割設", 0x4EB8D4, 0x200, [(0, 111, 71, 4, 2), (8, 79, 71, 4, 2)], (0, 0, 63, 15), (0,),
     ("HANDICAP", "SETUP"), 5, (0, 0, 63, 15), (15, 8)),
    ("定", 0x4EB854, 0x80, [(0, 143, 71, 2, 2)], (0, 0, 15, 15), (0,), ("",), 5, (0, 0, 15, 15),
     (15, 8)),
    ("定", 0x4EBAFC, 0x80, [(0, 143, 71, 2, 2)], (0, 0, 15, 15), (0,), ("",), 5, (0, 0, 15, 15),
     (15, 8)),
    # 一 - the missing digit of the handicap family (digits at 0x4E8204 + n*0x200). Never DMA'd:
    # there is no 1-stone handicap, so this paint is pinned by stride+decode only and cannot be
    # verified on screen. The slot is 0x100, not 0x200 - the next 0x100 (0x4E8104) is the painted
    # 置+子 STONES tail run - so the digit takes the 32x16 glyph half at scale 2, not the
    # 15x21/32x32 of its 二..九 siblings.
    ("一", 0x4E8004, 0x100, [(0, 172, 126, 4, 2)], (2, 3, 29, 7), (0,), ("1",)),
    # ruling 26: the AUTO / SETUP value canvases the match menu and ring DMA (the ring centre is
    # always the current value, so this family's ON/OFF show beside the AUTO / SETUP capitals).
    # byte-identical to the beginner page's big ON / small OFF (tools/objfind.py --dupes) and
    # painted in the same 7/1 family - objmap shows these cells render the 7/1 menu ramp, like
    # their AUTO / SETUP neighbours, NOT the 15/8 pad-title ink.
    ("ON", 0x4EAFEC, 0x100, [(0, 70, 4, 4, 2)], (0, 0, 31, 15), (0,), ("ON",), 5, (0, 0, 31, 15)),
    ("OFF", 0x4EAEBC, 0x100, [(0, 70, 4, 4, 2)], (0, 0, 31, 15), (0,), ("OFF",), 5, (0, 0, 31, 15)),
    ("OFF", 0x4EB2EC, 0x100, [(0, 70, 4, 4, 2)], (0, 0, 31, 15), (0,), ("OFF",), 5, (0, 0, 31, 15)),
)


# Used-OBJ placement records: every used entry carries its on-screen (x, y) as two
# u16s (docs/re/multiplayer.md pass 25; the eight option dots appear as the same
# layout in three tables at 0x2C7DD0 / 0x2C8310 / 0x2CA850, all three patched
# together). Patching one moves that label on every screen that reuses it, which is
# the only way to give the English a roomier cell than the Japanese ink took.
# (label, record offset, JP xy, English xy)
POSITIONS = (
    # BOARD's 32x64 cell sat in the top-right corner, 45 px right of the board-size
    # dot (148,36) with the lattice between; the move puts it under the size digit.
    ("路盤 BOARD", 0x2C984C, (207, 0), (170, 0)),
)

def tile_xy(blocks):
    """Tile index in the strip -> screen (x, y)."""
    m = {}
    for t, x, y, w, h in blocks:
        for k in range(w * h):
            m[t + k] = (x + 8 * (k % w), y + 8 * (k // w))
    return m


def canvas(rom, rec):
    """the strip decoded to canvas pixels: rows, and tile index -> canvas (x, y)."""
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
    """span bytes: the strip with its Japanese cleared and the English blown up to
    fill the cell in the kanji colours (body 7, dark edge 1)."""
    jp, pay, span, blocks, (x0, y0, x1, y1), tops, lines = rec[:7]
    # optional: rec[7] = font (5x7 capitals, or the 3px set for 16 px cells),
    # rec[8] = box the English sits in when that is not the whole canvas.
    glyphs, gw = (FONT3, 3) if len(rec) > 7 and rec[7] == 3 else (GLYPHS, 5)
    gh = len(next(iter(glyphs.values())))
    cv, xy, ox, oy = canvas(rom, rec)
    ex0, ey0, ex1, ey1 = rec[8] if len(rec) > 8 else (0, 0, len(cv[0]) - 1, len(cv) - 1)
    for row in cv[y0:y1 + 1]:  # the whole JP word; index 0 = show the BG again
        for c in range(x0, x1 + 1):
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
    body_n, edge_n = rec[9] if len(rec) > 9 else (WHITE, OUTLINE)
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
        cv[y][x] = body_n
    for x, y in body:  # 1 px dark edge, dropped where the cell leaves no room
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                q = (x + dx, y + dy)
                if q in body or not (ex0 <= q[0] <= ex1 and ey0 <= q[1] <= ey1):
                    continue
                if cv[q[1]][q[0]] == FILL:
                    cv[q[1]][q[0]] = edge_n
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
            print("%-10s RECORDS box %s, this ROM (%d,%d,%d,%d)" % (
                rec[0], rec[4], min(p[0] for p in pts), min(p[1] for p in pts),
                max(p[0] for p in pts), max(p[1] for p in pts)))
        return
    rows = []
    for rec in RECORDS:
        off, span = rec[1], rec[2]
        old = bytes(rom[off:off + span])
        new = block(rom, rec)
        rows.append("%d\t%s\t%s" % (off, old.hex(), new.hex()))
        rom[off:off + span] = new
    for label, off, (jpx, jpy), (enx, eny) in POSITIONS:
        old = struct.pack("<HH", jpx, jpy)
        assert bytes(rom[off:off + 4]) == old, "%s: record moved off %06X" % (label, off)
        rows.append("%d\t%s\t%s" % (off, old.hex(), struct.pack("<HH", enx, eny).hex()))
    if a.tsv:
        with open(a.tsv, "w", encoding="utf-8") as f:
            f.write("# rom_offset\told_hex\tnew_hex - match-setup + link-menu OBJ label "
                    "strips (English blown up to fill each cell), then the OBJ records "
                    "that move a label to a better cell. Regenerate from the unstaged "
                    "image, see the module docstring (tools/gfx_matchlabels.py)\n")
            f.write("\n".join(rows) + "\n")
        print("wrote %s (%d rows)" % (a.tsv, len(rows)))
    if a.scratch:
        open(a.scratch, "wb").write(rom)
        print("wrote %s (%s)" % (a.scratch, ", ".join(r[6][0] for r in RECORDS)))


if __name__ == "__main__":
    main()
