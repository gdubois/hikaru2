## Pass 139 (2026-12-14): Run 11 - the user-chosen render-time remap. STEP 1 table (78 full-width->ASCII codes) pinned + committed; STEP 2 site (producer queue-fill, type==1 + value gate) + evidence pinned; STEP 3 scratch proof PENDING (next run).

User ruling (2026-12-14, ask form): the player-name pill renders full-width wide art
because every composer pool emits only SJIS > 0xFF codes and the narrow carrier covers
only <= 0xFF. The chosen fix is a RENDER-TIME REMAP: the name surface remaps its
full-width latin/digit/symbol codes to their ASCII equivalents at render, so latin names
render in exactly the body narrow font (w=6, h=12, narrow carrier); kana codes have no
mapping and stay wide (accepted residual). The save file keeps full-width codes.

### STEP 1 - remap table (tools/remap_table.py, committed d63bcc7)

Static table derived from the three composer pools (pass-100 addresses, base JP cart
0x08000000): hiragana 0x086880B4, katakana 0x08688178, alnum 0x0868823C, 97 codes each
in 0x8140..0x8443. For each code: decode cp932, NFKC-normalize, map to the ASCII code
when the result is a single char in 0x20..0x7E (full-width latin/digit/symbol). Kana and
unmappable codes get NO entry (stay wide).

Per-pool result (mapped / stay):
- hiragana @0x086880B4: 12 map, 85 stay (kana)
- katakana @0x08688178: 12 map, 85 stay (kana)
- alnum    @0x0868823C: 87 map, 10 stay (「」○□◆→ + Cyrillic А/Б/Г/В, no NFKC->ASCII)
Dedup across pools: **78 unique codes remap to ASCII.** Ranges: full-width space
0x8140->0x20, digits 0x824F-0x8258, A-Z 0x8260-0x8279, a-z 0x8281-0x829A, plus the
full-width symbol/punctuation set. Derivation probe: `wsl python3 -X utf8
tools/remap_table.py` prints the code->ascii map + the stay-wide list.

### STEP 2 - patch site + gate (disasm evidence)

Code flow (runs 6-10 pins + this run's disasm of 0x40D00-0x40D90 / 0x40EC0-0x40FA4):
- **Producer 0x40DF0** - dispatched ONLY for type==1 objects (0x43234) - reads the code
  stream and fills the {code16,x8,y8} stride-4 queue at printer+4 (cap 0x2F) in
  0x40EC0-0x40EEC: index guard `cmp r1,#0x2F`; entry = r8+4+idx*4 (r8 = printer record);
  x8 = printer[0xC4] + x (strb [r10,#2]); y8 = printer[0xC6] + y (strb [r10,#3]); then
  `bl 0x43280` (width-class predicate).
- **Measure pass 0x40CBC** - reads code16 = u16[entry] at 0x40D0E; branches code <= 0xFF
  at 0x40D1A (wide: A094(2) + 72*bsearch(code); narrow: A094(5) + 36*code); special-cases
  code == 0x8140 OR code == 0x20 -> width-override (space); calls composite 0x41C60.
- **Render pass 0x41100/0x411E0** - reads code16 at 0x41212; same code <= 0xFF branch at
  0x41236; same 0x8140/0x20 space special-case.
- A094 helper 0x0800A094: A094(5) = narrow-carrier base (36 B stride), A094(2) = wide.

**Site choice**: remap code16 at the producer's queue-fill / code-stream read, so BOTH the
measure pass (pitch) and the render pass (glyph) read the remapped code from the SAME
queue - consistent advance + glyph. The queue is render-side scratch; the save buffer keeps
full-width codes. Prefer a free-space trampoline (tools/freespace.py) over in-place
insertion.

**Gate** - two independent guards make the remap name-scoped:
1. The producer 0x40DF0 is dispatched only for type==1 objects (0x43234). [RUNTIME
   CONFIRMATION PENDING in STEP 3: which surfaces carry type==1 - expected name-ish only.]
2. Value-conditional: only the 78 full-width latin/digit/symbol codes are remapped. The
   composer pools (the sole source of these codes) are used ONLY by the name-entry
   composer (mode byte at scene+0x22). Dialogue/bubble surfaces emit >0xFF icons/kana
   stubs (not full-width latin), so the value-conditional leg leaves them untouched.

**Narrow-carrier ASCII evidence**: the measure AND render passes both special-case
code == 0x20 (ASCII space) alongside 0x8140 (full-width space), implying the narrow
carrier (A094(5) + 36*code, codes 0x00-0xFF) holds ASCII glyphs including space - the
premise that a remapped latin name renders narrow. STEP 3 confirms the letters on-screen.

**Caller-scan correction (tools/callerscan.py)**: tools/blsites.py pre-filters the BL
2nd halfword with `lo & 0xF000 == 0xF000`, forcing J1=1 and missing every BL with J1=0
(~half of all sites); its "0 callers" readings for the printer-family functions are
unsafe. callerscan.py uses the correct mask (bits 15,14,12 fixed; bit13/J1 free) and the
blsites-verified bit layout; sanity-checked against the known BL 0x4918 -> 0x726C. It
finds the real callers: producer 0x40DF0 <- 0x43254 (type==1 dispatch), measure 0x40CBC
<- 0x42E8E, render 0x41100 <- 0x42EAE.

### STEP 3 - scratch patch + on-screen proof: PENDING (next run)

Not attempted this run (budget). Plan: build the patch on a scratch ROM
(tools/gfx_scratch.py), shots via tools/mgba_run.py - type a 6-char LATIN name -> confirm
-> save -> reload -> rank record: the pill/field must show narrow latin glyphs (body
font), no clip at 6 chars; a KANA name shot shows wide (residual, expected); the
name-entry typing field must look consistent with the committed display. Measure the pill
layout at narrow advance; if 6 chars clip or the cursor/field geometry breaks, evaluate
the unshipped pitch rows (7321028/225542).

### Residuals (accepted)
- Kana names stay WIDE (no NFKC->ASCII mapping) - accepted per user ruling.
- Any surface emitting one of the 78 full-width codes would be remapped by the
  value-conditional leg; expected none outside name entry (confirm in STEP 3 runtime).
- The alnum pool's 10 stay-wide codes (「」○□◆→ + Cyrillic) are NOT latin/digit/symbol
  -> ASCII-mappable and correctly left wide.