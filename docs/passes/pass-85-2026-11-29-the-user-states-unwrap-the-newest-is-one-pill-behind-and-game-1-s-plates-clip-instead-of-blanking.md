## Pass 85 (2026-11-29): the user states unwrap - the newest is one pill behind, and game 1's plates clip instead of blanking

**The four `build/*.ss0` files are real mGBA 0.11 GUI states**, not screenshots and not the raw stream
`mgba_run --state` expects: each is a 240x160 PNG with the state glued in a `gbAs` chunk. The shipped
package tool unwraps all four to 397,312-byte raw streams (`work/qa/ss0/*.raw.ss0`,
`tools/shared/tools/ss_png2raw.py IN.ss0 -o OUT.raw.ss0`) and `mgba_run ROM --state` loads them.

**Triage of the newest (`freeplay.ss0`, 2026-11-28):** a live free-play match - right-hand panel with
the female opponent `Asami Mase` over the player's own `BOB`, both plates rendering (the pass-83
shortening holds on a user's own screen), everything English except the nigiri parity pill `奇数`.
That pill is pass 82's fix and is proven **cold** on the current build: crop
`work/qa/ss0/pill_now.png` from the `freeplay_nigiri` tour row reads `ODD` in that same box. The state's
own re-render on the new build **still** shows `奇数` - states freeze VRAM, not ROM, so a state shot is
never build proof (the gotcha, paid again). The other three states (2026-11-26) are triaged in pass 54.
No tour row comes from these: `tools/qa_tour.py` has no state branch (pass 06 deleted game 1's) and the
screen is already covered by `freeplay_game` / `freeplay_nigiri`.

**Game 1 does not inherit the 10-character plate cap** (queued check from pass 84, run by subagent
`G1PlateCap` plus one live shot):
- Game 1 has two name groups: a 10-slot roster column at `0x08067874` + 0x14 pitch (its EN forms are all
  <= 9 B - `Akari`, `Akira`, `Kishimoto`, `Meijin` - and the in-match HUD row reads slot `0x67888`), and
  three display-name pointer literals `0x08144B08/0x08144B0C/0x08144B1C` -> `0x67CE4/0x67CD8/0x67CA8`.
- The long English forms (`Hikaru Shindou` 14, `Akari Fujisaki` 14, `Akira Touya` 11) exist **only** in
  game 1's pending queue `text/untranslated.tsv:18-20`; `text/script.tsv` has no row for those slots, so
  no applied stage writes them. Live check on game 1's build (`crt_record.txt` f13000,
  `../hikaru/work/qa/g1name/`): the card reads `Name A A /Rank` - the `A A` is code-generated (its pass
  36), so that screen never draws a roster name on a fresh save. **Nothing shipped is blank.**
- Game 1's renderer differs: no plate-spec table has ever been found there, its Name/Rank row is
  left-anchored at fixed x193 whatever the length, and past 5 cells it **clips** (`/ RankX`, `  Rank`
  truncate after cell 5; `/Rank` whole - its pass 36 byte probes). So the expected symptom for those
  queue rows is clipping, not blanking. Queued in game 1's `docs/status.md` (`7aecc2f`), cross-game
  detail appended to `docs/re/kinship-with-game1.md`.

Gate: no new code, `tools/check.py` 375 passed 11 skipped after the pass-84 change. Not checked: the
kifu-gallery screen that would display game 1's display-name slots (needs the save-present route variant
its pass 50 says is missing), and the campaign plates of pass 84 (still no route to a campaign match).
