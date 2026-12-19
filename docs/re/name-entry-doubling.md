# Player-name doubling (3 -> 6 full-width chars): RE findings + patch plan

Status: **RE core + data-flow tail pinned (pass 121); what remains is the scratch build +
on-screen proof, not more RE.** The counter mechanism, buffer layout, BOTH increment+clamp
sites, both memcpy sites (site 2's source now proven = the input buffer), the NUL-driven
validator, the fixed-13-byte save write, the free relocation window and the wide-font answer
are pinned (disassembly + mGBA watchpoints on `tools/routes/name_entry_type.txt` /
`name_commit.txt`, base `0x0202A9A8`). Pass 117's warnings stand where they apply (the §4
"save read @ 0x3688D" is literal-pool bytes; memcpy site 1's direction is reversed from its
label); pass 121 re-derived the real tail on-screen and it is in §4. Patch from the pass-121
pins, never the stale §4/§5 text. The build is gated on the scratch-ROM on-screen proof
(§6), never analysis alone (pass 116).

User asks this session (2026-12-12, user asleep, pre-approved "find a way, document as
you go"): (1) is the player name wide or thin? (2) allow twice as many characters.

## 1. The name is rendered WIDE (full-width / 全角), not thin
Confirmed two ways:
- **The buffer itself** (load-bearing evidence): each glyph slot is a u16 / 2 bytes (§2).
  One full-width SJIS character is exactly 2 bytes, so a 2-byte-per-char slot is a
  full-width (wide) glyph. **One name character = one full-width (wide) glyph, 2 bytes.**
- Game 1's name plate is the wide-font reuse (game-1 pass 62/72: "name plate = wide font,
  reuse game-1 font tiles", shipped as v0.4). Game 2 inherits the same engine, so the
  plate art is the wide font.
- (A cited "composer at `0x3689E`" with a `+0xA0` tile stride, `engine-patches.md:340`, is
  STALE: pass 117 re-disassembly shows `0x3689E` is a state-dependent screen update
  (`base+0x26` -> `0x3c054` with `0x8c00`/`0x8e00`), not the glyph composer. Do not use.)
Consequence for doubling: "twice as many characters" = 6 full-width chars. The box fits
~5-6 full-width chars (game-1 plate cap is 6); 6 is displayable but snug. Half-width
(ABCDEF) would fit more easily but is a different font/character-table change - out of
scope for "twice as many"; full-width doubling is the faithful reading.

## 2. Name buffer layout (scene block base = `0x0202A9A8`, `+off` below)
Empirically mapped with ramwp write-watchpoints on `base+0x18` during `name_entry_type`:

| offset | size | role |
|--------|------|------|
| `+0x00` | u16 | screen phase (0-6), dispatched via jump table `0x367A8` |
| `+0x06..+0x0D` | 4 x u16 | **input glyph slots** (full-width, 2 B each): +0x06,+0x08,+0x0A,+0x0C |
| `+0x0E` | u8 | input NUL terminator |
| `+0x0F..+0x16` | 4 x u16 | **confirmed copy** (committed name), filled on OK |
| `+0x17` | u8 | confirmed NUL terminator |
| `+0x18` | u8 | **character counter** (1-indexed count of entered chars) |
| `+0x1E/+0x1F/+0x20` | u8/u8/u16 | cursor/row fields written by the overflow path |

- Composer write address = `base+6 + counter*2` (counter is the pre-increment 0-indexed
  slot). Press 1 -> +0x06, press 2 -> +0x08, press 3 -> +0x0A, press 4 -> +0x0C.
- The counter clamps at 3, so presses 4-6 all rewrite slot 3 (+0x0C); only 3 chars count.
- The confirmed copy is 4 slots + NUL (`+0x0F..+0x17`), adjacent to the input buffer.

## 3. Counter mechanism (pinned)
- **Scene init** (`0x366D0` region, called at screen entry): zeroes `+0x18` and `+0x19`
  (`strb r0,[r4,#0x18]`, `strb r0,[r4,#0x19]`). Watchpoint HIT 1, `pc=0x366D6`.
- **Increment** (unconditional, every char press), in the char-input handler called from
  `0x36FDC` (`lr=0x36FDD`):
  ```
  037004: bl 0xa460            ; composer: copy glyph into slot base+6+counter*2
  037008: ldrb r0, [r6, #0x18] ; r0 = counter
  03700a: adds r0, #1          ; r0 = counter + 1
  03700c: strb r0, [r6, #0x18] ; counter++   (HIT 2-5: 1,2,3,4)
  ```
- **Bound check + clamp** (same handler):
  ```
  03700e: lsls r0, r0, #0x18
  037010: asrs r0, r0, #0x18   ; sign-extend counter
  037012: cmp r0, #3           ; 03 28   <- THE BOUND (3)
  037014: ble 0x3705c          ; counter <= 3 -> skip clamp
  037016..03705a: overflow path:
        strb #0xe,[r6,#0x1e]; strb #6,[r6,#0x1f]; strh #4,[r6,#0x20]
        bl 0x3c054 / 0x3c068 / 0x3c054   (cursor-to-OK / row-4 screen update)
  037058: movs r0, #3          ; 03 20   <- THE CLAMP VALUE (3)
  03705a: strb r0, [r6, #0x18] ; counter = 3   (HIT 6, fires only on press 4)
  03705c: movs r0, #0x4b       ; convergence point
  ```
  The overflow path (cursor/row fields + screen update) is **coupled** to the clamp: it
  fires whenever counter would exceed the bound. Raising the bound delays it to press 7;
  its field values (0xe/6/4) are the cursor-to-OK position and are length-independent,
  but this coupling must be re-verified on-screen after the bound change.

## 4. Save + display + commit copies (pinned - pass 121)
- **Save field**: `u32 rating + name[13] + 3 bytes` stride (`engine-patches.md:146`). The
  name field is **13 bytes = 6 full-width chars (12 B) + NUL** - it ALREADY has room for 6.
  Doubling does NOT change the save format and does NOT break old saves.
- **The persistent/save copy is a fixed 13-byte write at accept time** (pin: ramwp
  write-watchpoint on `0x0201B750:13`, armed from f1150 on `name_commit`, 13 hits all at
  f=1473). Offsets `0-5` get the glyphs (`82 CA` x3 for the 3-char route), `6-11` get `00`,
  offset `12` gets `0x0B`. The writer copies a FIXED 13 bytes (the whole `name[13]` field),
  not a NUL-driven length - **13 B fits 6 glyphs, so NO save-side length patch.** (The
  earlier f1330-armed run that "only caught +09..+0C" was truncated output; the f1150-armed
  run shows all 13 offsets land at f1473.) The cited "save read @ `0x3688D`" remains
  literal-pool bytes, not the writer.
- **Save writer = a printf/string-format-family helper**, not a bare memcpy: pc `0x38258`
  is `bl 0x7a79c` (the `0x7a79c`/`0x7a7c8`/`0x7a7fc` family: stack-buffer indirection over
  `0x7a5a4`/`0x7a620`/`0x7a4ec`). The name source register is `r9` (`mov r1, r9` at
  `0x38256`). Whether `r9` is the scene confirmed buffer (`base+0xF`, which the patch
  relocates) or the input buffer (`base+6`, which stays) is NOT cheaply pinnable by static
  disasm - **verify empirically in the scratch build**: if the name survives
  save -> reload -> rank record after the relocation, the source is fine; if it breaks,
  repoint `r9`'s setup to the new confirmed offset.
- **The two len-9 `0xa460` copies** (`0xa460` = `memcpy(dst=r0, src=r1, n=r2)`, pinned):
  - Site 1 `0x36848`: `r0=base+6`, `r1=base+0xF`, len 9 -> **confirmed -> input**. The
    earlier "input->confirmed" label is backwards. Reached under `cmp r0,#0` (`0x3683c`),
    so it is a restore/reset path, NOT the OK commit.
  - Site 2 `0x36F2C`: `r0=r6+0xF=base+0xF` (confirmed), `r1=r4`, len 9 -> **input ->
    confirmed**. `r4` is NOW PINNED = the input buffer: the f=1334 commit-copy watchpoint
    hit registers show `r4=0x0202A9AE = base+6`. (Pass 117's "unpinned r4" is closed; the
    "reversed direction" note was about site 1, not site 2.) Followed by a backward scan
    loop (`0x36F3C`-`0x36F6A`) zeroing any glyph pair matching `0x81 0x40`.
- **Validator + display are NUL-driven, and there is NO per-frame display reader** (pin:
  ramwp read-watchpoint on the input buffer `0x0202A9AE:9`, full capture; the idle window
  f1203-1333 = a SINGLE validator pass at f1203, PCs `0x040EBC/EFA/FAE/FB0/FF4` +
  `0x043286`, then nothing until the dialog). The validator loop (`0x040EE0` region) is
  NUL-terminated (`cmp r0,#0`/`beq` ends the glyph scan), so it needs NO length patch.
  `0x07B0A0`/`0x07E010` are generic `strlen`/`memcpy` helpers, not name renderers. The
  on-screen name composes/validates per keystroke + one final pass, so a 6-char name reaches
  the same NUL-driven path - the only display question left is the BOX/tile width (§6).

## 5. Patch plan (the "way")
Goal: 6 full-width chars. Buffer must grow from 4 slots (8 B) to 6 slots (12 B).

1. **Relocate the confirmed copy** off `base+0xF..+0x17` (it collides with a 6-slot input
   buffer `base+6..+0x11` + NUL `+0x12`). Relocation target: `0x0202A9E0..+0xF7`
   (24 B = `base+0x38..+0x4F`, right after the scene block) - **verified free during name
   entry**: ramwp write-watchpoint AND read-watchpoint over the 24 B (range
   `0x0202A9E0:24:2`) on `name_entry_type` both report **0 hits** - the engine neither
   writes nor reads it there, so scene-init does not zero it and nothing depends on it
   reading zeros. The confirmed buffer is only live during name entry (on OK it is copied
   to `0x0202BE0`, which later scenes and the rank record read), so name-entry freedom is
   the whole requirement. Confirmed copy lands at `base+0x38..+0x44` (6 slots + NUL =
   13 B); relocate the input NUL to `+0x12`.
2. **Raise the bound** (site A): `0x37012` `cmp r0,#3` -> `cmp r0,#6` (bytes `03 28` ->
   `06 28`).
3. **Raise the clamp value** (site A): `0x37058` `movs r0,#3` -> `movs r0,#6` (bytes
   `03 20` -> `06 20`).
3a. **Raise the SECOND increment+clamp site** (pass 121). The char-input handler has TWO
    increment+clamp paths on the same counter `[r6+0x18]`, both capping at 3. The second is
    gated by bit-8 of `r1` (test at `0x36DC8`):
    ```
    036dcc: ldrb r0, [r6, #0x18] ; 036dce adds #1; 036dd0 strb -> counter++
    036dd6: cmp r0, #3           ; 03 28   <- SECOND BOUND
    036dd8: ble 0x36e74          ; counter <= 3 -> skip clamp
    036dda: movs r0, #3          ; 03 20   <- SECOND CLAMP VALUE
    036ddc: strb r0, [r6, #0x18] ; counter = 3
    ```
    Raise BOTH: `0x36dd6` `03 28` -> `06 28`, `0x36dda` `03 20` -> `06 20`. Missing this
    re-caps the counter at 3 whenever the second path fires.
4. **Repoint the confirmed-copy readers/writers** to the new confirmed location
   (`base+0x38`). The tail is pinned (§4), so this is now a mechanical operand update:
   - Site 1 `0x36848` (confirmed->input, the reset path): src operand `base+0xF` ->
     `base+0x38`, len 9 -> 13.
   - Site 2 `0x36F2C` (input->confirmed, the OK commit; `r4`=input PROVEN): dst operand
     `base+0xF` -> `base+0x38`, len 9 -> 13. Re-examine the backward scan loop's slot walk
     (`0x36F3C`-`0x36F6A`, counter-driven off `r5`) - it may follow a raised bound; verify.
   - Save writer (`0x38258`, source `r9`): if `r9` points at the scene confirmed buffer,
     repoint its setup to `base+0x38`; if it reads the input buffer or a non-moving
     persistent copy, NO patch. Decide empirically in the scratch build (§4, §6).
   - Any NUL-scan read: the input NUL moves to `+0x12`.
5. **Re-verify the overflow path** (`0x37016..+0x5a`): the cursor-to-OK fields should still
   be correct at press 7; confirm on-screen.
6. **No save-format change, no old-save breakage** (the 13-byte field already fits 6).

## 6. Risks / the scratch-build gate
- The relocation window `0x0202A9E0..+0xF7` is **verified free during name entry** (0 write
  hits, 0 read hits - §5.1); the confirmed buffer is only live there, so cross-scene freedom
  is not required. This was the gating risk and it is now closed.
- The §4 data-flow tail is now PINNED (pass 121): BOTH increment+clamp sites, both memcpy
  sites (site 2's source = the input buffer, proven), the NUL-driven validator, and the
  fixed-13-byte save write. The patch is a bounded, concrete set of byte edits (§5).
- Remaining unknowns are EMPIRICAL, resolved by the scratch-ROM on-screen proof, NOT by more
  static RE:
  1. **Box/tile width + render mode**: does the name box RENDER 6 full-width glyphs (and is
     the on-screen glyph list counter-driven or NUL-driven)? The validator is NUL-driven
     (§4), but the per-frame glyph render was not directly observed - a shot of a typed
     6-char name answers it.
  2. **Save source `r9`**: does the name survive save -> reload -> rank record after the
     confirmed-buffer relocation? (§4.)
  3. **Overflow-path coupling** (cursor-to-OK, `0x37016..+0x5a`): correct at press 7 after
     the bound change? (§3.)
- ~6 coupled code sites; a wrong offset corrupts the name or crashes name entry. Build on a
  SCRATCH ROM, prove on-screen (type 6 chars -> OK -> save -> reload -> rank record) with
  shots. NEVER ship on analysis alone (pass 116). Published v0.6 stays untouched until the
  scratch proof is green.

## 7. Proof verdict + F1 (pass 124, 2026-12-13)
- The six-step scratch proof is GREEN (subagent, shots under `work/qa/namedouble/`): 6 glyphs
  render, OK dialog reads 6, save+reload keeps the name (file-select row 2 draws it), 3-char
  regression clean, press 7 clamps at 6. Rank record caveat: a cold-boot rankrec draws the
  engine default name row identically on UNPATCHED v1 with proper saves - engine-internal, not
  patch-caused; the reproducible on-screen saved-name display is the file-select row 2. Raw
  exit-writeback savs are rejected by the game's own LOAD validation (engine flash requirement,
  same on v1) - savs for reload proof must come from a cold-SRAM commit run.
- **F1 halfword (adopted)**: `patches/code_namedouble.tsv` addr 225066 (`0x36F2A`, site-2
  memcpy len) is `0c22` (movs r2,#12), NOT the plan's `0d22` (#13). With #13 an overflow
  press-7 pair (`82 76` at input+0x12/+0x13) copies past the 6-glyph field into SRAM offset
  10525 - the live trailing id-pair byte of the same 20-byte record (pass-32) - and the
  corrupted save is REJECTED at LOAD (v1-era `ovr7.sav`: 10525=`76`, rank record blank).
  With #12 the strlen-driven save writer (source pinned: `0x07B0A8` reads input+0x12 at
  f1543) terminates at 6 glyphs and appends the terminator: overflow save clean (10525=`00`),
  6-char save+reload intact. One halfword; both increment+clamp sites and all other TSV rows
  untouched. Coordinator rebuild after F1 = sha1 `6e16da7e...`, byte-identical to the proven
  scratch2.
- Residual cosmetic: between press 7 and the scene reset a clipped 7th glyph flashes at the
  box edge (the write index is not clamped like the counter); it self-heals - site 1's
  confirmed->input reset restores input+0x12 from the clean NUL slot. The committed save is
  unaffected with F1.
- Gate-breach record: `build.py` listed this TSV as a stage since `880d3b9` (the v0.6.1 build
  tree) while the TSV itself stayed untracked - v0.6.1 therefore shipped the patch before its
  gate, and fresh clones of v0.6.1/master could not rebuild (stage list -> missing file). The
  TSV is committed (`bb79d6f`); the proof above is the retroactive gate; F1 follows.

## Method (reusable)
- ramwp write-watchpoint on the counter (`base+0x18`) during `name_entry_type` pins the
  increment, the bound compare, and the clamp in one run (6 hits: init zero, 4 increments,
  1 clamp snap). Route header already documented the empirical slot layout.
- disasm.py from a watchpoint-pinned address (known instruction boundary) avoids the
  literal-pool desync that plagues function-start disassembly of this engine's code.

## 9. Pass 126B (2026-12-13): the name is WIDE by pitch only - the wide-art premise is void
Status: **BLOCKED for the patch** on one unknown (the per-surface pitch writer); the art
repaint half of the plan is unnecessary and must not be built. All addresses below are
FILE offsets unless stated; measured on scratch.gba (EN stage replay) + the JP base.

- The on-screen name glyphs are the SAME 8x8 4bpp art as body text. The ink bbox of a
  pill glyph is ~10 px wide (8 px art + shadow) at a 14 px pitch (column runs of the
  f1400 shot: 10-wide blocks, pitch 14 = the caret constant). The "fullwidth Latin gets
  wide art" premise from the scout pass is wrong: nothing in the pipeline scales or
  swaps glyph art per code class; the printer blits a source block unchanged
  (palette-remapped) and the *pitch* is the only wide/narrow knob.
- Blit fn: ROM 0x726C (dispatched through the 0x0201C7A0 28-byte object-record family;
  no direct bl exists, IWRAM maintenance at IWRAM 0x4270/0x43EA reads record+0xc).
  Per-object path flag = bit7 of rec[+0xc]*4 + 0x0201C7A0 + 0x7c (read at 0x72A8):
  set -> 0x7358 path (64 B source block, runtime palette remap +base from [sp+0x84]),
  clear -> 0x72AE path. Blit mailbox = IO 0x040000D4 (src/dst/len at +0/+4/+8, start
  bit 0x80000000 at +8), VRAM dst 0x06000000+off.
- Scene-start carrier: the name-entry scene preloads the whole Latin glyph set into the
  printer tile area (VRAM 0xC000+) from ONE contiguous ROM blob: verified delta
  ROM 0xF445E0 + vram_off on three anchors (VRAM 0x6BA->ROM 0xF44C9A, 0x6E0->0xF44CC0,
  0x708->0xF44CE8), inside the 0xF447D0 740-block record of graphics.md. Tool:
  tools/gfx_carrier_map.py map|shape|sheet (shape-search superset direction is
  ink-subset-of-tile; an earlier inverted variant was void - it matched empty tiles).
- Caret/field write (pill): 0x370F4-0x3710C confirmed = x = 0x90 + col*7*2, i.e. the
  14 pitch is synthesized as (col*7)<<1 at 0x37102-0x37106. Narrowing the pill caret =
  drop the lsls r1,r1,#1 halfword at file 0x37106 (col*14 -> col*7).
- NOT pinned (the blocker): where the per-surface 14 pitch / object advance is written
  for the pill, HUD/result/card name rows. The +0x11C i16 advance object-field
  hypothesis is unconfirmed: the only two EWRAM u16==14-with-line-height sites
  (0x02030080, 0x020322D8) are zero-filled by the 0x00A4CC memset at scene init
  (f776/777), never written 14 during entry. Plate-spec table 0x6C2F00 16 B rows: the
  +8 field varies with cell count (10/10/19/14/11) - row geometry, not pitch.
  Next RE step (bounded): trace the blit caller through the 0x0201C7A0 record table
  (record+0xc flag selects path; the caller computing per-glyph x = col*14 for the
  name surfaces is the patch-site family), or resolve the pill printer object pointer
  ([scene+0x30] did not hold a pointer in the f1400 dump) and watchpoint its x field.
- Patch shape when found: for every name surface (pill, HUD/result/card rows) replace
  the *2/14 pitch immediate with 7 and move the caret lsls at 0x37106 with it;
  body text objects keep 7. No gfx stage is needed (art identical); do NOT build the
  atlas-repaint TSV - there is nothing wide to repaint.
- Pass 129 (2026-12-13) update - STILL BLOCKED on the match-surface pitch writer; no patch
  shipped. Bounded RE run ruled out the first candidate set:
  * A ROM-wide search for the pitch-14 template signature `01 00 0e 00 0c 00` (the name
    template 0x6FB5BC's +6..+11 pattern) found four more rows: 0x6CEDA4, 0x6CEDB4, 0x6D0E40,
    0x6D0E70. Cross-referencing each row's CPU address (0x08000000+off) as a 32-bit literal:
    0x6D0E40 has 7 refs forming a stride-24 table at 0x6D1038 (7 records, index N=0..6, all
    -> 0x6D0E40) = a 7-item selection/menu list, NOT a name row; 0x6CEDA4 / 0x6CEDB4 /
    0x6D0E70 have 0 refs and sit in 16-byte layout-record arrays whose +8 field varies per
    record (14,14,12,10 in one; mostly 12 with one 14 in another). +8 is a per-record
    pitch/width, so none of these is a confirmed match-surface name entry.
  * The name template 0x6FB5BC itself has exactly one ROM reference (0x6FBC64, name-entry
    record table), reconfirming "no other screen reads this entry".
  * Route 1 (trace the blit caller through 0x0201C7A0 computing per-glyph x = col*14) was not
    completed. Next RE step: finish route 1, or RAM-dump a live match surface (freeplay
    result/HUD) and watchpoint the name printer object's advance field. Do NOT patch the
    candidate rows blindly.
- Pass 129 (2026-12-13) addendum - the narrow-art swap (composer variants + the two pitch rows
  together) is ALSO blocked, no ROM/text/stage change. Pinned by disasm: the pill blit's
  per-glyph source is a code-indexed contiguous 64 B slice of whatever buffer arg5 points at
  (ROM 0x726C, set path 0x7358: src = arg5 + i*64, 8 bpp, byte-wise +base remap with base =
  [blit_sp+0x84] unresolved, staged at [sp+0x40]; clear path 0x72AE is pure DMA at stride
  4096; callers 0x48E4/0x4930/0x49C4, pill's caller unpinned) - there is NO per-glyph pointer
  table, so "repoint the entries" does not exist and its only equivalent is repainting the
  slice in place. The composer's narrow atlas is not pinned (rankrec ink runs are shape
  evidence only), and the index semantics vs the +base remap were never compared, so an
  in-place repaint is neither confirmed nor refuted. Tooling fact that voids all VRAM-side
  probes: tools/mgba_run.py --dump vramfull is a STATIC snapshot (byte-identical at f1168/
  f1200/f1400 while the live wram dump diffs 391 B incl. the name buffer at 0x2A9AC) - the
  pass-126b "carrier absent at VRAM 0xC000 at f1400" result and this pass's tile searches
  are inconclusive, not negative; --ramdump wram/iwram is live. Next RE: fix the vramfull
  path or capture arg5/base live (ramwp read watchpoints on the blit src reads, or --find
  against the ROM carrier bytes at delta 0xF445E0). Entry:
  docs/passes/pass-129-...-vram-dump-is-a-static-snapshot.md.
  CORRECTED (pass 130): the "STATIC snapshot" tooling fact is narrower than written.
  `--dump vramfull` read mGBA's render-side native buffer: stale between frames,
  synced only at run end - so MID-RUN probes before the pass-130 fix were void, but
  end-of-run probes were live all along (f1200 vs f1400 end dumps differ at 198 byte
  positions, f1168 vs f1400 at 298), and the f1168/f1200/f1400 window probed here is
  genuinely static VRAM (idle post-typing) regardless of the reader. Pass 130 moved
  the reader to the CPU-side 0x18000 region zero-padded to 0x20000 (live at every
  frame, byte-equal to the native head) and pointed `--find` at it; the pass-126b
  carrier result and this pass's tile searches stay inconclusive-as-stated but may
  now be re-run on the fixed reader. The art comparison stands independently of the
  dump: pill glyphs are 8 px wide + shadow, the composer's narrow Latin art is 4-6 px
  ink at ~7 pitch with gaps (rankrec ink runs), so pitch-only 14->7 fuses illegibly
  and any swap must change the art, not just the advance.
  Re-run on the fixed reader (pass-129 addendum 2): the class-value scan for 4bpp
  8x8/8x16/16x8 and 8bpp 8x8 still hits nothing at any byte offset (negative is
  reader-independent); the carrier copy is pinned as a verbatim delta-0 copy of the
  blob at 0xF445E0, its 64 B slices are all distinct (arg5 repointed per glyph),
  and no direct bl to the blit exists in the ROM (indirect dispatch).
  Addendum 3 (2026-12-14) on the fixed reader: the vram/vramfull window base is VRAM
  0x06000400 (palette excluded from the vram object; the old `vram` attribute and
  `vramfull` are byte-identical), so addendum 2's offset labels were all shifted
  +0x400; the palette region read separately is live and identical f1000==f1400
  (gray82 = BG idx 66/82, OBJ idx 10/244, white = 0). The carrier copy IS resident
  in VRAM, at 0x06000600 as a contiguous stride-64 run starting at blob slice 8
  (slice 16's slot unmatched, slices 0-7 absent): addendum 2's "delta-0 verbatim
  copy at VRAM 0x400" was a ramp self-similarity artifact of the blob head. On-screen
  the pill glyph unit is a 16x16 box (ink 13x12, y25-36) at advance 24 px from
  x141 - not the 14 of template+8, so pitch row 7321028 does not target the
  on-screen advance and stays unshipped. A face-mask/window-corrected all-family
  tile scan (exact-gray face mask, measured 16x16 windows, 4bpp/8bpp x 8x8/8x16/
  16x8/16x16, both flips, BG face {66,82} / OBJ face {10,244}, plus a x2-downscaled
  8x8-art variant) finds no VRAM tile block reproducing the typed glyphs: with the
  OAM fact (glyphs BG-rendered) and the carrier resident below the tile region at
  0x600 (unreachable by tile fetch), the glyph dst/rendering path is unidentified
  by any VRAM scan. Blockers unchanged plus that one: arg5 provenance / code->slice
  rule, the +base literal, the narrow-atlas index semantics, the glyph dst path.
  Addendum 4 (2026-12-14), the watchpoint trace: ramwp WPs fire on IO and EWRAM
  (the earlier dead-WP reading was a wrong address space plus over-arming
  saturation; VRAM read WPs are silent, so VRAM read tracing is void here). The
  name-buffer writer is the byte-copy loop ROM 0x00A460-0x00A46C (lr 0x036FDD
  chars 1-3, lr 0x036F31 overflow; scene-init blank fill pc 0x07E040/0x07B014 at
  f775; counter slot +4 ticks pc 0x037132). The pill printer's fetch is the read
  burst pc 0x040EBC/0x040EFA/0x040FB0/0x040FF4 (+0x043286 in width helper
  0x43280): it builds the {code16, x8, y8} stride-4 record table at printer+4
  (cap 0x2f; fields +0xC4/+0xC6 x/y base, +0xC8 width-mul, +0xCC pitch, +0xCE
  y-halved) and holds no dispatch bl. The blit 0x726C set path 0x7358 reads its
  source POSITIONALLY - [sp+0x58] + i*64 per loop index, byte+base([sp+0x84])
  remap, DMA 64 B to 0x06000000+(arg1+arg3+i)*64 - so any code-indexing is
  caller-side and the caller stays the blocker, with the +base literal, the
  narrow-atlas index semantics and the dst arg values still unpinned. Blocked
  again; zero ROM/text/stage change; pitch rows unshipped.

  Addendum 5 (2026-12-14, run 6): three of the five pins landed. Method: pass-130
  live vramfull diff (f1100 vs f1180/f1200) over the whole 0x18000 window; VRAM
  WRITE watchpoints (new fact: mGBA write-watchpoints DO fire on VRAM - the
  silence in docs/re/ramwp.md is read-watchpoints only); EWRAM write watchpoints
  on the SRCBUF head; wr1169/wr1180 wram-region dumps for SRCBUF vs VRAM band
  alignment; frame-boundary DMA scan (tools/dmawatch.py, negative).

  Pin 1 (pill caller) PINNED: the pill glyph rows go to blit 0x726C from the
  function at 0x48E4 - `bl 0x726C` at 0x4918. The wrapper at 0x4930 calls blit2
  0x7594 (lr 0x4963, x1 per repaint), not blit1, for the rows; 0x49C4 (F) is not
  the caller either - F's own DMA loop at 0x4CCA uploads 32 uniform stripe tiles
  (00 F0 nibbles, EWRAM 0x020319A8+i*64 -> VRAM 0x0600F000+i*64, one burst per
  press) = plate/keyboard surface, not glyphs. Record object at the blit1 hits:
  P/rec 0x0201C7E4 at [sp+0x60]/[sp+0x74], srcbuf arg [sp+0x88] = 0x020329B8,
  arg1 = 0x300, arg3 = 0, row count 2.

  Pin 2 (arg5 provenance + code->slice) NEW BLOCKER, narrowed: SRCBUF = EWRAM
  0x020329B8, row stride 0x1000, 2 rows; the glyph band is staged at row+0x27..
  by the input-path word store pc 0x00A4D4 (`stm r0!,{r1}`, lr 0x042C87, frame
  ROM pointers 0x0803FE77/0x080784E7, IWRAM stack 0x03007D44), x1 per press in
  an 8-byte window, with a companion printer-side store pc 0x42C0A x1 per press.
  The VRAM glyph band is byte-identical to SRCBUF+0x27 at both f1169 and f1180
  (single staging copy; the earlier "double staging" reading was a window
  artifact). The code->atlas-slice index rule is still unpinned; the search
  space is now the source load feeding the 0xA4D4 helper chain (helpers 0xA460
  byte copy / 0xA490 word copy / 0xA4CC word store) plus 0x42C0A. Positional-vs-
  code is NOT screen-separable on tools/routes/name_entry_type.txt (all six
  presses are code 0x82CA); the next probe is a distinct-code route (cursor move
  between presses) watching which band slot changes per press.

  Pin 3 ([blit_sp+0x84] base literal) PINNED (measured): 0 on every one of the
  17 pill CLEAR hits (f1169). The pill takes the CLEAR path (flag bit7 = 0 ->
  0x72AE), so the SET path's byte+base remap at 0x7358 never runs on the pill;
  the base literal is a SET-path-only value and measures 0 here.

  Pin 4 (glyph dst path identity) PINNED on the dst side: the on-screen pill
  glyph pixels are 4bpp BG tile data in the VRAM band 0x0600C427.. (row-0 span
  0x0600C000+; row-1 span 0x0600D000+ per the blit1 frame), NOT under the
  carrier at 0x0600 (the carrier stays irrelevant to tile fetch). The f1100->
  f1200 vramfull diff is 235 B at 0x0600C427..0x0600C512, nibbles {0,7,8,9},
  byte-identical to SRCBUF+0x27.. The write channel is a new sub-blocker: VRAM
  write-watchpoint hits cluster pc 0x732A-0x7342 at halfword addresses stepping
  2 (C426, C428, ...), but blit1's CLEAR row DMA (linear SAD+i -> DAD+i, SAD =
  0x020329B8+row*0x1000, DAD = 0x60000000+row*0x1000+0xC000) cannot map
  SAD+0x27 -> DAD+0x427, the frame-boundary DMA scan finds no DMA with DAD in
  C000-D000, and the candidate alternate src bases (0x020325B8/0x02032DB8/
  0x020339B8) are all zero at f1169. Candidates left: blit2 via DMA2, a CPU
  halfword store from the printer family (0x42C0A), or an unobserved blit1
  branch. Next probe: watchpoint writes on the 0x020329B8 row at pc 0x42C0A/
  0x4918 with a VRAM write-watch on C426 armed together (<=4).

  Pin 5 (composer narrow-atlas index semantics) OPEN, blocker defined: the
  composer family is pinned in docs (composer 0x040744, glyph composer 0x0408F0,
  pill fetch burst 0x040EBC); docs/re/graphics.md, kana-atlas.md and
  text-tables.tsv carry no record of the narrow index rule (grep negative). A
  static window at 0x40EA6-0x40EB4 shows a candidate index computation
  (sign-extended 16-bit field scaled <<5 then OR-ed into a masked code) but it
  is unverified and does not name the narrow atlas. Next probe: compare the
  printer control fields (+0xC8 width-mul, +0xCC pitch, +0xCE y-halved) between
  a body-text render and a pill render via write-watchpoints on the printer
  record, then follow the atlas fetch index from the fetch burst.

  Repaint status: unchanged - BLOCKED on pin 2 (code->slice) and pin 5 (narrow
  index); pin 4's write channel is a sub-blocker but not a repaint blocker (the
  dst band and its source are known). Pitch rows 7321028/225542 stay UNSHIPPED.

  Addendum 6 (2026-12-14, run 7): both probes ran on the new distinct-code
  route. Pin 2's positional-vs-code question is RESOLVED - the band art is
  CODE-derived - but the exact code->art formula stays open; pin 5 stays open
  with the printer control fields ruled out as the index carrier. The §6
  scratch repaint proof is NOT attempted (gated on both pins resolving with
  evidence). No ROM/text/stage change; pitch rows stay UNSHIPPED. Method: new
  route tools/routes/name_entry_distinct.txt types six DIFFERENT glyphs (a R a
  R a R a R a R a; the composer computes code = col(+0x1E) + row(+0x1F)*15 off
  the hiragana mode table 0x086880B4, so each R advances col and the next A
  types the following entry). Observed codes (A1 trace, name-input watchpoint
  0x0202A9AE:8): ぬ 0x82CA idx 62, ね 0x82CB idx 63, の 0x82CC idx 64, わ 0x82ED
  idx 65, っ 0x82C1 idx 90 (the 4th R jumped the cursor (5,4)->(0,6), idx
  0+6*15=90). Probes: tools/glyphsrc.py (ramwp harness + stack/art-chain dumps)
  for the SRCBUF band write-watchpoints and the printer control fields; logs in
  work/run7/ (distinct_band.log, distinct_band_wide.log, distinct_pillctl.log).

  Pin 2 (code->slice): positional-vs-code RESOLVED as CODE-derived. Slot 3 is
  the discriminator - the only slot that takes two different codes at the SAME
  position: press 4 types わ (0x82ED, idx 65), press 5 types っ (0x82C1, idx
  90), both into slot 3. The wide SRCBUF write-watch (128 WP from 0x020329B8,
  span ..0x02032BB8; work/run7/distinct_band_wide.log) on the two staging
  frames (f1275 = わ, f1311 = っ) shows the slot-3 cell region 0x02032AFC..
  0x02032B94 filled with わ glyph art (4bpp pixels 07900000 / 98988000 /
  08990007 ...) but blank with っ (00000000, or edge-only 00000007 / 00000008);
  26 addresses differ, all in that region. Position constant, code changed,
  band art changed -> the code drives the art, not the slot. (The narrow 64-WP
  watch from 0x020329D8, distinct_band.log, misses it - the slot-3 cell sits
  above its 0x02032AD4 top.) Caveat: っ is a small kana, so "blank cell" could
  be a small-kana special case rather than the index rule; causality is
  code-driven either way (position is the controlled constant). What stays
  OPEN: the exact code->art-cell formula - the band is COMPUTED, not a
  verbatim 64-byte ROM-slice copy. Per press the band is re-staged whole by two
  CPU stores: the ART writer 0x42C0A (str r0,[r2]; function 1 packs/masks/
  accumulates the record fields [r3]) and the CLEAR fill helper 0xA4D4 (stm
  r0!,{r1}, called from 0xA4CC, fills 0), clear-then-write order. This CORRECTS
  addendum 5, which conflated the two: 0xA4D4 is the CLEAR (fills 0, x1/press,
  lr 0x042C87), 0x42C0A is the art writer (x1/press). Function 1's [r3] ->
  ROM-art source indexing is not traced.

  Pin 5 (narrow index): OPEN; the printer control fields are ruled out as the
  per-glyph index carrier. Write-watch on 6 fields from 0x0201C8A8 (printer
  0x0201C7E4: +0xC4/+0xC6 x/y base, +0xC8 width-mul, +0xCC pitch, +0xCE
  y-halved) over the typing window (work/run7/distinct_pillctl.log, f1000-
  1340): ONLY +0xC8 (0x0201C8AC) is written - 336 hits, all pc 0x008EE8 (strb,
  lr 0x00AB45), constant value 0x0C (width-mul 12), a per-frame refresh
  (old=new=0x0C every frame). +0xCC and +0xCE are never written during typing
  (set once at surface creation before f1000, or not at all in-window). The
  fields do not vary per glyph or press, so they cannot carry a per-glyph
  narrow-atlas index; the 0x40EA6-0x40EB4 candidate is neither verified nor
  refuted by them (these fields do not feed it directly). NOTE: only the pill
  surface was watched - a body-text comparison run was not cut, but the pill
  fields being static during typing already rules them out as the index
  carrier. The fetch-burst atlas index (0x40EBC / 0x40EFA / 0x40FB0 / 0x40FF4)
  remains untraced.

  Repaint status: BLOCKED - pin 2's exact formula and pin 5 both open; the §6
  scratch proof is NOT attempted (gated on both pins). Pitch rows 7321028/
  225542 stay UNSHIPPED. Next probes: for pin 2, trace function 1's [r3]
  source (the record->ROM-art read feeding 0x42C0A); for pin 5, watch the
  fetch-burst tile-index registers at 0x40EBC/0x40EFA/0x40FB0/0x40FF4 on a
  body-text surface vs the pill (read-side - needs a different harness than
  write-watchpoints), or trace the printer record's glyph-index field.

  Addendum 7 (2026-12-14, run 8) - blank pair reproduced, verbatim-slice
  premise byte-level dead, producer fill + composite writer pinned; formula
  blocker narrows to the art-source read. Wide SRCBUF watch (128 WP from
  0x020329B8) on the distinct-code route: press 4 (f1275, wa 0x82ED) fills
  the slot-3 cell 0x02032AFC.. with art words 07900000 08900000 79999000
  98988000 89900007 88990008 08990008; press 5 (f1311, tsu 0x82C1) writes
  ONLY zeros + edge words to the same region -> blank reproduced (clear fill
  0x0800A4D4 zeroes the band each press before art writes). The wa words are
  NOT a verbatim ROM slice: le / byte-reversed / nibble-swapped / nibble-
  swapped-reversed / nibble-stream hi+lo / 8bpp unpack both orders / row- and
  column-major permutations all search NONE in the 16 MB cart, and absent
  from EWRAM+IWRAM+VRAM hexdumps at the clear-stage hit (pre-read caveat:
  an art-writer-hit dump is the next probe). A094 pinned exactly (0x0800A094:
  bankbase = u32[0x0201D9B4+(x>>28)*4]; return bankbase + u32[bankbase +
  (x&0xFFFF)*4]) BUT runtime 0x0201D9B4 = 0x00007D20 (invalid base) -> the
  desc/A094 leg is not live on the pill path as assumed. code->atlas idx
  table pinned OFFLINE: bsearch 0x08688A44, 1224 (code u16, idx u16) entries:
  0x82CA->214, 0x82CB->215, 0x82CC->216, 0x82ED->249, 0x82C1->205; neighbors
  consecutive -> tsu's 205 allocated -> blank = empty wide-atlas slice for
  small kana, not a table gap (run 7's 62/63/64/65/90 are hiragana-mode-table
  positions off 0x086880B4, a different index space). Function 1 =
  0x0804293C (lr=0x41CF3 from the bl at 0x41CEE); per-cell u16 idx CACHE at
  printer base+0xF88 (r6 = row*64+col*2), miss -> bl 0x42CB4 (bitmask walk
  u32[base+8+(i>>5)*4], count=ldrsh[base+2]) -> strh; writer 0x42BE0-0x42C06
  composites stack words under mask table ROM 0x08689DA8 (nibble masks
  0x000F..0xF000000), str r0,[r2] at 0x42C06 (mGBA pc 0x42C0A = post-store).
  Record object 0x0201C7E4 / artptr field 0x0201C7EC: ZERO writes over
  typing -> the rec is static; the index lives in the base+0xF88 cache +
  fetch queue. 0x0201C8BC/CC/DC stride-0x10 per-frame strb pc 0x008EE8
  (0x0E/0x10/0x12) = same refresh family as run 7's 0x0201C8AC 0x0C: ruled
  out as carriers. PRODUCER FILL pinned (disasm 0x40E90-0x40EEC): the
  {code16,x8,y8} stride-4 table at printer+4 (cap 0x2f, cmp r1,#0x2f at
  0x40EC2) fills per glyph as x8 = printer[0xC4]+x, y8 = printer[0xC6]+y
  (strb [r10,#2]/[r10,#3]), r5 = (r5&0xFFFF0000)|code16, queue push bl
  0x43280; 0xC4/0xC6 are x/y bases, pitch/offset feed the fill downstream.
  REFUTED (corrects addendum 6's candidate note): 0x40EA6-0x40EB4 is NOT the
  atlas index - it is the coordinate-rounding path (round(i16/2):
  lsl/asr/lsrs/adds/lsls/lsrs, OR-ed into r5 high bits, gated on bit1 of the
  u16 at [sp+4] = half-width flag); same round form in function 1 prologue
  0x4294E-0x42956. Pin 5 stays OPEN (burst chain above is the PRODUCER; the
  consumer tile-index + a body-text comparison run remain). Pin 2 formula
  PARTIAL: open leg = the art-source read; next probes: art-writer-hit mem
  dump (hits beyond the ~128 clear fills/press), disasm around the bsearch
  pool ref 0x080435FC (its only ROM ref), live bankbase catch. Repaint proof
  still gated; pitch rows UNSHIPPED.
  Tail pins (run 8, same commit series): bsearch caller = 0x080435CC (only
  reader of 0x08688A44; round-mid loop, hit -> ldrh [r0,#2]); 0x42CB4 =
  occupancy gap walk over u32[base+8+..] (never touches pixels); 0x43280 =
  glyph-class predicate ((c+0x7F)&0xFF<=0x1E or (c+0x20)&0xFF<=0xF), the
  half-width gate behind the producer's bit1 test. Source-leg blocker:
  staged wide art matches NO verbatim transform of ROM data (tools/
  bandbytes.py 12-perm set: le/rev/nibswap/nibstream/colmajor/planar msb+
  lsb x fwd+rev: all NONE in the 16 MB cart on f1275 AND f1311); remaining
  hypotheses = compressed atlas, staging-time palette-domain remap, or
  transient decoded copy - each needs the art-writer-hit mem dump or a
  codec trace. Pin 5 consumer index likewise untraced (0x40E90-0x40EEC is
  producer-only; no body-text comparison run cut). Repaint proof NOT
  attempted per contract; pitch rows UNSHIPPED.

  Addendum 8 (2026-12-14, run 9) - PIN 2 RESOLVED: the art-source read is a
  verbatim ROM nibble window under a staging-time palette remap. Method: writer
  pc-gated (0x08042C0A) SRC capture on the distinct route (work/run9/
  a1_src.log, 156 hits). Glyph record on IWRAM stack (rec[0]=x px, rec[2]=y px,
  rec[4]=w=12, rec[6]=h, rec[8]=P ROM art slice, rec[0xC]=row bound, rec[0x12]=
  palette parameter); src = P + 6*row + (r9>>4) - 4 (6 = round(w/2) row stride);
  5-byte window, nibbles lo->hi per byte, hi(b0) discarded; staged nibble =
  (src nibble != 0 ? src nibble + R : 0), R = (rec[0x12]*3+6)&0xF (=6). Numeric
  bit-exact check HIT 49-64. Run 8 hypothesis (2) CONFIRMED; (1) compressed
  atlas and (3) transient decoded copy DEAD (source = ROM cart window-wise).
  Explains bandbytes NONE (staged = source+6, never verbatim). P triple observed
  (0x087F7B24/91EC/97D4, all ROM); idx->P walks a table (non-uniform diffs) -
  thin leg. HARNESS BUG FOUND+FIXED (glyphsrc.py hexdump RAM branch double-
  indexed s.u8[off+i]; run-7+ RAM hexdumps corrupt from byte 1; rd_u32/ROM
  dumps/bandbytes word results unaffected). Bankbase catch + pin 5 consumer:
  in progress, see pass-137 entry.

  Addendum 9 (2026-12-14, run 9) - PIN 5 CONSUMER RULE RESOLVED, BODY LEG OPEN:
  full-cart BL-xref: bsearch 0x080435CC has exactly five callers
  (0x08002260/0x08028D7C/0x080405B2/0x08040D30/0x0804124C); the printer family
  holds two queue-reading passes over printer+4 {code16,x8,y8} (measure/
  position 0x08040D00-0x08040D90, render 0x080411E0-0x080412B2) - single
  consumer family. Render-pass rule: code > 0xFF -> w=h=12, src = A094(2) base
  + 72*bsearch(code); code <= 0xFF -> w=6,h=12, src = A094(5) base + 36*code;
  flag bytes stack[0xC]/stack[0x12] from printer u8/i16 fields; copy from the
  stack frame. NO surface-class term in the index computation: same code on
  any printer-fed surface gets identical src+dims, so the pill-vs-body tile-
  index divergence is a proven negative at code level; the visible divergence
  lives in producer advance/pitch and source tone domain. Body-surface byte
  comparison OPEN (tighter blocker): f1400 distinct-route dump shows pill band
  chunks at 0xC020/0xC060 (tones {0,7,8,9}, = staged SRCBUF verbatim) plus a
  1-bit-tone {0,7} region at 0xE000-0xE060/0xE480/0xE4A0 that is neither
  verbatim ROM nor a +R remap of a 4-tone source - a second 1-bit atlas on an
  unlocated path; map-grid identification inconclusive (no clean pill run in
  any of 16 candidates; 0xC427 band absent from the idle dump; BG2CNT 0x1E4C
  charbase decodes out of legal range). Repaint gate NOT met (body leg open):
  §6 scratch proof NOT attempted; pitch rows 7321028/225542 UNSHIPPED. Also
  noted for any future repaint: the narrow carrier covers only codes <= 0xFF -
  full-width name codes have no narrow slice in this scheme. Details: pass-137
  entry Probe B section.

  Addendum 10 (2026-12-14, run 10) - LEG A EXPRESSIBILITY: EVERY MODE EMITS
  CODES > 0xFF, NARROW NAME INEXPRESSIBLE AS AN INDEX/ADVANCE PATCH: leg A
  reads the three composer pools from the base ROM (tools/composer_pools.py,
  pass-100 addresses; 98-entry gap span, SJIS lead-byte filter): hiragana
  @0x086880B4 0x8140..0x82F1, katakana @0x08688178 0x8140..0x8393, alnum
  @0x0868823C 0x8140..0x8443 (full-width latin + punct) - 97 SJIS codes each,
  ZERO codes <= 0xFF in any pool. The composer is a single function indexing
  the active mode table (run 7: code = col+(0x1E)+row+(0x1F)*15; run 7's
  name-buffer watchpoint 0x0202A9AE confirmed stored code = pool code), so no
  mode can store a code <= 0xFF. With pin 5's render rule (code > 0xFF -> wide
  w=h=12 A094(2)+72*bsearch; code <= 0xFF -> narrow w=6 A094(5)+36*code), the
  narrow carrier never engages for a name: "narrow body art in the pill" is
  INEXPRESSIBLE as an index/advance patch. Options: (a) render-time code remap
  - blocked, no narrow art exists for those shapes; (b) author new narrow art
  - the only real route, new-graphics scope; (c) accept wide - zero work,
  recommended. §6 scratch proof stays gated (not attempted). The latin/digits
  watchpoint is subsumed by the static read (pool = exhaustive code source).

  Leg B (run 10, tools/dump_tones.py on work/run9/vram_pill.bin --tones 0,70):
  the run-9 {0,7}-nibble regions are byte {0x00,0x70} period-2 stripe fills
  (0xE000 len 0x80 `70 00 70 00...`; 0xE47C len 0x44 = the 0xE480/0xE4A0
  flags; 0x157E1 sparse background), NOT glyph atlases; the surrounding
  0xC1D1-0xE000 span is background dither (one 0x08 byte in 0x00, 0.76% hi
  density - run 9's "large 2-tone region" was background+stripe sharing byte
  values). NO 1-bit glyph atlas is resident. Orthogonal to the name verdict:
  pin 5 (no surface-class term) + leg A (all name codes wide) close the body
  leg regardless of any second atlas; run 9's map-write route was not needed.
  Details: pass-138 entry.

  Addendum 11 (2026-12-14, run 11) - USER RULING: RENDER-TIME REMAP. The user
  chose addendum 10's option (a), reframed: remap the name surface's full-width
  latin/digit/symbol codes to ASCII at render, so latin names render in the body
  narrow font (w=6, A094(5)+36*code); kana stay wide (accepted residual); the save
  keeps full-width codes. STEP 1: tools/remap_table.py derives 78 full-width->ASCII
  codes from the three composer pools (hiragana/katakana 12 map + 85 kana stay each,
  alnum 87 map + 10 symbol stay; dedup 78). STEP 2 site: remap code16 at the
  producer queue-fill (0x40DF0, type==1 dispatch 0x43234) so the measure
  (0x40D0E/0x40D1A) and render (0x41212/0x41236) passes read the remapped code from
  the same queue; gate = type==1 + value-conditional (only the 78 codes, sole source
  = name composer). Narrow-carrier ASCII evidence: both passes special-case
  code==0x20 (ASCII space) beside 0x8140. tools/callerscan.py corrects blsites.py's
   J1=0 blind spot. STEP 3 scratch proof ATTEMPTED - tools/name_remap_patch.py builds
   trampoline 0x08FF26C8 + 772-entry table 0x08FF27C8 + hook 0x08043254 and applies to a
   scratch ROM, but the patched pill renders BLANK vs the baseline wide glyphs. Static +
   WRAM narrowing: narrow-carrier Latin art CONFIRMED present (A094(5) base 0x0880C57C,
   slot 0x41 has glyph nibbles, space 0x20 blank) and glyph-table set idx2 narrow fields
   SET (6x12/36/C5) and the trampoline table-index verified, so the blank localizes to
   the narrow render/stage/pitch path (measure 0x40CBC / composite   0x41C60 / pill stage SRCBUF+0x27 stride / producer advance 0x43280) - proof NOT met. Details: pass-139 entry.

  Addendum 12 (2026-12-15, run 13) - THE PRODUCER-QUEUE REMAP SITE IS INVALID
  ON THREE GROUNDS; run 14 dispatched bounded on watchpoint evidence: run 13
  re-sited the trampoline and found (disasm): the producer 0x40DF0 gates on
  bit0 of [record+0xF4], its epilogue 0x40FFE stores the glyph count u32 at
  [record+0] + sets bit2 dirty, and fills the queue via a moving r10 (+4/glyph);
  the pipeline driver 0x42E60 gates stages on bit0 of [r4+8], loads the record
  from [r4+4], dispatching measure 0x40CBC / render 0x41100; render 0x41100
  jump-tables on [r6+0] modes 0-4, and measure reads record+4 while render
  reads record+0xC; the pill caller 0x48E4 is a static blit wrapper (stride-28
  table via 0x79618 -> blit 0x726C), not the text path. Invalidity grounds:
  (1) the dispatch is generic per-object-type, not name-scoped - no
  name-specific caller-side copy exists to hook without scene-object RE;
  (2) even the zeroed-table no-op trampoline perturbs the UI to a third state
  (no Name bar + empty pill) - site fragility, prime suspect the [record+0]
  count walk; (3) queue-offset mismatch - the remap at record+4 may never
  reach the render's queue at record+0xC. Candidate fix landed: cnt==0 guard
  in the trampoline walk (cmp/beq; the do-while underflows 0 -> 0xFFFFFFFF
  when the producer fills no entries and still returns 1) - unverified, run
  14 STEP 1 watchpoints settle the queue truth + no-op root cause + count
  semantics before STEP 2 fixes to the evidence; no-op must return to the
  unpatched state as the regression gate. HALT condition: if the site still
  cannot be made side-effect-free and correct after STEP 1 evidence, stop -
  the re-site / new narrow art / accept-wide fork goes to the user. Details:
  pass-140 entry.

  Addendum 13 (2026-12-15, run 14) - HALT: THE HOOK PATH ITSELF IS THE
  POISON; the producer-queue site is invalid on a fourth ground: run 14 ran
  the bounded dispatch to its HALT condition. STEP 1 watchpoints: the queue
  region (0x0202FA68 x64 wp) store-PC family is IDENTICAL base vs full
  (0x00A4D4 stm fill x64, 0x40696 strh +4 x30, 0x40A9E x21, 0x405F2 x5,
  0x404F2/F4 x2, 0x40B44, 0x402CE str +0xC, 0x4066E/0x40672) - the guarded
  walk adds/removes no queue store sites; the divergence is upstream of
  queue content. The source-buffer watch (0x0202A9F8 x32) shows identical
  press-driven copy families. The glyph-band watch (0x020329DC) gives the
  per-press composite signature: base = 8 hits (4 presses x [stm clear
  0x00A4D4 lr=0x042C87 + art word 0x79000000 0x042C0A lr=0x041CF3]); min2 =
  2 hits (render-copy family, wrong frames); min3 = 0 hits (the composite
  never runs). STEP 2: the cnt==0 guard fix still renders the BLANK pill.
  STEP 3: the zero-table no-op control FAILS the regression gate (blank
  pill vs base wide) - the hook's presence alone perturbs the scene. The
  form ladder (full-guarded / no-op / min / min2 / min3-tail / min3 re-hooked
  to a second dead cave 0x08FC0000) ALL diverge: lr eliminated (min3 is
  fully register-transparent - hook bl leaves lr=0x43259|1 = base value,
  tail b writes nothing, producer epilogue returns to 0x43258 base-identical
  - and still diverges); cave bytes/location eliminated (0x08FF26C8 is dead
  zero in JP, zero run 0xFB4488..end; no LE/BE ref to it; cave-move
  discriminator diverges identically); hook bytes as data eliminated (no
  LE/BE ref to 0x08043253-58). The only remaining axis = the fetch path /
  cycle count at the dispatch (extra bl-to-cave + branch per type-1
  dispatch): the site is PATH-SENSITIVE; no in-place hook at 0x43254 can be
  made side-effect-free. Verdict: site invalid on four grounds; pass-139/140
  patch rows RETIRED (the 0x43254 hook must not ship); no scene-object RE
  (HALT-forbidden); fork to the user: (A) re-site the remap (render-read
  record+0xC consumer / scene-object copy), (B) new narrow-art leg (body
  narrow carrier confirmed present, pass-139), (C) accept-wide residual.
  Probe: tools/tramp_probe_build.py (min2/min3 builder + --rehook cave-move
  discriminator). Details: pass-141 entry.
  Addendum 14 (2026-12-15, run 15 interim) - THE IN-PLACE PRINTER-WINDOW SITE IS
  A PILL NO-OP. Two encoder bugs fixed en route (T1 BL has no J bits: hw2 =
  0xF800|imm11; helper literal loads are imm8*4-scaled - the pairs ldr was
  reading the END word, so every code passed through). With both fixed, pat3
  pill crops are pixel-identical to base and the producer queue 0x0202FFB8
  ({0x8276, x 0x83+0xE*i, y 0x19} x6, wide pitch) shows NO write-back; a f1300
  poke of the queue to code 0x57 is overwritten by the producer and changes
  nothing; ramwp READ watch on 0x0202FFB8 over f1150-1350 = 0 hits => the queue
  is unread while the pill displays. The pill band is static VRAM staged on
  dirty by fn1 0x0804293C + writer 0x08042BE0 (pass-136); measure 0x40D00-0x40D90
  and render 0x411E0-0x412B2 are a different printer instance, off the pill's
  consumption path. Re-site per the status "Resume here": composer output fill,
  name-scoped. Details: pass-142 entry.
  (Banner, run 16: addendum 14's two negatives - "queue is unread while the
  pill displays" and "measure/render window is a different printer instance off
  the pill's consumption path" - are VOID; ramwp --from N fails to arm and the
  measure window reads the queue per press (0x40D12/0x40D32). See addendum 15
  and pass-143. The encoder fixes and the 111-code table stand.)
  Addendum 15 (2026-12-15, run 16) - CONSUMER CHAIN PINNED; POOL-DATA RESITE IS
  NAME-SCOPED BUT STRUCTURALLY BLOCKED. Chain: composer caller 0x08036F80 (ONE
  literal ref per pool = single reader; ROM-wide scan) -> byte-copy helper
  0x00A464 copies the pool entry's TWO bytes verbatim per press into the input
  slot STRING 0x0202A9AE (write pc 0x00A46C lr 0x037009) -> producer
  0x40E90-0x40FB8 parses the string (non-lead byte = 1-byte glyph, SJIS lead
  pair = 2 bytes, 0x00 = terminator; ldrb 0x40EBC/0x40EFA/0x40FB0 + predicate
  0x43280) -> queue 0x0202FFB8 (strh 0x40FB8 per press) -> measure window reads
  the queue per press (0x40D12/0x40D32, lr 0x42E93): run 15's "queue unread" is
  VOID - ramwp --from N fails to arm, all run-16 watches use --from 0. bsearch
  0x08688A44 = 0 hits on the name route; fn1 reads neither slot nor queue; its
  input is the idx cache printer+0xF88 (fill site unwatched - run 17). Pool-data
  remap (111 entries, tools/pool_remap.py: alnum 87 + 12+12 fullwidth-space per
  NFKC rule) is name-scoped (static single reader + menu-route pool read watch
  0 hits) but BLOCKED: the fixed 2-byte-per-press copy cannot emit a
  1-byte-per-press ASCII string - a 0x00 second byte terminates the name
  (on-screen: ONE glyph + cursor, f1270) and any other second byte adds a
  spurious glyph. The value-conditional remap needs a CODE edit at helper
  0x00A464 or caller tail 0x36FD4-0x37008: room audit + bl-caller scan of the
  helper = run 17's first bounded step. Details: pass-143 entry.
  Addendum 16 (2026-12-15, run 17) - IN-PLACE EDIT SITES RULED OUT; THE
  TRUNCATION IS ROOT-CAUSED. Helper 0x0800A460 is SHARED (>=4 BL callers:
  0x080002F2 / 0x08003000 / 0x08018F32 / 0x0801D9BA+, scan truncated) ->
  helper edit dead; the composer-caller tail 0x36FD4-0x37008 is densely packed
  (~0x34 B across three mode tails) -> in-place edit dead; and conditional-
  length alone is insufficient: the DST stride is hardcoded cursor*2 (lsls #1
  in all three mode blocks), so a 1-byte write leaves a 0x00 odd-offset byte
  that the producer's NUL-terminated byte-string parse (0x40E90-0x40FB8,
  predicate 0x43280) reads as terminator -> one glyph + cursor (run 16's
  observation, root-caused here). Addendum 15's proposed edit sites (helper /
  caller tail) are SUPERSEDED. Viable forms left: a variable-stride free-space
  hook at the composer caller 0x36F80 (byte-offset counter, +1 mapped / +2
  kana), or a queue-level code16 remap now that the measure window is confirmed
  on-path (0x40D12/0x40D32) - but the idx-cache fill link (printer+0xF88, fn1's
  input) is still unwatched. Details: pass-144 entry.

### 17. Pass 145 (run 18, 2026-12-15): the idx cache IS the producer queue; the queue-level code16 remap is the form and renders narrow on the pill

STEP 0 closed the link: the "idx cache" at printer 0x0202F030 + 0xF88 = 0x0202FFB8 is
the producer 0x08040DF0's queue, written per press by `strh r1,[r0]` at 0x08040FB8 (the
only writer ROM-side; measure window 0x08040D00 reads the same records). So idx-cache
<- queue code16 -> the queue-level remap is viable: buffer/save stay WIDE, zero
save-side change, old saves render narrow through the same chain. Hook = BL-target swap
at the dispatcher kind-1 leg 0x08043254 (the producer has no BL caller ROM-wide) into
a cave that tail-calls the producer (r0=r2), parks its return flag in the verified-free
scratch word 0x0202A9E0 (base+0x38 = relocated confirmed-copy window; the live input
slots are base+0x06..0x0D), then walks 6 records x 2B rewriting table hits to ASCII.
Cave mechanics pinned on hardware: Thumb BL range is +/-2MB (keystone's long-range bl
is an undefined-instruction form; game samples pin hw1=0xF000|(S<<10)|imm10,
hw2=0xF800|imm11), and cave/pool starts must be word-aligned (odd start straddles a
halfword; 2-mod-4 start truncates ldr-literal word imms -> pool ldr points mid-code).
Final: cave 0x0816AC88 (4-aligned 390B zero run, 0 refs), table 0x08E2246C (inert
freespace region, ldr-reached). Zeroed-table no-op gate GREEN (pixel-identical f1400 +
queue pattern identical). Real table (78 pairs deduped): pill renders NARROW glyphs,
diff vs base = pill band only; kana route pixel-identical (wide by ruling). Residual:
commit-dialog / save-reload / rank-record legs unobserved on this 3-slot scratch
(commit route never reaches the dialog inside 2400 frames); the dialog/save source is
the confirmed buffer and stays WIDE by design of this form - whether the dialog line
reads buffer or queue needs a doubling-patched scratch ROM. Not shipped.

> **VOID IN PART (run 19, pass-146):** the dialog half of the residual above is
> answered and voided: on the doubling-patched English scratch the confirm dialog's
> name line renders NARROW on base and patched alike (pixel-identical at f1460) -
> the English dialog name field was already narrow and is not a queue consumer at
> draw time, so pill-narrow + dialog-narrow is consistent and no second hook is
> needed. The save half stands: confirmed buffer / save codes stay WIDE, untouched.
> See pass-146 for the 6-glyph entry proof and the file-select/rank-record residual.

### 18. Pass 146 (run 19, 2026-12-15): doubling-patched English scratch - six narrow glyphs end to end; the dialog name line was already NARROW (consistent); file-select/rank-record residual

Scratch = `build/Hikaru no Go 2 (English).gba` copy + queue_hook pokes (real table).
Pre-poke asserts green on the English ROM: site 0x08043254 = fdf7ccfd; producer
0x40DF0-0x40FC0 / measure 0x40D00-0x40D90 / dispatcher 0x43234-0x43260 byte-identical
to Japan; cave 0x0816AC88+390 and table 0x08E2246C+7776 still zero with 0 xrefs
(overlay tail 0xFB4488 + gfx stages did not touch them); pools identical -> 78 pairs
transfer. No-op gate GREEN on the English ROM (pixel-identical f1400 vs unpoked).

Proof legs: (a) entry name_alnum6 f1400 = SIX narrow glyphs + cursor, no truncation;
(b) confirm dialog (name_commit6 frame map: typed ~f1274, OK light f1314-f1344, dialog
~f1414, name line f1440-f1500, accept f1506, flash f1530-f1580, menu ~f1650): the
name line renders NARROW on base AND patched, pixel-identical between them -> dialog
name field already narrow on the English ROM, not a queue consumer at draw time,
pill-narrow + dialog-narrow CONSISTENT, no second hook; (c) kana leg pixel-identical
glyphs (wide by ruling) with a 1-frame BOY-ring blink-phase drift from the hook's
cycle cost (harmless, recorded); (d) overflow7_confirm pixel-identical to base (f1
halfword guard unchanged, save side untouched); (e) save side wide by design, r15.sav
boots clean on the patched scratch.

Residual: file-select + rank-record name fields UNOBSERVED - reload_load --sav lands
in name entry (route menu nav misfires with a save present), rankrec --sav misfires
the same on base too (pre-existing), composite commit6+LOAD nav landed on Campaign
menu. Named risk if closed later: a wide-printer file-select over wide save codes
would show pill-narrow + file-select-wide on patched builds (base showed wide+wide).
Not shipped.

> **RESOLVED (run 20, pass-147):** both legs answered with a save present: the
> file-select/LOAD list renders the saved name NARROW on base and patched alike
> (case i - consistent, no extension needed; the named wide-printer risk did not
> materialize), and the rank-record screen carries no player-name field at all
> (leg void). The reload_load "misfire" was save-content dependent: with a recorded
> save the route body verbatim reaches FILE SELECT at f2400. See addendum 19.

### 19. Pass 147 (run 20, 2026-12-15): run 20 verdict - file-select name line NARROW on both ROMs (case i): residual (c) CLOSED; rank record has no player-name field (leg void); save protocol + --sav write-back gotcha

Save-creation protocol on the patched scratch (`scratch_en19_real.gba`): name_commit6
writes the name save, then freeplay_quit (in-match 中断 auto-save) writes a recorded
save. `mgba_run --sav` WRITES THE SRAM BACK AT EXIT, so every leg must run on a
byte-kept copy of the input save (work/nameremap/r20: savA3_keep / savB3_p / savB3_b);
the first protocol iteration shared one file across legs and cross-contaminated it -
rerun clean.

LOAD / file-select leg: `reload_load.txt` body verbatim WITH a recorded save reaches
the FILE SELECT list at f2400. Map pinned (cumulative from boot): title f240; menu
live ~f1200 (CAMPAIGN ring); FREE GAME highlight ~f1400; freeplay entry ~f1800
(NEW GAME cursor); LOAD ~f2000-2200; A ~f2300; FILE SELECT f2400-f2600. The record
name line = 8 narrow body-W cells (8 px cell: 7 px ink + 1 px shadow; references:
wide W = 16 px cell on the base pill, dialog narrow row = same 8 px cell). Patched
vs unpoked base: pixel-identical at f2400/f2600 AND at the interrupt-slot variant
f7500 (diff bbox = (195,113,214,132), the slot-badge region only) -> CASE (i): this
surface renders the saved name NARROW natively on both ROMs; the queue remap neither
changes nor needs to touch it; pill-narrow + dialog-narrow + file-select-narrow is
CONSISTENT. Residual leg CLOSED, no hook extension.

Rank-record leg: rankrec body verbatim with a save present reaches RECORDS by f2800.
The screen carries NO player-name field at all - opponent VS rows + HOLOOO lines +
right panel (portrait / RANK / TOTAL / W-D-L) only - so the leg is VOID: nothing to
observe, nothing to fix (shots r20/rk_p f2800 + right-panel zoom).

Process gotchas that burned this run, now documented in docs/skill-gotchas.md:
(1) `--sav` write-back at exit (above); (2) `work/nameremap/scratch_en19.gba` is the
PLAIN English copy - the patched builds carry the `_noop` / `_real` suffixes (remap
table at file offset 0xE2246C: zero vs `40812000...`); the first sweep of this run
ran the plain file by mistake and read its base-identical frames as evidence. Always
verify the table bytes before trusting a "patched" shot.

Verdict: the narrow-name feature is proven end-to-end on every surface that renders
the name - entry pill (narrow via the queue remap), confirm dialog (natively narrow),
file-select/LOAD list (natively narrow), rank record (no name field). Save side stays
wide by design; old wide saves render through the same chain. Not shipped (ship =
the user's call).

### 20. Pass 153 (2026-12-16): round-8 bug 2 root cause - the cave remaps the CODE but never the X byte; the producer's wide-pitch advance is the remaining knob

Round-8 playtest (after the pass-150 narrow art + the pass-152 6-glyph bound fix): the
name glyphs are narrow body art but the horizontal advance is still doubled - the name
reads stretched. Measured live on the v0.8.1 build (`name_entry_type` f1500): the queue
records' X bytes step 14 px (131/145/159/173/187/201 = `0x83 + 0xE*i`) while body text
steps 7 px; the layout records step 12 vs 6. Addendum 14 already observed
`x = 0x83 + 0xE*i` in the producer queue; this pass pins WHY the shipped cave does not
narrow it, and the fix shape.

PINNED - the blind spot (re-verified against the shipped `tools/queue_hook.py`
CAVE_CODE): the cave's walk (`r5 = 0..20 step 4`, bound `#24` = 6 records) does
`ldrh r0,[r2,r5]` -> table lookup -> `strh r4,[r2,r5]`: it rewrites the code16 at
record+0 and NEVER stores `[r2,r5+2]` (the X byte) or `[r2,r5+3]` (Y). The X byte is
written upstream by the producer's record builder (`0x08040E40-0x08040EE6`:
`strb r0,[r2,#2]` = printer[0xC4] x-base + offset - addendum 7's producer fill) at the
wide 14 px pitch. So the code goes narrow (art swaps to the w=6 carrier) but the advance
stays at the producer's wide 14 px. That single fact IS bug 2 on the queue (pill)
surface: narrow glyphs, doubled spacing. The record shape `{code u16 @+0, X byte @+2,
Y byte @+3}`, stride 4, queue `0x0202FFB8`, is addendum 7/14/17's, re-confirmed here.

FIX SHAPE (hypothesis, scratch-proof gated - do NOT ship on analysis alone, pass 116):
add an X-adjust to the cave that rewrites the advance to the narrow pitch. Simplest
form: after the code walk, a second loop `X_i = base + i*7` (`base` = record 0's
original X byte read once with `ldrb r6,[r2,#2]`; per record `strb` to `[r2+r5+2]`),
keeping the r4-r7 save/restore and the T1-only discipline (verify_cave guard). Two open
legs gate shipping:
1. READ-BACK - do the measure (0x40D00-0x40D90) / render (0x411E0-0x412B2) passes
   CONSUME the record's X byte, or recompute x? The observation (narrow code, wide
   pitch) already proves pitch is NOT derived from the remapped code's width, so the
   wide advance comes from the X byte the producer wrote (or a fixed pitch field the
   cave never touches). If render consumes the queue X byte the cave rewrite lands; if
   measure overwrites X after the producer, the knob is upstream (the producer pitch
   arithmetic, §9's unpinned leg) and the cave rewrite is a no-op. The scratch proof
   decides.
2. CENTERING - if the producer centers the name at wide pitch, `base` is the wide
   centered start; narrowing the advance to 7 px leaves the name shifted left by
   ~len*3.5 px unless base is re-centered. Whether the pill name is centered or
   left-aligned is NOT pinned (x=0x83=131 is neither an obvious left edge nor a computed
   centre for a ~140 px pill) - the proof's crop decides; a re-centre term
   (base += len*7/2) is the fallback.
Edge cases for the proof: short names (the producer pushes trailing spaces that also
remap - pass 150 - so all 6 records carry an X), pure-kana names (wide by ruling -
decide whether kana pitch narrows too or stays), and the layout/blit surface
(dialog/bubble, records step 12 vs 6) is a DIFFERENT producer instance sharing the same
record shape; if the queue fix lands, its pitch writer needs its own pin (addendum 14's
two layout negatives are VOID per the pass-143 ramwp --from fix).

TEST PLAN: scratch ROM (`tools/gfx_scratch.py`) with a modified queue_hook CAVE_CODE,
`name_entry_type` f1500, compare the queue X stride + pill crop vs base; the no-op
control must return to base-identical (the pass-141 regression gate).

### 21. Pass 154 (2026-12-16): round-8 bug 2 fix LANDED - the cave X-adjustment re-lays every remapped record at X = base + i*7; the pill is proven narrow at the byte and pixel level; layout/dialog stays a separate unpinned producer

The §20 fix plan shipped. `tools/queue_hook.py` CAVE_CODE now carries the X-adjustment: after
the code16 walk remaps a record to its ASCII code, `lsrs r4,r5,#2` (i = slot_offset/4),
`lsls r1,r4,#3` / `subs r1,r1,r4` (i*8 - i = i*7), `adds r1,r1,r6` (+ base), `strb r1,[r7,r5]`
(record i's X <- base + i*7). `r6 = ldrb [r2+2]` (record 0's producer X = the left anchor) is
read once before the loop; `r7 = r2+2` (start of the X-byte span). The `strb` sits inside the
match branch, so ONLY remapped (name) records are re-laid - body/keyboard/kana keep the
producer's X. `patches/code_queuehook.tsv` regenerated from the new cave; build.py run from
this tree. Thumb-1 only, inside the existing push/pop; `verify_cave()`'s capstone guard still
rejects v6T2/v7.

Both §20 gating legs resolved by the proof:
- READ-BACK: measure (`0x40D00`) / render (`0x411E0`) CONSUME the record's X byte; they do not
  recompute x from the code's width. The rewrite lands - the queue X stride goes 14 -> 7. (Had
  measure overwritten X after the producer, the stride would have stayed 14.)
- CENTERING: the run is left-anchored (pass-127); base = record 0's producer X = 131 (0x83).
  Narrowing to 7 px keeps rec0 pinned at 131; no re-centering term is needed. Fix X =
  131/138/145/152/159/166 (rec0 unchanged, the rest pulled in); the ~140 px pill crop is
  unaffected, so the §20 re-centre fallback (base += len*7/2) is NOT needed.

Proof (byte + pixel), queue `0x0202FFB8` WRAM at f1500 of `name_entry_type` (six `W`s typed,
code16 = `0x0057`, the narrow carrier, on BOTH sides):
- BASE (v0.8.1): X = 131/145/159/173/187/201 -> stride **14** (narrow code, wide advance = bug 2).
- FIX (pass 154): X = 131/138/145/152/159/166 -> stride **7** (`X_i = 131 + i*7`).
  Dumps `work/qa/namebug2/{base,fix}_wram1500.bin`; scratch `work/gfx/p154/scratch.gba`.
- On-screen: the shipping f1500 pill fuses the six glyphs narrow
  (`work/qa/mgba/Hikaru_no_Go_2__English__gba_f001500.png`) vs the v0.8.1 stretched
  `W W W W W W` (`work/qa/namebug2/Hikaru_no_Go_2__English__gba_f001500.png`); side-by-side
  `work/qa/namebug2/pill_compare.png`.
The code16 are IDENTICAL (`0x0057`) base vs fix - pass 150 fixed the ART, pass 154 fixes the
ADVANCE - so the change is isolated to the pitch writer and nothing else in the record moved.
The pass-141 no-op-control property holds by construction: a sentinel-only table remaps
nothing, so the match branch (and the X-adjustment) never fires and the queue is untouched.

§20 edge cases, settled: short names - the producer's trailing-space pushes also remap (pass
150), so they carry an X and are re-laid at the narrow pitch too (all six records re-laid).
Pure-kana names - the remap never fires for kana (no wide->narrow pair), so they keep the
producer's wide X; kana stays wide, consistent with the wide-kana ruling.

SCOPE / REMAINING: the cave rides the composer object's queue (pill + cursor measure) at the
producer dispatcher `0x08043254`. The layout/blit surface (dialog/bubble) is a DIFFERENT
producer instance sharing the record shape (pass 153 measured its records stepping 12 vs 6 px);
its pitch writer stays UNPINNED (pass 128/129) and is not touched by this cave. A non-composer
surface that still shows the doubled name advance needs its own pin + X-adjustment - the next
name-work item. The fix is unreleased; it rides the next patch (BPS + GitHub await the user's
go).

### 22. Pass 155 (2026-12-16): round-8 bug 2, dialogue half FIXED - the layout producer's full-width cursor advance at 0x40AA0 halves for table-hit codes; the dialog queue steps 6, not 12; the pill queue is byte-identical

Pass 154 fixed the composer queue (the pill). This pass pins and fixes the OTHER surface the
user's round-8 report carried ("name rendering is still double the width ... for dialogues as
an example"): the layout/dialog producer whose records pass 153 measured stepping 12 px vs the
body's 6 - the pitch writer that §21 left UNPINNED.

PIN - two sites in the layout routine (same function family; identical 6-byte prologue
`8e204000504400`):
- `0x4093A` = the wrap-check pitch writer: the 10-byte pitch sequence (movs/lsls/add/movs/
  ldrsh; old bytes `8e20400050440022805e`) computes the advance the x+advance-vs-limit compare
  uses. Trampolined (`014b184700bf01feff08`: ldr r3,[pc,#4]; bx r3; nop; pool 0x08FFFE01) to
  the cave at `0x08FFFE00` (ROM offset 0xFFFE00, the very end of the text tail): table scan +
  `(pitch+sign)>>1`. BUILT AND MEASURED ALONE: inert for layout - the halving reaches the
  compare, never the records' X (the dialog still stepped 12). Kept: it makes the wrap check's
  advance agree with the halved layout below. Not the fix by itself.
- `0x40AA0` = the full-width path's own pitch load: the per-glyph advance leaves this site in
  r0 and the cursor add lands at `0x40AA8`; THIS writes the records' X byte. 8-byte window,
  old bytes `8e20400050440088` verified against the base ROM. The half-width path already
  rounds `(v+sign)>>1` at `0x40ACE-0x40AD2` - the fix mirrors that exact rounding.

PATCH (`patches/code_namepitch.tsv` rows 3-4): trampoline `004b184739feff08` at 0x40AA0 =
`ldr r3,[pc,#0]` (pool word at `0x40AA4` - the 8-byte window is an exact fit) + `bx r3` +
`.word 0x08FFFE39`. Cave 2 at `0x08FFFE38` (ROM offset 0xFFFE38, free zeros) = byte-identical
copy of cave 1: branches are PC-relative and self-contained so they shift uniformly with the
base, the table address 0x08E2246C is an absolute pool word that stays, and only the return
pool word changes (`0x08040945` -> `0x08040AA9` = the instruction after the window). Codes
with no table key exhaust the scan and keep the full pitch.

PROOF (route `tools/routes/name_alnum_confirm.txt`: six W's typed -> START -> A -> confirm
prompt; WRAM dumps + shots `work/qa/namepitch2/`):
- Dialog queue `0x0202FA90`, f1660 + f1722: X = 44/50/56/62/68/74 (+ '.' at 80) -> stride
  **6** (pass 153: 12). Line 2 "Is that OK?" X = 8..68 -> stride 6 (the ASCII body was already
  6 on the half-width path): the name line now matches the body exactly. Y-constant per line
  (101/114). f1722 on-screen: the composed prompt "Name: WWWWWW / Is that OK?" with the name
  line fused at body pitch.
- Pill queue `0x0202FFB8`, f1500: X = 131/138/145/152/159/166, stride **7**, code16 0x0057 -
  BYTE-IDENTICAL to the pass-154 fix. The pill's X is re-laid by the e11 queue cave (pass
  154), not here; this site changes nothing on the pill's path (no double-halving).

VERIFICATION: suite green (546 passed / 12 skipped - after regenerating docs/text-index.md
for the e13 row); battery green (26/26 baseline rows, kana 49 counts match). Zero drift was
predicted and observed: English dialogs are ASCII (half-width path, never hits the table) and
kept-JP lines carry kanji/kana codes with no table key (full pitch, wide-kana ruling stands).

SCOPE: the layout producer's full-width path halves for table-hit codes only. Unreleased -
rides the next patch (BPS + GitHub await the user's go). Cave design + disassembly:
patches/code_namepitch.tsv header comments.

## 10. Pass 172 addendum (2026-12-18): narrow-carrier forensics for bug 2 (name-glyph art != body text)
Pitch is fixed (passes 153-155); what remains wrong is the GLYPH ART the pill draws: the
narrow carrier holds JP-era entries at ASCII codes, not Latin body-font art. Probes this
session (all black-box, mGBA + paint/decode on a scratch copy; no ROM change):
- Slice geometry: the narrow consumer chain (A094(5) base `0x0880C57C`, file offset
  `0x80C57C`, stride `code*36`) indexes a 36 B slice per code. 36 B = 6x12 4bpp row-major
  (3 B/row) fits the stride exactly; decoding the 'W' slice (code 0x57) at that geometry
  yields alternating-column vertical stripes that MATCH the on-screen pill mark band
  (x133-171, y24-36 at f1500), and the 0x20 (space) slice is all-zero = blank cell -
  consistent with a glyph-cell atlas. Candidate alternative that also fits 36 B: 12x12
  2bpp; not yet discriminated.
- The slice FEEDS the pill but is NOT raw-blitted: a position-encoded paint (byte i ->
  nibbles (i&0xF)<<4 | ((i+8)&0xF)) lands as a stripe/checker band inside the pill glyph
  band; a uniform 0xEE paint yields thin bars plus a diff bbox (84,24,233,141) that reaches
  the keyboard rows - degenerate codec-stream behavior. Conclusion: per-press staging
  DECODES the carrier bytes (the same staging that overwrote mid-frame pokes); the
  raw-blit hypothesis is dead.
- Body/keyboard cell measured from the f1500 shot + a live palette dump: glyph strokes are
  palette idx 0 with an immediate shadow idx 98 to the right, 1 px strokes, ~7-8 px tall
  (an 8-class cell, 8bpp-class indexing since idx 98 > 15). The pill cell is 6x12: the two
  surfaces do NOT share a cell geometry. "Render the name exactly like the rest of the
  text" therefore means body-font Latin art fitted into the narrow cell, not a pitch fix.
- The JP base carries the same bytes at 0x80C57C (no gfx stage writes there) - the carrier's
  ASCII-code entries are JP placeholders (JP narrow text is kana); repainting the ASCII
  slices with body-font Latin art is the fix shape.
- Next bounded step: disassemble the per-press staging writer + the consumer chain
  0x40598-0x405DA to name the codec (LZ11 via tools/gbagfx.py lz is the first candidate)
  and the index->palette map; then build the carrier-repaint gfx stage TSV, prove on a
  scratch ROM with per-step shots + LLM vision per the "Rendered-text proof" rule
  (docs/coding-standards.md). Do NOT repaint before the codec and cell geometry are named.

## 11. Pass 173 addendum (2026-12-18): the mismatch is the BLIT geometry, not the art; drawer fix dispatched
§10's two live conclusions are corrected, and the bug is fully pinned end-to-end.
- **The carrier slices are clean Latin body-font art, not JP placeholders.** The slice format
  is 6 px x 12 rows, 2 px/byte, **low nibble = left pixel**, 3 B/row (= 36 B, stride-exact).
  Decoded offline: 0x41 'A', 0x42 'B', 0x6F 'o' and 0x57 'W' all come out readable in the
  6x12 cell. §10's "stripes that match the pill mark" was a high-nibble-first decode
  artifact; §10's "JP-era placeholder entries" claim is withdrawn.
- **The empty-band conclusions were tool artifacts.** `tools/mgba_run.py --ramdump` takes a
  BARE region name only (`FRAME:wram=out.bin`); a `:start:len` suffix reaches
  `region_bytes()` and throws after the 0-byte file is opened, so every "band is zero"
  read this session's first half were empty files. `--dump` writes at run end, not
  frame-synced. Frame-synced sub-ranges = whole-region `--ramdump` + offline slicing
  (gotcha logged in docs/skill-gotchas.md).
- **The chain, pinned.** Narrow consumer `0x405C2`: record {w=6 @+4, h=12 @+6, slice ptr
  @+8, param 3 @+0xc} -> `0x41C60` jump-table param-3 handler `0x41CC2` -> stager
  `0x422C4` (bit loop `0x42374-0x423AC`: byte = slice + rowstride + (x>>1), even x = low
  nibble) -> staged band EWRAM `0x02031220 + 0x1798 = 0x020329B8` (intermediate
  `+0xF88 = 0x020321A8`). Narrow glyphs stage as 12 rows x 3 B art; wide kana (code >
  0xFF, `0x405A2` record 12x12) stage as 8 B rows.
- **The pill blit is a raw DMA3 band copy in wide geometry.** Drawer `0x726C` (reached
  indirectly - a capstone bl-scan of the whole ROM finds no direct call site) programs
  DMA3 through the `0x40000D4` mailbox (SAD@+0, DAD@+4, LEN@+8) in the row loop
  `0x72E4-0x7340`: SAD = band + row<<12, DAD = `0x60000000 + (arg1+arg3)<<6 + row<<12`.
  Read watchpoint (`tools/ramwp.py --type read` on 0x020329B8 at the press frames) hits at
  pc `0x7330` lr `0x728D` = the DMA busy-poll while the DMA controller reads the band.
  JP ROM's band at the same address shows 8 B rows and the JP pill rendersぬぬぬぬ clean
  (f1250 shot); the English band holds 3 B/row narrow art and the pill shows 6 striped
  bars (f1356 shot, `work/qa/mgba/`). The 8 B DMA rows straddle the narrow glyph rows =
  the user's "cramped / wrong font / not narrow". JP never types ASCII in the pill, so
  the mismatch never surfaced there.
- **Fix shape:** drawer-side narrow blit at 6 px pitch (CPU blit of the staged narrow rows,
  or restage into a narrow layout the existing copy consumes) - art and carrier stay as
  they are. Dispatched 2026-12-18 as subagent PillNarrowBlit with scratch-ROM proof
  acceptance (per-step shots + LLM vision, save/reload leg, regression test); the
  coordinator owns build/battery/BPS.
- **Reusable probes from this pass:** whole-wram frame-synced dump + offline band sweep for
  "who owns this RAM" (`--ramdump F:wram=out.bin`, slice at 0x2000000 base); `ramwp --type
  read` names DMA-source owners even when the read is the DMA controller's; JP-vs-EN band
  comparison at the same address discriminates staged formats.

## Addendum (pass 176, 2026-12-19): the cave cannot cross the prologue register contract
Three cave variants were built and vision-proved on scratch `work/gfx/p176/scratch.gba`:
a slot<8 gate, removal of the `[r6,#0x12]` zero store, and a literal-branch tail replay
of the consumer continuation 0x405C6-0x405EA. Composer pill stayed clean in all three
(`work/qa/mgba/p176/zoom/pill_f001300_gated.png`, `_v3.png`, `_v4.png`); the confirm
dialog stayed empty in all three at f1700/f1800 against the nohook baseline rendering
"Name: WWWWWWW / Is th" (`zoom/conf_f001700*.png`, `zoom/conf_f001800.png`,
`zoom/nohook_conf_f001700.png`). Model: the hook's `bl` + cave clobber r0-r7/r12 across
the narrow prologue, which originally clobbers only r0; v1 skips the continuation and
v4 replays it with clobbered registers, both stalling the dialog typewriter. Next
attempt: register-preserving cave (`push {r0-r7, lr}` / `pop.w {r0-r7, pc}`) or moving
the restage out of the prologue. Demo bars (surface 2) and the ink cap (surface 3) stay
open with the forensics in docs/passes/pass-176-*.md: demo staging is an init-time
charbase/tile path (band empty pre-typing, no WRAM staging between f1000-f1200), and
the magenta cap is not palette index 3 of the 0x50000C0 block (remap staged into VRAM
with no visual change; that block is also not attr-selectable).

## Addendum (pass 178, 2026-12-19): the demo bars are fullwidth codes on the wide branch
The idle demo string is u16 code units in the scene block (0x0202A9A8), typed one per
tick: EN `0x8276` (fullwidth W) x8, JP `0x82ca` x4. Codes above 0xFF take the wide
branch at 0x405A2; its resolver has no wide carrier for fullwidth Latin, so the band
gets DMA-fed padding and the pill shows uniform vertical bars (watchpoints see no CPU
write into the band - the bars are staged upstream, which is why pass 176 read the band
empty pre-typing). Fix shape (pass 178, `patches/code_pillnarrow.tsv` rows 3-4): hook
the wide prologue to cave2 at 0x1BDA04; cave2 scans a code->ASCII map (0x824F-0x8259
digits, 0x8260-0x827A uppercase, 0x8281-0x829A lowercase, 2-byte zero terminator); on a
hit it restages the narrow carrier exactly like the pass-174 cave (record header w=6
h=12, resolver param 5, 36 B slice spread into band+slot*64 as 4 B rows at 6 px pitch)
and rejoins the consumer tail at 0x405EA leaving the same two saved halfwords on the
stack as the proven cave; on a miss it replays the wide prologue and returns to
0x405A6, so real kana never touches the narrow path. Proof: scratch
`work/gfx/p178/scratch.gba`, route name_entry_type f1200-f1320 every 20 frames plus the
type_late leg, all shots vision-read (`work/qa/mgba/p178/{demo,late}/`, zooms
`work/qa/mgba/p178/zoom/`): demo walks 2-8 narrow W glyphs, cursor rides, no bars.
Open (coordinator built-ROM vision, sha f4f286e): the confirm dialog bubble is empty at
f1700 and the alnum pill still carries the bar stripe at f1700-f2000 with the accept
frozen (f1900 == f2000; nohook commits by ~f1790) - both pre-pass-178 open state, not
regressions of the wide-branch hook; the next slice is the record-gated dialog attempt.
The ink cap stays open.

## Addendum (pass 180, 2026-12-19): the hook site is live but the bl encoding is not trusted
The predicate-capture slot replaced the four hook bytes at 0x405C2 with a self-loop
(E000 E000): the late leg spins (39.3 s run vs 1.5 s) and f1300+ shows a blank pill,
proving the site executes on the composer typing path. The same leg with the hook bl
(7df1cdfa) plus a keystone-assembled trampoline at 0x1BDB60 completes normally and
renders byte-identical to the shipped-hook baseline - the trampoline body (whose final
`bx r2` with r2 = 0 would leave mapped code) never ran. Two harness lessons fall out:
keystone's literal-pool offsets must be re-verified against a capstone disassembly of
the final bytes (its own ldr immediates misread its pool), and a thumb bl encoding is
GT-verified per imm11, not per family - 7df1cdfa (imm11 0x2CD) diverges from
capstone@VA where the GT2-verified 7df145f9 (imm11 0x145) lands. The hook-fire
predicate therefore stays unpinned until either a GT-verified encoding per target or a
decode-independent side-effect probe exists. See the pass-180 entry.

## Addendum (pass 184 session, 2026-12-19): the render carrier window is NOT the A094 formula window; stop-and-report
Black-box + static forensics on the v0.8.3 code state (sha 6d9868ce, hooks reverted), route
name_entry_type_late, scratch `work/p184/scratch.gba`:
- Queue ground truth (wram dumps f1300/f1500 @0x0202FFB8, stride-4 {code16,x8,y8}): typed
  presses store code 0x57 with x pitch 7 - the queue remap cave DOES fire on the composer
  path and the entries are narrow-class. But the on-screen typed glyph is a sparse diagonal
  slash (~3 px strokes), not the body 'W'.
- Probe 7 (zero ALL 256 narrow windows 0x0880C57C..0x0880E97C before boot): f1300 pill
  pixels unchanged except the cursor dot. Probe 9 (uniform ink shape 3 in window(0x57) only):
  same cursor-only diff. Probe 8 (zero wide base(2)+72*idx, idx<=255) and probe 5 (delta
  region) likewise inert on the glyph. The A094(5)/A094(2) formula windows hold no rendered
  art - consistent with pass 138 leg A and the pass 166 retraction.
- The live staged band IS at EWRAM 0x020329D8 (w1300b.bin: 4-byte row words, tone nibbles
  {0,7,8,9} = shape+6 remap, row-1 shapes [0,3,0,3,1,3] = the diagonal slash): the band is
  written per press, but its content matches NO verbatim ROM geometry: 6-row-verified search
  over 13 row strides (2..36) x 3 nibble domains (lo/hi/2bpp) x full 16 MB = 0 hits; the
  remapped tone bytes themselves appear nowhere verbatim either.
- tools/glyphsrc.py watchpoints return 0 hits even on the queue (sanity: the queue provably
  changes between f1300/f1500) - the watchpoint harness is silently dead on this build
  state, so every WP-based "region is cold / writer is DMA" reading from this session is
  VOID, not evidence. DMA reg block (0x040000D0) shows no writes in-frame either.
Conclusion: after the probes above plus the 137/138/166/171/172 forensics, the carrier window
the band content is copied from cannot be identified from ROM alone. Per the assignment's
stop clause this session stops here and reports. What a next pass would need: a working
watchpoint harness on this build (fix or replace tools/glyphsrc.py attach), or a DMA-trace
capture (mGBA dma tracing, not reg watchpoints) to see the band-fill source pointer, or
runtime poke-erase of 0x020329D8 to confirm the band->pill hop before chasing the band's
writer. Probe artifacts: work/p184/{probe*,w1*,v*}.bin + late/ shots.
