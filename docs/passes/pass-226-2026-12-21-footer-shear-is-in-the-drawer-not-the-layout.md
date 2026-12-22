## Pass 226 (2026-12-21): footer shear is in the drawer not the layout

## Symptom
On the current build (sha1 `292e521b…`, 43 stages), the bottom-bar footer on
`freeplay` / `champion` / `server` f2200 renders sheared: `NEW GAME` reads as
`N w Ga e` - first cluster at ~5 px steps, glyphs overlapping their neighbour's
right stem. The `options` footer (`Gender / Sex`) is clean.

## What was ruled out (evidence)
- The footer string IS laid out by `0x08040DF0`. `mgba_bp` on `0x08040FD2`
  (after the `ldrsh r0, [obj+0xCE]` at `0x08040FD0`) hits exactly 8 times at
  f1518 (scene init), `r0 = 0x10` - CE is patched to 16. The 62-site
  `patches/code_footeradvance.tsv` includes the freeplay menu record
  (`0x6CE20A` = decimal 7135754; record u16s at `0x6CE200`:
  `2, 0x93, 0xe, 1, 10, 10, 1, 0`, then the string).
- `0x08040744` (kind 1/3 layout) never fires on the freeplay route.
- The layout routine accumulates `r5 += CE/2` (8) and stores each record as
  `record[2] = obj+0xC4 + r5_low`, `record[3] = obj+0xC6 + (r5>>16)`
  (`0x08040EDA`/`0x08040EE6`), glyph halfword at `obj+0xF4 + 4*i`
  (`0x08040FC6`). Records are correct.
- `ramwp` read watchpoints on the glyph array (`0x0202FFB8` = obj+0xF4 for
  obj `0x0202FEC4`) and on `obj+4` (`0x0202FEC8`) from f1517 arm no hits:
  the drawer does not CPU-read these arrays (DMA path, or a copied staging
  buffer). The drawer is not yet pinned.

## Verdict
Open bug, cosmetic, 3 screens. The drawer re-derives glyph x (width-table
advance 5 for ASCII, or a staging copy) instead of trusting the layout
records. Next lever: find the tilemap/OAM staging copy of the records
(`dmawp` on the footer tilemap base from the f2200 `vramfull` dump, or a
breakpoint on the `bl 0x08043280` glyph-class call's caller chain).

## Gate impact
`docs/re/vision-screens.tsv`: `freeplay`, `champion`, `server` gained an
explicit footer question ("drawn on 8px cells with no glyph overlapping its
neighbour"). Expect these three to FAIL the footer question on the current
build until the drawer is fixed; the rest of the inventory is unaffected.
