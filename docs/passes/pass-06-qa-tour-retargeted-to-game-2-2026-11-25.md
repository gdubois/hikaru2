## Pass 06 - qa tour retargeted to game 2 (2026-11-25)

**`tools/qa_tour.py` `SCREENS` is game 2's now, and all 12 entries are sheet-proven cold**
(`work/qa/tour_jp/`, rom dump, `--zoom 2` sheets read one by one). Game 1's table
(archive/hub/modes/crt/match tabs...) is gone; every row names a screen its shot visibly shows:

| screen | route | shot(s) | ok |
|---|---|---|---|
| boot | `boot.txt` | f120 KONAMI logo, f330 © splash | yes |
| title | `title.txt` | f4100, f4600 card (PUSH START BUTTON) | yes |
| name_entry | `name_entry.txt` | f900, f1015 | yes |
| confirm_dialog | `confirm_dialog.txt` (new) | f950 typing, f1010 はい/いいえ | yes |
| menu | `menu.txt` | f1700, f2100 | yes |
| menu_warp | `warp_menu.txt` + poke | f1100 (highlight on フリー対局) | yes |
| mgmt | `mgmt.txt` | f2100 サブメニュー | yes |
| rankrec | `rankrec.txt` | f2450 成績管理 | yes |
| options | `options.txt` | f2550 オプション | yes |
| champion | `champion.txt` | f2200 キャンペーン entry | yes |
| freeplay | `freeplay.txt` | f2200 フリー対局 entry | yes |
| server | `server.txt` | f2200 サーバイバル entry | yes |

New `tools/routes/confirm_dialog.txt`: menu.txt's prefix stopped after the FIRST A (f908) so
the "コナミくん「に決定します" dialog stays up (f~910-f1030, before menu.txt's accepting A).

`qa_tour` grew two small pieces: SCREENS values are `(route, shots, pokes)` with poke specs in
the `mgba_run --poke` form (`800:0x0202A9A8:6` for `menu_warp`, applied after that frame via a
wram/iwram u32 write - the same timing the CLI uses), and the runner pads the plan with idle
frames when a shot trails the route's last keypress (title's card is at f4100, its route ends
f666). `qa_shots.py` (coordinator-run, untouched otherwise) unpacks the 4-tuple and forwards
`--poke`. The game-1 `.ss0` save-state branch in `main()` is deleted - no game-2 row uses it.

Notes the tour exposed:
- `boot.txt`'s keys are still game 1's, but the boot row only shots f120/f330 - before its
  f360 A - so the splash reads fine; do not read the f482 end state as anything.
- `menu_warp`'s f1100 shot has the highlight already on フリー対局 (the route's proven
  down-tap at f1062 is before the shot); poke-after-f800 works in-process exactly as on the CLI.
- `mgmt.txt` needs fresh SRAM (no save) for the default submenu layout, per its header.
- Entry screens hold stable through f1700-f2950 (champion/freeplay/server), so f2200 is a
  slack frame; the sheets showed no attract/transition drift at the chosen frames.

The `qa_shots.py` battery itself was NOT run here (coordinator owns it).
