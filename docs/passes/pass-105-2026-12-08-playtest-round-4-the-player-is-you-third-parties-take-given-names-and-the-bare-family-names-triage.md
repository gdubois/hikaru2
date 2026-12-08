## Pass 105 (2026-12-08): Playtest round 4 - the player is you, third parties take given names, and the bare family names triage

The two name rules added for this round (18 and 19, ruling 30) are applied across the text corpus,
then the bare family names rule 19 leaves behind are triaged. Text-only: no graphics stage moves,
no engine code; the change set is `text/EN/slots.tsv` plus the width tooling that gates it.

- **Rule 18 - never render the player's name as "you"/"your"**: 71 CONVERT + 28 KEEP of 99
  candidates (ruling 31). The KEEP split is KEEP-VOC 14 / KEEP-3P 7 / KEEP-AMBIG 5 / KEEP-LABEL 2 -
  surfaces where the name is a vocative, a third person, ambiguous, or a label, not a pronoun
  stand-in. `0x71ED8C` "You are stroong." is a pre-existing typo KEPT deliberately (not a rule-18
  target; flagged for a wording pass).
- **Rule 19 - third parties by given name**: main pass converted 65 GIVEN+honorific strings; the
  record bucket closed at 13 residuals converted + 2 Iijima rows KEPT (a string is claimed once, so
  other slots reaching it stay JP - pass 88).
- **Bare family names triaged** (ruling 32): 126 bare GIVEN family-name slots scanned, excluding the
  name-plate band `0x6873E4-0x687430` and full-name forms -> **KEEP 17, CONVERT 109**. The 17 KEEP
  are surfaces where the family name IS the rendering: stone tablets `0x687B50/54/58/60` (和谷石),
  plan-menu labels `0x6D7B30/34/3C/40/58/64` ("A plan with↓Waya"), roster ranks
  `0x6F73D8/E4/E8` ("No.47↓Waya"), titles `0x734540`/`0x7395CC` ("Meijin Touya"), the real-name
  reveal `0x708398` (本名は「福井」), `0x720AB0` ("the Shindou - Sumikoro game"). The 109 CONVERT
  took the given name; 13 overflow slots were re-fixed (9 ↓ re-breaks + 4 record shortenings).
- **Width tooling**: `tools/enwidth.py` gains `NAME_TOKEN_COLS=8` / `HONORIFIC_TOKEN_COLS=4`,
  `records()` with `RECORD_CAP=64`, and `cols()`/`audit()` now bill ① as `name_cols` and ② as 4.
- **`text/EN/slots.tsv` finalized**: 7382 entries, 326,301 B; the changed set equals the 109 CONV
  slots (asserted); `enwidth.audit` bad=0 at `name_cols=8` in both modes; the blob hash is re-pinned
  in `tests/test_slots.py` (`8b9f9f00…89859`).
- **Gate-billing correction (ruling 33)**: `test_whole_corpus_within_budget` now gates at
  `NAME_TOKEN_COLS=8`, the billing the enwidth CLI - and the test's own docstring - mirror. The
  prior `name_cols=0` false-positived the rule-18 pronoun lines: the EN no longer carries ①, so its
  width is fixed, while the JP-line budget still billed ① at 0 and under-counted the field. Full
  gate green afterwards: **511 passed / 12 skipped**.

Backups kept under `work/qa/`: `slots_backup_r18_pre.tsv`, `_r19_pre.tsv`, `_r19rec_pre.tsv`,
`_r19bare_pre.tsv`. Battery, smoke, BPS and the v0.4 release follow in the next pass.