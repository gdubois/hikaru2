## Pass 179 (2026-12-19): record-gated-hook-timebox-stalled-alnum-bars-are-pre-existing-on-nohook
## Timebox scope
Record-gated hook for the confirm-dialog stall (gate at the 0x405C2 hook on the r6 record
range; alnum BAR as second target of the same mechanism), 2 variants max, then
stop-and-report. TSV stays at the pass-178 shape (commit ccdd491); this is a docs-only
evidence commit.
## Evidence A: the alnum BAR is pre-existing, not hook-caused
A/B on scratch at route `name_alnum_confirm` f1500 and f1700 (`work/qa/mgba/p179/`):
nohook scratch = p178 scratch with both hooks NOPed back to `0c20b080` / `0620b080`
(`work/gfx/p179/scratch_nohook.gba`). Vision-read zooms (`work/qa/mgba/p179/zoom/`):
the alnum pill carries the identical 7-bar stripe + cursor on BOTH builds at both
frames. The alnum bar surface therefore predates the pass-174 hook: an r6 range gate at
the hook can never close it, and per dispatch it gets its own staging-path pin
(lr capture at the hook during alnum typing) in a later slice, not a third mechanism
here. Cave: the f1700 crop (x0-240, y24-48) shows the input row, not the dialog bubble,
so this A/B says nothing about the dialog stall; the dialog stall remains hook-caused
per pass-175 (nohook f1700 shows dialog text, hooked empty) and open.
## Evidence B: the watchpoint pin produced incoherent data
`tools/ramwp.py --route name_alnum_confirm --frames 2000 --from 1500 --range
0x0201B700:0x100 --type write --max 10` on the hooked scratch reported 3,243,802 hits
in ~440 frames, all at pc 0x1BD888 (cave1 row loop) with addr 0x081BD884 (ROM space,
old 0000EA5F -> new 00000000) and an identical register snapshot (r6=0x007DAC, not a
record pointer). A store loop writing into ROM at ~7k hits/frame is not a coherent
program state; the range grammar (base:len with default step 0x200) or the mGBA
watchpoint mapping for EWRAM windows needs repair before r6 ranges can be captured.
The composer-leg control run (window 0x0202A900:0x200, route name_entry_type_late,
from f1000) hit 0 times, so the pill record is outside that window.
## Evidence C: the caller scan disagrees with the reference decoder
Scanning thumb bl encodings (11110/11111) for targets in 0x40500-0x40560 found call
sites 0x000399A8 / 0x00039AA4 / 0x00039FC2 (targets 0x40528 / 0x40540 / 0x40544), but
capstone disassembly of those same three addresses shows bl 0x3D528 / 0x3D540 /
0x3D544. One of the two decoders is wrong at those sites, so the fn's callers - and
with them the per-surface record pointers the gate would compare - are not identifiable
statically within the timebox.
## Decision
No variant was built. Pass 176 and 177 each lost a slot to a variant built on an
unverified model (register clobber; stager replay); a gate whose predicate (r6 range or
lr identity) cannot be pinned by coherent runtime evidence would be the same mistake
with a different costume. Unblocking requires: (1) a working watchpoint capture of
r6/lr at the hook per surface (repair ramwp range grammar or an instruction watchpoint),
(2) a resolved caller/record map for the fn at 0x40528, (3) a dialog-row crop for the
confirm bubble. With those, variant 1 (range gate: in-range restage, out-of-range
replay `0620 b080` + `b 0x405C6` preserving the original one-register clobber) is a
small build. Ink cap stays queued after this.
## Evidence D (post-179 live segment): the trampoline-marker capture also fails to fire
Three hook/trampoline iterations on the p178 scratch base (trampoline at 0x1BDB58,
marker stores of r6/lr into EWRAM windows 0x0203FFF0 and 0x0201C100, then bx cave1),
run over `name_entry_type_late` (f1399 dump) and `name_alnum_confirm` (f1999 dump):
no marker store ever observed on either leg.
- Encoding triangle does not close. The only empirically proven hook bytes are the
  shipped `7df145f9` (hw1 0xF17D, hw2 0xF945 -> cave1 0x1BD850, pass-174 vision proof).
  The ARM-rule field split for that pair needs hw2 0xFE45 (imm11 bit10 set); keystone
  emits 0xFAC9 for the same site targeting 0x1BDB58; the hand-rolled rule emits 0xFEC9.
  Shipped-vs-keystone is linear in imm11 (delta hw2 0x184 -> delta target 0x308 = 2x)
  but no bit-split rule reproduces the shipped pair, and neither keystone nor hand-rolled
  bytes produced a marker store under mGBA. capstone 6.0.0 cannot arbitrate: its thumb
  bl target print on the known-good shipped bytes is 0x81BD850 (true + 0x01000000).
- Watchpoint arbitration is unavailable: `ramwp --range 0x020329C0:160 --type write
  --from 700` on the p178 scratch (shipped hook) over the late route reports only the
  f777 stm zero-clear (pc 0xA4D4, lr 0x419F1/0x41AC3) - no cave1 row stores at the
  typing frames, which contradicts the pass-174/178 vision proof, so the range filter
  (already suspect per Evidence B) cannot adjudicate hook fire either.
Decision unchanged: the per-surface hook-fire predicate stays open; unblocking requires
an instruction-level capture (instruction watchpoint at 0x405C2/0x405A2 or an mGBA
gdb stub) or a repaired ramwp range mapping. Dialog stall and alnum bar stay open.

## Addendum (pass 181, 2026-12-19): Evidence A's "pre-existing" claim is WITHDRAWN
The nohook A/B behind Evidence A reverted BOTH TSV rows (config C: 0x405C2 prologue
restored AND cave2 hook removed), so the bars it saw on "nohook" were cave2-absent
bars, not a pre-existing stripe. The coordinator's decisive per-config experiment
(scratches work/gfx/p181/scratch_revert.gba = row 1 reverted + cave2 kept, and
scratch_textonly.gba = both rows reverted) gives the corrected per-row damage map:
- A row1+row2: dialog empty + commit stall; alnum BAR; demo narrow.
- B row2 only: dialog "Name:" with no name text + commit stall; alnum narrow; demo narrow.
- C neither: dialog wide name + commits; alnum BAR; demo BAR.
- D row1 only: dialog stall; alnum BAR; demo BAR.
So row 1 (the 0x405C2 narrow hook) is what turns alnum to BAR and stalls the dialog,
and row 2 (cave2) is what drops the dialog name text and stalls commit; the alnum BAR
is hook-configuration-dependent, not pre-existing. The slug above keeps the withdrawn
claim as history; this addendum is the live record.
