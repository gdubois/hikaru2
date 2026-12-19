## Pass 195 (2026-12-19): the corrected census converges all 36 stores on the sl mask-index rule, the c06 bl hook reaches its cave yet even a transparent passthrough collapses the stager, and the clean carrier rules out a data defect
## What this pass was
Defect-2 retarget slot 2 (BandDataPatch). Pass 194 stopped under the strict clause with two named
missing measurements; this slot ran them plus the coordinator-added hook-free data-patch alternative:
(1) repair the census regex, rebuild the 36-store JP band census, re-split the families and re-test
the mask/gate hypotheses on the corrected sample; (2) land `--pc-only` in `tools/glyphsrc.py` and
capture the hooked-build stager entry trace to discriminate "caller path differs" from "loop exits
early"; (3) diff the JP-vs-EN stager inputs and test whether a pure gfx data patch composes clean
glyphs on-screen. No cave shipped; the quarantined pass-194 draft stays out of GFX_STAGES.
## What was established
1. **Gate 1 - the corrected census converges 36/36 and the first-fire rule is pinned.**
   `tools/sim_chain.py`'s stack-slot regex lacked `\s+`, so the `[sp+0x44]` slot (`s44`) always read
   0 and the maskB index collapsed to `sl-1`; that single artifact produced pass 193's "15/27" and
   both "residual families". Fixed regex (`SL = \s+\[sp\+([0-9A-F]{2})\] = ...`), census rebuilt from
   `work/p192/jp2_glyphsrc.log`: 36 composite-writer stores at `pc=08042C0A` (the 32 zero-fill stores
   at `pc=0800A4D4` are a separate family). Re-split by offset range: a 24-store initial pass
   (offsets 4..28, 36..80, 96..112) plus a 12-store same-frame (f=1167) re-staging pass that
   re-writes offsets 36-60 and 96-112. On the corrected sample the replay converges **36/36** with
   maskB index = `sl` (r10) and **no gate on old** (`gate_old=False`); the gate flag is immaterial
   (`mb=sl` converges with and without it). The pinned rule per store:
   `w = pack & maskA[s44] & maskB[sl]`, additive tone nibbles `v << 4k` for each masked ink nibble,
   `new = old + w`. **What governs a re-fire store: nothing special.** The 12 re-staging stores
   re-visit offsets the initial pass already wrote and follow the identical additive rule - they are
   a uniform second visit in the same frame, not a gated re-fire family, and `old` being non-zero
   does not gate them. There is no residual family to explain.
2. **Gate 2 - the hook entry trace is captured and the mechanism is named: the bl's presence, not
   its payload, disrupts the stager; the IT hypothesis is falsified.** `--pc-only` landed in
   `tools/glyphsrc.py` (filter sits right after the pc/addr counters, so the `--max` budget is spent
   only on the target pc) with two-run tests in `tests/test_wp_harness.py`. Entry trace on the EN
   scratch builds (pass 194 ROMs, route `work/p194/route_type_idle.txt`): the hooked builds
   (`stub1`, `transparent`) show **1** stager entry where `nocave` shows **21**, and the single
   hooked entry is byte-identical to nocave's first (registers match). capstone decodes the hook as
   `bl 0x08FF2774` - **the target is correct** (the cave is reached); the `hangcave` build (an
   infinite-loop cave at 0xFF2774) freezes the game, confirming the bl enters the cave. Yet
   `transparent` - a cave whose payload is the byte-faithful passthrough `str r0,[r2]` + `mov r12,r5`
   + `bx lr` - still collapses to 0 band stores, while `stub1_nobl` (the bl reverted to the native
   `str`+`mov` pair) fully restores entries and stores. Therefore the break is the **hook mechanism**
   (the bl + trampoline replacing the native store pair and clobbering lr, 0x08042A45 -> 0x08042C0A),
   not the cave payload. The caller reaches the stager identically on the first invocation
   (byte-identical entry), so it is **not** an early inner-loop exit within one call: the divergence
   is caller-level re-invocation suppression (21 -> 1) triggered by the first hooked call. The
   IT-block hypothesis is falsified (no IT block in 0x08042B6C-0x08042C0A). The precise register the
   stager depends on post-store needs a full stager+caller disasm to pin; the stop clause reserves it.
3. **Gate 3 - the data-defect hypothesis is falsified; the pill bars are stager band geometry.**
   Diff table, JP-vs-EN composite-writer record at `rec=0x03007DAC` (from the p192 glyphsrc logs):
   `rec+4` (glyph stride) JP=0x0C=12 (full-width) vs EN=0x06=6 (half-width); `rec+6` both 12; `s58`
   JP=6 vs EN=3; atlas base P JP=0x087F7B24 vs EN=0x0880CEA0; glyph id `rec+0` JP=0x0091 vs
   EN=0x0083. The `rec+4`/`s58` divergence is the **expected** JP-full-width vs EN-half-width
   geometry, not a defect. Pass 197 closes the data question on-screen: the pill's carrier art
   (0x0880C57C) is clean and the queue is already narrow (stride 7), and the dialog-surface encoding
   fix renders clean half-width Ws while **the pill bars persist** - so the residual bars are the
   stager-chain band geometry at `pc=0x08042C0A`, not EN input bytes. **Verdict: not patched.** A
   pure gfx data patch cannot repair band geometry; the inputs are clean, and the geometry lives in
   the stager path that Gates 1-2 characterize.
## Evidence table
| gate | measurement | result | probe |
|---|---|---|---|
| 1 census | composite stores at pc=08042C0A | 36 (not 27); 24 initial + 12 re-staging | `work/p192/jp2_glyphsrc.log` |
| 1 replay | mb=sl, gate_old=False | 36/36, bad [] | `tools/sim_chain.py work/p192/jp2_glyphsrc.log` |
| 2 entry | hooked vs nocave stager entries | 1 vs 21; first entry byte-identical | pass-194 ROMs, `route_type_idle.txt` |
| 2 hook | capstone bl at c06 | `bl 0x08FF2774` (target correct) | `work/p194/stub1.gba` |
| 2 isolate | transparent / stub1_nobl | passthrough collapses; bl-revert restores | p195 build bytes @0xFF2774 |
| 3 diff | rec+4 / s58 JP vs EN | 12/6 vs 6/3 = expected geometry | p192 jp2/en glyphsrc logs |
| 3 verdict | carrier + queue (pass 197) | clean art, narrow queue, bars persist | pass 197 evidence table |
## Notes for the coordinator
- This slot's uncommitted edits (commit glob): `tools/sim_chain.py`, `tools/glyphsrc.py`,
  `tests/test_wp_harness.py`, this entry, and the status line. `docs/text-index.tsv` and
  `tools/shared` carry other slots' edits and are excluded.
- No `patches/*.tsv` stage row changed; no commit-point ping needed.
- The pass-194 cave draft (`work/p194/drafts/`) stays quarantined: the hook mechanism it depends on
  is falsified, so it cannot be proven on-screen.
- Defect-2 status: the dialog surface is fixed (pass 197). The pill surface needs the stager-chain
  band geometry; the data-defect path is closed and the bl hook as designed is dead. A replacement
  hook must preserve lr and the native store pair's timing (or insert elsewhere), and must reproduce
  the Gate-1 additive model exactly.
## Next
The pill geometry lever is now characterized but not repairable by the falsified hook: the corrected
census + pinned additive rule (Gate 1) are the spec any replacement stager patch must reproduce, and
Gate 2 names the failure mode (lr clobber / removed store pair) a detour must avoid. Gate 3 closes
the data-defect hypothesis. The remaining work is a hook-free or lr-preserving geometry fix at the
stager, which is outside this slot's gates.
Entry: this file.