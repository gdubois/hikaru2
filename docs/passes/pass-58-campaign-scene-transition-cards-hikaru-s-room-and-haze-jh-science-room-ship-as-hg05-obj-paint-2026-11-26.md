## Pass 58 - campaign scene-transition cards HIKARU S ROOM and HAZE JH SCIENCE ROOM ship as HG05 OBJ paint (2026-11-26)

### Scope
Ship the campaign scene-transition banner signage (pass-57 pinned it as standalone `HG05` OBJ sprite art,
not the pass-55 BG pool, not inline text). Cards painted and wired into the build; the third card (f2920
キャンペーン entry label) is the shared-pool BG case and is left for the tile-pool clone/repoint path.

### Shipped cards (stage `patches/gfx_campaign_titles.tsv`, 108 rows / 1096 B)
Per-card title = 3 standalone `HG05` 32x16 OBJ objects (4bpp, OBJ palette 2, prio0), each a unique 256-byte
ROM run copied verbatim ROM->VRAM. Paint = per-object 4x2 row-major house-`GLYPHS`-caps typeset, **ink nibble
15** (white in OBJ pal2; index 1 renders black/invisible), transparent 0.
- ヒカルの部屋 -> **HIKARU S ROOM** - objects 0x991418/0x991318/0x991218 (live in campaign_tutorial at f13050).
- 葉瀬中 理科室 -> **HAZE JH - SCIENCE ROOM** (glossary 葉瀬中 = Haze junior high) - objects 0x991f78/0x991e78/0x991d78 (f3000 science card).
Each run is unique in ROM -> no clone/repoint needed; `check_shared_blocks` clean.

### Verification (on the BUILT image, sha1 513173be)
- `campaign_tutorial` f13050 -> **HIKARU S ROOM**; f3000 -> **HAZE JH - SCIENCE ROOM** (kanji gone, room/portrait intact).
- Regression patchdiff vs the previous build at matched frames: **title / menu / freeplay / name_entry all 0 px**.
- text-index row **g15** (`ranges=*`, stage `patches/gfx_campaign_titles.tsv`) added; `textindex --check` 0; full
  `check.py` green.
- Apostrophe: the house `GLYPHS`/`FONT3/4` atlas has no apostrophe glyph (`'`, `’`, `` ` `` absent; `.` present),
  so HIKARU'S ROOM renders as **HIKARU S ROOM** (font limitation, per coordinator).

### Card 3 - キャンペーン entry label (f2920) NOT shipped, routed
The top-left campaign-entry label is **BG** (gfx_atlaslive at f2920: live `HG04` 0x99C2E0, 199 blocks, VRAM
0x4000) - the pass-55 one-pool-shared-by-34-maps family, so an in-place paint smears other cards. This is the
`shared/dirty` case: needs the pass-56 free-tiles-960+ clone+repoint `plate_core` tile-pool feature (not built
here). Per the coordinator: stop-with-evidence, route to GfxTrio.

### Battery (re-baseline is the coordinator's)
The two painted OBJ runs sit in ROM 0x991-0x992. qa_baseline campaign rows: `campaign_story` f4720 and
`campaign_tutorial` f22280 do NOT land on an EN card frame (f4720 is dialogue, f22280 is a much later scene),
so those rows should be unchanged; if any future baseline row frames the science (f3000) or Hikaru-room
(f13050) transition card its OBJ region 0x991xxx vramsum/bin row shifts.
