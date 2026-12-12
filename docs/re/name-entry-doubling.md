# Player-name doubling (3 -> 6 full-width chars): RE findings + patch plan

Status: **RE complete, implementation pending.** Every patch site below is pinned to an
exact address from disassembly + mGBA write-watchpoints on the live name-entry screen
(route `tools/routes/name_entry_type.txt`, base `0x0202A9A8`). This is the "find a way"
deliverable: the path is proven; the build is a focused, bounded engine patch.

User asks this session (2026-12-12, user asleep, pre-approved "find a way, document as
you go"): (1) is the player name wide or thin? (2) allow twice as many characters.

## 1. The name is rendered WIDE (full-width / 全角), not thin
Confirmed two ways:
- The composer (`0x3689E`) writes each glyph as `strh r0,[r6,#0x14]` then `add r2,#0xA0`
  (`docs/re/engine-patches.md:340`); `+0xA0` per glyph is the wide-font tile stride.
- Game 1's name plate is the wide-font reuse (game-1 pass 62/72: "name plate = wide font,
  reuse game-1 font tiles", shipped as v0.4). Game 2 inherits the same engine, so the
  plate art is the wide font. The composer's `+0xA0` stride and the 2-byte-per-glyph
  slots below agree: **one name character = one full-width (wide) glyph, 2 bytes.**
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

## 4. Save + display readers (pinned)
- **Save field**: `u32 rating + name[13] + 3 bytes` stride (`engine-patches.md:146`). The
  name field is **13 bytes = 6 full-width chars (12 B) + NUL** - it ALREADY has room for 6.
  Doubling does NOT change the save format and does NOT break old saves (a 3-char save still
  reads fine; the field is 13 bytes, read NUL-terminated, not a fixed-3 read).
- **Save read** (`0x3688D`): `adds r3,r6,#0xF` (confirmed copy) + `bl memcpy` len=13 -
  reads the 13-byte confirmed field. Source for the saved name.
- **memcpy input->confirmed** (`0x36840`, len=9 = 4 slots + NUL):
  `bl 0xa460; adds r1,r5,#0; adds r1,r0,#0xF; ldrb r5,[r0,#0x19]; cmp r0,#0x1E; ble ...`
- **memcpy input->0x0202BE0** (`0x36F26`, len=9): the second name store (rank-record /
  display copy at `0x0202BE0`).
- **Display**: renders the confirmed/input buffer until NUL; the box fits ~5-6 full-width
  chars. 6 is displayable but snug (no in-place headroom - same constraint as game 1).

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
2. **Raise the bound**: `0x37012` `cmp r0,#3` -> `cmp r0,#6` (bytes `03 28` -> `06 28`).
3. **Raise the clamp value**: `0x37058` `movs r0,#3` -> `movs r0,#6` (bytes `03 20` -> `06 20`).
4. **Repoint the confirmed-copy readers/writers** to the new confirmed location:
   - `0x36840` memcpy dst (`adds r1,r0,#0xF` -> new offset) + len 9 -> 13.
   - `0x36F26` memcpy len 9 -> 13 (and dst if it tracks the confirmed offset).
   - `0x3688D` save read: reads the confirmed field - repoint to the new confirmed offset
     (len stays 13; the save field already holds 6 chars).
   - The OK handler's input->confirmed copy length (9 -> 13) and any NUL-scan read
     (`0x3688D` region reads 4 B SWAR; the NUL now sits at `+0x12`).
5. **Re-verify the overflow path** (`0x37016..+0x5a`): the cursor-to-OK fields should still
   be correct at press 7; confirm on-screen.
6. **No save-format change, no old-save breakage** (the 13-byte field already fits 6).

## 6. Risks / why not shipped blind
- The relocation window `0x0202A9E0..+0xF7` is **verified free during name entry** (0 write
  hits, 0 read hits - §5.1); the confirmed buffer is only live there, so cross-scene freedom
  is not required. This was the gating risk and it is now closed.
- ~6 coupled code sites; a wrong offset corrupts the name or crashes name entry.
- The overflow-path coupling (cursor-to-OK) must be re-checked on-screen after the bound
  change.
- This is a bounded, fully-identified patch - but it must be proven on a scratch ROM with
  on-screen shots (name entry typing 6 chars, OK, save, reload, rank record), NOT shipped
  on analysis alone. That proof is the remaining work; the RE that makes it possible is done.

## Method (reusable)
- ramwp write-watchpoint on the counter (`base+0x18`) during `name_entry_type` pins the
  increment, the bound compare, and the clamp in one run (6 hits: init zero, 4 increments,
  1 clamp snap). Route header already documented the empirical slot layout.
- disasm.py from a watchpoint-pinned address (known instruction boundary) avoids the
  literal-pool desync that plagues function-start disassembly of this engine's code.