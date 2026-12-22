## Pass 233 (2026-12-22): menu-button ASCII advance-5 printer pinned by exclusion, counters fragment is a fixed-slot remnant

The pass-232 gate's remaining real defects are one visual family: menu-button
labels (collection f3450/f3600, "COLLECTION"/"STONE...") and the freeplay
NEW badge (freeplay f2200, p75_all f8050) draw ASCII at 5 px pitch into 8 px
glyph tiles - consecutive glyphs overlap by 3 px (label3 zoom: checkerboard
of overlapping tile ink). JP draws the same surfaces cleanly (katakana 8 px,
advance >= 8). Plus the freeplay_counters / freeplay_game f1900 composer
fragment: a 2 px sliver at the side box's right edge, format-independent.

Falsified levers (all on scratch ROMs, cold-boot shots):
- The 0x40DF0 footer printer: `asrs r0, r0, #1` at 0x40FD6 -> `movs r0, #8`
  (ASCII advance always 8) - no effect on collection buttons. pcbreak on
  0x08040DF1 from frame 800, 20M steps: no hit. Buttons do not use 0x40DF0.
- Every div-by-2 idiom site in the printer/stager region, patched to
  `movs r0, #8` (0x40FD6, 0x4159A, 0x41644, 0x416B4, 0x416E4, 0x422DA+4,
  0x42452+4, 0x42952+4) - no effect.
- Descriptor census: record shape +6 CA / +8 CC / +10 CE / +12 tail. The
  whole ROM holds exactly 64 CC=10/CE=10 descriptors; 62 are the
  pass-223/226 footer set. The two extras: 0x6D4696 (CA=3, tested - no
  effect) and 0xB6D19C (CA=65524, coincidental bytes). The button printer
  does not read descriptor CE.
- Width table: the only "ASCII all-5" run (0xD7CDF) is a sine/cosine table.
- Pill staging 0x020329B8: ramwp write watch during collection - 0 hits.
  Tilemap 0x9800 is written via DMA (vram_watch: first writer PC 0x188),
  so the button printer stages in a different EWRAM buffer that still has
  to be identified (DMA source capture is the next lever).

Counters fragment: format-independent. Candidates A-J/K tested on screen:
`%4d`/`%d`, `%5d`, labels W/i/full-width W (cp932 0x8276, rendered as 8 px W),
`W/` double label, and a two-pair format all leave the identical 2 px
sliver at the same x. It is a fixed-slot remnant (pair 2's first column or
box decoration) hidden in JP by the 16 px kanji label drawn over it, not a
format-width defect. Fixing it needs a composer draw-order patch, not slots.

State: the pass-232 inventory adjudications (name_confirm_dialog f1720,
tutorial_bubbles word-wrap, survival_game score badge, freeplay_game /
freeplay_resign blank bottom plate, name_alnum_all_a 1600/1830,
name_entry_mash / name_native_nn keyboard-peek exemptions,
name_overflow7_confirm f1500, judge retry-once) are landed and green
under check.py (645 passed). On build 09ad3fd2 the full gate ran
(drive 190 s, judge 31 min, 298 verdicts) and left exactly 5 fails, all
this family: freeplay f2200, freeplay_counters f1900, collection
f3450/f3600, p75_all f8050. Two more fails were authoring bugs fixed
here: the ";" inside the keyboard-peek parenthetical split the checklist
into a fragment question (name_alnum_all_a f1600, name_overflow7_confirm
f1500), and the name_entry_pill f1300 question demanded "same font as
the rest" - the pill font is by design (pass 154); reworded to
per-cell separation, re-judged PASS. DMA source capture is closed as a
lever: the 0x040000B0 literal-pool entries (0x7F0A8, 0x7F0C0) have no
PC-relative loads - the DMA setup is data-driven. The next lever is a
RAM-write trace of EWRAM regions other than 0x020329B8 during
collection init, or a PC break on the tilemap staging writer found via
vram_watch --at. The button/badge advance-5 family and the counters
fragment remain OPEN; the v0.8.4 BPS stays uncut while the gate is red.
