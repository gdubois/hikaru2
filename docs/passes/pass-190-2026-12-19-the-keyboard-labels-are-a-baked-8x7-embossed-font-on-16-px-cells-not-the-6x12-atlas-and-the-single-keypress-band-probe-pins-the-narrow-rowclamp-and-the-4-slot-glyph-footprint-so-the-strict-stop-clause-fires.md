## Pass 190 (2026-12-19): the keyboard labels are a baked 8x7 embossed font on 16 px cells, not the 6x12 atlas, and the single-keypress band probe pins the narrow rowclamp and the 4-slot glyph footprint, so the strict stop clause fires

Slot: defect 2, third slot, opened under Main's design decision - target = pixel-identical to the
keyboard's narrow rendering (same glyph rasters, same narrow pitch, same palette), no wide-cell
relayout, no drawer-side geometry constants. Measurements only per the strict stop clause; no code,
no TSV, no build, no emulator run beyond the assigned probe, no push.

## Step 1 - keyboard-vs-pill comparison (target semantics attempt)

- Keyboard labels measured from the pass-186 all-A shots (`work/p186/allA/full_1600.png`,
  crops `work/p186/crops/kb_row0_Am_x8.png`, `kbd_full_x5.png`): keycap glyph = 8x7 px, white
  (255) core with a 1 px black (0) right shadow on panel gray (148); cell pitch 16 px (grid
  separators at x15/31); three screen colors total in the label region.
- Narrow atlas slice (base 0x0880C57C, P=base+36*code, 6x12 2bpp low-nibble-left, 3 B/row, tones
  0-3; decoded clean incl. the repainted W, passes 186/187) has a DIFFERENT topology: 11 ink rows
  for 'A' (apex + legs + crossbar) vs the keyboard's 7-row embossed form. Not the same raster, and
  not a palette remap of it either. The pin's attribution ("keyboard renders the SAME 6x12 atlas
  cleanly at narrow pitch", pass 186) is refuted: the keyboard renders its own baked font.
- VRAM location search: the keyboard glyph bytes were searched in the full 96 KB runtime dump
  `work/p186/allA/vram1490.bin` (dump sound: 98304 B, longest flat run 9472 B) under 4bpp
  contiguous-tile, 4bpp phase-split (glyph straddling tile rows y48-51 / y52-55), 8bpp bitmap row,
  and 1bpp packings, with ALL palette-index assignments (P, W, K distinct over 0-15); 2bpp excluded
  by palette depth (the screen uses >=5 palette entries, a 2bpp tile stores only indices 0-3).
  Zero hits in every family. The label pixels are therefore not a plain BG tile/bitmap region in
  the runtime dump: the keyboard label's upload/draw path is not the stager's band mechanism, and
  the label is static across input frames (pass 186 diff crop: diff region = pill only).

## Step 2 - single-keypress band probe (assigned measurement)

Command: `ramwp.py work/p187/scratch.gba --route tools/routes/name_alnum_all_a.txt --from 1494
--frames 1512 --range 0x020329D8:0x80:4` (first 'a' at f1498; one press captured). Log:
`work/p190/wp_band_firstpress.log`.

- 24 stores, all f=1511, pc=0x08042C0A (the `str r0, [r2]` of the stager store 0x08042C06),
  lr=0x08042A45 (inner loop), access=write. 4 B per pixel row (r2 steps +4) - confirms the EN
  narrow staging width (one additive 4-byte word per pixel row).
- Per glyph the stores land in FOUR tile slots at 0x020329D8 / 0x020329F8 / 0x02032A18 /
  0x02032A38 - pitch 0x20 = 32 B = one 8x8 4bpp tile each; glyph footprint 0x6C.
- Art stream (r3=0x08047D30, r4=8): 12 pixel rows clamped 7+5 - 7 rows at slot 0 rows 1-7
  (0x29DC-0x29F4), 5 rows at slot 2 rows 0-4 (0x2A18-0x2A28).
- Pad stream (r3=0x08047D14, r4=1): same 7+5 clamp - 7 rows at slot 1 rows 1-7 (0x29FC-0x2A14,
  all-zero words), 5 rows at slot 3 rows 0-4 (0x2A38-0x2A48, shadow-nibble words 07/08).
- Rowclamp, measured: the top tile-row chunk takes 7 rows leaving row 0 unwritten (zero-fill at
  0x29F8), the bottom chunk takes 5 rows leaving rows 5-7 unwritten. So rowclamp is PER TILE-ROW
  CHUNK (7 into an 8-row tile with a 1-row lead gap), not a per-glyph constant - the pass-189
  "rowclamp is cell-dependent" note resolves on the band side as this 7/5 split.
- The probe also shows the stager writes ONLY pill rows: nothing in the keyboard region is touched
  by the press (the band window is pill-exclusive).

## Strict stop clause - fired

Condition 1 holds: the keyboard path is a different surface (scene-init static art: static across
input frames, its pixels not a plain BG region of the runtime VRAM dump, not written by the
stager's band). Additionally the design decision's own constraints are self-contradictory against
the measurements: "same narrow pitch" (7 px queue pitch, pass 154) vs the keyboard's measured 16 px
cell, and "same glyph rasters" vs the baked 8x7 embossed font that is not the 6x12 atlas.
Pixel-identical-to-keyboard is therefore unimplementable as stated without a relayout invention
(the constraint forbids) - a blocker/decision for Main, not a probe gap. Steps 3-4 (confirm-dialog
gate, free-tail cave) were NOT attempted; no second design iteration in this slot per the clause.

## Disposition / leads for the retarget decision

- Measured reachable candidates: (a) the body/dialog font = the 6x12 atlas at the body's narrow
  pitch (the "rest of the text" rendering the user accepts); (b) the keyboard's baked font as new
  art (relayout - needs approval); (c) defect-2-only: fix the band geometry so the pill renders
  the atlas cleanly at the existing queue pitch.
- The pinned band-side layout (store 0x08042C0A, 4 B/row, 4 slots/glyph at 0x20 pitch, art+pad
  streams, 7/5 rowclamp with lead gap) is the starting point for any of these; the screen-side
  mapping still runs through the DMA3 blit geometry (drawer-side constant, untouched).
- Defect 1 (W repaint, patches/gfx_nameatlas_w.tsv) remains landed per pass 187, independent.
- v0.8.3 remains the published release; no push this slot.

## Addendum (same slot): dialog-gate baseline and band-word derivation negative

Run after the stop was recorded, before hand-back; measurements only, still no code/TSV/build.

- Dialog gate (change-list step 3, attempted now as a baseline for any future hook): `name_commit`
  on `work/p187/scratch.gba`, shots f1360/f1400/f1450/f1500 -> `work/p190/gate/`. The confirm
  dialog renders correctly unhooked: f1400 shows the dialog box ("Name: WWW" / "Is ..." + OK
  button), f1450 the accepted return to the entry screen with the pill re-staged. Crop
  `work/p190/gate/pillcrop_f1400.png` shows the defect-2 bars as 1 px vertical ink columns at the
  7 px-pitch tile boundaries between adjacent glyphs, matching the probe's pad-stream shadow words
  (slot 3 words 07/08). The dialog path is currently clean; any inner-loop hook must preserve it.
- Band-word derivation negative: the probed first-press words (work/p190/wp_band_firstpress.log,
  glyph 'A', slots 0-3, rows g0-g11) were tested against the atlas slice at base 0x0880C57C +
  36*65 under every placement hypothesis tried: 4 nibble/bit orderings (4bpp low-left, 4bpp
  high-left, 2bpp 12-px lo-first, 2bpp hi-first), glyph x-offsets 0-9 over the 16 px tile-pair
  window, tone maps {1,2,3} -> {7,8,9} in all permutations with bg -> 0, and both nibble readings
  of the probed words. No combination reproduces a probed row word: the stored words are not a
  clean placement of atlas rows under any tested hypothesis, so the stager's mask/blend/additive
  chain corrupts row content itself, not only the band geometry. Any retarget must rewrite the
  row-word synthesis, not just the dst addressing.

Checks: `tools/splitstatus.py --check` green (pass entry + status list line + Resume rewrite;
re-run after this addendum).