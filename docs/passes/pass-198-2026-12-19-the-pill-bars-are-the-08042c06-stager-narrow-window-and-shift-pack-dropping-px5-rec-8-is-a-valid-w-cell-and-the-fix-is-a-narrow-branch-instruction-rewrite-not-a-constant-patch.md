## Pass 198 (2026-12-19): the pill bars are the 08042c06 stager narrow window and shift pack dropping px5, rec+8 is a valid W cell, and the fix is a narrow-branch instruction rewrite not a constant patch

## What this pass was
Defect-2 geometry slot (PillGeometry, work/p198/). Assignment: attribute the shipped bars FIRST -
probe the name band and the drawer DMA3 source on the shipped EN build (read-only; scratch under
work/p198/), diff JP vs EN band bytes and isolate e15's cave in/out - then fix with the pinned
gate-1 additive model at 6 px / 4-slot band geometry, keeping the dialog surface (pass 197), queue
codes, 13-byte save write and SRAM units untouched; prove with cold-boot route shots; pin with a
test; commit.

## What was established
1. **Attribution complete and byte-exact: the bars are the 0x08042C06 stager's narrow path - a
   two-byte-early window plus a shift pack that drops px5.** glyphsrc --pc-only on the shipped EN
   build (work/p198/en_shipped_glyphsrc.log) captures the composite store pair at pc 0x08042C0A for
   the typed W: HIT 1-7 (log lines 2/48/94/140/186/232/278) stage band words 0x90089000 x3 then
   0x98989000 x3 then 0x89890000 into 0x020329DC..F4 (stride 4). Every HIT records
   P = u32[rec+8] = 0x0880D1B8 and src = P + 3*row - 2 (lines 39/85/131/177/223/269/315): the
   window lands 2 bytes early, so the row's 3 art bytes sit at b2,b3,b4 of the 5-byte read instead
   of b0,b1,b2. The narrow branch (beq at 0x08042B70, taken when [sp+0x60]==0; the HITs show
   s60=0) then reads 5 bytes at 0x08042B98-0x08042BAA and packs
   `(le32 >> 4) | (b4 << 28)` - lsrs #4 at 0x08042BAC, lsls #0x1c at 0x08042BB0 - which lands
   px0-px4 at nibbles n3-n7 and drops px5; the window term is
   `P + s58*(r6 - s54 + s64) + rnd - 4` (0x08042B4E-0x08042B6A, s58=3, s54=1, s64=0, rnd=-1 for
   every observed HIT), i.e. row_start - 2. The wide leg (s60 != 0, 0x08042B72-0x08042B86) forms
   le32 directly and jumps past the pack, so the hardcoded shifts are narrow-branch-only. The
   decoded chain reproduces HIT 1-7 byte-exact
   (tests/test_pill_stager_geometry.py::test_the_decoded_chain_reproduces_the_probe_bars), and a
   capstone pin reads the shipped JP ROM to confirm subs #4 (window, 0x08042B6A), lsrs #4,
   lsls #0x1c and the additive old+w store (adds 0x08042C02, str 0x08042C06) at those addresses.
   The drawer DMA3 (copy 0x72E4-0x7346, pass 174) consumes n0-n5, so it displays the shifted ink at
   columns 3-7 = the vertical bars.
2. **rec+8 is cleared as a valid W-cell boundary - the art base is correct, not the defect.** Glyph
   record rec=0x03007DAC has rec+8 = 0x0880D1B8 = narrow carrier base 0x0880C57C + 0x57*36 (the W
   cell offset). The art there (dump line 40: 0x0880D1B6 = 00 00, then 23 00 23 23 00 23 ...) is
   byte-identical to the clean repainted W (patches/gfx_nameatlas_w.tsv NEW image). The stager reads
   the right bytes; what is wrong is the window/pack geometry, not the data. This matches gate 3 (a
   pure gfx data patch cannot repair geometry) and rules out the earlier "stale wide-region art
   base" draft.
3. **The writer is the stager, not e15's restage.** The observed band words are byte-exact the
   stager's narrow-path output (the decode reproduces HIT 1-7), which attributes the writer to the
   0x08042C06 stager. e15's cave (0x81BD850, pass 174) self-stages a different 16-row x 4 B layout
   that does not produce these nibble-shifted 3-B/row words, and the bars persist on the shipped
   build with e15 in place - so e15's restage is not on the running pill write path.
4. **Fix shape pinned: a narrow-branch instruction rewrite, not a constant patch.** The clean target
   stages px0-px5 at n0-n5 (window = row_start, 3-byte read, le32 direct) - the layout the drawer
   consumes (test_the_clean_fix_target_places_px0_px5_at_columns_0_to_5). The defect is not one
   geometry/mask constant: >>4 and <<28 are hardcoded pack immediates in the instruction stream (no
   data-table entry can recover a dropped nibble), the window offset is the shared rnd-dependent
   term (rnd=-1 verified for the observed W, but the running path's rnd must be probed constant
   across glyphs before a fixed-offset rewrite is safe), and the mask/tone index must co-adjust. So
   the narrow branch's read+pack (0x08042B98-0x08042BB2) plus the window term must be rewritten in
   place, preserving the additive old+w store pair and caller-level re-invocation (gate 2: no new bl
   at a store-pair site - the c06 hook collapses the stager even as a transparent passthrough).

## Gate / handoff
- Landing is a gate-2-sensitive instruction rewrite at the narrow branch, not a TSV row: it needs a
  coordinator build + mgba iteration, and an rnd probe on scratch to confirm the window offset is
  constant before the rewrite lands. This slot delivers attribution + pin + docs; a dedicated
  landing slot should read tests/test_pill_stager_geometry.py as the spec (defect geometry and clean
  target both pinned byte-exact) and prove with cold-boot name-entry route shots (pill at
  f1220/f1300/f1500/f1700) + vision reads.
- Dialog surface (pass 197), queue codes, 13-byte save write and SRAM units are untouched. No
  patches/*.tsv row changed, so no coordinator build was required for this slot's commit.

## Next
The landing slot rewrites the narrow branch's read+pack in place (window = row_start, drop the
>>4/<<28, keep the additive store), probes rnd on scratch, and proves the pill renders the typed
name as clean half-width 6x12 body glyphs at 6 px matching the dialog font class. Entry: this file.