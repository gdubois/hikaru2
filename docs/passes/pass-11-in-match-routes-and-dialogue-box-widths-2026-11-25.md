## Pass 11 - in-match routes and dialogue box widths (2026-11-25)

**The match itself is now reachable cold** - four new routes, each one shot-proven on the JP dump
(`work/g2recon/fp1-fp19`, then re-shot as tour rows in `work/qa/tour_jp/`). All of them ride the
`warp_menu.txt` poke (`--poke 800:0x0202A9A8:6`) and need **no SRAM**: ニューゲーム is offered
without a save, and the only save written is the automatic one at 中断.

- `tools/routes/freeplay_game.txt` - menu -> フリー対局 -> **ニューゲーム** f1626 ->
  **キャラクター選択** (VS board + the opponent portrait row, engine line
  対局相手を選択してください, shot f1900) -> A f2128 -> **対局モード** マニュアル/オートハンデ/
  チャレンジ (f2350) -> A f2430 -> **対局ルール設定** オプション/GO!/サポート with rows
  九路盤 / 5目半 / なし / なし / なし / にぎり (f2600) -> A f2632 -> the **対局** splash card
  (f2800) -> the match screen (f6200: goban + the two player panels, hand cursor holding a stone).
- Start-of-match engine dialogue, all boxed, on that route: bubble f3100, bubble f4700, then the
  wide box page 1 f5000 / page 2 f5450, closed by the A at f5542. 進藤's first stone lands by
  itself ~f6600 (his "thinking" time varies a few hundred frames run to run - the setup screens
  and the dialogue pages do not).
- `tools/routes/freeplay_menu.txt` - **SELECT opens the in-match action menu** (shot f6300): ten
  tile-art buttons in two columns over the right panel - 終局確認 / 投了 / パス / 中断 /
  オプション (left), 待った / 検討 / ヒント / 地合分析 / サポート (right) - the picked one turns
  light blue and the purple box under the panel prints its description **as engine text**. Those
  descriptions are table `0x6CF840` (11 rows, `text/6CF840.tsv`) - already extracted. Down*1 /
  down*2 move the pick to 投了 (投了します。) and パス (1回パスします。) - shots f6600 / f6900.
  In-match keys measured with the same prefix: **B** and **START** ask for the ヒント
  recommendation (「3の七(布)をお薦めします」 in the top-right purple panel), **R** brings up the
  score box in that panel (黒0目 / 白0目 / コミ5目半 / 5目半勝勢), D-pad moves the stone cursor
  and **A** places a stone (the opponent answers; his reaction bubble 「ここは定石通りっと。」 is
  `work/g2recon/fp14` f8300). L toggles panel state (not pinned down).
- `tools/routes/freeplay_resign.txt` - 投了 commits with **no confirm dialog** (f6648): the board
  closes, an end dialogue over 進藤's bust (f7000), a purple commentary box over コナミ's bust
  (f7400), then the **result screen** (f7800, all engine text: フリー対局 / 進藤ヒカル ●―― /
  コナミ ○―― / 1手完 / 黒中押し勝ち / SCORE -1080).
- `tools/routes/freeplay_quit.txt` - 中断 (down*3, f7152) also has no confirm: it writes a save
  by itself (bottom engine line セーブが完了しました) and lands on **ファイルセレクト** (f7500:
  the stored record 進藤ヒカル ● 0 / コナミ ○ 0, 九路盤 / 5目半 / 互先, slot badge 01); one more
  A at f7756 backs out to the main menu (f8100).

**Box widths - the width gate for the dialogue block** (`0x6B26A0-0x6DE454`), measured off the
shots, tiles = 8 px, "inner" = the fill area the glyphs are drawn into:

| box | inner px | tile columns x rows | observed line |
|---|---|---|---|
| wide bottom dialogue (bust + yellow box) | 204 x 58 (bordered box x16-223) | 25.5 x 7.25 | 14 glyphs on one line, wraps ~17-18 |
| speech bubble (panel tail, no bust) | 138 x 36 | 17.25 x 4.5 | 2 lines, longest 8 glyphs |
| purple menu-description box | 146 x 28 | 18.25 x 3.5 | wraps at 10 glyphs (18-char row) |
| purple commentary box (bust + text) | 216 x 67 | 27.0 x 8.4 | wraps at 18 glyphs (12 px pitch) |
| purple score/地合 panel | 84 x 52 | 10.5 x 6.5 | 5 glyphs max (黒0目, コミ5目半) |

Engine full-width SJIS pitch is **~11.5-12 px** (a 14-glyph line spans 161 px; the column-profile
autocorrelation peaks at lag 12-13, and the 18-char lines already in the corpus fit the 216-px
box). So the dialogue box's usable width is **18 full-width cells a line** - 36 half-width cells.
The ten menu buttons are tile art, not text: they join the graphics-text list next to game 1's
`パス/終局/投了/中断/待った/初手` bar (that bar's ROM family is documented in `../hikaru` pass 13).

**Tour**: `tools/qa_tour.py` `SCREENS` gained `freeplay_game` / `freeplay_menu` /
`freeplay_resign` / `freeplay_quit` (16 rows now). The full run
(`--rom "rom/Hikaru no Go 2 (Japan).gba" --out work/qa/tour_jp`) is green - all 16 sheets built,
the four new ones read tile by tile, and the 12 old rows still land (spot-read `menu_warp`).
