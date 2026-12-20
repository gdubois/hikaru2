## Pass 219 (2026-12-20): hooking the r12 computation upstream - STEP 1 gate passed, STEP 2 control isolation fails (r6 and r12 are coupled through [sp+0x48]) - terminal park
Slot: PillR12219 (task agent). No commits; no build/, qa_shots, or ROM writes.
Artifacts under `work/p219/` (ephemeral): builders, census/probe logs, shot dirs,
band dumps and decodes. This entry embeds the load-bearing facts because `work/`
does not survive.
## STEP 1 - mechanism gate at 0x08042B1E (mov r12, r0): PASSED
Hooked the single instruction `mov r12, r0` at 0x08042B1E with a legal 32-bit bl
to the proven near cave at 0x08098F4C (re-verified free/pad in shipped); cave
replays ONLY `mov r12, r0`, then `bx lr` (`work/p219/build_p219_passthrough.py`).
| Check | Result |
|---|---|
| Cave-bp at 0x08098F4C (name_entry_type, 1274 f) | hits >0, LR = site+1 on every sampled hit |
| Census: bp 0x08042B4E / 0x08042C0A | 720 hits = 360 + 360, identical to shipped |
| Shots f1220 / f1300 / f1500 / f1700 vs shipped | byte-identical |
The upstream r12 site is a viable hook site; sensitivity is ruled out.
## STEP 2 - control re-derivation: (a) NOT isolable, (b) extends count but not glyph data
(a) A/B destination by one word. The natural lever - decrementing the [sp,#0x48]
value loaded at 0x08042B18 before `lsls r1, r5, #2` / `mov r12, r0` and the
`adds r6, r5, #0` at 0x08042B20 - moves BOTH r12 (destination) AND r6 (source
row index) in lockstep, because both are initialized from the same load. Probe
evidence (`work/p219/probe_controls.py`, store words by tag): the A-only build
writes words 8-15 (was 9-15) and the B-only build words 16-23 (was 17-23) with
the loop bound untouched - but the band dump at f1700
(`work/p219/wram_fix_ab_f1700.bin` vs `wram_ship_f1700.bin`) is byte-identical
in rows 0x20-0x6F: the only change is a leading zero word at word 8. The
source-row pairing (dest word 9+k <-> source row 1+k) is already correct in
shipped; word 8 is genuinely blank. r12 cannot be shifted without moving the
source pairing, and the pairing is not the defect.
(b) C/D loop count. Extending the bound via [sp,#0x48] / [sp,#0x4c] writes
words 29-31 and 37-39 (was never written), with plausible continuation values
(e.g. word 37 `07 79 00 79`, word 38 `08 89 00 89`) - but the extended rows
draw from the same stripe-family source, so the glyphs stay white W-stripes.
Combined AB census is exactly 480/480 (360 + 30 A + 90 B), and every tile
writes 8 consecutive words (8-15, 16-23, 24-31, 32-39, 40-47, ...), yet the
pill-rect pixel diff vs shipped is only 51-111 px and vision reads of f1220/
f1300/f1500/f1700 still show the same W-bar glyphs, shifted left one word.
The defect is not word coverage: the glyph data the mask loop selects (r8 mask
table via the chain, pass 218) is stripe data regardless of coverage. Neither
control isolates, and correcting one moves the other.
## Verdict
Terminal park (hard stop: STEP 2 isolation failed with evidence; STEP 3 proof
gate - census 60/60, vision, dialog regression, save round trip - not run).
The upstream hook site is proven viable (STEP 1), but no correction built on
the r12/[sp+0x48] levers renders the typed name. No code/TSV change ships; the
ship gate stays red. The dialog surface stays fixed (pass 197). Next move is
the user's.
