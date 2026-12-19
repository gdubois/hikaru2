## Pass 189 (2026-12-19): defect 2, second stop - the cache builder allocates tiles per cell, and the EN wide-vs-narrow cell design is unresolved

## What happened
This slot re-targeted bug (2) defect 2 under Main's RELAXED constraint: the free-tail cave
replacing the stager inner-loop body (0x08042C06) OWNS the per-row write loop - it may emit two
4-byte stores or one 8-byte store per pixel row and advance its own cursor - while the band region
base window, the zero-clear fill (0x0800A4D0), Loop A's cache-builder call (bl 0x08042CB4), the
outer row loop, and the DMA source window stay untouched. Both assignment probes were executed.
The layout is still not closable to authorable cave bytes, so per the strict stop clause this slot
STOPS and reports with measurements. No code changed, no ROM built (build.py not run, build/ not
written), no qa_shots.py, no tools/ change, no drawer-side/printer hook (off-limits). Work =
static RE of the cache builder (Probe A) + analysis of the clean-JP-full-name band dump captured by
the prior BandGeom dispatch in work/p189/ (Probe B). No emulator run this slot (host-RAM caution).

## Probe A (static): the cache builder at 0x08042CB4 is a "find free run of N bits" tile allocator
- Called from Loop A with r0 = base (stager arg0) and r1 = 1 (run length). It saves r4-r8, then
  scans the bitset at base+8 for a free run of r1 bits.
- Algorithm: outer index i = 0 .. u16(base+2)*2; for each i test bit i (word i>>5 at
  base+8+(i>>5)*4, mask 1<<(i&31)). If free, attempt to extend a run of r7=r1 consecutive free
  bits (bounded by u16(base+2)*2); if the run fits, SET bits i..i+r1-1 (orrs/str at base+8) and
  return the run start i (adds r0, r5, #0 at 0x42D8C); if no run fits it returns 0 / continues.
- So the cached u16 is a TILE INDEX (a bitset bit position), allocated PER 8x8 SCREEN CELL in
  first-free-bit order. It is NOT a glyph-code table and NOT a fixed per-glyph region.
- The "cache-idx *2" in idx = (xtile%32)*2 + (ytile%32)*64 is the u16 BYTE stride (2 B per cache
  entry, 32 entries per ytile row => a 32x32 grid of u16 tile indices at base+0xF88). It is NOT a
  "2 tiles per glyph" indicator. The assignment's region question (1-tile 32 B vs 2-tile 64 B per
  glyph) is therefore ill-posed as stated: tiles are allocated per CELL, and a glyph receives as
  many tiles as the 8x8 cells its pixel box spans (see Probe B).

## Probe B (runtime dump, work/p189/): the name band is a dynamic tilemap; allocation is glyph-structured but position-dependent
- Screen state verified: work/p189/shots/Hikaru_no_Go_2__Japan__gba_f001400.png is the JP name
  entry with a full 3-glyph name (ぬねの) committed in the pill - a clean full-name surface. Dumps
  jp_f1400.bin / jp_f1600.bin are full 256 KB EWRAM captures.
- Base confirmed: the cache (base+0xF88) and tile rows (base+0x1798) align at base = 0x02031240,
  i.e. cache 0x020321C8, tile rows 0x020329D8 (the pinned band window), DMA source 0x020329B8.
- Cache decode at f1400: 14 meaningful cell->tile entries at xtile 2..8, ytile 3..4 (plus junk at
  ytile 31). Tile indices 1..14 allocated in first-free-bit order:
    (2,3)=1 (3,3)=2 (2,4)=3 (3,4)=4 | (4,3)=5 (5,3)=6 (4,4)=7 (5,4)=8 | (6,3)=9 (7,3)=10
    (6,4)=11 (7,4)=12 | (8,3)=13 (8,4)=14.
  Grouped by 2-xtile column pair, each fullwidth glyph occupies a 2-xtile x 2-ytile block = 4
  CONSECUTIVE tiles (128 B): ぬ={1,2,3,4}, ね={5,6,7,8}, の={9,10,11,12}, with an extra column
  xtile 8 = {13,14} (cursor/trailing element). Inter-glyph pitch = 2 xtile = 16 px; glyph height
  spans 2 ytile rows (12 px art inside a 16 px band, the partial row absorbed by rowclamp).
- Rendering the 14 tiles as 8x8 4bpp (low-nibble-left) shows the glyph strokes FRAGMENTED across
  the tiles with a per-cell row offset (work/p189/band_tiles_strip.png): no single tile holds a
  whole glyph and the byte stream is NOT a linear rows-of-N layout. So even though the allocation
  is glyph-structured, the dst byte stream the cave must emit is scattered by the per-cell tile +
  row offset, not a fixed stride.

## Why this slot stops (the relaxation removes one blocker, not the layout)
Main's relaxation removes pass-188's "cursor chain + dst addressing untouched" objection: the cave
may emit 8 B/row and own its cursor. But the prerequisites for authoring cave bytes are still unmet:
1. The EN target cell design is UNRESOLVED, and the dumps point at a real conflict rather than a
   derivable stride. The composer queue was re-laid at the body's NARROW pitch (pass 154/155:
   X_i = base + i*7, dialog stride 6), while the DMA3 blit / JP clean path consumes WIDE geometry
   (pass 173/187/188: JP = 8 B/pixel-row, 16 px; EN staged 4 B/row). Whether the fix re-lays the
   6x12 EN art out in wide 16 px cells (pad the 6 px glyph, accept the 7 px queue pitch no longer
   matching the cell) or keeps narrow cells and changes only the store/stride is a DESIGN decision
   the band dumps do not answer - and "every name surface pixel-matches body font" constrains it
   toward the keyboard's clean narrow rendering. Authoring either way without the decision is a
   guess.
2. rowclamp remains position- and cell-dependent (the per-cell row offset visible in the tile
   fragments); the cave's emitted rows must reproduce it and it is not a constant.
3. Dialog safety of the stager is still UNVERIFIED (pass-174/178 dialog-regression history: the
   confirm dialog renders its name through a related path). Hooking the inner loop risks regressing
   it.
On top of these, the pass-188 bar mechanism (ADDITIVE cumulative store 0x08042C06, ink-cap masks
0x08689D68/D88/DA8) still must be dropped, and the EN-vs-JP stride mismatch (4 vs 8 B/row) is only
half-understood without (1).

## Recommendation (decisive next step - resolve the design, then probe, then author)
1. Get the EN cell design decided (Main call or a keyboard-vs-pill rendering-path comparison):
   wide 16 px cells with padded 6 px art vs narrow cells + store/stride-only fix. This gates
   everything downstream.
2. Runtime probe on the EN all-A route (tools/ramwp.py + work/p187/scratch.gba): write-watchpoint
   0x020329D8 during a SINGLE-keypress burst to count rows/tile and isolate rowclamp for the
   narrow path (the f1299/f1400 multi-glyph bursts are not isolable); extract the keyboard
   body-font narrow row layout (the clean reference) to pin bytes-per-row / rows-per-cell / pitch
   for 6x12 art specifically.
3. Verify the confirm-dialog route's use of the stager before hooking it.
If the decision + probe show EN glyphs fit narrow cells and the body-font narrow row layout is
extracted, the pass-185 decode's design (absolute stores + synthesized narrow rows, cave owning
the cursor) is authorable at store 0x08042C06 under the relaxed constraint. If EN must match the
JP wide geometry, the queue pitch (pass 154/155) and the tile allocation (Loop A / cache builder
0x08042CB4) must be revisited together with Main before any cave is attempted.

## Checks
- No ROM built (build.py not run, build/ not written); no qa_shots.py; no tools/ change; no push.
- Static RE + analysis of the existing work/p189/ dump and work/p185/ stager decode. No emulator
  run this slot (host-RAM caution per contract).
- No drawer-side / printer hook touched (off-limits; reverted x2 history).
- Entry: this file. Status: bug (2) defect 2 line updated; defect 1 (W repaint) remains landed
  per pass 187.