## Pass 232 (2026-12-22): full vision gate 18 fails triaged, VS record composer pinned, dialog frames reprobed, judge retry-once

The pass-230 drawer fix (build sha `bec70da4...`, 44 gfx stages) was put
through `tools/vision_qa.py all` (cold-boot drive + automated LLM-vision
judge at 127.0.0.1:5555, model `muse-glimmer-1.5`, provenance `http`):
61 screens, 298 verdicts, 18 gate fails on current question wordings.
Every fail was read against its shot (240x160 PNGs in
`work/qa/vision/<screen>/`) before any change. Verdicts:

- **Flakes (shot clean, model misread at pixel-art scale):** freeplay
  f2200 and p75_all f8050 NEW badge (legible in the shot), collection
  f3450/f3600 pills (clean), name_entry_pill f1300 W's (same glyphs PASS
  at f1220). No ROM change; handled by the judge retry below.
- **Real defect, fixed:** the VS-board record line. `text/EN/slots.tsv`
  `0x013FE4` shipped `%-8s RANK %s↓W%4d L%4d D%4d`; the composer draws
  number-then-fixed-kanji-label pairs (pass 59's "drawn art": field 1 in
  each side box, field 3's label in the middle pill - JP-identical), and
  the `%4d` padding clipped a literal glyph at the box edge ("0 W" + a
  half-drawn L). Tightened to `W%d L%d D%d` (literals are composer-dead;
  only the `%d` positions matter). Scratch proof: left box "0 勝",
  middle pill "0 / 分", byte-identical layout to the JP f1900 shot.
  `freeplay_game`/`freeplay_counters` f1900.
- **Wrong frames (route overshoot / mid-slide), re-probed on the
  current build:** `name_confirm_dialog` 1700 → **1720** (1700 still
  "Is th"; 1720 settled "Is that OK?", 1750 already past the dialog);
  `name_alnum_all_a` 2036 → **1600, 1830** (2036 was the post-commit
  main menu; 1830 is the settled dialog with Yes/No);
  `name_overflow7_confirm` 1660 → **1500** (1660 was the post-accept
  menu). The pass-169 "1700 is settled" note was stale.
- **Layout by design, questions narrowed:** bottom player name plate
  blank in freeplay_game/freeplay_resign - decision 29 ships no default
  name and these routes skip name entry with the phase poke (JP shows
  コナミ, the blanked default); survival_game nameplate exemption now
  includes the score badge; tutorial_bubbles wrap question now exempts
  word-boundary wraps from the width-gated bubble composer (text is
  complete, only the break position is engine-gated); name_confirm_dialog
  Name: question drops the contradictory "matching the surrounding
  dialog text" (entry-field glyph style is by design, pass 169) and its
  no-JP question gains the parked-gender-kanji exemption; keyboard-peek
  exemptions added for name_entry_mash and name_native_nn (plus the
  cursor bubble for the latter).
- **Judge flake tolerance:** `tools/vision_qa.py` `_judge_once` re-judges
  a FAIL once (temperature 0, same model); a retry PASS is recorded with
  a `retry-pass (first read: ...)` note. Real defects fail both reads;
  the retry only absorbs the model's known pixel-art nondeterminism.
  The gate still requires a true verdict, model and provenance on the
  current build sha.

Follow-up: rebuild + full `vision_qa.py all` on sha `bec70da4...`;
gate must be green before the v0.8.4 BPS is cut (notes-v0.8.4.md is
written; its "Known issue" footer-shear bullet is superseded by
pass 230 and must be dropped at release).
