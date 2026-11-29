## pass 90 (2026-11-29) - the kana-ink gate is pinned counts, not zero because the EN keyboard collides

`tools/qa_shots.py` now runs `tools/kanahunt.py --only shot --labelled` after the shot loop and
compares per-shot hit counts with `tools/qa_kana.tsv` (32 rows, committed). A new shot, a vanished
shot or a changed count fails the battery; `--update-baseline` re-pins both tables. Same shape as
`qa_baseline.tsv` for the pixel diffs, so the battery has one kind of gate, not two.

Why not "zero hits": two collision classes, both already documented in
`tools/shared/tools/kana_ink.py` (the templates are 8x8 windows cut out of the 12x12 JP glyph
bitmaps, so an 8x8 Latin or chrome fragment can match a kana fragment exactly).

- The unlabelled `*` shape pool hits ordinary Latin glyphs and chrome tiles on 16 of the shots, so
  the new `--labelled` flag drops it from the map: only the SJIS-labelled kana windows are the
  gate. The pool stays a triage tool (`kanahunt.py` without the flag).
- The labelled set still hits 13-14 times on the three shots that show the name-entry keyboard
  (`name_entry`, `name_entry_female`, `confirm_dialog`) - the EN keycaps are 8x8 cells whose ink
  matches kana-fragment templates by construction. 0 hits on the other 29 shots.

Driver changes (`tools/kanahunt.py`): the `--labelled` flag; shot mode emits one
`kana\t<rel-path>\t<n>` line per target; the driver's own exit code is no longer the gate (the
pinned table is), so a standalone hunt always exits 0.

Gate proved on both branches, not just the green path: pinning `menu_en` at 9 against a real 0 ->
`KANA MISMATCH work/qa/shots/menu_en.png 9 -> 0`, rc 1; a table row the run no longer scans ->
`... is no longer scanned`, rc 1. The table was then re-pinned from a clean run (rc 0).

Game 1 mirrored (its pass 77): its gate counts only `mapA.tsv`, the SJIS-labelled panel-kana
windows, and its table pins 19 shots - non-zero only `name_entry` and `name_warn`, 6 hits each.
