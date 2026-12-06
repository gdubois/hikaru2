## Pass 101 (2026-12-06): The default player name is blank in both slots - ruling 29 reverses ruling 24

Ruling 29 (user 2026-12-05) reverses ruling 24: the translation ships NO default
player name. Both the name-entry strip and the saved-card CPU row start blank. This
pass lands the blanking, re-pins the slot test, traces every battery divergence the
blanked build caused (none of them the name), repoints two QA routes onto stable
frames, deletes one dead route row, re-pins the battery, and flags the now-stale
playtest image.

## Ruling 29 - the reversal

Ruling 24 (pass 89, 2026-11-29) had the name strip and the saved-card CPU row read
`KONAMI` as the default player name. Ruling 29 reverses it. Options considered: keep
`KONAMI` (24) / substitute another name (`Hikaru`) / ship blank (no default). The
user picked **blank, no default**. `Hikaru` is ruled out outright - it is the
protagonist NPC's name, never a default, placeholder, or opponent name. The ruling
removes the `KONAMI` trademark from both slots that carried it without introducing
any name. Publisher branding stays - the boot splash, the `© 2002 KONAMI` line and
the title © are publisher marks, not the player name, and are untouched.

## The blanking

Both slots keep their `text/EN/slots.tsv` rows with empty values - the first
empty-value precedent in the corpus:

- line 7389, slot `0x0245CC` - the name-entry strip.
- line 7390, slot `0x0254E8` - the saved-card CPU row.

The trailing tab on each empty row is mandatory (it delimits the empty value), and
rows are never deleted, so the row-count pin stays **7382** and only the sha256
moves: `tests/test_slots.py` re-pinned to 7382 rows / sha256 `3747b262…` (the
KONAMI-era pin was `7a461c16…`). The nameless CPU row renders blank with no crash
(pass 80's saved-card work composites fine without a name).

Rebuilt `build/Hikaru no Go 2 (English).gba` sha1
`29358577e3d352ba27be965e95e9136bcb1e094c` (16777216 B, deterministic, ~2 s). Full
gate `wsl python3 -X utf8 tools/check.py` green. Proof: a static ROM slot scan (both
slots read empty) and an on-screen shot of the name strip (reads blank).

## Causation: the battery divergence was never the name

The blanked build moved ~14 battery rows. Before re-pinning, each divergence was
traced to confirm it was translation/route-driven, NOT the blanked name:

- **survival_game**: restoring the `KONAMI` name changes the EN screen by 0 px
  through f9600 and 275 px at f10000 - the name glyphs only. The JP/EN divergence
  (~20k px) is identical either way, so it is text/route-driven, not the name. (The
  slots were reverted to blank afterward; the rebuild reproduced `29358577…`
  byte-exact.)
- **campaign_tutorial**: the route oscillates sync/async because the EN story text
  advances the story beats at a different rate than JP (translation-driven beat lag).
  A dense map (frames 2000…23000 step 1000) shows sync windows at f3000-f4000 and
  f21000 and full-screen divergence f5000-f19000; at f14640 the EN frame is still the
  story scene while the JP frame is already the goban (JP runs ahead of the EN story
  beats). Not the name.

## QA route fixes

- **confirm_dialog** (battery row DELETED): with the name blanked, the confirmation
  dialog never opens - the blank name fails the dialog's validation handler (z4 @
  `0x08036ED2`) - so the row cannot shoot. The route file
  `tools/routes/confirm_dialog.txt` is KEPT: `docs/re/text.md` and
  `docs/re/engine-patches.md` still cite it as the YES/NO marker proof route (slots
  `0x6FB608`/`0x6FB60C`, pinned by `tests/test_textins.py`, which does not read the
  route). It is functionally dead now; the RE docs keep it as a worked example.
- **survival_game** repointed f10000 (result screen) -> **f7200** (goban): the
  live-match goban is a static screen, a constant 456 px (battery metric, `>0`)
  across f6900-f7700. User pre-approved "goban or early result".
- **campaign_tutorial** repointed f22280 (lesson, diverged) -> **f4000**
  (pre-divergence): divergence begins at f5000, f3000-f4000 is a wide sync window,
  and f4000 is the meaningful science-room story scene (matches the proven f4760
  layout). 1337 px. The frame list is intentionally non-chronological - the battery
  compares `shots[-1]`, so f4000 goes last.

The 12 routes that warp past name entry already carry the phase poke
`800:0x0202A9A8:6` (screen-phase u16 at `0x0202A9A8`, zeroed by scene init f776).

## Battery re-pin

`tools/qa_shots.py` (full tour, WSL), diagnostic first (exit 1 against the stale
KONAMI-era baseline, as expected), then `--update-baseline`, then a clean re-run:

- 13 matchers hold unchanged: boot f330 SAME, title f4600 SAME, menu 2918, menu_warp
  2918, mgmt 3191, options 3512, champion 2705, freeplay 3474, server 2314,
  freeplay_resign 22745, freeplay_quit 2918, freeplay_options 2820, collection 1929.
- 10 expected movers land exactly on prediction: name_entry 4908, name_entry_female
  4910, survival_course 5261, campaign_story 1416, rankrec 5356, freeplay_game 449,
  freeplay_counters 3675, freeplay_nigiri 570, freeplay_menu 4968, freeplay_badge 3345.
- 2 repointed frames land on measurement: survival_game f7200 = 456, campaign_tutorial
  f4000 = 1337. confirm_dialog gone.
- Clean re-run: **25/25 rows match**, kana gate green (32 shots). Baseline now 25 rows.

## Flag: the playtest image is stale

The round-3 playtest image the user holds is build `7b02c5d0…` (the KONAMI-era
default name). The shipped shape is now `29358577…` (blanked). Re-cut the playtest
image from the blanked build before the next user round.

## Log

- 2026-12-06: ruling 29 taken (user 2026-12-05, reverses ruling 24); both name slots
  blanked in `text/EN/slots.tsv` (empty values, trailing tabs kept);
  `tests/test_slots.py` re-pinned (7382 rows / sha256 `3747b262…`); rebuilt
  `29358577…`; gate green.
- 2026-12-06: causation tests (survival_game, campaign_tutorial) confirm the battery
  divergence is translation/route-driven, not the name.
- 2026-12-06: QA routes fixed - confirm_dialog row deleted (route file kept, RE docs
  reference it), survival_game -> f7200 goban, campaign_tutorial -> f4000
  pre-divergence; 12-route warp poke verified.
- 2026-12-06: battery re-pinned (diagnostic + `--update-baseline` + clean re-run):
  13 matchers hold, 10 movers on prediction, 2 frames on measurement, confirm_dialog
  gone, 25/25 green, kana green.