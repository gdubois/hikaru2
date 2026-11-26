## Pass 23 - title banners, options banner, panel words: the HG01+HG04 plates (2026-11-26)

**Nine more baked words English, one new pipeline.** Passes 15/19 repaint OBJ label runs; the words
this pass paints are part of **BG tile art**: an HG01 map record immediately followed by its HG04
atlas. New tool `tools/gfx_hg04plate.py` (compose -> blank each declared box to the plate's own
index -> typeset house caps -> re-encode the touched blocks in place), stages
`patches/gfx_title_banners.tsv`, `patches/gfx_options_banner.tsv`, `patches/gfx_rankrec_panel.tsv`.

| family (proven frame) | HG01 map + HG04 atlas | plate on screen | words |
|---|---|---|---|
| mode-entry title (champion / freeplay / server f2200) | `0x9AF9D4`+`0x9AFA94`, `0x866C6C`+`0x866D00`, `0xE8F8FC`+`0xE8F990`, 4bpp | 176x32 / 176x24 px at (32,21) | CAMPAIGN / FREE GAME / SURVIVAL |
| options title (options f2550) | `0xEE11B8`+`0xEE124C`, 8bpp | 176x24 px at (32,20) | OPTIONS |
| rank records, right panel (rankrec f2450) | `0xEDDF98`+`0xEDE0E8`, 8bpp | 80x128 px at (160,19) | TOTAL / CAMPAIGN / PROBLEM |

**Attribution.** `--probe F --dump vramfull/palette` on the proven frame, then
`tools/gfx_atlaslive.py` picks the HG04 records whose 64-byte blocks sit verbatim in that frame's
VRAM, `tools/hgbank.py` renders each plate, and `tools/sentinel.py` (32-byte windows for 4bpp,
64-byte for 8bpp) maps every atlas window to the screen box it paints - that fixes the origin
(champion window `0x9AFDA4` -> (48,29) -> plate at (32,21)) without reading a single PPU register.
The live palette comes from pairing the composed plate with the shot at that origin: the map words'
palette bits are not what the frame uses (champion plate body index 11 renders (255,198,99) gold,
its glyphs index 1 = black, the plate's end orbs are black/white discs, and the JP letters are
outline-only with the plate colour inside).

**Corrections this pass forces on the record.** (1) Pass 19 wrote that the rankrec panel words are
"engine-drawn text, so there is no plate there" - wrong: the panel is one HG01+HG04 record and its
RANK / 通算成績 / キャンペーン達成度 / 問題達成度 words are tile art; the engine-drawn parts are the
name, `0勝 0敗 0分` and the numbers. (2) The panel word is キャンペーン**達成度**, not 成績. (3) The four
label pairs pass 19 left as "the next plate" (`0x867490`/`0x828210`/`0x9B08F4`/`0xEABDC0`) are not
the banner: only 1 item of 2 is even live at f2200, and sentinel shows the whole visible plate coming
out of the HG04 atlases. (4) `g02`'s survey claim on `0xEE124C+0xF50` is the options plate, so that
range is out of the title-screen row.

**Copy.** The banners take the main-menu bar words (CAMPAIGN / FREE GAME / SURVIVAL): the plate's
straight run is 130 px (champion) / 112 px (the other two) and `CAMPAIGN MODE` in the house 5x7 caps
at 2x needs 154 px, `FREE GAME MODE` 166 px - physical, not editorial, same ruling as pass 19's
COLLECTION. 通算成績 = **TOTAL** is game 1's own form (`../hikaru/text/script.tsv` slot `0x6842c`).
達成度 has no game-1 form; its `%` value sits directly under the label, so the panel reads
**CAMPAIGN** / **PROBLEM** rather than CAMPAIGN SCORE (the JP is completion, not score).

**Painting rules that keep the plates intact.** Boxes are the measured JP ink bands - champion
x 23-153 / rows 3-19, the other banners x 33-145 / rows 2-20 (freeplay vs server diffed: identical
art everywhere outside the word, which pins that bbox), panel bands rows 30-41 / 67-78 / 92-103 - all
kept clear of the plate trim, the end orbs and the panel border. Inside a box every pixel that is not
the plate's own index becomes that index; the word is then written with the JP word's own ink (and
outline) indices, so no new colour can appear anywhere: champion 11 plate / 1 ink, freeplay+server
15 / 3, options 110 / 97, panel 84 / 67 with 72 outline (the same orange-on-dark pair the panel's own
baked **RANK** uses). The banners paint flat because their JP fills are dithered multi-index art. A
block referenced by more than one map cell must come out identical from every copy, and the panel
obeys that hard: its beige block `0xEDE3B8` is used 11 times, which is why `Problem`'s box stops at
x=56 and why the whole panel record paints at 1x house caps (`STYLE_OF`) - 5x7 at 1x is also exactly
the size of the shipped RANK.

**Gates.** `build.py` green (9 gfx stages, EN sha `4555f164…`); new `tests/test_gfx_hg04plate.py`
(in-place inside the atlas payload, palette-safe per byte, and the shipped stages must equal what
`SPEC` paints today - the pass-19 shape). `tools/textindex.py --md` regenerated;
`test_textindex`/`test_stage_shape`/`test_audit` pass.

**Read shots on the build** (`work/gfx/p23/bd_*`, sheet `work/gfx/p23/p23_read_build.png`): CAMPAIGN /
FREE GAME / SURVIVAL / OPTIONS plates, and the rankrec panel reading RANK / TOTAL / CAMPAIGN /
PROBLEM; trim, orbs and panel borders intact, no collision with the portraits or the stat boxes.

**Battery** (`tools/qa_shots.py`, 18 rows): only the five screens that carry these plates moved -
champion 711 -> 2060 px, freeplay 1391 -> 3178, server 711 -> 2026, options 1717 -> 3021,
rankrec 3981 -> 5249. Everything else is pass 19's table: `boot`/`title`/`name_entry`/`collection`
SAME, `menu`/`menu_warp` 2908, `mgmt` 3157, `freeplay_quit` 2908, `freeplay_game` 394,
`freeplay_menu` 4982, `freeplay_resign` 779, `confirm_dialog` 1776, `campaign_tutorial` 2469.

**Left Japanese here on purpose:** コナミ (name-entry default, style guide), the portrait, and the
stat values (`0勝 0敗 0分` -> the batch-3d slot family `0x2DC8C`, engine text, not a plate).
