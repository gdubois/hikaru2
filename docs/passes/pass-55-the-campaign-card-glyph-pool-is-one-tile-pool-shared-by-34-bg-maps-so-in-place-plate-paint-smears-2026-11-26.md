## Pass 55 - the campaign card glyph pool is one tile pool shared by 34 BG maps so in-place plate paint smears (2026-11-26)

### Scope
Redraw follow-on (pass 53 part 2). Task: make the hgbank/platemap parse tile-pool-aware, run
`check_shared_blocks`, isolate the per-scene card strips, then paint CAMPAIGN / Haze-junior-high +
science-room / HIKARU'S ROOM onto the 240x16 strips (scratch only). This pass resolves the carrier and
hits Main's sanctioned stop condition: the card glyphs are not per-card art but blocks in one tile pool
shared by 34 BG maps, so in-place paint fails the pass-50 shared-byte rule. No stage shipped.

### Resolved at the campaign-entry frame (f2920, no-save `campaign_tutorial.txt`)
- **The strip maps' glyphs go to a high VRAM tile base, not their adjacent atlas.** The three entry-label
  strips `0x99f4b0`/`0x99f8c8`/`0x99fb60` (`30x2`=240x16) carry u16 cells with 10-bit tile indices
  `0x1c0..0x1f7` (448-503). `hgbank`/`gfx_hg04plate` take `base = flags//32` from the *adjacent* HG04
  (flags `0x7800`/`0x7c00` -> base 960/992), so `t = tile - base` is **-512..-489** (negative): the map
  does not reference its own adjacent atlas. (That adjacent atlas - 8/12/14 blocks - loads at VRAM tile
  960/992, which no map cell uses.) This is the exact negative-adjacency case from pass 53.
- **The real glyph pool is VRAM tiles 448-503 = byte 0x3800-0x3fbf, loaded as 8bpp blocks from the shared
  atlas `0xF577D0`** (79 blocks, `HG\x04` flags `0x3000`, live 64/79 at f2920; its adjacent HG01 is
  `0xF57310`). A direct byte match confirms it: VRAM tile 448 (`0x3800`) = ROM `0xF57A60`, tile 452 =
  `0xF57AE0`, tile 458 = `0xF57900`, ... all inside the `0xF577D0` payload. The 8bpp blocks are then read
  back as 4bpp by the strip BGs. So a card word is 8bpp blocks packed into a big shared atlas.
- **That pool is shared by 34 BG maps.** Scanning all `HG\x01\x00` records for cells in tile range
  448-474 finds **34** maps: the three entry-label strips **and** every per-scene card strip
  (`0x99f4b0`/`0x99f8c8` and the per-scene card strips `0x9d9e14`/`0x9f2b84`/`0xa0c934`/`0xa39c5c`/`0xa409d4`
  30x14 + the 45x14 room backdrops `0x9b31a4`/`0x9d01b8`/`0xa256e4`/...) and more (20x20, 15xNN, 30x25
  families). The campaign label word and the 葉瀬中 理科室 / ヒカルの部屋 scene words draw their glyph
  blocks from the **same** pool. In-place repaint of any of those blocks changes up to 34 surfaces -
  precisely the pass-50 男 smear the rule forbids, before per-block sharing has even been measured.

### Why nothing shipped
- The entry-label strips are **not** independently paintable: their word glyphs live in the shared
  `0xF577D0` pool, and the same pool backs the scene cards, so blanking/retyping a block is not local.
- A safe repaint needs **clone-and-repoint**, not the pass-23/33/35 in-place `gfx_hg04plate` path:
  (1) make hgbank/platemap tile-pool-aware - when `tile - base < 0`, resolve the cell against the pool
  whose flags base actually equals the cell tile (here base 448 from `0xF577D0`), and decode 8bpp blocks
  read as 4bpp; (2) per-block `check_shared_blocks` across all 34 maps; (3) for any shared block, append a
  cloned English glyph block to free atlas space and rewrite that one map cell's u16 to the clone (ROM
  size unchanged, base-ROM offsets preserved, like the text-slot repoint model). None of (1)-(3) lands
  clean this pass: the 8bpp-vs-4bpp block encoding and the per-block sharing across 34 maps are unresolved,
  so a guessed paint would either fail the drift/write-range gate or smear scene art.

### Handback / what the pass-54 A/B/C queue can use
- Carrier is pinned: strip maps `0x99f4b0`/`0x99f8c8`/`0x99fb60`; shared glyph atlas `0xF577D0`
  (adj map `0xF57310`), 8bpp blocks at VRAM tile 448+, referenced by 34 maps (full list above).
- The redraw is a **tile-pool-aware parse + block-clone + cell-repoint** feature in `plate_core`, not a
  SPEC row. Until it exists, every campaign card (label or scene) is blocked by the same shared pool, so
  the A/B/C queue's card words share one prerequisite. Width is not the limit (240px strip fits all three
  glossary copies).
- Battery: none (no stage shipped). Shots: none verified; forensics `work/banners/` (`vf2920.bin`,
  the tile->ROM byte match above).
