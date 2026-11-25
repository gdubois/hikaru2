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

## Still open

- the glyph cell for engine-drawn text (8 px grid vs a narrow advance): the title-screen `PUSH START
  BUTTON` and the two copyright lines measure ~5 px per ASCII char with ~10 px full-width, read off the
  240x160 shot at +-1 px, but whether that band is baked art (part of the title atlas) or a blitted font
  is **not proven** - the tile-source lookup for the title screen has not been run.
- which record pairs with which BG map / palette on this dump (game 1's `0x2CF250` table has no twin yet).
- HG02's tag constant, HG05/HG06 grammars, and whether the 2,136 LZ blocks hold any UI art at all.
