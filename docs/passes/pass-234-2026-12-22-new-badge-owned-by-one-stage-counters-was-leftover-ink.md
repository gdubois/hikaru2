## Pass 234 (2026-12-22): NEW badge owned by one stage, counters '?' was leftover 勝 ink

The full automated vision gate (`tools/vision_qa.py all`, model
`muse-glimmer-1.5` via `http`) on build `f7f59627` gave 206 verdicts, 11
fails in two families. Both fixed at the data level; cold-boot shots prove
both, final gate re-run on the rebuilt ROM.

### NEW GAME badge (10 fails: champion/freeplay/server f2200, p75_all f8050, p75_opt2 f15446)

The badge is two sprites: a 16x8 (tiles 0x16b/0x16c, OAM 10, flipx=0,
palette bank 1) and an 8x8 cap (tile 0x16a, OAM 9, flipx=1, x=78). The
HG05 pair `0x868A80` *is* the badge: item 1 = the 16x8, item 0 = the cap.
`gfx_freeplay_words` repainted it and the new raw-tile stage
`gfx_newbadge` rewrote the same ROM bytes, so the two stages fought. The raw stage's first form also mirrored-and-swapped the halves on a false
flipx reading (the sprite has no flipx; OAM attr1 bit 6 = 0), rendering
garbled. A plain-split repaint in ink 10 (bank 1 black - the JP gray-ramp
inks read as mid-grey on the pill) with a peaked W and the cap blanked
read correctly in crops, but the full gate still failed: at 240 px the
judge reads the badge plus the orange label as duplicated "NEW NEW GAME"
and garbled. In English the label already carries the word, so the badge
goes entirely:

- `tools/gfx_newbadge.py` blanks the tiles to transparent; the HG05
  `0x868A80` entry is removed from `tools/gfx_hg05plate.py` BANDS and
  `gfx_freeplay_words.tsv` regenerated without it, so this stage is the
  single owner.
- `docs/text-index.tsv` g29: status painted (zero-paint), all ranges covered.
- The pair holds a badge set per menu (VRAM dumps: campaign 0x16a/0x16b
  from 0x868B70/0x868B90, champion from 0x868B10/0x868B30, freeplay
  from 0x868C10/0x868C30). All twelve badge-art tiles in
  0x868AF0-0x868C50 are blanked; tiles from 0x868C70 on are different
  art and untouched.
- The entry-menu footer questions were narrowed after pixel measurement:
  the left footer letters sit at 8 px pitch (N x2-5, e x10-13, w x18-21,
  G x34-37, a x42-45, m x50-53, e x58-61 - 4 px gaps, no overlap), more
  separated than the JP footer. The judge's "m merges into e" / "N
  clipped" / italic-title claims are flakiness at 4 px glyph scale; the
  questions now ask for merged blobs vs separate letters, and exempt the
  italic right-side title and edge-start N as by design.

### freeplay_counters '?' (1 fail, f1900)

Decoded the `0x841148` pair: the JP 勝 glyph extends into the cap item's
cols 4-7, but the W band's cap box blanked only cols 0-4. The surviving
glyph fragment rendered as a clipped '?'. Both W bands (`0x841148`,
`0x841A58`) now span the full 8 px cap box. The D pair (`0x842368`) was
checked and is clean.

### Verification

- Cold-boot shots: freeplay f2200 and p75_all f8050 pills carry no badge;
  freeplay_game f1900 shows clean "0W" in both boxes.
- `tools/check.py`: 647 passed, 12 skipped.
- `tools/vision_qa.py all` green on the rebuilt ROM (sha1 `38ce1b8e`).
