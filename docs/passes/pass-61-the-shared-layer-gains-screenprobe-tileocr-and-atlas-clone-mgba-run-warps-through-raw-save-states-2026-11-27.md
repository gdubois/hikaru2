## Pass 61 - the shared layer gains screenprobe, tileocr and atlas_clone; mgba_run warps through raw save states (2026-11-27)

2026-11-27. Shared package (`tools/shared`) commit `9cb96ad`; both repos bumped to it.

## What landed

- **`screenprobe.py`** replaces the AGENTS probe chain (`vramfind.py` + `lzmatch.py` +
  `vramsum.py` + `blobs.py`) with one call: `screenprobe.py ROM V.BIN PAL.BIN` attributes every
  non-flat 32 B VRAM block to raw ROM, an LZ77 output, an HG04/HG05 payload (chunky -> planar
  transcode), an unaligned raw copy, or runtime; then matches HG03 ramps against the palette dump.
  On the real f2920 title/attract dump: **1,758 distinct blocks, 239 runtime-only** - the
  unaligned-copy fallback reclaims 615 blocks the old chain called runtime, and **0 LZ hits**
  reproduces `docs/re/graphics.md` ("the runtime-composed pieces are not LZ'd"). ~4 s per dump.
  Pinned by `tools/tests/test_screenprobe.py` (synthetic screen with one block from each source).
- **`tileocr.py`**: OCRs a tile-drawn screen - every VRAM tile byte-identical to a font-atlas tile
  prints its offset, atlas index and (with `--tbl`) the table character. Pinned synthetically.
- **`atlas_clone.py`**: cost of cloning one HG04/HG05 record - size (HG04 `16+cnt*64`; HG05
  `16+cnt*8+longest run`), every absolute u32 pointer site to repoint, and the smallest fitting
  free caves. Real run on the name-entry atlas `0xF447D0`: size 0xB910, **no absolute pointers**
  (computed-offset reach - consistent with the missing pairing table), cave `0xFB4488` len 0x4BB78.
- **`hgscan.py`** upgrades: `--pal PALBIN` recolours 4bpp renders from a PAL RAM dump (RGB output),
  and montage tiles carry their record offset as burned-in text - the pass-60 sheets can now be
  quoted by offset without cross-reading `index.tsv`. (Pass 60's other prerequisite, the HG05
  run-table base and chunky-4bpp plane order, was fixed in the previous shared commit `a4ff287`;
  the whole-dump re-render is still owed.)
- **`mgba_run.py --state FILE / --save-state FILE`** in **both** repos: raw mGBA state stream,
  frames count from the warp. Proven on shipped screens: game 2 name-entry f900 state -> warp +3
  frames mean pixel diff 0.02 (blinking caret); game 1 title f4200 -> warp +2 frames is the same
  title card (go-stone blink only). Cold boot stays the default.
- **`tests/test_shared_scripts.py`** in both repos: the shared package's tests are `main()`-style
  scripts, and pytest collected **zero** of them - importing without running. The new gate test
  executes all 15 shared test scripts as subprocesses, so `check.py` actually pins the package.

## Gates

hikaru2: 210 passed, 12 skipped. hikaru: 165 passed, 6 skipped (after the submodule bump - its
checkout still lagged and `tools/gbagfx.py`'s shim pointed at a missing shared file; three test
collections failed before the bump). Nothing pushed; user's say-so needed.
