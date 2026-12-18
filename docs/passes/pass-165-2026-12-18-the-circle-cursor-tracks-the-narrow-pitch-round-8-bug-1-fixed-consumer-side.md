## Pass 165 (2026-12-18): the circle cursor tracks the narrow pitch — round-8 bug 1 fixed consumer-side

### What happened
Round-8 bug 1 from the user: "the yellow flashing circle acting as a cursor during name entry is not at the place the next character appears." Root cause: the cursor-x writer at 0x370FC computes `x = 0x82 + 14n` (wide-era pitch, 14 px/char) while the glyph slots step +7 px (narrow pitch, pass 155). The circle drifts 7 px right per character, ending 42 px off at 6 chars.

Pass 163 attempted a producer-side fix (NOP the `<<1` at 0x37106) but that broke keyboard input — the same instruction feeds the keyboard handler's bounds check. Pass 164 bisected and rejected the approach (test_name_cursorstride.py quarantines it).

### The fix (consumer-side)
Instead of changing the producer (which breaks keyboard), hook the draw call and transform x on the way in:

- **Hook**: the consumer's `bl 0x8600` at 0x0800BD26 is replaced with `bl 0x0816AD50` (the cave).
- **Cave** (0x0816AD50, zero-run tail):
  ```
  push {lr}
  lsr  r0, r0, #1      ; x >> 1  (14n -> 7n)
  adds r0, #65          ; + 65 (0x41): 0x41 + 7n = 0x82 + 7n
  str  r0, [r3, #0x28]  ; write transformed x to the slot
  ldr  r0, [r3]         ; reload r0 (clobbered by the shift)
  bl   0x08008600       ; the original draw call
  pop  {pc}
  ```
- **Transform identity**: `x' = (x >> 1) + 65 = 0x82 + 7n` for n in 0..6. Verified arithmetically and on-screen.
- **No stack drift**: push/pop {lr}/{pc}, balanced.
- **No T2 instructions**: all 16-bit Thumb, no 32-bit halfwords that ARM7TDMI would misdecode.

### Proof
- **Arithmetic**: the transform identity holds for all 7 slot positions (130→130, 144→137, 158→144, ..., 202→165).
- **On-screen**: `tools/routes/name_entry_type.txt` route, shots at f1170-f1205 show the circle advancing +7 px per character, aligned with the glyph slots.
- **Regression tests**: `tests/test_circle_track.py` pins the TSV shape, hook bytes, cave bytes, transform identity, and generator consistency. `tests/test_name_cursorstride.py` quarantines the rejected producer-side approach.

### Files
- `patches/code_circletrack.tsv` — the stage (2 rows: hook + cave).
- `tools/circle_track.py` — the generator (byte-level, idempotent).
- `tests/test_circle_track.py` — regression test (11 assertions).
- `docs/text-index.tsv` — e14 row added.
- `docs/text-index.md` — regenerated.

### Why not the producer side?
The `<<1` at 0x37106 serves two consumers: the cursor-x writer AND the keyboard bounds check. NOPing it fixes the cursor but breaks keyboard input (the bounds check reads the shifted value). The consumer-side hook transforms only the draw call's x, leaving the keyboard path untouched. This is the same pattern as pass 155's pitch trampoline: fix the symptom at the point where it's observable, not at the shared producer.