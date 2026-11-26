## Pass 53 - campaign card redraw the cards are self-contained HG01+HG04 strip plates on a high VRAM tile base (2026-11-26)

### Scope
Redraw of the three playtest-bug-5 cards (pass 52 refuted the text-staging premise). Goal: typeset
CAMPAIGN / HAZE JUNIOR HIGH - SCIENCE ROOM / HIKARU'S ROOM into the white-on-black card tiles, scratch
only, scene art untouched. This pass located the plate family but could NOT isolate the per-card carriers
to the point of shipping a verified stage. Reported here so the redraw lands via the plate-core owner.

### What is proven (new, on top of pass 52)
- **The cards are self-contained `HG01[w,h] + HG04` strip plates, not a shared-font overlay.** A whole-ROM
  scan finds 276 `HG\x01\x00` map records, 55 of banner-strip size. The black strip bodies render (hgbank,
  gray) as solid ink: the campaign-entry labels live at maps `0x99f4b0` / `0x99f8c8` / `0x99fb60` (each
  `30x2` = 240x16 px, 240 px wide), each with its OWN adjacent HG04 glyph atlas (`0x99f950` 8 blocks,
  `0x99fbe8` 12 blocks - the katakana are baked per label, NOT pulled from the shared kanji font). The
  mode-entry title banners (pass 23, `0x9AF9D4`+`0x9AFA94`) and the menu/survival/collection bars (pass
  19/33, e.g. `0x82596c` フリー対局) are the same self-contained family and DO repaint in place.
- **hgbank/atlaslive cannot compose these strips.** Each strip's HG04 declares a high VRAM tile base
  (e.g. flags `0x7800`/`0x7c00` -> VRAM tile 3968/4096). A GBA BG map word is only a 10-bit tile index
  (0..1023), so the absolute base wraps past `0x3FF`; `hgbank.render`'s `t = (e&0x3FF) - base` goes
  negative and blanks every cell (why the three strips render pure black at any palette). The real
  `gfx_hg04plate` SPEC path bakes per-record tile-base handling, but a SPEC entry does not exist for the
  campaign cards yet, and the SPEC was written for the low-base mode-entry plates.
- **The per-scene card strips are not yet isolated.** `gfx_atlaslive` at f3060/f8800 reports only the room
  scene atlases (`0x9d01b8`/`0xa256e4` = the 360x112 lab/classroom backdrops) plus small partial atlases;
  the scene-card word plate loads/unloads around the transitional card frames and none of the 55 sized
  records maps to 葉瀬中 理科室 / ヒカルの部屋 at those frames. Pinning them needs the live-atlas
  attribution run at the exact card-in frame (the read-only sweep tour can capture this) or a VRAM-tile
  trace of the strip's `0x7800`-family base.

### Why no stage shipped
A drift-asserted gfx TSV requires the exact map+atlas record and the word's ink/body block indices. Those
are not yet isolated, so any committed rows would be guessed offsets - the `build.py` drift assert and the
write-range gate would reject them (or, worse if they happened to match, mis-write unrelated art). The
plate is ink-on-black signage so a copy must replace the JP glyph blocks in place; if a card's kanji blocks
are shared with another surface the block would have to be cloned, which is the `check_shared_blocks`
discipline in `plate_core` - a plate-core change, not a SPEC data row.

**Measured base wrap (the exact blocker).** The three campaign-entry strips decode as: `0x99f4b0` atlas
`0x99f538` 14 blocks flags `0x7800`; `0x99f8c8` atlas `0x99f950` 8 blocks flags `0x7800`; `0x99fb60` atlas
`0x99fbe8` 12 blocks flags `0x7c00`. Their map cells carry 10-bit tile indices `0x1c0..0x1f7` (448-503), but
`gfx_hg04plate.tile_at`/`hgbank` compute `base = flags//32 = 960/992`, so `t = tile - base` is **-512..-485**
(negative, past the atlas). That is not a SPEC-box problem - the strip's glyph tiles live in a tile region
whose VRAM base the adjacency model cannot see (the atlas is only 8-14 blocks but the 60-cell map references a
1792-tile pool). Repainting needs the tile-pool base resolved first (a tile-pool-aware parse, not SPEC rows).

### Copy / width math (for when the carriers are pinned)
- Card strip = 240x16 px. Half-width ASCII advance ~6.8 px (text.md bubble box); a 240 px strip fits ~35
  cells, so CAMPAIGN (~55 px) fits with huge margin; HIKARU'S ROOM (~92 px) fits; the school card at
  glossary-faithful HAZE JUNIOR HIGH / SCIENCE ROOM (~110 / ~92 px) also fits on one 240 px line, so the
  dash-split two-line form is not required by width - keep the glossary form `Haze junior high` +
  `science room`, NOT `HAYASE`.
- All three copies must be re-typeset in the strip's own ink/outline indices and plate body fill (the
  same house-caps rule as pass 23's title banners), centred in the measured JP ink band.

### Handback
Carriers: campaign-entry label strips `0x99f4b0`/`0x99f8c8`/`0x99fb60` (atlases `0x99f950`/`0x99fbe8`);
scene-card strips: NOT yet isolated (attribution gap above). Needs: (1) isolate the per-scene strip record
via live-atlas/sweep at the card-in frame, (2) add `gfx_hg04plate` SPEC rows with high-base tile handling,
(3) plate-core `check_shared_blocks` pass for any shared kanji block. Battery expectation: none this pass
(no shipped stage). Shots: none (nothing verified); forensics in `work/banners/` (`vf2920.bin`,
`vf3060.bin`, `grid_0..2.png`, `c29_montage.png`).
