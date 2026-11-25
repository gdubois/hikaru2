## Pass 19 - menu / mode-entry / management / options bars: the HG05 plate family widens (2026-11-25)

**14 more bars English, no new pipeline.** Pass 15's `tools/gfx_hg05plate.py` was already generic
apart from its `SPEC`; this pass only extends `SPEC` (now **pair-keyed**, `--pair` repeatable) with
four screen-bar families, and every one of them is the same HG02+HG05 OBJ label-pair mechanism.

| family (frame) | label pairs | bar canvas | words |
|---|---|---|---|
| main menu mode bars (menu f2100) | `0xF71B30` `0xF717E0` `0xF71490` `0xF71140` | 96 px (3 x 32x16) | CAMPAIGN / FREE GAME / SURVIVAL / MANAGEMENT |
| mode entry (champion/freeplay/server f2200) | `0x8692D0` `0x869560` `0x8697F0` | 72 px (2 x 32x16 + 1 x 8x16) | NEW GAME / LOAD / LINK GAME |
| management submenu (mgmt f2100) | `0xF72300` `0xF71E80` `0xF720C0` `0xF725D0` | 80 / 64 / 64 / 64 px | COLLECTION / RECORDS / GAMES / OPTIONS |
| options screen (options f2550) | `0xEE219C` `0xEE235C` `0xEE26AC` | 48 / 96 / 56 px | RENAME / ERASE DATA / KEY SETUP |

**Attribution** (same recipe as pass 15, now two committed probes): dump the proven frame
(`mgba_run.py --probe F --dump vramfull/palette/oam`), `tools/gfx_pairscreen.py VRAM.BIN ROM` matches
every HG02+HG05 pair's runs against the dump's OBJ blocks, `tools/gfx_pairrender.py ROM O.BIN PAL.BIN
OUT.PNG PAIR..` renders the pairs in OAM (y,x) order so the Japanese and the left-to-right item order
can be read. In all four families HG05 item order is **right-to-left**, so `SPEC` rows read `[2,1,0]` /
`[1,0]`. New facts (docs/re/graphics.md §Redraw pipeline pass 19): `0xF71140` doubles as the
management submenu's title bar; `0x8692D0`/`0x869560` serve **all three** mode entries and
`0x8697F0` is only フリー対局's third bar; the four families sit in the `0xF71140-0xF72810` label-record
family and the `0x8692D0` / `0xEE219C+` pairs.

**Palette safety re-proved per family**: the label runs are byte-identical and sit at the same VRAM
addresses in both highlight states (menu f2100 == the `warp_menu` f1100 frame after a DOWN tap; mgmt
f2100 == f2400 with 成績管理 highlighted) - the pill recolours, the label tile never changes, so the
in-place same-size swap with each bar's own modal JP ink index cannot shift a colour.

**Copy**: words follow `glossary.md` (RENAME, ERASE DATA, 棋譜 = GAMES - REPLAY is an Avoid there) and
`docs/style-guide.md` (フリー対局 = FREE GAME, 通信対局 = LINK GAME); NEW GAME/LOAD are the pass-19
proposals for ニューゲーム/ロード and should be mirrored if the engine line for those bars is translated.
One shortening is physical: 碁石コレクション's plate is 80 px and `STONE COLLECTION` needs 95 px in the
house 5x7 caps, so that bar reads COLLECTION. Everything else fits its bar at full size.

**Wired**: `patches/gfx_menu_bars.tsv` `patches/gfx_entry_bars.tsv` `patches/gfx_mgmt_bars.tsv`
`patches/gfx_options_bars.tsv` -> `build.py` `GFX_STAGES` (6 stages now); the tool emits decimal offsets
(build/`test_stage_shape` form) so a stage needs no hand conversion. Catalogue rows `g05`-`g08`
(`docs/text-index.tsv`, `--md` regenerated); two stale claims fixed along the way: `g02`'s
`0xEE124C+0x1F90` over-reached (the header says `tiles=0xF40`, the record ends at `0xEE219C` where the
option-label pairs start) and `t03`'s bank-C "nothing" range is carved at `0xF71140-0xF72810` because
that is where the painted label family lives.

**Gate**: `tests/test_gfx_hg05plate.py` is parametrised over every `SPEC` pair (in-place, palette-safe,
stage round-trips through `gfxpatch`) and a new `test_shipped_stages_still_match_the_spec` fails if a
shipped `patches/gfx_*.tsv` no longer equals what `SPEC` paints - so the stages cannot rot.

**Proof on the build** (`build/Hikaru no Go 2 (English).gba`, sha1 `53a6121e…`, i.e. pass 18's text
included; the same rows measured on the pre-pass-18 build `13e6371f…` give the identical px counts):
shots in `work/gfx/p19/en_{menu,champion,freeplay,server,mgmt,options}_*` - CAMPAIGN/FREE GAME/SURVIVAL/
MANAGEMENT, NEW GAME/LOAD(/LINK GAME), MANAGEMENT+COLLECTION/RECORDS/GAMES/OPTIONS,
RENAME/ERASE DATA/KEY SETUP; highlight states read in `work/qa/shots/freeplay_quit_en.png` (menu with
FREE GAME lit) and `work/qa/shots/mgmt_en.png` (COLLECTION lit), colour correct.
Battery `python3 -X utf8 tools/qa_shots.py` (18 rows): `menu`, `menu_warp`, `mgmt`, `options`,
`champion`, `freeplay`, `server`, `freeplay_quit` flip SAME -> DIFF (2908/2908/3157/1717/711/1391/711/2908
px - `freeplay_quit` because it lands back on the main menu); `boot`/`title`/`name_entry`/`collection`
stay SAME; the already-DIFF rows keep their status (`rankrec` 3981 px, `freeplay_menu` 4982,
`freeplay_game` 394, `freeplay_resign` 779, `confirm_dialog` 1776, `campaign_tutorial` 2469 - the last
two move with the text passes, not with these stages).

**Not graphics** (settled the optional item): 成績管理's right-panel words (RANK / 通算成績 / 本因坊 /
キャンペーン成績 / 問題達成度) are **not** label art - the only rankrec-exclusive pairs are `0x810DD0`,
`0x811000`, `0x811230`, `0x811460`, `0x8125E0`, which render as the four opponent portraits; the panel
words are engine-drawn text (`text/` rows). Still Japanese and next in line: the mode-entry **title
banners** (`0x867490`/`0x828210`/`0x9B08F4`/`0xEABDC0`, two 64x32 items each) and the options banner
(the HG04 atlas at `0xEE124C`).
