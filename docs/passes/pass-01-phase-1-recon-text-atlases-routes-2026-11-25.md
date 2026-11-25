## Pass 01 - Phase 1 recon: text, atlases, routes (2026-11-25)

The dump's text and graphics storage are now described with numbers, two screens are reachable cold, and
the first atlas is proven by DMA-to-VRAM evidence.

**Text** (`docs/re/text.md`, inventory `docs/re/text-tables.tsv`, probe promoted to `tools/txtmap.py`):
Shift_JIS, NUL-separated pools (6,555 run pairs are one byte apart; 6,740 runs NUL-terminated). The line
break is the SJIS pictograph `0x81AB`, the same control game 1 uses - measured at `0x6B51A0`
(`ちょっとウデ試しさせて↓くれないか？`). Banks: `0x700000`-`0x7D0000` is the bulk (~3,600 runs, busiest
64 KiB banks of the cart), then `0x6B0000`-`0x6DA000` and `0xF00000`-`0xFB4000`. 6,882 four-byte GBA
pointers land on run starts but only 1,104 sit in the 101 contiguous tables of >= 4 slots (16-28 slots each,
98 of 101 pointing inside their own 1 MiB); the rest are code literal pools and fixed-stride record
headers, so extraction needs a second pass over record-embedded pointers. Free space: no 0xFF cave >= 2 KiB,
**310,136 B of zero tail from `0xFB4488`** plus `0x1E60`-sized zero runs near `0xE1A000` (`tools/freespace.py`).

**Containers** (`docs/re/graphics.md`): HG03 (palettes) and HG04 (tile blocks, both bpp) parse **unchanged**
on this dump - `hg04.py` walks 277 records, `blobs.py` finds 264 HG03 palette blobs. HG02's 4th byte is never
`0x00`, and neither HG05 nor HG06 matches game 1's grammar; `hgmap.py`'s record table `0x2CF250` has no twin
here (0 entries). Game 2 **does** carry LZ77: `gbagfx.py lz` unpacks 2,136 blocks / 63,273 bytes.

**First atlas proven**: route `tools/routes/name_entry.txt` (cold, 1,016 frames) +
`--dump vramfull:0:131072 --dump palette:0:1024` -> `tools/vramfind.py` | `tools/vramsum.py`: 2,107 matched
VRAM blocks, 2,060 with a single ROM address, in `0xF441F4`-`0xF55B50`; the atlas is HG04 `0xF447D0`
(`blocks=740 bpp=8`, payload `0xF447E0`-`0xF500E0`) with HG03 palettes at `0xF44164`/`0xF441B4`. Of 1,124
non-flat 64-byte VRAM blocks, 65 are in neither the image nor the LZ corpus - composed at run time
(`tools/lzmatch.py`).

**Routes** (`tools/routes/`): `title.txt` - A f240, A f302, START f364. *Corrected the same day (pass 02): the
f540-f760 frames are an attract sequence, not the title card; the card with `PUSH START BUTTON` is up by f4100.*
`name_entry.txt` - the title needs **two**
START presses (one at f606 alone does nothing; a second ~f700 loads the name-entry screen by f830: male/female
toggle, portrait, name box, kana grid, kana/katakana/latin mode buttons, OK bar). `boot.txt` remains game 1's
keys and only clears the splash.

**Catalogue**: `docs/text-index.tsv` first 7 rows (t01-t04 script banks and the pointer shapes, g01-g03 drawn
targets), `--check` green, `docs/text-index.md` regenerated.

**Promoted probes**: `tools/txtmap.py`, `tools/vramsum.py`, `tools/lzmatch.py`, `tools/freespace.py`
(all in `tools/README.md`). One-off scans stay in `work/g2recon/` (`ptrdetail.py` for the pointer-shape
sampling, `txtmap`/`lzmatch` originals).

**Not done in Phase 1**: the glyph cell of engine-drawn text (title-screen band measures ~5 px/ASCII char,
baked art vs blitted font unproven; the f4400 tile lookup named the backdrop atlas, not the text tiles); the record -> BG-map/palette
pairing table; HG02/HG05/HG06 grammars; routes past name entry, so no `qa_tour.py` `SCREENS` rewrite and no
drawn-text battery. The shared tool package is now a declared dependency (`docs/decisions.md` 12); see pass 02.
