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
| HG02 | - | its 4th byte is never `0x00` (unlike HG01/03/04/05/06), so game 1's `HG\x02\xcd` constant does not apply. Re-derive before use. |
| HG05, HG06 | - | neither HG03's zero-padded header nor game 1's HG05 length=256xchunks relation holds; HG06 was never documented in game 1 either. Untouched. |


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
  e.g. `0xEF1AC4`+`0xEF1B14`, `0xEF2744`+`0xEF2794`, `0xF500E0`+`0xF50188`. 4bpp planar/chunky guesses at
  the HG05 payloads render noise - the grammar is a **phase-5 engine-spike item**, since engine-drawn
  strings (PUSH START, name-entry labels) live in these pairs.
- lzmatch on the f4400 title VRAM: 482 non-flat 64 B blocks, 63 absent from the image, **0 of 63 in the
  LZ77 corpus** - the runtime-composed pieces are not LZ'd, they are converted by the routine above.

## Graphics-text survey (tile-drawn Japanese, reachable screens)

Composed maps of the `0xED0000`-`0xF05300` bank (`tools/hgbank.py --scan`, shots in
`work/g2recon/banks2/`), one entry per Japanese element:

| record pair (map + atlas) | content | action |
|---|---|---|
| `EDC908`+`EDC990`, `EDCB60`+`EDCBE8`, `EDCF38`+`EDCFC0`, `EDD190`+`EDD218` (30x2, 4bpp) | mode-menu item bars: `成績管理` etc. | redraw |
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
| HG02+HG05 label pairs (e.g. `EF1AC4`, `EF2744`, `F500E0`) | engine-drawn strings incl. `PUSH START BUTTON` | phase-5 grammar first |

Reachable now (`rankrec.txt`, `options.txt`, pass 04 follow-up): the 成績管理 rank screen (opponent names
`進藤ヒカル / 和谷義高 / 伊角慎一郎 / 福井雄太` and portraits are baked 8bpp tile art - redraw targets; the
VS/0勝0敗0分 rows are HG04 too) and the オプション screen (`名前変更 / バックアップ初期化 / キー配置` bars,
same 4bpp bar family). Menu entries reached (pass 05): キャンペーン / フリー対局 / サーバイバル mode entry
screens (NEW GAME / LOAD bars, 4bpp family). Still unreached: mode internals, in-game dialogs.

## Still open

- the HG05 label glyph grammar. Known: an HG05 is `[u16 count][u16 w][0xCD tag]...`, then **count 8-byte
  `(data_offset, length)` items** relative to a data area, then the runs (HG05@`0xEF1B14`: 8 items,
  lengths 64/128...). The runs render as noise under 4bpp planar/chunky 8x8/8x16 guesses - the composer at
  `0x08007FC0` transforms them (source address = table base + 0x0C8C + 8*idx + 0x1000*n, 32-byte DMA3
  copies, per-item lengths vary). The `PUSH START BUTTON` band is built this way, not baked. Decoding the
  transform is the phase-5 engine spike.
- whether the 2,136 LZ blocks hold any UI art at all.
- the survey of screens behind name entry (blocked on phase-2 routes).
