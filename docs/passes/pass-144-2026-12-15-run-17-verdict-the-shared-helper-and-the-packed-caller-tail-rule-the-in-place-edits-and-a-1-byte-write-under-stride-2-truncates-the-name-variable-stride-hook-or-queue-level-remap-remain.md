## Pass 144 (2026-12-15): run 17 verdict - the shared helper and the packed caller tail rule the in-place edits and a 1-byte write under stride-2 truncates the name - variable-stride hook or queue-level remap remain

Interim entry, documented as the trace proceeds (standing instruction). No ROM/text/
stage change; nothing shipped. No new probes (reused tools/callerscan.py,
tools/disasm.py, tools/composer_pools.py); scratch builds live in the gitignored
work/nameremap/. No proof shot was produced - the site is blocked before STEP 3;
no patch rows, no patches/ or stage TSV, no build.

- **Bl-caller scan - helper 0x0800A460 is SHARED, not name-scoped.** The
  J1-corrected scanner (tools/callerscan.py) finds >=4 distinct BL sites into
  0xa460: 0x080002F2, 0x08003000, 0x08018F32, 0x0801D9BA (scan truncated at
  head; there are more). The helper is a generic byte-copy (ldrb/strb loop,
  0xa460-0xa476, returns dst+len). Editing it for a name-conditional copy
  length would corrupt every other caller. HELPER EDIT RULED OUT.
- **Composer-caller pin 0x08036F80-0x37008 - stride-2 is hardcoded.** All
  three mode blocks (hira 0x36F96, kata 0x36FB8, alnum 0x36FE4) compute per
  press: DST = r6 + 6 + cursor*2 (ldrsb [r6,#0x18] cursor -> lsls #1 -> adds
  #6 -> adds r6; the lsls #1 IS the stride); SRC = pool_base + idx*2, len 2 ->
  bl 0xa460 (verbatim 2-byte copy); cursor += 1 at 0x37008. Hira/kata share
  the tail 0x36FD4-0x36FDC; alnum has its own 0x37000-0x37004. The tail is
  densely packed (~0x34 B across the three mode tails) -> NO in-place room.
  CALLER-TAIL EDIT RULED OUT.
- **Decisive finding - conditional-length alone is INSUFFICIENT (run 16's
  blocker, root-caused).** With the stride fixed at cursor*2, writing ONE byte
  for a mapped code leaves the odd-offset slot byte as the zero-initialized
  0x00. The producer (0x40E90-0x40FB8) parses the slot as a NUL-terminated
  byte string (ldrb + predicate 0x43280; 0x00 = terminator), so it reads the
  ASCII glyph then hits 0x00 and stops -> the name truncates to ONE character
  (exactly run 16's latin6.png one-glyph + cursor). Any non-zero gap byte
  instead adds a spurious glyph. A 1-byte write under a 2-byte stride can
  never produce a clean ASCII string.
- **Viable forms remaining.** (i) A free-space hook at the composer caller
  0x36F80 implementing a VARIABLE-STRIDE remap: a byte-offset counter in the
  scene record advancing +1 for mapped codes and +2 for kana. The caller is
  scene/UI code, NOT the run-14 poison site (the 0x43254 printer-family
  dispatch), so it is the least-fragile hook candidate - but it is a net-new
  edit that needs its own run with the zeroed-table no-op as regression gate.
  (ii) A queue-level (code16) remap, re-evaluated now that the measure window
  is confirmed to read the queue per press (0x40D12/0x40D32): it would leave
  the input buffer and the save wide (zero save-side change, old-save
  compatibility moot), but the idx-cache fill link (printer+0xF88, fn1's
  input) is still UNWATCHED, so its reachability to the pill is unproven.
- **Next-run scope:** close the idx-cache fill link first (watchpoint on
  printer+0xF88 writes during a name press), then choose between (i) and (ii)
  on evidence; zeroed-table no-op regression gate before any proof shot;
  value-conditional leg's runtime scope check (no non-name surface emitting
  mapped codes) with the card-numeral surface as the named suspect.
- Residuals unchanged: kana-wide by ruling; old saves keep full-width codes.