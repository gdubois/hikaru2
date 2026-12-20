## Pass 200 (2026-12-20): the clean narrow pack computes the right word at runtime yet every in-place rewrite of the store-pair region collapses the composite stores, extending Gate-2, so the fix stays blocked under the stop clause

## What this pass was
The defect-2 fix slot (PillGeometry, work/p198/). Attribution was already landed (pass 198,
commit b0c3ded): the shipped bars are the 0x08042C06 stager's narrow leg staging a mis-based
window - a 5-byte contiguous read starting at row_start-2 plus a >>4 shift-pack - against the
clean 3 B/row 6x12 carrier art; rec+8 is a valid W-cell boundary and is NOT the defect. This
slot implemented the pass-198 fix design (in-place narrow-branch instruction rewrite: clean
3-byte pack at row_start, s44/sl/r8 zeroing so maskA/maskB/tone co-adjust) with capstone-verified
encodings, on scratch copies under work/p198/, and proved the landing with the pinned band
geometry plus cold-boot route runs.

## What was established
1. **The clean pack instructions execute exactly as decoded, and the right word value appears
   in r2 at runtime.** On scratch_bis_B (pack-region rewrite only, sites B of probe_land.py),
   glyphsrc at f=1167 shows r3=0x0880D1B6 (= P-2, the row-0 window) and r2=0x00230023 = the
   clean 3-byte le24 pack of W row 0 (23 00 23). The encoding search (brute-force over halfword
   pairs verified against capstone) produced valid ARMv4T Thumb; the runtime confirms it.
2. **Yet the composite stores collapse to zero writes after any code edit in this region.** The
   band 0x020329B8 + slot*64 is zero in all four slots at f=1170, 1200, 1400 and 1700 on
   scratch_bis_B (mgba_run --ramdump; runs complete 1710 frames), while the shipped build on the
   same route writes the bar words at the same frames (pass 198 logs; wram_shipped1700). A write
   watchpoint sweep over the band after the patch sees no write hits at all - only the old-value
   read at pc 0x42B4E (0x42B4A `ldr r0,[r0]` / 0x42B4C `str r0,[sp,#0x5c]` loads the additive
   old base). The store pair at 0x42C06/0x42C0A never lands a nonzero word.
3. **The collapse is not caused by the s44/sl/r8 zeroing sites.** The bisect (tools/pill_site_bisect.py)
   ran B alone (pack rewrite only), A+B, A+B+C, A+B+C+D: all four collapse identically to zero
   band stores. The trigger is the pack-region code edit itself, i.e. *any* in-place rewrite of the
   narrow-leg/store-pair region collapses the composite stager - the same collapse pass 195's
   Gate-2 observed from a transparent bl passthrough, now reproduced without any hook and without
   an lr clobber. The region is code-fragile; both the hook design and the in-place instruction
   rewrite are dead ends.
4. **The remaining data-only levers are unreachable from this surface.** The window offset's only
   runtime knobs are code immediates in the fragile region (the -4 at 0x42B6A, the sb/2 rounding
   at 0x42B60-66) or the caller-supplied sb (r9, an argument of the 21 caller-level re-invocations)
   or the record's rec+8 art base (shared with the dialog surface that pass 197 fixed and must
   stay clean). None of these can move the window +2 px without either touching the fragile
   region or crossing onto the fixed dialog surface.

## Attribution (unchanged, restated for the record)
Writer: the 0x08042C06 stager narrow leg (window 0x42B4E-0x42B6A, pack 0x42B98-0x42BB2, additive
store 0x42C02/0x42C06). Wrong constant: the window base (row_start-2, 5-byte contiguous read) and
the >>4/<<28 shift-pack that mixes the previous row's tail bytes into n3-n7 for a 3 B/row clean
art - the bars. rec+8 write site (record-builder 0x404CBC @ 0x40D60) remains a valid W-cell
boundary (pass-198 correction d8cc068).

## Why the stop clause fires
The fix requires moving the narrow-leg geometry +2 px without editing the store-pair region's
code (Gate-2 + item 3 above) and without crossing surfaces (item 4). No probe-attributable
writer exists for such a constant inside this slot's reach. Per the assignment's stop clause
("if the shipped bars' writer bytes cannot be attributed with probe evidence, STOP and report;
do not permute hypotheses") the attribution stands and the fix is reported blocked rather than
guessed. Scratch artifacts: work/p198/scratch_bis_{B,AB,ABC,ABCD}.gba, wB{1170,1200,1400,1700}.bin,
shots_bisB/, shots_land/. Analysis code landed as tools/pill_landing_probe.py and
tools/pill_site_bisect.py.

## Next
A future slot needs one of: (a) a writer for the sb/window-offset data that the 21 callers read
but that does not live in the fragile region (re-derive the caller contract at the producer/
queue side, e.g. a record field the stager copies into sb); (b) a way to make the stager region
non-fragile (identify what re-validates or re-copies it - open); or (c) acceptance that the pill
surface stays in defect-2 geometry-state while the dialog surface (pass 197) stays fixed.
Tests: tests/test_pill_stager_geometry.py now pins gate-1's additive rule (new = old + w,
old=0, tone k=0..7, n6-n7 zero) against the clean 6 px words and pins their divergence from the
shipped bars.

## Continuation (2026-12-20, post-commit 51148bc): store-pc probe line, leg-gate collapse, broken instruments, and the caller contract
1. **The shipped bar word is attributed to the store by a probe line, not inference.**
   `glyphsrc --range 0x020329B8:0x140:4 --type rw --r3dump 8 --slots 44,4C` on shipped
   (work/p205/r3dump_contrast.log): HIT f=1167 pc=08042C0A addr=020329DC old=00000000
   new=90089000, r0=90089000, r2=020329DC, [sp+44]=3, sl=7; the 40-frame pc table shows 60
   store hits at 08042C0A and ZERO hits at 0x81BD850 - e15's cave is not on the pill path, the
   bars are the 0x42C06 stager. The additive source decodes at 0x42C00-0x42C06:
   `ldr r1,[sp,#0x5c]` / `adds r0,r1,r2` / `mov r2,ip` / `str r0,[r2]`.
2. **The collapse family extends to leg selection (a value-only edit).** F4 scratch = shipped
   with the leg-gate `beq` at 0x42B70 nopped (2 bytes, forcing the wide leg, no register-usage
   change): the un-instrumented ramdump band at f1200 is all zero (vs shipped's 21 composite
   words) and the f1700 shot shows an empty pill on an intact keyboard screen (no route desync).
   With B (pack rewrite) and F2 (verbatim pack, >>4+b4 nopped) that is three value-level edits
   inside 0x42B70-0x42BB3, all collapsing the composite stores.
3. **The collapsed composite lands nowhere in EWRAM.** Full-dump diff f2_wram1200 vs s1200:
   only 3 unrelated words differ (02020048/02020050/0202C2CC); the 21 band words are zero on
   F2 and nonzero on shipped. The store is not writing to a relocated address - it never
   executes past the first row pass (head-read hits 1 vs shipped 60).
4. **The instruments needed to explain the collapse are broken on this build.** mgba_bp aborts
   (RC=134, twice); glyphsrc on edited builds reports ~317k bogus ROM-addr hits on the nop bytes
   (addr 08042BAC x317242, pc 08042BB0) that drown the pc table, and pc attribution is
   post-increment. The shipped run's table is clean (312 hits).
5. **Structural aliasing ruled out.** Zero data-word references into 0x08042B50-0x08042C1F
   anywhere in the ROM; no RAM-executed copy of the pack sequence (1a 78 58 78 00 02 02 43) in
   any EWRAM dump. The fragility is control-state, not a data alias.
6. **Caller contract decoded (the piece pass 195 reserved).** Caller function 0x42944: the
   per-cell loop 0x42A18-0x42A6E gates on `ldrh [r5] == 0` (bne skips done cells), calls the
   stager via `bl 0x42CB4` (stub; lr=0x42A45 at every store hit), and writes the stager's u16
   return back to [r5] as a done-mark (`strh r0,[r5]`, 0x42A48). The stager row loop
   0x42B48-0x42C0E is bounded by [sp+0x4c]; the additive old base is [sp+0x5c]. The 21-entry
   re-invocation family is this cell loop; the suppression trigger under a value edit stays
   unattributed with working instruments - the stop clause stands.
Tests: tests/test_pill_stager_geometry.py adds the caller/store contract pin (cell gate bne at
0x42A38, stub bl at 0x42A40, done-mark strh at 0x42A48, leg gate beq at 0x42B70, additive old
base ldr [sp+0x5c] at 0x42C00, store str at 0x42C06, row bound ldr [sp+0x4c] at 0x42C0A +
cmp/ble at 0x42C0C/0x42C0E).
Entry: this file.