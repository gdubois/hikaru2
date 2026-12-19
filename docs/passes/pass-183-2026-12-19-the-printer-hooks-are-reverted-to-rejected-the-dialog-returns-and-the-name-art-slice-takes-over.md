## Pass 183 (2026-12-19): the-printer-hooks-are-reverted-to-rejected-the-dialog-returns-and-the-name-art-slice-takes-over

## What happened
Passes 174-182 chased a printer-hook restage of the name (hook at 0x405C2 + cave1, wide-branch
hook at 0x405A2 + cave2) and each round added a regression: the confirm dialog went empty and
frozen, alnum typing stayed barred, composer-narrow turned out NOT to depend on the hook at all
(pass 182: config B with row 1 reverted shows narrow W + ink cap on the composer). The pass 181
revert experiment gave the per-row damage map (dialog functional only with both rows off) and
pass 182's NOP matrix killed the last hope of a site gate: zeroing 0x399A8/0x39AA4/0x39FC2 moves
no observed pixel on any frame.

## Change
- patches/code_pillnarrow.tsv rows 1-2 moved verbatim to docs/re/rejected/code_pillnarrow.tsv
  with a REJECTED header carrying the config-matrix evidence; the patches file stays in the
  build.py stage list as comment-only so the stage order cannot drift.
- tests/test_name_pillnarrow.py deleted: it pinned the hook contract that no longer ships.
- Rebuild reproduces sha1 6d9868ce (the pass-171 nop-patch image) byte for byte - the code side
  is back to the v0.8.3 state.
- On-screen proof on the built ROM, route name_alnum_confirm: f1700 confirm dialog renders its
  name line and the second typewriter line; f2000 commits to the mode menu. The dialog stall and
  the empty bubble are gone.
- tests/test_statussplit.py gate repaired: pass-180 and pass-182 files did not start with a
  `## ` heading whose slug equals the filename; headings aligned.

## What stays open
Open bugs item (2) - the name renders from a wrong/compressed glyph set (slashes, squashed blobs,
ink cap, bars on alnum and demo, all-W trigger) - is now the single name-family defect, and the
fix is art/remap-level, not a printer hook: slice NameWindowArt dispatched with the pass
135/137/145/153/154/166/171/172 facts and the acceptance bar (every name surface pixel-matches
body font: glyph shape, pitch, palette; dialog commits; per-surface vision proof; regression
tests). v0.8.3 remains the published release; the next cut rides the user's go.