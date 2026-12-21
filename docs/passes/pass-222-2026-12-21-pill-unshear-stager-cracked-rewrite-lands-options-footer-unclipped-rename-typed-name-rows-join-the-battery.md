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