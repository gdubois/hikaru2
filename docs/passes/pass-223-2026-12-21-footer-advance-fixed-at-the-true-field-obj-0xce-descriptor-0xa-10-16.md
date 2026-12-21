## Pass 223 (2026-12-21): footer advance fixed at the true field - obj+0xCE (descriptor +0xA) 10 -> 16

## What happened
The pass-222 addendum closed the options footer with an `m`-free string
(` Gender / Sex`) on the theory that the footer printer advances 5px into 8px
glyph tiles, and pinned the fix as "obj+0xC8 (10 -> 12 gives pitch 6)" - the
wrong field. Disassembling the 0x40DF0 layout routine from a watchpoint-pinned
boundary showed the ASCII advance is `ldrh r0, [obj+0xCE]; asrs r0, #1` added to
r5 at 0x40FD0-0x40FD8; fullwidth chars use obj+0xCC in the x formula at
0x40F5E-0x40F78. obj+0xC8 is the box width (16), not a pitch. C8/CC edits were
vision-tested on scratch and had no effect; only descriptor +0xA (obj+0xCE)
moves the advance.

JP strings are all fullwidth (CC=10, clean); EN ASCII inherited CE=10
(advance 5), shearing every glyph over the previous glyph's right stem
(options footer `Gen?er / Sex`, m+e -> n, magenta artifact at advance 6).

## Fix
`patches/code_footeradvance.tsv` (new GFX_STAGES entry, 43rd stage): CE
`0a00 -> 1000` (advance 8 = glyph width) at all 17 descriptors with
CA=1, CC=10, CE=10 (strict scan, 16 hits, plus the 0x6F15B4 table head whose
string follows its 5-entry table). EN ASCII confirmed for the y=147/148
footers: Free Setup / NEW GAME / New Game / `E cancels the link` /
Stone Browser / Save complete. / Gender / Sex. CE feeds only the ASCII
advance + the 0x81AB y-step (no 0x81AB in EN strings), so the change is inert
for fullwidth-only use. `tests/test_footer_advance.py` pins the stage shape
and base/built bytes; `docs/text-index.tsv` row e17 covers the 17 writes.

## Proof (full build, cold-boot key routes, LLM vision)
- Build: `build.py` green, sha1 `b9fa9e7db5881c98752300c7291a54ad2cb2a620`.
- Options f2550 (warp poke 800:0x0202A9A8:6): footer ` Gender / Sex` -
  ink-run measurement: glyph cells at 8, 16, 25, 32, 40, 46, 64, 80, 88, 96
  (8px cells from x=8, no merges, no clipping, no magenta). The 'd'/'r'
  look stylized at 4x; ink runs prove correct cells.
- Menu f1700 and title f330/f4100: no regressions (PUSH START BUTTON,
  copyright lines clean).
- `tools/check.py`: 638 passed (incl. new footer test), 12 skipped, 1
  deselected (vision), after the e17 index regen.

## Open (unchanged)
- survival_course composed panel lines garbled (pass 222 addendum): same
  printer family, separate RE pass - descriptors at (0x55, y) with CE=12
  were already pitch 6; root cause not yet pinned.
