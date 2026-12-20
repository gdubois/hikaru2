## Pass 207 (2026-12-20): the pill bars' writer is attributed and e15 is ruled out of the running path with three fresh probes, yet every fix lever stays blocked and the printer reroute head-start map is handed on
## What this pass was
The defect-2 pill geometry slot (PillGeometry, work/p207/). Mandate order: (1) attribute the shipped
bars' writer on the shipped EN build with probes on scratch copies; (2) fix with gate 1's additive
rule as spec, preferring in-place constant patches (no bl hook at a store-pair site); (3) printer
reroute RE slot only if (1) confirms e15 is not the bars' writer; (4) on-screen vision proof,
tests, slot-end docs. Probes ran against work/p207/ref.gba (build ROM copy) and work/p207/e15.gba
(e15 hook+cave applied), routes name_entry_type (f1274) and name_commit6 (f1702), grabs at
f1200/f1300/f1500/f1700.
## What was established
1. **Step 1 attribution stands, and e15 is dead on the running pill path with three fresh probes.**
The bars' writer is the stager narrow branch at 0x08042B98-0x08042BB3 feeding the composite store
pair at 0x08042C0A (handoff: commit b0c33ed, gate-1 census). Fresh evidence against e15 (cave
0x081BD850 restage hooked at 0x405C2): (a) the pill band at 0x020329B8+slot*64 is BYTE-IDENTICAL
between ref and e15 at f1200 and f1500 on both routes (tools/bars_metric.py slot tables match word
for word); (b) a band watchpoint run on e15 (range 0x020329B8:0x140:4, rw, f1100-1274, max 400)
shows zero hits with pc inside the cave - the pc histogram is 0x08007330/0x08042B4E/0x08042C0A/
0x0800A4D4/0x0000001C only; (c) the only ref-vs-e15 divergence on the commit route is at f1700
(ref band empty = committed; e15 band still holds the bars) = the late dialog-stall signature of
pass 181 config D, a regression, not a repair. The step-2 dialog matrix precondition ("e15
repairs") is false; the matrix was skipped.
2. **The drawer row loop is decoded: single DMA3 per draw, and the band pointer is per-object data.**
Wrapper 0x080448E4 (bl callers 0x0018C4 and 0x00486A) loads scene-object fields +0x16/+0x18/+0x1A/
+0x1E from the 0x0201C7A0+idx*0x1C table and calls drawer 0x0800726C at 0x004918 (the 0x7256 entry
is reached from the 0x69EA/0x69FC dispatch). Drawer row loop 0x080072E4-0x0800734A programs one
DMA3: SAD = B + row<<12 with B = the object's +0x1E field (saved at 0x7294), DAD = 0x60000000 +
(arg1+arg3)<<6 + row<<12, CNT = (r10>>1) | 0x80000000 with r10 set on the last row from r8 =
r9*64 (r9 = object +0x16); the 0x7330 band hits are the CPU busy-poll word reads while the DMA
controller drains. No pointer table or direct bl references 0x726C or printer-main 0x08040DF0
anywhere in 0..4MB: both are indirect-dispatch entries.
3. **The stager narrow pack is decoded at instruction level.** At 0x08042B98 (gate [sp+0x60]==0)
the window is r3 = slice + stride*(...) + (x>>1) - 4 (subs at 0x42B6A, shared with the wide
branch); the narrow read composes a 5-byte window as (word4 >> 4) | (byte4 << 28): byte0's low
nibble - px0 in the low-nibble-left 3 B/row carrier art - is dropped and the ink lands at n3-n7,
exactly the shipped bar signature (0x90089000-family rows). The clean 6 px target is ink at
n0-n5 with n6/n7 zero pad.
4. **The in-place rewrite of the narrow branch is re-confirmed dead (gate-2 extension).** Sweep
harness tools/pill_narrow_probe.py patches the 28-byte region 0x08042B98-0x08042BB3 on a scratch
copy (window base x pack combos, shared additive tail at 0x42BB4 untouched). Combos A/B (24-bit
pack, base 0 / base -4) render an EMPTY pill and an EMPTY band at f1200: every in-place rewrite of
the region collapses the composite stores, reproducing pass 200's finding on a new patch shape.
The region stays untouchable; pass 206's straddle-coupling block on inverse-encoded art stands.
5. **Printer reroute head-start map (step 3 RE, opened but not closed).** Queue 0x0202FFB8 on the
pill screen is consumed only by the producer family (pc 0x08040D12/0x08040D5E/0x08040FB8 at
f1240-1274); the dialog name is NOT a queue consumer at draw time (zero queue hits f1560-1700 on
the commit route), so the clean dialog draw is a separate routine, not the queue printer. The
per-surface callers into the printer core window are 0x0014FB38, 0x00150084, 0x0024B92C,
0x0024D30A, 0x0024D714, 0x0024DE68, 0x0024E00A (tools/blscan_printer.py); the pill surface handler
is not yet pinned among them. Next probes, in order: disasm layout routine 0x08040744 (kind 0/2/3
leg per pass 196) for a callable (string, x, y) draw signature; heads at 0x0018A0 and 0x004840 to
identify which wrapper caller drives the name pill object; then the drawer-call-site redirect cave.
## Blocked levers, with refs
e15 restage (this pass item 1); in-place stager constant/window rewrite (item 4, pass 200);
inverse-encoded carrier art (pass 206); wide-branch repoint for ASCII (pass 178: no wide carrier
for fullwidth Latin, and the gate flip plus record-builder stride patch is an unbudgeted RE chain);
data repaint of the carrier (gate 3, pass 195); bl hook at the store-pair site (gate 2, pass 195:
lr clobber + store-pair removal); cave-2 on the pill record (pass 206). The printer reroute (item
5) is the only live lever and needs a full RE slot: surface-handler pin, draw signature, coordinate
source, cave, and the vision-grade proof gate.
## Notes for the coordinator
- No patches/*.tsv row changed this pass; no commit-point ping was due.
- Commit glob: docs/passes/pass-207-*.md, docs/status.md, tools/pill_narrow_probe.py,
  tools/bars_metric.py (the discriminator metric, new this pass).
- Scratch artifacts stay under work/p207/ (ref/e15/swA/swB grabs, bandpc and mailbox logs).
Entry: this file.
