## Pass 05 - modes routes and menu warp (2026-11-25)

**Phase-2 routes extended to every play mode, and the name-entry skip is cracked.** Cold-boot
shots (2026-11-25, `work/g2recon/`) re-read the main menu: its four buttons are
**キャンペーンモード / フリー対局モード / サーバイバルモード / マネージメントモード** -
the earlier `menu.txt` header's チャンピオンモード/サーバ対局モード was a misread (header fixed).

New proven routes (proof frames in each header; entry screens stable f1700-f2950):
- `tools/routes/champion.txt` - menu + A on the default selection -> **キャンペーンモード** entry:
  banner キャンペーン, buttons ニューゲーム (NEW) / ロード, engine line 始めからプレイ.
- `tools/routes/freeplay.txt` - down*1 + A -> **フリー対局モード** entry:
  ニューゲーム / ロード / 通信対局 (link play), engine line ニューゲーム.
- `tools/routes/server.txt` - down*2 + A -> **サーバイバルモード** entry: ニューゲーム / ロード.
  No mode needs SRAM to *reach* its entry screen (ニューゲーム flows need play; ロード needs a save).

**Name-entry skip (the debug-tool warp).** `tools/ramphasehunt.py` (new, committed) hunts
per-phase-stable bytes in `mgba_run --ramdump` snapshots; it flagged `0x0202A9A8` (u16) as a
global screen-phase number: `0` title, `1` OK-lighting START hold, `2` name entry, `3-5`
confirm-dialog steps, `6` main menu (ramwatch of `0x0202A9A4` during `menu.txt` shows the
counter walking exactly that ladder). Poking `6` at any frame **after** the name-entry scene
inits makes the menu phase run immediately - default name コナミ, no dialog:
`--poke 800:0x0202A9A8:6` -> live menu by f~1060 (proof: `tools/routes/warp_menu.txt`, shots
f1100 menu already interactive - a down tap at f1062 moves the highlight - f2400 サーバイバル
entry reached from the warped menu; byte-identical across reruns).
Window edges (all single pokes, shots read): f400/f600/f700/f740 pokes do nothing - the
name-entry scene init **zeroes the field at f776** - while f780-f900 all warp. So a poke at
~f360 (right after the boot START) is not possible without a code patch; the cheapest warp
is one poke at f800 after the two title START taps, skipping the 30-frame START hold, both
A presses and the dialog. A save does **not** gate name entry: cold boot with `--sav`
carrying a saved name still shows the screen (work/g2recon/savedboot f900).

Side findings: `0x0201C23E` (u16 in the scene block at `0x0201C230`) is the scheduler's
*current-scene id* (`1` name entry, `3` menu; written by a `strb` at `0x0800166A`, caller in
IWRAM kernel at `0x0300A9EC`) - it is a result, not a request: poking it mid-name-entry does
nothing (`ramwp.py`/`ramwatch.py` traces in `work/g2recon/`). The `0x01C000-0x01E000` EWRAM
band is object/sprite state (OAM mirror) - the tilemap noise in naive frame diffs.
