# Graphics containers (game 2)

Everything below was measured on `rom/Hikaru no Go 2 (Japan).gba` on 2026-11-25. Game 1's
`../hikaru/docs/re/graphics.md` is the method (atlas records, DMA-to-VRAM proof); its numbers are not
this dump's.

## Container families

Magic counts (`tools/romkin.py`, byte-exact `re.findall(b"HG" + bytes([n]))`):
HG01 276, HG02 1333, HG03 590, HG04 285, HG05 1333, HG06 941.

Byte-exact parser results, not grep inference:

| family | game-1 tool | on this dump |
|---|---|---|
| HG03 | `tools/shared/tools/hg03.py` | **parses unchanged**: `hg03.py list ROM` walks the type-03 records; `tools/shared/tools/blobs.py <PRAM dump> ROM` finds 264 HG03 palette blobs, one of them live in the name-entry screen (`F441B4`, `160x16`, loaded at PRAM `0x340`). |
| HG04 | `tools/hg04.py` | **parses unchanged**: 277 records, both `bpp=4` (32 B chunky tiles) and `bpp=8` (64 B tiles). First records at `0x80E9A0` (blocks=5, bpp=4) and `0xF447D0` (blocks=740, bpp=8). |
| HG01 | - | same 16-byte header shape as HG03 by static grep only; not parsed. |
| HG02 | - | magic `HG\x02\xCD` (4th byte `CD`, hence game 1's constant mismatch). Grammar in "HG02+HG05 label pairs" below; parsed by `tools/hg05.py`. |
| HG05 | - | **parsed** (`tools/hg05.py`): label-pair glyph/art runs, verbatim 4bpp planar tiles - see section below. HG06: still untouched. |


**Solved 2026-11-25: game 2 pairs records by ADJACENCY, no pointer table.**
`tools/hgptrscan.py ROM` scans every aligned u32 for pointers (bus/flag/raw forms) landing on an
`HG<1..6>` header: 4758 headers, 120 slots, **zero runs >= 3 consecutive slots** - no table analogue of
game 1's `0x2CF250` exists. Instead the loader walks record chains in order and the pairing lives in the
headers themselves (proved on 5/5 sampled pairs, `tests/test_hgbank.py`):

- chain shape in a bank: `HG01[map w,h][entries w*h u16] -> HG04[blocks,bpp,flags,size]`, adjacent or with
  small gaps; HG03 palettes sit near their atlas.
- **HG04 `flags` is the byte offset where the record's tiles land in the loaded tile pool**; a map entry's
  10-bit tile index is a pool index, so the atlas-local tile is `tile - flags//(32 if bpp==4 else 64)`
  (HG04@F447D0: flags=0x200, base 8, map entries 8..747 for 740 blocks; HG04@EDD490: flags=0x2800, base
  160; 4bpp HG04@EDC990: flags=0x1000, base 128). 4bpp blocks are 64 B = two 8x8 chunky tiles
  (`t` -> `payload + (t//2)*64 + (t%2)*32`); 8bpp blocks are one 64 B tile, 1 byte/pixel.
- The renderer is `tools/hgbank.py ROM --scan LO HI --pal PALDUMP --out DIR [--gray]` (one PNG per
  composed map), and it decodes every title/attract/menu record correctly first try.

`tools/hgmap.py` (game 1) is NOT applicable here beyond the shared map-word rules; leave it as a worked
example.

## Compression

Game 2 **does** carry LZ77, unlike game 1's graphics:
`python3 -X utf8 tools/gbagfx.py lz ROM --out work/g2recon/lz` -> **2,136 blocks, 63,273 bytes**
(10 s). Small relative to 16 MB, so the bulk of the art is still stored raw - but a future strip must
check the LZ corpus for any tile it cannot find in the image.

## DMA-to-VRAM proof, first screen (name entry)

Route `tools/routes/name_entry.txt` (cold, 1,016 frames) reaches the name-entry screen; dump with
`--dump vramfull:0:131072=v_name.bin --dump palette:0:1024=p_name.bin`, then:

- `tools/vramfind.py v_name.bin ROM` -> `tools/vramsum.py`: **2,107 matched VRAM blocks, 2,060 of them at
  exactly one ROM address**, clustered in `0xF441F4`-`0xF4FFE0` (1,473) and `0xF50000`-`0xF55B50` (613).
- `tools/lzmatch.py v_name.bin ROM work/g2recon/lz` (CHUNK=64): of 1,124 non-flat 64-byte tile blocks,
  1,059 are verbatim in the ROM image, **65 absent**, and **0 of those 65 appear in the LZ corpus** -
  those tiles are composed at run time, not stored.
- The atlas record covering the cluster: **HG04 at `0xF447D0`**, `blocks=740 bpp=8 len=0xB900
  payload=0xF447E0-0xF500E0`; its palettes are HG03 records at `0xF44164` (`128x32`) and `0xF441B4`
  (`160x16`, the live one).

**Corrected by pass 26.** That atlas reading is wrong for this screen: its PPU state at f1015 is
`DISPCNT = 0x1740` - a byte-per-pixel world whose VRAM `0x0-0x7FFF` the engine blits art into, no
HG04 atlas in play. (Pass 26 read the bits as "mode 2, OBJ off"; pass 31 re-read them as
mode 0 + BG0-BG3 + OBJ on and proved OBJ live with `tools/regscan.py` - see §Redraw pipeline pass
31. The blob model below stands either way: it came from the fill sweep, not from the mode bits.)
Painting the entire HG04 `0xF447D0` payload
changes 0 px of the frame, and the VRAM blocks that matched verbatim are stale copies. The art is a
raw blob, `0x812000`-`0x81C000`: 64-byte tiles, one byte per pixel, indices 0-15 (`6` button face
/ 198, `5` panel grey around the pill / 148 - *not* the pill face, see pass 50 - `7` ink / 41,
`1`/`4` glyph anti-alias). `tools/gfx_blobpaint.py 0x812000 0x81C000 0x40`
(one boot per tile) gives the tile -> screen-cell map, kept in `tools/nameentry_tiles.txt`: the mode
buttons sit at `0x814240`-`0x814980`, the kana grid at `0x815000`-`0x81B800`, the portrait at
`0x812600`-`0x8127FF`, the selection ring at `0x813580`/`0x8135C0`; the *selected* `男`/`女` pill
is the one exception, HG02+HG05 pairs `0x822FF0` + `0x8230F0` (items `0x823030`/`0x823070`,
`0x823130`/`0x823190`) - redrawn by pass 31, §Redraw pipeline pass 31. Repaint tool:
`tools/gfx_nameblob.py` (box -> blank to the face index, inside each capsule row's face span only -
the capsule chrome outside that span stays byte-identical; pass 26 blanked flat to 5, the panel
grey, which darkened the pills - fixed in pass 50).

## Title card split (proven 2026-11-25)

- The sky/cloud backdrop and the name-entry panel bank are HG04 `0xF447D0` (adjacent HG01 map `0xF441E4`,
  palettes `0xF44164`/`0xF441B4`) - in-place editable tile art.
- The brush logo, `PUSH START BUTTON` and the © band on the f4400 card are **runtime-composed OBJ**, not
  verbatim ROM tiles: sentinel-painting the HG04 `0xEF17C4` payload (whose tiles matched VRAM tile 29 by
  8-byte stride in `tvhits.txt`) changed nothing on screen - the 8-byte matches were incidental. The OBJ
  tile region (VRAM 0x10000+) is fed by a DMA conversion routine at `0x08007FC0`-`0x08008194`
  (`tools/vram_trace.py` on the VRAM 0x10AC0 window: 32-byte DMA3 copies from a work buffer at
  0x081C0000, source pool base + 0x0C8C indexed table); its sources are the **HG02+HG05 record pairs**
  (HG02 = per-label 8-byte descriptor list with x/y, HG05 = 4bpp glyph data + 8-byte per-glyph headers),
  e.g. `0xEF1AC4`+`0xEF1B14`, `0xEF2744`+`0xEF2794`, `0xF500E0`+`0xF50188`. The payloads are **verbatim
  hardware tiles** - the "conversion" is placement only, decoded under "HG02+HG05 label pairs" below;
  which run spells which on-screen string is still a phase-5 engine-spike item.
- lzmatch on the f4400 title VRAM: 482 non-flat 64 B blocks, 63 absent from the image, **0 of 63 in the
  LZ77 corpus** - the runtime-composed pieces are not LZ'd, they are converted by the routine above.

## Graphics-text survey (tile-drawn Japanese, reachable screens)

Composed maps of the `0xED0000`-`0xF05300` bank (`tools/hgbank.py --scan`, shots in
`work/g2recon/banks2/`), one entry per Japanese element:

| record pair (map + atlas) | content | action |
|---|---|---|
| `EDC908`+`EDC990`, `EDCB60`+`EDCBE8`, `EDCF38`+`EDCFC0`, `EDD190`+`EDD218` (30x2, 4bpp) | mode-menu item bars: `成績管理` etc. | **not these** - the live bars are HG02+HG05 label pairs, see §Redraw pipeline pass 19 |
| `EDD3E8`+`EDD490`, `EDDAE0`+`EDDB88` (19x4) | SCORE panel (EN baked, JP label area) | check for JP |
| `EDDF98`+`EDE0E8`, `EDF8F8`+`EDFA48` (10x16) | attract Hikaru portrait | art, no text |
| `EE11B8`+`EE124C` (22x3) | `オプションモード` bar | redraw |
| `EE5E2C`+`EE610C`, `EE681C`+`EE6CDC` (30x12/20, 4bpp) | stat/score panel frames | mostly frame, no text |
| `EE895C`+`EE8AD8`, `EE9568`+`EE96E4` (14x13) | result panels | redraw any JP |
| `EEAC34`+`EEB0F4` (30x20) | attract logo screen: `ヒカルの碁` brush + `HIKARU no GO 2` + KONAMI box + top © line | keep brush (ruling 11), redraw © |
| `EECA44`+`EECF04` (30x20) | `Konami Computer Entertainment Japan` splash | already EN |
| `EEE594`+`EEEA54` (30x20) | © credits screen: `ほったゆみ・HMC・小畑健・ノエル / 集英社・テレビ東京・電通・スタジオぴえろ` | redraw JP lines |
| `EF1304`+`EF17C4`, `EF18D4`+`EF1A74`, `F05250`+`F054B8` | 1-4 tile blanks | none |
| `EF4B44`+`EF4D20` (10x23) | grid backdrop | none |
| `EF7EB0`+`EF8280` (15x32) | attract portrait art | none |
| `EFE950`+`EFEAC8` (18x10) | title-card manga panel art | art; check embedded JP |
| `F00E18`+`F01080` (30x10) | more attract faces | none |
| `F441E4`+`F447D0` (30x25) | NOT the name-entry screen (mode 2, see §DMA-to-VRAM proof, pass 26); it is the title backdrop's atlas | none here |
| blob `0x812000`-`0x81C000` (no container header) | name-entry art: mode buttons, keyboard grid, portrait, selection ring - 64-byte tiles, byte per pixel | mode buttons redrawn (pass 26); kana grid kept as the input method |
| HG02+HG05 `0x822FF0` + `0x8230F0` | name-entry `男`/`女` toggle pills (glyph + pill arc/trim, same tiles) | redrawn pass 31 - box-limited band rewrite, §Redraw pipeline pass 31 |
| HG02+HG05 label pairs (e.g. `EF1AC4`, `EF2744`, `F500E0`, `F54AF0`, `F54E90`) | engine-composed OBJ labels/art | tile format decoded; per-string composition open |

Reachable now (`rankrec.txt`, `options.txt`, pass 04 follow-up): the 成績管理 rank screen (opponent names
`進藤ヒカル / 和谷義高 / 伊角慎一郎 / 福井雄太` and portraits are baked 8bpp tile art - redraw targets; the
VS/0勝0敗0分 rows are HG04 too) and the オプション screen (`名前変更 / バックアップ初期化 / キー配置` bars,
same 4bpp bar family). Menu entries reached (pass 05): キャンペーン / フリー対局 / サーバイバル mode entry
screens (NEW GAME / LOAD bars, 4bpp family). Still unreached: mode internals, in-game dialogs.

## HG02+HG05 label pairs: format decoded (2026-11-25, `tools/hg05.py`)

**There is no bit transform.** HG05 runs are already hardware tiles; the engine copies them
verbatim, which is why the `0x08007FC0` trace is 32-byte DMA3 units. All that is left is placement.

- HG02 @`off`: `48 47 02 CD`, u16 count, u16 first-tile, u16, u16, u16 0, `CD CD`, then **count
  8-byte items `[u16 attr1][u16 attr0][u16 OBJ attrs][u16 0]`** - the OBJ attribute words the
  composer writes into OAM (`attr1` = x/shape/size, `attr0` = y/mosaic/flip) and the OBJ tile index
  in the third word (`& 0x3FF`, with the palette-bank/flip bits above it).
- HG05 immediately after (at `off + 16 + 8*count`): `48 47 05 00`, u16 count, u16 `CD 04`, u16 ?,
  **u16 total run bytes**, u16 count, `CD CD`, then **count `[u32 data offset][u32 length]`** items,
  then the runs. Item *i* of HG05 belongs to item *i* of HG02.
- A run of `length` bytes is `length/32` consecutive 4bpp planar 8x8 tiles, landing at OBJ VRAM
  `0x10000 + (tile index + k)*32`. Item ranges pack with no gaps (tile indices are allocated
  back-to-back: `0xF54AF0` = 2+8+8+8 tiles at `0x250,0x252,0x25A,0x262`).
- **Do not take the OBJ palette bank from the third word.** For the menu label pairs its bits
  10-11 (the 4bpp bank field) read 0 while bits 12-15 read `0xC`, and the glyphs actually resolve
  through OBJ bank **12**: the plate nibbles match the shot pixels only under that bank (index 3 =
  292929, 4 = 393939, 15 = FFFFFF - `work/gfx/p97/{menu,mgmt}/*/f002000_{vram,palette,oam}.bin`,
  pass 97). Bank 12 is byte-identical at the main menu and the Management submenu, so one declared
  ink index covers both screens. `tools/pillboxes.py`'s `ink_index` reads bits 10-11, so its
  plate-ink guess is wrong for these pairs and falls back to the shot colour; that table's rows are
  shot-verified, which is what keeps it honest.

Byte-exact against the committed f4400 VRAM dump `work/g2recon/tv.bin` (pinned in
`tests/test_hg05.py`, reproducible with `hg05.py ROM decode OFF --vram work/g2recon/tv.bin`):
pair `0xEF1AC4` regenerates VRAM `0x10000-0x103C0` (30 tiles) and pair `0xEF2744` regenerates
`0x10AC0-0x10FA0` (39 tiles) - every tile matches. In a live f4400 replay the 26 tiles of pair
`0xF54AF0` sit at OBJ tiles `0x250-0x269` = VRAM `0x14A00-0x14D40` block-for-block, and painting
those blocks changes the on-screen band, which proves the objects read them.

What the runs hold (renders: `work/g2recon/hg05*_f54e90*.png`, `hg05big_*.png`): `0xEF1AC4` = the
©-page rules dashes; `0xF54AF0` = the dithered band panel, not glyphs; `0xF54E90` (4/32/32/32
tiles, OBJ attrs flipped) and the 64-128-tile runs of `0xF500E0` render as 8px-tall glyph strings
and larger label art. The tile *format* is settled; which cell the engine picks per character, and
the OAM x/y it assigns, is the composition item under "Still open".


## Redraw pipeline: the in-match menu bars (pass 15, 2026-11-25, `tools/gfx_hg05plate.py`)

The ten SELECT-menu action bars (終局確認 / 投了 / パス / 中断 / オプション | 待った / 検討 /
ヒント / 地合分析 / サポート) are **NOT** the 4bpp HG04 bar family the survey guessed for the
title/menu screens, and pass-11's "tile art" is imprecise: on the live match menu
(`routes/freeplay_menu.txt`, proof shots f6300/f6600/f6900) the pill *shapes* are BG/OBJ but
the *labels* are **HG02+HG05 OBJ label art** — the engine composes them as OBJ, exactly the
`0x08007FC0` DMA mechanism above. Attribution (vramfind + `objmap.py --runs` on the f6300
VRAM/OAM/palette dumps): all ten labels come from **one** label pair,
`HG02 0xB736CC + HG05 0xB7376C` (tile bytes `0xB7380C-0xB7456C`, `0xC80` = 3424 B), as **18
OBJ sprites** (some bars split across 2-3 sprites). The 18 items, their OBJ tile index, and the
10-bar grouping in on-screen left-to-right order live in the `SPEC` table of `tools/gfx_hg05plate.py`.

Two facts that make the swap safe, both pinned on the shipped dump:
- the label OBJ tile bytes are copied **verbatim ROM→VRAM** (`0xB73F4C` → OBJ tile `0x28a` etc),
  and are **byte-identical in the highlighted and normal states** (OBJ tile `0x27c`/`0x28a` in
  the f6300 highlight frame == the f6600 normal frame). The highlight recolours only the pill
  behind the text, so one edited tile repaints **both** states; no per-state tile duplicates exist.
- therefore an **in-place same-size** swap that reuses the JP glyph's own palette indices cannot
  shift any colour (highlight included).

Pipeline (`gfx_hg05plate.py`, sibling of game 1's `gfx_plate.py`; reusable for every HG02+HG05 plate — the name/rank bars next):

    python3 tools/gfx_hg05plate.py ROM --pair 0xB736CC --out SCRATCH.GBA --tsv STAGE.tsv
    python3 tools/shared/tools/gfxpatch.py patch ROM STAGE.tsv SCRATCH.GBA   # byte-identical

Per bar it reads the HG05 run, decodes each item's 4bpp tiles (`atlas_codec`), blanks the glyph
box to OBJ-transparent index 0, typesets the English word centred in the bar canvas with the
house caps (`gfx_font`, GLYPHS→FONT4→FONT3 shrunk to fit), and re-encodes with that bar's **modal
JP ink index**. Item size = tile count (this family is height-16 two-row sprites, single tile =
8x8); left-to-right order is declared in `SPEC` because HG02's own x/y are group-relative and do
not match the composed OBJ boxes. Item geometry and the `0xB7376C` tile window are the only
game-2 facts; the algorithm is generic.

Final labels (glossary v0.3 + pass-11 naming; nothing shortened — every word fits its bar):
**END GAME / RESIGN / PASS / PAUSE / OPTIONS / UNDO / REVIEW / HINT / SCORE / SUPPORT**.
Shot proof: `work/gfx/p11/en/scratch_gba_f006{3,6,9}00.png` — 10/10 English, both highlight
states colour-correct, no artifacts. Test: `tests/test_gfx_hg05plate.py` (in-place, palette-safe,
stage round-trips through `gfxpatch`).

## Redraw pipeline pass 19: menu, mode-entry, management and options bars (2026-11-25)

The same pipeline (`tools/gfx_hg05plate.py`, now a pair-keyed `SPEC`) painted four more
families. Attribution recipe per screen: `mgba_run.py --probe F --dump vramfull/palette/oam` on
the proven frame, `tools/gfx_pairscreen.py VRAM.BIN ROM` (index the dump's 32-byte OBJ blocks,
match every HG02+HG05 pair's runs against them), `objmap.py --runs` for the boxes, then
`tools/gfx_pairrender.py ROM O.BIN PAL.BIN OUT.PNG PAIR..` to read each pair's items in OAM
(y,x) order - the Japanese text and the left-to-right item order (`SPEC` needs that order; HG05
item order is right-to-left in all four families).

| family (proven frame) | label pairs | canvas per bar | painted words |
|---|---|---|---|
| main menu mode bars (menu f2100) | `0xF71B30` `0xF717E0` `0xF71490` `0xF71140` | 96 px = 3 x 32x16 | CAMPAIGN / FREE GAME / SURVIVAL / MANAGEMENT |
| mode-entry bars (champion/freeplay/server f2200) | `0x8692D0` `0x869560` `0x8697F0` | 72 px = 2 x 32x16 + 1 x 8x16 | NEW GAME / LOAD / LINK GAME |
| management submenu (mgmt f2100) | `0xF72300` `0xF71E80` `0xF720C0` `0xF725D0` | 80 / 64 / 64 / 64 px | COLLECTION / RECORDS / GAMES / OPTIONS |
| options screen (options f2550) | `0xEE219C` `0xEE235C` `0xEE26AC` | 48 / 96 / 56 px | RENAME / ERASE DATA / KEY SETUP |

Words follow `glossary.md` (RENAME, ERASE DATA, 棋譜 = GAMES - REPLAY is an Avoid) and
`docs/style-guide.md` (フリー対局 = FREE GAME, 通信対局 = LINK GAME). One shortening is physical,
not editorial: 碁石コレクション's plate is 80 px and `STONE COLLECTION` needs 95 px in the house
5x7 caps, so that bar reads COLLECTION. `0xF71140` (MANAGEMENT) doubles as the management
submenu's title bar, and `0x8692D0`/`0x869560` serve all three mode entries.

Palette-safety re-proved per family, as in pass 15: the label runs sit at the same VRAM
addresses with identical bytes in both highlight states (menu f2100 == the warp f1100 frame with
the highlight moved; mgmt f2100 == f2400 with 成績管理 highlighted), so the pill recolours and
the label tile never changes. Stages: `patches/gfx_{menu,entry,mgmt,options}_bars.tsv`
(catalogue rows `g05`-`g08`). `tests/test_gfx_hg05plate.py` now runs for every `SPEC` pair and
also fails if a shipped stage no longer matches the table.

Side facts from the same probes:
- The HG04 atlas at `0xEE124C` declares `tiles=0xF40`, so it ends at `0xEE219C`; the three
  options label pairs start exactly there (the survey's old `+0x1F90` claim in `g02` covered
  them and has been trimmed).
- 成績管理's right-panel words are **BG atlas art, not label pairs and not engine text** (pass 23
  proved this; the pass-19 note here said "engine-drawn text", which was wrong): the panel is one
  HG01 map `0xEDDF98` (10x16 cells, 80x128 px, at screen x=160 y=19) with its adjacent HG04 atlas
  `0xEDE0E8`. Its baked words are RANK (already English in the shipped art), 通算成績,
  キャンペーン**達成度** (not 成績) and 問題達成度; the portrait OBJs (`0x810DD0` family) sit on top
  of it, and 0勝/0敗/0分 and the name are engine text. See §Redraw pipeline pass 23.
- The mode-entry **title banners** are BG plates too (HG01 `0x9AF9D4` / `0x866C6C` / `0xE8F8FC` with
  their HG04 atlases), not the label pairs `0x867490`/`0x828210`/`0x9B08F4`/`0xEABDC0`: on champion
  f2200 `tools/gfx_pairscreen.py` shows those pairs only half-live (1 item of 2, 1024 B at VRAM
  `0x10C00`), and `tools/sentinel.py` maps the whole visible plate - trim, end orbs, glyphs - out of
  the atlas windows. The options banner is the same family: HG01 `0xEE11B8` + HG04 `0xEE124C`.
  Both families are painted; see §Redraw pipeline pass 23.


## Redraw pipeline pass 23: title banners, options banner, panel words (2026-11-26, `tools/gfx_hg04plate.py`)

Three families of words that are **baked into BG tile art** - a different container pair from the
OBJ labels of passes 15/19: each is an HG01 map record (magic `HG\x01\x00`, 16-byte header: w, h,
tile indices with the usual flip/palette bits) immediately followed by its HG04 atlas (`HG\x04\x00`,
chunky 4bpp blocks of 32 B per tile via `atlas_codec`, or raw 8bpp bytes - 64 B per block either
way).

| family (proven frame) | HG01 map + HG04 atlas | plate | words |
|---|---|---|---|
| mode-entry title (champion / freeplay / server f2200) | `0x9AF9D4`+`0x9AFA94`, `0x866C6C`+`0x866D00`, `0xE8F8FC`+`0xE8F990` (4bpp) | 176x32 / 176x24 px at screen (32,21) | CAMPAIGN / FREE GAME / SURVIVAL |
| options title (options f2550) | `0xEE11B8`+`0xEE124C` (8bpp) | 176x24 px at screen (32,20) | OPTIONS |
| rank-records right panel (rankrec f2450) | `0xEDDF98`+`0xEDE0E8` (8bpp) | 80x128 px at screen (160,19) | TOTAL / CAMPAIGN / PROBLEM (RANK was already English) |

Attribution recipe, per screen (no PPU-register guessing): `mgba_run.py --probe F --dump
vramfull:0:0x20000` + `palette`, then `tools/gfx_atlaslive.py VRAM.BIN ROM LO HI` - the HG04
payloads whose 64-byte blocks sit verbatim in VRAM are the records that frame shows;
`tools/hgbank.py ROM MAP --pal PAL --out DIR` renders the plate. The screen box comes from
`tools/sentinel.py ROM --route R --shot F --from LO --to HI --step 0x20` (0x40 for 8bpp): every
atlas window it colours in lands on one screen box, which fixes the plate's origin exactly
(champion atlas window `0x9AFDA4` lands at (48,29), so the plate origin is (32,21)). Live palette
per plate: pair the composed grid with the shot at that origin and take each index's modal shot
colour - the map words' palette bits are not what the frame uses, so the pairing is the ground
truth (champion plate body index 11 renders (255,198,99); its glyphs are index 1 = black).

Painting (`tools/gfx_hg04plate.py`, `SPEC` keyed by the map record): compose the plate from the map
cells, blank each declared word box to the plate's own body index, typeset the house caps centred in
the box, write the JP word's own ink/outline indices, re-encode the touched blocks in place. The
boxes are the measured JP ink bands, kept clear of the plate's trim, its end orbs and the panel's
border; the freeplay/server plates were diffed against each other to pin the JP bbox (x 33-144,
rows 2-20 - identical art everywhere outside the word). A block referenced by more than one map cell
must come out identical from every copy, so a box can never half-paint shared art: the panel's
repeating beige block (`0xEDE3B8`, 11 uses) is why `Problem`'s box stops at x=56 and why that record
paints at 1x house caps, which also match its own baked RANK.

Copy: the mode words take the main-menu bar forms (CAMPAIGN / FREE GAME / SURVIVAL) - `CAMPAIGN MODE`
needs 154 px in the 130 px straight run of the plate and the other two full names fit even worse, so
the banner shows the bar word alone. 通算成績 = TOTAL is game 1's own form (`../hikaru/text/script.tsv`
slot `0x6842c`); 達成度 has no game-1 form and its `%` value sits directly under each label, so the
panel reads CAMPAIGN / PROBLEM. Stages `patches/gfx_title_banners.tsv` (3,968 B in 14 runs),
`patches/gfx_options_banner.tsv` (2,560 B in 4 runs) and `patches/gfx_rankrec_panel.tsv` (3,328 B
in 9 runs); catalogue rows `g09`-`g11`, and `g02`'s survey claim on `0xEE124C+0xF50` is dropped here,
because that record is the options plate and not title-screen art;
`tests/test_gfx_hg04plate.py` pins in-place + palette-safety per record and fails if a shipped stage
no longer matches `SPEC`.

Battery after this pass (18 rows, EN sha `4555f164…`): only the five screens that carry these plates
moved - champion 711 -> 2060 px, freeplay 1391 -> 3178, server 711 -> 2026, options 1717 -> 3021,
rankrec 3981 -> 5249. Every other row is what pass 19 measured (`boot`/`title`/`name_entry`/
`collection` SAME; `menu`/`menu_warp` 2908, `mgmt` 3157, `freeplay_quit` 2908, `freeplay_game` 394,
`freeplay_menu` 4982, `freeplay_resign` 779, `confirm_dialog` 1776, `campaign_tutorial` 2469).

## Redraw pipeline pass 31: the name-entry gender toggle - BOY / GIRL (2026-11-26, `tools/gfx_hg05plate.py` TOGGLES)

**Carrier.** The two toggle pills are HG02+HG05 OBJ pairs: `0x822FF0` (male - cap item `0x823030`
8x16 + body item `0x823070` 16x16) and `0x8230F0` (female - `0x823130` + `0x823190`), the four
items contiguous at `0x822FF0`-`0x823210` between the name-chain code pair (`0x822D90`) and the
menu-bar family (`0x823210`+). Each item bakes its half of the pill - face index 0 under the
object's OBJ attribute palette plus the arc/trim - and the `男`/`女` glyph band rides rows 4-14 of
the body item. That is why `gfx_hg05plate`'s whole-item rewrite was forbidden here.

**Attribution (settles pass 26's "mode 2, OBJ off").** `DISPCNT = 0x1740` at f1015 decodes
mode 0 with BG0-BG3 **and OBJ on**; pass 26 read it through the `ppu_regs` bus-view the tool
itself warns about. `tools/regscan.py ROM --route tools/routes/name_entry.txt --frames 1015
--dispcnt-bit OBJ` moves 839 px (the two pills, the name box, the portrait ring); `tools/objmap.py
--runs` decodes a live OAM at f900/f1015/f1060. `tools/gfx_pairscreen.py` on f1015/f1060 dumps:
`0x822FF0` is half-live at f1015 (its body tiles at VRAM `0x13F80`/`0x14000`) and `0x8230F0`'s
body is live at f1060 - **the selected state's pill is the live OBJ; the other is absent**.
Painting proves it from the other side: male-pair paint moves exactly the selected pill (52 px at
x[41,51] y[30,37], f900 and f1015; 0 px at f1060) and female-pair paint is its mirror (60 px at
x[58,71] y[30,37], 0 px at f1015). Sentinel sweeps over the whole blob `0x812000`-`0x81C000`, the
chain pairs and the entry-bar family move **0 px** on either pill box: the unselected pill has no
verbatim-ROM carrier - it is composited from another source at runtime - so this stage repaints
the selected-state pills only, which is what the screen shows. Both pairs always load together
(boot/title/menu guard probes: 0 px at f330, f2100, f4400).

**Mechanism.** `TOGGLES` in `tools/gfx_hg05plate.py` (same tuple shape as `SPEC`) triggers a
box-limited band rewrite: only the band columns of the body item are re-encoded, every other byte
of both items is untouched, unused glyph columns are zeroed - index 0 under the OBJ attribute
palette *is* the pill face, the same blanking trick `gfx_nameblob` uses on the blob - and glyphs
use the shipped ink/outline indices 7/6. GIRL's 14-px word centred in the band bleeds two columns
into the neighbouring cap item, so the stage also clears that tile's `女` remnants (its arc is
outside those columns). Blank-to-face runs encode as all-zero planar words, so the rewrite never
writes the face index into OBJ-atlas bytes. `typeset` picked up a real bug fix on the way: `advs`
includes the final letter's trailing advance, so centring sat one unit right of true centre -
the shipped `SPEC` bars are byte-identical after the fix (the pair tests pin them).

**Copy.** BOY / GIRL - game 1's shipped tokens (`0x687410` / `0x687414`; its engine also prints
the same tokens on its own toggle buttons, kerned). 5x7 house caps: BOY 12 px, GIRL 14 px in the
14-px band - legible 1x on `work/gfx/g21/shot_en_f1015.png` and `shot_en_f1060.png`, trim intact.

**Stage, tests, battery.** `patches/gfx_nameentry_gender.tsv` (320 B in 2 runs: `0x823070+0x80`,
`0x823130+0xC0`), catalogue row `g01` restaged. `tests/test_gfx_hg05plate.py` now covers
`SPEC ∪ TOGGLES` (in-place, palette-safe - new values inside each pair's JP nibble set - run-window
containment, and shipped-stage agreement). Battery expectation: `name_entry` keeps the pass-26
459 px diff at f900/f1015 but its bbox grows from x[121,220] y[116,123] to x[41,220] y[30,123]
(+52 px of BOY band), the female-state shot gains 60 px at x[58,71] y[30,37], and every other
row is untouched. (After pass 50 - capsule-span blanking plus the ruling-13 blanking of the HIRAGANA/KATAKANA
pill labels - the pill stage is 259 B and the `name_entry` row is 311 px x[41,219] y[30,123],
`name_entry_female` 319 px.)

**Bug-4 follow-up (pass 50): the *unselected* gender pill is blob art, and stays JP.** pass 31's
"no verbatim carrier" holds only for HG05 pairs - its sweep booted the kana-state panel, but the
e05 keyboard (ruling 13) blits different panel tiles. In the gender row dark pills the visible
strokes mix values `6` (dark) and `13`/`14`/`15` (bright) over the `5` face, and the pill rim
shares those same values inside the pill cells. Neither pill is fully tile-local: the pieces
above/beside the middle row sit in single-cell tiles (`0x815280`/`0x8152C0`/`0x815300`/`0x8157C0`
male, `0x815340`/`0x815380`/`0x815740`/`0x815780` female) but each kanji's core strokes (x40-47
y32-38 male, x58-71 y32-38 female) are drawn from shared panel tile `0x8156C0`, whose 0x40 bytes
re-blit ~17 times over the panel (blanking its 15 bright bytes moves 254 px, x32-230 y32-118).
The coordinator's bounded art attempt - blank the kanji inside rim-safe boxes and typeset
BOY/GIRL from local bytes only - fails both ways: unerasable core strokes leave kanji residue and
rim-safe boxes cannot hold, because rim pixels share stroke values (`work/gfx/p48/b4/
gender_pair_f1015.png`, `gender_pair_f1060.png`, patched vs stock). Parked with the OBJ-path
code-patch as the proposed option: `docs/decisions.md` 14. The whole gender row is a state swap:
e05 male f1015 vs female f1060 differs at 967 px, x[37,110] y[20,41].

## Redraw pipeline pass 33: the corner tags, the survival banners, the 平均ポイント bar (2026-11-26)

**A plate can only hold a word where its atlas blocks are its own.** An HG01 map reuses blocks:
the 240x16 corner-tag strips (`0xEAE528` 碁石コレクション, `0xE8CDF0` サバイバル) give the JP word
11 / 8 blocks and one shared blank block for every cell after it, so new glyphs are confined to
cells 0-9 (80 px) and cells 1-7 (56 px - cell 0 rides the shared body block). That is why the
stone-browser tag reads COLLECTION (pass 19's ruling for the same phrase) rather than STONE
COLLECTION (95 px at 1x), and why the 176x24 survival course banners (`0xE8D82C` EASYコース,
`0xE8E010` NORMALコース, `0xE8E8F4` HARDコース, `0xE8F098` EXTRAコース, `0xE8D088` コースセレクト)
lose the noun COURSE: only 72-96 px of each is unshared plate. `gfx_hg04plate` now refuses a box
that crosses shared art, and a record may carry a wider *blank* box (9th field) so the Japanese
ink can be cleared from cells the English word may not paint - blanking every cell of a shared
block identically keeps the atlas consistent.

**Pair item sizes are OAM attrs, not tile counts.** `hg05.item_dims(label, tiles)` (SIZES keyed
shape/size: shape bits ride label[0]>>14, size bits label[1]>>14) - the old `tiles * 4` x 16 guess
is only right for the height-16 bar families. Mixed-height pairs (`0xECAEE8` 対局用 = 16x8 + 32x8 +
16x16 + 32x16, `0xECC3E8` 玄武の碁石, the survival panel pair `0xE90300` = 64x32 + 64x64 bars) render
correctly only with the attrs; `gfx_pairview` had the key half-swapped and showed them as junk.

**Some labels are baked inside chrome.** `0xE90300` item 0 is one 64x32 OBJ carrying the survival
course-select panel bar, its grey label strip and the 平均ポイント katakana; `gfx_hg05plate`'s new
`BANDS` path rewrites only the strip box (blanked to the strip's own index 6, the word in the
strip's modal ink 11), so the panel's border, rounded ends and shading survive. Same pair's other
items spell STAGE / VS / REMATCH - already Latin in the shipped art.

**Stages.** `patches/gfx_collection_banners.tsv` (7 plates, 26 runs / 7,520 B) and
`patches/gfx_survival_points.tsv` (`0xE903A0+0x400`), rows g12 / g13. The browser leftovers
are closed by pass 35 below. See docs/passes/pass-33-*.md.

## Redraw pipeline pass 35: the stone-browser tabs and set titles - BANDS-per-item (2026-11-26, `tools/gfx_hg05plate.py`, `tools/gfx_hg04plate.py`)

**objmap at f5600 pins the live rows** (HG02 x/y are group-relative - the pass-33 blocker):
the 対局用 word items stream at (164,24) 32x16 + (196,24) 16x16 and the pair's 16x8/32x8
underline items at (164,40)/(196,40); the 玄武の碁石 pair streams 32x16 items at (156,64) +
(188,64). `BANDS` grew per-item boxes for exactly this: `word -> [(item, x0, y0, x1, y1[,
body, fill, edge])]` in on-screen order, each item's box carrying one slice of the word, so
mixed-height pairs span items at their own vertical offset and the pair's other items stay
byte-identical (the underline bar survives). The browser words declare body 0 (transparency):
the JP labels are outlined glyphs on transparent items, so the box's modal pixel is the white
FILL - the pass-31 pill trap again; fill 14 / edge 2 are the JP ink pair. The five set-title
pairs (`0xECC3E8` 玄武, `0xECC628` 青竜, `0xECC868` 朱雀, `0xECCAA8` 白虎, `0xECCCE8` 麒麟)
each take `"<Set> SET"` over 32x16+32x16; the base ROM ships byte-identical copies of the
碁石 tile in all five (obj#17 matched it at five offsets), so each copy is painted with its
own set's word - only Genbu is drawn on any recorded (empty-SRAM) route frame, the other four
ship painted from the same spec.

**装備中's carrier is a BG plate, not a pair:** the panel itself - map `0xEC6E20` + atlas
`0xEC6FD0` (104x128, 8bpp), found by a stride-0x80 zero-sweep of HG01/HG04 headers over the
panel region; pass 33's sentinel windows `0xECD640`-`0xECD9E0` are the stone-icon pairs that
ride over it. Block budget (pass-33 rule) caps the tab word: the 12 glyph cells own their
atlas blocks, cells from x40 on ride the shared body block, trim owns x0-7 - 32 usable px,
and EQUIPPED (47 px at the 1x house caps) does not fit, so the tab reads EQUIP, matching the
FOR PLAY tab opposite it. Ink stays plate-native: navy 14 glyphs, body 1, the strip survives
untouched where it already is body.

**Stage / tests / battery.** `patches/gfx_collection_objs.tsv` (9 runs: HG05 payloads
`0xECB008+0x180` + five set windows + plate blocks `0xEC76A0`/`0xEC79E0`/`0xEC7D20`), row
g14; `tests/test_gfx_hg05plate.py` gained the BANDS-per-item split assertions. Scratch-shot
proof `work/gfx/g35` (browser f5600, effect editor f5700 - the same plate/pairs); guards
0 px at f2400/f3450/f3600. Battery: the `collection` f5700 row gains 1,482 px at
x[143,216] y[24,76] (FOR PLAY 623 px x[164,211] y[24,39], EQUIP 297 px x[143,174] y[42,53],
GENBU SET 562 px x[156,216] y[64,76]); no other row moves. See docs/passes/pass-35-*.md.

## gfx_canvas: the authoring + verification primitives (pass 102)

`tools/shared/tools/gfx_canvas.py` (package, game-agnostic; pure stdlib plus the shared
`plate_core`/`gbagfx` neighbours) is the font/text/line layer the repainters preview through: an
indexed-pixel `Canvas` (`px[y][x]`, 0 = background) plus `line`/`draw_line` (Bresenham, both ends
inclusive), `place_text` (typeset a word at canvas coords, return its extent) and `font_sheet` (a whole
font as a contact sheet, optionally to a palette PNG). It answers "what would this lettering look
like" as an image **before** any ROM byte moves - the canvas is the proof, the `patches/*.tsv` stages
stay the product. Before pass 102 there was no specimen renderer, no screen-coords placer and no line
rasterizer; nothing here opens a ROM.

The decision worth pinning: **`place_text` scales uniformly.** It composes `plate_core.grid(word,
scale, font)` - the house rasterizer (ink pixels, letter advance, horizontal widening) - with a
**vertical row repeat**, so `scale` grows a glyph in both axes (`"AB"` at scale 2 is `22 x 14`).
`plate_core.grid` alone is the **width-only** plate convention the shipped banners paint (7 rows of
2x-wide cells, pinned by `test_grid_fit_falls_back_by_declared_style_order` in
`tests/test_plate_core.py`, pass 23 as shipped), so `place_text` deliberately does not reuse it bare;
it agrees with `font_sheet` (each glyph pixel a `scale x scale` block) and `plate_core.fit`'s `gh*scale`
height reservation instead. Drop the vertical repeat and `scale=2` ships stretched banner text where a
uniform glyph was meant.

Compose it with a repainter by rendering the same `gfx_font` face at the same scale onto a `Canvas`:
the PNG is what the painted plate will look like, and the ink count (every `#` becomes `scale^2` ink)
is the assertion the typesetting is right before it goes into a stage TSV. `blit` stamps only truthy
cells and clips at the edges, so erase by blanking the box first - the blank-then-typeset order the
repainters already use. Render a specimen:

    python3 -c "import sys, os; sys.path.insert(0, 'tools/shared/tools'); os.makedirs('work', exist_ok=True); import gfx_canvas, gfx_font; gfx_canvas.font_sheet(gfx_font.GLYPHS, 2, path='work/sheet.png')"

## Still open

- the HG02+HG05 **composition** rule: the tile format and VRAM placement are decoded (section above),
  but the per-frame choice of which 8x8 glyph cell stands for which character, and the OAM x/y the
  composer assigns, is still to be read out of the routine at `0x08007FC0`-`0x08008194`.
- whether the 2,136 LZ blocks hold any UI art at all.
- the survey of screens behind name entry (blocked on phase-2 routes).
