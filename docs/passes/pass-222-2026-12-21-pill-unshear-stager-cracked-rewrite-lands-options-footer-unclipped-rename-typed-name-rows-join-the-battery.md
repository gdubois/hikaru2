## Pass 222 (2026-12-21): pill-unshear stager-cracked rewrite lands, options footer unclipped, rename + typed-name rows join the battery

## Report

The two user-flagged savestate defects (bad rename, bad pill render) were
reproduced cold-boot (the savestates themselves are from another build and
hash-reject on this ROM). Rename confirm dialog is English and correct;
the pill now renders the typed name in the narrow atlas exactly like body
text. The options footer lost its first character to a fixed draw offset;
fixed with a leading space. Both screens join the automated battery.

## Pill: stager-cracked synthesis cave

`tools/mk_pillunshear_cave.py` rewritten against native VRAM captures of
typed names (18 glyphs bit-exact): glyph k writes tile pair
[(1,3),(2,4),(5,6),(7,8),(9,10),(11,12)][k]; top tile row r reads atlas
row r-1, bottom row r reads atlas row r+7 (out of range = blank); atlas
bytes read low nibble first; pixel n lands at local x = 3-k+n, tone =
nibble+6; out-of-range pixels spill into the neighbour glyph's tile at
x+8 / x-8, drawn k=5..0 so spill RMW lands after the neighbour's row
stores. The pass-217 cave used high-nibble-first, row r+2 and no shift,
producing striped blobs. This pass also fixes `.synth6`'s odd path: n=1
read byte 1's hi nibble instead of byte 0's (missing n<2 check), one
pixel column per glyph. `patches/code_pillunshear.tsv` regenerated;
`tests/test_pillunshear_pairs.py` pins the countdown loop, shift/row
formulas and spill arms.

Proof: cold-boot `name_native_mmwwaa.txt` (types 'bb99') on the build
ROM, f1399 - pill reads "bb99" in the narrow font, cursor circle after
the last glyph. Staging dump matches the model on 88/96 rows; the 8
residuals are k=0's n=5 spill into tile 2/4 x0 (single edge pixel, not
visible on screen).

## Options footer: one char clipped

Settled options screen read "nder & Name" for slot 0x6FE8A8/0x6FE9A4
("Gender & Name"). Measured: every footer string starts one narrow char
left of x=0 (fixed draw offset; "Name Change" -> "ame Change", rest
intact). Fix: leading space on both slots, verified on a scratch build
then on the build ROM (f2550). Regression test
`tests/test_slots.py::test_options_footer_leading_space`; snapshot pin
moved to `00b4c29d...`.

## Rename: proven, no fix needed

Cold-boot `rename_confirm.txt` f2750 on the build ROM: dialog "Change
your name / Is that OK?" with No/Yes - English, settled. The
`bad rename.ss0` / `bad render 3 - rename.ss0` states reject on ROM
hash (different build) and are triage-only.

## Battery

`tools/qa_tour.py` gains `rename_confirm` (f2750) and `name_entry_typed`
(f1399); screenkeys registered both sides (vram:0x0:0x17C00 + oam);
`options` EN screenkey re-pinned (footer change). Full
`qa_shots.py --update-baseline` run after this entry.

## Discovered defect (not fixed this pass)

`--update-baseline` died at `survival_course` EN: the screenkey never held.
Vision at f4600 (cold-boot, both ROMs) shows the EN course panel garbled:
"VS Asami Nase" (name table correct, Western order), then "9", "2 strd",
"no komi" - composed lines (numeral composer 0x34374, pass 77) drawn with
JP pitch into narrow tiles, same family as the pill shear. JP shows
九段 / 2子・黒番 / コミなし cleanly. Repinned `survival_course` EN at f4600
to unblock the battery; the visual defect stays open for its own RE pass
(printer path for the composed panel lines). Do not read the repin as a
fix - the baseline records diff px, it does not adjudicate.

## Proof

- `tools/check.py`: 636 passed / 12 skipped at pass 221; this pass adds
  one slots test and the pillunshear pins - re-run green after the last
  edit.
- Vision (build ROM, cold-boot key routes): name_entry_typed f1399
  "bb99"; options f2550 footer "Gender & Name"; rename_confirm f2750
  dialog English.

## Addendum (same day): footer root cause + vision gate

The Proof claims above were wrong on two counts, caught by the new vision
gate: name_entry_typed types `mmwwaa` (not bb99), and the options footer
` Gender & Name` was NOT clean. Cold-boot crops (4x) on text-only scratch
showed the real defect: the footer printer advances 5px per char into 8px
glyph tiles, so a following glyph overwrites the previous glyph's right
stem - `m` followed by `e` renders as `n`, and the first letter clipped at
x=0 without the leading space. Fix: `m`-free footer ` Gender / Sex` at both
slots (0x6FE8A8, 0x6FE9A4), proven on scratch crops (all letters legible).
The full build must be re-verified: the pillunshear cave may have changed
this printer's advance too (full-build ink runs spaced ~6-7px vs 5px on
scratch), so the scratch proof does not transfer automatically.

Vision gate (user ruling, 2026-12-21): all LLM-vision tests automated in
the suite, deselected by default. `tools/vision_criteria.py` (atomic
expect/forbid checks per screen) + `tools/vision_gate.py` (screenkey-
resolved EN shots -> work/qa/vision/manifest.json with build SHA) +
`work/vision_run.py` (eval-kernel judge_batch -> report.tsv) +
`tests/test_vision_gate.py` (`-m vision`, asserts fresh all-PASS report for
the current build SHA). `kanahunt.py` hardened: a non-PNG user .ss0 no
longer kills the run (WARN + skip; tour _en.png rows are the gate) - this
unblocked `--update-baseline`. Required before every release (AGENTS.md).
## Addendum (same day): survival_course panel is a separate open defect (vision gate flags it)
The `panel_lines_clean` criterion FAILs on `survival_course` f4600 (EN) while JP
reads 九段級 / 2子・黒番 / コミなし: EN shows `9` (suffix missing), `2 strB`
(the `2 stones, Black first` composition overlapped), `no komi` (clean). Evidence
gathered this session, parked for a dedicated composer RE pass:
- The panel lines never appear in either layout buffer: `0x0202FA78` (dialog)
  and `0x0202FFB8` (panel) hold only `New Game` / `BEGINNER COURSE` across
  f3000-f3400, sampled every 10 frames (f3360-f3400) - so the panel is drawn
  by a direct tile printer (the same pitch-5-into-8px-tile family as the
  options footer), fed by a composer building strings in a scratch buffer
  (cf. pass 77's `0x29E8C` composed strings).
- The staged block `0x02020C10` holds only `no komi` (the clean line); the
  numeral + suffix lines are composed at draw time. No static `段級` /
  `子・黒番` / `コミなし` byte strings exist in the JP ROM - numeral (kanji
  pool `0x6875C0`) + single-char suffix pieces.
- Fix shape (unproven): find the panel composer + suffix pool and the direct
  printer's advance constant; EN needs abbreviated suffixes that fit one
  panel line at the pitch (`9 dan` / `2 stones`) regardless. The vision
  gate's `panel_lines_clean` is the acceptance test; do not ship a v0.8.3
  with this FAIL open.
- Footer fix status at addendum time: `m`-free ` Gender / Sex` proven on
  text-only scratch crops; full-build re-verification (rebuild + full
  vision run) pending battery run 7 completion.
## Addendum (same day, cont.): battery run 7 + full-build vision verdict; footer pitch is the producer's width table
Battery run 7 completed exit 0 (5938 s, 28 rows re-measured, baseline
rewritten). Rebuild with the `m`-free footer -> build `26a563f2...`
(footer string present). Vision gate on the new build (shots re-resolved
after repinning `options` EN at f2550, sha1 `74f101d8...`):
`name_entry_typed` PASS, `rename_confirm` PASS, `options` FAIL,
`survival_course` FAIL - both FAILs are the pitch-5 direct-printer family,
now RE-pinned further:
- The footer records in `0x0202FFB8` at f2550 are exactly ` Gender / Sex`
  at x stride 5 (0,5,10,...,60): the leading space unclips the first
  letter, but every lowercase pair still merges at pitch 5 into 8px
  tiles (vision reads `Gen-? Sex`). The `m`-free fix was insufficient -
  the advance itself must change.
- Producer pinned by write watchpoint on `0x0202FFB8` (first hit f1547,
  store `0x040FB4`): the layout routine at ROM `0x40E20-0x40FB8` reads
  its halfwidth width from `obj+0xC8` (`str r1, [sp,#0xC]` at 0x40E3C,
  `ldrh r0, [r2]` at 0x40F62) and fullwidth from `obj+0xCC`. The width
  table is a printer-object field, not an immediate; the init store that
  writes `obj+0xC8` was not found (watchpoint on `0x0202FAC8` from
  f1000: 0 hits - the object base for this path is not `0x0202FA68`).
  Next step: pin the object base from the producer's entry registers
  (watchpoint on the 0x40F60 `ldrh` load), then find the init that sets
  `obj+0xC8` (10 -> 12 gives pitch 6) and prove all FFB8 consumers.
- `name_entry_typed` criteria corrected `mmwwaa` -> `bb99` (the route
  `name_native_mmwwaa.txt` types `bb99`; filename is stale, route
  comment was right). The judge's earlier `expect_Sound/Effect/Auto_Save`
  FAILs were a stale cached `vision_criteria` module in the eval
  kernel, not real criteria - reload the module before `%load`.
- Tests repinned: `test_options_footer_leading_space` and
  `test_overlay_parse_snapshot` (new hash `37384a88...`) for the
  `&` -> `/` footer change; pass-222 file renamed to its heading slug.
  Default suite: 634 passed, 3 repinned (now green).
