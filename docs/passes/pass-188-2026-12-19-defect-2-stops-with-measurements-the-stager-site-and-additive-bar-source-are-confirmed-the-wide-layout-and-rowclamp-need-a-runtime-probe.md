## Pass 188 (2026-12-19): defect 2 stops with measurements - the stager site and additive bar source are confirmed, the wide layout and rowclamp need a runtime probe

## What happened
This slot targeted bug (2) defect 2: make the name band stage in the geometry the DMA3 blit
consumes (wide) so narrow glyphs stop mis-striding/barring, via ONE patch site - a free-tail cave
replacing the stager inner-loop body (bl swap), consuming the 6x12 2bpp 3 B/row atlas slices and
emitting wide-geometry rows with absolute stores, dst addressing + cursor chain + zero-clear fill
untouched, Loop A cache and outer loop as-is.

Per the assignment's measurements-only acceptance path, this slot STOPS and reports. No code
changed, no ROM built (build.py not run, build/ not written), no qa_shots.py, no tools/ change, no
drawer-side/printer hook touched (off-limits; reverted twice in pass 174/178/183). Work was static
RE of the stager (work/p185/stager-disasm.txt + stager-decode.txt) plus a decode of the existing
f1299 band dump (work/p185/run2_fullband.txt). No emulator run this slot.

The investigation confirms the patch site and the bar mechanism, but establishes that two
prerequisites for authoring cave bytes are unmet: (1) the wide target cell layout is not derived
(the pass-185 decode marks "Body-font extraction: NOT started"), and (2) rowclamp /
tiles-per-glyph are not statically resolvable from the band dump because the 2D x-tile x y-slot
bitset allocation makes the dst addressing non-linear (re-staging passes + x-tile value shifts).

## Confirmed: the patch site is the stager 0x0804293C, not pass-174's 0x405C2
- Stager function 0x0804293C-0x08042C18 (Thumb). Sole CPU writer of the name tile rows = store
  0x08042C06 (str r0,[r2], r2 = ip). Band writes trap at pc=042C0A (ARM prefetch pc; the firing
  store is 0x08042C06), lr=041CF3, in work/p185/run2_fullband.txt.
- The input-path store pc=00A4D4 is the zero-clear FILL (stm r0! @ 0x0800A4D0, r1=0), NOT glyph
  data. Glyph data = pc=042C0A only. (Frame 1299 = 32 fill writes + 48 stage writes.)
- This IS the pill's glyph-band writer. Pass-174's hook site 0x405C2 is a different path that does
  not stage the pill (pass 183: "row 1 fixes nothing that the base narrow path does not already
  do"; pass 182 NOP matrix: "no static caller site moves any observed pixel"). Future work must
  target 0x4293C / store 0x42C06, not 0x405C2.

## The bar mechanism: ADDITIVE store (cumulative sums), confirmed
The pass-185 decode (work/p185/stager-decode.txt) pins the inner-loop store as ADDITIVE:

    *ip = dst_old + src      (dst_old = *ip; ink cap via blend masks 0x08689D68 / 0x08689D88 / 0x08689DA8)

and states the bad signatures (90 97 97 00 / 07 79 79 79 / 08 89 89 89) are CUMULATIVE SUMS across
presses. The f1299 dump confirms it directly: re-write passes land different values at the SAME
address (write 8 addr=020329FC new=00000007 vs write 25 addr=020329FC new=79797907), and the staged
values are byte-shifted cumulative patterns (tile0 first word 97979000 vs tile4 07979790 = the same
glyph data shifted one byte right by the 2D x-tile slicing). So the on-screen bars are the additive
accumulation reading the band in the wide blit geometry - which the assignment's "absolute stores,
no additive blend" requirement directly targets. This is a mechanism confirmation beyond pure
mis-stride: even the row geometry fix must drop the additive blend.

## Current geometry (measured + decode)
- dst: ip = base + cache_u16*32 + 0x1798 + rowclamp*4; cursor ip += 4 per row.
- 32 B/tile, 8 rows x 4 B/row (decode "Geometry facts"); DMA3 verbatim 0x020329B8 -> 0x0600C000;
  tile rows at 0x020329D8+ match VRAM byte-for-byte. Queue 0x0202FFB8 = code16 per slot.
- cache_u16 = per-slot tile index from the 2D bitset (cache builder bl 0x08042CB4 @ base+0xF88,
  idx = (xtile%32)*2 + (ytile%32)*64). Loop B iterates slots r7 = record[2]/8 .. (record[2]+
  record[6]-1)/8 (the y tile rows the glyph spans). rowclamp (sl) <= 6 (mask2 indexes
  0x08689D88 + sl*4 guarded by sl<=6), so each slot stages at most 7 rows x 4 B.
- source = record[8] (per-slot source base, constant per slot, NOT a code table), advancing
  half-width per row ((record[4]+1)>>1; narrow 6 px -> 3 B/row). Nibble-variant branch on
  record[0] parity.

## Band dump decode (work/p185/run2_fullband.txt, f1299)
48 stage-writes (pc=042C0A) decompose into 6 tiles at 32 B pitch (0x020329D8 / F8 / A18 / A38 /
A58 / A78), 5-7 rows each (word offsets 4-1C or 0-10), PLUS:
- re-staging passes: writes 25-36 re-write tiles 1 & 3 with different (cumulative) values;
- x-tile value shifts: tile0 97979000 vs tile4 07979790 (same glyph data shifted one byte).

48 writes is consistent with BOTH readings:
  (a) 6 glyphs x 8 rows x 1 tile  = 32 B/glyph -> the proven wide 64 B geometry does NOT fit; or
  (b) 3 glyphs x 16 rows x 2 tiles = 64 B/glyph -> the proven wide geometry (pass 174's 16 rows x
      4 B) DOES fit within the existing per-glyph tile span.
The per-tile write counts (7,7,5,5,7,5) match neither cleanly, and the 2D allocation + re-staging
make the write order non-linear per glyph. rowclamp / tiles-per-glyph are therefore NOT statically
resolvable from this dump; a runtime probe is required. This is the decisive feasibility fact: it
gates whether the assignment's "dst addressing untouched" (cache_u16*32) is even compatible with
the wide geometry.

## Empirical corroboration from the pass-187 EWRAM dumps (examined this slot)
work/p187/ holds en_wram1600.bin and jp_wram1000.bin - full 256 KB EWRAM dumps (0x02000000-
0x02040000) captured in pass 187 from the all-A EN route (f1600) and the JP route (f1000). The
band tile0 at 0x020329D8 = dump offset 0x329D8. Reading them yields the assignment step-1 "JP
clean evidence" and confirms the bar mechanism on the composer surface:
- JP (f1000) at 0x329E8: `00 99 99 99 00 88 88 88` - a clean 8 B/pixel row = 16 px at 4bpp (two
  4 B words: a tone-9 run and a tone-8 run separated by tone-0 gaps). This is exactly the "JP
  clean path stages 8 bytes per pixel row" the assignment describes.
- EN (f1600, all-A) at the same band: additive cumulative garbage - `90 07 / 90 08 / 89 79 /
  89 89` (shifted running sums), confirming on the composer surface that the bars are the
  additive accumulation read back through the wide blit.
- The stager disasm confirms the narrow cursor: 0x08042BD6 `mov r5, ip; adds r5, #4` then
  0x08042C08 `mov ip, r5` - ip advances +4 per pixel row (4 B/row), and the store 0x08042C06 is
  `*ip = r1 + r2` (additive). So EN stages 4 B/row where JP stages 8 B/row.

But the JP f1000 dump is NOT a clean full-name screen: clean 8 B rows appear at 0x329E8 and
0x32A20 (pitch 0x38 = 56 B, not a consistent 32 B tile or 64 B two-tile pitch), interleaved with
sparse partial data. So rows-per-glyph-cell and per-row padding are NOT derivable from this dump.
And the geometry does not close statically. The verified cursor advances +4 per pixel row (4 B/row
narrow spacing - disasm 0x08042BD6 / 0x08042C08), but wide geometry needs 8 B/row. Under the
assignment's "cursor chain + dst addressing untouched" constraint, emitting 8 B rows forces the
cave body to write two 4-byte words per pixel row; and whether each glyph gets a 32 B (1 tile) or
64 B (2 tiles, via the cache-idx *2) region is the unresolved 32-vs-64 B question above. The
row-spacing geometry (4 B/row narrow vs 8 B/row wide) is the core unresolved item gating cave
authoring, on top of the underived cell layout. The stop stands, now with the JP 8 B/row evidence
pinned and the geometry tension made explicit.

## Why this slot stops (prerequisites not met, not a proof failure)
1. The wide target cell layout is NOT derived. The assignment's step 1 (dump JP-path band rows,
   map bytes-per-row / rows-per-glyph-cell / per-row padding, cross-check vs the VRAM destination
   in docs/graphics.md) is not done; the pass-185 decode marks "Body-font extraction: NOT
   started." The on-screen body-font reference is the keyboard glyph rows (work/p184/shots/
   scratch_gba_f001300.png, crop_f1300_kb1_4x.png), not yet extracted to a band row layout.
   Without the target layout the cave's emitted rows cannot be authored.
2. rowclamp / tiles-per-glyph are not statically resolvable (2D bitset allocation, non-linear dst,
   re-staging). They gate the 32 B vs 64 B per-glyph question above.
3. Dialog safety of the stager is UNVERIFIED. The stager may render the committed name in the
   confirm dialog (pass 174's hook regressed the dialog; the confirm dialog renders its name "wide,
   v0.8.3" per the pass-178 damage map). Hooking the stager risks the same regression.
4. Scope vs. risk: the full fix (cave Thumb assembly + synthesized-row source + scratch build +
   emulation proof + per-step vision read + regression tests) is a large multi-step effort. The
   strict stop clause and the pass-174/181/182/183 revert history (dialog regression; "no static
   caller site moves any observed pixel"; "the dialog-safe fix is art/remap-level, not a printer
   hook") mark high first-attempt failure risk. Attempting it without (1) and (2) resolved would be
   a guess.

## The decode's design direction (for the next slot, unexecuted)
The pass-185 decode already sketches a sound fix: keep the dst addressing
(base + cache_u16*32 + 0x1798 + rowclamp*4), the outer loop, and the Loop A cache; replace ONLY
the inner-loop source read + mask/blend + additive store with "8 absolute rows x 4 B from a
synthesized body-font table, per slot." Free-tail cave space 0xFB4488 overlay family. The per-code
indirection point is the 0x08042CB4 cache-builder call in Loop A; the per-slot code byte is most
likely rec+0x10 (copied to base+0x48+r6off in Loop A). This direction is correct but needs (1) the
derived wide layout and (2) the rowclamp/tiles probe before cave bytes can be authored.

## Recommendation (decisive next step, before authoring any cave bytes)
Run a focused runtime probe (WSL Ubuntu is live; tools/ramwp.py + work/p187/scratch.gba, the
current EN build with the stager unchanged):
- Pin rowclamp (rows/slot) and tiles-per-glyph (32 vs 64 B): ramwp.py --addr 0x020329D8 --type
  write on route tools/routes/name_alnum_all_a.txt, isolating a single keypress burst so one
  glyph's writes are countable (the f1299 multi-glyph burst is not isolable statically).
- Derive the wide target layout: dump the JP clean-path band rows (wide branch / fullwidth, or
  extract the keyboard body-font row layout) to pin bytes-per-row, rows-per-glyph-cell and
  padding; cross-check vs docs/graphics.md VRAM tile geometry (8x16 4bpp sprite, 6 px OAM pitch).
- Verify dialog usage of the stager (confirm-dialog route) before hooking it.
Decision gate: if the probe confirms 64 B/glyph (2 tiles) AND the wide layout is derived, adapt
the decode's design (absolute stores + synthesized rows) at store 0x42C06. If glyphs are confined
to 32 B/tile, the assignment's "dst addressing untouched" constraint is incompatible with the wide
geometry and the tile allocation (Loop A / cache builder 0x08042CB4) must be revisited with Main
before any cave is attempted.

## Checks
- No ROM built (build.py not run, build/ not written); no qa_shots.py; no tools/ change; no push.
- Static analysis only: stager disasm/decode (work/p185) + the existing band dump
  (work/p185/run2_fullband.txt). No emulator run this slot (host-RAM caution per contract).
- No drawer-side / printer hook touched (off-limits). Drawer-side routes remain reverted.
- Entry: this file. Status: bug (2) defect 2 line updated; defect 1 (W repaint) remains landed
  per pass 187.