## Pass 134 (2026-12-14): run 6 pins the pill caller at 0x48E4 and the glyph dst band at 0x0600C427; code-to-slice and the narrow index stay blocked

User-funded continuation of the narrow-name investigation (run 6, after the v0.7.1
cut). Five open pins were targeted; three landed, two stay blocked with narrowed
search spaces. No ROM/text/stage change; the pitch rows stay UNSHIPPED. Full
evidence in docs/re/name-entry-doubling.md §9 addendum 5.

Method: pass-130 live vramfull diff (f1100 vs f1180/f1200) over the whole 0x18000
window; VRAM write-watchpoints (new tool fact: mGBA write-watchpoints fire on
VRAM - the ramwp silence is read-watchpoints only); EWRAM write-watchpoints on
the SRCBUF head; wr1169/wr1180 wram dumps for SRCBUF vs VRAM band alignment;
frame-boundary DMA scan (tools/dmawatch.py, negative for DAD in C000-D000).

- Pin 1 (pill caller) pinned: blit 0x726C is fed from the function at 0x48E4
  (`bl 0x726C` at 0x4918); the wrapper 0x4930 calls blit2 0x7594, and 0x49C4's
  own loop uploads 32 uniform stripe tiles to 0x0600F000 (plate surface, not
  glyphs). Record object: P/rec 0x0201C7E4, srcbuf 0x020329B8, arg1 0x300, 2 rows.
- Pin 2 (code->slice) new blocker, narrowed: SRCBUF = EWRAM 0x020329B8, row
  stride 0x1000; glyph band staged at row+0x27 by input-path store pc 0x00A4D4
  (lr 0x042C87) x1/press plus printer store 0x42C0A x1/press; single staging
  copy (the earlier double-staging reading was a window artifact). Index rule
  unpinned; search space = the 0xA4D4 helper chain's source load + 0x42C0A.
  Positional-vs-code needs a distinct-code route (name_entry_type types 0x82CA x6).
- Pin 3 ([blit_sp+0x84]) pinned: 0 on all 17 pill CLEAR hits; the pill takes the
  CLEAR path so the SET-path remap never runs on the pill.
- Pin 4 (glyph dst) pinned on the dst side: on-screen glyph pixels are 4bpp BG
  tile data at VRAM 0x0600C427.. (row spans C000/D000), byte-identical to
  SRCBUF+0x27; NOT under the carrier at 0x0600. Write channel is a sub-blocker
  (watchpoint pc cluster 0x732A-0x7342, halfword step 2; the CLEAR row DMA's
  linear mapping cannot produce the src+0x27 -> dst+0x427 skew; candidate
  alternates all zero at f1169).
- Pin 5 (composer narrow index) open: composer family pinned (0x040744/0x0408F0/
  0x040EBC) but no docs record the narrow index rule; candidate index computation
  at 0x40EA6-0x40EB4 unverified. Next probe defined in the addendum.

Repaint remains BLOCKED on pin 2 and pin 5. New tooling: tools/blitwp.py (blit
frame dump at watchpoint hits) and tools/vramdiff.py (VRAM dump diff with band
merging, tests/test_vramdiff.py).