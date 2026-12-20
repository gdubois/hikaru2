## Pass 206 (2026-12-20): the measured window law is deterministic at slope 3, yet the art-side inverse encoding is algebraically unsolvable under the straddle coupling, and the cave-2 lever is ruled out on the pill record, so the stop clause fires
## What this pass was
The defect-2 fix slot (PillGeometry, work/p198/ + work/p205/). Main opened ONE new route class
after every code-side route died with evidence: art-side inverse encoding. The mandate: (1) measure
the window input pattern on shipped EN and test determinism/periodicity in row index; (2) inverse-solve
the shipped pack+maskA+maskB+tone nibble map over the 5 bytes each window reads so every landed word
equals the gate-1 clean toned target, solving the straddle-coupled linear system exactly; (3) implement
data-side (inverse-encoded region in free space + size-preserving art-base repoint, no stager-region
edits); (4) prove on scratch; (5) if step 1 falsifies, rule the cave-2 precedent formally; (6) if both
falsify, stop and report. No patches/*.tsv row changed; no build; scratch probes under work/p205/.
## What was established
1. **The window law is deterministic and periodic: slope exactly 3, constant c per pass.**
`tools/glyphsrc.py --route tools/routes/name_entry_type.txt --frames 1200 --from 1160
--range 0x020329B8:0x140:4 --type rw --slots 2C,44,4C,50,54,58,64 --src --pc-only 08042C0A`
on shipped EN captured 60 composite stores (work/p205/win_table.log). The composite-writer source
window satisfies `src - P = 3*r6 + c` within every glyph pass with zero slope violations
(tools/pill_inverse_proof.py parses the log): P = u32[rec+8] = 0x0880D1B8, rec = 0x03007DAC;
passes measured: (r4=8, words 8-15) c=-8, (r4=1, words 16-23) c=-4, (r4=8, words 24-31) c=+16,
(r4=1, words 32-39) c=+20, plus re-staging passes (r4=8, words 16-23) c=-7 and (r4=8, words 32-39)
c=+17 at f=1185. c is stable across frames for the same (r4, word-range) pass. The producers are
the sb chain at 0x42B34-0x42B40 (`sb = ((r4-[sp+0x2c])+1)*8 - [sp+0x50]`) and the row term
`(r6-[sp+0x54]+[sp+0x64])*[sp+0x58]` with [sp+0x58]=3 at 0x42B50-0x42B68; the window is
`r1 - 4` at 0x42B6A. Deterministic => step 2 proceeds.
2. **The inverse solve is algebraically unsolvable, not merely unsearched.** Under the measured
law consecutive row windows straddle by 2 bytes (5-byte read at stride 3). The shipped map
(`le32>>4 | b4<<28`, maskA[3]=0xFFFFF000 clearing n0-n2, tone +6 on nonzero n3-n7, all capstone-pinned
in tests/test_pill_stager_geometry.py) inverts nibble-wise per row: b0 high = px0+6, b1 = (px2+6)<<4 |
(px1+6), b2 = px4<<4 | px3, b3 = px5 (high nibble pinned 0 by clean n6=0), b4 low pinned 0 (clean
n7=0). The straddled byte at window+3 is therefore b3 of row r (value <= 3, high nibble 0) AND b0 of
row r+1 (high nibble px0(r+1)+6 >= 6 whenever px0 has ink); the byte at window+4 is b4 of row r (low
nibble 0) AND b1 of row r+1 (low nibble px1(r+1)+6). Both pairs are disjoint for the W glyph rows
0-10 (7 conflicts; tools/pill_inverse_proof.py prints them: rows 0/1..4/5 at window+3, 5/6.. at
window+4). No choice of region bytes - padding included - can satisfy two consecutive inked rows,
so no inverse-encoded art region exists. The art-side route is falsified by proof.
3. **The cave-2 lever is ruled out on the pill record with evidence.** The lever (cave 0x08FFFE38,
hook bl at 0x08040AA0; disasm from patches/code_namepitch.tsv: `push {r4-r7}` / `mov r1,r6` / table
walk / on hit `ldrh r2,[r5,#2]` + `strh r2,[r1]` at 0x08FFFE5A-0x08FFFE5C / halving `lsrs r3,r0,#0x1f`
+ `asrs r0,r0,#1` at 0x08FFFE5E-0x08FFFE62) rewrites ONLY the record's code16 encoding on a table
hit. It never touches the stager window offset, the pack shift, maskA, or the tone loop. The dialog
name stages clean (pass 197) because its wide record hits the table and the consumer takes the narrow
leg at the halved pitch; the pill's records are already narrow (the pass-197 TSV note: queue 0x2FFB8
untouched, no table hit, X re-laid by the e11 queue cave), so the lever never fires on the pill path
- and even if it did, the measured defect is geometry (src-P = 3*r6+c window + >>4 pack landing ink
at n3-n7), which an encoding lever cannot move to n0-n5. Not applicable.
4. **Stop clause fires (Main item 6).** Route class falsified twice over: the inverse encoding is
unsolvable (item 2) and the cave-2 precedent does not apply (item 3). No data-side implementation was
attempted (Main item 3 requires the solve to exist first). The branch (further RE vs documented-defect
release vs printer re-route) is Main's to bring to the user; no route 3 opened unilaterally.
## What was measured for the record
- Window-offset table (row -> c) per pass, from 60 shipped stores: work/p205/win_table.log; parsed
  by tools/pill_inverse_proof.py (slope-3 violations: 0).
- Cave-2 lever disasm cited by address above; applicability ruling rests on the lever's instruction
  set (encoding-only) plus the pass-197 TSV note (pill records already narrow, no table hit).
## Tests
tests/test_pill_stager_geometry.py adds test_pass206_art_side_inverse_is_unsolvable_under_the_straddle_coupling:
pins the per-row nibble inversion self-consistency (pinned zero nibbles at (3,1)/(4,0), toned
inversion b3 low = t5-6) and the disjoint straddle for W rows 0-5 pairs (7 passed).
## Next
Main brings the branch to the user per item 6. If the user picks further RE: the un-falsified levers
are (a) a caller-level re-invocation that re-runs the stager at a corrected window base (gate-2
contract: preserve lr + native store pair + 21-entry family), (b) a printer re-route to the body
printer's 6 px geometry (pass 196 option 2), or (c) accepting the bars as a documented defect with
the pinned model as the spec record.
Entry: this file.