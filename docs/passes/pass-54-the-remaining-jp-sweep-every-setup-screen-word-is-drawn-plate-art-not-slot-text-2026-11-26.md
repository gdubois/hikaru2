## Pass 54 - the remaining-JP sweep: every setup-screen word is drawn plate art, not slot text (2026-11-26)

Date: 2026-11-26. Type: read-only sweep (user playtest follow-up). Worker: `SetupSweep` (scout;
its dispatch had no execute/write tools, so plate ROM ranges and some screens are pinned to
family, not offsets - the fix pass does the sweeps).

## Why
The user saved four mGBA states from the EN build (`build/*.ss0/.ss1`, unwrapped with
`tools/shared/tools/ss_png2raw.py` into `work/states/`) showing Japanese on screens the battery
never shoots. Warping the states into the current build (`Session(rom, [(40, '')], state=...)`)
reads them directly: the FREE-PLAY SETUP chain is fully JP plate UI.

## Verdict
Every word on the free-play setup chain is drawn plate art - none of 対局モード / 対局ルール設定 /
対局サポート設定 / マニュアル / オートハンデ / チャレンジ / ルール / サポート / 九路盤 / 十三路盤 /
十九路盤 / にぎり exists as SJIS in the extracted ledger (`text/` byte-exact 213/213), so no
text repoint can touch them. Only the engine bottom line is slot text and it already ships EN
(「Free Setup」 `0x6C6C50`, 「Choose an opponent.」 `0x6CEFA0`). Same proof shape as pass 52.

## Table (screen | JP elements | carrier | fix family | copy)

|#|Screen (anchor)|JP elements|Carrier|Fix family|Copy|
|---|---|---|---|---|---|
| 1 | Opponent select (`freeplay_game.txt` f1900) | キャラクター選択 bar; フリー対局 tag; `0 勝` counter label | plate (zero ledger copies) | A: hg05 title-bar pair; B: strip tag | CHARACTER SELECT; FREE GAME (glossary); 勝 -> W |
| 2 | Match mode (`work/states/more_jap` f40) | 対局モード bar; マニュアル / オートハンデ / チャレンジ buttons; フリー対局 tag | plate | A + B | GAME MODE / MANUAL / AUTO HANDICAP / CHALLENGE |
| 3 | Match rules (`work/states/a_lot_of_japanese` f40) | 対局ルール設定 bar; ルール / サポート tabs; 九路盤 / 十三路盤 / 十九路盤; 5目半; なし; にぎり | plate (目半 slots feed result lines only) | A + C (rules panel) | RULES / SUPPORT; 9X9 BOARD / 13X13 BOARD / 19X19 BOARD; 5.5 KOMI; NONE; にぎり = COPY NEEDS RULING (no glossary row) |
| 4 | Match support (`work/states/more_jap2` f40) | 対局サポート設定 bar; ルール / オプション tabs; ノーマル / なし / 最良 (OFF/ON already Latin) | plate (the EN Best/NONE rows at `0x6879A4` feed the effect editor, not this screen) | A + C | GAME SUPPORT; NORMAL / NONE / BEST |
| 5 | 対局 splash (`freeplay_game.txt` f2800) | big orange 対局 blob | drawn blob (nameblob-style) | C | GAME (glossary) |
| 6 | Free-play file select (`freeplay_quit.txt` f7500) | ファイルセレクト bar; フリー対局 tag; 九路盤 tag | plate; record values beside are slot EN already (`0x02E0AC`/`0x03595C`) | A + B + C | FILE SELECT; FREE GAME; 9X9 |
| 7 | Match result panel (`freeplay_resign` family) | フリー対局 tag only | plate strip tag | B | FREE GAME |
| 8 | Rank records (`rankrec.txt` f2450) | 成績管理 title bar (everything else EN via g11/e01) | plate, label-pair family `0xF71140-0xF72810` (pass 19) | A (extend `gfx_hg05plate` SPEC) | RECORDS (g07 form) |
| 9 | Pre-title legal page (`boot.txt` f330) | © 2002 KONAMI + 集英社・テレビ東京・電通・スタジオぴえろ / 許諾 line | script/text UNMAPPED (g03 OPEN, `0x002050+0x1` source unconfirmed) | text queue OR credits ruling (pass-21 romanised staff credits precedent) | romanized credits; ASK USER |
| 10 | Title credit band (`title.txt` f4600) | © band; logo ヒカルの碁2 (logo JP stays, ruling 8/11) | painted, g02 OPEN (`0xEE8AD8-0xF00E08`) | g02 | band follows #9 ruling |
| 11 | Campaign transition cards | キャンペーン / 葉瀬中 理科室 / ヒカルの部屋 | drawn plate signage (pass-52 proof) | owned by the campaign-card redraw (pass 53, in flight) | CAMPAIGN / HAZE (glossary, NOT Hayase) / HIKARU'S ROOM |
| 12 | Player-name strips (freeplay_menu f6900, rankrec f2450, file select) | コナミ default name | engine/init constant in engine font, no ledger row | code default, low priority | user retypes, or patch the default |
| 13 | Sanctioned JP (no fix owed) | title logo (ruling 8); pool kept rows (`text/687404.tsv`); 21 LOW_KEEP (`tests/test_enwidth.py`); 40 `0x6D7774` stubs | ruled | none | - |

## Clean on the current build (battery shots re-read, no work owed)
In-match SELECT menu (g04), survival course select, main menu + mode entries, mgmt submenu,
options, collection, campaign lesson screen. `work/qa/tour_en/**` frames are STALE (pre pass-15/28)
- do not use for current-state claims.

## Gaps (runner-less scout; the fix pass must fill)
- Plate ROM ranges: run `gfx_platemap.py --sweep` / `gfx_pairscreen` on f1900/f2350/f2600 warps.
- Key SETUP screen, in-match OPTIONS / 地合分析 / 検討 subwindows, campaign+survival LOAD screens:
  reachable with route+A; add qa_tour rows (file-select family = row 6).
- Survival stages >=2: unreachable without a win (pass 30 note); surfaces same as stage 01.
- LINK GAME: headless-unreachable (link cable); its bar is EN via g06.
- `0 勝` counter-label carrier unconfirmed.

## Fix queue implied (families)
A = hg05 title-bar pairs (`gfx_hg05plate` SPEC extension, `0xF71140-0xF72810` family): rows 1-4, 6, 8.
B = per-mode corner strip tags (`gfx_collection_banners` family - SURVIVAL/COLLECTION already EN):
rows 1-2, 6-7 (FREE GAME tag).
C = panel/blob plates + splash: rows 3-6 (rules/support panel words, 対局 splash).
D = g03 legal page (needs the credits ruling from the user) + g02 credit band.
Copy ruling owed by the user: にぎり; credits JP-or-English (rows 9-10).
