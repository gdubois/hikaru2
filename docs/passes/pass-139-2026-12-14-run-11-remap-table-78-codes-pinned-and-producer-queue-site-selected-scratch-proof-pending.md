## Pass 139 (2026-12-14): Run 11 - remap table 78 codes pinned and producer queue site selected, scratch proof pending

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

### STEP 3 - scratch patch + on-screen proof: ATTEMPTED, blank regression (proof NOT met)

Patch built by tools/name_remap_patch.py (commit 91158d3): free-space trampoline at
0x08FF26C8 (cave via tools/freespace.py) + 772-entry remap table at 0x08FF27C8 (78 codes
*2 + pad) + hook at file 0x0043254 (CPU 0x08043254, the type==1 producer dispatch
`bl 0x40DF0`) redirected to the trampoline. Trampoline DECODED + VERIFIED:
`push {r4-r8,lr}; mov r4,r0; bl 0x40DF0` (producer fills the queue) `; cmp r0,#0; beq
epi; push {r0}; ldr r5,[r4]` (count=[record+0]) `; add r4,#4` (queue base) loop:
`ldrh r0,[r4]; subs r1,r0,#0x8140; cmp r1,#0x304; bhs skip; lsls r2,r1,#1; add r2,r6`
(table) `ldrh r1,[r2]; cmp r1,#0; beq skip; strh r1,[r4]` skip: `adds r4,#4; subs r5,#1;
bne loop; pop {r0}; epi`. Table index uses code-0x8140 (CORRECT); the literal pool
resolves to table=0x08FF27C8, lo=0x8140, size=0x304. Patch rows: work/nameremap/
patch_rows.txt (NOT shipped - coordinator reviews after the proof).

On-screen result (mgba_run, work/nameremap/): the BASELINE pill shows the 6-char name as
WIDE glyphs (pillzoom_baseline.png / crops/pill_baseline.png); the PATCHED pill is BLANK -
pill frame + cursor circle render, glyphs absent (pillzoom_patched.png /
crops/pill_patched.png). The hook fires and the remap changes rendering, but the narrow
glyphs do not appear.

Narrowing (static + WRAM evidence, this run):
- The narrow carrier DOES hold Latin art: A094 decoded (`page=arg>>28`,
  `index=arg&0x0FFFFFFF`, `table=[0x0201D9B4+page*4]`, `ret=table+[table+index*4]`);
  A094(5) base = 0x0880C57C (carrier table 0x087D6C20 entry[5]). Slot 0x41 'A' = 25
  nonzero nibble bytes, 0x30 '0' = 26, space 0x20 = all-zero (correct). Art present.
- The glyph table (0x08688A08) holds 3 sets; set idx2 (body) narrow fields are SET:
  narrowC=5, w=6, h=12, stride=36 (wide 12x12/72/C2). Dims/stride present.
- Trampoline + table index verified correct (above).
=> The blank is NOT missing art, missing narrow fields, or a bad table index. It is in
the narrow RENDER/STAGE path for the name surface - measure 0x40CBC narrow branch /
composite 0x41C60 / the pill band stage at SRCBUF+0x27 (wide row stride round(12/2)=6 vs
narrow round(6/2)=3), or the producer x8 pitch (wide advance) vs the narrow glyph width.
Next run: mGBA WRITE watchpoints on the composite writer 0x41C60 + the art writer
0x42C0A narrow branch and the producer advance gate 0x43280 on the patched scratch, to
see whether narrow entries stage zeros / a wrong pitch.

Layout/clip verdict: not measurable - the patched pill shows no glyphs to clip; the
unshipped pitch rows (7321028/225542) are NOT needed until narrow glyphs render.

**Run-11bis bisect (2026-12-15, same route name_entry_type, frames 1274/1440/1640):**
a no-op control was built by zeroing the 772-entry table in the patched scratch
(work/nameremap/scratch_noop.gba; hook+trampoline kept, table all-zero so the remap
loop never writes). Result at f1440/f1640 (frame-stable, not drift): the no-op shows
the name-entry keyboard WITHOUT the committed bottom Name bar and an EMPTY top pill -
a THIRD state, distinct from unpatched (wide pill + Name bar, work/nameremap/
proof_nr/) and full-remap (blank pill + Name bar, proof_p/). So the producer-queue
trampoline perturbs the name-entry UI state independent of the remap value: with the
hook present but remapping disabled the committed display vanishes, and with the remap
enabled it reappears blank. The chosen hook site (type==1 producer dispatch 0x43254)
is therefore not safe as-is - the trampoline's queue walk / producer re-entry changes
scene flow, and separately the narrow stage path yields no glyphs. Two independent
defects, not one. Next: (i) re-site the remap away from the producer dispatch (e.g.
inline at the measure read 0x40D0E and render read 0x4121A, which use different queue
offsets record+4 vs record+0xC) or make the trampoline side-effect-free; (ii) runtime
WRITE watchpoints on composite 0x41C60 / art-writer 0x42C0A / advance 0x43280 to see
the narrow stage write. Proof still NOT met; pitch rows UNSHIPPED.

### Patch rows (for the coordinator; NOT shipped - §6 proof gates)

Built by tools/name_remap_patch.py (same rows in work/nameremap/patch_rows.txt;
file offsets, old -> new):
- **hook**, file `0x0043254` (CPU `0x08043254`, the type==1 producer dispatch
  `bl 0x40DF0`): old `fdf7ccfd` -> new `aff338d2` (= `bl 0x08ff26c8`).
- **trampoline**, file `0x00ff26c8` (76 bytes, free-space cave):
  `2de9f041 04464ef4 8fd30028 15d001b4 256804f1 04040a4e 0a4fdff8 2c802088 c11b4145
   05d24a00 32441188 002900d0 21800434 013df2d1 01bcbde8 f08100bf c827ff08 40810000
   04030000`
  = `push {r4-r8,lr}; mov r4,r0; bl 0x40DF0` (producer fills the queue) `; cmp r0,#0;
  beq epi; push {r0}; ldr r5,[r4]` (count=[record+0]) `; add r4,#4` (queue base)
  `loop: ldrh r0,[r4]; subs r1,r0,#0x8140; cmp r1,#0x304; bhs skip; lsls r2,r1,#1;
  add r2,r6` (table) `ldrh r1,[r2]; cmp r1,#0; beq skip; strh r1,[r4]` `skip: adds
  r4,#4; subs r5,#1; bne loop; pop {r0}; epi`. Literal pool: table=0x08ff27c8,
  lo=0x8140, size=0x304. Table index = code-0x8140 (verified correct).
- **remap table**, file `0x00ff27c8` (772 u16 entries = 0x608 bytes, cave+0x100):
  index = code-0x8140, value = ASCII or 0 (0 = unmapped, stays wide); 78 codes mapped,
  generated by tools/remap_table.py (the 78 full-width->ASCII pairs). Full byte dump in
  work/nameremap/patch_rows.txt.

### Residuals (accepted)
- Kana names stay WIDE (no NFKC->ASCII mapping) - accepted per user ruling.
- Any surface emitting one of the 78 full-width codes would be remapped by the
  value-conditional leg; expected none outside name entry (confirm in STEP 3 runtime).
- The alnum pool's 10 stay-wide codes (「」○□◆→ + Cyrillic) are NOT latin/digit/symbol
  -> ASCII-mappable and correctly left wide.