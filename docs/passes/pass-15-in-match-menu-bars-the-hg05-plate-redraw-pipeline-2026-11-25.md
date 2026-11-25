## Pass 15 - in-match menu bars: the HG05 plate redraw pipeline (2026-11-25)

**First graphics redraw, and the pipeline phase-7 will reuse.** The ten SELECT-menu action
bars (終局確認 / 投了 / パス / 中断 / オプション | 待った / 検討 / ヒント / 地合分析 /
サポート) are now English on the live in-match menu, shot-proven in both highlight states.

**The bars are not HG04.** The pass-04 survey guessed the title/menu 4bpp HG04 bar family; the
live match menu proved otherwise. On the `freeplay_menu` screen the pill *shapes* are BG/OBJ but
the *labels* are one **HG02+HG05 OBJ label pair** (`HG02 0xB736CC + HG05 0xB7376C`, tile bytes
`0xB7380C-0xB7456C`) drawn as 18 OBJ sprites (a few bars split across 2-3 sprites). Attributed
by vramfind + `objmap.py --runs` on the f6300 VRAM/OAM/palette dumps; the per-bar item grouping
is pinned in the `SPEC` table of the new `tools/gfx_hg05plate.py`.

**Why the swap is palette-safe.** The label OBJ tile bytes are copied verbatim ROM→VRAM and are
**byte-identical in the highlighted and normal states** (OBJ tile `0x27c`/`0x28a` at f6300 ==
f6600): the highlight recolours only the pill behind the text, so one edited tile repaints both
states and no per-state tile duplicate exists. The tool therefore does an **in-place same-size**
swap reusing each bar's own modal JP ink index — no colour can shift.

**The pipeline** (`gfx_hg05plate.py`, sibling of game 1's `gfx_plate.py`; generic apart from the `0xB7376C` tile window and `SPEC`):
HG05 run -> decode each item's 4bpp tiles (`atlas_codec`) -> blank the glyph box to OBJ index 0
-> typeset the English word centred in the bar canvas with the house caps
(`gfx_font` GLYPHS→FONT4→FONT3, shrunk to fit) -> re-encode with the modal JP ink index -> emit a
`gfxpatch` TSV. The stage round-trips byte-for-byte through `gfxpatch`.

    python3 tools/gfx_hg05plate.py ROM --pair 0xB736CC --out work/gfx/p11/scratch.gba --tsv work/gfx/p11/gfx_hg05plate.tsv

**Labels** (glossary v0.3 + pass-11 naming; none shortened, all fit their bar):
END GAME / RESIGN / PASS / PAUSE / OPTIONS / UNDO / REVIEW / HINT / SCORE / SUPPORT.

**Proof**: `work/gfx/p11/en/scratch_gba_f006{3,6,9}00.png` - 10/10 English bars, END GAME /
RESIGN / PASS highlighted across the three frames, colour-correct both states, no artifacts.
Gate: `tests/test_gfx_hg05plate.py` (swap stays inside the run, palette-safe, stage reproduces the
patch through `gfxpatch`).

**Reusable for the next plates** (name bars, rank portraits, options bars): the same
`gfx_hg05plate.repaint()` works on any HG02+HG05 pair - add the pair's `SPEC` grouping and run it.
Not yet wired into `build.py` `GFX_STAGES` (coordinator owns the build); the stage TSV is ready.
