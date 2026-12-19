## Pass 187 (2026-12-19): the atlas W slice repaints as a legible 6x12 W and the narrow band geometry is reported as unbounded
## What happened
This slot is pass 186's "next slot": land bug (2)'s two defects or stop-and-report the
unbounded one. Defect 1 (the W data defect) lands as a gfx stage row. Defect 2 (the narrow
band-geometry defect) is measured against the JP clean path and the drawer blit, found not
bounded to a single store-site/band-write constant, and reported per the ticket's clause 3.
No printer hook, no drawer-side path touched (both reverted twice, pass 174/178/183).
## Defect 1 - the W slice repaint (lands)
The narrow atlas base is `0x0880C57C`, per-code slice `P = base + 36*code`, 6x12 2bpp
low-nibble-left, 3 bytes/row over 12 rows. It decodes as a CLEAN body font for every ASCII
`0x20..0x7E` except `W` (0x57): the slice at file offset `0x80D1B8` (GBA `0x0880D1B8`) still
held the unpatched original data, a vertical barcode (column ink counts `[7,11,11,11,11,7]`,
i.e. every column lit on most rows). The fix is a single 36-byte repaint:
- `patches/gfx_nameatlas_w.tsv` - one row at `8442296` (= `0x80D1B8`), old = the barcode
  bytes, new = a hand-authored 6x12 W built from the font's own stroke convention (2 px
  tones `@`=3 / `+`=2, top row of the body-W topology) and the body-W silhouette (outer
  verticals + converging middle spike).
- Registered in `build.py` `GFX_STAGES` (so `tests/test_stage_shape.py` and
  `tools/audit.py:gfx_stages` see it) and covered in `docs/text-index.tsv` row `g28`
  (`ranges=0x80D1B8+0x24`, `status=painted`); `docs/text-index.md` regenerated.
Provenance constraint: the on-screen body W is a 9 px proportional glyph that cannot be
placed in the 6 px cell, and the clean atlas has no other W to resample. So this is the
"nearest legible variant" the ticket's fallback clause permits: a 6x12 W with the font's
stroke weight and cell metrics, delta documented (the middle converges to a bottom spike
rather than the body's separated 3-top/2-bottom marks). `tests/test_gfx_nameatlas_w.py`
pins both the defect (base slice is a barcode) and the fix (shipped art is a legible W, not
a barcode, on-palette tones only). Pure, no build, no emulator.
## Defect 2 - the band geometry (measured, reported, stops)
Measured on the settled frames, JP base vs the English build, band `0x020329D8`:
- JP clean path stages **8 bytes per pixel-row** (two 4-byte words, e.g. `00 99 99 99 | 00 88
  88 88`), and the pill/dialog render clean.
- The English narrow path stages **one 4-byte word per pixel-row** (3 bytes of 2 bpp art + 1
  pad byte; the store site `0x08042C06` advances its cursor `+4` per word), e.g. `00 90 98 07`
  repeated. The drawer blit (DMA3 mailbox `0x40000D4`, row loop `0x72E4..0x7348`) copies the
  band as a flat block in the wide geometry, so the narrow 4 B/row rows land mis-stride in
  VRAM and every even glyph renders as bars (all-A = compressed bars-with-hats, all-W = bars
  + magenta cap) while the keyboard, which uses its own 8x8 8bpp art, stays clean.
Why it is not bounded: correcting it requires the narrow 6 px art to be re-staged into the
wide 8 B/row cell geometry (a row-loop/stride change spanning the stager + store), not a
single packing/stride constant at one site; the band format the blit consumes was never
pinned to a value a cave at the store site can emit. The drawer-side route is off-limits
(reverted twice). Per the ticket's clause 3 this slot reports the measured geometry above and
stops on defect 2; defect 1 still lands.
## Vision proof (current state, defect 2 open)
Scratch build (`tools/gfx_scratch.py`, all stages incl. the new W row) on the all-A leg
(`tools/routes/name_alnum_all_a.txt`) at f1600/f1800: the pill still shows bars-with-hats
(defect 2 open, unchanged by the W repaint), the keyboard stays clean, and the non-W glyphs
are untouched by the stage - i.e. defect 1 introduces no regression. The W repaint itself is
proven statically (decode of the shipped bytes) because defect 2 masks it on every pill/dialog
surface until the band geometry is fixed.
## Checks
- `python -X utf8 -m pytest tests/test_gfx_nameatlas_w.py tests/test_stage_shape.py` green.
- `python3 -m pytest -q` under WSL: 599 passed, 12 skipped, 0 failed (the Windows-side
  `mgba._pylib` failures are environmental; the shim tests pass under WSL per pass 156).
- `docs/text-index.tsv` check `[]`; md regenerated.
- No `build.py` run, no `build/` write, no push.