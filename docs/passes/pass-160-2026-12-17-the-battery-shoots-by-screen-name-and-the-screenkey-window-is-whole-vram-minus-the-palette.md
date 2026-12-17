## Pass 160 (2026-12-17): the battery shoots by screen NAME, and the screenkey window is whole VRAM minus the palette

## What happened
Every battery row and every `--shot` in the routes pinned a hand-maintained frame
number. When a pixel change moved a screen's settle frame, the pin silently started
shooting the wrong frame (or the resolver never matched and the run died). This pass
converts the shot machinery to name-keys: a shot names a SCREEN, `mgba_run` scans
frames until that screen's screenkey holds and shoots the resolved frame, and the
baseline's frame column becomes the resolved frame instead of a proven guess.

## The window
A screenkey is a hash of a declared VRAM window. The window is now **whole VRAM
(0x6000000-0x6018000) minus the 0x400 palette, plus OAM (0x7000000-0x7000400)**.
Why not just the tilemaps: the engine uploads glyph tiles at RUNTIME into the SAME
tile indices on both ROMs - JP kana art at an index, EN latin art at the same index -
so the maps are byte-identical JP-vs-EN and only the char data differs (measured on
options: 28 diff blocks between the two sides, every one of them char/art). A
map-only window would therefore hash equal on both sides and say nothing about
whether the screen is the right screen. The whole-VRAM-minus-palette window pins the
art too; the palette is excluded because JP/EN theme palettes legitimately differ.
`tools/screenwin.py` declares every tour screen's window and repins both ROM sides
via `mgba_run --repin SCREEN ROUTE ROM ~FRAME`; its closing pairwise collision
report over the table is clean (zero collisions across 26 screens).

## Bugs found and fixed on the way
- **The resolver never fired**: the pending-digest check compared a `hashlib` object
  against a hex string (`if hashlib.sha1(window_bytes(core, entry["window"])) in
  entry["digests"]`), so no screen could ever resolve even when the VRAM matched the
  pin. `.hexdigest()` added; regression-tested.
- **Shot files were named after the ROM**: the resolver's shot path used the ROM's
  basename tag, so `qa_shots`' name-keyed `os.replace` flow (JP shot moved to
  `<name>_jp.png`, then EN shot written) collided/mis-pathed. Shots are now named by
  SCREEN (`<name>_f<frame>.png` before the battery's rename step).
- **bind/reset order unified**: `mgba_run` main now binds the video buffer before
  `core.reset()` exactly like `Session.run` does. The old comment claimed a reset
  before bind leaves frames differing; that claim was false - the real divergence
  was the hexdigest bug above. Comment corrected to the truth.
- **repin CLI**: `mgba_run --repin SCREEN --side jp|en --repin-frame N --route R
  ROM` runs the route and hashes the window at frame N - appending an idle span
  when N trails the route's last keypress, the way the tour's shots do - and
  writes the table column. Poking the 800-frame name-entry warp is a `--poke`
  spec, applied the way the tour applies pokes.
- **screenwin window specs**: `--window` takes the same spec grammar as
  `mgba_run`'s window (`vram:0:0x17C00,oam:0:0x400`), so a declaration and a
  proof run cannot disagree about what the window is.

## Proof
- On-screen resolver proof on two screens beyond the one that exposed the bug:
  options resolved at f2279 (LLM vision: the OPTIONS panel, English), title
  resolved at f4108 (LLM vision: the 2 logo, PUSH START BUTTON, copyright line).
- `tests/test_resolver.py`: a cold JP-ROM boot run with `--shot boot` must resolve
  at a frame in 1..330 and write `boot_f<frame>.png` - fails loudly on both
  regressions (pre-fix run exits "screenkeys never held").
- `tests/test_screenkeys.py`: 5 logic tests over the table module (parse/save
  roundtrip, window declaration, collision scan).
- **Bug-state vision sweep (15:17, this pass, current build)**: every screen the
  playtester flagged was re-shot on its own route and read with LLM vision -
  typed pill + cursor at the next-glyph slot (name_entry_type f1171/f1203, narrow
  half-width glyphs), confirm-dialog name line at body pitch (name_commit f1380,
  "Name: WW" matches the body font), rename confirmation English (rename_confirm
  f2750, "Change your name / Is that OK?"), science-room banner legible two-line
  house caps (campaign_tutorial f3060, "HAZE JUNIOR HIGH / SCIENCE ROOM"), plus the
  battery rows for entry initial state, gender pill, story and tutorial bubble fit.
  Shots: work/qa/bugproof/.

## Battery
- **Update run** (exit 0): 26 rows re-measured, `tools/qa_baseline.tsv` rewritten with the
  resolved-frame column, kana pin re-measured at 53 shots (`tools/qa_kana.tsv`). Against the
  old pinned-frame baseline every row keeps its class; four rows move footprint because the
  resolved frame is not the old hand pin - name_entry 5098 -> 5028 px, name_entry_female
  5128 -> 5106, rankrec 5356 -> 3041 (x-extent 8..232 -> 8..97: the old pin caught a later
  animation frame), freeplay_menu 4968 -> 4996. That drift is the point of the conversion:
  the shot follows the screen, not a number.
- **Compare run** (exit 0, 15:35): reproducibility re-run in compare mode over the
  rewritten baseline - **26/26 rows match**, kana counts match at 53 shots
  (`tools/qa_kana.tsv`). The name-keyed resolver re-resolves every screen to the
  same frame it pinned minutes earlier, so the baseline's frame column is stable
  and the window hashes are collision-free both directions. Verdict: green.

## Leftovers from the killed 8-char subagent
The Name8Char subagent (killed this pass; its goal - 8 full-width name chars - the
user replaced with "6 is ok") had left half-finished edits in the tree: build.py
pointing at `work/name8/name8_odd.tsv`, the 8-slot queue-hook walk in
tools/queue_hook.py + patches/code_queuehook.tsv, and untracked
patches/code_name8.tsv (which collides with code_namedouble/code_nameguard) +
tools/routes/name8.txt. Those three gate tests (stagescan collisions, stage applied
by build, textindex coverage) were red because of it. The work is archived, not
deleted: `work/name8/abandoned-8char.diff`, `work/name8/code_name8.tsv`,
`work/name8/name8_route.txt`; the tracked files are back at HEAD. The shipped build
ROM (10:20) predates all of it, so no proof in this pass touched it.