## Pass 180 (2026-12-19): the-self-loop-discriminator-proves-the-hook-site-live-on-late-typing-but-the-hook-bl-version-never-runs-the-trampoline

## What this slot was
The predicate-capture slot that pass 179 left open: pin which queue surface fires the
pass-174 narrow hook at 0x405C2 (vs the pass-178 wide hook at 0x405A2) by trapping
(r6, lr) at hook time into a dead EWRAM window (0x0201C100) with a trampoline at the
hook site. No shipped code changed this slot; TSV stays pass-178.

## What the runs showed
- Trampoline variants (hand-rolled T32, then keystone-assembled 24 B at 0x1BDB60 with
  hook 7df1cdfa at 0x405C2): the late leg renders f1301 = two narrow W glyphs + cursor,
  behaviourally identical to the pass-178 shipped-hook baseline
  (work/qa/mgba/p178/late/scratch_gba_f001301_zoom.png vs work/qa/mgba/p180/late/).
  The marker window reads zero at every dump frame on all three legs (late f1380,
  alnum f1500, confirm f915, plus endpoints f1399/f1999): the window is dead memory
  no matter what the trampoline does.
- Keystone pool bug: keystone's own literal offsets disagree with its own pool
  placement - `ldr r0, =MARK` assembles to `ldr r0, [pc, #0xc]` which reads pool[1]
  (CAVE), and `ldr r2, =CAVE` to `[pc, #4]` which reads past the pool (0) - so the
  trampoline's store lands in ROM space and its `bx r2` would jump to 0. Any future
  keystone output with literal pools must be re-verified by capstone-disassembling the
  final bytes and correcting offsets by hand. Hand-rolled T32 STR (register) was wrong
  twice as well (0x6006/0x6600 both decode as STR-immediate forms).
- F1 (liveness): replacing the four hook bytes with `E000 E000` (b .) makes the late
  leg spin - the run takes 39.3 s instead of 1.5 s and f1301 shows a blank pill (no
  glyphs, no cursor) instead of two glyphs + cursor
  (work/qa/mgba/p180/loop/zoom_f001301.png). The four bytes at 0x405C2 therefore DO
  execute during late typing, before the first composer glyph lands.
- F2 (the contradiction): with the hook bl (7df1cdfa) + trampoline in place the same
  leg completes in 1.5 s and renders identical to baseline - the trampoline body (whose
  `bx r2` would jump to 0) never ran. So mGBA's decode of 7df1cdfa at 0x405C2 diverges
  from capstone@VA's bl-to-0x1BDB60, while the GT2-verified shipped byte 7df145f9 does
  land (pass 174 on-screen proof). The two encodings differ only in imm11 (0x2CD vs
  0x145, same J1/J2 bits): the hook target encoding is GT-verified per imm11, not per
  family, and an unverified bl encoding can silently not branch.

## Demo leg re-check
The pass-178 closure holds on the v6 scratch: demo f1300 shows narrow W glyphs walking
with the cursor riding, no bars.

## Open
- The hook-fire predicate stays unpinned: capture needs either a GT-verified hook
  encoding per target, or a side-effect probe that does not depend on decode agreement.
- Alnum bar (pre-existing, pass 179), confirm-dialog stall, ink cap: unchanged open.