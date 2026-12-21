## Pass 221 (2026-12-21): pill cave writes both tile rows of each glyph pair

### Defect

The pass-217 pill-unshear cave synthesized band tiles 1-6 from the live name
string (tile t = char t-1), which fixed the white bars but not the tilemap
geometry: the pill map (VRAM dump base 0xF000) pairs two tiles per glyph
position - row 3 cols 16-21 = tiles [1, 2, 5, 7, 9, 11], row 4 = [3, 4, 6,
8, 10, 12], so glyph k uses tiles (1,3), (2,4), (5,6), (7,8), (9,10),
(11,12). The old cave wrote only tiles 1-6, so glyph 0's bottom row showed
char 2 under char 0 (tile 3 = char 2), glyph 1's bottom showed char 3,
glyph 2 showed chars 4/5, and glyphs 3-5 used the engine's sheared tiles
7-12. Reproduced on-screen with `tools/routes/name_entry_distinct.txt`
(6 different composer picks): top and bottom rows differed inside every
position 1-3 (LLM vision, `work/qa/pill_distinct.png`).

### Fix

`tools/mk_pillunshear_cave.py` (promoted from `work/p217/build_cave.py`)
adds an inner tile loop writing each char into both pair tiles:
tile = 2k+1+j for k >= 2, k+1+2j for k < 2 (j = 0 top, 1 bottom).
Cave 176 -> 200 B, same hook (0x08007316) and zero run (0x081BDA04);
`patches/code_pillunshear.tsv` regenerated from the Japanese base ROM.
`build.py` applies it last, drift asserts green.

### Proof (cold-boot key routes + LLM vision, not VRAM)

- `name_entry_type` (W x6) f1700: 6 identical narrow W's, top and bottom
  rows the same per position (`work/qa/pill_pairfix_w.png`).
- `name_entry_distinct` f1700: 6 distinct glyphs, top and bottom rows
  identical inside every position - the pre-fix two-char-per-glyph defect
  is gone (`work/qa/pill_pairfix_distinct.png`).
- Regressions: `campaign_story` f4835 keyboard panel clean;
  `name_commit` f1660 main menu, save round trip intact.
- `tests/test_pillunshear_pairs.py` (new, 3 tests): formula covers tiles
  1-12 exactly once with the map's pair rows; assembled cave has the pair
  loop and both formula arms; shipped TSV matches the builder byte-for-byte.
  Full `tools/check.py`: 636 passed, 12 skipped.

### Next

Release pending the user's go (v0.8.2 is the last published). 8-char
extension still queued behind the save-format migration decision.
