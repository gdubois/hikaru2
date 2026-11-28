## Pass 68 (2026-11-28): the pill highlight capsules paint out, and the four-px W gets a hand-drawn glyph

Two slices: the name-entry pill HIGHLIGHT capsules paint out (ruling 23 residual), and the
four-px W that had read as N since pass 15.

### Pillwalk: the name-entry pill highlight capsules (ruling 23 residual)
The g01 blob stage paints only the UN-highlighted name-entry mode pills; walking the keyboard
cursor onto the pill row streams one HG02+HG05 pair per pill and its capsule body carries the
baked JP word, so the highlighted 英数字 pill stayed white-on-bright JP. Three new SPEC rows in
`gfx_hg05plate` (`0x8231F0`/`0x823370`/`0x8234F0`, word box x5-31 y4-11 blanked to capsule face
6, caps and bevel byte-identical) stage as `patches/gfx_nameentry_pillwalk.tsv`, wired into
`GFX_STAGES`; catalogue row g22. Proven cold: the walk state at f1850 reads kanji-free
(`work/gfx/pillwalk/NOTES.md`), and the battery's `name_entry` f1015 row (un-highlighted state)
is byte-unchanged - 3898 px, same as before.

### The W fix
The pass-66 battery shot of the SELECT-menu chain has read `REVIEN` since the pass-15 bars
shipped; pass 66 noted it and never fixed it. This pass closed it.

### Find
- `gfx_font.FONT4` is auto-derived from the 5x7 `GLYPHS` (`_narrow` + `_short`), and at 4 columns
  the W's two interior vertices collapse onto N's single diagonal. The pinned
  `tools/tests/test_gfx_font.py` "no two characters collapse to one bitmap" check passed the whole
  time - the bitmaps are distinct, only the *shape* was N. `HAND3` exists for exactly this failure
  class in the 3 px table; `FONT4` had no such override.
- The battery's own pixel diff is how it surfaced: `freeplay_menu` f6900, the right-column
  `REVIEW` bar (pair `0xB736CC` item 10, a 32x16 single-piece bar that typesets at 4x6).

### Fix (shared package, per the standing order)
- `tools/shared/tools/gfx_font.py`: `FONT4["W"] = ("#..#","#..#","#..#","#.##","##.#","#..#")` -
  crossing junctions low, the vertical mirror of `FONT4`'s M. Package commit `1af42c2`, pushed to
  `origin/main`; package tests green (59 passed, 1 skipped - the game-1-dump fixture).
- Game 1 is untouched: `FONT4` is only *registered* in its `gfx_labels` (`"4x6"` never selected)
  and `gfx_panel` uses it for `PRISONERS` - no W at 4 px there. The bump propagates anyway.

### Stage churn here
Only two shipped stages move (regenerated from the base ROM, headers kept):
- `patches/gfx_matchbars.tsv` - the `REVIEW` bar row (pair `0xB736CC`); all other rows
  byte-identical.
- `patches/gfx_rules_values.tsv` - the `WHITE` pill row (pair `0x834D88`: `WHITE` typesets at 4x6
  into its 24 px canvas); the other 83 pair rows byte-identical. `gfx_freeplay_bands`/`_words`
  regenerate byte-identical (checked).
- `tools/qa_baseline.tsv` re-measured whole tour: only `freeplay_menu` moves, 4929 -> 4928 px
  (the new W holds one inked pixel less than the N-shape it replaced). The `WHITE` pill is not a
  battery final frame, so it rides the stage diff + the table read, not a shot.

### Verification
- Built ROM (`1006ca736d1f25c037527c7d1ac9cc78df057bb0`, 26 stages) shot at
  `freeplay_menu` f6900 with the warp poke: reads `REVIEW`, the nine other bars unchanged
  (`work/gfx/p66/fpm_wfix.png`).
- Full battery green against the re-measured baseline; smoke exit 0;
  `tools/check.py` 313 passed / 12 skipped.
- `WHITE` at 4 px renders `W` with the new crossing junctions (the shape table + the regenerated
  stage row; the rules screen is not a battery frame).

### Subagent-commit incident (kept for the record)
`git log` carries two commits titled pass 67: `e5c49fc` (the campaign card, this repo's real
pass 67) and `076a185` (the `textins` cave-alignment fix, committed by a subagent that had been
told to leave commits to the coordinator, with game 1's pass numbering). `076a185` has no
passlog file. Hand-backs from subagents land as working-tree changes only; the coordinator
numbers and commits them.
