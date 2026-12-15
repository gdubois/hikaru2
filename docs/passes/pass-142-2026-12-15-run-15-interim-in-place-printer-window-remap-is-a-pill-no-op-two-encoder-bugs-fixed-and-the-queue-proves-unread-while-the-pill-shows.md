## Pass 142 (2026-12-15): Run 15 interim - in-place printer-window remap is a pill no-op - two encoder bugs fixed; and the queue proves unread while the pill shows

> **SUPERSEDED IN PART (run 16, pass-143):** this entry's two negative
> conclusions - "the queue proves unread while the pill shows" and "the
> measure/render window is a different printer instance off the pill's
> consumption path" - are VOID: `ramwp --from N` fails to arm, so the
> 0-hit watch was an artifact; the measure window READS the queue per press
> (0x40D12/0x40D32) and the consumer chain is fill -> producer -> queue ->
> measure. What stands: the two encoder fixes (T1 BL hw2 = 0xF800|imm11;
> helper literal-pool imm8x4 scaling) and the 111-code table. The real
> structural block is the fill's verbatim 2-byte-per-press copy (pass-143).
> The filename slug is historical; do not re-cite this entry's no-op verdict.

Interim entry, documented as the trace proceeds (standing instruction). No ROM/text/
stage change; nothing shipped. Scratch builds live in gitignored work/nameremap/
(bisect/scratch_r15*.gba, pill sheets, wram dumps). Probes: tools/render_remap_patch.py
(site builder, fixed this run) + tools/remap_table.py (run 11 table, unchanged).

- Remap table as built this run: 111 codes mapped (not the run-11 count of 78):
  the three composer pools (hiragana 0x086880B4, katakana 0x08688178, alnum
  0x0868823C, 98 entries each) decode cp932 -> NFKC -> ASCII 0x20..0x7E; kana and
  unmappable codes get no entry. The alnum pool is UPPERCASE-first (0x8260 =
  fullwidth A ...); the route's six 'a' presses fill the input slots with 0x8276 =
  fullwidth W, which the table maps to 'W' (0x57). Pair blob = sorted
  (code16 LE, ascii8), 333 B.
- Encoder bug 1 (fixed): Thumb-1 BL T1 second halfword carries NO J1/J2 check
  bits - both observed ROM samples (S=1 and S=0) show the fixed 11111 prefix, so
  hw2 = 0xF800 | imm11. keystone's T2 bl is illegal at these offsets; the hand
  encoder is validated against the ROM's own bl at 0x40D52 -> 0x0800A094 ==
  c9f7 9ff9.
- Encoder bug 2 (fixed): helper literal-pool loads are imm8*4-scaled. The first
  load was 0x4A07 ([pc,#0x1C] -> cave+32 = the END word, not the pairs word at
  cave+28): r2 and r3 both resolved to END, the pair scan compared the input code
  against 0 and fell straight through to the unmapped strh - every code passed
  through unchanged. Fixed to 0x4A06 ([pc,#0x18]) / 0x4B07 ([pc,#0x1C]).
- Site as built (IN PLACE, no hook): measure code-read window 0x08040D10 (14 B:
  bl remap_m + cmp 0x20/beq space + cmp 0xFF/bls narrow + nop gap) and render
  code-read 0x0804121C (4 B: bl remap_r replacing cmp r0,r10 + beq). Helpers in
  cave 0x081BDA04 (file 0x01BDA04, 36 B each: store [r7] / store [r5]); pairs at
  0x081BDA4C. Write-back to the queue entry because the wide/narrow legs re-read
  the queue for the glyph index (0x40D2E/0x40D5A read [r7], 0x4124A/0x4126E read
  [r5]).
- On-screen proof FAILED to show any change: pat2 and pat3 (post-fix) pill crops
  are pixel-identical to base (work/nameremap/bisect/pill_sheetcmp3.png): six wide
  W glyphs, magenta staging specks present in base too. RAM facts at f1320
  (wram dumps, both builds): input slots 0x0202A9AE = 0x8276 x6 (2 B/slot,
  pass-121 layout); producer queue 0x0202FFB8 = {code 0x8276, x 0x83+0xE*i,
  y 0x19} x6 - WIDE pitch, code unremapped in pat3 => the write-back never landed.
  A f1300 poke of all six queue entries to code 0x57 changed nothing visible AND
  left the queue re-filled by f1320 (producer refills on dirty).
- The decisive negative: ramwp READ watch on 0x0202FFB8 over f1150-1350 (the
  whole post-typing pill window, presses at f1122..f1202): 0 hits. The queue is
  NOT read while the pill displays. Consistent with pass-136: the pill band
  (0x0600C427) is static VRAM staged ON DIRTY by function 1 (0x0804293C) +
  writer (0x08042BE0) with the per-cell idx cache at printer base+0xF88; the
  measure (0x40D00-0x40D90) and render (0x411E0-0x412B2) windows are a different
  printer instance and are NOT on the pill's consumption path - a remap placed
  there is a no-op for the name pill by construction.
- Verdict: the in-place printer-window site is invalid for the pill. This
  confirms the status "Resume here" direction: re-site the remap at the NAME
  COMPOSER's output fill (name-scoped by construction), then re-prove: watch the
  producer queue WRITES (0x0202FFB8) to pin the fill site live, watch fn1's code
  input (printer rec / 0xF88 cache misses) for the consumer read, apply the remap
  at the fill, then the full proof set (latin 6 narrow, kana wide residual,
  entry-field consistency). The unshipped pitch rows 7321028/225542 stay the
  first hypothesis for any blank narrow stage. HALT-forbidden; halt-and-report
  only if the composer fill proves not name-only.
- Patch rows (DO NOT SHIP - site invalid for the pill, kept for the record):
  file 0x0040D10 old 0c4a904237d0202835d0ff2814d9 new 7cf178fe202836d0ff2815d9c046;
  file 0x004121C old 504501d0 new 7cf104fc; cave file 0x01BDA04: remap_m 36 B +
  remap_r 36 B (helper bytes per --report) + 333 B pair table at 0x01BDA4C.
  Stage: none. TSV: none.
- Residuals open: kana names render wide (accepted by ruling); the name-entry
  typing field itself was not re-shot this run; rank-record/file-select name
  fields unproven (same full-width codes, would follow once the site is right).
