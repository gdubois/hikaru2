## Pass 117 (2026-12-12): name-doubling RE record corrected - the save-read is literal pool and the memcpy directions were reversed

## What happened
The previous record (`ebe5d1e`, "name-doubling RE COMPLETE - every patch site pinned")
claimed every patch site was pinned by disassembly + ramwp watchpoints. A deeper
re-disassembly of the name-entry module this session found three of those claims were
wrong. This pass corrects the record so the implementation does not patch from bad
addresses. No ROM/text/stage change; docs only.

## What was re-derived
- `0xa460` = `memcpy(dst=r0, src=r1, n=r2)` - confirmed by the byte-copy loop
  (`ldrb r1,[r1]` -> `strb r0,[r3]`, both post-incrementing) and the `adds r3,#1` /
  `subs r2,#1` loop at `0x36800`. Direction is now pinned for both call sites.
- **Site 1 `0x36848`**: `r0=base+6` (input), `r1=base+0xF` (confirmed), len 9 ->
  **confirmed -> input**. The record had it backwards ("input->confirmed"). It is reached
  under `cmp r0,#0`, so it is a restore/reset path, NOT the OK commit.
- **Site 2 `0x36F2C`**: `r0=r6+0xF=base+0xF` (confirmed), `r1=r4`, len 9 -> **r4 ->
  confirmed**, then a backward scan loop (`0x36F3C`-`0x36F6A`) that walks glyph slots and
  zeroes any pair matching `0x81 0x40`. The record's destination `0x0202BE0` is wrong (that
  is `base+0x1238`, outside the scene block); NEITHER site writes it. `r4`'s origin is
  unpinned (plausibly the input buffer, given the commit context - verify on-screen).
- **The "save read @ `0x3688D`" is literal pool, not code**: `0x3688C` holds u32
  `0x0868830C` (a code pointer for the `0x36888` block); `0x3688D`/`0x3688E` are its
  interior bytes. There is NO pinned len-13 confirmed-read site, and the real save-read
  (where the saved name is read from) is unpinned.

## What still stands (pinned)
- The counter mechanism (`base+0x18`, 1-indexed, bound/clamp), the bound `cmp #3` @
  `0x08037012`, the clamp `movs #3` @ `0x08037058`, the 2-byte-per-glyph slot layout, the
  wide-font answer (full-width), and the relocation window `0x0202A9E0..F7` verified free
  during name entry (0 write + 0 read hits).

## What is NOT pinned (blocks the build)
- The real save-read site (where the saved name is read from; possibly a bulk block copy,
  in which case no name-specific patch is needed).
- Site 2's `r4` origin (is it the input buffer, i.e. the commit path?).
- Whether the display is counter-driven or NUL-driven.

## Outcome
The implementation is gated on re-deriving the tail on-screen (ramwp watchpoints on the
live name-entry screen), per pass 116's "never ship blind". Published v0.6 stays untouched
until a scratch-ROM proof is green. The "find a way" deliverable still stands: the path,
the free window and the verified replacement encodings are proven; the build is gated on
the tail re-derivation.