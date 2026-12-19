## Pass 198 (2026-12-19): the shipped bars are the narrow band geometry of the 08042c06 stager - rec-8 is a valid W-cell boundary - and the wrong constant stays unattributed so the stop clause reports

## What this pass was
Defect-2 pill-geometry slot (work/p198/). Two jobs: (1) attribute the writer of the shipped pill
bars on the EN build with probe evidence; (2) fix it per the gate-1 additive model at the 6 px /
4-slot band geometry the pill drawer consumes. Step 1 landed fully. Step 2 stopped under the
stop clause: the wrong bytes are named and the fix shape is pinned, but the rec+8 write site on
the running kind-1 leg is not attributable with probe evidence in this slot, and permuting
geometry hypotheses past it is exactly what the clause forbids. No patch, no TSV row, no build;
probes only (scratch copies + glyphsrc logs under work/p198/).

## What was established
1. **The writer is attributed: the stager composite store pair, with the full constant chain decoded.**
Store pc 0x08042C06 (trace 0x08042C0A), callers 0x08042A45 (initial 24) / 0x08041CF3 (same-frame
re-staging 12) = gate-1's 36 stores. Per-store constants from disasm + the EN glyphsrc log:
window = P + s58*(r6 - s54 + s64) + rnd(r9/2) - 4 at 0x42B4E-0x42B6A with s58=3, s54=1, s64=0
(= P + 3*(r6-1) - 2); pack = (le32>>4) | (b4<<28); maskA index s44=3 (table 0x08689D68,
maskA[3] = 0xFFFFF000 cuts k0-k2); tone table 0x08689DA8 adds 6 to nibbles 3-7; store is
additive old+w (0x42C00-0x42C06) = gate-1's rule is present in the shipped code. Band =
0x020329B8 + slot*64, 4 B row pitch, r12 advance at 0x42BD8/0x42C08.
2. **The drawer consumes the band verbatim and the screen bars ARE the band nibbles.** DMA3 copy
0x72E4-0x7346 reads the band rows as staged (drawer probe: [sp+58] = band). EN slot-0 band words
0x90089000 / 0x98989000 = ink at cols 3-4 + 6-7 (two 2 px strokes) and cols 3-7, stacked across
rows with no row-to-row shape change = the vertical bars on screen (pill_zoom_f1700.png). JP words
0x79007900 = ink cols 2-3 + 6-7: JP stages its own wide art cleanly from the same window form.
3. **The wrong bytes: the pill record's rec+8 art base is stale/mis-based.** EN log line 21:
rec=03007DAC P=u32[rec+8]=0880D1B8 with rec+4 stride=3; line 22 dumps D1B8:
23 00 23 23 00 23 23 00 23 23 23 23 23 23 23 23. Back-solving the window from the band words:
row-1 needs art bytes [23,30,2x] at P+0..P+2 and row-4 needs [23,32,3x] at P+9..P+11; no 3 B/row
or 6 B/row cell alignment at D1B8 produces those triples (the dump is not a clean glyph cell at
either stride). Correction (re-run, same slot): rec+8 = 0x0880C57C + 36x0x57 is exactly the W-cell
boundary and its bytes match the patched clean W (gfx_nameatlas_w.tsv) - rec+8 IS a valid cell;
whether W is the right character hinges on the typed char's code, which stays unattributed. The
bars are the stager's narrow band geometry: the EN band decodes as a tone-9 column running down
consecutive rows (wram_en1700.bin @ 0x020329B8, rows 0x24-0x38, col 2 all 9) where JP stages
varied glyph strokes from the same window form. So the kind-1 leg's e11 queue cave
(0x43254, pass 154) remaps code16 0x8276->0x0057 and re-lays X but leaves rec+8 stale, and e15's
cave (0x81BD850) re-bases the narrow carrier correctly but hooks 0x405C2, off the pill's running
path (kind-1 leg 0x43252 -> producer 0x40DF0) - consistent with the bars persisting on the
shipped build WITH e15 in place.
4. **Stop clause.** The writer and its wrong bytes are attributed (items 1-3), but the rec+8
write site on the running kind-1 leg (producer tail 0x40F60-0x40FB8 / e11 cave extension point)
and the correct per-code narrow base source are NOT attributable with probe evidence in this
slot, and every remaining geometry variant (phase-0 vs phase-3 window, e15 row layout, drawer
consumption column) is a live hypothesis that cannot be ranked without that write site. Per the
stop clause: report, do not permute. No patch landed; the dialog surface (pass 197), queue codes,
13-byte save write and SRAM units are untouched by this slot (no writes outside docs/).

## Next
The fix spec is pinned even though the landing site is not: (a) disasm producer tail
0x40F60-0x40FB8 plus the e11 cave image to find where rec+8 is written on the kind-1 leg;
(b) re-base rec+8 to the narrow carrier base for the remapped code (per-code narrow table, or
carrier resolve 0x0800A094 param 5 as e15 does) at record build time - not at the stager, whose
gate-1 additive chain is correct as shipped; (c) scratch proof = cold-boot name-entry route shots
per step + vision read of every shot (pill at f1220/f1300/f1500/f1700); (d) tests pinning the
gate-1 additive model (36 stores, maskB index = sl, new = old + w) against the re-based geometry.
If (a) finds the write site is a table entry rather than computed, the data-stage TSV route
applies and needs the coordinator build gate (ping "commit point") before commit.

## Follow-up corrections (same slot, later in-session)
1. **e15 is NOT shipped.** The item-3 / handoff premise "bars persist WITH e15 in place" is wrong:
patches/code_pillnarrow.tsv is comment-only ("reverted by pass 183... no code rows ship") and the
shipped 0x405C2 holds the original narrow-path bytes (06 20 b0 80 = movs r0,#6), not the bl-hook.
e15 never entered the shipped build, so it cannot fix the pill; the bars persist purely from the
rec+8 defect in the running index-7 path, independent of e15.
2. **The producer tail is NOT the rec+8 write site.** work/p198/producer_disasm.txt (producer
family 0x40DF0-0x40FB8, 215 instr) is a text-layout routine - string walk over r7, char-class
check via bl 0x43280, X-position strb writes - with no rec+8 word store anywhere in the range.
Next (a)'s "producer tail 0x40F60-0x40FB8" candidate is ruled out; the rec+8 write site is in the
e11 cave image or a record-builder outside this range. The stop-clause conclusion is unchanged
(write site still unattributed); (a)'s search space narrows to the e11 cave / record builder.
3. **The rec+8 write site is attributed and the rec+8 VALUE is correct - Next (b)'s "re-base rec+8"
is falsified; the wrong constant is the stager's window/pack geometry.** The record-builder on the
running pill path is func `0x08040CBC`; its narrow leg (`code <= 0xFF`, branch at `0x40D48`)
computes `rec+8 = carrier_resolve(u32[r6+4]=5) + u16[r6+0x12](=36) * code` and stores it at
`0x08040D60`. Probe: `work/p198/rec8_only.log` HIT 4101 (line 111555), f=1167, post-store
pc=08040D64, `addr=03007DB4` (= rec `03007DAC` + 8), `new=0880D1B8`. That value is
`0x0880C57C + 36*0x57` - exactly the `gfx_nameatlas_w.tsv` W-cell boundary (patch file offset
8442296 = `0x80D1B8`), and the shipped bytes at `0x0880D1B8` are byte-identical to the patch's NEW
image, so the record-builder lands the clean patched W for the narrow code `0x57` the queue
carries (the e11 cave's 0x8276->0x0057 remap feeds it). This completes item 2's narrowed search
(the write site is the record builder, not the e11 cave) and rules out Next (b): rec+8 is not stale
for the narrow code, so there is nothing to re-base. The stager reads the correct rec+8 (glyphsrc
HIT 1 `P=0880D1B8`) yet lands item 2's band nibbles, so the bars are produced by the stager's
narrow band window/pack geometry mis-reading the correct art base (the `3 B/row` 2bpp window read
+ `(le32>>4)|(b4<<28)` pack staged into the band the drawer consumes as `4bpp 8x16` sprite rows at
6 px OAM pitch, passes 174/178) - not by an art-base defect. The e15 printer-hook route is already
rejected in the archive (dialog regression; "row 1 fixes nothing the base narrow path does not
already do"), and gate 3 closes a pure gfx data patch; the stager geometry wrong constant stays
unattributed, so the stop clause stands.

Entry: this file.