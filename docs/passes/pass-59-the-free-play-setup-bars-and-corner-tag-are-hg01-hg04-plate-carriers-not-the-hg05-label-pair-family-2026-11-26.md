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

Block budget (pass-33 rule, live-measured): the four 176x24 bars own their atlas blocks across
x20-156 except `0x866588`, whose run is x44-144 - GAME MODE at 2x GLYPHS (106 px) painted off
the run and lost its first/last letter, so that row takes box (44,3,144,21) and 2x FONT4
(88 px). The strips: `0x82596C` cells 0-6 own their blocks (56 px), `0xEDC908` cell 0 rides the
body block shared by 48 cells, so RECORDS starts at x8 (48 px).

## Stages

Not committed. `test_stage_shape` / `test_gfxpatch` require every `patches/*.tsv` to be listed in
`build.py GFX_STAGES` (and `test_textindex` then wants g-rows over every byte it writes), so a
half-finished family cannot park a stage file in the tree. The measured SPEC rows - the six plate
carriers in `gfx_hg04plate` and the three mode-button pairs in `gfx_hg05plate` - are committed
**commented**, with their boxes and block budgets; uncomment them and regenerate the two TSVs
(`gfx_freeplay_bars.tsv` 22 runs / 6.4 KB, `gfx_freeplay_words.tsv` 3 runs / 1.7 KB) in the same
commit that lands the two open pieces (tab-strip words, FILE SELECT orb) and re-baselines the
battery. The built image is unchanged by this pass, so no battery row moves with it.

## Verification actually run

Scratch = current build image (513173be) + the two generated stages; no write-range/drift assert
hit. Shots read by eye: `work/gfx/p59/final/scratch_gba_f00{1900,2350,2600,3500}.png` and
`work/gfx/p59/f002450`. f2350 reads FREE GAME / GAME MODE / MANUAL / AUTO HANDICAP / CHALLENGE
with pills, orbs and the board chrome intact; f1900/f2600 read the bar + corner tag.
NOT run: patchdiff regression, check.py, the battery.
## Battery rows expected to move when the stages are wired

freeplay_game (f1900/f2350/f2600 shots), freeplay family frames, rankrec (f2450 title band),
freeplay_support (new route), and the freeplay_resign family corner tag.
