## Pass 211 (2026-12-20): the instruments are repaired and proven - the 60-store census reproduces and the edited build yields a sane hit table - 0xBF00 is ILL in mGBA killing the F2 nop edit, and the bounded fix space stays exhausted

## What this pass was
The defect-2 pill geometry slot (PillGeometry, work/p198/). Decision 38 gave the user Branch B (the
dedicated open-ended RE slot) and handed pass 211 a fixed scope: (1) repair the broken instruments on
edited builds - mgba_bp SIGABRT RC=134 and glyphsrc's ~317k bogus ROM-addr hits / post-increment pc
attribution on edited builds; (2) trace the composite-store suppression under the repaired
instruments; (3) retry the in-place pack rewrite ONLY behind a named safe-edit contract + the full
proof gate. This slot landed step 1 (both instrument repairs, proven against the proof gate),
produced the decisive ILLEGAL_OP finding that closes the F2 nop-edit hypothesis, and reports step 3
blocked: the suppression mechanism for LEGAL in-place edits is still untraced, so no safe-edit
primitive is proven.

## What was established

1. **glyphsrc.py instrument repair - proven by census reproduction + a sane hit table.**
   The bug: the probe sampled every mGBA debugger entry as a watchpoint hit. On an edited build the
   nop range at 0x08042BAC fired ~317k ILLEGAL_OP / access=0 entries (misattributed to ROM-addr
   0x08042BAC) that drowned the store census. The fix samples pc/regs only for
   `DEBUGGER_ENTER_WATCHPOINT` entries - the only ones carrying a valid `info.type.wp` - counts the
   rest by reason, and disassembles the preceding instruction so the post-increment pc is
   correctly attributed.
   Proof (work/p198/repro_shipped_fixed.log + repro_fixF2_fixed.log, 1200 frames each, 80 rw
   watchpoints armed at 0x020329B8 from frame 1160):
   - shipped: `ran 1200 frames, 312 hits (rw)` with `rw pc 08042B4E x60  prev: ldr r0, [r0]` and
     `rw pc 08042C0A x60  prev: str r0, [r2]` - the **shipped 60-store census reproduces**. The
     store pair is the read `ldr r0,[r0]` @0x08042B4A and the write `str r0,[r2]` @0x08042C06; the
     reported pc is post-increment (+4), the documented mGBA quirk, now pinned by the `prev:` disasm.
   - edited (F2): `ran 1200 frames, 1 hits (rw)` plus `skipped non-watchpoint reason ILLEGAL_OP
     x317242` - a **sane hit table** (the ILLEGAL_OP pc recorded once with disasm context, not
     317k bogus ROM-addr hits), and the single watchpoint hit shows the stager collapsed.

2. **mgba_bp.py instrument repair - proven at the mechanism level.**
   Two bugs: (a) `BREAKPOINT_SOFTWARE` hits mGBA's ARM-platform unimplemented TODO and aborts
   (SIGABRT, RC=134); (b) `core.run_frame()` steps ARMRunLoop in a tight fast-runtime loop that
   never services breakpoints, so breakpoints never fire. The fix: `BREAKPOINT_HARDWARE` (a
   supported kind) + `lib.mDebuggerRunFrame` (the debugger-driven run, which services breakpoints in
   lockstep with the poke schedule). Proof (work/p198/dbg_runframe_test.py): setBreakpoint with
   BREAKPOINT_HARDWARE returns without aborting, and mDebuggerRunFrame ran 40 frames firing the
   hardware breakpoint (800 hits, ~1.1 ms/frame). The diagnostic's plain run_frame-then-attach boot
   leaves the CPU at a garbage low pc - a diagnostic artifact of that boot order; mgba_bp.py drives
   its route with mDebuggerRunFrame from the start.

3. **The F2 nop edit is dead: 0xBF00 is ILL in mGBA's Thumb decoder.**
   The pass-198 F2 edit replaced three pack-region instructions (0x08042BAC-0x08042BB1) with
   0xBF00. mGBA's Thumb decoder classifies opcode 0xBF00 as illegal (ILL), not NOP: on the edited
   build the CPU faults ~317k ILLEGAL_OP debugger events over 1200 frames (~264/frame), the stager
   loop is disrupted, and the composite stores collapse to 1 watchpoint hit versus the shipped
   build's 312. Nopping is therefore not a safe edit primitive on this build. (The QA gate is mGBA;
   whether 0xBF00 is also ILL on real hardware or other emulators is untested here.)

4. **The suppression of LEGAL in-place edits stays open; the bounded fix space stays exhausted.**
   The ILLEGAL_OP finding explains the F2 collapse, but the harder question - why LEGAL in-place
   edits still collapse the composite stores - is untraced. Pass 200 established that the clean
   narrow pack computes the right word at runtime (r2 = 0x00230023 on scratch_bis_B) yet any
   in-place code edit in the store-pair/leg region collapses the composite stores to zero; pass 210
   falsified flag-dependence on both axes. Ten levers are falsified (passes 200-210). The repaired
   instruments now make the suppression trace tractable on edited builds without the 317k garbage
   (store-address provenance, loop-control divergence, revalidation/re-copy site, DMA3 consumer
   desync), but that trace is the open-ended next step, not landed here. The contract-gated
   in-place pack rewrite stays blocked: no safe-edit primitive is proven (the nop is illegal per
   finding 3; constant patches and the clean pack collapse per passes 200/210) and the suppression
   mechanism is unnamed.

## Next
- The composite-store suppression trace on edited builds under the repaired instruments (store-
  address provenance, loop-control divergence, revalidation/re-copy site, DMA3 consumer desync) is
  the open-ended next step; the instruments are repaired and proven and ready for it.
- The contract-gated in-place pack rewrite stays blocked until a safe-edit primitive is proven and
  the suppression mechanism is named.
- The dialog surface stays fixed (pass 197); the ship gate stays red until the pill verdicts re-run
  green.
Entry: this file.