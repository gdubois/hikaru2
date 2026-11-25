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
| HG03 | `tools/hg03.py` | **parses unchanged**: `hg03.py list ROM` walks the type-03 records; `tools/blobs.py <PRAM dump> ROM` finds 264 HG03 palette blobs, one of them live in the name-entry screen (`F441B4`, `160x16`, loaded at PRAM `0x340`). |
| HG04 | `tools/hg04.py` | **parses unchanged**: 277 records, both `bpp=4` (32 B chunky tiles) and `bpp=8` (64 B tiles). First records at `0x80E9A0` (blocks=5, bpp=4) and `0xF447D0` (blocks=740, bpp=8). |
| HG01 | - | same 16-byte header shape as HG03 by static grep only; not parsed. |
| HG02 | - | its 4th byte is never `0x00` (unlike HG01/03/04/05/06), so game 1's `HG\x02\xcd` constant does not apply. Re-derive before use. |
| HG05, HG06 | - | neither HG03's zero-padded header nor game 1's HG05 length=256xchunks relation holds; HG06 was never documented in game 1 either. Untouched. |

`tools/hgmap.py` is a game-1 tool: its `TABLE = 0x2CF250` (the `[map][HG04][HG03][0]` record table) has
no equivalent found here - `hgmap.py --list` returns 0 entries. Finding this dump's pairing table is an
open item.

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
the `OK` bar, the keyboard panel art) is 8bpp tile art at `0xF447D0`+0x10, editable in place - no codec
work needed, only the cell->tile mapping (game 1's `tools/hgmap.py` rules, once the pairing table is found).

## Title card (route `title.txt`, dump at f4400)

`--dump vramfull:0:131072 --dump palette:0:1024` at f4400, then `vramfind.py` | `vramsum.py`: **2,095 of
2,191 non-blank VRAM blocks match verbatim in ROM** (2,050 at one address), clustered in
`0xF441F4`-`0xF4FFE0` (1,473) and `0xF50000`-`0xF55B50` (613) - **the same bank as name entry**, so the two
screens share one atlas bank. `hg04_sheet.py --from 0xF447E0 --to 0xF500E0 --pal <f4400 palette>` renders
those 740 tiles as the **sky/cloud background**, so `0xF447D0` is the title *backdrop*, not the logo: the
box logo, `PUSH START BUTTON` and the © band live elsewhere (candidates: the nine HG04 records in
`0xEE124C`-`0xF00E18`, which fed the f600 attract frame). The ~96 blocks absent from the image are the
runtime-composed suspects; `lzmatch.py` has not been run on this dump yet.

Inside the atlas span sit **HG02/HG05 pairs**, adjacent and count-matched: `0xF500E0` (`HG02 cd 13 00 00 00`)
then `0xF50188` (`HG05 00 13 00 08 cd`); again at `0xF54AF0`/`0xF54B20` and `0xF54E90`/`0xF54EC0` (both
count `04`), then HG03 palettes at `0xF55B70`-`0xF55D50`, an HG01 at `0xF55D80` and an HG04 at `0xF56240`.
That adjacency is the strongest candidate so far for game 2's record -> map/palette pairing structure
(game 1's `0x2CF250` analogue).

Harness note: `mgba_run.py --dump palette:0:1024` used to write **1023** bytes (the shim's
`memory.<region>.u8[0:]` stops one short of `region.size`), which made `hg04_sheet.py --pal` die on a
non-even buffer. Fixed here 2026-11-25 by slicing `u8[0:region.size]`; game 1 carries the same bug
(port-back owed, and the shared package should own the fix).

## Still open

- the glyph cell for engine-drawn text (8 px grid vs a narrow advance): the title-screen `PUSH START
  BUTTON` and the two copyright lines measure ~5 px per ASCII char with ~10 px full-width, read off the
  240x160 shot at +-1 px, but whether that band is baked art or a blitted font is **not proven** - the
  f4400 tile lookup names the backdrop atlas, not the text tiles.
- which record pairs with which BG map / palette on this dump (game 1's `0x2CF250` table has no twin yet).
- HG02's tag constant, HG05/HG06 grammars, and whether the 2,136 LZ blocks hold any UI art at all.
