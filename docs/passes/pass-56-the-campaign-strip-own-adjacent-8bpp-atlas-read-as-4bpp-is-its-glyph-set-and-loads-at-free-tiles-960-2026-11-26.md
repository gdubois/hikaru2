## Pass 56 - the campaign strip own adjacent 8bpp atlas read as 4bpp is its glyph set and loads at free tiles 960 (2026-11-26)

### Scope
Plate-core tile-pool-aware redraw of the campaign cards (pass-55 handback). This pass cracks the render
mechanism and proves the safe repoint shape, per Main's "if cell-repoint needs editing all 34 maps, stop
and report" guard. It does NOT ship a stage; the implementation + regression proof is the next commit.

### Mechanism cracked (proven on scratch, no build/ touched)
- A campaign strip map (`HG01 30x2`) has u16 cells whose tile indices run `0x1c0..0x1f7` (448-503) and
  whose **adjacent** HG04 atlas declares `bpp=8`. `hgbank`/`gfx_hg04plate` pair cells with that atlas using
  `base = flags//32` (=960/992) → `t = tile - base` negative, so they blank. That pairing is wrong: the
  cells address a **shared** 8bpp tile pool loaded at VRAM tile 448 (atlas `0xF577D0`, pass 55), while the
  strip's **own** adjacent 8bpp atlas is DMA-loaded separately at VRAM tile 960/992.
- An 8bpp block (64 B) loaded into a 4bpp BG region reads as **two** 4bpp tiles. Each strip's adjacent
  atlas has exactly `blocks*2 == (distinct map tiles)` - `0x99f538` 14→28, `0x99f950` 8→16, `0x99fbe8`
  12→24 - matching the strip's 28/16/24 distinct cells. Decoding each adjacent atlas as 4bpp tiles renders
  that strip's own word glyphs (`0x99fbe8`→ヒカル…, `0x99f538`→フリー対局モード…, `0x99f950`→ another label;
  `work/banners/atlg_0x99fbe8.png` etc.). So the strip's OWN atlas already carries its glyphs - it is just
  never referenced by any map.
- **The repoint is per-card-local, not all-34-maps.** Scan of every `HG01`: **zero** maps reference tile
  range 960-1009. So each strip's free, already-loaded atlas (tiles 960/992+) can be overwritten with an
  English re-typeset of its own word, and only THAT strip's cells repointed `tile -> tile + (992 - 448)`
  (still <1024, fits the 10-bit field; flip/pal bits preserved). Untouched maps keep drawing tile 448+ from
  the shared pool unchanged - the shared-block (pass-50 smear) risk is structurally avoided, no engine/DMA
  change, ROM size unchanged.

### Recipe for the plate_core feature (next commit)
1. In the platemap/hgbank parse: when `tile - flags//32 < 0`, treat the strip's adjacent HG04 as an
   8bpp-sourced pool read as 4bpp (`ntiles = blocks*2`) and map each cell to atlas tile `tile - tile_min`,
   rendered at the strip's `flags//32` VRAM base.
2. Typeset the English word (house caps) into the strip's atlas tiles using the strip's own ink/body indices
   (read modal ink from the loaded pool + the shot at the card bbox, pass-23 rule).
3. Stage: per strip, rewrite the word cells' u16 to `tile + (atlasbase - tile_min)` and re-encode the atlas's
   32-byte 4bpp halves in place; `check_shared_blocks` guards (0 other maps touch 960+).
4. Still to pin before painting: which `HG01` among the 34 is each campaign card at f2920/f3000/f13050
   (the three found strips `0x99f4b0`/`0x99f8c8`/`0x99fb60` are mode/label words; the science-room and
   Hikaru-room cards are other 30xNN maps in the same pool family). Free-space budget: none needed - the
   clones reuse each strip's existing adjacent atlas; freespace only if an EN word needs more tiles than the
   atlas has.

### Why no stage this pass
The card→map identity at the three frames and the per-card typeset/palette are not yet pinned, and a
guessed paint risks garbage cards / regression. The blocker is now bounded to identification + typeset, not
the tile math (which is solved). No battery move (nothing shipped). Forensics `work/banners/`
(`atlg_0x99f538.png`, `atlg_0x99f950.png`, `atlg_0x99fbe8.png`).
