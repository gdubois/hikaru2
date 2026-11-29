## Pass 82 (2026-11-29): the nigiri pill ships ODD and the cart holds no even variant

The free-play match's black/white animation (`tools/routes/freeplay_game.txt` f3300-f3750,
the hand holding the stone tray) announced 奇数 ("odd") in green-and-white baked art.

- Attribution: `tools/gfx_windowattrib.py` fill `0xB6D000-0xB6DA00` `--step 0x20`, f3550, plus a
  verbatim tile-by-tile match of the OBJ VRAM window `0x17300-0x174C0` against the ROM. The pill
  is 8 raw 4bpp tiles (`0xB6D45C/47C/49C/4BC`, `0xB6D29C/2BC/2DC/2FC` at screen cells
  x7/15/23/31, y139/147) plus 6 tail/cursor tiles; it renders with OBJ palette 14 (`0x3C0`:
  index 1 white, index 6 pill green). The pill frame **and** the two kanji are baked into the
  same tiles - each tile carries ring pixels and glyph ink.
- Dead end worth recording: the text-is-runtime-composited hypothesis is false here. Three
  route timing shifts (+5/+9/+14 idle frames) produce byte-identical OBJ windows, and a
  whole-ROM look-alike search (signature byte runs from the corner tiles, then a <=8-pixel
  diff over every 4-byte position) found **no second parity variant anywhere in the cart**. The
  engine therefore has no 偶数 art to switch to: the animation always announces odd, so
  `ODD` is the complete fix, not half of one.
- Stage: `tools/gfx_matchpill.py` -> `patches/gfx_matchpill.tsv` (8 rows). Only the interior
  rectangle x12-35,y141-151 is rewritten - ring, tail and cursor keep their bytes - green
  background plus white 5x7 caps from `gfx_font`, centred (rule: text in pills is centred).
- Proof: `work/gfx/p82/pill/en_tag.png` (built ROM, f3550) next to `jp_tag.png` - ODD centred,
  ring corners and the hand/tail untouched.
- Pinned by `tests/test_gfx_matchpill.py`: the interior must equal the `GLYPHS` typesetting
  pixel-for-pixel and every pixel outside it must be JP-identical. Battery row
  `freeplay_nigiri` (route `freeplay_game.txt`, f3550) added to `tools/qa_tour.py`, because the
  pill exists only inside the animation.
