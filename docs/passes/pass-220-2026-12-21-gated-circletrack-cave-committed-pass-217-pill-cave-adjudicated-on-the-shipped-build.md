## Pass 220 (2026-12-21): gated circletrack cave committed; pass-217 pill cave adjudicated on the shipped build

The gated circletrack cave (written in the pass-218 slot, committed here as
`9aeacd7` + data `86ada99`) closes the name-entry cursor-x pitch fix: the hook at
`0x0800BD26` now routes only sprites with `x = 0x82 + 14n` (n 0..6) through the
halved-x + 65 transform in the 44-byte cave at `0x0816AD50`; every other sprite
passes through untouched. The ungated version had shifted the whole title card
(19052 diff px); the gate restores JP-identical rendering off the circle set.

Verification (coordinator, current build `a137ca7f`):
- `build.py` green (42 gfx stages); `tools/check.py` 633 passed, 12 skipped.
- All 16 repinned `tools/screenkeys.tsv` EN hashes re-verified on the emulator:
  11 by `--winhash` at the repin/tour frame (name_entry f1015, survival_course
  f4600, survival_game f7200, rankrec f2450, champion f2200, freeplay f2200,
  server f2200, freeplay_counters f1764, freeplay_nigiri f3222,
  freeplay_menu f6899, freeplay_resign f7708, freeplay_quit f7920) and 5 by
  `qa_shots` resolution (options f2279, name_entry_female f822,
  campaign_story f4704, freeplay_game f6130). The sweep's `title` hash was
  stale from the ungated build (EN == JP in the hold, f4400/f4600); repinned
  at f4600 to the JP value `f2adc1fd...` and `qa_shots title` resolves
  SAME at f4108, rc=0.
- Pass-217 pill cave on the shipped build: `qa_shots.py name_entry
  name_entry_female` rc=0 - both rows match `qa_baseline.tsv` (5028 / 5106 px,
  bbox x[15,226] y[26,138]); no baseline re-measure owed.
- `tools/smoke.py --smoke` ok (final frame has content).

`work/verify_screenkeys.py` (probe, gitignored) batches the `--winhash` checks;
`work/repin_sweep.py` remains the resolve-or-repin path for rows that only
match at a scanned frame.

Next: v0.7 release on the user's go (the build carries passes 217-220); the
name-doubling (3->6 full-width) implementation remains gated on the
data-flow tail re-derivation in `docs/re/name-entry-doubling.md` §4/§5.
