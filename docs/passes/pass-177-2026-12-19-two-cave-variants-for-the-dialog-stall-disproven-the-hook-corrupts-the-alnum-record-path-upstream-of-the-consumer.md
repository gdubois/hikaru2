## Pass 177 (2026-12-19): two-cave-variants-for-the-dialog-stall-disproven-the-hook-corrupts-the-alnum-record-path-upstream-of-the-consumer
## What was attempted
Timeboxed slot (two cave variants max) on the pass-175 dialog-stall open item,
scratch `work/gfx/p177/`, route `tools/routes/name_alnum_confirm.txt` (shots f1700/1800/1900/2000)
plus `name_entry_type_late` composer leg (f1300).
- **Variant A - stager replay stub.** Disasm of the narrow path showed the hooked
  prologue skips 0x405C6-0x405EA, which is the narrow body itself: h=12 store, resolver
  call 0x0800A094, source-pointer math into `[sp,#8]`, mode 3 into `[sp,#0xc]`, the
  `[r6,#0x12]` zero clear, and the original stager `bl 0x08041C60`; the slot counter
  `[r7,#8]++` sits at 0x405EA. The wide path joins the same tail at 0x405DC. Variant A
  appended a stub at 0x98F4C (zero ROM, no stage collision) = verbatim 0x405C6-0x405EA
  plus `bx lr`, with the cave tail 0x1BD8C4 turned into `bl stub; pop {r7, pc}`.
  Result: confirm dialog EMPTY at every shot (`work/qa/mgba/p177/zoom_scratch_gba_f0017..2000.png`);
  composer leg clean.
- **Variant B - A plus callee-saved register preservation.** Cave entry `push {r7, lr}`
  swapped to `push {r4-r7, lr}` (0xb5f0) and exit `pop {r7, pc}` to `pop {r4-r7, pc}`
  (0xbdf0), same byte counts, so the dialog caller's callee-saved registers survive the
  hook. Result: dialog still EMPTY at every shot
  (`work/qa/mgba/p177/zoomB_scratchB_gba_f00*.png`); composer leg clean
  (`zoomB_pill_f001300.png`). Timebox reached: no third variant.
## Evidence captured
- No-hook baseline on the same route (`work/gfx/p177/nohook.gba`, hook bytes NOPed back
  to 0620b080): f1800 is the post-confirm transition splash - the dialog opened and was
  committed before f1800 (`zoomB_nohook_f001800.png`); the p176 nohook shot shows the
  bubble text at f1700. Hooked at f1800: dialog open, bubble empty. Divergence is real
  and visual, not a shot-timing artifact.
- Whole-WRAM dump at f1800, hooked vs no-hook
  (`work/qa/mgba/p177/wram_hk1800.bin` / `wram_no1800.bin`, 953 diff runs): the
  scene-state regions diverge upstream of rendering. The no-hook name-list window
  0x201B7B0-0x201B7EC carries the typed names ('Hikaru', 'Yoshitaka', 'Sumikoro',
  'Yuta Fukui'); the hooked build carries a repeating 0x37 row pattern plus
  44 41 54 41 from 0x201B71A. The hook therefore corrupts the alnum record/input path
  before the dialog consumer ever runs; neither the register-clobber model (pass 176)
  nor the missing-stager model (variant A) explains it alone.
- Bonus pin attempt - alnum queue call site: static scan of ROM 0-0x200000 for thumb
  bl/b targeting the fn head window 0x40540-0x4057C and the loop window 0x4057C-0x405C2
  found only intra-fn branches (0x405A0 -> 0x405C2 the narrow branch; 0x405FC/0x40602 ->
  0x4057C loop back-edges). No static external caller: the fn is dispatched through a
  pointer table. Pinning the alnum-vs-composer call site needs a runtime lr capture at
  the hook (scratch patch storing lr to a WRAM marker), not a WP or a scan.
## State after the slot
`patches/code_pillnarrow.tsv` reverted to the exact pass-174 shape (hook + 122 B cave);
no ROM/text/stage change ships. Scratches kept: `work/gfx/p177/scratch.gba` (A),
`scratchB.gba` (B), `nohook.gba`. Suite green at the revert (docs-only commit).
## Next-slot leads
1. First-divergence diff: WRAM dumps across the typing frames (f1200-f1800) on the
   0x201B700-0x201B800 window, hooked vs no-hook, to catch the first corrupted write
   and its writer (CPU WP on the window once the frame is known; DMA suspicion remains).
2. Runtime lr capture at the hook to map the dispatch table entry the alnum path uses.
3. The register and stager models stay open but deprioritized: both variants fixed
   their respective hypothesized holes and the dialog stayed empty.