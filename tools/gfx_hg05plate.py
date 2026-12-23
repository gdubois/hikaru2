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
The painting logic itself (typeset rules, modal ink, validation, stage writing) is the
shared `tools/shared/tools/plate_core.py` (pass 37, shared package pass 42); this tool
owns only the HG02+HG05 carrier and its SPEC / TOGGLES / BANDS tables.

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
import plate_core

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
    0x868320: {"Manual": [1, 0]},             # マニュアル
    0x868560: {"Auto handicap": [2, 1, 0]},   # オートハンデ (item 0 = the trailing 8x16 slice)
    0x8687F0: {"Challenge": [2, 1, 0]},       # チャレンジ
}
# Per-word OBJ x shifts (px), rule 16 centring on the visible pill, not on the plate
# canvas: the JP label canvases sit a few px off the pill centres, and centring the
# English word in its canvas (plate_core.centre) therefore lands it off the art. Measured
# on the shots with rects derived from the plate's own item runs -> VRAM slots -> OAM
# (tools/pillboxes.py, docs/qa/pillboxes.tsv, pass 96): the pause/rules panel's capsules
# are interiors x7..73 / x83..149 (centres 40 / 116) while its canvases centre on 43.5 /
# 119.5, and the JP labels are centred on 40 / 116 - so pass 74's +1..+4 (which centred
# the canvas on the old, 3-px-too-right pill estimate) hugs every English word right.
# x_attr bits 0..8 of the word's items move together; the tile bytes never move.
ATTR_DX = {
    0xB736CC: {            # pause/rules pills (gfx_matchbars.tsv): capsule centre - 3
        "End game": -2, "Resign": -1, "Pass": -1, "Pause": -1,
        "Options": -2, "Undo": +1, "Review": -2, "Hint": +1, "Score": -2, "Support": 0,
    },
    # pass 96 - management submenu (gfx_mgmt_bars.tsv): a plain vertical menu over flat
    # chrome, no pill art, so the rows share JP's own column edge, which is the RIGHT
    # edge (JP ink right edges Collection 213 / Records 210 / Games 211). EN landed
    # ragged at 204 / 211 / 205 / 211; these shifts give 213 / 211 / 211 / 211.
    # (Rule 16's "one edge down the column" read on JP's edge, not a left edge.)
    0xF72300: {"Collection": +9},
    0xF720C0: {"Games": +6},
}
# Box-limited gender-toggle repaints (pass 31): the pair feeds the SELECTED-state
# pill at name entry; only the glyph band inside the pill is rewritten, so the
# baked pill arcs survive.
# word -> (body item, cap item, band x, band y, band w, cap cols used, letter advances)
TOGGLES = {
    0x822FF0: {"BOY":  (1, 0, 4, 4, 12, 0, (4, 4, 4))},    # 男 pill: body 0x823070, cap 0x823030
    0x8230F0: {"GIRL": (1, 0, 4, 4, 14, 2, (4, 4, 3, 3))}, # 女 pill: body 0x823170, cap 0x823130
}
# Box-limited label repaints (pass 33/35): some labels are baked INTO a chrome sprite - the
# survival course-select panel's 平均ポイント bar is one 64x32 OBJ carrying the dark panel,
# its grey label strip and the katakana. Only the strip's glyph box is rewritten (blanked to
# the strip's own index, the word set in the strip's modal ink), so the panel's border,
# rounded ends and shading survive. word -> [(item, box x0, y0, x1, y1[, body, fill, edge])]
# in on-screen left-to-right order: each item's box contributes that slice of the word, so
# a label can span items at its own size/vertical offset (the pass-35 collection browser
# titles sit in 16x16 sprites next to a grey underline bar the box must not touch). Blank/
# fill/edge default to the box's modal body and its two commonest inks; the browser words
# declare body 0 (the JP labels are outlined white glyphs on transparency - the modal pixel
# of those tiles is the white FILL, not the transparency behind it) with fill 14 / edge 2,
# the JP ink pair whose outline outweighs the fill in raw counts on the set-title tiles.
BANDS = {
    0xE90300: {"Avg points": [(0, 6, 16, 58, 30)]},       # strip x5-57, JP katakana y18-28
    # collection stone browser f5600 (objmap-pinned): 対局用 = 対局 (32x16) + 用 (16x16) at
    # screen (164,24); the pair's 16x8 + 32x8 items are its grey underline bar at y40 - the
    # box lists only the word items, the bar survives (HG02 x/y are group-relative; the
    # live OAM rows are what pass 33 could not get from the records).
    # (declared: body 0 = transparent, fill 14 white, edge 2 navy)
    0xECAEE8: {"For play":   [(3, 0, 0, 32, 16, 0, 14, 2), (2, 0, 0, 16, 16, 0, 14, 2)]},
    # (the bar items 0/1 stay untouched)
    # the stone-row title, one pair per set (objmap f5600: item 1 at x156, item 0 at x188):
    # 玄武/青竜/朱雀/白虎/麒麟 の碁石 -> the glossary's romanised set names + SET.
    0xECC3E8: {"Genbu set":  [(1, 0, 0, 32, 16, 0, 14, 2), (0, 0, 0, 32, 16, 0, 14, 2)]},
    0xECC628: {"Seiryu set": [(1, 0, 0, 32, 16, 0, 14, 2), (0, 0, 0, 32, 16, 0, 14, 2)]},
    0xECC868: {"Suzaku set": [(1, 0, 0, 32, 16, 0, 14, 2), (0, 0, 0, 32, 16, 0, 14, 2)]},
    0xECCAA8: {"Byakko set": [(1, 0, 0, 32, 16, 0, 14, 2), (0, 0, 0, 32, 16, 0, 14, 2)]},
    0xECCCE8: {"Kirin set":  [(1, 0, 0, 32, 16, 0, 14, 2), (0, 0, 0, 32, 16, 0, 14, 2)]},
    # the free-play file-select bar (f7500): one pair, its two 64x32 items are the bar itself -
    # the katakana is baked into them, so only the word slice is rewritten (the left cap disc,
    # the bar border and the right orb stay byte-identical). Pass-60 retune: the JP katakana
    # runs to screen x178, i.e. into item 2, and the pass-54 boxes stopped short of it (shot:
    # "FILE SELEC" + leftover ト/ク, and the item-2 slice was centred 6 px off the other two).
    # The boxes now share one band - rows 3-19 of items 4/3, rows 3-15 of the 16-row item 2,
    # item 2 stopping at x27 where the orb ring begins - so all three slices centre the word on
    # the same rows, and the 32x8 tail item's descender is blanked by its own empty-word entry.
    # 119 px of band puts "File select" in GLYPHS (65 px), centred clear of the disc and the orb.
    0xEDAFC8: {"File select": [(4, 36, 3, 64, 20), (3, 0, 3, 64, 20), (2, 0, 3, 27, 16)],
               "": [(1, 0, 0, 26, 4)]},
    # The red 「中断」 status badge on a stored free-play game (pass 76, work/gfx/fileselect/
    # NOTES.md 2): the pair's single 32x16 item is ONLY the glyph layer - the orange plate, the
    # white hand and the 01 slot number are other OBJs (f7500 OAM rows #1/#11/#13) and the plate's
    # orange is not even in this sprite's OBJ palette 7 (live row: x24 y65 tile 0x1B0 -> VRAM
    # 0x13600, whose bytes equal ROM 0xEDC5D8 verbatim). So the face index is 0 = OBJ transparency
    # (322 of the 512 px, every column of rows 11-15): blank to anything else and an opaque box
    # lands on the plate. JP ink x0-28 y0-10 of the canvas.
    # Declared ink, never modal: index 3 red (246,0,65) is the FILL (69 px) while index 1 black is
    # the OUTLINE (99 px), so modal rules would paint black letters with a red halo - the inverse
    # of the JP look (the pass-60 lesson again). The copy is OPEN, not QUIT: the badge marks a game
    # that can be resumed (glossary.md 中断 records-card ruling) and QUIT would collide with the
    # 中断 SELECT-bar tab in the same table. OPEN is 23 px of the 32 px canvas.
    0xEDC5A8: {"OPEN": [(0, 0, 0, 32, 16, 0, 3, 1)]},   # HG02 at 0xEDC5A8, HG05 header 0xEDC5C0
    # the NEW badge on the freeplay NEW GAME pill (f2200): the JP ROM itself bakes
    # "NEW" at 5 px pitch into the 16x8 (item 1) + 8x8 (item 0) tiles, overlapping;
    # 0x868A80 (the NEW badge, items 1 = 16x8 badge, 0 = 8x8 cap) is owned by
    # tools/gfx_newbadge.py (raw tiles, peaked W, cap blanked): an HG05 repaint
    # here painted the cap too and the two stages fought over the same bytes.
    # the rules / support tab row (pass 60): the strip pair bakes the whole pill row - both
    # caps, the arrows, the GO! pill AND the neighbouring tab's katakana - while the standalone
    # word sprites ride on top of it and only partly cover that bake, so painting the words
    # alone left JP showing through (the pass-59 stop). One stage, both carriers: the strip's
    # katakana boxes blank to the pill body, the word sprites get the English. The boxes cover
    # measured per copy: the katakana band is rows 3-16 of the 32-row sprite; the arrows (item
    # 3 local x5-17, item 0 local x16-28), the GO! pill (item 2 x28-63) and every chrome row of
    # the capsule stay byte-identical. Three copies of the strip exist (they share the same OBJ
    # tile slots 0x194/0x1a4/0x1c4/0x1e4); a fourth copy lives inside the in-match panel pair
    # 0xCA99B4 item 17, another screen's carrier - left alone.
    # body 5 is declared, never inferred: the dense OPTIONS-side katakana makes the dark outline
    # index 8 the modal pixel of that box, and inferring the body from the box painted a black
    # inset over the pill (the pass-60 f2600/f3500 defect).
    0x829D20: {"": [(3, 19, 3, 64, 16, 5), (2, 0, 3, 6, 16, 5), (1, 29, 3, 64, 16, 5), (0, 0, 3, 15, 16, 5)]},
    0x82AB80: {"": [(3, 22, 3, 64, 16, 5), (1, 27, 3, 64, 16, 5), (0, 0, 3, 14, 16, 5)]},
    0x82B9E0: {"": [(3, 22, 3, 64, 16, 5), (2, 0, 3, 6, 16, 5), (1, 37, 3, 64, 16, 5), (0, 0, 3, 11, 16, 5)]},
    # The name-entry mode-pill HIGHLIGHT capsules (ruling 23 residual, pass 68): walking the
    # keyboard cursor onto the pill row arms one HG02+HG05 pair per pill - item 1 is the 32x16
    # capsule body, item 0 its 8x16 right cap - and the pair's own body art carries the bright
    # capsule plus the baked JP word (ひらがな / カタカナ / 英数字). The g01 blob stage paints only
    # the un-highlighted pills, so the walk state repainted JP 英数字 white-on-bright. Blank the
    # word box to the capsule face 6; the capsule arcs, bevel and cap stay byte-identical, and
    # all three pill labels are blank in BOTH states (g01 blanks the un-highlighted words too).
    0x8231F0: {"": [(1, 5, 4, 32, 12, 6)]},    # ひらがな pill highlighted
    0x823370: {"": [(1, 5, 4, 32, 12, 6)]},    # カタカナ pill highlighted
    0x8234F0: {"": [(1, 5, 4, 32, 12, 6)]},    # 英数字 pill highlighted (the proven state)
    0x8294F0: {"Rules":   [(1, 0, 0, 32, 16), (0, 0, 0, 8, 16)]},                   # ルール
    0x829670: {"Support": [(1, 0, 0, 32, 16), (0, 0, 0, 16, 16)]},                  # サポート
    0x8299B0: {"Options": [(2, 0, 0, 32, 16), (1, 0, 0, 16, 16), (0, 0, 0, 8, 16)]},  # オプション
    # The collection menu's three tab labels (the pass-64 adjudication's last actionable rows,
    # work/hgscan2/VERDICTS.md): コレクション / エチケット / トレード are standalone word
    # sprites riding ON TOP of the pill pairs 0xEE514C (blue) and 0xEE3754 (cream) - those two
    # bake no lettering at all (their runs are pill caps, borders and bands,
    # work/gfx/tabs/zoom_EE37C4_pal.png / zoom_EE519C_pal.png), so only the word pairs are
    # painted, and the pills survive byte-identical. Item order is the live OAM x at f3450
    # (work/gfx/tabs/order.py over tools/probes/collection/f003450_oam.bin): 0xEE572C streams
    # its 16x16 piece LAST (item 2 at x84, 1 at x116, 0 at x148); the other two stream their
    # right-hand piece first. Each item box is the whole item - the JP labels carry no chrome
    # of their own, so every JP glyph pixel of the run sits inside one declared box.
    # Ink declared, not modal: the JP display type is a 1 px dark-navy OUTLINE (OBJ bank 6
    # index 4, 271 of the 550 ink pixels of 0xEE572C) around a mid-blue CORE (index 11, 151);
    # modal ink would paint navy letters with a blue halo - the inverse of the JP look.
    # edge = fill (11): a 1 px outline around 5 px glyphs at pitch 6 merges
    # adjacent letters on screen (pass 234); solid mid-blue reads as JP's core.
    0xEE572C: {"Collection": [(2, 0, 0, 32, 16, 0, 11, 11),
                              (1, 0, 0, 32, 16, 0, 11, 11),
                              (0, 0, 0, 16, 16, 0, 11, 11)]},   # 80x16 canvas
    0xEE59FC: {"Etiquette":  [(1, 0, 0, 32, 16, 0, 11, 11),
                              (0, 0, 0, 32, 16, 0, 11, 11)]},   # 64x16 canvas
    0xEE5C3C: {"Trade":      [(1, 0, 0, 32, 16, 0, 11, 11),
                              (0, 0, 0, 16, 16, 0, 11, 11)]},   # 48x16 canvas
    # the collection submenu's big title pill f3450 (pair 0xEE482C): the top row
    # (items 10/9/8/7, OAM x 64/96/128/160) bakes 碁石コレクション into shaded
    # embossed tiles over a transparent interior; rows 4-15 hold the text, rows 0-3
    # are the top bevel. Body 0 (transparent), ink 1 in OBJ pals 6/14.
    0xEE482C: {"COLLECTION": [(10, 0, 4, 32, 16, 0, 1, 1),
                              (9, 0, 4, 32, 16, 0, 1, 1),
                              (8, 0, 4, 32, 16, 0, 1, 1),
                              (7, 0, 4, 32, 16, 0, 1, 1)],    # 128x12 canvas
               # the bottom-row middle items (1-4) carry only bevel shading under
               # the kanji; blank it (rows 5-6 / 13-14 border stripes and the
               # 0/5 discs stay).
               # pts lays the 4 tiles as one 32x8 row, so item rows 0-4 and
               # 8-12 are the two x-halves of rows 0-4.
               "": [(4, 0, 0, 16, 5, 0), (4, 16, 0, 32, 5, 0),
                    (3, 0, 0, 16, 5, 0), (3, 16, 0, 32, 5, 0),
                    (2, 0, 0, 16, 5, 0), (2, 16, 0, 32, 5, 0),
                    (1, 0, 0, 16, 5, 0), (1, 16, 0, 32, 5, 0)]},
    # The rules/support panel value rows (にぎり/五路盤/九路盤/…/5目半/ノーマル/なし/最良)
    # are NOT declared here: they ride their own HG02+HG05 pair per value, so they live in
    # `VALUES` below (pass 65). Pass 60 parked them on a wrong reading of the OAM shapes;
    # the f2722 full-run attribution (work/gfx/p65/attr2.py) shows each value's pair streams
    # exactly the two pieces it declares, the wide OBJ left and the narrow OBJ right.
    # The free-play VS-board counters (pass 81): live on the opponent-select board f1900 and
    # the match-mode board f2350 only - `gfx_pairscreen` finds these three pairs streaming on
    # both frames and on no other dumped frame (the in-match HUD f5000, the rules panel f2600
    # and the survival ladder f4900 stream other records). Each box bakes its label GLYPH; the
    # score digit beside it is engine-drawn (no digit art anywhere in these runs). Measured on
    # the decoded canvases: 勝 = x66-78 y75-88 in the left box (0x841148, fill body 3) and the
    # same ink at x212-224 in the right box (0x841A58, body 6); 分 = x130-143 y79-90 in the
    # middle pill (0x842368 item 1, body 5). All three OBJs ride pal bank 0 (live OAM f1900):
    # core 1 white, outline the grey shades 12-15, so fill/edge are declared (a modal read of
    # an ink-heavy box picks an outline shade as the fill). The glyph straddles the box's
    # 64x64 body item and its 8x16 right cap, and the cap's OBJ sits one row lower (y77 vs
    # y75) - the two shared boxes are therefore the 12 rows both items cover (y77-88) and the
    # glyph's top two rows go to a separate empty-word band, else the letter shears by a row.
    # Copy: W / D, the letters the shipped rankrec engine row already uses
    # (`W%2d L%2d D%2d`, text/EN/slots.tsv 0x2DC8C) - the 13x12 px slot cannot hold WINS /
    # DRAWS, so a full word means moving the label engine-side (copy call for the user).
    # cap box spans the full 8 px: the 7 px W never reaches the cap, but the JP 勝
    # ink does (cols 4-7) - a 4 px box left the glyph's right edge as a clipped blob
    0x841148: {"":  [(2, 54, 30, 64, 32, 3)],
               "W": [(2, 54, 32, 64, 44, 3, 1, 14), (0, 0, 0, 8, 12, 3, 1, 14)]},
    0x841A58: {"":  [(2, 54, 30, 64, 32, 6)],
               "W": [(2, 54, 32, 64, 44, 6, 1, 14), (0, 0, 0, 8, 12, 6, 1, 14)]},
    0x842368: {"D": [(1, 13, 2, 28, 14, 5, 1, 14)]},
    # The campaign scene card 0x9908B8 (日本棋院 囲碁研修センター / 受験者控室 - table row 6 of
    # the campaign card table, docs/re/cards-990138.md). Two lines: the 32x16 items only cover
    # the strip's top 16 rows, so JP puts line 1 (ink rows 1-13) across the whole 176 px group
    # and line 2 (rows 18-30) under its three 32x32 items = a 96 px band (measured with
    # work/gfx/p91/bandboxes.py). Words: 日本棋院 = "Ki-in" (glossary 0x6D7B6C) +
    # 囲碁研修センター = "Go center" (schedule row 0x6D7B68 "To the Go↓center"); 受験者控室 =
    # "EXAM ROOM" (the exam wording the shipped rows use, 0x6D7B88/0x6D7B8C). "EXAM ROOM" is
    # 53 px of the 96 px band at the house 5x7 caps - the same size the 12 one-line cards ship.
    # body 0 = OBJ transparency (the glyphs ride the shared HG03 plate), fill 15 = the family's
    # white ink, and the JP art has no outline, so edge == fill.
    0x9908B8: {"KI-IN GO CENTER": [(6, 0, 0, 32, 16, 0, 15, 15), (5, 0, 0, 8, 16, 0, 15, 15),
                                   (4, 0, 0, 32, 16, 0, 15, 15), (3, 0, 0, 32, 16, 0, 15, 15),
                                   (2, 0, 0, 32, 16, 0, 15, 15), (1, 0, 0, 32, 16, 0, 15, 15),
                                   (0, 0, 0, 8, 16, 0, 15, 15)],
               "EXAM ROOM":       [(4, 0, 17, 32, 32, 0, 15, 15),
                                   (3, 0, 17, 32, 32, 0, 15, 15),
                                   (2, 0, 17, 32, 32, 0, 15, 15)]},
    # The other two-line Ki-in card, 0x990138 (日本棋院 囲碁研修センター / 対局場 - table
    # row 5, docs/re/cards-990138.md). Same band maths: line 1 (ink rows 0-13) spans the whole
    # 176 px group, line 2 (rows 18-31) sits only under item 3 (32x32) + item 2 (16x32) = a
    # 48 px band, and "GAME ROOM" is 53 px at the house caps - 5 px over it. So line 2 is
    # re-WRAPPED, not shrunk: GAME on rows 17-23, ROOM on rows 24-30, each centred in the same
    # band (23 px of 48). The ROOM box reaches row 31 so the JP glyph feet there are erased;
    # an 8-row box still centres its 7-row caps on 24-30. 対局場 = "game room" is the shipped
    # wording (text/EN 0x75CB58 "All into the game room"), the same line-2 reading as
    # 0x9908B8's "EXAM ROOM". body/fill/edge as for that card: the glyphs ride the shared
    # HG03 plate (0 = OBJ transparency) in the family's white 15, no JP outline, so
    # edge == fill.
    0x990138: {"KI-IN GO CENTER": [(5, 0, 0, 32, 16, 0, 15, 15), (4, 0, 0, 32, 16, 0, 15, 15),
                                   (3, 0, 0, 32, 16, 0, 15, 15), (2, 0, 0, 16, 16, 0, 15, 15),
                                   (1, 0, 0, 32, 16, 0, 15, 15), (0, 0, 0, 32, 16, 0, 15, 15)],
               "GAME":            [(3, 0, 17, 32, 24, 0, 15, 15), (2, 0, 17, 16, 24, 0, 15, 15)],
               "ROOM":            [(3, 0, 24, 32, 32, 0, 15, 15), (2, 0, 24, 16, 32, 0, 15, 15)]},
    # 0x991D28 = the Haze JH science-room card (葉瀬中 理科室 - campaign card table row 15,
    # live f3100-f12700, docs/re/cards-990138.md). JP is one line of kanji across the whole
    # 3x32x16 band; the glossary's full name cannot ship as one line ("HAZE JUNIOR HIGH -
    # SCIENCE ROOM" = 31 chars = 185 px of the house 5x7 caps), so it splits like 0x9908B8:
    # HAZE JUNIOR HIGH on rows 0-6, SCIENCE ROOM on rows 8-14, each an 8-row box centring
    # its 7-row caps (95 px of 96, then 71). Screen L->R = items 2,1,0 (record order runs
    # right-to-left, the 0x991518 shape). The two boxes cover all 16 rows, so no JP ink
    # survives under the English. body/fill/edge as for the Ki-in cards: white 15 on the
    # shared HG03 plate (0 = OBJ transparency), no JP outline, so edge == fill.
    # Pass 123 replaces the pass-58 one-off: "HAZE JH - SCIENCE ROOM" fell back to FONT3
    # (3x6, 87 px) because 22 chars do not fit one 96 px line - unreadable at 1x.
    0x991D28: {"HAZE JUNIOR HIGH": [(2, 0, 0, 32, 8, 0, 15, 15), (1, 0, 0, 32, 8, 0, 15, 15),
                                    (0, 0, 0, 32, 8, 0, 15, 15)],
               "SCIENCE ROOM":     [(2, 0, 8, 32, 16, 0, 15, 15), (1, 0, 8, 32, 16, 0, 15, 15),
                                    (0, 0, 8, 32, 16, 0, 15, 15)]},
}

# The rules / support pill-row value words (pass 65): one HG02+HG05 pair per value; the
# pair's wide piece (32x16) is the LEFT OBJ and its narrow piece (8x16 / 16x16) the RIGHT
# one - measured from the live OAM boxes at f2722, not inferred from the HG02 attrs, which
# give the pieces' tile indices but not their screen order. The word canvas = both pieces
# summed, so a value that needs fewer glyphs still blanks the pieces English does not use
# (the tile count and the pair's tile indices never move).
# Every record below is the record the engine streams into that row's slots for that value:
# the rings were walked on screen and paired by full-run VRAM match (work/gfx/p65/inventory
# .tsv), the value itself read off the live pill (work/gfx/p65/m_komi.png, m_rows.png).
# komi = the freeplay ring walked from the 5目半 default (46 presses, one wrap: -10.5 ..
# -0.5, なし, 0.5 .. 5目, back to 5.5); the negative numbers use the house '-' - the house
# charset has no minus, and the JP art draws the same flat bar.
# Rule 16 (tools/shared/TRANSLATION-RULES.md): text centered in its pill. The SPEC canvas is
# the JP ink extent, so centring the word in the canvas only re-centres it in the pill when JP
# was itself centred (kana rows often are not: `NIGIRI` shipped pill-right beside pill-left
# `9X9`). dx (screen px) re-centres the word on the pill; measured off the live 対局ルール設定
# screen against the JP original (work/qa/p74/rules/), closed-loop on the rebuilt screen.
# Rule 16 centring: the LEFT column (board/komi/clock) words were off-centre and re-slide
# inside their run cleanly -> centred. The RIGHT column's word run starts exactly at the
# pill's centre with no left headroom - any shift left clips the leading glyph at the run
# edge (measured: dx -6 clipped NIGIRI to `IIGIRI`, -12 cut the N off NONE). JP itself puts
# the right-column words right-of-centre (icon at the pill's left end), so the faithful and
# rule-consistent placement is: left column centred, right column untouched. If a future
# pass moves the OBJ strips (engine-side), give the right column its centring then.
VALUE_DX = {
    0x835048:  7,   # 九路盤  -> 9X9
    0x838068:  6,   # 5目半   -> 5.5
    # main-menu pills (pass 103): the canvas centres the word but sits right of the visible
    # pill (pill centre x=168); dx slides each word back onto it. Measured ink centres were
    # 170/179/177/170 -> 168. Every word stays >=10 px inside the canvas after the shift.
    0xF71B30: -2,   # Campaign    ink was 2 px right of pill centre
    0xF717E0: -11,  # Free game   ink was 11 px right
    0xF71490: -9,   # Survival    ink was 9 px right
    0xF71140: -2,   # Management  ink was 2 px right
}
# Per-pair canvas-centring shift for BANDS words: the VS counters' W centres in the
# summed body+cap canvas and lands entirely in the body box, its right stroke on the
# box bevel; -2 puts it on the kanji's left edge (screen x66) with clearance.
BAND_DX = {
    0x841148: -2,  # left VS box 勝 -> W
    0x841A58: -2,  # right VS box 勝 -> W
}
VALUES = {
    # board size (五路盤 is not in the freeplay ring; it shows on the course setups)
    0x834E88: ("5X5",   [1, 0]),      # 五路盤
    0x835048: ("9X9",   [1, 0]),      # 九路盤
    0x835208: ("13X13", [1, 0]),      # 十三路盤
    0x8353C8: ("19X19", [1, 0]),      # 十九路盤
    # first move
    0x834B08: ("NIGIRI", [1, 0]),     # にぎり
    0x834C88: ("BLACK",  [1, 0]),     # 黒番
    0x834D88: ("WHITE",  [1, 0]),     # 白番
    # komi, ring order; the single-piece records are the whole-point values (no 半)
    0x838068: ("5.5",   [1, 0]),      # 5目半
    0x838228: ("6",     [0]),         # 6目
    0x838358: ("6.5",   [1, 0]),      # 6目半
    0x838518: ("7",     [0]),         # 7目
    0x838648: ("7.5",   [1, 0]),      # 7目半
    0x838808: ("8",     [0]),         # 8目
    0x838938: ("8.5",   [1, 0]),      # 8目半
    0x838AF8: ("9",     [0]),         # 9目
    0x838C28: ("9.5",   [1, 0]),      # 9目半
    0x838DE8: ("10",    [0]),         # 10目
    0x838F18: ("10.5",  [1, 0]),      # 10目半
    0x835588: ("-10.5", [1, 0]),      # -10目半 (the challenge-mode default)
    0x835748: ("-10",   [1, 0]),      # -10目
    0x835908: ("-9.5",  [1, 0]),      # -9目半
    0x835AC8: ("-9",    [0]),         # -9目
    0x835BF8: ("-8.5",  [1, 0]),      # -8目半
    0x835DB8: ("-8",    [0]),         # -8目
    0x835EE8: ("-7.5",  [1, 0]),      # -7目半
    0x8360A8: ("-7",    [0]),         # -7目
    0x8361D8: ("-6.5",  [1, 0]),      # -6目半
    0x836398: ("-6",    [0]),         # -6目
    0x8364C8: ("-5.5",  [1, 0]),      # -5目半
    0x836688: ("-5",    [0]),         # -5目
    0x8367B8: ("-4.5",  [1, 0]),      # -4目半
    0x836978: ("-4",    [0]),         # -4目
    0x836AA8: ("-3.5",  [1, 0]),      # -3目半
    0x836C68: ("-3",    [0]),         # -3目
    0x836D98: ("-2.5",  [1, 0]),      # -2目半
    0x836F58: ("-2",    [0]),         # -2目
    0x837088: ("-1.5",  [1, 0]),      # -1目半
    0x837248: ("-1",    [0]),         # -1目
    0x8390D8: ("-0.5",  [1, 0]),      # -半目
    0x839258: ("0.5",   [1, 0]),      # 半目
    0x837378: ("1",     [0]),         # 1目
    0x8374A8: ("1.5",   [1, 0]),      # 1目半
    0x837668: ("2",     [0]),         # 2目
    0x837798: ("2.5",   [1, 0]),      # 2目半
    0x837958: ("3",     [0]),         # 3目
    0x837A88: ("3.5",   [1, 0]),      # 3目半
    0x837C48: ("4",     [0]),         # 4目
    0x837D78: ("4.5",   [1, 0]),      # 4目半
    0x837F38: ("5",     [0]),         # 5目
    # clock: main time and byo-yomi (なし = the shared record at the foot of this table)
    0x83B2D8: ("10MIN",  [0]),        # 10分
    0x83B408: ("20MIN",  [0]),        # 20分
    0x83B538: ("30MIN",  [0]),        # 30分
    0x83B668: ("1 HOUR", [1, 0]),     # 1時間
    0x83B828: ("2 HOUR", [1, 0]),     # 2時間
    0x83B9E8: ("10SEC",  [0]),        # 10秒
    0x83BB18: ("30SEC",  [1, 0]),     # 30秒
    0x83BCD8: ("1MIN",   [0]),        # 1分
    0x83BE08: ("3MIN",   [0]),        # 3分
    0x83BF38: ("5MIN",   [0]),        # 5分
    # handicap stones, then the handicap continuance pair
    0x8393D8: ("2 STONE", [1, 0]),    # 二子置き
    0x839598: ("3 STONE", [1, 0]),    # 三子置き
    0x839758: ("4 STONE", [1, 0]),    # 四子置き
    0x839918: ("5 STONE", [1, 0]),    # 五子置き
    0x839AD8: ("6 STONE", [1, 0]),    # 六子置き
    0x839C98: ("7 STONE", [1, 0]),    # 七子置き
    0x839E58: ("8 STONE", [1, 0]),    # 八子置き
    0x83A018: ("9 STONE", [1, 0]),    # 九子置き
    0x83A1D8: ("2 FREE", [1, 0]),     # 自由二子 (N handicap stones, free placement)
    0x83A398: ("3 FREE", [1, 0]),     # 自由三子
    0x83A558: ("4 FREE", [1, 0]),     # 自由四子
    0x83A718: ("5 FREE", [1, 0]),     # 自由五子
    0x83A8D8: ("6 FREE", [1, 0]),     # 自由六子
    0x83AA98: ("7 FREE", [1, 0]),     # 自由七子
    0x83AC58: ("8 FREE", [1, 0]),     # 自由八子
    0x83AE18: ("9 FREE", [1, 0]),     # 自由九子
    0x83AFD8: ("CHINESE", [1, 0]),    # 中国式 (Chinese-style handicap continuance)
    0x83B158: ("KOREAN",  [1, 0]),    # 朝鮮式 (Korean-style handicap continuance)
    # support settings
    0x83C728: ("NORMAL",   [1, 0]),   # ノーマル
    0x83C568: ("REALTIME", [1, 0]),   # リアルタイム (8 glyphs = 47 px of the 48 px canvas)
    0x83CA68: ("ON",       [1, 0]),   # あり
    0x83CBE8: ("3 DAN",    [1, 0]),   # 三段 (support strength, in dan ranks)
    0x83CD68: ("BEST",     [1, 0]),   # 最良
    0x83C068: ("SE ONLY",  [1, 0]),   # SEのみ
    0x83C8E8: ("NONE",     [1, 0]),   # なし - one record, live in the komi/handicap/clock rows
}
SPEC.update({pair: {word: idxs} for pair, (word, idxs) in VALUES.items()})
# Ink is declared, not modal: these sprites draw white (OBJ pal0 index 1) inside a black
# outline (index 10), and which of the two is the modal pixel differs per record - modal
# ink would paint some rows white, and white caps disappear on the light-blue highlighted
# pill. Every record here carries index 10, so the caps are black on every pill.
INK = {pair: 10 for pair in VALUES}

# The main-menu MANAGEMENT bar (pass 97): its JP katakana are white (index 15) inside a dark
# outline (4 / 3), and マネージメントモード is the family's only record where the white body
# wins the count (141 px against 138 px of index 4), so modal ink painted the letters flat
# white - FFFFFF on the bar's E7E7E7 face, 1.24:1 - while its three siblings modal dark
# (0xF71B30 4, 0xF717E0 4, 0xF71490 3) and read. These label OBJs render through OBJ palette
# 12 (per-pixel match of the tile indices against the f2000 shot; attr2 bits 10-11 read 0, so
# the bank pillboxes.py reads from OAM is not the effective one), where 4 = 393939. That bank
# is byte-identical at the main menu and the Management submenu and the pair is loaded once for
# both, so one declared index settles both screens - no per-screen palette work.
INK[0xF71140] = 4

# The management submenu's Records / Games bars (pass 228): same white-fill + dark-outline
# JP art as 0xF71140, but here the white fill wins the count outright (15: 187/208 px
# against outline 4: 144/168), so modal ink painted both flat white - invisible on the
# light-gray pills while Collection / Options modal dark and read. One declared dark
# index settles both, same OBJ palette 12 as the main-menu bar above.
INK[0xF71E80] = 4
INK[0xF720C0] = 4

# The campaign scene-transition cards (pass 71, work/gfx/sweep/CARDS.md): 16 standalone
# HG02+HG05 OBJ pairs in one bank (0x98ECF8-0x992E48), all loading into the same strip
# slots 0x380-0x3BF (OBJ VRAM 0x17000); 2 ship via gfx_campaign_titles' carriers (pass 58).
# Item lists = on-screen order = reversed record order; the caps are white ink 15 in OBJ
# pal2 - the same recipe the two shipped cards prove live. These 12 shipped blind (pass 71 found
# no reachable frame); pass 93 forced every card table row live (`tools/force_scene_card.py`)
# and the shots confirmed plate, palette and centring, so each word stays grounded in shipped
# schedule rows / glossary.md and its fit in the measured JP canvas. MORISHITA's card is 48 px:
# "HOME" does not fit, the bare surname is the itinerary reading.
# The two-line composites go through BANDS, not SPEC (one box per (item, line)): 0x9908B8 and
# 0x990138 both ship there - the second with its 対局場 line re-wrapped GAME / ROOM, because
# "GAME ROOM" is 5 px wider than its 48 px line-2 band at the house 5x7 caps
# (docs/re/cards-990138.md, pass 95).
SPEC.update({
    0x98ECF8: {"KI-IN 1F LOBBY":       [4, 3, 2, 1, 0]},   # 日本棋院 1F ロビー
    0x98F1E8: {"KI-IN 5F PRESS ROOM":  [4, 3, 2, 1, 0]},   # 日本棋院 5F 記者室
    0x98F6D8: {"KI-IN 6F TENGEN ROOM": [4, 3, 2, 1, 0]},   # 日本棋院 6F 天元の間
    0x98FC48: {"KI-IN 6F HALL":        [4, 3, 2, 1, 0]},   # 日本棋院 6F 大広間
    0x991518: {"SUMIKORO ROOM":        [2, 1, 0]},         # 伊角の部屋
    0x9917E8: {"MORISHITA":            [1, 0]},            # 森下の家 (48 px canvas)
    0x9919A8: {"OCHI HOME":            [1, 0]},            # 越智の邸
    0x991B68: {"GO PARLOR":            [1, 0]},            # 碁会所
    0x992078: {"BURGER SHOP":          [3, 2, 1, 0]},      # ハンバーガーショップ
    0x9924D8: {"SKATING RINK":         [2, 1, 0]},         # スケート場
    0x9927A8: {"GO FESTIVAL":          [3, 2, 1, 0]},      # 囲碁フェスティバル
    0x992C08: {"DOWNTOWN":             [1, 0]},            # 繁華街
})
INK.update({pair: 15 for pair in (
    0x98ECF8, 0x98F1E8, 0x98F6D8, 0x98FC48, 0x991518, 0x9917E8,
    0x9919A8, 0x991B68, 0x992078, 0x9924D8, 0x9927A8, 0x992C08)})

# NOT painted (pass 65, work/gfx/p65/NOTES.md): 0x83C228 / 0x83C3E8 - one row's two values.
# 0x83C3E8 is 一色碁; 0x83C228's six katakana read ス・ト・ラ・ブ・プ・ル, which is no word that
# pairs with it, and no reachable screen shows that row - the pair stays Japanese rather
# than shipping a guessed label. Also left alone: the panel carriers 0x830940 / 0x831680
# and the 15 icon-only pairs 0x8323C0-0x834920 (stone and board shapes, no text).
# the pill face index (band interior) and modal glyph ink of the JP art
TOG_FACE, TOG_INK = 6, 15
# cap fonts tried widest-first; the first that fits the bar canvas wins
FONTS = [gfx_font.GLYPHS, gfx_font.FONT4, gfx_font.FONT3]

def bar_words(pair: int):
    """(word, HG05 item indices) for every entry `pair` declares, of whichever kind."""
    return (SPEC.get(pair, {}).items()
            or [(w, [b]) for w, (b, *_r) in TOGGLES.get(pair, {}).items()]
            or [(w, [b for (b, *_r) in boxes]) for w, boxes in BANDS.get(pair, {}).items()])


def repaint(rom: bytearray, pair: int, out=None) -> tuple[list, dict]:
    """Paint SPEC's words over the pair's items in `rom` (a bytearray, in place)."""
    plate_core.check_tables(pair, [("SPEC", SPEC), ("TOGGLES", TOGGLES), ("BANDS", BANDS)])
    if pair in TOGGLES:
        return repaint_toggles(rom, pair)
    if pair in BANDS:
        return repaint_band(rom, pair)
    labels, runs, _, data_off = hg05.parse(bytes(rom), pair)
    runs = [(data_off + o, ln) for o, ln in runs]
    changed: dict[int, int] = {}
    for word, idxs in SPEC[pair].items():
        bar_runs = [runs[i] for i in idxs]
        ink = INK.get(pair, plate_core.modal_ink(bytes(rom), bar_runs))
        dims = [hg05.item_dims(labels[i], runs[i][1] // 32) for i in idxs]
        # canvas = the word's sprites in SPEC order. Single-tile 8x8 sprites (the trailing
        # kana of ヒント, a lone dot) ride the bar but carry no word pixels: blanked, not
        # counted. Item sizes come from the HG02 attrs, so height-8 label runs work too.
        main = [k for k in range(len(idxs)) if runs[idxs[k]][1] // 32 > 1]
        canvas_w = sum(dims[k][0] for k in main)
        canvas_h = max(dims[k][1] for k in main)
        g = plate_core.typeset_w(word, canvas_w, canvas_h, FONTS)
        if g is None:
            raise SystemExit(f"'{word}' does not fit {canvas_w}x{canvas_h} in bar {idxs}")
        grid, gw, gh = g
        ox = plate_core.centre(canvas_w, gw) + VALUE_DX.get(pair, 0)  # centred on the pill (rule 16)
        oy = plate_core.centre(canvas_h, gh)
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
    # rule 16: slide the word's OBJ slots so the ink centres on the visible pill
    for word, idxs in SPEC.get(pair, {}).items():
        dx = ATTR_DX.get(pair, {}).get(word, 0)
        if dx:
            for i in idxs:
                ao = pair + 0x10 + i * 8 + 2      # x_attr u16 (bits 0..8 = OBJ x)
                v = rom[ao] | (rom[ao + 1] << 8)
                nv = (v & ~0x1FF) | ((v & 0x1FF) + dx)
                changed[ao] = nv & 0xFF
                changed[ao + 1] = (nv >> 8) & 0xFF
    for a, v in changed.items():
        rom[a] = v
    return runs, changed


def repaint_band(rom: bytearray, pair: int) -> tuple[list, dict]:
    """Rewrite a label's glyph box(es), leaving every other pixel alone: blank each item's
    box to its own modal body index, typeset the English word across the boxes (each shows
    its slice, vertically centred in its own box), and set it in the box's modal ink - or,
    for a transparent-body label sprite, fill + a 1 px outline in the next ink the JP art
    used, matching the JP outlined-white style."""
    labels, runs, _, data_off = hg05.parse(bytes(rom), pair)
    runs = [(data_off + o, ln) for o, ln in runs]
    changed: dict[int, int] = {}
    for word, boxes in BANDS[pair].items():
        item_boxes = []
        pts_cache = {}  # one decode per item: later specs must see earlier blanks
        for spec in boxes:
            item, x0, y0, x1, y1 = spec[:5]
            off, blen = runs[item]
            if item in pts_cache:
                w, h, cols, pts = pts_cache[item]
            else:
                w, h = hg05.item_dims(labels[item], blen // 32)
                cols = w // 8
                pts = [[0] * w for _ in range(h)]
                for t in range(blen // 32):
                    for py, row in enumerate(atlas_codec.dec(rom[off + t * 32:off + t * 32 + 32])):
                        for px, v in enumerate(row):
                            pts[(t // cols) * 8 + py][(t % cols) * 8 + px] = v
                pts_cache[item] = (w, h, cols, pts)
            box = [pts[y][x] for y in range(y0, y1) for x in range(x0, x1)]
            body = spec[5] if len(spec) > 5 else collections.Counter(box).most_common(1)[0][0]
            nz = collections.Counter(v for v in box if v and v != body)
            fill = spec[6] if len(spec) > 6 else (nz.most_common(1)[0][0] if nz else body)
            edge = spec[7] if len(spec) > 7 else (
                nz.most_common(2)[1][0] if body == 0 and len(nz) > 1 else fill)
            item_boxes.append((item, x0, y0, x1, y1, pts, cols, body, fill, edge))
        avail_w = sum(b[3] - b[1] for b in item_boxes)
        avail_h = min(b[4] - b[2] for b in item_boxes)
        # an empty word = blank the box only (the gfx_nameblob convention): the tab strips bake
        # the katakana that must go away without any English of their own being set on them
        g = plate_core.typeset_w(word, avail_w, avail_h, FONTS) if word else ([], 0, 0)
        if g is None:
            raise SystemExit(f"'{word}' does not fit {avail_w}x{avail_h} px in band {pair:#x}")
        grid, gw, gh = g
        ring = [[grid[gy][gx] == 0 and any(
                    0 <= gy + dy < gh and 0 <= gx + dx < gw and grid[gy + dy][gx + dx]
                    for dy in (-1, 0, 1) for dx in (-1, 0, 1))
                 for gx in range(gw)] for gy in range(gh)]
        # A 5 px letter's notch and the 1 px gap between letters sit within 1 px
        # of ink on every side, so the ring floods them solid (the collection tabs'
        # "Etiquette" / "Trade", the OPEN badge): drop ring cells bracketed by
        # ink or ring on BOTH left and right - those are gap columns and counters,
        # not silhouette. (The old all-four-neighbours rule kept border-row gap
        # cells, whose out-of-bounds neighbour counted as open.)
        orig = [row[:] for row in ring]
        for gy in range(gh):
            for gx in range(gw):
                if ring[gy][gx] and 0 < gx < gw - 1 and (
                        grid[gy][gx - 1] or orig[gy][gx - 1]) and (
                        grid[gy][gx + 1] or orig[gy][gx + 1]):
                    ring[gy][gx] = False
        for (item, x0, y0, x1, y1, pts, cols, body, fill, edge) in item_boxes:
            for y in range(y0, y1):
                for x in range(x0, x1):
                    pts[y][x] = body
        woff = plate_core.centre(avail_w, gw) + BAND_DX.get(pair, 0)
        acc = 0
        for (item, x0, y0, x1, y1, pts, cols, body, fill, edge) in item_boxes:
            oy = y0 + (y1 - y0 - gh) // 2
            for cx in range(acc, acc + x1 - x0):  # canvas column -> grid column
                gx = cx - woff
                if not 0 <= gx < gw:
                    continue
                ipx = x0 + cx - acc
                for gy in range(gh):
                    if grid[gy][gx]:
                        pts[oy + gy][ipx] = fill
                    elif edge != fill and ring[gy][gx]:
                        pts[oy + gy][ipx] = edge
            acc += x1 - x0
        for (item, x0, y0, x1, y1, pts, cols, body, fill, edge) in item_boxes:
            off, blen = runs[item]
            for t in range(blen // 32):
                tile = [pts[(t // cols) * 8 + py][(t % cols) * 8:(t % cols) * 8 + 8]
                        for py in range(8)]
                atlas = atlas_codec.enc(tile)
                for b in range(32):
                    changed[off + t * 32 + b] = atlas[b]
        # Apply each band before the next one decodes its tiles: a pair can declare a word
        # plus an empty-word band covering glyph rows the word's own boxes cannot reach (the
        # VS counters' cap sprite sits a row below the box body it completes), and a band
        # re-encodes whole tiles - re-decoding the JP art would undo the earlier band.
        for a, v in changed.items():
            rom[a] = v
    return runs, changed

def repaint_toggles(rom: bytearray, pair: int) -> tuple[list, dict]:
    """Box-limited rewrite: blank only the glyph band, typeset into it, leave the
    pill arcs and every other pixel of the item tiles untouched."""
    labels, runs, _, data_off = hg05.parse(bytes(rom), pair)
    runs = [(data_off + o, ln) for o, ln in runs]
    changed: dict[int, int] = {}
    for word, (bi, ci, bx, by, band_w, cap_cols, adv) in TOGGLES[pair].items():
        grid, gw = plate_core.typeset_adv(word, adv, gfx_font.FONT3)
        ox = bx + plate_core.centre(band_w, gw)
        body_w = runs[bi][1] // 32 * 4
        # (item, canvas-x of its column 0, columns the band may touch)
        for item, x_off, cols in ((bi, 0, body_w), (ci, body_w, cap_cols)):
            if cols <= 0:
                continue
            off, blen = runs[item]
            n = blen // 32
            w, h = hg05.item_dims(labels[item], n)
            cv = [[0] * w for _ in range(h)]
            for t in range(n):
                tx, ty = t % (w // 8), t // (w // 8)
                dec = atlas_codec.dec(rom[off + t * 32:off + t * 32 + 32])
                for py, row in enumerate(dec):
                    for px, v in enumerate(row):
                        cv[ty * 8 + py][tx * 8 + px] = v
            for y in range(by, by + 8):
                for x in range(max(bx, x_off), min(bx + band_w, x_off + cols)):
                    cv[y][x - x_off] = TOG_FACE
            for start, glyph in grid:
                for gy in range(len(glyph)):
                    for gxx in range(len(glyph[gy])):
                        if glyph[gy][gxx] == "#":
                            x = ox + start + gxx
                            if x_off <= x < x_off + cols:
                                cv[by + gy][x - x_off] = TOG_INK
            for t in range(n):
                tx, ty = t % (w // 8), t // (w // 8)
                tile = [cv[ty * 8 + py][tx * 8:tx * 8 + 8] for py in range(8)]
                enc = atlas_codec.enc(tile)
                for b in range(32):
                    changed[off + t * 32 + b] = enc[b]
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
    rows = plate_core.runs_from(orig, changed)
    if rows:
        print(f"-> {len(rows)} runs, {sum(len(r[2]) for r in rows)} bytes")
    if a.tsv:
        header = ["# gfx_hg05plate HG02+HG05 label bars -> English (tools/gfx_hg05plate.py)"]
        for pair in a.pair:
            for word, idxs in bar_words(pair):
                header.append(f"#   pair {pair:06X} items {' '.join(map(str, idxs))} -> {word}")
        plate_core.write_stage(a.tsv, header, rows)
    if a.out:
        open(a.out, "wb").write(rom)
        print("wrote", a.out)
    if a.preview:
        img = Image.new("RGB", (300, 32 * sum(len(bar_words(p)) for p in a.pair)), (40, 40, 40))
        y = 0
        for pair in a.pair:
            labels, runs, _, do = hg05.parse(bytes(rom), pair)
            for word, idxs in bar_words(pair):
                cx = 0
                row_h = 16
                for i in idxs:
                    off = do + runs[i][0]; n = runs[i][1] // 32
                    w, h = hg05.item_dims(labels[i], n)
                    row_h = max(row_h, h)
                    for t in range(n):
                        tx, ty = t % (w // 8), t // (w // 8)
                        for py, row in enumerate(atlas_codec.dec(rom[off + t * 32:off + t * 32 + 32])):
                            for px, v in enumerate(row):
                                if v:
                                    img.putpixel((cx + tx * 8 + px, y + ty * 8 + py), (230, 210, 40))
                    cx += w
                y += row_h
        img.save(a.preview)
        print("preview", a.preview)
    return 0


if __name__ == "__main__":
    sys.exit(main())
