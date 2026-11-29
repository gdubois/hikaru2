## pass 89 (2026-11-29) - the saved-card CPU row and the name strip now read KONAMI, rulings 24-26

**Asked and ruled** (one form, three questions; `docs/decisions.md` 24/25/26):
1. **24 - the default player name.** The JP cart's default is `コナミ`; ruling 18 latinised it and the
   coordinator had picked `HIKARU`. Ruled **`KONAMI`** - literal JP. One string, two slots
   (`0x0245CC` name strip / `0x0254E8` saved-card CPU row, both code-pool pointers to
   `0x08128C`, the pass-75 block of `text/EN/slots.tsv`): 6 bytes either way, inside pass 83's
   10-character plate cap, so no engine work.
2. **25 - kana names left in old JP saves.** Ruled **accept + document**, both games: ruling 23
   already stops any *new* kana name and the kana glyph atlas ships in the cart, so an old save
   renders its own name fine. Game 1's mirror row is its ruling 37. (The alternative - splitting the
   name-row tables so kana names fall back to romanized text - was rejected as engine work for a
   case almost nobody hits.)
3. **26 - on-screen proof for the campaign/tsumego rows no route reaches.** Ruled **rely on the
   playtest**; no route-building pass.

**Verification** (all on `build/Hikaru no Go 2 (English).gba` sha1
`41914e06aac407c9f82707d368905be8a1904e9a`):
- `tests/test_slots.py` overlay snapshot re-pinned: 7382 rows,
  `d78e3feb73adb490b384d6b3d905c027702dfdf1897e8ddcd7f6038b5d8a23f6`.
- `tools/check.py`: 382 passed, 11 skipped.
- 26-row battery: 10 rows moved by the name change (`name_entry`, `name_entry_female`,
  `confirm_dialog`, `rankrec`, `campaign_story`, `freeplay_game`, `freeplay_counters`,
  `freeplay_nigiri`, `freeplay_menu`, `freeplay_badge`), each by 1-7 px - the name plates and the
  name strip are exactly those screens; `tools/qa_baseline.tsv` re-pinned for them (10 rows),
  confirming run **26/26 match**.
- Screenshots: `work/qa/shots/name_entry_en.png` name strip and `freeplay_menu_en.png` /
  `freeplay_badge_en.png` CPU plate read `KONAMI`.

**Also in this pass: the kana hunt re-run and its game-1 twin.**
- Game 2: `tools/kanahunt.py` over the 26 EN battery shots + the user's three `.ss0` renders +
  the ROM's hg04/atlas lanes → **0 kana on drawn text**, 3 tile-template collisions on repainted EN
  lettering (`0x8264FC` "Go" @18, `0x866D00` "N" @11, `0x868860` "Go" @17) - `kana_ink.py:6`'s
  documented shape collisions, triaged by eye (shots cropped, no glyph shapes).
- Game 1 (subagent, then committed `33b4c6a`/`648dfbc` after its shared gitlink moved to `82d08d4`
  so `kana_ink.py` is in the pin): 29 battery shots + 27 state renders → 0 hits on Latin screens,
  348 on the kana keypad (by ruling 36), 4 on JP tiles kept by rulings 19/26; 245,897 ROM windows
  → 4 hits, all triaged (2 code-lane bitmap false positives, 2 atlas lanes); repointed text → 23
  strings, every one JP by ruling or shipped on no shipped screen; save blocks → 180 katakana
  tiles, all the pass-36 name-keyboard table. **0 fix candidates.** Its report:
  `../hikaru/docs/re/kana-hunt.md`.
- **Correction to an earlier report:** the hunt is *not* wired into either repo's battery
  coordinator - `tools/qa_shots.py` in neither game calls `kanahunt.py`. It is a manual probe
  (`python3 -X utf8 tools/kanahunt.py --only shot --shots 'work/qa/shots/*_en.png'`). Wiring it
  into the battery is queued in `## Next`.

**Not done:** the BPS is still not cut - release needs the user's say-so (AGENTS ruling).
