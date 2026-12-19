# Pass 191 (2026-12-19): the name raster advances exactly 7 px across an 8 px tile grid, so no clean per-glyph cell pitch exists - the final defect-2 slot reports with the option set

## What this pass was

The final engineering slot for defect 2 (pill bars on every name glyph). Assignment: probe the
name tilemap's on-screen placement truth on scratch (all-A route), then either author the
free-tail cave replacing the stager inner-loop synthesis, or report the measurements and the
option set for Main to put to the user. Strict stop clause: no second design iteration.

## Measurements (scratch `work/p187/scratch.gba`, route `name_alnum_all_a`, `tools/mgba_run.py` under WSL)

Per-keypress shots f1504/1522/1540/1558/1576/1594 (`work/p191/shots/leg/`) pin each glyph's
appearance column; f1600 (`work/p191/shots/scratch_gba_f001600.png`) is the settled all-A pill;
f1760/f1800 (`work/p191/shots/dlg/`) are the confirm dialog.

1. **On-screen advance = 7 px, exactly.** Six glyph footprints; the white-apex column per glyph
   sits at x = 133, 140, 147, 154, 161 (period 7), and the per-column white counts over the glyph
   rows repeat with period 7 (`45300 35` per glyph). Ink rows 24-35 (12 rows with outline; white
   fill rows 25-34); ink span x128-174 = 6 glyphs x 7 px + 5.
2. **The 6x12 glyph raster is sliced across the 8 px tile grid.** The 8 px tile grid is absolute
   on screen, so a 7 px advance shifts tile-local phase by -1 per glyph. The defect bar row
   (screen row 32) shows it directly: its white local columns per tile are 5-7, 2-6, 1-5, 0-4(+7),
   0-3 across the five tile columns 128/136/144/152/160 - one glyph's raster columns landing in
   two consecutive tiles with the phase drift. The bar itself is a constant-foreground row word
   (white across the glyph counter hole too), i.e. corrupted row content, confirming the
   pass-190 addendum: the stager's mask/blend/additive chain corrupts row content, not placement.
3. **Changed live VRAM (shim window) = 0xC020-0xC19F: 12 32-B tiles = 6 tile columns x 2
   tile rows**, matching 6 glyphs x 7 px = 42 px span wrapped in 8 px tiles. Per tile, row 0 of the
   top chunk and the overflow rows are zero (row clamp 7+5 with 1-row lead gap re-confirmed in
   the tile bytes); the 12-tile zone is exactly one glyph-row-pair per tile column.
4. **The map and OAM are static across typing.** No map write and no OAM write at the pill
   between pre-input (f1494) and typed (f1600); the name slots' map cells pre-exist and typing
   only rewrites tile data at the indices they point at. All four BGxOFS registers do change
   (11,0) -> (35,6) at ~f1600 (with MOSAIC 2F00->2048, BLDCNT 0010->0709) but the f1600 shot is
   pixel-identical to f1594 outside the pill/cursor band: the scroll write lands at frame end
   (exit-animation setup), not a placement move.
5. **Expressibility verdict.** The map's cell grid is 8 px. The measured on-screen advance is
   7 px, which matches neither an 8 px single-cell placement nor a 16 px wide-cell placement as
   a per-glyph footprint: 7 px advance is realizable in this map only by the existing
   slice-across-cells content mechanism (glyph raster written at 7 px pitch into 8 px tiles,
   2 tile rows per glyph, 12-tile zone) - and that mechanism is precisely the corrupting
   synthesis chain. There is no clean per-glyph placement of the 6x12 body art at any cell pitch
   this map offers, so the authoring branch (cave emitting clean atlas slices in "the map's true
   layout") has no true per-glyph layout to emit into: any cave would have to reproduce the
   sliced-across-cells raster verbatim, i.e. re-implement the corrupting chain's geometry with
   clean content, through a band->zone relay whose band-slot geometry (4 slots x 32 B per glyph vs
   2 tiles per glyph on screen) does not close with the pinned constants. Per the assignment's
   branch 3 and the slot framing, this slot does not author.

## Not resolved here

- Body/dialog-line pitch parity: the confirm-dialog echo line at f1760/f1800 glyphs touch
  (no zero-gap columns), so the body font's on-screen pitch could not be measured cleanly
  from these frames. It is not needed for the verdict above (7 px matches no cell pitch at all)
  but it is the input to the "off-pitch vs body" question if a user option re-opens the line.

## Option set for the user (via Main; no further slots without a user decision)

1. **Drop the fix**: ship defect 2 as-is - the name pill keeps the bar across every glyph.
2. **Wide-spaced clean glyphs**: accept a clean 6x12 glyph per 8 px map cell (8 px advance,
   glyphs touching, no bar) - on-screen name pitch becomes 8 px and off-pitch vs whatever the
   body pitch turns out to be; needs a new synthesis pass, not a constant tweak.
3. **Bars but clean art**: keep the 7 px sliced advance and only repair the corrupted row words
   (rewrites the row-word synthesis wholesale per the pass-190 addendum; largest RE risk, the
   band->zone relay geometry above is unresolved).

## Harness gotchas hit

- `tools/mgba_run.py` only boots under WSL: the python bindings build is
  `tools/mgba-build/python/lib.linux-x86_64-cpython-314` and the shim preload happens in the
  `mgba_env` boot seam; plain Windows python fails with `mgba._pylib` / `EReaderScanLoadImageA`.
- Legacy crops `work/p191/shots/pill_f1490.png` / `pill_f1600.png` are 840x228 (old pass crops),
  not 240x160 screen shots; measure pitch only on fresh 240x160 `--shot` frames.