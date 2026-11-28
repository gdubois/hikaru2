## Pass 67 (2026-11-28): the campaign card prints CAMPAIGN - one tile-base line was wrong, pass 55 misdiagnosed

### Scope
The mode-entry cards (キャンペーン / フリー対局 / サーバイバル) - the open item behind pass-62's
"campaign pools" line and pass-55's "shared-pool smear" verdict.

### Mechanism (work/gfx/p66/LABELS.md)
Each card label is the house **HG01 30x2 map + own adjacent HG04 atlas** plate family, copied
verbatim (no LZ - screenprobe missed it because it indexes only transposed bpp4 payloads; the
earlier hard-block/A searches on pool `0x9F2EDC` found nothing because that pool is the card photo
background only). Campaign: map `0x99F8C8` + atlas `0x99F950` (8 blocks bpp4) -> BG char base
`0x4000` -> f2920 VRAM `0x7800-0x79FF`; `zeromap.py 0x99F960` deletes exactly the label.
Free play (`0x82596C`/`0x8259F4`) and survival (`0xE8CDF0`/`0xE8CE78`) cards are the *same records*
as the shipped pass-59 corner tags - those two cards already read FREE GAME / SURVIVAL.
The SJIS `キャンペーン` (ROM `0x809EC`, literal `0xE9D8`, overlay row shipped) is unrelated to the
card: repointed AND in-place-overwritten scratches both still drew katakana.

### Root-cause fix
`gfx_hg04plate.tile_at` derived the atlas base from the HG04 header u16 (`base = flags//32`),
producing negative tile deltas for this record family; pass 55 then misread the map's 10-bit index
448 as a byte offset and blamed the shared 8bpp pool `0xF577D0` (its "smear" conclusion was that
same base error). Fix: `tile_at`/`cells` take the map's own first tile index (`min(e & 0x3FF)`);
all 17 shipped plates re-paint **byte-identical** to the previously built image.

### Change
- SPEC row `0x99F8C8: [("Campaign", 8, 0, 64, 16, 12, 1, 1)]` (JP ink 7,3 measured 64x13; box x8 -
  cell 0's blank block is the pad the other 44 cells ride, leaving one stray JP px at x7, pass-59
  precedent).
- `patches/gfx_mode_cards.tsv`: 1 run / 448 B at `0x99F980`; wired after `gfx_collection_tabs.tsv`
  in `build.py GFX_STAGES`.
- `tests/test_gfx_hg04plate.py::test_mode_card_stage_is_what_spec_paints` (round-trip);
  `docs/text-index.tsv` row g21 + `docs/text-index.md` regenerated.
- Kept probes: `work/gfx/p66/{blockmap,zeromap}.py`, `LABELS.md` (full disproof chain incl. the
  0x9F2EDC pool render and the literal-repoint experiments).

### Coordinator verification
Build sha1 `0a2df7b3…` (25 gfx stages); `check.py` 308 passed / 12 skipped. Built-ROM f2920
(`work/gfx/p66/built_card_f2920.png`) reads CAMPAIGN, kanji-free. Battery: 21/22 rows byte-equal,
`champion` moved 2421 -> 2700 px (bbox y24 -> y3) - the same card repaints on the champion screen
(`work/gfx/p66/champ_top_en.png`: CAMPAIGN card + CAMPAIGN bar, kanji-free) - by design, baseline
re-recorded.

### Not checked
The per-scene transition words (葉瀬中 理科室 / ヒカルの部屋) were attributed to the shared
`0xF577D0` pool by pass 55's byte match - that finding rode the same base error and is suspect;
those cards ship EN anyway (pass 58), so it stays parked. Free-play/survival cards proven EN only
at f17700/f18240.
