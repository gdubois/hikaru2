## Pass 81 (2026-11-29): the VS-board counters ship W / D - the letter box is 14 px

Dispatched as the queued "engine-sized door" from status (the pass-70 VS-counter map said an
in-place repaint cannot close them: the counter glyphs live in three shared HG02+HG05 label
records, and the score digits are engine-drawn).

- The three label pairs: `0x841148` (opponent-select board), `0x841A58`, `0x842368` - each an
  HG02 record + HG05 plate holding `0 勝` and `0 分`. Only the glyph moves; the digit beside it
  is the engine's own text, so no code stage.
- Stage `patches/gfx_vscounters.tsv` (5 rows, 4480 tile bytes) through `tools/gfx_hg05plate.py`.
  Applying needed a real fix in that tool: `repaint_band` now applies per band instead of per
  item (lines 536-541), which is why the shipped `0xEDAFC8` *File select* stage stays
  byte-identical (`tests/test_gfx_hg05plate.py` green).
- Copy decision: `W` (wins) and `D` (draws) - the **user's ruling already on file**
  (`docs/decisions.md` 16: rank counters 0勝/0敗/0分 -> W / L / D, "label slots fit ~2 glyphs;
  standard sports abbrev"). The measurements agree with it: the label band is 14 px wide, `WIN`
  typesets edge-to-edge with its outline clipped, and single result letters are already shipped
  (`0x6DF4E8`/`0x7AAD5C` `W` beside `Tie (draw)`, `0x019B84`/`0x019B88` `W`/`B`, `0x02E464` `W`).
  Measurements recorded in `docs/re/vscounters.md`.
- Proof: `work/gfx/p81/vs/` f1900/f2350 EN vs JP `work/gfx/p81/vs/jp2/`, stacked
  `work/gfx/p81/vs/stack_f1900_f2350.png`. f1900 vs the stage-only scratch: 396 px differ,
  bbox (66,75)-(224,90), left box 149 / right box 149 / pill 98, all inside the declared label
  boxes. f2350 = 0 px: on that route the counter tiles stream into VRAM but no OAM cell displays
  them, so that shot cannot move.
- Pinned by `tests/test_gfx_vscounters.py` (4 tests: stage wired, box ink moves, JP glyph gone,
  zero movement outside the declared boxes - measured on decoded canvases, not a screenshot).
- Promoted tools: `tools/objprobe.py` (OAM/Object decode dump), `tools/rawtile.py` (raw 4bpp
  tile sheet at an offset); `docs/re/seam.tsv` rows added for both and for the new test.
