## Pass 69 (2026-11-28): the campaign-card ticket dies - the card already ships CAMPAIGN, the pools carry no lettering

### Scope
The routed pass-56/58 slice: paint the f2920 campaign-story opening card (thought to be JP on
the 34-map shared HG04 pool `0x99C2E0`) via a tile-pool clone + cell-repoint feature in
`plate_core`. Subagent dispatch; the ticket came back disproven.

### Findings (measured on base + build + a one-stage scratch ROM)
- **Card -> map identity pinned** (pass 56's open risk): the f2920 label is HG01 map
  `0x99F8C8` + its OWN adjacent HG04 atlas `0x99F950` (8 blocks bpp4, dest VRAM `0x7800` = the
  card's char base `0x4000` + tile `0x1C0`). That is the pass-67 mode-card map: the shipped
  `patches/gfx_mode_cards.tsv` (g21) paints the story card too. Causality: base-vs-scratch shot
  diff at f2920 with ONLY that stage = exactly bbox (8,3)-(64,13) on `campaign_story` and
  `champion`; on the current build f2920 already reads `CAMPAIGN` (coord re-shot
  `work/gfx/p69/card2920.png`).
- **No shared-glyph-pool smear exists**: scratch stage touches 0 bytes outside its declared
  runs (`gfx_stagescan`), and `collection` f2400 / `freeplay` f2400 shots move 0 px.
- **The three campaign label pools carry no lettering**: `0x99C2E0` = grey stepped chrome,
  `0x98DE78` = blank bar, `0x993A78` = name-box/`コナミ` tiles (`work/gfx/campcard/pool_*.png`);
  pass-55's "34 maps" strips (`0x9d9e14`..`0xa409d4`) render as photo backdrops, no glyphs.
  Pass 55's root cause (wrong tile base) was already fixed in pass 67.
- Whole campaign story swept f3100-f25000 on the build (`work/gfx/campcard/sweep_montage.png`):
  no キャンペーン anywhere; the only JP left in those frames is コナミくん inside dialogue (text).

### Not built (deliberate)
The `plate_core` parse/clone/repoint machinery: no consumer - in would be dead code shipped to
game 1 by the standing push rule. No second stage on `0x99F8C8` either (stages would overlap).

### Landed
- `tests/test_gfx_hg04plate.py`: `SHARED_POOLS` pin - card repaint + every shipped stage row
  stay outside the four shared atlases, and the card's atlas is distinct from them (the
  pass-55 "33 other maps byte-identical" guarantee, pinned statically).
- `tools/hg4bpp_shortlist.py`: the three pools removed from the candidate list (adjudicated).
- `## Next` rewritten: pools item deleted (disproven); text-queue item closed (7,296/7,375 EN
  rows shipped - the rest is the documented KEEP-JP set); VS-counter and scene-card debts added.

### Still owed (from the same sweep)
- Other campaign scene cards' OBJ runs (arcade/rink backdrops rendered) were never pinned to a
  frame - if any carries words it needs `gfx_hg05plate` rows of its own.
- One stray JP px at card x7 (cell 0 rides the shared blank pad block; pass-59 documented it) -
  removal needs a pad-tile clone AND a new DMA dest (engine wiring). Not touched.
