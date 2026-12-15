## Pass 140 (2026-12-15): run 13 verdict - the producer-queue remap site is invalid on three grounds; run 14 dispatched bounded

Run 13 attempted the pass-139 re-site: make the producer-queue trampoline
side-effect-free and correct (the run-11bis no-op control showed a THIRD
name-entry state, and the full-remap scratch showed a BLANK pill). Verdict:
PROOF NOT MET - the producer-queue remap site is INVALID on three independent
grounds; reported as a blocker rather than fabricating a proof. Run 14
dispatched BOUNDED on runtime watchpoint evidence (this entry + §9 addendum
12 + the status bullet land those findings; the watchpoint work is run 14's).

### Run-13 RE facts (disasm of the producer / driver / render, this run)

- **Producer 0x40DF0**: r8 = record, r7 = text pointer. Gate: bit0 of
  `[record+0xF4]` must be set (the "dirty" byte) or the producer returns
  without filling. Epilogue **0x40FFE stores the glyph count as u32 at
  `[record+0]`** and **sets bit2 of `[record+0xF4]` (dirty)**; the queue
  entries are written via a **moving pointer r10 advancing +4/glyph**.
- **Pipeline driver 0x42E60**: gates each stage on **bit0 of a byte at
  `[r4+8]`**, loads the record from **`[r4+4]`**, and dispatches measure
  **0x40CBC** / render **0x41100** / etc. There IS a per-object gate byte,
  but it is generic (all type-1 objects), not name-specific.
- **Render fn 0x41100**: r6 = record (from r0), **jump-table dispatch on
  `[r6+0]` (modes 0-4)**. The code16 render loop reads count/queue at
  offsets that do NOT match the producer's `[record+0]` / queue-at-r10
  layout: **measure reads `record+4` while render reads `record+0xC`**,
  confirming the offset mismatch already noted in pass-139.
- **Pill caller 0x48E4 is a STATIC blit wrapper** (stride-28 geometry table
  via 0x79618 -> blit 0x726C), **not the dynamic text path**. The name text
  flows through the generic producer, so there is no name-specific
  caller-side copy to hook without RE of the scene object setup.

### The three invalidity grounds (verdict basis)

1. **Generic, not name-specific**: the producer/dispatch is shared by all
   type-1 objects; the only gates (`[r4+8]` bit0, `[record+0xF4]` bit0) are
   per-object-type, not name-scoped. The pill caller 0x48E4 is a static blit
   wrapper, not the text path - there is no name-specific caller-side copy
   to remap without further scene-object RE.
2. **Read-only perturbation**: even a zeroed-table (no-op) trampoline changes
   the name-entry UI to a third state (no committed Name bar + empty top
   pill) vs unpatched - site fragility; prime suspect the unverified
   `[record+0]` queue-count walk.
3. **Queue-offset mismatch**: the producer stores the count u32 at
   `[record+0]` and writes the queue via moving r10; measure reads
   `record+4` while render reads `record+0xC`. The remap at `record+4` may
   never reach the render's queue.

### Candidate fix landed with this entry (unverified)

tools/name_remap_patch.py gains a cnt==0 guard in the trampoline walk
(`cmp r5,#0; beq .Lpop`, Thumb-1, ARMv4T-safe): run 13's disasm reading is
that the producer writes `record+0 = 0` when it fills no entries (empty /
committed buffer) and still returns 1, so the old do-while (`subs r5,#1` /
`bne`) underflowed 0 -> 0xFFFFFFFF and walked ~4G entries past the queue -
reading (no-op control) or writing remapped codes (patched) far out of
bounds. That walk overrun is the run-13 hypothesis for BOTH the no-op scene
break and the blank pill. NOT yet verified against runtime: run 14 STEP 1
arms WRITE watchpoints on the record region to settle (a) where the
producer's r10 queue actually starts and what count the consumer loop uses
(resolve `record+4` vs `record+0xC` - if an intermediate stage copies the
measure->render queue, the offset mismatch is benign), (b) the exact side
effect that flips the no-op control to the third state, (c) whether
`[record+0]` is the count the trampoline's walk should use. Regression gate
before proceeding: the no-op control MUST return to the unpatched state
(wide pill + Name bar). The trampoline bytes change with the guard; the
final patch rows are reissued in this entry's successor once STEP 2 settles
the trampoline (pass-139 rows carry the pre-guard trampoline).

### Run-14 dispatch (bounded, per coordinator)

STEP 0 land these findings (this commit). STEP 1 runtime evidence ONLY
(no open-ended static RE): mGBA WRITE watchpoints on the patched scratch
during a name press - queue truth, no-op root cause, `[record+0]` count
semantics. STEP 2 fix to the evidence (count/queue/register save-restore,
or remap at the queue the render actually reads); no-op regression gate.
STEP 3 the blank: write-watchpoints composite 0x41C60 / art-writer 0x42C0A
narrow branch / advance 0x43280 on the fixed scratch. STEP 4 full proof set
(6-char LATIN narrow + no clip through confirm -> save -> reload -> rank
record; KANA wide residual; typing-field consistency; runtime safety of the
value-conditional leg). HALT CONDITION (hard): if after STEP 1's watchpoint
evidence the site still cannot be made side-effect-free and correct, STOP
and document the blocker with the watchpoint logs - no scene-object RE; the
re-site / new narrow art / accept-wide fork goes to the user.

### Patch rows

Unchanged from pass-139 except the trampoline's 4-byte cnt==0 guard
(see above); final rows reissued after run-14 STEP 2. No patches/ or stage
TSV written; build.py / build/ / qa_shots.py never run.