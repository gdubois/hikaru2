## Pass 59 - the free-play setup bars and corner tag are HG01+HG04 plate carriers, not the HG05 label-pair family (2026-11-26)

Date: 2026-11-26. Type: fix pass (pass-54 families A + B, plus the family-C carriers it implied).
Worker: `SetupPlates`.

## Why

pass-54 pinned the free-play setup chain's words to "family A = hg05 label-pair" from a
read-only sweep. The attribution pass at the real anchors disproved that for every bar, so the
fix goes through `gfx_hg04plate`, not the `gfx_hg05plate` SPEC extension pass-19's label pairs
would have implied.

## Attribution (sentinel-ROM probe recipe, not family guessing)

Method: fill one candidate ROM window with 0xff, cold-boot the route on a scratch ROM
(`Session(rom, plan, state=...)` / `--poke 800:0x0202A9A8:6` to skip name entry) and read the
changed-pixel bbox at the anchor frame. Scripts kept: `work/gfx/p59/probe{,2,3,4,5,6,7}.py`,
`work/gfx/p59/platemeasure.py` (plate canvas + per-cell atlas-block sharing + safe-box math).

| word | carrier | verdict |
|---|---|---|
| キャラクター選択 bar | HG01 map `0x83CEE8` + HG04 atlas (`--map` in `gfx_hg04plate`) | shipped, f1900 |
| 対局モード bar | `0x866588` | shipped, f2350 |
| 対局ルール設定 bar | `0x825C04` | shipped, f2600 |
| 対局サポート設定 bar | `0x826D4C` | shipped, f3500 (new route `tools/routes/freeplay_support.txt`) |
| 成績管理 title band | HG01 strip `0xEDC908` (240x16, pass-33 tag family) | shipped, f2450 |
| フリー対局 corner tag | HG01 strip `0x82596C` + HG04 `0x8259F4` | shipped at f1900/f2350/f2600/f3500/f7500 (also the freeplay_resign panel, pass-54 row 7) |
| マニュアル / オートハンデ / チャレンジ | HG02+HG05 pairs `0x868320` / `0x868560` / `0x8687F0` | shipped (family A as pass-54 guessed), f2350 |
| ルール / サポート / オプション tabs | word pairs `0x8294F0` / `0x829670` / `0x8299B0` **over** strip pair `0x829D20` (rules) / `0x82AB80` (support) | STOPPED: the strip carries the same katakana baked in; the word sprites are transparent so the strip's JP shows through (f2600 shot). Needs a strip BANDS pass in the same stage. |
| ファイルセレクト bar | HG02+HG05 pair `0xEDAFC8` (items 4/3/2 carry the word) | STOPPED: the katakana runs to x178, past the right orb - boxes exist (`gfx_hg05plate.BANDS`, commented) but the last two glyphs sit on the orb art. |
| 九路盤/十三路盤/十九路盤, 5目半, なし, ノーマル/なし/最良 (panel rows) | HG05 runs `0x834B48+`/`0x834EC8+`/`0x8374xx+`/`0x83C9xx` (ROM-unique, *not* the 0xF577D0/0x99C2E0 pool - pass-55/56 constraint not hit; some words have a second copy, e.g. tiles at `0x834EC8` and `0x835088`, both must be painted) | not reached this pass; same family, same tool |
| にぎり | - | unruled copy (pass-54), untouched |
| 対局 splash blob (pass-54 row 5) | - | not reached (family C blob) |

Plate family detail: the 176x24 setup bars are the same plate family as the shipped
`0x866C6C` banner - body index 15 = the bar's yellow, ink 3 = black (BG pal bank 1 at f2350:
0xBFD / 0x000); the first box guess (body 3) was the inverse and is why the JP ink looked
"dithered". `plate_core.grid`'s "scale 2" doubles the letter *width* only (7 px tall), which is
what every shipped banner uses.

Block budget (pass-33 rule, live-probed and table-checked): the four 176x24 bars own their atlas
blocks across x20-156; on the strips `0x82596C` cells 0-6 own their blocks (56 px) and `0xEDC908`
cell 0 rides the body block shared by 48 cells, so RECORDS starts at x8 (48 px). Caveat learned
the hard way: a 32 KB sentinel fill *overstates* ownership (filling a shared block moves every
cell that uses it), so "x44-144" for `0x866588` was not writable width - see the truncation note.

## Stages

`patches/gfx_freeplay_bars.tsv` (22 runs / 6.4 KB - the six plate carriers) and
`patches/gfx_freeplay_words.tsv` (3 runs / 1.7 KB - the three mode buttons), wired into
`build.py GFX_STAGES`, with text-index rows g16/g17 (+ regenerated `docs/text-index.md`) and
pins in `tests/test_gfx_freeplay.py` (both stages round-trip from SPEC byte-for-byte; the
measured plate boxes are asserted so a widened box cannot silently eat the clipped GAME MODE
run). Built image: sha1 `7d2545f18a05707ba04f4e1669665748d4d6d3d8` (was 513173be).

## Verification actually run

Regression (`tools/patchdiff.py`, base = the previous build image, each stage applied on top):
`title` / `menu` / `name_entry` / `freeplay_resign` all read **0 px** for both stages. Note the
last one: the フリー対局 tag on the resign panel is *not* fed by `0x82596C`, so pass-54's row 7
is not covered by this stage - that panel's tag copy is still open.

Intended movement (A/B cold boot, previous image rebuilt by reverting the stage rows from the
built image; `work/gfx/p59/abdiff2.py`): freeplay_game f1900 1873 px bbox (1,3)-(188,42);
f2350 2813 px bbox (1,3)-(160,130) (bar + the three buttons); f2600 1954 px; freeplay_support
f3500 2099 px; rankrec f2450 346 px bbox (8,3)-(53,14) = the RECORDS band.

Eyes on the BUILT image (shots in `work/gfx/p59/ab/new/`, previous image in `.../ab/prev/`):
f1900 CHARACTER SELECT + FREE GAME with portrait/VS chrome intact, f2350 GAME MODE + MANUAL /
AUTO HANDICAP / CHALLENGE, f2600 GAME RULES, f3500 GAME SUPPORT, f2450 RECORDS.

Gates: `tools/check.py` green (pre-commit), `tools/splitstatus.py --check` rc 0,
`tools/textindex.py --check` rc 0.

The clipped-E fix lands in the stage/tool only: the image built before it (`7d2545f18a...`) still
carries GAME MOD, so the fix reaches playtesters on the next `build.py` run.

## The clipped E: shared atlas blocks are skipped silently (playtest fix)

The first built f2350 read **GAME MOD**. `0x866588`'s cells stop owning atlas blocks at plate x127
(the map entries for x128/x136/x144 all point at one 32-byte body tile), so the last 10 px of the
2x FONT4 canvas (88 px) landed on that tile. `plate_core.check_shared_blocks` then skips the block
instead of raising: it tests only the *first* cell it meets for an offset, and when that cell's
bytes are unchanged it `continue`s without inspecting the block's other users - silent truncation
rather than the pass-33 "box crosses shared art" error. GAME MODE now takes 2x FONT3 (70 px,
`STYLE_OF[0x866588]`, box (44,3,136,21)); its ink sits on owned cells only (plate x55-124 = screen
x87-156, letter-by-letter check in the shot `work/gfx/p59/fixed/*_f002350.png`).

Audit of the rest, drawn ink vs typeset canvas: CHARACTER SELECT 126/126, GAME RULES 118/118,
GAME SUPPORT 118/118, FREE GAME 53/53, RECORDS 41/41 px - nothing else was clipped.
`tests/test_gfx_freeplay.py::test_no_word_is_silently_clipped` pins that equality, so the guard's
hole cannot bite one of these words again unnoticed. Closing the hole itself (group the cells by
block offset, compare every user, raise when any would change) is deliberately left as a separate
tool change: it converts silent skips into `SystemExit`s and would have to be run against the
older shipped plate stages before it can land.

## Battery rows expected to move

freeplay_game / freeplay family frames (f1900/f2350/f2600, and any frame showing the setup bars
or the corner tag: the f7500 file-select screen's tag moves while its FILE SELECT bar stays JP),
rankrec (f2450 title band), and freeplay_support (a NEW route: `tools/routes/freeplay_support.txt`,
f3500). freeplay_resign and the title/menu/name_entry rows are unchanged (0 px proven).

## VS-board rank-box counter labels (user playtest follow-up; not shipped)

The opponent-select VS board shows each player's record as drawn art: `0 勝` / `0 分` (the
rankrec screen's rows are `0勝/0敗/0分`, so the vocabulary is wins / losses / draws - not komi,
not points; copy ruling still owed). probe 8 (`work/gfx/p59/probe8.py`, 32 KB sentinel fills at
f1900) localized the ink; probe 9 (`probe9.py`, 1 KB steps) pinned two of it: a 12x12 glyph at
screen (164,50) fed by a run in `0x802000-0x802200`, and a 12x12 at (176,50) fed by
`0x805400-0x805600`. Neither range carries an `HG01/02/04/05` record header, and filling the
whole 32 KB block moves only those labels - so this is raw tile art in the `0x800000` block
(g01's blob family), not an HG05 pair and not the shared pool: paintable through the
`gfx_nameblob`/`plate_core` blob-map route, per-glyph, with the digits (`0`) drawn elsewhere.
The other boxes' counters (left box, the middle 分) sit in blocks whose fills also move BG maps,
so their carriers need the same 1 KB step sweep at their own x positions before anything is
claimed. Not attempted this pass.
