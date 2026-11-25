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

So this screen's drawn Japanese (`男` / `女` toggles, `ひらがな` / `カタカナ` / `英数字` mode buttons,
the `OK` bar, the keyboard panel art) is 8bpp tile art at `0xF447D0`+0x10, editable in place - the
cell->tile mapping is the `flags`-base rule in the pairing section above.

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
| `F441E4`+`F447D0` (30x25) | name-entry panel: `男`/`女`, kana/kanji/EN mode buttons, keyboard | redraw |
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
- 成績管理's right-panel words (RANK / 通算成績 / 本因坊 / キャンペーン成績 / 問題達成度) are **not**
  label pairs: the only screen-exclusive pairs on rankrec f2450 are `0x810DD0`/`0x811000`/
  `0x811230`/`0x811460`/`0x8125E0`, and those render as the four opponent portraits (16 tiles,
  512 B each). The panel words are engine-drawn text (`text/` rows), so there is no plate there.
- The mode-entry **title banners** (キャンペーンモード / フリー対局モード / サーバイバルモード, the
  two 64x32 items of `0x867490`/`0x828210`/`0x9B08F4`/`0xEABDC0`) and the options banner
  (`0xEE124C` HG04 atlas) are still Japanese - the next plate if wanted.

## Still open

- the HG02+HG05 **composition** rule: the tile format and VRAM placement are decoded (section above),
  but the per-frame choice of which 8x8 glyph cell stands for which character, and the OAM x/y the
  composer assigns, is still to be read out of the routine at `0x08007FC0`-`0x08008194`.
- whether the 2,136 LZ blocks hold any UI art at all.
- the survey of screens behind name entry (blocked on phase-2 routes).
